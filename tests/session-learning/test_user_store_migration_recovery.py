"""Closed interrupted migration recovery through the real coordinator boundary."""
import json
import os
from pathlib import Path
import signal
import time
import unittest
from unittest import mock
from typing import Any, cast

import test_user_store_migration_coordination as coordination

c, b, m, e = coordination.c, coordination.b, coordination.m, coordination.e


class MigrationRecoveryTests(unittest.TestCase):
    def prepared(self, *, writing=('user',), projects=(), selected=None, ready=False):
        h = coordination.StoreFixture(self, writing=writing, projects=projects, ready=ready)
        selected = selected or writing[-1]
        core = e._apply_guarded_file_transaction

        def stop(root, changes, **kwargs):
            if str(root) == h.f.original['destinations'][selected][
                    'store' if selected == 'user' else 'root']:
                raise RuntimeError('synthetic stop after durable preparation before core')
            return core(root, changes, **kwargs)

        with mock.patch.object(e, '_apply_guarded_file_transaction', side_effect=stop):
            with self.assertRaisesRegex(ValueError, 'unconfirmed'):
                h.run()
        self.assertEqual('prepared', h.summary()['domains'][selected]['state'])
        return h

    def resume(self, h):
        return b._coordinate_stores(**dict(h.request(), action='resume'))

    def interrupted(self, h, predicate):
        """Real producer IO, process exit without Python engine unwind."""
        pid = os.fork()
        if pid == 0:
            atomic = e._atomic_write_bytes
            def stop(path, raw):
                atomic(path, raw)
                if predicate(path):
                    os._exit(73)
            try:
                with mock.patch.object(e, '_atomic_write_bytes', side_effect=stop):
                    h.run()
            except BaseException:
                os._exit(74)
            os._exit(75)
        self.wait_owned(pid)

    def test_exact_afterstate_records_only_missing_completion_or_summary(self):
        for receipt_exists in (False, True):
            with self.subTest(receipt_exists=receipt_exists):
                h = coordination.StoreFixture(self, writing=('z-last',), projects=('z-last',))
                exclusive = c._exclusive
                def stop(path, raw):
                    if path.name == 'committed.json':
                        if receipt_exists:
                            exclusive(path, raw)
                        raise OSError('synthetic lost completion return')
                    return exclusive(path, raw)
                with mock.patch.object(c, '_exclusive', side_effect=stop):
                    with self.assertRaisesRegex(ValueError, 'unconfirmed'):
                        h.run()
                receipt = h.f.jobpath / 'domains/z-last/committed.json'
                old = (receipt.read_bytes(), receipt.stat().st_ino) if receipt_exists else None
                if receipt_exists:
                    assert old is not None
                    receipt.write_bytes(old[0] + b' ')
                    self.assert_refused(h)
                    receipt.write_bytes(old[0])
                store = Path(h.f.original['destinations']['z-last']['store'])
                for target in (next((store / 'cases').glob('*.json')), store.parent / 'AGENTS.md'):
                    content, info = target.read_bytes(), target.stat()
                    target.unlink()
                    self.assert_refused(h)
                    target.write_bytes(content)
                    target.chmod(info.st_mode & 0o777)
                extra = store / 'unrelated-later-write'
                extra.write_bytes(b'unrelated')
                self.assert_refused(h)
                extra.unlink()
                if not receipt_exists:
                    cause = OSError('synthetic recovered bookkeeping uncertainty')
                    with mock.patch.object(c, '_exclusive', side_effect=cause), \
                            mock.patch.object(e, '_apply_guarded_file_transaction') as core:
                        with self.assertRaises(b._StoreProgressUnconfirmed) as caught:
                            self.resume(h)
                        core.assert_not_called()
                    self.assertEqual((), caught.exception.canonical_publications)
                    self.assertEqual(('z-last',), caught.exception.recovered_publications)
                    self.assertIs(cause, caught.exception.__cause__)
                canonical_before = h.f.subtree(store)
                with mock.patch.object(Path, 'mkdir', side_effect=AssertionError('canonical mkdir')), \
                        mock.patch.object(Path, 'unlink', side_effect=AssertionError('canonical unlink')), \
                        mock.patch.object(e, '_apply_guarded_file_transaction', side_effect=AssertionError('canonical replay')), \
                        mock.patch.object(e, '_atomic_write_bytes', side_effect=AssertionError('canonical write')), \
                        mock.patch.object(e, 'recover_transactions', side_effect=AssertionError('generic recovery')):
                    h.assert_complete(self.resume(h))
                    h.assert_complete(self.resume(h))
                self.assertEqual(canonical_before, h.f.subtree(store))
                if old:
                    self.assertEqual(old, (receipt.read_bytes(), receipt.stat().st_ino))

    def test_own_mixed_journal_rolls_back_then_reuses_real_forward_path(self):
        for name in ('user', 'z-last'):
            with self.subTest(destination=name):
                h = coordination.StoreFixture(self, writing=(name,), projects=() if name == 'user' else (name,))
                self.interrupted(h, lambda path: path.parent.name == 'cases')
                store = Path(h.f.original['destinations'][name]['store'])
                self.assertTrue(list((store / 'cases').glob('*.json')))
                self.assertFalse(list((store / 'lessons').glob('*.json')))
                raw = h.files()['domains/' + name + '/prepared.json']
                core, calls = e._apply_guarded_file_transaction, []
                graph, restored_graphs = e._validate_store_snapshot, []
                def actual_graph(root, **kwargs):
                    errors = graph(root, **kwargs)
                    if (kwargs['store'] == store and kwargs.get('_preloaded') is None
                            and (store / '.transactions').exists()
                            and not list((store / 'cases').glob('*.json'))):
                        restored_graphs.append(errors)
                    return errors
                def forward(root, changes, **kwargs):
                    self.assertFalse(list((store / 'cases').glob('*.json')))
                    self.assertEqual(json.loads(raw)['transaction_id'], kwargs['transaction_id'])
                    calls.append(True)
                    return core(root, changes, **kwargs)
                with mock.patch.object(e, '_apply_guarded_file_transaction', side_effect=forward), \
                        mock.patch.object(e, '_validate_store_snapshot', side_effect=actual_graph), \
                        mock.patch.object(e, 'recover_transactions', side_effect=AssertionError('generic recovery')):
                    h.assert_complete(self.resume(h))
                self.assertEqual([True], calls)
                self.assertTrue(restored_graphs, 'actual restored graph was not read before selected metadata cleanup')
                self.assertTrue(all(not errors for errors in restored_graphs))
                self.assertEqual(raw, h.files()['domains/' + name + '/prepared.json'])

    def test_prepared_beforestate_retries_same_preparation_and_transaction(self):
        for writing, projects, selected in ((('user',), (), 'user'),
                (('user', 'z-last'), ('m-no-write', 'z-last'), 'z-last'),
                (('user', 'z-last'), ('m-no-write', 'z-last'), 'user')):
            with self.subTest(writing=writing, selected=selected):
                h = self.prepared(writing=writing, projects=projects, selected=selected)
                before = h.files()
                raw = before['domains/' + selected + '/prepared.json']
                transaction = json.loads(raw)['transaction_id']
                if selected != 'user':
                    h.f.planfile.unlink()  # Explicit retained-copy permission in original assertion.
                core, ids = e._apply_guarded_file_transaction, []

                def record(root, changes, **kwargs):
                    ids.append(kwargs['transaction_id'])
                    return core(root, changes, **kwargs)

                with mock.patch.object(e, '_apply_guarded_file_transaction', side_effect=record), \
                        mock.patch.object(b, '_capture_baseline', side_effect=AssertionError('recapture')), \
                        mock.patch.object(e, 'recover_transactions', side_effect=AssertionError('generic recovery')):
                    h.assert_complete(self.resume(h))
                self.assertEqual(transaction, ids[0])
                self.assertEqual(len(writing) - writing.index(selected), len(ids))
                self.assertEqual(len(ids), len(set(ids)))
                for name, content in before.items():
                    if name != 'job.json':
                        self.assertEqual(content, h.files()[name])
        # A real ordinary exception rollback atomically restores an originally
        # existing target and removes its journal. Immutable byte authority must
        # not be rewritten merely because that restored target now has a new inode.
        h = self.configured(existing_context=True)
        context = h.f.project / 'CLAUDE.md'
        inode, original_context = context.stat().st_ino, context.read_bytes()
        core = e._apply_guarded_file_transaction
        def rolled_back(root, changes, **kwargs):
            if Path(root) == h.f.project:
                validate = kwargs['active_validator']
                def fail_after_actual_validation(transaction):
                    validate(transaction)
                    raise OSError('synthetic post-ACTIVE ordinary exception rollback')
                kwargs['active_validator'] = fail_after_actual_validation
            return core(root, changes, **kwargs)
        with mock.patch.object(e, '_apply_guarded_file_transaction', side_effect=rolled_back):
            with self.assertRaises(b._StoreProgressUnconfirmed):
                h.run()
        self.assertNotEqual(inode, context.stat().st_ino)
        self.assertEqual(original_context, context.read_bytes())
        self.assertFalse((h.f.project / '.session-learning/.transactions').exists())
        preparation = h.files()['domains/project/prepared.json']
        with mock.patch.object(b, '_capture_baseline', side_effect=AssertionError('original recapture')):
            h.assert_complete(self.resume(h))
        self.assertEqual(preparation, h.files()['domains/project/prepared.json'])

    def test_resume_binds_initial_authority_to_acquired_preparation(self):
        from contextlib import ExitStack
        import uuid

        unchanged = self.prepared()
        unchanged_raw = unchanged.files()['domains/user/prepared.json']
        unchanged.assert_complete(self.resume(unchanged))
        self.assertEqual(unchanged_raw, unchanged.files()['domains/user/prepared.json'])

        h = self.prepared()
        revalidate = c._revalidate_store_recovery_authority
        acquisitions, snapshots, transactions = [], [], []

        def substitute(**kwargs):
            inputs = revalidate(**kwargs)
            if acquisitions:
                return inputs
            acquisitions.append(inputs)
            old = c._acquire_store_recovery(home_dir=h.f.home, job_id=h.f.job_id)
            self.assertEqual('user', old.selected)
            self.assertEqual(inputs.job_raw, old.closure[0])
            value = old.evidence['user']
            replacement_id = uuid.uuid4().hex
            self.assertNotEqual(value['transaction_id'], replacement_id)
            prepared, blobs = c._prefix_evidence(old.plan, old.original_job, old.baselines,
                'user', replacement_id, value['expected_before']['journal']['target_identities'],
                old.completed, value['owned_directories'])
            # Re-derive the codec's nested journal identities and blob references,
            # not merely the outer UUID or a deliberately stale fingerprint.
            self.assertEqual({'blobs/' + key: raw for key, raw in blobs.items()},
                {key: raw for key, raw in h.files().items() if key.startswith('blobs/')})
            raw = e._json_bytes(prepared)
            summary = h.summary()
            summary['domains']['user']['prepared_sha256'] = c._sha(raw)
            (h.f.jobpath / 'domains/user/prepared.json').write_bytes(raw)
            (h.f.jobpath / 'job.json').write_bytes(e._json_bytes(summary))
            accepted = c._acquire_store_recovery(home_dir=h.f.home, job_id=h.f.job_id)
            self.assertEqual('user', accepted.selected)
            self.assertEqual(replacement_id, accepted.evidence['user']['transaction_id'])
            self.assertNotEqual(value['transaction_id'], accepted.evidence['user']['transaction_id'])
            self.assertNotEqual(inputs.job_raw, accepted.closure[0])
            transactions.append(replacement_id)
            snapshots.append(h.f.snapshot_nodes())
            return inputs

        spies = []
        with ExitStack() as stack:
            stack.enter_context(mock.patch.object(c, '_revalidate_store_recovery_authority',
                side_effect=substitute))
            for obj, method in ((e, '_posix_writer_lock'),
                    (e, '_rollback_owned_file_transaction'), (e, '_apply_guarded_file_transaction'),
                    (e, 'recover_transactions'), (e, '_atomic_write_bytes'), (c, '_exclusive'),
                    (os, 'replace')):
                spies.append(stack.enter_context(mock.patch.object(obj, method,
                    side_effect=AssertionError('unexpected selected effect: ' + method))))
            with self.assertRaises(ValueError) as caught:
                self.resume(h)
        self.assertEqual(1, len(acquisitions))
        self.assertEqual(1, len(transactions))
        self.assertEqual(snapshots[0], h.f.snapshot_nodes())
        for spy in spies:
            spy.assert_not_called()
        self.assertNotIsInstance(caught.exception, b._StoreProgressUnconfirmed)
        self.assertRegex(str(caught.exception), 'fresh store recovery authority changed')
        # Option A permits this fully valid preparation in a NEW invocation;
        # that does not authorize adopting it between this invocation's reads.
        h.assert_complete(self.resume(h))
        self.assertEqual(transactions[0], json.loads(
            h.files()['domains/user/prepared.json'])['transaction_id'])

    def configured(self, *, existing_context=False, original_parent=False, declared=True):
        """Compose a real configured/current-link source=destination producer."""
        h = cast(Any, coordination.StoreFixture.__new__(coordination.StoreFixture))
        h.case = self
        h.h = coordination.fixtures.CompletedPrefixTests()
        h.h.setUp()
        self.addCleanup(h.h.doCleanups)
        import test_user_store_current_links as current
        save_job, build_plan = h.h.save_job, current.CurrentLinkTests.build
        def build(fixture, *args, **kwargs):
            if original_parent:
                (fixture.store / '.transactions').mkdir(exist_ok=True)
            if existing_context:
                path = fixture.root / 'CLAUDE.md'
                if not path.exists():
                    path.write_bytes(b'# Existing synthetic project instructions\n')
            return build_plan(fixture, *args, **kwargs)
        def approve(plan):
            # Review the incoming dynamic projection BEFORE real save/approval.
            if existing_context:
                for row in plan['records']:
                    for target in row['review']['targets']:
                        if target['destination'] == 'project' and target['payload']['record_type'] == 'lesson':
                            target['payload']['delivery']['instruction_path'] = 'CLAUDE.md'
            return save_job(plan)
        with mock.patch.object(h.h, 'save_job', side_effect=approve), \
                mock.patch.object(current.CurrentLinkTests, 'build', build):
            h.current = h.h.configured(declared=declared)
        h.f = f = h.h.f
        h.order, h.writing = ('user', 'project'), ('user', 'project')
        h.originals = f.transition['baselines']
        h.oracles = {name: b._prepare_domain(f.original, f.sha, name, baseline=h.originals[name])
                     for name in h.writing}
        h.initial = f.prepared['job']
        h.sources = f.subtree(f.sources)
        return h

    def stop_preparation(self, h, selected):
        core = e._apply_guarded_file_transaction
        def stop(root, changes, **kwargs):
            if str(root) == h.f.original['destinations'][selected][
                    'store' if selected == 'user' else 'root']:
                raise OSError('synthetic durable preparation boundary')
            return core(root, changes, **kwargs)
        with mock.patch.object(e, '_apply_guarded_file_transaction', side_effect=stop):
            with self.assertRaisesRegex(ValueError, 'unconfirmed'):
                h.run()

    def assert_refused(self, h):
        before = h.f.snapshot_nodes()
        from contextlib import ExitStack
        spies = []
        with ExitStack() as stack:
            for obj, names in ((e, ('_rollback_owned_file_transaction', '_apply_guarded_file_transaction',
                                    'recover_transactions', '_atomic_write_bytes')),
                               (c, ('_exclusive',)), (Path, ('mkdir', 'unlink')), (os, ('replace',))):
                for name in names:
                    spies.append(stack.enter_context(mock.patch.object(obj, name, side_effect=AssertionError(name))))
            with self.assertRaises((ValueError, OSError)):
                self.resume(h)
        for spy in spies:
            spy.assert_not_called()
        self.assertEqual(before, h.f.snapshot_nodes())

    def transaction_dir(self, h, selected):
        raw = h.files()['domains/' + selected + '/prepared.json']
        return Path(h.f.original['destinations'][selected]['store']) / '.transactions' / json.loads(raw)['transaction_id']

    def test_prejournal_backup_prefix_requires_complete_unchanged_beforestate(self):
        for boundary in ('empty', 'partial', 'full', 'retained-parent'):
            with self.subTest(prefix=boundary):
                h = self.configured(original_parent=boundary == 'retained-parent')
                self.stop_preparation(h, 'project')
                txndir = self.transaction_dir(h, 'project')
                # Enter the real engine with the original retained candidates.
                # Exit at mkdir, first complete backup, or just before journal.
                value = json.loads(h.files()['domains/project/prepared.json'])
                changes = h.oracles['project']['changes']
                pid = os.fork()
                if pid == 0:
                    atomic, mkdir = e._atomic_write_bytes, Path.mkdir
                    def write(path, raw):
                        if boundary in ('full', 'retained-parent') and path.name == 'journal.json':
                            os._exit(73)
                        atomic(path, raw)
                        if boundary == 'partial' and path.suffix == '.bak':
                            os._exit(73)
                    def create(path, *args, **kwargs):
                        mkdir(path, *args, **kwargs)
                        if boundary == 'empty' and path == txndir:
                            os._exit(73)
                    try:
                        with mock.patch.object(e, '_atomic_write_bytes', side_effect=write), \
                                mock.patch.object(Path, 'mkdir', create):
                            e._apply_guarded_file_transaction(Path(value['confinement']), changes,
                                transaction_store=txndir.parent.parent, transaction_id=value['transaction_id'],
                                active_validator=lambda active: [])
                    except BaseException:
                        os._exit(74)
                    os._exit(75)
                self.wait_owned(pid)
                self.assertFalse((txndir / 'journal.json').exists())
                # Unknown file and partial backup must refuse without cleanup.
                extra = txndir / 'unknown.tmp'
                extra.write_bytes(b'partial')
                self.assert_refused(h)
                extra.unlink()
                backups = sorted(txndir.glob('*.bak'))
                if backups:
                    backup = backups[-1]
                    content = backup.read_bytes()
                    backup.write_bytes(content[:max(0, len(content) - 1)])
                    self.assert_refused(h)
                    backup.write_bytes(content)
                    backup.chmod(0o600)
                if len(backups) > 1:
                    backup = backups[0]
                    content = backup.read_bytes()
                    backup.unlink()  # Not a permitted emission prefix.
                    self.assert_refused(h)
                    backup.write_bytes(content)
                    backup.chmod(0o600)
                source = next(h.f.sources.rglob('*.json'))
                raw, info = source.read_bytes(), source.stat()
                source.write_bytes(raw + b' ')
                self.assert_refused(h)
                source.write_bytes(raw)
                os.utime(source, ns=(info.st_atime_ns, info.st_mtime_ns))
                core, entries = e._apply_guarded_file_transaction, []
                def retry(root, changes, **kwargs):
                    entries.append(txndir.parent.exists())
                    return core(root, changes, **kwargs)
                with mock.patch.object(e, '_apply_guarded_file_transaction', side_effect=retry):
                    h.assert_complete(self.resume(h))
                self.assertEqual([boundary == 'retained-parent'], entries)

    def test_project_context_atomic_temps_block_selected_recovery(self):
        import tempfile
        from contextlib import ExitStack
        for phase in ('journal', 'before', 'after'):
            for context in ('AGENTS.md', 'CLAUDE.md'):
                with self.subTest(phase=phase, context=context):
                    h = (self.configured(existing_context=True) if context == 'CLAUDE.md' else
                         coordination.StoreFixture(self, writing=('user', 'project'), projects=('project',)))
                    target = h.f.project / context
                    self.assertIn(target, h.oracles['project']['changes'])
                    if phase == 'journal':
                        project_store = Path(h.f.original['destinations']['project']['store'])
                        self.interrupted(h, lambda path: path.parent.name == 'cases'
                                         and path.is_relative_to(project_store))
                        self.assertTrue((self.transaction_dir(h, 'project') / 'journal.json').exists())
                    elif phase == 'before':
                        self.stop_preparation(h, 'project')
                    else:
                        exclusive = c._exclusive
                        def stop(path, raw):
                            if path == h.f.jobpath / 'domains/project/committed.json':
                                raise OSError('synthetic missing project completion')
                            return exclusive(path, raw)
                        with mock.patch.object(c, '_exclusive', side_effect=stop):
                            with self.assertRaises(b._StoreProgressUnconfirmed):
                                h.run()
                    # Exact engine mkstemp namespace; no assumed random length.
                    fd, name = tempfile.mkstemp(prefix=f'.{target.name}.', suffix='.tmp', dir=target.parent)
                    os.write(fd, b'owned synthetic orphan, not adoption authority')
                    os.close(fd)
                    remnant = Path(name)
                    before = h.f.snapshot_nodes()
                    spies = []
                    with ExitStack() as stack:
                        for obj, method in ((e, '_rollback_owned_file_transaction'),
                                (e, '_apply_guarded_file_transaction'), (e, '_atomic_write_bytes'),
                                (e, 'recover_transactions'), (c, '_exclusive')):
                            spies.append(stack.enter_context(mock.patch.object(obj, method,
                                wraps=getattr(obj, method))))
                        with self.assertRaises(b._StoreProgressUnconfirmed) as caught:
                            self.resume(h)
                    self.assertRegex(str(caught.exception.__cause__), 'recovery context atomic temporary')
                    self.assertEqual((), caught.exception.canonical_publications)
                    self.assertEqual((), caught.exception.recovered_publications)
                    self.assertEqual(['user'], [row['destination'] for row in caught.exception.completed_outcomes])
                    for spy in spies:
                        spy.assert_not_called()
                    self.assertEqual(before, h.f.snapshot_nodes())
                    remnant.unlink()  # Only the deliberate owned fixture remnant.
                    # Arbitrary adjacent names are not a project-root inventory.
                    unrelated = target.parent / '.unrelated-project.tmp'
                    unrelated.write_bytes(b'not an atomic context temporary')
                    h.assert_complete(self.resume(h))
                    self.assertEqual(b'not an atomic context temporary', unrelated.read_bytes())

    def test_late_project_context_atomic_temps_stop_terminal_recording(self):
        import tempfile
        for boundary, context in (('publication', 'CLAUDE.md'), ('readback', 'AGENTS.md')):
            with self.subTest(boundary=boundary):
                h = (self.configured(existing_context=True) if context == 'CLAUDE.md' else
                     coordination.StoreFixture(self, writing=('user', 'project'), projects=('project',)))
                self.stop_preparation(h, 'project')
                target = h.f.project / context
                self.assertIn(target, h.oracles['project']['changes'])
                core, read, exclusive = e._apply_guarded_file_transaction, c._read_checked, c._exclusive
                fired, snapshots, private_after = [], [], []
                def inject():
                    fd, name = tempfile.mkstemp(prefix=f'.{target.name}.', suffix='.tmp', dir=target.parent)
                    os.write(fd, b'late owned context temporary')
                    os.close(fd)
                    fired.append(Path(name))
                    snapshots.append(h.f.snapshot_nodes())
                def publish(root, changes, **kwargs):
                    result = core(root, changes, **kwargs)
                    if boundary == 'publication' and not fired:
                        inject()
                    return result
                def acquire(path, *args, **kwargs):
                    result = read(path, *args, **kwargs)
                    if (boundary == 'readback'
                            and Path(path) == h.f.jobpath / 'domains/project/committed.json' and not fired):
                        inject()
                    return result
                def create(path, raw):
                    if fired:
                        private_after.append(path)
                    return exclusive(path, raw)
                with mock.patch.object(e, '_apply_guarded_file_transaction', side_effect=publish), \
                        mock.patch.object(c, '_read_checked', side_effect=acquire), \
                        mock.patch.object(c, '_exclusive', side_effect=create), \
                        mock.patch.object(e, '_rollback_owned_file_transaction') as rollback:
                    with self.assertRaises(b._StoreProgressUnconfirmed) as caught:
                        self.resume(h)
                    rollback.assert_not_called()
                self.assertEqual(1, len(fired))
                self.assertRegex(str(caught.exception.__cause__), 'recovery context atomic temporary')
                self.assertEqual(('project',), caught.exception.canonical_publications)
                self.assertEqual((), caught.exception.recovered_publications)
                self.assertEqual([], private_after)
                self.assertEqual(snapshots[0], h.f.snapshot_nodes())
                for path, raw in h.oracles['project']['changes'].items():
                    self.assertEqual(raw, path.read_bytes() if path.exists() else None)
                fired[0].unlink()
                h.assert_complete(self.resume(h))

    def test_owned_child_error_cleanup_never_uses_blocking_wait(self):
        import itertools
        import select
        from contextlib import ExitStack
        for helper in ('wait', 'killed'):
            for reap in ('delayed', 'timeout', 'not-child'):
                with self.subTest(helper=helper, reap=reap):
                    pid, signalled, waits = 4321, [], []
                    ticks = itertools.count()
                    def wait(child, flags):
                        self.assertEqual(pid, child)
                        self.assertEqual(os.WNOHANG, flags, 'cleanup must not use blocking waitpid')
                        waits.append((child, flags))
                        if reap == 'not-child':
                            raise ChildProcessError('no owned unreaped child')
                        if signalled and reap == 'delayed' and len(waits) > signalled[0] + 1:
                            return pid, signal.SIGKILL
                        return 0, 0
                    def kill(child, sig):
                        self.assertEqual(pid, child)
                        self.assertEqual(signal.SIGKILL, sig)
                        signalled.append(len(waits))
                    with ExitStack() as stack:
                        for obj, method, effect in ((os, 'fork', lambda: pid),
                                (os, 'pipe', lambda: (101, 102)), (os, 'close', lambda fd: None),
                                (os, 'waitpid', wait), (os, 'kill', kill), (os, 'killpg', kill),
                                (os, 'getpgid', lambda child: pid),
                                (select, 'select', lambda *args: ([], [], [])),
                                (time, 'monotonic', lambda: next(ticks)), (time, 'sleep', lambda delay: None)):
                            stack.enter_context(mock.patch.object(obj, method, side_effect=effect))
                        error = ChildProcessError if reap == 'not-child' else AssertionError
                        message = ('no owned unreaped child' if reap == 'not-child' else
                                   'cleanup reap timeout' if reap == 'timeout' else
                                   'owned child boundary timeout' if helper == 'wait' else 'owned producer handshake timeout')
                        with self.assertRaisesRegex(error, message):
                            if helper == 'wait':
                                self.wait_owned(pid)
                            else:
                                self.killed_owned(lambda: self.fail('mock fork executed child'), lambda *args: False)
                    self.assertEqual(0 if reap == 'not-child' else 1, len(signalled))
                    self.assertTrue(all(count > 0 for count in signalled),
                                    'verify unreaped child before signalling')

    def cleanup_owned(self, pid, *, group=False):
        """Bound error-path kill/reap; waitpid proves this PID is still ours."""
        waited, status = os.waitpid(pid, os.WNOHANG)
        if not waited:
            try:
                if group and os.getpgid(pid) == pid:
                    os.killpg(pid, signal.SIGKILL)
                else:
                    os.kill(pid, signal.SIGKILL)
            except ProcessLookupError:
                pass  # Still require a real terminal wait result below.
            deadline = time.monotonic() + 5
            while time.monotonic() < deadline:
                waited, status = os.waitpid(pid, os.WNOHANG)
                if waited:
                    break
                time.sleep(.02)
            else:
                self.fail('owned child cleanup reap timeout')
        self.assertEqual(pid, waited)
        self.assertTrue(os.WIFEXITED(status) or os.WIFSIGNALED(status),
                        'owned child cleanup did not observe terminal status')
        return os.waitstatus_to_exitcode(status)

    def wait_owned(self, pid):
        deadline = time.monotonic() + 60
        reaped = False
        try:
            while time.monotonic() < deadline:
                waited, status = os.waitpid(pid, os.WNOHANG)
                if waited:
                    reaped = True
                    self.assertEqual(73, os.waitstatus_to_exitcode(status))
                    return
                time.sleep(.02)
            self.fail('owned child boundary timeout')
        finally:
            if not reaped:
                self.cleanup_owned(pid)

    def test_all_entries_are_validated_before_any_restore(self):
        h = self.configured()
        self.interrupted(h, lambda path: path.parent.name == 'cases' and path.name.endswith('.next.json'))
        txndir = self.transaction_dir(h, 'project')
        backups = sorted(txndir.glob('*.bak'))
        self.assertGreaterEqual(len(backups), 2)
        for mutation in ('late-backup', 'late-journal', 'extra', 'hardlink', 'symlink'):
            with self.subTest(mutation=mutation):
                target = backups[-1] if mutation != 'late-journal' else txndir / 'journal.json'
                raw = target.read_bytes()
                extra = txndir / 'extra'
                if mutation in ('late-backup', 'late-journal'):
                    target.write_bytes(raw + b' ')
                elif mutation == 'extra':
                    extra.mkdir()
                elif mutation == 'hardlink':
                    os.link(target, h.f.base / 'backup-link')
                else:
                    target.unlink()
                    target.symlink_to(backups[0])
                try:
                    self.assert_refused(h)
                finally:
                    if mutation == 'extra':
                        extra.rmdir()
                    elif mutation == 'hardlink':
                        (h.f.base / 'backup-link').unlink()
                    else:
                        if target.is_symlink():
                            target.unlink()
                        target.write_bytes(raw)
                        target.chmod(0o600)
        h.assert_complete(self.resume(h))

    def test_foreign_extra_and_source_only_journals_never_recover(self):
        h = self.configured()
        self.interrupted(h, lambda path: path.parent.name == 'cases' and path.name.endswith('.next.json'))
        txndir = self.transaction_dir(h, 'project')
        # Real ordinary producer journal retained by a real rollback failure.
        # The ordinary engine itself generates the foreign bytes; no fabricated
        # receipt or claimed active descriptor is used as migration authority.
        foreign_store = h.f.base / 'foreign-store'
        foreign_store.mkdir()
        output = foreign_store / 'output'
        output.write_bytes(b'old')
        atomic = e._atomic_write_bytes
        def fail_restore(path, raw):
            if path == output and raw == b'old':
                raise OSError('synthetic foreign rollback failure')
            return atomic(path, raw)
        with mock.patch.object(e, '_atomic_write_bytes', side_effect=fail_restore):
            with self.assertRaises(OSError):
                e.apply_file_transaction(foreign_store, {output: b'new'}, transaction_store=foreign_store,
                    validator=lambda: ['synthetic foreign failure'])
        pending = foreign_store / '.transactions'
        for location in (
                txndir.parent / ('f' * 32), h.f.store / '.transactions',
                h.f.sources / ('a' * 16) / '.transactions'):
            with self.subTest(location=location.relative_to(h.f.base)):
                if location == txndir.parent / ('f' * 32):
                    child = next(pending.iterdir())
                    child.rename(location)
                    self.assert_refused(h)
                    location.rename(child)
                else:
                    self.assertFalse(location.exists())
                    info = location.parent.stat()
                    pending.rename(location)
                    self.assert_refused(h)
                    location.rename(pending)
                    os.utime(location.parent, ns=(info.st_atime_ns, info.st_mtime_ns))
        h.assert_complete(self.resume(h))
        source_only = self.configured(declared=False)
        self.interrupted(source_only, lambda path: path.parent.name == 'cases' and path.name.endswith('.next.json'))
        location = source_only.current.store / '.transactions'
        self.assertNotIn(str(source_only.current.store),
            {domain['store'] for domain in source_only.f.original['destinations'].values()})
        self.assertFalse(location.exists())
        pending.rename(location)
        self.assert_refused(source_only)
        location.rename(pending)
        source_only.assert_complete(self.resume(source_only))

    def test_recovery_authority_private_layout_and_physical_ownership_are_closed(self):
        h = self.prepared()
        files = h.files()
        summary_path = h.f.jobpath / 'job.json'
        for mutation in ('extra-private', 'phase', 'missing-blob', 'wrong-fd', 'missing-preparation'):
            with self.subTest(mutation=mutation):
                target = h.f.jobpath / 'unowned.tmp'
                if mutation == 'extra-private':
                    target.write_bytes(b'unknown')
                elif mutation == 'phase':
                    summary = h.summary()
                    summary['phase'] = 'unknown'
                    summary_path.write_bytes(e._json_bytes(summary))
                elif mutation == 'missing-blob':
                    target = next((h.f.jobpath / 'blobs').iterdir())
                    target.unlink()
                elif mutation == 'missing-preparation':
                    target = h.f.jobpath / 'domains/user/prepared.json'
                    target.unlink()
                try:
                    if mutation == 'wrong-fd':
                        from contextlib import contextmanager
                        lock = e._posix_writer_lock
                        @contextmanager
                        def wrong(root, deadline):
                            with lock(root, deadline):
                                fd = os.open(h.f.home, os.O_RDONLY | os.O_DIRECTORY)
                                try:
                                    yield fd
                                finally:
                                    os.close(fd)
                        with mock.patch.object(e, '_posix_writer_lock', side_effect=wrong):
                            self.assert_refused(h)
                    else:
                        self.assert_refused(h)
                finally:
                    if mutation == 'extra-private':
                        target.unlink()
                    elif mutation == 'phase':
                        summary_path.write_bytes(files['job.json'])
                    elif mutation in ('missing-blob', 'missing-preparation'):
                        target.write_bytes(files[target.relative_to(h.f.jobpath).as_posix()])
                        target.chmod(0o600)
        preparation_path = h.f.jobpath / 'domains/user/prepared.json'
        original_preparation = preparation_path.read_bytes()
        import copy
        for mutation in ('traversal', 'transaction-id', 'confinement', 'owned-parent', 'journal-identity'):
            with self.subTest(semantic_claim=mutation):
                value = json.loads(original_preparation)
                if mutation == 'traversal':
                    value['changes'][-1]['relative_to_confinement'] = '../escape'
                elif mutation == 'transaction-id':
                    value['transaction_id'] = 'alternate/transaction'
                elif mutation == 'confinement':
                    value['confinement'] = str(h.f.home)
                elif mutation == 'owned-parent':
                    value['owned_directories'][-1]['parent_inode'] += 1
                else:
                    value['expected_before']['journal']['target_identities'][-1]['device'] = True
                altered = e._json_bytes(value)
                summary = copy.deepcopy(json.loads(files['job.json']))
                summary['domains']['user']['prepared_sha256'] = c._sha(altered)
                preparation_path.write_bytes(altered)
                summary_path.write_bytes(e._json_bytes(summary))
                self.assert_refused(h)
                preparation_path.write_bytes(original_preparation)
                summary_path.write_bytes(files['job.json'])
        for malformed in (None, [], 1):
            with self.subTest(domains=malformed):
                summary = json.loads(files['job.json'])
                summary['domains'] = malformed
                summary_path.write_bytes(e._json_bytes(summary))
                self.assert_refused(h)
                summary_path.write_bytes(files['job.json'])
        for action in (None, [], 'inspect', 'rollback'):
            with self.subTest(action=action), mock.patch.object(c, '_ownership') as owner:
                with self.assertRaises(ValueError):
                    b._coordinate_stores(**dict(h.request(), action=action))
                owner.assert_not_called()
        h.assert_complete(self.resume(h))

    def test_changed_outputs_context_sources_and_prior_prefix_fail_closed(self):
        h = self.configured()
        self.interrupted(h, lambda path: path.parent.name == 'cases' and path.name.endswith('.next.json'))
        root = Path(h.f.original['destinations']['project']['root'])
        store = root / '.session-learning'
        targets = [next((store / 'cases').glob('*.next.json')), root / 'AGENTS.md',
                   store / 'config.local.json', next(h.f.sources.rglob('*.json')),
                   next((store / 'receipts').glob('*.json')), h.f.store / 'index.md',
                   next((store / 'lessons').glob('*.json'))]
        for target in targets:
            with self.subTest(changed=target.relative_to(h.f.base)):
                raw, info = target.read_bytes(), target.stat()
                target.write_bytes(raw + b' ')
                self.assert_refused(h)
                target.write_bytes(raw)
                os.utime(target, ns=(info.st_atime_ns, info.st_mtime_ns))
        target = root / 'CLAUDE.md'
        self.assertFalse(target.exists())
        target.write_bytes(b'unrelated new protected context')
        self.assert_refused(h)
        target.unlink()
        for path in (store, h.f.store):
            with self.subTest(replaced_root=path.name):
                stash = path.with_name(path.name + '-original')
                path.rename(stash)
                path.mkdir()
                for child in list(stash.iterdir()):
                    child.rename(path / child.name)
                try:
                    self.assert_refused(h)
                finally:
                    for child in list(path.iterdir()):
                        child.rename(stash / child.name)
                    path.rmdir()
                    stash.rename(path)
        extra = store / 'unexpected'
        extra.write_bytes(b'unrelated')
        self.assert_refused(h)
        extra.unlink()
        # Source bytes and historical endpoints are unchanged after deliberate
        # fixture drift; reset only the helper's timestamp-sensitive oracle.
        self.assertEqual({k: v[-1] for k, v in h.sources.items()},
                         {k: v[-1] for k, v in h.f.subtree(h.f.sources).items()})
        h.sources = h.f.subtree(h.f.sources)
        h.assert_complete(self.resume(h))

    def test_repeated_queries_source_destination_and_late_foreign_journal(self):
        for drift in ('context', 'source', 'foreign', 'source-only-subroot'):
            with self.subTest(drift=drift):
                h = self.configured(declared=drift != 'source-only-subroot')
                self.interrupted(h, lambda path: path.parent.name == 'cases' and path.name.endswith('.next.json'))
                store = Path(h.f.original['destinations']['project']['store'])
                root = store.parent
                build, reads, queries, fired, snapshots = m._build_plan, [], [], [], []
                read = c._read_checked
                def actual(path, *args, **kwargs):
                    reads.append(Path(path))
                    return read(path, *args, **kwargs)
                # Produce real foreign journal bytes with ordinary rollback
                # failure, held outside every declared role until late injection.
                foreign = h.f.base / 'late-foreign'
                foreign.mkdir()
                target = foreign / 'target'
                target.write_bytes(b'before')
                atomic = e._atomic_write_bytes
                def failed_restore(path, raw):
                    if path == target and raw == b'before':
                        raise OSError('foreign rollback retained')
                    return atomic(path, raw)
                with mock.patch.object(e, '_atomic_write_bytes', side_effect=failed_restore):
                    with self.assertRaises(OSError):
                        e.apply_file_transaction(foreign, {target: b'after'}, transaction_store=foreign,
                                                 validator=lambda: ['stop'])
                pending = next((foreign / '.transactions').iterdir())
                def checked_build(**kwargs):
                    tree = kwargs['_tree_reader']
                    context = kwargs.get('_context_reader')
                    if context is None:
                        return build(**kwargs)
                    def repeated(path):
                        result = tree(path)
                        queries.append(path)
                        trigger = (path == h.current.store / '.transactions'
                            if drift == 'source-only-subroot' else path == store and queries.count(store) == 2)
                        if trigger and not fired:
                            fired.append(True)
                            if drift == 'context':
                                path = root / 'AGENTS.md'
                                path.write_bytes(path.read_bytes() + b' ')
                            elif drift == 'source':
                                path = next(h.f.sources.rglob('*.json'))
                                path.write_bytes(path.read_bytes() + b' ')
                            elif drift == 'source-only-subroot':
                                pending.parent.rename(h.current.store / '.transactions')
                            else:
                                pending.rename(store / '.transactions' / pending.name)
                            snapshots.append(h.f.snapshot_nodes())
                        return result
                    return build(**dict(kwargs, _tree_reader=repeated))
                with mock.patch.object(m, '_build_plan', side_effect=checked_build), \
                        mock.patch.object(c, '_read_checked', side_effect=actual), \
                        mock.patch.object(e, '_rollback_owned_file_transaction') as rollback, \
                        mock.patch.object(e, '_apply_guarded_file_transaction') as forward:
                    with self.assertRaises(ValueError):
                        self.resume(h)
                    rollback.assert_not_called()
                    forward.assert_not_called()
                self.assertEqual([True], fired)
                self.assertEqual(snapshots[0], h.f.snapshot_nodes())
                self.assertGreaterEqual(queries.count(store), 2)
                if drift == 'source-only-subroot':
                    self.assertIn(h.current.store / '.transactions', queries)
                else:
                    self.assertTrue(any(path.is_relative_to(store / 'receipts') for path in reads))
                    self.assertTrue(any(path.is_relative_to(h.f.sources) for path in reads))

    def test_rollback_failure_and_partial_cleanup_preserve_evidence(self):
        for failure in ('restore', 'cleanup', 'metadata-replacement'):
            with self.subTest(failure=failure):
                h = self.configured(existing_context=True)
                self.interrupted(h, lambda path: path.name == 'CLAUDE.md')
                txndir = self.transaction_dir(h, 'project')
                metadata = {p.name: p.read_bytes() for p in txndir.iterdir()}
                atomic, unlink = e._atomic_write_bytes, Path.unlink
                cause = OSError('synthetic ' + failure + ' IO failure')
                def failed_restore(path, raw):
                    if path.name == 'CLAUDE.md':
                        if failure == 'restore':
                            raise cause
                        result = atomic(path, raw)
                        if failure == 'metadata-replacement':
                            journal = txndir / 'journal.json'
                            temporary = h.f.base / 'replacement-journal'
                            temporary.write_bytes(journal.read_bytes())
                            temporary.chmod(0o600)
                            os.replace(temporary, journal)
                        return result
                    return atomic(path, raw)
                def failed_cleanup(path, *args, **kwargs):
                    if path == txndir / 'journal.json':
                        raise cause
                    return unlink(path, *args, **kwargs)
                with mock.patch.object(e, '_atomic_write_bytes', side_effect=failed_restore if failure != 'cleanup' else atomic), \
                        mock.patch.object(Path, 'unlink', failed_cleanup if failure == 'cleanup' else unlink), \
                        mock.patch.object(e, '_apply_guarded_file_transaction') as forward:
                    with self.assertRaises(b._StoreProgressUnconfirmed) as caught:
                        self.resume(h)
                    forward.assert_not_called()
                if failure != 'metadata-replacement':
                    self.assertIs(cause, caught.exception.__cause__)
                else:
                    self.assertIsInstance(caught.exception.__cause__, ValueError)
                self.assertEqual((), caught.exception.canonical_publications)
                self.assertEqual(['user'], [row['destination'] for row in caught.exception.completed_outcomes])
                prior = caught.exception.completed_outcomes[0]
                self.assertEqual('published-recorded', prior['status'])
                self.assertEqual(json.loads(h.files()['domains/user/prepared.json'])['transaction_id'], prior['transaction_id'])
                self.assertEqual(h.summary()['domains']['user']['committed_sha256'], prior['committed_sha256'])
                if failure != 'cleanup':
                    self.assertEqual(metadata, {p.name: p.read_bytes() for p in txndir.iterdir()})
                    h.assert_complete(self.resume(h))
                else:
                    self.assertTrue((txndir / 'journal.json').exists())
                    self.assertLess(len(list(txndir.iterdir())), len(metadata))
                    self.assert_refused(h)  # Unknown partial cleanup is maintenance-only.

    def test_bookkeeping_faults_and_real_terminal_proofs_report_actual_effects(self):
        for failure in ('receipt', 'replace', 'fsync', 'readback-source', 'authority', 'canonical-authority', 'canonical-exit', 'private-exit'):
            with self.subTest(failure=failure):
                h = self.prepared()
                exclusive, replace, fsync, read = c._exclusive, os.replace, c._fsync_directory, c._read_checked
                owner, lock = c._ownership, e._posix_writer_lock
                source = next(h.f.sources.rglob('*.json'))
                cause, fired = OSError('synthetic ' + failure), []
                def create(path, raw):
                    if failure == 'receipt' and path.name == 'committed.json':
                        fired.append(True)
                        raise cause
                    return exclusive(path, raw)
                def swap(src, dst):
                    if failure == 'replace' and Path(src).name == '.job.json.completing':
                        fired.append(True)
                        raise cause
                    return replace(src, dst)
                def barrier(path):
                    if failure == 'fsync' and path == h.f.jobpath and h.summary()['domains']['user']['state'] == 'committed':
                        fired.append(True)
                        raise cause
                    return fsync(path)
                def acquire(path, *args, **kwargs):
                    result = read(path, *args, **kwargs)
                    if Path(path).name == 'committed.json' and not fired:
                        if failure == 'readback-source':
                            fired.append(True)
                            source.write_bytes(source.read_bytes() + b' ')
                        elif failure == 'authority':
                            fired.append(True)
                            self.rehash_selected_authority(h)
                    return result
                from contextlib import contextmanager, ExitStack
                @contextmanager
                def canonical(root, deadline):
                    with lock(root, deadline) as fd:
                        yield fd
                        if failure == 'canonical-authority':
                            fired.append(True)
                            self.rehash_selected_authority(h)
                        if failure == 'canonical-exit':
                            fired.append(True)
                            raise cause
                @contextmanager
                def private(base):
                    with owner(base):
                        yield
                        if failure == 'private-exit':
                            fired.append(True)
                            raise cause
                with ExitStack() as stack:
                    for obj, name, callback in ((c, '_exclusive', create), (os, 'replace', swap),
                            (c, '_fsync_directory', barrier), (c, '_read_checked', acquire),
                            (c, '_ownership', private), (e, '_posix_writer_lock', canonical)):
                        stack.enter_context(mock.patch.object(obj, name, side_effect=callback))
                    with self.assertRaises(b._StoreProgressUnconfirmed) as caught:
                        self.resume(h)
                self.assertTrue(fired)
                self.assertEqual(('user',), caught.exception.canonical_publications)
                self.assertEqual((), caught.exception.recovered_publications)
                for path, raw in h.oracles['user']['changes'].items():
                    self.assertEqual(raw, path.read_bytes() if path.exists() else None)
                if failure not in ('readback-source', 'authority', 'canonical-authority'):
                    self.assertIs(cause, caught.exception.__cause__)
                if failure in ('receipt', 'fsync', 'canonical-exit', 'private-exit'):
                    h.assert_complete(self.resume(h))
                elif failure == 'readback-source':
                    self.assert_refused(h)
                elif failure in ('authority', 'canonical-authority'):
                    # Fully consistent replacement is valid Option A before a
                    # NEW invocation, but cannot replace captured authority.
                    h.assert_complete(self.resume(h))
                else:
                    self.assert_refused(h)  # Unknown summary temp stays maintenance-only.

    def rehash_selected_authority(self, h):
        import copy
        state = c._acquire_store_recovery(home_dir=h.f.home, job_id=h.f.job_id)
        auth = json.loads(h.f.authfile.read_bytes())
        auth['review_reference'] += ' equivalent late verified assertion'
        authraw = e._json_bytes(auth)
        job = copy.deepcopy(state.original_job)
        job['authorization_sha256'] = c._sha(authraw)
        value = state.evidence['user']
        prepared, blobs = c._prefix_evidence(state.plan, job, state.baselines, 'user',
            value['transaction_id'], value['expected_before']['journal']['target_identities'],
            (), value['owned_directories'])
        raw = e._json_bytes(prepared)
        completion = e._json_bytes(c._prefix_completion(raw, state.plan, job, prepared, state.baselines, ()))
        summary = h.summary()
        summary['authorization_sha256'] = c._sha(authraw)
        summary['domains']['user']['prepared_sha256'] = c._sha(raw)
        if summary['domains']['user']['state'] == 'committed':
            summary['domains']['user']['committed_sha256'] = c._sha(completion)
        values = {'authorization.json': authraw, 'job.json': e._json_bytes(summary),
                  'domains/user/prepared.json': raw, 'domains/user/committed.json': completion}
        h.f.authfile.write_bytes(authraw)
        for path in (h.f.jobpath / 'blobs').iterdir():
            path.unlink()
        values.update({'blobs/' + key: content for key, content in blobs.items()})
        for key, content in values.items():
            path = h.f.jobpath / key
            path.write_bytes(content)
            path.chmod(0o600)

    def killed_owned(self, action, boundary, *, unlink_boundary=None):
        import select
        read_fd, write_fd = os.pipe()
        pid = os.fork()
        if pid == 0:
            os.close(read_fd)
            os.setsid()  # Only this synthetic fixture's child/descendants.
            atomic, unlink = e._atomic_write_bytes, Path.unlink
            def handshake():
                os.write(write_fd, b'authoritative-boundary')
                while True:
                    signal.pause()
            def stopped(path, raw):
                atomic(path, raw)
                if boundary(path, raw):
                    handshake()
            def removed(path, *args, **kwargs):
                unlink(path, *args, **kwargs)
                if unlink_boundary is not None and unlink_boundary(path):
                    handshake()
            try:
                with mock.patch.object(e, '_atomic_write_bytes', side_effect=stopped), \
                        mock.patch.object(Path, 'unlink', removed):
                    action()
            except BaseException:
                os._exit(74)
            os._exit(75)
        os.close(write_fd)
        reaped = False
        try:
            ready, _, _ = select.select([read_fd], [], [], 60)
            self.assertTrue(ready, 'owned producer handshake timeout')
            self.assertEqual(b'authoritative-boundary', os.read(read_fd, 64))
            os.killpg(pid, signal.SIGKILL)
            deadline = time.monotonic() + 60
            while time.monotonic() < deadline:
                waited, status = os.waitpid(pid, os.WNOHANG)
                if waited:
                    reaped = True
                    self.assertEqual(-signal.SIGKILL, os.waitstatus_to_exitcode(status))
                    return
                time.sleep(.02)
            self.fail('owned producer reap timeout')
        finally:
            os.close(read_fd)
            if not reaped:
                self.cleanup_owned(pid, group=True)

    def test_owned_child_interruption_and_interrupted_rollback_resume(self):
        for boundary in ('case-before-lesson', 'all-after-context'):
            with self.subTest(boundary=boundary):
                h = self.configured(existing_context=boundary == 'all-after-context')
                self.killed_owned(h.run, lambda path, raw:
                    (path.parent.name == 'cases' and path.name.endswith('.next.json'))
                    if boundary == 'case-before-lesson' else path.name == 'CLAUDE.md')
                store = Path(h.f.original['destinations']['project']['store'])
                self.assertTrue(list((store / 'cases').glob('*.next.json')))
                if boundary == 'case-before-lesson':
                    self.assertFalse(list((store / 'lessons').glob('*.next.json')))
                prepared_raw = h.files()['domains/project/prepared.json']
                txndir = self.transaction_dir(h, 'project')
                metadata = {p.name: p.read_bytes() for p in txndir.iterdir()}
                if boundary == 'all-after-context':
                    context = store.parent / 'CLAUDE.md'
                    inode = context.stat().st_ino
                    original = b._baseline_bytes(h.f.original, 'project', h.originals['project'])[1]['CLAUDE.md']
                    self.killed_owned(lambda: self.resume(h), lambda path, raw: path == context and raw == original)
                    self.assertNotEqual(inode, context.stat().st_ino)
                else:
                    self.killed_owned(lambda: self.resume(h), lambda path, raw: False,
                        unlink_boundary=lambda path: path.parent.name == 'cases' and path.name.endswith('.next.json'))
                self.assertEqual(metadata, {p.name: p.read_bytes() for p in txndir.iterdir()})
                with h.lifetimes() as calls, mock.patch.object(e, 'recover_transactions', side_effect=AssertionError('generic recovery')):
                    h.assert_complete(self.resume(h))
                self.assertEqual(['project'], calls)
                self.assertEqual(prepared_raw, h.files()['domains/project/prepared.json'])
                self.assertEqual(tuple(h.order), m._validate_transition(h.f.raw, h.f.sha,
                    dict(schema_version=1, kind='committed-prefix-v1', completed=list(h.order),
                         baselines=h.originals), home_dir=h.f.home).completed)
