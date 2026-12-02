"""U01-b preparatory guards; shared routing is synthetic, never a default."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import unittest
from unittest import mock

from test_session_learning_v2 import session_learning as e, SCRIPT

x = e._extensions()


class UserStoreGuards(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        self.a, self.b, self.home, self.shared = [self.base / name for name in ('a', 'b', 'home', 'shared')]
        for path in (self.a, self.b, self.home, self.shared):
            path.mkdir()
        original = e.store_path
        self.routing = mock.patch.object(e, 'store_path', side_effect=lambda root, *, authority='project', home_dir=None:
            self.shared if authority == 'local' else original(root, authority=authority, home_dir=home_dir))

    def test_canonical_bytes_are_root_independent_context_is_project_bound(self):
        with self.routing:
            a = x.store_revision(e, self.a, 'local', self.home)
            b = x.store_revision(e, self.b, 'local', self.home)
            self.assertEqual(a['canonical_sha256'], b['canonical_sha256'])
            self.assertNotEqual(a['context_id'], b['context_id'])
            (self.a / 'AGENTS.md').write_text('A-only rule')
            changed = x.store_revision(e, self.a, 'local', self.home)
            self.assertEqual(a['canonical_sha256'], changed['canonical_sha256'])
            self.assertNotEqual(a['context_sha256'], changed['context_sha256'])
            self.assertEqual(b, x.store_revision(e, self.b, 'local', self.home))
            (self.shared / 'cases').mkdir()
            (self.shared / 'cases/case.test.json').write_text('{}')
            for root in (self.a, self.b):
                self.assertNotEqual(a['canonical_sha256'], x.store_revision(e, root, 'local', self.home)['canonical_sha256'])

    def test_guard_protocol_rejects_legacy_malformed_and_wrong_context(self):
        good = x.store_revision(e, self.a, 'project', self.home)
        invalid = ['0' * 64, True, [], {}, None, {**good, 'version': True},
                   {**good, 'version': 2}, {**good, 'canonical_sha256': []}, {**good, 'extra': 1}]
        for guard in invalid:
            with self.subTest(guard=guard), self.assertRaisesRegex(ValueError, 'guard.*re-review'):
                e.apply_manifest(self.a, {'manifest_schema_version': 3, 'origin': 'maintenance',
                    'expected_store_revision': guard, 'changes': []}, home_dir=self.home)
            with self.assertRaisesRegex(ValueError, 'guard.*re-review'):
                x.validate_handoff(e, self.a, {'manifest_schema_version': 3, 'origin': 'maintenance',
                    'expected_store_revision': guard, 'changes': []}, self.home)
        with self.assertRaisesRegex(ValueError, 'invalidated'):
            x.reflection_context(e, self.b, authority='project', home=self.home, expected={'project': good})

    def interrupted_transaction(self):
        """Leave a real journal/backups by terminating after replacement writes."""
        from test_session_learning_v2 import evidence
        store = e.store_path(self.a)
        canonical = store / 'evidence/evidence.original.json'
        canonical.parent.mkdir(parents=True, exist_ok=True)
        canonical.write_text(json.dumps({**evidence(), 'id': 'evidence.original'}))
        (self.a / 'AGENTS.md').write_bytes(b'original instruction source\n')
        (store / 'index.md').write_bytes(b'original derived output\n')
        orphan = store / 'evidence/evidence.orphan.json'
        code = '''import importlib.util, os, pathlib, sys
spec = importlib.util.spec_from_file_location('interrupted_engine', sys.argv[1])
e = importlib.util.module_from_spec(spec)
spec.loader.exec_module(e)
root = pathlib.Path(sys.argv[2])
store = e.store_path(root)
with e.writer_lock(root, authority='project'):
    e.apply_file_transaction(root, {
        store / 'evidence/evidence.original.json': b'interrupted canonical bytes',
        store / 'evidence/evidence.orphan.json': b'interrupted orphan bytes',
        root / 'AGENTS.md': b'interrupted instruction source',
        store / 'index.md': b'interrupted derived output',
    }, validator=lambda: os._exit(23))
'''
        result = subprocess.run([sys.executable, '-c', code, str(SCRIPT), str(self.a)], capture_output=True, timeout=30)
        self.assertEqual(23, result.returncode, result.stderr)
        journal = next((store / '.transactions').glob('*/journal.json'))
        self.assertTrue(list(journal.parent.glob('*.bak')))
        self.assertTrue(orphan.exists())
        return journal, canonical, orphan

    def fixture_bytes(self):
        return {p.relative_to(self.base).as_posix(): p.read_bytes() if p.is_file() else None
                for p in self.base.rglob('*')}

    def test_bad_guard_rejection_preserves_pending_transaction_bytes(self):
        good = x.store_revision(e, self.a, 'project', self.home)
        for guard in (None, True, '0' * 64, {**good, 'version': 2}):
            for entry in ('manifest', 'typed', 'cli-manifest', 'cli-typed'):
                with self.subTest(guard=guard, entry=entry):
                    self.interrupted_transaction()
                    before = self.fixture_bytes()
                    manifest = {'manifest_schema_version': 3, 'origin': 'maintenance',
                                'expected_store_revision': guard, 'changes': []}
                    with mock.patch.object(e, 'recover_transactions', wraps=e.recover_transactions) as recover, \
                         mock.patch.object(e, '_record_target', wraps=e._record_target) as prepare, \
                         mock.patch.object(e, 'apply_file_transaction', wraps=e.apply_file_transaction) as mutate:
                        if entry.startswith('cli-'):
                            result = (self.cli('apply-manifest', '-', payload=manifest) if entry == 'cli-manifest' else
                                      self.cli('update-lesson', 'lesson.absent', '-', '--origin', 'maintenance',
                                               '--expected-store-revision', json.dumps(guard), payload={}))
                            self.assertNotEqual(0, result.returncode)
                            self.assertRegex(result.stderr, 'guard.*re-review')
                        else:
                            with self.assertRaisesRegex(ValueError, 'guard.*re-review'):
                                if entry == 'manifest':
                                    e.apply_manifest(self.a, manifest, home_dir=self.home)
                                else:
                                    e.update_lesson(self.a, 'lesson.absent', {}, origin='maintenance',
                                                    expected_store_revision=guard, home_dir=self.home)
                        self.assertEqual(before, self.fixture_bytes())
                        recover.assert_not_called()
                        prepare.assert_not_called()
                        mutate.assert_not_called()

    def test_missing_maintenance_guard_preserves_pending_transaction_bytes(self):
        for entry in ('manifest', 'typed'):
            with self.subTest(entry=entry):
                self.interrupted_transaction()
                before = self.fixture_bytes()
                with self.assertRaisesRegex(ValueError, 'requires expected_store_revision'):
                    if entry == 'manifest':
                        e.apply_manifest(self.a, {'manifest_schema_version': 3, 'origin': 'maintenance', 'changes': []},
                                         home_dir=self.home)
                    else:
                        e.update_lesson(self.a, 'lesson.absent', {}, origin='maintenance', home_dir=self.home)
                self.assertEqual(before, self.fixture_bytes())

    def test_unguarded_compatible_noops_still_recover(self):
        for schema, origin in ((2, 'maintenance'), (2, 'current_session'), (3, 'current_session')):
            with self.subTest(schema=schema, origin=origin):
                journal, canonical, orphan = self.interrupted_transaction()
                result = e.apply_manifest(self.a, {'manifest_schema_version': schema, 'origin': origin, 'changes': []},
                                          home_dir=self.home)
                self.assertFalse(result['changed'])
                self.assertFalse(journal.exists())
                self.assertFalse(orphan.exists())
                self.assertEqual('evidence.original', json.loads(canonical.read_bytes())['id'])

    def test_valid_guard_freshness_uses_recovered_bytes(self):
        from test_session_learning_v2 import evidence
        store = e.store_path(self.a)
        canonical = store / 'evidence/evidence.original.json'
        canonical.parent.mkdir(parents=True)
        canonical.write_text(json.dumps({**evidence(), 'id': 'evidence.original'}))
        (self.a / 'AGENTS.md').write_bytes(b'original instruction source\n')
        recovered_guard = x.store_revision(e, self.a, 'project', self.home)
        journal, canonical, orphan = self.interrupted_transaction()
        interrupted_guard = x.store_revision(e, self.a, 'project', self.home)
        manifest = {'manifest_schema_version': 3, 'origin': 'maintenance', 'changes': []}
        with self.assertRaisesRegex(ValueError, 'invalidated'):
            e.apply_manifest(self.a, {**manifest, 'expected_store_revision': interrupted_guard}, home_dir=self.home)
        self.assertFalse(journal.exists())
        self.assertFalse(orphan.exists())
        self.assertEqual(recovered_guard, x.store_revision(e, self.a, 'project', self.home))
        self.interrupted_transaction()
        self.assertFalse(e.apply_manifest(self.a, {**manifest, 'expected_store_revision': recovered_guard},
                                          home_dir=self.home)['changed'])

    def test_typed_prepare_reads_after_recovery(self):
        from test_session_learning_v2 import v1_lesson
        lesson = v1_lesson()
        lesson_id = str(lesson['id'])
        target = e.store_path(self.a) / 'lessons' / (lesson_id + '.json')
        target.parent.mkdir(parents=True)
        target.write_text(json.dumps(lesson))
        self.interrupted_transaction()
        original = e._read_canonical_record
        observed = []
        def read(*args, **kwargs):
            observed.append(not (e.store_path(self.a) / '.transactions').exists())
            return original(*args, **kwargs)
        # Pure confirm is read-dependent; its patch hash must be filled after recovery.
        with mock.patch.object(e, '_read_canonical_record', read):
            with self.assertRaises(ValueError):
                e.update_lesson(self.a, lesson_id, {'intent': 'confirm', 'operations': [
                    {'op': 'append_provenance', 'value': {'evidence_id': 'evidence.absent', 'signal': 'explicit_user_correction'}}]},
                    home_dir=self.home)
        self.assertTrue(observed)
        self.assertTrue(all(observed))

    def test_explicit_null_typed_guard_is_not_an_omitted_guard(self):
        self.interrupted_transaction()
        before = self.fixture_bytes()
        with self.assertRaisesRegex(ValueError, 'guard.*re-review'):
            e.update_lesson(self.a, 'lesson.absent', {}, expected_store_revision=None, home_dir=self.home)
        self.assertEqual(before, self.fixture_bytes())

    def test_explicit_canonical_target_serializes_without_changing_default(self):
        self.assertEqual(self.a, e.canonical_lock_target(self.a, authority='local'))
        self.assertEqual(self.shared, e.canonical_lock_target(self.a, authority='local', canonical_target=self.shared))
        self.assertEqual(self.shared, e.canonical_lock_target(self.b, authority='local', canonical_target=self.shared))
        self.assertNotEqual(e.canonical_lock_target(self.a, authority='project'), e.canonical_lock_target(self.b, authority='project'))
        failures = []
        def contender():
            try:
                with e.writer_lock(self.b, authority='local', canonical_target=self.shared, timeout_seconds=0.03):
                    failures.append('entered')
            except TimeoutError:
                failures.append('serialized')
        unrelated_home_target = self.base / 'unrelated-home-canonical'
        unrelated_home_target.mkdir()
        self.assertNotEqual(
            e.canonical_lock_target(self.a, authority='local', canonical_target=self.shared),
            e.canonical_lock_target(self.a, authority='local', canonical_target=unrelated_home_target))
        with e.writer_lock(self.a, authority='local', canonical_target=self.shared):
            with e.writer_lock(self.a, authority='local', canonical_target=unrelated_home_target, timeout_seconds=0.03):
                pass
            worker = threading.Thread(target=contender)
            worker.start()
            worker.join(timeout=2)
            self.assertFalse(worker.is_alive())
            with e.writer_lock(self.b, authority='project', timeout_seconds=0.03):
                pass
        self.assertEqual(['serialized'], failures)
        with e.writer_lock(self.b, authority='local', canonical_target=self.shared, timeout_seconds=0.03):
            pass
        missing = self.base / 'missing'
        with self.assertRaises(FileNotFoundError):
            with e.writer_lock(self.a, authority='local', canonical_target=missing):
                pass
        self.assertFalse(missing.exists())

    def test_local_inactive_marker_is_not_a_project_projection(self):
        marker = 'session-learning:lesson.same'
        (self.a / 'AGENTS.md').write_text(marker)
        delivery = dict(mode='none', host=None, path=None, instruction_path=None, enforcement_target=None)
        self.assertEqual([], e._validate_delivery(self.a, delivery, 'retired', 'guardrail', 'lesson.same', 'test', authority='local'))
        self.assertTrue(e._validate_delivery(self.a, delivery, 'retired', 'guardrail', 'lesson.same', 'test', authority='project'))

    def test_guarded_receipt_replay_skips_staleness_not_protocol_validation(self):
        from test_session_learning_v2 import evidence
        proof = evidence()
        manifest = {'manifest_schema_version': 3, 'origin': 'current_session', 'operation_id': 'accept.guarded',
                    'expected_store_revision': x.store_revision(e, self.a, 'project', self.home),
                    'changes': [{'path': f".session-learning/evidence/{proof['id']}.json", 'json': proof}]}
        e.apply_manifest(self.a, manifest, home_dir=self.home)
        journal, _, orphan = self.interrupted_transaction()
        (self.a / 'AGENTS.md').write_text('Changed since commit')
        self.assertTrue(e.apply_manifest(self.a, manifest, home_dir=self.home)['replayed'])
        self.assertFalse(journal.exists())
        self.assertFalse(orphan.exists())
        legacy = {**manifest, 'expected_store_revision': '0' * 64}
        receipt = x.receipt_path(e, self.a, 'project', manifest['operation_id'], self.home)
        value = x.read_receipt(e, receipt)
        value['manifest_fingerprint'] = x.manifest_fingerprint(e, legacy)
        receipt.write_text(json.dumps(value))
        self.interrupted_transaction()
        before = self.fixture_bytes()
        with self.assertRaisesRegex(ValueError, 'guard.*re-review'):
            e.apply_manifest(self.a, legacy, home_dir=self.home)
        self.assertEqual(before, self.fixture_bytes())

    def test_journal_recovery_runs_under_shared_ownership_without_nested_lock(self):
        journal = self.shared / '.transactions/interrupted'
        journal.mkdir(parents=True)
        orphan = self.shared / 'evidence/orphan.json'
        orphan.parent.mkdir()
        orphan.write_text('interrupted bytes')
        (journal / 'journal.json').write_text(json.dumps({'transaction_schema_version': 1,
            'files': [{'path': 'evidence/orphan.json', 'existed': False}]}))
        original = e.writer_lock
        observed = []
        def recovered(root, *, transaction_store=None):
            def compete():
                try:
                    with original(self.b, authority='local', canonical_target=self.shared, timeout_seconds=0.03):
                        observed.append('unowned')
                except TimeoutError:
                    observed.append('owned')
            worker = threading.Thread(target=compete)
            worker.start()
            worker.join(timeout=2)
            self.assertFalse(worker.is_alive())
            return recovery(root, transaction_store=transaction_store)
        recovery = e.recover_transactions
        # Only synthetic routing redirects ownership; production remains project-root locked.
        def synthetic_lock(root, *, authority, **kwargs):
            return original(root, authority=authority, canonical_target=self.shared if authority == 'local' else None, **kwargs)
        with self.routing, mock.patch.object(e, 'writer_lock', synthetic_lock), mock.patch.object(e, 'recover_transactions', recovered):
            e.apply_manifest(self.a, {'manifest_schema_version': 3, 'origin': 'current_session', 'changes': []},
                             authority='local', home_dir=self.home)
        self.assertEqual(['owned'], observed)
        self.assertFalse(orphan.exists())
        self.assertFalse(journal.exists())

    def test_prepared_legacy_guard_requires_reprepare_and_cannot_replay(self):
        from test_session_learning_extensions import draft
        from test_session_learning_v2 import evidence
        x.configure(e, self.a, home=self.home, drafting=True)
        saved = x.save_draft(e, self.a, draft(), home=self.home)
        proof = evidence()
        manifest = {'manifest_schema_version': 3, 'origin': 'current_session',
            'expected_store_revision': x.store_revision(e, self.a, 'project', self.home),
            'changes': [{'path': f".session-learning/evidence/{proof['id']}.json", 'json': proof}]}
        with mock.patch.object(x, 'complete_acceptance', side_effect=RuntimeError('interrupt')):
            with self.assertRaisesRegex(RuntimeError, 'interrupt'):
                x.accept_draft(e, self.a, saved['id'], saved['expected_sha256'], manifest, home=self.home)
        path = next((x.staging(e, self.a, self.home) / 'acceptance').glob('accept.*.json'))
        prepared = json.loads(path.read_text())
        prepared['manifest']['expected_store_revision'] = '0' * 64
        path.write_text(json.dumps(prepared))
        result = x.recover_acceptance(e, self.a, home=self.home)
        self.assertTrue(result['operations'][0]['deferred'])
        self.assertIn('re-review', result['operations'][0]['error'])
        self.assertEqual(prepared, json.loads(path.read_text()))
        self.assertTrue(x.cancel_acceptance(e, self.a, prepared['manifest']['operation_id'], home=self.home)['canceled'])

    def test_shared_writers_serialize_full_commit_and_preserve_both_records(self):
        from concurrent.futures import ThreadPoolExecutor
        from test_session_learning_v2 import evidence
        first_inside, second_started, release = threading.Event(), threading.Event(), threading.Event()
        commits = []
        original_target, original_commit = e.canonical_lock_target, e.apply_file_transaction
        def target(root, *, authority, canonical_target=None):
            return original_target(root, authority=authority,
                canonical_target=self.shared if authority == 'local' else canonical_target)
        def commit(*args, **kwargs):
            commits.append(threading.current_thread().name)
            if len(commits) == 1:
                first_inside.set()
                self.assertTrue(release.wait(3))
            return original_commit(*args, **kwargs)
        def write(root, suffix):
            if suffix == 'b':
                second_started.set()
            proof = evidence()
            proof.update(id='evidence.' + suffix, authority='local')
            return e.apply_manifest(root, {'manifest_schema_version': 3, 'origin': 'current_session',
                'changes': [{'path': f".session-learning/evidence/{proof['id']}.json", 'json': proof}]},
                authority='local', home_dir=self.home)
        with self.routing, mock.patch.object(e, 'canonical_lock_target', target), mock.patch.object(e, 'apply_file_transaction', commit):
            with ThreadPoolExecutor(max_workers=2) as pool:
                a = pool.submit(write, self.a, 'a')
                try:
                    self.assertTrue(first_inside.wait(3))
                    b = pool.submit(write, self.b, 'b')
                    self.assertTrue(second_started.wait(3))
                    self.assertEqual(1, len(commits))
                finally:
                    release.set()
                self.assertTrue(a.result(timeout=5)['changed'])
                self.assertTrue(b.result(timeout=5)['changed'])
        self.assertEqual({'evidence.a.json', 'evidence.b.json'}, {p.name for p in (self.shared / 'evidence').glob('*.json')})
        self.assertEqual(2, len(commits))

    def test_acceptance_completion_recovery_and_cancel_keep_lock_order(self):
        from contextlib import contextmanager
        from test_session_learning_extensions import draft
        from test_session_learning_v2 import evidence
        x.configure(e, self.a, home=self.home, drafting=True)
        saved = x.save_draft(e, self.a, draft(), home=self.home)
        proof = evidence()
        manifest = {'manifest_schema_version': 3, 'origin': 'current_session',
            'expected_store_revision': x.store_revision(e, self.a, 'project', self.home),
            'changes': [{'path': f".session-learning/evidence/{proof['id']}.json", 'json': proof}]}
        with mock.patch.object(x, 'complete_acceptance', side_effect=RuntimeError('interrupt')):
            with self.assertRaises(RuntimeError):
                x.accept_draft(e, self.a, saved['id'], saved['expected_sha256'], manifest, home=self.home)
        path = next((x.staging(e, self.a, self.home) / 'acceptance').glob('accept.*.json'))
        prepared = json.loads(path.read_text())
        owned, events = [], []
        lock, state_lock = e.writer_lock, e._state_lock
        @contextmanager
        def traced(root, *, authority, **kwargs):
            key = (Path(root), authority)
            with lock(root, authority=authority, **kwargs):
                owned.append(key)
                events.append(('lock', key, tuple(owned)))
                try:
                    yield
                finally:
                    owned.pop()
        @contextmanager
        def telemetry(target, **kwargs):
            events.append(('telemetry', target, tuple(owned)))
            with state_lock(target, **kwargs):
                yield
        with mock.patch.object(e, 'writer_lock', traced), mock.patch.object(e, '_state_lock', telemetry):
            with mock.patch.object(x, 'review_draft', side_effect=RuntimeError('after commit')):
                with self.assertRaisesRegex(RuntimeError, 'after commit'):
                    x.complete_acceptance(e, self.a, prepared, home=self.home)
            with self.assertRaisesRegex(ValueError, 'already committed'):
                x.cancel_acceptance(e, self.a, path.stem, home=self.home)
            result = x.recover_acceptance(e, self.a, home=self.home)
        self.assertEqual('accepted', result['operations'][0]['disposition'])
        self.assertTrue(result['operations'][0]['canonical']['replayed'])
        canonical = [event for event in events if event[0] == 'lock' and event[1] == (self.a, 'project')]
        self.assertTrue(canonical)
        self.assertTrue(all(event[2][0] == (path.parent, 'local') for event in canonical))
        self.assertTrue(any(event[0] == 'telemetry' and (self.a, 'project') in event[2] for event in events))
        self.assertFalse(owned)

    def test_shared_guard_consumers_invalidate_only_the_affected_context(self):
        from test_session_learning_v2 import evidence
        with self.routing:
            guards = {root: x.store_revision(e, root, 'local', self.home) for root in (self.a, self.b)}
            def noop(root):
                return e.apply_manifest(root, {'manifest_schema_version': 3, 'origin': 'maintenance',
                    'expected_store_revision': guards[root], 'changes': []}, authority='local', home_dir=self.home)
            (self.a / 'AGENTS.md').write_text('New A instruction')
            with self.assertRaisesRegex(ValueError, 'invalidated'):
                noop(self.a)
            self.assertFalse(noop(self.b)['changed'])
            guards[self.a] = x.store_revision(e, self.a, 'local', self.home)
            proof = evidence()
            proof['authority'] = 'local'
            e.apply_manifest(self.a, {'manifest_schema_version': 3, 'origin': 'current_session',
                'changes': [{'path': f".session-learning/evidence/{proof['id']}.json", 'json': proof}]},
                authority='local', home_dir=self.home)
            for root in (self.a, self.b):
                with self.assertRaisesRegex(ValueError, 'invalidated'):
                    noop(root)

    def test_project_skill_and_nested_instruction_surfaces_bind_local_context(self):
        project_store = e.store_path(self.a)
        (project_store / 'lessons').mkdir(parents=True)
        instruction = self.a / 'nested/AGENTS.md'
        skill = self.a / '.agents/skills/example/SKILL.md'
        for path in (instruction, skill):
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text('original')
        (project_store / 'lessons/lesson.surface.json').write_text(json.dumps({
            'delivery': {'path': '.agents/skills/example/SKILL.md', 'instruction_path': 'nested/AGENTS.md'}}))
        before = x.store_revision(e, self.a, 'local', self.home)
        for path in (instruction, skill):
            path.write_text('changed')
            after = x.store_revision(e, self.a, 'local', self.home)
            self.assertEqual(before['canonical_sha256'], after['canonical_sha256'])
            self.assertNotEqual(before['context_sha256'], after['context_sha256'])
            path.write_text('original')

    def cli(self, *args, payload=None):
        return subprocess.run([sys.executable, str(SCRIPT), *args, '--root', str(self.a), '--home-dir', str(self.home)],
                              input=json.dumps(payload) if payload is not None else None, text=True, capture_output=True, timeout=30)

    def test_real_cli_paging_manifest_and_json_revision_parser(self):
        first = self.cli('reflection-context', '--authority', 'project')
        self.assertEqual(0, first.returncode, first.stderr)
        revisions = json.loads(first.stdout)['revisions']
        self.assertEqual(1, revisions['project']['version'])
        second = self.cli('reflection-context', '--authority', 'project', '--page', '2', '--expect-revisions', json.dumps(revisions))
        self.assertEqual(0, second.returncode, second.stderr)
        result = self.cli('apply-manifest', '-', '--authority', 'project', payload={
            'manifest_schema_version': 3, 'origin': 'maintenance', 'expected_store_revision': revisions['project'], 'changes': []})
        self.assertEqual(0, result.returncode, result.stderr)
        # Guard JSON parsing must happen before a missing-record error.
        result = self.cli('update-lesson', 'lesson.absent', '-', '--authority', 'project', '--origin', 'maintenance',
                          '--expected-store-revision', 'not-json', payload={})
        self.assertNotEqual(0, result.returncode)
        self.assertIn('JSON', result.stderr)


if __name__ == '__main__':
    unittest.main()
