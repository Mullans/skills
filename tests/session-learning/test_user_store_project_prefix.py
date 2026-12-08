"""Nonphysical first-PROJECT representations; never production admission."""
import copy
from contextlib import ExitStack, contextmanager
import json
import os
from pathlib import Path
import unittest
from unittest import mock

import test_user_store_completed_prefix as prefix

c, b, m, e = prefix.c, prefix.b, prefix.m, prefix.e
PREARM = ('schema_version', 'job_id', 'approved_plan_file_sha256', 'destination',
          'import_id', 'transaction_id', 'confinement', 'lock_binding', 'baseline_revision',
          'expected_before', 'expected_after', 'changes', 'owned_directories')
COMPLETION = ('schema_version', 'job_id', 'destination', 'prepared_sha256',
              'import_id', 'domain_revision', 'poststate_sha256')


class ProjectPrefixTests(unittest.TestCase):
    def setUp(self):
        self.fixture = prefix.CompletedPrefixTests()
        self.fixture.setUp()
        self.addCleanup(self.fixture.doCleanups)
        self.f = self.fixture.f

    def require_codec(self):
        for name in ('_project_evidence', '_decode_project_prearm',
                     '_derive_project_completion', '_decode_project_completion',
                     '_validate_project_file_map'):
            self.assertTrue(callable(getattr(c, name, None)), 'missing pure PROJECT codec: ' + name)

    def setup_prefix(self, *, configured=False, large=False, ready=False):
        self.require_codec()
        if configured or ready:
            if configured:
                self.fixture.configured()
            else:
                self.f.job()
            self.oracle = b._prepare_domain(self.f.original, self.f.sha, 'project',
                baseline=copy.deepcopy(self.f.transition['baselines']['project']))
            self.fixture.producer.publish()
        else:
            self.fixture.publish(large=large)
            self.oracle = self.fixture.expected_project
        f = self.f
        self.blobs = {p.name: p.read_bytes() for p in (f.jobpath / 'blobs').iterdir()}
        self.u_raw = (f.jobpath / 'domains/user/prepared.json').read_bytes()
        self.u_commit = (f.jobpath / 'domains/user/committed.json').read_bytes()
        self.u_summary = (f.jobpath / 'job.json').read_bytes()
        self.args = dict(plan=f.original, original_job=f.prepared['job'],
            baselines=f.transition['baselines'], user_summary_raw=self.u_summary,
            user_prepared_raw=self.u_raw, user_committed_raw=self.u_commit, load_blob=self.load)
        files, context = b._baseline_bytes(f.original, 'project', f.transition['baselines']['project'])
        domain = f.original['destinations']['project']
        root, store = Path(domain['root']), Path(domain['store'])
        self.originals = {store / name: raw for name, raw in files.items()}
        self.originals.update({root / name: raw for name, raw in context.items()})
        self.identities = []
        for path, raw in sorted(self.oracle['changes'].items()):
            before = self.originals.get(path)
            if before != raw:
                info = path.stat() if before is not None else None
                self.identities.append(dict(relative_to_confinement=path.relative_to(root).as_posix(),
                    device=None if info is None else info.st_dev, inode=None if info is None else info.st_ino))
        paths = c._scaffold_paths(f.original, f.prepared['job'], f.transition['baselines'],
                                  'project', self.oracle)
        _, anchors = c._original_directory_facts(f.original, f.prepared['job'], f.transition['baselines'])
        self.owned = []
        for index, path in enumerate(paths):
            parent = anchors[path.parent]
            identity = (parent[0], 900000000 + index)
            self.owned.append(dict(path=str(path), device=identity[0], inode=identity[1],
                parent_path=str(path.parent), parent_device=parent[0], parent_inode=parent[1]))
            anchors[path] = identity

    def load(self, ref):
        digest = c._blob_reference(ref)
        if digest not in self.blobs:
            raise ValueError('missing fixture blob')
        return self.blobs[digest]

    @contextmanager
    def pure(self):
        before = self.f.snapshot_nodes()
        maps = copy.deepcopy((self.f.original, self.f.prepared, self.f.transition, self.blobs))
        try:
            with ExitStack() as stack:
                for obj, names in ((c, ('_read', '_read_checked', '_path', '_identity', '_ownership',
                        '_mkdirs', '_exclusive', '_fsync_directory', '_write_prearm_files',
                        '_persist_domain_prearm', '_owned_domain_prearm', '_owned_first_user_completion')),
                    (b, ('_capture_baseline', '_snapshot')),
                    (m, ('_tree', '_destination', '_fresh_plan')),
                    (e, ('writer_lock', '_checked_writer_lock', '_posix_writer_lock', 'recover_transactions',
                        'apply_file_transaction', '_apply_file_transaction', '_apply_guarded_file_transaction',
                        '_atomic_write_bytes', 'init_user_store')),
                    (Path, ('stat', 'lstat', 'exists', 'is_dir', 'is_file', 'open', 'read_bytes',
                            'write_bytes', 'mkdir', 'iterdir', 'rglob')),
                    (os, ('replace', 'rename', 'unlink'))):
                    for name in names:
                        stack.enter_context(mock.patch.object(obj, name, side_effect=AssertionError('pure IO: ' + name)))
                yield
        finally:
            self.assertEqual(before, self.f.snapshot_nodes())
            self.assertEqual(maps, (self.f.original, self.f.prepared, self.f.transition, self.blobs))

    def evidence(self, **changes):
        return c._project_evidence(**dict(self.args, destination='project', transaction_id='e' * 32,
            identities=self.identities, owned_directories=self.owned, **changes))

    def representation(self):
        with self.pure():
            value, blobs = self.evidence()
        self.blobs.update(blobs)
        return e._json_bytes(value)

    def file_map(self, raw, *, committed=False):
        summary = copy.deepcopy(json.loads(self.u_summary))
        summary['sequence'] = 4 if committed else 3
        summary['domains']['project'].update(state='committed' if committed else 'prepared',
                                              prepared_sha256=c._sha(raw))
        files = {'approved-plan.json': self.f.raw,
            'authorization.json': (self.f.jobpath / 'authorization.json').read_bytes(),
            'domains/user/prepared.json': self.u_raw, 'domains/user/committed.json': self.u_commit,
            'domains/project/prepared.json': raw}
        if committed:
            with self.pure():
                value = c._derive_project_completion(raw, **self.args)
            commit = e._json_bytes(value)
            summary['domains']['project']['committed_sha256'] = c._sha(commit)
            files['domains/project/committed.json'] = commit
        files['job.json'] = e._json_bytes(summary)
        files.update({'blobs/' + digest: content for digest, content in self.blobs.items()})
        return files

    def validate(self, files):
        return c._validate_project_file_map(files, original_plan_raw=self.f.raw,
            original_job=self.f.prepared['job'], original_plan_path=str(self.f.planfile),
            user_summary_raw=self.u_summary)

    def test_fixed_project_codec_exists(self):
        self.require_codec()

    def test_prospective_file_map_closure_exists(self):
        self.assertTrue(callable(getattr(c, '_validate_project_file_map', None)),
                        'missing pure prospective P3/P4 file-map closure')

    def test_independent_original_candidates_manifests_and_seven_fields(self):
        self.setup_prefix()
        raw = self.representation()
        value = json.loads(raw)
        self.assertEqual(PREARM, tuple(value))
        self.assertEqual(str(self.f.project), value['confinement'])
        self.assertEqual(str(self.f.project), value['lock_binding']['path'])
        self.assertEqual(self.owned, value['owned_directories'])
        expected_changes = []
        for path, after in sorted(self.oracle['changes'].items()):
            before = self.originals.get(path)
            expected_changes.append(dict(relative_to_confinement=path.relative_to(self.f.project).as_posix(),
                before_sha256=None if before is None else c._sha(before),
                before_blob=None if before is None else 'blobs/' + c._sha(before),
                after_sha256=None if after is None else c._sha(after),
                after_blob=None if after is None else 'blobs/' + c._sha(after)))
        self.assertEqual(expected_changes, value['changes'])
        self.assertEqual(self.oracle['context_surfaces'], value['expected_after']['context_surfaces'])
        self.assertEqual(sorted(self.oracle['inventory'].values(), key=lambda r: r['path']),
                         value['expected_after']['inventory'])
        original_manifest = json.loads(self.load(json.loads(self.u_raw)['expected_before']['transition_blob']))
        for side, completed in (('expected_before', ['user']), ('expected_after', ['user', 'project'])):
            manifest = json.loads(self.load(value[side]['transition_blob']))
            self.assertEqual(completed, manifest['completed'])
            self.assertEqual(original_manifest['baselines'], manifest['baselines'])
        clean = dict(inventory=sorted(self.oracle['inventory'].values(), key=lambda r: r['path']),
            context_surfaces=self.oracle['context_surfaces'],
            domain_revision=b._revision(dict(self.f.original['destinations']['project'],
                revision=m._hash(sorted(self.oracle['inventory'].values(), key=lambda r: r['path'])),
                context_sha256=m._hash(self.oracle['context_surfaces']))))
        with self.pure():
            parsed, baselines, _ = c._decode_project_prearm(raw, **self.args)
            completion = c._derive_project_completion(raw, **self.args)
            self.assertEqual(value, parsed)
            self.assertEqual(self.f.transition['baselines'], baselines)
            self.assertEqual(COMPLETION, tuple(completion))
            self.assertEqual(c._sha(e._json_bytes(clean)), completion['poststate_sha256'])
            self.assertEqual(completion, c._decode_project_completion(e._json_bytes(completion), raw, **self.args))
            with self.assertRaisesRegex(ValueError, 'original next domain'):
                c._decode_prearm(raw, self.f.original, self.f.prepared['job'], self.load)
        for committed in (False, True):
            files = self.file_map(raw, committed=committed)
            saved = copy.deepcopy(files)
            with self.pure():
                result = self.validate(files)
            self.assertEqual(saved, files)
            self.assertEqual(4 if committed else 3, result['job']['sequence'])
            self.assertEqual('not-granted', result['authorization'])

    def test_raw_permutations_logical_completion_and_stale_raw_reference(self):
        self.setup_prefix(configured=True)
        raw = self.representation()
        parsed = json.loads(raw)
        parsed['expected_after']['inventory'] = [dict(reversed(list(row.items())))
            for row in parsed['expected_after']['inventory']]
        other = b' \n' + json.dumps(dict(reversed(list(parsed.items()))), indent=2).encode() + b'\t '
        with self.pure():
            a = c._derive_project_completion(raw, **self.args)
            d = c._derive_project_completion(other, **self.args)
            self.assertEqual(a['poststate_sha256'], d['poststate_sha256'])
            self.assertNotEqual(a['prepared_sha256'], d['prepared_sha256'])
            c._decode_project_prearm(other, **self.args)
            reordered_completion = b' \n' + json.dumps(dict(reversed(list(d.items()))), indent=2).encode()
            self.assertEqual(d, c._decode_project_completion(reordered_completion, other, **self.args))
            for candidate in (dict(d, schema_version=True), dict(d, destination='user'), dict(d, extra=1)):
                with self.assertRaises(ValueError):
                    c._decode_project_completion(e._json_bytes(candidate), other, **self.args)
            for malformed in (b'{"x":NaN}', b'{"x":1e999}', b'{"x":1,"x":1}'):
                with self.assertRaises(ValueError):
                    c._decode_project_completion(malformed, other, **self.args)
            with self.assertRaises(ValueError):
                c._decode_project_completion(e._json_bytes(a), other, **self.args)
        files = self.file_map(other, committed=True)
        with self.pure():
            self.validate(files)

    def test_typed_semantics_and_complete_file_map_refuse_without_io(self):
        self.setup_prefix()
        raw = self.representation()
        valid = self.file_map(raw, committed=True)
        mutations = [lambda v: v.update(sequence=True), lambda v: v.update(sequence=5),
            lambda v: v.update(phase='finished'), lambda v: v.update(schema_version=True),
            lambda v: v['domains']['user'].update(prepared_sha256='0' * 64),
            lambda v: v['domains']['project'].update(inverse_committed_sha256='0' * 64),
            lambda v: v['history'].update(generation='0' * 64),
            lambda v: v['readiness'].update(created_by_job=True),
            lambda v: v['rollback']['domain_order'].reverse(), lambda v: v.update(extra=1)]
        cases = []
        for mutate in mutations:
            files = dict(valid)
            summary = json.loads(files['job.json'])
            mutate(summary)
            files['job.json'] = e._json_bytes(summary)
            cases.append(files)
        for path in ('domains/project/prepared.json', 'domains/user/committed.json', next(p for p in valid if p.startswith('blobs/'))):
            files = dict(valid)
            del files[path]
            cases.append(files)
        for path in ('extra', 'domains/project/extra.json', 'domains/unknown/prepared.json',
                     'domains/user/inverse.json', 'blobs/' + '0' * 64, '../job.json'):
            cases.append(dict(valid, **{path: b'{}'}))
        cases.append(dict(valid, **{'job.json': b'{"sequence":NaN}'}))
        cases.append(dict(valid, **{'job.json': b'{"sequence":1,"sequence":1}'}))
        with self.pure():
            for index, files in enumerate(cases):
                preserved = copy.deepcopy(files)
                with self.subTest(case=index), self.assertRaises(ValueError):
                    self.validate(files)
                self.assertEqual(preserved, files)
            for destination in ('user', 'unknown', None, [], 'z-last'):
                with self.subTest(destination=destination), self.assertRaises(ValueError):
                    c._project_evidence(**dict(self.args, destination=destination, transaction_id='e' * 32,
                        identities=self.identities, owned_directories=self.owned))
            for mutate in (lambda v: v.update(schema_version=True),
                    lambda v: v['expected_after']['inventory'].append(dict(path='extra', kind='directory')),
                    lambda v: v['expected_before']['journal'].update(state='active'),
                    lambda v: v['owned_directories'][0].update(parent_inode=True)):
                value = json.loads(raw)
                mutate(value)
                with self.assertRaises(ValueError):
                    c._decode_project_prearm(e._json_bytes(value), **self.args)

    def test_old_user_ordered_wire_bytes_match_independent_original_fixture_recipe(self):
        self.setup_prefix(configured=True)
        f = self.f
        actual = json.loads(self.u_raw)
        prepared = b._prepare_domain(f.original, f.sha, 'user', baseline=f.transition['baselines']['user'])
        blobs = {}
        def ref(raw):
            digest = c._sha(raw)
            blobs[digest] = raw
            return 'blobs/' + digest
        encoded = {}
        for name in sorted(f.transition['baselines']):
            files, contexts = b._baseline_bytes(f.original, name, f.transition['baselines'][name])
            def rows(values):
                return [dict(path=name, sha256=None if raw is None else c._sha(raw),
                             blob=None if raw is None else ref(raw)) for name, raw in sorted(values.items())]
            encoded[name] = dict(schema_version=1, destination=name,
                store=f.original['destinations'][name]['store'], files=rows(files), context=rows(contexts))
        domain = f.original['destinations']['user']
        files, contexts = b._baseline_bytes(f.original, 'user', f.transition['baselines']['user'])
        before = {Path(domain['store']) / name: raw for name, raw in files.items()}
        before.update({Path(domain['root']) / name: raw for name, raw in contexts.items()})
        changes = []
        for path, raw in sorted(prepared['changes'].items()):
            old = before.get(path)
            changes.append(dict(relative_to_confinement=path.relative_to(f.store).as_posix(),
                before_sha256=None if old is None else c._sha(old), before_blob=None if old is None else ref(old),
                after_sha256=None if raw is None else c._sha(raw), after_blob=None if raw is None else ref(raw)))
        effective = [row for row in changes if row['before_sha256'] != row['after_sha256']]
        journal = ref(e._json_bytes(dict(transaction_schema_version=1, files=[dict(
            path=row['relative_to_confinement'], existed=row['before_sha256'] is not None,
            backup=None if row['before_sha256'] is None else f'{index:04d}.bak',
            original_sha256=row['before_sha256'], replacement_sha256=row['after_sha256'])
            for index, row in enumerate(effective)])))
        def envelope(inventory, context, state, completed):
            revision = b._revision(dict(domain, revision=m._hash(inventory), context_sha256=m._hash(context)))
            manifest = dict(schema_version=1, kind='domain-prearm-baselines-v1', job_id=f.job_id,
                approved_plan_file_sha256=f.sha, authorization_sha256=f.prepared['job']['authorization_sha256'],
                home=str(f.home), completed=completed, baselines=encoded)
            return dict(inventory=inventory, context_surfaces=context, domain_revision=revision,
                directory_bindings=f.prepared['job']['initial_directory_bindings'],
                journal=dict(state=state, transaction_id=actual['transaction_id'], journal_blob=journal,
                    target_identities=actual['expected_before']['journal']['target_identities']),
                transition_blob=ref(e._json_bytes(manifest)))
        golden = dict(schema_version=1, job_id=f.job_id, approved_plan_file_sha256=f.sha,
            destination='user', import_id=prepared['marker']['import_id'], transaction_id=actual['transaction_id'],
            confinement=str(f.store), lock_binding=actual['lock_binding'], baseline_revision=b._revision(domain),
            expected_before=envelope(domain['inventory'], domain['context_surfaces'], 'absent', []),
            expected_after=envelope(sorted(prepared['inventory'].values(), key=lambda r: r['path']),
                prepared['context_surfaces'], 'active', ['user']), changes=changes,
            owned_directories=actual['owned_directories'])
        self.assertEqual(PREARM, tuple(golden))
        self.assertEqual(e._json_bytes(golden), self.u_raw)
        clean = {key: golden['expected_after'][key] for key in ('inventory', 'context_surfaces', 'domain_revision')}
        golden_completion = dict(schema_version=1, job_id=f.job_id, destination='user',
            prepared_sha256=c._sha(self.u_raw), import_id=golden['import_id'],
            domain_revision=clean['domain_revision'], poststate_sha256=c._sha(e._json_bytes(clean)))
        self.assertEqual(e._json_bytes(golden_completion), self.u_commit)
        for digest, raw in blobs.items():
            self.assertEqual(raw, self.blobs[digest])

    def test_whole_prefix_alternate_raw_history_closes_only_consistent_refs(self):
        self.setup_prefix()
        raw = self.representation()
        claim = json.loads(self.u_raw)
        alternate, blobs = c._evidence(self.f.original, self.f.prepared['job'],
            self.f.transition['baselines'], 'user', 'd' * 32,
            claim['expected_before']['journal']['target_identities'],
            owned_directories=claim['owned_directories'])
        alternate_raw = b' \n' + json.dumps(alternate, indent=2).encode()
        self.blobs.update(blobs)
        alternate_commit = e._json_bytes(c._derive_private_completion(alternate_raw,
            self.f.original, self.f.prepared['job'], self.load))
        summary = json.loads(self.u_summary)
        summary['domains']['user'].update(prepared_sha256=c._sha(alternate_raw),
                                          committed_sha256=c._sha(alternate_commit))
        alternate_args = dict(self.args, user_prepared_raw=alternate_raw,
            user_committed_raw=alternate_commit, user_summary_raw=e._json_bytes(summary))
        with self.pure():
            c._decode_project_prearm(raw, **alternate_args)
            for key, value in (('user_prepared_raw', self.u_raw),
                               ('user_committed_raw', self.u_commit),
                               ('user_summary_raw', self.u_summary)):
                with self.subTest(stale=key), self.assertRaises(ValueError):
                    c._decode_project_prearm(raw, **dict(alternate_args, **{key: value}))
            for field, value in (('sequence', True), ('original_plan_path', str(self.f.base / 'other')),
                                  ('initial_directory_bindings', {})):
                job = copy.deepcopy(self.f.prepared['job'])
                job[field] = value
                with self.subTest(original=field), self.assertRaises(ValueError):
                    c._decode_project_prearm(raw, **dict(self.args, original_job=job))
        # Equivalent histories are constructible, not authenticated. The old
        # immutable invocation guards, not this codec, own substitution proof.

    def test_repinned_manifest_and_target_semantics_not_hidden_by_outer_hashes(self):
        self.setup_prefix()
        raw = self.representation()
        value = json.loads(raw)
        for kind in ('prefix', 'missing', 'duplicate', 'user-after', 'wrong-blob'):
            with self.subTest(kind=kind):
                candidate = copy.deepcopy(value)
                manifest = json.loads(self.load(candidate['expected_before']['transition_blob']))
                if kind == 'prefix':
                    manifest['completed'] = []
                elif kind == 'missing':
                    manifest['baselines']['project']['context'] = []
                elif kind == 'duplicate':
                    manifest['baselines']['project']['context'].append(
                        copy.deepcopy(manifest['baselines']['project']['context'][0]))
                elif kind == 'user-after':
                    manifest['baselines']['user']['files'].append(dict(path='index.md',
                        sha256=c._sha(b'after'), blob='blobs/' + c._sha(b'after')))
                    self.blobs[c._sha(b'after')] = b'after'
                else:
                    row = manifest['baselines']['project']['context'][0]
                    row['sha256'] = c._sha(b'claimed original context')
                    row['blob'] = 'blobs/' + c._sha(b'wrong')
                    self.blobs[c._sha(b'wrong')] = b'wrong'
                changed = e._json_bytes(manifest)
                self.blobs[c._sha(changed)] = changed
                candidate['expected_before']['transition_blob'] = 'blobs/' + c._sha(changed)
                candidate_raw = e._json_bytes(candidate)
                # Recompute the outer raw pin so an inner semantic guard must run.
                completion = c._derive_project_completion(raw, **self.args)
                completion['prepared_sha256'] = c._sha(candidate_raw)
                with self.pure(), self.assertRaises(ValueError):
                    c._decode_project_completion(e._json_bytes(completion), candidate_raw, **self.args)
        candidate = copy.deepcopy(value)
        candidate['owned_directories'][-1]['parent_inode'] += 10000000
        with self.pure(), self.assertRaisesRegex(ValueError, 'unanchored or aliased'):
            c._decode_project_prearm(e._json_bytes(candidate), **self.args)
        # Engine journal describes EFFECTIVE sorted candidates, keeping gaps for
        # absent targets and original-byte backups at their effective indices.
        effective = [r for r in value['changes'] if r['before_sha256'] != r['after_sha256']]
        journal = json.loads(self.load(value['expected_before']['journal']['journal_blob']))
        expected = dict(transaction_schema_version=1, files=[dict(path=r['relative_to_confinement'],
            existed=r['before_sha256'] is not None,
            backup=None if r['before_sha256'] is None else f'{index:04d}.bak',
            original_sha256=r['before_sha256'], replacement_sha256=r['after_sha256'])
            for index, r in enumerate(effective)])
        self.assertEqual(e._json_bytes(expected), e._json_bytes(journal))

    def test_prospective_disk_states_remain_rejected_by_all_old_production_entries(self):
        self.setup_prefix()
        raw = self.representation()
        f = self.f
        self.assertTrue(self.owned)
        self.assertTrue(all(Path(row['path']).is_relative_to(f.project) for row in self.owned))
        root_identity = c._identity(f.project)
        request = f.request()
        locators = {key: value for key, value in request.items() if key != 'transition'}
        authority = f.kwargs(action='apply')
        def owner(entry):
            with entry(**request):
                self.fail('unsupported PROJECT state entered owning body')
        calls = [lambda: c._read_prepared_inputs(home_dir=f.home, job_id=f.job_id),
            lambda: c._read_forward_inputs(home_dir=f.home, job_id=f.job_id),
            lambda: c._read_completion_inputs(home_dir=f.home, job_id=f.job_id),
            lambda: c.inspect_job(home_dir=f.home, job_id=f.job_id),
            lambda: c.revalidate_authority(**authority),
            lambda: c._revalidate_forward_authority(**authority),
            lambda: c._revalidate_completion_authority(**authority),
            lambda: owner(c._owned_domain_prearm), lambda: owner(c._owned_first_user_completion),
            lambda: b._read_armed_domain(**locators),
            lambda: b._validate_active_domain(**locators, active_transaction=object()),
            lambda: b._prepare_transition_domain(**request),
            lambda: b._publish_transition_domain(**request),
            lambda: b._publish_and_complete_first_user(**request),
            lambda: b.import_domain(plan_file=f.planfile, approved_plan_file_sha256=f.sha,
                                   home_dir=f.home, destination='project'),
            lambda: self.fixture.prepare()]
        for phase in ('P3', 'P4', 'U2-with-extra'):
            files = self.file_map(raw, committed=phase == 'P4')
            if phase == 'U2-with-extra':
                files['job.json'] = self.u_summary
            else:
                with self.pure():
                    self.validate(files)  # Structurally VALID, not merely forged bad hashes.
            for name, content in files.items():
                path = f.jobpath / name
                path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
                path.write_bytes(content)
                path.chmod(0o600)
            with self.fixture.readonly(owner_entries=True):
                # Real entry preflight executes; actual private/canonical owners
                # and every writer/recovery primitive remain fail-on-call spies.
                for index, call in enumerate(calls):
                    with self.subTest(phase=phase, entry=index), self.assertRaises(ValueError):
                        call()
            self.assertEqual(root_identity, c._identity(f.project))
        with self.fixture.readonly():
            for entry in (b._publish_transition_domain, b._publish_and_complete_first_user):
                for key in ('proof', 'owner', 'reader', 'view', 'status', 'skip'):
                    with self.subTest(key=key), self.assertRaises(TypeError):
                        entry(**dict(request, **{key: self.validate if key == 'reader' else {}}))

    def test_zero_target_ascii_order_and_user_only_refuse_without_fake_progress(self):
        self.require_codec()
        f = self.f
        f.seed()
        other = f.base / 'ascii-first'
        other.mkdir()
        plan = m.build_plan(home_dir=f.home, project_roots={'z-last': f.project, 'a-first': other})
        for row in plan['records']:
            row['review'] = dict(disposition='general', reason='Explicit USER-only payload review',
                targets=[dict(destination='user', id=row['record']['id'],
                    payload=copy.deepcopy(row['record']), publish_approved=False)])
        self.fixture.save_job(plan)
        self.fixture.producer.publish()
        blobs = {p.name: p.read_bytes() for p in (f.jobpath / 'blobs').iterdir()}
        args = dict(plan=f.original, original_job=f.prepared['job'], baselines=f.transition['baselines'],
            user_summary_raw=(f.jobpath / 'job.json').read_bytes(),
            user_prepared_raw=(f.jobpath / 'domains/user/prepared.json').read_bytes(),
            user_committed_raw=(f.jobpath / 'domains/user/committed.json').read_bytes(),
            load_blob=lambda ref: blobs[c._blob_reference(ref)], transaction_id='e' * 32, identities=[])
        self.blobs = blobs
        self.assertEqual(['user', 'a-first', 'z-last'], f.prepared['job']['domain_order'])
        with self.pure():
            with self.assertRaisesRegex(ValueError, 'verified-no-write'):
                c._project_evidence(**args, destination='a-first')
            with self.assertRaisesRegex(ValueError, 'exact next PROJECT'):
                c._project_evidence(**args, destination='z-last')
        self.assertFalse((other / '.session-learning').exists())
        self.assertEqual(2, json.loads((f.jobpath / 'job.json').read_bytes())['sequence'])
        self.fixture.fresh()
        self.f = f = self.fixture.f
        f.seed()
        plan = m.build_plan(home_dir=f.home)
        for row in plan['records']:
            row['review'] = dict(disposition='general', reason='Explicit sole USER review',
                targets=[dict(destination='user', id=row['record']['id'],
                    payload=copy.deepcopy(row['record']), publish_approved=False)])
        self.fixture.save_job(plan)
        self.fixture.producer.publish()
        self.blobs = {p.name: p.read_bytes() for p in (f.jobpath / 'blobs').iterdir()}
        args.update(plan=f.original, original_job=f.prepared['job'], baselines=f.transition['baselines'],
            user_summary_raw=(f.jobpath / 'job.json').read_bytes(),
            user_prepared_raw=(f.jobpath / 'domains/user/prepared.json').read_bytes(),
            user_committed_raw=(f.jobpath / 'domains/user/committed.json').read_bytes(), load_blob=self.load)
        with self.pure(), self.assertRaisesRegex(ValueError, 'no next PROJECT'):
            c._project_evidence(**args, destination='project')

    def test_malformed_original_plan_and_unsafe_project_tokens_are_refused(self):
        self.setup_prefix()
        raw = self.representation()
        with self.pure():
            for roots in (None, True, []):
                plan = dict(self.f.original, project_roots=roots)
                with self.subTest(project_roots=roots), self.assertRaises(ValueError):
                    c._decode_project_prearm(raw, **dict(self.args, plan=plan))
            for token in ('User', '../project', 'UPPER', 'project/name'):
                plan = copy.deepcopy(self.f.original)
                root = plan['project_roots'].pop('project')
                plan['project_roots'][token] = root
                plan['destinations'][token] = plan['destinations'].pop('project')
                job = copy.deepcopy(self.f.prepared['job'])
                job['domain_order'] = ['user', token]
                job['domains'][token] = job['domains'].pop('project')
                job['rollback']['domain_order'] = [token, 'user']
                with self.subTest(token=token), self.assertRaisesRegex(ValueError, 'invalid named project'):
                    c._decode_project_prearm(raw, **dict(self.args, plan=plan, original_job=job))

    def test_malformed_original_file_map_metadata_is_protocol_refusal(self):
        self.setup_prefix()
        raw = self.representation()
        files = self.file_map(raw)
        with self.pure():
            for job in ({}, [], None):
                with self.subTest(original_job=job), self.assertRaises(ValueError):
                    c._validate_project_file_map(files, original_plan_raw=self.f.raw,
                        original_job=job, original_plan_path=str(self.f.planfile),
                        user_summary_raw=self.u_summary)

    def test_initial_ready_blob_exact_union_and_immutable_original_locator(self):
        self.setup_prefix(ready=True)
        raw = self.representation()
        ready = self.f.prepared['job']['initial_ready']
        self.assertTrue(ready['existed'])
        for committed in (False, True):
            files = self.file_map(raw, committed=committed)
            self.assertEqual(self.load(ready['raw_blob']), files[ready['raw_blob']])
            with self.pure():
                self.validate(files)
                bad = dict(files)
                del bad[ready['raw_blob']]
                with self.assertRaises(ValueError):
                    self.validate(bad)
                for key in ('approved-plan.json', 'authorization.json', ready['raw_blob']):
                    with self.subTest(raw=key), self.assertRaises(ValueError):
                        self.validate(dict(files, **{key: files[key] + b' '}))
                with self.assertRaisesRegex(ValueError, 'independently asserted original plan path'):
                    c._validate_project_file_map(files, original_plan_raw=self.f.raw,
                        original_job=self.f.prepared['job'], original_plan_path=str(self.f.base / 'other'),
                        user_summary_raw=self.u_summary)
        self.assertEqual(ready['raw_sha256'], c._sha((self.f.store / 'ready.json').read_bytes()))

    def test_exact_large_approved_raw_survives_real_user_and_pure_closure(self):
        self.setup_prefix(large=True)
        self.assertEqual(17 * 1024 * 1024, len(self.f.raw))
        raw = self.representation()
        files = self.file_map(raw, committed=True)
        with self.pure():
            self.validate(files)
        self.assertEqual(self.f.raw, files['approved-plan.json'])
        self.assertEqual(self.f.raw, self.f.planfile.read_bytes())
