"""E00-a: clone-independent scoring of structured tool paths, not shell text."""
import copy
import json
import os
from pathlib import Path
import re
import tempfile
import unittest
from unittest import mock

from test_session_learning_v2 import session_learning as e, v1_lesson


class RetrievalPathNormalizationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(dir=os.environ.get("TMPDIR"))
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        self.home = self.base / "home"
        e.init_user_store(self.base, home_dir=self.home)
        self.calls = 0

    def seed(self, root, specs=None):
        root.mkdir(parents=True, exist_ok=True)
        specs = specs or {
            "scope": {"scope": {"type": "paths", "paths": ["src/widget.py"]}},
            "trigger": {"triggers": ["src widget"]},
            "operation": {"safe_path": ["src widget"]},
            "ancestor-trigger": {"triggers": ["orchid copper"]},
            "ancestor-operation": {"safe_path": ["orchid copper"]},
        }
        for authority in ("project", "local"):
            lessons = []
            for name, fields in specs.items():
                lesson = v1_lesson()
                lesson.update(id=f"lesson.{name}", authority=authority, title="Rule",
                              statement="Follow guidance.", scope={"type": "repository", "paths": []},
                              triggers=[], safe_path=[])
                lesson.update(copy.deepcopy(fields))
                lessons.append(lesson)
            store = e.store_path(root, authority=authority, home_dir=self.home)
            store.mkdir(parents=True, exist_ok=True)
            (store / "retrieval.json").write_bytes(e.render_retrieval_catalog(lessons))
        (root / ".session-learning/config.json").write_text(json.dumps({
            "schema_version": 1, "max_lessons_per_event": 20, "max_context_characters": 20000,
        }))
        return root

    def hook(self, root, tool_input, *, cwd=None, **fields):
        self.calls += 1
        data = self.base / f"data-{self.calls}"
        payload = dict(hook_event_name="PreToolUse", tool_name="Edit", cwd=str(cwd or root),
                       session_id=f"event-{self.calls}", tool_input=tool_input)
        payload.update(fields)
        before = copy.deepcopy(payload)
        output = e.handle_hook_event(payload, host="codex", data_dir=data, home_dir=self.home)
        self.assertEqual(before, payload, "normalization must not mutate host input")
        report = e._extensions().retrieval_diagnostics(
            e._extension_engine(), root, home=self.home, data_dir=data)
        self.assertEqual(1, report["observed_events"])
        scores = {v["identity"]: v["score"] for v in report["events"][0]["decisions"]}
        context = output.get("hookSpecificOutput", {}).get("additionalContext", "")
        selected = set(re.findall(r"\[((?:project|local):[^\]]+)\]", context))
        return scores, selected

    def expected(self, **values):
        return {f"{authority}:lesson.{name}": score for authority in ("project", "local")
                for name, score in values.items()}

    def test_relocated_copies_absolute_and_relative_have_identical_scores_and_selections(self):
        a = self.seed(self.base / "orchid copper" / "clone-a")
        b = self.seed(self.base / "violet silver" / "clone-b")
        expected = self.expected(scope=100, trigger=50, operation=25,
                                 **{"ancestor-trigger": 0, "ancestor-operation": 0})
        observed = []
        for root in (a, b):
            for path in (str(root / "src/widget.py"), "src/widget.py"):
                with self.subTest(root=root.name, absolute=Path(path).is_absolute()):
                    scores, selected = self.hook(root, {"file_path": path})
                    self.assertEqual(expected, scores)
                    self.assertEqual({identity for identity, score in expected.items() if score}, selected)
                    observed.append((scores, selected))
        self.assertTrue(all(value == observed[0] for value in observed))
        for authority in ("project", "local"):
            self.assertEqual((e.store_path(a, authority=authority, home_dir=self.home) / "retrieval.json").read_bytes(),
                             (e.store_path(b, authority=authority, home_dir=self.home) / "retrieval.json").read_bytes())

    def test_nested_event_cwd_not_interpreter_cwd(self):
        root = self.seed(self.base / "orchid copper" / "nested")
        cwd = root / "src/deep"
        cwd.mkdir(parents=True)
        absolute = self.hook(root, {"path": str(root / "src/widget.py")}, cwd=cwd)
        relative = self.hook(root, {"path": "../widget.py"}, cwd=cwd)
        self.assertEqual(absolute, relative)
        self.assertEqual(100, relative[0]["project:lesson.scope"])

    def test_nonexistent_in_project_path_is_normalized(self):
        root = self.seed(self.base / "orchid copper" / "nonexistent")
        self.assertFalse((root / "src/widget.py").exists())
        scores, _ = self.hook(root, {"file_path": str(root / "src/missing/../widget.py")})
        self.assertEqual(100, scores["project:lesson.scope"])
        self.assertEqual(0, scores["local:lesson.ancestor-trigger"])

    def test_similar_sibling_prefix_is_external_not_a_project_path(self):
        root = self.seed(self.base / "orchid copper" / "project")
        scores, _ = self.hook(root, {"file_path": str(root.with_name("project-sibling") / "src/widget.py")})
        self.assertEqual(0, scores["project:lesson.scope"])
        self.assertEqual(50, scores["project:lesson.ancestor-trigger"])
        self.assertEqual(25, scores["local:lesson.ancestor-operation"])

    def test_external_absolute_and_relative_keep_text_but_cannot_match_scope(self):
        root = self.seed(self.base / "orchid copper" / "project")
        for path in (str(root.parent / "outside/src/widget.py"), "../outside/src/widget.py"):
            with self.subTest(path=path):
                scores, selected = self.hook(root, {"file_path": path})
                self.assertEqual(0, scores["project:lesson.scope"])
                self.assertEqual(50, scores["project:lesson.trigger"])
                self.assertEqual(25, scores["local:lesson.operation"])
                self.assertNotIn("local:lesson.scope", selected)

    def test_relative_escape_cannot_become_fake_scope(self):
        root = self.seed(self.base / "project", {"escape": {
            "scope": {"type": "paths", "paths": ["../outside/**"]}}})
        scores, selected = self.hook(root, {"path": "../outside/item.py"})
        self.assertEqual(self.expected(escape=0), scores)
        self.assertEqual(set(), selected)

    def test_description_source_body_and_commands_are_not_rewritten_or_scope_paths(self):
        root = self.seed(self.base / "orchid copper" / "project")
        path = str(root / "src/widget.py")
        for key in ("description", "source", "command", "file_content", "file_body", "body", "profile"):
            with self.subTest(key=key):
                scores, _ = self.hook(root, {key: path})
                self.assertEqual(0, scores["project:lesson.scope"])
                self.assertEqual(50, scores["project:lesson.ancestor-trigger"])
                self.assertEqual(25, scores["local:lesson.ancestor-operation"])
        scores, _ = self.hook(root, {"command": f"cat {path}", "file_path": "unrelated.py"})
        self.assertEqual(0, scores["project:lesson.scope"])
        self.assertEqual(50, scores["project:lesson.ancestor-trigger"])

    def test_nested_collections_normalize_only_recognized_path_fields(self):
        root = self.seed(self.base / "orchid copper" / "project")
        for tool_input in (
            {"edits": [{"file_path": str(root / "src/widget.py")}]},
            {"paths": [str(root / "src/widget.py"), ["unrelated.py"]]},
            {"files": [{"path": str(root / "src/widget.py")}]},
            {"file_paths": [str(root / "src/widget.py")]},
        ):
            with self.subTest(tool_input=tool_input):
                scores, _ = self.hook(root, tool_input)
                self.assertEqual(100, scores["local:lesson.scope"])
                self.assertEqual(50, scores["project:lesson.trigger"])
                self.assertEqual(25, scores["local:lesson.operation"])
                self.assertEqual(0, scores["project:lesson.ancestor-trigger"])
        scores, _ = self.hook(root, {"paths": {"body": str(root / "src/widget.py")}})
        self.assertEqual(0, scores["project:lesson.scope"])
        self.assertEqual(50, scores["project:lesson.ancestor-trigger"])

    def test_backslash_relative_paths_share_existing_scope_normalization(self):
        root = self.seed(self.base / "project")
        self.assertEqual(self.hook(root, {"file_path": "src/widget.py"}),
                         self.hook(root, {"file_path": "src\\widget.py"}))

    def test_symlinks_resolve_targets_for_text_and_scope(self):
        root = self.seed(self.base / "orchid copper" / "project")
        (root / "src").mkdir()
        outside = root.parent / "outside"
        outside.mkdir()
        try:
            (root / "alias").symlink_to(root / "src", target_is_directory=True)
            (root / "escape").symlink_to(outside, target_is_directory=True)
            (outside / "back").symlink_to(root / "src", target_is_directory=True)
        except OSError as exc:
            self.skipTest(f"symlinks unavailable: {exc}")
        baseline = self.hook(root, {"path": str(root / "src/widget.py")})
        for path in (str(root / "alias/widget.py"), "alias/widget.py", str(outside / "back/widget.py")):
            self.assertEqual(baseline, self.hook(root, {"path": path}))
        for path in (str(root / "escape/widget.py"), "escape/widget.py"):
            scores, _ = self.hook(root, {"path": path})
            self.assertEqual(0, scores["project:lesson.scope"])

    def test_prompt_prose_remains_raw_even_with_structured_tool_input(self):
        root = self.seed(self.base / "orchid copper" / "project")
        scores, _ = self.hook(root, {"file_path": str(root / "src/widget.py")},
                              hook_event_name="UserPromptSubmit", prompt=str(root / "src/widget.py"))
        self.assertEqual(50, scores["project:lesson.ancestor-trigger"])
        self.assertEqual(0, scores["local:lesson.ancestor-operation"])

    def test_statement_title_overlap_uses_normalized_event_text(self):
        root = self.seed(self.base / "orchid copper" / "project", {"tie": {
            "triggers": ["widget"], "title": "orchid copper widget", "statement": "src"}})
        expected = self.expected(tie=52)
        self.assertEqual(expected, self.hook(root, {"file_path": str(root / "src/widget.py")})[0])
        self.assertEqual(expected, self.hook(root, {"file_path": "src/widget.py"})[0])

    def test_recognized_named_path_fields(self):
        root = self.seed(self.base / "orchid copper" / "project")
        for key in ("path", "paths", "file_path", "file_paths", "filepath", "filename",
                    "filenames", "file_name", "file_names", "FILE_PATH"):
            with self.subTest(key=key):
                scores, _ = self.hook(root, {key: str(root / "src/widget.py")})
                self.assertEqual(100, scores["project:lesson.scope"])
                self.assertEqual(0, scores["local:lesson.ancestor-trigger"])

    @unittest.skipIf(os.name == "nt", "foreign Windows spellings are a POSIX limit")
    def test_foreign_windows_absolute_paths_are_not_fake_project_paths(self):
        root = self.seed(self.base / "project", {"foreign": {
            "scope": {"type": "paths", "paths": ["**"]}, "triggers": ["orchid copper"]}})
        for value in (r"C:\orchid copper\src\widget.py", r"\\server\orchid copper\widget.py"):
            with self.subTest(value=value):
                scores, _ = self.hook(root, {"path": value})
                self.assertEqual(self.expected(foreign=50), scores)

    def test_one_prepared_view_is_shared_by_all_lessons_and_authorities(self):
        root = self.seed(self.base / "project")
        original = e._lesson_score
        views = []

        def score(*args, **kwargs):
            views.append(kwargs.get("scoring_view"))
            return original(*args, **kwargs)

        with mock.patch.object(e, "_event_scoring_view", wraps=e._event_scoring_view) as prepare, \
             mock.patch.object(e, "_lesson_score", side_effect=score):
            self.hook(root, {"file_path": str(root / "src/widget.py")})
        self.assertEqual(1, prepare.call_count)
        self.assertEqual(10, len(views))
        self.assertIsNotNone(views[0])
        self.assertTrue(all(view is views[0] for view in views))

    def test_direct_score_keeps_casefolded_operation_tokens(self):
        self.assertEqual(25, e._lesson_score(
            {"safe_path": ["strasse widget"]}, text="", event_paths=[],
            tool_input={"description": "Straße widget"}))

    def test_direct_lesson_score_call_contract_remains_available(self):
        lesson = {"scope": {"paths": ["src/**"]}, "triggers": ["src widget"],
                  "safe_path": ["src widget"], "title": "widget", "statement": ""}
        self.assertEqual(176, e._lesson_score(lesson, text="src/widget.py", event_paths=["src/widget.py"],
                                            tool_input={"path": "src/widget.py"}))


if __name__ == "__main__":
    unittest.main()
