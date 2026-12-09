"""Model-free calibration of missed and irrelevant shared-lesson retrieval."""
import json
from pathlib import Path
import re
import statistics
import sys
import tempfile
import time
import unittest
from unittest import mock

from test_session_learning_v2 import evidence, session_learning as engine, v1_lesson


FIXTURE = Path(__file__).with_name("evaluation") / "retrieval_hook_calibration.json"
CORPUS = json.loads(FIXTURE.read_text(encoding="utf-8"))
LESSON_LINE = re.compile(r"^- \[local:([^]]+)\]")
SAVED_SCORE = engine._lesson_score


def unordered_trigger_score(lesson, *, text, event_paths, tool_input, scoring_view=None):
    """Offline candidate. Keep the original matcher ahead of the fallback."""
    score = SAVED_SCORE(lesson, text=text, event_paths=event_paths, tool_input=tool_input,
                        scoring_view=scoring_view)
    if score or lesson.get("authority") != "local" or tool_input is not None:
        return score
    tokens = scoring_view[1] if scoring_view is not None else engine._tokens(text)
    for trigger in lesson["triggers"]:
        trigger_words = engine._tokens(trigger)
        if 3 <= len(trigger_words) <= 6 and trigger_words <= tokens:
            return 25
    return score


def prepare_store(base, lessons, rewritten):
    project, home, data = (base / name for name in ("project", "home", "data"))
    for directory in (project, home, data):
        directory.mkdir()
    (project / ".git").mkdir()
    engine.init_user_store(project, home_dir=home)
    proof = {**evidence(), "authority": "local"}
    changes = [{"path": f".session-learning/evidence/{proof['id']}.json", "json": proof}]
    ids = {}
    for key, fields in lessons.items():
        lesson = {
            **v1_lesson(scope_type="repository"), **fields, "authority": "local",
            "schema_version": engine.LESSON_SCHEMA_VERSION, "version": engine.SKILL_VERSION,
            "delivery": {"mode": "dynamic", "host": None, "path": None,
                         "instruction_path": None, "enforcement_target": None},
        }
        if rewritten:
            lesson["triggers"] = CORPUS["short_triggers"][key]
        ids[lesson["id"]] = key
        changes.append({"path": f".session-learning/lessons/{lesson['id']}.json", "json": lesson})
    engine.apply_manifest(project, {
        "manifest_schema_version": 3, "origin": "current_session", "changes": changes,
    }, authority="local", home_dir=home)
    config = home / ".agents/session-learning/config.json"
    config.parent.mkdir(parents=True)
    config.write_text('{"schema_version":1,"activity_audit_enabled":false}', encoding="utf-8")
    return project, home, data, ids


def replay(lessons, rewritten=False):
    with tempfile.TemporaryDirectory(prefix="recall.") as directory:
        project, home, data, ids = prepare_store(Path(directory), lessons, rewritten)
        rows = []
        for event in CORPUS["events"]:
            start = time.perf_counter()
            output = engine.handle_hook_event({
                "hook_event_name": "UserPromptSubmit", "cwd": str(project),
                "session_id": event["id"], "prompt": event["prompt"],
            }, host="codex", home_dir=home, data_dir=data)
            elapsed_ms = (time.perf_counter() - start) * 1000
            context = output.get("hookSpecificOutput", {}).get("additionalContext", "")
            expected = set(event["expected"])
            emitted = {}
            for line in context.splitlines():
                match = LESSON_LINE.match(line)
                if match:
                    emitted[ids[match.group(1)]] = len(line)
            rows.append({
                "id": event["id"], "group": event["group"], "expected": sorted(expected),
                "emitted": sorted(emitted), "missed": sorted(expected - emitted.keys()),
                "irrelevant": sorted(emitted.keys() - expected), "context_chars": len(context),
                "irrelevant_lesson_chars": sum(chars for key, chars in emitted.items() if key not in expected),
                "elapsed_ms": elapsed_ms,
            })
        return rows


def summarize(rows):
    targets = sum(len(row["expected"]) for row in rows)
    recovered = targets - sum(len(row["missed"]) for row in rows)
    irrelevant = sum(len(row["irrelevant"]) for row in rows)
    negatives = [row for row in rows if not row["expected"]]
    return {
        "expected_lessons": targets, "recalled_lessons": recovered,
        "missed_lessons": targets - recovered, "irrelevant_emissions": irrelevant,
        "prompts_with_irrelevant_guidance": sum(bool(row["irrelevant"]) for row in rows),
        "negative_prompts": len(negatives),
        "negative_prompts_with_guidance": sum(bool(row["emitted"]) for row in negatives),
        "irrelevant_lesson_chars": sum(row["irrelevant_lesson_chars"] for row in rows),
        "negative_context_chars": sum(row["context_chars"] for row in negatives),
        "total_context_chars": sum(row["context_chars"] for row in rows),
        "max_context_chars": max(row["context_chars"] for row in rows),
        "engine_median_ms": statistics.median(row["elapsed_ms"] for row in rows),
    }


def profile():
    output = {}
    for arm, lessons in CORPUS["lessons"].items():
        for variant in ("saved", "short", "unordered"):
            score = unordered_trigger_score if variant == "unordered" else SAVED_SCORE
            with mock.patch.object(engine, "_lesson_score", score):
                rows = replay(lessons, rewritten=variant == "short")
            output[f"{arm}_{variant}"] = {
                "all": summarize(rows),
                "groups": {group: summarize([row for row in rows if row["group"] == group])
                           for group in sorted({row["group"] for row in rows})},
                "events": rows,
            }
    return output


class RetrievalHookCalibrationTests(unittest.TestCase):
    def test_saved_lessons_reproduce_original_recall_and_obey_context_budget(self):
        result = profile()
        for arm, recalled in (("previous", 2), ("new", 1)):
            saved = result[f"{arm}_saved"]
            fallback = result[f"{arm}_unordered"]
            original = saved["groups"]["original"]
            self.assertEqual((4, recalled), (original["expected_lessons"], original["recalled_lessons"]))
            self.assertGreater(fallback["all"]["recalled_lessons"], saved["all"]["recalled_lessons"])
            for baseline, candidate in zip(saved["events"], fallback["events"], strict=True):
                with self.subTest(arm=arm, event=baseline["id"]):
                    self.assertLessEqual(set(candidate["irrelevant"]), set(baseline["irrelevant"]))
        for data in result.values():
            self.assertEqual(12, data["all"]["negative_prompts"])
            self.assertLessEqual(data["all"]["max_context_chars"], engine.DEFAULT_CONFIG["max_context_characters"])
            for row in data["events"]:
                self.assertLessEqual(len(row["emitted"]), engine.DEFAULT_CONFIG["max_lessons_per_event"])


if __name__ == "__main__":
    if sys.argv[1:] == ["--profile"]:
        print(json.dumps(profile(), indent=2))
    else:
        unittest.main()
