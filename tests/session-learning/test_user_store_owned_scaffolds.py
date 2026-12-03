"""Cut i only: closed original facts and owned CLAIMS, never creation proof."""
import copy
from contextlib import ExitStack
import hashlib
import json
import os
from pathlib import Path
import stat
import unittest
from unittest import mock

import test_user_store_prearm as prearm
import test_user_store_transition_import as fixtures

c, b, m, e = prearm.c, prearm.b, prearm.m, prearm.e


class OwnedScaffoldTests(unittest.TestCase):
    base: Path
    home: Path
    store: Path
    project: Path
    sources: Path
    planfile: Path
    authfile: Path
    jobpath: Path
    job_id: str
    raw: bytes
    sha: str
    original: dict
    transition: dict
    prepared: dict
    setUp = fixtures.TransitionImportTests.setUp
    seed = fixtures.TransitionImportTests.seed
    save = fixtures.TransitionImportTests.save
    snapshot = fixtures.TransitionImportTests.snapshot
    snapshot_nodes = fixtures.TransitionImportTests.snapshot_nodes
    authorization = fixtures.TransitionImportTests.authorization
    reviewed = fixtures.TransitionImportTests.reviewed
    kwargs = fixtures.TransitionImportTests.kwargs
    job = prearm.PrearmTests.job
    persist = prearm.PrearmTests.persist

    def request(self, **changes):
        result = self.kwargs(action='apply')
        result.update(original_raw=self.raw, transition=self.transition, destination='user')
        result.update(changes)
        return result

    def readonly(self, call, *, pure=False):
        before = self.snapshot_nodes()
        with ExitStack() as stack:
            for obj, names in [(c, ('_mkdirs', '_exclusive', '_ownership', '_fsync_directory',
                                   '_write_prearm_files')),
                    (e, ('writer_lock', '_checked_writer_lock', '_posix_writer_lock',
                         '_atomic_write_bytes', 'init_user_store', 'apply_file_transaction',
                         '_apply_file_transaction', '_apply_guarded_file_transaction',
                         'recover_transactions'))]:
                for name in names:
                    if hasattr(obj, name):
                        stack.enter_context(mock.patch.object(obj, name,
                            side_effect=AssertionError('read-only boundary: ' + name)))
            if pure:
                for name in ('stat', 'lstat', 'exists', 'is_symlink', 'open', 'mkdir'):
                    stack.enter_context(mock.patch.object(Path, name,
                        side_effect=AssertionError('pure codec sampled filesystem: ' + name)))
                stack.enter_context(mock.patch.object(b, '_capture_baseline',
                    side_effect=AssertionError('pure codec captured live baseline')))
            result = call()
        self.assertEqual(before, self.snapshot_nodes())
        return result

    def capture(self, **changes):
        self.assertTrue(callable(getattr(c, '_capture_original_prearm', None)),
                        'original capture must run all freshness checks without requiring canonical parents')
        return c._capture_original_prearm(**self.request(**changes))

    def closure(self, plan, destination='user', prepared=None):
        self.assertTrue(callable(getattr(c, '_scaffold_paths', None)),
                        'effective outputs and original absence must determine minimal ancestor closure')
        if prepared is None:
            prepared = b._prepare_domain(plan, self.sha, destination,
                baseline=self.transition['baselines'][destination])
        return c._scaffold_paths(plan, self.prepared['job'], self.transition['baselines'],
                                 destination, prepared)

    def claims(self, paths):
        # Deliberately synthetic, NEVER evidence that a producer created anything.
        anchors = {}
        for row in self.prepared['job']['initial_directory_bindings'].values():
            path = row['path'] if row['existed'] else row['parent_path']
            pair = ((row['device'], row['inode']) if row['existed'] else
                    (row['parent_device'], row['parent_inode']))
            anchors[path] = pair
        result = []
        for index, path in enumerate(paths):
            parent = str(path.parent)
            device, inode = anchors[parent]
            row = dict(path=str(path), device=device, inode=10000000 + index,
                       parent_path=parent, parent_device=device, parent_inode=inode)
            result.append(row)
            anchors[str(path)] = (row['device'], row['inode'])
        return result

    def representation(self, plan, owned):
        prepared = b._prepare_domain(plan, self.sha, 'user',
            baseline=self.transition['baselines']['user'])
        files, _ = b._baseline_bytes(plan, 'user', self.transition['baselines']['user'])
        identities = []
        for path, after in sorted(prepared['changes'].items()):
            before = files.get(path.relative_to(self.store).as_posix())
            if before != after:
                info = path.stat() if before is not None else None
                identities.append(dict(relative_to_confinement=path.relative_to(self.store).as_posix(),
                    device=None if info is None else info.st_dev,
                    inode=None if info is None else info.st_ino))
        return c._evidence(plan, self.prepared['job'], self.transition['baselines'],
                           'user', 'a' * 32, identities, owned_directories=owned)

    def decode_closed(self, raw, plan, blobs):
        self.assertTrue(callable(getattr(c, '_derive_closed_prearm', None)),
                        'production empty codec and draft nonempty claims need one closed derivation')
        return c._derive_closed_prearm(raw, plan, self.prepared['job'],
                                      lambda ref: blobs[c._blob_reference(ref)])

    def test_original_all_baselines_and_raw_captured_before_first_mkdir(self):
        for root in (self.home, self.project):
            for name in ('AGENTS.md', 'CLAUDE.md'):
                (root / name).write_bytes(b'# retained fixture context\r\n')
        plan = self.job(existing=False)
        original = copy.deepcopy(self.transition)
        raw = self.raw
        seen, checked = [], []
        capture, read = b._capture_baseline, c._read_checked
        def observe(plan, name):
            seen.append(name)
            return capture(plan, name)
        def descriptor(path, *args, **kwargs):
            checked.append(Path(path))
            return read(path, *args, **kwargs)
        with mock.patch.object(b, '_capture_baseline', side_effect=observe), \
                mock.patch.object(c, '_read_checked', side_effect=descriptor):
            result = self.readonly(self.capture)
        self.assertEqual(set(plan['destinations']), set(seen))
        self.assertEqual(len(plan['destinations']), len(seen))
        self.assertEqual(raw, result.inputs.original_raw)
        self.assertEqual(original['baselines'], result.baselines)
        self.assertEqual(original, self.transition)
        self.assertEqual(raw, self.planfile.read_bytes())
        self.assertTrue(set(self.sources.rglob('*.json')) <= set(checked))
        self.assertTrue({root / name for root in (self.home, self.project)
                         for name in ('AGENTS.md', 'CLAUDE.md')} <= set(checked))
        self.assertTrue(set(result.prepared['changes']) <= set(checked))
        self.assertFalse(self.store.exists())
        self.assertFalse((self.project / '.session-learning').exists())
        result.baselines.clear()
        self.assertEqual(original, self.transition, 'observation must not retain caller maps')
        with mock.patch.object(c, '_write_prearm_files', side_effect=AssertionError('private writer')):
            with self.assertRaisesRegex(ValueError, 'scaffolding'):
                self.persist()

    def test_missing_partial_extra_baselines_refuse_before_capture_or_writer(self):
        self.job()
        cases = []
        for name in ('user', 'project'):
            broken = copy.deepcopy(self.transition)
            del broken['baselines'][name]
            cases.append(broken)
        broken = copy.deepcopy(self.transition)
        broken['baselines']['extra'] = copy.deepcopy(broken['baselines']['user'])
        cases.append(broken)
        broken = copy.deepcopy(self.transition)
        broken['baselines']['user']['files'] = []
        cases.append(broken)
        broken = copy.deepcopy(self.transition)
        broken['baselines']['project']['context'] = []
        cases.append(broken)
        for broken in cases:
            with self.subTest(broken=broken), mock.patch.object(b, '_capture_baseline',
                    side_effect=AssertionError('invalid closed input reached live capture')):
                self.readonly(lambda: self.assertRaises(ValueError, self.capture, transition=broken))

    def test_capture_reads_existing_preimages_and_retains_descriptor_identities(self):
        self.job(catalog=True)
        result = self.readonly(self.capture)
        self.assertTrue(any(row['inode'] is not None for row in result.identities))
        for row in result.identities:
            path = self.store / row['relative_to_confinement']
            if row['inode'] is not None:
                info = path.stat()
                self.assertEqual((info.st_dev, info.st_ino), (row['device'], row['inode']))
        source = next(self.sources.rglob('*.json'))
        source.write_bytes(source.read_bytes() + b' ')
        self.readonly(lambda: self.assertRaises(ValueError, self.capture))

    def test_exact_closure_codec_and_project_root_selection(self):
        plan = self.job(existing=False)
        prepared = {name: b._prepare_domain(plan, self.sha, name,
                    baseline=self.transition['baselines'][name]) for name in plan['destinations']}
        for name in ('user', 'project'):
            with self.subTest(destination=name):
                store = Path(plan['destinations'][name]['store'])
                expected = (store, *(store / p for p in ('.import-completions', 'cases', 'evidence', 'lessons')))
                paths = self.readonly(lambda: self.closure(plan, name, prepared[name]), pure=True)
                self.assertEqual(expected, paths)
                self.assertNotIn(store / '.transactions', paths)
                self.assertNotIn(self.project, paths)
        owned = self.claims(self.closure(plan, prepared=prepared['user']))
        value, blobs = self.readonly(lambda: self.representation(plan, owned), pure=True)
        decoded, baselines, derived_blobs = self.readonly(
            lambda: self.decode_closed(e._json_bytes(value), plan, blobs), pure=True)
        self.assertEqual(value, decoded)
        self.assertEqual(self.transition['baselines'], baselines)
        self.assertEqual(blobs, derived_blobs)
        self.assertEqual(plan['destinations']['user']['inventory'], value['expected_before']['inventory'])
        self.assertEqual(sorted(prepared['user']['inventory'].values(), key=lambda r: r['path']),
                         value['expected_after']['inventory'])
        self.assertEqual(self.prepared['job']['initial_directory_bindings'],
                         value['expected_after']['directory_bindings'])
        self.assertEqual(owned[0]['inode'], value['lock_binding']['inode'])
        with self.assertRaisesRegex(ValueError, 'original next domain'):
            c._evidence(plan, self.prepared['job'], self.transition['baselines'], 'project', 'a' * 32, [])

    def test_closure_uses_original_absence_not_current_appeared_directory(self):
        plan = self.job(existing=False)
        prepared = b._prepare_domain(plan, self.sha, 'user', baseline=self.transition['baselines']['user'])
        expected = self.closure(plan, prepared=prepared)
        (self.store / 'lessons').mkdir(parents=True)
        self.assertEqual(expected, self.readonly(lambda: self.closure(plan, prepared=prepared), pure=True))
        self.readonly(lambda: self.assertRaises(ValueError, self.capture))

    def test_ineffective_candidates_need_no_scaffolds_but_all_candidates_are_confined(self):
        plan = self.job()
        prepared = b._prepare_domain(plan, self.sha, 'user', baseline=self.transition['baselines']['user'])
        prepared['changes'] = {self.store / 'absent-parent/deleted': None,
                               self.store / 'ready.json': (self.store / 'ready.json').read_bytes(),
                               self.store / 'new-parent/file': b'new'}
        self.assertEqual((self.store / 'new-parent',),
                         self.readonly(lambda: self.closure(plan, prepared=prepared), pure=True))
        for bad in (self.home / 'escape', self.store / '.transactions/ID/journal.json',
                    self.store / '../escaped', self.store / 'ready.json/child',
                    self.project / 'AGENTS.md'):
            with self.subTest(bad=bad):
                broken = copy.deepcopy(prepared)
                broken['changes'][bad] = None
                self.readonly(lambda: self.assertRaises(ValueError, self.closure,
                    plan, prepared=broken), pure=True)

    def missing_parent_job(self):
        self.store.mkdir(parents=True)
        # Original C1 canonical root exists but no output subdirectory exists.
        return self.job(existing=False)

    def test_owned_rows_are_exact_typed_ordered_anchored_facts_not_live_proof(self):
        plan = self.missing_parent_job()
        paths = self.closure(plan)
        owned = self.claims(paths)
        value, blobs = self.readonly(lambda: self.representation(plan, owned), pure=True)
        self.readonly(lambda: self.decode_closed(e._json_bytes(value), plan, blobs), pure=True)
        cases = [owned + [owned[0]], list(reversed(owned)), owned[:-1]]
        for field, bad in [('device', True), ('inode', -1), ('parent_inode', True),
                           ('parent_device', -1), ('path', str(paths[0]) + '/.'),
                           ('path', 'relative'), ('path', str(self.project)),
                           ('parent_path', str(self.home)), ('parent_inode', 987654321)]:
            rows = copy.deepcopy(owned)
            rows[0][field] = bad
            cases.append(rows)
        rows = copy.deepcopy(owned)
        rows[0]['extra'] = None
        cases.append(rows)
        rows = copy.deepcopy(owned)
        rows[0]['inode'] = rows[0]['parent_inode']
        cases.append(rows)
        for rows in cases:
            with self.subTest(rows=rows):
                self.readonly(lambda: self.assertRaises(ValueError, self.representation, plan, rows), pure=True)
        self.assertFalse(any(path.exists() for path in paths))

    def test_nonempty_owned_records_remain_production_rejected(self):
        # Isolated FORGED owned claims with complete private closure. This is
        # deliberately not a producer, a committed proof, or positive lifecycle.
        plan = self.missing_parent_job()
        pins = copy.deepcopy(self.prepared['job']['initial_directory_bindings'])
        owned = self.claims(self.closure(plan))
        value, blobs = self.representation(plan, owned)
        raw = e._json_bytes(value)
        self.decode_closed(raw, plan, blobs)  # Ensure structural validity first.
        for row in owned:
            Path(row['path']).mkdir(mode=0o700)
        c._check_bindings(pins, c._locations(plan, self.home, self.sha, self.planfile, self.authfile))
        self.assertEqual(pins, self.prepared['job']['initial_directory_bindings'])
        (self.jobpath / 'blobs').mkdir(mode=0o700)
        (self.jobpath / 'domains').mkdir(mode=0o700)
        (self.jobpath / 'domains/user').mkdir(mode=0o700)
        for digest, content in blobs.items():
            path = self.jobpath / 'blobs' / digest
            path.write_bytes(content)
            path.chmod(0o600)
        preparedpath = self.jobpath / 'domains/user/prepared.json'
        preparedpath.write_bytes(raw)
        preparedpath.chmod(0o600)
        summary = copy.deepcopy(self.prepared['job'])
        summary['phase'], summary['sequence'] = 'applying', 1
        summary['domains']['user']['state'] = 'prepared'
        summary['domains']['user']['prepared_sha256'] = hashlib.sha256(raw).hexdigest()
        (self.jobpath / 'job.json').write_bytes(e._json_bytes(summary))
        # Explicitly close modes, nlinks, file sets and hashes: no earlier stale
        # hash or incomplete layout is allowed to masquerade as the owned gate.
        for directory, children in [(c._base(self.home), ['jobs']),
                (self.jobpath.parent, [self.job_id]),
                (self.jobpath, ['approved-plan.json', 'authorization.json', 'job.json', 'blobs', 'domains']),
                (self.jobpath / 'blobs', blobs), (self.jobpath / 'domains', ['user']),
                (self.jobpath / 'domains/user', ['prepared.json'])]:
            c._private_directory(directory, children)
        for path in self.jobpath.rglob('*'):
            if path.is_file():
                c._read(path, c._EVIDENCE_BYTES, private=True)
        self.assertEqual(summary['domains']['user']['prepared_sha256'], hashlib.sha256(preparedpath.read_bytes()).hexdigest())
        self.assertEqual(blobs, {path.name: path.read_bytes() for path in (self.jobpath / 'blobs').iterdir()})
        self.assertTrue(all(hashlib.sha256(content).hexdigest() == digest for digest, content in blobs.items()))
        # Gate must reject before the pure codec or any selected-tree projection.
        with mock.patch.object(c, '_derive_closed_prearm', side_effect=AssertionError('production gate bypassed')), \
                mock.patch.object(m, '_validate_transition_world', side_effect=AssertionError('selected projection')):
            calls = [lambda: c._decode_prearm(raw, plan, summary,
                        lambda ref: blobs[c._blob_reference(ref)]),
                     lambda: c._read_forward_inputs(home_dir=self.home, job_id=self.job_id),
                     lambda: b._verify_active_journal(**self.kwargs(action='apply'), original_raw=self.raw,
                        destination='user', active_transaction=object()),
                     lambda: b._validate_active_domain(**self.kwargs(action='apply'), original_raw=self.raw,
                        destination='user', active_transaction=object()),
                     lambda: m._validate_active_transition(self.raw, self.sha, **{
                        k: v for k, v in self.kwargs(action='apply').items()
                        if k != 'approved_plan_file_sha256'}, destination='user', active_transaction=object())]
            for call in calls:
                self.readonly(lambda: self.assertRaisesRegex(ValueError, 'creation provenance', call))

    def test_production_pipeline_uses_shared_capture_codec_writer_and_exact_17mib(self):
        self.job(large=True, catalog=True)
        self.assertTrue(callable(getattr(c, '_capture_original_prearm', None)), 'shared original capture missing')
        self.assertTrue(callable(getattr(c, '_derive_closed_prearm', None)), 'shared closed codec missing')
        self.assertTrue(callable(getattr(c, '_write_prearm_files', None)), 'shared private writer missing')
        before = self.snapshot_nodes()
        expected_candidates = b._prepare_domain(self.original, self.sha, 'user',
            baseline=self.transition['baselines']['user'])
        events = []
        sync, replace = os.fsync, os.replace
        def fsync(fd):
            events.append('file-fsync' if stat.S_ISREG(os.fstat(fd).st_mode) else 'directory-fsync')
            return sync(fd)
        def swap(source, target):
            events.append('replace')
            return replace(source, target)
        with mock.patch.object(c, '_capture_original_prearm', wraps=c._capture_original_prearm) as capture, \
                mock.patch.object(c, '_derive_closed_prearm', wraps=c._derive_closed_prearm) as codec, \
                mock.patch.object(c, '_write_prearm_files', wraps=c._write_prearm_files) as writer, \
                mock.patch.object(c.os, 'fsync', side_effect=fsync), \
                mock.patch.object(c.os, 'replace', side_effect=swap), \
                mock.patch.object(e, '_checked_writer_lock', side_effect=AssertionError('canonical lock')):
            raw = self.persist()
        self.assertEqual(2, capture.call_count)
        self.assertGreaterEqual(codec.call_count, 2)
        writer.assert_called_once()
        self.assertIn('file-fsync', events)
        self.assertIn('directory-fsync', events)
        self.assertEqual('directory-fsync', events[events.index('replace') + 1])
        self.assertEqual(17 * 1024 * 1024, len(self.raw))
        self.assertEqual(64 * 1024 * 1024, c.PLAN_BYTES)
        self.assertEqual(256, c.MAX_DOMAINS)
        observed = c._read_forward_inputs(home_dir=self.home, job_id=self.job_id)
        self.assertEqual(self.raw, observed[1])
        self.assertEqual(raw, observed[3])
        self.assertEqual(self.raw, (self.jobpath / 'approved-plan.json').read_bytes())
        value = json.loads(raw)
        self.assertEqual([], value['owned_directories'])
        self.assertEqual({'schema_version', 'job_id', 'approved_plan_file_sha256', 'destination',
            'import_id', 'transaction_id', 'confinement', 'lock_binding', 'baseline_revision',
            'expected_before', 'expected_after', 'changes', 'owned_directories'}, set(value))
        # Independent original-format expectations/journal/preimage/hash closure.
        original_files, _ = b._baseline_bytes(self.original, 'user', self.transition['baselines']['user'])
        rows, journal, identities = [], [], []
        for path, after in sorted(expected_candidates['changes'].items()):
            name = path.relative_to(self.store).as_posix()
            old = original_files.get(name)
            digest = lambda content: None if content is None else hashlib.sha256(content).hexdigest()
            reference = lambda content: None if content is None else 'blobs/' + digest(content)
            rows.append(dict(relative_to_confinement=name, before_sha256=digest(old), before_blob=reference(old),
                             after_sha256=digest(after), after_blob=reference(after)))
            if old != after:
                index = len(journal)
                journal.append(dict(path=name, existed=old is not None,
                    backup=None if old is None else f'{index:04d}.bak',
                    original_sha256=digest(old), replacement_sha256=digest(after)))
                node = before.get(path.relative_to(self.base).as_posix())
                identities.append(dict(relative_to_confinement=name, device=None if old is None else node[1],
                                       inode=None if old is None else node[2]))
        self.assertEqual(rows, value['changes'])
        self.assertEqual(identities, value['expected_before']['journal']['target_identities'])
        journalraw = e._json_bytes(dict(transaction_schema_version=1, files=journal))
        self.assertEqual(journalraw, (self.jobpath / value['expected_before']['journal']['journal_blob']).read_bytes())
        self.assertTrue(any(row['backup'] not in (None, '0000.bak') for row in journal))
        expected_blobs = {}
        def blob(content):
            digest = hashlib.sha256(content).hexdigest()
            expected_blobs[digest] = content
            return 'blobs/' + digest
        encoded = {}
        for name in sorted(self.transition['baselines']):
            baseline = self.transition['baselines'][name]
            files, context = b._baseline_bytes(self.original, name, baseline)
            def encoded_rows(values):
                return [dict(path=path, sha256=None if content is None else hashlib.sha256(content).hexdigest(),
                             blob=None if content is None else blob(content))
                        for path, content in sorted(values.items())]
            encoded[name] = dict(schema_version=1, destination=name,
                store=self.original['destinations'][name]['store'],
                files=encoded_rows(files), context=encoded_rows(context))
        for content in expected_candidates['changes'].values():
            if content is not None:
                blob(content)
        journal_ref = blob(journalraw)
        domain = self.original['destinations']['user']
        job = self.prepared['job']
        def expected_world(inventory, surfaces, state, completed):
            manifest = dict(schema_version=1, kind='domain-prearm-baselines-v1', job_id=self.job_id,
                approved_plan_file_sha256=self.sha, authorization_sha256=job['authorization_sha256'],
                home=str(self.home), completed=completed, baselines=encoded)
            revision = dict(schema_version=1, inventory_sha256=m._hash(inventory),
                context_sha256=m._hash(surfaces), domain_id=b._revision(domain)['domain_id'])
            return dict(inventory=inventory, context_surfaces=surfaces, domain_revision=revision,
                directory_bindings=job['initial_directory_bindings'], journal=dict(state=state,
                    transaction_id=value['transaction_id'], journal_blob=journal_ref, target_identities=identities),
                transition_blob=blob(e._json_bytes(manifest)))
        pin = job['initial_directory_bindings']['canonical-lock:user']
        expected_value = dict(schema_version=1, job_id=self.job_id, approved_plan_file_sha256=self.sha,
            destination='user', import_id=expected_candidates['marker']['import_id'],
            transaction_id=value['transaction_id'], confinement=str(self.store),
            lock_binding={key: pin[key] for key in ('path', 'device', 'inode')},
            baseline_revision=b._revision(domain),
            expected_before=expected_world(domain['inventory'], domain['context_surfaces'], 'absent', []),
            expected_after=expected_world(sorted(expected_candidates['inventory'].values(), key=lambda r: r['path']),
                expected_candidates['context_surfaces'], 'active', ['user']),
            changes=rows, owned_directories=[])
        self.assertEqual(e._json_bytes(expected_value), raw, 'old prepared bytes must stay exact')
        if job['initial_ready']['existed']:
            blob((self.store / 'ready.json').read_bytes())
        self.assertEqual(expected_blobs, {path.name: path.read_bytes() for path in (self.jobpath / 'blobs').iterdir()})
        for path in (self.jobpath / 'blobs').iterdir():
            self.assertEqual(path.name, hashlib.sha256(path.read_bytes()).hexdigest())
        for path in self.jobpath.rglob('*'):
            info = path.lstat()
            self.assertEqual(0o700 if path.is_dir() else 0o600, stat.S_IMODE(info.st_mode))
            if path.is_file():
                self.assertEqual(1, info.st_nlink)
        private = c._base(self.home).relative_to(self.base).as_posix()
        self.assertEqual({k: v for k, v in before.items() if not k.startswith(private)},
                         {k: v for k, v in self.snapshot_nodes().items() if not k.startswith(private)})
        before = self.snapshot_nodes()
        with mock.patch.object(c, '_write_prearm_files', side_effect=AssertionError('retry wrote')):
            self.assertEqual(raw, self.persist())
        self.assertEqual(before, self.snapshot_nodes())

    def test_no_effective_outputs_have_no_closure_even_for_absent_lock_root(self):
        plan = self.job(existing=False)
        prepared = b._prepare_domain(plan, self.sha, 'user', baseline=self.transition['baselines']['user'])
        prepared['changes'] = {self.store / 'missing/deleted': None}
        self.assertEqual((), self.readonly(lambda: self.closure(plan, prepared=prepared), pure=True))

    def test_original_role_collisions_and_unanchored_claims_are_not_repaired(self):
        plan = self.job(existing=False)
        prepared = b._prepare_domain(plan, self.sha, 'user', baseline=self.transition['baselines']['user'])
        job = self.prepared['job']
        cases = []
        for mutate in (
                lambda j: j['initial_directory_bindings']['canonical:user'].update(scaffolding=[]),
                lambda j: j['initial_directory_bindings']['canonical:user'].update(parent_inode=True),
                lambda j: j['initial_directory_bindings']['canonical:user'].update(parent_inode=123456789),
                lambda j: j['initial_directory_bindings']['canonical-lock:project'].update(path=str(self.home))):
            changed = copy.deepcopy(job)
            mutate(changed)
            cases.append(changed)
        for changed in cases:
            self.readonly(lambda: self.assertRaises(ValueError, c._scaffold_paths, plan,
                changed, self.transition['baselines'], 'user', prepared), pure=True)
        bad = copy.deepcopy(plan)
        bad['destinations']['project']['store'] = str(self.store / 'nested')
        bad['destinations']['project']['root'] = str(self.store)
        self.readonly(lambda: self.assertRaises(ValueError, c._scaffold_paths, bad,
            job, self.transition['baselines'], 'user', prepared), pure=True)

    def test_existing_root_missing_parent_still_refuses_before_private_writer(self):
        self.missing_parent_job()
        self.assertTrue(callable(getattr(c, '_write_prearm_files', None)),
                        'owning wrapper must retain missing-parent refusal before shared writer')
        with mock.patch.object(c, '_write_prearm_files', side_effect=AssertionError('private write')):
            self.readonly(lambda: self.assertRaises((ValueError, OSError), self.persist))

    def test_forward_rollback_rejected_before_lookup_old_c1_rollback_unchanged(self):
        self.job(actions=['apply', 'resume', 'rollback'])
        self.assertEqual('rollback', c._revalidate_job_authority(**self.kwargs(action='rollback')).action)
        with mock.patch.object(c, '_read_forward_inputs', side_effect=AssertionError('early private lookup')):
            for call in (self.capture, self.persist):
                with self.assertRaisesRegex(ValueError, 'forward'):
                    call(action='rollback')
