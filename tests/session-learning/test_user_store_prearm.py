"""Private C4b.1 evidence only; no publication or active-guard acceptance."""
import copy
from contextlib import ExitStack
import hashlib
import json
import os
import stat
from pathlib import Path
import unittest
from unittest import mock

import test_user_store_transition_import as fixtures

c, b, m, e = fixtures.c, fixtures.b, fixtures.m, fixtures.e


class PrearmTests(unittest.TestCase):
    base: Path
    home: Path
    store: Path
    project: Path
    sources: Path
    planfile: Path
    authfile: Path
    raw: bytes
    sha: str
    original: dict
    transition: dict
    setUp = fixtures.TransitionImportTests.setUp
    seed = fixtures.TransitionImportTests.seed
    save = fixtures.TransitionImportTests.save
    snapshot = fixtures.TransitionImportTests.snapshot
    authorization = fixtures.TransitionImportTests.authorization
    snapshot_nodes = fixtures.TransitionImportTests.snapshot_nodes
    reviewed = fixtures.TransitionImportTests.reviewed
    kwargs = fixtures.TransitionImportTests.kwargs

    def job(self, *, large=False, existing=True, ready=True, catalog=False,
            retain=True, actions=None):
        if existing:
            for name in ('lessons', 'evidence', 'cases', '.import-completions', '.transactions'):
                (self.store / name).mkdir(parents=True, exist_ok=True)
            if ready:
                (self.store / 'ready.json').write_bytes(e._json_bytes(e.USER_STORE_READY))
            if catalog:
                retained = e.upgrade_lesson_record(fixtures.fixtures.v1_lesson(), authority='local')
                retained.update(id='retained.candidate', status='candidate', authority='local')
                retained['delivery'] = dict(mode='none', host=None, path=None,
                                            instruction_path=None, enforcement_target=None)
                evidence = {**fixtures.fixtures.evidence(), 'id': 'evidence.retained', 'authority': 'local'}
                retained['provenance'][0]['evidence_id'] = evidence['id']
                (self.store / 'evidence' / (evidence['id'] + '.json')).write_bytes(e._json_bytes(evidence))
                (self.store / 'lessons' / (retained['id'] + '.json')).write_bytes(e._json_bytes(retained))
                for path, raw in e._derived_changes(self.store, [retained], authority='local').items():
                    if raw is not None:
                        path.write_bytes(raw)
                self.assertEqual([], e.validate_store(self.project, authority='local', home_dir=self.home))
        plan = self.reviewed()
        if large:
            self.raw += b' ' * (17 * 1024 * 1024 - len(self.raw))
            self.planfile.write_bytes(self.raw)
            self.sha = hashlib.sha256(self.raw).hexdigest()
        auth_options = dict(retain_exact_copy_for_resume=retain)
        if actions is not None:
            auth_options['actions'] = actions
        auth = self.authorization(**auth_options)
        self.prepared = c.prepare_job(plan_file=self.planfile,
            approved_plan_file_sha256=self.sha, authorization_file=self.authfile, home_dir=self.home)
        self.job_id = auth['job_id']
        self.jobpath = Path(self.prepared['job_file']).parent
        return plan

    def persist(self, **changes):
        self.assertTrue(callable(getattr(c, '_persist_domain_prearm', None)),
                        'private prearm persistence is missing')
        kwargs = self.kwargs(action='apply')
        kwargs.update(original_raw=self.raw, transition=self.transition, destination='user')
        kwargs.update(changes)
        return c._persist_domain_prearm(**kwargs)

    def test_real_c1_persisted_before_execution(self):
        self.job(large=True)
        before = self.snapshot_nodes()
        with ExitStack() as stack:
            for name in ('writer_lock', '_checked_writer_lock', '_posix_writer_lock',
                         '_atomic_write_bytes', 'init_user_store', 'apply_file_transaction',
                         '_apply_file_transaction', 'recover_transactions',
                         '_apply_guarded_file_transaction'):
                if hasattr(e, name):
                    stack.enter_context(mock.patch.object(e, name,
                        side_effect=AssertionError('canonical execution: ' + name)))
            raw = self.persist()
        self.assertEqual(17 * 1024 * 1024, len(self.raw))
        observed = c._read_forward_inputs(home_dir=self.home, job_id=self.job_id)
        self.assertEqual(self.raw, observed[1])
        self.assertEqual(raw, observed[3])
        self.assertEqual(self.raw, (self.jobpath / 'approved-plan.json').read_bytes())
        after = self.snapshot_nodes()
        private = c._base(self.home).relative_to(self.base).as_posix()
        self.assertEqual({k: v for k, v in before.items() if not k.startswith(private)},
                         {k: v for k, v in after.items() if not k.startswith(private)})
        with self.assertRaises(ValueError):
            c._read_prepared_inputs(home_dir=self.home, job_id=self.job_id)
        with self.assertRaises(ValueError):
            c.inspect_job(home_dir=self.home, job_id=self.job_id)
        before = self.snapshot_nodes()
        self.assertEqual(raw, self.persist())
        self.assertEqual(before, self.snapshot_nodes())

    def test_zero_target_explicit_refusal_without_preparation_or_artifacts(self):
        self.job()
        plan = copy.deepcopy(self.original)
        for row in plan['records']:
            row['review'] = dict(disposition='hold', reason='Explicit synthetic no-write review', targets=[])
        self.save(plan)
        self.raw = self.planfile.read_bytes()
        self.original = plan
        self.transition = dict(schema_version=1, kind='committed-prefix-v1', completed=[],
            baselines={name: b._capture_baseline(plan, name) for name in plan['destinations']})
        auth = self.authorization(retain_exact_copy_for_resume=True)
        self.prepared = c.prepare_job(plan_file=self.planfile, approved_plan_file_sha256=self.sha,
            authorization_file=self.authfile, home_dir=self.home)
        self.job_id = auth['job_id']
        self.jobpath = Path(self.prepared['job_file']).parent
        before = self.snapshot_nodes()
        with mock.patch.object(b, '_prepare_domain', side_effect=AssertionError('zero-target derivation')):
            with self.assertRaisesRegex(ValueError, 'verified-no-write'):
                self.persist()
        self.assertEqual(before, self.snapshot_nodes())

    def forward(self):
        return c._read_forward_inputs(home_dir=self.home, job_id=self.job_id)

    def repin(self, value):
        raw = e._json_bytes(value)
        (self.jobpath / 'domains/user/prepared.json').write_bytes(raw)
        job = json.loads((self.jobpath / 'job.json').read_bytes())
        job['domains']['user']['prepared_sha256'] = hashlib.sha256(raw).hexdigest()
        (self.jobpath / 'job.json').write_bytes(e._json_bytes(job))

    def refusal(self, call):
        before = self.snapshot_nodes()
        with self.assertRaises((ValueError, OSError)):
            call()
        self.assertEqual(before, self.snapshot_nodes())

    def test_independent_candidate_inventory_manifest_and_engine_journal(self):
        plan = self.job(catalog=True)
        original_nodes = self.snapshot_nodes()
        original_files, _ = b._baseline_bytes(plan, 'user', self.transition['baselines']['user'])
        prepared = b._prepare_domain(plan, self.sha, 'user', baseline=self.transition['baselines']['user'])
        raw = self.persist()
        value = json.loads(raw)
        expected_rows, journal, identities = [], [], []
        effective_index = 0
        for path, after in sorted(prepared['changes'].items()):
            name = path.relative_to(self.store).as_posix()
            before = original_files.get(name)
            expected_rows.append(dict(relative_to_confinement=name,
                before_sha256=None if before is None else hashlib.sha256(before).hexdigest(),
                before_blob=None if before is None else 'blobs/' + hashlib.sha256(before).hexdigest(),
                after_sha256=None if after is None else hashlib.sha256(after).hexdigest(),
                after_blob=None if after is None else 'blobs/' + hashlib.sha256(after).hexdigest()))
            if before == after:
                continue
            journal.append({'path': name, 'existed': before is not None,
                'backup': None if before is None else '%04d.bak' % effective_index,
                'original_sha256': None if before is None else hashlib.sha256(before).hexdigest(),
                'replacement_sha256': None if after is None else hashlib.sha256(after).hexdigest()})
            device, inode = ((None, None) if before is None else
                original_nodes[path.relative_to(self.base).as_posix()][1:3])
            identities.append(dict(relative_to_confinement=name, device=device, inode=inode))
            effective_index += 1
        self.assertEqual(expected_rows, value['changes'])
        self.assertEqual(prepared['marker']['import_id'], value['import_id'])
        self.assertEqual(b._revision(plan['destinations']['user']), value['baseline_revision'])
        self.assertEqual(sorted(prepared['inventory'].values(), key=lambda r: r['path']),
                         value['expected_after']['inventory'])
        self.assertEqual(prepared['context_surfaces'], value['expected_after']['context_surfaces'])
        journal_reference = value['expected_before']['journal']['journal_blob']
        expected_raw = e._json_bytes({'transaction_schema_version': 1, 'files': journal})
        self.assertEqual(expected_raw, (self.jobpath / journal_reference).read_bytes())
        self.assertNotEqual(c.m._hash(json.loads(expected_raw)), hashlib.sha256(expected_raw).hexdigest())
        self.assertTrue(any(row['backup'] is not None and row['backup'] != '0000.bak' for row in journal))
        self.assertEqual(identities, value['expected_before']['journal']['target_identities'])
        for label, completed in [('before', []), ('after', ['user'])]:
            expected = value['expected_' + label]
            self.assertEqual(self.prepared['job']['initial_directory_bindings'], expected['directory_bindings'])
            manifest = json.loads((self.jobpath / expected['transition_blob']).read_bytes())
            self.assertEqual(completed, manifest['completed'])
            self.assertEqual(set(plan['destinations']), set(manifest['baselines']))
            for name, baseline in manifest['baselines'].items():
                decoded = {key: baseline[key] for key in ('schema_version', 'destination', 'store')}
                for key in ('files', 'context'):
                    decoded[key] = [dict(path=row['path'], raw=None if row['blob'] is None
                        else (self.jobpath / row['blob']).read_bytes()) for row in baseline[key]]
                self.assertEqual(b._baseline_bytes(plan, name, self.transition['baselines'][name]),
                                 b._baseline_bytes(plan, name, decoded))
        self.assertEqual([], value['owned_directories'])

    def test_old_readers_refuse_armed_new_authority_is_input_only(self):
        self.job()
        self.assertIsNone(self.forward()[3])
        self.persist()
        for call in (lambda: c.inspect_job(home_dir=self.home, job_id=self.job_id),
                     lambda: c._read_prepared_inputs(home_dir=self.home, job_id=self.job_id),
                     lambda: c._revalidate_job_authority(**self.kwargs()),
                     lambda: b._prepare_transition_domain(**self.kwargs(), original_raw=self.raw,
                         transition=self.transition, destination='user')):
            self.refusal(call)
        inputs = c._revalidate_forward_authority(**self.kwargs())
        self.assertEqual(self.raw, inputs.original_raw)
        self.assertEqual('not-granted', inputs.authorization)
        with self.assertRaises(AttributeError):
            inputs.action = 'apply'

    def test_absent_readiness_stays_absent_and_private_modes_are_exact(self):
        self.job(ready=False)
        self.persist()
        self.assertFalse((self.store / 'ready.json').exists())
        for path in self.jobpath.rglob('*'):
            info = path.lstat()
            self.assertEqual(0o700 if path.is_dir() else 0o600, info.st_mode & 0o777)
            if path.is_file():
                self.assertEqual(1, info.st_nlink)

    def test_semantic_prepared_corruptions_repin_outer_digest(self):
        self.job()
        good = self.persist()
        cases = [lambda v: v.update(schema_version=True),
                 lambda v: v.update(schema_version=2),
                 lambda v: v.update(unknown=None),
                 lambda v: v.update(transaction_id='A' * 32),
                 lambda v: v.update(import_id='f' * 64),
                 lambda v: v.update(confinement=str(self.home)),
                 lambda v: v.update(owned_directories=[{}]),
                 lambda v: v['lock_binding'].update(inode=True),
                 lambda v: v['expected_after']['journal'].update(state='absent'),
                 lambda v: v['expected_after']['inventory'].append(dict(path='evil', kind='directory')),
                 lambda v: v['changes'][0].update(relative_to_confinement='../escape'),
                 lambda v: v['changes'][0].update(before_blob='blobs/' + 'f' * 64),
                 lambda v: v['changes'].append(copy.deepcopy(v['changes'][0])),
                 lambda v: v['expected_before']['journal']['target_identities'][0].update(inode=1)]
        for index, mutate in enumerate(cases):
            with self.subTest(index=index):
                value = json.loads(good)
                mutate(value)
                self.repin(value)
                self.refusal(self.forward)
        self.repin(json.loads(good))
        self.assertEqual(good, self.forward()[3])

    def test_blob_closure_links_missing_and_partial_layout(self):
        self.job()
        self.persist()
        unknown = self.jobpath / 'blobs' / ('f' * 64)
        unknown.write_bytes(b'not referenced')
        unknown.chmod(0o600)
        self.refusal(self.forward)
        unknown.unlink()
        manifest = self.jobpath / json.loads(self.forward()[3])['expected_before']['transition_blob']
        raw = manifest.read_bytes()
        manifest.unlink()
        self.refusal(self.forward)
        manifest.symlink_to(self.planfile)
        self.refusal(self.forward)
        manifest.unlink()
        manifest.write_bytes(raw)
        manifest.chmod(0o600)
        alias = self.base / 'hardlink'
        os.link(manifest, alias)
        self.refusal(self.forward)
        alias.unlink()
        manifest.chmod(0o644)
        self.refusal(self.forward)
        manifest.chmod(0o600)
        extra = self.jobpath / 'control.json'
        extra.write_bytes(b'{}')
        self.refusal(self.forward)
        extra.unlink()
        self.forward()

    def test_duplicate_and_nonfinite_prepared_json_are_not_normalized(self):
        self.job()
        raw = self.persist()
        path = self.jobpath / 'domains/user/prepared.json'
        for malformed in (b'{"schema_version":1,' + raw.lstrip()[1:],
                          raw.replace(b'"schema_version": 1', b'"schema_version": NaN', 1),
                          raw.replace(b'"schema_version": 1', b'"schema_version": 1e999', 1)):
            self.assertNotEqual(raw, malformed)
            path.write_bytes(malformed)
            summary = json.loads((self.jobpath / 'job.json').read_bytes())
            summary['domains']['user']['prepared_sha256'] = hashlib.sha256(malformed).hexdigest()
            (self.jobpath / 'job.json').write_bytes(e._json_bytes(summary))
            self.refusal(self.forward)

    def test_external_authority_rejection_precedes_private_lookup(self):
        self.job()
        for changes in ({'approved_plan_file_sha256': 'BAD'}, {'job_id': 'f' * 64},
                        {'home_dir': self.base}, {'action': 'invented'}, {'action': 'rollback'},
                        {'authorization_file': self.jobpath / 'authorization.json'}):
            with self.subTest(changes=changes), mock.patch.object(c, '_read_forward_inputs',
                    side_effect=AssertionError('private lookup before request validation')):
                self.refusal(lambda: self.persist(**changes))
        original = self.authfile.read_bytes()
        auth = json.loads(original)
        auth['review_reference'] += ' changed'
        self.authfile.write_bytes(e._json_bytes(auth))
        self.refusal(self.persist)
        self.authfile.write_bytes(original)
        self.refusal(lambda: self.persist(original_raw=self.raw + b' '))

    def test_original_locator_and_retain_resume_are_fresh_on_armed_retry(self):
        self.job()
        raw = self.persist()
        self.planfile.unlink()
        self.refusal(self.persist)
        self.assertEqual(raw, self.persist(action='resume'))
        self.planfile.write_bytes(self.raw + b' ')
        self.refusal(self.persist)
        self.assertEqual(raw, self.persist(action='resume'))
        self.planfile.unlink()
        for kind in ('symlink', 'fifo', 'directory'):
            with self.subTest(kind=kind):
                if kind == 'symlink':
                    self.planfile.symlink_to(self.base / 'missing')
                elif kind == 'fifo':
                    os.mkfifo(self.planfile)
                else:
                    self.planfile.mkdir()
                self.refusal(lambda: self.persist(action='resume'))
                if kind == 'directory':
                    self.planfile.rmdir()
                else:
                    self.planfile.unlink()

    def test_original_baseline_partial_never_uses_live_fallback(self):
        self.job()
        broken = copy.deepcopy(self.transition)
        broken['baselines']['user']['files'] = []
        with mock.patch.object(b, '_capture_baseline', side_effect=AssertionError('live fallback')):
            self.refusal(lambda: self.persist(transition=broken))
        broken = copy.deepcopy(self.transition)
        del broken['baselines']['project']
        self.refusal(lambda: self.persist(transition=broken))

    def test_initial_absent_root_refuses_before_private_writes(self):
        self.job(existing=False)
        with mock.patch.object(c, '_exclusive', side_effect=AssertionError('private write')):
            self.refusal(self.persist)
        self.assertFalse(self.store.exists())

    def test_missing_target_parent_in_approved_existing_root_refuses_without_private_writes(self):
        self.job()
        (self.store / '.import-completions').rmdir()
        plan = m.build_plan(home_dir=self.home, project_roots={'project': self.project})
        for row, reviewed in zip(plan['records'], self.original['records']):
            row['review'] = copy.deepcopy(reviewed['review'])
        self.save(plan)
        self.raw = self.planfile.read_bytes()
        self.original = plan
        self.transition = dict(schema_version=1, kind='committed-prefix-v1', completed=[],
            baselines={name: b._capture_baseline(plan, name) for name in plan['destinations']})
        auth = self.authorization(retain_exact_copy_for_resume=True)
        self.prepared = c.prepare_job(plan_file=self.planfile, approved_plan_file_sha256=self.sha,
            authorization_file=self.authfile, home_dir=self.home)
        self.job_id = auth['job_id']
        self.jobpath = Path(self.prepared['job_file']).parent
        with mock.patch.object(c, '_exclusive', side_effect=AssertionError('private write')):
            self.refusal(self.persist)

    def test_source_and_pending_context_drift_refuse_initial_and_retry(self):
        self.job()
        source = next(self.sources.rglob('*.json'))
        old = source.read_bytes()
        source.write_bytes(old + b' ')
        self.refusal(self.persist)
        source.write_bytes(old)
        self.persist()
        source.write_bytes(old + b' ')
        self.refusal(self.persist)
        source.write_bytes(old)
        (self.project / 'AGENTS.md').write_bytes(b'changed pending context')
        self.refusal(self.persist)

    def test_under_private_ownership_revalidates_authority_and_world(self):
        self.job()
        ownership = c._ownership
        from contextlib import contextmanager
        @contextmanager
        def drift(base):
            with ownership(base):
                self.authfile.write_bytes(self.authfile.read_bytes() + b' ')
                yield
        before = self.snapshot_nodes()
        with mock.patch.object(c, '_ownership', drift), mock.patch.object(c, '_exclusive',
                side_effect=AssertionError('private write after drift')):
            with self.assertRaisesRegex(ValueError, 'immutable assertion'):
                self.persist()
        authname = self.authfile.relative_to(self.base).as_posix()
        self.assertEqual(before, {**self.snapshot_nodes(), authname: before[authname]})

    def test_private_durable_order(self):
        self.job()
        events = []
        exclusive, fsync, replace, fsyncfd = c._exclusive, c._fsync_directory, c.os.replace, c.os.fsync
        def write(path, raw):
            events.append(('write', str(path.relative_to(self.jobpath))))
            return exclusive(path, raw)
        def sync(path):
            events.append(('fsync', str(path)))
            return fsync(path)
        def swap(source, target):
            events.append(('replace', str(target)))
            return replace(source, target)
        def syncfd(descriptor):
            kind = 'file-fsync' if stat.S_ISREG(os.fstat(descriptor).st_mode) else 'directory-fsync'
            events.append((kind, descriptor))
            return fsyncfd(descriptor)
        with mock.patch.object(c, '_exclusive', side_effect=write), mock.patch.object(c, '_fsync_directory',
                side_effect=sync), mock.patch.object(c.os, 'replace', side_effect=swap), mock.patch.object(
                c.os, 'fsync', side_effect=syncfd):
            self.persist()
        write_indices = [i for i, event in enumerate(events) if event[0] == 'write']
        for start, end in zip(write_indices, write_indices[1:] + [len(events)]):
            self.assertTrue(any(kind == 'file-fsync' for kind, _ in events[start + 1:end]))
            self.assertTrue(any(kind == 'directory-fsync' for kind, _ in events[start + 1:end]))
        writes = [path for kind, path in events if kind == 'write']
        self.assertTrue(all(path.startswith('blobs/') for path in writes[:-2]))
        self.assertEqual(['domains/user/prepared.json', '.job.json.prearming'], writes[-2:])
        replacement = next(i for i, event in enumerate(events) if event[0] == 'replace')
        self.assertEqual(('fsync', str(self.jobpath)), events[replacement + 1])

    def test_fault_after_blob_leaves_partial_refused_without_repair(self):
        self.job()
        exclusive = c._exclusive
        def fault(path, raw):
            exclusive(path, raw)
            if path.parent.name == 'blobs' and path.name != self.prepared['job']['initial_ready']['raw_sha256']:
                raise OSError('injected post-blob interruption')
        with mock.patch.object(c, '_exclusive', side_effect=fault):
            with self.assertRaisesRegex(OSError, 'injected'):
                self.persist()
        self.refusal(self.persist)
        self.refusal(self.forward)

    def test_fault_after_prepared_leaves_partial_refused_without_repair(self):
        self.job()
        exclusive = c._exclusive
        def fault(path, raw):
            exclusive(path, raw)
            if path.name == 'prepared.json':
                raise OSError('injected post-prepared interruption')
        with mock.patch.object(c, '_exclusive', side_effect=fault):
            with self.assertRaisesRegex(OSError, 'injected'):
                self.persist()
        self.refusal(self.persist)
        self.refusal(self.forward)

    def test_effective_rows_and_backup_indices_codec_boundary(self):
        # Deliberate codec boundary, not a claim that C3a produces deletion of a
        # canonical index in this real import. Real candidate coverage is above.
        plan = self.job(catalog=True)
        job = self.prepared['job']
        before = (self.store / 'index.md').read_bytes()
        unchanged = (self.store / 'retrieval.json').read_bytes()
        candidates = {self.store / '000-new.json': b'new', self.store / 'index.md': None,
                      self.store / 'missing-delete': None, self.store / 'retrieval.json': unchanged}
        info = (self.store / 'index.md').stat()
        identities = [dict(relative_to_confinement='000-new.json', device=None, inode=None),
                      dict(relative_to_confinement='index.md', device=info.st_dev, inode=info.st_ino)]
        prepared = b._prepare_domain(plan, self.sha, 'user', baseline=self.transition['baselines']['user'])
        prepared['changes'] = candidates
        with mock.patch.object(b, '_prepare_domain', return_value=prepared):
            value, blobs = c._evidence(plan, job, self.transition['baselines'], 'user', 'a' * 32, identities)
        self.assertEqual(4, len(value['changes']))
        reference = value['expected_before']['journal']['journal_blob']
        expected = {'transaction_schema_version': 1, 'files': [
            {'path': '000-new.json', 'existed': False, 'backup': None, 'original_sha256': None,
             'replacement_sha256': hashlib.sha256(b'new').hexdigest()},
            {'path': 'index.md', 'existed': True, 'backup': '0001.bak',
             'original_sha256': hashlib.sha256(before).hexdigest(), 'replacement_sha256': None}]}
        self.assertEqual(e._json_bytes(expected), blobs[reference[6:]])
        prepared['changes'] = {self.store / 'retrieval.json': unchanged, self.store / 'missing-delete': None}
        with mock.patch.object(b, '_prepare_domain', return_value=prepared):
            with self.assertRaisesRegex(ValueError, 'verified-no-write'):
                c._evidence(plan, job, self.transition['baselines'], 'user', 'a' * 32, [])

    def test_closed_armed_summary_states_do_not_adopt_progress(self):
        self.job()
        self.persist()
        path = self.jobpath / 'job.json'
        raw = path.read_bytes()
        cases = [lambda j: j.update(phase='committed'), lambda j: j.update(sequence=True),
                 lambda j: j.update(sequence=2), lambda j: j.update(extra=None),
                 lambda j: j['domains']['project'].update(state='prepared'),
                 lambda j: j['history'].update(state='prepared'),
                 lambda j: j['readiness'].update(created_by_job=True),
                 lambda j: j['rollback'].update(requested=True),
                 lambda j: j['domains']['user'].update(prepared_sha256='f' * 64)]
        for index, mutate in enumerate(cases):
            with self.subTest(index=index):
                value = json.loads(raw)
                mutate(value)
                path.write_bytes(e._json_bytes(value))
                self.refusal(self.forward)
        path.write_bytes(raw)
        self.forward()

    def test_rehashed_manifest_semantics_and_missing_original_preimage_refuse(self):
        self.job()
        good = self.persist()
        good_value = json.loads(good)
        original_manifest = json.loads((self.jobpath / good_value['expected_before']['transition_blob']).read_bytes())
        for label, mutate in [('schema', lambda v: v.update(schema_version=True)),
                              ('field', lambda v: v.update(extra=None)),
                              ('prefix', lambda v: v.update(completed=['user'])),
                              ('missing-file', lambda v: v['baselines']['user'].update(files=[])),
                              ('missing-context', lambda v: v['baselines']['project'].update(context=[])),
                              ('path', lambda v: v['baselines']['user']['files'][0].update(path='../ready.json'))]:
            with self.subTest(label=label):
                manifest = copy.deepcopy(original_manifest)
                mutate(manifest)
                raw = e._json_bytes(manifest)
                reference = 'blobs/' + hashlib.sha256(raw).hexdigest()
                path = self.jobpath / reference
                previous = path.read_bytes() if path.exists() else None
                path.write_bytes(raw)
                path.chmod(0o600)
                value = copy.deepcopy(good_value)
                value['expected_before']['transition_blob'] = reference
                self.repin(value)
                self.refusal(self.forward)
                if previous is None:
                    path.unlink()
                else:
                    path.write_bytes(previous)
        self.repin(good_value)
        self.assertEqual(good, self.forward()[3])

    def test_authorized_rollback_cannot_arm_and_retain_false_drift_refuses(self):
        self.job(actions=['apply', 'resume', 'rollback'], retain=False)
        self.assertEqual('rollback', c._revalidate_job_authority(**self.kwargs(action='rollback')).action)
        self.assertEqual('exact', c.revalidate_authority(**self.kwargs(action='rollback'))['original_plan_status'])
        for action in ('rollback', 'invented', None, True, [], {}):
            with self.subTest(action=action), mock.patch.object(c, '_read_forward_inputs',
                    side_effect=AssertionError('private lookup before forward action validation')) as reader:
                with self.assertRaises(ValueError):
                    c._revalidate_forward_authority(**self.kwargs(action=action))
                with self.assertRaises(ValueError):
                    self.persist(action=action)
                reader.assert_not_called()
        self.planfile.unlink()
        self.refusal(lambda: self.persist(action='resume'))
        self.planfile.write_bytes(self.raw + b' ')
        self.refusal(lambda: self.persist(action='resume'))

    def test_independently_authorized_original_locator_cannot_be_redirected_to_copy(self):
        self.job()
        alternate = self.base / 'plan-copy.json'
        alternate.write_bytes(self.raw)
        auth = json.loads(self.authfile.read_bytes())
        auth['original_plan_path'] = str(alternate)
        self.authfile.write_bytes(e._json_bytes(auth))
        self.refusal(self.persist)

    def test_root_replacement_and_target_preimage_drift_refuse_without_adoption(self):
        self.job(catalog=True)
        old = self.store / 'retrieval.json'
        original = old.read_bytes()
        old.write_bytes(original + b' ')
        self.refusal(self.persist)
        old.write_bytes(original)
        self.persist()
        displaced = self.store.with_name('displaced-user')
        self.store.rename(displaced)
        self.store.mkdir()
        self.refusal(self.persist)
        self.store.rmdir()
        displaced.rename(self.store)
        self.persist()

    def test_under_private_ownership_world_drift_refuses_before_private_writes(self):
        from contextlib import contextmanager
        self.job()
        ownership = c._ownership
        source = next(self.sources.rglob('*.json'))
        @contextmanager
        def drift(base):
            with ownership(base):
                source.write_bytes(source.read_bytes() + b' ')
                yield
        with mock.patch.object(c, '_ownership', drift), mock.patch.object(c, '_exclusive',
                side_effect=AssertionError('private write after world drift')):
            with self.assertRaises(ValueError):
                self.persist()
        self.assertIsNone(self.forward()[3])

    def test_forward_reader_does_not_compare_postreplacement_inode_but_retry_is_fresh(self):
        self.job(catalog=True)
        raw = self.persist()
        target = self.store / 'retrieval.json'
        old_inode = target.stat().st_ino
        replacement = self.store / 'replacement.fixture'
        replacement.write_bytes(target.read_bytes())
        os.replace(replacement, target)
        self.assertNotEqual(old_inode, target.stat().st_ino)
        # The evidence reader is not an active proof and makes no live target
        # inode equality claim. Arming retry, unlike reading, reacquires it.
        self.assertEqual(raw, self.forward()[3])
        self.refusal(self.persist)

    def test_fault_before_summary_replace_leaves_partial_refused_without_repair(self):
        self.job()
        with mock.patch.object(c.os, 'replace', side_effect=OSError('injected summary interruption')):
            with self.assertRaisesRegex(OSError, 'injected'):
                self.persist()
        self.refusal(self.persist)
        self.refusal(self.forward)
