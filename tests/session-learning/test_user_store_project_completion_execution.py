"""Production project publication and private completion under real owners."""
import copy
from contextlib import contextmanager
import json
import os
from pathlib import Path
import unittest
from unittest import mock

import test_user_store_project_prefix_execution as execution

c, b, m, e = execution.c, execution.b, execution.m, execution.e


class ProjectCompletionExecutionTests(unittest.TestCase):
    def setUp(self):
        # Composition, never inheritance/importing another discovered TestCase.
        self.h = execution.ProjectPrefixExecutionTests()
        self.h.setUp()
        self.addCleanup(self.h.doCleanups)

    def publish(self, **changes):
        publisher = getattr(b, '_publish_and_complete_first_project', None)
        self.assertTrue(callable(publisher), 'missing production project completion publisher')
        return publisher(**self.h.request(**changes))

    def assert_after(self):
        h, f = self.h, self.h.f
        self.assertEqual(h.user_nodes, f.subtree(f.store))
        for path, raw in h.oracle['changes'].items():
            self.assertEqual(raw, path.read_bytes() if path.exists() else None)
        self.assertFalse((h.project_store / '.transactions').exists())

    def completed(self):
        h, f = self.h, self.h.f
        self.assert_after()
        self.assertEqual(h.source_nodes, f.subtree(f.sources))
        prepared = (f.jobpath / 'domains/project/prepared.json').read_bytes()
        committed = (f.jobpath / 'domains/project/committed.json').read_bytes()
        summary = (f.jobpath / 'job.json').read_bytes()
        # Independent original-derived seven-field oracle, not the new codec.
        inventory = [h.oracle['inventory'][name] for name in sorted(h.oracle['inventory'])]
        revision = dict(schema_version=1, inventory_sha256=m._hash(inventory),
            context_sha256=m._hash(h.oracle['context_surfaces']),
            domain_id=m._hash([f.original['destinations']['project']['root'],
                              f.original['destinations']['project']['store']]))
        post = dict(inventory=inventory, context_surfaces=h.oracle['context_surfaces'], domain_revision=revision)
        expected = dict(schema_version=1, job_id=f.job_id, destination='project',
            prepared_sha256=c._sha(prepared), import_id=json.loads(prepared)['import_id'],
            domain_revision=revision, poststate_sha256=c._sha(e._json_bytes(post)))
        self.assertEqual(expected, json.loads(committed))
        wanted = copy.deepcopy(json.loads(h.prefix_raw[0]))
        wanted['sequence'] = 4
        wanted['domains']['project'].update(state='committed', prepared_sha256=c._sha(prepared),
                                             committed_sha256=c._sha(committed))
        self.assertEqual(e._json_bytes(wanted), summary)
        for name, raw in zip(('approved-plan.json', 'authorization.json',
                             'domains/user/prepared.json', 'domains/user/committed.json'), h.prefix_raw[1:]):
            self.assertEqual(raw, (f.jobpath / name).read_bytes())
        self.assertEqual(('user', 'project'), m._validate_transition(f.raw, f.sha,
            dict(f.transition, completed=['user', 'project']), home_dir=f.home).completed)
        return prepared, committed, summary

    @contextmanager
    def completed_lifetime(self):
        h = self.h
        acquire, clean, core = c._acquire_completed_project_prefix, b._validate_prefix_clean, e._apply_guarded_file_transaction
        self.completed_reads, self.completed_proofs, self.core_calls = 0, 0, 0
        def read(**kwargs):
            h.assert_live()
            value = acquire(**kwargs)
            self.completed_reads += 1
            self.assertEqual(4, json.loads(value.closure[0])['sequence'])
            return value
        def proof(**kwargs):
            h.assert_live()
            value = clean(**kwargs)
            if json.loads((h.f.jobpath / 'job.json').read_bytes())['sequence'] == 4:
                self.completed_proofs += 1
            return value
        def transaction(*args, **kwargs):
            h.assert_live()
            self.core_calls += 1
            validate = kwargs['active_validator']
            def active(actual):
                h.assert_live()
                self.assertEqual(3, json.loads((h.f.jobpath / 'job.json').read_bytes())['sequence'])
                with self.assertRaises(ValueError):
                    m._validate_transition(h.f.raw, h.f.sha,
                        dict(h.f.transition, completed=['user', 'project']), home_dir=h.f.home)
                return validate(actual)
            kwargs['active_validator'] = active
            result = core(*args, **kwargs)
            h.assert_live()
            return result
        with mock.patch.object(c, '_acquire_completed_project_prefix', side_effect=read), \
                mock.patch.object(b, '_validate_prefix_clean', side_effect=proof), \
                mock.patch.object(e, '_apply_guarded_file_transaction', side_effect=transaction):
            yield
        self.assertEqual(1, self.core_calls)
        self.assertGreaterEqual(self.completed_reads, 2)
        self.assertGreaterEqual(self.completed_proofs, 2)

    def success(self, *, configured=False, large=False):
        h = self.h
        h.setup_prefix(configured=configured, large=large)
        f = h.f
        immutable = list((f.jobpath / 'blobs').iterdir()) + [f.jobpath / name for name in
            ('approved-plan.json', 'authorization.json', 'domains/user/prepared.json', 'domains/user/committed.json')]
        before = {path: (path.read_bytes(), path.stat().st_ino) for path in immutable}
        self.assertTrue(callable(getattr(b, '_publish_and_complete_first_project', None)),
                        'missing production project completion publisher')
        with h.lifetimes(), self.completed_lifetime():
            result = self.publish()
        prepared, committed, _ = self.completed()
        for path, pair in before.items():
            self.assertEqual(pair, (path.read_bytes(), path.stat().st_ino))
        self.assertEqual(dict(status='published-recorded', destination='project',
            import_id=json.loads(prepared)['import_id'], transaction_id=json.loads(prepared)['transaction_id'],
            domain_revision=json.loads(committed)['domain_revision'],
            job_private_state='applying-project-committed'), result)
        self.assertEqual(f.raw, (f.jobpath / 'approved-plan.json').read_bytes())

    def test_absent_store_production_completion(self):
        self.success()

    def test_configured_store_production_completion(self):
        self.success(configured=True)

    def test_exact_17mib_production_completion(self):
        self.success(large=True)
        self.assertEqual(17 * 1024 * 1024, len(self.h.f.raw))

    def fresh(self, *, configured=False):
        self.h.fresh()
        self.h.setup_prefix(configured=configured)

    def assert_uncertain(self, operation):
        with self.assertRaisesRegex(ValueError, 'canonical project publication completed; private completion not confirmed') as caught:
            operation()
        self.assertIsNotNone(caught.exception.__cause__)
        self.assertNotIn('rollback', str(caught.exception))
        self.assert_after()
        return caught.exception.__cause__

    def test_fixed_request_and_genuine_user_entry_only(self):
        h, f = self.h, self.h.f
        f.job(existing=False)
        before = f.snapshot_nodes()
        with mock.patch.object(e, '_apply_guarded_file_transaction', side_effect=AssertionError('unexpected core')):
            with self.assertRaises(ValueError):
                self.publish()
            for key in ('transition', 'proof', 'phase', 'reader', 'skip', 'owner', 'locks', 'preparation', 'expected_summary_raw'):
                with self.subTest(key=key), self.assertRaises(TypeError):
                    self.publish(**{key: {}})
            for action in ('rollback', None, True, []):
                with self.subTest(action=action), self.assertRaises(ValueError):
                    self.publish(action=action)
        self.assertEqual(before, f.snapshot_nodes())
        self.fresh()
        f = h.f
        for change in (dict(authorization_file=f.jobpath / 'authorization.json'),
                       dict(approved_plan_file_sha256='0' * 64), dict(destination='user'),
                       dict(original_raw=f.raw + b' ')):
            with self.subTest(change=change), self.assertRaises(ValueError):
                self.publish(**change)
        with h.lifetimes():
            self.publish()
        before = f.snapshot_nodes()
        with mock.patch.object(e, '_apply_guarded_file_transaction', side_effect=AssertionError('replay')):
            for action in ('apply', 'resume'):
                with self.assertRaises(ValueError):
                    self.publish(action=action)
            with self.assertRaises(ValueError):
                with c._owned_first_project_prearm(**h.request()):
                    self.fail('old owner admitted completion')
            with self.assertRaises(ValueError):
                b._prepare_after_committed_user(**h.request())
            with self.assertRaises(ValueError):
                b.import_domain(plan_file=f.planfile, approved_plan_file_sha256=f.sha,
                                home_dir=f.home, destination='project')
        self.assertEqual(before, f.snapshot_nodes())

    def test_prepared_user_and_prepared_project_are_not_new_entry_states(self):
        h, f = self.h, self.h.f
        f.job(existing=False)
        b._publish_transition_domain(**f.request())  # Genuine user publication, no private commitment.
        snapshot = f.snapshot_nodes()
        with self.assertRaises(ValueError):
            self.publish()
        self.assertEqual(snapshot, f.snapshot_nodes())
        self.fresh()
        f = h.f
        with h.lifetimes():
            with c._owned_first_project_prearm(**h.request()):
                pass  # Genuine preparation-only exit, no fake private metadata.
        snapshot = f.snapshot_nodes()
        with mock.patch.object(e, '_apply_guarded_file_transaction', side_effect=AssertionError('replay')):
            with self.assertRaises(ValueError):
                self.publish()
        self.assertEqual(snapshot, f.snapshot_nodes())

    def test_explicit_retained_copy_resume_with_original_missing(self):
        self.h.setup_prefix()
        h, f = self.h, self.h.f
        f.planfile.unlink()
        snapshot = f.snapshot_nodes()
        with self.assertRaises(ValueError):
            self.publish(action='apply')
        self.assertEqual(snapshot, f.snapshot_nodes())
        with h.lifetimes(), self.completed_lifetime():
            result = self.publish(action='resume')
        self.assertEqual('published-recorded', result['status'])
        self.completed()
        self.assertFalse(f.planfile.exists())

    def test_actual_active_refusal_rolls_back_project_without_false_completion_classification(self):
        self.h.setup_prefix(configured=True)
        h, f = self.h, self.h.f
        validate = b._validate_prefix_active
        saved = []
        def refused(**kwargs):
            h.assert_live()
            validate(**kwargs)  # Full genuine ACTIVE proof, then a real callback exception.
            saved.append(kwargs['active_transaction'])
            raise RuntimeError('deliberate active refusal')
        with h.lifetimes(), mock.patch.object(b, '_validate_prefix_active', side_effect=refused):
            with self.assertRaisesRegex(RuntimeError, 'deliberate active refusal'):
                self.publish()
        self.assertEqual(1, len(saved))
        self.assertEqual(h.user_nodes, f.subtree(f.store))
        self.assertEqual(h.source_nodes, f.subtree(f.sources))
        files, context = b._baseline_bytes(f.original, 'project', f.transition['baselines']['project'])
        before = {h.project_store / name: raw for name, raw in files.items()}
        before.update({f.project / name: raw for name, raw in context.items()})
        for path in h.oracle['changes']:
            self.assertEqual(before.get(path), path.read_bytes() if path.exists() else None)
        self.assertEqual(3, json.loads((f.jobpath / 'job.json').read_bytes())['sequence'])
        self.assertFalse((f.jobpath / 'domains/project/committed.json').exists())
        self.assertFalse((h.project_store / '.transactions').exists())

    @contextmanager
    def completion_io_fault(self, target, boundary):
        h = self.h
        exclusive, fdopen, fsync, directory = c._exclusive, os.fdopen, os.fsync, c._fsync_directory
        self.injected, self.attempted = False, None
        def fail():
            self.injected = True
            h.assert_live()
            raise RuntimeError('injected completion ' + boundary)
        class Stream:
            def __init__(inner, stream):
                inner.stream = stream
            def __enter__(inner):
                if boundary == 'after-create':
                    inner.stream.close()
                    fail()
                return inner
            def __exit__(inner, *args):
                return inner.stream.__exit__(*args)
            def write(inner, raw):
                if boundary == 'before-write':
                    fail()
                if boundary == 'partial':
                    inner.stream.write(raw[:len(raw) // 2])
                    fail()
                result = inner.stream.write(raw)
                if boundary == 'after-write':
                    fail()
                return result
            def flush(inner):
                if boundary == 'before-flush':
                    fail()
                result = inner.stream.flush()
                if boundary == 'after-flush':
                    fail()
                return result
            def fileno(inner):
                return inner.stream.fileno()
        def create(path, raw):
            if Path(path) == target:
                self.attempted = raw
                h.assert_live()
                if boundary == 'before-create':
                    fail()
            return exclusive(path, raw)
        def opened(fd, *args, **kwargs):
            path = Path(os.readlink('/proc/self/fd/' + str(fd)))
            stream = fdopen(fd, *args, **kwargs)
            return Stream(stream) if path == target else stream
        def synced(fd):
            if Path(os.readlink('/proc/self/fd/' + str(fd))) == target:
                if boundary == 'before-file-fsync':
                    fail()
                result = fsync(fd)
                if boundary == 'after-file-fsync':
                    fail()
                return result
            return fsync(fd)
        def durable(path):
            selected = Path(path) == target.parent and self.attempted is not None
            if selected and boundary == 'before-directory-fsync':
                fail()
            result = directory(path)
            if selected and boundary == 'after-directory-fsync':
                fail()
            return result
        with mock.patch.object(c, '_exclusive', side_effect=create), \
                mock.patch.object(os, 'fdopen', side_effect=opened), \
                mock.patch.object(os, 'fsync', side_effect=synced), \
                mock.patch.object(c, '_fsync_directory', side_effect=durable):
            yield
        self.assertTrue(self.injected)
        self.assertIsNotNone(self.attempted)

    def io_matrix(self, *, temporary):
        boundaries = ('before-create', 'after-create', 'before-write', 'partial', 'after-write',
                      'before-flush', 'after-flush', 'before-file-fsync', 'after-file-fsync',
                      'before-directory-fsync', 'after-directory-fsync')
        for boundary in boundaries:
            with self.subTest(boundary=boundary):
                self.fresh()
                h, f = self.h, self.h.f
                target = f.jobpath / ('.job.json.completing' if temporary else 'domains/project/committed.json')
                originals = {path: (path.read_bytes(), path.stat().st_ino) for path in (f.jobpath / 'blobs').iterdir()}
                with h.lifetimes(), self.completion_io_fault(target, boundary):
                    cause = self.assert_uncertain(self.publish)
                    self.assertIsInstance(cause, RuntimeError)
                assert self.attempted is not None
                expected = (None if boundary == 'before-create' else b'' if boundary in ('after-create', 'before-write')
                            else self.attempted[:len(self.attempted) // 2] if boundary == 'partial' else self.attempted)
                self.assertEqual(expected, target.read_bytes() if target.exists() else None)
                self.assertEqual(3, json.loads((f.jobpath / 'job.json').read_bytes())['sequence'])
                if temporary:
                    self.assertTrue((f.jobpath / 'domains/project/committed.json').exists())
                else:
                    self.assertFalse((f.jobpath / '.job.json.completing').exists())
                self.assertEqual(h.source_nodes, f.subtree(f.sources))
                for path, pair in originals.items():
                    self.assertEqual(pair, (path.read_bytes(), path.stat().st_ino))
                # Exact private partials survive; no adoption or repair on another call.
                snapshot = f.snapshot_nodes()
                with self.assertRaises(ValueError):
                    self.publish(action='resume')
                self.assertEqual(snapshot, f.snapshot_nodes())

    def test_committed_io_boundaries_preserve_actual_partials(self):
        self.io_matrix(temporary=False)

    def test_completing_summary_io_boundaries_preserve_actual_partials(self):
        self.io_matrix(temporary=True)

    def test_summary_replace_and_postreplace_directory_barriers(self):
        for boundary in ('before-replace', 'after-replace', 'before-directory-fsync', 'after-directory-fsync'):
            with self.subTest(boundary=boundary):
                self.fresh()
                h, f = self.h, self.h.f
                replace, directory = os.replace, c._fsync_directory
                injected = []
                def fail():
                    h.assert_live()
                    injected.append(boundary)
                    raise RuntimeError(boundary)
                def replaced(source, target):
                    selected = Path(source).name == '.job.json.completing'
                    if selected and boundary == 'before-replace':
                        fail()
                    value = replace(source, target)
                    if selected and boundary == 'after-replace':
                        fail()
                    return value
                def synced(path):
                    selected = Path(path) == f.jobpath and json.loads((f.jobpath / 'job.json').read_bytes())['sequence'] == 4
                    if selected and boundary == 'before-directory-fsync':
                        fail()
                    value = directory(path)
                    if selected and boundary == 'after-directory-fsync':
                        fail()
                    return value
                with h.lifetimes(), mock.patch.object(os, 'replace', side_effect=replaced), \
                        mock.patch.object(c, '_fsync_directory', side_effect=synced):
                    self.assert_uncertain(self.publish)
                self.assertEqual([boundary], injected)
                self.assertEqual(boundary == 'before-replace', (f.jobpath / '.job.json.completing').exists())
                self.assertEqual(3 if boundary == 'before-replace' else 4,
                                 json.loads((f.jobpath / 'job.json').read_bytes())['sequence'])
                self.assertTrue((f.jobpath / 'domains/project/committed.json').is_file())

    def test_completed_readback_and_normal_finalizer_failures_are_uncertain(self):
        for boundary in ('before-readback', 'after-readback', 'final-proof', 'canonical-exit', 'private-exit'):
            with self.subTest(boundary=boundary):
                self.fresh()
                h, f = self.h, self.h.f
                acquire, clean, checked = c._acquire_completed_project_prefix, b._validate_prefix_clean, e._checked_writer_lock
                calls, injected, saved = [], [], []
                real_owner = c._owned_first_project_completion
                @contextmanager
                def owning(**kwargs):
                    with real_owner(**kwargs) as held:
                        saved.append(held)
                        yield held
                def fail():
                    injected.append(boundary)
                    raise RuntimeError(boundary)
                def read(**kwargs):
                    h.assert_live()
                    if boundary == 'before-readback':
                        fail()
                    value = acquire(**kwargs)
                    if boundary == 'after-readback':
                        fail()
                    return value
                def proof(**kwargs):
                    value = clean(**kwargs)
                    if json.loads((f.jobpath / 'job.json').read_bytes())['sequence'] == 4:
                        calls.append('complete')
                        if boundary == 'final-proof' and len(calls) == 2:
                            fail()
                    return value
                @contextmanager
                def canonical(*args, **kwargs):
                    with checked(*args, **kwargs) as lock:
                        yield lock
                    if boundary == 'canonical-exit':
                        fail()
                # Apply owner wrapper inside lifetime wrapper, observing actual FD close.
                with h.lifetimes(), mock.patch.object(c, '_acquire_completed_project_prefix', side_effect=read), \
                        mock.patch.object(b, '_validate_prefix_clean', side_effect=proof), \
                        mock.patch.object(c, '_owned_first_project_completion', side_effect=owning), \
                        mock.patch.object(e, '_checked_writer_lock', side_effect=canonical):
                    actual_owner = c._ownership
                    @contextmanager
                    def private_observed(*args, **kwargs):
                        with actual_owner(*args, **kwargs):
                            yield
                        if boundary == 'private-exit':
                            fail()
                    with mock.patch.object(c, '_ownership', side_effect=private_observed):
                        cause = self.assert_uncertain(self.publish)
                        self.assertIsInstance(cause, RuntimeError)
                self.assertEqual([boundary], injected)
                self.completed()
                self.assertEqual(1, len(saved))
                for guard in (saved[0].prewrite, saved[0].after_cleanup):
                    with self.assertRaisesRegex(ValueError, 'no longer belongs to a live invocation'):
                        guard()
                with self.assertRaisesRegex(ValueError, 'no longer belongs to a live invocation'):
                    saved[0].active(object())


    def test_sources_and_user_world_stay_real_at_new_completion_boundaries(self):
        for phase, kind in (('before-completion', 'raw-handoff'), ('readback', 'configuration-owner'),
                            ('finalizer', 'raw-handoff'), ('finalizer', 'user-inventory'),
                            ('readback', 'external-authorization')):
            with self.subTest(phase=phase, kind=kind):
                self.fresh(configured=True)
                h, f = self.h, self.h.f
                path = (f.store / 'unexpected' if kind == 'user-inventory' else f.authfile
                        if kind == 'external-authorization' else f.protected(h.retained_fixture, kind))
                raw = path.read_bytes() if path.exists() else b''
                clean, acquire = b._validate_prefix_clean, c._acquire_completed_project_prefix
                proofs, injected, snapshot = [], [], []
                def drift():
                    h.assert_live()
                    path.write_bytes(raw + b' ')
                    injected.append(kind)
                    snapshot.append(f.subtree(f.store))
                def proof(**kwargs):
                    result = clean(**kwargs)
                    sequence = json.loads((f.jobpath / 'job.json').read_bytes())['sequence']
                    proofs.append(sequence)
                    if not injected and ((phase == 'before-completion' and proofs == [3])
                                         or (phase == 'finalizer' and sequence == 4)):
                        drift()
                    return result
                def read(**kwargs):
                    result = acquire(**kwargs)
                    if phase == 'readback' and not injected:
                        drift()
                    return result
                # The intentional USER fault must not be mistaken for publisher effects.
                with h.lifetimes(), mock.patch.object(b, '_validate_prefix_clean', side_effect=proof), \
                        mock.patch.object(c, '_acquire_completed_project_prefix', side_effect=read):
                    with self.assertRaisesRegex(ValueError, 'private completion not confirmed'):
                        self.publish()
                self.assertEqual([kind], injected)
                self.assertEqual(raw + b' ', path.read_bytes())
                self.assertEqual(snapshot[0], f.subtree(f.store))
                if kind != 'user-inventory':
                    self.assertEqual(h.user_nodes, f.subtree(f.store))
                for target, expected in h.oracle['changes'].items():
                    self.assertEqual(expected, target.read_bytes() if target.exists() else None)
                self.assertEqual(3 if phase == 'before-completion' else 4,
                                 json.loads((f.jobpath / 'job.json').read_bytes())['sequence'])
                self.assertFalse((h.project_store / '.transactions').exists())

    def substitute_completed_prefix(self):
        h, f = self.h, self.h.f
        state = c._acquire_completed_project_prefix(home_dir=f.home, job_id=f.job_id)
        files = {path.relative_to(f.jobpath).as_posix(): path.read_bytes()
                 for path in f.jobpath.rglob('*') if path.is_file()}
        user_raw = files['domains/user/prepared.json'] + b' \n'
        load = lambda ref: files[ref]
        user_commit = e._json_bytes(c._derive_private_completion(user_raw, state.plan, state.original_job, load))
        logical = c._armed_summary(state.original_job, user_raw)
        logical['sequence'] = 2
        logical['domains']['user'].update(state='committed', committed_sha256=c._sha(user_commit))
        summary = json.loads(files['job.json'])
        summary['domains']['user'] = logical['domains']['user']
        files.update({'job.json': e._json_bytes(summary), 'domains/user/prepared.json': user_raw,
                      'domains/user/committed.json': user_commit})
        # Structural consistency FIRST, followed by actual physical closure.
        c._validate_project_file_map(files, original_plan_raw=f.raw, original_job=state.original_job,
            original_plan_path=state.original_job['original_plan_path'], user_summary_raw=e._json_bytes(logical))
        for name in ('job.json', 'domains/user/prepared.json', 'domains/user/committed.json'):
            (f.jobpath / name).write_bytes(files[name])
        actual = c._acquire_completed_project_prefix(home_dir=f.home, job_id=f.job_id)
        self.assertEqual(user_raw, actual.closure[3])

    def test_structurally_valid_prefix_substitution_cannot_replace_invocation_memory(self):
        for phase in ('prepared', 'completed'):
            with self.subTest(phase=phase):
                self.fresh()
                h, f = self.h, self.h.f
                clean, acquire = b._validate_prefix_clean, c._acquire_completed_project_prefix
                injected, snapshot = [], []
                def proof(**kwargs):
                    result = clean(**kwargs)
                    if phase == 'prepared' and not injected:
                        h.substitute_prefix()
                        injected.append(phase)
                        snapshot.append(f.subtree(f.jobpath))
                    return result
                def read(**kwargs):
                    result = acquire(**kwargs)
                    if phase == 'completed' and not injected:
                        injected.append(phase)  # avoid recursion in structural validation
                        self.substitute_completed_prefix()
                        snapshot.append(f.subtree(f.jobpath))
                    return result
                with h.lifetimes(), mock.patch.object(b, '_validate_prefix_clean', side_effect=proof), \
                        mock.patch.object(c, '_acquire_completed_project_prefix', side_effect=read):
                    cause = self.assert_uncertain(self.publish)
                    self.assertRegex(str(cause), 'whole prefix invocation')
                self.assertEqual([phase], injected)
                self.assertEqual(snapshot[0], f.subtree(f.jobpath))

    def test_logical_completion_hash_is_not_reordered_prepared_raw_hash(self):
        derive = c._project_evidence
        def reverse(value):
            if isinstance(value, dict):
                return {key: reverse(value[key]) for key in reversed(value)}
            if isinstance(value, list):
                return [reverse(item) for item in value]
            return value
        def reordered(**kwargs):
            evidence, blobs = derive(**kwargs)
            return reverse(evidence), blobs
        with mock.patch.object(c, '_project_evidence', side_effect=reordered):
            self.success()
        prepared, committed, _ = self.completed()
        after = json.loads(prepared)['expected_after']
        parsed_clean = dict(inventory=after['inventory'], context_surfaces=after['context_surfaces'],
                            domain_revision=after['domain_revision'])
        self.assertNotEqual(c._sha(e._json_bytes(parsed_clean)), json.loads(committed)['poststate_sha256'])
        self.assertEqual(c._sha(prepared), json.loads(committed)['prepared_sha256'])


if __name__ == '__main__':
    unittest.main()
