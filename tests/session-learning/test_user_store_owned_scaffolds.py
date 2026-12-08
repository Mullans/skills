"""C4b.2b.ii: directory-only creator, held prearm and read-only owned worlds.

Synthetic active representations below are NOT actual guarded-core callbacks.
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

    def test_stage_ii_owned_claims_are_inspectable_but_never_creation_permission(self):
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
        # Atomic stage-ii contract replaces the stage-i unconditional codec
        # gate: closed claims are inspectable, but mismatched physical claims
        # fail BEFORE projection and even matching ARMED facts NEVER authorize
        # a new owning controller. Public C1 stays prepared-only.
        self.assertEqual(value, c._decode_prearm(raw, plan, summary,
            lambda ref: blobs[c._blob_reference(ref)])[0])
        self.assertEqual(raw, c._read_forward_inputs(home_dir=self.home, job_id=self.job_id)[3])
        self.readonly(lambda: self.assertRaises(ValueError, c.inspect_job,
                                              home_dir=self.home, job_id=self.job_id))
        with mock.patch.object(c, '_ownership', side_effect=AssertionError('ARMED acquired ownership')), \
                mock.patch.object(e, '_checked_writer_lock', side_effect=AssertionError('ARMED locked canonical')):
            with self.assertRaises(ValueError):
                with self.owned():
                    self.fail('forged ARMED authorized creator')
        with mock.patch.object(m, '_validate_transition_world', side_effect=AssertionError('selected projection')):
            calls = [lambda: b._verify_active_journal(**self.kwargs(action='apply'), original_raw=self.raw,
                        destination='user', active_transaction=object()),
                     lambda: b._validate_active_domain(**self.kwargs(action='apply'), original_raw=self.raw,
                        destination='user', active_transaction=object()),
                     lambda: m._validate_active_transition(self.raw, self.sha, **{
                        k: v for k, v in self.kwargs(action='apply').items()
                        if k != 'approved_plan_file_sha256'}, destination='user', active_transaction=object())]
            for call in calls:
                self.readonly(lambda: self.assertRaisesRegex(ValueError, 'owned directory', call))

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

    def owned(self, **changes):
        self.assertTrue(callable(getattr(c, '_owned_domain_prearm', None)),
                        'exclusive ownership-held prearm controller missing')
        return c._owned_domain_prearm(**self.request(**changes))

    @contextmanager
    def no_publication(self):
        with ExitStack() as stack:
            for name in ('writer_lock', '_atomic_write_bytes', 'init_user_store',
                         'apply_file_transaction', '_apply_file_transaction',
                         '_apply_guarded_file_transaction', 'recover_transactions'):
                stack.enter_context(mock.patch.object(e, name,
                    side_effect=AssertionError('no payload/core/recovery: ' + name)))
            yield

    def test_absent_user_actual_inode_chain_and_held_fd_order(self):
        plan = self.job(existing=False)
        expected = self.closure(plan)
        original = copy.deepcopy(self.transition)
        events, live, descriptors = [], set(), []
        ownership, posix = c._ownership, e._posix_writer_lock
        mkdir, capture, writer, forward = Path.mkdir, b._capture_baseline, c._write_prearm_files, c._read_forward_inputs
        @contextmanager
        def private(base):
            with ownership(base):
                live.add('private')
                try:
                    yield
                finally:
                    live.remove('private')
        @contextmanager
        def canonical(root, deadline):
            self.assertEqual({'private'}, live)
            self.assertTrue(self.store.is_dir())
            self.assertFalse((self.store / 'lessons').exists())
            with posix(root, deadline) as fd:
                descriptors.append(fd)
                self.assertEqual(c._identity(root), (os.fstat(fd).st_dev, os.fstat(fd).st_ino))
                live.add('canonical')
                try:
                    yield fd
                finally:
                    live.remove('canonical')
        def make(path, *args, **kwargs):
            if path in expected:
                self.assertEqual({'private'} if path == self.store else {'private', 'canonical'}, live)
                events.append(path)
            return mkdir(path, *args, **kwargs)
        def baseline(*args):
            self.assertFalse(events, 'original capture after first canonical mkdir')
            return capture(*args)
        def persist(**kwargs):
            self.assertEqual({'private', 'canonical'}, live)
            self.assertEqual(list(expected), events)
            return writer(**kwargs)
        def readback(**kwargs):
            if events:
                self.assertEqual({'private', 'canonical'}, live)
            return forward(**kwargs)
        with self.no_publication(), mock.patch.object(c, '_ownership', side_effect=private), \
                mock.patch.object(e, '_posix_writer_lock', side_effect=canonical), \
                mock.patch.object(Path, 'mkdir', new=make), \
                mock.patch.object(b, '_capture_baseline', side_effect=baseline), \
                mock.patch.object(c, '_write_prearm_files', side_effect=persist), \
                mock.patch.object(c, '_read_forward_inputs', side_effect=readback):
            with self.owned() as raw:
                self.assertEqual({'private', 'canonical'}, live)
                value = json.loads(raw)
                self.assertEqual(raw, (self.jobpath / 'domains/user/prepared.json').read_bytes())
                self.assertEqual(self.raw, self.planfile.read_bytes())
                self.assertEqual(original, self.transition)
                self.assertEqual(list(map(str, expected)), [row['path'] for row in value['owned_directories']])
                for row in value['owned_directories']:
                    path = Path(row['path'])
                    self.assertEqual(0o700, stat.S_IMODE(path.lstat().st_mode))
                    self.assertEqual((row['device'], row['inode']), c._identity(path))
                    self.assertEqual((row['parent_device'], row['parent_inode']), c._identity(path.parent))
                    self.assertEqual([], list(path.glob('*.json')))
                c._check_owned_bindings(self.prepared['job']['initial_directory_bindings'],
                    c._locations(plan, self.home, self.sha, self.planfile, self.authfile),
                    plan, self.transition['baselines'], 'user', value['owned_directories'])
        self.assertEqual(set(), live)
        for fd in descriptors:
            with self.assertRaises(OSError):
                os.fstat(fd)
        with c._ownership(c._base(self.home)), e._checked_writer_lock(self.store,
                expected_identity=c._identity(self.store), timeout_seconds=0.1):
            pass
        self.assertFalse((self.store / 'ready.json').exists())
        self.assertFalse((self.store / '.transactions').exists())
        before = self.snapshot_nodes()
        with self.assertRaises(ValueError):
            with self.owned():
                self.fail('ARMED must not reconstruct ownership')
        self.assertEqual(before, self.snapshot_nodes())

    def test_owned_body_exception_retains_evidence_and_releases_contexts(self):
        self.job(existing=False)
        raw = b''
        with self.no_publication(), self.assertRaisesRegex(RuntimeError, 'body fault'):
            with self.owned() as raw:
                raise RuntimeError('body fault')
        self.assertEqual(raw, c._read_forward_inputs(home_dir=self.home, job_id=self.job_id)[3])
        with c._ownership(c._base(self.home)), e._checked_writer_lock(self.store,
                expected_identity=c._identity(self.store), timeout_seconds=0.1):
            pass
        self.assertFalse((self.store / 'ready.json').exists())

    def test_owned_prewrite_never_hides_foreign_files_directories_or_journals(self):
        for name in ('foreign', 'lessons/foreign', '.transactions/foreign/journal.json'):
            with self.subTest(name=name):
                # New synthetic fixture for every fault; no cleanup/recovery of an interrupted job.
                self.setUp()
                self.job(existing=False)
                lock = e._checked_writer_lock
                @contextmanager
                def changed(*args, **kwargs):
                    with lock(*args, **kwargs) as held:
                        path = self.store / name
                        path.parent.mkdir(parents=True, exist_ok=True)
                        if name.endswith('json'):
                            path.write_bytes(b'foreign')
                        else:
                            path.mkdir()
                        yield held
                with self.no_publication(), mock.patch.object(e, '_checked_writer_lock', side_effect=changed), \
                        mock.patch.object(c, '_write_prearm_files', side_effect=AssertionError('private write')):
                    with self.assertRaises(ValueError):
                        with self.owned():
                            self.fail('foreign world accepted')
                self.assertTrue((self.store / name).exists())
                self.assertFalse((self.jobpath / 'domains').exists())

    def test_owned_exact_17mib_and_all_original_baselines(self):
        self.job(existing=False, large=True)
        original = copy.deepcopy(self.transition)
        with self.no_publication(), self.owned() as raw:
            observed = c._read_forward_inputs(home_dir=self.home, job_id=self.job_id)
            self.assertEqual((self.raw, raw), (observed[1], observed[3]))
            value = json.loads(raw)
            _, baselines, _ = c._decode_prearm(raw, self.original, json.loads(observed[0]),
                lambda ref: (self.jobpath / ref).read_bytes())
            self.assertEqual(original['baselines'], baselines)
            self.assertEqual(13, len(value))
        self.assertEqual(17 * 1024 * 1024, len(self.raw))
        self.assertEqual(64 * 1024 * 1024, c.PLAN_BYTES)
        self.assertEqual(256, c.MAX_DOMAINS)
        self.assertEqual(self.raw, self.planfile.read_bytes())

    def test_owned_invalid_inputs_and_unclaimed_entry_refuse_without_effects(self):
        self.job(existing=False)
        bad = copy.deepcopy(self.transition)
        del bad['baselines']['project']
        extra = copy.deepcopy(self.transition)
        extra['baselines']['extra'] = extra['baselines']['user']
        prefix = copy.deepcopy(self.transition)
        prefix['completed'] = ['user']
        for changes in ({'transition': bad}, {'transition': extra}, {'transition': prefix},
                        {'action': 'rollback'}, {'job_id': '0' * 64},
                        {'approved_plan_file_sha256': '0' * 64}, {'original_raw': self.raw + b' '}):
            with self.subTest(changes=list(changes)), self.no_publication():
                before = self.snapshot_nodes()
                with mock.patch.object(c, '_ownership', side_effect=AssertionError('early private ownership')):
                    with self.assertRaises(ValueError):
                        with self.owned(**changes):
                            self.fail('invalid request accepted')
                self.assertEqual(before, self.snapshot_nodes())
        self.store.mkdir(mode=0o700)
        before = self.snapshot_nodes()
        with self.assertRaises(ValueError):
            with self.owned():
                self.fail('unclaimed empty root adopted')
        self.assertEqual(before, self.snapshot_nodes())

    def test_owned_zero_targets_refuse_before_lock_or_private_write(self):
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
        with mock.patch.object(c, '_ownership', side_effect=AssertionError('zero target private ownership')), \
                mock.patch.object(e, '_checked_writer_lock', side_effect=AssertionError('zero target canonical lock')):
            with self.assertRaisesRegex(ValueError, 'verified-no-write'):
                with self.owned():
                    self.fail('zero targets armed')
        self.assertEqual(before, self.snapshot_nodes())

    def test_each_mkdir_and_memory_record_fault_preserves_state_and_refuses_retry(self):
        for index in range(5):
            for moment in ('before-mkdir', 'after-mkdir-before-record', 'after-record-before-sync', 'after-sync'):
                with self.subTest(index=index, moment=moment):
                    self.setUp()
                    plan = self.job(existing=False)
                    required = self.closure(plan)
                    target = required[index]
                    mkdir, sync = Path.mkdir, c._fsync_directory
                    def make(path, *args, **kwargs):
                        if path == target and moment == 'before-mkdir':
                            raise RuntimeError('mkdir fault')
                        result = mkdir(path, *args, **kwargs)
                        if path == target and moment == 'after-mkdir-before-record':
                            raise RuntimeError('mkdir fault')
                        return result
                    def fsync(path):
                        if path == target and moment == 'after-record-before-sync':
                            raise RuntimeError('mkdir fault')
                        result = sync(path)
                        if path == target and moment == 'after-sync':
                            raise RuntimeError('mkdir fault')
                        return result
                    with self.no_publication(), mock.patch.object(Path, 'mkdir', new=make), \
                            mock.patch.object(c, '_fsync_directory', side_effect=fsync):
                        with self.assertRaisesRegex(RuntimeError, 'mkdir fault'):
                            with self.owned():
                                self.fail('fault did not fire')
                    self.assertFalse((self.jobpath / 'domains').exists())
                    self.assertFalse((self.jobpath / 'blobs').exists())
                    self.assertFalse((self.store / 'ready.json').exists())
                    before = self.snapshot_nodes()
                    # A failure before the VERY FIRST mkdir leaves pristine C1;
                    # all other cuts leave unexplained directories and refuse.
                    if index == 0 and moment == 'before-mkdir':
                        with self.owned():
                            pass
                    else:
                        with self.assertRaises((ValueError, OSError)):
                            with self.owned():
                                self.fail('partial scaffold adopted')
                        self.assertEqual(before, self.snapshot_nodes())
                    with c._ownership(c._base(self.home)):
                        if self.store.exists():
                            with e._checked_writer_lock(self.store,
                                    expected_identity=c._identity(self.store), timeout_seconds=0.1):
                                pass

    def test_collision_during_exclusive_mkdir_never_adopts_or_deletes(self):
        for foreign_bytes in (False, True):
            self.setUp()
            plan = self.job(existing=False)
            target = self.closure(plan)[1]
            mkdir = Path.mkdir
            def collision(path, *args, **kwargs):
                if path == target:
                    mkdir(path, mode=0o700)
                    if foreign_bytes:
                        (path / 'foreign').write_bytes(b'foreign')
                return mkdir(path, *args, **kwargs)
            with mock.patch.object(Path, 'mkdir', new=collision), self.no_publication():
                with self.assertRaisesRegex(ValueError, 'collision'):
                    with self.owned():
                        self.fail('collision adopted')
            before = self.snapshot_nodes()
            with self.assertRaises(ValueError):
                with self.owned():
                    self.fail('collision adopted on retry')
            self.assertEqual(before, self.snapshot_nodes())
            self.assertTrue(target.is_dir())
            if foreign_bytes:
                self.assertEqual(b'foreign', (target / 'foreign').read_bytes())

    def test_each_private_evidence_write_and_readback_fault_fails_closed(self):
        plan = self.job(existing=False)
        _, blobs = self.representation(plan, self.claims(self.closure(plan)))
        targets = list(range(len(blobs))) + ['domains/user/prepared.json', '.job.json.prearming', 'readback']
        for target in targets:
            for moment in ('before', 'after'):
                with self.subTest(target=target, moment=moment):
                    self.setUp()
                    plan = self.job(existing=False)
                    _, current_blobs = self.representation(plan, self.claims(self.closure(plan)))
                    relative = ('blobs/' + sorted(current_blobs)[target]) if isinstance(target, int) else str(target)
                    exclusive, reader = c._exclusive, c._read_forward_inputs
                    armed = False
                    def write(path, raw):
                        nonlocal armed
                        if path == self.jobpath / relative and moment == 'before':
                            raise RuntimeError('private fault')
                        result = exclusive(path, raw)
                        if path == self.jobpath / relative:
                            raise RuntimeError('private fault')
                        if path.name == '.job.json.prearming':
                            armed = True
                        return result
                    def read(**kwargs):
                        if relative == 'readback' and armed and moment == 'before':
                            raise RuntimeError('private fault')
                        result = reader(**kwargs)
                        if relative == 'readback' and armed:
                            raise RuntimeError('private fault')
                        return result
                    with self.no_publication(), mock.patch.object(c, '_exclusive', side_effect=write), \
                            mock.patch.object(c, '_read_forward_inputs', side_effect=read):
                        with self.assertRaisesRegex(RuntimeError, 'private fault'):
                            with self.owned():
                                self.fail('private fault did not fire')
                    before = self.snapshot_nodes()
                    with self.assertRaises((ValueError, OSError)):
                        with self.owned():
                            self.fail('partial/ARMED retry adopted')
                    self.assertEqual(before, self.snapshot_nodes())
                    self.assertFalse((self.store / 'ready.json').exists())
                    self.assertFalse((self.store / '.transactions').exists())
                    self.assertFalse(any(self.store.rglob('*.json')))
                    with c._ownership(c._base(self.home)), e._checked_writer_lock(self.store,
                            expected_identity=c._identity(self.store), timeout_seconds=0.1):
                        pass

    def test_under_lock_and_final_readback_mutations_are_not_masked(self):
        for moment in ('under-lock', 'after-readback'):
            for mutation in ('source', 'context', 'auth', 'owned-inode', 'unowned-directory', 'foreign-project-journal'):
                with self.subTest(moment=moment, mutation=mutation):
                    self.setUp()
                    self.job(existing=False)
                    lock, writer = e._checked_writer_lock, c._write_prearm_files
                    def mutate():
                        if mutation == 'source':
                            path = next(self.sources.rglob('*.json'))
                            path.write_bytes(path.read_bytes() + b' ')
                        elif mutation == 'context':
                            (self.home / 'AGENTS.md').write_bytes(b'changed context')
                        elif mutation == 'auth':
                            self.authfile.write_bytes(self.authfile.read_bytes() + b' ')
                        elif mutation == 'owned-inode':
                            path = self.store if moment == 'under-lock' else self.store / 'lessons'
                            path.rename(path.with_name(path.name + '-replaced'))
                            path.mkdir(mode=0o700)
                        elif mutation == 'unowned-directory':
                            (self.store / 'foreign').mkdir()
                        else:
                            path = self.project / '.session-learning/.transactions/foreign'
                            path.mkdir(parents=True)
                            (path / 'journal.json').write_bytes(b'foreign')
                    @contextmanager
                    def acquire(*args, **kwargs):
                        with lock(*args, **kwargs) as held:
                            if moment == 'under-lock':
                                mutate()
                            yield held
                    def persist(**kwargs):
                        raw = writer(**kwargs)
                        if moment == 'after-readback':
                            mutate()
                        return raw
                    with self.no_publication(), mock.patch.object(e, '_checked_writer_lock', side_effect=acquire), \
                            mock.patch.object(c, '_write_prearm_files', side_effect=persist):
                        with self.assertRaises((ValueError, OSError)):
                            with self.owned():
                                self.fail('mutated world accepted')
                    self.assertFalse((self.store / 'ready.json').exists())

    def test_owned_positive_view_is_private_and_repeated_receipt_acquisition_is_real(self):
        self.job(existing=False)
        tree = m._tree
        count = 0
        def acquire(root):
            nonlocal count
            if root == self.store and self.store.exists():
                count += 1
                if count == 2:
                    (self.store / 'extra').mkdir()
            return tree(root)
        with self.no_publication(), mock.patch.object(m, '_tree', side_effect=acquire), \
                mock.patch.object(c, '_write_prearm_files', side_effect=AssertionError('private write')):
            with self.assertRaises(ValueError):
                with self.owned():
                    self.fail('reinventoried foreign node hidden')
        self.assertGreaterEqual(count, 2)
        self.assertTrue((self.store / 'extra').is_dir())
        self.setUp()
        self.job(existing=False)
        with self.owned():
            with self.assertRaises(ValueError):
                m._validate_transition(self.raw, self.sha, self.transition, home_dir=self.home)
            with self.assertRaises(ValueError):
                c.inspect_job(home_dir=self.home, job_id=self.job_id)

    def test_external_original_and_raw_validation_precede_private_lookup(self):
        self.job(existing=False)
        for kind in ('changed-apply', 'missing-apply', 'raw-digest', 'symlink', 'directory', 'fifo'):
            with self.subTest(kind=kind):
                self.setUp()
                self.job(existing=False)
                changes = {}
                if kind == 'raw-digest':
                    changes['original_raw'] = self.raw + b' '
                else:
                    self.planfile.unlink()
                    if kind == 'changed-apply':
                        self.planfile.write_bytes(self.raw + b' ')
                    elif kind == 'symlink':
                        other = self.base / 'same-plan-bytes'
                        other.write_bytes(self.raw)
                        self.planfile.symlink_to(other)
                    elif kind == 'directory':
                        self.planfile.mkdir()
                    elif kind == 'fifo':
                        os.mkfifo(self.planfile)
                before = self.snapshot_nodes() if kind != 'fifo' else None
                with mock.patch.object(c, '_read_prepared_inputs',
                        side_effect=AssertionError('invalid original reached private lookup')):
                    with self.assertRaises((ValueError, OSError)):
                        with self.owned(**changes):
                            self.fail('invalid original accepted')
                if before is not None:
                    self.assertEqual(before, self.snapshot_nodes())

    def test_original_anchor_readability_checked_before_first_mkdir(self):
        self.job(existing=False)
        capture = c._capture_original_prearm
        count = 0
        parent = self.store.parent
        mode = stat.S_IMODE(parent.stat().st_mode)
        def captured(**kwargs):
            nonlocal count
            value = capture(**kwargs)
            count += 1
            if count == 2:
                parent.chmod(0o300)  # writable/searchable but unreadable
            return value
        try:
            with mock.patch.object(c, '_capture_original_prearm', side_effect=captured):
                with self.assertRaises((ValueError, OSError)):
                    with self.owned():
                        self.fail('unreadable creation anchor accepted')
            self.assertFalse(self.store.exists(), 'unreadable parent must reject BEFORE mkdir')
        finally:
            parent.chmod(mode)

    def synthetic_active_fixture(self):
        """HAND-BUILT unit world, NOT a core callback or publisher integration.

        Production controller writes only directories/private evidence. These
        fixture-only files model an active engine world for read-only B/M tests.
        No core, importer, initializer, recovery, or progress API is invoked.
        """
        plan = self.job(existing=False)
        with self.no_publication(), self.owned() as raw:
            evidence = json.loads(raw)
        root = Path(evidence['confinement'])
        effective, identities = [], []
        def blob(reference):
            return None if reference is None else (self.jobpath / reference).read_bytes()
        for row in evidence['changes']:
            path = root / row['relative_to_confinement']
            after = blob(row['after_blob'])
            if after is not None:
                path.write_bytes(after)
            if row['before_sha256'] != row['after_sha256']:
                effective.append((path, after))
        for row in evidence['expected_before']['journal']['target_identities']:
            pair = None if row['device'] is None else (row['device'], row['inode'])
            identities.append((root / row['relative_to_confinement'], pair))
        txndir = self.store / '.transactions' / evidence['transaction_id']
        txndir.mkdir(parents=True, mode=0o700)
        txndir.parent.chmod(0o700)
        journal = blob(evidence['expected_after']['journal']['journal_blob'])
        journalpath = txndir / 'journal.json'
        journalpath.write_bytes(journal)
        journalpath.chmod(0o600)
        active = e._ActiveFileTransaction(evidence['transaction_id'], root, self.store,
                                         txndir, journal, tuple(effective), tuple(identities))
        return plan, evidence, active

    def test_bm_owned_active_representation_keeps_payload_parents_without_core(self):
        plan, evidence, active = self.synthetic_active_fixture()
        facts = dict(self.kwargs(action='apply'), original_raw=self.raw,
                     destination='user', active_transaction=active)
        with self.no_publication():
            result = b._verify_active_journal(**facts)
            self.assertEqual(evidence, result[1])
            seen = []
            world = m._validate_transition_world
            def observe(*args, **kwargs):
                reader = kwargs['_tree_reader']
                def read(root):
                    value = reader(root)
                    if root == self.store:
                        seen.append(value[0])
                        for row in evidence['owned_directories']:
                            path = Path(row['path'])
                            name = '.' if path == self.store else path.relative_to(self.store).as_posix()
                            self.assertIn(dict(path=name, kind='directory'), value[0])
                        self.assertFalse(any(row['path'].startswith('.transactions') for row in value[0]))
                    return value
                kwargs['_tree_reader'] = read
                return world(*args, **kwargs)
            with mock.patch.object(m, '_validate_transition_world', side_effect=observe):
                observed = b._validate_active_domain(**facts)
            self.assertEqual('not-granted', observed.authorization)
            self.assertTrue(seen)
            with self.assertRaises(ValueError):
                m._validate_transition(self.raw, self.sha, self.transition, home_dir=self.home)
        self.assertFalse((self.store / 'ready.json').exists())

    def test_bm_owned_active_rechecks_all_original_and_owned_pins_before_and_after(self):
        cases = [('before', name) for name in
                 ('owned', 'existing-source', 'original-parent', 'foreign-journal', 'source-hardlink')]
        cases += [('after-physical', name) for name in
                  ('owned', 'existing-source', 'original-parent', 'foreign-journal')]
        for moment, mutation in cases:
            with self.subTest(moment=moment, mutation=mutation):
                self.setUp()
                plan, evidence, active = self.synthetic_active_fixture()
                facts = dict(self.kwargs(action='apply'), original_raw=self.raw,
                             destination='user', active_transaction=active)
                def mutate():
                    if mutation in ('owned', 'existing-source', 'original-parent'):
                        path = {'owned': self.store / 'lessons', 'existing-source': self.sources,
                                'original-parent': self.store.parent}[mutation]
                        path.rename(path.with_name(path.name + '-old'))
                        path.mkdir(mode=0o700)
                    elif mutation == 'foreign-journal':
                        path = self.store / '.transactions/foreign'
                        path.mkdir()
                        (path / 'journal.json').write_bytes(b'foreign')
                    else:
                        path = next(self.sources.rglob('*.json'))
                        os.link(path, self.base / 'source-hardlink')
                physical = b._physical_transition_inputs
                def changing(*args):
                    result = physical(*args)
                    mutate()
                    return result
                if moment == 'before':
                    mutate()
                with self.no_publication(), ExitStack() as stack:
                    if moment == 'after-physical':
                        stack.enter_context(mock.patch.object(b, '_physical_transition_inputs', side_effect=changing))
                    # Both direct B and M paths must reject these fresh worlds.
                    for call in (b._verify_active_journal, b._validate_active_domain):
                        with self.assertRaises((ValueError, OSError)):
                            call(**facts)

    def test_final_readback_is_exact_own_prearm_not_another_closed_claim(self):
        self.job(existing=False)
        writer = c._write_prearm_files
        def substituted(**kwargs):
            raw = writer(**kwargs)
            value = json.loads(raw)
            value['transaction_id'] = 'b' * 32
            for name in ('expected_before', 'expected_after'):
                value[name]['journal']['transaction_id'] = value['transaction_id']
            substituted = e._json_bytes(value)
            (self.jobpath / 'domains/user/prepared.json').write_bytes(substituted)
            job = json.loads((self.jobpath / 'job.json').read_bytes())
            job['domains']['user']['prepared_sha256'] = hashlib.sha256(substituted).hexdigest()
            (self.jobpath / 'job.json').write_bytes(e._json_bytes(job))
            # Complete new facts can be inspected, but cannot replace the actual
            # live controller's independently derived exact transaction claims.
            self.assertEqual(substituted,
                c._read_forward_inputs(home_dir=self.home, job_id=self.job_id)[3])
            return raw
        with mock.patch.object(c, '_write_prearm_files', side_effect=substituted):
            with self.assertRaises(ValueError):
                with self.owned():
                    self.fail('different complete prearm accepted at final boundary')

    def test_new_controller_existing_root_and_resume_keep_original_bytes_and_ready(self):
        for kind in ('ready', 'missing-parents', 'missing-resume', 'changed-resume'):
            with self.subTest(kind=kind):
                self.setUp()
                if kind == 'missing-parents':
                    self.missing_parent_job()
                else:
                    self.job(existing=kind == 'ready')
                ready = self.store / 'ready.json'
                ready_raw = ready.read_bytes() if ready.exists() else None
                if kind == 'missing-resume':
                    self.planfile.unlink()
                elif kind == 'changed-resume':
                    self.planfile.write_bytes(self.raw + b' ')
                with self.no_publication(), self.owned(action='resume' if kind.endswith('resume') else 'apply') as raw:
                    value = json.loads(raw)
                    self.assertEqual(self.raw, (self.jobpath / 'approved-plan.json').read_bytes())
                    if kind == 'ready':
                        self.assertEqual([], value['owned_directories'])
                    self.assertEqual(ready_raw, ready.read_bytes() if ready.exists() else None)
                    self.assertEqual(self.prepared['job']['initial_directory_bindings'],
                                     value['expected_before']['directory_bindings'])
                if kind == 'missing-resume':
                    self.assertFalse(self.planfile.exists())
                elif kind == 'changed-resume':
                    self.assertEqual(self.raw + b' ', self.planfile.read_bytes())
                self.assertEqual(ready_raw, ready.read_bytes() if ready.exists() else None)

    def test_forward_rollback_rejected_before_lookup_old_c1_rollback_unchanged(self):
        self.job(actions=['apply', 'resume', 'rollback'])
        self.assertEqual('rollback', c._revalidate_job_authority(**self.kwargs(action='rollback')).action)
        with mock.patch.object(c, '_read_forward_inputs', side_effect=AssertionError('early private lookup')):
            for call in (self.capture, self.persist):
                with self.assertRaisesRegex(ValueError, 'forward'):
                    call(action='rollback')
