"""C5.1 pure representation and fresh observation, never completion authority."""
import copy
from contextlib import ExitStack, contextmanager
import json
from pathlib import Path
from typing import Any
import unittest
from unittest import mock

import test_user_store_transition_publication as publication

c, b, m, e = publication.c, publication.b, publication.m, publication.e
FIELDS = ('schema_version', 'job_id', 'destination', 'prepared_sha256',
          'import_id', 'domain_revision', 'poststate_sha256')


class PrivateCompletionTests(unittest.TestCase):
    f: Any  # Module-qualified disposable fixtures have different helper seams.

    def setUp(self):
        # Borrow the module-qualified fixture, never import/inherit its tests.
        self.f = publication.PublicationTests()
        self.f.setUp()
        self.addCleanup(self.f.doCleanups)

    def require_codec(self):
        self.assertTrue(callable(getattr(c, '_derive_private_completion', None)),
                        'missing pure private completion derivation')
        self.assertTrue(callable(getattr(c, '_decode_private_completion', None)),
                        'missing strict private completion decoder')

    def require_proof(self):
        self.assertTrue(callable(getattr(b, '_validate_clean_user_poststate', None)),
                        'missing shared fresh clean USER poststate proof')

    def armed(self, **options):
        f = self.f
        f.job(**options)
        original = copy.deepcopy(f.prepared['job'])
        with f.owned() as raw:
            blobs = {p.name: p.read_bytes() for p in (f.jobpath / 'blobs').iterdir()}
        return raw, original, blobs

    def memory(self, blobs):
        def load(ref):
            digest = c._blob_reference(ref)
            if digest not in blobs:
                raise ValueError('missing fixture blob')
            return blobs[digest]
        return load

    def expected(self, raw, job) -> dict[str, Any]:
        f = self.f
        claim = json.loads(raw)
        # Independent C3a from KNOWN original fixture baselines, not the codec's
        # returned afterinventory, nor today's now-published canonical tree.
        evidence, _ = c._evidence(f.original, job, f.transition['baselines'], 'user',
            claim['transaction_id'], claim['expected_before']['journal']['target_identities'],
            owned_directories=claim['owned_directories'])
        after = evidence['expected_after']
        clean = {key: after[key] for key in ('inventory', 'context_surfaces', 'domain_revision')}
        return dict(schema_version=1, job_id=f.job_id, destination='user',
            prepared_sha256=c._sha(raw), import_id=evidence['import_id'],
            domain_revision=after['domain_revision'], poststate_sha256=c._sha(e._json_bytes(clean)))

    @contextmanager
    def readonly(self, *, pure=False, controller=False):
        f = self.f
        before = f.snapshot_nodes()
        try:
            with ExitStack() as stack:
                for obj, names in ((c, ('_ownership', '_mkdirs', '_exclusive', '_fsync_directory',
                        '_persist_domain_prearm', '_write_prearm_files', '_owned_domain_prearm')),
                        (e, ('writer_lock', '_checked_writer_lock', '_posix_writer_lock',
                        'recover_transactions', 'apply_file_transaction', '_apply_file_transaction',
                        '_apply_guarded_file_transaction', '_atomic_write_bytes', 'init_user_store'))):
                    for name in names:
                        if controller and obj is c and name == '_owned_domain_prearm':
                            continue  # Execute real preflight; underlying ownership is still forbidden.
                        stack.enter_context(mock.patch.object(obj, name,
                            side_effect=AssertionError('read-only boundary: ' + name)))
                if pure:
                    for obj, names in ((Path, ('stat', 'lstat', 'exists', 'is_dir', 'is_file',
                            'open', 'read_bytes', 'write_bytes', 'mkdir', 'iterdir', 'rglob')),
                            (b, ('_capture_baseline', '_snapshot')),
                            (m, ('_tree', '_destination', '_fresh_plan')),
                            (c, ('_read', '_read_checked', '_path', '_identity'))):
                        for name in names:
                            stack.enter_context(mock.patch.object(obj, name,
                                side_effect=AssertionError('pure codec IO: ' + name)))
                yield
        finally:
            self.assertEqual(before, f.snapshot_nodes())

    def derive(self, raw, job, blobs):
        return c._derive_private_completion(raw, self.f.original, job, self.memory(blobs))

    def decode(self, value, raw, job, blobs):
        return c._decode_private_completion(value, raw, self.f.original, job, self.memory(blobs))

    def proof_request(self, raw):
        return dict(self.f.kwargs(action='apply'), original_raw=self.f.raw,
                    destination='user', expected_prepared_raw=raw)

    def test_seven_fields_independent_derivation_raw_digest_and_purity(self):
        self.require_codec()
        raw, job, blobs = self.armed(existing=False)
        raw = b' \n' + raw + b'\t '
        expected = self.expected(raw, job)
        preserved = copy.deepcopy((self.f.original, job, blobs))
        with self.readonly(pure=True):
            actual = self.derive(raw, job, blobs)
            self.assertEqual(expected, actual)
            self.assertEqual(FIELDS, tuple(actual))
            self.assertEqual(actual, self.decode(e._json_bytes(actual), raw, job, blobs))
            self.assertEqual(actual, self.decode(json.dumps(actual, indent=2).encode(), raw, job, blobs))
        self.assertEqual(preserved, (self.f.original, job, blobs))
        self.assertNotEqual(c._sha(raw), m._hash(json.loads(raw)))
        self.assertEqual(13, len(json.loads(raw)))
        self.assertEqual('active', json.loads(raw)['expected_after']['journal']['state'])
        self.assertFalse((self.f.store / '.transactions').exists())
        self.assertFalse((self.f.jobpath / 'domains/user/committed.json').exists())

    def test_nested_prepared_after_key_order_preserves_independent_poststate_hash(self):
        self.require_codec()
        raw, job, blobs = self.armed(existing=False)
        claim = json.loads(raw)
        inventory = claim['expected_after']['inventory']
        self.assertTrue(inventory)
        self.assertTrue(any(len(row) > 1 for row in inventory))
        permuted = copy.deepcopy(claim)
        permuted['expected_after']['inventory'] = [
            dict(reversed(list(row.items()))) for row in inventory]
        self.assertNotEqual(tuple(inventory[0]),
                            tuple(permuted['expected_after']['inventory'][0]))

        # USER context surfaces are ordered [name, digest] pairs, not object
        # rows: retain their list order rather than inventing a key permutation.
        permuted_raw = b' \n' + json.dumps(permuted, indent=2).encode() + b'\t '
        self.assertEqual(claim, json.loads(permuted_raw))
        self.assertNotEqual(e._json_bytes(inventory),
                            e._json_bytes(permuted['expected_after']['inventory']))
        # The oracle uses KNOWN original fixture baselines and the accepted C3a
        # deriver, never the parsed afterstate or either completion helper.
        expected = self.expected(raw, job)
        permuted_expected = dict(expected, prepared_sha256=c._sha(permuted_raw))
        self.assertNotEqual(expected['prepared_sha256'], permuted_expected['prepared_sha256'])
        preserved = copy.deepcopy((self.f.original, job, blobs))
        with self.readonly(pure=True):
            # Both prearms must validate BEFORE checking the completion result;
            # no on-disk A1 digest update is needed for this pure codec test.
            for prepared_raw in (raw, permuted_raw):
                checked, _, _ = c._decode_prearm(
                    prepared_raw, self.f.original, job, self.memory(blobs))
                self.assertEqual(claim, checked)
            for prepared_raw, other_raw, wanted in (
                    (raw, permuted_raw, expected), (permuted_raw, raw, permuted_expected)):
                with self.subTest(permuted=prepared_raw == permuted_raw):
                    actual = self.derive(prepared_raw, job, blobs)
                    self.assertEqual(wanted, actual)
                    self.assertEqual(FIELDS, tuple(actual))
                    self.assertEqual(wanted, self.decode(
                        e._json_bytes(wanted), prepared_raw, job, blobs))
                    # Separately retain exact raw-reference rejection, not as
                    # a substitute for the nested-after semantic assertion.
                    with self.assertRaises(ValueError):
                        self.decode(e._json_bytes(wanted), other_raw, job, blobs)
        self.assertEqual(preserved, (self.f.original, job, blobs))

    def test_decoder_strict_typed_fields_keys_references_and_json(self):
        self.require_codec()
        raw, job, blobs = self.armed()
        valid = self.expected(raw, job)
        cases = []
        for field in FIELDS:
            missing = copy.deepcopy(valid)
            del missing[field]
            cases.append(e._json_bytes(missing))
        for field, values in dict(schema_version=[True, 0, 2, 1.0, '1'],
                job_id=[True, 'A' * 64, '0' * 64], destination=[True, 'project', None],
                prepared_sha256=['A' * 64, '0' * 64, 'a' * 63],
                import_id=[False, '0' * 64], poststate_sha256=[None, '0' * 64]).items():
            for value in values:
                cases.append(e._json_bytes(dict(valid, **{field: value})))
        for field, values in dict(schema_version=[True, 1.0, 2], inventory_sha256=['0' * 64, True],
                context_sha256=['0' * 64, None], domain_id=['0' * 64, []]).items():
            for value in values:
                candidate = copy.deepcopy(valid)
                candidate['domain_revision'][field] = value
                cases.append(e._json_bytes(candidate))
        for change in ('extra', 'missing'):
            candidate = copy.deepcopy(valid)
            if change == 'extra':
                candidate['domain_revision']['extra'] = 1
            else:
                del candidate['domain_revision']['domain_id']
            cases.append(e._json_bytes(candidate))
        cases.extend([e._json_bytes(dict(valid, unknown=1)),
            b'{"schema_version":1,' + e._json_bytes(valid).lstrip()[1:],
            e._json_bytes(valid).replace(b'"schema_version": 1', b'"schema_version": NaN', 1),
            b'{"schema_version":1e999}'])
        with self.readonly(pure=True):
            for index, candidate in enumerate(cases):
                with self.subTest(index=index), self.assertRaises(ValueError):
                    self.decode(candidate, raw, job, blobs)
            reordered = dict(reversed(list(valid.items())))
            self.assertEqual(valid, self.decode(e._json_bytes(reordered), raw, job, blobs))
            self.assertEqual(FIELDS, tuple(self.decode(e._json_bytes(reordered), raw, job, blobs)))

    def test_prearm_semantic_guards_not_stale_outer_completion_digest(self):
        self.require_codec()
        raw, job, blobs = self.armed(existing=False)
        value = json.loads(raw)
        cases = []
        for mutate in (
                lambda v: v.update(schema_version=True),
                lambda v: v.update(extra=1),
                lambda v: v.update(confinement=str(self.f.home)),
                lambda v: v['changes'].reverse(),
                lambda v: v['changes'][0].update(after_sha256='0' * 64),
                lambda v: v['changes'][0].update(after_blob='blobs/' + '0' * 64),
                lambda v: v['expected_before']['journal'].update(state='active'),
                lambda v: v['expected_before']['journal']['target_identities'].reverse(),
                lambda v: v['expected_after']['journal'].update(journal_blob='blobs/' + '0' * 64),
                lambda v: v['owned_directories'][0].update(inode=True),
                lambda v: v['owned_directories'].reverse(),
                lambda v: v['expected_after']['inventory'].append(dict(path='extra', kind='directory'))):
            candidate = copy.deepcopy(value)
            mutate(candidate)
            cases.append((e._json_bytes(candidate), blobs))
        manifest = json.loads(blobs[c._blob_reference(value['expected_before']['transition_blob'])])
        manifest['completed'] = ['user']
        changed = e._json_bytes(manifest)
        candidate = copy.deepcopy(value)
        candidate['expected_before']['transition_blob'] = 'blobs/' + c._sha(changed)
        cases.append((e._json_bytes(candidate), dict(blobs, **{c._sha(changed): changed})))
        valid = self.expected(raw, job)
        with self.readonly(pure=True):
            for index, (candidate, closure) in enumerate(cases):
                # Repin the completion's raw digest, so nested semantics, not a
                # stale outer completion fingerprint, must refuse the input.
                outer = dict(valid, prepared_sha256=c._sha(candidate))
                with self.subTest(index=index), self.assertRaises(ValueError):
                    self.decode(e._json_bytes(outer), candidate, job, closure)
            corrupted = dict(blobs)
            reference = value['expected_after']['journal']['journal_blob']
            corrupted[c._blob_reference(reference)] += b' '
            with self.assertRaises(ValueError):
                self.derive(raw, job, corrupted)

    def test_original_job_progress_and_metadata_are_not_reconstructed_from_forgery(self):
        self.require_codec()
        raw, job, blobs = self.armed()
        with self.readonly(pure=True):
            for field, value in (('schema_version', True), ('sequence', True),
                    ('phase', 'applying'), ('domain_order', ['user']), ('authorization_sha256', 'A' * 64),
                    ('home', str(self.f.project)), ('job_id', '0' * 64)):
                candidate = copy.deepcopy(job)
                candidate[field] = value
                with self.subTest(field=field), self.assertRaises(ValueError):
                    self.derive(raw, candidate, blobs)
            candidate = copy.deepcopy(job)
            candidate['domains']['user']['state'] = 'committed'
            with self.assertRaises(ValueError):
                self.derive(raw, candidate, blobs)
            candidate = copy.deepcopy(job)
            candidate['initial_ready']['existed'] = 1
            with self.assertRaises(ValueError):
                self.derive(raw, candidate, blobs)
            with self.assertRaises(TypeError):
                c._derive_private_completion(raw, self.f.original, job)

    def test_actual_large_publication_uses_shared_postproof_inside_retained_contexts(self):
        self.require_codec()
        self.require_proof()
        f = self.f
        f.job(existing=False, large=True)
        original = copy.deepcopy(f.prepared['job'])
        proof = b._validate_clean_user_poststate
        calls = []
        def observe(**request):
            f.assert_live()
            self.assertFalse((f.store / '.transactions').exists())
            with self.readonly():
                facts = proof(**request)
            f.assert_live()
            calls.append(request['expected_prepared_raw'])
            return facts
        with f.observed(), mock.patch.object(b, '_validate_clean_user_poststate', side_effect=observe):
            result = f.publish()
            self.assertEqual(set(), f.live)
        self.assertEqual(1, len(calls))
        raw = calls[0]
        blobs = {p.name: p.read_bytes() for p in (f.jobpath / 'blobs').iterdir()}
        expected = self.expected(raw, original)
        with self.readonly(pure=True):
            self.assertEqual(expected, self.derive(raw, original, blobs))
            self.assertEqual(expected, self.decode(e._json_bytes(expected), raw, original, blobs))
        self.assertEqual(17 * 1024 * 1024, len(f.raw))
        self.assertEqual(f.raw, f.planfile.read_bytes())
        self.assertEqual(f.raw, (f.jobpath / 'approved-plan.json').read_bytes())
        self.assertEqual({'status', 'destination', 'import_id', 'transaction_id',
                          'domain_revision', 'job_private_state'}, set(result))
        self.assertEqual('published-unrecorded', result['status'])
        self.assertEqual(expected['domain_revision'], result['domain_revision'])
        f.assert_private_unchanged()
        f.assert_released()
        with self.readonly():
            self.assertEqual(result['domain_revision'], proof(**self.proof_request(raw)))

    def published(self):
        self.require_proof()
        f = self.f
        f.job(existing=False)
        result = f.publish()
        raw = (f.jobpath / 'domains/user/prepared.json').read_bytes()
        with self.readonly():
            self.assertEqual(result['domain_revision'], b._validate_clean_user_poststate(**self.proof_request(raw)))
        return raw

    def test_fresh_proof_refusals_and_no_caller_capabilities(self):
        raw = self.published()
        request = self.proof_request(raw)
        with self.readonly():
            for change in (dict(expected_prepared_raw=raw + b' '), dict(original_raw=self.f.raw + b' '),
                    dict(approved_plan_file_sha256='0' * 64), dict(destination='project'),
                    dict(action='rollback'), dict(destination=[])):
                with self.subTest(keys=tuple(change)), self.assertRaises(ValueError):
                    b._validate_clean_user_poststate(**dict(request, **change))
            for key in ('callback', 'lock_status', 'tree_reader', 'proof', 'owner', 'writer',
                        'skip', 'view', 'canonical_poststate'):
                with self.subTest(key=key), self.assertRaises(TypeError):
                    b._validate_clean_user_poststate(**dict(request, **{key: {}}))
                with self.assertRaises(TypeError):
                    self.f.publish(**{key: {}})

    def test_clean_proof_checks_whole_inventory_context_marker_graph_and_pins(self):
        raw = self.published()
        f = self.f
        marker = f.store / '.import-completions' / (b._marker(f.original, f.sha, 'user')['import_id'] + '.json')
        lesson = next((f.store / 'lessons').glob('*.json'))
        paths = [(f.store / 'unexpected.json', b'{}'), (marker, marker.read_bytes() + b' '),
                 (lesson, lesson.read_bytes() + b' '), (f.home / 'AGENTS.md', b'# changed context\n')]
        for path, changed in paths:
            old = path.read_bytes() if path.exists() else None
            path.write_bytes(changed)
            try:
                with self.subTest(path=path.name), self.readonly(), self.assertRaises(ValueError):
                    b._validate_clean_user_poststate(**self.proof_request(raw))
            finally:
                path.unlink() if old is None else path.write_bytes(old)
        with mock.patch.object(c, '_check_owned_bindings', side_effect=ValueError('owned pin drift')):
            with self.readonly(), self.assertRaisesRegex(ValueError, 'owned pin drift'):
                b._validate_clean_user_poststate(**self.proof_request(raw))

    def test_postproof_failure_and_owner_exit_keep_postcleanup_classification(self):
        self.require_proof()
        f = self.f
        f.job(existing=False)
        with f.observed(), mock.patch.object(b, '_validate_clean_user_poststate',
                side_effect=ValueError('direct shared proof failure')):
            with self.assertRaisesRegex(ValueError, 'canonical publication completed; private state remains unrecorded'):
                f.publish()
        self.assertIn('core-cleanup', f.events)
        self.assertEqual(f.evidence['expected_after']['inventory'], m._tree(f.store)[0])
        f.assert_private_unchanged()
        self.assertFalse((f.store / '.transactions').exists())

    def test_actual_owner_normal_exit_failure_is_not_success_or_compensation(self):
        self.require_proof()
        f = self.f
        f.job(existing=False)
        proof, authority = b._validate_clean_user_poststate, c._revalidate_forward_authority
        completed_proof, refused_exit = [], []
        def after_proof(**request):
            result = proof(**request)
            completed_proof.append(True)
            return result
        def fail_actual_finally(**request):
            if completed_proof:
                f.assert_live()
                refused_exit.append(True)
                raise OSError('actual owning generator finally authority failure')
            return authority(**request)
        with f.observed(), \
                mock.patch.object(b, '_validate_clean_user_poststate', side_effect=after_proof), \
                mock.patch.object(c, '_revalidate_forward_authority', side_effect=fail_actual_finally):
            with self.assertRaisesRegex(ValueError, 'canonical publication completed; private state remains unrecorded'):
                f.publish()
        self.assertEqual([True], completed_proof)
        self.assertEqual([True], refused_exit)
        self.assertEqual(set(), f.live)
        self.assertFalse((f.store / '.transactions').exists())
        self.assertEqual(f.evidence['expected_after']['inventory'], m._tree(f.store)[0])
        f.assert_private_unchanged()

    def test_fresh_proof_protected_sources_positive_then_meaning_preserved_raw_drift(self):
        self.require_proof()
        f = self.f
        fixture = f.source_job(declared=False)
        f.publish()
        raw = (f.jobpath / 'domains/user/prepared.json').read_bytes()
        f.evidence = json.loads(raw)
        with self.readonly():
            b._validate_clean_user_poststate(**self.proof_request(raw))
        for kind in ('raw-handoff', 'configuration-owner', 'reference-only', 'current-receipt'):
            path = f.protected(fixture, kind)
            old = path.read_bytes()
            path.write_bytes(old + b' ')
            try:
                f.original_pins()
                with self.subTest(kind=kind), self.readonly(), self.assertRaises(ValueError):
                    b._validate_clean_user_poststate(**self.proof_request(raw))
            finally:
                path.write_bytes(old)
        f.foreign_pending(fixture)
        foreign = f.subtree(fixture.store)
        with self.readonly(), self.assertRaises(ValueError):
            b._validate_clean_user_poststate(**self.proof_request(raw))
        self.assertEqual(foreign, f.subtree(fixture.store))

    def assert_production_refuses(self):
        f = self.f
        before = f.snapshot_nodes()
        request = f.request()
        locators = {k: v for k, v in request.items() if k != 'transition'}
        authority = f.kwargs(action='apply')
        def enter_owner():
            with c._owned_domain_prearm(**request):
                self.fail('unsupported completion entered actual owner')
        calls = [lambda: c._read_forward_inputs(home_dir=f.home, job_id=f.job_id),
            lambda: c._read_prepared_inputs(home_dir=f.home, job_id=f.job_id),
            lambda: c.inspect_job(home_dir=f.home, job_id=f.job_id),
            lambda: c.revalidate_authority(**authority),
            lambda: c._revalidate_forward_authority(**authority),
            lambda: b._prepare_transition_domain(**request),
            lambda: b._read_armed_domain(**locators),
            lambda: b._validate_active_domain(**locators, active_transaction=object()),
            lambda: b._validate_clean_user_poststate(**dict(locators,
                expected_prepared_raw=(f.jobpath / 'domains/user/prepared.json').read_bytes())),
            lambda: b._publish_transition_domain(**request), enter_owner]
        with self.readonly(controller=True):
            for index, call in enumerate(calls):
                with self.subTest(reader=index), self.assertRaises(ValueError):
                    call()
        self.assertEqual(before, f.snapshot_nodes())

    def test_pure_future_u2_and_orphan_committed_do_not_enable_production(self):
        self.require_codec()
        self.require_proof()
        raw, original, blobs = self.armed(existing=False)
        completion = self.expected(raw, original)
        with self.readonly(pure=True):
            self.assertEqual(completion, self.derive(raw, original, blobs))
        f = self.f
        jobfile = f.jobpath / 'job.json'
        armed_raw = jobfile.read_bytes()
        committed = f.jobpath / 'domains/user/committed.json'
        committed_raw = e._json_bytes(completion)
        committed.write_bytes(committed_raw)
        committed.chmod(0o600)
        self.assert_production_refuses()  # A1 orphan: no adoption/deletion/replay.
        future = json.loads(armed_raw)
        future['sequence'] = 2
        future['domains']['user']['state'] = 'committed'
        future['domains']['user']['committed_sha256'] = c._sha(committed_raw)
        self.assertEqual(c._sha(raw), future['domains']['user']['prepared_sha256'])
        jobfile.write_bytes(e._json_bytes(future))
        self.assert_production_refuses()
        # Fully repinned alternative valid transaction and nested owned closure.
        claim = json.loads(raw)
        alternative, closure = c._evidence(f.original, original, f.transition['baselines'],
            'user', 'd' * 32, claim['expected_before']['journal']['target_identities'],
            owned_directories=claim['owned_directories'])
        alternative_raw = e._json_bytes(alternative)
        alternative_completion = self.expected(alternative_raw, original)
        with self.readonly(pure=True):
            self.assertEqual(alternative_completion, self.derive(alternative_raw, original, closure))
        for digest, content in closure.items():
            path = f.jobpath / 'blobs' / digest
            if not path.exists():
                path.write_bytes(content)
                path.chmod(0o600)
        (f.jobpath / 'domains/user/prepared.json').write_bytes(alternative_raw)
        committed_raw = e._json_bytes(alternative_completion)
        committed.write_bytes(committed_raw)
        future['domains']['user']['prepared_sha256'] = c._sha(alternative_raw)
        future['domains']['user']['committed_sha256'] = c._sha(committed_raw)
        jobfile.write_bytes(e._json_bytes(future))
        with self.assertRaisesRegex(ValueError, 'armed job envelope'):
            c._read_forward_inputs(home_dir=f.home, job_id=f.job_id)
        self.assert_production_refuses()
        committed.unlink()
        (f.jobpath / 'domains/user/prepared.json').write_bytes(raw)
        # Remove only fixture-added alternative closure, then test A1 + tmp.
        for path in (f.jobpath / 'blobs').iterdir():
            if path.name not in blobs:
                path.unlink()
        jobfile.write_bytes(armed_raw)
        temporary = f.jobpath / 'domains/user/committed.json.tmp'
        temporary.write_bytes(committed_raw)
        temporary.chmod(0o600)
        self.assert_production_refuses()

    def test_valid_future_nested_owned_claim_under_unchanged_root_still_refuses_phase(self):
        self.require_codec()
        self.require_proof()
        fixture = publication.execution.owned.OwnedScaffoldTests()
        fixture.setUp()
        self.addCleanup(fixture.doCleanups)
        self.f = f = fixture
        plan = f.missing_parent_job()
        original = copy.deepcopy(f.prepared['job'])
        root_identity = c._identity(f.store)
        owned = f.claims(f.closure(plan))
        self.assertTrue(owned)
        self.assertTrue(all(Path(row['path']).parent == f.store for row in owned))
        claim, blobs = f.representation(plan, owned)
        raw = e._json_bytes(claim)
        completion = self.expected(raw, original)
        with self.readonly(pure=True):
            self.assertEqual(completion, self.derive(raw, original, blobs))
            self.assertEqual(completion, self.decode(e._json_bytes(completion), raw, original, blobs))
        for directory in (f.jobpath / 'blobs', f.jobpath / 'domains', f.jobpath / 'domains/user'):
            directory.mkdir(mode=0o700)
        for digest, content in blobs.items():
            path = f.jobpath / 'blobs' / digest
            path.write_bytes(content)
            path.chmod(0o600)
        committed = e._json_bytes(completion)
        for name, content in (('prepared.json', raw), ('committed.json', committed)):
            path = f.jobpath / 'domains/user' / name
            path.write_bytes(content)
            path.chmod(0o600)
        future = copy.deepcopy(original)
        future['phase'], future['sequence'] = 'applying', 2
        future['domains']['user'].update(state='committed', prepared_sha256=c._sha(raw),
                                       committed_sha256=c._sha(committed))
        (f.jobpath / 'job.json').write_bytes(e._json_bytes(future))
        self.assertEqual(root_identity, c._identity(f.store))
        self.assertEqual(original['initial_directory_bindings'], future['initial_directory_bindings'])
        with self.readonly(), self.assertRaisesRegex(ValueError, 'armed job envelope'):
            c._read_forward_inputs(home_dir=f.home, job_id=f.job_id)
        self.assert_production_refuses()

    def test_actual_postcleanup_foreign_pending_keeps_canonical_user_and_foreign_journal(self):
        self.require_proof()
        f = self.f
        fixture = f.source_job(declared=False)
        original_core = e._apply_guarded_file_transaction
        foreign = {}
        def after_cleanup():
            with mock.patch.object(e, '_apply_guarded_file_transaction', original_core):
                f.foreign_pending(fixture)
            foreign.update(f.subtree(fixture.store))
        with f.observed(after_cleanup=after_cleanup):
            with self.assertRaisesRegex(ValueError, 'canonical publication completed; private state remains unrecorded'):
                f.publish()
        self.assertIn('core-cleanup', f.events)
        self.assertEqual(foreign, f.subtree(fixture.store))
        self.assertEqual(f.evidence['expected_after']['inventory'], m._tree(f.store)[0])
        self.assertFalse((f.store / '.transactions').exists())
        f.assert_private_unchanged()
        before = f.snapshot_nodes()
        with mock.patch.object(c, '_ownership', side_effect=AssertionError('armed retry ownership')):
            with self.assertRaises(ValueError):
                f.publish()
        self.assertEqual(before, f.snapshot_nodes())

    def test_original_bounds_protocol_and_no_new_artifact_cap(self):
        self.require_codec()
        raw, job, blobs = self.armed()
        self.assertEqual(64 * 1024 * 1024, c.PLAN_BYTES)
        self.assertEqual(256, c.MAX_DOMAINS)
        self.assertEqual(1024 * 1024, c.JOB_BYTES)
        self.assertEqual(16 * 1024, c.AUTH_BYTES)
        self.assertEqual(32 * c.PLAN_BYTES, c._EVIDENCE_BYTES)
        # Raw whitespace remains supported past job/string caps: no new cap.
        padded = raw + b' ' * (c.JOB_BYTES + 1)
        expected = self.expected(padded, job)
        with self.readonly(pure=True):
            self.assertEqual(expected, self.derive(padded, job, blobs))
            for version in (True, 5, 7):
                plan = copy.deepcopy(self.f.original)
                plan['plan_schema_version'] = version
                with self.subTest(version=version), self.assertRaises(ValueError):
                    c._derive_private_completion(raw, plan, job, self.memory(blobs))
            large_job = dict(job, extra='x' * c.JOB_BYTES)
            with self.assertRaises(ValueError):
                self.derive(raw, large_job, blobs)
            completion = self.expected(raw, job)
            excessive = e._json_bytes(dict(completion, extra='x' * (c.MAX_STRING + 1)))
            with self.assertRaises(ValueError):
                self.decode(excessive, raw, job, blobs)


if __name__ == '__main__':
    unittest.main()
