"""C4b.2a: read-only proof inside the real guarded transaction callback."""
import copy
from contextlib import ExitStack
import hashlib
import json
import os
from pathlib import Path
import unittest
from unittest import mock
from typing import Any

import test_user_store_prearm as prearm

c, b, m, e = prearm.c, prearm.b, prearm.m, prearm.e


class ActiveTransitionTests(unittest.TestCase):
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
    setUp = prearm.PrearmTests.setUp
    seed = prearm.PrearmTests.seed
    save = prearm.PrearmTests.save
    snapshot = prearm.PrearmTests.snapshot
    snapshot_nodes = prearm.PrearmTests.snapshot_nodes
    authorization = prearm.PrearmTests.authorization
    reviewed = prearm.PrearmTests.reviewed
    kwargs = prearm.PrearmTests.kwargs
    job = prearm.PrearmTests.job
    persist = prearm.PrearmTests.persist

    def arm(self, **options):
        self.job(**options)
        self.prearm_raw = self.persist()
        self.evidence = json.loads(self.prearm_raw)
        self.candidates = b._prepare_domain(self.original, self.sha, 'user',
            baseline=self.transition['baselines']['user'])['changes']

    def validate(self, active, *, external_mutation=False, **changes):
        self.assertTrue(callable(getattr(b, '_validate_active_domain', None)),
                        'read-only active-domain validator missing')
        kwargs = self.kwargs(action='apply')
        kwargs.update(original_raw=self.raw, destination='user', active_transaction=active)
        kwargs.update(changes)
        before = self.snapshot_nodes()
        with ExitStack() as stack:
            for obj, names in [(c, ('_ownership', '_mkdirs', '_exclusive', '_fsync_directory', '_persist_domain_prearm')),
                    (e, ('recover_transactions', 'writer_lock', '_checked_writer_lock',
                         '_posix_writer_lock', 'apply_file_transaction', '_apply_file_transaction',
                         '_apply_guarded_file_transaction', '_atomic_write_bytes'))]:
                for name in names:
                    stack.enter_context(mock.patch.object(obj, name,
                        side_effect=AssertionError('validator attempted write/lock/recovery: ' + name)))
            try:
                return b._validate_active_domain(**kwargs)
            finally:
                if not external_mutation:
                    self.assertEqual(before, self.snapshot_nodes())

    def run_core(self, callback):
        binding = self.evidence['lock_binding']
        with c._ownership(c._base(self.home)):
            with e._checked_writer_lock(Path(binding['path']),
                    expected_identity=(binding['device'], binding['inode'])):
                return e._apply_guarded_file_transaction(Path(binding['path']), self.candidates,
                    transaction_id=self.evidence['transaction_id'], transaction_store=self.store,
                    active_validator=callback)

    def test_real_active_callback_and_clean_public_boundary(self):
        self.arm(large=True, catalog=True)
        ready = (self.store / 'ready.json').read_bytes()
        observed = []
        def callback(active):
            self.assertTrue((active.transaction_dir / 'journal.json').is_file())
            advanced = copy.deepcopy(self.transition)
            advanced['completed'] = ['user']
            with self.assertRaises(ValueError):
                m._validate_transition(self.raw, self.sha, advanced, home_dir=self.home)
            result = self.validate(active)
            self.assertEqual((), result.completed)
            self.assertEqual('user', result.active_domain)
            self.assertEqual('not-granted', result.authorization)
            observed.append(result)
            return []  # The core callback consumes errors, not observations.
        self.run_core(callback)
        self.assertEqual(1, len(observed))
        self.assertFalse((self.store / '.transactions').exists())
        advanced = copy.deepcopy(self.transition)
        advanced['completed'] = ['user']
        self.assertEqual(('user',), m._validate_transition(self.raw, self.sha,
            advanced, home_dir=self.home).completed)
        self.assertEqual(ready, (self.store / 'ready.json').read_bytes())
        self.assertEqual(self.prearm_raw, (self.jobpath / 'domains/user/prepared.json').read_bytes())
        self.assertEqual('applying', json.loads((self.jobpath / 'job.json').read_bytes())['phase'])

    def test_late_foreign_pending_domain_during_receipt_reinventory_refuses(self):
        foreign = self.project / '.session-learning'
        (foreign / '.transactions').mkdir(parents=True)
        self.arm()
        original_tree = m._tree
        counts = {}
        journal = foreign / '.transactions/foreign/journal.json'
        def callback(active):
            def changing_tree(root):
                counts[root] = counts.get(root, 0) + 1
                if root == foreign and counts[root] == 2:
                    journal.parent.mkdir()
                    journal.write_bytes(e._json_bytes(dict(transaction_schema_version=1, files=[])))
                return original_tree(root)
            with mock.patch.object(m, '_tree', side_effect=changing_tree):
                self.validate(active, external_mutation=True)
            return []
        before = {path: path.read_bytes() if path.exists() else None for path in self.candidates}
        with self.assertRaises(ValueError):
            self.run_core(callback)
        self.assertEqual(2, counts[foreign])
        for path, raw in before.items():
            self.assertEqual(raw, path.read_bytes() if path.exists() else None)
        self.assertEqual(e._json_bytes(dict(transaction_schema_version=1, files=[])), journal.read_bytes())

    def test_late_normal_receipt_during_selected_reinventory_refuses(self):
        (self.store / 'receipts').mkdir(parents=True)
        self.arm()
        original_tree, original_destination = m._tree, m._destination
        count = 0
        destination_read = False
        path = self.store / 'receipts/operation.late.json'
        raw = e._json_bytes(dict(schema_version=1, operation_id='operation.late',
            manifest_fingerprint='1' * 64, resulting_ids=['evidence.synthetic']))
        def callback(active):
            def observe_destination(root, store, **kwargs):
                nonlocal destination_read
                result = original_destination(root, store, **kwargs)
                if store == self.store:
                    destination_read = True
                return result
            def changing_tree(root):
                nonlocal count
                if root == self.store and destination_read:
                    count += 1
                    if count == 1:
                        path.write_bytes(raw)
                return original_tree(root)
            with mock.patch.object(m, '_tree', side_effect=changing_tree), \
                    mock.patch.object(m, '_destination', side_effect=observe_destination):
                self.validate(active, external_mutation=True)
            return []
        with self.assertRaises(ValueError):
            self.run_core(callback)
        self.assertGreaterEqual(count, 1)
        self.assertEqual(raw, path.read_bytes())

    def test_fresh_authority_before_private_lookup_and_no_cached_grants(self):
        self.arm()
        def callback(active):
            for changes in ({'action': 'rollback'}, {'action': 'unknown'},
                    {'job_id': 'f' * 64}, {'home_dir': self.base},
                    {'approved_plan_file_sha256': 'BAD'},
                    {'authorization_file': self.jobpath / 'authorization.json'}):
                with self.subTest(changes=changes), mock.patch.object(c, '_read_forward_inputs',
                        side_effect=AssertionError('private lookup before external checks')):
                    with self.assertRaises(ValueError):
                        self.validate(active, **changes)
            for changes in ({'original_raw': self.raw + b' '}, {'destination': 'project'},
                    {'authority_inputs': object()}, {'prepared_evidence': self.evidence},
                    {'locked_root': e._LockedRoot(self.store, c._identity(self.store))}):
                with self.subTest(changes=changes), self.assertRaises((ValueError, TypeError)):
                    self.validate(active, **changes)
            result = self.validate(active)
            self.assertEqual('not-granted', result.authorization)
            saved = self.authfile.read_bytes()
            self.authfile.write_bytes(saved + b' ')
            try:
                with self.assertRaises(ValueError):
                    self.validate(active)
            finally:
                self.authfile.write_bytes(saved)
            # A newly constructed descriptor with identical facts is observable,
            # but neither that type nor a returned observation grants a new write.
            self.validate(e._ActiveFileTransaction(*active))
            return []
        self.run_core(callback)

    def test_descriptor_and_live_metadata_are_exact_not_type_authority(self):
        self.arm(catalog=True)
        observed = []
        def callback(active):
            observed.append(active)
            fields = dict(transaction_id='f' * 32, root=self.home,
                transaction_store=self.project, transaction_dir=active.transaction_dir.parent,
                journal_raw=active.journal_raw + b' ', changes=active.changes[:-1],
                target_identities=active.target_identities[:-1])
            for name, value in fields.items():
                with self.subTest(field=name), self.assertRaises(ValueError):
                    self.validate(active._replace(**{name: value}))
            # Pre-inode claims must not be replaced with current post-inodes.
            post = tuple((path, (path.stat().st_dev, path.stat().st_ino) if path.exists() else None)
                         for path, _ in active.target_identities)
            self.assertNotEqual(active.target_identities, post)
            with self.assertRaises(ValueError):
                self.validate(active._replace(target_identities=post))
            journal_path = active.transaction_dir / 'journal.json'
            for mutate in (
                    lambda value: value.update(transaction_schema_version=True),
                    lambda value: value.update(extra='unapproved'),
                    lambda value: value['files'].pop(),
                    lambda value: value['files'][0].update(path='wrong-target'),
                    lambda value: value['files'][0].update(existed=True, backup='0000.bak'),
                    lambda value: value['files'][-1].update(backup='9999.bak'),
                    lambda value: value['files'][-1].update(original_sha256='f' * 64),
                    lambda value: value['files'][-1].update(replacement_sha256='f' * 64)):
                changed = json.loads(active.journal_raw)
                mutate(changed)
                changed_raw = e._json_bytes(changed)
                journal_path.write_bytes(changed_raw)
                try:
                    # Agreement between caller descriptor and live journal is
                    # insufficient without independent persisted engine bytes.
                    with self.assertRaises(ValueError):
                        self.validate(active._replace(journal_raw=changed_raw))
                finally:
                    journal_path.write_bytes(active.journal_raw)
            children = sorted(active.transaction_dir.iterdir())
            self.assertTrue(any(path.suffix == '.bak' for path in children))
            for path in children:
                raw = path.read_bytes()
                path.write_bytes(raw + b' ')
                try:
                    with self.subTest(changed=path.name), self.assertRaises(ValueError):
                        self.validate(active)
                finally:
                    path.write_bytes(raw)
                moved = path.with_name(path.name + '.held')
                path.rename(moved)
                try:
                    with self.subTest(missing=path.name), self.assertRaises(ValueError):
                        self.validate(active)
                finally:
                    moved.rename(path)
            extra = active.transaction_dir / '9999.bak'
            extra.write_bytes(b'foreign')
            try:
                with self.assertRaises(ValueError):
                    self.validate(active)
            finally:
                extra.unlink()
            path = children[0]
            hardlink = self.base / 'metadata-hardlink'
            os.link(path, hardlink)
            try:
                with self.assertRaises(ValueError):
                    self.validate(active)
            finally:
                hardlink.unlink()
            moved = self.base / 'journal-moved'
            path.rename(moved)
            path.symlink_to(moved)
            try:
                with self.assertRaises((OSError, ValueError)):
                    self.validate(active)
            finally:
                path.unlink()
                moved.rename(path)
            path.chmod(0o644)
            try:
                with self.assertRaises(ValueError):
                    self.validate(active)
            finally:
                path.chmod(0o600)
            self.validate(active)
            return []
        self.run_core(callback)
        with self.assertRaises((OSError, ValueError)):
            self.validate(observed[0])  # Stale exact observation after cleanup.

    def test_full_candidates_targets_markers_context_and_sources_stay_guarded(self):
        self.arm(catalog=True)
        def callback(active):
            for path in self.candidates:
                if not path.exists():
                    continue
                saved = path.read_bytes()
                path.write_bytes(saved + b' ')
                try:
                    with self.subTest(path=path), self.assertRaises(ValueError):
                        self.validate(active)
                finally:
                    path.write_bytes(saved)
            for path in (next(self.sources.rglob('*.json')), self.project / 'CLAUDE.md'):
                saved = path.read_bytes() if path.exists() else None
                path.write_bytes((saved or b'') + b' ')
                try:
                    with self.assertRaises(ValueError):
                        self.validate(active)
                finally:
                    if saved is None:
                        path.unlink()
                    else:
                        path.write_bytes(saved)
            target = next(path for path, raw in active.changes if raw is not None)
            link = self.base / 'target-alias'
            os.link(target, link)
            try:
                with self.assertRaises(ValueError):
                    self.validate(active)
            finally:
                link.unlink()
            original = self.store / 'lessons'
            renamed = self.store / 'lessons-original'
            original.rename(renamed)
            original.symlink_to(renamed, target_is_directory=True)
            try:
                with self.assertRaises((OSError, ValueError)):
                    self.validate(active)
            finally:
                original.unlink()
                renamed.rename(original)
            self.validate(active)
            return []
        self.run_core(callback)

    def test_semantically_changed_prearm_repin_still_refuses(self):
        self.arm()
        def callback(active):
            path = self.jobpath / 'domains/user/prepared.json'
            summary = self.jobpath / 'job.json'
            original_summary = summary.read_bytes()
            for mutate in (
                    lambda value: value.update(owned_directories=[{'path': str(self.store)}]),
                    lambda value: value['expected_after']['inventory'].append(dict(path='extra', kind='directory')),
                    lambda value: value['expected_before']['journal'].update(target_identities=[]),
                    lambda value: value.update(transaction_id='f' * 32)):
                value = copy.deepcopy(self.evidence)
                mutate(value)
                changed = e._json_bytes(value)
                job = json.loads(original_summary)
                job['domains']['user']['prepared_sha256'] = hashlib.sha256(changed).hexdigest()
                path.write_bytes(changed)
                summary.write_bytes(e._json_bytes(job))
                try:
                    with self.assertRaises(ValueError):
                        self.validate(active)
                finally:
                    path.write_bytes(self.prearm_raw)
                    summary.write_bytes(original_summary)
            self.validate(active)
            return []
        self.run_core(callback)

    def test_original_empty_transaction_parent_is_retained_but_absent_one_is_removed(self):
        self.arm(ready=False)
        seen = []
        original_build = m._build_plan
        def callback(active):
            def inspecting_build(**kwargs):
                reader = kwargs['_tree_reader']
                root_inventory = reader(self.store)[0]
                parent_inventory = reader(self.store / '.transactions')[0]
                self.assertIn(dict(path='.transactions', kind='directory'), root_inventory)
                self.assertEqual([dict(path='.', kind='directory')], parent_inventory)
                seen.append('retained')
                return original_build(**kwargs)
            with mock.patch.object(m, '_build_plan', side_effect=inspecting_build):
                self.validate(active)
            return []
        self.run_core(callback)
        self.assertEqual(['retained'], seen)
        self.assertFalse((self.store / 'ready.json').exists())
        # A separate real job proves projection of an originally absent parent.
        self.history_arm('local', pending=False)
        self.assertNotIn('.transactions', [r['path'] for r in self.original['destinations']['user']['inventory']])
        def absent_callback(active):
            def inspecting_build(**kwargs):
                reader = kwargs['_tree_reader']
                self.assertNotIn('.transactions', [r['path'] for r in reader(self.store)[0]])
                self.assertEqual([dict(path='.', kind='absent')], reader(self.store / '.transactions')[0])
                return original_build(**kwargs)
            with mock.patch.object(m, '_build_plan', side_effect=inspecting_build):
                self.validate(active)
            return []
        self.run_core(absent_callback)

    def history_arm(self, authority='local', *, pending=True, evidence_only=False):
        current = prearm.fixtures.transitions.current_fixtures
        unfinalized = prearm.fixtures.transitions.pending_fixtures
        f: Any = unfinalized.UnfinalizedLinkTests() if pending else current.CurrentLinkTests()
        f.setUp()
        self.addCleanup(f.doCleanups)
        f.fixture(authority, confirmation=True)
        # Preserve a historical reference-only endpoint not in today's lesson.
        path = next((f.store / 'lessons').glob('*.json'))
        value = json.loads(path.read_bytes())
        value['provenance'] = value['provenance'][:1]
        path.write_bytes(e._json_bytes(value))
        lesson, evidence = f.seed()
        for folder, record in [('lessons', lesson), ('evidence', evidence)]:
            (f.sources / ('a' * 16) / folder / (record['id'] + '.json')).unlink()
            record['id'] += '.incoming'
            if folder == 'lessons':
                record['provenance'][0]['evidence_id'] += '.incoming'
            f.write('a' * 16, folder, record)
        self.base, self.home, self.project, self.sources = f.base, f.home, f.root, f.sources
        self.store = self.home / '.agents/learning/user'
        self.planfile = self.base / 'active-original.json'
        for name in ('lessons', 'evidence', 'cases', '.import-completions'):
            (self.store / name).mkdir(parents=True, exist_ok=True)
        roots = {'project': f.root} if authority == 'local' else {}
        plan = f.review_retained(f.build(project_roots=roots)) if pending else f.approve(f.build(project_roots=roots))
        for row in plan['records']:
            row['review'] = dict(disposition='general', reason='Explicit synthetic additions; retain all endpoints',
                targets=[dict(destination='user', id=row['record']['id'],
                              payload=copy.deepcopy(row['record']), publish_approved=False)])
            if evidence_only and row['record']['record_type'] != 'evidence':
                row['review'] = dict(disposition='hold', reason='Keep non-evidence input private', targets=[])
        self.assertTrue(m.validate_plan(plan, home_dir=self.home)['complete'])
        self.save(plan)
        self.raw = self.planfile.read_bytes()
        self.original = plan
        self.transition = dict(schema_version=1, kind='committed-prefix-v1', completed=[],
            baselines={name: b._capture_baseline(plan, name) for name in plan['destinations']})
        auth = self.authorization()
        self.prepared = c.prepare_job(plan_file=self.planfile,
            approved_plan_file_sha256=self.sha, authorization_file=self.authfile, home_dir=self.home)
        self.job_id = auth['job_id']
        self.jobpath = Path(self.prepared['job_file']).parent
        self.prearm_raw = self.persist()
        self.evidence = json.loads(self.prearm_raw)
        self.candidates = b._prepare_domain(plan, self.sha, 'user', baseline=self.transition['baselines']['user'])['changes']
        return f

    def test_current_and_unfinalized_source_equals_selected_destination_keep_all_pins(self):
        for pending in (False, True):
            with self.subTest(pending=pending):
                f = self.history_arm(pending=pending)
                def callback(active):
                    self.validate(active)
                    reference = next(link['reference_sources'][0] for link in self.original['historical_links']
                                     if link['reference_sources'])
                    paths = [f.store / reference['path'], f.store / 'receipts' / f.handoff.name,
                        f.handoff, f.root / '.session-learning/config.local.json',
                        f.sources / f.partition / 'staging/configuration-owner.json']
                    if pending:
                        paths.append(f.pending)
                    for path in paths:
                        self.assertTrue(path.is_file(), str(path))
                        saved = path.read_bytes()
                        path.write_bytes(saved + b' ')
                        try:
                            with self.subTest(path=path), self.assertRaises(ValueError):
                                self.validate(active)
                        finally:
                            path.write_bytes(saved)
                    self.validate(active)
                    return []
                self.run_core(callback)

    def test_foreign_source_only_journal_causes_only_own_rollback(self):
        f = self.history_arm('project', pending=False)
        self.assertNotIn(str(f.store), [domain['store'] for domain in self.original['destinations'].values()])
        foreign = f.store / '.transactions/foreign/journal.json'
        raw = e._json_bytes(dict(transaction_schema_version=1, files=[]))
        before = {path: path.read_bytes() if path.exists() else None for path in self.candidates}
        foreign_nodes = {}
        def callback(active):
            self.validate(active)
            foreign.parent.mkdir(parents=True)
            foreign.write_bytes(raw)
            foreign_nodes.update({path: (path.stat().st_dev, path.stat().st_ino, path.read_bytes())
                                  for path in f.store.rglob('*') if path.is_file()})
            self.validate(active)  # Must raise through the ACTUAL core rollback.
            return []
        with self.assertRaises(ValueError):
            self.run_core(callback)
        for path, content in before.items():
            self.assertEqual(content, path.read_bytes() if path.exists() else None)
        self.assertEqual(foreign_nodes, {path: (path.stat().st_dev, path.stat().st_ino, path.read_bytes())
                                      for path in f.store.rglob('*') if path.is_file()})
        self.assertEqual(raw, foreign.read_bytes())
        self.assertFalse((self.store / '.transactions').exists())

    def test_foreign_pending_domain_shared_blocker_labels_and_real_journal_rollback(self):
        for production_journal in (False, True):
            with self.subTest(production_journal=production_journal):
                self.setUp()
                foreign_store = self.project / '.session-learning'
                foreign_parent = foreign_store / '.transactions'
                foreign_parent.mkdir(parents=True)
                config = foreign_store / 'config.local.json'
                config.write_bytes(e._json_bytes(e.DEFAULT_CONFIG))
                self.arm()
                before = {path: path.read_bytes() if path.exists() else None for path in self.candidates}
                root_identity = c._identity(self.store)
                foreign_nodes = {}
                def callback(active):
                    self.validate(active)
                    if production_journal:
                        old = config.read_bytes()
                        atomic_write = e._atomic_write_bytes
                        def fail_restore(path, raw):
                            if path == config and raw == old:
                                raise OSError('isolated foreign fixture rollback interruption')
                            return atomic_write(path, raw)
                        def reject_foreign(_):
                            raise ValueError('isolated foreign fixture interrupted validation')
                        binding = json.loads((self.jobpath / 'job.json').read_bytes())['initial_directory_bindings']['canonical-lock:project']
                        with e._checked_writer_lock(self.project,
                                expected_identity=(binding['device'], binding['inode'])), \
                                mock.patch.object(e, '_atomic_write_bytes', side_effect=fail_restore):
                            with self.assertRaisesRegex(OSError, 'rollback incomplete'):
                                e._apply_guarded_file_transaction(self.project,
                                    {config: old + b' '}, transaction_store=foreign_store,
                                    transaction_id='b' * 32, active_validator=reject_foreign)
                        self.assertTrue((foreign_parent / ('b' * 32) / '0000.bak').is_file())
                    else:
                        (foreign_parent / 'foreign-journal-less').mkdir()
                    fresh = m.build_plan(home_dir=self.home, project_roots={'project': self.project})
                    for label in ('pending destination journal requires reviewed maintenance',
                                  'invalid or pending destination canonical layout'):
                        self.assertEqual(1, fresh['blockers'].count(label))
                    foreign_nodes.update({path.relative_to(foreign_store).as_posix():
                        (path.stat().st_dev, path.stat().st_ino, path.read_bytes() if path.is_file() else None)
                        for path in foreign_store.rglob('*')})
                    self.validate(active)
                    return []
                with self.assertRaises(ValueError):
                    self.run_core(callback)
                self.assertEqual(root_identity, c._identity(self.store))
                for path, raw in before.items():
                    self.assertEqual(raw, path.read_bytes() if path.exists() else None)
                self.assertEqual(foreign_nodes, {path.relative_to(foreign_store).as_posix():
                    (path.stat().st_dev, path.stat().st_ino, path.read_bytes() if path.is_file() else None)
                    for path in foreign_store.rglob('*')})

    def test_real_noop_candidates_stay_guarded_and_backup_indices_include_absent_rows(self):
        self.history_arm(pending=False, evidence_only=True)
        noop = [row for row in self.evidence['changes'] if row['before_sha256'] == row['after_sha256']]
        self.assertTrue(noop)
        def callback(active):
            self.assertLess(len(active.changes), len(self.candidates))
            self.validate(active)
            for row in noop:
                path = self.store / row['relative_to_confinement']
                saved = path.read_bytes() if path.exists() else None
                path.write_bytes((saved or b'') + b' ')
                try:
                    with self.assertRaises(ValueError):
                        self.validate(active)
                finally:
                    if saved is None:
                        path.unlink()
                    else:
                        path.write_bytes(saved)
            return []
        self.run_core(callback)
        self.setUp()
        self.arm(catalog=True)
        def gap_callback(active):
            entries = json.loads(active.journal_raw)['files']
            backups = [(i, row['backup']) for i, row in enumerate(entries) if row['existed']]
            self.assertTrue(backups)
            self.assertGreater(backups[0][0], 0)
            self.assertEqual([(i, f'{i:04d}.bak') for i, _ in backups], backups)
            self.validate(active)
            return []
        self.run_core(gap_callback)

    def test_replaced_original_root_and_source_directory_are_not_adopted(self):
        self.arm()
        def callback(active):
            for path in (self.store, self.sources):
                moved = path.with_name(path.name + '-preserved')
                path.rename(moved)
                path.mkdir()
                try:
                    with self.subTest(path=path), self.assertRaises((OSError, ValueError)):
                        self.validate(active)
                finally:
                    path.rmdir()
                    moved.rename(path)
            self.validate(active)
            return []
        self.run_core(callback)

    def test_foreign_pending_domain_in_retained_source_checkout_rolls_back_only_selected_user(self):
        f = self.history_arm('local', pending=True)
        foreign_store = f.root / '.session-learning'
        self.assertEqual(str(foreign_store), self.original['destinations']['project']['store'])
        foreign = foreign_store / '.transactions/foreign-from-same-checkout'
        before = {path: path.read_bytes() if path.exists() else None for path in self.candidates}
        foreign_nodes = {}
        def callback(active):
            self.validate(active)
            foreign.mkdir(parents=True)
            foreign_nodes.update({path: (path.stat().st_dev, path.stat().st_ino,
                path.read_bytes() if path.is_file() else None) for path in foreign_store.rglob('*')})
            self.validate(active)
            return []
        with self.assertRaises(ValueError):
            self.run_core(callback)
        for path, raw in before.items():
            self.assertEqual(raw, path.read_bytes() if path.exists() else None)
        self.assertEqual(foreign_nodes, {path: (path.stat().st_dev, path.stat().st_ino,
            path.read_bytes() if path.is_file() else None) for path in foreign_store.rglob('*')})


if __name__ == '__main__':
    unittest.main()
