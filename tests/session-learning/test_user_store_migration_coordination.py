"""Task 3 composition fixtures: no-write progress and one privately owned loop."""
import copy
from contextlib import ExitStack, contextmanager
import json
import os
from pathlib import Path
import shutil
from typing import Any, cast
import unittest
from unittest import mock

import test_user_store_completed_prefix as fixtures

c, b, m, e = fixtures.c, fixtures.b, fixtures.m, fixtures.e


class StoreFixture:
    def __init__(self, case, writing=(), projects=('a-empty', 'z-empty'), ready=False,
                 invalid_graph=False, prepare=True):
        self.case = case
        self.h = fixtures.CompletedPrefixTests()
        self.h.setUp()
        case.addCleanup(self.h.doCleanups)
        self.f = f = self.h.f
        if invalid_graph:
            f.store.mkdir(parents=True)
            (f.store / 'index.md').write_bytes(b'Orphan index is not a valid empty graph')
        if ready:
            for name in ('lessons', 'evidence', 'cases', '.import-completions', '.transactions'):
                (f.store / name).mkdir(parents=True, exist_ok=True)
            (f.store / 'ready.json').write_bytes(e._json_bytes(e.USER_STORE_READY) + b' ')
        roots = {name: f.base / name for name in projects}
        self.order = ('user', *sorted(roots))
        partitions = {}
        for index, name in enumerate(writing):
            partition = format(index + 1, '016x')
            partitions[partition] = name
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
        plan = m.build_plan(home_dir=f.home, project_roots=roots)
        for row in plan['records']:
            name = partitions[row['source']['partition']]
            payload = copy.deepcopy(row['record'])
            if name != 'user':
                if 'authority' in payload:
                    payload['authority'] = 'project'
                if payload['record_type'] == 'lesson':
                    payload['delivery']['instruction_path'] = 'AGENTS.md'
            row['review'] = dict(disposition='general' if name == 'user' else 'project',
                reason='Explicit distinct graph review before approval', targets=[dict(
                    destination=name, id=payload['id'], payload=payload, publish_approved=name != 'user')])
        if prepare:
            self.h.save_job(plan)
        else:
            self.case.assertTrue(m.validate_plan(plan, home_dir=f.home)['complete'])
            f.save(plan)
            f.raw, f.original = f.planfile.read_bytes(), copy.deepcopy(plan)
            f.transition = dict(schema_version=1, kind='committed-prefix-v1', completed=[],
                baselines={name: b._capture_baseline(plan, name) for name in plan['destinations']})
            auth = f.authorization(retain_exact_copy_for_resume=True)
            f.job_id = auth['job_id']
            f.jobpath = c._base(f.home) / 'jobs' / f.job_id
        self.originals = copy.deepcopy(cast(Any, f.transition)['baselines'])
        self.oracles = {name: b._prepare_domain(plan, f.sha, name, baseline=self.originals[name])
                        for name in writing}
        self.before = f.snapshot_nodes()
        self.sources = f.subtree(f.sources) if f.sources.exists() else {}
        self.initial = copy.deepcopy(f.prepared['job']) if prepare else {}
        self.writing = tuple(writing)

    def request(self):
        return self.h.locators()

    def run(self):
        self.case.assertTrue(callable(getattr(b, '_coordinate_stores', None)),
                             'missing locator-only private store coordinator')
        return b._coordinate_stores(**self.request())

    def summary(self):
        return json.loads((self.f.jobpath / 'job.json').read_bytes())

    def files(self):
        return {p.relative_to(self.f.jobpath).as_posix(): p.read_bytes()
                for p in self.f.jobpath.rglob('*') if p.is_file()}

    def decode(self, files=None):
        return c._validate_store_progress_file_map(self.files() if files is None else files,
            original_plan_raw=self.f.raw, original_plan_path=str(self.f.planfile),
            home_dir=self.f.home, job_id=self.f.job_id)

    def assert_complete(self, result):
        case, f = self.case, self.f
        case.assertEqual('stores-complete-finalization-pending', result['status'])
        case.assertEqual(list(self.order), [row['destination'] for row in result['outcomes']])
        summary = self.summary()
        case.assertEqual(len(self.order) + len(self.writing), summary['sequence'])
        case.assertEqual('applying', summary['phase'])
        for field in ('history', 'readiness', 'rollback', 'initial_ready', 'initial_directory_bindings'):
            case.assertEqual(self.initial[field], summary[field])
        for name in self.order:
            row = summary['domains'][name]
            if name in self.writing:
                case.assertEqual('committed', row['state'])
                for path, raw in self.oracles[name]['changes'].items():
                    case.assertEqual(raw, path.read_bytes() if path.exists() else None)
            else:
                case.assertEqual(dict(state='verified-no-write', prepared_sha256=None,
                    committed_sha256=None, inverse_prepared_sha256=None,
                    inverse_committed_sha256=None), row)
                case.assertFalse((f.jobpath / 'domains' / name).exists())
                root = Path(f.original['destinations'][name]['store' if name == 'user' else 'root'])
                if not (name == 'user' and self.initial['initial_ready']['existed']):
                    case.assertFalse(root.exists(), str(root))
                outcome = result['outcomes'][self.order.index(name)]
                case.assertEqual('verified-no-write', outcome['status'])
                for field in ('transaction_id', 'prepared_sha256', 'committed_sha256'):
                    case.assertIsNone(outcome[field])
                case.assertEqual(b._marker(f.original, f.sha, name)['import_id'], outcome['import_id'])
        case.assertEqual(self.sources, f.subtree(f.sources) if f.sources.exists() else {})
        case.assertEqual(f.raw, (f.jobpath / 'approved-plan.json').read_bytes())

    @contextmanager
    def lifetimes(self):
        owner, lock, core = c._ownership, e._posix_writer_lock, e._apply_guarded_file_transaction
        live, events, calls = set(), [], []
        @contextmanager
        def private(base):
            with owner(base):
                self.case.assertFalse(live)
                live.add('private')
                events.append('private-enter')
                try:
                    yield
                finally:
                    self.case.assertEqual({'private'}, live)
                    live.remove('private')
                    events.append('private-exit')
        @contextmanager
        def canonical(root, deadline):
            self.case.assertEqual({'private'}, live)
            with lock(root, deadline) as fd:
                self.case.assertEqual(c._identity(root), (os.fstat(fd).st_dev, os.fstat(fd).st_ino))
                live.add('canonical')
                try:
                    yield fd
                finally:
                    live.remove('canonical')
        def transaction(root, changes, **kwargs):
            self.case.assertEqual({'private', 'canonical'}, live)
            name = next(name for name in self.order if str(root) == self.f.original['destinations'][name][
                'store' if name == 'user' else 'root'])
            self.case.assertIn(name, self.writing)
            calls.append(name)
            return core(root, changes, **kwargs)
        with mock.patch.object(c, '_ownership', side_effect=private), \
                mock.patch.object(e, '_posix_writer_lock', side_effect=canonical), \
                mock.patch.object(e, '_apply_guarded_file_transaction', side_effect=transaction):
            yield calls
        self.case.assertEqual(['private-enter', 'private-exit'], events)
        self.case.assertFalse(live)


class NoWriteProgressTests(unittest.TestCase):
    def test_initial_user_and_all_no_write_pristine_reacquisition(self):
        h = StoreFixture(self)
        with ExitStack() as stack:
            for name in ('_posix_writer_lock', '_checked_writer_lock', 'writer_lock',
                         '_apply_guarded_file_transaction', '_apply_file_transaction',
                         'apply_file_transaction', '_atomic_write_bytes', 'init_user_store',
                         'recover_transactions'):
                stack.enter_context(mock.patch.object(e, name, side_effect=AssertionError(name)))
            result = h.run()
        h.assert_complete(result)
        self.assertEqual({'approved-plan.json', 'authorization.json', 'job.json'},
                         {p.name for p in h.f.jobpath.iterdir()})
        before = h.f.snapshot_nodes()
        with mock.patch.object(c, '_exclusive', side_effect=AssertionError('completed summary rewrite')):
            h.assert_complete(h.run())
        self.assertEqual(before, h.f.snapshot_nodes())


    def test_no_write_late_source_at_closing_readback(self):
        h = StoreFixture(self, writing=('z-writing',), projects=('a-empty', 'z-writing'))
        source = next(h.f.sources.rglob('*.json'))
        raw, calls = source.read_bytes(), []
        acquire = c._acquire_store_progress
        def late(**kwargs):
            value = acquire(**kwargs)
            calls.append(True)
            if len(calls) == 4:  # Closing physical acquisition AFTER both positive body proofs.
                source.write_bytes(raw + b' ')
            return value
        with mock.patch.object(c, '_acquire_store_progress', side_effect=late), \
                mock.patch.object(e, '_apply_guarded_file_transaction', side_effect=AssertionError('core')):
            with self.assertRaises(ValueError):
                b._observe_store_progress(**h.request())
        self.assertGreaterEqual(len(calls), 4)
        self.assertEqual(0, h.summary()['sequence'])
        self.assertFalse(h.f.store.exists())

    def test_pristine_pure_wire_types_caps_holes_and_extra_raw_are_closed(self):
        h = StoreFixture(self)
        files = h.files()
        summary = copy.deepcopy(h.initial)
        summary.update(phase='applying', sequence=1)
        summary['domains']['user']['state'] = 'verified-no-write'
        candidate = dict(files, **{'job.json': e._json_bytes(summary)})
        self.assertEqual(('user',), h.decode(candidate).completed)
        mutations = (lambda v: v.update(sequence=1.0), lambda v: v.update(schema_version=9),
            lambda v: v['domains']['user'].update(state=True),
            lambda v: v['domains']['user'].update(committed_sha256='0' * 64),
            lambda v: v['domains']['user'].update(inverse_prepared_sha256='0' * 64),
            lambda v: v['domains']['z-empty'].update(state='verified-no-write'),
            lambda v: v['domain_order'].reverse(), lambda v: v['domains'].pop('a-empty'),
            lambda v: v['rollback'].update(requested=True), lambda v: v.update(extra=0))
        for mutation in mutations:
            wrong = copy.deepcopy(summary)
            mutation(wrong)
            with self.subTest(mutation=mutation), self.assertRaises(ValueError):
                h.decode(dict(candidate, **{'job.json': e._json_bytes(wrong)}))
        for raw in (b'{"x":NaN}', b'{"x":1e999}', b'{"x":1,"x":1}', b'[]'):
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                h.decode(dict(candidate, **{'job.json': raw}))
        for name in ('job.json', 'authorization.json', 'approved-plan.json'):
            wrong = dict(candidate)
            wrong.pop(name)
            with self.subTest(missing=name), self.assertRaises(ValueError):
                h.decode(wrong)
        for name in ('baselines.json', 'domains/user/prepared.json', 'blobs/' + '0' * 64):
            with self.subTest(extra=name), self.assertRaises(ValueError):
                h.decode(dict(candidate, **{name: b'{}'}))
        for name, cap in (('PLAN_BYTES', len(h.f.raw) - 1), ('JOB_BYTES', 1), ('MAX_DOMAINS', 1)):
            with self.subTest(cap=name), mock.patch.object(c, name, cap), self.assertRaises(ValueError):
                h.decode(candidate)
        with mock.patch.object(c, 'MAX_ITEMS', 0), self.assertRaises(ValueError):
            h.run()
        self.assertEqual(0, h.summary()['sequence'])

    def test_no_write_final_proof_rechecks_raw_authority(self):
        h = StoreFixture(self)
        body, fired = b._completed_store_world_body, []
        calls = []
        def substitute(**kwargs):
            body(**kwargs)
            calls.append(True)
            if len(calls) == 3:
                fired.append(True)
                auth = json.loads(h.f.authfile.read_bytes())
                auth['review_reference'] += ' valid late substitution'
                raw = e._json_bytes(auth)
                h.f.authfile.write_bytes(raw)
                (h.f.jobpath / 'authorization.json').write_bytes(raw)
                summary = h.summary()
                summary['authorization_sha256'] = c._sha(raw)
                (h.f.jobpath / 'job.json').write_bytes(e._json_bytes(summary))
                self.assertEqual((), h.decode().completed)
        with mock.patch.object(b, '_completed_store_world_body', side_effect=substitute):
            with self.assertRaises(ValueError):
                b._observe_store_progress(**h.request())
        self.assertEqual([True], fired)
        self.assertEqual(0, h.summary()['sequence'])

    def test_initial_ready_same_byte_replacement_is_not_stable(self):
        h = StoreFixture(self, ready=True)
        ready = h.f.store / 'ready.json'
        observe, fired = b._observe_store_progress, []
        def replace_ready(**kwargs):
            value = observe(**kwargs)
            if value.completed == ('user',) and not fired:
                fired.append(True)
                temporary = ready.with_name('replacement')
                temporary.write_bytes(ready.read_bytes())
                os.replace(temporary, ready)
            return value
        with mock.patch.object(b, '_observe_store_progress', side_effect=replace_ready):
            with self.assertRaisesRegex(ValueError, 'unconfirmed'):
                h.run()
        self.assertEqual([True], fired)
        self.assertEqual(1, h.summary()['sequence'])
        self.assertFalse((h.f.jobpath / 'domains').exists())

    def test_pristine_layout_and_substituted_originals_refuse(self):
        h = StoreFixture(self)
        files = h.files()
        # Closed, typed pure replay for every pristine prefix length.
        for length in range(len(h.order) + 1):
            summary = copy.deepcopy(h.initial)
            for name in h.order[:length]:
                summary['domains'][name]['state'] = 'verified-no-write'
            summary['sequence'] = length
            if length:
                summary['phase'] = 'applying'
            candidate = dict(files, **{'job.json': e._json_bytes(summary)})
            self.assertEqual(h.order[:length], h.decode(candidate).completed)
            for mutate in (lambda v: v.update(sequence=True), lambda v: v.update(sequence=length + 1),
                    lambda v: v.update(schema_version=True), lambda v: v.update(phase='finished'),
                    lambda v: v['history'].update(state='committed'),
                    lambda v: v['readiness'].update(created_by_job=True),
                    lambda v: v['domains']['user'].update(prepared_sha256='0' * 64),
                    lambda v: v['domains']['user'].update(extra=None)):
                wrong = copy.deepcopy(summary)
                mutate(wrong)
                with self.subTest(length=length, mutation=mutate), self.assertRaises(ValueError):
                    h.decode(dict(candidate, **{'job.json': e._json_bytes(wrong)}))
        for relative in ('domains', 'blobs', 'extra', '.job.json.no-write'):
            path = h.f.jobpath / relative
            if relative in ('domains', 'blobs'):
                path.mkdir(mode=0o700)
            else:
                path.write_bytes(b'partial')
                path.chmod(0o600)
            try:
                with self.subTest(extra=relative), self.assertRaises(ValueError):
                    h.run()
                self.assertEqual(0, h.summary()['sequence'])
            finally:
                if path.is_dir():
                    path.rmdir()
                else:
                    path.unlink()
        # An entirely valid AUTH/J0 substitution is NOT a stable invocation.
        observe, fired = b._observe_store_progress, []
        def substitute(**kwargs):
            value = observe(**kwargs)
            if len(value.completed) == 1 and not fired:
                fired.append(True)
                auth = json.loads(h.f.authfile.read_bytes())
                auth['review_reference'] += ' meaning-preserving replacement'
                raw = e._json_bytes(auth)
                h.f.authfile.write_bytes(raw)
                (h.f.jobpath / 'authorization.json').write_bytes(raw)
                summary = h.summary()
                summary['authorization_sha256'] = c._sha(raw)
                (h.f.jobpath / 'job.json').write_bytes(e._json_bytes(summary))
                self.assertEqual(('user',), h.decode().completed)  # Independent NEW decoder FIRST.
            return value
        with mock.patch.object(b, '_observe_store_progress', side_effect=substitute):
            with self.assertRaisesRegex(ValueError, 'unconfirmed'):
                h.run()
        self.assertEqual([True], fired)
        self.assertEqual(1, h.summary()['sequence'])
        self.assertFalse(h.f.store.exists())

    def test_no_write_graph_drift_and_summary_io_faults(self):
        h = StoreFixture(self, invalid_graph=True)
        before = h.f.snapshot_nodes()
        with self.assertRaises(ValueError):
            h.run()
        self.assertEqual(before, h.f.snapshot_nodes())
        for stage in ('partial', 'replace', 'readback', 'private-exit'):
            h = StoreFixture(self)
            fired = []
            exclusive, replace, read, owner = c._exclusive, os.replace, c._read_checked, c._ownership
            def write(path, raw):
                if path.name == '.job.json.no-write' and not fired and stage == 'partial':
                    fired.append(True)
                    with path.open('xb') as stream:
                        stream.write(raw[:10])
                        stream.flush()
                    path.chmod(0o600)
                    raise OSError('actual partial private temp')
                return exclusive(path, raw)
            def swap(source, target):
                value = replace(source, target)
                if source.name == '.job.json.no-write' and not fired and stage == 'replace':
                    fired.append(True)
                    raise OSError('after actual replace')
                return value
            def checked(path, *args, **kwargs):
                value = read(path, *args, **kwargs)
                if (stage == 'readback' and path == h.f.jobpath / 'job.json'
                        and json.loads(value[0])['sequence'] == 1 and not fired):
                    fired.append(True)
                    raise OSError('after actual completed readback')
                return value
            @contextmanager
            def private(base):
                with owner(base):
                    yield
                    if stage == 'private-exit':
                        fired.append(True)
                        raise OSError('private normal exit failed')
            with mock.patch.object(c, '_exclusive', side_effect=write), \
                    mock.patch.object(os, 'replace', side_effect=swap), \
                    mock.patch.object(c, '_read_checked', side_effect=checked), \
                    mock.patch.object(c, '_ownership', side_effect=private), \
                    mock.patch.object(e, '_posix_writer_lock', side_effect=AssertionError('canonical lock')):
                with self.subTest(stage=stage), self.assertRaisesRegex(b._StoreProgressUnconfirmed, 'unconfirmed') as caught:
                    h.run()
            self.assertIsInstance(caught.exception.__cause__, OSError)
            self.assertEqual((), caught.exception.canonical_publications)
            self.assertTrue(fired)
            self.assertFalse(h.f.store.exists())
            if stage == 'partial':
                self.assertEqual(0, h.summary()['sequence'])
                self.assertEqual(10, len((h.f.jobpath / '.job.json.no-write').read_bytes()))
                with self.assertRaises(ValueError):
                    h.run()  # No partial adoption or cleanup.
            else:
                self.assertGreaterEqual(h.summary()['sequence'], 1)
                self.assertFalse((h.f.jobpath / '.job.json.no-write').exists())

    def test_initial_user_project_before_writer_and_initial_ready(self):
        h = StoreFixture(self, writing=('z-writing',), projects=('a-empty', 'z-writing'), ready=True)
        ready = h.f.store / 'ready.json'
        initial = (ready.read_bytes(), ready.stat().st_ino)
        captures, original_capture = [], b._capture_baseline
        mutated = []
        def capture(plan, name):
            self.assertFalse(mutated, 'must not recapture canonical afterstate as original')
            value = original_capture(plan, name)
            self.assertEqual(h.originals[name], value)
            captures.append(name)
            return value
        def transaction(*args, **kwargs):
            result = core(*args, **kwargs)
            mutated.append(True)
            return result
        with h.lifetimes() as calls:
            core = e._apply_guarded_file_transaction
            with mock.patch.object(b, '_capture_baseline', side_effect=capture), \
                    mock.patch.object(e, '_apply_guarded_file_transaction', side_effect=transaction):
                result = h.run()
        self.assertEqual(['z-writing'], calls)
        self.assertTrue(captures)
        h.assert_complete(result)
        self.assertEqual(initial, (ready.read_bytes(), ready.stat().st_ino))
        value = json.loads((h.f.jobpath / 'domains/z-writing/prepared.json').read_bytes())
        before = json.loads((h.f.jobpath / value['expected_before']['transition_blob']).read_bytes())
        self.assertEqual(['user', 'a-empty'], before['completed'])
        self.assertEqual(set(h.order), set(before['baselines']))
        nodes = h.f.snapshot_nodes()
        with mock.patch.object(c, '_exclusive', side_effect=AssertionError('rewrite readiness/progress')), \
                mock.patch.object(b, '_capture_baseline', side_effect=AssertionError('recapture afterstate')):
            h.assert_complete(h.run())
        self.assertEqual(nodes, h.f.snapshot_nodes())


    def test_between_and_trailing_no_write_only_replace_private_summary(self):
        h = StoreFixture(self, writing=('user', 'm-writing'),
                         projects=('a-empty', 'm-writing', 'z-empty'))
        exclusive, calls = c._exclusive, []
        def write(path, raw):
            if path.name == '.job.json.no-write':
                before = h.summary()
                successor = json.loads(raw)
                changed = [name for name in h.order if before['domains'][name] != successor['domains'][name]]
                self.assertEqual(1, len(changed))
                self.assertNotIn(changed[0], h.writing)
                self.assertEqual(before['sequence'] + 1, successor['sequence'])
                calls.append((changed[0], h.f.snapshot_nodes()))
            return exclusive(path, raw)
        with h.lifetimes() as writers, mock.patch.object(c, '_exclusive', side_effect=write):
            result = h.run()
        h.assert_complete(result)
        self.assertEqual(['user', 'm-writing'], writers)
        self.assertEqual(['a-empty', 'z-empty'], [name for name, _ in calls])
        # Only existing writing stores have protocol directories and markers.
        self.assertEqual({'user', 'm-writing'}, {p.name for p in (h.f.jobpath / 'domains').iterdir()})
        for name in ('a-empty', 'z-empty'):
            self.assertFalse(Path(h.f.original['destinations'][name]['root']).exists())

    def test_no_write_flush_file_and_directory_barriers_preserve_partials(self):
        for stage in ('flush', 'file-fsync', 'directory-fsync'):
            h = StoreFixture(self)
            fdopen, fsync, syncdir = os.fdopen, os.fsync, c._fsync_directory
            fired = []
            temporary = h.f.jobpath / '.job.json.no-write'
            class Stream:
                def __init__(self, stream):
                    self.stream = stream
                def __enter__(self):
                    self.stream.__enter__()
                    return self
                def __exit__(self, *args):
                    return self.stream.__exit__(*args)
                def write(self, raw):
                    return self.stream.write(raw)
                def fileno(self):
                    return self.stream.fileno()
                def flush(self):
                    self.stream.flush()
                    if not fired:
                        fired.append(True)
                        raise OSError('after actual temp flush')
            def openfd(fd, *args, **kwargs):
                stream = fdopen(fd, *args, **kwargs)
                return Stream(stream) if stage == 'flush' and args and args[0] == 'wb' else stream
            def file_barrier(fd):
                value = fsync(fd)
                if stage == 'file-fsync' and temporary.exists() and not fired:
                    info = os.fstat(fd)
                    if (info.st_dev, info.st_ino) == (temporary.stat().st_dev, temporary.stat().st_ino):
                        fired.append(True)
                        raise OSError('after actual temp file fsync')
                return value
            def directory_barrier(path):
                value = syncdir(path)
                if stage == 'directory-fsync' and path == h.f.jobpath and temporary.exists() and not fired:
                    fired.append(True)
                    raise OSError('after actual temp directory fsync')
                return value
            with mock.patch.object(os, 'fdopen', side_effect=openfd), \
                    mock.patch.object(os, 'fsync', side_effect=file_barrier), \
                    mock.patch.object(c, '_fsync_directory', side_effect=directory_barrier):
                with self.subTest(stage=stage), self.assertRaisesRegex(ValueError, 'unconfirmed'):
                    h.run()
            self.assertEqual([True], fired)
            self.assertEqual(0, h.summary()['sequence'])
            self.assertTrue(temporary.exists())
            self.assertEqual(1, json.loads(temporary.read_bytes())['sequence'])
            with self.assertRaises(ValueError):
                h.run()
            self.assertFalse(h.f.store.exists())

    def test_clean_only_no_write_cross_call_reacquires_original_world(self):
        h = StoreFixture(self)
        exclusive, fired = c._exclusive, []
        def stop(path, raw):
            if path.name == '.job.json.no-write' and h.summary()['sequence'] == 1:
                fired.append(True)
                raise OSError('stop before second private advancement')
            return exclusive(path, raw)
        with mock.patch.object(c, '_exclusive', side_effect=stop):
            with self.assertRaisesRegex(ValueError, 'unconfirmed'):
                h.run()
        self.assertEqual([True], fired)
        self.assertEqual(('user',), h.decode().completed)
        self.assertEqual({'approved-plan.json', 'authorization.json', 'job.json'},
                         {p.name for p in h.f.jobpath.iterdir()})
        h.assert_complete(h.run())

    def test_no_write_source_destination_and_nearest_parent_drift(self):
        for target in ('source', 'destination', 'parent'):
            h = StoreFixture(self, writing=('z-writing',), projects=('a-empty', 'z-writing'))
            if target == 'source':
                path = next(h.f.sources.rglob('*.json'))
                path.write_bytes(path.read_bytes() + b' ')
            elif target == 'destination':
                root = Path(h.f.original['destinations']['a-empty']['root'])
                root.mkdir()
            else:
                # Approved absent roots pin their nearest original parent.
                base = h.f.base
                renamed = base.with_name(base.name + '-original')
                base.rename(renamed)
                base.mkdir()
                # Keep this fixture disposable; its registered cleanup still owns
                # the replacement path, and we explicitly retain/clean originals.
                self.addCleanup(shutil.rmtree, renamed)
            with mock.patch.object(e, '_apply_guarded_file_transaction', side_effect=AssertionError('core')), \
                    mock.patch.object(e, '_posix_writer_lock', side_effect=AssertionError('canonical lock')):
                with self.subTest(target=target), self.assertRaises((ValueError, OSError)):
                    h.run()
            if target != 'parent':
                self.assertEqual(0, h.summary()['sequence'])


class StoreCoordinationTests(unittest.TestCase):
    def test_two_projectstores_after_initial_no_write_userstore(self):
        h = StoreFixture(self, writing=('a-writing', 'z-writing'),
                         projects=('a-writing', 'm-empty', 'z-writing'))
        with h.lifetimes() as calls:
            result = h.run()
        self.assertEqual(['a-writing', 'z-writing'], calls)
        h.assert_complete(result)
        self.assertFalse(h.f.store.exists())
        self.assertEqual({'a-writing', 'z-writing'},
                         {path.name for path in (h.f.jobpath / 'domains').iterdir()})
        state = h.decode()
        self.assertEqual(h.originals, state.baselines)
        for name, preceding in (('a-writing', ['user']), ('z-writing', ['user', 'a-writing', 'm-empty'])):
            value = state.evidence[name]
            manifest = json.loads((h.f.jobpath / value['expected_before']['transition_blob']).read_bytes())
            self.assertEqual(preceding, manifest['completed'])
            self.assertEqual(set(h.order), set(manifest['baselines']))

    def test_start_uses_existing_preparation_protocol(self):
        h = StoreFixture(self, prepare=False)
        self.assertFalse(h.f.jobpath.exists())
        result = b._coordinate_stores(**h.request(), plan_file=h.f.planfile)
        h.initial = c._acquire_store_progress(home_dir=h.f.home, job_id=h.f.job_id).original_job
        h.assert_complete(result)
        self.assertFalse((h.f.jobpath / 'domains').exists())

    def test_between_store_drift_and_later_failure_preserve_earlier_outcomes(self):
        h = StoreFixture(self, writing=('user', 'z-writing'), projects=('a-empty', 'z-writing'))
        core, calls = e._apply_guarded_file_transaction, []
        def transaction(root, changes, **kwargs):
            calls.append(root)
            if len(calls) == 2:
                raise OSError('later projectstore pre-core failure')
            return core(root, changes, **kwargs)
        with mock.patch.object(e, '_apply_guarded_file_transaction', side_effect=transaction):
            with self.assertRaisesRegex(b._StoreProgressUnconfirmed, 'unconfirmed') as caught:
                h.run()
        self.assertEqual(['user', 'a-empty'], [row['destination'] for row in caught.exception.completed_outcomes])
        self.assertEqual(('user',), caught.exception.canonical_publications)
        self.assertEqual('committed', h.summary()['domains']['user']['state'])
        self.assertEqual('verified-no-write', h.summary()['domains']['a-empty']['state'])
        self.assertEqual('prepared', h.summary()['domains']['z-writing']['state'])
        for path, raw in h.oracles['user']['changes'].items():
            self.assertEqual(raw, path.read_bytes() if path.exists() else None)
        before = h.f.snapshot_nodes()
        with self.assertRaises(ValueError):
            h.run()
        self.assertEqual(before, h.f.snapshot_nodes())
        self.assertEqual(h.sources, h.f.subtree(h.f.sources))

    def test_between_store_source_drift_preserves_private_no_write(self):
        h = StoreFixture(self, writing=('z-writing',), projects=('a-empty', 'z-writing'))
        replace, fired = os.replace, []
        source = next(h.f.sources.rglob('*.json'))
        raw = source.read_bytes()
        def late(old, new):
            value = replace(old, new)
            if old.name == '.job.json.no-write' and not fired:
                fired.append(True)
                source.write_bytes(raw + b' ')
            return value
        with mock.patch.object(os, 'replace', side_effect=late), \
                mock.patch.object(e, '_apply_guarded_file_transaction', side_effect=AssertionError('core')):
            with self.assertRaisesRegex(b._StoreProgressUnconfirmed, 'unconfirmed') as caught:
                h.run()
        self.assertEqual([True], fired)
        self.assertEqual([], caught.exception.completed_outcomes)
        self.assertEqual((), caught.exception.canonical_publications)
        self.assertEqual(1, h.summary()['sequence'])
        self.assertEqual('verified-no-write', h.summary()['domains']['user']['state'])
        self.assertFalse(h.f.store.exists())
        self.assertFalse((h.f.jobpath / 'domains').exists())

    def test_valid_nested_prefix_substitution_and_private_inode_replacement(self):
        for variant in ('nested', 'inode'):
            h = StoreFixture(self, writing=('user',), projects=('a-empty',))
            observe, fired = b._observe_store_progress, []
            def substitute(**kwargs):
                value = observe(**kwargs)
                if value.completed == ('user',) and not fired:
                    fired.append(True)
                    prepared_path = h.f.jobpath / 'domains/user/prepared.json'
                    if variant == 'nested':
                        state = value.state
                        old = state.evidence['user']
                        evidence, blobs = c._prefix_evidence(state.plan, state.original_job,
                            state.baselines, 'user', 'f' * 32,
                            old['expected_before']['journal']['target_identities'], (), old['owned_directories'])
                        self.assertTrue(set(blobs).issubset(state.blobs))
                        raw = b' \n' + e._json_bytes(evidence)
                        receipt = e._json_bytes(c._prefix_completion(raw, state.plan, state.original_job,
                            evidence, state.baselines, ()))
                        prepared_path.write_bytes(raw)
                        (prepared_path.parent / 'committed.json').write_bytes(receipt)
                        summary = h.summary()
                        summary['domains']['user'].update(prepared_sha256=c._sha(raw), committed_sha256=c._sha(receipt))
                        (h.f.jobpath / 'job.json').write_bytes(e._json_bytes(summary))
                    else:
                        replacement = prepared_path.with_name('replacement')
                        replacement.write_bytes(prepared_path.read_bytes())
                        replacement.chmod(0o600)
                        os.replace(replacement, prepared_path)
                    self.assertEqual(('user',), h.decode().completed)  # Valid NEW decoder FIRST.
                return value
            with mock.patch.object(b, '_observe_store_progress', side_effect=substitute):
                with self.subTest(variant=variant), self.assertRaisesRegex(ValueError, 'unconfirmed'):
                    h.run()
            self.assertEqual([True], fired)
            self.assertEqual('pending', h.summary()['domains']['a-empty']['state'])
            self.assertEqual(h.sources, h.f.subtree(h.f.sources))
            # Before-entry equivalence remains Option A: not authenticated history.
            h.assert_complete(h.run())

    def test_clean_writing_prefix_cross_call_never_reapplies_userstore(self):
        h = StoreFixture(self, writing=('user', 'z-writing'), projects=('a-empty', 'z-writing'))
        exclusive, fired = c._exclusive, []
        def stop(path, raw):
            if path.name == '.job.json.no-write' and not fired:
                fired.append(True)
                raise OSError('clean boundary stop before no-write summary')
            return exclusive(path, raw)
        with h.lifetimes() as first, mock.patch.object(c, '_exclusive', side_effect=stop):
            with self.assertRaisesRegex(ValueError, 'unconfirmed'):
                h.run()
        self.assertEqual(['user'], first)
        self.assertEqual(('user',), h.decode().completed)
        immutable = [path for path in h.f.jobpath.rglob('*') if path.is_file() and path.name != 'job.json']
        before = {path: (path.read_bytes(), path.stat().st_ino) for path in immutable}
        user_before = h.f.subtree(h.f.store)
        with h.lifetimes() as second:
            result = h.run()
        self.assertEqual(['z-writing'], second)
        h.assert_complete(result)
        self.assertEqual(user_before, h.f.subtree(h.f.store))
        self.assertEqual(before, {path: (path.read_bytes(), path.stat().st_ino) for path in immutable})

    def test_first_userstore_canonical_exit_failure_remains_published(self):
        h = StoreFixture(self, writing=('user',), projects=('a-empty',))
        lock, fired = e._posix_writer_lock, []
        @contextmanager
        def fail_exit(root, deadline):
            with lock(root, deadline) as fd:
                yield fd
                fired.append(True)
                raise OSError('actual canonical owner exit failure')
        with mock.patch.object(e, '_posix_writer_lock', side_effect=fail_exit):
            with self.assertRaisesRegex(b._StoreProgressUnconfirmed, 'unconfirmed') as caught:
                h.run()
        self.assertEqual([True], fired)
        self.assertIsInstance(caught.exception.__cause__, OSError)
        self.assertEqual(('user',), caught.exception.canonical_publications)
        self.assertEqual(('user',), h.decode().completed)
        for path, raw in h.oracles['user']['changes'].items():
            self.assertEqual(raw, path.read_bytes() if path.exists() else None)
        with mock.patch.object(e, '_apply_guarded_file_transaction', side_effect=AssertionError('replay')):
            h.assert_complete(h.run())

    def test_final_outer_source_proof_after_positive_complete_body(self):
        h = StoreFixture(self, writing=('user',), projects=('a-empty',))
        body, calls, fired = b._completed_store_world_body, [], []
        source = next(h.f.sources.rglob('*.json'))
        raw = source.read_bytes()
        def late(**kwargs):
            body(**kwargs)
            if kwargs['state'].completed == h.order:
                calls.append(True)
                if len(calls) == 6:
                    fired.append(True)
                    source.write_bytes(raw + b' ')
        with mock.patch.object(b, '_completed_store_world_body', side_effect=late):
            with self.assertRaisesRegex(b._StoreProgressUnconfirmed, 'unconfirmed') as caught:
                h.run()
        self.assertEqual([True], fired)
        self.assertEqual(list(h.order), [row['destination'] for row in caught.exception.completed_outcomes])
        self.assertEqual(('user',), caught.exception.canonical_publications)
        self.assertEqual(h.order, h.decode().completed)
        self.assertFalse((h.f.store / 'ready.json').exists())

    def test_fixed_entries_and_caller_permission_arguments_remain_closed(self):
        h = StoreFixture(self)
        h.run()
        for key in ('destination', 'order', 'subset', 'baselines', 'proof', 'reader', 'completed', 'held'):
            with self.subTest(argument=key), self.assertRaises(TypeError):
                b._coordinate_stores(**h.request(), **{key: ()})
        for read in (c._read_prepared_inputs, c._read_forward_inputs, c._read_completion_inputs,
                     c._acquire_completed_store_prefix, c._acquire_next_store_preparation):
            with self.subTest(reader=read.__name__), self.assertRaises((ValueError, OSError)):
                read(home_dir=h.f.home, job_id=h.f.job_id)
        for publish in (b._publish_and_complete_first_project, b._publish_and_complete_next_store):
            with self.subTest(publisher=publish.__name__), self.assertRaises((ValueError, OSError)):
                publish(**h.request(), destination='a-empty')

    def test_mixed_order_complete_prefix_reentry_and_no_reapplication(self):
        h = StoreFixture(self, writing=('user', 'm-writing'),
                         projects=('a-empty', 'm-writing', 'z-empty'))
        with h.lifetimes() as calls:
            result = h.run()
        self.assertEqual(['user', 'm-writing'], calls)
        h.assert_complete(result)
        before = h.f.snapshot_nodes()
        with mock.patch.object(e, '_apply_guarded_file_transaction', side_effect=AssertionError('replay')), \
                mock.patch.object(c, '_exclusive', side_effect=AssertionError('rewrite')):
            h.assert_complete(h.run())
        self.assertEqual(before, h.f.snapshot_nodes())
