"""Legacy-local incoming partitions are protected sources, never destinations."""
import copy
import json
from pathlib import Path
import unittest
from unittest import mock

import test_user_store_effective_history as history
import test_user_store_migration_finalization as finalization

stores = finalization.stores


class LegacySourceRoleTests(unittest.TestCase):
    save_producer_job = finalization.InitiallyReadyFinalizationTests.save_producer_job

    @staticmethod
    def nodes(fixture):
        import os
        import stat
        result = {}
        for path in [fixture.base, *fixture.base.rglob('*')]:
            info = path.lstat()
            payload = os.readlink(path) if stat.S_ISLNK(info.st_mode) else (
                path.read_bytes() if stat.S_ISREG(info.st_mode) else None)
            result[path.relative_to(fixture.base).as_posix()] = (
                info.st_mode, info.st_dev, info.st_ino, info.st_nlink, payload)
        return result

    def producer(self, *, held=True, ready=True):
        fixture = history.interrupted_current(self, legacy=True, confirmation=True)
        user = fixture.home / '.agents/learning/user'
        if ready:
            for name in ('lessons', 'evidence', 'cases', '.import-completions', '.transactions'):
                (user / name).mkdir(parents=True, exist_ok=True)
            (user / 'ready.json').write_bytes(stores.e._json_bytes(stores.e.USER_STORE_READY) + b' ')
        plan = fixture.build()
        if held:
            for record in plan['records']:
                record['review'] = dict(disposition='hold', reason='Explicit private historical hold', targets=[])
        else:
            fixture.review_records(plan)
            for row in plan['records']:
                target = row['review']['targets'][0]
                target['id'] += '.mapped'
                target['payload']['id'] = target['id']
                if row['source']['type'] == 'lesson':
                    for edge in target['payload']['provenance']:
                        edge['evidence_id'] += '.mapped'
        fixture.approve(plan)
        return fixture, plan

    def exercise(self, *, held, ready=True):
        fixture, plan = self.producer(held=held, ready=ready)
        before = history.subtree(fixture.sources)
        directories = {str(p): (p.stat().st_dev, p.stat().st_ino)
                       for p in [fixture.sources, *fixture.sources.rglob('*')] if p.is_dir()}
        marker = fixture.home / '.agents/learning/user/ready.json'
        ready_before = (marker.read_bytes(), marker.stat().st_ino) if ready else None
        user_before = history.subtree(marker.parent)
        approved = stores.c._sha(stores.e._json_bytes(plan))
        prepared = None if held else stores.b._prepare_domain(plan, approved, 'user')
        x = stores.e._extensions()
        transaction = stores.e._apply_guarded_file_transaction
        def guarded(*args, **kwargs):
            self.assertNotIn(str(fixture.sources), repr((args, kwargs)))
            return transaction(*args, **kwargs)
        with mock.patch.object(x, 'complete_acceptance', side_effect=AssertionError('producer completion')), \
             mock.patch.object(x, 'recover_acceptance', side_effect=AssertionError('source recovery')), \
             mock.patch.object(stores.e, '_apply_guarded_file_transaction', side_effect=guarded):
            request = self.save_producer_job(fixture, plan)
            stores.c.inspect_job(home_dir=fixture.home, job_id=request['job_id'])
            self.assertEqual('finalized', stores.b._coordinate_migration(**request)['status'])
            self.assertEqual('finalized', stores.b._coordinate_migration(**dict(request, action='resume'))['status'])
            acquire = stores.c._acquire_ready_finalization if ready else stores.c._acquire_unready_finalization
            acquire(home_dir=fixture.home, job_id=request['job_id'])
            selected = fixture.cli('read-draft', fixture.pending.stem)
            pending = fixture.cli('pending-drafts', '--summary')
            self.assertEqual('historical-committed-unfinalized', selected['effective_history']['historical_status'])
            self.assertNotIn(fixture.pending.stem, [row['id'] for row in pending['items']])
            h = history.history_module()
            found = h.lookup_effective_history(fixture.home, history.context(fixture), draft_id=fixture.pending.stem)
            self.assertEqual('present', found['outcome'])
            entry = found['entry']
            self.assertEqual('held' if held else 'mapped', entry['reviewed_outcomes']['disposition'])
            link = fixture.pending_link(plan)
            self.assertEqual(link['receipt_identity'], entry['qualified_receipt_identity'])
            self.assertEqual(link['input_revision']['sha256'], entry['producer_input']['draft_sha256'])
        self.assertEqual(before, history.subtree(fixture.sources))
        self.assertEqual(directories, {str(p): (p.stat().st_dev, p.stat().st_ino)
                                      for p in [fixture.sources, *fixture.sources.rglob('*')] if p.is_dir()})
        if held:
            self.assertEqual(user_before, history.subtree(marker.parent))
        else:
            assert prepared is not None
            for token, expected in prepared['changes'].items():
                path = Path(token)
                self.assertEqual(expected, path.read_bytes() if path.exists() else None)
                self.assertFalse(path.is_relative_to(fixture.sources))
            self.assertTrue(all(target['destination'] == 'user'
                for row in plan['records'] for target in row['review']['targets']))
        if ready_before:
            self.assertEqual(ready_before, (marker.read_bytes(), marker.stat().st_ino))

    def test_pure_closed_source_roles_and_provenance_negatives(self):
        fixture, plan = self.producer()
        c = stores.c
        raw = stores.e._json_bytes(plan)
        approved = c._sha(raw)
        paths = c._location_claims(plan, fixture.home, approved)
        bindings = c._bindings(paths)
        source_roles = {k: v for k, v in paths.items() if k.startswith('legacy-source:')}
        self.assertIn(fixture.store, source_roles.values())
        self.assertNotIn(fixture.store, [p for k, p in paths.items() if k.startswith('retained-canonical:')])
        before = self.nodes(fixture)
        with mock.patch.object(c, '_identity', side_effect=AssertionError('pure identity IO')), \
             mock.patch.object(c, '_path', side_effect=AssertionError('pure traversal IO')), \
             mock.patch.object(c.m, 'build_plan', side_effect=AssertionError('pure fresh planner')), \
             mock.patch.object(c.m, '_origin_read', side_effect=AssertionError('pure source IO')):
            self.assertEqual(paths, c._location_claims(plan, fixture.home, approved))
            c._closed_binding_claims(bindings, paths)
            mutations = []
            for field, values in (
                ('link_schema_version', (True, 4, 6)),
                ('family', ('current-retained-v1', 'unknown')),
                ('association', ('retained-current-v1', None)),
                ('acceptance_state', ('accepted', None))):
                for value in values:
                    mutations.append((field + repr(value), lambda l, f=field, v=value: l.update({f: v})))
            mutations.extend([
                ('missing-domain', lambda l: l.pop('canonical_domain')),
                ('domain-extra', lambda l: l['canonical_domain'].update(extra=True)),
                ('domain-missing-store', lambda l: l['canonical_domain'].pop('store')),
                ('domain-missing-authority', lambda l: l['canonical_domain'].pop('authority')),
                ('domain-missing-binding', lambda l: l['canonical_domain'].pop('canonical_binding')),
                ('authority', lambda l: l['canonical_domain'].update(authority='project')),
                ('binding', lambda l: l['canonical_domain'].update(canonical_binding={})),
                ('partition-case', lambda l: l['draft'].update(partition='ABCDEF0123456789')),
                ('partition-literal', lambda l: l['draft'].update(partition='../' + fixture.partition)),
                ('receipt-partition', lambda l: l['receipt_identity'].update(partition='f' * 16)),
                ('operation', lambda l: l['receipt_identity'].update(operation_id='accept.' + 'f' * 24)),
                ('fingerprint', lambda l: l['receipt_identity'].update(manifest_fingerprint='f' * 64)),
                ('result-hash', lambda l: l['result_sources'][0].update(sha256='f' * 64)),
                ('reference-hash', lambda l: l['reference_sources'][0].update(sha256='f' * 64)),
                ('source-partition', lambda l: l['result_sources'][0].update(partition='f' * 16)),
                ('draft-hash', lambda l: l['draft'].update(sha256='f' * 64)),
                ('handoff-hash', lambda l: l['handoff'].update(sha256='f' * 64)),
                ('producer-revision', lambda l: l['input_revision'].update(sha256='f' * 64)),
                ('result-id', lambda l: l['result_sources'][0].update(id='evidence.not-the-result')),
                ('reference-id', lambda l: l['reference_sources'][0].update(id='evidence.not-the-reference')),
                ('missing-pin', lambda l: l['canonical_directories'].pop()),
                ('escaped-pin', lambda l: l['canonical_directories'][0].update(path='../elsewhere')),
                ('contradictory-pin', lambda l: l['staging_binding']['directory_identities'][0].update(inode=1)),
                ('staging-root', lambda l: l['staging_binding'].update(root=str(fixture.base))),
            ])
            for store in (fixture.sources, fixture.sources / ('f' * 16), fixture.store / 'nested',
                          fixture.base, c._base(fixture.home), fixture.home / '.agents/learning/user'):
                mutations.append(('store:' + str(store), lambda l, s=store: l['canonical_domain'].update(store=str(s))))
            for label, mutate in mutations:
                candidate = copy.deepcopy(plan)
                mutate(fixture.pending_link(candidate))
                candidate_raw = stores.e._json_bytes(candidate)
                digest = c._sha(candidate_raw)
                # Reach the role codec from an independently rehashed closed
                # envelope; rejection is provenance, not stale outer identity.
                c._plan_input(candidate_raw, digest, fixture.home)
                with self.subTest(label=label), self.assertRaisesRegex(
                        ValueError, '^invalid legacy incoming source provenance$'):
                    c._location_claims(candidate, fixture.home, digest)
            for role in source_roles:
                wrong = copy.deepcopy(bindings)
                wrong[role]['inode'] += 1
                with self.subTest(role=role), self.assertRaisesRegex(
                        ValueError, '^historical source binding identity mismatch$'):
                    c._closed_binding_claims(wrong, paths)
            wrong = copy.deepcopy(bindings)
            wrong.pop(next(iter(source_roles)))
            with self.assertRaisesRegex(ValueError, 'directory bindings'):
                c._closed_binding_claims(wrong, paths)
            candidate = copy.deepcopy(plan)
            conflicting = copy.deepcopy(fixture.pending_link(candidate))
            conflicting['canonical_directories'][-1]['inode'] += 1
            candidate['historical_links'].append(conflicting)
            candidate_raw = stores.e._json_bytes(candidate)
            digest = c._sha(candidate_raw)
            c._plan_input(candidate_raw, digest, fixture.home)
            with self.assertRaisesRegex(ValueError, '^invalid legacy incoming source provenance$'):
                c._location_claims(candidate, fixture.home, digest)
            wrong = copy.deepcopy(bindings)
            wrong['unknown-source-permission'] = next(iter(wrong.values()))
            with self.assertRaisesRegex(ValueError, 'directory bindings'):
                c._closed_binding_claims(wrong, paths)
        self.assertEqual(before, self.nodes(fixture))
        self.assertFalse(c._base(fixture.home).exists())

    def test_literal_inventoried_partition_is_not_inferred_from_checkout(self):
        fixture, _ = self.producer()
        old_key = stores.e.project_key(fixture.root)
        literal = '0123456789abcdef' if old_key != '0123456789abcdef' else 'fedcba9876543210'
        old = fixture.store
        pending_name, handoff_name = fixture.pending.name, fixture.handoff.name
        old.rename(fixture.sources / literal)
        fixture.partition = literal
        fixture.store = fixture.sources / literal
        fixture.pending = fixture.store / 'staging/drafts' / pending_name
        fixture.handoff = fixture.store / 'staging/acceptance' / handoff_name
        plan = fixture.build(mapped=False)
        for record in plan['records']:
            record['review'] = dict(disposition='hold', reason='Explicit literal source partition hold', targets=[])
        fixture.approve(plan)
        self.assertTrue(fixture.m.validate_plan(plan, home_dir=fixture.home)['complete'])
        self.assertEqual(str(fixture.store), fixture.pending_link(plan)['canonical_domain']['store'])
        before = self.nodes(fixture)
        digest = stores.c._sha(stores.e._json_bytes(plan))
        paths = stores.c._locations(plan, fixture.home, digest)
        self.assertEqual(fixture.store, paths['legacy-source:' + literal])
        self.assertNotIn(old, paths.values())
        self.assertEqual(before, self.nodes(fixture))
        self.assertFalse(stores.c._base(fixture.home).exists())

    def test_other_family_preserves_exact_old_role_bindings_and_job_bytes(self):
        fixture = history.interrupted_current(self)
        plan = fixture.approve(fixture.build())
        c = stores.c
        request = self.save_producer_job(fixture, plan)
        inspected = c.inspect_job(home_dir=fixture.home, job_id=request['job_id'])['job']
        # Freeze the old lexical algorithm independently, including sorted
        # retained numbering. No fabricated historical source role is used.
        home = fixture.home
        base = c._base(home)
        expected = dict(home=home, operational=base, sources=fixture.sources)
        expected.update({'coordinator-lock': base, 'agents-parent': home / '.agents',
            'operational-parent': home / '.agents/session-learning',
            'learning-parent': home / '.agents/learning', 'private-jobs': base / 'jobs',
            'private-job': base / 'jobs' / request['job_id']})
        canonical = set()
        for name, root in plan['project_roots'].items(): expected['project:' + name] = Path(root)
        for name, root in plan['source_project_roots'].items():
            root = Path(root)
            expected['source-checkout:' + name] = root
            expected['source-canonical:' + name] = root / '.session-learning'
            expected['source-canonical-lock:' + name] = root
            canonical.add(root / '.session-learning')
        for name, domain in plan['destinations'].items():
            store = Path(domain['store']); canonical.add(store)
            expected['canonical:' + name] = store
            expected['canonical-lock:' + name] = store if name == 'user' else Path(plan['project_roots'][name])
        canonical.update(Path(link['canonical_domain']['store']) for link in plan['historical_links']
                         if 'canonical_domain' in link)
        expected.update({'retained-canonical:' + str(i): p for i, p in enumerate(sorted(canonical))})
        actual = c._location_claims(plan, home, request['approved_plan_file_sha256'])
        self.assertEqual(expected, actual)
        self.assertEqual({}, actual.source_pins)
        old_bindings = c._bindings(expected)
        self.assertEqual(old_bindings, inspected['initial_directory_bindings'])
        old_job = c._job(request['approved_plan_file_sha256'], inspected['authorization_sha256'],
                         home, Path(inspected['original_plan_path']), plan, old_bindings, inspected['initial_ready'])
        jobfile = base / 'jobs' / request['job_id'] / 'job.json'
        self.assertEqual(stores.e._json_bytes(old_job), jobfile.read_bytes())

    def test_structural_claims_cannot_replace_fresh_producer_proof(self):
        fixture, plan = self.producer()
        c = stores.c
        candidate = copy.deepcopy(plan)
        link = fixture.pending_link(candidate)
        original = link['handoff']['original']
        original['reason'] = 'useful_refinement' if original['reason'] != 'useful_refinement' else 'useful_new'
        raw = stores.e._json_bytes(candidate); approved = c._sha(raw)
        # The wrapper reason is observed raw metadata, not authenticated by the
        # receipt fingerprint. Structural consistency cannot prove its bytes.
        c._plan_input(raw, approved, fixture.home)
        c._location_claims(candidate, fixture.home, approved)
        before = self.nodes(fixture)
        with self.assertRaisesRegex(ValueError, '^immutable historical link changed$'):
            c._plan(raw, approved, fixture.home)
        self.assertEqual(before, self.nodes(fixture))
        self.assertFalse(c._base(fixture.home).exists())
        # A syntactically valid substituted non-root pin likewise needs actual
        # acquisition, not a newly sampled historical identity.
        candidate = copy.deepcopy(plan)
        fixture.pending_link(candidate)['canonical_directories'][1]['inode'] += 1
        raw = stores.e._json_bytes(candidate); approved = c._sha(raw)
        paths = c._location_claims(candidate, fixture.home, approved)
        with self.assertRaisesRegex(ValueError, '^historical source directory identity changed$'):
            c._locations(candidate, fixture.home, approved)
        with self.assertRaisesRegex(ValueError, '^historical source binding identity mismatch$'):
            c._closed_binding_claims(c._bindings(c._location_claims(plan, fixture.home, approved)), paths)
        # Even a rehashed enclosing identity/job cannot turn that substituted
        # claim into the old recorded source binding in original-fact codecs.
        request = self.save_producer_job(fixture, plan)
        jobpath = c._base(fixture.home) / 'jobs' / request['job_id'] / 'job.json'
        job = json.loads(jobpath.read_bytes())
        job.update(approved_plan_file_sha256=approved, job_id=c._job_id(approved, fixture.home))
        retained_before = self.nodes(fixture)
        with mock.patch.object(c, '_ownership', side_effect=AssertionError('ownership')), \
             mock.patch.object(c, '_exclusive', side_effect=AssertionError('private write')):
            with self.assertRaisesRegex(ValueError, '^historical source binding identity mismatch$'):
                c._original_directory_facts(candidate, job, dict.fromkeys(candidate['destinations']))
        self.assertEqual(retained_before, self.nodes(fixture))

    def test_initial_source_alias_and_journal_refuse_before_private_creation(self):
        import os
        fixture, plan = self.producer()
        c = stores.c
        # Use the existing helper to write exact reviewed inputs, deferring
        # only prepare itself so each attack starts with no private base.
        with mock.patch.object(c, 'prepare_job') as deferred:
            self.save_producer_job(fixture, plan)
        prepare = deferred.call_args.kwargs
        file = next((fixture.store / 'evidence').glob('*.json'))
        raw = file.read_bytes()
        alias = fixture.base / 'aliased-source'
        for kind in ('hardlink', 'symlink', 'journal'):
            journal = fixture.store / '.transactions/foreign.json'
            if kind == 'hardlink': os.link(file, alias)
            elif kind == 'symlink':
                file.rename(alias); file.symlink_to(alias)
            else:
                journal.parent.mkdir(exist_ok=True); journal.write_bytes(b'{}\n')
            before = self.nodes(fixture)
            with self.subTest(kind=kind), \
                 mock.patch.object(c, '_mkdirs', side_effect=AssertionError('private creation')), \
                 mock.patch.object(c, '_ownership', side_effect=AssertionError('ownership')), \
                 mock.patch.object(stores.e, 'recover_transactions', side_effect=AssertionError('recovery')), \
                 mock.patch.object(stores.e, '_apply_guarded_file_transaction', side_effect=AssertionError('transaction')):
                expected = ('^unreadable, aliased or nonregular private input$' if kind == 'hardlink' else
                    '^source inventory or plan contract changed: (source_inventory|source_revision|blockers)$')
                with self.assertRaisesRegex(ValueError, expected):
                    c.prepare_job(**prepare)
            self.assertEqual(before, self.nodes(fixture))
            self.assertFalse(c._base(fixture.home).exists())
            if kind == 'hardlink': alias.unlink()
            elif kind == 'symlink': file.unlink(); alias.rename(file)
            else: journal.unlink(); journal.parent.rmdir()
        self.assertEqual(raw, file.read_bytes())

    def test_actual_source_pin_replacement_aliases_and_foreign_journal_refuse(self):
        import os
        import shutil
        fixture, plan = self.producer()
        c, b = stores.c, stores.b
        request = self.save_producer_job(fixture, plan)
        source = fixture.store / 'evidence'
        moved = fixture.base / 'saved-evidence'
        source.rename(moved)
        shutil.copytree(moved, source)
        # Actual replacement bytes remain equal, so only recorded inode pins
        # can reject this at the original role acquisition boundary.
        before = self.nodes(fixture)
        with self.assertRaisesRegex(ValueError, '^historical source directory identity changed$'):
            c._locations(plan, fixture.home, request['approved_plan_file_sha256'])
        self.assertEqual(before, self.nodes(fixture))
        shutil.rmtree(source); moved.rename(source)
        file = next(source.glob('*.json'))
        saved = fixture.base / 'saved-source-file'
        file.rename(saved)
        for kind in ('symlink', 'hardlink'):
            if kind == 'symlink': file.symlink_to(saved)
            else: os.link(saved, file)
            before = self.nodes(fixture)
            with self.subTest(kind=kind), mock.patch.object(c, '_ownership', side_effect=AssertionError('ownership')), \
                 mock.patch.object(stores.e, 'recover_transactions', side_effect=AssertionError('recovery')), \
                 mock.patch.object(stores.e, '_apply_guarded_file_transaction', side_effect=AssertionError('transaction')):
                # The physical acquisition seam is read-only. The existing
                # whole controller takes its private owner before acquisition;
                # this test makes no new controller pre-owner guarantee.
                expected = '^symlink root or ancestor refused$' if kind == 'symlink' else '^unreadable, aliased or nonregular private input$'
                with self.assertRaisesRegex(ValueError, expected):
                    b._physical_transition_world(plan, request['approved_plan_file_sha256'],
                        dict(completed=[], baselines={}), _canonical_tree_reader=None)
            self.assertEqual(before, self.nodes(fixture))
            file.unlink()
        saved.rename(file)
        journal = fixture.store / '.transactions/foreign.json'
        journal.parent.mkdir(exist_ok=True); journal.write_bytes(b'{}\n')
        before = self.nodes(fixture)
        with mock.patch.object(c, '_ownership', side_effect=AssertionError('ownership')), \
             mock.patch.object(stores.e, 'recover_transactions', side_effect=AssertionError('recovery')):
            self.assertIn('pending canonical journal requires reviewed maintenance', fixture.build()['blockers'])
            # TOP_FIELDS is a set: the first immutable changed source field is
            # intentionally unspecified, but must be this source-snapshot gate.
            with self.assertRaisesRegex(ValueError, '^source inventory or plan contract changed: (source_inventory|source_revision|blockers)$'):
                c.inspect_job(home_dir=fixture.home, job_id=request['job_id'])
        self.assertEqual(before, self.nodes(fixture))

    def test_initially_ready_held_actual_finalization_history_and_resume(self):
        self.exercise(held=True)

    def test_initially_ready_mapped_actual_finalization_history_and_resume(self):
        self.exercise(held=False)

    def test_unready_user_writing_mapped_actual_finalization_history_and_resume(self):
        self.exercise(held=False, ready=False)
