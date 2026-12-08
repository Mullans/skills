"""Independent completed-store observations; no continuation permission."""
import copy
from contextlib import ExitStack, contextmanager
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from typing import Any, cast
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


class NextStoreJobIdLocatorTests(unittest.TestCase):
    """Reject invalid locators without constructing a real producer prefix."""

    def setUp(self):
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.home = Path(temporary.name)
        self.raw = b'{}'  # Intentionally not a migration plan: rejection comes first.
        self.approved = c._sha(self.raw)

    def snapshot(self):
        return {path.relative_to(self.home).as_posix(): (
                    path.stat().st_ino, path.stat().st_mode,
                    path.read_bytes() if path.is_file() else None)
                for path in (self.home, *self.home.rglob('*'))}

    def refuse(self, job_id):
        before = self.snapshot()
        with mock.patch.object(c, '_ownership', side_effect=AssertionError('private ownership before job-ID validation')) as owner, \
                mock.patch.object(b, '_observe_completed_store_prefix',
                    side_effect=AssertionError('prefix acquisition before job-ID validation')) as observer:
            try:
                with self.assertRaises(ValueError):
                    b._publish_and_complete_next_store(original_raw=self.raw,
                        approved_plan_file_sha256=self.approved, home_dir=self.home,
                        destination='project', job_id=job_id,
                        authorization_file=self.home / 'external-authorization.json', action='apply')
            finally:
                self.assertEqual(before, self.snapshot())
                observer.assert_not_called()
            owner.assert_not_called()

    def test_invalid_job_id_locator_refuses_before_ownership(self):
        for job_id in (None, True, [], ['job'], {}, {'job': 'id'}, 1,
                       b'a' * 64, Path('a' * 64), 'invalid-digest'):
            with self.subTest(job_id=job_id):
                self.refuse(job_id)

    def test_wrong_derived_job_id_locator_refuses_before_ownership(self):
        expected = c._job_id(self.approved, self.home)
        wrong = ('0' if expected[0] != '0' else '1') + expected[1:]
        self.refuse(wrong)


class NextStorePublicationTests(unittest.TestCase):
    """Real producer chain, composed helpers (no inherited discovery)."""

    def review_three_graphs(self, fixture, *, absent_root, initial_ready=False):
        """Real inputs only: no synthetic prefix/evidence generation here."""
        f = fixture.f
        if initial_ready:
            for folder in ('lessons', 'evidence', 'cases', '.import-completions', '.transactions'):
                (f.store / folder).mkdir(parents=True, exist_ok=True)
            (f.store / 'ready.json').write_bytes(e._json_bytes(e.USER_STORE_READY) + b' ')
        other = f.base / 'last-project'
        if not absent_root:
            other.mkdir()
        names, partitions = ('user', 'a-first', 'z-last'), ('a' * 16, 'b' * 16, 'c' * 16)
        for partition, name in zip(partitions, names):
            f.seed(partition)
            for path in (f.sources / partition).rglob('*.json'):
                value = json.loads(path.read_bytes())
                value['id'] += '.' + name
                if value['record_type'] == 'lesson':
                    for proof in value['provenance']:
                        proof['evidence_id'] += '.' + name
                elif value['record_type'] == 'case':
                    value['lesson_ids'] = [key + '.' + name for key in value['lesson_ids']]
                path.unlink()
                path.with_name(value['id'] + '.json').write_bytes(e._json_bytes(value))
        plan = m.build_plan(home_dir=f.home, project_roots={'z-last': other, 'a-first': f.project})
        for row in plan['records']:
            name = names[partitions.index(row['source']['partition'])]
            payload = copy.deepcopy(row['record'])
            if name != 'user':
                if 'authority' in payload:
                    payload['authority'] = 'project'
                if payload['record_type'] == 'lesson':
                    payload['delivery']['instruction_path'] = 'AGENTS.md'
            row['review'] = dict(disposition='general' if name == 'user' else 'project',
                reason='Explicit distinct graph review before approval', targets=[dict(
                    destination=name, id=payload['id'], payload=payload, publish_approved=name != 'user')])
        fixture.save_job(plan)

    def setup_chain(self, *, configured=False, large=False, foreign=None, absent_root=False,
                    zero_next=False, first_via_next=False, initial_ready=False):
        self.h = completion.ProjectCompletionExecutionTests()
        self.h.setUp()
        self.addCleanup(self.h.doCleanups)
        fixture = self.h.h.fixture
        f = fixture.f
        if large:
            save_plan_file = f.save
            def padded(plan):
                save_plan_file(plan)
                raw = f.planfile.read_bytes()
                raw += b' ' * (17 * 1024 * 1024 - len(raw))
                f.planfile.write_bytes(raw)
                f.sha = c._sha(raw)
            patcher = mock.patch.object(f, 'save', side_effect=padded)
            patcher.start()
            self.addCleanup(patcher.stop)
        if configured:
            save = fixture.save_job
            def extended(plan):
                first = f.base / 'first-project'
                first.mkdir()
                f.seed('c' * 16)
                for path in (f.sources / ('c' * 16)).rglob('*.json'):
                    value = json.loads(path.read_bytes())
                    value['id'] += '.first'
                    if value['record_type'] == 'lesson':
                        for proof in value['provenance']:
                            proof['evidence_id'] += '.first'
                    elif value['record_type'] == 'case':
                        value['lesson_ids'] = [key + '.first' for key in value['lesson_ids']]
                    path.unlink()
                    path.with_name(value['id'] + '.json').write_bytes(e._json_bytes(value))
                roots = {'a-first': first, 'z-last': f.project}
                if foreign:
                    roots['zz-foreign'] = next(iter(plan['source_project_roots'].values()))
                fresh = m.build_plan(home_dir=f.home, project_roots=roots,
                                     source_project_roots=plan['source_project_roots'])
                reviews = {json.dumps(row['source'], sort_keys=True): row['review'] for row in plan['records']}
                for row in fresh['records']:
                    key = json.dumps(row['source'], sort_keys=True)
                    if key in reviews:
                        row['review'] = copy.deepcopy(reviews[key])
                        for target in row['review']['targets']:
                            if target['destination'] == 'project':
                                target['destination'] = 'z-last'
                    else:
                        payload = copy.deepcopy(row['record'])
                        if 'authority' in payload:
                            payload['authority'] = 'project'
                        if payload['record_type'] == 'lesson':
                            payload['delivery']['instruction_path'] = 'AGENTS.md'
                        row['review'] = dict(disposition='project', reason='Explicit first project review',
                            targets=[dict(destination='a-first', id=payload['id'], payload=payload, publish_approved=True)])
                for field in ('receipts', 'historical_links'):
                    self.assertEqual(len(plan[field]), len(fresh[field]))
                    for old, new in zip(plan[field], fresh[field]):
                        self.assertEqual({k: v for k, v in old.items() if k != 'review'},
                                         {k: v for k, v in new.items() if k != 'review'})
                        new['review'] = copy.deepcopy(old['review'])
                if zero_next:
                    for row in fresh['records']:
                        for target in row['review']['targets']:
                            if target['destination'] == 'z-last':
                                target['destination'] = 'a-first'
                                row['review']['disposition'] = 'project'
                validation = m.validate_plan(fresh, home_dir=f.home)
                self.assertTrue(validation['complete'], validation['errors'])
                save(fresh)
            with mock.patch.object(fixture, 'save_job', side_effect=extended):
                self.retained = fixture.configured(declared=foreign is None)
        else:
            self.review_three_graphs(fixture, absent_root=absent_root, initial_ready=initial_ready)
        self.f = f
        self.oracle = b._prepare_domain(f.original, f.sha, 'z-last',
            baseline=copy.deepcopy(f.transition['baselines']['z-last']))
        fixture.producer.publish()
        if foreign is not None:
            f.evidence = json.loads((f.jobpath / 'domains/user/prepared.json').read_bytes())
            f.foreign_pending(self.retained)
            self.pending = self.retained.store / '.transactions'
            self.stash = f.base / 'foreign-stash'
            self.pending.rename(self.stash)
        first_publisher = b._publish_and_complete_next_store if first_via_next else b._publish_and_complete_first_project
        first_publisher(**self.request(destination='a-first'))
        self.prior = {p: (p.read_bytes(), p.stat().st_ino) for p in f.jobpath.rglob('*')
                      if p.is_file() and p.name != 'job.json'}
        self.sources = f.subtree(f.sources)
        self.prior_stores = {name: f.subtree(Path(f.original['destinations'][name]['store']))
                             for name in ('user', 'a-first')}

    def request(self, **changes):
        return dict(dict(self.h.h.fixture.locators(), destination='z-last'), **changes)

    def files(self):
        return {p.relative_to(self.f.jobpath).as_posix(): p.read_bytes()
                for p in self.f.jobpath.rglob('*') if p.is_file()}

    def decode(self, files):
        return c._validate_completed_prefix_file_map(files,
            original_plan_raw=self.f.raw, original_plan_path=str(self.f.planfile),
            home_dir=self.f.home, job_id=self.f.job_id)

    def publish(self, **changes):
        publisher = getattr(b, '_publish_and_complete_next_store', None)
        self.assertTrue(callable(publisher), 'missing reusable exact-next project-store publisher')
        return publisher(**dict(self.request(), **changes))

    def assert_prior(self, *, sources=True, private=True):
        f = self.f
        if private:
            for path, old in self.prior.items():
                self.assertEqual(old, (path.read_bytes(), path.stat().st_ino))
        if sources:
            self.assertEqual(self.sources, f.subtree(f.sources))
        for name, old in self.prior_stores.items():
            self.assertEqual(old, f.subtree(Path(f.original['destinations'][name]['store'])))

    def assert_selected(self, *, published):
        f = self.f
        root = Path(f.original['destinations']['z-last']['root'])
        store = root / '.session-learning'
        files, contexts = b._baseline_bytes(f.original, 'z-last', f.transition['baselines']['z-last'])
        before = {store / key: raw for key, raw in files.items()}
        before.update({root / key: raw for key, raw in contexts.items()})
        for path, after in self.oracle['changes'].items():
            self.assertEqual(after if published else before.get(path), path.read_bytes() if path.exists() else None)
        self.assertFalse((store / '.transactions').exists())

    @contextmanager
    def lifetimes(self):
        f, live, fds = self.f, set(), []
        root = Path(f.original['destinations']['z-last']['root'])
        identity = c._identity(root) if root.exists() else None
        ownership, lock, core, owner, exclusive = c._ownership, e._posix_writer_lock, e._apply_guarded_file_transaction, c._owned_next_project_completion, c._exclusive
        self.saved, self.core_calls, self.active_calls, self.proofs = [], 0, 0, []
        poststate = b._domain_poststate_body
        def checked():
            self.assertEqual({'private', 'project'}, live)
            self.assertEqual(1, len(fds))
            info = os.fstat(fds[0])
            self.assertTrue(c.stat.S_ISDIR(info.st_mode))
            self.assertEqual(identity, (info.st_dev, info.st_ino))
        @contextmanager
        def private(base):
            self.assertEqual(set(), live)
            with ownership(base):
                live.add('private')
                try:
                    yield
                finally:
                    live.remove('private')
        @contextmanager
        def canonical(path, deadline):
            nonlocal identity
            self.assertEqual(root, Path(path))
            self.assertEqual({'private'}, live)
            with lock(path, deadline) as fd:
                if identity is None:
                    identity = c._identity(root)
                fds.append(fd)
                live.add('project')
                try:
                    yield fd
                finally:
                    checked()
                    live.remove('project')
        @contextmanager
        def holding(**kwargs):
            with owner(**kwargs) as held:
                checked()
                self.saved.append(held)
                yield held
        def transaction(*args, **kwargs):
            checked()
            self.core_calls += 1
            callback = kwargs['active_validator']
            def active(actual):
                checked()
                self.active_calls += 1
                return callback(actual)
            kwargs['active_validator'] = active
            result = core(*args, **kwargs)
            checked()
            return result
        def write(path, raw):
            checked()
            return exclusive(path, raw)
        def domain_proof(**kwargs):
            if fds:
                checked()
                self.proofs.append((json.loads((f.jobpath / 'job.json').read_bytes())['sequence'], kwargs['destination']))
            return poststate(**kwargs)
        with mock.patch.object(c, '_ownership', side_effect=private), \
                mock.patch.object(e, '_posix_writer_lock', side_effect=canonical), \
                mock.patch.object(e, '_apply_guarded_file_transaction', side_effect=transaction), \
                mock.patch.object(c, '_owned_next_project_completion', side_effect=holding), \
                mock.patch.object(c, '_exclusive', side_effect=write), \
                mock.patch.object(b, '_domain_poststate_body', side_effect=domain_proof):
            try:
                yield checked
            finally:
                self.assertEqual(set(), live)
                for fd in fds:
                    with self.assertRaises(OSError):
                        os.fstat(fd)
                for held in self.saved:
                    for guard in (held.prewrite, held.after_cleanup, lambda: held.active(object())):
                        with self.assertRaisesRegex(ValueError, 'no longer belongs'):
                            guard()

    def test_second_project_actual_core_fd_completion_and_original_oracle(self):
        self.setup_chain()
        with self.lifetimes():
            result = self.publish()
        self.assertEqual(1, self.core_calls)
        self.assertEqual(1, self.active_calls)
        for sequence in (5, 6):
            for name in ('user', 'a-first'):
                self.assertIn((sequence, name), self.proofs)
        self.assertEqual('published-recorded', result['status'])
        state = c._acquire_completed_store_prefix(home_dir=self.f.home, job_id=self.f.job_id)
        self.assertEqual(('user', 'a-first', 'z-last'), state.completed)
        self.assertEqual(self.f.transition['baselines'], state.baselines)
        for path, raw in self.oracle['changes'].items():
            self.assertEqual(raw, path.read_bytes() if path.exists() else None)
        for path, old in self.prior.items():
            self.assertEqual(old, (path.read_bytes(), path.stat().st_ino))
        self.assertEqual(self.sources, self.f.subtree(self.f.sources))
        committed = json.loads((self.f.jobpath / 'domains/z-last/committed.json').read_bytes())
        prepared = (self.f.jobpath / 'domains/z-last/prepared.json').read_bytes()
        inventory = sorted(self.oracle['inventory'].values(), key=lambda row: row['path'])
        revision = dict(schema_version=1, inventory_sha256=m._hash(inventory),
            context_sha256=m._hash(self.oracle['context_surfaces']),
            domain_id=m._hash([self.f.original['destinations']['z-last']['root'],
                              self.f.original['destinations']['z-last']['store']]))
        post = dict(inventory=inventory, context_surfaces=self.oracle['context_surfaces'], domain_revision=revision)
        self.assertEqual(dict(schema_version=1, job_id=self.f.job_id, destination='z-last',
            prepared_sha256=c._sha(prepared), import_id=json.loads(prepared)['import_id'],
            domain_revision=revision, poststate_sha256=c._sha(e._json_bytes(post))), committed)
        before = self.f.snapshot_nodes()
        with mock.patch.object(c, '_ownership', side_effect=AssertionError('readonly ownership')), \
                mock.patch.object(c, '_exclusive', side_effect=AssertionError('readonly private IO')):
            request = self.request()
            request.pop('destination')
            self.assertEqual(('user', 'a-first', 'z-last'), b._observe_completed_store_prefix(**request).completed)
        with mock.patch.object(e, '_apply_guarded_file_transaction', side_effect=AssertionError('reapplication')):
            with self.assertRaises(ValueError):
                self.publish()
        self.assertEqual(before, self.f.snapshot_nodes())

    def test_existing_initial_ready_raw_is_unchanged_through_continuation(self):
        self.setup_chain(initial_ready=True)
        f = self.f
        ready = f.store / 'ready.json'
        before = ready.read_bytes(), ready.stat().st_ino
        with self.lifetimes():
            self.publish()
        self.assertEqual(before, (ready.read_bytes(), ready.stat().st_ino))
        state = c._acquire_completed_store_prefix(home_dir=f.home, job_id=f.job_id)
        self.assertEqual(before[0], state.blobs[c._sha(before[0])])
        self.assertTrue(state.original_job['initial_ready']['existed'])
        self.assertEqual(state.original_job['readiness'], json.loads(state.closure[0])['readiness'])
        self.assert_prior()
        self.assert_selected(published=True)

    def test_second_project_configured_and_exact_17mib(self):
        self.setup_chain(configured=True, large=True)
        with self.lifetimes():
            self.publish()
        self.assertEqual(17 * 1024 * 1024, len(self.f.raw))
        self.assertEqual(self.f.raw, (self.f.jobpath / 'approved-plan.json').read_bytes())
        self.assert_selected(published=True)
        self.assert_prior()

    def test_absent_selected_project_root_is_exclusively_created_then_checked(self):
        self.setup_chain(absent_root=True)
        root = Path(self.f.original['destinations']['z-last']['root'])
        self.assertFalse(root.exists())
        with self.lifetimes():
            self.publish()
        self.assertEqual(1, self.core_calls)
        self.assert_selected(published=True)
        self.assert_prior()

    def test_user_only_prefix_uses_same_writer_and_zero_target_next_refuses(self):
        self.setup_chain(first_via_next=True)
        with self.lifetimes():
            self.publish()
        self.assert_selected(published=True)
        self.assert_prior()
        self.setup_chain(configured=True, zero_next=True)
        before = self.f.snapshot_nodes()
        with mock.patch.object(e, '_apply_guarded_file_transaction', side_effect=AssertionError('zero-target core')):
            with self.assertRaisesRegex(ValueError, 'no-write'):
                self.publish()
        self.assertEqual(before, self.f.snapshot_nodes())

    def test_prewrite_active_cleanup_and_all_prior_store_proofs(self):
        self.setup_chain(configured=True)
        f = self.f
        # Both prior stores' complete actual inventory/context/RAW marker/graph
        # are indispensable at admission, before any selected scaffold or core.
        targets = []
        for name in ('user', 'a-first'):
            store = Path(f.original['destinations'][name]['store'])
            targets.extend([next((store / 'lessons').glob('*.json')), store / 'index.md',
                next((store / '.import-completions').glob('*.json')),
                Path(f.original['destinations'][name]['root']) / 'CLAUDE.md'])
        targets.extend(f.protected(self.retained, kind) for kind in
                       ('raw-handoff', 'configuration-owner', 'reference-only', 'current-receipt'))
        for path in targets:
            original = path.read_bytes() if path.exists() else None
            path.write_bytes((original or b'') + b' ')
            before = f.snapshot_nodes()
            try:
                with self.subTest(drift=path.name), self.assertRaises(ValueError):
                    self.publish()
                self.assertEqual(before, f.snapshot_nodes())
            finally:
                path.unlink() if original is None else path.write_bytes(original)
        for phase in ('prewrite', 'active', 'cleanup'):
            self.setup_chain()
            f, fired = self.f, []
            source = next(f.sources.rglob('*.json'))
            raw = source.read_bytes()
            obj, name = ((b, '_writing_prefix_prewrite') if phase == 'prewrite' else
                         (m, '_validate_next_store_active_transition') if phase == 'active' else
                         (b, '_writing_prefix_clean'))
            actual = getattr(obj, name)
            def drift(*args, **kwargs):
                value = actual(*args, **kwargs)
                if not fired:
                    fired.append(True)
                    source.write_bytes(raw + b' ')
                return value
            with self.subTest(phase=phase), self.lifetimes(), mock.patch.object(obj, name, side_effect=drift):
                with self.assertRaises(ValueError):
                    self.publish()
            self.assertEqual([True], fired)
            self.assertEqual(0 if phase == 'prewrite' else 1, self.core_calls)
            self.assert_prior(sources=False)
            self.assert_selected(published=phase == 'cleanup')

    def test_foreign_declared_and_source_only_journals_at_repeated_queries(self):
        for declared in (True, False):
            self.setup_chain(configured=True, foreign=declared)
            f = self.f
            pending, stash = self.pending, self.stash
            tree, build, core = m._tree, m._build_plan, e._apply_guarded_file_transaction
            state, injected, foreign_raw = {'in_plan': False, 'queries': 0}, [], []
            def planner(**kwargs):
                state['in_plan'] = True
                try:
                    return build(**kwargs)
                finally:
                    state['in_plan'] = False
            def inventory(root):
                selected = self.retained.store if declared else pending
                if state['in_plan'] and root == selected:
                    state['queries'] += 1
                    if state['queries'] == (2 if declared else 1) and not injected:
                        stash.rename(pending)
                        foreign_raw.append(f.subtree(pending))
                        injected.append(True)
                return tree(root)
            def transaction(*args, **kwargs):
                callback = kwargs['active_validator']
                def active(actual):
                    callback(actual)  # Real positive own journal and whole prefix.
                    with mock.patch.object(m, '_build_plan', side_effect=planner), \
                            mock.patch.object(m, '_tree', side_effect=inventory):
                        return callback(actual)
                kwargs['active_validator'] = active
                return core(*args, **kwargs)
            with self.subTest(declared=declared), self.lifetimes(), \
                    mock.patch.object(e, '_apply_guarded_file_transaction', side_effect=transaction):
                with self.assertRaises(ValueError):
                    self.publish()
            self.assertEqual([True], injected)
            self.assertEqual(foreign_raw[0], f.subtree(pending))
            self.assert_selected(published=False)
            self.assert_prior(sources=False)

    def test_late_source_and_raw_prefix_substitution_at_readback_and_finalizer(self):
        for kind in ('source', 'raw-prefix', 'authority', 'private-inode'):
            self.setup_chain()
            f, fired = self.f, []
            clean, acquire = b._writing_prefix_clean, c._acquire_completed_store_prefix
            source = next(f.sources.rglob('*.json'))
            original = source.read_bytes()
            def drift():
                if kind == 'source':
                    source.write_bytes(original + b' ')
                elif kind in ('raw-prefix', 'authority'):
                    state = acquire(home_dir=f.home, job_id=f.job_id)
                    if kind == 'authority':
                        auth = json.loads(f.authfile.read_bytes())
                        auth['review_reference'] += ' reasserted'
                        raw = e._json_bytes(auth)
                        f.authfile.write_bytes(raw)
                        (f.jobpath / 'authorization.json').write_bytes(raw)
                        original_job = copy.deepcopy(state.original_job)
                        original_job['authorization_sha256'] = c._sha(raw)
                        state = state._replace(original_job=original_job)
                    # Reuse the existing pure RAW substitution helper, not its
                    # discovered tests or synthetic prefix fixture.
                    CompleteStorePrefixTests.repin_chain(cast(Any, self), state, transaction_digit='e')
                else:
                    path = f.jobpath / 'domains/user/committed.json'
                    raw = path.read_bytes()
                    stash = f.base / 'old-receipt'
                    path.rename(stash)
                    path.write_bytes(raw)
                    path.chmod(0o600)
                    stash.unlink()
                fired.append(True)
            def proof(**kwargs):
                result = clean(**kwargs)
                if not fired and json.loads((f.jobpath / 'job.json').read_bytes())['sequence'] == 6:
                    drift()  # AFTER positive complete body, in true normal finalizer.
                return result
            with self.subTest(kind=kind), self.lifetimes(), mock.patch.object(b, '_writing_prefix_clean', side_effect=proof):
                with self.assertRaisesRegex(ValueError, 'private completion not confirmed'):
                    self.publish()
            self.assertEqual([True], fired)
            self.assert_selected(published=True)
            self.assert_prior(sources=kind != 'source', private=kind == 'source')

    def test_late_source_drift_at_completed_readback(self):
        self.setup_chain()
        f, fired = self.f, []
        acquire = c._acquire_completed_store_prefix
        source = next(f.sources.rglob('*.json'))
        raw = source.read_bytes()
        def read(**kwargs):
            state = acquire(**kwargs)
            if len(state.completed) == 3 and not fired:
                fired.append(True)
                source.write_bytes(raw + b' ')
            return state
        with self.lifetimes(), mock.patch.object(c, '_acquire_completed_store_prefix', side_effect=read):
            with self.assertRaisesRegex(ValueError, 'private completion not confirmed'):
                self.publish()
        self.assertEqual([True], fired)
        self.assert_selected(published=True)
        self.assert_prior(sources=False)

    def test_later_private_io_and_owner_exit_uncertainty(self):
        for boundary in ('committed-partial', 'temp-flush', 'committed-file-fsync', 'committed-fsync', 'summary-replace', 'summary-fsync', 'readback', 'canonical-exit', 'private-exit'):
            self.setup_chain()
            f, fired, attempted = self.f, [], []
            exclusive, fdopen, sync, replace = c._exclusive, os.fdopen, c._fsync_directory, os.replace
            acquire, posix, ownership = c._acquire_completed_store_prefix, e._posix_writer_lock, c._ownership
            fsync = os.fsync
            selected = f.jobpath / 'domains/z-last/committed.json'
            def fail():
                fired.append(boundary)
                raise RuntimeError('injected ' + boundary)
            def write(path, raw):
                if Path(path) == selected:
                    attempted.append(raw)
                    if boundary == 'committed-partial':
                        exclusive(path, raw[:9])
                        fail()
                return exclusive(path, raw)
            class Stream:
                def __init__(inner, stream):
                    inner.stream = stream
                def __enter__(inner):
                    inner.stream.__enter__()
                    return inner
                def __exit__(inner, *args):
                    return inner.stream.__exit__(*args)
                def write(inner, raw):
                    return inner.stream.write(raw)
                def fileno(inner):
                    return inner.stream.fileno()
                def flush(inner):
                    inner.stream.flush()
                    fail()
            def stream(fd, *args, **kwargs):
                value = fdopen(fd, *args, **kwargs)
                return Stream(value) if boundary == 'temp-flush' and Path(os.readlink('/proc/self/fd/' + str(fd))).name == '.job.json.completing' else value
            def directory(path):
                value = sync(path)
                if not fired and ((boundary == 'committed-fsync' and Path(path) == selected.parent and selected.exists()) or
                    (boundary == 'summary-fsync' and Path(path) == f.jobpath and json.loads((f.jobpath / 'job.json').read_bytes())['sequence'] == 6)):
                    fail()
                return value
            def file_synced(fd):
                value = fsync(fd)
                if boundary == 'committed-file-fsync' and Path(os.readlink('/proc/self/fd/' + str(fd))) == selected:
                    fail()
                return value
            def replaced(source, target):
                value = replace(source, target)
                if boundary == 'summary-replace' and Path(source).name == '.job.json.completing':
                    fail()
                return value
            def read(**kwargs):
                value = acquire(**kwargs)
                if boundary == 'readback' and len(value.completed) == 3:
                    fail()
                return value
            @contextmanager
            def canonical(*args, **kwargs):
                with posix(*args, **kwargs) as fd:
                    yield fd
                if boundary == 'canonical-exit':
                    fail()
            @contextmanager
            def private(*args, **kwargs):
                with ownership(*args, **kwargs):
                    yield
                if boundary == 'private-exit':
                    fail()
            with self.subTest(boundary=boundary), self.lifetimes(), ExitStack() as stack:
                exclusive, posix, ownership = c._exclusive, e._posix_writer_lock, c._ownership
                for obj, name, implementation in ((c, '_exclusive', write), (os, 'fdopen', stream),
                        (c, '_fsync_directory', directory), (os, 'fsync', file_synced), (os, 'replace', replaced),
                        (c, '_acquire_completed_store_prefix', read),
                        (e, '_posix_writer_lock', canonical), (c, '_ownership', private)):
                    stack.enter_context(mock.patch.object(obj, name, side_effect=implementation))
                with self.assertRaisesRegex(ValueError, 'private completion not confirmed') as caught:
                    self.publish()
                self.assertIsInstance(caught.exception.__cause__, RuntimeError)
            self.assertEqual([boundary], fired)
            self.assertEqual(attempted[0][:9] if boundary == 'committed-partial' else attempted[0], selected.read_bytes())
            sequence = json.loads((f.jobpath / 'job.json').read_bytes())['sequence']
            self.assertEqual(5 if boundary in ('committed-partial', 'temp-flush', 'committed-file-fsync', 'committed-fsync') else 6, sequence)
            self.assert_selected(published=True)
            self.assert_prior()

    def test_selected_identity_and_captured_blob_mapping_refuse_substitution(self):
        for kind in ('target-inode', 'missing-prior-blob', 'same-content-new-collision'):
            self.setup_chain(configured=kind == 'target-inode')
            f, fired = self.f, []
            if kind == 'target-inode':
                with self.lifetimes():
                    owner = c._owned_next_project_completion
                    @contextmanager
                    def changed(**kwargs):
                        with owner(**kwargs) as held:
                            target = next(path for path, raw in held.changes if path.exists())
                            raw = target.read_bytes()
                            old = f.base / 'old-target'
                            target.rename(old)
                            target.write_bytes(raw)
                            target.chmod(old.stat().st_mode & 0o777)
                            old.unlink()
                            fired.append(True)
                            yield held
                    with mock.patch.object(c, '_owned_next_project_completion', side_effect=changed):
                        with self.assertRaisesRegex(ValueError, 'target invocation bytes or identity'):
                            self.publish()
                self.assert_prior()
            else:
                write = c._write_missing_prearm_blobs
                def missing(jobpath, blobs, *, known_existing):
                    self.assertEqual({path.name for path in self.prior if path.parent == jobpath / 'blobs'}, set(known_existing))
                    if kind == 'missing-prior-blob':
                        key = next(iter(known_existing))
                        (jobpath / 'blobs' / key).unlink()
                    else:
                        key = next(key for key in blobs if key not in known_existing)
                        c._exclusive(jobpath / 'blobs' / key, blobs[key])
                    fired.append(key)
                    return write(jobpath, blobs, known_existing=known_existing)
                with self.lifetimes(), mock.patch.object(c, '_write_missing_prearm_blobs', side_effect=missing):
                    with self.assertRaises((ValueError, OSError)):
                        self.publish()
                if kind == 'missing-prior-blob':
                    self.assertFalse((f.jobpath / 'blobs' / fired[0]).exists())
                    for path, old in self.prior.items():
                        if path.name != fired[0]:
                            self.assertEqual(old, (path.read_bytes(), path.stat().st_ino))
                else:
                    self.assert_prior()
            self.assertEqual(1, len(fired))
            self.assertEqual(0, self.core_calls)
            self.assert_selected(published=False)

    def test_active_metadata_and_failed_rollback_preserve_selected_journal(self):
        for kind in ('descriptor', 'backup', 'failed-rollback'):
            self.setup_chain(configured=True)
            f, fired = self.f, []
            core, atomic = e._apply_guarded_file_transaction, e._atomic_write_bytes
            files, context = b._baseline_bytes(f.original, 'z-last', f.transition['baselines']['z-last'])
            root = Path(f.original['destinations']['z-last']['root'])
            originals = {root / '.session-learning' / key: raw for key, raw in files.items()}
            originals.update({root / key: raw for key, raw in context.items()})
            def restore(path, raw):
                value = atomic(path, raw)
                if kind == 'failed-rollback' and path in self.oracle['changes'] and raw is not None and raw == originals.get(path) and fired:
                    raise OSError('selected restore durability interruption')
                return value
            def transaction(*args, **kwargs):
                validate = kwargs['active_validator']
                def active(actual):
                    validate(actual)
                    fired.append(actual.transaction_dir)
                    if kind == 'backup':
                        backup = next(actual.transaction_dir.glob('*.bak'))
                        backup.write_bytes(backup.read_bytes() + b' ')
                    elif kind == 'descriptor':
                        return validate(actual._replace(transaction_id='0' * 32))
                    else:
                        raise ValueError('selected callback refusal')
                    return validate(actual)
                kwargs['active_validator'] = active
                return core(*args, **kwargs)
            with self.subTest(kind=kind), self.lifetimes(), \
                    mock.patch.object(e, '_apply_guarded_file_transaction', side_effect=transaction), \
                    mock.patch.object(e, '_atomic_write_bytes', side_effect=restore):
                with self.assertRaisesRegex(OSError, 'rollback incomplete') if kind == 'failed-rollback' else self.assertRaises(ValueError):
                    self.publish()
            self.assertEqual(1, len(fired))
            self.assert_prior()
            self.assertEqual(kind == 'failed-rollback', fired[0].exists())
            self.assertFalse((f.jobpath / 'domains/z-last/committed.json').exists())
            if kind == 'failed-rollback':
                before = f.snapshot_nodes()
                with self.assertRaises(ValueError):
                    self.publish(action='resume')
                self.assertEqual(before, f.snapshot_nodes())
            else:
                self.assert_selected(published=False)

    def test_incomplete_cleanup_cannot_fall_back_to_prewrite_or_record(self):
        self.setup_chain()
        f, retained = self.f, []
        remove = e.shutil.rmtree
        root = Path(f.original['destinations']['z-last']['store'])
        def incomplete(path, *args, **kwargs):
            if Path(path).parent == root / '.transactions':
                retained.append(Path(path))
                return None
            return remove(path, *args, **kwargs)
        with self.lifetimes(), mock.patch.object(e.shutil, 'rmtree', side_effect=incomplete):
            with self.assertRaisesRegex(ValueError, 'private completion not confirmed'):
                self.publish()
        self.assertEqual(1, len(retained))
        self.assertTrue((retained[0] / 'journal.json').exists())
        self.assertEqual(5, json.loads((f.jobpath / 'job.json').read_bytes())['sequence'])
        self.assertFalse((f.jobpath / 'domains/z-last/committed.json').exists())
        self.assert_prior()
        for path, raw in self.oracle['changes'].items():
            self.assertEqual(raw, path.read_bytes() if path.exists() else None)

    def test_prepared_partial_wrong_next_and_unknown_permission_arguments_refuse(self):
        self.setup_chain()
        f = self.f
        before = f.snapshot_nodes()
        for destination in ('user', 'a-first', 'unknown', True, None):
            with self.subTest(destination=destination), self.assertRaises(ValueError):
                self.publish(destination=destination)
        for key in ('completed', 'reader', 'expected_world', 'proof', 'phase', 'skip', 'lock', 'baselines'):
            with self.subTest(argument=key), self.assertRaises(TypeError):
                self.publish(**{key: []})
        self.assertEqual(before, f.snapshot_nodes())
        extra = f.jobpath / '.job.json.completing'
        extra.write_bytes(b'partial')
        extra.chmod(0o600)
        partial = f.snapshot_nodes()
        with self.assertRaises(ValueError):
            self.publish()
        self.assertEqual(partial, f.snapshot_nodes())
        extra.unlink()
        with self.lifetimes(), mock.patch.object(e, '_apply_guarded_file_transaction', side_effect=RuntimeError('before actual core')):
            with self.assertRaisesRegex(RuntimeError, 'before actual core'):
                self.publish()
        state = c._acquire_next_store_preparation(home_dir=f.home, job_id=f.job_id)
        self.assertEqual('z-last', state.selected)
        before = f.snapshot_nodes()
        for action in ('apply', 'resume'):
            with self.assertRaises(ValueError):
                self.publish(action=action)
        self.assertEqual(before, f.snapshot_nodes())
        self.assert_prior()


if __name__ == '__main__':
    unittest.main()
