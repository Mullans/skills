"""U01-c completion contracts, isolated fixture state only."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

from test_session_learning_v2 import session_learning as e, SCRIPT

x = e._extensions()


class ReadinessInterfaces(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        self.root, self.home = self.base / 'project', self.base / 'home'
        self.root.mkdir()
        self.home.mkdir()
        self.user = e.user_store_path(home_dir=self.home)

    def snapshot(self):
        return {p.relative_to(self.base).as_posix(): ('link', os.readlink(p)) if p.is_symlink()
                else ('file', p.read_bytes()) if p.is_file() else ('directory', None)
                for p in self.base.rglob('*')}

    def calls(self, authority):
        return {
            'audit': lambda: e.audit_store(self.root, authority=authority, home_dir=self.home),
            'validate': lambda: e.validate_store(self.root, authority=authority, home_dir=self.home),
            'search': lambda: e.search_lessons(self.root, 'private', include_all=True, authority=authority, home_dir=self.home),
            'reflection': lambda: x.reflection_context(e, self.root, authority=authority, home=self.home),
        }

    def assert_unavailable(self):
        before = self.snapshot()
        for authority in ('local', 'both'):
            for name, call in self.calls(authority).items():
                with self.subTest(authority=authority, interface=name):
                    with self.assertRaisesRegex(ValueError, 'init-user-store'):
                        call()
        for name, call in self.calls('project').items():
            with self.subTest(project_interface=name):
                call()
        for call in (lambda: x.canonical_revision(e, self.root, 'local', self.home),
                     lambda: x.store_revision(e, self.root, 'local', self.home),
                     lambda: e.retrospective_context(self.root, '', home_dir=self.home),
                     lambda: x.receipt_errors(e, self.root, 'local', self.home),
                     lambda: e.read_record(self.root, 'lesson.private', authority='local', home_dir=self.home),
                     lambda: e.rebuild_index(self.root, authority='local', home_dir=self.home),
                     lambda: e.apply_manifest(self.root, {'manifest_schema_version': 3, 'origin': 'current_session',
                         'changes': []}, authority='local', home_dir=self.home),
                     lambda: e.mine_history(self.root, home_dir=self.home)):
            with self.assertRaisesRegex(ValueError, 'init-user-store'):
                call()
        self.assertEqual(before, self.snapshot())

    def test_unready_explicit_reads_and_guards_refuse_without_exposing_records(self):
        self.assert_unavailable()
        (self.user / 'lessons').mkdir(parents=True)
        (self.user / 'lessons/lesson.private.json').write_text('PRIVATE UNREADY RECORD')
        for raw in (None, b'{', b'x' * 1025,
                    json.dumps({**e.USER_STORE_READY, 'extra': 1}).encode(),
                    json.dumps({**e.USER_STORE_READY, 'schema_version': True}).encode(),
                    json.dumps({**e.USER_STORE_READY, 'schema_version': 2}).encode()):
            with self.subTest(marker=raw):
                if raw is not None:
                    (self.user / 'ready.json').write_bytes(raw)
                self.assert_unavailable()

    def test_both_authority_schema_migration_refuses_before_project_writes(self):
        from test_session_learning_migrate import migration, lesson_v1, evidence_v1
        store = e.store_path(self.root)
        for folder, record in (('lessons', lesson_v1()), ('evidence', evidence_v1())):
            path = store / folder / (str(record['id']) + '.json')
            path.parent.mkdir(parents=True)
            path.write_text(json.dumps(record))
        (self.root / 'AGENTS.md').write_text('<!-- session-learning:lesson.schema-migration.001 -->\n- old projection\n')
        before = self.snapshot()
        with self.assertRaisesRegex(ValueError, 'init-user-store'):
            migration.migrate_store(self.root, authority='both', home_dir=self.home)
        self.assertEqual(before, self.snapshot())

    def test_local_lifecycle_reads_require_readiness_before_record_loading(self):
        for call in (lambda: e.deactivate_lesson(self.root, 'lesson.private', authority='local', home_dir=self.home),
                     lambda: e.reactivate_lesson(self.root, 'lesson.private', authority='local', home_dir=self.home),
                     lambda: e.set_delivery(self.root, 'lesson.private', 'dynamic', authority='local', home_dir=self.home)):
            with self.assertRaisesRegex(ValueError, 'init-user-store'):
                call()
        self.assertEqual([], list(self.home.iterdir()))

    def test_ready_marker_does_not_hide_invalid_canonical_folder_positions(self):
        e.init_user_store(self.root, home_dir=self.home)
        for folder in ('lessons', 'evidence', 'cases', 'receipts', '.transactions'):
            path = self.user / folder
            for kind in ('file', 'symlink'):
                with self.subTest(folder=folder, kind=kind):
                    if kind == 'file':
                        path.write_bytes(b'private invalid position')
                    else:
                        path.symlink_to(self.root, target_is_directory=True)
                    try:
                        self.assertFalse(e.user_store_ready(home_dir=self.home))
                        self.assert_unavailable()
                    finally:
                        path.unlink()

    def test_permission_denial_is_finite_fail_closed_not_a_traceback(self):
        e.init_user_store(self.root, home_dir=self.home)
        original = Path.is_symlink
        def denied(path):
            if path == self.user:
                raise PermissionError('fixture traversal denied')
            return original(path)
        with mock.patch.object(Path, 'is_symlink', denied):
            self.assertFalse(e.user_store_ready(home_dir=self.home))
            with self.assertRaisesRegex(ValueError, 'init-user-store'):
                e.audit_store(self.root, authority='local', home_dir=self.home)
        original_open = Path.open
        def denied_marker(path, *args, **kwargs):
            if path == self.user / 'ready.json':
                raise PermissionError('fixture marker denied')
            return original_open(path, *args, **kwargs)
        with mock.patch.object(Path, 'open', denied_marker):
            self.assertFalse(e.user_store_ready(home_dir=self.home))
            with self.assertRaisesRegex(ValueError, 'init-user-store'):
                e.audit_store(self.root, authority='local', home_dir=self.home)

    def test_actual_os_marker_permissions_when_effective(self):
        e.init_user_store(self.root, home_dir=self.home)
        marker = self.user / 'ready.json'
        marker.chmod(0)
        self.addCleanup(marker.chmod, 0o600)
        if os.access(marker, os.R_OK):
            self.skipTest('host privilege bypasses mode bits; deterministic permission test still executes')
        self.assertFalse(e.user_store_ready(home_dir=self.home))
        with self.assertRaisesRegex(ValueError, 'init-user-store'):
            e.audit_store(self.root, authority='local', home_dir=self.home)

    def test_ready_local_audit_is_self_contained_and_root_independent(self):
        from test_session_learning_v2 import evidence, v1_lesson
        e.init_user_store(self.root, home_dir=self.home)
        proof = {**evidence(), 'authority': 'local'}
        lesson = {**v1_lesson(scope_type='repository'), 'authority': 'local',
                  'delivery': {'mode': 'dynamic', 'host': None, 'path': None,
                               'instruction_path': None, 'enforcement_target': None}}
        e.apply_manifest(self.root, {'manifest_schema_version': 3, 'origin': 'current_session', 'changes': [
            {'path': '.session-learning/evidence/' + proof['id'] + '.json', 'json': proof},
            {'path': '.session-learning/lessons/' + lesson['id'] + '.json', 'json': lesson}]},
                         authority='local', home_dir=self.home)
        other = self.base / 'unrelated-project'
        other.mkdir()
        (e.store_path(other) / 'lessons').mkdir(parents=True)
        (e.store_path(other) / 'lessons/lesson.invalid.json').write_text('not valid project content')
        self.root.rmdir()
        before = self.snapshot()
        report = e.audit_store(other, authority='local', home_dir=self.home, data_dir=self.base / 'data')
        self.assertEqual(1, report['total_lessons'])
        self.assertEqual([], report['load_errors'] + report['validation_errors'])
        self.assertEqual([], e.validate_store(other, authority='local', home_dir=self.home))
        self.assertEqual(1, len(e.search_lessons(other, '', include_all=True, authority='local', home_dir=self.home)))
        self.assertEqual(before, self.snapshot())

    def test_canonical_ancestry_and_marker_symlinks_never_enable_readiness(self):
        e.init_user_store(self.root, home_dir=self.home)
        for name in ('marker', 'user', 'learning', 'agents'):
            with self.subTest(name=name):
                path = {'marker': self.user / 'ready.json', 'user': self.user,
                        'learning': self.user.parent, 'agents': self.user.parent.parent}[name]
                moved = self.base / ('moved-' + name)
                path.rename(moved)
                path.symlink_to(moved, target_is_directory=name != 'marker')
                try:
                    self.assertFalse(e.user_store_ready(home_dir=self.home))
                    self.assert_unavailable()
                finally:
                    path.unlink()
                    moved.rename(path)

    def test_actual_os_canonical_directory_permissions_when_effective(self):
        e.init_user_store(self.root, home_dir=self.home)
        directory = self.user / 'lessons'
        directory.mkdir()
        directory.chmod(0)
        self.addCleanup(directory.chmod, 0o700)
        if os.access(directory, os.R_OK | os.X_OK):
            self.skipTest('host privilege bypasses directory permissions')
        self.assertFalse(e.user_store_ready(home_dir=self.home))
        with self.assertRaisesRegex(ValueError, 'init-user-store'):
            e.audit_store(self.root, authority='local', home_dir=self.home)

    def test_unready_cli_errors_are_explicit_and_private(self):
        for command in ('audit', 'validate', 'search', 'reflection-context'):
            arguments = [command, 'private'] if command == 'search' else [command]
            result = subprocess.run([sys.executable, str(SCRIPT), *arguments, '--authority', 'both',
                '--root', str(self.root), '--home-dir', str(self.home)], capture_output=True, text=True, timeout=30)
            self.assertNotEqual(0, result.returncode, command)
            self.assertIn('init-user-store', result.stderr)
            self.assertNotIn('Traceback', result.stderr)
        self.assertEqual([], list(self.home.iterdir()))


class AcceptanceCompletion(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        self.a, self.b, self.home = [self.base / name for name in ('a', 'b', 'home')]
        for path in (self.a, self.b, self.home):
            path.mkdir()
        e.init_user_store(self.a, home_dir=self.home)
        self.user = e.user_store_path(home_dir=self.home)

    def prepare(self, root, suffix='a'):
        from test_session_learning_extensions import draft
        from test_session_learning_v2 import evidence
        x.configure(e, root, home=self.home, drafting=True)
        payload = draft(event='event-' + suffix)
        payload['target_authority'] = 'local'
        saved = x.save_draft(e, root, payload, home=self.home, data_dir=self.base / 'data')
        proof = {**evidence(), 'id': 'evidence.' + suffix, 'authority': 'local'}
        manifest = {'manifest_schema_version': 3, 'origin': 'current_session',
                    'changes': [{'path': '.session-learning/evidence/' + proof['id'] + '.json', 'json': proof}]}
        with mock.patch.object(x, 'complete_acceptance', side_effect=RuntimeError('fixture stop after preparation')):
            with self.assertRaisesRegex(RuntimeError, 'fixture stop'):
                x.accept_draft(e, root, saved['id'], saved['expected_sha256'], manifest, home=self.home,
                               data_dir=self.base / 'data')
        path = next((x.staging(e, root, self.home) / 'acceptance').glob('accept.*.json'))
        return path, json.loads(path.read_text()), saved

    def snapshot(self):
        return {p.relative_to(self.base).as_posix(): p.read_bytes()
                for p in self.base.rglob('*') if p.is_file()}

    def interrupt_shared_transaction(self):
        """Terminate an owned real transaction after writes, retaining backups."""
        from test_session_learning_v2 import evidence
        canonical = self.user / 'evidence/evidence.original.json'
        canonical.parent.mkdir(parents=True, exist_ok=True)
        canonical.write_text(json.dumps({**evidence(), 'id': 'evidence.original', 'authority': 'local'}))
        code = '''import importlib.util, os, pathlib, sys
spec = importlib.util.spec_from_file_location('identity_fixture_engine', sys.argv[1])
e = importlib.util.module_from_spec(spec)
spec.loader.exec_module(e)
root, home = map(pathlib.Path, sys.argv[2:])
store = e.store_path(root, authority='local', home_dir=home)
with e.writer_lock(root, authority='local', canonical_target=store):
    e.apply_file_transaction(store, {
        store / 'evidence/evidence.original.json': b'interrupted canonical bytes',
        store / 'evidence/evidence.orphan.json': b'interrupted orphan bytes',
        store / 'index.md': b'interrupted derived output',
    }, transaction_store=store, validator=lambda: os._exit(23))
'''
        result = subprocess.run([sys.executable, '-c', code, str(SCRIPT), str(self.a), str(self.home)],
                                capture_output=True, timeout=30)
        self.assertEqual(23, result.returncode, result.stderr)
        journal = next((self.user / '.transactions').glob('*/journal.json'))
        self.assertTrue(list(journal.parent.glob('*.bak')))
        self.assertTrue((self.user / 'evidence/evidence.orphan.json').exists())
        return journal

    def test_identity_complete_rejects_rewritten_operation_before_recovery(self):
        path, prepared, _ = self.prepare(self.a)
        prepared['manifest']['operation_id'] = 'accept.not-derived'
        path.unlink()
        path = path.with_name('accept.not-derived.json')
        path.write_text(json.dumps(prepared))
        self.interrupt_shared_transaction()
        before = self.snapshot()
        with self.assertRaisesRegex(ValueError, 'prepared|reprepare|handoff'):
            x.complete_acceptance(e, self.a, prepared, home=self.home)
        self.assertEqual(before, self.snapshot())

    def test_identity_recover_rejects_rewritten_operation_before_recovery(self):
        path, prepared, _ = self.prepare(self.a)
        prepared['manifest']['operation_id'] = 'accept.not-derived'
        path.unlink()
        path.with_name('accept.not-derived.json').write_text(json.dumps(prepared))
        self.interrupt_shared_transaction()
        before = self.snapshot()
        result = x.recover_acceptance(e, self.a, home=self.home)
        self.assertEqual(before, self.snapshot())
        self.assertEqual(1, len(result['operations']))
        self.assertTrue(result['operations'][0]['deferred'])
        self.assertRegex(result['operations'][0]['error'], 'prepared|reprepare|handoff')

    def test_identity_recover_cannot_skip_rewritten_accepted_metadata(self):
        path, prepared, saved = self.prepare(self.a)
        x.complete_acceptance(e, self.a, prepared, home=self.home)
        prepared['manifest']['operation_id'] = 'accept.not-derived'
        path.unlink()
        path.with_name('accept.not-derived.json').write_text(json.dumps(prepared))
        draft_path = path.parent.parent / 'drafts' / (saved['id'] + '.json')
        value = json.loads(draft_path.read_text())
        value['accepted']['operation_id'] = 'accept.not-derived'
        draft_path.write_text(json.dumps(value))
        before = self.snapshot()
        result = x.recover_acceptance(e, self.a, home=self.home)
        self.assertEqual(before, self.snapshot())
        self.assertEqual(1, len(result['operations']))
        self.assertTrue(result['operations'][0]['deferred'])

    def test_identity_cancel_rejects_misnamed_uncommitted_handoff(self):
        path, _, _ = self.prepare(self.a)
        path = path.rename(path.with_name('accept.not-derived.json'))
        before = self.snapshot()
        with self.assertRaisesRegex(ValueError, 'identity|operation|filename|handoff'):
            x.cancel_acceptance(e, self.a, path.stem, home=self.home)
        self.assertEqual(before, self.snapshot())

    def test_identity_cancel_cannot_bypass_committed_receipt_with_filename(self):
        path, prepared, _ = self.prepare(self.a)
        e.apply_manifest(self.a, prepared['manifest'], authority='local', home_dir=self.home)
        path = path.rename(path.with_name('accept.not-derived.json'))
        before = self.snapshot()
        with self.assertRaisesRegex(ValueError, 'identity|operation|filename|handoff'):
            x.cancel_acceptance(e, self.a, path.stem, home=self.home)
        self.assertEqual(before, self.snapshot())

    def test_identity_recover_reports_misnamed_accepted_handoff(self):
        path, prepared, _ = self.prepare(self.a)
        x.complete_acceptance(e, self.a, prepared, home=self.home)
        path.rename(path.with_name('accept.not-derived.json'))
        before = self.snapshot()
        result = x.recover_acceptance(e, self.a, home=self.home)
        self.assertEqual(before, self.snapshot())
        self.assertEqual(1, len(result['operations']))
        self.assertTrue(result['operations'][0]['deferred'])
        self.assertRegex(result['operations'][0]['error'], 'identity|operation|filename|handoff')

    def test_identity_cli_recover_and_cancel_preserve_misnamed_handoff(self):
        path, _, _ = self.prepare(self.a)
        path = path.rename(path.with_name('accept.not-derived.json'))
        before = self.snapshot()
        for command, arguments in (('recover-acceptance', []), ('cancel-acceptance', ['--operation-id', path.stem])):
            result = subprocess.run([sys.executable, str(SCRIPT), command, *arguments,
                '--root', str(self.a), '--home-dir', str(self.home), '--data-dir', str(self.base / 'data')],
                capture_output=True, text=True, timeout=30)
            if command == 'recover-acceptance':
                self.assertEqual(0, result.returncode, result.stderr)
                self.assertTrue(json.loads(result.stdout)['operations'][0]['deferred'])
            else:
                self.assertNotEqual(0, result.returncode)
                self.assertRegex(result.stderr, 'identity|operation|filename|handoff')
                self.assertNotIn('Traceback', result.stderr)
            self.assertEqual(before, self.snapshot())

    def test_identity_valid_completion_replays_and_recovers_owned_transaction(self):
        path, prepared, _ = self.prepare(self.a)
        journal = self.interrupt_shared_transaction()
        self.assertEqual('accepted', x.complete_acceptance(e, self.a, prepared, home=self.home)['disposition'])
        self.assertFalse(journal.exists())
        self.assertFalse((self.user / 'evidence/evidence.orphan.json').exists())
        self.assertEqual('evidence.original', json.loads((self.user / 'evidence/evidence.original.json').read_text())['id'])
        before = self.snapshot()
        self.assertTrue(x.complete_acceptance(e, self.a, prepared, home=self.home)['canonical']['replayed'])
        self.assertEqual(before, self.snapshot())

    def test_prepared_schema_is_exact_and_bound_to_the_operational_project(self):
        import copy
        path, good, _ = self.prepare(self.a)
        mutations = [True, [], {}, {**good, 'prepared_schema_version': True},
                     {**good, 'prepared_schema_version': 2}, {**good, 'extra': True},
                     {**good, 'canonical_binding': '0' * 64}, {**good, 'project_key': e.project_key(self.b)},
                     {key: value for key, value in good.items() if key != 'canonical_binding'},
                     {key: value for key, value in good.items() if key != 'prepared_schema_version'},
                     {key: value for key, value in good.items() if key != 'project_key'}]
        mutations.extend({key: value for key, value in good.items() if key != missing} for missing in good)
        for value in mutations:
            with self.subTest(value=value):
                path.write_text(json.dumps(value))
                before = self.snapshot()
                with self.assertRaisesRegex(ValueError, 'prepared|reprepare|handoff'):
                    x.complete_acceptance(e, self.a, copy.deepcopy(value), home=self.home)
                self.assertEqual(before, self.snapshot())
        path.write_text(json.dumps(good))
        before = self.snapshot()
        with self.assertRaisesRegex(ValueError, 'reprepare|project'):
            x.complete_acceptance(e, self.b, good, home=self.home)
        self.assertEqual(before, self.snapshot())

    def test_completion_rejects_payload_different_from_the_persisted_handoff(self):
        path, prepared, _ = self.prepare(self.a)
        prepared['reason'] = 'confirmation'
        before = self.snapshot()
        with self.assertRaisesRegex(ValueError, 'handoff.*changed|prepared.*changed'):
            x.complete_acceptance(e, self.a, prepared, home=self.home)
        self.assertEqual(before, self.snapshot())

    def test_shared_acceptance_contention_never_recovers_another_live_journal(self):
        from concurrent.futures import ThreadPoolExecutor
        from contextlib import contextmanager
        import threading
        pa, a, sa = self.prepare(self.a, 'a')
        pb, b, sb = self.prepare(self.b, 'b')
        inside, contender, release = threading.Event(), threading.Event(), threading.Event()
        original_validate, original_lock = e.validate_store, e.writer_lock
        def validate(root, **kwargs):
            if Path(root) == self.a and kwargs.get('authority') == 'local':
                self.assertTrue(list((self.user / '.transactions').glob('*/journal.json')))
                inside.set()
                self.assertTrue(release.wait(5))
            return original_validate(root, **kwargs)
        @contextmanager
        def lock(root, **kwargs):
            if Path(root) == self.b and kwargs.get('canonical_target') == self.user:
                contender.set()
            with original_lock(root, **kwargs):
                yield
        with mock.patch.object(e, 'validate_store', validate), mock.patch.object(e, 'writer_lock', lock):
            with ThreadPoolExecutor(max_workers=3) as pool:
                first = pool.submit(x.complete_acceptance, e, self.a, a, home=self.home)
                try:
                    self.assertTrue(inside.wait(5))
                    live_journal = next((self.user / '.transactions').glob('*/journal.json'))
                    journal_bytes = live_journal.read_bytes()
                    second = pool.submit(x.recover_acceptance, e, self.b, home=self.home)
                    cancel = pool.submit(x.cancel_acceptance, e, self.a, pa.stem, home=self.home)
                    self.assertTrue(contender.wait(5))
                    self.assertFalse(second.done())
                    self.assertFalse(cancel.done())
                    self.assertEqual(journal_bytes, live_journal.read_bytes())
                    self.assertFalse((self.user / 'evidence/evidence.b.json').exists())
                finally:
                    release.set()
                self.assertEqual('accepted', first.result(timeout=8)['disposition'])
                self.assertEqual('accepted', second.result(timeout=8)['operations'][0]['disposition'])
                with self.assertRaisesRegex(ValueError, 'already committed'):
                    cancel.result(timeout=8)
        self.assertEqual({'evidence.a.json', 'evidence.b.json'},
                         {p.name for p in (self.user / 'evidence').glob('*.json')})
        self.assertEqual({pa.name, pb.name}, {p.name for p in (self.user / 'receipts').glob('*.json')})
        for root, saved in ((self.a, sa), (self.b, sb)):
            self.assertEqual(0, x.pending(e, root, home=self.home)['total'])
            self.assertEqual(1, len(list((x.staging(e, root, self.home) / 'drafts').glob('*.json'))))
            self.assertEqual('accepted', x.read_draft(e, root, saved['id'], home=self.home)['record']['disposition'])
        self.assertFalse((self.user / '.transactions').exists())

    def test_cancel_uncommitted_local_handoff_does_not_affect_other_project(self):
        pa, a, _ = self.prepare(self.a, 'a')
        pb, b, _ = self.prepare(self.b, 'b')
        before_b = {p: p.read_bytes() for p in pb.parent.parent.rglob('*') if p.is_file()}
        self.assertTrue(x.cancel_acceptance(e, self.a, pa.stem, home=self.home)['canceled'])
        self.assertEqual(before_b, {p: p.read_bytes() for p in before_b})
        with self.assertRaisesRegex(ValueError, 'canceled'):
            x.complete_acceptance(e, self.a, a, home=self.home)
        self.assertEqual('accepted', x.complete_acceptance(e, self.b, b, home=self.home)['disposition'])
        self.assertFalse((self.user / 'evidence/evidence.a.json').exists())

    def test_shared_local_postcommit_receipt_recovers_once_and_cannot_cancel(self):
        path, prepared, saved = self.prepare(self.a)
        with mock.patch.object(x, 'review_draft', side_effect=RuntimeError('fixture after canonical commit')):
            with self.assertRaisesRegex(RuntimeError, 'after canonical'):
                x.complete_acceptance(e, self.a, prepared, home=self.home, data_dir=self.base / 'data')
        receipt = self.user / 'receipts' / (path.stem + '.json')
        self.assertTrue(receipt.is_file())
        self.assertFalse((e.store_path(self.a) / 'receipts').exists())
        self.assertFalse(x.pending(e, self.b, home=self.home)['total'])
        self.assertEqual([], x.recover_acceptance(e, self.b, home=self.home)['operations'])
        with self.assertRaisesRegex(ValueError, 'already committed'):
            x.cancel_acceptance(e, self.a, path.stem, home=self.home)
        result = x.recover_acceptance(e, self.a, home=self.home, data_dir=self.base / 'data')
        self.assertEqual('accepted', result['operations'][0]['disposition'])
        self.assertTrue(result['operations'][0]['canonical']['replayed'])
        before = self.snapshot()
        self.assertEqual([], x.recover_acceptance(e, self.a, home=self.home)['operations'])
        self.assertEqual(before, self.snapshot())
        record = x.read_draft(e, self.a, saved['id'], home=self.home)['record']
        self.assertEqual(path.stem, record['accepted']['operation_id'])


class DiscoveryAgreement(unittest.TestCase):
    def test_nested_git_worktree_file_and_owned_alias_stop_outer_capture_and_python(self):
        import shutil
        node = shutil.which('node')
        self.assertIsNotNone(node, 'Node is required for Python/Node agreement')
        assert node is not None
        with tempfile.TemporaryDirectory() as temporary:
            base = Path(temporary)
            outer, home = base / 'outer', base / 'home'
            outer.mkdir()
            home.mkdir()
            x.configure(e, outer, home=home, drafting=True)
            config = e.store_path(outer) / 'config.local.json'
            content = json.loads(config.read_text())
            config.write_text(json.dumps({**content, 'python_path': sys.executable}))
            e.init_user_store(outer, home_dir=home)
            launcher = SCRIPT.parents[3] / 'bin/session-learning-hook.js'
            for boundary in ('git-directory', 'git-file', 'operational-owner'):
                inner = outer / boundary
                inner.mkdir()
                if boundary == 'git-directory':
                    subprocess.run(['git', 'init', str(inner)], capture_output=True, check=True, timeout=30)
                elif boundary == 'git-file':
                    subprocess.run(['git', 'init', '--separate-git-dir', str(base / 'worktree-admin'), str(inner)],
                                   capture_output=True, check=True, timeout=30)
                    self.assertTrue((inner / '.git').is_file())
                else:
                    x.configure(e, inner, home=home, drafting=False)
                    shutil.rmtree(e.store_path(inner))
                nested = inner / 'src'
                nested.mkdir()
                alias = base / ('alias-' + boundary)
                alias.symlink_to(nested, target_is_directory=True)
                with self.subTest(boundary=boundary):
                    for cwd in (nested, alias):
                        with mock.patch.object(e.subprocess, 'run', side_effect=AssertionError('no Git spawned in hook')):
                            self.assertEqual(inner, e._hook_project_root(cwd, home_dir=home))
                            self.assertFalse(e._load_config(e._hook_project_root(cwd, home_dir=home), home)['drafting_enabled'])
                        self.assertEqual(e.project_key(nested), e.project_key(alias))
                        self.assertEqual(x.staging(e, nested, home), x.staging(e, alias, home))
                        result = subprocess.run([node, str(launcher), '--host', 'codex', '--warn-missing-python'],
                            input=json.dumps({'cwd': str(cwd), 'session_id': 'boundary',
                                              'hook_event_name': 'SessionStart', 'source': 'startup'}),
                            text=True, capture_output=True, timeout=30,
                            env={**os.environ, 'HOME': str(home), 'USERPROFILE': str(home), 'PATH': '',
                                 'PLUGIN_DATA': str(base / ('data-' + boundary + '-' + cwd.name))})
                        self.assertEqual(0, result.returncode, result.stderr)
                        self.assertIn('Python 3.10+', result.stdout,
                                      'Node must not inherit the valid outer interpreter')
            self.assertTrue(e._load_config(outer, home)['drafting_enabled'])


if __name__ == '__main__':
    unittest.main()
