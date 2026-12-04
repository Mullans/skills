"""Initial semantic RED at the existing whole-store controller boundary.

This checkpoint is deliberately not the finalization acceptance matrix. Compose
fixtures by module qualification so their TestCases are not rediscovered here.
"""
import unittest

import test_user_store_migration_coordination as stores


class MigrationFinalizationTests(unittest.TestCase):
    def test_real_nonempty_and_already_ready_finalize_last(self):
        for initially_ready in (False, True):
            with self.subTest(initially_ready=initially_ready):
                fixture = stores.StoreFixture(self, writing=('user',), projects=(),
                                              ready=initially_ready)
                marker = fixture.f.store / 'ready.json'
                before_ready = (marker.read_bytes(), marker.stat().st_ino) if initially_ready else None
                # Exercise the actual whole-job entry, never the stores-only fallback.
                controller = stores.b._coordinate_migration
                result = controller(**fixture.request())
                self.assertEqual(fixture.sources, fixture.f.subtree(fixture.f.sources))
                for path, expected in fixture.oracles['user']['changes'].items():
                    self.assertEqual(expected, path.read_bytes() if path.exists() else None)
                if before_ready is not None:
                    self.assertEqual(before_ready, (marker.read_bytes(), marker.stat().st_ino))
                self.assertEqual('finalized', result['status'])
                self.assertEqual('finalized', fixture.summary()['phase'])
                self.assertTrue(marker.is_file())
                self.assertEqual(stores.e.USER_STORE_READY,
                                 stores.c._closed_json(marker.read_bytes(), stores.c.READY_BYTES))
                history = stores.c._base(fixture.f.home) / 'history' / 'active.json'
                self.assertTrue(history.is_file())

class InitiallyReadyFinalizationTests(unittest.TestCase):
    def save_producer_job(self, fixture, plan):
        c, e = stores.c, stores.e
        raw = e._json_bytes(plan)
        approved = c._sha(raw)
        job_id = c._job_id(approved, fixture.home)
        planfile, authfile = fixture.base / 'reviewed-finalization.json', fixture.base / 'authority-finalization.json'
        planfile.write_bytes(raw)
        authfile.write_bytes(e._json_bytes(dict(schema_version=2,
            kind='reviewed-multidomain-migration-v2', approved_plan_file_sha256=approved,
            job_id=job_id, home=str(fixture.home), original_plan_path=str(planfile),
            actions=['apply', 'resume'], review_reference='synthetic reviewed ready migration',
            quiescence_acknowledged=True, retain_exact_copy_for_resume=True)))
        c.prepare_job(plan_file=planfile, approved_plan_file_sha256=approved,
            authorization_file=authfile, home_dir=fixture.home)
        return dict(original_raw=raw, approved_plan_file_sha256=approved, home_dir=fixture.home,
            job_id=job_id, authorization_file=authfile, action='apply')

    def test_actual_producer_history_dynamic_read_status(self):
        import test_user_store_effective_history as history
        fixture = history.interrupted_current(self)
        plan = fixture.approve(fixture.build())
        request = self.save_producer_job(fixture, plan)
        before = history.subtree(fixture.sources)
        ready = fixture.home / '.agents/learning/user/ready.json'
        ready_before = ready.read_bytes(), ready.stat().st_ino
        result = stores.b._coordinate_migration(**request)
        self.assertEqual('finalized', result['status'])
        selected = fixture.cli('read-draft', fixture.pending.stem)
        pending = fixture.cli('pending-drafts', '--summary')
        self.assertEqual('historical-committed-unfinalized', selected['effective_history']['historical_status'])
        self.assertNotIn(fixture.pending.stem, [row['id'] for row in pending['items']])
        self.assertEqual(before, history.subtree(fixture.sources))
        self.assertEqual(ready_before, (ready.read_bytes(), ready.stat().st_ino))
        self.assertFalse((stores.c._base(fixture.home) / 'jobs' / request['job_id'] / 'controls/readiness').exists())

    def test_legacy_held_source_role_preserves_forbidden_destination_overlap(self):
        import test_user_store_effective_history as history
        fixture = history.interrupted_current(self, legacy=True)
        user = fixture.home / '.agents/learning/user'
        for name in ('lessons', 'evidence', 'cases', '.import-completions', '.transactions'):
            (user / name).mkdir(parents=True, exist_ok=True)
        ready = user / 'ready.json'
        ready.write_bytes(stores.e._json_bytes(stores.e.USER_STORE_READY) + b' ')
        plan = fixture.build()
        for record in plan['records']:
            record['review'] = dict(disposition='hold', reason='Explicit private historical hold', targets=[])
        fixture.approve(plan)
        self.assertEqual('held', fixture.pending_link(plan)['review']['disposition'])
        # Historical checkpoint: this valid producer source used to be
        # misclassified as a publication canonical store. The supported source
        # role now passes; an ACTUAL publication destination there still fails.
        # Full held/mapped finalization lives in test_user_store_legacy_source_roles.
        before, sources = history.subtree(user), history.subtree(fixture.sources)
        approved = stores.c._sha(stores.e._json_bytes(plan))
        paths = stores.c._locations(plan, fixture.home, approved)
        self.assertIn(fixture.store, [p for k, p in paths.items() if k.startswith('legacy-source:')])
        import copy
        invalid = copy.deepcopy(plan)
        invalid['destinations']['user']['store'] = str(fixture.store)
        with self.assertRaisesRegex(ValueError, '^source and canonical stores overlap$'):
            stores.c._location_claims(invalid, fixture.home, stores.c._sha(stores.e._json_bytes(invalid)))
        self.assertEqual(before, history.subtree(user))
        self.assertEqual(sources, history.subtree(fixture.sources))
        self.assertFalse(stores.c._base(fixture.home).exists())

    def test_no_write_and_held_only_ready_and_stores_only_compatibility(self):
        for held in (False, True):
            with self.subTest(held=held):
                fixture = stores.StoreFixture(self, writing=('user',) if held else (),
                    projects=(), ready=True, prepare=not held)
                if held:
                    for record in fixture.f.original['records']:
                        record['review'] = dict(disposition='hold', reason='Private held-only review', targets=[])
                    fixture.h.save_job(fixture.f.original)
                before = fixture.f.subtree(fixture.f.store)
                source = fixture.f.subtree(fixture.f.sources) if fixture.f.sources.exists() else {}
                result = fixture.run()
                self.assertEqual('stores-complete-finalization-pending', result['status'])
                self.assertEqual('absent', fixture.summary()['history']['state'])
                self.assertEqual('finalized', stores.b._coordinate_migration(**dict(fixture.request(), action='resume'))['status'])
                self.assertEqual(before, fixture.f.subtree(fixture.f.store))
                self.assertEqual(source, fixture.f.subtree(fixture.f.sources) if fixture.f.sources.exists() else {})
                with self.assertRaises(ValueError):
                    stores.c._acquire_store_progress(home_dir=fixture.f.home, job_id=fixture.f.job_id)

    def test_exact_complete_history_and_activation_gaps_resume_without_canonical_replay(self):
        from unittest.mock import patch
        import json
        for gap in ('stage', 'copy', 'intent', 'pointer', 'result', 'durable'):
            with self.subTest(gap=gap):
                fixture = stores.StoreFixture(self, writing=('user',), projects=(), ready=True)
                exclusive, replace = stores.c._exclusive, stores.b.os.replace
                tripped = []
                def write(path, raw):
                    name = str(path)
                    if gap == 'durable' and path.name == '.job.json.finalizing' and json.loads(raw)['phase'] == 'finalized':
                        tripped.append(True)
                        raise OSError('injected durable gap')
                    written = exclusive(path, raw)
                    hit = (gap == 'stage' and name.endswith('/history-staged/contexts.json')
                        or gap == 'copy' and '/history/generations/' in name and name.endswith('/contexts.json')
                        or gap == 'intent' and name.endswith('/activate.intent.json')
                        or gap == 'result' and name.endswith('/activate.result.json'))
                    if hit:
                        tripped.append(True)
                        raise OSError('injected complete ' + gap + ' gap')
                    return written
                def move(source, target):
                    replace(source, target)
                    if gap == 'pointer' and str(target).endswith('/history/active.json'):
                        tripped.append(True)
                        raise OSError('injected effect-before-result')
                with patch.object(stores.c, '_exclusive', side_effect=write), \
                     patch.object(stores.b.os, 'replace', side_effect=move):
                    with self.assertRaises(stores.b._FinalizationUnconfirmed):
                        stores.b._coordinate_migration(**fixture.request())
                self.assertEqual([True], tripped)
                before = fixture.f.subtree(fixture.f.store)
                with patch.object(stores.e, '_apply_guarded_file_transaction', side_effect=AssertionError('canonical replay')):
                    self.assertEqual('finalized', stores.b._coordinate_migration(**dict(fixture.request(), action='resume'))['status'])
                self.assertEqual(before, fixture.f.subtree(fixture.f.store))

    def test_partial_evidence_and_unrelated_pointer_are_preserved(self):
        from unittest.mock import patch
        for kind in ('partial', 'unrelated'):
            with self.subTest(kind=kind):
                fixture = stores.StoreFixture(self, writing=(), projects=(), ready=True)
                if kind == 'partial':
                    exclusive = stores.c._exclusive
                    def write(path, raw):
                        if str(path).endswith('/history-staged/contexts.json'):
                            exclusive(path, b'partial')
                            raise OSError('partial stage')
                        return exclusive(path, raw)
                    with patch.object(stores.c, '_exclusive', side_effect=write):
                        with self.assertRaises(stores.b._FinalizationUnconfirmed):
                            stores.b._coordinate_migration(**fixture.request())
                else:
                    base = stores.c._base(fixture.f.home)
                    stores.c._mkdirs(base / 'history')
                    stores.c._exclusive(base / 'history/active.json', b'{"unrelated":true}\n')
                before = fixture.f.snapshot_nodes()
                with self.assertRaises(ValueError):
                    stores.b._coordinate_migration(**dict(fixture.request(), action='resume'))
                self.assertEqual(before, fixture.f.snapshot_nodes())

    def test_normal_owner_exit_reproves_sources_and_expires_guard(self):
        from contextlib import contextmanager
        from unittest.mock import patch
        fixture = stores.StoreFixture(self, writing=('user',), projects=(), ready=True)
        owner, finish = stores.c._ownership, stores.b._finish_ready_migration_held
        guards = []
        @contextmanager
        def drifting(base):
            with owner(base) as held:
                yield held
                source = next(fixture.f.sources.rglob('*.json'))
                source.write_bytes(source.read_bytes() + b' ')
        def capture(**kwargs):
            guard = finish(**kwargs)
            guards.append(guard)
            return guard
        with patch.object(stores.c, '_ownership', drifting), \
             patch.object(stores.b, '_finish_ready_migration_held', side_effect=capture):
            with self.assertRaises(stores.b._FinalizationUnconfirmed) as caught:
                stores.b._coordinate_migration(**fixture.request())
        self.assertTrue(caught.exception.effects['history_activated'])
        self.assertEqual(3, caught.exception.effects['summary_confirmed'])
        self.assertEqual('finalized', fixture.summary()['phase'])
        self.assertEqual(1, len(guards))
        with self.assertRaisesRegex(ValueError, 'expired'):
            guards[0]()

    def test_initial_authority_raw_substitution_refuses_before_store_effects(self):
        from unittest.mock import patch
        import json
        fixture = stores.StoreFixture(self, writing=('user',), projects=(), ready=True)
        path = fixture.f.jobpath / 'job.json'
        raw = path.read_bytes()
        replacement = json.dumps(json.loads(raw), sort_keys=True, indent=2).encode() + b'\n'
        self.assertNotEqual(raw, replacement)
        path.write_bytes(replacement)
        stores.c._acquire_store_progress(home_dir=fixture.f.home, job_id=fixture.f.job_id)
        path.write_bytes(raw)
        acquire = stores.c._acquire_store_progress
        calls = []
        def substitute(**kwargs):
            state = acquire(**kwargs)
            calls.append(True)
            if len(calls) == 1:
                path.write_bytes(replacement)
            return state
        before = fixture.f.subtree(fixture.f.store)
        with patch.object(stores.c, '_acquire_store_progress', side_effect=substitute), \
             patch.object(stores.e, '_apply_guarded_file_transaction', side_effect=AssertionError('canonical effect')):
            with self.assertRaisesRegex(ValueError, 'authority changed'):
                stores.b._coordinate_migration(**fixture.request())
        self.assertEqual(replacement, path.read_bytes())
        self.assertEqual(before, fixture.f.subtree(fixture.f.store))

    def test_owned_write_readback_rejects_same_bytes_replaced_inode(self):
        from unittest.mock import patch
        fixture = stores.StoreFixture(self, writing=(), projects=(), ready=True)
        exclusive = stores.c._exclusive
        tripped = []
        def substitute(path, raw):
            info = exclusive(path, raw)
            if str(path).endswith('/history-staged/contexts.json'):
                alternate = path.with_name('replacement.json')
                exclusive(alternate, raw)
                stores.b.os.replace(alternate, path)
                tripped.append(True)
            return info
        with patch.object(stores.c, '_exclusive', side_effect=substitute):
            with self.assertRaises(stores.b._FinalizationUnconfirmed) as caught:
                stores.b._coordinate_migration(**fixture.request())
        self.assertEqual([True], tripped)
        self.assertFalse(caught.exception.effects['history_attempted'])
        self.assertFalse((stores.c._base(fixture.f.home) / 'history/active.json').exists())

    def test_source_drift_during_pointer_temporary_refuses_before_activation(self):
        from unittest.mock import patch
        fixture = stores.StoreFixture(self, writing=('user',), projects=(), ready=True)
        exclusive = stores.c._exclusive
        tripped = []
        def drift(path, raw):
            info = exclusive(path, raw)
            if path.name == '.active.json.activating':
                source = next(fixture.f.sources.rglob('*.json'))
                source.write_bytes(source.read_bytes() + b' ')
                tripped.append(True)
            return info
        with patch.object(stores.c, '_exclusive', side_effect=drift):
            with self.assertRaises(stores.b._FinalizationUnconfirmed) as caught:
                stores.b._coordinate_migration(**fixture.request())
        self.assertEqual([True], tripped)
        self.assertFalse(caught.exception.effects['history_attempted'])
        base = stores.c._base(fixture.f.home)
        self.assertFalse((base / 'history/active.json').exists())
        self.assertTrue((base / 'history/.active.json.activating').exists())
        before = fixture.f.snapshot_nodes()
        with self.assertRaises(ValueError):
            stores.b._coordinate_migration(**dict(fixture.request(), action='resume'))
        self.assertEqual(before, fixture.f.snapshot_nodes())

    def test_ready_writing_publication_and_readonly_reentry(self):
        from unittest.mock import patch
        fixture = stores.StoreFixture(self, writing=('user',), projects=(), ready=True)
        marker = fixture.f.store / 'ready.json'
        before = (marker.read_bytes(), marker.stat().st_ino)
        controller = stores.b._coordinate_migration
        result = controller(**fixture.request())
        self.assertEqual('finalized', result['status'])
        self.assertEqual('finalized', fixture.summary()['phase'])
        self.assertEqual(before, (marker.read_bytes(), marker.stat().st_ino))
        self.assertEqual(fixture.sources, fixture.f.subtree(fixture.f.sources))
        self.assertFalse((fixture.f.jobpath / 'controls/readiness').exists())
        intent = stores.c._closed_json((fixture.f.jobpath / 'controls/history/activate.intent.json').read_bytes(), stores.c._EVIDENCE_BYTES)
        snapshot = stores.c._closed_json((fixture.f.jobpath / 'blobs' / intent['expected_transition_sha256']).read_bytes(), stores.c._EVIDENCE_BYTES)
        domain = snapshot['domains']['user']
        inventory, _, errors = stores.m._tree(fixture.f.store)
        self.assertEqual([], errors)
        self.assertEqual(inventory, domain['inventory'])
        revision = stores.b._revision(dict(fixture.f.original['destinations']['user'],
            revision=stores.m._hash(inventory), context_sha256=stores.m._hash(domain['context_surfaces'])))
        self.assertEqual(revision, domain['import_revision'])
        request = dict(fixture.request(), action='resume')
        before_files = fixture.files()
        with patch.object(stores.c, '_ownership', side_effect=AssertionError('inspection owner')), \
             patch.object(stores.c, '_exclusive', side_effect=AssertionError('inspection write')):
            self.assertEqual('finalized', stores.b._inspect_ready_migration(**request)['status'])
        with patch.object(stores.e, '_apply_guarded_file_transaction',
                          side_effect=AssertionError('canonical replay')), \
             patch.object(stores.c, '_exclusive', side_effect=AssertionError('private rewrite')):
            self.assertEqual('finalized', controller(**request)['status'])
        self.assertEqual(before_files, fixture.files())

    def test_initially_unready_no_user_write_finalizes_without_payload(self):
        from unittest.mock import patch
        for present, project in ((False, False), (True, False), (False, True), (True, True)):
            with self.subTest(present=present, project=project):
                fixture = stores.StoreFixture(self, writing=('project',) if project else (),
                    projects=('project',) if project else (), ready=False, prepare=False)
                root = fixture.f.store
                if present:
                    root.mkdir(parents=True)
                    fixture.f.original = stores.m.build_plan(home_dir=fixture.f.home,
                        project_roots=fixture.f.original['project_roots']) if not project else fixture.f.original
                    if project:
                        domain, _ = stores.m._destination(fixture.f.home, root)
                        fixture.f.original['destinations']['user'] = domain
                fixture.h.save_job(fixture.f.original)
                result = stores.b._coordinate_migration(**fixture.request())
                self.assertEqual('finalized', result['status'])
                self.assertEqual('verified-no-write', result['outcomes'][0]['status'])
                self.assertEqual(['ready.json'], sorted(p.name for p in root.iterdir()))
                summary = fixture.summary()
                self.assertEqual('verified-no-write', summary['domains']['user']['state'])
                self.assertIsNone(summary['domains']['user']['prepared_sha256'])
                self.assertEqual((3 if project else 1) + 5, summary['sequence'])
                self.assertFalse((fixture.f.jobpath / 'domains/user').exists())
                ready = (root / 'ready.json').read_bytes(), (root / 'ready.json').stat().st_ino
                request = dict(fixture.request(), action='resume')
                with patch.object(stores.e, '_apply_guarded_file_transaction', side_effect=AssertionError('payload replay')), \
                     patch.object(stores.e, '_posix_writer_lock', side_effect=AssertionError('canonical reentry')), \
                     patch.object(stores.c, '_exclusive', side_effect=AssertionError('private rewrite')):
                    self.assertEqual('finalized', stores.b._coordinate_migration(**request)['status'])
                    self.assertEqual('finalized', stores.b._inspect_unready_migration(**request)['status'])
                self.assertEqual(ready, ((root / 'ready.json').read_bytes(), (root / 'ready.json').stat().st_ino))


class InitiallyUnreadyWritingFinalizationTests(unittest.TestCase):
    """Real writing-user path. Absent-root no-write ownership is NOT admitted."""
    def fixture(self, **kwargs):
        return stores.StoreFixture(self, writing=('user',), projects=(), ready=False, **kwargs)

    def test_actual_locked_fd_ready_last_and_readonly_reentry(self):
        import fcntl
        import json
        import os
        from contextlib import contextmanager
        from unittest.mock import patch
        fixture = self.fixture()
        root = fixture.f.store
        events, descriptors, owners = [], [], []
        lock, exclusive, ownership = stores.e._posix_writer_lock, stores.c._exclusive, stores.c._ownership
        @contextmanager
        def actual_lock(path, deadline):
            with lock(path, deadline) as fd:
                descriptors.append(fd)
                yield fd
                if (root / 'ready.json').exists():
                    self.assertEqual(os.fstat(fd).st_ino, root.stat().st_ino)
                    events.append('canonical-exit')
            descriptors.pop()
        @contextmanager
        def owner(base):
            with ownership(base) as held:
                owners.append(held)
                yield held
                self.assertEqual([], descriptors)
                events.append('private-exit')
        def write(path, raw):
            if path == root / 'ready.json' or str(path).endswith('/publish.result.json'):
                self.assertTrue(owners)
                owners[-1].require_alive()
                self.assertTrue(descriptors)
                fd = descriptors[-1]
                self.assertEqual(os.fstat(fd).st_ino, root.stat().st_ino)
                other = os.open(root, os.O_RDONLY | os.O_DIRECTORY)
                try:
                    with self.assertRaises(BlockingIOError):
                        fcntl.flock(other, fcntl.LOCK_EX | fcntl.LOCK_NB)
                finally:
                    os.close(other)
                self.assertFalse((root / '.transactions').exists())
                self.assertTrue((stores.c._base(fixture.f.home) / 'history/active.json').exists())
                events.append('ready' if path.name == 'ready.json' else 'ready-result')
            if path.name == '.job.json.finalizing' and json.loads(raw)['phase'] == 'finalized':
                self.assertTrue(descriptors)
                events.append('final-summary')
            return exclusive(path, raw)
        with patch.object(stores.e, '_posix_writer_lock', actual_lock), \
             patch.object(stores.c, '_ownership', owner), \
             patch.object(stores.c, '_exclusive', side_effect=write):
            self.assertEqual('finalized', stores.b._coordinate_migration(**fixture.request())['status'])
        self.assertEqual(['ready', 'ready-result', 'final-summary', 'canonical-exit', 'private-exit'], events)
        self.assertEqual(fixture.sources, fixture.f.subtree(fixture.f.sources))
        summary = fixture.summary()
        self.assertEqual(7, summary['sequence'])  # writing USER N=2, then N+5.
        self.assertTrue(summary['readiness']['created_by_job'])
        control = fixture.f.jobpath / 'controls/readiness'
        intent = json.loads((control / 'publish.intent.json').read_bytes())
        result = json.loads((control / 'publish.result.json').read_bytes())
        self.assertIsNone(intent['before_blob'])
        self.assertEqual('user-ready', intent['target'])
        self.assertEqual('created-by-job', intent['ownership'])
        pre = json.loads((fixture.f.jobpath / 'blobs' / intent['expected_transition_sha256']).read_bytes())
        post = json.loads((fixture.f.jobpath / 'blobs' / result['observed_transition_sha256']).read_bytes())
        self.assertFalse(any(r['path'] == 'ready.json' for r in pre['domains']['user']['inventory']))
        self.assertEqual(stores.m._tree(root)[0], post['domains']['user']['inventory'])
        self.assertEqual('created-by-job', post['readiness']['ownership'])
        self.assertEqual(fixture.summary()['initial_directory_bindings'], intent['directory_bindings']['initial'])
        before = fixture.files()
        request = dict(fixture.request(), action='resume')
        with patch.object(stores.e, '_apply_guarded_file_transaction', side_effect=AssertionError('replay')), \
             patch.object(stores.e, '_posix_writer_lock', side_effect=AssertionError('canonical reentry')), \
             patch.object(stores.c, '_exclusive', side_effect=AssertionError('rewrite')):
            self.assertEqual('finalized', stores.b._coordinate_migration(**request)['status'])
            self.assertEqual('finalized', stores.b._inspect_unready_migration(**request)['status'])
        self.assertEqual(before, fixture.files())
        with self.assertRaises(ValueError):
            stores.c._acquire_ready_finalization(home_dir=fixture.f.home, job_id=fixture.f.job_id)
        with self.assertRaises(ValueError):
            stores.c._acquire_store_progress(home_dir=fixture.f.home, job_id=fixture.f.job_id)

    def test_real_ready_gaps_resume_without_canonical_replay(self):
        import json
        from unittest.mock import patch
        for gap in ('intent', 'effect', 'result', 'published-summary', 'final-summary'):
            with self.subTest(gap=gap):
                fixture = self.fixture()
                exclusive = stores.c._exclusive
                tripped = []
                def write(path, raw):
                    if path.name == '.job.json.finalizing':
                        value = json.loads(raw)
                        hit = (gap == 'published-summary' and value['readiness']['state'] == 'published'
                               or gap == 'final-summary' and value['phase'] == 'finalized')
                        if hit:
                            tripped.append(True)
                            raise OSError('injected before ' + gap)
                    info = exclusive(path, raw)
                    if (gap == 'intent' and str(path).endswith('/readiness/publish.intent.json')
                            or gap == 'effect' and path == fixture.f.store / 'ready.json'
                            or gap == 'result' and str(path).endswith('/readiness/publish.result.json')):
                        tripped.append(True)
                        raise OSError('injected after ' + gap)
                    return info
                with patch.object(stores.c, '_exclusive', side_effect=write):
                    with self.assertRaises(stores.b._FinalizationUnconfirmed) as caught:
                        stores.b._coordinate_migration(**fixture.request())
                self.assertEqual([True], tripped)
                self.assertTrue(caught.exception.effects['history_activated'])
                ready = fixture.f.store / 'ready.json'
                self.assertEqual(gap != 'intent', ready.exists())
                before = fixture.f.subtree(fixture.f.store)
                ready_before = (ready.read_bytes(), ready.stat().st_ino) if ready.exists() else None
                with patch.object(stores.e, '_apply_guarded_file_transaction', side_effect=AssertionError('replay')):
                    self.assertEqual('finalized', stores.b._coordinate_migration(**dict(fixture.request(), action='resume'))['status'])
                after = fixture.f.subtree(fixture.f.store)
                if ready_before is not None:
                    self.assertEqual(ready_before, (ready.read_bytes(), ready.stat().st_ino))
                    self.assertEqual(before, after)
                else:
                    after.pop('ready.json')
                    # Only root mtime changes when this invocation creates ready.
                    self.assertEqual(before['.'][:3], after['.'][:3])
                    before.pop('.')
                    after.pop('.')
                    self.assertEqual(before, after)
                self.assertEqual(fixture.sources, fixture.f.subtree(fixture.f.sources))

    def test_real_history_gaps_on_unready_path(self):
        from unittest.mock import patch
        for gap in ('intent', 'pointer', 'result'):
            with self.subTest(gap=gap):
                fixture = self.fixture()
                exclusive, replace = stores.c._exclusive, stores.b.os.replace
                tripped = []
                def write(path, raw):
                    info = exclusive(path, raw)
                    if (gap == 'intent' and str(path).endswith('/activate.intent.json')
                            or gap == 'result' and str(path).endswith('/activate.result.json')):
                        tripped.append(True)
                        raise OSError('history ' + gap)
                    return info
                def move(source, target):
                    replace(source, target)
                    if gap == 'pointer' and str(target).endswith('/history/active.json'):
                        tripped.append(True)
                        raise OSError('history effect')
                with patch.object(stores.c, '_exclusive', side_effect=write), \
                     patch.object(stores.b.os, 'replace', side_effect=move):
                    with self.assertRaises(stores.b._FinalizationUnconfirmed):
                        stores.b._coordinate_migration(**fixture.request())
                self.assertEqual([True], tripped)
                before = fixture.f.subtree(fixture.f.store)
                with patch.object(stores.e, '_apply_guarded_file_transaction', side_effect=AssertionError('replay')):
                    self.assertEqual('finalized', stores.b._coordinate_migration(**dict(fixture.request(), action='resume'))['status'])
                after = fixture.f.subtree(fixture.f.store)
                after.pop('ready.json')
                self.assertEqual(before['.'][:3], after['.'][:3])
                before.pop('.')
                after.pop('.')
                self.assertEqual(before, after)

    def test_unknown_ready_partials_pending_temps_and_foreign_initializer_refuse(self):
        from unittest.mock import patch
        for kind in ('partial', 'pending', 'temp', 'foreign'):
            with self.subTest(kind=kind):
                fixture = self.fixture()
                exclusive = stores.c._exclusive
                tripped = []
                def write(path, raw):
                    if kind == 'partial' and path == fixture.f.store / 'ready.json':
                        exclusive(path, b'{')
                        tripped.append(True)
                        raise OSError('partial ready')
                    info = exclusive(path, raw)
                    if str(path).endswith('/readiness/publish.intent.json') and kind != 'partial':
                        target = fixture.f.store / ('ready.json' if kind == 'foreign' else
                            '.ready.pending.json' if kind == 'pending' else '.ready.json.foreign-temp')
                        exclusive(target, stores.e._json_bytes(stores.e.USER_STORE_READY))
                        tripped.append(True)
                    return info
                with patch.object(stores.c, '_exclusive', side_effect=write):
                    with self.assertRaises(stores.b._FinalizationUnconfirmed):
                        stores.b._coordinate_migration(**fixture.request())
                self.assertEqual([True], tripped)
                # Same-byte initializer after an armed absence can be closed on
                # fresh quiescent entry, but this invocation MUST NOT adopt it.
                # Without any owned intent, identical public ready is refused.
                if kind == 'foreign':
                    (fixture.f.jobpath / 'controls/readiness/publish.intent.json').unlink()
                before = fixture.f.snapshot_nodes()
                with self.assertRaises(ValueError):
                    stores.b._coordinate_migration(**dict(fixture.request(), action='resume'))
                self.assertEqual(before, fixture.f.snapshot_nodes())

    def test_ready_same_byte_inode_substitution_and_source_prewrite_drift(self):
        from unittest.mock import patch
        for kind in ('inode', 'source', 'context', 'authority'):
            with self.subTest(kind=kind):
                fixture = self.fixture()
                exclusive = stores.c._exclusive
                tripped = []
                def write(path, raw):
                    info = exclusive(path, raw)
                    if kind == 'inode' and path == fixture.f.store / 'ready.json':
                        replacement = path.with_name('same-byte-replacement')
                        exclusive(replacement, raw)
                        stores.b.os.replace(replacement, path)
                        tripped.append(True)
                    elif kind != 'inode' and str(path).endswith('/readiness/publish.intent.json'):
                        if kind == 'source':
                            source = next(fixture.f.sources.rglob('*.json'))
                            source.write_bytes(source.read_bytes() + b' ')
                        elif kind == 'context':
                            (fixture.f.home / 'AGENTS.md').write_bytes(b'context drift')
                        else:
                            authority = fixture.request()['authorization_file']
                            authority.write_bytes(authority.read_bytes() + b' ')
                        tripped.append(True)
                    return info
                with patch.object(stores.c, '_exclusive', side_effect=write):
                    with self.assertRaises(stores.b._FinalizationUnconfirmed) as caught:
                        stores.b._coordinate_migration(**fixture.request())
                self.assertEqual([True], tripped)
                self.assertEqual(kind == 'inode', caught.exception.effects['ready_published'])
                self.assertFalse(caught.exception.effects['ready_result_confirmed'])
                self.assertEqual(kind == 'inode', (fixture.f.store / 'ready.json').exists())

    def test_unready_private_exit_drift_retains_effects_and_expires_guard(self):
        from contextlib import contextmanager
        from unittest.mock import patch
        fixture = self.fixture()
        ownership, finish = stores.c._ownership, stores.b._finish_unready_migration_held
        guards = []
        @contextmanager
        def drift(base):
            with ownership(base) as owner:
                yield owner
                source = next(fixture.f.sources.rglob('*.json'))
                source.write_bytes(source.read_bytes() + b' ')
        def capture(**kwargs):
            proof = finish(**kwargs)
            guards.append(proof)
            return proof
        with patch.object(stores.c, '_ownership', drift), \
             patch.object(stores.b, '_finish_unready_migration_held', side_effect=capture):
            with self.assertRaises(stores.b._FinalizationUnconfirmed) as caught:
                stores.b._coordinate_migration(**fixture.request())
        self.assertTrue(caught.exception.effects['ready_published'])
        self.assertTrue(caught.exception.effects['ready_result_confirmed'])
        self.assertEqual(5, caught.exception.effects['summary_confirmed'])
        self.assertEqual('finalized', fixture.summary()['phase'])
        with self.assertRaisesRegex(ValueError, 'expired'):
            guards[0]()

    def test_unready_canonical_normal_exit_reproves_before_fd_release(self):
        import os
        from contextlib import contextmanager
        from unittest.mock import patch
        fixture = self.fixture()
        ownership, world = stores.b._owned_unready_ready, stores.b._unready_world_body
        held_guards, seen = [], []
        drifted = []
        @contextmanager
        def drift(**kwargs):
            with ownership(**kwargs) as held:
                held_guards.append(held)
                yield held
                source = next(fixture.f.sources.rglob('*.json'))
                source.write_bytes(source.read_bytes() + b' ')
                drifted.append(True)
        def observe(**kwargs):
            if drifted:
                held_guards[-1].require_alive()
                self.assertEqual(fixture.f.store.stat().st_ino,
                                 os.fstat(held_guards[-1].descriptor).st_ino)
                seen.append(True)
            return world(**kwargs)
        with patch.object(stores.b, '_owned_unready_ready', drift), \
             patch.object(stores.b, '_unready_world_body', side_effect=observe):
            with self.assertRaises(stores.b._FinalizationUnconfirmed) as caught:
                stores.b._coordinate_migration(**fixture.request())
        self.assertEqual([True], seen)
        self.assertTrue(caught.exception.effects['ready_published'])
        self.assertTrue(caught.exception.effects['ready_result_confirmed'])
        self.assertEqual(5, caught.exception.effects['summary_confirmed'])
        self.assertEqual('finalized', fixture.summary()['phase'])
        with self.assertRaisesRegex(ValueError, 'expired'):
            held_guards[0].require_alive()

    def test_unready_initial_authority_and_state_raw_prefix_are_separate(self):
        import json
        from unittest.mock import patch
        fixture = self.fixture()
        fixture.run()  # Real completed stores, still no history or ready.
        path = fixture.f.jobpath / 'job.json'
        original = path.read_bytes()
        replacement = json.dumps(json.loads(original), indent=2, sort_keys=True).encode() + b'\n'
        path.write_bytes(replacement)
        stores.c._acquire_unready_finalization(home_dir=fixture.f.home, job_id=fixture.f.job_id)
        path.write_bytes(original)
        acquire = stores.c._acquire_unready_finalization
        calls = []
        def swap(**kwargs):
            result = acquire(**kwargs)
            if not calls:
                path.write_bytes(replacement)
            calls.append(True)
            return result
        before = fixture.f.subtree(fixture.f.store)
        with patch.object(stores.c, '_acquire_unready_finalization', side_effect=swap), \
             patch.object(stores.e, '_posix_writer_lock', side_effect=AssertionError('selected owner')):
            with self.assertRaises(stores.b._FinalizationUnconfirmed) as caught:
                stores.b._coordinate_migration(**dict(fixture.request(), action='resume'))
        self.assertRegex(str(caught.exception.__cause__), 'authority changed')
        self.assertFalse(caught.exception.effects['history_attempted'])
        self.assertFalse(caught.exception.effects['ready_attempted'])
        self.assertEqual(replacement, path.read_bytes())
        self.assertEqual(before, fixture.f.subtree(fixture.f.store))
        self.assertFalse((fixture.f.store / 'ready.json').exists())

    def test_real_project_historical_producer_with_user_writes(self):
        import test_user_store_effective_history as history
        fixture = history.interrupted_current(self, authority='project')
        ready = fixture.home / '.agents/learning/user/ready.json'
        self.assertFalse(ready.exists())
        fixture.seed('b' * 16)
        plan = fixture.build()
        fixture.review_records(plan)
        fixture.approve(plan)
        self.assertTrue(stores.m.validate_plan(plan, home_dir=fixture.home)['complete'])
        helper = InitiallyReadyFinalizationTests()
        request = helper.save_producer_job(fixture, plan)
        before = history.subtree(fixture.sources)
        self.assertEqual('finalized', stores.b._coordinate_migration(**request)['status'])
        selected = fixture.cli('read-draft', fixture.pending.stem)
        self.assertEqual('historical-committed-unfinalized', selected['effective_history']['historical_status'])
        self.assertNotIn(fixture.pending.stem, [r['id'] for r in fixture.cli('pending-drafts', '--summary')['items']])
        self.assertEqual(before, history.subtree(fixture.sources))
        self.assertTrue(ready.is_file())


class NoUserWriteFinalizationTests(unittest.TestCase):
    """Actual no-payload readiness IO, original proof and maintenance-only gaps."""
    def fixture(self):
        return stores.StoreFixture(self, writing=(), projects=(), ready=False)

    def test_minimal_owned_rows_actual_fd_and_unchanged_originals(self):
        import json
        import os
        import fcntl
        from contextlib import contextmanager
        from unittest.mock import patch
        fixture = self.fixture()
        root = fixture.f.store
        original = fixture.summary()['initial_directory_bindings']
        lock, write = stores.e._posix_writer_lock, stores.c._exclusive
        descriptors, events = [], []
        @contextmanager
        def locked(path, deadline):
            with lock(path, deadline) as fd:
                descriptors.append(fd)
                yield fd
                self.assertEqual(root.stat().st_ino, os.fstat(fd).st_ino)
                events.append('canonical-exit')
            descriptors.pop()
        def exclusive(path, raw):
            if path == root / 'ready.json':
                self.assertTrue(descriptors)
                self.assertEqual(root.stat().st_ino, os.fstat(descriptors[-1]).st_ino)
                other = os.open(root, os.O_RDONLY | os.O_DIRECTORY)
                try:
                    with self.assertRaises(BlockingIOError):
                        fcntl.flock(other, fcntl.LOCK_EX | fcntl.LOCK_NB)
                finally:
                    os.close(other)
                self.assertTrue((fixture.f.jobpath / 'controls/readiness/publish.intent.json').exists())
                self.assertEqual([], list(root.iterdir()))
                events.append('ready')
            return write(path, raw)
        with patch.object(stores.e, '_posix_writer_lock', locked), \
             patch.object(stores.c, '_exclusive', side_effect=exclusive), \
             patch.object(stores.e, '_apply_guarded_file_transaction', side_effect=AssertionError('payload transaction')):
            self.assertEqual('finalized', stores.b._coordinate_migration(**fixture.request())['status'])
        self.assertEqual(['ready', 'canonical-exit'], events)
        state = stores.c._acquire_unready_finalization(home_dir=fixture.f.home, job_id=fixture.f.job_id)
        self.assertEqual({}, state.store.evidence)
        self.assertEqual(original, state.store.original_job['initial_directory_bindings'])
        intent = json.loads((fixture.f.jobpath / 'controls/readiness/publish.intent.json').read_bytes())
        rows = intent['directory_bindings']['stores']['user']
        self.assertEqual([str(root.parent), str(root)], [row['path'] for row in rows])
        for row in rows:
            self.assertEqual({'path', 'device', 'inode', 'parent_path', 'parent_device', 'parent_inode'}, set(row))
            self.assertEqual((row['device'], row['inode']), stores.c._identity(row['path']))
            self.assertEqual((row['parent_device'], row['parent_inode']), stores.c._identity(row['parent_path']))
            self.assertEqual(0o700, __import__('stat').S_IMODE(__import__('pathlib').Path(row['path']).stat().st_mode))
        pre = json.loads((fixture.f.jobpath / 'blobs' / intent['expected_transition_sha256']).read_bytes())
        self.assertEqual(rows, pre['domains']['user']['owned_directories'])
        history_intent = json.loads((fixture.f.jobpath / 'controls/history/activate.intent.json').read_bytes())
        history_pre = json.loads((fixture.f.jobpath / 'blobs' / history_intent['expected_transition_sha256']).read_bytes())
        self.assertEqual([dict(path='.', kind='absent')], history_pre['domains']['user']['inventory'])
        self.assertEqual([dict(path='.', kind='directory')], pre['domains']['user']['inventory'])
        self.assertEqual(['ready.json'], sorted(p.name for p in root.iterdir()))
        self.assertFalse(fixture.f.sources.exists())

    def test_real_legacy_held_producer_history_status_and_no_payload(self):
        import test_user_store_effective_history as history
        from unittest.mock import patch
        fixture = history.interrupted_current(self, legacy=True, confirmation=True)
        plan = fixture.build()
        for record in plan['records']:
            record['review'] = dict(disposition='hold', reason='Explicit historical private hold', targets=[])
        fixture.approve(plan)
        helper = InitiallyReadyFinalizationTests()
        request = helper.save_producer_job(fixture, plan)
        before = history.subtree(fixture.sources)
        root = fixture.home / '.agents/learning/user'
        with patch.object(stores.e, '_apply_guarded_file_transaction', side_effect=AssertionError('held payload')):
            result = stores.b._coordinate_migration(**request)
        self.assertTrue(all(row['status'] == 'verified-no-write' for row in result['outcomes']))
        self.assertEqual(['ready.json'], sorted(p.name for p in root.iterdir()))
        selected = fixture.cli('read-draft', fixture.pending.stem)
        self.assertEqual('historical-committed-unfinalized', selected['effective_history']['historical_status'])
        self.assertNotIn(fixture.pending.stem, [row['id'] for row in fixture.cli('pending-drafts', '--summary')['items']])
        self.assertEqual(before, history.subtree(fixture.sources))
        self.assertEqual('finalized', stores.b._coordinate_migration(**dict(request, action='resume'))['status'])
        self.assertEqual(before, history.subtree(fixture.sources))

    def test_unchanged_original_canonical_and_context_bytes_are_not_baseline_copies(self):
        import copy
        from pathlib import Path
        fixture = stores.StoreFixture(self, writing=('user',), projects=('project',), ready=False, prepare=False)
        # A legitimate original graph, before approval of this held/no-write job.
        for path, raw in fixture.oracles['user']['changes'].items():
            if raw is not None:
                path = Path(path)
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(raw)
        project = Path(fixture.f.original['project_roots']['project'])
        project.mkdir(parents=True, exist_ok=True)
        (project / 'AGENTS.md').write_bytes(b'Original private project context.\n')
        plan = stores.m.build_plan(home_dir=fixture.f.home, project_roots={'project': project})
        for record in plan['records']:
            record['review'] = dict(disposition='hold', reason='Retain unchanged graph privately', targets=[])
        fixture.h.save_job(plan)
        originals = {path: (path.read_bytes(), path.stat().st_ino) for path in fixture.f.store.rglob('*') if path.is_file()}
        originals[project / 'AGENTS.md'] = ((project / 'AGENTS.md').read_bytes(), (project / 'AGENTS.md').stat().st_ino)
        result = stores.b._coordinate_migration(**fixture.request())
        self.assertEqual('finalized', result['status'])
        self.assertEqual(originals, {path: (path.read_bytes(), path.stat().st_ino) for path in originals})
        state = stores.c._acquire_unready_finalization(home_dir=fixture.f.home, job_id=fixture.f.job_id)
        self.assertEqual({}, state.store.evidence)
        self.assertFalse((fixture.f.jobpath / 'domains').exists())
        self.assertEqual('finalized', stores.b._coordinate_migration(**dict(fixture.request(), action='resume'))['status'])
        self.assertEqual(originals, {path: (path.read_bytes(), path.stat().st_ino) for path in originals})

    def test_complete_ready_gaps_resume_without_payload_or_inode_rewrite(self):
        from unittest.mock import patch
        for gap in ('intent', 'effect', 'result'):
            with self.subTest(gap=gap):
                fixture = self.fixture()
                exclusive, tripped = stores.c._exclusive, []
                def write(path, raw):
                    info = exclusive(path, raw)
                    if (gap == 'intent' and str(path).endswith('/readiness/publish.intent.json')
                            or gap == 'effect' and path == fixture.f.store / 'ready.json'
                            or gap == 'result' and str(path).endswith('/readiness/publish.result.json')):
                        tripped.append(True)
                        raise OSError('actual complete ' + gap + ' gap')
                    return info
                with patch.object(stores.c, '_exclusive', side_effect=write):
                    with self.assertRaises(stores.b._FinalizationUnconfirmed):
                        stores.b._coordinate_migration(**fixture.request())
                self.assertEqual([True], tripped)
                ready = fixture.f.store / 'ready.json'
                before = (ready.read_bytes(), ready.stat().st_ino) if ready.exists() else None
                with patch.object(stores.e, '_apply_guarded_file_transaction', side_effect=AssertionError('payload replay')):
                    self.assertEqual('finalized', stores.b._coordinate_migration(**dict(fixture.request(), action='resume'))['status'])
                if before:
                    self.assertEqual(before, (ready.read_bytes(), ready.stat().st_ino))
                self.assertEqual('finalized', stores.b._inspect_unready_migration(**dict(fixture.request(), action='resume'))['status'])

    def test_each_mkdir_and_snapshot_before_intent_stays_maintenance_only(self):
        from unittest.mock import patch
        for gap in ('learning', 'user', 'snapshot'):
            with self.subTest(gap=gap):
                fixture = self.fixture()
                create, exclusive, tripped = stores.c._DirectoryCreation.create, stores.c._exclusive, []
                def mkdir(creator, path):
                    create(creator, path)
                    if path.name == gap:
                        tripped.append(True)
                        raise OSError('actual mkdir-before-complete-intent')
                def write(path, raw):
                    if gap == 'snapshot' and str(path).endswith('/readiness/publish.intent.json'):
                        tripped.append(True)
                        raise OSError('snapshots durable before complete intent')
                    return exclusive(path, raw)
                with patch.object(stores.c._DirectoryCreation, 'create', mkdir), \
                     patch.object(stores.c, '_exclusive', side_effect=write):
                    with self.assertRaises(stores.b._FinalizationUnconfirmed) as caught:
                        stores.b._coordinate_migration(**fixture.request())
                self.assertEqual([True], tripped)
                self.assertTrue(caught.exception.effects['directories_attempted'])
                self.assertFalse(caught.exception.effects['ready_attempted'])
                self.assertFalse((fixture.f.store / 'ready.json').exists())
                before = fixture.f.snapshot_nodes()
                with self.assertRaises(ValueError):
                    stores.b._coordinate_migration(**dict(fixture.request(), action='resume'))
                self.assertEqual(before, fixture.f.snapshot_nodes())

    def test_foreign_identical_initializer_after_our_intent_is_not_adopted_inflight(self):
        from unittest.mock import patch
        fixture = self.fixture()
        exclusive, tripped = stores.c._exclusive, []
        target = fixture.f.store / 'ready.json'
        def write(path, raw):
            info = exclusive(path, raw)
            if str(path).endswith('/readiness/publish.intent.json'):
                exclusive(target, stores.e._json_bytes(stores.e.USER_STORE_READY))
                tripped.append(True)
            return info
        with patch.object(stores.c, '_exclusive', side_effect=write):
            with self.assertRaises(stores.b._FinalizationUnconfirmed) as caught:
                stores.b._coordinate_migration(**fixture.request())
        self.assertEqual([True], tripped)
        self.assertFalse(caught.exception.effects['ready_attempted'])
        self.assertFalse(caught.exception.effects['ready_result_confirmed'])
        # A fresh entry can recognize this EXACT saved complete-intent gap under
        # full pins/world proof; the old invocation cannot infer its own effect.
        inode = target.stat().st_ino
        self.assertEqual('finalized', stores.b._coordinate_migration(**dict(fixture.request(), action='resume'))['status'])
        self.assertEqual(inode, target.stat().st_ino)

    def test_saved_rows_and_same_byte_root_replacement_refuse(self):
        import copy
        import json
        fixture = self.fixture()
        stores.b._coordinate_migration(**fixture.request())
        state = stores.c._acquire_unready_finalization(home_dir=fixture.f.home, job_id=fixture.f.job_id)
        rows = stores.c._unready_readiness_rows(state)
        for kind in ('missing', 'extra', 'wrong', 'alias'):
            with self.subTest(kind=kind):
                invalid = copy.deepcopy(rows)
                if kind == 'missing': invalid.pop()
                elif kind == 'extra': invalid.append(copy.deepcopy(rows[-1]))
                elif kind == 'wrong': invalid[-1]['parent_inode'] += 1
                else: invalid[-1]['inode'] = invalid[0]['inode']
                with self.assertRaises(ValueError):
                    stores.c._owned_lock_binding(state.store.plan, state.store.original_job,
                        state.store.baselines, 'user', None, invalid)
        root = fixture.f.store
        old = root.with_name('user-replaced')
        root.rename(old)
        root.mkdir(mode=0o700)
        (root / 'ready.json').write_bytes((old / 'ready.json').read_bytes())
        before = fixture.f.snapshot_nodes()
        with self.assertRaises(ValueError):
            stores.b._inspect_unready_migration(**dict(fixture.request(), action='resume'))
        self.assertEqual(before, fixture.f.snapshot_nodes())


class ControlRepresentationTests(unittest.TestCase):
    """Synthetic codecs only: these expected values confer no live authority."""

    def setUp(self):
        import copy
        import json
        self.copy, self.json = copy.deepcopy, json
        self.c = stores.c
        self.blobs = {}
        self.before = None
        self.after = b'{"generation":"synthetic"}\n'
        self.snapshot = dict(schema_version=1, source_inventory=[],
            historical_bindings={}, domains={'user': {'inventory': [],
                'context_surfaces': [], 'import_revision': None}},
            directory_bindings={}, history_pointer={'raw_sha256': None,
                'raw_blob': None, 'ownership': None},
            readiness={'raw_sha256': None, 'raw_blob': None, 'ownership': None},
            forward_prefix=[], inverse_prefix=[], controls={})
        self.pre_raw = self.raw(self.snapshot)
        self.save(self.pre_raw)
        self.save(self.after)
        digest = self.c._sha(self.pre_raw)
        self.intent: dict = dict(schema_version=1, kind='coordinator-control-intent-v1',
            job_id='a' * 64, approved_plan_file_sha256='b' * 64,
            authorization_sha256='c' * 64, direction='forward',
            action='activate-history', operation_id=stores.c.m._hash([
                'coordinator-control-v1', 'a' * 64, 'forward', 'activate-history', digest]),
            rollback_intent_sha256=None, forward_control_result_sha256=None,
            target='private-history-active', ownership='created-by-job',
            expected_before_sha256=None, before_blob=None,
            expected_after_sha256=self.c._sha(self.after),
            after_blob='blobs/' + self.c._sha(self.after),
            expected_transition_sha256=digest, directory_bindings={})

    def raw(self, value):
        return self.c.m.engine._json_bytes(value)

    def save(self, raw):
        self.blobs['blobs/' + self.c._sha(raw)] = raw

    def inputs(self):
        return dict(expected=self.intent, before_raw=self.before, after_raw=self.after,
            transition_raw=self.pre_raw, expected_transition=self.snapshot, blobs=self.blobs)

    def decode(self, value, **overrides):
        args = self.inputs()
        args.update(overrides)
        return self.c._decode_forward_control_intent(self.raw(value), **args)

    def test_exact_snapshot_intent_result_roundtrip_and_preservation(self):
        from unittest.mock import patch
        original = self.copy((self.snapshot, self.intent, self.blobs))
        with patch('builtins.open', side_effect=AssertionError('codec IO')), \
             patch.object(self.c, '_path', side_effect=AssertionError('path IO')), \
             patch.object(self.c, '_read_checked', side_effect=AssertionError('reader IO')), \
             patch.object(self.c, '_ownership', side_effect=AssertionError('owner IO')):
            self.assertEqual(self.pre_raw, self.c._encode_transition_snapshot(self.snapshot))
            self.assertEqual(self.snapshot, self.c._decode_transition_snapshot(self.pre_raw,
                expected=self.snapshot, reference='blobs/' + self.c._sha(self.pre_raw),
                blobs=self.blobs))
            args = self.inputs()
            raw = self.c._encode_forward_control_intent(**args)
            self.assertEqual(raw, self.c._encode_forward_control_intent(**args))
            self.assertEqual(self.intent, self.c._decode_forward_control_intent(raw, **args))
            post = self.copy(self.snapshot)
            post['history_pointer'] = dict(raw_sha256=self.c._sha(self.after),
                raw_blob=self.intent['after_blob'], ownership='created-by-job')
            post['forward_prefix'] = ['activate-history']
            post_raw = self.raw(post)
            self.save(post_raw)
            result = dict(schema_version=1, kind='coordinator-control-result-v1',
                job_id=self.intent['job_id'], operation_id=self.intent['operation_id'],
                intent_sha256=self.c._sha(raw), observed_after_sha256=self.c._sha(self.after),
                observed_transition_sha256=self.c._sha(post_raw))
            rargs = dict(expected=result, intent_raw=raw, expected_intent=self.intent,
                before_raw=self.before, after_raw=self.after, transition_raw=self.pre_raw,
                expected_transition=self.snapshot, after_transition_raw=post_raw,
                expected_after_transition=post, blobs=self.blobs)
            result_raw = self.c._encode_forward_control_result(**rargs)
            self.assertEqual(result, self.c._decode_forward_control_result(result_raw, **rargs))
            for key in result:
                bad = self.copy(result)
                bad[key] = True if key == 'schema_version' else 'd' * 64
                with self.subTest(result_key=key), self.assertRaises(ValueError):
                    self.c._decode_forward_control_result(self.raw(bad), **rargs)
            for key, bad_value in [('intent_raw', raw + b' '),
                    ('after_raw', b'foreign'), ('after_transition_raw', post_raw + b' '),
                    ('expected_after_transition', {}), ('blobs', {})]:
                bad_args = dict(rargs, **{key: bad_value})
                with self.subTest(result_input=key), self.assertRaises(ValueError):
                    self.c._decode_forward_control_result(result_raw, **bad_args)
            self.blobs.pop('blobs/' + self.c._sha(post_raw))
        self.assertEqual(original, (self.snapshot, self.intent, self.blobs))

    def test_forward_target_recipes_and_present_preimage(self):
        for action, target, before in [('activate-history', 'private-history-active', None),
                ('activate-history', 'private-history-active', b'old pointer\n'),
                ('publish-ready', 'user-ready', None)]:
            with self.subTest(action=action, before=before):
                self.before = before
                if before is not None:
                    self.save(before)
                self.intent.update(action=action, target=target,
                    ownership='created-by-job' if before is None else 'replaced-by-job',
                    expected_before_sha256=None if before is None else self.c._sha(before),
                    before_blob=None if before is None else 'blobs/' + self.c._sha(before))
                self.intent['operation_id'] = self.c.m._hash(['coordinator-control-v1',
                    self.intent['job_id'], 'forward', action, self.c._sha(self.pre_raw)])
                self.assertEqual(self.intent, self.decode(self.intent))
        self.before = b'preexisting ready'
        self.save(self.before)
        self.intent.update(ownership='replaced-by-job',
            expected_before_sha256=self.c._sha(self.before),
            before_blob='blobs/' + self.c._sha(self.before))
        with self.assertRaises(ValueError):
            self.decode(self.intent, expected=self.intent)

    def test_closed_intent_fields_types_enums_and_raw_bindings(self):
        for key in self.intent:
            bad = self.copy(self.intent)
            del bad[key]
            with self.subTest(missing=key), self.assertRaises(ValueError):
                self.decode(bad, expected=bad)
        mutations = dict(schema_version=True, kind=[], job_id='foreign',
            approved_plan_file_sha256='A' * 64, authorization_sha256=None,
            direction=[], action={}, operation_id='d' * 64,
            rollback_intent_sha256='d' * 64, forward_control_result_sha256=False,
            target='../../ready.json', ownership='preexisting',
            expected_before_sha256='d' * 64, before_blob='blobs/' + 'd' * 64,
            expected_after_sha256=None, after_blob=None,
            expected_transition_sha256='d' * 64, directory_bindings=[])
        for key, value in mutations.items():
            bad = dict(self.intent, **{key: value})
            with self.subTest(field=key), self.assertRaises(ValueError):
                self.decode(bad, expected=bad)
        for bad in [dict(self.intent, extra=1), dict(self.intent, direction='inverse'),
                dict(self.intent, action='unknown'), dict(self.intent, target=[]),
                dict(self.intent, expected_after_sha256=None, after_blob=None),
                dict(self.intent, ownership='replaced-by-job')]:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                self.decode(bad, expected=bad)
        for key, value in [('expected', {}), ('expected', dict(self.intent, job_id='d' * 64)),
                ('expected_transition', {}), ('after_raw', b'other'),
                ('before_raw', b''), ('transition_raw', self.pre_raw + b' '),
                ('blobs', {}), ('blobs', {**self.blobs, self.intent['after_blob']: b'other'})]:
            with self.subTest(input=key), self.assertRaises(ValueError):
                self.decode(self.intent, **{key: value})

    def test_result_relational_checks_and_closed_raw_parsing(self):
        intent_raw = self.raw(self.intent)
        post = self.copy(self.snapshot)
        post['forward_prefix'] = ['activate-history']
        post['history_pointer'] = dict(raw_sha256=self.c._sha(self.after),
            raw_blob=self.intent['after_blob'], ownership='created-by-job')
        post_raw = self.raw(post)
        self.save(post_raw)
        result = dict(schema_version=1, kind='coordinator-control-result-v1',
            job_id=self.intent['job_id'], operation_id=self.intent['operation_id'],
            intent_sha256=self.c._sha(intent_raw), observed_after_sha256=self.c._sha(self.after),
            observed_transition_sha256=self.c._sha(post_raw))
        args = dict(expected=result, intent_raw=intent_raw, expected_intent=self.intent,
            before_raw=None, after_raw=self.after, transition_raw=self.pre_raw,
            expected_transition=self.snapshot, after_transition_raw=post_raw,
            expected_after_transition=post, blobs=self.blobs)
        for key in result:
            bad = dict(result, **{key: 'd' * 64})
            # Supply the corrupted expected record too: relational checks must
            # still bind the independently supplied original intent/after RAW.
            with self.subTest(relational=key), self.assertRaises(ValueError):
                self.c._decode_forward_control_result(self.raw(bad), **dict(args, expected=bad))
            bad = self.copy(result)
            del bad[key]
            with self.subTest(missing=key), self.assertRaises(ValueError):
                self.c._decode_forward_control_result(self.raw(bad), **dict(args, expected=bad))
        with self.assertRaises(ValueError):
            self.c._decode_forward_control_result(self.raw(dict(result, extra=1)), **args)
        for raw, decoder, inputs in [(intent_raw, self.c._decode_forward_control_intent, self.inputs()),
                (self.raw(result), self.c._decode_forward_control_result, args)]:
            for malformed in [raw[:-2] + b',"schema_version":1}',
                              raw.replace(b'"schema_version": 1', b'"schema_version": NaN'),
                              raw.replace(b'"schema_version": 1', b'"schema_version": 1e999')]:
                # Serializer whitespace is not assumed in the malformed cases.
                if malformed == raw:
                    malformed = b'{"schema_version":NaN}'
                with self.subTest(decoder=decoder.__name__), self.assertRaises(ValueError):
                    decoder(malformed, **inputs)
        reordered = self.json.dumps(self.intent, indent=2).encode()
        self.assertNotEqual(intent_raw, reordered)
        self.assertEqual(self.intent, self.c._decode_forward_control_intent(reordered, **self.inputs()))
        with self.assertRaises(ValueError):
            self.c._decode_forward_control_result(self.raw(result), **dict(args, intent_raw=reordered))

    def test_snapshot_all_fields_and_strict_constructible_data(self):
        for field in self.snapshot:
            bad = self.copy(self.snapshot)
            del bad[field]
            with self.subTest(missing=field), self.assertRaises(ValueError):
                self.c._encode_transition_snapshot(bad)
        for field, value in [('schema_version', 1.0), ('schema_version', 2),
                ('domains', None), ('domains', []), ('directory_bindings', []),
                ('history_pointer', []), ('readiness', []),
                ('source_inventory', [float('nan')]),
                ('source_inventory', [float('inf')]), ('source_inventory', [()]),
                ('domains', {1: {}})]:
            with self.subTest(field=field, value=value), self.assertRaises(ValueError):
                self.c._encode_transition_snapshot(dict(self.snapshot, **{field: value}))
        nested = dict(self.snapshot, historical_bindings={'saved': self.intent['after_blob']})
        nested_raw = self.raw(nested)
        self.save(nested_raw)
        self.assertEqual(nested, self.c._decode_transition_snapshot(nested_raw,
            expected=nested, reference='blobs/' + self.c._sha(nested_raw), blobs=self.blobs))
        for ref in [True, '../blobs/' + self.c._sha(nested_raw), 'blobs/' + 'A' * 64]:
            with self.subTest(reference=ref), self.assertRaises(ValueError):
                self.c._decode_transition_snapshot(nested_raw,
                    expected=nested, reference=ref, blobs=self.blobs)
        bad_blobs = dict(self.blobs, **{self.intent['after_blob']: b'wrong raw bytes'})
        with self.assertRaises(ValueError):
            self.c._decode_transition_snapshot(nested_raw, expected=nested,
                reference='blobs/' + self.c._sha(nested_raw), blobs=bad_blobs)
        decoded = self.c._decode_forward_control_intent(self.raw(self.intent), **self.inputs())
        decoded['directory_bindings']['mutated'] = True
        self.assertEqual({}, self.intent['directory_bindings'])

    def test_snapshot_raw_reference_vs_typed_equality_and_inner_corruption(self):
        reordered = self.json.dumps(self.snapshot, sort_keys=False, indent=2).encode()
        self.save(reordered)
        ref = 'blobs/' + self.c._sha(reordered)
        self.assertNotEqual(self.pre_raw, reordered)
        self.assertEqual(self.snapshot, self.c._decode_transition_snapshot(reordered,
            expected=self.snapshot, reference=ref, blobs=self.blobs))
        with self.assertRaises(ValueError):
            self.c._decode_transition_snapshot(reordered, expected=self.snapshot,
                reference='blobs/' + self.c._sha(self.pre_raw), blobs=self.blobs)
        for field, value in [('schema_version', True), ('extra', 1),
                ('domains', {'user': {'inventory': [], 'context_surfaces': [],
                                     'import_revision': 'corrupt'}}),
                ('historical_bindings', {'foreign': 'blobs/' + 'e' * 64})]:
            corrupt = dict(self.snapshot, **{field: value})
            raw = self.raw(corrupt)
            self.save(raw)  # recomputed outer digest is not nested validation
            with self.subTest(field=field), self.assertRaises(ValueError):
                self.c._decode_transition_snapshot(raw, expected=self.snapshot,
                    reference='blobs/' + self.c._sha(raw), blobs=self.blobs)
        for raw in [b'{}', b'{"schema_version":1,"schema_version":1}',
                    b'{"x":NaN}', b'{"x":1e999}']:
            self.save(raw)
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                self.c._decode_transition_snapshot(raw, expected=self.snapshot,
                    reference='blobs/' + self.c._sha(raw), blobs=self.blobs)
        corrupt = dict(self.snapshot, historical_bindings={'raw_blob': 'blobs/' + 'e' * 64})
        raw = self.raw(corrupt)
        self.save(raw)
        with self.assertRaises(ValueError):
            self.c._decode_transition_snapshot(raw, expected=corrupt,
                reference='blobs/' + self.c._sha(raw), blobs=self.blobs)
        for expected in [{}, None, dict(self.snapshot, schema_version=True)]:
            with self.subTest(expected=expected), self.assertRaises(ValueError):
                self.c._decode_transition_snapshot(self.pre_raw, expected=expected,
                    reference='blobs/' + self.c._sha(self.pre_raw), blobs=self.blobs)
