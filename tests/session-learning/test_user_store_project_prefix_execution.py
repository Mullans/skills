"""P2 real first-PROJECT ownership; no production publisher or P4 completion."""
import copy
from contextlib import ExitStack, contextmanager
import json
import os
from pathlib import Path
import stat
import unittest
from unittest import mock

import test_user_store_completed_prefix as prefix

c, b, m, e = prefix.c, prefix.b, prefix.m, prefix.e


class ProjectPrefixExecutionTests(unittest.TestCase):
    def setUp(self):
        self.fixture = prefix.CompletedPrefixTests()
        self.fixture.setUp()
        self.addCleanup(self.fixture.doCleanups)
        self.f = self.fixture.f

    def request(self, **changes):
        values = self.fixture.locators()
        values['destination'] = 'project'
        values.update(changes)
        return values

    def require_owner(self):
        self.assertTrue(callable(getattr(c, '_owned_first_project_prearm', None)),
                        'missing actual U2-to-PROJECT owning context')

    def setup_prefix(self, *, configured=False, large=False, declared=True):
        if configured:
            self.retained_fixture = self.fixture.configured(declared=declared)
            f = self.f
            self.oracle = b._prepare_domain(f.original, f.sha, 'project',
                baseline=copy.deepcopy(f.transition['baselines']['project']))
            self.fixture.producer.publish()
        else:
            self.fixture.publish(large=large)
            self.oracle = self.fixture.expected_project
        f = self.f
        self.prefix_raw = c._read_completion_inputs(home_dir=f.home, job_id=f.job_id)
        self.user_nodes = f.subtree(f.store)
        self.source_nodes = f.subtree(f.sources)
        self.original_job = copy.deepcopy(f.prepared['job'])
        self.project_store = Path(f.original['destinations']['project']['store'])

    @contextmanager
    def lifetimes(self):
        self.live, self.fds, self.events, self.boundaries = set(), [], [], set()
        self.lock_identity = c._identity(self.f.project)
        owner, posix = c._ownership, e._posix_writer_lock
        mkdir, evidence, exclusive, acquire = Path.mkdir, c._project_evidence, c._exclusive, c._acquire_project_prefix
        @contextmanager
        def private(base):
            self.assertEqual(set(), self.live)
            with owner(base):
                self.live.add('private')
                try:
                    yield
                finally:
                    self.live.remove('private')
        @contextmanager
        def canonical(root, deadline):
            self.assertEqual(self.f.project, Path(root))
            self.assertEqual({'private'}, self.live)
            with posix(root, deadline) as fd:
                self.fds.append(fd)
                self.live.add('project')
                try:
                    yield fd
                finally:
                    self.live.remove('project')
        def created(path, *args, **kwargs):
            if Path(path).is_relative_to(self.project_store):
                self.assert_live()
                self.boundaries.add('project-mkdir')
            self.assertFalse(Path(path).is_relative_to(self.f.store), 'PROJECT owner created USER scaffolds')
            return mkdir(path, *args, **kwargs)
        def derived(**kwargs):
            self.assert_live()
            self.boundaries.add('evidence')
            return evidence(**kwargs)
        def written(path, raw):
            self.assert_live()
            self.boundaries.add('private-io')
            return exclusive(path, raw)
        def readback(**kwargs):
            result = acquire(**kwargs)
            if result.project_evidence is not None:
                self.assert_live()
                self.boundaries.add('p3-readback')
            return result
        with mock.patch.object(c, '_ownership', side_effect=private), \
                mock.patch.object(e, '_posix_writer_lock', side_effect=canonical), \
                mock.patch.object(Path, 'mkdir', new=created), \
                mock.patch.object(c, '_project_evidence', side_effect=derived), \
                mock.patch.object(c, '_exclusive', side_effect=written), \
                mock.patch.object(c, '_acquire_project_prefix', side_effect=readback), \
                mock.patch.object(e, 'recover_transactions', side_effect=AssertionError('recovery')), \
                mock.patch.object(e, 'writer_lock', side_effect=AssertionError('ordinary lock')), \
                mock.patch.object(e, 'apply_file_transaction', side_effect=AssertionError('ordinary core')):
            try:
                yield
            finally:
                self.assertEqual(set(), self.live)
                self.assertEqual(1, len(self.fds))
                with self.assertRaises(OSError):
                    os.fstat(self.fds[0])

    def assert_live(self):
        self.assertEqual({'private', 'project'}, self.live)
        self.assertEqual(1, len(self.fds))
        info = os.fstat(self.fds[0])
        self.assertTrue(stat.S_ISDIR(info.st_mode))
        self.assertEqual(self.lock_identity, (info.st_dev, info.st_ino))

    def driver(self, *, before_core=None, at_active=None, after_cleanup=None, before_exit=None):
        """Bounded TEST driver: one guarded core, retained P3, no completion IO."""
        self.require_owner()
        f = self.f
        with c._owned_first_project_prearm(**self.request()) as held:
            self.assert_live()
            raw = held.prepared_raw
            evidence = json.loads(raw)
            self.assertEqual('project', evidence['destination'])
            self.assertEqual(str(f.project), evidence['lock_binding']['path'])
            self.assertEqual(self.oracle['changes'], dict(held.changes))
            if before_core:
                before_core(held)
            held.prewrite()
            self.assert_live()
            self.events.append('prewrite')
            def validate(active):
                self.assert_live()
                self.events.append('active')
                with self.assertRaises(ValueError):
                    m._validate_transition(f.raw, f.sha, dict(f.transition,
                        completed=['user', 'project']), home_dir=f.home)
                if at_active:
                    at_active(held, active)
                held.active(active)
                return []
            e._apply_guarded_file_transaction(f.project, dict(held.changes),
                transaction_store=self.project_store, transaction_id=evidence['transaction_id'],
                active_validator=validate)
            self.events.append('cleanup')
            self.assert_live()
            if after_cleanup:
                after_cleanup(held)
            held.after_cleanup()
            self.assertEqual(('user', 'project'), m._validate_transition(f.raw, f.sha,
                dict(f.transition, completed=['user', 'project']), home_dir=f.home).completed)
            self.assertEqual(self.user_nodes, f.subtree(f.store))
            self.assertEqual(self.source_nodes, f.subtree(f.sources))
            if before_exit:
                before_exit(held)
        self.events.append('exit')
        return raw

    def test_genuine_user_to_project_core_under_actual_project_fd_retains_p3(self):
        self.setup_prefix()
        self.require_owner()
        self.assertFalse(self.project_store.exists())
        with self.lifetimes():
            raw = self.driver()
        self.assertEqual(['prewrite', 'active', 'cleanup', 'exit'], self.events)
        summary = json.loads((self.f.jobpath / 'job.json').read_bytes())
        self.assertEqual(3, summary['sequence'])
        self.assertEqual('prepared', summary['domains']['project']['state'])
        self.assertEqual(c._sha(raw), summary['domains']['project']['prepared_sha256'])
        self.assertFalse((self.f.jobpath / 'domains/project/committed.json').exists())
        self.assertFalse((self.project_store / '.transactions').exists())
        self.assertEqual(self.oracle['inventory'], {row['path']: row for row in m._tree(self.project_store)[0]})

    def test_configured_project_retains_original_metadata_and_missing_pointer_publication(self):
        self.setup_prefix(configured=True)
        self.require_owner()
        before = {path: path.read_bytes() for path in self.project_store.rglob('*.json')}
        with self.lifetimes():
            self.driver()
        for path, raw in before.items():
            if path not in self.oracle['changes']:
                self.assertEqual(raw, path.read_bytes())

    def test_normal_finalization_rechecks_raw_source_after_positive_cleanup(self):
        self.setup_prefix(configured=True)
        f = self.f
        path = f.protected(self.retained_fixture, 'raw-handoff')
        original = path.read_bytes()
        captured = []
        def drift(held):
            self.assert_live()
            captured.append(held)
            path.write_bytes(original + b' ')  # AFTER driver's positive clean proof.
        with self.lifetimes(), self.assertRaises(ValueError):
            self.driver(before_exit=drift)
        self.assertEqual(original + b' ', path.read_bytes())
        self.assertEqual(self.user_nodes, f.subtree(f.store))
        for target, raw in self.oracle['changes'].items():
            self.assertEqual(raw, target.read_bytes() if target.exists() else None)
        summary = json.loads((f.jobpath / 'job.json').read_bytes())
        self.assertEqual(3, summary['sequence'])
        self.assertEqual('prepared', summary['domains']['project']['state'])
        self.assertEqual(c._sha(captured[0].prepared_raw),
                         summary['domains']['project']['prepared_sha256'])
        self.assertFalse((f.jobpath / 'domains/project/committed.json').exists())
        self.assertFalse((self.project_store / '.transactions').exists())
        self.assertEqual(['prewrite', 'active', 'cleanup'], self.events)
        with self.assertRaisesRegex(ValueError, 'no longer belongs to a live invocation'):
            captured[0].after_cleanup()

    def test_normal_finalization_refuses_core_without_cleanup_proof(self):
        self.setup_prefix()
        with self.lifetimes(), self.assertRaisesRegex(ValueError, 'cleanup proof'):
            with c._owned_first_project_prearm(**self.request()) as held:
                self.assert_live()
                held.prewrite()
                e._apply_guarded_file_transaction(self.f.project, dict(held.changes),
                    transaction_store=self.project_store,
                    transaction_id=json.loads(held.prepared_raw)['transaction_id'],
                    active_validator=lambda active: (held.active(active), [])[1])
                self.assert_live()
                self.assertFalse((self.project_store / '.transactions').exists())
        self.assertEqual(self.user_nodes, self.f.subtree(self.f.store))
        for target, raw in self.oracle['changes'].items():
            self.assertEqual(raw, target.read_bytes() if target.exists() else None)
        self.assertEqual(3, json.loads((self.f.jobpath / 'job.json').read_bytes())['sequence'])
        self.assertFalse((self.f.jobpath / 'domains/project/committed.json').exists())

    def test_exact_17mib_approved_raw_survives_real_project_p3_active_cleanup(self):
        self.setup_prefix(large=True)
        self.require_owner()
        self.assertEqual(17 * 1024 * 1024, len(self.f.raw))
        with self.lifetimes():
            self.driver()
        self.assertEqual(self.f.raw, (self.f.jobpath / 'approved-plan.json').read_bytes())
        self.assertEqual(self.f.sha, c._sha(self.f.planfile.read_bytes()))

    def fresh(self):
        self.fixture = prefix.CompletedPrefixTests()
        self.fixture.setUp()
        self.addCleanup(self.fixture.doCleanups)
        self.f = self.fixture.f

    def enter(self, **changes):
        with c._owned_first_project_prearm(**self.request(**changes)):
            self.fail('unsupported entry yielded')

    def assert_rollback(self):
        self.assertIn('active', self.events)
        self.assertNotIn('cleanup', self.events)
        self.assertEqual(self.user_nodes, self.f.subtree(self.f.store))
        self.assertFalse((self.project_store / '.transactions').exists())
        files, contexts = b._baseline_bytes(self.f.original, 'project',
                                           self.f.transition['baselines']['project'])
        before = {self.project_store / name: raw for name, raw in files.items()}
        before.update({self.f.project / name: raw for name, raw in contexts.items()})
        for path in self.oracle['changes']:
            self.assertEqual(before.get(path), path.read_bytes() if path.exists() else None)

    def test_fixed_request_early_action_raw_and_unknown_kwargs_refuse(self):
        self.f.job(existing=False, actions=['apply', 'resume', 'rollback'])
        self.require_owner()
        for action in ('rollback', 'unknown', True, None, [], {}, ''):
            with self.subTest(action=action), \
                    mock.patch.object(c, '_ownership', side_effect=AssertionError('early owner')), \
                    mock.patch.object(c, '_read_completion_inputs', side_effect=AssertionError('early reader')):
                with self.assertRaisesRegex(ValueError, 'forward'):
                    self.enter(action=action)
        for raw in (None, b'', self.f.raw + b' '):
            with mock.patch.object(c, '_ownership', side_effect=AssertionError('bad raw owner')):
                with self.assertRaisesRegex(ValueError, 'raw'):
                    self.enter(original_raw=raw)
        for key in ('transition', 'baselines', 'receipt', 'proof', 'cache', 'owner', 'view',
                    'phase', 'reader', 'callback', 'skip', 'result', 'status', 'frame',
                    'authority', 'expected_summary_raw', 'expected_prepared_raw', 'expected_poststate'):
            with self.subTest(key=key), self.assertRaises(TypeError):
                self.enter(**{key: {}})

    def test_p0_a1_u2_later_domain_and_p3_reentry_remain_nonadoptable(self):
        self.require_owner()
        self.f.job(existing=False)
        for action in ('apply', 'resume'):
            with self.assertRaises(ValueError):
                self.enter(action=action)
        b._publish_transition_domain(**self.f.request())
        with self.assertRaises(ValueError):
            self.enter()
        self.fresh()
        self.setup_prefix()
        for destination in ('user', 'unknown', None, [], 'Project'):
            with self.subTest(destination=destination), self.assertRaises(ValueError):
                self.enter(destination=destination)
        with self.lifetimes():
            self.driver()
        before = self.f.snapshot_nodes()
        with mock.patch.object(e, '_apply_guarded_file_transaction', side_effect=AssertionError('replay')):
            for action in ('apply', 'resume'):
                with self.assertRaises(ValueError):
                    self.enter(action=action)
        self.assertEqual(before, self.f.snapshot_nodes())

    def test_independent_external_authority_and_original_file_retain_copy_rules(self):
        self.setup_prefix()
        f = self.f
        for changes in (dict(authorization_file=f.jobpath / 'authorization.json'),
                        dict(job_id='0' * 64), dict(home_dir=f.base),
                        dict(approved_plan_file_sha256='0' * 64)):
            with self.subTest(changes=changes), self.assertRaises((ValueError, OSError)):
                self.enter(**changes)
        original, authraw = f.raw, f.authfile.read_bytes()
        f.authfile.write_bytes(authraw + b' ')
        with self.assertRaises(ValueError):
            self.enter()
        f.authfile.write_bytes(authraw)
        alternate = f.base / 'same-bytes.json'
        alternate.write_bytes(original)
        for kind in ('symlink', 'hardlink', 'fifo'):
            f.planfile.unlink()
            if kind == 'symlink':
                f.planfile.symlink_to(alternate)
            elif kind == 'hardlink':
                os.link(alternate, f.planfile)
            else:
                os.mkfifo(f.planfile)
            with self.subTest(kind=kind), \
                    mock.patch.object(c, '_ownership', side_effect=AssertionError('unsafe original owner')):
                with self.assertRaises((ValueError, OSError)):
                    self.enter(action='resume')
            f.planfile.unlink()
            f.planfile.write_bytes(original)
        f.planfile.unlink()
        with self.assertRaises(ValueError):
            self.enter(action='apply')
        with self.lifetimes():
            with c._owned_first_project_prearm(**self.request(action='resume')) as held:
                self.assert_live()
                held.prewrite()
        self.assertEqual(3, json.loads((f.jobpath / 'job.json').read_bytes())['sequence'])

    def test_prewrite_ordinary_c2_refusal_and_actual_empty_scaffold_projection(self):
        self.setup_prefix()
        ordinary = m._validate_transition
        with self.lifetimes():
            with c._owned_first_project_prearm(**self.request()) as held:
                self.assert_live()
                raw = json.loads(held.prepared_raw)
                self.assertTrue(raw['owned_directories'])
                self.assertEqual(self.original_job['initial_directory_bindings'],
                                 raw['expected_before']['directory_bindings'])
                with self.assertRaises(ValueError):
                    ordinary(self.f.raw, self.f.sha, dict(self.f.transition,
                        completed=['user']), home_dir=self.f.home)
                held.prewrite()
                foreign = self.project_store / 'unknown'
                foreign.write_bytes(b'not an owned artifact')
                with self.assertRaises(ValueError):
                    held.prewrite()
                foreign.unlink()
                held.prewrite()

    def substitute_prefix(self):
        """Fully rederive valid USER history + complete P3 union, not stale hashes."""
        f = self.f
        state = c._acquire_project_prefix(home_dir=f.home, job_id=f.job_id)
        old = state.user_evidence
        user, user_blobs = c._evidence(state.plan, state.original_job, state.baselines,
            'user', 'd' * 32, old['expected_before']['journal']['target_identities'],
            owned_directories=old['owned_directories'])
        user_raw = b' \n' + json.dumps(user, indent=2).encode()
        all_blobs = dict(state.blobs, **user_blobs)
        load = lambda ref: all_blobs[c._blob_reference(ref)]
        user_commit = e._json_bytes(c._derive_private_completion(user_raw, state.plan,
                                                               state.original_job, load))
        logical = c._armed_summary(state.original_job, user_raw)
        logical['sequence'] = 2
        logical['domains']['user'].update(state='committed', committed_sha256=c._sha(user_commit))
        project = state.project_evidence
        project_value, project_blobs = c._project_evidence(plan=state.plan,
            original_job=state.original_job, baselines=state.baselines,
            user_summary_raw=e._json_bytes(logical), user_prepared_raw=user_raw,
            user_committed_raw=user_commit, load_blob=load, destination='project',
            transaction_id=project['transaction_id'],
            identities=project['expected_before']['journal']['target_identities'],
            owned_directories=project['owned_directories'])
        union = dict(user_blobs, **project_blobs)
        ready = state.original_job['initial_ready']
        if ready['existed']:
            union[c._blob_reference(ready['raw_blob'])] = load(ready['raw_blob'])
        project_raw = e._json_bytes(project_value)
        summary = copy.deepcopy(logical)
        summary['sequence'] = 3
        summary['domains']['project'].update(state='prepared', prepared_sha256=c._sha(project_raw))
        for path in (f.jobpath / 'blobs').iterdir():
            path.unlink()
        for digest, raw in union.items():
            path = f.jobpath / 'blobs' / digest
            path.write_bytes(raw)
            path.chmod(0o600)
        for name, raw in (('domains/user/prepared.json', user_raw),
                          ('domains/user/committed.json', user_commit),
                          ('domains/project/prepared.json', project_raw),
                          ('job.json', e._json_bytes(summary))):
            (f.jobpath / name).write_bytes(raw)
        # Structural decoder FIRST: only the real captured memento may refuse.
        self.assertEqual(user_raw, c._read_prefix_inputs(home_dir=f.home, job_id=f.job_id)[3])

    def test_valid_whole_prefix_substitution_prewrite_active_and_postcleanup_memento(self):
        for phase in ('prewrite', 'active', 'cleanup', 'finalizer'):
            with self.subTest(phase=phase):
                self.fresh()
                self.setup_prefix()
                def change(*_):
                    self.substitute_prefix()
                with self.lifetimes(), self.assertRaisesRegex(ValueError, 'whole prefix invocation'):
                    self.driver(**{'before_core' if phase == 'prewrite' else
                                   'at_active' if phase == 'active' else
                                   'before_exit' if phase == 'finalizer' else 'after_cleanup': change})
                self.assertEqual(self.user_nodes, self.f.subtree(self.f.store))
                if phase == 'active':
                    self.assert_rollback()
                elif phase == 'prewrite':
                    self.assertNotIn('active', self.events)
                else:
                    self.assertIn('cleanup', self.events)
                    self.assertEqual(self.oracle['inventory'],
                        {row['path']: row for row in m._tree(self.project_store)[0]})

    def test_equivalent_precall_user_metadata_is_current_option_a_not_historical_identity(self):
        self.setup_prefix()
        raw = (self.f.jobpath / 'domains/user/prepared.json').read_bytes()
        self.fixture.repin_preparation(raw + b' \n')
        with self.lifetimes():
            self.driver()

    def test_selected_same_byte_inode_substitution_is_pinned_within_invocation(self):
        self.setup_prefix(configured=True)
        path = next(path for path, raw in self.oracle['changes'].items()
                    if path.exists() and path.read_bytes() != raw)
        prior = path.read_bytes()
        def replace(_):
            saved = path.with_name(path.name + '.saved')
            path.rename(saved)
            path.write_bytes(prior)
            path.chmod(saved.stat().st_mode & 0o777)
            saved.unlink()
        with self.lifetimes(), self.assertRaisesRegex(ValueError, 'descriptor identity'):
            self.driver(before_core=replace)
        self.assertNotIn('active', self.events)

    def test_active_journal_backup_descriptor_and_candidate_tamper_roll_back(self):
        for kind in ('journal-raw', 'backup-raw', 'descriptor', 'candidate', 'foreign-child'):
            with self.subTest(kind=kind):
                self.fresh()
                self.setup_prefix(configured=True)
                def change(held, active):
                    held.active(active)  # Positive exact metadata proof BEFORE tamper.
                    if kind == 'descriptor':
                        with self.assertRaises(ValueError):
                            held.active(active._replace(transaction_id='0' * 32))
                        raise ValueError('deliberate descriptor refusal')
                    if kind in ('journal-raw', 'backup-raw'):
                        path = (active.transaction_dir / 'journal.json' if kind == 'journal-raw'
                                else next(active.transaction_dir.glob('*.bak')))
                        path.write_bytes(path.read_bytes() + b' ')
                    elif kind == 'candidate':
                        path = active.changes[0][0]
                        path.write_bytes(path.read_bytes() + b' ')
                    else:
                        (active.transaction_dir / 'foreign').write_bytes(b'foreign')
                with self.lifetimes(), self.assertRaises(ValueError):
                    self.driver(at_active=change)
                self.assert_rollback()

    def test_raw_protected_sources_stay_real_prewrite_active_and_after_cleanup(self):
        for phase in ('prewrite', 'active', 'cleanup'):
            for kind in ('raw-handoff', 'configuration-owner', 'reference-only', 'current-receipt'):
                with self.subTest(phase=phase, kind=kind):
                    self.fresh()
                    self.setup_prefix(configured=True)
                    f = self.f
                    path = f.protected(self.retained_fixture, kind)
                    original = path.read_bytes()
                    def drift(held, *active):
                        if phase == 'prewrite':
                            held.prewrite()
                        elif phase == 'active':
                            held.active(active[0])
                        else:
                            held.after_cleanup()
                        path.write_bytes(original + b' ')  # Same parsed meaning.
                    with self.lifetimes(), self.assertRaises(ValueError):
                        self.driver(**{'before_core' if phase == 'prewrite' else
                                       'at_active' if phase == 'active' else 'after_cleanup': drift})
                    self.assertEqual(original + b' ', path.read_bytes())
                    self.assertEqual(self.user_nodes, f.subtree(f.store))
                    if phase == 'active':
                        self.assert_rollback()
                    elif phase == 'cleanup':
                        self.assertIn('cleanup', self.events)
                        for target, raw in self.oracle['changes'].items():
                            self.assertEqual(raw, target.read_bytes() if target.exists() else None)
                    else:
                        self.assertNotIn('active', self.events)

    def setup_foreign_prefix(self, declared):
        save = self.fixture.save_job
        def with_foreign(plan):
            roots = dict(plan['project_roots'])
            roots['z-foreign'] = next(iter(plan['source_project_roots'].values()))
            fresh = m.build_plan(home_dir=self.f.home, project_roots=roots,
                                 source_project_roots=plan['source_project_roots'])
            for field in ('records', 'receipts', 'historical_links'):
                self.assertEqual(len(plan[field]), len(fresh[field]))
                for old, new in zip(plan[field], fresh[field]):
                    self.assertEqual({k: v for k, v in old.items() if k != 'review'},
                                     {k: v for k, v in new.items() if k != 'review'})
                    new['review'] = copy.deepcopy(old['review'])
            save(fresh)  # BEFORE raw approval/C1, never after-approval plan editing.
        if declared:
            with mock.patch.object(self.fixture, 'save_job', side_effect=with_foreign):
                fixture = self.fixture.configured(declared=False)
        else:
            fixture = self.fixture.configured(declared=False)
        f = self.f
        self.oracle = b._prepare_domain(f.original, f.sha, 'project',
            baseline=copy.deepcopy(f.transition['baselines']['project']))
        self.fixture.producer.publish()
        self.prefix_raw = c._read_completion_inputs(home_dir=f.home, job_id=f.job_id)
        self.user_nodes, self.source_nodes = f.subtree(f.store), f.subtree(f.sources)
        self.original_job = copy.deepcopy(f.prepared['job'])
        self.project_store = Path(f.original['destinations']['project']['store'])
        f.evidence = json.loads(self.prefix_raw[3])
        f.foreign_pending(fixture)  # Real guarded B rollback-failure journal, no fabrication.
        pending = fixture.store / '.transactions'
        stash = f.base / 'foreign-pending-stash'
        pending.rename(stash)
        b._observe_committed_user_prefix(**self.fixture.locators())  # Original pins/bytes remain valid.
        return fixture, pending, stash

    def test_foreign_declared_and_source_only_journals_live_at_repeated_acquisition(self):
        for declared in (True, False):
            with self.subTest(declared=declared):
                self.fresh()
                fixture, pending, stash = self.setup_foreign_prefix(declared)
                captured, fired = {}, []
                tree, build = m._tree, m._build_plan
                state = {'in_plan': False, 'queries': 0}
                def planner(**kwargs):
                    state['in_plan'] = True
                    try:
                        return build(**kwargs)
                    finally:
                        state['in_plan'] = False
                def inventory(root):
                    selected = fixture.store if declared else pending
                    if state['in_plan'] and root == selected:
                        state['queries'] += 1
                        boundary = 2 if declared else 1  # Initial classification THEN receipt inventory.
                        if state['queries'] == boundary and not fired:
                            stash.rename(pending)
                            captured.update(self.f.subtree(pending))
                            fired.append(str(root))
                    return tree(root)
                def inject(held, active):
                    held.active(active)  # Full combined positive before late B insertion.
                    with mock.patch.object(m, '_build_plan', side_effect=planner), \
                            mock.patch.object(m, '_tree', side_effect=inventory):
                        held.active(active)
                with self.lifetimes(), self.assertRaises(ValueError):
                    self.driver(at_active=inject)
                self.assertEqual([str(fixture.store if declared else pending)], fired)
                self.assertEqual(captured, self.f.subtree(pending))
                self.assert_rollback()
                self.assertEqual(captured, self.f.subtree(pending))

    def test_valid_project_raw_repin_at_exact_p3_readback_refuses_before_core(self):
        self.setup_prefix()
        sync = c._fsync_directory
        fired = []
        def repin(path):
            result = sync(path)
            summary_path = self.f.jobpath / 'job.json'
            summary = json.loads(summary_path.read_bytes())
            if Path(path) == self.f.jobpath and summary['sequence'] == 3 and not fired:
                self.assert_live()
                target = self.f.jobpath / 'domains/project/prepared.json'
                raw = target.read_bytes() + b' \n'
                target.write_bytes(raw)
                summary['domains']['project']['prepared_sha256'] = c._sha(raw)
                summary_path.write_bytes(e._json_bytes(summary))
                self.assertEqual(raw, c._read_prefix_inputs(home_dir=self.f.home, job_id=self.f.job_id)[5])
                fired.append(True)
            return result
        with self.lifetimes(), mock.patch.object(c, '_fsync_directory', side_effect=repin), \
                mock.patch.object(e, '_apply_guarded_file_transaction', side_effect=AssertionError('unread core')):
            with self.assertRaisesRegex(ValueError, 'whole prefix invocation'):
                self.driver()
        self.assertEqual([True], fired)
        self.assertEqual(self.user_nodes, self.f.subtree(self.f.store))

    def test_p3_reader_physical_closure_and_pure_valid_p4_stays_unsupported(self):
        self.setup_prefix()
        with self.lifetimes():
            with c._owned_first_project_prearm(**self.request()) as held:
                held.prewrite()
        f = self.f
        state = c._acquire_project_prefix(home_dir=f.home, job_id=f.job_id)
        self.assertEqual(3, json.loads(state.closure[0])['sequence'])
        old_entries = (c._read_prepared_inputs, c._read_forward_inputs, c._read_completion_inputs)
        for entry in old_entries:
            with self.subTest(old=entry.__name__), self.assertRaises(ValueError):
                entry(home_dir=f.home, job_id=f.job_id)
        for relative in ('domains/project/prepared.json', 'domains/user/committed.json',
                         'blobs/' + next(iter(state.blobs))):
            path = f.jobpath / relative
            raw = path.read_bytes()
            for kind in ('mode', 'hardlink', 'symlink', 'missing'):
                with self.subTest(relative=relative, kind=kind):
                    donor = f.base / 'donor'
                    donor.write_bytes(raw)
                    donor.chmod(0o600)
                    if kind == 'mode':
                        path.chmod(0o644)
                    else:
                        path.unlink()
                        if kind == 'hardlink':
                            os.link(donor, path)
                        elif kind == 'symlink':
                            path.symlink_to(donor)
                    with self.assertRaises((ValueError, OSError)):
                        c._read_prefix_inputs(home_dir=f.home, job_id=f.job_id)
                    if path.exists() or path.is_symlink():
                        path.unlink()
                    path.write_bytes(raw)
                    path.chmod(0o600)
                    donor.unlink()
        for relative in ('domains/project/committed.json', '.job.json.prearming',
                         'domains/project/extra', 'blobs/' + '0' * 64):
            path = f.jobpath / relative
            path.write_bytes(b'{}')
            path.chmod(0o600)
            with self.subTest(orphan=relative), self.assertRaises((ValueError, OSError)):
                c._read_prefix_inputs(home_dir=f.home, job_id=f.job_id)
            path.unlink()
        args = dict(plan=state.plan, original_job=state.original_job, baselines=state.baselines,
            user_summary_raw=self.prefix_raw[0], user_prepared_raw=self.prefix_raw[3],
            user_committed_raw=self.prefix_raw[4], load_blob=lambda ref: state.blobs[c._blob_reference(ref)])
        committed = e._json_bytes(c._derive_project_completion(state.closure[5], **args))
        summary = json.loads(state.closure[0])
        summary['sequence'] = 4
        summary['domains']['project'].update(state='committed', committed_sha256=c._sha(committed))
        files = {path.relative_to(f.jobpath).as_posix(): path.read_bytes()
                 for path in f.jobpath.rglob('*') if path.is_file()}
        files.update({'job.json': e._json_bytes(summary), 'domains/project/committed.json': committed})
        self.assertEqual(4, c._validate_project_file_map(files, original_plan_raw=f.raw,
            original_job=state.original_job, original_plan_path=str(f.planfile),
            user_summary_raw=self.prefix_raw[0])['job']['sequence'])
        (f.jobpath / 'domains/project/committed.json').write_bytes(committed)
        (f.jobpath / 'domains/project/committed.json').chmod(0o600)
        (f.jobpath / 'job.json').write_bytes(files['job.json'])
        with self.assertRaisesRegex(ValueError, 'only actual U2 or first PROJECT P3'):
            c._read_prefix_inputs(home_dir=f.home, job_id=f.job_id)

    def blob_boundary_fault(self, kind):
        self.setup_prefix()
        f = self.f
        known = dict(c._acquire_project_prefix(home_dir=f.home, job_id=f.job_id).blobs)
        private = {path: (path.stat().st_dev, path.stat().st_ino, path.read_bytes())
                   for path in f.jobpath.rglob('*') if path.is_file()}
        writer = c._write_missing_prearm_blobs
        observed: dict = dict(injected=False, returned=False, yielded=False)
        held_fd = []
        def inject(jobpath, blobs, *args, **kwargs):
            self.assert_live()
            self.assertEqual(f.jobpath, jobpath)
            self.assertFalse(observed['injected'])
            choices = (set(blobs) - set(known) if kind == 'new' else
                       set(known) & set(blobs) if kind == 'shared' else
                       set(known) - set(blobs))
            self.assertTrue(choices, 'actual producer reference membership missing')
            digest = sorted(choices)[0]
            path = jobpath / 'blobs' / digest
            content = blobs[digest] if kind == 'new' else known[digest]
            self.assertEqual(digest, c._sha(content))
            observed.update(injected=True, path=path, content=content)
            if kind == 'new':
                self.assertFalse(path.exists())
                path.write_bytes(content)
                path.chmod(0o600)
                observed['identity'] = (path.stat().st_dev, path.stat().st_ino)
            else:
                self.assertEqual(content, path.read_bytes())
                fd = os.open(path, os.O_RDONLY)
                held_fd.append(fd)  # Keep the deleted inode allocated, no reuse ambiguity.
                path.unlink()
            result = writer(jobpath, blobs, *args, **kwargs)
            observed['returned'] = True
            if kind != 'new':
                observed['recreated'] = path.exists()
                if path.exists():
                    self.assertEqual(content, path.read_bytes())
                    self.assertNotEqual(os.fstat(held_fd[0]).st_ino, path.stat().st_ino)
            return result
        try:
            with self.lifetimes(), mock.patch.object(c, '_write_missing_prearm_blobs', side_effect=inject), \
                    mock.patch.object(e, '_apply_guarded_file_transaction', side_effect=AssertionError('core')):
                try:
                    with c._owned_first_project_prearm(**self.request()):
                        observed['yielded'] = True
                except (ValueError, OSError):
                    pass  # Final closure may independently refuse the deliberate fault.
            self.assertTrue(observed['injected'], 'did not reach post-preflight shared IO')
            self.assertFalse(observed['returned'], 'shared IO adopted/recreated late blob: ' + repr(observed))
            self.assertFalse(observed['yielded'])
            path = observed['path']
            if kind == 'new':
                self.assertEqual(observed['content'], path.read_bytes())
                self.assertEqual(observed['identity'], (path.stat().st_dev, path.stat().st_ino))
            else:
                self.assertFalse(path.exists(), 'missing verified member was repaired')
            for target, prior in private.items():
                if kind != 'new' and target == path:
                    continue  # Only the explicit test fault removed this USER reference.
                self.assertEqual(prior, (target.stat().st_dev, target.stat().st_ino, target.read_bytes()))
            self.assertEqual(self.user_nodes, f.subtree(f.store))
            self.assertEqual(self.source_nodes, f.subtree(f.sources))
            self.assertEqual(self.prefix_raw[0], (f.jobpath / 'job.json').read_bytes())
            self.assertFalse((f.jobpath / 'domains/project').exists())
            self.assertFalse((f.jobpath / '.job.json.prearming').exists())
            for target in self.oracle['changes']:
                self.assertFalse(target.exists())  # Earlier legitimate empty scaffolds may remain.
        finally:
            for fd in held_fd:
                os.close(fd)

    def test_late_blob_new_same_content_is_not_adopted(self):
        self.blob_boundary_fault('new')

    def test_late_blob_missing_shared_user_reference_is_not_recreated(self):
        self.blob_boundary_fault('shared')

    def test_late_blob_missing_unneeded_user_reference_still_refuses(self):
        self.blob_boundary_fault('unneeded')

    def test_new_digest_collision_after_namespace_check_is_still_exclusive(self):
        self.setup_prefix()
        f = self.f
        known = dict(c._acquire_project_prefix(home_dir=f.home, job_id=f.job_id).blobs)
        private = f.subtree(f.jobpath)
        exclusive = c._exclusive
        fault = {}
        def collide(path, raw):
            if Path(path).parent == f.jobpath / 'blobs' and not fault:
                self.assert_live()
                self.assertNotIn(Path(path).name, known)
                self.assertEqual(Path(path).name, c._sha(raw))
                Path(path).write_bytes(raw)
                Path(path).chmod(0o600)
                fault.update(path=Path(path), raw=raw, identity=c._identity(Path(path).parent))
                fault['file'] = (Path(path).stat().st_dev, Path(path).stat().st_ino)
            return exclusive(path, raw)
        with self.lifetimes(), mock.patch.object(c, '_exclusive', side_effect=collide):
            with self.assertRaises(FileExistsError):
                self.driver()
        self.assertTrue(fault)
        self.assertEqual(fault['raw'], fault['path'].read_bytes())
        self.assertEqual(fault['file'], (fault['path'].stat().st_dev, fault['path'].stat().st_ino))
        # Only the injected collision was added. Directory mtimes legitimately
        # change on its creation; every preexisting private file stays exact.
        after = f.subtree(f.jobpath)
        self.assertEqual(set(private) | {fault['path'].relative_to(f.jobpath).as_posix()}, set(after))
        for name, observation in private.items():
            if observation[-1] is not None:
                self.assertEqual(observation, after[name])
        self.assertEqual(self.user_nodes, f.subtree(f.store))

    def test_p3_readback_raw_sources_and_separate_origin_checkout_stay_real(self):
        for kind in ('raw-handoff', 'configuration-owner', 'reference-only',
                     'current-receipt', 'source-origin'):
            with self.subTest(kind=kind):
                self.fresh()
                self.setup_prefix(configured=True, declared=False)
                f = self.f
                validate, sync = b._validate_prefix_prewrite, c._fsync_directory
                captured, fault = {}, {}
                def positive(**kwargs):
                    result = validate(**kwargs)
                    captured.update(kwargs)
                    return result
                def readback(path):
                    result = sync(path)
                    if Path(path) != f.jobpath or fault:
                        return result
                    summary = json.loads((f.jobpath / 'job.json').read_bytes())
                    if summary['sequence'] != 3:
                        return result
                    self.assert_live()
                    self.assertTrue(captured)
                    self.assertIsNotNone(c._acquire_project_prefix(
                        home_dir=f.home, job_id=f.job_id).project_evidence)
                    validate(**captured)  # Actual complete positive proof in P3 before fault.
                    if kind == 'source-origin':
                        root = self.retained_fixture.root
                        self.assertNotEqual(root, f.project)
                        identities = c._identity(f.project), c._identity(self.retained_fixture.store)
                        old = c._identity(root)
                        saved = root.with_name(root.name + '.explicit-origin-fault')
                        root.rename(saved)
                        root.mkdir(mode=0o700)
                        for child in saved.iterdir():
                            child.rename(root / child.name)
                        self.assertNotEqual(old, c._identity(root))
                        self.assertEqual(identities, (c._identity(f.project),
                                                     c._identity(self.retained_fixture.store)))
                        fault['root'] = root
                        fault['identity'] = c._identity(root)
                    else:
                        target = f.protected(self.retained_fixture, kind)
                        raw = target.read_bytes() + b' '
                        target.write_bytes(raw)
                        fault.update(target=target, raw=raw)
                    fault['private'] = f.subtree(f.jobpath)
                    fault['sources'] = f.subtree(f.sources)
                    fault['retained'] = f.subtree(self.retained_fixture.store)
                    return result
                with self.lifetimes(), mock.patch.object(b, '_validate_prefix_prewrite', side_effect=positive), \
                        mock.patch.object(c, '_fsync_directory', side_effect=readback), \
                        mock.patch.object(e, '_apply_guarded_file_transaction',
                                          side_effect=AssertionError('source fault entered core')):
                    with self.assertRaises(ValueError):
                        self.driver()
                self.assertTrue(fault, 'P3 positive proof/fault boundary not reached')
                self.assertEqual(fault['private'], f.subtree(f.jobpath))
                self.assertEqual(fault['sources'], f.subtree(f.sources))
                self.assertEqual(fault['retained'], f.subtree(self.retained_fixture.store))
                self.assertEqual(self.user_nodes, f.subtree(f.store))
                self.assertEqual(3, json.loads((f.jobpath / 'job.json').read_bytes())['sequence'])
                self.assertFalse((f.jobpath / 'domains/project/committed.json').exists())
                self.assertNotIn('active', self.events)
                if kind == 'source-origin':
                    self.assertEqual(fault['identity'], c._identity(fault['root']))
                else:
                    self.assertEqual(fault['raw'], fault['target'].read_bytes())

    def test_p3_blob_count_preflight_before_any_new_private_artifact(self):
        self.setup_prefix()
        original_nodes = self.f.subtree(self.f.jobpath)
        # Tighten ONLY at the named union preflight, AFTER the independently
        # bounded U2 acquisitions. A smaller envelope cap would mask this check.
        acquire, derive = c._acquire_project_prefix, c._project_evidence
        boundary = {'derived': False, 'reads': 0}
        def evidence(**kwargs):
            result = derive(**kwargs)
            boundary['derived'] = True
            return result
        def acquired(**kwargs):
            result = acquire(**kwargs)
            if boundary['derived']:
                boundary['reads'] += 1
                if boundary['reads'] == 2:
                    c.MAX_PROJECT_PREARM_BLOBS = len(result.blobs)
            return result
        with self.lifetimes(), mock.patch.object(c, 'MAX_PROJECT_PREARM_BLOBS', c.MAX_PROJECT_PREARM_BLOBS), \
                mock.patch.object(c, '_acquire_project_prefix', side_effect=acquired), \
                mock.patch.object(c, '_project_evidence', side_effect=evidence), \
                mock.patch.object(c, '_exclusive', side_effect=AssertionError('count preflight wrote')):
            with self.assertRaisesRegex(ValueError, 'blob union entry cap'):
                self.driver()
        self.assertEqual(2, boundary['reads'])
        self.assertEqual(original_nodes, self.f.subtree(self.f.jobpath))

    def test_a_zero_target_project_refuses_before_any_canonical_effect(self):
        f = self.f
        f.seed()
        plan = m.build_plan(home_dir=f.home, project_roots={'project': f.project})
        for row in plan['records']:
            row['review'] = dict(disposition='general', reason='Explicit USER-only payload review',
                targets=[dict(destination='user', id=row['record']['id'],
                              payload=copy.deepcopy(row['record']), publish_approved=False)])
        self.fixture.save_job(plan)
        self.fixture.producer.publish()
        before = f.snapshot_nodes()
        with self.assertRaisesRegex(ValueError, 'verified-no-write'):
            self.enter()
        self.assertEqual(before, f.snapshot_nodes())
        self.assertFalse((f.project / '.session-learning').exists())

    def test_user_full_inventory_context_graph_marker_and_owned_child_are_rechecked(self):
        self.setup_prefix()
        f = self.f
        injection_mkdir = Path.mkdir
        with self.lifetimes():
            with c._owned_first_project_prearm(**self.request()) as held:
                targets = [f.store / 'index.md', f.store / 'retrieval.json',
                    next((f.store / 'lessons').glob('*.json')),
                    next((f.store / '.import-completions').glob('*.json'))]
                for path in targets:
                    raw = path.read_bytes()
                    held.prewrite()
                    path.write_bytes(raw + b' ')
                    with self.subTest(file=path.name), self.assertRaises(ValueError):
                        held.prewrite()
                    path.write_bytes(raw)
                    held.prewrite()
                user_root = c._identity(f.store)
                child = f.store / 'lessons'
                saved = f.base / 'original-user-lessons'
                child.rename(saved)
                injection_mkdir(child, mode=0o700)  # Deliberate source fault, NOT controller IO.
                self.assertEqual(user_root, c._identity(f.store))
                with self.assertRaisesRegex(ValueError, 'owned directory or parent identity changed'):
                    held.prewrite()
                child.rmdir()
                saved.rename(child)
                held.prewrite()

    def test_original_project_root_and_current_link_parent_pins_remain_binding(self):
        self.setup_prefix(configured=True)
        f = self.f
        with self.lifetimes():
            with c._owned_first_project_prearm(**self.request()) as held:
                for path in (f.project, self.retained_fixture.store / 'evidence'):
                    held.prewrite()
                    saved = f.base / ('saved-' + path.name)
                    path.rename(saved)
                    path.mkdir(mode=0o700)
                    for item in saved.iterdir():
                        item.rename(path / item.name)
                    with self.subTest(path=path.name), self.assertRaises(ValueError):
                        held.prewrite()
                    for item in path.iterdir():
                        item.rename(saved / item.name)
                    path.rmdir()
                    saved.rename(path)
                    held.prewrite()

    def test_precall_unrecorded_descendant_identity_is_not_invented_history(self):
        save = self.fixture.save_job
        def existing_empty_cases(plan):
            store = Path(plan['destinations']['project']['store'])
            (store / 'cases').mkdir(mode=0o700, exist_ok=True)
            fresh = m.build_plan(home_dir=self.f.home, project_roots=plan['project_roots'],
                                 source_project_roots=plan['source_project_roots'])
            for field in ('records', 'receipts', 'historical_links'):
                for old, new in zip(plan[field], fresh[field]):
                    self.assertEqual({k: v for k, v in old.items() if k != 'review'},
                                     {k: v for k, v in new.items() if k != 'review'})
                    new['review'] = copy.deepcopy(old['review'])
            save(fresh)
        with mock.patch.object(self.fixture, 'save_job', side_effect=existing_empty_cases):
            self.retained_fixture = self.fixture.configured()
        f = self.f
        self.oracle = b._prepare_domain(f.original, f.sha, 'project',
            baseline=copy.deepcopy(f.transition['baselines']['project']))
        self.fixture.producer.publish()
        self.prefix_raw = c._read_completion_inputs(home_dir=f.home, job_id=f.job_id)
        self.user_nodes, self.source_nodes = f.subtree(f.store), f.subtree(f.sources)
        self.original_job = copy.deepcopy(f.prepared['job'])
        self.project_store = Path(f.original['destinations']['project']['store'])
        root_identity = c._identity(self.project_store)
        child = self.project_store / 'cases'
        self.assertEqual([], list(child.iterdir()))
        self.assertNotIn(str(child), {row['path'] for row in self.original_job['initial_directory_bindings'].values()})
        saved = f.base / 'unrecorded-original-cases'
        old_identity = c._identity(child)
        child.rename(saved)
        child.mkdir(mode=0o700)
        saved.rmdir()
        self.assertNotEqual(old_identity, c._identity(child))
        self.assertEqual(root_identity, c._identity(self.project_store))
        with self.lifetimes():
            self.driver()

    def test_actual_owner_exit_error_preserves_canonical_after_and_guards_expire(self):
        self.setup_prefix()
        checked = e._checked_writer_lock
        @contextmanager
        def fail_exit(*args, **kwargs):
            with checked(*args, **kwargs) as locked:
                yield locked
                self.assert_live()
                raise RuntimeError('injected actual owner exit after cleanup')
        captured = []
        with self.lifetimes(), mock.patch.object(e, '_checked_writer_lock', side_effect=fail_exit):
            with self.assertRaisesRegex(RuntimeError, 'actual owner exit after cleanup'):
                self.driver(before_exit=lambda held: captured.append(held))
        self.assertIn('cleanup', self.events)
        self.assertNotIn('exit', self.events)
        self.assertEqual(self.oracle['inventory'], {row['path']: row for row in m._tree(self.project_store)[0]})
        self.assertEqual(3, json.loads((self.f.jobpath / 'job.json').read_bytes())['sequence'])
        self.assertFalse((self.f.jobpath / 'domains/project/committed.json').exists())
        with mock.patch.object(c, '_revalidate_prefix_authority', side_effect=AssertionError('expired guard read')):
            with self.assertRaisesRegex(ValueError, 'no longer belongs to a live invocation'):
                captured[0].prewrite()

    def test_exclusive_p3_private_io_fault_matrix_never_enters_core_or_adopts_partials(self):
        cases = [(name, op, side) for name in ('blob', 'prepared', 'temp')
                 for op in ('create', 'write', 'flush', 'file-fsync', 'dir-fsync')
                 for side in ('before', 'after')]
        cases += [(name, 'partial-write', 'during') for name in ('blob', 'prepared', 'temp')]
        cases += [('project-dir', 'mkdir', side) for side in ('before', 'after')]
        cases += [(name, 'dir-fsync', side) for name in ('project-dir', 'project-parent', 'summary')
                  for side in ('before', 'after')]
        cases += [('summary', 'replace', side) for side in ('before', 'after')]
        cases += [('p3', 'readback', side) for side in ('before', 'after')]
        for name, op, side in cases:
            with self.subTest(file=name, operation=op, side=side):
                self.fresh()
                self.setup_prefix()
                f = self.f
                user_private = {path: (path.stat().st_dev, path.stat().st_ino, path.read_bytes())
                    for path in (f.jobpath / 'domains/user').iterdir()}
                user_private.update({path: (path.stat().st_dev, path.stat().st_ino, path.read_bytes())
                    for path in (f.jobpath / 'blobs').iterdir()})
                state = {'active': None, 'fired': False, 'replaced': False, 'directory': False,
                         'summary_raw': None, 'prepared_raw': None}
                exclusive, opened, fdopen, sync = c._exclusive, os.open, os.fdopen, os.fsync
                directory, replace, reader, mkdir = c._fsync_directory, os.replace, c._read_prefix_inputs, Path.mkdir
                project_dir = f.jobpath / 'domains/project'
                def hit(label, operation, when):
                    if (label, operation, when) == (name, op, side) and not state['fired']:
                        self.assert_live()
                        state['fired'] = True
                        raise OSError('injected P3 ' + '/'.join((name, op, side)))
                def label(path):
                    path = Path(path)
                    if path.parent == f.jobpath / 'blobs':
                        return 'blob'
                    if path == project_dir / 'prepared.json':
                        return 'prepared'
                    if path == f.jobpath / '.job.json.prearming':
                        return 'temp'
                    return None
                def write(path, raw):
                    target = label(path)
                    self.assertIsNotNone(target, 'P3 overwrote a USER/unknown artifact')
                    if target == 'temp':
                        state['summary_raw'] = raw
                    elif target == 'prepared':
                        state['prepared_raw'] = raw
                    state['active'] = target
                    try:
                        return exclusive(path, raw)
                    finally:
                        state['active'] = None
                def create(path, flags, *args, **kwargs):
                    target = state['active']
                    if target and flags & os.O_EXCL:
                        hit(target, 'create', 'before')
                        fd = opened(path, flags, *args, **kwargs)
                        try:
                            hit(target, 'create', 'after')
                        except OSError:
                            os.close(fd)
                            raise
                        return fd
                    return opened(path, flags, *args, **kwargs)
                class Stream:
                    def __init__(self, stream, target):
                        self.stream, self.target = stream, target
                    def __enter__(self):
                        self.stream.__enter__()
                        return self
                    def __exit__(self, *args):
                        return self.stream.__exit__(*args)
                    def fileno(self):
                        return self.stream.fileno()
                    def write(self, raw):
                        hit(self.target, 'write', 'before')
                        if (self.target, 'partial-write', 'during') == (name, op, side):
                            self.stream.write(raw[:5])
                            hit(self.target, 'partial-write', 'during')
                        result = self.stream.write(raw)
                        hit(self.target, 'write', 'after')
                        return result
                    def flush(self):
                        hit(self.target, 'flush', 'before')
                        result = self.stream.flush()
                        hit(self.target, 'flush', 'after')
                        return result
                def stream(fd, mode, *args, **kwargs):
                    value = fdopen(fd, mode, *args, **kwargs)
                    return Stream(value, state['active']) if state['active'] and mode == 'wb' else value
                def fsync(fd):
                    if state['active'] and stat.S_ISREG(os.fstat(fd).st_mode):
                        hit(state['active'], 'file-fsync', 'before')
                        result = sync(fd)
                        hit(state['active'], 'file-fsync', 'after')
                        return result
                    return sync(fd)
                def dirsync(path):
                    target = state['active']
                    if target is None and Path(path) == project_dir:
                        target = 'project-dir'
                    elif target is None and Path(path) == project_dir.parent and state['directory']:
                        target = 'project-parent'
                    elif target is None and Path(path) == f.jobpath and state['replaced']:
                        target = 'summary'
                    hit(target, 'dir-fsync', 'before')
                    result = directory(path)
                    hit(target, 'dir-fsync', 'after')
                    return result
                def created(path, *args, **kwargs):
                    if Path(path) == project_dir:
                        hit('project-dir', 'mkdir', 'before')
                    result = mkdir(path, *args, **kwargs)
                    if Path(path) == project_dir:
                        state['directory'] = True
                        hit('project-dir', 'mkdir', 'after')
                    return result
                def renamed(src, dst):
                    self.assertEqual(f.jobpath / '.job.json.prearming', Path(src))
                    hit('summary', 'replace', 'before')
                    result = replace(src, dst)
                    state['replaced'] = True
                    hit('summary', 'replace', 'after')
                    return result
                def read(**request):
                    if state['replaced']:
                        hit('p3', 'readback', 'before')
                    result = reader(**request)
                    if state['replaced']:
                        hit('p3', 'readback', 'after')
                    return result
                with self.lifetimes(), ExitStack() as stack:
                    for obj, attr, fn in ((c, '_exclusive', write), (os, 'open', create),
                            (os, 'fdopen', stream), (os, 'fsync', fsync),
                            (c, '_fsync_directory', dirsync), (os, 'replace', renamed),
                            (Path, 'mkdir', created), (c, '_read_prefix_inputs', read)):
                        stack.enter_context(mock.patch.object(obj, attr, new=fn))
                    stack.enter_context(mock.patch.object(e, '_apply_guarded_file_transaction',
                        side_effect=AssertionError('partial P3 entered core')))
                    with self.assertRaisesRegex(OSError, 'injected P3'):
                        self.driver()
                self.assertTrue(state['fired'], 'fault did not reach actual named operation')
                self.assertEqual(self.user_nodes, f.subtree(f.store))
                self.assertEqual(self.source_nodes, f.subtree(f.sources))
                for path, observation in user_private.items():
                    self.assertEqual(observation, (path.stat().st_dev, path.stat().st_ino, path.read_bytes()))
                actual_summary = (f.jobpath / 'job.json').read_bytes()
                if state['replaced']:
                    self.assertEqual(state['summary_raw'], actual_summary)
                    self.assertEqual(state['prepared_raw'], c._read_prefix_inputs(home_dir=f.home, job_id=f.job_id)[5])
                    self.assertFalse((f.jobpath / '.job.json.prearming').exists())
                else:
                    self.assertEqual(self.prefix_raw[0], actual_summary)
                for path in self.oracle['changes']:
                    self.assertFalse(path.exists(), 'private failure wrote PROJECT payload')
                before_retry = f.snapshot_nodes()
                with self.assertRaises((ValueError, OSError)):
                    self.enter()
                self.assertEqual(before_retry, f.snapshot_nodes())
