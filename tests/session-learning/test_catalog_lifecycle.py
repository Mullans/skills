"""C02 characterization: explicit catalog lifecycle through real CLI processes.

No runtime behavior is added here; these contracts already pass at accepted C01b.
"""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from typing import Any, cast
from unittest import mock

from test_session_learning_v2 import SCRIPT, evidence, session_learning as e, v1_lesson


class CatalogLifecycleTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        self.root = self.base / "project"
        self.home = self.base / "home"
        self.data = self.base / "data"
        for path in (self.root, self.home, self.data):
            path.mkdir()
        self.env = {k: v for k, v in os.environ.items() if k not in (
            "PLUGIN_DATA", "CLAUDE_PLUGIN_DATA", "PLUGIN_ROOT", "CLAUDE_PLUGIN_ROOT")}
        self.env.update(HOME=str(self.home), USERPROFILE=str(self.home),
                        PYTHONDONTWRITEBYTECODE="1")

    def cli(self, command, authority="project", *, expected=0, payload=None) -> Any:
        args = [sys.executable, str(SCRIPT), command, "--root", str(self.root),
                "--home-dir", str(self.home), "--authority", authority]
        if command == "audit":
            args += ["--json", "--data-dir", str(self.data)]
        if command == "apply-manifest":
            args += ["-"]
        result = subprocess.run(args, input=json.dumps(payload) if payload else None,
                                cwd=self.root, env=self.env, capture_output=True,
                                text=True, encoding="utf-8", timeout=30)
        self.assertEqual(expected, result.returncode, result.stderr or result.stdout)
        return json.loads(result.stdout) if command == "audit" and result.stdout else result

    def seed(self, authority="project"):
        lesson = v1_lesson()
        lesson.update(schema_version=4, version=e.SKILL_VERSION, authority=authority)
        if authority == "local":
            e.init_user_store(self.root, home_dir=self.home)
            cast(dict[str, Any], lesson["delivery"])["instruction_path"] = None
        proof = evidence()
        proof["authority"] = authority
        self.cli("apply-manifest", authority, payload={
            "manifest_schema_version": 3, "origin": "current_session", "changes": [
                {"path": f".session-learning/{folder}/{record['id']}.json", "json": record}
                for folder, record in (("lessons", lesson), ("evidence", proof))]})
        return e.store_path(self.root, authority=authority, home_dir=self.home)

    def outputs(self, store):
        return {name: (store / name).read_bytes() for name in ("index.md", "retrieval.json")}

    def test_clone_loss_and_invalid_catalog_require_explicit_rebuild(self):
        store = self.seed()
        source = {p: p.read_bytes() for folder in ("lessons", "evidence")
                  for p in (store / folder).glob("*.json")}
        expected = self.outputs(store)
        for damage in (None, b"{invalid"):
            catalog = store / "retrieval.json"
            if damage is None:
                catalog.unlink()
            else:
                catalog.write_bytes(damage)
            report = self.cli("audit", expected=1)
            self.assertTrue(any("retrieval catalog" in x for x in report["validation_errors"]))
            self.assertEqual(damage, catalog.read_bytes() if catalog.exists() else None)
            self.cli("rebuild-index")
            self.assertEqual(expected, self.outputs(store))
            self.cli("rebuild-index")
            self.assertEqual(expected, self.outputs(store))
            self.assertEqual([], self.cli("audit")["validation_errors"])
        self.assertEqual(source, {p: p.read_bytes() for p in source})

    def test_formatted_stale_catalog_is_detected_by_audit_not_repaired(self):
        store = self.seed()
        before = self.outputs(store)
        lesson_path = next((store / "lessons").glob("*.json"))
        record = json.loads(lesson_path.read_text())
        record["statement"] += " Verify the generated artifacts."
        lesson_path.write_text(json.dumps(record), encoding="utf-8")
        report = self.cli("audit", expected=1)
        self.assertTrue(any("retrieval catalog is stale" in x for x in report["validation_errors"]))
        self.assertEqual(before, self.outputs(store))
        self.cli("rebuild-index")
        self.assertNotEqual(before["retrieval.json"], (store / "retrieval.json").read_bytes())
        self.assertEqual([], self.cli("audit")["validation_errors"])

    def test_malformed_source_rejection_preserves_outputs_and_is_not_full_audit(self):
        store = self.seed()
        before = self.outputs(store)
        lesson_path = next((store / "lessons").glob("*.json"))
        original = lesson_path.read_bytes()
        record = json.loads(original)
        record["statement"] = ["not a string"]
        lesson_path.write_text(json.dumps(record), encoding="utf-8")
        self.assertIn("statement", self.cli("rebuild-index", expected=1).stderr)
        self.assertEqual(before, self.outputs(store))
        lesson_path.write_bytes(original)
        next((store / "evidence").glob("*.json")).unlink()
        self.cli("rebuild-index")  # Structural acceptance does not certify evidence.
        self.assertTrue(self.cli("audit", expected=1)["validation_errors"])
        self.assertEqual(before, self.outputs(store))

    def test_cli_recovers_interrupted_outputs_before_rejecting_malformed_source(self):
        store = self.seed()
        before = self.outputs(store)
        index, catalog = store / "index.md", store / "retrieval.json"
        original_write = e._atomic_write_bytes

        def fail(path, content):
            if path == catalog or (path == index and content == before["index.md"]):
                raise PermissionError("injected write and rollback denial")
            return original_write(path, content)

        with mock.patch.object(e, "_atomic_write_bytes", side_effect=fail):
            with self.assertRaisesRegex(OSError, "recovery journal retained"):
                e.apply_file_transaction(self.root, {index: b"partial", catalog: b"unpublished"})
        self.assertTrue((store / ".transactions").exists())
        lesson_path = next((store / "lessons").glob("*.json"))
        record = json.loads(lesson_path.read_text())
        record["triggers"] = "not a list"
        lesson_path.write_text(json.dumps(record), encoding="utf-8")
        self.assertIn("triggers", self.cli("rebuild-index", expected=1).stderr)
        self.assertEqual(before, self.outputs(store))
        self.assertFalse((store / ".transactions").exists())

    def test_absent_local_partition_is_not_initialized_and_authorities_are_separate(self):
        local = e.store_path(self.root, authority="local", home_dir=self.home)
        self.assertFalse(local.exists())
        self.assertIn("init-user-store", self.cli("audit", "both", expected=1).stderr)
        self.assertFalse(local.exists())
        self.assertIn("init-user-store", self.cli("rebuild-index", "local", expected=1).stderr)
        self.assertFalse((local / "retrieval.json").exists())
        self.assertIn("no lesson records", self.cli("rebuild-index", expected=1).stderr)
        store = self.seed()
        before = self.outputs(store)
        local = self.seed("local")
        local_before = self.outputs(local)
        (local / "retrieval.json").unlink()
        self.cli("rebuild-index", "local")
        self.assertEqual(local_before, self.outputs(local))
        self.assertEqual(before, self.outputs(store))
        self.assertEqual([], self.cli("audit", "both")["validation_errors"])
        other_root = self.base / "another-project"
        other_root.mkdir()
        self.assertEqual(local, e.store_path(other_root, authority="local", home_dir=self.home))


if __name__ == "__main__":
    unittest.main()
