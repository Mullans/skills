"""Read-only C3b: real C1 authority, C2 prefix, original C3a preimages."""
import copy
from contextlib import ExitStack
import hashlib
import json
import os
from pathlib import Path
import unittest
from unittest import mock
from typing import Any

import test_user_store_transitions as transitions
import test_user_store_coordinator as authority
import test_user_store_import as fixtures
import session_learning_user_store_coordinator as c
import session_learning_user_store_import as b

m, e = fixtures.m, fixtures.e


class TransitionImportTests(unittest.TestCase):
    base: Path
    home: Path
    project: Path
    sources: Path
    store: Path
    planfile: Path
    sha: str
    transition: dict
    raw: bytes
    original: dict
    authfile: Path

    setUp = fixtures.DomainImportTests.setUp
    seed = fixtures.DomainImportTests.seed
    save = fixtures.DomainImportTests.save
    snapshot = fixtures.DomainImportTests.snapshot
    apply = fixtures.DomainImportTests.apply
    initial_plan = fixtures.DomainImportTests.plan
    inactive_project_lesson = fixtures.DomainImportTests.inactive_project_lesson
    reviewed = transitions.TransitionViewTests.reviewed
    commit_first = transitions.TransitionViewTests.commit_first
    authorization = authority.AuthorityTests.authorization
    snapshot_nodes = authority.AuthorityTests.snapshot_nodes

    def job(self, *, retain=True, empty=False):
        if empty:
            plan = m.build_plan(home_dir=self.home, project_roots={'project': self.project})
            self.save(plan)
            self.raw = self.planfile.read_bytes()
            self.original = copy.deepcopy(plan)
            self.transition = dict(schema_version=1, kind='committed-prefix-v1', completed=[],
                baselines={n: b._capture_baseline(plan, n) for n in plan['destinations']})
        else:
            plan = self.reviewed()
        auth = self.authorization(retain_exact_copy_for_resume=retain)
        self.prepared = c.prepare_job(plan_file=self.planfile, approved_plan_file_sha256=self.sha,
            authorization_file=self.authfile, home_dir=self.home)
        self.job_id = auth['job_id']
        self.jobpath = Path(self.prepared['job_file']).parent
        return plan

    def kwargs(self, **changes):
        result: dict[str, Any] = dict(home_dir=self.home, job_id=self.job_id,
            approved_plan_file_sha256=self.sha, authorization_file=self.authfile, action='resume')
        result.update(changes)
        return result

    def readonly(self, callback):
        before = self.snapshot_nodes()
        with ExitStack() as stack:
            for obj, name in [(c, '_mkdirs'), (c, '_exclusive'), (c, '_ownership'),
                              (e, 'writer_lock'), (e, 'apply_file_transaction'),
                              (e, 'recover_transactions')]:
                if hasattr(obj, name):
                    stack.enter_context(mock.patch.object(obj, name,
                        side_effect=AssertionError('read-only operation called ' + name)))
            try:
                return callback()
            finally:
                self.assertEqual(before, self.snapshot_nodes())

    def read(self, **changes):
        self.assertTrue(callable(getattr(c, '_revalidate_job_authority', None)),
                        'immutable input-only authority reader missing')
        return self.readonly(lambda: c._revalidate_job_authority(**self.kwargs(**changes)))

    def prepare(self, destination='project', **changes):
        self.assertTrue(callable(getattr(b, '_prepare_transition_domain', None)),
                        'read-only next-domain adapter missing')
        kwargs = self.kwargs()
        kwargs.update(original_raw=self.raw, transition=self.transition, destination=destination)
        kwargs.update(changes)
        return self.readonly(lambda: b._prepare_transition_domain(**kwargs))

    def test_real_prefix_authority_split_and_deterministic_next_project(self):
        plan = self.job()
        self.commit_first()
        for api, kwargs in [(c.inspect_job, dict(home_dir=self.home, job_id=self.job_id)),
                            (c.revalidate_authority, self.kwargs())]:
            with self.assertRaisesRegex(ValueError, 'destination revision'):
                self.readonly(lambda: api(**kwargs))
        inputs = self.read()
        self.assertEqual(self.raw, inputs.original_raw)
        self.assertEqual(str(self.planfile), inputs.original_plan_path)
        self.assertEqual('not-granted', inputs.authorization)
        with self.assertRaises(AttributeError):
            inputs.action = 'apply'
        result = self.prepare()
        expected = b._prepare_domain(plan, self.sha, 'project',
            baseline=self.transition['baselines']['project'])
        self.assertEqual(dict(result.changes), expected['changes'])
        self.assertEqual(json.loads(result.marker_raw), expected['marker'])
        self.assertEqual(json.loads(result.after_inventory_raw),
                         sorted(expected['inventory'].values(), key=lambda row: row['path']))
        self.assertEqual(json.loads(result.after_context_raw), expected['context_surfaces'])
        self.assertEqual(Path(plan['destinations']['project']['root']), result.confinement)
        self.assertEqual(set(expected['changes']), set(dict(result.preimages)))
        self.assertTrue(all(raw is None for _, raw in result.preimages))
        self.assertIn(self.project / 'AGENTS.md', dict(result.changes))
        self.assertIn('observed_prefix_directories_not_owned', json.loads(result.physical_expectations_raw))
        self.assertEqual('not-granted', result.authorization)
        self.assertEqual(result, self.prepare())
        with self.assertRaises(AttributeError):
            result.changes = ()
        self.assertFalse((self.project / '.session-learning').exists())

    def test_absent_user_preflight_stays_absent(self):
        self.job()
        result = self.prepare('user')
        self.assertFalse(self.store.exists())
        self.assertEqual(self.store, result.confinement)
        physical = json.loads(result.physical_expectations_raw)
        self.assertFalse(physical['current_bindings']['canonical:user']['existed'])
        self.assertIn(str(self.store), physical['current_bindings']['canonical:user']['scaffolding'])
        self.assertFalse(physical['locked_fd_proof'])

    def test_zero_target_is_as_is_without_derivation_or_marker(self):
        plan = self.job(empty=True)
        with mock.patch.object(b, '_prepare_domain', side_effect=AssertionError('zero-target derivation')):
            result = self.prepare('user')
        self.assertEqual('verified-no-write', result.status)
        self.assertEqual((), result.changes)
        self.assertEqual((), result.preimages)
        self.assertIsNone(result.marker_raw)
        self.assertEqual(result.before_inventory_raw, result.after_inventory_raw)
        self.assertEqual(json.loads(result.after_inventory_raw), plan['destinations']['user']['inventory'])
        self.assertFalse(self.store.exists())

    def test_only_exact_next_domain_can_be_selected(self):
        self.job()
        with self.assertRaisesRegex(ValueError, 'next domain'):
            self.prepare('project')
        self.commit_first()
        for name in ('user', 'unknown'):
            with self.subTest(name=name), self.assertRaisesRegex(ValueError, 'next domain'):
                self.prepare(name)
        self.transition['completed'] = ['project']
        with self.assertRaisesRegex(ValueError, 'prefix'):
            self.prepare()

    def test_external_identity_is_checked_before_private_lookup(self):
        self.job()
        for changes, message in [({'approved_plan_file_sha256': 'BAD'}, 'SHA256'),
            ({'job_id': 'f' * 64}, 'external job identity'),
            ({'home_dir': self.base}, 'external job identity'),
            ({'action': 'made-up'}, 'known authority action'),
            ({'action': 'rollback'}, 'not explicitly authorized')]:
            with self.subTest(changes=changes), mock.patch.object(c, '_read_prepared_inputs',
                    side_effect=AssertionError('private lookup before external identity'), create=True):
                with self.assertRaisesRegex(ValueError, message):
                    self.read(**changes)

    def test_raw_bytes_and_original_locator_are_not_substitutable(self):
        self.job()
        self.commit_first()
        with self.assertRaisesRegex(ValueError, 'original raw'):
            self.prepare(original_raw=self.raw + b' ')
        alternate = self.base / 'alternate.json'
        alternate.write_bytes(self.raw)
        value = copy.deepcopy(self.prepared['job'])
        value['original_plan_path'] = str(alternate)
        (self.jobpath / 'job.json').write_bytes(e._json_bytes(value))
        with self.assertRaisesRegex(ValueError, 'original plan path differs'):
            self.read()

    def test_resume_retains_independently_asserted_locator(self):
        self.job()
        self.commit_first()
        self.planfile.unlink()
        inputs = self.read()
        self.assertEqual('missing', inputs.original_plan_status)
        self.assertEqual(str(self.planfile), inputs.original_plan_path)
        self.prepare()
        with self.assertRaisesRegex(ValueError, 'exact original'):
            self.read(action='apply')
        self.planfile.write_bytes(self.raw + b' ')
        self.assertEqual('changed', self.read().original_plan_status)
        self.prepare()
        with self.assertRaisesRegex(ValueError, 'exact original'):
            self.prepare(action='apply')

    def test_false_retention_refuses_missing_and_changed(self):
        self.job(retain=False)
        self.planfile.unlink()
        with self.assertRaisesRegex(ValueError, 'exact original'):
            self.read()
        self.planfile.write_bytes(self.raw + b' ')
        with self.assertRaisesRegex(ValueError, 'exact original'):
            self.read()

    def test_invalid_original_is_not_missing_permission(self):
        self.job()
        self.planfile.unlink()
        for kind in ('symlink', 'directory', 'fifo'):
            with self.subTest(kind=kind):
                if kind == 'symlink': self.planfile.symlink_to(self.base / 'missing')
                elif kind == 'directory': self.planfile.mkdir()
                else: os.mkfifo(self.planfile)
                try:
                    with self.assertRaises((ValueError, OSError)):
                        self.read()
                finally:
                    if kind == 'directory': self.planfile.rmdir()
                    else: self.planfile.unlink()

    def test_assertions_are_reread_exactly_and_privately(self):
        self.job()
        self.commit_first()
        self.read()
        self.prepare()
        original = self.authfile.read_bytes()
        self.authfile.write_bytes(original + b' ')
        with self.assertRaisesRegex(ValueError, 'immutable assertion'):
            self.prepare()
        self.authfile.write_bytes(original)
        retained = self.jobpath / 'authorization.json'
        retained.write_bytes(original + b' ')
        with self.assertRaisesRegex(ValueError, 'stored authorization SHA256'):
            self.read()
        retained.write_bytes(original)
        retained.chmod(0o644)
        with self.assertRaisesRegex(ValueError, '0600'):
            self.read()

    def test_substituted_both_assertions_cannot_relocate_original(self):
        self.job()
        alternate = self.base / 'alternate.json'
        alternate.write_bytes(self.raw)
        auth = json.loads(self.authfile.read_bytes())
        auth['original_plan_path'] = str(alternate)
        raw = e._json_bytes(auth)
        self.authfile.write_bytes(raw)
        (self.jobpath / 'authorization.json').write_bytes(raw)
        with self.assertRaisesRegex(ValueError, 'stored authorization SHA256'):
            self.read()

    def test_private_assertion_is_not_external_authority(self):
        self.job()
        with self.assertRaisesRegex(ValueError, 'external assertion'):
            self.read(authorization_file=self.jobpath / 'authorization.json')

    def test_progressed_private_envelope_still_refuses(self):
        self.job()
        for field, value in [('phase', 'applying'), ('sequence', 1)]:
            job = copy.deepcopy(self.prepared['job'])
            job[field] = value
            (self.jobpath / 'job.json').write_bytes(e._json_bytes(job))
            with self.assertRaisesRegex(ValueError, 'progressed C1'):
                self.read()
        (self.jobpath / 'job.json').write_bytes(e._json_bytes(self.prepared['job']))
        (self.jobpath / 'unexpected').write_bytes(b'not permitted')
        with self.assertRaisesRegex(ValueError, 'private layout'):
            self.read()

    def test_stale_or_constructed_observations_do_not_bypass_fresh_guards(self):
        self.job()
        self.commit_first()
        stale = self.read()
        self.prepare()
        # This API accepts locators, not an authority/transition capability.
        with self.assertRaises(TypeError):
            self.prepare(authority_inputs=stale)
        with self.assertRaisesRegex(ValueError, 'transition'):
            self.prepare(transition=m._ValidatedTransition(self.raw, self.sha,
                ('user', 'project'), ('user',)))
        for path in [next(self.sources.rglob('*.json')), self.project / 'CLAUDE.md']:
            before = path.read_bytes() if path.exists() else None
            path.write_bytes((before or b'') + b' ')
            with self.subTest(path=path), self.assertRaises(ValueError):
                self.prepare()
            if before is None: path.unlink()
            else: path.write_bytes(before)
        invalid = copy.deepcopy(self.transition)
        invalid['baselines']['project']['context'] = []
        with self.assertRaisesRegex(ValueError, 'baseline context'):
            self.prepare(transition=invalid)
        bad = self.project / '.session-learning/config.json'
        bad.parent.mkdir()
        bad.write_bytes(e._json_bytes(dict(schema_version=e.CONFIG_SCHEMA_VERSION)))
        with self.assertRaisesRegex(ValueError, 'destination revision'):
            self.prepare()

    def test_each_call_uses_fresh_c2_not_public_original_world_validation(self):
        self.job()
        self.commit_first()
        with (mock.patch.object(m, 'validate_plan', side_effect=AssertionError('original world')),
              mock.patch.object(m, '_validate_transition', wraps=m._validate_transition) as validate):
            self.prepare()
            self.prepare()
        self.assertEqual(2, validate.call_count)

    def test_hardlinked_source_canonical_context_and_authority_refuse(self):
        self.job()
        self.commit_first()
        for path in [next(self.sources.rglob('*.json')), next(self.store.rglob('*.json')),
                     self.authfile]:
            alias = self.base / 'hardlink'
            os.link(path, alias)
            with self.subTest(path=path), self.assertRaisesRegex(ValueError, 'aliased'):
                self.prepare()
            alias.unlink()

    def test_pinned_context_hardlink_refuses_without_hash_drift(self):
        context = self.project / 'CLAUDE.md'
        context.write_bytes(b'Pinned instructions')
        self.job()
        os.link(context, self.base / 'context-link')
        with self.assertRaisesRegex(ValueError, 'aliased'):
            self.prepare('user')

    def test_existing_root_replacement_is_not_content_identity(self):
        self.job()
        self.commit_first()
        original = self.project.with_name('moved-project')
        self.project.rename(original)
        self.project.mkdir()
        # Empty project and absent context/store have identical logical bytes.
        with self.assertRaisesRegex(ValueError, 'directory identity changed'):
            self.prepare()

    def test_symlink_components_refuse_without_writes(self):
        self.job()
        self.commit_first()
        original = self.project.with_name('moved-project')
        self.project.rename(original)
        self.project.symlink_to(original, target_is_directory=True)
        with self.assertRaisesRegex(ValueError, 'symlink'):
            self.prepare()

    def test_completed_created_root_is_observed_not_owned(self):
        self.job()
        self.commit_first()
        physical = json.loads(self.prepare().physical_expectations_raw)
        self.assertIn(str(self.store), physical['observed_prefix_directories_not_owned'])
        self.assertFalse(physical['locked_fd_proof'])
        self.assertFalse(physical['scaffold_ownership_proof'])

    def test_existing_completed_root_pin_is_never_waived(self):
        self.store.mkdir(parents=True)
        self.job()
        self.commit_first()
        moved = self.store.with_name('moved-user')
        self.store.rename(moved)
        self.store.mkdir()
        for path in moved.iterdir():
            path.rename(self.store / path.name)
        moved.rmdir()
        with self.assertRaisesRegex(ValueError, 'directory identity changed'):
            self.prepare()

    def test_journal_never_gets_owned_transaction_waiver(self):
        self.job()
        self.commit_first()
        journal = self.store / '.transactions/foreign/journal.json'
        journal.parent.mkdir(parents=True)
        journal.write_bytes(b'{}')
        with mock.patch.object(b, '_source_guards', side_effect=AssertionError('aggregate blocker subtraction')):
            with self.assertRaises(ValueError):
                self.prepare()

    def test_authority_input_observation_is_not_source_world_validation(self):
        self.job()
        path = next(self.sources.rglob('*.json'))
        path.write_bytes(path.read_bytes() + b' ')
        self.assertEqual(self.raw, self.read().original_raw)
        with self.assertRaisesRegex(ValueError, 'source record or graph changed'):
            self.prepare('user')

    def test_raw_equal_semantics_cannot_replace_retained_bytes(self):
        self.job()
        different = json.dumps(self.original, indent=3).encode()
        self.assertEqual(json.loads(self.raw), json.loads(different))
        (self.jobpath / 'approved-plan.json').write_bytes(different)
        with self.assertRaisesRegex(ValueError, 'SHA256 mismatch'):
            self.read()

    def test_full_zero_prefix_has_no_next_domain(self):
        self.job(empty=True)
        self.transition['completed'] = ['user', 'project']
        with self.assertRaisesRegex(ValueError, 'next domain'):
            self.prepare('project')

    def test_physical_alias_is_rechecked_not_inferred_from_lexical_roles(self):
        self.job()
        identity = c._identity
        home_id = identity(self.home)
        def aliased(path):
            return home_id if path == self.project else identity(path)
        with mock.patch.object(c, '_identity', side_effect=aliased):
            with self.assertRaisesRegex(ValueError, 'physical directory alias'):
                self.prepare('user')

    def test_nested_and_private_overlap_use_same_c1_foundation(self):
        plan = self.job(empty=True)
        for root, message in [(self.store, 'nested or aliased canonical'),
            (self.project / 'nested', 'overlaps another publication'),
            (c._base(self.home) / 'checkout', 'private operational')]:
            bad = copy.deepcopy(plan)
            bad['project_roots']['second'] = str(root)
            bad['destinations']['second'] = copy.deepcopy(plan['destinations']['project'])
            bad['destinations']['second'].update(root=str(root), store=str(root / '.session-learning'))
            # These guards are intentionally independent of content/review pins.
            with self.subTest(root=root), self.assertRaisesRegex(ValueError, message):
                self.readonly(lambda: c._locations(bad, self.home, m._hash(bad)))

    def test_derived_target_cannot_escape_project_confinement(self):
        self.job()
        self.commit_first()
        original = b._prepare_domain
        def escaping(*args, **kwargs):
            prepared = original(*args, **kwargs)
            if args[2] == 'project':
                prepared['changes'][self.base / 'escape'] = b'not approved'
            return prepared
        with mock.patch.object(b, '_prepare_domain', side_effect=escaping):
            with self.assertRaisesRegex(ValueError, 'unconfined preparation target'):
                self.prepare()

    def test_physical_context_cannot_overlap_private_operational_state(self):
        plan = self.job(empty=True)
        bad = copy.deepcopy(plan)
        name = '.agents/session-learning/migrations-v1/jobs/' + self.job_id + '/job.json'
        raw = (self.jobpath / 'job.json').read_bytes()
        bad['destinations']['user']['context_surfaces'].append([name, hashlib.sha256(raw).hexdigest()])
        # Targeted topology input: semantically pinned exact bytes avoid a hash
        # mismatch masking the missing context/private-overlap physical guard.
        with self.assertRaisesRegex(ValueError, 'context.*protected'):
            self.readonly(lambda: b._physical_transition_inputs(bad, self.sha, self.transition))

    def test_fresh_protocol_snapshot_cannot_be_mutated_after_c2(self):
        self.job()
        self.commit_first()
        validator = m._validate_transition
        def mutate(*args, **kwargs):
            result = validator(*args, **kwargs)
            self.transition['baselines'].clear()
            self.transition['completed'].clear()
            return result
        with mock.patch.object(m, '_validate_transition', side_effect=mutate):
            result = self.prepare()
        self.assertEqual('prepared-readonly', result.status)
        self.assertTrue(result.changes)

    def test_both_standard_pointer_names_are_derived_when_originally_absent(self):
        self.seed()
        self.seed('b' * 16)
        plan = self.reviewed()
        for row in plan['records']:
            for target in row['review']['targets']:
                if target['destination'] == 'project' and target['payload']['record_type'] == 'lesson':
                    target['payload']['delivery']['instruction_path'] = 'CLAUDE.md'
        self.save(plan)
        self.raw = self.planfile.read_bytes()
        self.original = plan
        auth = self.authorization()
        prepared = c.prepare_job(plan_file=self.planfile, approved_plan_file_sha256=self.sha,
            authorization_file=self.authfile, home_dir=self.home)
        self.job_id = auth['job_id']
        self.jobpath = Path(prepared['job_file']).parent
        self.commit_first()
        result = self.prepare()
        self.assertIn(self.project / 'CLAUDE.md', dict(result.changes))
        self.assertIsNone(dict(result.preimages)[self.project / 'CLAUDE.md'])
        self.assertNotIn(self.project / 'AGENTS.md', dict(result.changes))

    def test_observations_have_canonical_immutable_json_bytes(self):
        self.job()
        result = self.prepare('user')
        for raw in (result.before_inventory_raw, result.after_inventory_raw,
                    result.before_context_raw, result.after_context_raw,
                    result.physical_expectations_raw):
            parsed = json.loads(raw)
            canonical = json.dumps(parsed, sort_keys=True, separators=(',', ':'),
                                   ensure_ascii=True, allow_nan=False).encode('utf-8')
            self.assertEqual(canonical, raw)
            if isinstance(parsed, dict): parsed.clear()
            elif isinstance(parsed, list): parsed.clear()
            self.assertNotEqual(parsed, json.loads(raw))

    def test_actual_existing_target_preimages_and_prospective_parent_expectations(self):
        self.inactive_project_lesson('candidate.other')
        agents = self.project / 'AGENTS.md'
        agents.write_bytes(b'Original instructions\n')
        self.job()
        self.commit_first()
        result = self.prepare()
        before = dict(result.preimages)
        self.assertEqual(b'Original instructions\n', before[agents])
        index = self.project / '.session-learning/index.md'
        self.assertEqual(index.read_bytes(), before[index])
        physical = json.loads(result.physical_expectations_raw)
        self.assertIn('prospective_target_parents', physical)
        parents = physical['prospective_target_parents']
        completion = self.project / '.session-learning/.import-completions'
        binding = parents[str(completion)]
        self.assertEqual(str(completion.parent), binding['parent_path'])
        self.assertEqual([str(completion)], binding['scaffolding'])
        self.assertFalse(completion.exists())

    def test_rollback_consent_is_not_forward_preparation_consent(self):
        self.reviewed()
        auth = self.authorization(actions=['apply', 'resume', 'rollback'])
        prepared = c.prepare_job(plan_file=self.planfile, approved_plan_file_sha256=self.sha,
            authorization_file=self.authfile, home_dir=self.home)
        self.job_id = auth['job_id']
        self.jobpath = Path(prepared['job_file']).parent
        self.assertEqual('rollback', self.read(action='rollback').action)
        with self.assertRaisesRegex(ValueError, 'forward preparation action'):
            self.prepare('user', action='rollback')

    history_fixture = transitions.TransitionHistoryTests.fixture

    def test_current_canonical_source_equal_destination_additions_keep_physical_guards(self):
        direct = b.import_domain
        seen = []
        def preflight_then_direct(**kwargs):
            home = Path(kwargs['home_dir'])
            raw = Path(kwargs['plan_file']).read_bytes()
            sha = kwargs['approved_plan_file_sha256']
            job_id = c._job_id(sha, home)
            authfile = home.parent / 'c3b-external.json'
            auth = dict(schema_version=2, kind='reviewed-multidomain-migration-v2',
                original_plan_path=str(kwargs['plan_file']), approved_plan_file_sha256=sha,
                job_id=job_id, home=str(home), actions=['apply', 'resume'],
                review_reference='Synthetic source=canonical=destination additions',
                quiescence_acknowledged=True, retain_exact_copy_for_resume=True)
            authfile.write_bytes(e._json_bytes(auth))
            c.prepare_job(plan_file=kwargs['plan_file'], approved_plan_file_sha256=sha,
                authorization_file=authfile, home_dir=home)
            plan = json.loads(raw)
            transition = dict(schema_version=1, kind='committed-prefix-v1',
                completed=['user'] if kwargs['destination'] == 'project' else [],
                baselines={name: b._capture_baseline(plan, name) for name in plan['destinations']})
            self.base, self.home = home.parent, home
            result = self.readonly(lambda: b._prepare_transition_domain(original_raw=raw,
                approved_plan_file_sha256=sha, transition=transition, home_dir=home,
                destination=kwargs['destination'], job_id=job_id,
                authorization_file=authfile, action='apply'))
            self.assertEqual('prepared-readonly', result.status)
            self.assertTrue(result.changes)
            seen.append(kwargs['destination'])
            return direct(**kwargs)
        for domain in ('local', 'project'):
            with self.subTest(domain=domain), mock.patch.object(b, 'import_domain', side_effect=preflight_then_direct):
                self.history_fixture(domain, pending=False)
        self.assertEqual(['user', 'project'], seen)


if __name__ == '__main__':
    unittest.main()
