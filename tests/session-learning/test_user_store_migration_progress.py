"""Independent completed-store observations; no continuation permission."""
import copy
from contextlib import ExitStack, contextmanager
import json
import os
from pathlib import Path
import unittest
from unittest import mock

import test_user_store_project_completion_execution as completion

c, b, m, e = completion.c, completion.b, completion.m, completion.e


class CompleteStorePrefixTests(unittest.TestCase):
    def setUp(self):
        self.h = completion.ProjectCompletionExecutionTests()
        self.h.setUp()
        self.addCleanup(self.h.doCleanups)

    def require_observer(self):
        self.assertTrue(callable(getattr(b, '_observe_completed_store_prefix', None)),
                        'missing independent completed-store prefix observer')
        self.assertTrue(callable(getattr(c, '_validate_completed_prefix_file_map', None)),
                        'missing original-derived complete-prefix file-map codec')

    def setup_completed(self, *, configured=False):
        self.h.h.setup_prefix(configured=configured)
        self.f = self.h.h.f
        with self.h.h.lifetimes():
            self.h.publish()
        self.h.completed()
        self.assertEqual(set(), self.h.h.live)

    def request(self, **changes):
        request = self.h.h.request()
        request.pop('destination')
        request.update(changes)
        return request

    def observe(self, **changes):
        return b._observe_completed_store_prefix(**self.request(**changes))

    def files(self):
        return {p.relative_to(self.f.jobpath).as_posix(): p.read_bytes()
                for p in self.f.jobpath.rglob('*') if p.is_file()}

    def decode(self, files):
        return c._validate_completed_prefix_file_map(files,
            original_plan_raw=self.f.raw, original_plan_path=str(self.f.planfile),
            home_dir=self.f.home, job_id=self.f.job_id)

    @contextmanager
    def readonly(self, *, stable=True):
        before = self.f.snapshot_nodes()
        with ExitStack() as stack:
            for obj, names in ((c, ('_ownership', '_exclusive', '_mkdirs', '_fsync_directory')),
                    (b, ('_capture_baseline',)),
                    (e, ('_checked_writer_lock', '_posix_writer_lock', 'writer_lock',
                         'recover_transactions', '_apply_guarded_file_transaction',
                         'apply_file_transaction', '_atomic_write_bytes', 'init_user_store')),
                    (Path, ('mkdir', 'write_bytes', 'write_text')),
                    (os, ('replace', 'rename', 'unlink'))):
                for name in names:
                    if not stable and obj in (Path, os):
                        continue  # Deliberate fixture drift, never successful mocked proof.
                    stack.enter_context(mock.patch.object(obj, name, side_effect=AssertionError(name)))
            yield
        if stable:
            self.assertEqual(before, self.f.snapshot_nodes())

    def test_real_first_project_output_and_pure_longer_prefix(self):
        self.require_observer()
        self.setup_completed()
        with self.readonly():
            result = self.observe()
        self.assertEqual(('user', 'project'), result.completed)
        self.assertEqual('not-granted', result.authorization)
        state = self.decode(self.files())
        self.assertEqual(('user', 'project'), state.completed)
        self.assertEqual(self.f.transition['baselines'], state.baselines)
        for key in ('completed', 'baselines', 'observations', 'reader', 'phase', 'proof', 'skip'):
            with self.subTest(argument=key), self.assertRaises(TypeError):
                self.observe(**{key: {}})
        for reader in (c._read_prepared_inputs, c._read_forward_inputs,
                       c._read_completion_inputs, c._acquire_project_prefix):
            with self.subTest(fixed_reader=reader.__name__), self.readonly(), self.assertRaises(ValueError):
                reader(home_dir=self.f.home, job_id=self.f.job_id)
        with self.readonly(), self.assertRaises(ValueError):
            b._observe_committed_user_prefix(**self.request())

    @contextmanager
    def pure(self):
        with ExitStack() as stack:
            for obj, names in ((c, ('_path', '_read', '_read_checked', '_identity', '_ownership')),
                    (b, ('_capture_baseline', '_snapshot')),
                    (m, ('_tree', '_destination', '_fresh_plan')),
                    (Path, ('stat', 'lstat', 'exists', 'open', 'read_bytes', 'write_bytes', 'mkdir'))):
                for name in names:
                    stack.enter_context(mock.patch.object(obj, name, side_effect=AssertionError('pure: ' + name)))
            yield

    def pure_chain(self):
        """Three real reviewed source graphs; SYNTHETIC private claims only."""
        fixture = self.h.h.fixture
        self.f = f = fixture.f
        other = f.base / 'last-project'
        other.mkdir()
        destinations = ('user', 'a-first', 'z-last')
        for partition, destination in zip(('a' * 16, 'b' * 16, 'c' * 16), destinations):
            f.seed(partition)
            # Distinct original producer IDs and graph references BEFORE review.
            for path in (f.sources / partition).rglob('*.json'):
                value = json.loads(path.read_bytes())
                suffix = '.' + destination
                value['id'] += suffix
                if value['record_type'] == 'lesson':
                    for proof in value['provenance']:
                        proof['evidence_id'] += suffix
                elif value['record_type'] == 'case':
                    value['lesson_ids'] = [key + suffix for key in value['lesson_ids']]
                path.unlink()
                path.with_name(value['id'] + '.json').write_bytes(e._json_bytes(value))
        plan = m.build_plan(home_dir=f.home, project_roots={'z-last': other, 'a-first': f.project})
        for row in plan['records']:
            destination = destinations[('a' * 16, 'b' * 16, 'c' * 16).index(row['source']['partition'])]
            payload = copy.deepcopy(row['record'])
            if destination != 'user':
                if 'authority' in payload:
                    payload['authority'] = 'project'
                if payload['record_type'] == 'lesson':
                    payload['delivery']['instruction_path'] = 'AGENTS.md'
            row['review'] = dict(disposition='general' if destination == 'user' else 'project',
                reason='Explicit distinct graph review before approval', targets=[dict(
                    destination=destination, id=payload['id'], payload=payload,
                    publish_approved=destination != 'user')])
        fixture.save_job(plan)
        job, originals = f.prepared['job'], f.transition['baselines']
        summary, files, blobs, preceding = copy.deepcopy(job), {}, {}, []
        with self.pure():
            for index, name in enumerate(job['domain_order']):
                prepared = b._prepare_domain(plan, f.sha, name, baseline=originals[name])
                root = Path(plan['destinations'][name]['store' if name == 'user' else 'root'])
                identities = [dict(relative_to_confinement=path.relative_to(root).as_posix(),
                                   device=None, inode=None)
                              for path, after in sorted(prepared['changes'].items()) if after is not None]
                required = c._scaffold_paths(plan, job, originals, name, prepared)
                _, anchors = c._original_directory_facts(plan, job, originals)
                owned = []
                for offset, path in enumerate(required):
                    parent = anchors[path.parent]
                    pair = parent[0], 800000000 + index * 100 + offset
                    owned.append(dict(path=str(path), device=pair[0], inode=pair[1],
                        parent_path=str(path.parent), parent_device=parent[0], parent_inode=parent[1]))
                    anchors[path] = pair
                value, added = c._prefix_evidence(plan, job, originals, name,
                    str(index + 1) * 32, identities, tuple(preceding), owned)
                blobs.update(added)
                raw = e._json_bytes(value)
                receipt = e._json_bytes(c._prefix_completion(raw, plan, job, value, originals, tuple(preceding)))
                files['domains/' + name + '/prepared.json'] = raw
                files['domains/' + name + '/committed.json'] = receipt
                summary['phase'] = 'applying'
                summary['sequence'] += 1
                summary['domains'][name].update(state='prepared', prepared_sha256=c._sha(raw))
                summary['sequence'] += 1
                summary['domains'][name].update(state='committed', committed_sha256=c._sha(receipt))
                preceding.append(name)
        files.update({'approved-plan.json': f.raw,
            'authorization.json': f.authfile.read_bytes(), 'job.json': e._json_bytes(summary)})
        files.update({'blobs/' + digest: raw for digest, raw in blobs.items()})
        return files

    def test_pure_all_prefix_lengths_do_not_grant_publication(self):
        self.require_observer()
        files = self.pure_chain()
        saved = copy.deepcopy(files)
        with self.pure():
            state = self.decode(files)
        self.assertEqual(('user', 'a-first', 'z-last'), state.completed)
        self.assertEqual(saved, files)
        # Derive every shorter complete prefix and its exact reference union.
        for length in (1, 2):
            candidate = dict(files)
            summary = json.loads(files['job.json'])
            for name in state.completed[length:]:
                summary['domains'][name] = copy.deepcopy(state.original_job['domains'][name])
                candidate.pop('domains/' + name + '/prepared.json')
                candidate.pop('domains/' + name + '/committed.json')
            summary['sequence'] = length * 2
            candidate['job.json'] = e._json_bytes(summary)
            # Ask the shared derivation for its references, not production IO.
            with self.pure():
                derived = c._derive_completed_store_prefix(summary_raw=candidate['job.json'],
                    original_plan_raw=self.f.raw, authorization_raw=candidate['authorization.json'],
                    original_plan_path=str(self.f.planfile), home=self.f.home, job_id=self.f.job_id,
                    load_file=candidate.__getitem__)
                closed = dict(derived.closure[3])
                self.assertEqual(state.completed[:length], self.decode(closed).completed)
        # Nothing in this synthetic map was written into the real C1 job.
        self.assertEqual(0, c.inspect_job(home_dir=self.f.home, job_id=self.f.job_id)['job']['sequence'])
        with self.assertRaises((ValueError, OSError)):
            self.observe()

    def test_original_baselines_receipts_raw_layout_and_order_are_closed(self):
        self.require_observer()
        files = self.pure_chain()
        mutations = [lambda v: v.update(sequence=True), lambda v: v.update(sequence=4),
            lambda v: v.update(schema_version=True), lambda v: v.update(schema_version=9),
            lambda v: v.update(phase='finished'), lambda v: v['domain_order'].reverse(),
            lambda v: v['domains'].pop('a-first'),
            lambda v: v['domains']['user'].update(state='pending', prepared_sha256=None, committed_sha256=None),
            lambda v: v['domains']['a-first'].update(state='prepared'),
            lambda v: v['domains']['a-first'].update(state='verified-no-write'),
            lambda v: v['domains']['user'].update(inverse_prepared_sha256='0' * 64),
            lambda v: v['domains']['z-last'].update(committed_sha256='0' * 64),
            lambda v: v['history'].update(state='committed'),
            lambda v: v['readiness'].update(created_by_job=True),
            lambda v: v['rollback'].update(requested=True), lambda v: v.update(extra=1)]
        with self.pure():
            for index, mutate in enumerate(mutations):
                summary = json.loads(files['job.json'])
                mutate(summary)
                with self.subTest(summary=index), self.assertRaises(ValueError):
                    self.decode(dict(files, **{'job.json': e._json_bytes(summary)}))
            for malformed in (b'{"x":NaN}', b'{"x":1e999}', b'{"x":1,"x":1}', b'[]'):
                with self.subTest(malformed=malformed), self.assertRaises(ValueError):
                    self.decode(dict(files, **{'job.json': malformed}))
            for path in files:
                candidate = dict(files)
                candidate.pop(path)
                with self.subTest(missing=path), self.assertRaises(ValueError):
                    self.decode(candidate)
            for path in ('extra', 'domains/z-last/extra', 'blobs/' + '0' * 64):
                with self.subTest(extra=path), self.assertRaises(ValueError):
                    self.decode(dict(files, **{path: b'{}'}))
            for name in ('user', 'a-first', 'z-last'):
                path = 'domains/' + name + '/prepared.json'
                # Logically equivalent preparation still needs the exact RAW receipt pin.
                with self.subTest(raw=name), self.assertRaises(ValueError):
                    self.decode(dict(files, **{path: files[path] + b' '}))
                value = json.loads(files[path])
                value['destination'] = 'z-last' if name != 'z-last' else 'a-first'
                with self.subTest(order=name), self.assertRaisesRegex(ValueError, 'exact next'):
                    self.decode(dict(files, **{path: e._json_bytes(value)}))
                receipt_path = 'domains/' + name + '/committed.json'
                receipt = json.loads(files[receipt_path])
                receipt['schema_version'] = True
                with self.subTest(receipt=name), self.assertRaises(ValueError):
                    self.decode(dict(files, **{receipt_path: e._json_bytes(receipt)}))
            blob = next(key for key in files if key.startswith('blobs/'))
            with self.assertRaisesRegex(ValueError, 'SHA256'):
                self.decode(dict(files, **{blob: files[blob] + b' '}))
            self.assertEqual(64 * 1024 * 1024, c.PLAN_BYTES)
            self.assertEqual(256, c.MAX_DOMAINS)
            with mock.patch.object(c, 'PLAN_BYTES', len(self.f.raw) - 1), self.assertRaises(ValueError):
                self.decode(files)
            with mock.patch.object(c, 'MAX_DOMAINS', 2), self.assertRaises(ValueError):
                self.decode(files)
            with mock.patch.object(c, 'JOB_BYTES', len(files['job.json']) - 1), self.assertRaises(ValueError):
                self.decode(files)
            # Both manifests must carry identical, complete ORIGINAL baselines
            # and the correct preceding/appended names, even with valid rehashes.
            state = self.decode(files)
            for name in state.completed:
                path = 'domains/' + name + '/prepared.json'
                for side in ('expected_before', 'expected_after'):
                    for kind in ('missing-baseline', 'afterstate-original', 'prefix'):
                        candidate = dict(files)
                        value = json.loads(files[path])
                        reference = value[side]['transition_blob']
                        manifest = json.loads(files[reference])
                        if kind == 'missing-baseline':
                            manifest['baselines'].pop('z-last')
                        elif kind == 'afterstate-original':
                            manifest['baselines']['user']['files'].append(
                                dict(path='index.md', sha256='0' * 64, blob='blobs/' + '0' * 64))
                        else:
                            manifest['completed'] = list(reversed(state.completed))
                        raw = e._json_bytes(manifest)
                        new_ref = 'blobs/' + c._sha(raw)
                        candidate[new_ref] = raw
                        value[side]['transition_blob'] = new_ref
                        candidate[path] = e._json_bytes(value)
                        with self.subTest(name=name, side=side, kind=kind), self.assertRaises(ValueError):
                            self.decode(candidate)

    def test_physical_prefix_layout_is_closed(self):
        self.require_observer()
        self.setup_completed()
        f = self.f
        # Exact file descriptor, permissions and tree closure, without world mocks.
        for relative in ('job.json', 'domains/user/prepared.json', 'domains/project/committed.json',
                         next(key for key in self.files() if key.startswith('blobs/'))):
            path = f.jobpath / relative
            raw = path.read_bytes()
            for kind in ('missing', 'symlink', 'hardlink', 'mode'):
                donor = f.base / 'donor'
                donor.write_bytes(raw)
                donor.chmod(0o600)
                if kind == 'mode':
                    path.chmod(0o644)
                else:
                    path.unlink()
                    if kind == 'symlink':
                        path.symlink_to(donor)
                    elif kind == 'hardlink':
                        os.link(donor, path)
                try:
                    with self.subTest(relative=relative, kind=kind), self.readonly(), self.assertRaises((ValueError, OSError)):
                        self.observe()
                finally:
                    if path.exists() or path.is_symlink():
                        path.unlink()
                    path.write_bytes(raw)
                    path.chmod(0o600)
                    donor.unlink()
        for relative in ('.job.json.completing', 'domains/project/extra', 'blobs/' + '0' * 64):
            path = f.jobpath / relative
            path.write_bytes(b'{}')
            path.chmod(0o600)
            try:
                with self.subTest(extra=relative), self.readonly(), self.assertRaises(ValueError):
                    self.observe()
            finally:
                path.unlink()
        for relative in ('extra', 'domains/other', 'domains/project/extra'):
            path = f.jobpath / relative
            path.mkdir(mode=0o700)
            try:
                with self.subTest(empty_directory=relative), self.readonly(), self.assertRaises(ValueError):
                    self.observe()
            finally:
                path.rmdir()
        for relative in ('blobs', 'domains', 'domains/project'):
            path = f.jobpath / relative
            path.chmod(0o755)
            try:
                with self.subTest(directory_mode=relative), self.readonly(), self.assertRaises(ValueError):
                    self.observe()
            finally:
                path.chmod(0o700)
        # Physical fanout checked against the same finite shared bound.
        with mock.patch.object(c, 'MAX_ITEMS', 4), self.assertRaises(ValueError):
            self.observe()
        for action in ('rollback', True, None, []):
            with self.subTest(action=action), self.readonly(), self.assertRaises(ValueError):
                self.observe(action=action)
        for change in (dict(authorization_file=f.jobpath / 'authorization.json'),
                dict(approved_plan_file_sha256='0' * 64), dict(job_id='0' * 64),
                dict(original_raw=f.raw + b' ')):
            with self.subTest(change=change), self.readonly(), self.assertRaises(ValueError):
                self.observe(**change)
        with self.readonly():
            self.assertEqual(('user', 'project'), self.observe().completed)

    def refuse_drift(self, path, raw):
        before = path.read_bytes() if path.exists() else None
        path.write_bytes(raw)
        try:
            with self.readonly(), self.assertRaises(ValueError):
                self.observe()
        finally:
            if before is None:
                path.unlink()
            else:
                path.write_bytes(before)

    def test_whole_prefix_world_sources_and_ownership_union_are_real(self):
        self.require_observer()
        self.setup_completed(configured=True)
        f, h = self.f, self.h.h
        seen, world = [], b._domain_poststate_body
        def actual(**kwargs):
            seen.append(kwargs['destination'])
            return world(**kwargs)
        with self.readonly(), mock.patch.object(b, '_domain_poststate_body', side_effect=actual):
            self.observe()
        self.assertEqual(['user', 'project', 'user', 'project'], seen)
        for name in ('user', 'project'):
            store = Path(f.original['destinations'][name]['store'])
            paths = [next((store / 'lessons').glob('*.json')), store / 'index.md',
                     next((store / '.import-completions').glob('*.json')),
                     Path(f.original['destinations'][name]['root']) / 'CLAUDE.md']
            for path in paths:
                with self.subTest(store=name, drift=path.name):
                    self.refuse_drift(path, (path.read_bytes() if path.exists() else b'') + b' ')
            marker = next((store / '.import-completions').glob('*.json'))
            value = json.loads(marker.read_bytes())
            self.refuse_drift(marker, json.dumps(value, indent=2).encode())
        for kind in ('raw-handoff', 'configuration-owner', 'reference-only', 'current-receipt'):
            path = f.protected(h.retained_fixture, kind)
            with self.subTest(source=kind):
                self.refuse_drift(path, path.read_bytes() + b' ')
        # Each store's owned rows are checked separately before their union.
        state = self.decode(self.files())
        paths = c._locations(state.plan, f.home, f.sha, f.planfile, f.authfile)
        claims = copy.deepcopy(state.evidence)
        claims['project']['owned_directories'][0]['inode'] = claims['user']['owned_directories'][0]['inode']
        with self.assertRaises(ValueError):
            c._check_completed_store_bindings(state.plan, state.original_job, state.baselines,
                                              paths, state.completed, claims)
        for name in state.completed:
            owned = state.evidence[name]['owned_directories']
            if not owned:
                continue
            path = Path(owned[-1]['path'])
            stash = path.with_name(path.name + '.original')
            path.rename(stash)
            path.mkdir(mode=0o700)
            try:
                with self.subTest(owned_inode=name), self.readonly(), self.assertRaises(ValueError):
                    self.observe()
            finally:
                path.rmdir()
                stash.rename(path)
        with self.readonly():
            self.observe()

    def test_original_and_owned_directory_pins_survive_logically_identical_world(self):
        self.require_observer()
        self.setup_completed()
        f = self.f
        state = self.decode(self.files())
        transition = dict(schema_version=1, kind='committed-prefix-v1',
                          completed=list(state.completed), baselines=state.baselines)
        # Preserve all bytes and descendant inodes, replacing ONLY each checked
        # directory inode. Ordinary logical C2 remains valid in every case.
        targets = [(name, Path(state.evidence[name]['owned_directories'][-1]['path']))
                   for name in state.completed]
        targets.extend([('original-project-root', f.project),
                        ('original-nearest-parent', f.store.parent)])
        for label, path in targets:
            stash = f.base / ('pinned-directory-' + label)
            path.rename(stash)
            path.mkdir(mode=0o700)
            for child in stash.iterdir():
                child.rename(path / child.name)
            try:
                with self.subTest(pin=label):
                    self.assertEqual(state.completed, m._validate_transition(f.raw, f.sha,
                        transition, home_dir=f.home).completed)
                    with self.readonly(), self.assertRaisesRegex(ValueError, 'identity|anchor|parent'):
                        self.observe()
            finally:
                for child in path.iterdir():
                    child.rename(stash / child.name)
                path.rmdir()
                stash.rename(path)
        with self.readonly():
            self.observe()

    def test_real_user_prefix_initial_ready_and_fresh_authority(self):
        self.require_observer()
        f = self.h.h.f
        f.job()  # Existing store and real initial-ready blob, pending project.
        self.f = f
        ready_path = f.store / 'ready.json'
        ready = ready_path.read_bytes()
        self.h.h.fixture.producer.publish()
        with self.readonly():
            result = self.observe()
        self.assertEqual(('user',), result.completed)
        self.assertEqual(ready, ready_path.read_bytes())
        self.assertEqual(ready, result.state.blobs[c._sha(ready)])
        self.assertEqual('pending', json.loads(result.state.closure[0])['domains']['project']['state'])
        # External assertions and actual original locator remain independent.
        authraw = f.authfile.read_bytes()
        auth = json.loads(authraw)
        auth['review_reference'] += ' changed'
        self.refuse_drift(f.authfile, e._json_bytes(auth))
        f.planfile.unlink()
        try:
            with self.readonly(), self.assertRaises(ValueError):
                self.observe(action='apply')
            with self.readonly():
                retained = self.observe(action='resume')
            self.assertEqual('missing', retained.inputs.original_plan_status)
        finally:
            f.planfile.write_bytes(f.raw)
        # A meaning-preserving entire authority + prefix substitution is valid
        # before entry, but must not replace captured invocation memory.
        body, fired = b._completed_store_world_body, []
        def substitute(**kwargs):
            body(**kwargs)
            if fired:
                return
            fired.append(True)
            newraw = e._json_bytes(auth)
            f.authfile.write_bytes(newraw)
            retained_path = f.jobpath / 'authorization.json'
            retained_path.write_bytes(newraw)
            state = kwargs['state']
            original = copy.deepcopy(state.original_job)
            original['authorization_sha256'] = c._sha(newraw)
            self.repin_chain(state._replace(original_job=original), transaction_digit='f')
        with self.readonly(stable=False), mock.patch.object(b, '_completed_store_world_body', side_effect=substitute):
            with self.assertRaisesRegex(ValueError, 'raw closure'):
                self.observe()
        self.assertEqual([True], fired)
        with self.readonly():
            self.observe()
        # Same-byte private inode replacement is not a stable physical capture.
        path = f.jobpath / 'domains/user/committed.json'
        raw, fired = path.read_bytes(), []
        def inode_changed(**kwargs):
            body(**kwargs)
            if not fired:
                fired.append(True)
                stash = path.with_name('old-receipt')
                path.rename(stash)
                path.write_bytes(raw)
                path.chmod(0o600)
                stash.unlink()
        with self.readonly(stable=False), mock.patch.object(b, '_completed_store_world_body', side_effect=inode_changed):
            with self.assertRaisesRegex(ValueError, 'physical'):
                self.observe()
        self.assertEqual([True], fired)

    def test_foreign_declared_and_source_only_journals_remain_real(self):
        self.require_observer()
        for declared in (False, True):
            h = self.h.h
            if declared:
                h.fresh()
            fixture, pending, stash = h.setup_foreign_prefix(declared)
            self.f = h.f
            # The accepted recipe produced a genuine failed-rollback journal;
            # while stashed, original canonical bytes/pins are still valid.
            with h.lifetimes():
                self.h.publish()
            with self.readonly():
                self.observe()
            stash.rename(pending)
            try:
                with self.subTest(declared=declared), self.readonly(), self.assertRaises(ValueError):
                    self.observe()
            finally:
                pending.rename(stash)
            # Restore the same real foreign journal after the first positive
            # whole-world proof. The second ordinary C2 must see it again.
            body, fired = b._completed_store_world_body, []
            def late(**kwargs):
                body(**kwargs)
                if not fired:
                    fired.append(True)
                    stash.rename(pending)
            try:
                with self.readonly(stable=False), mock.patch.object(b, '_completed_store_world_body', side_effect=late):
                    with self.subTest(late_declared=declared), self.assertRaises(ValueError):
                        self.observe()
                self.assertEqual([True], fired)
            finally:
                if pending.exists():
                    pending.rename(stash)

    def repin_chain(self, state, *, transaction_digit):
        """Meaning-preserving, fully rederived private RAW substitution."""
        summary, blobs = copy.deepcopy(state.original_job), {}
        if state.original_job['initial_ready']['existed']:
            key = state.original_job['initial_ready']['raw_sha256']
            blobs[key] = state.blobs[key]
        preceding, files = [], {}
        for name in state.completed:
            old = state.evidence[name]
            value, added = c._prefix_evidence(state.plan, state.original_job, state.baselines,
                name, transaction_digit * 32, old['expected_before']['journal']['target_identities'],
                tuple(preceding), old['owned_directories'])
            blobs.update(added)
            # Noncanonical key order remains logically equivalent but RAW-distinct.
            raw = b' \n' + json.dumps(dict(reversed(list(value.items()))), indent=2).encode()
            receipt = e._json_bytes(c._prefix_completion(raw, state.plan, state.original_job,
                value, state.baselines, tuple(preceding)))
            files['domains/' + name + '/prepared.json'] = raw
            files['domains/' + name + '/committed.json'] = receipt
            summary['phase'] = 'applying'
            summary['sequence'] += 1
            summary['domains'][name].update(state='prepared', prepared_sha256=c._sha(raw))
            summary['sequence'] += 1
            summary['domains'][name].update(state='committed', committed_sha256=c._sha(receipt))
            preceding.append(name)
        files['job.json'] = e._json_bytes(summary)
        files.update({'blobs/' + key: raw for key, raw in blobs.items()})
        for path in (self.f.jobpath / 'blobs').iterdir():
            if 'blobs/' + path.name not in files:
                path.unlink()
        for relative, raw in files.items():
            path = self.f.jobpath / relative
            path.write_bytes(raw)
            path.chmod(0o600)
        return self.decode(self.files())  # Independently valid, not a fabricated API response.

    def test_repinned_equivalent_before_entry_but_not_after_capture(self):
        self.require_observer()
        self.setup_completed()
        state = self.decode(self.files())
        self.repin_chain(state, transaction_digit='d')
        with self.readonly():
            self.observe()  # Option A does not authenticate historical metadata.
        body, fired = b._completed_store_world_body, []
        def substitute(**kwargs):
            body(**kwargs)
            if not fired:
                fired.append(True)
                self.repin_chain(kwargs['state'], transaction_digit='e')
        with self.readonly(stable=False), mock.patch.object(b, '_completed_store_world_body', side_effect=substitute):
            with self.assertRaisesRegex(ValueError, 'raw closure'):
                self.observe()
        self.assertEqual([True], fired)
        with self.readonly():
            self.observe()
        # Drift after the FIRST positive proof is caught by the SECOND real proof.
        path = next(self.f.sources.rglob('*.json'))
        original, calls = path.read_bytes(), []
        def late(**kwargs):
            body(**kwargs)
            calls.append(True)
            if len(calls) == 1:
                path.write_bytes(original + b' ')
        try:
            with self.readonly(stable=False), mock.patch.object(b, '_completed_store_world_body', side_effect=late):
                with self.assertRaises(ValueError):
                    self.observe()
            self.assertEqual([True], calls)
        finally:
            path.write_bytes(original)


if __name__ == '__main__':
    unittest.main()
