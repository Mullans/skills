"""Explicit rebuild validates normalized structure before rendering/publication."""

import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

from test_session_learning_v2 import session_learning as e, v1_lesson, REPO_ROOT, SCRIPT


class RebuildValidationTests(unittest.TestCase):
    def setUp(self):
        platform = "windows" if sys.platform == "win32" else "macos" if sys.platform == "darwin" else "linux"
        fixtures = REPO_ROOT / f"temp_{platform}_live_fixture"
        fixtures.mkdir(exist_ok=True)
        self.temp = tempfile.TemporaryDirectory(dir=fixtures)
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name) / "project"
        self.root.mkdir()
        self.home = Path(self.temp.name) / "home"
        # U01-c maintenance now requires explicit empty-user-store preparation.
        e.init_user_store(self.root, home_dir=self.home)

    def store(self, authority="project"):
        return e.store_path(self.root, authority=authority, home_dir=self.home)

    def record(self, authority="project", status="active"):
        record = e.upgrade_lesson_record(v1_lesson(), authority=authority)
        record["authority"] = authority
        record["status"] = status
        if authority == "local":
            record["delivery"]["instruction_path"] = None
        if status != "active":
            record["delivery"] = e._none_delivery()
        if status == "conflicted":
            record["conflict_targets"] = ["lesson.unavailable"]
            record["conflict_history"] = ["lesson.unavailable"]
        return record

    def write(self, record, authority="project"):
        path = self.store(authority) / "lessons" / f"{record['id']}.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(record), encoding="utf-8")
        return path

    def rebuild(self, authority="project"):
        return e.rebuild_index(self.root, authority=authority, home_dir=self.home)

    def outputs(self, authority="project"):
        return {name: path.read_bytes() if path.exists() else None
                for name in ("index.md", "retrieval.json")
                for path in [self.store(authority) / name]}

    def test_bad_statement_and_triggers_preserve_outputs_in_both_stores_all_statuses(self):
        for authority in ("project", "local"):
            for status in sorted(e.LESSON_STATUSES):
                for field, value in (("statement", 123), ("triggers", "not a list")):
                    with self.subTest(authority=authority, status=status, field=field):
                        record = self.record(authority, status)
                        self.write(record, authority)
                        self.rebuild(authority)
                        before = self.outputs(authority)
                        record[field] = value
                        self.write(record, authority)
                        with self.assertRaisesRegex(ValueError, field):
                            self.rebuild(authority)
                        self.assertEqual(before, self.outputs(authority))

    def test_last_invalid_record_rejects_before_any_render_or_publication(self):
        for authority in ("project", "local"):
            with self.subTest(authority=authority):
                self.write(self.record(authority), authority)
                bad = self.record(authority)
                bad.update(id="lesson.zzz-invalid", statement=123)
                self.write(bad, authority)
                with mock.patch.object(e, "render_index", side_effect=AssertionError("rendered early")), \
                        mock.patch.object(e, "render_retrieval_catalog", side_effect=AssertionError("rendered early")):
                    with self.assertRaisesRegex(ValueError, "lesson.zzz-invalid.*statement"):
                        self.rebuild(authority)
                self.assertEqual({"index.md": None, "retrieval.json": None}, self.outputs(authority))

    def test_supported_legacy_records_normalize_without_source_migration(self):
        for authority in ("project", "local"):
            for schema in (1, 2, 3, 4):
                with self.subTest(authority=authority, schema=schema):
                    record = self.record(authority)
                    record["schema_version"] = schema
                    if schema < 4:
                        record.pop("version")
                    if schema < 3:
                        for field in ("authority", "equivalence_key", "conflict_targets", "conflict_history"):
                            record.pop(field)
                    if schema == 1:
                        record.pop("delivery")
                        record["destination"] = {"type": "instruction", "host": "codex", "path": "AGENTS.md"}
                    path = self.write(record, authority)
                    before = path.read_bytes()
                    self.rebuild(authority)
                    first = self.outputs(authority)
                    self.rebuild(authority)
                    self.assertEqual(first, self.outputs(authority))
                    self.assertEqual(before, path.read_bytes())

    def test_missing_projections_evidence_and_relationship_targets_are_not_audit_errors(self):
        for delivery, kind in (({"mode": "dynamic", "instruction_path": "AGENTS.md"}, "guardrail"),
                               ({"mode": "static", "host": "codex", "path": "AGENTS.md"}, "guardrail"),
                               ({"mode": "workflow", "host": "codex", "path": ".agents/skills/missing/SKILL.md"}, "workflow"),
                               ({"mode": "automation", "enforcement_target": "missing.py"}, "invariant")):
            with self.subTest(delivery=delivery):
                record = self.record()
                record["kind"] = kind
                record["delivery"] = {**e._none_delivery(), **delivery}
                record["relationships"]["related"] = ["lesson.missing"]
                self.write(record)
                self.rebuild()
                self.assertIsNotNone(self.outputs()["index.md"])
                self.assertTrue(e.validate_store(self.root))
                self.assertFalse((self.root / "AGENTS.md").exists())

    def test_malformed_input_cli_errors_have_no_traceback_and_preserve_outputs(self):
        record = self.record()
        path = self.write(record)
        self.rebuild()
        before = self.outputs()
        malformed = [("{bad", "invalid JSON"), ("[]", "object"),
                     (json.dumps({**record, "schema_version": 999}), "newer than supported"),
                     (json.dumps({**record, "version": "999.0.0"}), "outside installed major"),
                     (json.dumps({**record, "statement": 123}), "statement"),
                     (json.dumps({**record, "triggers": "string"}), "triggers"),
                     (json.dumps({**record, "kind": []}), "kind"),
                     (json.dumps({**record, "conflict_targets": [{}]}), "conflict_targets")]
        for content, error in malformed:
            with self.subTest(error=error):
                path.write_text(content, encoding="utf-8")
                result = subprocess.run([sys.executable, str(SCRIPT), "rebuild-index", "--root", str(self.root),
                                         "--home-dir", str(self.home)], capture_output=True, text=True,
                                        env={**os.environ, "PYTHONIOENCODING": "utf-8"}, timeout=30)
                self.assertNotEqual(0, result.returncode)
                self.assertIn(error, result.stderr)
                self.assertNotIn("Traceback", result.stderr)
                self.assertEqual(before, self.outputs())

    def test_invalid_container_fields_return_validation_errors_not_type_errors(self):
        mutations = [{"kind": []}, {"status": {}}, {"authority": []},
                     {"scope": {"type": [], "paths": []}},
                     {"delivery": {**e._none_delivery(), "mode": []}},
                     {"delivery": {**e._none_delivery(), "host": {}}},
                     {"provenance": [{"evidence_id": "evidence.missing", "signal": []}]},
                     {"conflict_targets": [{}], "conflict_history": [[]]}]
        for mutation in mutations:
            with self.subTest(mutation=mutation):
                self.write({**self.record(), **mutation})
                with self.assertRaises(ValueError):
                    self.rebuild()
                self.assertEqual({"index.md": None, "retrieval.json": None}, self.outputs())

    def test_empty_store_keeps_existing_error(self):
        with self.assertRaisesRegex(ValueError, "cannot rebuild index: no lesson records exist"):
            self.rebuild()
        self.assertEqual({"index.md": None, "retrieval.json": None}, self.outputs())

    def test_invalid_legacy_structure_rejects_without_migrating_sources(self):
        for schema in (1, 2, 3):
            record = self.record()
            record.update(schema_version=schema, statement=123)
            record.pop("version")
            path = self.write(record)
            before = path.read_bytes()
            with self.assertRaisesRegex(ValueError, "statement"):
                self.rebuild()
            self.assertEqual(before, path.read_bytes())
            self.assertEqual({"index.md": None, "retrieval.json": None}, self.outputs())

    def test_legacy_destination_type_errors_preserve_sources_and_outputs_without_cli_tracebacks(self):
        for authority in ("project", "local"):
            for existing in (False, True):
                for destination_type in ([], {}, None, 123, True, 1.5):
                    with self.subTest(authority=authority, existing=existing, destination_type=destination_type):
                        self.write(self.record(authority), authority)
                        if existing:
                            self.rebuild(authority)
                        else:
                            for name in ("index.md", "retrieval.json"):
                                (self.store(authority) / name).unlink(missing_ok=True)
                        before = self.outputs(authority)
                        record = self.record(authority)
                        record["schema_version"] = 1
                        record.pop("delivery")
                        record["destination"] = {"type": destination_type}
                        path = self.write(record, authority)
                        source = path.read_bytes()
                        result = subprocess.run(
                            [sys.executable, str(SCRIPT), "rebuild-index", "--root", str(self.root),
                             "--home-dir", str(self.home), "--authority", authority],
                            capture_output=True, text=True, timeout=30,
                            env={**os.environ, "PYTHONIOENCODING": "utf-8"},
                        )
                        self.assertEqual(1, result.returncode)
                        self.assertIn("destination.type", result.stderr)
                        self.assertIn(str(path), result.stderr)
                        self.assertNotIn("Traceback", result.stderr)
                        self.assertEqual(before, self.outputs(authority))
                        self.assertEqual(source, path.read_bytes())
                        with self.assertRaisesRegex(ValueError, "destination.type") as error:
                            self.rebuild(authority)
                        self.assertIn(str(path), str(error.exception))
                        self.assertEqual(before, self.outputs(authority))
                        self.assertEqual(source, path.read_bytes())

    def test_legacy_destination_string_aliases_and_inactive_normalization_are_unchanged(self):
        for destination_type, mode in (("instruction", "dynamic"), ("index", "dynamic"),
                                       ("skill", "workflow"), ("automation", "automation"),
                                       ("none", "none"), ("unknown-legacy-string", "none")):
            with self.subTest(destination_type=destination_type):
                record = self.record()
                record.update(schema_version=1, destination={"type": destination_type})
                self.assertEqual(mode, e.upgrade_lesson_record(record, authority="project")["delivery"]["mode"])
        record.update(status="candidate", destination={"type": []})
        self.assertEqual(e._none_delivery(), e.upgrade_lesson_record(record, authority="project")["delivery"])

    def test_rebuild_recovers_interrupted_transaction_before_validation(self):
        self.write(self.record())
        self.rebuild()
        before = self.outputs()
        first = self.store() / "index.md"
        denied = self.store() / "retrieval.json"
        original = e._atomic_write_bytes
        def fail(path, content):
            if path == denied or (path == first and content == before["index.md"]):
                raise PermissionError("injected write and rollback denial")
            return original(path, content)
        with mock.patch.object(e, "_atomic_write_bytes", side_effect=fail):
            with self.assertRaisesRegex(OSError, "recovery journal retained"):
                e.apply_file_transaction(self.root, {first: b"partial", denied: b"not published"})
        self.assertTrue((self.store() / ".transactions").exists())
        record = self.record()
        record["statement"] = 123
        self.write(record)
        with self.assertRaisesRegex(ValueError, "statement"):
            self.rebuild()
        self.assertEqual(before, self.outputs())
        self.assertFalse((self.store() / ".transactions").exists())

    def test_rebuild_transaction_write_failure_rolls_back(self):
        record = self.record()
        self.write(record)
        self.rebuild()
        before = self.outputs()
        record["statement"] = "A valid changed statement."
        self.write(record)
        original = e._atomic_write_bytes
        catalog = self.store() / "retrieval.json"
        def fail(path, content):
            if path == catalog:
                raise PermissionError("injected catalog failure")
            return original(path, content)
        with mock.patch.object(e, "_atomic_write_bytes", side_effect=fail):
            with self.assertRaisesRegex(PermissionError, "injected catalog"):
                self.rebuild()
        self.assertEqual(before, self.outputs())
        self.assertFalse((self.store() / ".transactions").exists())
        self.rebuild()
        self.assertNotEqual(before, self.outputs())

    def test_frequent_hook_does_not_call_structural_rebuild_validation(self):
        self.write(self.record())
        self.rebuild()
        with mock.patch.object(e, "_validate_current_lesson_record", side_effect=AssertionError("hook validated")), \
                mock.patch.object(e, "rebuild_index", side_effect=AssertionError("hook rebuilt")):
            result = e.handle_hook_event({"session_id": "c01-hook", "cwd": str(self.root),
                                         "hook_event_name": "UserPromptSubmit", "prompt": "Update API schema"},
                                        host="codex", data_dir=self.root / ".hook-data", home_dir=self.home)
        self.assertIn("lesson.generated-files.001", result["hookSpecificOutput"]["additionalContext"])
