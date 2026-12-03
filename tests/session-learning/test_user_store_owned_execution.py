"""Actual first-domain composition; no runtime publisher or reusable write grant.

All producer/core operations use disposable synthetic fixtures. Existing behavior
may be green on its first characterization run; no missing-feature RED is claimed.
"""
import copy
from contextlib import ExitStack, contextmanager
import hashlib
import json
import os
from pathlib import Path
import stat
import unittest
from unittest import mock

import test_user_store_owned_scaffolds as owned
import test_user_store_active_transition as active_tests

c, b, m, e = owned.c, owned.b, owned.m, owned.e


class OwnedExecutionTests(unittest.TestCase):
    base: Path
    home: Path
    store: Path
    project: Path
    sources: Path
    planfile: Path
    authfile: Path
    jobpath: Path
    job_id: str
    sha: str
    raw: bytes
    original: dict
    transition: dict
    prepared: dict
    setUp = owned.OwnedScaffoldTests.setUp
    seed = owned.OwnedScaffoldTests.seed
    save = owned.OwnedScaffoldTests.save
    snapshot = owned.OwnedScaffoldTests.snapshot
    snapshot_nodes = owned.OwnedScaffoldTests.snapshot_nodes
    authorization = owned.OwnedScaffoldTests.authorization
    reviewed = owned.OwnedScaffoldTests.reviewed
    kwargs = owned.OwnedScaffoldTests.kwargs
    job = owned.OwnedScaffoldTests.job
    request = owned.OwnedScaffoldTests.request
    owned = owned.OwnedScaffoldTests.owned

    def validate(self, descriptor):
        before = self.snapshot_nodes()
        with ExitStack() as stack:
            for obj, names in ((c, ('_ownership', '_mkdirs', '_exclusive', '_fsync_directory',
                                    '_persist_domain_prearm', '_write_prearm_files', '_owned_domain_prearm')),
                    (e, ('recover_transactions', 'writer_lock', '_checked_writer_lock', '_posix_writer_lock',
                         'apply_file_transaction', '_apply_file_transaction', '_apply_guarded_file_transaction',
                         '_atomic_write_bytes', 'init_user_store'))):
                for name in names:
                    stack.enter_context(mock.patch.object(obj, name,
                        side_effect=AssertionError('validator attempted writer/lock/recovery: ' + name)))
            try:
                return b._validate_active_domain(**self.kwargs(action='apply'), original_raw=self.raw,
                    destination='user', active_transaction=descriptor)
            finally:
                self.assertEqual(before, self.snapshot_nodes())

    @contextmanager
    def lifetimes(self):
        """Transparent observation of the existing actual contexts and first FD."""
        self.events, self.live, self.fds = [], set(), []
        ownership, posix, checked = c._ownership, e._posix_writer_lock, e._checked_writer_lock
        write, forward, atomic, sync = c._write_prearm_files, c._read_forward_inputs, e._atomic_write_bytes, os.fsync

        @contextmanager
        def private(base):
            with ownership(base):
                self.assertEqual(set(), self.live)
                self.live.add('private')
                self.events.append('private-enter')
                try:
                    yield
                finally:
                    self.live.remove('private')
                    self.events.append('private-exit')

        @contextmanager
        def canonical(root, deadline):
            if Path(root) != self.store:
                # A separate, real B fixture lock is not A's ownership proof.
                with posix(root, deadline) as fd:
                    yield fd
                return
            self.assertEqual({'private'}, self.live)
            with posix(root, deadline) as fd:
                self.fds.append(fd)
                self.live.add('canonical')
                self.events.append('canonical-enter')
                try:
                    yield fd
                finally:
                    self.live.remove('canonical')
                    self.events.append('canonical-exit')

        @contextmanager
        def checked_lock(*args, **kwargs):
            with checked(*args, **kwargs) as binding:
                if binding.root != self.store:
                    yield binding
                    return
                self.assertEqual(c._identity(self.store), binding.identity)
                self.assertEqual(self.store, binding.root)
                self.events.append('checked-enter')
                yield binding
                self.events.append('checked-exit')

        def persisted(**kwargs):
            self.assert_live()
            result = write(**kwargs)
            self.events.append('persisted')
            return result

        def readback(**kwargs):
            result = forward(**kwargs)
            if 'persisted' in self.events:
                self.assert_live()
                self.events.append('readback')
            return result

        def fsync(fd):
            result = sync(fd)
            if self.live == {'private', 'canonical'}:
                self.events.append('file-fsync' if stat.S_ISREG(os.fstat(fd).st_mode) else 'dir-fsync')
            return result

        def payload(path, raw):
            if self.store not in Path(path).parents:
                return atomic(path, raw)
            self.assert_live()
            self.assertIn('core-entry', self.events)
            self.assertLess(self.events.index('persisted'), self.events.index('core-entry'))
            self.assertLess(self.events.index('readback'), self.events.index('core-entry'))
            self.assertIn('file-fsync', self.events[:self.events.index('persisted')])
            self.assertIn('dir-fsync', self.events[:self.events.index('persisted')])
            result = atomic(path, raw)
            self.assert_live()
            self.events.append('core-write')
            return result

        with ExitStack() as stack:
            for obj, name, replacement in ((c, '_ownership', private),
                    (e, '_posix_writer_lock', canonical), (e, '_checked_writer_lock', checked_lock),
                    (c, '_write_prearm_files', persisted), (c, '_read_forward_inputs', readback),
                    (e, '_atomic_write_bytes', payload), (os, 'fsync', fsync)):
                stack.enter_context(mock.patch.object(obj, name, side_effect=replacement))
            stack.enter_context(mock.patch.object(e, 'recover_transactions',
                side_effect=AssertionError('guarded composition attempted generic recovery')))
            try:
                yield
            finally:
                self.assertEqual(set(), self.live)
                self.assertEqual(1, len(self.fds))
                for fd in self.fds:
                    with self.assertRaises(OSError):
                        os.fstat(fd)
                self.assertLess(self.events.index('canonical-exit'), self.events.index('private-exit'))

    def assert_released(self):
        before = self.snapshot_nodes()
        with c._ownership(c._base(self.home)), e._checked_writer_lock(self.store,
                expected_identity=c._identity(self.store), timeout_seconds=0.1):
            pass
        self.assertEqual(before, self.snapshot_nodes())

    def assert_live(self):
        self.assertEqual({'private', 'canonical'}, self.live)
        self.assertEqual(1, len(self.fds))
        info = os.fstat(self.fds[0])
        self.assertTrue(stat.S_ISDIR(info.st_mode))
        self.assertEqual(c._identity(self.store), (info.st_dev, info.st_ino))
        if hasattr(self, 'evidence'):
            binding = self.evidence['lock_binding']
            self.assertEqual((binding['device'], binding['inode']), (info.st_dev, info.st_ino))

    def hydrate(self, yielded):
        self.assert_live()
        jobraw, rawplan, authraw, preparedraw = c._read_forward_inputs(home_dir=self.home, job_id=self.job_id)
        self.assertEqual((self.raw, yielded), (rawplan, preparedraw))
        self.assertEqual(self.authfile.read_bytes(), authraw)
        self.assertEqual(2, json.loads(authraw)['schema_version'])
        # Decode the actual persisted closure, not the context yield's JSON type.
        value, baselines, blobs = c._decode_prearm(preparedraw, self.original, json.loads(jobraw),
            lambda reference: (self.jobpath / reference).read_bytes())
        self.assertEqual(self.transition['baselines'], baselines)
        self.assertEqual(set(self.original['destinations']), set(baselines))
        self.assertEqual(blobs, {path.name: path.read_bytes() for path in (self.jobpath / 'blobs').iterdir()})
        self.assertEqual(yielded, (self.jobpath / 'domains/user/prepared.json').read_bytes())
        self.evidence = value
        self.assertRegex(value['transaction_id'], r'\A[0-9a-f]{32}\Z')
        self.assertEqual(str(self.store), value['confinement'])
        self.assertEqual(str(self.store), value['lock_binding']['path'])
        self.assertEqual(str(self.store), value['owned_directories'][0]['path'])
        self.assert_live()
        self.private_before_core = {path.relative_to(self.jobpath).as_posix():
            (path.stat().st_dev, path.stat().st_ino, path.read_bytes() if path.is_file() else None)
            for path in self.jobpath.rglob('*')}
        def blob(reference):
            return None if reference is None else blobs[c._blob_reference(reference)]
        self.preimages = {self.store / row['relative_to_confinement']: blob(row['before_blob'])
                          for row in value['changes']}
        self.candidates = {self.store / row['relative_to_confinement']: blob(row['after_blob'])
                           for row in value['changes']}
        independently_prepared = b._prepare_domain(self.original, self.sha, 'user',
            baseline=baselines['user'])
        self.assertEqual(independently_prepared['changes'], self.candidates)
        self.expected_journal = blob(value['expected_after']['journal']['journal_blob'])
        return value

    def assert_private_unchanged(self):
        self.assertEqual(self.private_before_core, {path.relative_to(self.jobpath).as_posix():
            (path.stat().st_dev, path.stat().st_ino, path.read_bytes() if path.is_file() else None)
            for path in self.jobpath.rglob('*')})
        job = json.loads((self.jobpath / 'job.json').read_bytes())
        self.assertEqual('applying', job['phase'])
        self.assertEqual('prepared', job['domains']['user']['state'])
        self.assertEqual(hashlib.sha256((self.jobpath / 'domains/user/prepared.json').read_bytes()).hexdigest(),
                         job['domains']['user']['prepared_sha256'])
        self.assertFalse((self.store / 'ready.json').exists())

    def check_callback(self, descriptor):
        self.assert_live()
        self.assertIn('core-write', self.events)
        self.assertEqual(self.evidence['transaction_id'], descriptor.transaction_id)
        self.assertEqual((self.store, self.store, self.store / '.transactions' / descriptor.transaction_id),
                         (descriptor.root, descriptor.transaction_store, descriptor.transaction_dir))
        self.assertEqual(self.expected_journal, descriptor.journal_raw)
        self.assertEqual(self.expected_journal, (descriptor.transaction_dir / 'journal.json').read_bytes())
        journal = json.loads(self.expected_journal)
        self.assertEqual(1, journal['transaction_schema_version'])
        effective = tuple(sorted((path, raw) for path, raw in self.candidates.items()
                                 if raw != self.preimages[path]))
        self.assertEqual(effective, descriptor.changes)
        for path, raw in self.candidates.items():
            self.assertEqual(raw, path.read_bytes() if path.exists() else None)
        expected_children = {'journal.json'}
        for row in journal['files']:
            if row['backup'] is not None:
                expected_children.add(row['backup'])
                self.assertEqual(self.preimages[self.store / row['path']],
                                 (descriptor.transaction_dir / row['backup']).read_bytes())
        self.assertEqual(expected_children, {path.name for path in descriptor.transaction_dir.iterdir()})
        self.assert_private_unchanged()

    def advanced(self):
        return dict(schema_version=1, kind='committed-prefix-v1', completed=['user'],
                    baselines=copy.deepcopy(self.transition['baselines']))

    def test_exact_17mib_absent_root_live_core_active_and_clean_c2(self):
        self.job(existing=False, large=True)
        self.assertFalse(self.store.exists())
        self.assertEqual(17 * 1024 * 1024, len(self.raw))
        self.assertEqual(64 * 1024 * 1024, c.PLAN_BYTES)
        self.assertEqual(256, c.MAX_DOMAINS)
        protected = self.snapshot_nodes()
        descriptors, observations = [], []
        with self.lifetimes():
            with self.owned() as raw:
                value = self.hydrate(raw)
                def callback(descriptor):
                    descriptors.append(descriptor)
                    self.check_callback(descriptor)
                    fresh = m.build_plan(home_dir=self.home, project_roots={'project': self.project})
                    self.assertIn('pending destination journal requires reviewed maintenance', fresh['blockers'])
                    self.assertTrue((self.store / 'lessons').is_dir())
                    with self.assertRaisesRegex(ValueError, 'source inventory or plan contract changed: blockers'):
                        m._validate_transition(self.raw, self.sha, self.advanced(), home_dir=self.home)
                    observed = self.validate(descriptor)
                    self.assertEqual((), observed.completed)
                    self.assertEqual('user', observed.active_domain)
                    self.assertEqual(value['transaction_id'], observed.transaction_id)
                    self.assertEqual(self.raw, observed.original_raw)
                    self.assertEqual(self.sha, observed.approved_plan_file_sha256)
                    self.assertEqual('not-granted', observed.authorization)
                    observations.append(observed)
                    return []
                self.events.append('core-entry')
                result = e._apply_guarded_file_transaction(self.store, self.candidates,
                    transaction_id=value['transaction_id'], transaction_store=self.store,
                    active_validator=callback)
                self.assertEqual([path for path, after in sorted(self.candidates.items())
                                  if after != self.preimages[path]], result)
                self.assert_live()
                self.assertFalse((self.store / '.transactions').exists())
                self.assertEqual(('user',), m._validate_transition(self.raw, self.sha,
                    self.advanced(), home_dir=self.home).completed)
                inventory, _, errors = m._tree(self.store)
                self.assertEqual([], errors)
                self.assertEqual(value['expected_after']['inventory'], inventory)
                self.assert_private_unchanged()
                with self.assertRaises((ValueError, OSError)):
                    self.validate(descriptors[0])
            self.assertEqual(1, len(observations))
        self.assert_released()
        self.assertEqual(self.raw, self.planfile.read_bytes())
        self.assertEqual(self.raw, (self.jobpath / 'approved-plan.json').read_bytes())
        # All original noncanonical/private entries, including source bytes and
        # context surfaces, remain exactly pinned; C2 checks the complete world.
        after = self.snapshot_nodes()
        private = c._base(self.home).relative_to(self.base).as_posix()
        canonical = self.store.relative_to(self.base).as_posix()
        parent = self.store.parent.relative_to(self.base).as_posix()
        def retained(nodes):
            # Creating the authorized root changes only its existing parent's
            # directory mtime, not that parent's identity/mode or any file bytes.
            return {k: (v[:3] + v[4:] if k == parent else v)
                    for k, v in nodes.items() if not k.startswith((private, canonical))}
        self.assertEqual(retained(protected), retained(after))
        before = self.snapshot_nodes()
        with mock.patch.object(c, '_ownership', side_effect=AssertionError('ARMED reacquired ownership')):
            with self.assertRaises(ValueError):
                with self.owned():
                    self.fail('clean core return is not private commit or resume authority')
        self.assertEqual(before, self.snapshot_nodes())

    def source_job(self, *, declared):
        """Real current project producer; its root precedes every original pin.

        No user store initialization or canonical-layout deletion. This borrows
        the accepted producer fixture module, not its discovered TestCase type.
        """
        current = active_tests.prearm.fixtures.transitions.current_fixtures
        fixture = current.CurrentLinkTests()
        fixture.setUp()
        self.addCleanup(fixture.doCleanups)
        fixture.fixture('project', confirmation=True)
        # Keep a genuine historical reference-only endpoint in canonical B.
        lesson_path = next((fixture.store / 'lessons').glob('*.json'))
        lesson = json.loads(lesson_path.read_bytes())
        lesson['provenance'] = lesson['provenance'][:1]
        lesson_path.write_bytes(e._json_bytes(lesson))
        incoming_lesson, incoming_evidence = fixture.seed()
        for folder, record in (('lessons', incoming_lesson), ('evidence', incoming_evidence)):
            # These two paths were just created by seed(), not producer config
            # or canonical layout. Name the independent incoming legacy data.
            path = fixture.sources / ('a' * 16) / folder / (record['id'] + '.json')
            path.unlink()
            record['id'] += '.incoming'
            if folder == 'lessons':
                record['provenance'][0]['evidence_id'] += '.incoming'
            fixture.write('a' * 16, folder, record)
        self.base, self.home, self.project, self.sources = fixture.base, fixture.home, fixture.root, fixture.sources
        self.store = self.home / '.agents/learning/user'
        self.planfile = self.base / 'owned-original.json'
        self.assertFalse(self.store.exists())
        plan = fixture.approve(fixture.build(project_roots={'project': self.project} if declared else {}))
        for row in plan['records']:
            row['review'] = dict(disposition='general', reason='Explicit isolated incoming user review',
                targets=[dict(destination='user', id=row['record']['id'],
                              payload=copy.deepcopy(row['record']), publish_approved=False)])
        self.assertTrue(m.validate_plan(plan, home_dir=self.home)['complete'])
        self.save(plan)
        self.original, self.raw = copy.deepcopy(plan), self.planfile.read_bytes()
        self.transition = dict(schema_version=1, kind='committed-prefix-v1', completed=[],
            baselines={name: b._capture_baseline(plan, name) for name in plan['destinations']})
        auth = self.authorization(retain_exact_copy_for_resume=True)
        self.prepared = c.prepare_job(plan_file=self.planfile, approved_plan_file_sha256=self.sha,
            authorization_file=self.authfile, home_dir=self.home)
        self.job_id, self.jobpath = auth['job_id'], Path(self.prepared['job_file']).parent
        self.assertEqual(declared, str(fixture.store) in [d['store'] for d in plan['destinations'].values()])
        self.assertTrue(fixture.store.is_dir())
        return fixture

    def subtree(self, root):
        paths = [root, *sorted(root.rglob('*'))]
        return {path.relative_to(root).as_posix():
            (path.lstat().st_mode, path.lstat().st_dev, path.lstat().st_ino,
             path.lstat().st_mtime_ns, path.read_bytes() if path.is_file() else None)
            for path in paths}

    def original_pins(self):
        c._check_owned_bindings(self.prepared['job']['initial_directory_bindings'],
            c._locations(self.original, self.home, self.sha, self.planfile, self.authfile),
            self.original, self.transition['baselines'], 'user', self.evidence['owned_directories'])

    def assert_failed_scaffold(self):
        self.assert_released()
        self.assertFalse((self.store / '.transactions').exists())
        for path, raw in self.preimages.items():
            self.assertEqual(raw, path.read_bytes() if path.exists() else None)
        for row in self.evidence['owned_directories']:
            self.assertEqual((row['device'], row['inode']), c._identity(Path(row['path'])))
        self.assertEqual([], list((self.store / '.import-completions').iterdir()))
        self.assert_private_unchanged()
        self.original_pins()
        before = self.snapshot_nodes()
        with mock.patch.object(c, '_ownership', side_effect=AssertionError('failed ARMED adopted')):
            with self.assertRaises(ValueError):
                with self.owned():
                    self.fail('failed core attempt authorized controller replay')
        self.assertEqual(before, self.snapshot_nodes())

    def test_foreign_real_pending_declared_and_source_only_preserved_after_own_rollback(self):
        for declared in (True, False):
            with self.subTest(declared=declared):
                if hasattr(self, 'evidence'):
                    del self.evidence
                fixture = self.source_job(declared=declared)
                foreign_snapshot = {}
                callbacks = []
                with self.lifetimes():
                    boundary = ('source inventory or plan contract changed: blockers' if declared
                                else 'invalid retained physical canonical inputs')
                    with self.assertRaisesRegex(ValueError, boundary):
                        with self.owned() as raw:
                            value = self.hydrate(raw)
                            def callback(descriptor):
                                self.check_callback(descriptor)
                                self.validate(descriptor)  # Fresh positive BEFORE foreign insertion.
                                callbacks.append(descriptor)
                                config = fixture.store / 'config.local.json'
                                old = config.read_bytes()
                                atomic = e._atomic_write_bytes
                                def interrupted_restore(path, content):
                                    result = atomic(path, content)
                                    if path == config and content == old:
                                        # An actual restore succeeded but durability completion
                                        # failed: retain the accepted core's journal/backups.
                                        raise OSError('isolated B rollback completion interruption')
                                    return result
                                def refuse_foreign(_):
                                    raise ValueError('isolated B validation interruption')
                                with e._checked_writer_lock(fixture.root,
                                        expected_identity=c._identity(fixture.root)), \
                                        mock.patch.object(e, '_atomic_write_bytes', side_effect=interrupted_restore):
                                    with self.assertRaisesRegex(OSError, 'rollback incomplete'):
                                        e._apply_guarded_file_transaction(fixture.root, {config: old + b' '},
                                            transaction_store=fixture.store, transaction_id='b' * 32,
                                            active_validator=refuse_foreign)
                                journal = fixture.store / '.transactions' / ('b' * 32)
                                self.assertTrue((journal / 'journal.json').is_file())
                                self.assertEqual(old, (journal / '0000.bak').read_bytes())
                                self.assertEqual(old, config.read_bytes())
                                self.original_pins()  # No absent-root appearance can mask B's guard.
                                fresh = fixture.build(project_roots={'project': self.project} if declared else {})
                                label = ('pending destination journal requires reviewed maintenance' if declared
                                         else 'pending current source journal requires reviewed maintenance')
                                self.assertEqual(1, fresh['blockers'].count(label))
                                foreign_snapshot.update(self.subtree(fixture.store))
                                self.validate(descriptor)  # Actual B/M guard -> actual A rollback.
                                return []
                            self.events.append('core-entry')
                            try:
                                e._apply_guarded_file_transaction(self.store, self.candidates,
                                    transaction_id=value['transaction_id'], transaction_store=self.store,
                                    active_validator=callback)
                            except ValueError:
                                self.assert_live()
                                self.assertFalse((self.store / '.transactions').exists())
                                self.assert_private_unchanged()
                                for target, before in self.preimages.items():
                                    self.assertEqual(before, target.read_bytes() if target.exists() else None)
                                raise
                    self.assertEqual(1, len(callbacks))
                self.assertEqual(foreign_snapshot, self.subtree(fixture.store))
                self.assert_failed_scaffold()
                self.assertEqual(foreign_snapshot, self.subtree(fixture.store))

    def test_fresh_protected_current_sources_refuse_inside_actual_callback_and_rollback(self):
        for mutation in ('raw-handoff', 'configuration-owner', 'reference-only', 'current-receipt'):
            with self.subTest(mutation=mutation):
                if hasattr(self, 'evidence'):
                    del self.evidence
                fixture = self.source_job(declared=False)
                reference = next(link['reference_sources'][0] for link in self.original['historical_links']
                                 if link['reference_sources'])
                path = {'raw-handoff': fixture.handoff,
                    'configuration-owner': fixture.sources / fixture.partition / 'staging/configuration-owner.json',
                    'reference-only': fixture.store / reference['path'],
                    'current-receipt': fixture.store / 'receipts' / fixture.handoff.name}[mutation]
                self.assertTrue(path.is_file())
                original = path.read_bytes()
                protected = {}
                callbacks = []
                with self.lifetimes():
                    with self.assertRaises(ValueError):
                        with self.owned() as raw:
                            value = self.hydrate(raw)
                            def callback(descriptor):
                                self.check_callback(descriptor)
                                self.validate(descriptor)
                                callbacks.append(descriptor)
                                path.write_bytes(original + b' ')
                                self.original_pins()
                                protected.update(self.subtree(fixture.store))
                                self.validate(descriptor)
                                return []
                            self.events.append('core-entry')
                            try:
                                e._apply_guarded_file_transaction(self.store, self.candidates,
                                    transaction_id=value['transaction_id'], transaction_store=self.store,
                                    active_validator=callback)
                            except ValueError:
                                self.assert_live()
                                self.assertFalse((self.store / '.transactions').exists())
                                self.assert_private_unchanged()
                                for target, before in self.preimages.items():
                                    self.assertEqual(before, target.read_bytes() if target.exists() else None)
                                raise
                    self.assertEqual(1, len(callbacks))
                self.assertEqual(original + b' ', path.read_bytes())
                self.assertEqual(protected, self.subtree(fixture.store))
                self.assert_failed_scaffold()
