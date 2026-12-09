from __future__ import annotations

import importlib.util
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import io
import os
from pathlib import Path
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from unittest import mock


def find_repo_root(start: Path) -> Path:
    for parent in start.resolve().parents:
        if (parent / "plugins" / "mullans-productivity" / "skills").is_dir():
            return parent
    raise RuntimeError(f"Unable to find repository root from {start}")


REPO_ROOT = find_repo_root(Path(__file__))
SKILL_ROOT = REPO_ROOT / "plugins" / "mullans-productivity" / "skills" / "session-learning"
SCRIPT = SKILL_ROOT / "scripts" / "session_learning.py"
sys.dont_write_bytecode = True
SPEC = importlib.util.spec_from_file_location("session_learning_v2", SCRIPT)
if SPEC is None or SPEC.loader is None:
    raise RuntimeError(f"Unable to load {SCRIPT}")
session_learning = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(session_learning)


def usage() -> dict[str, object]:
    return {
        "eligible_sessions": 0,
        "confirmations": 0,
        "violations": 0,
        "repeat_corrections": 0,
        "last_eligible_at": None,
        "last_confirmed_at": None,
        "last_violated_at": None,
    }


def evidence() -> dict[str, object]:
    return {
        "schema_version": 2,
        "record_type": "evidence",
        "id": "evidence.20260827.generated-files.001",
        "authority": "project",
        "session_id": "session-2026-08-27",
        "signal": "explicit_user_correction",
        "situation": "An API response changed.",
        "attempted_behavior": "Edited generated clients directly.",
        "feedback": "The schema is the source of truth.",
        "corrected_behavior": "Updated the schema and regenerated clients.",
        "outcome": "Targeted tests passed.",
        "created_at": "2026-08-27T12:00:00Z",
    }


def v1_lesson(*, scope_type: str = "paths") -> dict[str, object]:
    paths = ["schemas/**", "src/generated/**"] if scope_type == "paths" else []
    return {
        "schema_version": 3,
        "record_type": "lesson",
        "id": "lesson.generated-files.001",
        "authority": "project",
        "equivalence_key": None,
        "conflict_targets": [],
        "conflict_history": [],
        "title": "Generated API clients",
        "statement": "Update the schema and regenerate clients; never edit generated output directly.",
        "kind": "guardrail",
        "status": "active",
        "scope": {"type": scope_type, "paths": paths},
        "triggers": ["generated clients", "API schema", "code generation"],
        "anti_pattern": ["direct edits to generated output"],
        "safe_path": ["update schema", "regenerate", "run targeted tests"],
        "exceptions": [],
        "delivery": {
            "mode": "static" if scope_type == "repository" else "dynamic",
            "host": "codex" if scope_type == "repository" else None,
            "path": "AGENTS.md" if scope_type == "repository" else None,
            "instruction_path": None if scope_type == "repository" else "AGENTS.md",
            "enforcement_target": None,
        },
        "provenance": [
            {
                "evidence_id": "evidence.20260827.generated-files.001",
                "signal": "explicit_user_correction",
            }
        ],
        "relationships": {"supersedes": [], "related": []},
        "usage": usage(),
        "timestamps": {
            "created_at": "2026-08-27T12:00:00Z",
            "updated_at": "2026-08-27T12:00:00Z",
        },
    }


class SessionLearningV2StorageTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name).resolve()
        self.store = self.root / ".session-learning"

    def tearDown(self) -> None:
        self.temp.cleanup()

    def write_record(self, folder: str, record: dict[str, object]) -> Path:
        target = self.store / folder / f"{record['id']}.json"
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
        return target

    def seed_v1(self, *, scope_type: str = "paths") -> Path:
        self.write_record("evidence", evidence())
        path = self.write_record("lessons", v1_lesson(scope_type=scope_type))
        content = "# Project\n\n"
        if scope_type == "repository":
            content += "<!-- session-learning:lesson.generated-files.001 -->\n- Update schemas first.\n"
        else:
            content += session_learning._instruction_pointer_block()
        (self.root / "AGENTS.md").write_text(content, encoding="utf-8")
        session_learning.rebuild_index(self.root)
        return path

    def test_current_schema_activation_is_idempotent(self) -> None:
        lesson_path = self.seed_v1()

        first = session_learning.activate_store(self.root, host="codex")
        second = session_learning.activate_store(self.root, host="codex")

        migrated = json.loads(lesson_path.read_text(encoding="utf-8"))
        self.assertEqual(3, migrated["schema_version"])
        self.assertNotIn("destination", migrated)
        self.assertEqual("dynamic", migrated["delivery"]["mode"])
        self.assertFalse(first["changed"])
        self.assertFalse(second["changed"])
        instructions = (self.root / "AGENTS.md").read_text(encoding="utf-8")
        self.assertIn("session-learning:index", instructions)
        self.assertEqual([], session_learning.validate_store(self.root))

    def test_retrospective_context_compacts_health_and_related_lessons(self) -> None:
        session_learning.init_user_store(self.root, home_dir=self.root)
        self.seed_v1()
        context = session_learning.retrospective_context(
            self.root, "API schema", home_dir=self.root, limit=1
        )
        self.assertTrue(context["can_author"], context["issues"])
        self.assertEqual(1, context["stores"]["project"]["lessons"])
        self.assertEqual(1, context["migration_candidates"]["total"])
        self.assertEqual(1, context["related_lessons"]["total"])
        self.assertFalse(context["related_lessons"]["truncated"])
        match = context["related_lessons"]["items"][0]
        self.assertEqual("lesson.generated-files.001", match["id"])
        self.assertNotIn("provenance", match)
        with self.assertRaisesRegex(ValueError, "limit must be between"):
            session_learning.retrospective_context(self.root, "API", limit=0)

    def test_retrospective_context_blocks_invalid_store(self) -> None:
        session_learning.init_user_store(self.root, home_dir=self.root)
        path = self.seed_v1()
        record = json.loads(path.read_text(encoding="utf-8"))
        record["schema_version"] = 999
        path.write_text(json.dumps(record), encoding="utf-8")

        context = session_learning.retrospective_context(
            self.root, "API schema", home_dir=self.root
        )
        self.assertFalse(context["can_author"])
        self.assertGreater(context["issues"]["total"], 0)
        self.assertFalse(context["related_lessons"]["evaluated"])

    def test_retrospective_context_distinguishes_read_only_user_store(self) -> None:
        with self.assertRaisesRegex(ValueError, "init-user-store"):
            session_learning.retrospective_context(self.root, "API schema", home_dir=self.root)
        session_learning.init_user_store(self.root, home_dir=self.root)
        store = session_learning.user_store_path(home_dir=self.root)
        transactions = store / ".transactions"
        transactions.mkdir()
        before = sorted(store.rglob("*"))
        access = os.access
        for blocked in (store, transactions):
            with self.subTest(blocked=blocked.name):
                def read_only(path, mode):
                    return False if path == blocked and mode & os.W_OK else access(path, mode)

                with mock.patch.object(os, "access", side_effect=read_only):
                    self.assertTrue(session_learning.user_store_ready(home_dir=self.root))
                    context = session_learning.retrospective_context(
                        self.root, "API schema", home_dir=self.root
                    )
                    self.assertFalse(context["can_author"])
                    self.assertFalse(context["related_lessons"]["evaluated"])
                    self.assertRegex(context["issues"]["items"][0], "initialized.*write access")
                    self.assertNotIn("init-user-store", context["issues"]["items"][0])
                    self.assertEqual([], session_learning.audit_store(
                        self.root, authority="local", home_dir=self.root)["validation_errors"])
        self.assertEqual(before, sorted(store.rglob("*")))
        self.assertTrue(session_learning.retrospective_context(
            self.root, "API schema", home_dir=self.root)["can_author"])

    def test_unmigrated_legacy_lessons_remain_searchable_and_hook_eligible(self) -> None:
        session_learning.init_user_store(self.root, home_dir=self.root)
        for schema in (1, 2):
            with self.subTest(schema=schema):
                path = self.seed_v1()
                record = json.loads(path.read_text(encoding="utf-8"))
                record["schema_version"] = schema
                for field in (
                    "authority", "equivalence_key", "conflict_targets", "conflict_history"
                ):
                    record.pop(field)
                if schema == 1:
                    record.pop("delivery")
                    record["destination"] = {
                        "type": "instruction", "host": "codex", "path": "AGENTS.md"
                    }
                path.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
                before = path.read_bytes()
                session_learning.rebuild_index(self.root)

                context = session_learning.retrospective_context(
                    self.root, "API schema", home_dir=self.root
                )
                self.assertTrue(context["can_author"])
                self.assertEqual(1, context["migration_candidates"]["total"])
                self.assertEqual("project", context["related_lessons"]["items"][0]["authority"])
                self.assertEqual([], session_learning.validate_store(self.root))
                catalog = self.store / "retrieval.json"
                if schema == 1:
                    catalog.unlink()
                else:
                    catalog.write_text("{obsolete-catalog", encoding="utf-8")
                result = session_learning.handle_hook_event(
                    {
                        "session_id": f"legacy-{schema}",
                        "cwd": str(self.root),
                        "hook_event_name": "UserPromptSubmit",
                        "prompt": "Update generated clients from the API schema",
                    },
                    host="codex", data_dir=self.root / f".hook-data-{schema}",
                    home_dir=self.root,
                )
                self.assertIn(
                    "project:lesson.generated-files.001",
                    result["hookSpecificOutput"]["additionalContext"],
                )
                self.assertEqual(before, path.read_bytes())

    def test_current_schema_062_lesson_requires_no_migration_and_remains_hook_eligible(self) -> None:
        session_learning.init_user_store(self.root, home_dir=self.root)
        path = self.seed_v1()
        record = json.loads(path.read_text(encoding="utf-8"))
        record.update({"schema_version": 4, "version": "0.6.2"})
        path.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
        session_learning.rebuild_index(self.root)

        context = session_learning.retrospective_context(
            self.root, "API schema", home_dir=self.root
        )
        self.assertTrue(context["can_author"])
        self.assertEqual(0, context["migration_candidates"]["total"])
        self.assertEqual("lesson.generated-files.001", context["related_lessons"]["items"][0]["id"])
        self.assertEqual([], session_learning.validate_store(self.root))
        result = session_learning.handle_hook_event(
            {
                "session_id": "unmigrated-062",
                "cwd": str(self.root),
                "hook_event_name": "UserPromptSubmit",
                "prompt": "Update generated clients from the API schema",
            },
            host="codex", data_dir=self.root / ".hook-data-062", home_dir=self.root,
        )
        self.assertIn(
            "project:lesson.generated-files.001",
            result["hookSpecificOutput"]["additionalContext"],
        )

    def test_legacy_local_authority_comes_from_its_store(self) -> None:
        self.seed_v1()
        home = self.root / "home"
        session_learning.init_user_store(self.root, home_dir=home)
        local_store = session_learning.store_path(
            self.root, authority="local", home_dir=home
        )
        (local_store / "lessons").mkdir(parents=True)
        (local_store / "evidence").mkdir()
        local_evidence = evidence()
        local_evidence.update({"schema_version": 1, "id": "evidence.local.001"})
        local_evidence.pop("authority")
        (local_store / "evidence" / "evidence.local.001.json").write_text(
            json.dumps(local_evidence), encoding="utf-8"
        )
        local_lesson = v1_lesson()
        local_lesson.update({
            "schema_version": 2,
            "id": "lesson.local.001",
            "provenance": [{
                "evidence_id": "evidence.local.001",
                "signal": "explicit_user_correction",
            }],
        })
        for field in ("authority", "equivalence_key", "conflict_targets", "conflict_history"):
            local_lesson.pop(field)
        local_lesson["delivery"]["instruction_path"] = None
        local_path = local_store / "lessons" / "lesson.local.001.json"
        local_path.write_text(json.dumps(local_lesson), encoding="utf-8")
        before = local_path.read_bytes()
        session_learning.rebuild_index(
            self.root, authority="local", home_dir=home
        )

        context = session_learning.retrospective_context(
            self.root, "API schema", home_dir=home
        )
        self.assertTrue(context["can_author"], context["issues"])
        self.assertEqual(
            {"project", "local"},
            {item["authority"] for item in context["related_lessons"]["items"]},
        )
        (local_store / "retrieval.json").unlink()
        result = session_learning.handle_hook_event(
            {
                "session_id": "legacy-local",
                "cwd": str(self.root),
                "hook_event_name": "UserPromptSubmit",
                "prompt": "Update generated clients from the API schema",
            },
            host="codex", data_dir=self.root / ".hook-data-local", home_dir=home,
        )
        self.assertIn(
            "local:lesson.local.001",
            result["hookSpecificOutput"]["additionalContext"],
        )
        self.assertEqual(before, local_path.read_bytes())

    def test_apply_manifest_reads_standard_input(self) -> None:
        target_root = self.root / "stdin-project"
        target_root.mkdir()
        manifest = {
            "manifest_schema_version": 2,
            "origin": "current_session",
            "changes": [
                {
                    "path": ".session-learning/evidence/evidence.20260827.generated-files.001.json",
                    "json": evidence(),
                },
                {
                    "path": ".session-learning/lessons/lesson.generated-files.001.json",
                    "json": v1_lesson(),
                },
            ],
        }
        result = subprocess.run(
            [sys.executable, str(SCRIPT), "apply-manifest", "-", "--root", str(target_root)],
            input=json.dumps(manifest), text=True, capture_output=True, check=False,
            timeout=15,
        )
        self.assertEqual(0, result.returncode, result.stderr)
        self.assertTrue(json.loads(result.stdout)["changed"])
        self.assertTrue(
            (
                target_root / ".session-learning" / "lessons"
                / "lesson.generated-files.001.json"
            ).is_file()
        )

    def test_activate_both_uses_claude_import_bridge_without_copying_lesson(self) -> None:
        self.seed_v1()

        session_learning.activate_store(self.root, host="both")

        agents = (self.root / "AGENTS.md").read_text(encoding="utf-8")
        claude = (self.root / "CLAUDE.md").read_text(encoding="utf-8")
        self.assertIn("session-learning:index", agents)
        self.assertEqual("@AGENTS.md\n", claude)
        self.assertNotIn("Update the schema", claude)

    def test_activation_preserves_existing_pointer_line_endings(self) -> None:
        self.seed_v1()
        pointer = self.root / "AGENTS.md"
        content = pointer.read_text(encoding="utf-8")
        for newline in ("\n", "\r\n"):
            with self.subTest(newline=repr(newline)):
                original = content.replace("\n", newline).encode("utf-8")
                pointer.write_bytes(original)
                result = session_learning.activate_store(self.root, host="codex")
                self.assertFalse(result["changed"])
                self.assertEqual(original, pointer.read_bytes())

    def test_activate_empty_repository_is_filesystem_neutral(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "AGENTS.md").write_text("# Existing instructions\n", encoding="utf-8")

            result = session_learning.activate_store(root, host="both")

            self.assertFalse(result["changed"])
            self.assertFalse((root / ".session-learning").exists())
            self.assertFalse((root / "CLAUDE.md").exists())

    def test_activate_auto_prefers_codex_identity_when_compatibility_variables_coexist(self) -> None:
        lesson_path = self.seed_v1()

        with mock.patch.dict(
            os.environ,
            {"PLUGIN_ROOT": "codex-root", "CLAUDE_PLUGIN_ROOT": "compat-root"},
            clear=False,
        ):
            session_learning.activate_store(self.root, host="auto")

        record = json.loads(lesson_path.read_text(encoding="utf-8"))
        self.assertEqual("AGENTS.md", record["delivery"]["instruction_path"])
        self.assertFalse((self.root / "CLAUDE.md").exists())

    def test_repository_wide_instruction_remains_static(self) -> None:
        lesson_path = self.seed_v1(scope_type="repository")

        session_learning.activate_store(self.root, host="codex")

        migrated = json.loads(lesson_path.read_text(encoding="utf-8"))
        self.assertEqual("static", migrated["delivery"]["mode"])
        self.assertEqual("codex", migrated["delivery"]["host"])
        self.assertEqual("AGENTS.md", migrated["delivery"]["path"])
        self.assertIn(
            "session-learning:lesson.generated-files.001",
            (self.root / "AGENTS.md").read_text(encoding="utf-8"),
        )

    def test_current_workflow_and_automation_delivery_modes_validate(self) -> None:
        self.write_record("evidence", evidence())
        workflow = v1_lesson()
        workflow["id"] = "lesson.generated-workflow.001"
        workflow["title"] = "Generated client workflow"
        workflow["kind"] = "workflow"
        workflow["delivery"] = {
            "mode": "workflow",
            "host": "codex",
            "path": ".agents/skills/generated-workflow/SKILL.md",
            "instruction_path": None,
            "enforcement_target": None,
        }
        automation = v1_lesson()
        automation["id"] = "lesson.generated-enforcement.001"
        automation["title"] = "Generated client enforcement"
        automation["kind"] = "invariant"
        automation["delivery"] = {
            "mode": "automation",
            "host": None,
            "path": None,
            "instruction_path": None,
            "enforcement_target": "tests/generated_check.py",
        }
        workflow_path = self.write_record("lessons", workflow)
        automation_path = self.write_record("lessons", automation)
        skill = self.root / ".agents" / "skills" / "generated-workflow" / "SKILL.md"
        skill.parent.mkdir(parents=True)
        skill.write_text(
            "---\nname: generated-workflow\ndescription: Regenerate clients.\n---\n"
            "<!-- session-learning:lesson.generated-workflow.001 -->\n",
            encoding="utf-8",
        )
        target = self.root / "tests" / "generated_check.py"
        target.parent.mkdir()
        target.write_text("# enforcement target\n", encoding="utf-8")

        session_learning.rebuild_index(self.root)

        migrated_workflow = json.loads(workflow_path.read_text(encoding="utf-8"))
        migrated_automation = json.loads(automation_path.read_text(encoding="utf-8"))
        self.assertEqual("workflow", migrated_workflow["delivery"]["mode"])
        self.assertEqual("automation", migrated_automation["delivery"]["mode"])
        self.assertEqual("tests/generated_check.py", migrated_automation["delivery"]["enforcement_target"])
        self.assertEqual([], session_learning.validate_store(self.root))

    def test_deactivate_retires_lesson_and_removes_static_projection(self) -> None:
        lesson_path = self.seed_v1(scope_type="repository")

        session_learning.deactivate_lesson(self.root, "lesson.generated-files.001")

        record = json.loads(lesson_path.read_text(encoding="utf-8"))
        self.assertEqual("retired", record["status"])
        self.assertEqual("none", record["delivery"]["mode"])
        self.assertNotIn(
            "session-learning:lesson.generated-files.001",
            (self.root / "AGENTS.md").read_text(encoding="utf-8"),
        )

    def test_missing_static_marker_is_reported_without_mutating_record(self) -> None:
        lesson_path = self.seed_v1(scope_type="repository")
        before = lesson_path.read_bytes()
        (self.root / "AGENTS.md").write_text("# Project\n", encoding="utf-8")

        report = session_learning.reconcile_delivery(self.root, host="codex", apply=False)

        self.assertEqual(before, lesson_path.read_bytes())
        self.assertEqual(["lesson.generated-files.001"], report["missing_static"])

    def test_transaction_restores_original_files_when_post_write_validation_fails(self) -> None:
        lesson_path = self.seed_v1()
        before_lesson = lesson_path.read_bytes()
        before_agents = (self.root / "AGENTS.md").read_bytes()

        with self.assertRaisesRegex(ValueError, "forced validation failure"):
            session_learning.apply_file_transaction(
                self.root,
                {
                    lesson_path: b"changed\n",
                    self.root / "AGENTS.md": b"changed instructions\n",
                },
                validator=lambda: ["forced validation failure"],
            )

        self.assertEqual(before_lesson, lesson_path.read_bytes())
        self.assertEqual(before_agents, (self.root / "AGENTS.md").read_bytes())
        self.assertFalse((self.store / ".transactions").exists())

    def test_recovery_restores_interrupted_transaction_snapshot(self) -> None:
        lesson_path = self.seed_v1()
        original = lesson_path.read_bytes()
        transaction = self.store / ".transactions" / "interrupted"
        transaction.mkdir(parents=True)
        (transaction / "0000.bak").write_bytes(original)
        (transaction / "journal.json").write_text(
            json.dumps(
                {
                    "transaction_schema_version": 1,
                    "files": [
                        {
                            "path": lesson_path.relative_to(self.root).as_posix(),
                            "existed": True,
                            "backup": "0000.bak",
                            "original_sha256": hashlib.sha256(original).hexdigest(),
                            "replacement_sha256": hashlib.sha256(b"partially written\n").hexdigest(),
                        }
                    ],
                }
            ),
            encoding="utf-8",
        )
        lesson_path.write_text("partially written\n", encoding="utf-8")

        recovered = session_learning.recover_transactions(self.root)

        self.assertEqual(1, recovered)
        self.assertEqual(original, lesson_path.read_bytes())
        self.assertFalse((self.store / ".transactions").exists())

    def test_recovery_discards_pre_journal_transaction_without_touching_files(self) -> None:
        lesson_path = self.seed_v1()
        original = lesson_path.read_bytes()
        transaction = self.store / ".transactions" / "snapshots-only"
        transaction.mkdir(parents=True)
        (transaction / "0000.bak").write_bytes(original)

        recovered = session_learning.recover_transactions(self.root)

        self.assertEqual(0, recovered)
        self.assertEqual(original, lesson_path.read_bytes())
        self.assertFalse((self.store / ".transactions").exists())

    def test_recovery_rejects_snapshot_hash_mismatch(self) -> None:
        lesson_path = self.seed_v1()
        transaction = self.store / ".transactions" / "corrupt"
        transaction.mkdir(parents=True)
        (transaction / "0000.bak").write_bytes(b"corrupt")
        (transaction / "journal.json").write_text(
            json.dumps(
                {
                    "transaction_schema_version": 1,
                    "files": [
                        {
                            "path": lesson_path.relative_to(self.root).as_posix(),
                            "existed": True,
                            "backup": "0000.bak",
                            "original_sha256": hashlib.sha256(b"different").hexdigest(),
                            "replacement_sha256": None,
                        }
                    ],
                }
            ),
            encoding="utf-8",
        )
        before = lesson_path.read_bytes()

        with self.assertRaisesRegex(ValueError, "backup hash mismatch"):
            session_learning.recover_transactions(self.root)

        self.assertEqual(before, lesson_path.read_bytes())

    def test_static_to_dynamic_round_trip_removes_rule_and_keeps_pointer(self) -> None:
        self.seed_v1(scope_type="repository")

        session_learning.set_delivery(
            self.root, "lesson.generated-files.001", "dynamic", host="codex"
        )

        content = (self.root / "AGENTS.md").read_text(encoding="utf-8")
        self.assertNotIn("session-learning:lesson.generated-files.001", content)
        self.assertIn("session-learning:index", content)
        self.assertEqual([], session_learning.validate_store(self.root))

    def test_apply_manifest_updates_records_and_index_in_one_transaction(self) -> None:
        lesson_path = self.seed_v1()
        record = json.loads(lesson_path.read_text(encoding="utf-8"))
        record["schema_version"] = 1
        record["destination"] = {
            "type": "instruction",
            "host": "codex",
            "path": "AGENTS.md",
        }
        record.pop("delivery")
        record.pop("authority")
        record.pop("equivalence_key")
        record.pop("conflict_targets")
        record.pop("conflict_history")
        lesson_path.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
        result = session_learning.apply_manifest(
            self.root,
            {
                "manifest_schema_version": 2,
                "origin": "current_session",
                "changes": [
                    {
                        "path": lesson_path.relative_to(self.root).as_posix(),
                        "lesson_patch": {
                            "expected_sha256": session_learning.canonical_record_sha256(record),
                            "intent": "replace_action",
                            "operations": [
                                {
                                    "op": "replace_statement",
                                    "value": "Change the schema, regenerate clients, and verify the generated diff.",
                                },
                                {"op": "replace_safe_path", "value": record["safe_path"]},
                            ],
                        },
                    }
                ],
            },
        )

        self.assertTrue(result["changed"])
        self.assertIn("verify the generated diff", (self.store / "index.md").read_text())
        updated = json.loads(lesson_path.read_text(encoding="utf-8"))
        self.assertEqual(
            session_learning.LESSON_SCHEMA_VERSION, updated["schema_version"]
        )
        self.assertEqual(session_learning.SKILL_VERSION, updated["version"])
        self.assertEqual("project", updated["authority"])
        self.assertEqual([], session_learning.validate_store(self.root))

    def test_new_lesson_is_written_before_optional_legacy_migration(self) -> None:
        legacy_path = self.seed_v1()
        evidence_path = (
            self.store / "evidence" / "evidence.20260827.generated-files.001.json"
        )
        legacy_evidence = json.loads(evidence_path.read_text(encoding="utf-8"))
        legacy_evidence["schema_version"] = 1
        legacy_evidence.pop("authority")
        evidence_path.write_text(
            json.dumps(legacy_evidence, indent=2) + "\n", encoding="utf-8"
        )
        legacy_before = legacy_path.read_bytes()
        legacy_evidence_before = evidence_path.read_bytes()
        new_lesson = v1_lesson()
        new_lesson["id"] = "lesson.current.001"

        result = session_learning.apply_manifest(
            self.root,
            {
                "manifest_schema_version": 2,
                "origin": "current_session",
                "changes": [
                    {
                        "path": ".session-learning/lessons/lesson.current.001.json",
                        "json": new_lesson,
                    }
                ],
            },
        )

        current_path = self.store / "lessons" / "lesson.current.001.json"
        current = json.loads(current_path.read_text(encoding="utf-8"))
        audit = session_learning.audit_store(self.root, authority="project")
        self.assertTrue(result["changed"])
        self.assertEqual(session_learning.LESSON_SCHEMA_VERSION, current["schema_version"])
        self.assertEqual(session_learning.SKILL_VERSION, current["version"])
        self.assertEqual(legacy_before, legacy_path.read_bytes())
        self.assertEqual(legacy_evidence_before, evidence_path.read_bytes())
        self.assertEqual(
            [
                {
                    "authority": "project",
                    "id": "lesson.generated-files.001",
                    "schema_version": 3,
                    "version": "legacy",
                }
            ],
            audit["migration_candidates"],
        )
        self.assertEqual([], audit["validation_errors"])
        catalog = json.loads((self.store / "retrieval.json").read_text(encoding="utf-8"))
        self.assertEqual(
            {"lesson.current.001", "lesson.generated-files.001"},
            {item["id"] for item in catalog["lessons"]},
        )

    def test_audit_reuses_one_record_loading_pass_for_validation(self) -> None:
        self.seed_v1()

        with mock.patch.object(
            session_learning,
            "_load_records",
            wraps=session_learning._load_records,
        ) as load_records:
            audit = session_learning.audit_store(self.root, authority="project")

        self.assertEqual([], audit["validation_errors"])
        self.assertEqual(3, load_records.call_count)

    def test_apply_manifest_with_identical_content_is_filesystem_neutral(self) -> None:
        lesson_path = self.seed_v1()
        record = json.loads(lesson_path.read_text(encoding="utf-8"))
        record = session_learning.upgrade_lesson_record(
            record, authority="project", host="codex"
        )
        lesson_path.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
        session_learning.rebuild_index(self.root)
        before_lesson = lesson_path.read_bytes()
        before_index = (self.store / "index.md").read_bytes()

        result = session_learning.apply_manifest(
            self.root,
            {
                "manifest_schema_version": 2,
                "origin": "current_session",
                "changes": [
                    {
                        "path": lesson_path.relative_to(self.root).as_posix(),
                        "lesson_patch": {
                            "expected_sha256": session_learning.canonical_record_sha256(record),
                            "intent": "replace_action",
                            "operations": [
                                {"op": "replace_statement", "value": record["statement"]},
                                {"op": "replace_safe_path", "value": record["safe_path"]},
                            ],
                        },
                    }
                ],
            },
        )

        self.assertFalse(result["changed"])
        self.assertEqual([], result["files"])
        self.assertEqual(before_lesson, lesson_path.read_bytes())
        self.assertEqual(before_index, (self.store / "index.md").read_bytes())
        self.assertFalse((self.store / ".transactions").exists())

    def test_apply_manifest_rejects_paths_outside_learning_surfaces(self) -> None:
        self.seed_v1()
        with self.assertRaisesRegex(ValueError, "unsupported transaction path"):
            session_learning.apply_manifest(
                self.root,
                {
                    "manifest_schema_version": 2,
                    "origin": "current_session",
                    "changes": [{"path": "src/app.py", "content": "changed"}],
                },
            )


class SessionLearningV2ContractTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        temp_root = Path(self.temp.name).resolve()
        self.root = temp_root / "project"
        self.root.mkdir()
        self.home = temp_root / "home"
        self.home.mkdir()

    def tearDown(self) -> None:
        self.temp.cleanup()

    @staticmethod
    def write_record(store: Path, folder: str, record: dict[str, object]) -> Path:
        path = store / folder / f"{record['id']}.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
        return path

    def seed_project(self) -> tuple[Path, dict[str, object]]:
        store = session_learning.store_path(self.root)
        self.write_record(store, "evidence", evidence())
        record = v1_lesson()
        path = self.write_record(store, "lessons", record)
        (self.root / "AGENTS.md").write_text(
            session_learning._instruction_pointer_block(), encoding="utf-8"
        )
        session_learning.rebuild_index(self.root)
        return path, record

    def test_local_authority_uses_shared_home_store_without_projection(self) -> None:
        session_learning.init_user_store(self.root, home_dir=self.home)
        local_evidence = evidence()
        local_evidence["id"] = "evidence.local.001"
        local_evidence["authority"] = "local"
        local_lesson = v1_lesson()
        local_lesson.update({
            "id": "lesson.local.001",
            "authority": "local",
            "provenance": [{"evidence_id": "evidence.local.001", "signal": "explicit_user_correction"}],
        })
        local_lesson["delivery"] = {
            "mode": "dynamic", "host": None, "path": None,
            "instruction_path": None, "enforcement_target": None,
        }

        result = session_learning.apply_manifest(
            self.root,
            {
                "manifest_schema_version": 2,
                "origin": "current_session",
                "changes": [
                    {"path": ".session-learning/evidence/evidence.local.001.json", "json": local_evidence},
                    {"path": ".session-learning/lessons/lesson.local.001.json", "json": local_lesson},
                ],
            },
            authority="local",
            home_dir=self.home,
        )

        expected = self.home / ".agents" / "learning" / "user"
        self.assertEqual(expected, session_learning.store_path(self.root, authority="local", home_dir=self.home))
        self.assertTrue(result["changed"])
        self.assertTrue((expected / "retrieval.json").is_file())
        self.assertFalse((self.root / "AGENTS.md").exists())
        persisted = "".join(path.read_text(encoding="utf-8") for path in expected.rglob("*.json"))
        self.assertNotIn(str(self.root), persisted)
        self.assertEqual([], session_learning.validate_store(self.root, authority="local", home_dir=self.home))

    def test_local_manifest_rejects_projection_paths(self) -> None:
        session_learning.init_user_store(self.root, home_dir=self.home)
        with self.assertRaisesRegex(ValueError, "local manifests accept only"):
            session_learning.apply_manifest(
                self.root,
                {
                    "manifest_schema_version": 2,
                    "origin": "maintenance",
                    "changes": [{"path": "AGENTS.md", "content": "unsafe"}],
                },
                authority="local",
                home_dir=self.home,
            )
        self.assertEqual({"ready.json"}, {p.name for p in session_learning.store_path(self.root, authority="local", home_dir=self.home).iterdir()})

    def test_dual_authority_retrieval_suppresses_only_explicit_equivalence(self) -> None:
        session_learning.init_user_store(self.root, home_dir=self.home)
        project_store = session_learning.store_path(self.root)
        project_evidence = evidence()
        project_lesson = v1_lesson()
        project_lesson["equivalence_key"] = "generated-client-source"
        self.write_record(project_store, "evidence", project_evidence)
        self.write_record(project_store, "lessons", project_lesson)
        (self.root / "AGENTS.md").write_text(
            session_learning._instruction_pointer_block(), encoding="utf-8"
        )
        session_learning.rebuild_index(self.root)

        local_store = session_learning.store_path(self.root, authority="local", home_dir=self.home)
        local_evidence = evidence()
        local_evidence.update({"id": "evidence.local.001", "authority": "local"})
        local_lesson = v1_lesson()
        local_lesson.update({
            "id": "lesson.local.001", "authority": "local",
            "equivalence_key": "generated-client-source",
            "provenance": [{"evidence_id": "evidence.local.001", "signal": "explicit_user_correction"}],
        })
        local_lesson["delivery"] = {
            "mode": "dynamic", "host": None, "path": None,
            "instruction_path": None, "enforcement_target": None,
        }
        self.write_record(local_store, "evidence", local_evidence)
        self.write_record(local_store, "lessons", local_lesson)
        session_learning.rebuild_index(self.root, authority="local", home_dir=self.home)

        result = session_learning.handle_hook_event(
            {
                "session_id": "dual-authority", "cwd": str(self.root),
                "hook_event_name": "UserPromptSubmit",
                "prompt": "Update generated clients from the API schema",
            },
            host="codex", data_dir=self.root / ".hook-data", home_dir=self.home,
        )
        context = result["hookSpecificOutput"]["additionalContext"]
        self.assertIn("project:lesson.generated-files.001", context)
        self.assertNotIn("local:lesson.local.001", context)

    def test_existing_lesson_requires_hash_guarded_patch(self) -> None:
        lesson_path, record = self.seed_project()
        manifest = {
            "manifest_schema_version": 2,
            "origin": "current_session",
            "changes": [{"path": lesson_path.relative_to(self.root).as_posix(), "json": record}],
        }
        with self.assertRaisesRegex(ValueError, "hash-guarded lesson_patch"):
            session_learning.apply_manifest(self.root, manifest)
        manifest["changes"][0] = {
            "path": lesson_path.relative_to(self.root).as_posix(),
            "lesson_patch": {
                "expected_sha256": "0" * 64,
                "intent": "replace_action",
                "operations": [{"op": "replace_statement", "value": "changed"}],
            },
        }
        with self.assertRaisesRegex(ValueError, "stale lesson patch"):
            session_learning.apply_manifest(self.root, manifest)

    def test_scope_disjointness_is_conservative(self) -> None:
        self.assertTrue(session_learning.scopes_proven_disjoint(
            {"type": "paths", "paths": ["src/auth/**"]},
            {"type": "paths", "paths": ["src/payments/**"]},
        ))
        self.assertFalse(session_learning.scopes_proven_disjoint(
            {"type": "paths", "paths": ["src/**"]},
            {"type": "paths", "paths": ["src/auth/**"]},
        ))
        self.assertFalse(session_learning.scopes_proven_disjoint(
            {"type": "paths", "paths": ["src/*.py"]},
            {"type": "paths", "paths": ["tests/*.py"]},
        ))

    def test_historical_and_mined_manifests_cannot_update_usage(self) -> None:
        lesson_path, record = self.seed_project()
        patch = {
            "expected_sha256": session_learning.canonical_record_sha256(record),
            "intent": "measure", "operations": [],
            "usage_update": {"eligible_sessions": 1, "last_eligible_at": "2026-09-09T00:00:00Z"},
        }
        with self.assertRaisesRegex(ValueError, "current_session"):
            session_learning.apply_manifest(
                self.root,
                {"manifest_schema_version": 2, "origin": "historical_mining", "changes": [
                    {"path": lesson_path.relative_to(self.root).as_posix(), "lesson_patch": patch}
                ]},
            )

        mined = evidence()
        mined.update({
            "signal": "recovery_pair",
            "behavior_delta": {"type": "replace", "before": [{"operation": "run_command", "strategy": "direct"}], "after": [{"operation": "run_command", "strategy": "targeted"}]},
            "source": {"host": "codex", "failure_event_id": "f", "repair_event_ids": ["r"], "verification_event_id": "v", "supporting_event_ids": [], "source_fingerprint": "1" * 64, "content_fingerprint": "2" * 64, "analyzer_version": "1"},
        })
        mined_fingerprint = session_learning._source_fingerprint(
            "codex", mined["session_id"], "f", "v"
        )
        mined["id"] = f"evidence.recovery.{mined_fingerprint[:20]}"
        with self.assertRaisesRegex(ValueError, "cannot accompany mined"):
            session_learning.apply_manifest(
                self.root,
                {"manifest_schema_version": 2, "origin": "current_session", "changes": [
                    {"path": lesson_path.relative_to(self.root).as_posix(), "lesson_patch": patch},
                    {"path": f".session-learning/evidence/{mined['id']}.json", "json": mined},
                ]},
            )

    def test_default_manifest_summary_reports_usage_without_record_body(self) -> None:
        lesson_path, record = self.seed_project()
        result = session_learning.apply_manifest(
            self.root,
            {"manifest_schema_version": 2, "origin": "current_session", "changes": [{
                "path": lesson_path.relative_to(self.root).as_posix(),
                "lesson_patch": {
                    "expected_sha256": session_learning.canonical_record_sha256(record),
                    "intent": "measure", "operations": [],
                    "usage_update": {
                        "eligible_sessions": 1,
                        "last_eligible_at": "2026-09-09T00:00:00Z",
                    },
                },
            }]},
        )
        self.assertEqual({"eligible_sessions": 1}, result["changes"][0]["usage_deltas"])
        self.assertNotIn("statement", json.dumps(result))
        self.assertEqual([], result["actionable_deferrals"])

    def test_catalog_overflow_rolls_back_record_update(self) -> None:
        lesson_path, record = self.seed_project()
        before = lesson_path.read_bytes()
        with mock.patch.object(session_learning, "MAX_RETRIEVAL_ENTRIES", 0):
            with self.assertRaisesRegex(ValueError, "retrieval catalog exceeds"):
                session_learning.apply_manifest(
                    self.root,
                    {"manifest_schema_version": 2, "origin": "current_session", "changes": [{
                        "path": lesson_path.relative_to(self.root).as_posix(),
                        "lesson_patch": {
                            "expected_sha256": session_learning.canonical_record_sha256(record),
                            "intent": "replace_action",
                            "operations": [
                                {"op": "replace_statement", "value": "Regenerate safely."},
                                {"op": "replace_safe_path", "value": record["safe_path"]},
                            ],
                        },
                    }]},
                )
        self.assertEqual(before, lesson_path.read_bytes())

    def test_concurrent_same_hash_writers_commit_once_and_reject_stale_writer(self) -> None:
        lesson_path, record = self.seed_project()
        manifest = {
            "manifest_schema_version": 2, "origin": "current_session", "changes": [{
                "path": lesson_path.relative_to(self.root).as_posix(),
                "lesson_patch": {
                    "expected_sha256": session_learning.canonical_record_sha256(record),
                    "intent": "replace_action",
                    "operations": [
                        {
                            "op": "replace_statement",
                            "value": "Update the schema, regenerate, then verify the diff.",
                        },
                        {"op": "replace_safe_path", "value": record["safe_path"]},
                    ],
                },
            }],
        }

        def write_once() -> str:
            try:
                session_learning.apply_manifest(self.root, manifest)
                return "committed"
            except ValueError as exc:
                return str(exc)

        with ThreadPoolExecutor(max_workers=2) as pool:
            outcomes = sorted(pool.map(lambda _: write_once(), range(2)))
        self.assertEqual(1, outcomes.count("committed"))
        self.assertEqual(1, sum("stale lesson patch" in item for item in outcomes))
        self.assertFalse(any(path.name.endswith(".lock") for path in self.root.rglob("*")))

    def test_catalog_with_outstanding_transaction_is_not_retrieved(self) -> None:
        self.seed_project()
        store = session_learning.store_path(self.root)
        transaction = store / ".transactions" / "pending"
        transaction.mkdir(parents=True)
        (transaction / "journal.json").write_text("{}", encoding="utf-8")
        result = session_learning.handle_hook_event(
            {
                "session_id": "pending-transaction", "cwd": str(self.root),
                "hook_event_name": "UserPromptSubmit",
                "prompt": "Update generated clients from the API schema",
            },
            host="codex", data_dir=self.root / ".hook-data", home_dir=self.home,
        )
        self.assertEqual({}, result)

    def test_shared_local_store_is_not_a_project_marker(self) -> None:
        session_learning.init_user_store(self.root, home_dir=self.home)
        nested = self.root / "packages" / "client"
        nested.mkdir(parents=True)
        self.assertIsNone(session_learning.find_learning_root(nested, home_dir=self.home))

    def seed_conflict(self, second_scope: str) -> tuple[Path, dict[str, object]]:
        store = session_learning.store_path(self.root)
        self.write_record(store, "evidence", evidence())
        first = v1_lesson()
        first.update({"id": "lesson.first.001", "scope": {"type": "paths", "paths": ["src/auth/**"]}})
        second = v1_lesson()
        second.update({
            "id": "lesson.second.001", "status": "conflicted",
            "scope": {"type": "paths", "paths": [second_scope]},
            "conflict_targets": ["lesson.first.001"],
            "conflict_history": ["lesson.first.001"],
        })
        second["delivery"] = {
            "mode": "none", "host": None, "path": None,
            "instruction_path": None, "enforcement_target": None,
        }
        self.write_record(store, "lessons", first)
        path = self.write_record(store, "lessons", second)
        (self.root / "AGENTS.md").write_text(
            session_learning._instruction_pointer_block(), encoding="utf-8"
        )
        session_learning.rebuild_index(self.root)
        return path, second

    def resolve_conflict_manifest(self, path: Path, record: dict[str, object]) -> dict[str, object]:
        return {
            "manifest_schema_version": 2, "origin": "current_session",
            "changes": [{
                "path": path.relative_to(self.root).as_posix(),
                "lesson_patch": {
                    "expected_sha256": session_learning.canonical_record_sha256(record),
                    "intent": "resolve_conflict",
                    "operations": [
                        {"op": "clear_conflict_targets"},
                        {"op": "set_status", "value": "active"},
                        {"op": "set_delivery", "value": {
                            "mode": "dynamic", "host": None, "path": None,
                            "instruction_path": "AGENTS.md", "enforcement_target": None,
                        }},
                    ],
                },
            }],
        }

    def test_conflict_can_activate_after_proven_scope_separation(self) -> None:
        path, record = self.seed_conflict("src/payments/**")
        session_learning.apply_manifest(self.root, self.resolve_conflict_manifest(path, record))
        updated = json.loads(path.read_text(encoding="utf-8"))
        self.assertEqual("active", updated["status"])
        self.assertEqual([], updated["conflict_targets"])
        self.assertEqual(["lesson.first.001"], updated["conflict_history"])

    def test_conflict_activation_rejects_nested_overlapping_scope(self) -> None:
        path, record = self.seed_conflict("src/auth/models/**")
        before = path.read_bytes()
        with self.assertRaisesRegex(ValueError, "unresolved conflict"):
            session_learning.apply_manifest(
                self.root, self.resolve_conflict_manifest(path, record)
            )
        self.assertEqual(before, path.read_bytes())

    def test_active_equivalence_key_is_unique_within_authority(self) -> None:
        _, first = self.seed_project()
        first_path = session_learning.store_path(self.root) / "lessons" / f"{first['id']}.json"
        first_patch = {
            "manifest_schema_version": 2, "origin": "current_session", "changes": [{
                "path": first_path.relative_to(self.root).as_posix(),
                "lesson_patch": {
                    "expected_sha256": session_learning.canonical_record_sha256(first),
                    "intent": "measure", "operations": [],
                    "usage_update": {"eligible_sessions": 1, "last_eligible_at": "2026-09-09T00:00:00Z"},
                    "equivalence_update": {"value": "same-guidance", "rationale": "Explicit reconciliation."},
                },
            }],
        }
        session_learning.apply_manifest(self.root, first_patch)
        second = v1_lesson()
        second.update({"id": "lesson.second.001", "equivalence_key": "same-guidance"})
        with self.assertRaisesRegex(ValueError, "duplicate active equivalence_key"):
            session_learning.apply_manifest(
                self.root,
                {"manifest_schema_version": 2, "origin": "current_session", "changes": [{
                    "path": ".session-learning/lessons/lesson.second.001.json", "json": second
                }]},
            )


class SessionLearningV2HookTests(SessionLearningV2StorageTests):
    def setUp(self) -> None:
        super().setUp()
        self.data_dir = self.root / ".hook-data"
        self.home_dir = self.root / ".home"
        self.seed_v1()

    def event(self, event_name: str, **values: object) -> dict[str, object]:
        payload: dict[str, object] = {
            "session_id": "session-a",
            "cwd": str(self.root),
            "hook_event_name": event_name,
        }
        payload.update(values)
        return payload

    def handle(self, event_name: str, *, host: str = "codex", **values: object) -> dict[str, object]:
        return session_learning.handle_hook_event(
            self.event(event_name, **values),
            host=host,
            data_dir=self.data_dir,
            home_dir=self.home_dir,
        )

    @staticmethod
    def context(result: dict[str, object]) -> str:
        output = result.get("hookSpecificOutput", {})
        if not isinstance(output, dict):
            return ""
        value = output.get("additionalContext", "")
        return value if isinstance(value, str) else ""

    def test_prompt_trigger_injects_only_active_matching_lesson(self) -> None:
        result = self.handle(
            "UserPromptSubmit", prompt="Please update the generated clients from the API schema."
        )

        self.assertIn("lesson.generated-files.001", self.context(result))
        self.assertIn("Update the schema and regenerate", self.context(result))

    def test_weak_lexical_match_and_irrelevant_prompt_do_not_inject(self) -> None:
        self.assertEqual({}, self.handle("UserPromptSubmit", prompt="Update the client meeting notes."))
        self.assertEqual({}, self.handle("UserPromptSubmit", prompt="Fix typography in the README."))

    def test_hook_errors_are_deduplicated_and_exposed_by_audit(self) -> None:
        retrieval = self.store / "retrieval.json"
        retrieval.write_text("{not-json", encoding="utf-8")
        prompt = "private prompt text that must never be persisted"

        self.assertEqual({}, self.handle("UserPromptSubmit", prompt=prompt))
        self.assertEqual({}, self.handle("UserPromptSubmit", prompt=prompt))

        error_dir = (
            self.home_dir
            / ".agents"
            / "session-learning"
            / "errors"
            / session_learning._project_hash(self.root)
        )
        reports = list(error_dir.glob("*.json"))
        self.assertEqual(1, len(reports))
        raw = reports[0].read_text(encoding="utf-8")
        report = json.loads(raw)
        self.assertEqual(2, report["occurrences"])
        self.assertEqual("invalid_catalog", report["category"])
        self.assertEqual("UserPromptSubmit", report["hook_event"])
        self.assertEqual(session_learning.SKILL_VERSION, report["skill_version"])
        self.assertEqual(".session-learning/retrieval.json", report["file"])
        self.assertNotIn(prompt, raw)

        audit = session_learning.audit_store(
            self.root, authority="project", home_dir=self.home_dir
        )
        self.assertEqual([report["fingerprint"]], [item["fingerprint"] for item in audit["hook_errors"]])

    def test_successful_hooks_create_no_error_reports(self) -> None:
        self.handle(
            "UserPromptSubmit", prompt="Update generated clients from the API schema"
        )
        error_root = self.home_dir / ".agents" / "session-learning" / "errors"
        self.assertFalse(error_root.exists())

    def test_error_report_identifies_a_relevant_legacy_lesson(self) -> None:
        lesson_path = self.store / "lessons" / "lesson.generated-files.001.json"
        session_learning._record_hook_error(
            session_learning.HookDataError(
                "invalid_record", "Lesson could not be loaded.", path=lesson_path
            ),
            payload=self.event("PreToolUse"),
            root=self.root,
            data_dir=self.data_dir,
            home=self.home_dir,
            operation="load_lesson",
        )

        error_dir = (
            self.home_dir
            / ".agents"
            / "session-learning"
            / "errors"
            / session_learning._project_hash(self.root)
        )
        report = json.loads(next(error_dir.glob("*.json")).read_text(encoding="utf-8"))
        self.assertEqual("legacy", report["lesson_version"])
        self.assertEqual(3, report["lesson_schema_version"])
        self.assertEqual(".session-learning/lessons/lesson.generated-files.001.json", report["file"])

    def test_pre_tool_path_match_injects_but_same_turn_does_not_repeat(self) -> None:
        first = self.handle("UserPromptSubmit", prompt="Work on generated clients")
        second = self.handle(
            "PreToolUse",
            tool_name="Edit",
            tool_input={"file_path": str(self.root / "src" / "generated" / "client.ts")},
        )

        self.assertIn("lesson.generated-files.001", self.context(first))
        self.assertEqual({}, second)

    def test_five_prompt_cooldown_reinjects_on_fifth_subsequent_prompt(self) -> None:
        query = "Update generated clients from the API schema"
        self.assertTrue(self.context(self.handle("UserPromptSubmit", prompt=query)))
        for _ in range(4):
            self.assertEqual({}, self.handle("UserPromptSubmit", prompt=query))
        self.assertTrue(self.context(self.handle("UserPromptSubmit", prompt=query)))

    def test_compaction_and_resume_restore_context_while_clear_resets_it(self) -> None:
        query = "Update generated clients from the API schema"
        self.handle("UserPromptSubmit", prompt=query)

        compact = self.handle("SessionStart", source="compact")
        resume = self.handle("SessionStart", source="resume")
        cleared = self.handle("SessionStart", source="clear")

        self.assertIn("lesson.generated-files.001", self.context(compact))
        self.assertIn("lesson.generated-files.001", self.context(resume))
        self.assertEqual({}, cleared)
        self.assertTrue(self.context(self.handle("UserPromptSubmit", prompt=query)))

    def test_project_config_overrides_personal_config(self) -> None:
        personal = self.home_dir / ".agents" / "session-learning" / "config.json"
        personal.parent.mkdir(parents=True)
        personal.write_text(
            json.dumps({"schema_version": 1, "retrieval_enabled": True}), encoding="utf-8"
        )
        project = self.store / "config.json"
        project.write_text(
            json.dumps({"schema_version": 1, "retrieval_enabled": False}), encoding="utf-8"
        )

        result = self.handle(
            "UserPromptSubmit", prompt="Update generated clients from the API schema"
        )

        self.assertEqual({}, result)

    def test_project_config_exposes_an_absolute_python_path(self) -> None:
        personal = self.home_dir / ".agents" / "session-learning" / "config.json"
        personal.parent.mkdir(parents=True)
        personal.write_text(
            json.dumps(
                {
                    "schema_version": 1,
                    "python_path": str(self.home_dir / "personal-python"),
                }
            ),
            encoding="utf-8",
        )
        configured = str(Path(sys.executable).resolve())
        (self.store / "config.json").write_text(
            json.dumps({"schema_version": 1, "python_path": configured}),
            encoding="utf-8",
        )

        config = session_learning._load_config(self.root, self.home_dir)

        self.assertEqual(configured, config["python_path"])

    def test_config_rejects_a_python_command_instead_of_an_executable_path(self) -> None:
        (self.store / "config.json").write_text(
            json.dumps(
                {
                    "schema_version": 1,
                    "python_path": f'{sys.executable} -c "print(1)"',
                }
            ),
            encoding="utf-8",
        )

        config = session_learning._load_config(self.root, self.home_dir)

        self.assertIsNone(config["python_path"])

    def test_static_projection_suppression_is_scoped_to_current_host_visibility(self) -> None:
        session_learning.set_delivery(
            self.root, "lesson.generated-files.001", "static", host="codex"
        )
        query = "Update generated clients from the API schema"

        codex = self.handle("UserPromptSubmit", host="codex", prompt=query)
        claude_without_bridge = self.handle("UserPromptSubmit", host="claude", prompt=query)
        (self.root / "CLAUDE.md").write_text("@AGENTS.md\n", encoding="utf-8")
        claude_with_bridge = session_learning.handle_hook_event(
            self.event("UserPromptSubmit", session_id="session-b", prompt=query),
            host="claude",
            data_dir=self.data_dir,
            home_dir=self.home_dir,
        )

        self.assertEqual({}, codex)
        self.assertIn("lesson.generated-files.001", self.context(claude_without_bridge))
        self.assertIn("projection", str(claude_without_bridge.get("systemMessage", "")))
        self.assertEqual({}, claude_with_bridge)

    def test_nested_static_projection_suppresses_only_when_instruction_is_applicable(self) -> None:
        lesson_path = self.store / "lessons" / "lesson.generated-files.001.json"
        record = json.loads(lesson_path.read_text(encoding="utf-8"))
        record["delivery"] = {
            "mode": "static",
            "host": "codex",
            "path": "backend/AGENTS.md",
            "instruction_path": None,
            "enforcement_target": None,
        }
        lesson_path.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
        nested = self.root / "backend"
        nested.mkdir()
        (nested / "AGENTS.md").write_text(
            "<!-- session-learning:lesson.generated-files.001 -->\n",
            encoding="utf-8",
        )
        session_learning.rebuild_index(self.root)
        query = "Update generated clients from the API schema"

        root_result = self.handle("UserPromptSubmit", prompt=query)
        nested_payload = self.event(
            "UserPromptSubmit",
            session_id="nested-session",
            cwd=str(nested),
            prompt=query,
        )
        nested_result = session_learning.handle_hook_event(
            nested_payload,
            host="codex",
            data_dir=self.data_dir,
            home_dir=self.home_dir,
        )

        self.assertIn("lesson.generated-files.001", self.context(root_result))
        self.assertEqual({}, nested_result)

    def test_projection_drift_diagnostic_is_once_per_session_and_never_mutates_lesson(self) -> None:
        session_learning.set_delivery(
            self.root, "lesson.generated-files.001", "static", host="codex"
        )
        lesson_path = self.store / "lessons" / "lesson.generated-files.001.json"
        before = lesson_path.read_bytes()
        (self.root / "AGENTS.md").write_text("# Missing marker\n", encoding="utf-8")

        first = self.handle(
            "UserPromptSubmit", prompt="Update generated clients from the API schema"
        )
        compact = self.handle("SessionStart", source="compact")

        self.assertIn("projection", str(first.get("systemMessage", "")))
        self.assertNotIn("systemMessage", compact)
        self.assertEqual(before, lesson_path.read_bytes())

    def test_concurrent_same_session_events_deliver_a_lesson_once(self) -> None:
        payload = self.event(
            "PreToolUse",
            tool_name="Edit",
            tool_input={"file_path": str(self.root / "src" / "generated" / "client.ts")},
        )

        def invoke(_: int) -> dict[str, object]:
            return session_learning.handle_hook_event(
                payload,
                host="codex",
                data_dir=self.data_dir,
                home_dir=self.home_dir,
            )

        with ThreadPoolExecutor(max_workers=8) as executor:
            results = list(executor.map(invoke, range(8)))

        delivered = [result for result in results if self.context(result)]
        self.assertEqual(1, len(delivered))
        self.assertFalse(list(self.data_dir.glob("*.lock")))

    def test_state_is_project_and_session_scoped_and_retains_no_event_text(self) -> None:
        secret_prompt = "Update generated clients using secret phrase ALBATROSS"
        self.handle("UserPromptSubmit", prompt=secret_prompt)
        session_learning.handle_hook_event(
            self.event(
                "UserPromptSubmit",
                session_id="session-b",
                prompt="Update generated clients from API schema",
            ),
            host="codex",
            data_dir=self.data_dir,
            home_dir=self.home_dir,
        )

        states = sorted(self.data_dir.glob("state-*.json"))
        self.assertEqual(2, len(states))
        serialized = "\n".join(path.read_text(encoding="utf-8") for path in states)
        self.assertNotIn("ALBATROSS", serialized)
        self.assertNotIn(str(self.root), serialized)
        self.assertTrue(all(json.loads(path.read_text())["state_schema_version"] == 1 for path in states))

    def test_session_end_removes_state_and_prunes_stale_state(self) -> None:
        self.handle("UserPromptSubmit", prompt="Update generated clients from API schema")
        self.assertTrue(list(self.data_dir.glob("state-*.json")))
        stale = self.data_dir / "state-stale-project-stale-session.json"
        stale.write_text(
            json.dumps(
                {
                    "state_schema_version": 1,
                    "prompt_sequence": 1,
                    "delivered": {},
                    "relevant": [],
                    "updated_at": "2020-01-01T00:00:00+00:00",
                }
            ),
            encoding="utf-8",
        )
        old = time.time() - (31 * 24 * 60 * 60)
        os.utime(stale, (old, old))

        result = self.handle("SessionEnd", reason="other")

        self.assertEqual({}, result)
        self.assertFalse(list(self.data_dir.glob("state-*.json")))

    def test_unknown_host_and_missing_store_fail_open(self) -> None:
        self.assertEqual(
            {},
            session_learning.handle_hook_event(
                self.event("UserPromptSubmit", prompt="generated clients"),
                host="other",
                data_dir=self.data_dir,
                home_dir=self.home_dir,
            ),
        )
        with tempfile.TemporaryDirectory() as empty_directory:
            empty = Path(empty_directory) / "nested"
            empty.mkdir(parents=True)
            payload = self.event("UserPromptSubmit", prompt="generated clients")
            payload["cwd"] = str(empty)
            self.assertEqual(
                {},
                session_learning.handle_hook_event(
                    payload,
                    host="codex",
                    data_dir=self.data_dir,
                    home_dir=self.home_dir,
                ),
            )

    def test_candidates_and_conflicts_are_never_injected(self) -> None:
        lesson_path = self.store / "lessons" / "lesson.generated-files.001.json"
        record = json.loads(lesson_path.read_text(encoding="utf-8"))
        for status in ("candidate", "conflicted"):
            record["status"] = status
            record["conflict_targets"] = (
                ["lesson.generated-files.001"] if status == "conflicted" else []
            )
            record["conflict_history"] = list(record["conflict_targets"])
            record["delivery"] = {
                "mode": "none",
                "host": None,
                "path": None,
                "instruction_path": None,
                "enforcement_target": None,
            }
            lesson_path.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
            session_learning.rebuild_index(self.root)
            self.assertEqual(
                {},
                session_learning.handle_hook_event(
                    self.event(
                        "UserPromptSubmit",
                        session_id=f"session-{status}",
                        prompt="Update generated clients from API schema",
                    ),
                    host="codex",
                    data_dir=self.data_dir,
                    home_dir=self.home_dir,
                ),
            )

    def test_workflow_automation_and_none_delivery_modes_are_never_injected(self) -> None:
        lesson_path = self.store / "lessons" / "lesson.generated-files.001.json"
        base = json.loads(lesson_path.read_text(encoding="utf-8"))
        deliveries = {
            "workflow": {
                "mode": "workflow",
                "host": "codex",
                "path": ".agents/skills/generated-workflow/SKILL.md",
                "instruction_path": None,
                "enforcement_target": None,
            },
            "automation": {
                "mode": "automation",
                "host": None,
                "path": None,
                "instruction_path": None,
                "enforcement_target": "tests/generated_check.py",
            },
            "none": {
                "mode": "none",
                "host": None,
                "path": None,
                "instruction_path": None,
                "enforcement_target": None,
            },
        }
        for mode, delivery in deliveries.items():
            record = dict(base)
            record["delivery"] = delivery
            record["kind"] = "workflow" if mode == "workflow" else "invariant"
            if mode == "none":
                record["status"] = "candidate"
            lesson_path.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
            session_learning.rebuild_index(self.root)
            result = session_learning.handle_hook_event(
                self.event(
                    "UserPromptSubmit",
                    session_id=f"delivery-{mode}",
                    prompt="Update generated clients from the API schema",
                ),
                host="codex",
                data_dir=self.data_dir,
                home_dir=self.home_dir,
            )
            self.assertEqual({}, result, mode)

    def test_windows_backslash_path_matches_normalized_scope(self) -> None:
        result = self.handle(
            "PreToolUse",
            tool_name="PowerShell",
            tool_input={"file_path": "src\\generated\\client.ts"},
        )

        self.assertIn("lesson.generated-files.001", self.context(result))

    def test_invalid_state_schema_is_discarded(self) -> None:
        state_path = session_learning._state_path(self.data_dir, self.root, "session-a")
        state_path.parent.mkdir(parents=True)
        state_path.write_text(
            json.dumps({"state_schema_version": 999, "prompt_sequence": 100}),
            encoding="utf-8",
        )

        result = self.handle(
            "UserPromptSubmit", prompt="Update generated clients from API schema"
        )

        self.assertIn("lesson.generated-files.001", self.context(result))
        self.assertEqual(1, json.loads(state_path.read_text())["prompt_sequence"])

    def test_context_limits_number_of_lessons_and_characters(self) -> None:
        for index in range(2, 7):
            record = json.loads(
                (self.store / "lessons" / "lesson.generated-files.001.json").read_text()
            )
            record["id"] = f"lesson.generated-files.{index:03d}"
            record["title"] = f"Generated client rule {index}"
            self.write_record("lessons", record)
        config = self.store / "config.json"
        config.write_text(
            json.dumps(
                {
                    "schema_version": 1,
                    "max_lessons_per_event": 2,
                    "max_context_characters": 600,
                }
            ),
            encoding="utf-8",
        )
        session_learning.rebuild_index(self.root)

        result = self.handle(
            "UserPromptSubmit", prompt="Update generated clients from API schema"
        )

        context = self.context(result)
        self.assertLessEqual(context.count("[lesson."), 2)
        self.assertLessEqual(len(context), 600)

    def test_warm_retrieval_with_500_lessons_stays_below_acceptance_budget(self) -> None:
        template = json.loads(
            (self.store / "lessons" / "lesson.generated-files.001.json").read_text()
        )
        for index in range(2, 501):
            record = dict(template)
            record["id"] = f"lesson.performance.{index:03d}"
            record["title"] = f"Unrelated performance lesson {index}"
            record["statement"] = f"Use unrelated operation {index}."
            record["triggers"] = [f"unique-trigger-{index}"]
            record["scope"] = {"type": "paths", "paths": [f"area-{index}/**"]}
            self.write_record("lessons", record)
        session_learning.rebuild_index(self.root)
        payload = self.event(
            "UserPromptSubmit", prompt="Update generated clients from API schema"
        )
        cold_started = time.perf_counter()
        session_learning.handle_hook_event(
            payload,
            host="codex",
            data_dir=self.data_dir,
            home_dir=self.home_dir,
        )
        cold_elapsed = time.perf_counter() - cold_started
        warm_samples: list[float] = []
        for index in range(20):
            payload["session_id"] = f"performance-session-{index}"
            started = time.perf_counter()
            session_learning.handle_hook_event(
                payload,
                host="codex",
                data_dir=self.data_dir,
                home_dir=self.home_dir,
            )
            warm_samples.append(time.perf_counter() - started)
        warm_p95 = sorted(warm_samples)[18]

        self.assertLess(cold_elapsed, 0.5)
        self.assertLess(warm_p95, 0.1)


class SessionLearningV2PackagingTests(unittest.TestCase):
    @staticmethod
    def seed_dynamic_project(project: Path, *, instruction_path: str) -> None:
        lessons = project / ".session-learning" / "lessons"
        lessons.mkdir(parents=True)
        record = v1_lesson()
        record["schema_version"] = 3
        record["delivery"] = {
            "mode": "dynamic",
            "host": None,
            "path": None,
            "instruction_path": instruction_path,
            "enforcement_target": None,
        }
        (lessons / f"{record['id']}.json").write_text(
            json.dumps(record), encoding="utf-8"
        )
        (project / instruction_path).write_text(
            session_learning._instruction_pointer_block(), encoding="utf-8"
        )
        session_learning.rebuild_index(project)

    def test_generated_host_hook_configs_are_current(self) -> None:
        result = subprocess.run(
            [
                sys.executable,
                str(REPO_ROOT / "tools" / "session-learning" / "generate_hooks.py"),
                "--root",
                str(REPO_ROOT),
            ],
            text=True,
            capture_output=True,
            check=False,
        )
        self.assertEqual(0, result.returncode, result.stdout + result.stderr)

    def test_readme_documents_user_configuration_before_development_notes(self) -> None:
        readme = (REPO_ROOT / "README.md").read_text(encoding="utf-8")
        user_notes, development_notes = readme.split("## Development Notes", maxsplit=1)

        self.assertIn("### Session Learning", user_notes)
        self.assertIn(".session-learning/config.json", user_notes)
        self.assertIn("~/.agents/session-learning/config.json", user_notes)
        self.assertIn("cooldown_user_prompts", user_notes)
        self.assertIn("python_path", user_notes)
        self.assertNotIn("python_path", development_notes)

    def test_shared_plugin_boundary_bundles_both_host_adapters(self) -> None:
        plugin_root = REPO_ROOT / "plugins" / "mullans-productivity"
        expected_events = {"UserPromptSubmit", "PreToolUse", "SessionStart", "SessionEnd"}
        hook_paths = {
            "codex": plugin_root / "hooks" / "codex.json",
            "claude": plugin_root / "hooks" / "claude.json",
        }
        for host, hook_path in hook_paths.items():
            config = json.loads(hook_path.read_text(encoding="utf-8"))
            self.assertEqual(expected_events, set(config["hooks"]))
            for event, groups in config["hooks"].items():
                for group in groups:
                    for hook in group["hooks"]:
                        expected_timeout = (3 if event == "SessionEnd" else 5) if host == "codex" else 2
                        self.assertEqual(expected_timeout, hook["timeout"])
        self.assertTrue((plugin_root / "bin" / "session-learning-hook.js").is_file())
        codex = json.loads(hook_paths["codex"].read_text(encoding="utf-8"))
        for groups in codex["hooks"].values():
            for group in groups:
                for hook in group["hooks"]:
                    self.assertNotIn("args", hook)
                    self.assertEqual(hook["command"], hook["commandWindows"])
        claude = json.loads(hook_paths["claude"].read_text(encoding="utf-8"))
        self.assertNotIn(
            "--warn-missing-python",
            claude["hooks"]["UserPromptSubmit"][0]["hooks"][0]["args"],
        )
        self.assertIn(
            "--warn-missing-python",
            claude["hooks"]["SessionStart"][0]["hooks"][0]["args"],
        )
        for groups in claude["hooks"].values():
            for group in groups:
                for hook in group["hooks"]:
                    self.assertEqual("node", hook["command"])
                    self.assertTrue(hook["args"][0].endswith("session-learning-hook.js"))





    def test_hook_command_fails_open_on_unexpected_runtime_error(self) -> None:
        stdin = io.StringIO(
            json.dumps(
                {
                    "session_id": "fail-open",
                    "cwd": str(REPO_ROOT),
                    "hook_event_name": "UserPromptSubmit",
                    "prompt": "test",
                }
            )
        )
        with tempfile.TemporaryDirectory() as directory:
            temporary = Path(directory)
            home_dir = temporary / "home"
            data_dir = temporary / "plugin-data"
            with (
                mock.patch.object(sys, "stdin", stdin),
                mock.patch.object(
                    session_learning,
                    "handle_hook_event",
                    side_effect=RuntimeError("unexpected retrieval failure"),
                ),
            ):
                result = session_learning.main(
                    [
                        "hook",
                        "--host",
                        "codex",
                        "--data-dir",
                        str(data_dir),
                        "--home-dir",
                        str(home_dir),
                    ]
                )

            self.assertEqual(0, result)
            error_dir = (
                home_dir
                / ".agents"
                / "session-learning"
                / "errors"
                / session_learning._project_hash(REPO_ROOT)
            )
            report = json.loads(
                next(error_dir.glob("*.json")).read_text(encoding="utf-8")
            )
            self.assertEqual("engine", report["category"])
            self.assertEqual("RuntimeError", report["exception_type"])
            self.assertEqual("UserPromptSubmit", report["hook_event"])
            self.assertEqual("hook_dispatch", report["operation"])

    def test_hook_command_reports_invalid_input_while_failing_open(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            temporary = Path(directory)
            home_dir = temporary / "home"
            data_dir = temporary / "plugin-data"
            with mock.patch.object(sys, "stdin", io.StringIO("{not-json")):
                result = session_learning.main(
                    [
                        "hook",
                        "--host",
                        "codex",
                        "--data-dir",
                        str(data_dir),
                        "--home-dir",
                        str(home_dir),
                    ]
                )

            self.assertEqual(0, result)
            error_dir = (
                home_dir
                / ".agents"
                / "session-learning"
                / "errors"
                / session_learning._project_hash(Path.cwd())
            )
            report = json.loads(
                next(error_dir.glob("*.json")).read_text(encoding="utf-8")
            )
            self.assertEqual("invalid_json", report["category"])
            self.assertEqual("JSONDecodeError", report["exception_type"])
            self.assertEqual("unknown", report["hook_event"])
            self.assertEqual("parse_hook_input", report["operation"])

    def test_claude_node_dispatcher_emits_model_visible_context(self) -> None:
        node = shutil.which("node")
        if node is None:
            self.skipTest("Node launcher unavailable")
        if not any(shutil.which(candidate) for candidate in ("py", "python3", "python")):
            self.skipTest("Python 3 launcher unavailable")
        with tempfile.TemporaryDirectory() as directory:
            temporary = Path(directory)
            project = temporary / "project"
            lessons = project / ".session-learning" / "lessons"
            lessons.mkdir(parents=True)
            record = v1_lesson()
            record["schema_version"] = 3
            record["delivery"] = {
                "mode": "dynamic",
                "host": None,
                "path": None,
                "instruction_path": "CLAUDE.md",
                "enforcement_target": None,
            }
            (lessons / f"{record['id']}.json").write_text(
                json.dumps(record), encoding="utf-8"
            )
            (project / "CLAUDE.md").write_text(
                session_learning._instruction_pointer_block(), encoding="utf-8"
            )
            session_learning.rebuild_index(project)
            env = os.environ.copy()
            env["CLAUDE_PLUGIN_DATA"] = str(temporary / "plugin data")
            env["PYTHONDONTWRITEBYTECODE"] = "1"
            payload = json.dumps(
                {
                    "session_id": "claude-dispatcher",
                    "cwd": str(project),
                    "hook_event_name": "UserPromptSubmit",
                    "prompt": "Update generated clients from the API schema",
                }
            )
            result = subprocess.run(
                [
                    node,
                    str(
                        REPO_ROOT
                        / "plugins"
                        / "mullans-productivity"
                        / "bin"
                        / "session-learning-hook.js"
                    ),
                    "--host",
                    "claude",
                ],
                input=payload,
                text=True,
                capture_output=True,
                env=env,
                check=False,
            )

        self.assertEqual(0, result.returncode, result.stdout + result.stderr)
        output = json.loads(result.stdout)
        self.assertIn(
            "lesson.generated-files.001",
            output["hookSpecificOutput"]["additionalContext"],
        )

    def test_claude_node_dispatcher_uses_project_configured_python_path(self) -> None:
        node = shutil.which("node")
        if node is None:
            self.skipTest("Node launcher unavailable")
        with tempfile.TemporaryDirectory() as directory:
            temporary = Path(directory)
            project = temporary / "project"
            self.seed_dynamic_project(project, instruction_path="CLAUDE.md")
            (project / ".session-learning" / "config.json").write_text(
                json.dumps(
                    {
                        "schema_version": 1,
                        "python_path": str(Path(sys.executable).resolve()),
                    }
                ),
                encoding="utf-8",
            )
            empty_path = temporary / "empty-path"
            empty_path.mkdir()
            env = os.environ.copy()
            env["PATH"] = str(empty_path)
            env["CLAUDE_PLUGIN_DATA"] = str(temporary / "plugin data")
            env["PYTHONDONTWRITEBYTECODE"] = "1"
            payload = json.dumps(
                {
                    "session_id": "configured-claude-python",
                    "cwd": str(project),
                    "hook_event_name": "UserPromptSubmit",
                    "prompt": "Update generated clients from the API schema",
                }
            )

            result = subprocess.run(
                [
                    node,
                    str(
                        REPO_ROOT
                        / "plugins"
                        / "mullans-productivity"
                        / "bin"
                        / "session-learning-hook.js"
                    ),
                    "--host",
                    "claude",
                ],
                input=payload,
                text=True,
                capture_output=True,
                env=env,
                cwd=project,
                check=False,
            )

        self.assertEqual(0, result.returncode, result.stdout + result.stderr)
        output = json.loads(result.stdout)
        self.assertIn(
            "lesson.generated-files.001",
            output["hookSpecificOutput"]["additionalContext"],
        )



    def test_shared_creation_guide_example_runs_through_the_cli(self) -> None:
        guide = SKILL_ROOT / "references" / "create-shared-lesson.md"
        content = guide.read_text(encoding="utf-8")
        lesson, evidence_record = (
            json.loads(block) for block in re.findall(r"```json\n(.*?)\n```", content, re.S)
        )
        with tempfile.TemporaryDirectory() as directory:
            scratch = Path(directory)
            root = scratch / "project"
            home = scratch / "home"
            root.mkdir()
            home.mkdir()
            session_learning.init_user_store(root, home_dir=home)
            for name, payload in (("lesson.json", lesson), ("evidence.json", evidence_record)):
                (scratch / name).write_text(json.dumps(payload), encoding="utf-8")
            commands = re.search(r"```text\n(.*?)\n```", content, re.S)
            self.assertIsNotNone(commands)
            receipts = []
            for line in commands.group(1).splitlines():
                executable, helper, *arguments = shlex.split(line)
                self.assertEqual(("python", "<helper>"), (executable, helper))
                result = subprocess.run(
                    [sys.executable, str(SCRIPT),
                     *(str(root) if arg == "<root>" else arg for arg in arguments),
                     "--home-dir", str(home)],
                    cwd=scratch, capture_output=True, text=True, timeout=20,
                )
                self.assertEqual(0, result.returncode, result.stderr)
                receipts.append(json.loads(result.stdout))
            self.assertEqual(2, len(receipts))
            self.assertEqual("both", receipts[-1]["authority"])
            self.assertEqual(1, receipts[-1]["authorities"]["local"]["total_lessons"])
            self.assertEqual(0, receipts[-1]["authorities"]["project"]["total_lessons"])
            user_store = session_learning.user_store_path(home_dir=home)
            stored = json.loads((user_store / "lessons" / (lesson["id"] + ".json")).read_text())
            self.assertEqual(evidence_record["id"], stored["provenance"][0]["evidence_id"])

    def test_runtime_skill_inventory_excludes_maintainer_files(self) -> None:
        skill = (
            REPO_ROOT
            / "plugins"
            / "mullans-productivity"
            / "skills"
            / "session-learning"
        )
        relative = {path.relative_to(skill).as_posix() for path in skill.rglob("*") if path.is_file()}
        self.assertFalse(any(path.startswith("tests/") for path in relative))
        self.assertNotIn("architecture.md", {Path(path).name for path in relative})
        for required in (
            "scripts/session_learning.py",
            "scripts/session_learning_history.py",
            "scripts/session_learning_migrate.py",
            "references/decision-policy.md",
            "references/history-mining.md",
            "references/authority-routing.md",
            "references/create-shared-lesson.md",
            "references/patch-authoring.md",
            "references/schema-compatibility.md",
        ):
            self.assertIn(required, relative)

    def test_skill_reference_links_resolve_within_installed_resources(self) -> None:
        skill = SKILL_ROOT / "SKILL.md"
        content = skill.read_text(encoding="utf-8")
        links = re.findall(r"\[[^]]+\]\((references/[^)]+\.md)\)", content)
        self.assertEqual(
            {
                "references/decision-policy.md",
                "references/history-mining.md",
                "references/authority-routing.md",
                "references/create-shared-lesson.md",
                "references/patch-authoring.md",
                "references/schema-compatibility.md",
                "references/reflection.md",
                "references/configuration-and-activity.md",
                "references/catalog-lifecycle.md",
                "references/draft-review.md",
            },
            set(links),
        )
        for link in links:
            self.assertTrue((SKILL_ROOT / link).is_file(), link)
        for document in SKILL_ROOT.rglob("*.md"):
            for target in re.findall(r"\[[^]]+\]\(([^)]+\.md)(?:#[^)]*)?\)", document.read_text(encoding="utf-8")):
                resolved = (document.parent / target).resolve()
                self.assertTrue(resolved.is_relative_to(SKILL_ROOT.resolve()), (document, target))
                self.assertTrue(resolved.is_file(), (document, target))

    def test_claude_marketplace_points_to_clean_shared_plugin_boundary(self) -> None:
        marketplace = json.loads(
            (REPO_ROOT / ".claude-plugin" / "marketplace.json").read_text(encoding="utf-8")
        )
        entry = next(item for item in marketplace["plugins"] if item["name"] == "mullans-skills")
        self.assertEqual("./plugins/mullans-productivity", entry["source"])

        plugin_root = REPO_ROOT / "plugins" / "mullans-productivity"
        self.assertTrue((plugin_root / ".claude-plugin" / "plugin.json").is_file())
        self.assertFalse((REPO_ROOT / ".claude-plugin" / "plugin.json").exists())
        self.assertFalse((REPO_ROOT / "hooks").exists())
        self.assertFalse((REPO_ROOT / "bin").exists())
        for maintainer_directory in ("docs", "tests", "tools"):
            self.assertFalse((plugin_root / maintainer_directory).exists())

    def test_host_manifests_select_distinct_hook_configs(self) -> None:
        plugin_root = REPO_ROOT / "plugins" / "mullans-productivity"
        codex = json.loads(
            (plugin_root / ".codex-plugin" / "plugin.json").read_text(encoding="utf-8")
        )
        claude = json.loads(
            (plugin_root / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8")
        )
        self.assertEqual("./hooks/codex.json", codex["hooks"])
        self.assertEqual("./hooks/claude.json", claude["hooks"])
        self.assertEqual("./skills/", codex["skills"])
        self.assertEqual(
            {
                "./skills/brainstorm",
                "./skills/mark2word",
                "./skills/session-learning",
            },
            set(claude["skills"]),
        )
        self.assertFalse((plugin_root / "hooks" / "hooks.json").exists())

    def test_manifests_match_skill_version(self) -> None:
        manifests = [
            REPO_ROOT
            / "plugins"
            / "mullans-productivity"
            / ".claude-plugin"
            / "plugin.json",
            REPO_ROOT / "plugins" / "mullans-productivity" / ".codex-plugin" / "plugin.json",
        ]
        for manifest in manifests:
            version = json.loads(manifest.read_text(encoding="utf-8"))["version"]
            self.assertEqual(session_learning.SKILL_VERSION, version)
        self.assertEqual("0.8.5", session_learning.SKILL_VERSION)

    def test_current_local_store_guidance_documents_explicit_shared_readiness(self) -> None:
        for relative in ('references/authority-routing.md', 'references/catalog-lifecycle.md',
                         'references/configuration-and-activity.md'):
            text = (SKILL_ROOT / relative).read_text()
            self.assertIn('~/.agents/learning/user', text, relative)
            self.assertIn('init-user-store', text, relative)
        text = (SKILL_ROOT / 'references/authority-routing.md').read_text()
        self.assertIn('ready.json', text)
        self.assertIn('old', text)
        self.assertNotIn('Hashed personal project store', text)
        self.assertNotIn('current local store remains project-hashed',
                         (SKILL_ROOT / 'references/configuration-and-activity.md').read_text())

    def test_cli_exposes_v2_commands(self) -> None:
        help_stream = io.StringIO()
        previous = sys.stdout
        try:
            sys.stdout = help_stream
            with self.assertRaises(SystemExit) as raised:
                session_learning._build_parser().parse_args(["--help"])
        finally:
            sys.stdout = previous
        self.assertEqual(0, raised.exception.code)
        help_text = help_stream.getvalue()
        for command in (
            "retrospective-context",
            "apply-manifest",
            "activate",
            "mine-history",
            "set-delivery",
            "deactivate",
            "reactivate",
            "reconcile-delivery",
            "hook",
        ):
            self.assertIn(command, help_text)
        self.assertNotIn("migrate-store", help_text)


if __name__ == "__main__":
    unittest.main()
