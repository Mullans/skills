"""Additional finalization characterization: real IO and owned interruption.

Compose existing fixtures, never inherit their expensive discovered tests.
All data and children belong to disposable synthetic fixtures.
"""
from contextlib import ExitStack
import json
import os
from pathlib import Path
import select
import stat
from contextlib import contextmanager
import signal
import time
import unittest
from unittest import mock

import test_user_store_migration_coordination as stores
import test_user_store_transition_publication as publication

c, b, e = stores.c, stores.b, stores.e


class FinalizationVerificationTests(unittest.TestCase):
    def fixture(self, *, ready=True):
        return stores.StoreFixture(self, writing=(), projects=(), ready=ready)

    def resume(self, fixture):
        with mock.patch.object(e, '_apply_guarded_file_transaction',
                               side_effect=AssertionError('canonical payload replay')):
            return b._coordinate_migration(**dict(fixture.request(), action='resume'))

    def test_approved_17mib_original_survives_controller_readback_and_fresh_resume(self):
        # SAME accepted strongest raw witness recipe, including real graph,
        # original plan trailing bytes and producer's authorization algorithm.
        f = publication.PublicationTests()
        f.setUp()
        self.addCleanup(f.doCleanups)
        f.job(large=True, existing=False)
        self.assertEqual(17 * 1024 * 1024, len(f.raw))
        approved = c._sha(f.raw)
        self.assertEqual(f.sha, approved)
        original = f.planfile.read_bytes()
        self.assertEqual(f.raw, original)
        retained = Path(os.environ['HOME']) / '17mib-finalization-evidence'
        retained.mkdir(mode=0o700)
        (retained / 'approved-plan.raw').write_bytes(original)
        (retained / 'approved-plan.raw').chmod(0o600)
        sources = f.subtree(f.sources)
        request = {k: v for k, v in f.request().items()
                   if k not in ('transition', 'destination')}
        result = b._coordinate_migration(**request)
        self.assertEqual('finalized', result['status'])
        state = c._acquire_unready_finalization(home_dir=f.home, job_id=f.job_id)
        self.assertEqual(original, state.store.closure[1])
        self.assertEqual(original, (f.jobpath / 'approved-plan.json').read_bytes())
        self.assertEqual(approved, c._sha((f.jobpath / 'approved-plan.json').read_bytes()))
        self.assertEqual(original, f.planfile.read_bytes())
        before = f.snapshot_nodes()
        with mock.patch.object(e, '_apply_guarded_file_transaction', side_effect=AssertionError('replay')), \
             mock.patch.object(c, '_exclusive', side_effect=AssertionError('rewrite')):
            self.assertEqual('finalized', b._coordinate_migration(**dict(request, action='resume'))['status'])
        self.assertEqual(before, f.snapshot_nodes())
        self.assertEqual(sources, f.subtree(f.sources))
        self.assertEqual(approved, json.loads((f.jobpath / 'job.json').read_bytes())['approved_plan_file_sha256'])
        base = c._base(f.home)
        references = {}
        for path in base.rglob('*'):
            if not path.is_file(): continue
            relative = path.relative_to(base)
            raw = path.read_bytes()
            references[relative.as_posix()] = dict(sha256=c._sha(raw), bytes=len(raw))
            if relative.name != 'approved-plan.json':
                copy = retained / 'private' / relative
                copy.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
                copy.write_bytes(raw); copy.chmod(0o600)
        record = dict(approved_plan_file_sha256=approved, original_bytes=len(original),
                      retained_original='approved-plan.raw', job_id=f.job_id, references=references)
        (retained / 'references.json').write_bytes(e._json_bytes(record))
        self.assertEqual(original, (retained / 'approved-plan.raw').read_bytes())

    def test_owned_child_error_and_timeout_paths_are_nonblocking_reaped(self):
        # Real fork/child cleanup; only observation is forced, never invented PID.
        for failure in ('child-error', 'handshake-timeout'):
            with self.subTest(failure=failure):
                fixture = self.fixture()
                fork, waited = os.fork, os.waitpid
                pids = []
                def owned_fork():
                    pid = fork()
                    if pid: pids.append(pid)
                    return pid
                def nonblocking(pid, flags):
                    self.assertEqual(os.WNOHANG, flags)
                    self.assertIn(pid, pids)
                    return waited(pid, flags)
                with ExitStack() as stack:
                    stack.enter_context(mock.patch.object(os, 'fork', side_effect=owned_fork))
                    stack.enter_context(mock.patch.object(os, 'waitpid', side_effect=nonblocking))
                    if failure == 'child-error':
                        stack.enter_context(mock.patch.object(b, '_coordinate_migration', side_effect=RuntimeError('owned child fault')))
                    else:
                        stack.enter_context(mock.patch.object(select, 'select', return_value=([], [], [])))
                    with self.assertRaises(AssertionError): self.killed_boundary(fixture, 'history')
                self.assertEqual(1, len(pids))
                with self.assertRaises(ChildProcessError): waited(pids[0], os.WNOHANG)
                with self.assertRaises(ProcessLookupError): os.killpg(pids[0], 0)

    def cleanup_child(self, pid):
        """Only an unreaped direct child may be signalled; bounded all paths."""
        try:
            waited, status = os.waitpid(pid, os.WNOHANG)
        except ChildProcessError:
            return None  # Already reaped; never signal a no-longer-owned PID.
        if not waited:
            if os.getpgid(pid) == pid:
                os.killpg(pid, signal.SIGKILL)
            else:
                os.kill(pid, signal.SIGKILL)  # Error before child's setsid.
            deadline = time.monotonic() + 5
            while time.monotonic() < deadline:
                waited, status = os.waitpid(pid, os.WNOHANG)
                if waited:
                    break
                time.sleep(.01)
            else:
                self.fail('owned child reap deadline exhausted')
        self.assertEqual(pid, waited)
        self.assertTrue(os.WIFEXITED(status) or os.WIFSIGNALED(status))
        with self.assertRaises(ChildProcessError):
            os.waitpid(pid, os.WNOHANG)
        with self.assertRaises(ProcessLookupError):
            os.killpg(pid, 0)
        return os.waitstatus_to_exitcode(status)

    def killed_boundary(self, fixture, boundary):
        read_fd, write_fd = os.pipe()
        pid = os.fork()
        if pid == 0:
            os.close(read_fd)
            try:
                os.setsid()
                replace, exclusive = b.os.replace, c._exclusive
                def handshake():
                    os.write(write_fd, b'owned-boundary')
                    while True:
                        signal.pause()
                def moved(source, target):
                    replace(source, target)
                    if boundary == 'history' and str(target).endswith('/history/active.json'):
                        handshake()
                def written(path, raw):
                    info = exclusive(path, raw)
                    if boundary == 'ready' and path == fixture.f.store / 'ready.json':
                        handshake()
                    return info
                with mock.patch.object(b.os, 'replace', side_effect=moved), \
                     mock.patch.object(c, '_exclusive', side_effect=written):
                    b._coordinate_migration(**fixture.request())
            except BaseException:
                os._exit(74)
            os._exit(75)
        os.close(write_fd)
        reaped = False
        try:
            ready, _, _ = select.select([read_fd], [], [], 120)
            self.assertTrue(ready, 'owned boundary handshake deadline')
            self.assertEqual(b'owned-boundary', os.read(read_fd, 64))
            # Actual waitpid establishes direct-child ownership before killpg.
            self.assertEqual((0, 0), os.waitpid(pid, os.WNOHANG))
            self.assertEqual(pid, os.getpgid(pid))
            status = self.cleanup_child(pid)
            reaped = True
            self.assertEqual(-signal.SIGKILL, status)
        finally:
            os.close(read_fd)
            if not reaped:
                self.cleanup_child(pid)

    def test_owned_sigkill_after_history_effect_before_result(self):
        fixture = self.fixture()
        self.killed_boundary(fixture, 'history')
        base = c._base(fixture.f.home)
        pointer = base / 'history/active.json'
        self.assertTrue(pointer.exists())
        self.assertTrue((fixture.f.jobpath / 'controls/history/activate.intent.json').exists())
        self.assertFalse((fixture.f.jobpath / 'controls/history/activate.result.json').exists())
        before = pointer.read_bytes(), pointer.stat().st_ino
        self.assertEqual('finalized', self.resume(fixture)['status'])
        self.assertEqual(before, (pointer.read_bytes(), pointer.stat().st_ino))

    def test_owned_sigkill_after_ready_effect_before_result(self):
        fixture = self.fixture(ready=False)
        self.killed_boundary(fixture, 'ready')
        ready = fixture.f.store / 'ready.json'
        self.assertTrue(ready.exists())
        self.assertTrue((fixture.f.jobpath / 'controls/readiness/publish.intent.json').exists())
        self.assertFalse((fixture.f.jobpath / 'controls/readiness/publish.result.json').exists())
        before = fixture.f.subtree(fixture.f.store)
        self.assertEqual('finalized', self.resume(fixture)['status'])
        self.assertEqual(before, fixture.f.subtree(fixture.f.store))

    def io_case(self, control, operation):
        fixture = self.fixture(ready=control == 'history')
        root, job = fixture.f.store, fixture.f.jobpath
        base = c._base(fixture.f.home)
        result_path = job / ('controls/history/activate.result.json' if control == 'history'
                             else 'controls/readiness/publish.result.json')
        intent_path = result_path.with_name(result_path.name.replace('result', 'intent'))
        target = base / 'history/active.json' if control == 'history' else root / 'ready.json'
        exclusive, opened, fdopen = c._exclusive, os.open, os.fdopen
        fsync, dirsync, read, replace = os.fsync, c._fsync_directory, c._read_checked, os.replace
        owner, canonical = c._ownership, b._owned_unready_ready
        active, fired, saved = [], [], {}
        def hit():
            self.assertFalse(fired, 'injection fired twice')
            fired.append(operation)
            raise OSError('injected ' + control + '/' + operation)
        def selected(path, raw):
            if operation == 'intent':
                return path == intent_path
            if operation == 'temp':
                return path == (base / 'history/.active.json.activating' if control == 'history' else target)
            if operation == 'summary-temp':
                return path.name == '.job.json.finalizing' and json.loads(raw)['sequence'] == (3 if control == 'history' else 5)
            return path == result_path
        def write(path, raw):
            choose = not fired and selected(path, raw)
            if choose:
                saved.update(path=path, expected=raw)
                active.append(path)
            try:
                info = exclusive(path, raw)
                if choose and operation in ('intent', 'temp', 'summary-temp'):
                    hit()
                return info
            finally:
                if choose:
                    active.pop()
        def create(path, flags, *args, **kwargs):
            if active and flags & os.O_EXCL and operation == 'create':
                hit()
            return opened(path, flags, *args, **kwargs)
        class Stream:
            def __init__(self, stream): self.stream = stream
            def __enter__(self): self.stream.__enter__(); return self
            def __exit__(self, *args): return self.stream.__exit__(*args)
            def fileno(self): return self.stream.fileno()
            def write(self, raw):
                if operation == 'write': hit()
                if operation == 'partial':
                    self.stream.write(raw[:7]); self.stream.flush(); hit()
                return self.stream.write(raw)
            def flush(self):
                if operation == 'flush': hit()
                return self.stream.flush()
        def stream(fd, mode, *args, **kwargs):
            value = fdopen(fd, mode, *args, **kwargs)
            return Stream(value) if active and mode == 'wb' else value
        def sync(fd):
            if active and operation == 'file-fsync' and stat.S_ISREG(os.fstat(fd).st_mode): hit()
            return fsync(fd)
        def directory(path):
            if active and operation == 'dir-fsync': hit()
            return dirsync(path)
        def reading(path, *args, **kwargs):
            if not fired and operation == 'readback' and path == result_path and path.exists(): hit()
            return read(path, *args, **kwargs)
        def moving(source, destination):
            if not fired and destination == target and operation == 'replace-before': hit()
            value = replace(source, destination)
            if not fired and destination == target and operation == 'replace-after': hit()
            if (not fired and operation == 'summary-replace' and destination == job / 'job.json'
                    and json.loads(destination.read_bytes())['sequence'] == (3 if control == 'history' else 5)):
                hit()
            return value
        @contextmanager
        def owning(path):
            with owner(path) as held:
                yield held
                if operation == 'owner-exit' and not fired: hit()
        @contextmanager
        def canonical_owning(**kwargs):
            with canonical(**kwargs) as held:
                yield held
                if operation == 'canonical-exit' and not fired: hit()
        with ExitStack() as stack:
            for obj, name, fn in ((c, '_exclusive', write), (os, 'open', create),
                    (os, 'fdopen', stream), (os, 'fsync', sync), (c, '_fsync_directory', directory),
                    (c, '_read_checked', reading), (os, 'replace', moving), (c, '_ownership', owning),
                    (b, '_owned_unready_ready', canonical_owning)):
                stack.enter_context(mock.patch.object(obj, name, new=fn))
            with self.assertRaises(b._FinalizationUnconfirmed) as caught:
                b._coordinate_migration(**fixture.request())
        self.assertEqual([operation], fired, 'actual late operation not reached')
        self.assertRegex(str(caught.exception.__cause__), 'injected ' + control + '/' + operation)
        effects = caught.exception.effects
        self.assertTrue(effects['private_attempted'])
        # Actual effects, not helper-return assumptions: replace-after raises
        # before history_activated assignment, but pointer already exists.
        expected_effect = operation not in ('intent', 'temp', 'replace-before')
        if control == 'ready' and operation == 'temp': expected_effect = True
        self.assertEqual(expected_effect, target.exists())
        if operation == 'replace-after':
            self.assertTrue(effects['history_attempted'])
            self.assertFalse(effects['history_activated'])
        if control == 'ready':
            self.assertTrue(effects['history_activated'])
        complete = operation not in ('write', 'partial', 'summary-temp', 'replace-before')
        if operation == 'temp' and control == 'history': complete = False
        before = fixture.f.snapshot_nodes()
        if complete:
            if saved and operation != 'create':
                self.assertEqual(saved['expected'], saved['path'].read_bytes())
            self.assertEqual('finalized', self.resume(fixture)['status'])
        else:
            with self.assertRaises((ValueError, OSError)):
                self.resume(fixture)
            self.assertEqual(before, fixture.f.snapshot_nodes())
        if operation in ('write', 'partial'):
            self.assertEqual(b'' if operation == 'write' else saved['expected'][:7], result_path.read_bytes())

    def test_history_real_private_io_faults_and_saved_states(self):
        for operation in ('create', 'write', 'partial', 'flush', 'file-fsync', 'dir-fsync',
                          'readback', 'intent', 'temp', 'replace-before', 'replace-after',
                          'summary-temp', 'summary-replace', 'owner-exit'):
            with self.subTest(control='history', operation=operation):
                self.io_case('history', operation)

    def test_readiness_real_private_io_faults_and_saved_states(self):
        for operation in ('create', 'write', 'partial', 'flush', 'file-fsync', 'dir-fsync',
                          'readback', 'intent', 'temp', 'summary-temp', 'summary-replace',
                          'canonical-exit', 'owner-exit'):
            with self.subTest(control='ready', operation=operation):
                self.io_case('ready', operation)

    def test_referenced_controls_snapshots_generation_and_topology_refuse_preserved(self):
        fixture = self.fixture(ready=False)
        self.assertEqual('finalized', b._coordinate_migration(**fixture.request())['status'])
        base, job = c._base(fixture.f.home), fixture.f.jobpath
        request = dict(fixture.request(), action='resume')
        intent = job / 'controls/history/activate.intent.json'
        ready_intent = job / 'controls/readiness/publish.intent.json'
        controls = [intent, intent.with_name('activate.result.json'), ready_intent,
                    ready_intent.with_name('publish.result.json')]
        snapshots = [job / 'blobs' / json.loads(p.read_bytes())['expected_transition_sha256']
                     for p in (intent, ready_intent)]
        generation = base / 'history/generations' / fixture.summary()['history']['generation'] / 'contexts.json'
        pointer = base / 'history/active.json'
        for path in [pointer, generation, *controls, *snapshots]:
            for mutation in ('missing', 'corrupt'):
                with self.subTest(path=path.relative_to(base), mutation=mutation):
                    raw = path.read_bytes()
                    if mutation == 'missing': path.unlink()
                    else: path.write_bytes(raw + b'corrupt')
                    before = fixture.f.snapshot_nodes()
                    with self.assertRaises((ValueError, OSError)):
                        self.resume(fixture)
                    self.assertEqual(before, fixture.f.snapshot_nodes())
                    path.write_bytes(raw); path.chmod(0o600)
        for mutation in ('file-mode', 'directory-mode', 'symlink', 'hardlink', 'extra-file', 'extra-directory'):
            with self.subTest(mutation=mutation):
                raw = intent.read_bytes()
                extra = job / 'unknown'
                outside = fixture.f.base / 'link-target'
                if mutation == 'file-mode': intent.chmod(0o644)
                elif mutation == 'directory-mode': intent.parent.chmod(0o755)
                elif mutation == 'symlink':
                    outside.write_bytes(raw); intent.unlink(); intent.symlink_to(outside)
                elif mutation == 'hardlink': os.link(intent, outside)
                elif mutation == 'extra-file': extra.write_bytes(b'unknown'); extra.chmod(0o600)
                else: extra.mkdir(mode=0o700)
                before = fixture.f.snapshot_nodes()
                with self.assertRaises((ValueError, OSError)):
                    self.resume(fixture)
                self.assertEqual(before, fixture.f.snapshot_nodes())
                if mutation == 'file-mode': intent.chmod(0o600)
                elif mutation == 'directory-mode': intent.parent.chmod(0o700)
                elif mutation == 'symlink': intent.unlink(); intent.write_bytes(raw); intent.chmod(0o600); outside.unlink()
                elif mutation == 'hardlink': outside.unlink()
                elif mutation == 'extra-file': extra.unlink()
                else: extra.rmdir()
        # Old finite readers remain strict, without repairing or deleting.
        before = fixture.f.snapshot_nodes()
        for reader in (c.inspect_job, c._acquire_store_progress):
            with self.assertRaises(ValueError): reader(home_dir=fixture.f.home, job_id=fixture.f.job_id)
        self.assertEqual(before, fixture.f.snapshot_nodes())
        self.assertEqual('finalized', b._inspect_unready_migration(**request)['status'])
        # A distinct genuinely new C1 job under the same approved history sibling
        # is legal; do not confuse its preparation with successor activation.
        plan = stores.m.build_plan(home_dir=fixture.f.home, project_roots={})
        fixture.h.save_job(plan)
        self.assertEqual('prepared', c.inspect_job(home_dir=fixture.f.home, job_id=fixture.f.job_id)['job']['phase'])
        self.assertTrue(pointer.exists())

    def test_consistently_rehashed_authority_substitution_between_acquisitions(self):
        fixture = self.fixture()
        fixture.run()
        path = fixture.f.jobpath / 'job.json'
        retained = fixture.f.jobpath / 'authorization.json'
        external = fixture.request()['authorization_file']
        originals = {p: p.read_bytes() for p in (path, retained, external)}
        alternative = json.loads(originals[external])
        alternative['review_reference'] = 'Different legitimate reviewed authority'
        authraw = e._json_bytes(alternative)
        summary = json.loads(originals[path]); summary['authorization_sha256'] = c._sha(authraw)
        changed = {path: e._json_bytes(summary), retained: authraw, external: authraw}
        def put(values):
            for p, raw in values.items(): p.write_bytes(raw)
        put(changed)
        # Option A admits the self-consistent alternate on a fresh observation.
        b._observe_ready_finalization(**dict(fixture.request(), action='resume'))
        put(originals)
        acquire = c._acquire_store_progress
        fired = []
        def substitute(**kwargs):
            value = acquire(**kwargs)
            if not fired:
                put(changed); fired.append(True)
            return value
        with mock.patch.object(c, '_acquire_store_progress', side_effect=substitute), \
             mock.patch.object(e, '_posix_writer_lock', side_effect=AssertionError('selected owner')):
            with self.assertRaises((ValueError, b._FinalizationUnconfirmed)):
                self.resume(fixture)
        self.assertEqual([True], fired)
        for p, raw in changed.items(): self.assertEqual(raw, p.read_bytes())
        self.assertFalse((c._base(fixture.f.home) / 'history/active.json').exists())
        # Fresh invocation may accept it; prior invocation must not mix worlds.
        self.assertEqual('finalized', self.resume(fixture)['status'])

    def test_real_later_bookkeeping_keeps_history_immutable_but_stales_exact_retry(self):
        import test_user_store_effective_history as history
        import test_user_store_migration_finalization as finalization
        fixture = history.interrupted_current(self)
        plan = fixture.approve(fixture.build())
        helper = finalization.InitiallyReadyFinalizationTests()
        request = helper.save_producer_job(fixture, plan)
        self.assertEqual('finalized', b._coordinate_migration(**request)['status'])
        base = c._base(fixture.home)
        immutable = history.subtree(base)
        draft = fixture.pending.read_bytes()
        prepared = json.loads(fixture.handoff.read_bytes())
        x = history.producers.e._extensions()
        canonical_before = history.subtree(fixture.store)
        result = x.complete_acceptance(history.producers.e, fixture.root, prepared,
            home=fixture.home, data_dir=fixture.base / 'data')
        self.assertTrue(result['canonical']['replayed'])
        self.assertFalse(result['canonical']['changed'])
        self.assertEqual(canonical_before, history.subtree(fixture.store))
        self.assertNotEqual(draft, fixture.pending.read_bytes())
        found = history.history_module().lookup_effective_history(fixture.home,
            history.context(fixture), draft_id=fixture.pending.stem)
        self.assertEqual('bookkept-current-receipt-v1', found['bookkeeping'])
        self.assertEqual(immutable, history.subtree(base))
        before = fixture.snapshot()
        with mock.patch.object(e, '_apply_guarded_file_transaction', side_effect=AssertionError('replay')):
            with self.assertRaises((ValueError, b._FinalizationUnconfirmed)):
                b._coordinate_migration(**dict(request, action='resume'))
        self.assertEqual(before, fixture.snapshot())
        self.assertEqual(immutable, history.subtree(base))

    def producer_job(self, *, declared=True):
        import test_user_store_effective_history as history
        import test_user_store_migration_finalization as finalization
        fixture = history.interrupted_current(self, authority='project', confirmation=True)
        plan = fixture.approve(fixture.build(project_roots={'project': fixture.root} if declared else {}))
        helper = finalization.InitiallyReadyFinalizationTests()
        return fixture, plan, helper.save_producer_job(fixture, plan)

    def world_drift_case(self, boundary, kind):
        import shutil
        fixture, plan, request = self.producer_job(declared=kind != 'source-journal')
        user = fixture.home / '.agents/learning/user'
        job = c._base(fixture.home) / 'jobs' / request['job_id']
        owner, canonical, exclusive = c._ownership, b._owned_unready_ready, c._exclusive
        fired, observed = [], []
        def mutate(held=None):
            self.assertFalse(fired)
            if held is not None:
                held.require_alive()
                self.assertEqual(user.stat().st_ino, os.fstat(held.descriptor).st_ino)
            link = fixture.pending_link(plan)
            if kind == 'draft': path = fixture.pending
            elif kind == 'wrapper': path = fixture.handoff
            elif kind == 'receipt': path = fixture.store / 'receipts' / fixture.handoff.name
            elif kind == 'reference':
                reference = link['reference_sources'][0]
                self.assertNotIn(reference, link['result_sources'])
                path = fixture.store / reference['path']
            elif kind == 'config': path = fixture.store / 'config.local.json'
            elif kind == 'config-owner':
                path = fixture.home / '.agents/learning/projects' / fixture.partition / 'staging/configuration-owner.json'
            elif kind == 'context': path = fixture.root / 'AGENTS.md'
            elif kind == 'graph': path = next((fixture.store / 'lessons').glob('*.json'))
            elif kind == 'source-journal':
                path = fixture.store / '.transactions/foreign/journal.json'
                path.parent.mkdir(parents=True, exist_ok=True)
            elif kind == 'declared-journal':
                path = user / '.transactions/foreign/journal.json'
                path.parent.mkdir(parents=True, exist_ok=True)
            elif kind == 'summary': path = job / 'job.json'
            elif kind == 'control': path = job / 'controls/history/activate.intent.json'
            elif kind == 'root':
                moved = fixture.base / 'original-project-root'
                fixture.root.rename(moved); shutil.copytree(moved, fixture.root)
                fired.append(kind); observed.append(fixture.snapshot()); return
            elif kind == 'fd':
                assert held is not None
                other = fixture.base / 'different-directory'; other.mkdir()
                fd = os.open(other, os.O_RDONLY | os.O_DIRECTORY)
                try: os.dup2(fd, held.descriptor)
                finally: os.close(fd)
                self.assertNotEqual(user.stat().st_ino, os.fstat(held.descriptor).st_ino)
                fired.append(kind); observed.append(fixture.snapshot()); return
            else: self.fail('unknown drift')
            if kind in ('draft', 'wrapper', 'receipt', 'reference', 'config', 'config-owner', 'summary', 'control'):
                self.assertTrue(path.is_file(), 'not a real existing producer artifact')
            if kind == 'graph':
                record = json.loads(path.read_bytes()); record['provenance'] = []
                path.write_bytes(e._json_bytes(record))
            elif kind == 'summary':
                raw = path.read_bytes(); alternative = json.dumps(json.loads(raw), indent=4).encode() + b'\n'
                self.assertNotEqual(raw, alternative); path.write_bytes(alternative)
            else: path.write_bytes((path.read_bytes() if path.exists() else b'') + b' ')
            fired.append(kind); observed.append(fixture.snapshot())
        @contextmanager
        def owning(path):
            with owner(path) as held:
                yield held
                if boundary == 'private-exit': mutate()
        @contextmanager
        def canonical_owning(**kwargs):
            with canonical(**kwargs) as held:
                yield held
                if boundary == 'canonical-exit': mutate(held)
        def write(path, raw):
            info = exclusive(path, raw)
            suffix = '/activate.result.json' if boundary == 'history-readback' else '/publish.result.json'
            if boundary.endswith('readback') and str(path).endswith(suffix): mutate()
            return info
        with mock.patch.object(c, '_ownership', owning), \
             mock.patch.object(b, '_owned_unready_ready', canonical_owning), \
             mock.patch.object(c, '_exclusive', side_effect=write):
            with self.assertRaises(b._FinalizationUnconfirmed) as caught:
                b._coordinate_migration(**request)
        self.assertEqual([kind], fired)
        self.assertEqual(observed[0], fixture.snapshot(), 'refusal changed the saved world')
        effects = caught.exception.effects
        self.assertTrue(effects['history_activated'])
        self.assertEqual(boundary != 'history-readback', (user / 'ready.json').exists())
        if boundary.endswith('exit'):
            self.assertEqual('finalized', json.loads((job / 'job.json').read_bytes())['phase'])
            self.assertTrue(effects['ready_published'])
            self.assertTrue(effects['ready_result_confirmed'])
            self.assertEqual(5, effects['summary_confirmed'])

    def test_real_world_drift_at_repeated_history_readback(self):
        for kind in ('draft', 'wrapper', 'receipt', 'reference', 'config', 'config-owner',
                     'context', 'graph', 'root', 'source-journal', 'summary', 'control'):
            with self.subTest(boundary='history-readback', kind=kind):
                self.world_drift_case('history-readback', kind)

    def test_real_world_drift_at_ready_readback(self):
        for kind in ('draft', 'wrapper', 'receipt', 'reference', 'config', 'config-owner',
                     'context', 'graph', 'root', 'source-journal', 'declared-journal', 'summary', 'control'):
            with self.subTest(boundary='ready-readback', kind=kind):
                self.world_drift_case('ready-readback', kind)

    def test_real_world_drift_at_canonical_normal_exit(self):
        for kind in ('wrapper', 'receipt', 'reference', 'config', 'config-owner', 'context',
                     'graph', 'root', 'source-journal', 'declared-journal', 'summary', 'control', 'fd'):
            with self.subTest(boundary='canonical-exit', kind=kind):
                self.world_drift_case('canonical-exit', kind)

    def test_real_world_drift_at_private_normal_exit(self):
        for kind in ('wrapper', 'receipt', 'reference', 'config', 'config-owner', 'context',
                     'graph', 'root', 'source-journal', 'declared-journal', 'summary', 'control'):
            with self.subTest(boundary='private-exit', kind=kind):
                self.world_drift_case('private-exit', kind)

    def test_valid_rehashed_control_authority_swap_at_readback_and_private_exit(self):
        for boundary in ('readback', 'private-exit'):
            with self.subTest(boundary=boundary):
                fixture = self.fixture()
                job = fixture.f.jobpath
                owner, exclusive = c._ownership, c._exclusive
                fired = []
                def swap():
                    auth = fixture.request()['authorization_file']
                    value = json.loads(auth.read_bytes()); value['review_reference'] = 'Alternate valid authority'
                    raw = e._json_bytes(value); digest = c._sha(raw)
                    auth.write_bytes(raw); (job / 'authorization.json').write_bytes(raw)
                    summary = json.loads((job / 'job.json').read_bytes())
                    summary['authorization_sha256'] = digest
                    (job / 'job.json').write_bytes(e._json_bytes(summary))
                    intent = job / 'controls/history/activate.intent.json'
                    claim = json.loads(intent.read_bytes()); claim['authorization_sha256'] = digest
                    intent.write_bytes(e._json_bytes(claim))
                    result = job / 'controls/history/activate.result.json'
                    claim = json.loads(result.read_bytes()); claim['intent_sha256'] = c._sha(intent.read_bytes())
                    result.write_bytes(e._json_bytes(claim))
                    # This is not merely a digest mismatch negative. The actual
                    # ordinary full-world reader accepts the rehashed alternate.
                    b._observe_ready_finalization(**dict(fixture.request(), action='resume'))
                    fired.append(fixture.f.snapshot_nodes())
                def write(path, raw):
                    info = exclusive(path, raw)
                    if boundary == 'readback' and str(path).endswith('/activate.result.json'): swap()
                    return info
                @contextmanager
                def owning(base):
                    with owner(base) as held:
                        yield held
                        if boundary == 'private-exit': swap()
                with mock.patch.object(c, '_exclusive', side_effect=write), \
                     mock.patch.object(c, '_ownership', owning):
                    with self.assertRaises(b._FinalizationUnconfirmed) as caught:
                        b._coordinate_migration(**fixture.request())
                self.assertEqual(1, len(fired))
                self.assertEqual(fired[0], fixture.f.snapshot_nodes())
                self.assertTrue(caught.exception.effects['history_activated'])
                self.assertEqual('finalized', self.resume(fixture)['status'])

    def test_unready_fully_rehashed_control_chain_swap_at_readback_and_both_exits(self):
        import copy
        for boundary in ('readback', 'canonical-exit', 'private-exit'):
            with self.subTest(boundary=boundary):
                fixture = self.fixture(ready=False)
                home, job = fixture.f.home, fixture.f.jobpath
                base = c._base(home)
                owner, canonical, exclusive = c._ownership, b._owned_unready_ready, c._exclusive
                fired = []
                def swap():
                    state = c._acquire_unready_finalization(home_dir=home, job_id=fixture.f.job_id)
                    rows = c._unready_readiness_rows(state)
                    auth = fixture.request()['authorization_file']
                    claim = json.loads(auth.read_bytes()); claim['review_reference'] = 'Alternate consistent unready authority'
                    authraw = e._json_bytes(claim)
                    original_job = copy.deepcopy(state.store.original_job)
                    original_job['authorization_sha256'] = c._sha(authraw)
                    alternate = state.store._replace(original_job=original_job)
                    oldarm, _, _, _ = c._unready_publish_model(state.store, state.pointer_raw, readiness_rows=rows)
                    newarm, _, newresult, _ = c._unready_publish_model(alternate, state.pointer_raw, readiness_rows=rows)
                    historyarm, _, historyresult = c._ready_control_model(alternate, state.pointer_raw)
                    # Replace the entire consistently rehashed reference chain,
                    # not just an inner digest. Obsolete snapshot blobs are not
                    # silently allowed as extra topology by the real reader.
                    newfiles = dict(state.files)
                    prefix = 'jobs/' + fixture.f.job_id + '/'
                    for name in oldarm:
                        if name not in newarm and prefix + name in newfiles:
                            del newfiles[prefix + name]
                    newfiles.update({prefix + name: raw for name, raw in historyarm.items()})
                    newfiles.update({prefix + name: raw for name, raw in newarm.items()})
                    newfiles[prefix + 'controls/history/activate.result.json'] = historyresult
                    newfiles[prefix + 'controls/readiness/publish.result.json'] = newresult
                    summary = copy.deepcopy(state.summary); summary['authorization_sha256'] = c._sha(authraw)
                    newfiles[prefix + 'job.json'] = e._json_bytes(summary)
                    newfiles[prefix + 'authorization.json'] = authraw
                    for name in dict(state.files).keys() - newfiles.keys(): (base / name).unlink()
                    for name, raw in newfiles.items():
                        path = base / name
                        if not path.exists() or path.read_bytes() != raw:
                            path.write_bytes(raw); path.chmod(0o600)
                    auth.write_bytes(authraw)
                    # A fresh full ordinary reader really accepts this alternative.
                    b._observe_unready_finalization(**dict(fixture.request(), action='resume'))
                    fired.append(fixture.f.snapshot_nodes())
                def write(path, raw):
                    info = exclusive(path, raw)
                    if boundary == 'readback' and str(path).endswith('/publish.result.json'): swap()
                    return info
                @contextmanager
                def owning(path):
                    with owner(path) as held:
                        yield held
                        if boundary == 'private-exit': swap()
                @contextmanager
                def canonical_owning(**kwargs):
                    with canonical(**kwargs) as held:
                        yield held
                        if boundary == 'canonical-exit': swap()
                with mock.patch.object(c, '_exclusive', side_effect=write), \
                     mock.patch.object(c, '_ownership', owning), \
                     mock.patch.object(b, '_owned_unready_ready', canonical_owning):
                    with self.assertRaises(b._FinalizationUnconfirmed) as caught:
                        b._coordinate_migration(**fixture.request())
                self.assertEqual(1, len(fired))
                self.assertEqual(fired[0], fixture.f.snapshot_nodes())
                self.assertTrue(caught.exception.effects['ready_published'])
                self.assertEqual('finalized', self.resume(fixture)['status'])

    def test_actual_completed_writing_store_drift_at_readbacks_and_both_exits(self):
        for boundary in ('history-readback', 'ready-readback', 'canonical-exit', 'private-exit'):
            with self.subTest(boundary=boundary):
                fixture = stores.StoreFixture(self, writing=('user', 'project'), projects=('project',), ready=False)
                owner, canonical, exclusive = c._ownership, b._owned_unready_ready, c._exclusive
                fired = []
                def mutate():
                    path = next((fixture.f.store / 'lessons').glob('*.json'))
                    path.write_bytes(path.read_bytes() + b' ')
                    fired.append(fixture.f.snapshot_nodes())
                def write(path, raw):
                    info = exclusive(path, raw)
                    suffix = '/activate.result.json' if boundary == 'history-readback' else '/publish.result.json'
                    if boundary.endswith('readback') and str(path).endswith(suffix): mutate()
                    return info
                @contextmanager
                def owning(path):
                    with owner(path) as held:
                        yield held
                        if boundary == 'private-exit': mutate()
                @contextmanager
                def canonical_owning(**kwargs):
                    with canonical(**kwargs) as held:
                        yield held
                        if boundary == 'canonical-exit': mutate()
                with mock.patch.object(c, '_exclusive', side_effect=write), \
                     mock.patch.object(c, '_ownership', owning), \
                     mock.patch.object(b, '_owned_unready_ready', canonical_owning):
                    with self.assertRaises(b._FinalizationUnconfirmed) as caught:
                        b._coordinate_migration(**fixture.request())
                self.assertEqual(1, len(fired))
                self.assertEqual(fired[0], fixture.f.snapshot_nodes())
                self.assertTrue(caught.exception.effects['history_activated'])
                self.assertEqual(boundary != 'history-readback', (fixture.f.store / 'ready.json').exists())
                self.assertEqual(fixture.sources, fixture.f.subtree(fixture.f.sources))

    def test_same_byte_control_inode_replacement_at_readback_and_both_exits(self):
        for boundary in ('readback', 'canonical-exit', 'private-exit'):
            with self.subTest(boundary=boundary):
                fixture = self.fixture(ready=False)
                path = fixture.f.jobpath / 'controls/readiness/publish.result.json'
                owner, canonical, exclusive = c._ownership, b._owned_unready_ready, c._exclusive
                fired = []
                def substitute():
                    raw, inode = path.read_bytes(), path.stat().st_ino
                    replacement = fixture.f.base / 'identical-control-replacement'
                    exclusive(replacement, raw)
                    os.replace(replacement, path)
                    self.assertEqual(raw, path.read_bytes())
                    self.assertNotEqual(inode, path.stat().st_ino)
                    # Fresh metadata inspection may accept identical bytes; the
                    # ongoing writer must retain its own physical identity.
                    b._observe_unready_finalization(**dict(fixture.request(), action='resume'))
                    fired.append((fixture.f.snapshot_nodes(), path.stat().st_ino))
                def write(target, raw):
                    info = exclusive(target, raw)
                    if boundary == 'readback' and target == path: substitute()
                    return info
                @contextmanager
                def owning(base):
                    with owner(base) as held:
                        yield held
                        if boundary == 'private-exit': substitute()
                @contextmanager
                def canonical_owning(**kwargs):
                    with canonical(**kwargs) as held:
                        yield held
                        if boundary == 'canonical-exit': substitute()
                with mock.patch.object(c, '_exclusive', side_effect=write), \
                     mock.patch.object(c, '_ownership', owning), \
                     mock.patch.object(b, '_owned_unready_ready', canonical_owning):
                    with self.assertRaises(b._FinalizationUnconfirmed) as caught:
                        b._coordinate_migration(**fixture.request())
                self.assertEqual(1, len(fired))
                self.assertEqual(fired[0][0], fixture.f.snapshot_nodes())
                self.assertTrue(caught.exception.effects['ready_published'])
                self.assertEqual('finalized', self.resume(fixture)['status'])
                self.assertEqual(fired[0][1], path.stat().st_ino)
