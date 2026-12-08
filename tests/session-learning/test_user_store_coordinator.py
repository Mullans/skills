"""C1 private preparation only. Launcher isolates HOME before any imports."""
import copy
import hashlib
import importlib
import json
import os
from pathlib import Path
import stat
import unittest
from unittest import mock

import test_user_store_import as fixtures

m, e = fixtures.m, fixtures.e


class AuthorityTests(unittest.TestCase):
    base: Path
    home: Path
    project: Path
    sources: Path
    store: Path
    planfile: Path
    sha: str

    setUp = fixtures.DomainImportTests.setUp
    seed = fixtures.DomainImportTests.seed
    plan = fixtures.DomainImportTests.plan
    save = fixtures.DomainImportTests.save
    snapshot = fixtures.DomainImportTests.snapshot

    def coordinator(self):
        path = Path(m.__file__).with_name('session_learning_user_store_coordinator.py')
        self.assertTrue(path.is_file(), 'C1 coordinator module/API not implemented')
        return importlib.import_module('session_learning_user_store_coordinator')

    def authorization(self, **changes) -> dict:
        auth = dict(schema_version=2, kind='reviewed-multidomain-migration-v2',
                    original_plan_path=str(self.planfile),
                    approved_plan_file_sha256=self.sha,
                    job_id=m._hash(['session-learning-coordinator-v1', self.sha, str(self.home)]),
                    home=str(self.home), actions=['apply', 'resume'],
                    review_reference='Explicit synthetic human review ticket C1',
                    quiescence_acknowledged=True, retain_exact_copy_for_resume=True)
        auth.update(changes)
        self.authfile = self.base / 'authorization-input.json'
        self.authfile.write_bytes(json.dumps(auth, indent=2).encode())
        return auth

    def prepare(self, **changes):
        return self.coordinator().prepare_job(plan_file=self.planfile,
            approved_plan_file_sha256=self.sha, authorization_file=self.authfile,
            home_dir=self.home, **changes)

    @property
    def private(self):
        return self.home / '.agents/session-learning/migrations-v1'

    def test_exact_authority_and_private_location(self):
        c = self.coordinator()
        self.seed()
        plan = self.plan()
        # Retain noncanonical ordering/whitespace, not reserialized plan semantics.
        self.planfile.write_bytes(json.dumps(plan, indent=3, sort_keys=False).encode() + b'\n\n')
        self.sha = hashlib.sha256(self.planfile.read_bytes()).hexdigest()
        original = self.planfile.read_bytes()
        auth = self.authorization()
        for field, bad in [('approved_plan_file_sha256', '0' * 64), ('review_reference', ' '),
                           ('actions', ['resume']), ('home', str(self.base)),
                           ('job_id', '1' * 64), ('quiescence_acknowledged', False)]:
            with self.subTest(field=field):
                self.authorization(**{field: bad})
                before = self.snapshot()
                with self.assertRaises(ValueError): self.prepare()
                self.assertEqual(before, self.snapshot())
                self.assertFalse(self.private.exists())
        self.authorization()
        self.planfile.write_bytes(json.dumps(plan).encode())
        with self.assertRaises(ValueError): self.prepare()
        self.assertFalse(self.private.exists())
        self.planfile.write_bytes(original)
        linked = self.base / 'linked-plan.json'
        linked.symlink_to(self.planfile)
        with self.assertRaises(ValueError):
            c.prepare_job(plan_file=linked, approved_plan_file_sha256=self.sha,
                          authorization_file=self.authfile, home_dir=self.home)
        self.assertFalse(self.private.exists())
        linked.unlink()
        source_before = m._tree(self.sources)[0]
        result = self.prepare()
        job = self.private / 'jobs' / auth['job_id']
        self.assertEqual(job / 'job.json', Path(result['job_file']))
        self.assertEqual(original, (job / 'approved-plan.json').read_bytes())
        self.assertEqual(self.authfile.read_bytes(), (job / 'authorization.json').read_bytes())
        self.assertEqual('prepared', result['job']['phase'])
        self.assertEqual(['user'], result['job']['domain_order'])
        self.assertFalse(self.store.exists())
        self.assertEqual(source_before, m._tree(self.sources)[0])
        self.assertFalse((self.sources / 'migrations-v1').exists())
        before = self.snapshot()
        metadata = self.snapshot_nodes()
        self.assertEqual(result, self.prepare())
        self.assertEqual(before, self.snapshot())
        self.assertEqual(metadata, self.snapshot_nodes())
        self.assertEqual(result, c.inspect_job(home_dir=self.home, job_id=auth['job_id']))
        self.assertEqual(before, self.snapshot())
        self.assertEqual(metadata, self.snapshot_nodes())
        for path in [self.private, self.private / 'jobs', job]:
            self.assertEqual(0o700, stat.S_IMODE(path.stat().st_mode))
        for path in job.iterdir():
            self.assertEqual(0o600, stat.S_IMODE(path.stat().st_mode))
        # An explicitly declared project inside the private publication tree is invalid.
        other = self.base / 'other-home'
        other.mkdir()
        overlap = other / '.agents/session-learning/migrations-v1/project'
        badplan = m.build_plan(home_dir=other, project_roots={'project': overlap})
        self.home, self.planfile = other, self.base / 'overlap-plan.json'
        self.save(badplan)
        self.authorization()
        with self.assertRaises(ValueError): self.prepare()
        self.assertFalse(self.private.exists())


    def test_retained_copy_resume_authorization(self):
        c = self.coordinator()
        self.seed()
        plan = self.plan()
        original = self.planfile.read_bytes()
        auth = self.authorization()
        result = self.prepare()
        self.assertTrue(callable(getattr(c, 'revalidate_authority', None)),
                        'C1 retained-copy authority API not implemented')
        def check():
            return c.revalidate_authority(home_dir=self.home, job_id=auth['job_id'],
                approved_plan_file_sha256=self.sha, authorization_file=self.authfile,
                action='resume')
        for status in ['exact', 'missing', 'changed']:
            if status == 'missing': self.planfile.unlink()
            elif status == 'changed': self.planfile.write_bytes(json.dumps(plan, indent=2).encode())
            before = self.snapshot()
            observed = check()
            self.assertEqual(status, observed['original_plan_status'])
            self.assertEqual(result, observed['inspection'])
            self.assertEqual(before, self.snapshot())
        self.planfile.write_bytes(original)
        # Permission cannot be silently widened by replacing the external assertion.
        self.authorization(retain_exact_copy_for_resume=False)
        with self.assertRaises(ValueError): check()
        # Separate job, retention explicitly forbidden: original exact file required.
        with self.tmp_fixture() as other:
            other.seed()
            other.plan()
            otherauth = other.authorization(retain_exact_copy_for_resume=False)
            other.prepare()
            kwargs = dict(home_dir=other.home, job_id=otherauth['job_id'],
                approved_plan_file_sha256=other.sha, authorization_file=other.authfile, action='resume')
            self.assertEqual('exact', c.revalidate_authority(**kwargs)['original_plan_status'])
            raw = other.planfile.read_bytes()
            other.planfile.unlink()
            with self.assertRaises(ValueError): c.revalidate_authority(**kwargs)
            other.planfile.write_bytes(raw + b'\n')
            with self.assertRaises(ValueError): c.revalidate_authority(**kwargs)
        self.authorization()
        for action in ['rollback', 'invented', True, None]:
            with self.assertRaises(ValueError):
                c.revalidate_authority(home_dir=self.home, job_id=auth['job_id'],
                    approved_plan_file_sha256=self.sha, authorization_file=self.authfile, action=action)

    def test_original_location_metadata_substitution_refuses_read_only(self):
        c = self.coordinator()
        for retain in (False, True):
            for missing in (False, True):
                with self.subTest(retain=retain, missing=missing), self.tmp_fixture() as f:
                    f.seed()
                    f.plan()
                    auth = f.authorization(retain_exact_copy_for_resume=retain)
                    external = f.authfile.read_bytes()
                    result = f.prepare()
                    alternate = f.base / 'exact-alternate.json'
                    alternate.write_bytes(f.planfile.read_bytes())
                    if missing:
                        f.planfile.unlink()
                    changed = copy.deepcopy(result['job'])
                    changed['original_plan_path'] = str(alternate)
                    Path(result['job_file']).write_bytes(e._json_bytes(changed))
                    # Inventory AFTER intentional tampering, before either reader.
                    before = f.snapshot_nodes()
                    with self.subTest(reader='inspect'):
                        with self.assertRaises(ValueError):
                            c.inspect_job(home_dir=f.home, job_id=auth['job_id'])
                    self.assertEqual(before, f.snapshot_nodes())
                    with self.subTest(reader='revalidate'):
                        with self.assertRaises(ValueError):
                            c.revalidate_authority(home_dir=f.home, job_id=auth['job_id'],
                                approved_plan_file_sha256=f.sha,
                                authorization_file=f.authfile, action='resume')
                    self.assertEqual(before, f.snapshot_nodes())
                    self.assertEqual(external, f.authfile.read_bytes())

    def test_original_location_assertion_preflight_and_legacy_refusal(self):
        c = self.coordinator()
        self.seed()
        self.plan()
        alternate = self.base / 'exact-alternate.json'
        alternate.write_bytes(self.planfile.read_bytes())
        linked = self.base / 'linked-original.json'
        linked.symlink_to(self.planfile)
        ancestor = self.base / 'linked-parent'
        ancestor.symlink_to(self.base, target_is_directory=True)
        for path in [None, True, [], {}, 1, '', 'reviewed.json',
                     str(self.base) + '/./reviewed.json',
                     str(self.base) + '/unused/../reviewed.json',
                     str(self.base) + '//reviewed.json', str(self.planfile) + '/',
                     str(linked), str(ancestor / self.planfile.name), str(alternate)]:
            with self.subTest(path=path):
                self.authorization(original_plan_path=path)
                before = self.snapshot_nodes()
                with (mock.patch.object(c, '_mkdirs', wraps=c._mkdirs) as mkdir,
                      mock.patch.object(c, '_ownership', wraps=c._ownership) as lock):
                    with self.assertRaises(ValueError): self.prepare()
                    mkdir.assert_not_called()
                    lock.assert_not_called()
                self.assertFalse(self.private.exists())
                self.assertEqual(before, self.snapshot_nodes())
        valid = self.authorization()
        variants = []
        for key in valid:
            changed = copy.deepcopy(valid)
            del changed[key]
            variants.append(changed)
        for changes in [dict(schema_version=True), dict(schema_version=1),
                        dict(kind='reviewed-multidomain-migration-v1'),
                        dict(schema_version=1, kind='reviewed-multidomain-migration-v1'),
                        dict(unexpected=True)]:
            variants.append({**valid, **changes})
        legacy = {**valid, 'schema_version': 1, 'kind': 'reviewed-multidomain-migration-v1'}
        del legacy['original_plan_path']
        variants.append(legacy)
        for auth in variants:
            with self.subTest(auth=auth):
                self.authfile.write_bytes(e._json_bytes(auth))
                before = self.snapshot_nodes()
                with (mock.patch.object(c, '_mkdirs', wraps=c._mkdirs) as mkdir,
                      mock.patch.object(c, '_ownership', wraps=c._ownership) as lock):
                    with self.assertRaises(ValueError): self.prepare()
                    mkdir.assert_not_called()
                    lock.assert_not_called()
                self.assertEqual(before, self.snapshot_nodes())
        missing_original = copy.deepcopy(valid)
        del missing_original['original_plan_path']
        for obsolete in (legacy, missing_original):
            self.authfile.write_bytes(e._json_bytes(obsolete))
            with self.assertRaisesRegex(ValueError, 'regenerate.*review'):
                self.prepare()

    def test_original_location_status_and_action_requirements(self):
        c = self.coordinator()
        for retain in (False, True):
            with self.subTest(retain=retain), self.tmp_fixture() as f:
                f.seed()
                f.plan()
                auth = f.authorization(actions=['apply', 'resume', 'rollback'],
                                       retain_exact_copy_for_resume=retain)
                result = f.prepare()
                raw = f.planfile.read_bytes()
                alternate = f.base / 'exact-alternate.json'
                alternate.write_bytes(raw)
                for status in ('exact', 'missing', 'changed'):
                    if status == 'missing': f.planfile.unlink()
                    elif status == 'changed': f.planfile.write_bytes(raw + b'\n')
                    for action in ('apply', 'resume', 'rollback'):
                        with self.subTest(status=status, action=action):
                            before = f.snapshot_nodes()
                            kwargs = dict(home_dir=f.home, job_id=auth['job_id'],
                                approved_plan_file_sha256=f.sha,
                                authorization_file=f.authfile, action=action)
                            if status == 'exact' or (retain and action == 'resume'):
                                observed = c.revalidate_authority(**kwargs)
                                self.assertEqual(status, observed['original_plan_status'])
                                self.assertEqual(str(f.planfile), observed['inspection']['job']['original_plan_path'])
                                self.assertEqual(raw, (Path(result['job_file']).parent / 'approved-plan.json').read_bytes())
                            else:
                                with self.assertRaises(ValueError): c.revalidate_authority(**kwargs)
                            self.assertEqual(before, f.snapshot_nodes())
                # Old retained prototype jobs are not silently upgraded or repaired.
                legacy = {**auth, 'schema_version': 1, 'kind': 'reviewed-multidomain-migration-v1'}
                del legacy['original_plan_path']
                legacyraw = e._json_bytes(legacy)
                (Path(result['job_file']).parent / 'authorization.json').write_bytes(legacyraw)
                changed = {**result['job'], 'authorization_sha256': hashlib.sha256(legacyraw).hexdigest()}
                Path(result['job_file']).write_bytes(e._json_bytes(changed))
                before = f.snapshot_nodes()
                with self.assertRaisesRegex(ValueError, 'regenerate.*review'):
                    c.inspect_job(home_dir=f.home, job_id=auth['job_id'])
                self.assertEqual(before, f.snapshot_nodes())

    def test_closed_authorization_inputs_before_private_effects(self):
        c = self.coordinator()
        self.seed()
        self.plan()
        valid = self.authorization()
        badvalues = [('schema_version', True), ('schema_version', 3), ('kind', []),
            ('actions', []), ('actions', ['apply', 'apply']), ('actions', ['apply', 'unknown']),
            ('actions', {}), ('actions', [True]), ('actions', [['apply']]),
            ('review_reference', None), ('quiescence_acknowledged', 1),
            ('retain_exact_copy_for_resume', 1), ('home', []),
            ('job_id', 'A' * 64), ('approved_plan_file_sha256', 'A' * 64)]
        for key, value in badvalues:
            with self.subTest(key=key, value=value):
                self.authorization(**{key: value})
                before = self.snapshot()
                with mock.patch.object(c, '_ownership', wraps=c._ownership) as lock:
                    with self.assertRaises(ValueError): self.prepare()
                    lock.assert_not_called()
                self.assertEqual(before, self.snapshot())
        malformed = [b'[]', b'null', b'{', b'{"schema_version":NaN}',
                     b'{"schema_version":1,"schema_version":1}',
                     b'{"schema_version":1e999}', b' ' * (c.AUTH_BYTES + 1)]
        for change in ['missing', 'extra']:
            changed = copy.deepcopy(valid)
            if change == 'missing': del changed['actions']
            else: changed['unexpected'] = 1
            malformed.append(json.dumps(changed).encode())
        for raw in malformed:
            self.authfile.write_bytes(raw)
            before = self.snapshot()
            with self.assertRaises(ValueError): self.prepare()
            self.assertEqual(before, self.snapshot())
        self.authorization(review_reference='x' * (c.MAX_STRING + 1))
        with self.assertRaises(ValueError): self.prepare()
        self.assertFalse(self.private.exists())
        # Identifier format is checked before even looking up missing paths.
        with mock.patch.object(c, '_read', side_effect=AssertionError('lookup before digest')):
            for digest in ['A' * 64, '1' * 63, '../x', None, True]:
                with self.assertRaises(ValueError):
                    c.prepare_job(plan_file='missing', approved_plan_file_sha256=digest,
                        authorization_file='missing', home_dir=self.home)
                with self.assertRaises(ValueError): c.inspect_job(home_dir=self.home, job_id=digest)

    def test_review_source_destination_and_malformed_plan_preflight_is_pure(self):
        c = self.coordinator()
        self.seed()
        plan = self.plan()
        for defect in ['review', 'source', 'destination', 'map', 'version', 'json', 'deep-json']:
            with self.subTest(defect=defect):
                changed = copy.deepcopy(plan)
                drift = None
                if defect == 'review': changed['records'][0]['review']['reason'] = ''
                elif defect == 'map': changed['project_roots'] = []
                elif defect == 'version': changed['plan_schema_version'] = True
                self.save(changed)
                if defect in {'json', 'deep-json'}:
                    self.planfile.write_bytes(b'{"records":NaN}' if defect == 'json' else b'[' * 1100 + b'0' + b']' * 1100)
                    self.sha = hashlib.sha256(self.planfile.read_bytes()).hexdigest()
                if defect == 'source':
                    drift = self.sources / ('a' * 16) / 'unexpected'
                    drift.write_bytes(b'drift')
                elif defect == 'destination':
                    drift = self.home / 'AGENTS.md'
                    drift.write_bytes(b'drift')
                self.authorization()
                before = self.snapshot()
                with mock.patch.object(c, '_ownership', wraps=c._ownership) as lock:
                    with self.assertRaises(ValueError): self.prepare()
                    lock.assert_not_called()
                self.assertEqual(before, self.snapshot())
                self.assertFalse(self.private.exists())
                if drift is not None: drift.unlink()

    def test_nonregular_symlinks_and_private_parent_refuse(self):
        self.seed()
        self.plan()
        self.authorization()
        for path in [self.planfile, self.authfile]:
            original = path.read_bytes()
            path.unlink()
            for kind in ['directory', 'fifo', 'symlink']:
                with self.subTest(path=path.name, kind=kind):
                    if kind == 'directory': path.mkdir()
                    elif kind == 'fifo': os.mkfifo(path)
                    else: path.symlink_to(self.base / 'missing')
                    before = self.snapshot_nodes()
                    with self.assertRaises((ValueError, OSError)): self.prepare()
                    self.assertEqual(before, self.snapshot_nodes())
                    if kind == 'directory': path.rmdir()
                    else: path.unlink()
            path.write_bytes(original)
        parent = self.home / '.agents/session-learning'
        target = self.base / 'alias'
        target.mkdir()
        parent.symlink_to(target, target_is_directory=True)
        with self.assertRaises(ValueError): self.prepare()
        parent.unlink()
        parent.write_bytes(b'not a directory')
        with self.assertRaises(ValueError): self.prepare()
        self.assertEqual(b'not a directory', parent.read_bytes())

    def snapshot_nodes(self):
        # Do not open synthetic FIFOs or follow symlinks in refusal inventories.
        result = {}
        for path in self.base.rglob('*'):
            info = path.lstat()
            result[str(path.relative_to(self.base))] = (info.st_mode, info.st_dev, info.st_ino, info.st_mtime_ns,
                path.read_bytes() if stat.S_ISREG(info.st_mode) else
                os.readlink(path) if stat.S_ISLNK(info.st_mode) else None)
        return result

    def test_nested_source_canonical_and_private_publication_refuse(self):
        for location in ['source', 'canonical', 'private', 'nested']:
            with self.subTest(location=location), self.tmp_fixture() as f:
                roots = {'project': f.sources} if location == 'source' else {
                    'project': f.store} if location == 'canonical' else {
                    'project': f.private / 'checkout'} if location == 'private' else {
                    'project': f.project, 'nested': f.project / 'nested'}
                f.save(m.build_plan(home_dir=f.home, project_roots=roots))
                f.authorization()
                before = f.snapshot()
                with self.assertRaises(ValueError): f.prepare()
                self.assertEqual(before, f.snapshot())
                self.assertFalse(f.private.exists())

    def test_zero_target_domains_order_and_initial_envelope(self):
        self.seed()
        self.plan()
        plan = json.loads(self.planfile.read_bytes())
        # Rebuild the complete declaration, keeping reviews on actual producer rows.
        fresh = m.build_plan(home_dir=self.home, project_roots={
            'z-project': self.base / 'z', 'a-project': self.base / 'a'})
        fresh['records'] = plan['records']
        self.save(fresh)
        self.authorization()
        result = self.prepare()['job']
        self.assertEqual(['user', 'a-project', 'z-project'], result['domain_order'])
        self.assertEqual(list(reversed(result['domain_order'])), result['rollback']['domain_order'])
        self.assertIs(type(result['sequence']), int)
        self.assertEqual(0, result['sequence'])
        self.assertEqual(dict(existed=False, raw_sha256=None, raw_blob=None), result['initial_ready'])
        self.assertEqual(dict(generation=None, contexts_sha256=None, state='absent'), result['history'])
        for state in result['domains'].values():
            self.assertEqual(dict(state='pending', prepared_sha256=None, committed_sha256=None,
                inverse_prepared_sha256=None, inverse_committed_sha256=None), state)
        for name in ['a', 'z']:
            self.assertFalse((self.base / name).exists())
        self.assertFalse(self.store.exists())
        absent = result['initial_directory_bindings']['canonical:user']
        self.assertFalse(absent['existed'])
        self.assertIsNone(absent['inode'])
        self.assertEqual(str(self.store), absent['scaffolding'][-1])

    def test_initial_ready_exact_blob_and_no_readiness_writes(self):
        c = self.coordinator()
        self.seed()
        self.plan(ready=True)
        ready = self.store / 'ready.json'
        raw = json.dumps(e.USER_STORE_READY, indent=3).encode() + b'\n'
        ready.write_bytes(raw)
        # Re-review exact current destination state, rather than use stale pins.
        self.plan()
        self.authorization()
        source, canonical = m._tree(self.sources)[0], m._tree(self.store)[0]
        result = self.prepare()
        self.assertEqual(raw, ready.read_bytes())
        initial = result['job']['initial_ready']
        self.assertTrue(initial['existed'])
        blob = Path(result['job_file']).parent / initial['raw_blob']
        self.assertEqual(raw, blob.read_bytes())
        self.assertEqual(0o600, stat.S_IMODE(blob.stat().st_mode))
        self.assertEqual(source, m._tree(self.sources)[0])
        self.assertEqual(canonical, m._tree(self.store)[0])
        before = self.snapshot()
        c.inspect_job(home_dir=self.home, job_id=result['job']['job_id'])
        self.assertEqual(before, self.snapshot())
        for invalid in [b'{', b'{"state":"pending"}', b' ' * (c.READY_BYTES + 1),
                        b'{"schema_version":true,"layout":"shared-user-v1","state":"ready"}']:
            with self.tmp_fixture() as f:
                f.store.mkdir(parents=True)
                marker = f.store / 'ready.json'
                marker.write_bytes(invalid)
                f.save(m.build_plan(home_dir=f.home))
                f.authorization()
                before = f.snapshot()
                with self.assertRaises(ValueError): f.prepare()
                self.assertEqual(before, f.snapshot())
                self.assertFalse(f.private.exists())

    def test_ready_size_boundary_preserves_exact_marker_and_private_preimage(self):
        c = self.coordinator()
        self.seed()
        self.store.mkdir(parents=True)
        marker = self.store / 'ready.json'
        payload = json.dumps(e.USER_STORE_READY, indent=3).encode() + b'\n'
        raw = payload + b' ' * (1024 - len(payload))
        marker.write_bytes(raw)
        self.assertEqual(1024, len(raw))
        self.assertTrue(e.user_store_ready(home_dir=self.home))  # Engine characterization.
        self.plan()
        auth = self.authorization()
        source, canonical = m._tree(self.sources)[0], m._tree(self.store)[0]
        result = self.prepare()
        blob = Path(result['job_file']).parent / result['job']['initial_ready']['raw_blob']
        self.assertEqual(raw, marker.read_bytes())
        self.assertEqual(raw, blob.read_bytes())
        self.assertEqual(source, m._tree(self.sources)[0])
        self.assertEqual(canonical, m._tree(self.store)[0])
        before = self.snapshot_nodes()
        self.assertEqual(result, c.inspect_job(home_dir=self.home, job_id=auth['job_id']))
        self.assertEqual(before, self.snapshot_nodes())
        # Retained blobs obey the same cap, not merely a later byte comparison.
        blob.write_bytes(raw + b' ')
        before = self.snapshot_nodes()
        with self.assertRaisesRegex(ValueError, 'protocol cap'):
            c.inspect_job(home_dir=self.home, job_id=auth['job_id'])
        self.assertEqual(before, self.snapshot_nodes())

    def test_ready_size_oversized_helper_rejects_independently_of_planner(self):
        c = self.coordinator()
        self.store.mkdir(parents=True)
        marker = self.store / 'ready.json'
        payload = json.dumps(e.USER_STORE_READY).encode()
        for size in (1025, 2048, 4096):
            with self.subTest(size=size):
                raw = payload + b' ' * (size - len(payload))
                marker.write_bytes(raw)
                self.assertEqual(size, len(raw))
                self.assertFalse(e.user_store_ready(home_dir=self.home))  # Existing engine contract.
                before = self.snapshot_nodes()
                with self.assertRaises(ValueError): c._ready(self.home)
                self.assertEqual(before, self.snapshot_nodes())
                self.assertFalse(self.private.exists())

    def test_ready_size_oversized_api_refuses_before_private_creation_or_ownership(self):
        c = self.coordinator()
        for size in (1025, 2048, 4096):
            with self.subTest(size=size), self.tmp_fixture() as f:
                f.seed()
                f.store.mkdir(parents=True)
                payload = json.dumps(e.USER_STORE_READY).encode()
                (f.store / 'ready.json').write_bytes(payload + b' ' * (size - len(payload)))
                # Fresh review of oversized bytes: this is not stale-plan rejection.
                f.plan()
                f.authorization()
                before = f.snapshot_nodes()
                source, canonical = m._tree(f.sources)[0], m._tree(f.store)[0]
                with mock.patch.object(c, '_ownership', wraps=c._ownership) as lock:
                    with self.assertRaises(ValueError): f.prepare()
                    lock.assert_not_called()
                self.assertFalse(f.private.exists())
                self.assertEqual(before, f.snapshot_nodes())
                self.assertEqual(source, m._tree(f.sources)[0])
                self.assertEqual(canonical, m._tree(f.store)[0])

    def test_private_payload_and_job_tamper_are_not_repaired(self):
        c = self.coordinator()
        self.seed()
        self.plan()
        auth = self.authorization()
        result = self.prepare()
        jobfile = Path(result['job_file'])
        for name in ['approved-plan.json', 'authorization.json', 'job.json']:
            path = jobfile.parent / name
            raw = path.read_bytes()
            for defect in ['changed', 'missing', 'symlink', 'extra-field']:
                with self.subTest(name=name, defect=defect):
                    if defect == 'changed': path.write_bytes(b'{}')
                    elif defect == 'missing': path.unlink()
                    elif defect == 'symlink':
                        path.unlink()
                        path.symlink_to(self.planfile)
                    else:
                        value = json.loads(raw)
                        value['unknown'] = True
                        path.write_bytes(json.dumps(value).encode())
                    before = self.snapshot_nodes()
                    with self.assertRaises((ValueError, OSError)):
                        c.inspect_job(home_dir=self.home, job_id=auth['job_id'])
                    with self.assertRaises((ValueError, OSError)): self.prepare()
                    self.assertEqual(before, self.snapshot_nodes())
                    if path.is_symlink(): path.unlink()
                    path.write_bytes(raw)
        for change in [dict(sequence=True), dict(phase='applying'), dict(home=str(self.base)),
                       dict(domain_order=['project']), dict(initial_ready=[]), dict(domains=[]),
                       dict(initial_directory_bindings=[]), dict(readiness={}), dict(rollback={})]:
            value = copy.deepcopy(result['job'])
            value.update(change)
            jobfile.write_bytes(json.dumps(value).encode())
            with self.assertRaises(ValueError): c.inspect_job(home_dir=self.home, job_id=auth['job_id'])
        jobfile.write_bytes(e._json_bytes(result['job']))
        extra = jobfile.parent / 'unexpected'
        extra.write_bytes(b'extra')
        with self.assertRaises(ValueError): c.inspect_job(home_dir=self.home, job_id=auth['job_id'])
        extra.unlink()
        os.chmod(jobfile, 0o644)
        with self.assertRaises(ValueError): c.inspect_job(home_dir=self.home, job_id=auth['job_id'])

    def test_directory_replacement_and_foreign_home_refuse_read_only(self):
        c = self.coordinator()
        self.seed()
        self.plan()
        auth = self.authorization()
        result = self.prepare()
        for target in [self.sources, self.private, self.home]:
            moved = target.with_name(target.name + '-saved')
            target.rename(moved)
            target.mkdir(mode=0o700)
            if target == self.private:
                # Copy private bytes into a new inode to test identity, not missing data.
                import shutil
                shutil.copytree(moved, target, dirs_exist_ok=True)
            before = self.snapshot_nodes()
            with self.assertRaises((ValueError, OSError)):
                c.inspect_job(home_dir=self.home, job_id=auth['job_id'])
            self.assertEqual(before, self.snapshot_nodes())
            if target == self.private:
                import shutil
                shutil.rmtree(target)
            else: target.rmdir()
            moved.rename(target)
        with self.tmp_fixture() as other:
            with self.assertRaises((ValueError, OSError)):
                c.inspect_job(home_dir=other.home, job_id=auth['job_id'])
            other.seed()
            other.plan()
            otherauth = other.authorization()
            otherresult = other.prepare()
            self.assertNotEqual(auth['job_id'], otherauth['job_id'])
            self.assertEqual(result, c.inspect_job(home_dir=self.home, job_id=auth['job_id']))
            self.assertNotEqual(result['job_file'], otherresult['job_file'])

    def test_existing_settings_siblings_and_parent_modes_untouched(self):
        self.seed()
        self.plan()
        self.authorization()
        parent = self.home / '.agents/session-learning'
        parent.mkdir(mode=0o755)
        settings = parent / 'settings.json'
        settings.write_bytes(b'private existing settings')
        (parent / 'errors').mkdir()
        before_mode = stat.S_IMODE(parent.stat().st_mode)
        before_inode = parent.stat().st_ino
        self.prepare()
        self.assertEqual(b'private existing settings', settings.read_bytes())
        self.assertEqual(before_mode, stat.S_IMODE(parent.stat().st_mode))
        self.assertEqual(before_inode, parent.stat().st_ino)
        self.assertEqual([], list((parent / 'errors').iterdir()))

    def test_private_lock_uses_actual_stable_base_and_no_domain_writer(self):
        import fcntl
        c = self.coordinator()
        self.seed()
        self.plan()
        self.authorization()
        self.private.mkdir(parents=True, mode=0o700)
        descriptor = os.open(self.private, os.O_RDONLY | os.O_DIRECTORY)
        self.addCleanup(os.close, descriptor)
        fcntl.flock(descriptor, fcntl.LOCK_EX | fcntl.LOCK_NB)
        before = self.snapshot()
        with self.assertRaises(TimeoutError): self.prepare()
        self.assertEqual(before, self.snapshot())
        fcntl.flock(descriptor, fcntl.LOCK_UN)
        inode = self.private.stat().st_ino
        with (mock.patch.object(e, 'writer_lock', side_effect=AssertionError('domain lock')),
              mock.patch.object(e, 'apply_file_transaction', side_effect=AssertionError('canonical writer'))):
            self.prepare()
        self.assertEqual(inode, self.private.stat().st_ino)

    def test_job_caps_are_preflight_and_bounded_before_parsing(self):
        c = self.coordinator()
        self.seed()
        self.plan()
        self.authorization()
        # A generated job exceeding its cap is an invalid request, not a partial
        # I/O failure. Detect it before creating or locking private state.
        before = self.snapshot()
        with mock.patch.object(c, 'JOB_BYTES', 64), mock.patch.object(c, '_ownership', wraps=c._ownership) as lock:
            with self.assertRaises(ValueError): self.prepare()
            lock.assert_not_called()
        self.assertEqual(before, self.snapshot())
        with mock.patch.object(c.json, 'loads', side_effect=AssertionError('parsed oversized JSON')):
            with self.assertRaises(ValueError): c._bounded_json(b'x' * 65, 64)
        for raw in [b'[' * (c.MAX_DEPTH + 2) + b'0' + b']' * (c.MAX_DEPTH + 2),
                    json.dumps([0] * (c.MAX_ITEMS + 1)).encode()]:
            with self.assertRaises(ValueError): c._bounded_json(raw, c.JOB_BYTES)

    def test_aliased_authority_inputs_are_refused(self):
        c = self.coordinator()
        self.seed()
        self.plan()
        self.authorization()
        # Ordinary nonregular/symlink rules are insufficient for hardlinks.
        linked = self.base / 'hardlinked-approval.json'
        os.link(self.authfile, linked)
        before = self.snapshot()
        with self.assertRaises(ValueError): self.prepare()
        self.assertEqual(before, self.snapshot())

    def test_external_assertion_not_replaced_by_stored_job_authority(self):
        c = self.coordinator()
        self.seed()
        self.plan()
        auth = self.authorization()
        result = self.prepare()
        before = self.snapshot()
        with self.assertRaises(ValueError):
            c.revalidate_authority(home_dir=self.home, job_id=auth['job_id'],
                approved_plan_file_sha256=self.sha,
                authorization_file=Path(result['job_file']).parent / 'authorization.json', action='resume')
        self.assertEqual(before, self.snapshot())

    def test_start_detects_directory_replacement_across_private_lock(self):
        from contextlib import contextmanager
        c = self.coordinator()
        self.seed()
        self.plan()
        self.authorization()
        real_ownership = c._ownership
        moved = self.base / 'projects-saved'
        @contextmanager
        def replace(base):
            import shutil
            self.sources.rename(moved)
            shutil.copytree(moved, self.sources)
            with real_ownership(base):
                yield
        with mock.patch.object(c, '_ownership', side_effect=replace):
            with self.assertRaisesRegex(ValueError, 'identity changed'): self.prepare()
        self.assertFalse((self.private / 'jobs').exists())
        self.assertFalse(self.store.exists())

    def test_private_job_directory_copy_does_not_replace_bound_identity(self):
        import shutil
        c = self.coordinator()
        self.seed()
        self.plan()
        auth = self.authorization()
        result = self.prepare()
        jobdir = Path(result['job_file']).parent
        moved = self.base / 'saved-private-job'
        jobdir.rename(moved)
        shutil.copytree(moved, jobdir)
        before = self.snapshot_nodes()
        with self.assertRaisesRegex(ValueError, 'identity changed'):
            c.inspect_job(home_dir=self.home, job_id=auth['job_id'])
        self.assertEqual(before, self.snapshot_nodes())

    def test_source_checkout_canonical_root_bound_separately(self):
        c = self.coordinator()
        partition = e.project_key(self.project)
        self.seed(partition=partition)
        canonical = self.project / '.session-learning'
        canonical.mkdir()
        plan = m.build_plan(home_dir=self.home, source_project_roots={partition: self.project})
        for row in plan['records']:
            row['review'] = dict(disposition='hold', reason='Explicit synthetic hold', targets=[])
        self.save(plan)
        auth = self.authorization()
        result = self.prepare()
        self.assertIn('source-canonical:' + partition, result['job']['initial_directory_bindings'])
        moved = self.base / 'saved-source-canonical'
        canonical.rename(moved)
        canonical.mkdir()
        before = self.snapshot_nodes()
        with self.assertRaisesRegex(ValueError, 'identity changed'):
            c.inspect_job(home_dir=self.home, job_id=auth['job_id'])
        self.assertEqual(before, self.snapshot_nodes())

    def test_private_io_order_and_faults_are_observed_not_powerloss_proof(self):
        c = self.coordinator()
        self.seed()
        self.plan()
        self.authorization()
        events = []
        real_fsync, real_open, real_rename = os.fsync, os.open, os.rename
        def sync(fd):
            events.append(('sync-dir' if stat.S_ISDIR(os.fstat(fd).st_mode) else 'sync-file', None))
            return real_fsync(fd)
        def opened(path, flags, *args, **kwargs):
            if flags & os.O_CREAT:
                self.assertTrue(flags & os.O_EXCL)
                self.assertTrue(flags & os.O_NOFOLLOW)
                events.append(('create', Path(path).name))
            return real_open(path, flags, *args, **kwargs)
        def rename(source, target):
            self.assertEqual(('sync-dir', None), events[-1])
            events.append(('rename', Path(target).name))
            return real_rename(source, target)
        with mock.patch.object(c.os, 'open', side_effect=opened), mock.patch.object(c.os, 'fsync', side_effect=sync), mock.patch.object(c.os, 'rename', side_effect=rename):
            self.prepare()
        self.assertEqual([('rename', 'job.json')], [event for event in events if event[0] == 'rename'])
        self.assertEqual(('sync-dir', None), events[-1])
        for index, event in enumerate(events):
            if event[0] == 'create':
                self.assertEqual([('sync-file', None), ('sync-dir', None)], events[index + 1:index + 3])
        for fault in ['exclusive', 'fsync', 'fsync-file', 'fsync-after-rename', 'rename']:
            with self.subTest(fault=fault), self.tmp_fixture() as f:
                from contextlib import ExitStack
                f.seed()
                f.plan()
                auth = f.authorization()
                source = m._tree(f.sources)[0]
                renamed = [False]
                def failopen(path, flags, *args, **kwargs):
                    if flags & os.O_CREAT: raise OSError('injected exclusive-create failure')
                    return real_open(path, flags, *args, **kwargs)
                def tracked_rename(source, target):
                    result = real_rename(source, target)
                    renamed[0] = True
                    return result
                def failsync(fd):
                    if (fault == 'fsync' or fault == 'fsync-file' and stat.S_ISREG(os.fstat(fd).st_mode)
                            or fault == 'fsync-after-rename' and renamed[0]):
                        raise OSError('injected ' + fault + ' failure')
                    return real_fsync(fd)
                with ExitStack() as stack:
                    if fault == 'exclusive':
                        stack.enter_context(mock.patch.object(c.os, 'open', side_effect=failopen))
                    elif fault == 'rename':
                        stack.enter_context(mock.patch.object(c.os, 'rename', side_effect=OSError('injected rename failure')))
                    else:
                        stack.enter_context(mock.patch.object(c.os, 'fsync', side_effect=failsync))
                        if fault == 'fsync-after-rename':
                            stack.enter_context(mock.patch.object(c.os, 'rename', side_effect=tracked_rename))
                    with self.assertRaisesRegex(OSError, 'injected'): f.prepare()
                self.assertEqual(source, m._tree(f.sources)[0])
                self.assertFalse(f.store.exists())
                if (f.private / 'jobs').exists():
                    before = f.snapshot_nodes()
                    if (f.private / 'jobs' / auth['job_id'] / 'job.json').exists():
                        # Rename succeeded but parent fsync failed: reported error,
                        # complete visible bytes can only be accepted via validation.
                        self.assertEqual('prepared', f.prepare()['job']['phase'])
                    else:
                        with self.assertRaises((ValueError, OSError)): f.prepare()
                    self.assertEqual(before, f.snapshot_nodes())

    def tmp_fixture(self):
        from contextlib import contextmanager
        @contextmanager
        def isolated():
            fixture = AuthorityTests()
            fixture.setUp()
            try:
                yield fixture
            finally:
                fixture.doCleanups()
        return isolated()


if __name__ == '__main__':
    unittest.main()
