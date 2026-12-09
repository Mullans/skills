import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from test_session_learning_v2 import evidence, session_learning as engine, v1_lesson


class RetrievalPreviewTests(unittest.TestCase):
    def test_preview_recalls_two_rules_without_changing_default_or_scope(self):
        with TemporaryDirectory() as directory:
            base = Path(directory)
            project, other, home, data = (base / name for name in ("queue unread message restart", "other", "home", "data"))
            for folder in (project, other, home, data):
                folder.mkdir()
            engine.init_user_store(project, home_dir=home)
            for authority, key, title, rule, trigger, safe in (
                ("project", "queue", "Queue first unread message",
                 "Resume the queue at the first unread message after restart.",
                 "advance queue checkpoint", "Keep the first unread offset on restart."),
                ("local", "clock", "Monotonic retry intervals",
                 "Compute retry intervals from a monotonic source independent of the wall clock.",
                 "measure retry elapsed time", "Use a monotonic clock for retry timeouts."),
            ):
                proof = {**evidence(), "authority": authority}
                record = v1_lesson(scope_type="repository")
                record.update(id=f"lesson.preview.{key}", title=title, statement=rule,
                              authority=authority, triggers=[trigger], safe_path=[safe],
                              delivery={"mode": "dynamic", "host": None, "path": None,
                                        "instruction_path": "AGENTS.md" if authority == "project" else None,
                                        "enforcement_target": None})
                engine.apply_manifest(project, {"manifest_schema_version": 3, "origin": "current_session",
                    "changes": [
                        {"path": f".session-learning/evidence/{proof['id']}.json", "json": proof},
                        {"path": f".session-learning/lessons/{record['id']}.json", "json": record},
                    ]}, authority=authority, home_dir=home)
            config = home / ".agents/session-learning/config.json"
            config.parent.mkdir(parents=True, exist_ok=True)

            def recall(root, session, prompt):
                output = engine.handle_hook_event({"hook_event_name": "UserPromptSubmit", "cwd": str(root),
                    "session_id": session, "prompt": prompt}, host="codex", home_dir=home, data_dir=data)
                return output.get("hookSpecificOutput", {}).get("additionalContext", "")

            prompt = "Resume the first unread queue message after restart. Separately, fix retry intervals when the wall clock jumps."
            original = recall(project, "legacy", prompt)
            self.assertNotIn("lesson.preview.queue", original)
            self.assertNotIn("lesson.preview.clock", original)
            config.write_text(json.dumps({"schema_version": 1, "retrieval_ranking": "fusion"}))
            both = recall(project, "fusion", prompt)
            self.assertIn("lesson.preview.queue", both)
            self.assertIn("lesson.preview.clock", both)
            elsewhere = recall(other, "elsewhere", prompt)
            self.assertNotIn("lesson.preview.queue", elsewhere)
            self.assertIn("lesson.preview.clock", elsewhere)
            close_negative = recall(project, "negative", "Rename the queue restart checkpoint label in the dashboard.")
            self.assertNotIn("lesson.preview.queue", close_negative)

            for mode in ("lexical", "fusion"):
                with self.subTest(mode=mode):
                    config.write_text(json.dumps({"schema_version": 1, "retrieval_ranking": mode}))
                    outputs = []
                    for key, path in (("relative", "src/edit.py"), ("absolute", project / "src/edit.py")):
                        outputs.append(engine.handle_hook_event({
                            "hook_event_name": "PreToolUse", "cwd": str(project),
                            "session_id": f"{mode}-{key}", "tool_name": "Edit",
                            "tool_input": {"file_path": str(path)},
                        }, host="codex", home_dir=home, data_dir=data))
                    self.assertEqual(*outputs)
