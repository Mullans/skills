"""C2 committed prefixes: exact raw plans, original views, real transactions."""
import copy
import hashlib
import json
from pathlib import Path
from typing import Any
import unittest
from unittest import mock

import test_user_store_import as fixtures
import test_user_store_current_links as current_fixtures
import test_user_store_unfinalized_links as pending_fixtures
import session_learning_user_store_coordinator as coordinator
import session_learning_user_store_import as backend

m, e = fixtures.m, fixtures.e
_VIEW_OMITTED = object()


class TransitionViewTests(unittest.TestCase):
    base: Path
    home: Path
    project: Path
    sources: Path
    store: Path
    planfile: Path
    sha: str
    transition: dict[str, Any]
    inactive_project_lesson = fixtures.DomainImportTests.inactive_project_lesson
    initial_plan = fixtures.DomainImportTests.plan
    setUp = fixtures.DomainImportTests.setUp
    seed = fixtures.DomainImportTests.seed
    save = fixtures.DomainImportTests.save
    snapshot = fixtures.DomainImportTests.snapshot
    apply = fixtures.DomainImportTests.apply

    def reviewed(self, duplicates=False):
        self.seed()
        self.seed('b' * 16)
        plan = m.build_plan(home_dir=self.home, project_roots={'project': self.project})
        for row in plan['records']:
            destination = 'user' if row['source']['partition'] == 'a' * 16 else 'project'
            payload = copy.deepcopy(row['record'])
            if destination == 'project':
                if 'authority' in payload:
                    payload['authority'] = 'project'
                if payload['record_type'] == 'lesson':
                    payload['delivery']['instruction_path'] = 'AGENTS.md'
            row['review'] = dict(disposition='duplicate' if duplicates and destination == 'user' else 'general' if destination == 'user' else 'project',
                reason='Explicit synthetic review', targets=[dict(destination=destination,
                    id=payload['id'], payload=payload, publish_approved=destination != 'user')])
        self.assertTrue(m.validate_plan(plan, home_dir=self.home)['complete'])
        self.save(plan)
        self.raw = self.planfile.read_bytes()
        self.original = copy.deepcopy(plan)
        self.transition = dict(schema_version=1, kind='committed-prefix-v1', completed=[],
            baselines={name: backend._capture_baseline(plan, name) for name in plan['destinations']})
        return plan

    def validate(self, raw=None, sha=None, transition=_VIEW_OMITTED):
        self.assertTrue(callable(getattr(m, '_validate_transition', None)),
                        'C2 original-raw-bound transition validator missing')
        before = self.snapshot()
        try:
            return m._validate_transition(self.raw if raw is None else raw,
                self.sha if sha is None else sha,
                self.transition if transition is _VIEW_OMITTED else transition, home_dir=self.home)
        finally:
            self.assertEqual(before, self.snapshot(), 'transition validation wrote filesystem')

    def commit_first(self):
        result = self.apply('user')
        self.assertEqual('committed', result['status'])
        self.transition['completed'] = ['user']

    def test_prefix_view_retains_original_review_and_all_guards(self):
        plan = self.reviewed()
        auth = dict(schema_version=2, kind='reviewed-multidomain-migration-v2',
            original_plan_path=str(self.planfile), approved_plan_file_sha256=self.sha,
            job_id=m._hash(['session-learning-coordinator-v1', self.sha, str(self.home)]),
            home=str(self.home), actions=['apply', 'resume'], review_reference='Synthetic external C2 review',
            quiescence_acknowledged=True, retain_exact_copy_for_resume=True)
        authfile = self.base / 'external-authorization.json'
        authfile.write_text(json.dumps(auth))
        job = coordinator.prepare_job(plan_file=self.planfile, approved_plan_file_sha256=self.sha,
            authorization_file=authfile, home_dir=self.home)
        self.assertNotIn(str(self.sources), job['job_file'])
        self.validate()
        sources = m._tree(self.sources)[0]
        self.commit_first()
        with self.assertRaisesRegex(ValueError, 'destination revision'):
            m.validate_plan(plan, home_dir=self.home)
        result = self.validate()
        self.assertEqual(('user',), result.completed)
        self.assertEqual(('user', 'project'), result.domain_order)
        self.assertEqual(self.raw, result.original_raw)
        self.assertEqual('not-granted', result.authorization)
        with self.assertRaises(AttributeError):
            result.completed = ('user', 'project')
        acquire = m._fresh_plan
        def mutate_caller_maps(*args):
            self.transition['completed'].clear()
            self.transition['baselines'].clear()
            return acquire(*args)
        with mock.patch.object(m, '_fresh_plan', side_effect=mutate_caller_maps):
            self.assertEqual(result, self.validate())
        self.assertEqual(plan, self.original)
        self.assertEqual(self.raw, self.planfile.read_bytes())
        self.assertEqual(sources, m._tree(self.sources)[0])
        self.assertFalse((self.project / '.session-learning').exists())

    def test_c1_authorized_large_exact_raw_plan_accepts_empty_prefix(self):
        plan = self.reviewed()
        # A real valid original above C2's former 16 MiB bound, not a mocked
        # size check or a different serialization of the approved dictionary.
        self.raw += b' ' * (17 * 1024 * 1024 - len(self.raw))
        self.assertGreater(len(self.raw), 16 * 1024 * 1024)
        self.assertLessEqual(len(self.raw), coordinator.PLAN_BYTES)
        self.assertEqual(plan, json.loads(self.raw))
        self.planfile.write_bytes(self.raw)
        self.sha = hashlib.sha256(self.raw).hexdigest()
        auth = dict(schema_version=2, kind='reviewed-multidomain-migration-v2',
            original_plan_path=str(self.planfile), approved_plan_file_sha256=self.sha,
            job_id=m._hash(['session-learning-coordinator-v1', self.sha, str(self.home)]),
            home=str(self.home), actions=['apply', 'resume'],
            review_reference='Explicit synthetic large-original review',
            quiescence_acknowledged=True, retain_exact_copy_for_resume=True)
        authfile = self.base / 'external-authorization.json'
        authraw = json.dumps(auth).encode()
        authfile.write_bytes(authraw)
        before = self.snapshot()
        prepared = coordinator.prepare_job(plan_file=self.planfile,
            approved_plan_file_sha256=self.sha, authorization_file=authfile, home_dir=self.home)
        private_parent = 'home/.agents/session-learning'
        self.assertEqual(before, {path: raw for path, raw in self.snapshot().items()
            if path != private_parent and not path.startswith(private_parent + '/')})
        jobpath = Path(prepared['job_file']).parent
        retained = jobpath / 'approved-plan.json'
        self.assertEqual(self.raw, retained.read_bytes())
        self.assertEqual(authraw, (jobpath / 'authorization.json').read_bytes())
        self.assertEqual(str(self.planfile), prepared['job']['original_plan_path'])
        for action in ('apply', 'resume'):
            observed = coordinator.revalidate_authority(home_dir=self.home,
                job_id=prepared['job']['job_id'], approved_plan_file_sha256=self.sha,
                authorization_file=authfile, action=action)
            self.assertEqual('exact', observed['original_plan_status'])
        result = self.validate()
        self.assertIs(self.raw, result.original_raw)
        self.assertEqual(self.sha, result.approved_plan_file_sha256)
        self.assertEqual((), result.completed)
        self.assertEqual(('user', 'project'), result.domain_order)
        self.assertEqual('not-granted', result.authorization)
        self.assertEqual(plan, self.original)
        self.assertEqual(self.raw, self.planfile.read_bytes())
        self.assertEqual(self.raw, retained.read_bytes())
        self.assertFalse(self.store.exists())
        self.assertFalse((self.project / '.session-learning').exists())

    def test_coordinator_limits_share_accepted_defaults(self):
        self.assertEqual(64 * 1024 * 1024, m.COORDINATOR_PLAN_MAX_BYTES)
        self.assertEqual(256, m.COORDINATOR_MAX_DOMAINS)
        self.assertEqual(m.COORDINATOR_PLAN_MAX_BYTES, coordinator.PLAN_BYTES)
        self.assertEqual(m.COORDINATOR_MAX_DOMAINS, coordinator.MAX_DOMAINS)
        self.assertEqual(m.COORDINATOR_PLAN_MAX_BYTES, m._TRANSITION_MAX_PLAN_BYTES)
        self.assertEqual(m.COORDINATOR_MAX_DOMAINS, m._TRANSITION_MAX_DOMAINS)

    def test_completed_domain_cannot_waive_source_or_other_domain_drift(self):
        self.reviewed()
        self.commit_first()
        paths = [self.sources / ('a' * 16) / 'staging/activity/new.json',
                 self.store / 'unapproved.txt', self.project / 'CLAUDE.md',
                 self.project / '.session-learning/.transactions/foreign/journal.json']
        for path in paths:
            with self.subTest(path=path):
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(b'Unapproved drift')
                with self.assertRaises(ValueError):
                    self.validate()
                path.unlink()
                # Fixture-only restore of directories created by this mutation.
                while path.parent != self.base and path.parent.is_dir() and not any(path.parent.iterdir()):
                    parent = path.parent
                    parent.rmdir()
                    path = parent

    def test_raw_approval_cannot_be_replaced_by_equal_parsed_json(self):
        self.reviewed()
        changed = json.dumps(self.original, sort_keys=True, indent=2).encode()
        self.assertEqual(json.loads(self.raw), json.loads(changed))
        with self.assertRaisesRegex(ValueError, 'SHA256 mismatch'):
            self.validate(raw=changed)
        duplicate = self.raw.replace(b'"plan_schema_version": 6',
                                     b'"plan_schema_version": 6, "plan_schema_version": 6', 1)
        with self.assertRaisesRegex(ValueError, 'duplicate JSON key'):
            self.validate(raw=duplicate, sha=hashlib.sha256(duplicate).hexdigest())

    def test_empty_partial_or_nonprefix_views_refuse(self):
        self.reviewed()
        for bad in (None, {}, [], True):
            with self.subTest(bad=bad), self.assertRaisesRegex(ValueError, 'transition'):
                self.validate(transition=bad)
        for field, value in [('schema_version', True), ('kind', 'inverse-prefix-v1'),
                             ('completed', ['project']), ('completed', ['user', 'user']),
                             ('completed', {}), ('baselines', {}), ('baselines', None)]:
            bad = copy.deepcopy(self.transition)
            bad[field] = value
            with self.subTest(field=field, value=value), self.assertRaises(ValueError):
                self.validate(transition=bad)
        for name in self.transition['baselines']:
            for badview in ({}, None, {'files': []}):
                bad = copy.deepcopy(self.transition)
                bad['baselines'][name] = badview
                with self.assertRaises(ValueError):
                    self.validate(transition=bad)

    def repinned_validation(self, plan, transition=_VIEW_OMITTED):
        raw = json.dumps(plan, allow_nan=False).encode()
        return self.validate(raw=raw, sha=hashlib.sha256(raw).hexdigest(), transition=transition)

    def test_zero_target_prefix_is_verified_no_write_not_a_false_marker(self):
        plan = m.build_plan(home_dir=self.home, project_roots={'project': self.project})
        self.save(plan)
        self.raw = self.planfile.read_bytes()
        self.transition = dict(schema_version=1, kind='committed-prefix-v1', completed=['user', 'project'],
            baselines={name: backend._capture_baseline(plan, name) for name in plan['destinations']})
        with mock.patch.object(backend, '_prepare_domain', side_effect=AssertionError('zero-target derivation')):
            self.validate()
        self.assertFalse(self.store.exists())
        self.assertFalse((self.project / '.session-learning').exists())
        # A caller cannot turn a pure zero-target preparer's marker into authority.
        prepared = backend._prepare_domain(plan, self.sha, 'user', baseline=self.transition['baselines']['user'])
        marker = next(path for path in prepared['changes'] if path.parent.name == '.import-completions')
        marker.parent.mkdir(parents=True)
        marker.write_bytes(prepared['changes'][marker])
        with self.assertRaisesRegex(ValueError, 'destination revision'):
            self.validate()

    def test_zero_target_original_graph_must_not_be_silently_repaired(self):
        self.store.mkdir(parents=True)
        (self.store / 'index.md').write_bytes(b'Orphan index is not a valid empty graph')
        plan = m.build_plan(home_dir=self.home)
        self.save(plan)
        self.raw = self.planfile.read_bytes()
        self.transition = dict(schema_version=1, kind='committed-prefix-v1', completed=['user'],
            baselines={'user': backend._capture_baseline(plan, 'user')})
        with self.assertRaisesRegex(ValueError, 'zero-target'):
            self.validate()

    def test_original_duplicate_decision_survives_first_commit(self):
        self.seed()
        self.initial_plan()
        self.apply('user')
        plan = self.reviewed(duplicates=True)
        self.assertTrue(m.validate_plan(plan, home_dir=self.home)['complete'])
        self.validate()
        self.commit_first()
        self.validate()
        # A different original source cannot be disguised as a duplicate by
        # substituting an exact retained payload. Rebuild source pins and bind
        # new synthetic raw bytes so earlier inventory/digest guards do not mask
        # the original-source-versus-retained-content decision.
        source_path = next((self.sources / ('b' * 16) / 'lessons').glob('*.json'))
        source = json.loads(source_path.read_bytes())
        source['statement'] += ' Different original content.'
        source_path.write_bytes(e._json_bytes(source))
        bad = m.build_plan(home_dir=self.home, project_roots={'project': self.project})
        for row in bad['records']:
            retained = next(original for original in plan['records']
                            if original['source']['type'] == row['source']['type']
                            and original['source']['partition'] == 'a' * 16)
            row['review'] = copy.deepcopy(retained['review'])
        # Destination baseline remains the original pinned view, not this
        # post-import sampling. This synthetic candidate is not human consent.
        bad['destinations'] = copy.deepcopy(plan['destinations'])
        with self.assertRaisesRegex(ValueError, 'duplicate has differing normalized content'):
            self.repinned_validation(bad)

    def test_complete_marker_does_not_waive_target_or_retained_output_bytes(self):
        self.reviewed()
        self.commit_first()
        for path in [next((self.store / 'lessons').glob('*.json')),
                     self.store / 'index.md', self.store / 'retrieval.json',
                     next((self.store / '.import-completions').glob('*.json'))]:
            raw = path.read_bytes()
            with self.subTest(path=path):
                path.write_bytes(raw + b' ')
                with self.assertRaises(ValueError):
                    self.validate()
                path.unlink()
                with self.assertRaises(ValueError):
                    self.validate()
                path.write_bytes(raw)
        self.validate()
        # Capturing today's complete poststate is not an original baseline.
        bad = copy.deepcopy(self.transition)
        bad['baselines']['user'] = dict(schema_version=1, destination='user', store=str(self.store),
            files=[dict(path=path, raw=raw) for path, raw in m._tree(self.store)[1].items()],
            context=bad['baselines']['user']['context'])
        with self.assertRaisesRegex(ValueError, 'baseline files'):
            self.validate(transition=bad)

    def test_original_review_graph_types_compatibility_and_approval_stay_binding(self):
        plan = self.reviewed()
        self.commit_first()
        lesson_index = next(i for i, row in enumerate(plan['records'])
                            if row['source']['type'] == 'lesson' and row['source']['partition'] == 'b' * 16)
        case_index = next(i for i, row in enumerate(plan['records'])
                          if row['source']['type'] == 'case' and row['source']['partition'] == 'b' * 16)
        evidence_index = next(i for i, row in enumerate(plan['records'])
                              if row['source']['type'] == 'evidence' and row['source']['partition'] == 'b' * 16)
        mutations = [
            lambda p: p['records'][case_index]['review']['targets'][0]['payload'].update(lesson_ids=['evidence.missing']),
            lambda p: p['records'][evidence_index]['review']['targets'][0]['payload'].update(signal='recovery_pair'),
            lambda p: p['records'][lesson_index]['review']['targets'][0]['payload'].update(id='lesson.wrong'),
            lambda p: p['records'][lesson_index]['review']['targets'][0]['payload'].update(record_type='case'),
            lambda p: p['records'][lesson_index]['review']['targets'][0]['payload']['relationships']['supersedes'].append('lesson.missing'),
            lambda p: p['records'][lesson_index]['review']['targets'][0]['payload']['conflict_targets'].append('lesson.missing'),
            lambda p: p['records'][lesson_index]['review'].update(reason=''),
            lambda p: p['records'][lesson_index]['review'].update(disposition='UNREVIEWED', targets=[]),
            lambda p: p['records'][lesson_index]['review']['targets'][0].pop('publish_approved'),
            lambda p: p['records'][lesson_index]['review']['targets'][0].update(publish_approved=1),
            lambda p: p['records'][lesson_index]['review']['targets'][0].update(publish_approved=False),
            lambda p: p['records'][lesson_index]['review']['targets'][0]['payload'].update(version='99.0.0'),
            lambda p: p['records'][lesson_index]['review']['targets'][0]['payload'].update(schema_version=True),
            lambda p: p['records'][lesson_index]['review']['targets'][0]['payload']['provenance'][0].update(evidence_id='evidence.missing'),
            lambda p: p['records'][lesson_index]['review']['targets'][0]['payload']['relationships']['related'].append('lesson.missing'),
            lambda p: p['records'][lesson_index]['review']['targets'][0]['payload']['usage'].update(confirmations=999),
        ]
        for index, mutate in enumerate(mutations):
            bad = copy.deepcopy(plan)
            mutate(bad)
            with self.subTest(index=index), self.assertRaises(ValueError):
                self.repinned_validation(bad)
        with self.assertRaisesRegex(ValueError, 'nonfinite'):
            self.validate(raw=self.raw.replace(b'"plan_schema_version": 6', b'"plan_schema_version": NaN'),
                sha=hashlib.sha256(self.raw.replace(b'"plan_schema_version": 6', b'"plan_schema_version": NaN')).hexdigest())
        bad = copy.deepcopy(self.transition)
        bad['postinventory'] = {}
        with self.assertRaisesRegex(ValueError, 'transition fields'):
            self.validate(transition=bad)
        for field, value, message in [('plan_schema_version', True, 'plan version'),
                                      ('plan_schema_version', 7, 'plan version'), ('unknown', 1, 'plan fields')]:
            bad = copy.deepcopy(plan)
            bad[field] = value
            with self.assertRaisesRegex(ValueError, message):
                self.repinned_validation(bad)

    def test_inactive_original_projection_and_missing_preimages_never_sample_live(self):
        self.inactive_project_lesson('index')
        self.reviewed()
        self.commit_first()
        path = self.project / '.session-learning/lessons/index.json'
        path.unlink()  # Cannot waive the original inactive projection collision.
        with self.assertRaisesRegex(ValueError, 'inactive lesson remains projected'):
            self.validate()
        bad = copy.deepcopy(self.transition)
        bad['baselines']['project']['files'] = []
        with self.assertRaisesRegex(ValueError, 'incomplete baseline files'):
            self.validate(transition=bad)
        bad = copy.deepcopy(self.transition)
        bad['baselines']['project']['context'] = []
        with self.assertRaisesRegex(ValueError, 'incomplete baseline context'):
            self.validate(transition=bad)

    def test_caps_types_and_original_preimage_mismatch_refuse(self):
        self.reviewed()
        for raw in (None, {}, bytearray(self.raw), self.raw + b' ' * m._TRANSITION_MAX_PLAN_BYTES):
            with self.assertRaisesRegex(ValueError, 'original raw bytes or cap'):
                m._validate_transition(raw, self.sha, self.transition, home_dir=self.home)
        bad = copy.deepcopy(self.transition)
        bad['baselines']['project']['context'][0]['raw'] = b'Not originally present'
        with self.assertRaisesRegex(ValueError, 'hash or absence mismatch'):
            self.validate(transition=bad)
        badplan = copy.deepcopy(self.original)
        badplan['destinations'].update({f'extra{i}': badplan['destinations']['project']
                                       for i in range(m._TRANSITION_MAX_DOMAINS)})
        with self.assertRaisesRegex(ValueError, 'domains or cap'):
            self.repinned_validation(badplan)
        bad = copy.deepcopy(self.transition)
        bad['completed'] = ['user', 'project', 'extra']
        with self.assertRaisesRegex(ValueError, 'fixed domain prefix'):
            self.validate(transition=bad)
        for sha in (None, True, '', 'A' * 64, '0' * 63):
            with self.assertRaisesRegex(ValueError, 'SHA256 required'):
                m._validate_transition(self.raw, sha, self.transition, home_dir=self.home)

    def test_ascii_order_includes_all_zero_target_domains(self):
        projects = {'z-last': self.project, 'a-first': self.base / 'second-project'}
        plan = m.build_plan(home_dir=self.home, project_roots=projects)
        self.save(plan)
        self.raw = self.planfile.read_bytes()
        self.transition = dict(schema_version=1, kind='committed-prefix-v1', completed=['user', 'a-first'],
            baselines={name: backend._capture_baseline(plan, name) for name in plan['destinations']})
        self.assertEqual(('user', 'a-first', 'z-last'), self.validate().domain_order)
        self.transition['completed'] = ['user', 'z-last']
        with self.assertRaisesRegex(ValueError, 'fixed domain prefix'):
            self.validate()


class TransitionHistoryTests(unittest.TestCase):
    """Real normal producers, including committed-before-bookkeeping input."""

    def fixture(self, authority='local', pending=True, destination=True):
        f: Any = (pending_fixtures.UnfinalizedLinkTests() if pending
                  else current_fixtures.CurrentLinkTests())
        f.setUp()
        self.addCleanup(f.doCleanups)
        f.fixture(authority, confirmation=True)
        # A currently surviving lesson need not retain the historical reference.
        lesson_path = next((f.store / 'lessons').glob('*.json'))
        lesson = json.loads(lesson_path.read_bytes())
        lesson['provenance'] = lesson['provenance'][:1]
        lesson_path.write_bytes(e._json_bytes(lesson))
        incoming_lesson, incoming_evidence = f.seed()
        for folder, value in [('lessons', incoming_lesson), ('evidence', incoming_evidence)]:
            old_path = f.sources / ('a' * 16) / folder / (value['id'] + '.json')
            old_path.unlink()
            value['id'] += '.incoming'
            if folder == 'lessons':
                value['provenance'][0]['evidence_id'] += '.incoming'
            f.write('a' * 16, folder, value)
        roots = {'project': f.root} if destination or authority == 'local' else {}
        plan = f.approve(f.build(project_roots=roots))
        target_name = 'user' if authority == 'local' or not destination else 'project'
        for row in plan['records']:
            payload = copy.deepcopy(row['record'])
            if target_name == 'project':
                if 'authority' in payload:
                    payload['authority'] = 'project'
                if payload['record_type'] == 'lesson':
                    payload['delivery']['instruction_path'] = 'AGENTS.md'
            row['review'] = dict(disposition='general' if target_name == 'user' else 'project',
                reason='Explicit different-ID additions; retain historical sources',
                targets=[dict(destination=target_name, id=payload['id'], payload=payload,
                              publish_approved=target_name == 'project')])
        self.assertTrue(m.validate_plan(plan, home_dir=f.home)['complete'])
        raw = json.dumps(plan, indent=3).encode() + b'\n\n'
        path = f.base / 'approved-original.json'
        path.write_bytes(raw)
        sha = hashlib.sha256(raw).hexdigest()
        transition = dict(schema_version=1, kind='committed-prefix-v1', completed=[],
            baselines={name: backend._capture_baseline(plan, name) for name in plan['destinations']})
        result = backend.import_domain(plan_file=path, approved_plan_file_sha256=sha,
            home_dir=f.home, destination=target_name)
        self.assertEqual('committed', result['status'])
        transition['completed'] = ['user', 'project'] if target_name == 'project' else ['user']
        return f, plan, raw, sha, transition

    def validate(self, f, raw, sha, transition):
        before = f.snapshot()
        try:
            return m._validate_transition(raw, sha, transition, home_dir=f.home)
        finally:
            self.assertEqual(before, f.snapshot())

    def test_current_source_destination_different_ids_keep_every_pin(self):
        for authority in ('local', 'project'):
            with self.subTest(authority=authority):
                f, plan, raw, sha, transition = self.fixture(authority)
                self.validate(f, raw, sha, transition)
                with self.assertRaisesRegex(ValueError, 'destination revision'):
                    m.validate_plan(plan, home_dir=f.home)
                links = plan['historical_links']
                self.assertTrue(any(link['link_schema_version'] == 5 for link in links))
                pending = next(link for link in links if link['link_schema_version'] == 5)
                self.assertEqual(e.canonical_record_sha256(json.loads(f.pending.read_bytes())),
                                 pending['input_revision']['sha256'])
                self.assertNotEqual(m._hash(json.loads(f.pending.read_bytes())), pending['input_revision']['sha256'])
                # Every original raw endpoint, including historical reference-only
                # evidence no longer mentioned by the current lesson, stays pinned.
                reference = next(link['reference_sources'][0] for link in links if link['reference_sources'])
                paths = [f.store / reference['path'], f.store / 'receipts' / f.handoff.name,
                         f.handoff, f.pending, f.root / '.session-learning/config.local.json',
                         f.sources / f.partition / 'staging/configuration-owner.json']
                for path in paths:
                    self.assertTrue(path.is_file(), str(path))
                    original = path.read_bytes()
                    path.write_bytes(original + b' ')
                    with self.subTest(path=path), self.assertRaises(ValueError):
                        self.validate(f, raw, sha, transition)
                    path.write_bytes(original)
                self.validate(f, raw, sha, transition)
                # Same parsed pending content, reordered insertion keys: original
                # producer revision is not planner canonical JSON hashing.
                original = f.pending.read_bytes()
                f.pending.write_text(json.dumps(dict(reversed(list(json.loads(original).items())))))
                with self.assertRaises(ValueError):
                    self.validate(f, raw, sha, transition)
                f.pending.write_bytes(original)
                # A replaced checkout/canonical directory cannot inherit link pins.
                for path in (f.root, f.store):
                    moved = path.with_name(path.name + '.preserved')
                    path.rename(moved)
                    path.mkdir()
                    with self.assertRaises(ValueError):
                        self.validate(f, raw, sha, transition)
                    path.rmdir()
                    moved.rename(path)
                self.validate(f, raw, sha, transition)

    def test_source_only_current_journal_refuses_after_other_domain_commit(self):
        f, _, raw, sha, transition = self.fixture('project', pending=False, destination=False)
        self.validate(f, raw, sha, transition)
        journal = f.store / '.transactions/foreign/journal.json'
        journal.parent.mkdir(parents=True)
        journal.write_bytes(b'Unowned source-only journal')
        with self.assertRaisesRegex(ValueError, 'source inventory or plan contract changed'):
            self.validate(f, raw, sha, transition)

    def test_later_explicit_bookkeeping_is_not_an_original_job_delta(self):
        f, _, raw, sha, transition = self.fixture()
        self.validate(f, raw, sha, transition)
        # This is permitted later normal maintenance, not migration authority.
        result = e._extensions().recover_acceptance(e, f.root, home=f.home, data_dir=f.base / 'data')
        self.assertTrue(result)
        self.assertEqual('accepted', json.loads(f.pending.read_bytes())['disposition'])
        with self.assertRaises(ValueError):
            self.validate(f, raw, sha, transition)


if __name__ == '__main__':
    unittest.main()
