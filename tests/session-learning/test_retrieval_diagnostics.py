"""Local retrieval decision telemetry; no corpus or semantic-effectiveness assertions."""
from __future__ import annotations

from collections import Counter
import json
import os
from pathlib import Path
import stat
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

from test_session_learning_v2 import SCRIPT, session_learning as e, v1_lesson


class RetrievalDiagnosticsTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(dir=os.environ.get("TMPDIR"))
        self.root = Path(self.temp.name) / "private-project"
        self.root.mkdir()
        self.home = Path(self.temp.name) / "private-home"
        self.data = Path(self.temp.name) / "host-data"
        self.ext = e._extensions()
        self.engine = e._extension_engine()
        self.seed()

    def tearDown(self):
        self.temp.cleanup()

    def seed(self, *, count=1, authority="project", static=False, equivalent=False):
        store = e.store_path(self.root, authority=authority, home_dir=self.home)
        lessons = []
        for index in range(count):
            lesson = v1_lesson(scope_type="repository" if static else "paths")
            lesson["id"] = f"lesson.generated-files.{index:03d}"
            lesson["authority"] = authority
            if equivalent:
                lesson["equivalence_key"] = "generated-files"
            lessons.append(lesson)
        store.mkdir(parents=True, exist_ok=True)
        (store / "retrieval.json").write_bytes(e.render_retrieval_catalog(lessons))
        if static:
            (self.root / "AGENTS.md").write_text("\n".join(f"<!-- session-learning:{v['id']} -->" for v in lessons))

    def hook(self, **fields):
        payload = {"hook_event_name": "UserPromptSubmit", "cwd": str(self.root),
                   "session_id": "private-session", "prompt": "API schema SECRET_PROMPT"}
        payload.update(fields)
        return e.handle_hook_event(payload, host="codex", data_dir=self.data, home_dir=self.home)

    def report(self, **kwargs):
        return self.ext.retrieval_diagnostics(self.engine, self.root, home=self.home, data_dir=self.data, **kwargs)

    def settings(self, **values):
        (self.root / ".session-learning/config.json").write_text(json.dumps({"schema_version": 1, **values}))

    def test_automatic_decisions_are_private_and_actual_emissions_unchanged(self):
        before = {p: p.read_bytes() for p in (self.root / ".session-learning").rglob("*") if p.is_file()}
        first = self.hook()
        second = self.hook()
        self.assertIn("project:lesson.generated-files.000", first["hookSpecificOutput"]["additionalContext"])
        self.assertEqual({}, second)
        report = self.report()
        self.assertEqual({"cooldown": 1, "emitted": 1}, report["decision_counts"])
        self.assertEqual(2, report["observed_events"])
        self.assertEqual(1, report["events"][0]["counts"]["cooldown"])
        event = report["events"][1]
        self.assertEqual(64, len(event["catalog_fingerprint"]))
        self.assertEqual(64, len(event["configuration_fingerprint"]))
        self.assertEqual(25, event["configuration"]["score_threshold"])
        text = "".join(p.read_text() for p in self.data.glob("retrieval-*.jsonl"))
        for private in ("SECRET_PROMPT", "private-project", "private-home", "private-session", str(self.root), "Update the schema"):
            self.assertNotIn(private, text)
        for path, content in before.items():
            self.assertEqual(content, path.read_bytes())
        self.settings(retrieval_diagnostics_enabled=False)
        disabled = self.hook(session_id="different-session")
        self.assertEqual(first, disabled)
        self.assertEqual(2, self.report()["observed_events"])

    def test_suppression_reasons_and_configuration_identity(self):
        self.seed(count=4, equivalent=True)
        self.seed(authority="local", equivalent=True)
        self.settings(max_lessons_per_event=1)
        self.hook()
        event = self.report()["events"][0]
        self.assertEqual({"emitted": 1, "equivalence": 1, "budget": 3}, event["counts"])
        old_config, old_catalog = event["configuration_fingerprint"], event["catalog_fingerprint"]
        self.settings(max_context_characters=1)
        self.hook(session_id="budget-session")
        event = self.report()["events"][0]
        self.assertEqual(4, event["counts"]["budget"])
        self.assertNotEqual(old_config, event["configuration_fingerprint"])
        self.seed(static=True)
        self.hook(session_id="static-session")
        event = self.report()["events"][0]
        self.assertEqual(1, event["counts"]["static_visible"])
        self.assertNotEqual(old_catalog, event["catalog_fingerprint"])
        self.hook(prompt="unrelated words", session_id="threshold-session")
        self.assertEqual(1, self.report()["events"][0]["counts"]["threshold"])

    def test_resume_records_only_reemitted_guidance(self):
        self.hook()
        output = self.hook(hook_event_name="SessionStart", source="compact")
        self.assertIn("hookSpecificOutput", output)
        event = self.report()["events"][0]
        self.assertEqual("replay", event["selection_mode"])
        self.assertEqual({"emitted": 1}, event["counts"])

    def test_candidate_details_are_bounded_with_exact_counts(self):
        self.seed(count=100)
        self.hook()
        event = self.report()["events"][0]
        self.assertEqual(100, sum(event["counts"].values()))
        self.assertEqual(20, len(event["decisions"]))
        self.assertEqual(80, event["decisions_omitted"])
        self.assertEqual(3, Counter(v["reason"] for v in event["decisions"])["emitted"])
        for path in self.data.glob("retrieval-*.jsonl"):
            self.assertLessEqual(max(map(len, path.read_bytes().splitlines())), 8192)
            if os.name != "nt":
                self.assertEqual(0o600, stat.S_IMODE(path.stat().st_mode))

    def test_diagnostic_write_failure_is_silent_and_does_not_suppress_context(self):
        expected = self.hook(session_id="baseline")
        with mock.patch.object(self.ext, "record_retrieval_diagnostics", side_effect=OSError("SECRET_FAILURE")), \
             mock.patch.object(e, "_record_hook_error") as report_error:
            self.assertEqual(expected, self.hook(session_id="failure"))
        report_error.assert_not_called()
        self.assertFalse((self.data / "errors").exists())
        self.assertFalse((self.home / ".agents/session-learning/errors").exists())
        self.assertEqual(1, self.report()["observed_events"])

    def test_inspection_is_read_only_and_activity_contains_bounded_summary(self):
        self.hook()
        before = {p: (p.read_bytes(), p.stat().st_mtime_ns) for p in Path(self.temp.name).rglob("*") if p.is_file()}
        report = self.report(limit=1)
        activity = self.ext.activity(self.engine, self.root, home=self.home, data_dir=self.data)
        self.assertEqual(1, report["observed_events"])
        self.assertEqual({"emitted": 1}, activity["retrieval_diagnostics"]["decision_counts"])
        self.assertNotIn("events", activity["retrieval_diagnostics"])
        self.assertIn("effectiveness", report["coverage"])
        after = {p: (p.read_bytes(), p.stat().st_mtime_ns) for p in Path(self.temp.name).rglob("*") if p.is_file()}
        self.assertEqual(before, after)
        missing = self.ext.retrieval_diagnostics(self.engine, self.root, home=self.home, data_dir=self.data / "absent")
        self.assertEqual(0, missing["observed_events"])
        self.assertFalse((self.data / "absent").exists())

    def test_rotation_expiry_and_tail_reads_are_bounded(self):
        self.hook()
        path = next(self.data.glob("retrieval-*.jsonl"))
        line = path.read_bytes()
        path.write_bytes(line * (1_000_000 // len(line)))
        self.hook(session_id="rotation")
        files = list(self.data.glob("retrieval-*.jsonl"))
        self.assertEqual(2, len(files))
        self.assertLessEqual(sum(p.stat().st_size for p in files), 2_000_000)
        report = self.report()
        self.assertTrue(report["tail_truncated"])
        self.assertLessEqual(report["bytes_read"], 524288)
        for item in files:
            os.utime(item, (1, 1))
        self.assertEqual(0, self.report()["observed_events"])
        self.hook(session_id="fresh")
        self.assertEqual(1, len(list(self.data.glob("retrieval-*.jsonl"))))
        self.assertEqual(1, self.report()["observed_events"])

    def test_cli_inspection_and_configuration_toggle_are_explicit(self):
        self.hook()
        result = subprocess.run([sys.executable, str(SCRIPT), "retrieval-diagnostics", "--root", str(self.root),
                                 "--home-dir", str(self.home), "--data-dir", str(self.data), "--limit", "1"],
                                capture_output=True, text=True)
        self.assertEqual(0, result.returncode, result.stderr)
        self.assertEqual(1, json.loads(result.stdout)["observed_events"])
        result = subprocess.run([sys.executable, str(SCRIPT), "configure", "--root", str(self.root),
                                 "--home-dir", str(self.home), "--diagnostics", "off"], capture_output=True, text=True)
        self.assertEqual(0, result.returncode, result.stderr)
        self.assertFalse(json.loads(result.stdout)["effective"]["retrieval_diagnostics_enabled"])
        self.hook(session_id="disabled")
        self.assertEqual(1, self.report()["observed_events"])

    def test_old_records_are_physically_pruned_even_in_active_file(self):
        self.hook()
        path = next(self.data.glob("retrieval-*.jsonl"))
        old = json.loads(path.read_text())
        old["created_at"] = "2000-01-01T00:00:00+00:00"
        path.write_text(json.dumps(old) + "\n")
        self.hook(session_id="new")
        self.assertNotIn("2000-01-01", path.read_text())
        self.assertEqual(1, self.report()["observed_events"])

    def test_relevant_suppression_detail_precedes_zero_score_nonmatches(self):
        self.seed(count=30)
        path = self.root / ".session-learning/retrieval.json"
        catalog = json.loads(path.read_text())
        for item in catalog["lessons"][:29]:
            item["triggers"] = ["irrelevant"]
        path.write_bytes(e._json_bytes(catalog))
        self.hook()
        self.hook()
        event = self.report()["events"][0]
        self.assertEqual("cooldown", event["decisions"][0]["reason"])

    def test_real_write_failure_and_malformed_records_do_not_escape(self):
        expected = self.hook()
        with mock.patch.object(self.ext.os, "open", side_effect=PermissionError("SECRET")):
            self.ext.record_retrieval_diagnostics(self.engine, self.root, home=self.home, data_dir=self.data,
                host="codex", event="UserPromptSubmit", mode="scored", config=e.DEFAULT_CONFIG, active=[], decisions=[])
        path = next(self.data.glob("retrieval-*.jsonl"))
        with path.open("ab") as stream:
            stream.write(b'{"raw_prompt":"SECRET"}\nnot json\n')
        report = self.report()
        self.assertEqual(2, report["invalid_records_or_files"])
        self.assertNotIn("SECRET", json.dumps(report))
        self.assertEqual(expected, self.hook(session_id="new"))

    def test_event_is_not_marked_emitted_when_hook_fails_before_return(self):
        with mock.patch.object(e, "_save_state", side_effect=OSError("state unavailable")):
            self.assertEqual({}, self.hook())
        self.assertEqual(0, self.report()["observed_events"])

    def test_tool_input_paths_and_transcript_values_never_enter_diagnostics(self):
        self.settings(activity_audit_enabled=False)
        self.hook(hook_event_name="PreToolUse", tool_name="PRIVATE_TOOL_NAME",
                  tool_input={"file_path": str(self.root / "schemas/PRIVATE_FILENAME"),
                              "command": "PRIVATE_COMMAND SECRET_TOKEN API schema"},
                  transcript_path="/PRIVATE_TRANSCRIPT", unrelated="PRIVATE_PAYLOAD")
        event = self.report()["events"][0]
        self.assertEqual("PreToolUse", event["event"])
        self.assertEqual({"emitted": 1}, event["counts"])
        text = "".join(p.read_text() for p in self.data.glob("retrieval-*.jsonl"))
        for forbidden in ("PRIVATE", "SECRET", str(self.root), "file_path", "tool_name", "transcript", "API schema"):
            self.assertNotIn(forbidden, text)
        self.assertNotIn("activity_counts", json.loads(next(self.data.glob("state-*.json")).read_text()))


if __name__ == "__main__":
    unittest.main()
