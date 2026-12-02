"""Local retrieval decision telemetry; no corpus or semantic-effectiveness assertions."""
from __future__ import annotations

from collections import Counter
import json
import multiprocessing
import os
from pathlib import Path
import stat
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

from test_session_learning_v2 import SCRIPT, session_learning as e, v1_lesson


def diagnostic_hook_writer(root, home, data, barrier, attempts, connection):
    """Spawn-importable worker: real hooks, real independent process/locks/files."""
    try:
        outputs = []
        with mock.patch.object(e, "_record_hook_error") as errors:
            for attempt in range(attempts):
                if barrier is not None:
                    barrier.wait(timeout=10)
                outputs.append(e.handle_hook_event({
                    "hook_event_name": "UserPromptSubmit", "cwd": str(root),
                    "session_id": f"worker-{os.getpid()}-{attempt}",
                    "prompt": "API schema SECRET_PROMPT",
                }, host="codex", data_dir=data, home_dir=home))
            connection.send((os.getpid(), outputs, errors.call_count))
    finally:
        connection.close()


class RetrievalDiagnosticsTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(dir=os.environ.get("TMPDIR"))
        self.root = Path(self.temp.name) / "private-project"
        self.root.mkdir()
        self.home = Path(self.temp.name) / "private-home"
        e.init_user_store(self.root, home_dir=self.home)
        self.data = Path(self.temp.name) / "host-data"
        self.ext = e._extensions()
        self.engine = e._extension_engine()
        self.seed()

    def tearDown(self):
        self.temp.cleanup()

    def seed(self, *, count=1, authority="project", static=False, equivalent=False):
        if authority == "local":
            e.init_user_store(self.root, home_dir=self.home)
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

    def test_summary_aggregates_omitted_decisions_across_valid_retained_events(self):
        self.seed(count=100)
        self.hook()
        self.hook()
        detailed = self.report(limit=1)
        summary = self.report(limit=0)
        self.assertEqual(160, summary.get("decisions_omitted"))
        self.assertEqual(160, detailed["decisions_omitted"])
        self.assertEqual(80, detailed["events"][0]["decisions_omitted"])
        self.assertEqual(2, summary["event_details_omitted"])
        self.assertNotIn("events", summary)
        self.assertEqual(200, sum(summary["decision_counts"].values()))
        activity = self.ext.activity(self.engine, self.root, home=self.home, data_dir=self.data)
        self.assertEqual(summary, activity["retrieval_diagnostics"])
        result = subprocess.run([sys.executable, str(SCRIPT), "retrieval-diagnostics", "--root", str(self.root),
                                 "--home-dir", str(self.home), "--data-dir", str(self.data), "--limit", "0"],
                                capture_output=True, text=True, timeout=10)
        self.assertEqual(0, result.returncode, result.stderr)
        self.assertEqual(summary, json.loads(result.stdout))

    def snapshot(self):
        return {p.relative_to(self.temp.name): (p.read_bytes() if p.is_file() else None,
                                               p.stat().st_mtime_ns)
                for p in Path(self.temp.name).rglob("*")}

    def test_summary_filters_invalid_and_expired_without_pruning_or_creation(self):
        self.seed(count=25)
        self.hook()
        path = next(self.data.glob("retrieval-*.jsonl"))
        valid = json.loads(path.read_text())
        expired = {**valid, "created_at": "2000-01-01T00:00:00+00:00"}
        invalid = {**valid, "decisions_omitted": 999}
        future = {**valid, "created_at": "9999-01-01T00:00:00+00:00"}
        path.write_text("\n".join(json.dumps(v) for v in (valid, expired, invalid, future)) + "\nnot json\n")
        previous = path.with_name(path.stem + "-previous.jsonl")
        previous.write_text(json.dumps(valid) + "\n")
        os.utime(previous, (1, 1))
        before = self.snapshot()
        summary, detailed = self.report(limit=0), self.report(limit=100)
        self.assertEqual(5, summary["decisions_omitted"])
        self.assertEqual(1, summary["observed_events"])
        self.assertEqual(2, summary["invalid_records_or_files"])
        self.assertEqual(summary["decisions_omitted"], detailed["decisions_omitted"])
        self.assertEqual(summary, self.ext.activity(self.engine, self.root, home=self.home,
                                                   data_dir=self.data)["retrieval_diagnostics"])
        missing = self.ext.retrieval_diagnostics(self.engine, self.root, home=self.home,
                                                data_dir=self.data / "absent", limit=0)
        self.assertEqual(0, missing["decisions_omitted"])
        self.assertFalse((self.data / "absent").exists())
        self.assertEqual(before, self.snapshot())

    def test_summary_omission_aggregate_obeys_tail_and_record_bounds(self):
        self.seed(count=25)
        self.hook()
        path = next(self.data.glob("retrieval-*.jsonl"))
        line = path.read_bytes()
        # Both segments exceed inspection tails but remain within writer size caps.
        # Reserve room for an oversized record while keeping segment size bounded.
        path.write_bytes(line * ((self.ext.MAX_DIAGNOSTIC_FILE_BYTES -
                                  self.ext.MAX_DIAGNOSTIC_EVENT_BYTES - 2) // len(line)))
        previous = path.with_name(path.stem + "-previous.jsonl")
        previous.write_bytes(path.read_bytes())
        with path.open("ab") as stream:
            stream.write(b"x" * (self.ext.MAX_DIAGNOSTIC_EVENT_BYTES + 1) + b"\n")
        before = self.snapshot()
        report = self.report(limit=0)
        self.assertTrue(report["tail_truncated"])
        self.assertLessEqual(report["bytes_read"], 2 * self.ext.MAX_DIAGNOSTIC_TAIL_BYTES)
        self.assertGreater(report["observed_events"], 0)
        self.assertEqual(1, report["invalid_records_or_files"])
        self.assertEqual(5 * report["observed_events"], report["decisions_omitted"])
        self.assertEqual(before, self.snapshot())

    def run_writers(self, roots, *, barrier=None, attempts=4):
        context = multiprocessing.get_context("spawn")
        processes, readers = [], []
        try:
            for root in roots:
                reader, writer = context.Pipe(duplex=False)
                process = context.Process(target=diagnostic_hook_writer,
                    args=(root, self.home, self.data, barrier, attempts, writer))
                processes.append(process)
                readers.append(reader)
                process.start()
                writer.close()
            results = []
            for reader, process in zip(readers, processes):
                self.assertTrue(reader.poll(30), "diagnostic worker timed out")
                results.append(reader.recv())
                process.join(timeout=10)
                self.assertEqual(0, process.exitcode)
            self.assertEqual(len(roots), len({result[0] for result in results}))
            return results
        finally:
            for process in processes:
                if process.is_alive():
                    process.terminate()
                    process.join(timeout=10)
                process.close()
            for reader in readers:
                reader.close()

    def test_spawn_writers_rotate_and_isolate_projects_in_shared_data_directory(self):
        first_root = self.root
        second_root = Path(self.temp.name) / "other-private-project"
        second_root.mkdir()
        expected = []
        for root, count in ((first_root, 30), (second_root, 31)):
            self.root = root
            self.seed(count=count)
            expected.append(self.hook())
            path = self.data / f"retrieval-{e.project_key(root)}.jsonl"
            value = json.loads(path.read_text())
            # Distinct host marker proves retained output is not only prefill.
            value["host"] = "claude"
            line = json.dumps(value, sort_keys=True, separators=(",", ":")).encode() + b"\n"
            path.write_bytes(line * (self.ext.MAX_DIAGNOSTIC_FILE_BYTES // len(line)))
        self.root = first_root
        context = multiprocessing.get_context("spawn")
        results = self.run_writers([first_root, first_root, second_root, second_root],
                                   barrier=context.Barrier(4))
        for index, (_, outputs, errors) in enumerate(results):
            self.assertEqual([expected[index // 2]] * 4, outputs)
            self.assertEqual(0, errors)
        before = self.snapshot()
        for root, count in ((first_root, 30), (second_root, 31)):
            files = list(self.data.glob(f"retrieval-{e.project_key(root)}*.jsonl"))
            self.assertEqual(2, len(files), "must actually rotate, not just append")
            for path in files:
                self.assertLessEqual(path.stat().st_size, self.ext.MAX_DIAGNOSTIC_FILE_BYTES)
                for line in path.read_bytes().splitlines():
                    self.assertLessEqual(len(line), self.ext.MAX_DIAGNOSTIC_EVENT_BYTES)
                    event = json.loads(line)
                    self.assertLessEqual(len(event["decisions"]), 20)
                    self.assertEqual(count, sum(event["counts"].values()))
                    self.assertEqual(count - 20, event["decisions_omitted"])
            report = self.ext.retrieval_diagnostics(self.engine, root, home=self.home,
                                                  data_dir=self.data, limit=100)
            self.assertEqual(0, report["invalid_records_or_files"])
            self.assertTrue(any(v["host"] == "codex" for v in report["events"]),
                            "retained child output required; prefill alone is vacuous")
            self.assertLessEqual(report["bytes_read"], 524288)
            self.assertEqual((count - 20) * report["observed_events"], report["decisions_omitted"])
            self.ext.activity(self.engine, root, home=self.home, data_dir=self.data)
        self.assertEqual(before, self.snapshot())
        self.assertFalse((self.data / "errors").exists())

    def test_spawn_writer_lock_timeout_is_fail_open_without_recursive_hook_errors(self):
        expected = self.hook()
        path = self.data / f"retrieval-{e.project_key(self.root)}.jsonl"
        before = {p: p.read_bytes() for p in self.data.glob("retrieval-*.jsonl")}
        # Parent holds the real measurement lock until the child has returned.
        with e._state_lock(path):
            results = self.run_writers([self.root], attempts=1)
        self.assertEqual([expected], results[0][1])
        self.assertEqual(0, results[0][2])
        self.assertEqual(before, {p: p.read_bytes() for p in self.data.glob("retrieval-*.jsonl")})
        self.assertFalse((self.data / "errors").exists())
        self.assertFalse((self.home / ".agents/session-learning/errors").exists())
        inspection_before = self.snapshot()
        self.assertEqual(1, self.report(limit=0)["observed_events"])
        self.assertEqual(inspection_before, self.snapshot())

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
