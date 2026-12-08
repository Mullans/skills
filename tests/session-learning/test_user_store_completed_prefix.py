"""C5.3 current U2 observations, not progressed-job execution permission."""
import copy
from contextlib import ExitStack, contextmanager
import json
import os
from pathlib import Path
from typing import Any
import unittest
from unittest import mock

import test_user_store_private_completion_execution as completion

c, b, m, e = completion.c, completion.b, completion.m, completion.e


class CompletedPrefixTests(unittest.TestCase):
    def setUp(self):
        self.producer = completion.CompletionExecutionTests()
        self.producer.setUp()
        self.addCleanup(self.producer.doCleanups)
        self.f = self.producer.f

    def require_entries(self):
        for name in ('_observe_committed_user_prefix', '_prepare_after_committed_user'):
            self.assertTrue(callable(getattr(b, name, None)), 'missing C5.3 ' + name)

    def locators(self, **changes):
        values = self.producer.locators()
        values.pop('destination')
        return dict(values, **changes)

    def prepare(self, destination: Any = 'project', **changes):
        return b._prepare_after_committed_user(**self.locators(**changes), destination=destination)

    def nodes(self):
        info = self.f.base.lstat()
        return (info.st_mode, info.st_dev, info.st_ino, self.f.snapshot_nodes())

    @contextmanager
    def readonly(self, *, owner_entries=False):
        before = self.nodes()
        with ExitStack() as stack:
            for obj, names in ((c, ('_ownership', '_mkdirs', '_exclusive', '_fsync_directory',
                    '_persist_domain_prearm', '_write_prearm_files', '_owned_domain_prearm',
                    '_owned_first_user_completion')),
                (e, ('recover_transactions', 'writer_lock', '_checked_writer_lock',
                    '_posix_writer_lock', 'apply_file_transaction', '_apply_file_transaction',
                    '_apply_guarded_file_transaction', '_atomic_write_bytes', 'init_user_store')),
                (Path, ('mkdir',)), (os, ('replace', 'rename', 'unlink')),
                (b, ('_capture_baseline',))):
                for name in names:
                    if owner_entries and obj is c and name in {'_owned_domain_prearm', '_owned_first_user_completion'}:
                        continue  # Old entries reject U2 INSIDE their context before actual ownership.
                    stack.enter_context(mock.patch.object(obj, name, side_effect=AssertionError(name)))
            try:
                yield
            finally:
                self.assertEqual(before, self.nodes())

    def publish(self, *, large=False):
        self.f.job(existing=False, large=large)
        self.expected_project = b._prepare_domain(self.f.original, self.f.sha, 'project',
            baseline=copy.deepcopy(self.f.transition['baselines']['project']))
        self.assertEqual('published-recorded', self.producer.publish()['status'])

    def save_job(self, plan):
        f = self.f
        self.assertTrue(m.validate_plan(plan, home_dir=f.home)['complete'])
        f.save(plan)
        f.raw, f.original = f.planfile.read_bytes(), copy.deepcopy(plan)
        f.transition = dict(schema_version=1, kind='committed-prefix-v1', completed=[],
            baselines={name: b._capture_baseline(plan, name) for name in plan['destinations']})
        auth = f.authorization(retain_exact_copy_for_resume=True)
        f.prepared = c.prepare_job(plan_file=f.planfile, approved_plan_file_sha256=f.sha,
            authorization_file=f.authfile, home_dir=f.home)
        f.job_id, f.jobpath = auth['job_id'], Path(f.prepared['job_file']).parent

    def configured(self, *, declared=True):
        # Compose the existing bounded real producer recipe BEFORE plan approval.
        import test_user_store_current_links as current
        fixture = current.CurrentLinkTests()
        fixture.setUp()
        self.addCleanup(fixture.doCleanups)
        fixture.fixture('project', confirmation=True)
        lesson_path = next((fixture.store / 'lessons').glob('*.json'))
        value = json.loads(lesson_path.read_bytes())
        value['provenance'] = value['provenance'][:1]
        lesson_path.write_bytes(e._json_bytes(value))
        lesson, evidence = fixture.seed()
        for folder, record in (('lessons', lesson), ('evidence', evidence)):
            path = fixture.sources / ('a' * 16) / folder / (record['id'] + '.json')
            path.unlink()
            record['id'] += '.incoming'
            if folder == 'lessons':
                record['provenance'][0]['evidence_id'] += '.incoming'
            fixture.write('a' * 16, folder, record)
        f = self.f
        f.base, f.home, f.sources = fixture.base, fixture.home, fixture.sources
        f.project = fixture.root if declared else fixture.base / 'next-project'
        if not declared:
            f.project.mkdir()
        f.store, f.planfile = f.home / '.agents/learning/user', f.base / 'reviewed.json'
        f.seed('b' * 16)
        for path in (f.sources / ('b' * 16)).rglob('*.json'):
            record = json.loads(path.read_bytes())
            record['id'] += '.next'
            if record['record_type'] == 'lesson':
                for proof in record['provenance']:
                    proof['evidence_id'] += '.next'
            elif record['record_type'] == 'case':
                record['lesson_ids'] = [name + '.next' for name in record['lesson_ids']]
            path.unlink()
            path.with_name(record['id'] + '.json').write_bytes(e._json_bytes(record))
        plan = fixture.approve(fixture.build(project_roots={'project': f.project}))
        for row in plan['records']:
            destination = 'project' if row['source']['partition'] == 'b' * 16 else 'user'
            payload = copy.deepcopy(row['record'])
            if destination == 'project':
                if 'authority' in payload:
                    payload['authority'] = 'project'
                if payload['record_type'] == 'lesson':
                    payload['delivery']['instruction_path'] = 'AGENTS.md'
            row['review'] = dict(disposition='project' if destination == 'project' else 'general',
                reason='Explicit isolated incoming review before approval', targets=[dict(
                    destination=destination, id=payload['id'], payload=payload,
                    publish_approved=destination == 'project')])
        self.save_job(plan)
        return fixture

    def test_selected_target_identity_is_stable_during_query(self):
        self.require_entries()
        self.configured()
        self.producer.publish()
        with self.readonly():
            positive = self.prepare()
        target = next(path for path, raw in positive.preimages if raw is not None)
        observe = b._observe_committed_user_prefix
        calls = []
        def substitute(**request):
            facts = observe(**request)
            calls.append(True)
            if len(calls) == 2:
                raw = target.read_bytes()
                old = target.with_name(target.name + '.old')
                target.rename(old)
                target.write_bytes(raw)
                target.chmod(old.stat().st_mode & 0o777)
                old.unlink()
            return facts
        with mock.patch.object(b, '_observe_committed_user_prefix', side_effect=substitute):
            with self.assertRaisesRegex(ValueError, 'physical|preimage|identity'):
                self.prepare()
        self.assertEqual(2, len(calls))

    def observe(self, **changes):
        return b._observe_committed_user_prefix(**self.locators(**changes))

    def refuse(self, callback, regex=None):
        with self.readonly():
            with self.assertRaisesRegex(ValueError, regex) if regex else self.assertRaises((ValueError, OSError)):
                callback()

    def fresh(self):
        self.producer = completion.CompletionExecutionTests()
        self.producer.setUp()
        self.addCleanup(self.producer.doCleanups)
        self.f = self.producer.f

    def repin_preparation(self, raw):
        f = self.f
        (f.jobpath / 'domains/user/prepared.json').write_bytes(raw)
        committed = e._json_bytes(c._derive_private_completion(raw, f.original,
            f.prepared['job'], lambda ref: (f.jobpath / ref).read_bytes()))
        (f.jobpath / 'domains/user/committed.json').write_bytes(committed)
        path = f.jobpath / 'job.json'
        summary = json.loads(path.read_bytes())
        summary['domains']['user'].update(prepared_sha256=c._sha(raw), committed_sha256=c._sha(committed))
        path.write_bytes(e._json_bytes(summary))
        self.assertIsInstance(self.producer.read()[4], bytes)

    def test_current_equivalent_claims_are_inspectable_but_in_call_substitution_refuses(self):
        self.publish()
        f = self.f
        path = f.jobpath / 'domains/user/prepared.json'
        claim = json.loads(path.read_bytes())
        claim['expected_after']['inventory'] = [dict(reversed(list(row.items())))
            for row in claim['expected_after']['inventory']]
        raw = b' \n' + json.dumps(dict(reversed(list(claim.items()))), indent=2).encode() + b'\t '
        self.repin_preparation(raw)
        with self.readonly():
            self.prepare()
        # The same valid substitution is not allowed within one invocation.
        body = b._clean_user_poststate_body
        fired = []
        def substitute(**kwargs):
            result = body(**kwargs)
            if not fired:
                fired.append(True)
                self.repin_preparation(raw + b' ')
            return result
        before = self.nodes()
        with mock.patch.object(b, '_clean_user_poststate_body', side_effect=substitute):
            with self.assertRaisesRegex(ValueError, 'raw closure changed'):
                self.prepare()
        self.assertTrue(fired)
        after = self.nodes()
        with self.readonly():
            self.prepare()
        self.assertNotEqual(before, after)

    def test_valid_alternate_transaction_is_current_metadata_not_historical_authority(self):
        self.publish()
        f = self.f
        original = f.prepared['job']
        path = f.jobpath / 'domains/user/prepared.json'
        claim = json.loads(path.read_bytes())
        alternate, blobs = c._evidence(f.original, original, f.transition['baselines'],
            'user', 'd' * 32, claim['expected_before']['journal']['target_identities'],
            owned_directories=claim['owned_directories'])
        def substitute():
            for item in (f.jobpath / 'blobs').iterdir():
                item.unlink()
            for digest, content in blobs.items():
                item = f.jobpath / 'blobs' / digest
                item.write_bytes(content)
                item.chmod(0o600)
            self.repin_preparation(e._json_bytes(alternate))
        body = b._clean_user_poststate_body
        changed = []
        def during(**kwargs):
            result = body(**kwargs)
            if not changed:
                changed.append(True)
                substitute()
            return result
        with mock.patch.object(b, '_clean_user_poststate_body', side_effect=during):
            with self.assertRaisesRegex(ValueError, 'raw closure changed'):
                self.prepare()
        self.assertTrue(changed)
        with self.readonly():
            self.prepare()

    def test_p0_real_a1_partial_and_old_writer_u2_refusals(self):
        f = self.f
        f.job(existing=False)
        self.refuse(self.observe, 'recorded USER U2')
        self.refuse(self.prepare, 'recorded USER U2')
        b._publish_transition_domain(**f.request())
        self.assertIsNone(self.producer.read()[4])
        self.refuse(self.observe, 'recorded USER U2')
        for relative in ('domains/user/committed.json', '.job.json.completing'):
            path = f.jobpath / relative
            path.write_bytes(b'{}')
            path.chmod(0o600)
            try:
                self.refuse(self.observe)
            finally:
                path.unlink()
        self.fresh()
        self.publish()
        for entry in (b._publish_transition_domain, b._publish_and_complete_first_user):
            for action in ('apply', 'resume'):
                with self.readonly(owner_entries=True), self.assertRaises(ValueError):
                    entry(**self.f.request(action=action))
        self.refuse(lambda: b._prepare_transition_domain(**self.f.request()))
        self.refuse(lambda: b.import_domain(plan_file=self.f.planfile,
            approved_plan_file_sha256=self.f.sha, home_dir=self.f.home, destination='user'))

    def test_u2_closed_typed_summary_and_private_files(self):
        self.publish()
        f = self.f
        path = f.jobpath / 'job.json'
        raw = path.read_bytes()
        original = json.loads(raw)
        mutations = [lambda v: v.update(sequence=True), lambda v: v.update(sequence=3),
            lambda v: v.update(schema_version=True), lambda v: v.update(phase='finished'),
            lambda v: v.update(home=str(f.base)), lambda v: v.update(job_id='0' * 64),
            lambda v: v.update(approved_plan_file_sha256='0' * 64),
            lambda v: v['domain_order'].reverse(), lambda v: v['domains'].pop('user'),
            lambda v: v['domains']['user'].update(prepared_sha256=None),
            lambda v: v['domains']['user'].update(inverse_prepared_sha256='0' * 64),
            lambda v: v['domains']['project'].update(state='committed'),
            lambda v: v['domains']['project'].update(prepared_sha256='0' * 64),
            lambda v: v['history'].update(state='committed'),
            lambda v: v['readiness'].update(created_by_job=True),
            lambda v: v['rollback'].update(requested=True), lambda v: v.update(extra=1)]
        for index, mutate in enumerate(mutations):
            candidate = copy.deepcopy(original)
            mutate(candidate)
            path.write_bytes(e._json_bytes(candidate))
            try:
                with self.subTest(summary=index):
                    self.refuse(self.prepare)
            finally:
                path.write_bytes(raw)
        for relative in ('domains/user/prepared.json', 'domains/user/committed.json',
                         'blobs/' + next((f.jobpath / 'blobs').iterdir()).name):
            target = f.jobpath / relative
            content = target.read_bytes()
            for kind in ('missing', 'symlink', 'hardlink', 'permissions'):
                with self.subTest(relative=relative, kind=kind):
                    donor = f.base / 'donor'
                    donor.write_bytes(content)
                    donor.chmod(0o600)
                    if kind == 'permissions':
                        target.chmod(0o644)
                    else:
                        target.unlink()
                        if kind == 'symlink':
                            target.symlink_to(donor)
                        elif kind == 'hardlink':
                            os.link(donor, target)
                    self.refuse(self.prepare)
                    if target.exists() or target.is_symlink():
                        target.unlink()
                    target.write_bytes(content)
                    target.chmod(0o600)
                    donor.unlink()
        for relative in ('.job.json.completing', 'domains/user/extra.json', 'blobs/' + '0' * 64):
            target = f.jobpath / relative
            target.write_bytes(b'{}')
            target.chmod(0o600)
            try:
                self.refuse(self.prepare)
            finally:
                target.unlink()

    def test_early_action_raw_and_unknown_parameters(self):
        self.f.job(existing=False, actions=['apply', 'resume', 'rollback'])
        for action in ('rollback', 'unknown', True, None, [], {}, ''):
            for entry in (self.observe, self.prepare):
                with self.subTest(action=action), mock.patch.object(c, '_read_completion_inputs',
                        side_effect=AssertionError('excluded action reached reader')):
                    self.refuse(lambda: entry(action=action), 'forward')
        for raw in (None, b'', self.f.raw + b' ', b' ' * (c.PLAN_BYTES + 1)):
            with mock.patch.object(c, '_read_completion_inputs', side_effect=AssertionError('bad raw reader')):
                self.refuse(lambda: self.prepare(original_raw=raw), 'raw')
        for key in ('transition', 'baselines', 'expected_summary_raw', 'expected_prepared_raw',
                'expected_committed_raw', 'receipt', 'proof', 'cache', 'owner', 'view', 'phase',
                'reader', 'callback', 'skip', 'result', 'status', 'frame', 'authority'):
            with self.subTest(key=key), self.readonly(), self.assertRaises(TypeError):
                self.prepare(**{key: {}})

    def test_independent_authority_original_locator_and_retained_resume(self):
        self.publish()
        f = self.f
        with self.readonly():
            self.prepare()
        for changes in (dict(authorization_file=f.jobpath / 'authorization.json'),
                        dict(job_id='0' * 64), dict(home_dir=f.base),
                        dict(approved_plan_file_sha256='0' * 64)):
            self.refuse(lambda: self.prepare(**changes))
        summarypath = f.jobpath / 'job.json'
        raw = summarypath.read_bytes()
        alternate = f.base / 'same-approved-plan.json'
        alternate.write_bytes(f.raw)
        job = json.loads(raw)
        job['original_plan_path'] = str(alternate)
        summarypath.write_bytes(e._json_bytes(job))
        self.refuse(self.prepare)
        summarypath.write_bytes(raw)
        auth = f.authfile.read_bytes()
        f.authfile.write_bytes(auth + b' ')
        self.refuse(self.prepare)
        f.authfile.write_bytes(auth)
        for missing in (False, True):
            f.planfile.unlink() if missing else f.planfile.write_bytes(f.raw + b' ')
            self.refuse(lambda: self.prepare(action='apply'))
            with self.readonly():
                self.assertEqual(f.raw, self.prepare(action='resume').original_raw)
            f.planfile.write_bytes(f.raw)
        for kind in ('symlink', 'hardlink', 'fifo'):
            f.planfile.unlink()
            if kind == 'symlink':
                f.planfile.symlink_to(alternate)
            elif kind == 'hardlink':
                os.link(alternate, f.planfile)
            else:
                os.mkfifo(f.planfile)
            # Existing fixture snapshot opens every file; avoid opening a FIFO.
            private = f.subtree(f.jobpath)
            with mock.patch.object(c, '_ownership', side_effect=AssertionError('query lock')):
                with self.assertRaises((ValueError, OSError)):
                    self.prepare(action='resume')
            self.assertEqual(private, f.subtree(f.jobpath))
            f.planfile.unlink()
            f.planfile.write_bytes(f.raw)
        self.fresh()
        self.f.job(existing=False, retain=False)
        self.producer.publish()
        self.f.planfile.write_bytes(self.f.raw + b' ')
        self.refuse(lambda: self.prepare(action='resume'))

    def test_exact_ascii_next_project_zero_target_and_user_only(self):
        f = self.f
        f.seed()
        other = f.base / 'ascii-first'
        other.mkdir()
        plan = m.build_plan(home_dir=f.home, project_roots={'z-last': f.project, 'a-first': other})
        for row in plan['records']:
            row['review'] = dict(disposition='general', reason='Explicit USER review', targets=[dict(
                destination='user', id=row['record']['id'], payload=copy.deepcopy(row['record']),
                publish_approved=False)])
        self.save_job(plan)
        self.producer.publish()
        prepare = b._prepare_domain
        def selected_guard(plan, approved, destination, **kwargs):
            self.assertEqual('user', destination, 'zero-target PROJECT must not derive marker/repair')
            return prepare(plan, approved, destination, **kwargs)
        with self.readonly(), mock.patch.object(b, '_prepare_domain', side_effect=selected_guard):
            result = self.prepare(destination='a-first')
        self.assertEqual('verified-no-write', result.status)
        self.assertEqual(((), (), None), (result.changes, result.preimages, result.marker_raw))
        self.assertEqual(result.before_inventory_raw, result.after_inventory_raw)
        self.assertEqual(result.before_context_raw, result.after_context_raw)
        for destination in ('user', 'z-last', 'unknown', [], None):
            self.refuse(lambda: self.prepare(destination=destination), 'exact next PROJECT')
        self.assertFalse((other / '.session-learning').exists())
        self.assertFalse((f.store / 'ready.json').exists())
        self.fresh()
        f = self.f
        f.seed()
        plan = m.build_plan(home_dir=f.home)
        for row in plan['records']:
            row['review'] = dict(disposition='general', reason='Only USER approved', targets=[dict(
                destination='user', id=row['record']['id'], payload=copy.deepcopy(row['record']), publish_approved=False)])
        self.save_job(plan)
        self.producer.publish()
        self.refuse(self.prepare, 'no pending domain')
        self.assertEqual(2, json.loads(self.producer.read()[0])['sequence'])
        self.assertFalse((f.store / 'ready.json').exists())

    def test_late_raw_source_drift_inside_physical_proof_refuses(self):
        fixture = self.configured(declared=False)
        self.producer.publish()
        with self.readonly():
            self.prepare()
        path = fixture.handoff
        raw = path.read_bytes()
        physical = b._physical_transition_inputs
        fired = []
        def drift(*args):
            result = physical(*args)
            if not fired:
                fired.append(True)
                path.write_bytes(raw + b' ')
            return result
        with mock.patch.object(b, '_physical_transition_inputs', side_effect=drift):
            with self.assertRaises(ValueError):
                self.observe()
        self.assertTrue(fired)
        self.refuse(self.prepare)

    def test_protected_raw_sources_before_and_during_repeat_proof(self):
        fixture = self.configured(declared=False)
        self.producer.publish()
        f = self.f
        for kind in ('raw-handoff', 'configuration-owner', 'reference-only', 'current-receipt'):
            path = f.protected(fixture, kind)
            original = path.read_bytes()
            for during in (False, True):
                with self.subTest(kind=kind, during=during):
                    with self.readonly():
                        self.prepare()
                    if during:
                        body = b._clean_user_poststate_body
                        calls = []
                        def drift(**kwargs):
                            calls.append(True)
                            if len(calls) == 2:
                                path.write_bytes(original + b' ')
                            return body(**kwargs)
                        with mock.patch.object(b, '_clean_user_poststate_body', side_effect=drift):
                            with self.assertRaises(ValueError):
                                self.prepare()
                        self.assertEqual(2, len(calls))
                        self.assertEqual(original + b' ', path.read_bytes())
                        self.refuse(self.prepare)
                    else:
                        path.write_bytes(original + b' ')
                        self.refuse(self.prepare)
                    path.write_bytes(original)

    def test_real_foreign_pending_declared_and_source_only_no_recovery(self):
        for declared in (True, False):
            with self.subTest(declared=declared):
                self.fresh()
                fixture = self.configured(declared=declared)
                self.producer.publish()
                f = self.f
                f.evidence = json.loads((f.jobpath / 'domains/user/prepared.json').read_bytes())
                with self.readonly():
                    self.prepare()
                f.foreign_pending(fixture)
                pending = fixture.store / '.transactions'
                foreign = f.subtree(pending)
                self.refuse(self.prepare)
                self.assertEqual(foreign, f.subtree(pending))
                # Keep the real guarded-core journal/backups but temporarily
                # remove their directory from B for an independent positive.
                stash = f.base / 'pending-stash'
                pending.rename(stash)
                with self.readonly():
                    self.prepare()
                candidate = b._prepare_transition_candidate
                calls = []
                def inject(**kwargs):
                    result = candidate(**kwargs)
                    calls.append(True)
                    if len(calls) == 1:
                        stash.rename(pending)
                    return result
                with mock.patch.object(b, '_prepare_transition_candidate', side_effect=inject):
                    with self.assertRaises(ValueError):
                        self.prepare()
                self.assertEqual(1, len(calls))
                self.assertEqual(foreign, f.subtree(pending))
                self.refuse(self.prepare)

    def test_current_user_project_context_graph_and_ready_drift(self):
        self.configured()
        self.producer.publish()
        f = self.f
        paths = [f.project / 'AGENTS.md', f.project / '.session-learning/config.local.json',
            f.store / 'index.md', f.store / 'retrieval.json',
            next((f.store / 'lessons').glob('*.json')),
            next((f.store / '.import-completions').glob('*.json'))]
        for path in paths:
            raw = path.read_bytes()
            with self.subTest(path=path.name):
                with self.readonly():
                    self.prepare()
                path.write_bytes(raw + b' ')
                self.refuse(self.prepare)
                path.write_bytes(raw)
        ready = f.store / 'ready.json'
        ready.write_bytes(e._json_bytes(e.USER_STORE_READY))
        self.refuse(self.prepare)
        ready.unlink()
        with self.readonly():
            self.prepare()

    def test_owned_child_and_original_root_replacements_refuse(self):
        self.f.store.mkdir(parents=True)
        self.f.job(existing=False)
        self.producer.publish()
        f = self.f
        root_identity = c._identity(f.store)
        claim = json.loads((f.jobpath / 'domains/user/prepared.json').read_bytes())
        child = Path(claim['owned_directories'][0]['path'])
        self.assertEqual(f.store, child.parent)
        saved = child.with_name(child.name + '.saved')
        child.rename(saved)
        child.mkdir(mode=0o700)
        for item in saved.iterdir():
            item.rename(child / item.name)
        saved.rmdir()
        self.assertEqual(root_identity, c._identity(f.store))
        self.refuse(self.prepare, 'owned directory or parent identity changed')
        for role in ('project', 'source-origin'):
            self.fresh()
            fixture = self.configured(declared=False)
            self.producer.publish()
            with self.readonly():
                self.prepare()
            root = self.f.project if role == 'project' else fixture.root
            saved = root.with_name(root.name + '.saved')
            root.rename(saved)
            root.mkdir(mode=0o700)
            for child in saved.iterdir():
                child.rename(root / child.name)
            saved.rmdir()
            self.refuse(self.prepare)

    def test_repinned_invalid_owned_and_baseline_claims_reach_semantic_guards(self):
        self.publish()
        f = self.f
        prepared_path = f.jobpath / 'domains/user/prepared.json'
        committed_path = f.jobpath / 'domains/user/committed.json'
        summary_path = f.jobpath / 'job.json'
        originals = [path.read_bytes() for path in (prepared_path, committed_path, summary_path)]
        def pin(claim):
            raw = e._json_bytes(claim)
            prepared_path.write_bytes(raw)
            committed = json.loads(originals[1])
            committed['prepared_sha256'] = c._sha(raw)
            committed_raw = e._json_bytes(committed)
            committed_path.write_bytes(committed_raw)
            summary = json.loads(originals[2])
            summary['domains']['user'].update(prepared_sha256=c._sha(raw),
                                              committed_sha256=c._sha(committed_raw))
            summary_path.write_bytes(e._json_bytes(summary))
        for kind in ('owned-path', 'owned-parent', 'after-context', 'missing-baseline', 'empty-baseline'):
            with self.subTest(kind=kind):
                target = None
                claim = json.loads(originals[0])
                if kind == 'owned-path':
                    claim['owned_directories'][-1]['path'] += '/nested'
                    expected = 'owned directory order/path/parent'
                elif kind == 'owned-parent':
                    claim['owned_directories'][-1]['parent_inode'] += 10000000
                    expected = 'unanchored or aliased'
                elif kind == 'after-context':
                    claim['expected_after']['context_surfaces'].append(['extra.md', None])
                    expected = 'domain prearm derivation'
                else:
                    reference = claim['expected_before']['transition_blob']
                    manifest = json.loads((f.jobpath / reference).read_bytes())
                    if kind == 'missing-baseline':
                        del manifest['baselines']['project']
                        expected = 'manifest baselines'
                    else:
                        manifest['baselines']['project']['context'] = []
                        expected = 'incomplete baseline context'
                    raw = e._json_bytes(manifest)
                    reference = 'blobs/' + c._sha(raw)
                    target = f.jobpath / reference
                    target.write_bytes(raw)
                    target.chmod(0o600)
                    claim['expected_before']['transition_blob'] = reference
                pin(claim)
                self.refuse(self.prepare, expected)
                for path, raw in zip((prepared_path, committed_path, summary_path), originals):
                    path.write_bytes(raw)
                if target is not None:
                    target.unlink()
        with self.readonly():
            self.prepare()

    def test_configured_project_original_derivation_and_unrecorded_descendant_not_historical_pin(self):
        fixture = self.configured()
        f = self.f
        expected = b._prepare_domain(f.original, f.sha, 'project',
                                    baseline=copy.deepcopy(f.transition['baselines']['project']))
        canonical = f.subtree(fixture.store)
        source = f.subtree(f.sources)
        self.producer.publish()
        with self.readonly():
            result = self.prepare()
            facts = self.observe()
        self.assertEqual(tuple(sorted(expected['changes'].items())), result.changes)
        self.assertEqual(expected['context_surfaces'], json.loads(result.after_context_raw))
        self.assertEqual(e._json_bytes(expected['marker']), result.marker_raw)
        files, contexts = b._baseline_bytes(f.original, 'project', f.transition['baselines']['project'])
        before = {fixture.store / name: raw for name, raw in files.items()}
        before.update({fixture.root / name: raw for name, raw in contexts.items()})
        self.assertEqual(tuple(sorted((path, before.get(path)) for path, _ in result.changes)), result.preimages)
        self.assertEqual(canonical, f.subtree(fixture.store))
        self.assertEqual(source, f.subtree(f.sources))
        facts[5].clear()  # The observation is not a reusable capability or a cache.
        with self.readonly():
            self.prepare()
        # Use an original graph WITHOUT current-link descendant pins for this
        # separate control; configured retained links do record endpoint parents.
        self.fresh()
        import test_user_store_import as imports
        imports.DomainImportTests.inactive_project_lesson(self.f, identifier='retained.candidate')
        self.f.job(existing=False)
        self.producer.publish()
        with self.readonly():
            self.prepare()
        child = self.f.project / '.session-learning/lessons'
        saved = child.with_name('lessons.saved')
        child.rename(saved)
        child.mkdir(mode=saved.stat().st_mode & 0o777)
        for item in saved.iterdir():
            item.rename(child / item.name)
        saved.rmdir()
        with self.readonly():
            self.prepare()

    def test_original_canonical_user_and_nearest_parent_pins(self):
        for role in ('source-canonical', 'user-root', 'original-nearest-parent'):
            with self.subTest(role=role):
                self.fresh()
                fixture = self.configured(declared=False)
                self.producer.publish()
                with self.readonly():
                    self.prepare()
                root = (fixture.store if role == 'source-canonical' else self.f.store
                        if role == 'user-root' else self.f.home / '.agents/learning')
                old = root.with_name(root.name + '.saved')
                root.rename(old)
                root.mkdir(mode=old.stat().st_mode & 0o777)
                for child in old.iterdir():
                    child.rename(root / child.name)
                old.rmdir()
                self.refuse(self.prepare)

    def test_missing_fixed_entries(self):
        self.require_entries()

    def test_real_u2_next_project_matches_original_c3a(self):
        self.require_entries()
        self.publish(large=True)
        f = self.f
        self.assertEqual(17 * 1024 * 1024, len(f.raw))
        self.assertFalse((f.project / 'AGENTS.md').exists())
        with self.readonly():
            result = self.prepare()
        self.assertEqual('prepared-readonly', result.status)
        self.assertEqual('not-granted', result.authorization)
        self.assertEqual(f.raw, result.original_raw)
        self.assertEqual(f.sha, result.approved_plan_file_sha256)
        self.assertEqual(tuple(sorted(self.expected_project['changes'].items())), result.changes)
        self.assertEqual(e._json_bytes(self.expected_project['marker']), result.marker_raw)
        self.assertEqual(self.expected_project['context_surfaces'], json.loads(result.after_context_raw))
        self.assertEqual(sorted(self.expected_project['inventory'].values(), key=lambda row: row['path']),
                         json.loads(result.after_inventory_raw))
        self.assertEqual(f.project, result.confinement)
        self.assertTrue(all(raw is None for _, raw in result.preimages))
        physical = json.loads(result.physical_expectations_raw)
        self.assertEqual({'initial_bindings', 'current_bindings', 'prospective_target_parents',
            'observed_prefix_directories_not_owned', 'verified_user_owned_directories',
            'locked_fd_proof', 'scaffold_ownership_proof'}, set(physical))
        self.assertFalse(physical['locked_fd_proof'])
        self.assertFalse(physical['scaffold_ownership_proof'])
        self.assertTrue(physical['verified_user_owned_directories'])
        with self.assertRaises(AttributeError):
            result.status = 'authorized'
        self.assertFalse((f.project / 'AGENTS.md').exists())
        self.assertFalse((f.project / '.session-learning').exists())
