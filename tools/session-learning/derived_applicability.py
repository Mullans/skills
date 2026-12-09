"""Replay BM25 and content-derived applicability against actual saved lessons."""
import argparse
import json
import os
from pathlib import Path
import re
import shutil
import sys
import tempfile
from time import perf_counter
from unittest.mock import patch

if __name__ == "__main__":
    sys.dont_write_bytecode = True

from retrieval_applicability import SEGMENTS, copy_launcher, timed_launcher
from retrieval_method_comparison import (
    Candidate, TESTS, engine, evidence, summarize, timing, v1_lesson, words,
)

FIXTURE = TESTS / "evaluation/unseen_retrieval_lessons.json"
ARMS = ("bm25", "derived")
LINE = re.compile(r"^- \[(local|project):([^]]+)\]")
DEVELOPMENT = {"route-epoch", "subprocess-partial"}
DISTRACTOR_TRIGGERS = {
    "ceramic-glaze": "ceramic glaze swatches",
    "bird-transect": "bird survey transect",
    "score-transposition": "clarinet rehearsal parts",
    "quilt-bias": "bias binding",
}
STOP = frozenset("""
a an and as at be before both by can each for from has have in is it its of on only or
our should that the their them this to use when where while will with without you your
again across case current existing first same keep make new project repo repository rule
""".split())
ACTION_WORDS = """
accept add advance apply backfill build calculate change check choose compare confirm
derive drop emit escape execute export filter finish generate handle include insert issue
key load log measure migrate notify order parse persist preserve publish read recall
reconcile redact regenerate reject release remove render report resume retain return
review run save select send show skip sort split store strip sum test treat truncate
update upload use validate verify wait write
"""
SYMPTOM_WORDS = """
bad broken crash churn disappear died duplicate error fail failed flaky flake fix forgot
ignored invalid lost miss missing missed remove reordered skipped stale unexpected
vanish wrong
"""
DISPLAY_ACTIONS = frozenset("add change display document format move reformat rename revise show style".split())
DISPLAY_TARGETS = frozenset("""
badge chart color column copy dashboard demo documentation font heading icon illustration
label legend menu navigation punctuation report table text title toolbar view
""".split())


def stem(word):
    for suffix in ("ing", "ed", "s"):
        if word.endswith(suffix) and len(word) - len(suffix) >= 4:
            word = word[:-len(suffix)]
            break
    if len(word) > 4 and word.endswith("e"):
        word = word[:-1]
    return word


def terms(text):
    return {stem(word) for word in words(text) if word not in STOP}


ACTIONS = terms(ACTION_WORDS)
SYMPTOMS = terms(SYMPTOM_WORDS)


def derive(lesson):
    """Use only the semantic fields of one saved record."""
    policy = terms(" ".join([lesson["statement"], *lesson["safe_path"]]))
    topics = terms(" ".join([lesson["title"], *lesson["triggers"]]))
    return (policy | topics) - ACTIONS, (policy | topics) & ACTIONS


def applies(text, cues):
    subjects, actions = cues
    for segment in SEGMENTS.split(text):
        tokens = words(segment)
        current = terms(segment)
        # Presentation-only requests commonly share the lesson's vocabulary.
        presentation = bool(set(tokens[:4]) & DISPLAY_ACTIONS and set(tokens) & DISPLAY_TARGETS)
        if presentation:
            continue
        if len(current & subjects) >= 2 and current & (actions | SYMPTOMS):
            return True
    return False


class DerivedCandidate(Candidate):
    def __init__(self, arm, lessons, project):
        self.gated = arm == "derived"
        eligible = [row for row in lessons if row["authority"] == "local" or project == "alder"]
        records = [
            {**row, "trigger": " ".join(row["triggers"]), "safe_step": " ".join(row["safe_path"])}
            for row in eligible
        ]
        super().__init__("bm25", records, None)
        self.cues = {row["id"]: derive(row) for row in eligible} if self.gated else {}
        self.event_text = ""

    def score(self, lesson, **kwargs):
        score = super().score(lesson, **kwargs)
        if not self.gated or score < 25:
            return score
        start = perf_counter()
        direct = any(engine._normalize_text(trigger) in kwargs["text"] for trigger in lesson["triggers"])
        scoped = any(engine._path_matches(pattern, path)
                     for pattern in lesson["scope"]["paths"] for path in kwargs["event_paths"])
        if not (direct or scoped or applies(self.event_text, self.cues[lesson["id"]])):
            score = 0
        self.retrieval_ms += (perf_counter() - start) * 1000
        return score


def synthetic_record(case, trigger):
    key, authority = case["id"], case["authority"]
    proof = {**evidence(), "id": f"evidence.fixture.{key}", "authority": authority,
             "session_id": f"synthetic-{key}", "situation": case["task"],
             "attempted_behavior": case.get("initial_mistake", "Used the prior behavior in the synthetic exercise."),
             "feedback": case["correction"],
             "corrected_behavior": case["correction"], "outcome": case["verification"]}
    lesson = v1_lesson(scope_type="repository")
    lesson.update(id=f"lesson.fixture.{key}", authority=authority, title=case["task"],
                  statement=case["correction"], triggers=[trigger],
                  safe_path=[case.get("safe_step", case["correction"])],
                  anti_pattern=[proof["attempted_behavior"]],
                  schema_version=engine.LESSON_SCHEMA_VERSION, version=engine.SKILL_VERSION,
                  delivery={"mode": "dynamic", "host": None, "path": None,
                            "instruction_path": "AGENTS.md" if authority == "project" else None,
                            "enforcement_target": None},
                  provenance=[{"evidence_id": proof["id"], "signal": proof["signal"]}])
    return lesson, proof


def fixture_distractor(case):
    return synthetic_record(case, DISTRACTOR_TRIGGERS[case["id"]])


def load(paths):
    frozen = json.loads(FIXTURE.read_text())
    cases = {case["id"]: case for case in frozen["cases"]}
    records = {key: fixture_distractor(cases[key]) for key in DISTRACTOR_TRIGGERS}
    for path in paths:
        captured = json.loads(path.read_text())
        suffix = "-check.json"
        if not path.name.endswith(suffix):
            raise ValueError(f"Expected a case capture receipt: {path.name}")
        key = path.name[:-len(suffix)]
        lesson, proof = captured["lesson"], captured["evidence"]
        if (key in records or not captured["structural_pass"] or not captured.get("native_valid")
                or lesson["authority"] != cases[key]["authority"]):
            raise ValueError(f"Unexpected or unsuccessful capture receipt: {path.name}")
        records[key] = lesson, proof
    if not DEVELOPMENT <= records.keys() or not (records.keys() - DEVELOPMENT - DISTRACTOR_TRIGGERS.keys()):
        raise ValueError("Provide both development captures and at least one successful held-out capture.")
    suites = {"development": [], "holdout": [], "controls": []}
    for key, case in cases.items():
        if key not in records:
            continue
        suite = ("controls" if key in DISTRACTOR_TRIGGERS else
                 "development" if key in DEVELOPMENT else "holdout")
        for kind, project, text, expected in case["replays"]:
            event_kind = "edit" if kind in {"symptom", "across-project"} else "prompt"
            suites[suite].append((f"{key}:{kind}", kind, project, event_kind, text, expected))
    for kind, project, text, expected in frozen["additional_replays"]:
        if set(expected) <= records.keys():
            suites["holdout"].append((f"additional:{len(suites['holdout'])}", kind, project,
                                      "prompt", text, expected))
    return records, suites


def seed(base, records):
    roots = {project: base / project for project in ("alder", "birch")}
    for root in roots.values():
        (root / ".git").mkdir(parents=True)
    home, data = base / "home", base / "data"
    home.mkdir()
    data.mkdir()
    engine.init_user_store(roots["alder"], home_dir=home)
    for authority in ("project", "local"):
        changes = [
            {"path": f".session-learning/{folder}/{record['id']}.json", "json": record}
            for lesson, proof in records.values() if lesson["authority"] == authority
            for folder, record in (("evidence", proof), ("lessons", lesson))
        ]
        engine.apply_manifest(roots["alder"], {"manifest_schema_version": 3,
                              "origin": "current_session", "changes": changes},
                              authority=authority, home_dir=home)
    config = home / ".agents/session-learning/config.json"
    config.parent.mkdir(parents=True, exist_ok=True)
    config.write_text(json.dumps({"schema_version": 1, "activity_audit_enabled": False,
                                  "python_path": sys.executable}))
    return roots, home, data


def replay(candidate, event, roots, home, data, session, keys):
    event_id, group, project, kind, text, expected = event
    payload = {"cwd": str(roots[project]), "session_id": session}
    if kind == "edit":
        payload.update(hook_event_name="PreToolUse", tool_name="Edit", tool_input={"description": text})
    else:
        payload.update(hook_event_name="UserPromptSubmit", prompt=text)
    candidate.event_text = text
    candidate.relevance = None
    candidate.retrieval_ms = 0
    with patch.object(engine, "_lesson_score", candidate.score):
        start = perf_counter()
        output = engine.handle_hook_event(payload, host="codex", home_dir=home, data_dir=data)
        elapsed = (perf_counter() - start) * 1000
    context = output.get("hookSpecificOutput", {}).get("additionalContext", "")
    emitted = {keys[match[2]]: len(line) for line in context.splitlines() if (match := LINE.match(line))}
    targets = set(expected)
    extra = emitted.keys() - targets
    assert len(emitted) <= engine.DEFAULT_CONFIG["max_lessons_per_event"]
    assert len(context) <= engine.DEFAULT_CONFIG["max_context_characters"]
    return dict(id=event_id, group=group, expected=expected, emitted=list(emitted),
                correct=len(targets & emitted.keys()), missed=len(targets - emitted.keys()),
                extra=len(extra), extra_chars=sum(emitted[key] for key in extra),
                distractors=sorted(extra & DISTRACTOR_TRIGGERS.keys()),
                retrieval_ms=candidate.retrieval_ms, hook_ms=elapsed)


def worker(arm):
    lessons = json.loads(Path(os.environ["DERIVED_CATALOG"]).read_text())
    candidate = DerivedCandidate(arm, lessons, os.environ["EVAL_PROJECT"])
    candidate.retrieval_ms = 0
    original = engine.handle_hook_event

    def wrapped(payload, **kwargs):
        candidate.event_text = payload.get("prompt") or "\n".join(engine._string_values(payload.get("tool_input")))
        return original(payload, **kwargs) or {"evaluationAbstained": True}

    with (patch.object(engine, "_lesson_score", candidate.score),
          patch.object(engine, "handle_hook_event", wrapped)):
        return engine.main()


def run(base, paths, repeats, measure_launcher):
    records, suites = load(paths)
    keys = {lesson["id"]: key for key, (lesson, _) in records.items()}
    lessons = [lesson for lesson, _ in records.values()]
    roots, home, data = seed(base, records)
    candidates = {arm: {project: DerivedCandidate(arm, lessons, project) for project in roots}
                  for arm in ARMS}
    results = {}
    for suite, events in suites.items():
        samples = {arm: [] for arm in ARMS}
        for repeat in range(repeats):
            for index, event in enumerate(events):
                for arm in (ARMS if (repeat + index) % 2 == 0 else ARMS[::-1]):
                    samples[arm].append(replay(candidates[arm][event[2]], event, roots, home, data,
                                               f"{suite}-{repeat}-{index}-{arm}", keys))
        results[suite] = {}
        for arm, rows in samples.items():
            first = rows[:len(events)]
            assert all(row["emitted"] == initial["emitted"]
                       for row, initial in zip(rows, first * repeats, strict=True))
            results[suite][arm] = dict(
                quality={**summarize(first), "distractor_emissions": sum(len(row["distractors"]) for row in first)},
                events=first, **{key: timing([row[key] for row in rows]) for key in ("retrieval_ms", "hook_ms")},
            )
            if suite == "controls":
                assert all(row["expected"] == row["emitted"] for row in first), first
    if measure_launcher:
        launcher = copy_launcher(base, "derived_applicability")
        catalog = base / "derived-catalog.json"
        catalog.write_text(json.dumps(lessons))
        node = shutil.which("node")
        if node is None:
            raise RuntimeError("Node is required for launcher timing")
        samples = {arm: [] for arm in ARMS}
        for repeat in range(3):
            for index, event in enumerate(suites["holdout"]):
                for arm in (ARMS if (repeat + index) % 2 == 0 else ARMS[::-1]):
                    elapsed, ids = timed_launcher(launcher, node, arm, event[2], roots, home, data, event,
                                                  f"launcher-{repeat}-{index}-{arm}", lesson_line=LINE,
                                                  extra_env={"DERIVED_CATALOG": str(catalog)})
                    assert [keys[key] for key in ids] == results["holdout"][arm]["events"][index]["emitted"]
                    samples[arm].append(elapsed)
        for arm, values in samples.items():
            results["holdout"][arm]["launcher_ms"] = timing(values)
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("captures", nargs="+", type=Path)
    parser.add_argument("--repeats", type=int, default=7)
    parser.add_argument("--launcher", action="store_true")
    args = parser.parse_args()
    if args.repeats < 1:
        parser.error("--repeats must be positive")
    with tempfile.TemporaryDirectory(prefix="derived-applicability.") as fixture_root:
        print(json.dumps(run(Path(fixture_root), args.captures, args.repeats, args.launcher), indent=2))
