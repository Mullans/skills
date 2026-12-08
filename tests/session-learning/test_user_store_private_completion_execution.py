"""C5.2 actual first USER publication and fail-closed private completion IO."""
import copy
from contextlib import ExitStack, contextmanager
import json
import os
from pathlib import Path
import stat
import unittest
from typing import Any
from unittest import mock

import test_user_store_private_completion as codec_tests
import test_user_store_transition_publication as publication

c, b, m, e = publication.c, publication.b, publication.m, publication.e


class CompletionExecutionTests(unittest.TestCase):
    f: Any
    initial: dict
    clean_nodes: dict
    armed_raw: bytes

    def setUp(self):
        self.f = publication.PublicationTests()
        self.f.setUp()
        self.addCleanup(self.f.doCleanups)

    def require_entry(self):
        for obj, name in ((b, '_publish_and_complete_first_user'),
                          (c, '_owned_first_user_completion'),
                          (c, '_read_completion_inputs'),
                          (c, '_revalidate_completion_authority')):
            self.assertTrue(callable(getattr(obj, name, None)), 'missing C5.2 ' + name)

    def publish(self, **changes):
        self.require_entry()
        return b._publish_and_complete_first_user(**self.f.request(**changes))

    def read(self):
        return c._read_completion_inputs(home_dir=self.f.home, job_id=self.f.job_id)

    def expected(self, raw):
        fixture = codec_tests.PrivateCompletionTests()
        fixture.f = self.f
        return fixture.expected(raw, self.initial)

    def locators(self):
        return {k: v for k, v in self.f.request().items() if k != 'transition'}

    @contextmanager
    def observed(self, *, after_yield=None, at_callback=None, after_cleanup=None):
        self.require_entry()
        f = self.f
        self.initial = copy.deepcopy(f.prepared['job'])
        owner, core, active = c._owned_first_user_completion, e._apply_guarded_file_transaction, b._validate_active_domain
        @contextmanager
        def owning(**request):
            with owner(**request) as raw:
                f.hydrate(raw)
                if after_yield:
                    after_yield()
                yield raw
        def callback(**request):
            f.check_callback(request['active_transaction'])
            f.events.append('active-callback')
            if at_callback:
                at_callback()
            with ExitStack() as stack:
                for obj, name in ((c, '_ownership'), (e, '_checked_writer_lock'),
                                  (e, 'recover_transactions'), (e, 'writer_lock')):
                    stack.enter_context(mock.patch.object(obj, name, side_effect=AssertionError(name)))
                return active(**request)
        def guarded(*args, **kwargs):
            f.assert_live()
            f.events.append('core-entry')
            self.assertEqual((f.store, f.candidates), args)
            self.assertEqual(f.evidence['transaction_id'], kwargs['transaction_id'])
            self.assertEqual(f.store, kwargs['transaction_store'])
            result = core(*args, **kwargs)
            self.assertFalse((f.store / '.transactions').exists())
            f.events.append('core-cleanup')
            self.clean_nodes = self.protected_nodes()
            self.armed_raw = (f.jobpath / 'job.json').read_bytes()
            if after_cleanup:
                after_cleanup()
            return result
        with f.lifetimes(), ExitStack() as stack:
            for obj, name, fn in ((c, '_owned_first_user_completion', owning),
                                 (e, '_apply_guarded_file_transaction', guarded),
                                 (b, '_validate_active_domain', callback)):
                stack.enter_context(mock.patch.object(obj, name, side_effect=fn))
            for name in ('apply_file_transaction', 'recover_transactions', 'writer_lock'):
                stack.enter_context(mock.patch.object(e, name, side_effect=AssertionError(name)))
            yield

    def protected_nodes(self):
        f = self.f
        private = c._base(f.home).relative_to(f.base).as_posix()
        return {k: v for k, v in f.snapshot_nodes().items()
                if k != private and not k.startswith(private + '/')}

    def assert_post(self):
        f = self.f
        self.assertEqual(f.evidence['expected_after']['inventory'], m._tree(f.store)[0])
        self.assertFalse((f.store / '.transactions').exists())
        self.assertEqual(set(), f.live)
        for name, (dev, ino, raw) in f.private_before_core.items():
            if name == 'job.json':
                continue
            path = f.jobpath / name
            self.assertEqual((dev, ino), (path.stat().st_dev, path.stat().st_ino))
            if raw is not None:
                self.assertEqual(raw, path.read_bytes())

    def test_real_17mib_completion_inside_actual_contexts_and_readonly_bookkeeping(self):
        self.require_entry()
        f = self.f
        f.job(existing=False, large=True)
        exclusive, replace, reader = c._exclusive, c.os.replace, c._read_completion_inputs
        proof = b._validate_clean_user_completion_poststate
        events = []
        def held(label):
            f.assert_live()
            self.assertEqual(self.clean_nodes, self.protected_nodes())
            events.append(label)
        def write(path, raw):
            if 'core-cleanup' in f.events:
                held(Path(path).name)
                result = exclusive(path, raw)
                held('durable-' + Path(path).name)
                return result
            return exclusive(path, raw)
        def renamed(src, dst):
            if Path(src).name == '.job.json.completing':
                held('replace')
            return replace(src, dst)
        def read(**request):
            result = reader(**request)
            if result[4] is not None:
                held('u2-readback')
            return result
        def postproof(**request):
            held('u2-full-proof')
            return proof(**request)
        with self.observed(), mock.patch.object(c, '_exclusive', side_effect=write), \
                mock.patch.object(c.os, 'replace', side_effect=renamed), \
                mock.patch.object(c, '_read_completion_inputs', side_effect=read), \
                mock.patch.object(b, '_validate_clean_user_completion_poststate', side_effect=postproof):
            result = self.publish()
            self.assertEqual(set(), f.live, 'result preceded context release')
        self.assertEqual(17 * 1024 * 1024, len(f.raw))
        self.assertEqual('published-recorded', result['status'])
        self.assertEqual('applying-user-committed', result['job_private_state'])
        self.assertEqual({'status', 'destination', 'import_id', 'transaction_id', 'domain_revision', 'job_private_state'}, set(result))
        observed = self.read()
        raw, committed = observed[3:]
        expected = self.expected(raw)
        self.assertEqual(codec_tests.FIELDS, tuple(json.loads(committed)))
        self.assertEqual(e._json_bytes(expected), committed)
        summary = copy.deepcopy(self.initial)
        summary['phase'], summary['sequence'] = 'applying', 2
        summary['domains']['user'].update(state='committed', prepared_sha256=c._sha(raw), committed_sha256=c._sha(committed))
        self.assertEqual(e._json_bytes(summary), observed[0])
        self.assertEqual((f.raw, f.authfile.read_bytes()), observed[1:3])
        self.assertEqual(expected['domain_revision'], result['domain_revision'])
        self.assertEqual(13, len(json.loads(raw)))
        self.assertEqual((64 * 1024 * 1024, 256), (c.PLAN_BYTES, c.MAX_DOMAINS))
        for event in ('committed.json', 'durable-committed.json', '.job.json.completing',
                      'durable-.job.json.completing', 'replace', 'u2-readback', 'u2-full-proof'):
            self.assertIn(event, events)
        self.assert_post()
        f.assert_released()

    def test_completion_reader_p0_a1_u2_and_old_readers_remain_strict(self):
        self.require_entry()
        f = self.f
        f.job(existing=False)
        self.assertEqual((None, None), self.read()[3:])
        with self.observed(after_yield=lambda: self.assertEqual(None, self.read()[4])):
            self.publish()
        self.assertIsInstance(self.read()[4], bytes)
        fixture = codec_tests.PrivateCompletionTests()
        fixture.f = f
        fixture.assert_production_refuses()
        before = f.snapshot_nodes()
        with mock.patch.object(c, '_ownership', side_effect=AssertionError('U2 ownership')):
            for action in ('apply', 'resume'):
                with self.assertRaises(ValueError):
                    self.publish(action=action)
        self.assertEqual(before, f.snapshot_nodes())

    def test_existing_ready_unchanged_and_empty_ready_stays_absent(self):
        self.require_entry()
        f = self.f
        f.job()
        ready = (f.store / 'ready.json').read_bytes()
        self.publish()
        self.assertEqual(ready, (f.store / 'ready.json').read_bytes())
        self.assertEqual(2, json.loads(self.read()[0])['sequence'])

    def fresh(self, *, source=None) -> Any:
        self.f = f = publication.PublicationTests()
        f.setUp()
        self.addCleanup(f.doCleanups)
        if source is not None:
            return f.source_job(declared=source)
        f.job(existing=False)
        return f

    def assert_no_retry(self):
        f = self.f
        before = f.snapshot_nodes()
        with mock.patch.object(c, '_ownership', side_effect=AssertionError('existing progress adopted')), \
                mock.patch.object(e, '_apply_guarded_file_transaction', side_effect=AssertionError('replayed')):
            for action in ('apply', 'resume'):
                with self.assertRaises((ValueError, OSError)):
                    self.publish(action=action)
        self.assertEqual(before, f.snapshot_nodes())

    def test_every_private_io_boundary_preserves_known_closed_or_partial_state(self):
        self.require_entry()
        # Classify by actual path/descriptor and operation, NEVER global fsync
        # call counts that might fail before canonical publication.
        cases = [(name, op, side) for name in ('committed.json', '.job.json.completing')
                 for op in ('create', 'write', 'flush', 'file-fsync', 'dir-fsync')
                 for side in ('before', 'after')]
        cases += [(name, op, side) for name, op in
                  (('summary', 'replace'), ('summary', 'dir-fsync'), ('u2', 'readback'))
                  for side in ('before', 'after')]
        cases += [('committed.json', 'partial-write', 'during'), ('u2', 'finalguard', 'before')]
        for name, op, side in cases:
            with self.subTest(file=name, operation=op, side=side):
                f = self.fresh()
                state = {'active': None, 'replaced': False, 'proof': False, 'fired': False}
                exclusive, opened, fdopen, sync = c._exclusive, c.os.open, c.os.fdopen, os.fsync
                directory, replace, reader = c._fsync_directory, c.os.replace, c._read_completion_inputs
                proof, authority = b._validate_clean_user_completion_poststate, c._revalidate_completion_authority
                def hit(file, operation, when):
                    if (file, operation, when) == (name, op, side) and not state['fired']:
                        f.assert_live()
                        self.assertIn('core-cleanup', f.events)
                        self.assertEqual(self.clean_nodes, self.protected_nodes())
                        state['fired'] = True
                        raise OSError('injected ' + '/'.join((name, op, side)))
                def create(path, flags, *args, **kwargs):
                    target = Path(path).name
                    if state['active'] == target and flags & os.O_EXCL:
                        hit(target, 'create', 'before')
                        fd = opened(path, flags, *args, **kwargs)
                        try:
                            hit(target, 'create', 'after')
                        except OSError:
                            os.close(fd)
                            raise
                        return fd
                    return opened(path, flags, *args, **kwargs)
                class Stream:
                    def __init__(self, stream, target):
                        self.stream, self.target = stream, target
                    def __enter__(self):
                        self.stream.__enter__()
                        return self
                    def __exit__(self, *args):
                        return self.stream.__exit__(*args)
                    def fileno(self):
                        return self.stream.fileno()
                    def write(self, raw):
                        hit(self.target, 'write', 'before')
                        if (self.target, 'partial-write', 'during') == (name, op, side):
                            self.stream.write(raw[:5])
                            hit(self.target, 'partial-write', 'during')
                        result = self.stream.write(raw)
                        hit(self.target, 'write', 'after')
                        return result
                    def flush(self):
                        hit(self.target, 'flush', 'before')
                        result = self.stream.flush()
                        hit(self.target, 'flush', 'after')
                        return result
                def stream(fd, mode, *args, **kwargs):
                    value = fdopen(fd, mode, *args, **kwargs)
                    return Stream(value, state['active']) if state['active'] and mode == 'wb' else value
                def write(path, raw):
                    if Path(path).name not in ('committed.json', '.job.json.completing'):
                        return exclusive(path, raw)
                    state['active'] = Path(path).name
                    try:
                        return exclusive(path, raw)
                    finally:
                        state['active'] = None
                def fsync(fd):
                    if state['active'] and stat.S_ISREG(os.fstat(fd).st_mode):
                        hit(state['active'], 'file-fsync', 'before')
                        result = sync(fd)
                        hit(state['active'], 'file-fsync', 'after')
                        return result
                    return sync(fd)
                def dirsync(path):
                    target = state['active'] or ('summary' if state['replaced'] else None)
                    if target:
                        hit(target, 'dir-fsync', 'before')
                    result = directory(path)
                    if target:
                        hit(target, 'dir-fsync', 'after')
                    return result
                def renamed(src, dst):
                    if Path(src).name != '.job.json.completing':
                        return replace(src, dst)
                    hit('summary', 'replace', 'before')
                    result = replace(src, dst)
                    state['replaced'] = True
                    hit('summary', 'replace', 'after')
                    return result
                def read(**request):
                    if state['replaced']:
                        hit('u2', 'readback', 'before')
                    result = reader(**request)
                    if state['replaced']:
                        hit('u2', 'readback', 'after')
                    return result
                def fullproof(**request):
                    result = proof(**request)
                    state['proof'] = True
                    return result
                def finalguard(**request):
                    if state['proof']:
                        hit('u2', 'finalguard', 'before')
                    return authority(**request)
                with self.observed(), ExitStack() as stack:
                    # Chain the fixture's transparent real-fsync observer, not
                    # the pre-observation reference (which hides its evidence).
                    sync = os.fsync
                    for obj, attr, fn in ((c, '_exclusive', write), (c.os, 'open', create),
                            (c.os, 'fdopen', stream), (os, 'fsync', fsync),
                            (c, '_fsync_directory', dirsync), (c.os, 'replace', renamed),
                            (c, '_read_completion_inputs', read),
                            (b, '_validate_clean_user_completion_poststate', fullproof),
                            (c, '_revalidate_completion_authority', finalguard)):
                        stack.enter_context(mock.patch.object(obj, attr, side_effect=fn))
                    with self.assertRaisesRegex(ValueError, 'canonical publication completed; private completion not confirmed'):
                        self.publish()
                self.assertTrue(state['fired'], 'fault did not reach the named actual boundary')
                self.assert_post()
                self.assertEqual(self.clean_nodes, self.protected_nodes())
                summary = json.loads((f.jobpath / 'job.json').read_bytes())
                committed = f.jobpath / 'domains/user/committed.json'
                temporary = f.jobpath / '.job.json.completing'
                expected_committed = e._json_bytes(self.expected((f.jobpath / 'domains/user/prepared.json').read_bytes()))
                if committed.exists():
                    empty = name == 'committed.json' and (op == 'create' or op == 'write' and side == 'before')
                    self.assertEqual(expected_committed[:5] if op == 'partial-write' else
                                     b'' if empty else expected_committed, committed.read_bytes())
                if temporary.exists():
                    expected_summary = copy.deepcopy(self.initial)
                    expected_summary['phase'], expected_summary['sequence'] = 'applying', 2
                    expected_summary['domains']['user'].update(state='committed',
                        prepared_sha256=c._sha((f.jobpath / 'domains/user/prepared.json').read_bytes()),
                        committed_sha256=c._sha(expected_committed))
                    empty = name == '.job.json.completing' and (op == 'create' or op == 'write' and side == 'before')
                    self.assertEqual(b'' if empty else e._json_bytes(expected_summary), temporary.read_bytes())
                if state['replaced']:
                    self.assertEqual(2, summary['sequence'])
                    self.assertIsInstance(self.read()[4], bytes)
                    self.assertFalse(temporary.exists())
                else:
                    self.assertEqual(self.armed_raw, (f.jobpath / 'job.json').read_bytes())
                    if name == 'committed.json' and op == 'create' and side == 'before':
                        self.assertFalse(committed.exists())
                        self.assertIsNone(self.read()[4])
                    else:
                        self.assertTrue(committed.exists())
                        with self.assertRaises((ValueError, OSError)):
                            self.read()
                    if op == 'partial-write':
                        self.assertEqual(5, len(committed.read_bytes()))
                self.assert_no_retry()

    def test_helper_postcleanup_before_return_and_real_owner_exit_failures(self):
        for boundary in ('helper-postproof', 'owner-exit', 'owner-runtime-error'):
            with self.subTest(boundary=boundary):
                f = self.fresh()
                proof, checked = b._validate_clean_user_poststate, e._checked_writer_lock
                @contextmanager
                def exit_fault(*args, **kwargs):
                    with checked(*args, **kwargs) as binding:
                        yield binding
                        f.assert_live()
                        if boundary == 'owner-runtime-error':
                            raise RuntimeError('normal owner exit failure, not an IO subtype')
                        raise OSError('normal actual checked-context exit fault')
                def proof_fault(**request):
                    proof(**request)
                    raise OSError('helper failed after actual cleanup before return')
                with self.observed(), ExitStack() as stack:
                    if boundary == 'helper-postproof':
                        stack.enter_context(mock.patch.object(b, '_validate_clean_user_poststate', side_effect=proof_fault))
                    else:
                        stack.enter_context(mock.patch.object(e, '_checked_writer_lock', side_effect=exit_fault))
                    with self.assertRaisesRegex(ValueError, 'private completion not confirmed'):
                        self.publish()
                self.assert_post()
                self.assertEqual(1 if boundary == 'helper-postproof' else 2,
                                 json.loads((f.jobpath / 'job.json').read_bytes())['sequence'])
                self.assert_no_retry()

    def test_u2_reader_strict_typed_summary_maps_and_closed_layout(self):
        f = self.fresh()
        self.publish()
        summary_raw, _, _, prepared_raw, committed_raw = self.read()
        summary = json.loads(summary_raw)
        mutations = [lambda v: v.update(sequence=True), lambda v: v.update(sequence=3),
            lambda v: v.update(schema_version=True), lambda v: v.update(phase='finished'),
            lambda v: v['domain_order'].reverse(), lambda v: v['domains'].pop('user'),
            lambda v: v['domains']['user'].update(prepared_sha256=None),
            lambda v: v['domains']['user'].update(committed_sha256='0' * 64),
            lambda v: v['domains']['user'].update(inverse_prepared_sha256='0' * 64),
            lambda v: v['history'].update(state='committed'),
            lambda v: v['readiness'].update(created_by_job=True),
            lambda v: v['rollback'].update(requested=True),
            lambda v: v.update(extra=1)]
        other = next(name for name in summary['domains'] if name != 'user')
        mutations += [lambda v: v['domains'][other].update(state='committed'),
                      lambda v: v['domains'][other].update(prepared_sha256='0' * 64)]
        for index, mutate in enumerate(mutations):
            candidate = copy.deepcopy(summary)
            mutate(candidate)
            (f.jobpath / 'job.json').write_bytes(e._json_bytes(candidate))
            try:
                with self.subTest(summary=index), self.assertRaises(ValueError):
                    self.read()
            finally:
                (f.jobpath / 'job.json').write_bytes(summary_raw)
        for relative in ('domains/user/prepared.json', 'domains/user/committed.json',
                         'blobs/' + next((f.jobpath / 'blobs').iterdir()).name):
            path = f.jobpath / relative
            raw = path.read_bytes()
            for kind in ('missing', 'symlink', 'hardlink', 'permissions'):
                with self.subTest(file=relative, kind=kind):
                    donor = f.base / 'private-donor'
                    donor.write_bytes(raw)
                    donor.chmod(0o600)
                    if kind == 'permissions':
                        path.chmod(0o644)
                    else:
                        path.unlink()
                        if kind == 'symlink':
                            path.symlink_to(donor)
                        elif kind == 'hardlink':
                            os.link(donor, path)
                    with self.assertRaises((ValueError, OSError)):
                        self.read()
                    if path.exists() or path.is_symlink():
                        path.unlink()
                    path.write_bytes(raw)
                    path.chmod(0o600)
                    donor.unlink()
        for relative in ('.job.json.completing', 'domains/user/extra.json',
                         'blobs/' + '0' * 64):
            path = f.jobpath / relative
            path.write_bytes(b'{}')
            path.chmod(0o600)
            try:
                with self.subTest(extra=relative), self.assertRaises(ValueError):
                    self.read()
            finally:
                path.unlink()
        self.assertEqual((prepared_raw, committed_raw), self.read()[3:])

    def test_exact_invocation_substituted_u2_not_merely_selfconsistent_readback(self):
        for target in ('committed-raw', 'summary-raw', 'alternate-transaction'):
            with self.subTest(target=target):
                f = self.fresh()
                replace = c.os.replace
                def substitute(src, dst):
                    result = replace(src, dst)
                    if Path(src).name != '.job.json.completing':
                        return result
                    prepared = f.jobpath / 'domains/user/prepared.json'
                    committed = f.jobpath / 'domains/user/committed.json'
                    summary = json.loads(Path(dst).read_bytes())
                    if target == 'committed-raw':
                        committed.write_bytes(committed.read_bytes() + b' ')
                        summary['domains']['user']['committed_sha256'] = c._sha(committed.read_bytes())
                    elif target == 'alternate-transaction':
                        claim = json.loads(prepared.read_bytes())
                        alternate, blobs = c._evidence(f.original, self.initial, f.transition['baselines'],
                            'user', 'd' * 32, claim['expected_before']['journal']['target_identities'],
                            owned_directories=claim['owned_directories'])
                        for path in (f.jobpath / 'blobs').iterdir():
                            path.unlink()
                        for digest, content in blobs.items():
                            path = f.jobpath / 'blobs' / digest
                            path.write_bytes(content)
                            path.chmod(0o600)
                        prepared.write_bytes(e._json_bytes(alternate))
                        committed.write_bytes(e._json_bytes(self.expected(prepared.read_bytes())))
                        summary['domains']['user'].update(prepared_sha256=c._sha(prepared.read_bytes()),
                            committed_sha256=c._sha(committed.read_bytes()))
                    Path(dst).write_bytes(e._json_bytes(summary) + b' ')
                    # All substituted references are valid U2; exact invocation
                    # comparison must fail, not an incidental stale digest.
                    self.assertIsInstance(self.read()[4], bytes)
                    return result
                with self.observed(), mock.patch.object(c.os, 'replace', side_effect=substitute):
                    with self.assertRaisesRegex(ValueError, 'private completion not confirmed') as caught:
                        self.publish()
                self.assertIn('exact invocation', str(caught.exception.__cause__))
                self.assertEqual(f.evidence['expected_after']['inventory'], m._tree(f.store)[0])
                self.assert_no_retry()

    def test_memory_original_authority_and_initial_ready_cannot_be_resampled(self):
        for mutation in ('auth', 'ready', 'original-bindings'):
            with self.subTest(mutation=mutation):
                f = self.fresh()
                proof = b._validate_clean_user_poststate
                changed = []
                def substitute(**request):
                    result = proof(**request)
                    if changed:
                        return result
                    changed.append(True)
                    summary = json.loads((f.jobpath / 'job.json').read_bytes())
                    if mutation == 'auth':
                        auth = json.loads(f.authfile.read_bytes())
                        auth['review_reference'] += ' changed'
                        raw = e._json_bytes(auth)
                        f.authfile.write_bytes(raw)
                        (f.jobpath / 'authorization.json').write_bytes(raw)
                        summary['authorization_sha256'] = c._sha(raw)
                    elif mutation == 'ready':
                        raw = e._json_bytes(e.USER_STORE_READY)
                        ready = f.store / 'ready.json'
                        ready.write_bytes(raw)
                        blob = f.jobpath / 'blobs' / c._sha(raw)
                        blob.write_bytes(raw)
                        blob.chmod(0o600)
                        summary['initial_ready'] = dict(existed=True, raw_sha256=c._sha(raw), raw_blob='blobs/' + c._sha(raw))
                        summary['readiness']['expected_before_sha256'] = c._sha(raw)
                    else:
                        summary['initial_directory_bindings']['canonical:user'].update(
                            existed=True, device=c._identity(f.store)[0], inode=c._identity(f.store)[1],
                            parent_path=None, parent_device=None, parent_inode=None, scaffolding=[])
                    (f.jobpath / 'job.json').write_bytes(e._json_bytes(summary))
                    return result
                with self.observed(), mock.patch.object(b, '_validate_clean_user_poststate', side_effect=substitute):
                    with self.assertRaisesRegex(ValueError, 'private completion not confirmed'):
                        self.publish()
                self.assertFalse((f.jobpath / 'domains/user/committed.json').exists())

    def test_all_protected_raw_sources_at_actual_execution_boundaries(self):
        for stage in ('preentry', 'callback', 'postcleanup', 'private-write', 'readback'):
            for kind in ('raw-handoff', 'configuration-owner', 'reference-only', 'current-receipt'):
                with self.subTest(stage=stage, kind=kind):
                    fixture = self.fresh(source=False)
                    f = self.f
                    path = f.protected(fixture, kind)
                    raw = path.read_bytes()
                    def drift():
                        path.write_bytes(raw + b' ')
                        f.original_pins()
                    options = {'after_yield': drift} if stage == 'preentry' else \
                        {'at_callback': drift} if stage == 'callback' else \
                        {'after_cleanup': drift} if stage == 'postcleanup' else {}
                    exclusive, replace = c._exclusive, c.os.replace
                    def write(path, content):
                        result = exclusive(path, content)
                        if stage == 'private-write' and Path(path).name == 'committed.json':
                            drift()
                        return result
                    def renamed(src, dst):
                        result = replace(src, dst)
                        if stage == 'readback' and Path(src).name == '.job.json.completing':
                            drift()
                        return result
                    with self.observed(**options), mock.patch.object(c, '_exclusive', side_effect=write), \
                            mock.patch.object(c.os, 'replace', side_effect=renamed):
                        with self.assertRaises(ValueError):
                            self.publish()
                    self.assertEqual(raw + b' ', path.read_bytes())
                    if stage in ('preentry', 'callback'):
                        f.assert_failed_scaffold()
                    else:
                        self.assert_post()
                        self.assertEqual(1 if stage == 'postcleanup' else 2,
                                         json.loads((f.jobpath / 'job.json').read_bytes())['sequence'])
                    self.assert_no_retry()

    def test_real_foreign_journals_never_recovered_across_completion_boundaries(self):
        for declared in (False, True):
            for stage in ('preentry', 'callback', 'postcleanup', 'private-write', 'readback'):
                with self.subTest(declared=declared, stage=stage):
                    fixture = self.fresh(source=declared)
                    f = self.f
                    original_core, exclusive, replace = e._apply_guarded_file_transaction, c._exclusive, c.os.replace
                    foreign = {}
                    def drift():
                        with mock.patch.object(e, '_apply_guarded_file_transaction', original_core):
                            f.foreign_pending(fixture)
                        foreign.update(f.subtree(fixture.store))
                    options = {'after_yield': drift} if stage == 'preentry' else \
                        {'at_callback': drift} if stage == 'callback' else \
                        {'after_cleanup': drift} if stage == 'postcleanup' else {}
                    def write(path, raw):
                        result = exclusive(path, raw)
                        if stage == 'private-write' and Path(path).name == 'committed.json':
                            drift()
                        return result
                    def renamed(src, dst):
                        result = replace(src, dst)
                        if stage == 'readback' and Path(src).name == '.job.json.completing':
                            drift()
                        return result
                    with self.observed(**options), mock.patch.object(c, '_exclusive', side_effect=write), \
                            mock.patch.object(c.os, 'replace', side_effect=renamed):
                        with self.assertRaises(ValueError):
                            self.publish()
                    self.assertEqual(foreign, f.subtree(fixture.store))
                    if stage in ('preentry', 'callback'):
                        f.assert_failed_scaffold()
                    else:
                        self.assert_post()
                        if stage == 'postcleanup':
                            self.assertFalse((f.jobpath / 'domains/user/committed.json').exists())
                    self.assert_no_retry()

    def test_pristine_retained_copy_resume_and_early_refusals(self):
        for original_kind in ('missing', 'changed', 'symlink', 'fifo', 'hardlink'):
            for action in ('apply', 'resume'):
                with self.subTest(original=original_kind, action=action):
                    f = self.fresh()
                    if original_kind == 'changed':
                        f.planfile.write_bytes(f.raw + b' ')
                    else:
                        donor = f.base / 'original-donor'
                        donor.write_bytes(f.raw)
                        f.planfile.unlink()
                        if original_kind == 'symlink':
                            f.planfile.symlink_to(donor)
                        elif original_kind == 'fifo':
                            os.mkfifo(f.planfile)
                        elif original_kind == 'hardlink':
                            os.link(donor, f.planfile)
                    if action == 'resume' and original_kind in ('missing', 'changed'):
                        self.assertEqual('published-recorded', self.publish(action=action)['status'])
                        self.assertEqual(f.raw, self.read()[1])
                        self.assert_no_retry()
                    else:
                        # snapshot_nodes opens FIFO files; compare the safe
                        # private/canonical inventories instead for this case.
                        before = f.subtree(f.jobpath)
                        with mock.patch.object(c, '_ownership', side_effect=AssertionError('invalid ownership')):
                            with self.assertRaises((ValueError, OSError)):
                                self.publish(action=action)
                        self.assertEqual(before, f.subtree(f.jobpath))
                        self.assertFalse(f.store.exists())

    def test_untrusted_parameters_nonempty_prefix_and_zero_targets_no_effects(self):
        f = self.fresh()
        before = f.snapshot_nodes()
        for key in ('owner', 'view', 'result', 'prepared', 'proof', 'callback', 'skip', 'frame', 'reader'):
            with self.subTest(key=key), self.assertRaises(TypeError):
                self.publish(**{key: {}})
        prefix = copy.deepcopy(f.transition)
        prefix['completed'] = ['user']
        for changes in (dict(action='rollback'), dict(destination='project'),
                        dict(transition=prefix), dict(original_raw=f.raw + b' ')):
            with mock.patch.object(c, '_ownership', side_effect=AssertionError('invalid ownership')):
                with self.assertRaises(ValueError):
                    self.publish(**changes)
        self.assertEqual(before, f.snapshot_nodes())
        # Reuse the real zero-target producer/control without importing or
        # inheriting its TestCase methods into discovery.
        with mock.patch.object(b, '_publish_transition_domain', side_effect=b._publish_and_complete_first_user):
            f.test_zero_target_no_effect()

    def test_actual_nested_children_under_unchanged_existing_root_pinned_until_exit(self):
        for drift in (False, True):
            with self.subTest(drift=drift):
                f = publication.PublicationTests()
                f.setUp()
                self.addCleanup(f.doCleanups)
                self.f = f
                f.store.mkdir(parents=True)
                f.job(existing=False)
                root = c._identity(f.store)
                exclusive = c._exclusive
                owned = []
                def write(path, raw):
                    result = exclusive(path, raw)
                    if Path(path).name == 'committed.json':
                        claim = json.loads((f.jobpath / 'domains/user/prepared.json').read_bytes())
                        owned.extend(claim['owned_directories'])
                        self.assertTrue(owned)
                        self.assertTrue(all(Path(row['path']).parent == f.store for row in owned))
                        self.assertEqual(root, c._identity(f.store))
                        if drift:
                            # Preserve complete bytes yet replace an actual
                            # controller-created inner inode, root unchanged.
                            child = Path(owned[0]['path'])
                            saved = child.with_name(child.name + '.saved')
                            child.rename(saved)
                            child.mkdir(mode=0o700)
                            for item in saved.iterdir():
                                item.rename(child / item.name)
                            saved.rmdir()
                    return result
                with mock.patch.object(c, '_exclusive', side_effect=write):
                    if drift:
                        with self.assertRaisesRegex(ValueError, 'private completion not confirmed'):
                            self.publish()
                    else:
                        self.assertEqual('published-recorded', self.publish()['status'])
                self.assertTrue(owned)
                self.assertEqual(root, c._identity(f.store))
                self.assertEqual(2, json.loads(self.read()[0])['sequence'])
                self.assert_no_retry()

    def test_valid_repinned_a1_cannot_replace_invocation_original_facts(self):
        for mutation in ('armed-raw', 'original-pin', 'auth', 'ready-raw'):
            with self.subTest(mutation=mutation):
                f = publication.PublicationTests()
                f.setUp()
                self.addCleanup(f.doCleanups)
                self.f = f
                f.job(existing=mutation == 'ready-raw')
                self.initial = copy.deepcopy(f.prepared['job'])
                proof = b._validate_clean_user_poststate
                changed = []
                def substitute(**request):
                    result = proof(**request)
                    if changed:
                        return result
                    changed.append(True)
                    original = copy.deepcopy(self.initial)
                    if mutation == 'original-pin':
                        # _read_forward_inputs is a closed CLAIM reader, not
                        # live IO proof. Change a non-owned original pin and
                        # fully regenerate all thirteen-field evidence/blobs.
                        for row in original['initial_directory_bindings'].values():
                            if row['existed'] and row['path'] == str(f.project):
                                row['inode'] += 10000000
                            elif not row['existed'] and row['parent_path'] == str(f.project):
                                row['parent_inode'] += 10000000
                    elif mutation == 'auth':
                        auth = json.loads(f.authfile.read_bytes())
                        auth['review_reference'] += ' another valid assertion'
                        raw = e._json_bytes(auth)
                        f.authfile.write_bytes(raw)
                        (f.jobpath / 'authorization.json').write_bytes(raw)
                        original['authorization_sha256'] = c._sha(raw)
                    elif mutation == 'ready-raw':
                        raw = (f.store / 'ready.json').read_bytes() + b' '
                        (f.store / 'ready.json').write_bytes(raw)
                        original['initial_ready'] = dict(existed=True, raw_sha256=c._sha(raw), raw_blob='blobs/' + c._sha(raw))
                        original['readiness']['expected_before_sha256'] = c._sha(raw)
                    prepared_path = f.jobpath / 'domains/user/prepared.json'
                    claim = json.loads(prepared_path.read_bytes())
                    value, blobs = c._evidence(f.original, original, f.transition['baselines'], 'user',
                        claim['transaction_id'], claim['expected_before']['journal']['target_identities'],
                        owned_directories=claim['owned_directories'])
                    if original['initial_ready']['existed']:
                        raw = (f.store / 'ready.json').read_bytes()
                        blobs[c._sha(raw)] = raw
                    for path in (f.jobpath / 'blobs').iterdir():
                        path.unlink()
                    for digest, raw in blobs.items():
                        path = f.jobpath / 'blobs' / digest
                        path.write_bytes(raw)
                        path.chmod(0o600)
                    prepared_raw = e._json_bytes(value)
                    prepared_path.write_bytes(prepared_raw)
                    summary = copy.deepcopy(original)
                    summary['phase'], summary['sequence'] = 'applying', 1
                    summary['domains']['user'].update(state='prepared', prepared_sha256=c._sha(prepared_raw))
                    (f.jobpath / 'job.json').write_bytes(e._json_bytes(summary) + b' ')
                    observed = c._read_forward_inputs(home_dir=f.home, job_id=f.job_id)
                    self.assertEqual(prepared_raw, observed[3])
                    return result
                with mock.patch.object(b, '_validate_clean_user_poststate', side_effect=substitute):
                    with self.assertRaisesRegex(ValueError, 'private completion not confirmed') as caught:
                        self.publish()
                # Alternate AUTH fails exact captured assertion; all other
                # fully valid A1 substitutions fail exact captured A1 bytes.
                self.assertIn('invocation', str(caught.exception.__cause__))
                self.assertFalse((f.jobpath / 'domains/user/committed.json').exists())

    def test_u2_raw_preparation_whitespace_keyorder_and_strict_completion_authority(self):
        f = self.fresh()
        self.initial = copy.deepcopy(f.prepared['job'])
        self.publish()
        summary_raw, _, _, prepared_raw, _ = self.read()
        claim = json.loads(prepared_raw)
        claim['expected_after']['inventory'] = [dict(reversed(list(row.items())))
                                              for row in claim['expected_after']['inventory']]
        prepared_raw = b' \n' + json.dumps(dict(reversed(list(claim.items()))), indent=2).encode() + b'\t '
        (f.jobpath / 'domains/user/prepared.json').write_bytes(prepared_raw)
        committed = e._json_bytes(self.expected(prepared_raw))
        (f.jobpath / 'domains/user/committed.json').write_bytes(committed)
        summary = json.loads(summary_raw)
        summary['domains']['user'].update(prepared_sha256=c._sha(prepared_raw), committed_sha256=c._sha(committed))
        (f.jobpath / 'job.json').write_bytes(e._json_bytes(summary))
        self.assertEqual((prepared_raw, committed), self.read()[3:])
        authority = f.kwargs(action='apply')
        self.assertEqual(f.raw, c._revalidate_completion_authority(**authority).original_raw)
        before = f.snapshot_nodes()
        for changes in (dict(action='rollback'), dict(action=True), dict(job_id='0' * 64),
                        dict(approved_plan_file_sha256='0' * 64), dict(home_dir=f.base)):
            with self.subTest(changes=tuple(changes)), self.assertRaises((ValueError, OSError)):
                c._revalidate_completion_authority(**dict(authority, **changes))
        self.assertEqual(before, f.snapshot_nodes())

    def test_retain_false_refuses_original_drift_before_private_effects(self):
        for missing in (False, True):
            with self.subTest(missing=missing):
                f = publication.PublicationTests()
                f.setUp()
                self.addCleanup(f.doCleanups)
                self.f = f
                f.job(existing=False, retain=False)
                f.planfile.unlink() if missing else f.planfile.write_bytes(f.raw + b' ')
                before = f.snapshot_nodes()
                with mock.patch.object(c, '_ownership', side_effect=AssertionError('retain-false owner')):
                    with self.assertRaisesRegex(ValueError, 'exact original'):
                        self.publish(action='resume')
                self.assertEqual(before, f.snapshot_nodes())

    def test_source_origin_checkout_root_replacement_keeps_bytes_but_refuses(self):
        for stage in ('preentry', 'callback', 'postcleanup', 'private-write', 'readback'):
            with self.subTest(stage=stage):
                fixture = self.fresh(source=False)
                f = self.f
                root = fixture.root
                old_identity = c._identity(root)
                before_bytes = {k: v[-1] for k, v in f.subtree(fixture.store).items()}
                exclusive, replace = c._exclusive, c.os.replace
                def drift():
                    saved = root.with_name(root.name + '.replaced')
                    root.rename(saved)
                    root.mkdir(mode=0o700)
                    for child in saved.iterdir():
                        child.rename(root / child.name)
                    saved.rmdir()
                    self.assertNotEqual(old_identity, c._identity(root))
                    self.assertEqual(before_bytes, {k: v[-1] for k, v in f.subtree(fixture.store).items()})
                options = {'after_yield': drift} if stage == 'preentry' else \
                    {'at_callback': drift} if stage == 'callback' else \
                    {'after_cleanup': drift} if stage == 'postcleanup' else {}
                def write(path, raw):
                    result = exclusive(path, raw)
                    if stage == 'private-write' and Path(path).name == 'committed.json':
                        drift()
                    return result
                def renamed(src, dst):
                    result = replace(src, dst)
                    if stage == 'readback' and Path(src).name == '.job.json.completing':
                        drift()
                    return result
                with self.observed(**options), mock.patch.object(c, '_exclusive', side_effect=write), \
                        mock.patch.object(c.os, 'replace', side_effect=renamed):
                    with self.assertRaises(ValueError):
                        self.publish()
                self.assertFalse((f.store / '.transactions').exists())
                if stage in ('preentry', 'callback'):
                    for path, raw in f.preimages.items():
                        self.assertEqual(raw, path.read_bytes() if path.exists() else None)
                else:
                    self.assert_post()
                self.assertEqual(before_bytes, {k: v[-1] for k, v in f.subtree(fixture.store).items()})
                self.assert_no_retry()


if __name__ == '__main__':
    unittest.main()
