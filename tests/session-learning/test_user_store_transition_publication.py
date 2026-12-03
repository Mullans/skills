"""First USER publication only; all IO uses disposable producer fixtures."""
import copy
from contextlib import ExitStack, contextmanager
import json
from pathlib import Path
from typing import Any
import unittest
from unittest import mock

import test_user_store_owned_execution as execution

c, b, m, e = execution.c, execution.b, execution.m, execution.e


class PublicationTests(unittest.TestCase):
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
    evidence: dict
    candidates: dict
    preimages: dict
    events: list
    live: set
    setUp = execution.OwnedExecutionTests.setUp
    seed = execution.OwnedExecutionTests.seed
    save = execution.OwnedExecutionTests.save
    snapshot = execution.OwnedExecutionTests.snapshot
    snapshot_nodes = execution.OwnedExecutionTests.snapshot_nodes
    authorization = execution.OwnedExecutionTests.authorization
    reviewed = execution.OwnedExecutionTests.reviewed
    kwargs = execution.OwnedExecutionTests.kwargs
    job = execution.OwnedExecutionTests.job
    request = execution.OwnedExecutionTests.request
    owned = execution.OwnedExecutionTests.owned
    lifetimes: Any = execution.OwnedExecutionTests.lifetimes
    assert_live = execution.OwnedExecutionTests.assert_live
    assert_released = execution.OwnedExecutionTests.assert_released
    hydrate = execution.OwnedExecutionTests.hydrate
    assert_private_unchanged = execution.OwnedExecutionTests.assert_private_unchanged
    check_callback = execution.OwnedExecutionTests.check_callback
    advanced = execution.OwnedExecutionTests.advanced
    validate = execution.OwnedExecutionTests.validate
    source_job = execution.OwnedExecutionTests.source_job
    subtree = execution.OwnedExecutionTests.subtree
    original_pins = execution.OwnedExecutionTests.original_pins
    assert_failed_scaffold = execution.OwnedExecutionTests.assert_failed_scaffold

    def publish(self, **changes):
        self.assertTrue(callable(getattr(b, '_publish_transition_domain', None)),
                        'missing first-USER private publication adapter')
        return b._publish_transition_domain(**self.request(**changes))

    @contextmanager
    def observed(self, *, after_yield=None, at_callback=None, after_cleanup=None):
        self.assertTrue(callable(getattr(b, '_publish_transition_domain', None)),
                        'missing first-USER private publication adapter')
        owned, core, active, transition = (c._owned_domain_prearm,
            e._apply_guarded_file_transaction, b._validate_active_domain, m._validate_transition)
        @contextmanager
        def context(**request):
            with owned(**request) as raw:
                self.hydrate(raw)
                if after_yield:
                    after_yield()
                yield raw
        def callback(**request):
            self.check_callback(request['active_transaction'])
            self.events.append('active-callback')
            with self.assertRaisesRegex(ValueError, 'blockers'):
                transition(self.raw, self.sha, self.advanced(), home_dir=self.home)
            if at_callback:
                at_callback()
            with ExitStack() as locks:
                for obj, name in ((c, '_ownership'), (e, 'writer_lock'),
                        (e, '_checked_writer_lock'), (e, '_posix_writer_lock'),
                        (e, 'recover_transactions')):
                    locks.enter_context(mock.patch.object(obj, name,
                        side_effect=AssertionError('active proof attempted lock/recovery: ' + name)))
                return active(**request)
        def guarded(*args, **kwargs):
            self.assert_live()
            self.events.append('core-entry')
            self.assertEqual((self.store, self.candidates), args)
            self.assertEqual(self.evidence['transaction_id'], kwargs['transaction_id'])
            self.assertEqual(self.store, kwargs['transaction_store'])
            result = core(*args, **kwargs)
            self.assert_live()
            self.assertFalse((self.store / '.transactions').exists())
            self.events.append('core-cleanup')
            if after_cleanup:
                after_cleanup()
            return result
        def clean(*args, **kwargs):
            if 'core-cleanup' in self.events:
                self.assert_live()
                self.assertEqual(['user'], args[2]['completed'])
                self.assertEqual(self.transition['baselines'], args[2]['baselines'])
                self.events.append('postclean-c2')
            return transition(*args, **kwargs)
        with self.lifetimes(), ExitStack() as stack:
            for obj, name, replacement in ((c, '_owned_domain_prearm', context),
                    (e, '_apply_guarded_file_transaction', guarded),
                    (b, '_validate_active_domain', callback), (m, '_validate_transition', clean)):
                stack.enter_context(mock.patch.object(obj, name, side_effect=replacement))
            for name in ('apply_file_transaction', 'recover_transactions', 'writer_lock'):
                stack.enter_context(mock.patch.object(e, name, side_effect=AssertionError(name)))
            yield

    def test_missing_adapter_and_real_17mib_publication_chain(self):
        self.job(existing=False, large=True)
        self.assertFalse(self.store.exists())
        self.assertEqual(17 * 1024 * 1024, len(self.raw))
        original_nodes = self.snapshot_nodes()
        with self.observed():
            result = self.publish()
            self.assertEqual(set(), self.live, 'result escaped before actual context exit')
        self.assertEqual('published-unrecorded', result['status'])
        self.assertEqual('applying-prepared', result['job_private_state'])
        self.assertEqual('user', result['destination'])
        self.assertEqual(self.evidence['import_id'], result['import_id'])
        self.assertEqual(self.evidence['transaction_id'], result['transaction_id'])
        self.assertEqual(self.evidence['expected_after']['domain_revision'], result['domain_revision'])
        self.assertIn('active-callback', self.events)
        self.assertIn('postclean-c2', self.events)
        self.assertLess(self.events.index('postclean-c2'), self.events.index('checked-exit'))
        self.assertEqual(13, len(self.evidence))
        self.assertEqual(64 * 1024 * 1024, c.PLAN_BYTES)
        self.assertEqual(256, c.MAX_DOMAINS)
        self.assertEqual(self.evidence['expected_after']['inventory'], m._tree(self.store)[0])
        self.assertEqual(self.raw, self.planfile.read_bytes())
        self.assertEqual(self.raw, (self.jobpath / 'approved-plan.json').read_bytes())
        for path, after in self.candidates.items():
            self.assertEqual(after, path.read_bytes() if path.exists() else None)
        private = c._base(self.home).relative_to(self.base).as_posix()
        canonical = self.store.relative_to(self.base).as_posix()
        parent = self.store.parent.relative_to(self.base).as_posix()
        def retained(nodes):
            return {k: (v[:3] + v[4:] if k == parent else v) for k, v in nodes.items()
                    if not k.startswith((private, canonical))}
        self.assertEqual(retained(original_nodes), retained(self.snapshot_nodes()))
        self.assert_private_unchanged()
        self.assert_released()
        before = self.snapshot_nodes()
        with mock.patch.object(c, '_ownership', side_effect=AssertionError('ARMED ownership')):
            with self.assertRaises(ValueError):
                self.publish()
        self.assertEqual(before, self.snapshot_nodes())

    def protected(self, fixture, mutation):
        reference = next(link['reference_sources'][0] for link in self.original['historical_links']
                         if link['reference_sources'])
        return {'raw-handoff': fixture.handoff,
            'configuration-owner': fixture.sources / fixture.partition / 'staging/configuration-owner.json',
            'reference-only': fixture.store / reference['path'],
            'current-receipt': fixture.store / 'receipts' / fixture.handoff.name}[mutation]

    def test_preentry_fresh_source_guards_before_core(self):
        for mutation in ('raw-handoff', 'configuration-owner', 'reference-only', 'current-receipt'):
            with self.subTest(mutation=mutation):
                if hasattr(self, 'evidence'):
                    del self.evidence
                fixture = self.source_job(declared=False)
                path = self.protected(fixture, mutation)
                raw = path.read_bytes()
                def drift():
                    path.write_bytes(raw + b' ')
                    self.original_pins()
                with self.observed(after_yield=drift), mock.patch.object(e,
                        '_apply_guarded_file_transaction', side_effect=AssertionError('preentry reached core')):
                    with self.assertRaises(ValueError):
                        self.publish()
                self.assertEqual(raw + b' ', path.read_bytes())
                self.assert_failed_scaffold()

    def foreign_pending(self, fixture):
        config = fixture.store / 'config.local.json'
        old, atomic = config.read_bytes(), e._atomic_write_bytes
        def interrupted(path, content):
            result = atomic(path, content)
            if path == config and content == old:
                raise OSError('isolated B restore durability interruption')
            return result
        def refuse(_):
            raise ValueError('isolated B validation interruption')
        with e._checked_writer_lock(fixture.root, expected_identity=c._identity(fixture.root)), \
                mock.patch.object(e, '_atomic_write_bytes', side_effect=interrupted):
            with self.assertRaisesRegex(OSError, 'rollback incomplete'):
                e._apply_guarded_file_transaction(fixture.root, {config: old + b' '},
                    transaction_store=fixture.store, transaction_id='b' * 32, active_validator=refuse)
        self.assertEqual(old, config.read_bytes())
        self.assertTrue((fixture.store / '.transactions' / ('b' * 32) / 'journal.json').exists())
        self.original_pins()

    def test_actual_callback_foreign_pending_rolls_back_only_user(self):
        for declared in (True, False):
            with self.subTest(declared=declared):
                if hasattr(self, 'evidence'):
                    del self.evidence
                fixture = self.source_job(declared=declared)
                foreign = {}
                def inject():
                    # B uses a real guarded core but is not A's entry wrapper.
                    with mock.patch.object(e, '_apply_guarded_file_transaction', original_core):
                        self.foreign_pending(fixture)
                    foreign.update(self.subtree(fixture.store))
                original_core = e._apply_guarded_file_transaction
                with self.observed(at_callback=inject):
                    with self.assertRaises(ValueError):
                        self.publish()
                self.assertIn('active-callback', self.events)
                self.assertNotIn('core-cleanup', self.events)
                self.assertEqual(foreign, self.subtree(fixture.store))
                self.assert_failed_scaffold()
                self.assertEqual(foreign, self.subtree(fixture.store))

    def test_callback_protected_endpoint_drift_rolls_back(self):
        for mutation in ('raw-handoff', 'configuration-owner', 'reference-only', 'current-receipt'):
            with self.subTest(mutation=mutation):
                if hasattr(self, 'evidence'):
                    del self.evidence
                fixture = self.source_job(declared=False)
                path = self.protected(fixture, mutation)
                raw = path.read_bytes()
                def inject():
                    path.write_bytes(raw + b' ')
                    self.original_pins()
                with self.observed(at_callback=inject):
                    with self.assertRaises(ValueError):
                        self.publish()
                self.assertEqual(raw + b' ', path.read_bytes())
                self.assert_failed_scaffold()

    def test_postcleanup_source_and_authority_fail_without_compensating_rollback(self):
        for mutation in ('raw-handoff', 'reference-only', 'authorization'):
            with self.subTest(mutation=mutation):
                if hasattr(self, 'evidence'):
                    del self.evidence
                fixture = self.source_job(declared=False)
                path = self.authfile if mutation == 'authorization' else self.protected(fixture, mutation)
                raw = path.read_bytes()
                def drift():
                    path.write_bytes(raw + b' ')
                with self.observed(after_cleanup=drift):
                    with self.assertRaisesRegex(ValueError,
                            'canonical publication completed; private state remains unrecorded'):
                        self.publish()
                self.assertIn('core-cleanup', self.events)
                self.assertEqual(raw + b' ', path.read_bytes())
                self.assertEqual(self.evidence['expected_after']['inventory'], m._tree(self.store)[0])
                self.assert_private_unchanged()
                before = self.snapshot_nodes()
                with mock.patch.object(c, '_ownership', side_effect=AssertionError('ARMED adopted')):
                    with self.assertRaises(ValueError):
                        self.publish()
                self.assertEqual(before, self.snapshot_nodes())

    def test_exact_prepared_bytes_not_merely_selfconsistent_claim(self):
        self.job(existing=False)
        def replace():
            value, blobs = c._evidence(self.original, self.prepared['job'], self.transition['baselines'],
                'user', 'd' * 32, self.evidence['expected_before']['journal']['target_identities'],
                owned_directories=self.evidence['owned_directories'])
            for digest, raw in blobs.items():
                path = self.jobpath / 'blobs' / digest
                if not path.exists():
                    path.write_bytes(raw)
                    path.chmod(0o600)
            raw = e._json_bytes(value)
            (self.jobpath / 'domains/user/prepared.json').write_bytes(raw)
            job = json.loads((self.jobpath / 'job.json').read_bytes())
            job['domains']['user']['prepared_sha256'] = c._sha(raw)
            (self.jobpath / 'job.json').write_bytes(e._json_bytes(job))
            self.assertEqual(raw, c._read_forward_inputs(home_dir=self.home, job_id=self.job_id)[3])
        with self.observed(after_yield=replace), mock.patch.object(e,
                '_apply_guarded_file_transaction', side_effect=AssertionError('different claim reached core')):
            with self.assertRaises(ValueError):
                self.publish()
        self.assertFalse((self.store / '.transactions').exists())
        for path, raw in self.preimages.items():
            self.assertEqual(raw, path.read_bytes() if path.exists() else None)

    def test_early_invalid_inputs_no_lookup_or_writer(self):
        self.job(existing=False)
        before = self.snapshot_nodes()
        cases = [dict(action='rollback'), dict(action='invented'), dict(original_raw=self.raw + b' '),
                 dict(approved_plan_file_sha256='0' * 64), dict(destination='project')]
        for changes in cases:
            with self.subTest(changes=tuple(changes)), mock.patch.object(c, '_read_prepared_inputs',
                    side_effect=AssertionError('early invalid lookup')), mock.patch.object(c, '_ownership',
                    side_effect=AssertionError('early invalid ownership')):
                with self.assertRaises(ValueError):
                    self.publish(**changes)
        self.assertEqual(before, self.snapshot_nodes())

    def test_shared_fresh_checker_and_existing_ready_are_preserved(self):
        self.job()
        ready = (self.store / 'ready.json').read_bytes()
        phases = []
        fresh = c._fresh_owned_prewrite
        def check(**request):
            phases.append(request['frozen'].job['phase'])
            return fresh(**request)
        with mock.patch.object(c, '_fresh_owned_prewrite', side_effect=check), \
                mock.patch.object(e, 'recover_transactions', side_effect=AssertionError('recovery')):
            result = self.publish()
        self.assertEqual(['prepared', 'prepared', 'applying'], phases)
        self.assertEqual('published-unrecorded', result['status'])
        self.assertEqual(ready, (self.store / 'ready.json').read_bytes())
        self.assertEqual('applying', json.loads((self.jobpath / 'job.json').read_bytes())['phase'])
        self.assertEqual(('user',), m._validate_transition(self.raw, self.sha,
            self.advanced(), home_dir=self.home).completed)

    def test_invalid_transition_and_untrusted_extra_arguments_have_no_effect(self):
        self.job(existing=False)
        prefix = copy.deepcopy(self.transition)
        prefix['completed'] = ['user']
        extra = copy.deepcopy(self.transition)
        extra['baselines']['extra'] = copy.deepcopy(extra['baselines']['user'])
        unknown = dict(self.transition, provenance='not-authority')
        before = self.snapshot_nodes()
        for transition in (prefix, extra, unknown):
            with self.subTest(keys=tuple(transition)), mock.patch.object(c, '_ownership',
                    side_effect=AssertionError('invalid transition ownership')):
                with self.assertRaises(ValueError):
                    self.publish(transition=transition)
        for key in ('provenance', 'evidence', 'postinventory', 'tree_reader', 'lock_tuple'):
            with self.subTest(key=key):
                with self.assertRaises(TypeError):
                    self.publish(**{key: {}})
        self.assertEqual(before, self.snapshot_nodes())

    def test_external_assertion_and_original_are_checked_before_private_lookup(self):
        self.job(existing=False)
        original_auth = self.authfile.read_bytes()
        cases = []
        for field, value in (('schema_version', 1), ('approved_plan_file_sha256', '0' * 64),
                             ('home', str(self.base)), ('actions', ['rollback'])):
            auth = json.loads(original_auth)
            auth[field] = value
            cases.append(e._json_bytes(auth))
        copyfile = self.base / 'wrong-original-copy.json'
        copyfile.write_bytes(self.raw + b' ')
        auth = json.loads(original_auth)
        auth['original_plan_path'] = str(copyfile)
        cases.append(e._json_bytes(auth))
        for auth in cases:
            self.authfile.write_bytes(auth)
            before = self.snapshot_nodes()
            with mock.patch.object(c, '_read_prepared_inputs', side_effect=AssertionError('private lookup')), \
                    mock.patch.object(c, '_ownership', side_effect=AssertionError('private ownership')):
                with self.assertRaises(ValueError):
                    self.publish()
            self.assertEqual(before, self.snapshot_nodes())
        self.authfile.write_bytes(original_auth)
        self.planfile.write_bytes(self.raw + b' ')
        before = self.snapshot_nodes()
        with mock.patch.object(c, '_read_prepared_inputs', side_effect=AssertionError('private lookup')):
            with self.assertRaisesRegex(ValueError, 'exact original'):
                self.publish(action='apply')
        self.assertEqual(before, self.snapshot_nodes())
        # Explicit AUTHv2 retained-copy resume is only pristine-C1 forward entry,
        # not ARMED replay or private progress/completion.
        with mock.patch.object(e, 'recover_transactions', side_effect=AssertionError('resume recovery')):
            result = self.publish(action='resume')
        self.assertEqual('published-unrecorded', result['status'])
        self.assertEqual(self.raw + b' ', self.planfile.read_bytes())
        self.assertEqual(self.raw, (self.jobpath / 'approved-plan.json').read_bytes())
        before = self.snapshot_nodes()
        with mock.patch.object(c, '_ownership', side_effect=AssertionError('ARMED resume ownership')):
            with self.assertRaises(ValueError):
                self.publish(action='resume')
        self.assertEqual(before, self.snapshot_nodes())

    def test_preentry_foreign_pending_real_source_only_journal(self):
        fixture = self.source_job(declared=False)
        foreign = {}
        original_core = e._apply_guarded_file_transaction
        def inject():
            with mock.patch.object(e, '_apply_guarded_file_transaction', original_core):
                self.foreign_pending(fixture)
            foreign.update(self.subtree(fixture.store))
        with self.observed(after_yield=inject), mock.patch.object(e,
                '_apply_guarded_file_transaction', side_effect=AssertionError('pending B reached A core')):
            with self.assertRaisesRegex(ValueError, 'source inventory or plan contract changed: blockers'):
                self.publish()
        self.assertEqual(foreign, self.subtree(fixture.store))
        self.assert_failed_scaffold()

    def test_zero_target_no_effect(self):
        self.job(existing=False)
        plan = copy.deepcopy(self.original)
        for row in plan['records']:
            row['review'] = dict(disposition='hold', reason='Explicit synthetic no-write review', targets=[])
        self.save(plan)
        self.raw, self.original = self.planfile.read_bytes(), plan
        self.transition = dict(schema_version=1, kind='committed-prefix-v1', completed=[],
            baselines={name: b._capture_baseline(plan, name) for name in plan['destinations']})
        auth = self.authorization(retain_exact_copy_for_resume=True)
        self.prepared = c.prepare_job(plan_file=self.planfile, approved_plan_file_sha256=self.sha,
            authorization_file=self.authfile, home_dir=self.home)
        self.job_id, self.jobpath = auth['job_id'], Path(self.prepared['job_file']).parent
        before = self.snapshot_nodes()
        with mock.patch.object(c, '_ownership', side_effect=AssertionError('zero target ownership')), \
                mock.patch.object(e, '_apply_guarded_file_transaction', side_effect=AssertionError('zero target core')):
            with self.assertRaisesRegex(ValueError, 'verified-no-write'):
                self.publish()
        self.assertEqual(before, self.snapshot_nodes())
        self.assertFalse(self.store.exists())
