"""Sanitized development corpus: contract tests, plus non-gating recall probes.

Run unittest normally. Run this file with --explore to print measured lexical
recall on invented paraphrases, without claiming semantic implementation/results.
No test needs or reads ZA4Mods, network access, or an embedding dependency.
"""
from __future__ import annotations

import json
import os
from pathlib import Path
import re
import sys
import tempfile
import unittest

from test_session_learning_v2 import session_learning as e, v1_lesson, evidence

FIXTURE = Path(__file__).with_name("retrieval_corpus_fixtures.json")
CORPUS = json.loads(FIXTURE.read_text(encoding="utf-8"))


class RetrievalCorpusTests(unittest.TestCase):
    def setUp(self):
        # Explicit TMPDIR honors the development/runtime boundary on this host.
        self.temp = tempfile.TemporaryDirectory(dir=os.environ.get("TMPDIR"))
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name) / "project"
        self.home = Path(self.temp.name) / "home"
        self.data = Path(self.temp.name) / "data"
        for path in (self.root, self.home, self.data):
            path.mkdir()
        self.records = []
        proof = evidence()
        proof.update(id="evidence.corpus.synthetic", session_id="synthetic-not-user-history",
                     situation="Invented development fixture.", feedback="Synthetic evidence only.")
        changes = [{"path": f".session-learning/evidence/{proof['id']}.json", "json": proof}]
        for adaptation in CORPUS["lessons"]:
            lesson = v1_lesson()
            lesson.update({key: adaptation[key] for key in (
                "id", "title", "statement", "scope", "triggers", "safe_path", "exceptions")})
            lesson.update(schema_version=4, version=e.SKILL_VERSION,
                          status=adaptation.get("status", "active"), anti_pattern=[])
            lesson["provenance"] = [{"evidence_id": proof["id"], "signal": proof["signal"]}]
            lesson["relationships"] = {"supersedes": adaptation.get("supersedes", []), "related": []}
            mode = adaptation.get("delivery", "dynamic") if lesson["status"] == "active" else "none"
            lesson["delivery"] = {"mode": mode, "host": "codex" if mode == "static" else None,
                "path": "AGENTS.md" if mode == "static" else None,
                "instruction_path": "AGENTS.md" if mode == "dynamic" else None,
                "enforcement_target": None}
            self.records.append(lesson)
            changes.append({"path": f".session-learning/lessons/{lesson['id']}.json", "json": lesson})
        e.apply_manifest(self.root, {"manifest_schema_version": 2,
            "origin": "current_session", "changes": changes}, home_dir=self.home)
        self.configure(activity_audit_enabled=False)
        self.sequence = 0

    def configure(self, **values):
        (self.root / ".session-learning/config.json").write_text(
            json.dumps({"schema_version": 1, "activity_audit_enabled": False, **values}), encoding="utf-8")

    def hook(self, event=None, *, session=None, host="codex"):
        self.sequence += 1
        payload = {"hook_event_name": "UserPromptSubmit", "session_id": session or f"case-{self.sequence}",
                   "cwd": str(self.root), **(event or {})}
        # Resolve fixture paths against the disposable project, never the source repository.
        if isinstance(payload.get("tool_input"), dict):
            payload["tool_input"] = dict(payload["tool_input"])
            if "file_path" in payload["tool_input"]:
                payload["tool_input"]["file_path"] = str(self.root / payload["tool_input"]["file_path"])
        return e.handle_hook_event(payload, host=host, data_dir=self.data, home_dir=self.home)

    @staticmethod
    def ids(result):
        context = result.get("hookSpecificOutput", {}).get("additionalContext", "")
        return re.findall(r"\[project:([^\]]+)\]", context)

    def test_direct_wording_contract_for_every_pair_on_both_hosts(self):
        for host in ("codex", "claude"):
            for pair in CORPUS["pairs"]:
                with self.subTest(host=host, pair=pair["id"]):
                    self.assertEqual([pair["target"]], self.ids(self.hook({"prompt": pair["direct"]}, host=host)))

    def test_contract_cases(self):
        for case in CORPUS["contract_cases"]:
            with self.subTest(case=case["id"]):
                self.assertEqual(case["expected"], self.ids(self.hook(case["event"])))

    def test_cooldown_and_prompt_count_boundary(self):
        event = {"prompt": CORPUS["pairs"][0]["direct"]}
        self.assertEqual(["lesson.corpus.recovery"], self.ids(self.hook(event, session="repeat")))
        for _ in range(4):
            self.assertEqual({}, self.hook(event, session="repeat"))
        self.assertEqual(["lesson.corpus.recovery"], self.ids(self.hook(event, session="repeat")))

    def test_resume_replays_only_previously_emitted_relevance(self):
        self.assertEqual({}, self.hook({"hook_event_name": "SessionStart", "source": "resume"}, session="new"))
        first = self.hook({"prompt": CORPUS["pairs"][0]["direct"]}, session="resume")
        replay = self.hook({"hook_event_name": "SessionStart", "source": "compact"}, session="resume")
        self.assertEqual(self.ids(first), self.ids(replay))
        self.assertEqual(["lesson.corpus.recovery"], self.ids(replay))

    def test_event_count_budget_and_character_budget(self):
        self.configure(max_lessons_per_event=1)
        event = {"prompt": "restore saved profile; extend status dashboard"}
        self.assertEqual(1, len(self.ids(self.hook(event))))
        self.configure(max_context_characters=30)
        self.assertEqual({}, self.hook(event))
        self.configure()
        self.assertEqual(2, len(self.ids(self.hook(event))))

    def test_suppressed_budget_does_not_consume_cooldown(self):
        event = {"prompt": CORPUS["pairs"][0]["direct"]}
        self.configure(max_context_characters=30)
        self.assertEqual({}, self.hook(event, session="budget"))
        self.configure()
        self.assertEqual(["lesson.corpus.recovery"], self.ids(self.hook(event, session="budget")))

    def test_disabled_retrieval_remains_silent(self):
        self.configure(retrieval_enabled=False)
        self.assertEqual({}, self.hook({"prompt": "restore saved profile"}))

    def test_missing_static_projection_falls_back_dynamically(self):
        (self.root / "AGENTS.md").unlink()
        result = self.hook({"prompt": "projected safety rule"})
        self.assertEqual(["lesson.corpus.static"], self.ids(result))
        self.assertIn("unavailable static projection", result["systemMessage"])

    def test_emitted_exceptions_remain_visible(self):
        result = self.hook({"prompt": "interpret world elevation"})
        context = result["hookSpecificOutput"]["additionalContext"]
        self.assertIn("documented transformed local frame", context)

    def test_hooks_do_not_mutate_canonical_fixture_records(self):
        store = self.root / ".session-learning"
        before = {str(p.relative_to(store)): p.read_bytes() for p in store.rglob("*") if p.is_file()}
        for pair in CORPUS["pairs"]:
            self.hook({"prompt": pair["direct"]})
            self.hook({"prompt": pair["paraphrase"]})
        self.assertEqual(before, {str(p.relative_to(store)): p.read_bytes() for p in store.rglob("*") if p.is_file()})


def exploratory_report():
    """Descriptive probe, deliberately outside unittest and never an acceptance gate."""
    harness = RetrievalCorpusTests()
    harness.setUp()
    try:
        rows = []
        for pair in CORPUS["pairs"]:
            row = {"id": pair["id"], "intended_target": pair["target"]}
            for variant in ("direct", "paraphrase"):
                emitted = harness.ids(harness.hook({"prompt": pair[variant]}))
                row[variant] = {"emitted": emitted, "target_recalled": pair["target"] in emitted}
            rows.append(row)
        return {"label": "Synthetic adaptation probe; no observed user history and no semantic model evaluated",
                "pairs": len(rows), "direct_target_hits": sum(x["direct"]["target_recalled"] for x in rows),
                "paraphrase_target_hits": sum(x["paraphrase"]["target_recalled"] for x in rows), "results": rows}
    finally:
        harness.doCleanups()


if __name__ == "__main__":
    if sys.argv[1:] == ["--explore"]:
        print(json.dumps(exploratory_report(), indent=2))
    else:
        unittest.main()
