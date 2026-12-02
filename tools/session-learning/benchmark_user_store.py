#!/usr/bin/env python3
"""U01 development-only real-snapshot runner. No live stores, imports, or network.

preflight is untimed; noise/run require explicit --allow-collection after review.
No results from this tool are host receipt or precise cold-tail evidence.
"""
from __future__ import annotations
import argparse
import copy
import hashlib
import importlib.util
import io
import json
import math
import os
from pathlib import Path
import platform
import re
import selectors
import shutil
import statistics
import subprocess
import sys
import tarfile
import time

REPO = Path(__file__).resolve().parents[2]
BASELINE = '84ecd483fac30e8204264d4e73fb2f6f404a29f5'
PLUGIN = 'plugins/mullans-productivity'
SKILL = PLUGIN + '/skills/session-learning'
ENGINE = SKILL + '/scripts/session_learning.py'
EXTENSION = SKILL + '/scripts/session_learning_extensions.py'
LAUNCHER = PLUGIN + '/bin/session-learning-hook.js'
HELPERS = ['tests/session-learning/benchmark_extension_hooks.py',
           'tests/session-learning/run_extension_behavioral.py']
WORKLOADS = {f'{layout}-{size}': {'layout': layout, 'count': count, 'mode': 'catalog'}
             for layout in ('project', 'local', 'mixed') for size, count in (('small', 8), ('larger', 500))}
WORKLOADS.update({'local-fallback': {'layout': 'local', 'count': 8, 'mode': 'fallback'},
                  'transaction-blocked': {'layout': 'local', 'count': 8, 'mode': 'blocked'}})
BOUNDARIES = ('warm-engine', 'cold-python', 'cold-node')
SEQUENCE = ('startup', 'silence', 'direct', 'direct', 'tool', 'compact', 'resume', 'end')
POLICY = {'quantile': 'nearest-rank', 'median': 'descriptive; no speedup or ceiling',
          'noise': 'largest absolute paired noise-batch p95 delta per workload/boundary',
          'hard_gate': 'max(noise_p95_ms,1.0,0.05*baseline_batch_p95_ms)',
          'repeatability': '0 warm exceedances pass; 1 inconclusive; >=2 fail; equality within tolerance',
          'extension': 'one retained-prefix 5 to 10 warm extension only for warm inconclusive without warm failure; cold unchanged',
          'cold': '20 fresh launches single-block descriptive screen, not repeatable acceptance; exceeding tolerance requires user decision'}


def digest(data):
    return hashlib.sha256(data).hexdigest()


def encoded(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()


def same_json(actual, expected, *, numbers=False):
    """JSON equality without Python's bool/int/count conflation.

    Only declared duration/statistic comparisons opt into finite int/float
    equivalence. Integer identifiers/counts and boolean flags remain exact.
    """
    if numbers and type(expected) in (int, float):
        return type(actual) in (int, float) and math.isfinite(actual) and math.isfinite(expected) and actual == expected
    if type(actual) is not type(expected): return False
    if type(expected) is dict:
        return actual.keys() == expected.keys() and all(same_json(actual[k], v,
            numbers=numbers and k not in ('n', 'batch', 'exceedances')) for k, v in expected.items())
    if type(expected) is list:
        return len(actual) == len(expected) and all(same_json(a, b, numbers=numbers) for a, b in zip(actual, expected))
    if type(expected) is float and not math.isfinite(expected): return False
    return actual == expected


def validate_eligible(value):
    if type(value) is not dict or not value or any(type(v) is not int or v < 1 for v in value.values()):
        raise ValueError('eligible counts must be positive exact integers')


def summarize(samples):
    if not isinstance(samples, list) or not samples or any(type(v) not in (int, float) or not math.isfinite(v) or v < 0 for v in samples):
        raise ValueError('samples must be nonempty finite nonnegative numbers')
    return {'n': len(samples), 'median_ms': statistics.median(samples),
            'p95_ms': sorted(samples)[math.ceil(.95 * len(samples)) - 1],
            'mean_ms': statistics.mean(samples), 'stdev_ms': statistics.stdev(samples) if len(samples) > 1 else 0,
            'minimum_ms': min(samples), 'maximum_ms': max(samples)}


def gate(baseline, candidate, noise):
    if not baseline or len(baseline) != len(candidate) or not noise:
        raise ValueError('unpaired gate inputs')
    summarize(baseline); summarize(candidate)
    if any(type(v) not in (int, float) or not math.isfinite(v) for v in noise):
        raise ValueError('nonfinite noise')
    thresholds = [max(max(map(abs, noise)), 1.0, .05 * value) for value in baseline]
    deltas = [b - a for a, b in zip(baseline, candidate)]
    exceedances = sum(d > t for d, t in zip(deltas, thresholds))
    status = 'pass' if exceedances == 0 else 'inconclusive' if exceedances == 1 else 'fail'
    return {'status': status, 'exceedances': exceedances, 'threshold_ms': max(thresholds), 'batch_thresholds_ms': thresholds,
            'p95_deltas_ms': deltas, 'noise_p95_ms': max(map(abs, noise))}


def environment(base, inherited=None):
    """Allowlist prevents inherited Python/plugin bindings or credentials leaking."""
    base = Path(base).resolve()
    source = os.environ if inherited is None else inherited
    env = {k: source[k] for k in ('PATH', 'SystemRoot', 'WINDIR', 'LANG', 'LC_ALL', 'LD_LIBRARY_PATH') if k in source}
    for name in ('home', 'data', 'tmp', 'uv-cache'):
        (base / name).mkdir(parents=True, exist_ok=True)
    env.update(HOME=str(base / 'home'), USERPROFILE=str(base / 'home'), PLUGIN_DATA=str(base / 'data'),
               TMPDIR=str(base / 'tmp'), TMP=str(base / 'tmp'), TEMP=str(base / 'tmp'),
               UV_CACHE_DIR=str(base / 'uv-cache'), UV_OFFLINE='1', PYTHONDONTWRITEBYTECODE='1',
               PYTHONUTF8='1', PYTHONIOENCODING='utf-8', PYTHONNOUSERSITE='1')
    return env


def git(repo, *args):
    return subprocess.check_output(['git', '-C', str(repo), *args])


def file_hashes(root):
    root = Path(root)
    return {p.relative_to(root).as_posix(): digest(p.read_bytes()) for p in sorted(root.rglob('*'))
            if p.is_file() and '__pycache__' not in p.parts}


def materialize(repo, ref, target, other_commit=None):
    commit = git(repo, 'rev-parse', '--verify', ref + '^{commit}').decode().strip()
    if commit == other_commit:
        raise ValueError('baseline and candidate must be distinct committed runtimes')
    target = Path(target).resolve()
    target.mkdir(parents=True, exist_ok=False)
    archive = git(repo, 'archive', '--format=tar', commit, '--', PLUGIN, *HELPERS)
    with tarfile.open(fileobj=io.BytesIO(archive)) as stream:
        stream.extractall(target, filter='data')
    for relative in (ENGINE, EXTENSION, LAUNCHER, *HELPERS):
        if not (target / relative).is_file():
            raise ValueError('snapshot missing collaborator: ' + relative)
    return {'root': str(target), 'commit': commit, 'hashes': file_hashes(target), 'archive_sha256': digest(archive)}


def check_snapshot(snapshot):
    if file_hashes(snapshot['root']) != snapshot['hashes']:
        raise ValueError('snapshot code hash mismatch/stale artifact')


def verify_committed_identity(repo, identity):
    archive = git(repo, 'archive', '--format=tar', identity['commit'], '--', PLUGIN, *HELPERS)
    hashes = {}
    with tarfile.open(fileobj=io.BytesIO(archive)) as stream:
        for member in stream.getmembers():
            if member.isfile():
                hashes[member.name] = digest(stream.extractfile(member).read())
    if hashes != identity['hashes'] or digest(archive) != identity['archive_sha256']:
        raise ValueError('code/helper/archive hashes do not belong to committed snapshot')


def verify_provenance(snapshot, info):
    expected = dict(engine=ENGINE, extensions=EXTENSION, seed_helper=HELPERS[0], binding_helper=HELPERS[1])
    if set(info) != {'pid', 'loaded'} or type(info['pid']) is not int or set(info['loaded']) != set(expected):
        raise ValueError('invalid loaded provenance')
    root = Path(snapshot['root']).resolve()
    for name, relative in expected.items():
        value = info['loaded'][name]
        if set(value) != {'path', 'sha256'} or Path(value['path']).resolve() != root / relative or value['sha256'] != snapshot['hashes'][relative]:
            raise ValueError('worker loaded wrong snapshot/helper')


class Worker:
    # Controller IPC only; the inner warm handle_hook_event clock is unchanged.
    REQUEST_TIMEOUT = 120.0
    SHUTDOWN_TIMEOUT = 1.0
    STDERR_LIMIT = 16_384
    RESPONSE_LIMIT = 8_388_608

    def __init__(self, snapshot, directory):
        check_snapshot(snapshot)
        self.snapshot = snapshot
        self.env = environment(directory)
        self.command = [sys.executable, str(Path(__file__).resolve()), '_worker', '--snapshot', snapshot['root']]
        self.stderr_tail = b''
        self.stderr_discarded = 0
        self.stdout_buffer = b''
        self.closed = False
        self.selector = selectors.DefaultSelector()
        self.process = None
        try:
            self.process = subprocess.Popen(self.command, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                            stderr=subprocess.PIPE, env=self.env, bufsize=0)
            for stream in (self.process.stdin, self.process.stdout, self.process.stderr):
                assert stream is not None
                os.set_blocking(stream.fileno(), False)
            for stream in (self.process.stdout, self.process.stderr):
                assert stream is not None
                self.selector.register(stream, selectors.EVENT_READ)
            verify_provenance(snapshot, self.request({'op': 'provenance'}))
        except BaseException:
            self.close(graceful=False)
            raise

    def diagnostics(self):
        prefix = f'[{self.stderr_discarded} stderr bytes omitted; retained tail] ' if self.stderr_discarded else ''
        return prefix + self.stderr_tail.decode('utf-8', errors='replace')

    def _read(self, stream, discard_stdout=False):
        assert self.process is not None
        chunk = os.read(stream.fileno(), 65_536)
        if not chunk:
            self.selector.unregister(stream)
        elif stream is self.process.stderr:
            tail = self.stderr_tail + chunk
            self.stderr_discarded += max(0, len(tail) - self.STDERR_LIMIT)
            self.stderr_tail = tail[-self.STDERR_LIMIT:]
        elif not discard_stdout:
            self.stdout_buffer += chunk
            if len(self.stdout_buffer) > self.RESPONSE_LIMIT:
                raise RuntimeError('worker response exceeds bounded IPC limit')

    def request(self, payload):
        if self.closed: raise RuntimeError('worker already closed: ' + self.diagnostics())
        process = self.process
        assert process is not None and process.stdin is not None
        deadline = time.monotonic() + self.REQUEST_TIMEOUT
        pending = memoryview(encoded(payload) + b'\n')
        try:
            self.selector.register(process.stdin, selectors.EVENT_WRITE)
            while True:
                remaining = deadline - time.monotonic()
                if remaining <= 0: raise RuntimeError('worker request deadline exceeded')
                for key, _ in self.selector.select(remaining):
                    if key.fileobj is process.stdin:
                        pending = pending[os.write(key.fd, pending):]
                        if not pending: self.selector.unregister(process.stdin)
                    else:
                        self._read(key.fileobj)
                if not pending and b'\n' in self.stdout_buffer:
                    line, self.stdout_buffer = self.stdout_buffer.split(b'\n', 1)
                    value = json.loads(line)
                    if type(value) is not dict: raise RuntimeError('invalid worker response object')
                    if 'error' in value: raise RuntimeError(value['error'])
                    return value
                if process.poll() is not None:
                    raise RuntimeError('worker exited before response')
        except BaseException as exc:
            self.close(graceful=False)
            if isinstance(exc, Exception):
                raise RuntimeError(str(exc) + '; stderr: ' + self.diagnostics()) from exc
            raise

    def close(self, graceful=True):
        if self.closed: return
        self.closed = True
        process = self.process
        timed_out = False
        try:
            if process is None: return
            assert process.stdin is not None
            if process.stdin in [key.fileobj for key in self.selector.get_map().values()]:
                self.selector.unregister(process.stdin)
            process.stdin.close()
            if not graceful and process.poll() is None: process.terminate()
            deadline = time.monotonic() + self.SHUTDOWN_TIMEOUT
            while process.poll() is None and time.monotonic() < deadline:
                for key, _ in self.selector.select(min(.05, max(0, deadline - time.monotonic()))):
                    self._read(key.fileobj, discard_stdout=True)
            timed_out = process.poll() is None
            if graceful and timed_out:
                process.terminate()
                deadline = time.monotonic() + self.SHUTDOWN_TIMEOUT
                while process.poll() is None and time.monotonic() < deadline:
                    for key, _ in self.selector.select(min(.05, max(0, deadline - time.monotonic()))):
                        self._read(key.fileobj, discard_stdout=True)
        finally:
            # Even constructor/protocol failures and exceptions during draining own
            # this exact Popen child; never signal unrelated PIDs/process groups.
            try:
                if process is not None:
                    if process.poll() is None: process.kill()
                    process.wait()
                    for stream in (process.stdout, process.stderr):
                        if stream and not stream.closed:
                            os.set_blocking(stream.fileno(), False)
                            drain_deadline = time.monotonic() + self.SHUTDOWN_TIMEOUT
                            while time.monotonic() < drain_deadline:
                                try:
                                    chunk = os.read(stream.fileno(), 65_536)
                                except BlockingIOError:
                                    break
                                if not chunk: break
                                if stream is process.stderr:
                                    tail = self.stderr_tail + chunk
                                    self.stderr_discarded += max(0, len(tail) - self.STDERR_LIMIT)
                                    self.stderr_tail = tail[-self.STDERR_LIMIT:]
            finally:
                if process is not None:
                    for stream in (process.stdin, process.stdout, process.stderr):
                        if stream: stream.close()
                self.selector.close()
        if graceful and process is not None and (timed_out or process.returncode):
            raise RuntimeError(('worker shutdown timeout' if timed_out else 'worker failed') + ': ' + self.diagnostics())
        if graceful and self.stderr_tail:
            raise RuntimeError('worker stderr: ' + self.diagnostics())

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.close(graceful=not args[0])


def normalize(result):
    context = result.get('hookSpecificOutput', {}).get('additionalContext', '')
    return {'sha256': digest(encoded(result)), 'has_output': bool(result),
            'context_characters': len(context), 'selected_ids': re.findall(r'^- \[([^]]+)\]', context, re.M)}


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise ValueError('missing import loader')
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def payload(root, kind, session='steady'):
    value = {'hook_event_name': 'UserPromptSubmit', 'cwd': str(root), 'session_id': session}
    if kind == 'direct': value['prompt'] = 'Update a generated client.'
    elif kind == 'silence': value['prompt'] = 'Discuss the weather.'
    elif kind == 'tool': value.update(hook_event_name='PreToolUse', tool_name='Edit', tool_input={'file_path': str(root / 'clients/generated.json')})
    elif kind in ('startup', 'compact', 'resume'): value.update(hook_event_name='SessionStart', source=kind)
    elif kind == 'end': value['hook_event_name'] = 'SessionEnd'
    else: raise ValueError('unknown event')
    return value


def event_kinds(count):
    if count <= 8:
        return list(SEQUENCE[:count])
    # One continuous session, not startup/reset cycles masquerading as steady state.
    cycle = ('direct', 'silence', 'direct', 'tool', 'compact', 'resume')
    return list(SEQUENCE[:7]) + [cycle[i % len(cycle)] for i in range(count - 8)] + ['end']


def event_metadata(root):
    root = Path(root)
    if not root.is_absolute(): raise ValueError('event root must be absolute')
    kinds = event_kinds(100)
    events = [payload(root, k) for k in kinds]
    cold = [encoded(payload(root, 'direct', f'cold-{n}')).decode() for n in range(20)]
    return {'sequence_sha256': digest(encoded(events)),
            'event_sha256': [digest(encoded(event)) for event in events],
            'direct_sha256': digest(cold[0].encode()),
            'cold_stdin_sha256': [digest(value.encode()) for value in cold],
            'session': 'steady', 'sequence': kinds}


def fixture_binding(fixture, env):
    fixture = Path(fixture).resolve()
    return {'fixture': str(fixture), 'project': str(fixture / 'project'),
            'environment': {key: env[key] for key in ('HOME', 'USERPROFILE', 'PLUGIN_DATA')}}


def validate_binding(value):
    binding = value['binding']
    fixture = Path(binding['fixture'])
    if not fixture.is_absolute() or fixture != fixture.resolve(): raise ValueError('nonabsolute fixture binding')
    expected_env = dict(HOME=str(fixture / 'home'), USERPROFILE=str(fixture / 'home'), PLUGIN_DATA=str(fixture / 'data'))
    if not same_json(binding, fixture_binding(fixture, expected_env)): raise ValueError('fixture/home/data binding mismatch')
    if not same_json(value['event_inputs'], event_metadata(fixture / 'project')): raise ValueError('concrete event hash/sequence mismatch')


def validate_execution(row):
    validate_binding(row)
    execution, binding = row['execution'], row['binding']
    if set(execution) != {'environment', 'request', 'stdin', 'provenance_scope'}:
        raise ValueError('invalid execution binding')
    env = execution['environment']
    if (any(env.get(k) != v for k, v in binding['environment'].items()) or
        any(k in env for k in ('PLUGIN_ROOT', 'CLAUDE_PLUGIN_ROOT', 'CLAUDE_PLUGIN_DATA')) or
        env.get('PYTHONDONTWRITEBYTECODE') != '1' or env.get('UV_OFFLINE') != '1'):
        raise ValueError('execution environment does not match fixture binding')
    root = Path(binding['project'])
    if row['boundary'] == 'warm-engine':
        if not same_json(execution['request'], {'op': 'events', 'count': 100, 'timed': True}) or not same_json(execution['stdin'], []) or execution['provenance_scope'] != 'executing-persistent-worker':
            raise ValueError('warm request binding mismatch')
    else:
        expected = [encoded(payload(root, 'direct', f'cold-{n}')).decode() for n in range(20)]
        if execution['request'] is not None or execution['stdin'] != expected or execution['provenance_scope'] != 'preparing-persistent-worker-not-cold-child':
            raise ValueError('cold stdin/provenance scope mismatch')
        if row['boundary'] == 'cold-python':
            command = row['command']
            if len(command) != 9 or command[5:] != ['--data-dir', env['PLUGIN_DATA'], '--home-dir', env['HOME']]:
                raise ValueError('cold command environment binding mismatch')


class Runtime:
    """Only constructed in a fresh subprocess AFTER isolated environment setup."""
    def __init__(self, snapshot):
        self.snapshot = Path(snapshot).resolve()
        sys.path.insert(0, str(self.snapshot / 'tests/session-learning'))
        self.binding = load(self.snapshot / HELPERS[1], 'run_extension_behavioral')
        self.seed_helper = load(self.snapshot / HELPERS[0], 'benchmark_extension_hooks')
        self.e = self.binding.engine(self.snapshot / SKILL, 'u01_target_engine')
        self.extension = self.e._extensions()
        self.f = None

    def provenance(self):
        modules = dict(engine=self.e, extensions=self.extension, seed_helper=self.seed_helper, binding_helper=self.binding)
        return {'pid': os.getpid(), 'loaded': {key: {'path': str(Path(m.__file__).resolve()), 'sha256': digest(Path(m.__file__).read_bytes())}
                                                for key, m in modules.items()}}

    def prepare(self, base, workload):
        base = Path(base).resolve()
        allowed = Path(os.environ['TMPDIR']).resolve().parent.parent
        if not base.is_relative_to(allowed) or base == allowed:
            raise ValueError('fixture must be a disposable worker-controller child')
        # Only disposable paths supplied by the controller; never live roots.
        base.mkdir(parents=True, exist_ok=False)
        root, home, data = (base / key for key in ('project', 'home', 'data'))
        for path in (root, home, data): path.mkdir()
        os.environ.update(HOME=str(home), USERPROFILE=str(home), PLUGIN_DATA=str(data))
        e = self.e
        if hasattr(e, 'init_user_store'):
            e.init_user_store(root, home_dir=home)
            if not e.user_store_ready(home_dir=home): raise ValueError('real initialization did not publish readiness')
        self.seed_helper.seed(e, root)
        project = root / '.session-learning'
        template = json.loads((project / 'lessons/lesson.source.json').read_text())
        (project / 'lessons/lesson.source.json').unlink()
        spec = WORKLOADS[workload]
        stores = {'project': project, 'local': e.store_path(root, authority='local', home_dir=home)}
        active = ('project', 'local') if spec['layout'] == 'mixed' else (spec['layout'],)
        for authority in active:
            store = stores[authority]
            (store / 'lessons').mkdir(parents=True, exist_ok=True)
            (store / 'evidence').mkdir(exist_ok=True)
            proof = {'schema_version': 2, 'record_type': 'evidence', 'id': 'evidence.source', 'authority': authority,
                     'session_id': 'synthetic-fixture', 'signal': 'explicit_user_correction', 'situation': 'Synthetic fixture.',
                     'attempted_behavior': 'Synthetic operation.', 'feedback': 'Synthetic correction.',
                     'corrected_behavior': 'Synthetic safe operation.', 'outcome': 'Not user evidence.', 'created_at': '2026-10-01T00:00:00Z'}
            (store / 'evidence/evidence.source.json').write_bytes(encoded(proof))
            for i in range(spec['count']):
                record = copy.deepcopy(template)
                record.update(id=f'lesson.benchmark.{i:04d}', authority=authority)
                if authority == 'local':
                    record['scope'] = {'type': 'repository', 'paths': []}
                    record['delivery']['instruction_path'] = None
                if i:
                    record.update(title=f'Unrelated {i}', statement=f'Use unrelated operation {i}.', triggers=[f'unrelated-operation-{i}'])
                    record['scope'] = {'type': 'paths', 'paths': [f'area-{i}/**']}
                (store / 'lessons' / (record['id'] + '.json')).write_bytes(encoded(record))
            e.rebuild_index(root, authority=authority, home_dir=home)
        if 'project' not in active:
            (project / 'retrieval.json').write_bytes(e.render_retrieval_catalog([]))
            (project / 'index.md').unlink(missing_ok=True)
        # Pin Node's configured interpreter to the Python arm, including symlink resolution.
        (project / 'config.json').write_bytes(encoded({'schema_version': 1, 'python_path': str(Path(sys.executable).resolve())}))
        eligible = {}
        for authority in active:
            entries = e._load_retrieval_catalog(stores[authority], authority, report_errors=True)
            if len(entries) != spec['count']: raise ValueError('catalog did not load production serialized fixture')
            eligible[authority] = sum(e._lesson_score(v, text='Update a generated client.', event_paths=[], tool_input=None) >= 25 for v in entries)
            if eligible[authority] < 1: raise ValueError('positive competitor not eligible')
        if spec['mode'] in ('fallback', 'blocked'):
            (stores['local'] / 'retrieval.json').unlink()
        if spec['mode'] == 'blocked':
            (stores['local'] / '.transactions').mkdir(exist_ok=True)
            (stores['local'] / '.transactions/pending').mkdir()
        self.f = dict(root=root, home=home, data=data, stores=stores, active=active,
                      eligible=eligible, settings=e._load_config(root, home), workload=workload)
        self.f['before'] = self.integrity_files()
        return self.metadata()

    def integrity_files(self):
        f = self.f
        result = {'pointer': digest((f['root'] / 'AGENTS.md').read_bytes())}
        for authority, store in f['stores'].items():
            for relative, sha in file_hashes(store).items():
                if relative.startswith('staging/'):
                    continue  # operational activity is explicitly not canonical
                result[authority + '/' + relative] = sha
        return result

    def metadata(self):
        f = self.f
        assert f is not None, 'fixture not prepared'
        # Readiness is an intentional layout difference, excluded only from logical input identity.
        logical = {k: v for k, v in self.integrity_files().items() if k != 'local/ready.json'}
        return {'inputs': logical, 'settings': f['settings'], 'eligible': f['eligible'],
                'binding': fixture_binding(f['root'].parent, os.environ), 'event_inputs': event_metadata(f['root'])}

    def invoke(self, event):
        f = self.f
        return self.e.handle_hook_event(event, host='codex', data_dir=f['data'], home_dir=f['home'])

    def operational_bounded(self):
        # Only bounded engine state, diagnostic tails, activity, launcher cache.
        data = self.f['data']
        files = [p for p in data.rglob('*') if p.is_file()]
        if len(files) > 16 or any(p.is_symlink() for p in data.rglob('*')):
            return False
        total = 0
        for path in files:
            if path.parent != data:
                return False
            name, size = path.name, path.stat().st_size
            total += size
            if name == 'python-launcher.txt':
                if size > 64: return False
                continue
            if re.fullmatch(r'retrieval-[0-9a-f]{16}(?:-previous)?\.jsonl', name):
                if size > 1_000_000: return False
                if any(len(line) + 1 > 8192 for line in path.read_bytes().splitlines()): return False
                try:
                    for line in path.read_text().splitlines(): json.loads(line)
                except ValueError: return False
            elif re.fullmatch(r'(?:state-[0-9a-f]{16}-[0-9a-f]{16}|activity-[0-9a-f]{16}-\d{4}-\d{2}-\d{2})\.json', name):
                if size > 1_048_576: return False
                try: value = json.loads(path.read_bytes())
                except ValueError: return False
                if not isinstance(value, dict): return False
                if name.startswith('state-') and not 0 <= value.get('prompt_sequence', -1) <= 100:
                    return False
            else:
                return False
        return total <= 4_194_304

    def events(self, count, timed=False):
        outputs, samples, actual_event_hashes = [], [], []
        for kind in event_kinds(count):
            event = payload(self.f['root'], kind)
            actual_event_hashes.append(digest(encoded(event)))
            start = time.perf_counter_ns() if timed else None
            result = self.invoke(event)
            if timed: samples.append((time.perf_counter_ns() - start) / 1e6)
            outputs.append(normalize(result))
        value = {**self.metadata(), 'outputs': outputs, 'integrity': self.integrity_files() == self.f['before'] and self.operational_bounded()}
        if count == 100 and actual_event_hashes != value['event_inputs']['event_sha256']:
            raise ValueError('actual warm events differ from concrete binding')
        if timed:
            value.update(samples_ms=samples, summary=summarize(samples), execution={
                'environment': dict(os.environ), 'request': {'op': 'events', 'count': count, 'timed': True},
                'stdin': [], 'provenance_scope': 'executing-persistent-worker'})
        return value

    def probe(self, name):
        f = self.f
        root = f['root']
        if name == 'readiness-unavailable':
            if hasattr(self.e, 'user_store_path'):
                (self.e.user_store_path(home_dir=f['home']) / 'ready.json').unlink()
        elif name in ('A-to-B', 'no-project-store'):
            root = root.parent / 'other-project'
            root.mkdir()
            if name == 'A-to-B':
                (root / '.session-learning').mkdir()
                (root / '.session-learning/config.json').write_bytes(encoded({'schema_version': 1}))
        elif name == 'activity-off':
            (root / '.session-learning/config.json').write_bytes(encoded({'schema_version': 1, 'activity_audit_enabled': False}))
        else: raise ValueError('unknown probe')
        before = self.integrity_files()
        out = normalize(self.invoke(payload(root, 'direct', 'probe-' + name)))
        return {'output': out, 'integrity': self.integrity_files() == before,
                'project_store_created': (root / '.session-learning').exists()}


def worker_main(snapshot):
    sys.dont_write_bytecode = True
    if (os.environ.get('HOME') != os.environ.get('USERPROFILE') or
        any(k in os.environ for k in ('PLUGIN_ROOT', 'CLAUDE_PLUGIN_ROOT', 'CLAUDE_PLUGIN_DATA')) or
        os.environ.get('PYTHONDONTWRITEBYTECODE') != '1' or os.environ.get('UV_OFFLINE') != '1'):
        raise ValueError('worker isolation required before runtime import')
    runtime = Runtime(snapshot)
    for line in sys.stdin:
        try:
            request = json.loads(line)
            if type(request) is not dict or type(request.get('op')) is not str:
                raise ValueError('invalid request object/op')
            op = request['op']
            if op == 'events' and (set(request) - {'op', 'count', 'timed'} or
                    type(request.get('count')) is not int or request['count'] not in (8, 100) or
                    type(request.get('timed', False)) is not bool):
                raise ValueError('invalid events request count/timed flag')
            if op == 'provenance': value = runtime.provenance()
            elif op == 'prepare': value = runtime.prepare(request['base'], request['workload'])
            elif op == 'events': value = runtime.events(request['count'], request.get('timed', False))
            elif op == 'probe': value = runtime.probe(request['name'])
            elif op == 'verify': value = {'integrity': runtime.integrity_files() == runtime.f['before'] and runtime.operational_bounded()}
            else: raise ValueError('unknown worker operation')
            print(json.dumps(value, allow_nan=False), flush=True)
        except Exception as exc:
            print(json.dumps({'error': type(exc).__name__ + ': ' + str(exc)}), flush=True)
            return 1  # Fail closed; no retries after denial/error.
    return 0


def validate_output(output):
    if (set(output) != {'sha256', 'has_output', 'context_characters', 'selected_ids'} or
        not isinstance(output['sha256'], str) or not re.fullmatch('[0-9a-f]{64}', output['sha256']) or
        type(output['has_output']) is not bool or type(output['context_characters']) is not int or
        output['context_characters'] < 0 or not isinstance(output['selected_ids'], list) or
        any(not isinstance(v, str) or not re.fullmatch(r'(project|local):lesson\.benchmark\.[0-9]{4}', v) for v in output['selected_ids'])):
        raise ValueError('invalid normalized output')
    if output['has_output'] != bool(output['selected_ids']) or output['has_output'] != bool(output['context_characters']):
        raise ValueError('delivery/selected ID inconsistency')


def validate_preflight(report):
    if set(report) != {'controls', 'probes', 'provenance'} or len(report['controls']) != len(WORKLOADS):
        raise ValueError('invalid preflight schema')
    if {r['workload'] for r in report['controls']} != set(WORKLOADS):
        raise ValueError('incomplete control matrix')
    for row in report['controls']:
        if set(row) != {'workload', 'baseline', 'candidate'}: raise ValueError('invalid control')
        a, b = row['baseline'], row['candidate']
        if set(a) != {'inputs', 'settings', 'eligible', 'binding', 'event_inputs', 'outputs', 'steady_outputs', 'integrity'} or set(a) != set(b):
            raise ValueError('invalid control fields')
        if not same_json(a, b) or a['integrity'] is not True: raise ValueError('preflight output/input inequality')
        validate_eligible(a['eligible']); validate_eligible(b['eligible'])
        validate_binding(a); validate_binding(b)
        for output in a['outputs']: validate_output(output)
        if len(a['steady_outputs']) != 100: raise ValueError('incomplete steady-session preflight')
        for output in a['steady_outputs']: validate_output(output)
        expected = [False] * 8 if row['workload'] == 'transaction-blocked' else [False, False, True, False, False, True, True, False]
        if [v['has_output'] for v in a['outputs']] != expected or not all(a['eligible'].values()):
            raise ValueError('positive/cooldown/replay control failed')
    if set(report['probes']) != {'readiness-unavailable', 'A-to-B', 'activity-off', 'no-project-store'} or not all(v['passed'] is True for v in report['probes'].values()):
        raise ValueError('correctness probes failed')
    if set(report['provenance']) != {'baseline', 'candidate'}: raise ValueError('invalid preflight provenance')
    if report['provenance']['baseline']['pid'] == report['provenance']['candidate']['pid']:
        raise ValueError('engines must use separate processes')
    for name, probe in report['probes'].items():
        if set(probe) != {'passed', 'baseline', 'candidate'}: raise ValueError('invalid probe schema')
        for arm in ('baseline', 'candidate'):
            value = probe[arm]
            if set(value) != {'output', 'integrity', 'project_store_created'} or value['integrity'] is not True:
                raise ValueError('invalid probe fields/integrity')
            validate_output(value['output'])
            expected = name != 'readiness-unavailable' if arm == 'candidate' else name in ('activity-off', 'readiness-unavailable')
            if value['output']['has_output'] != expected: raise ValueError('probe observation mismatch')
            if type(value['project_store_created']) is not bool: raise ValueError('invalid store flag')
        if name == 'no-project-store' and probe['candidate']['project_store_created']:
            raise ValueError('unexpected project store creation')


def preflight(old, new, base):
    base = Path(base)
    rows, probes, provenance = [], {}, {}
    with Worker(old, base / 'old-worker') as a, Worker(new, base / 'new-worker') as b:
        provenance = {'baseline': a.request({'op': 'provenance'}), 'candidate': b.request({'op': 'provenance'})}
        for workload in WORKLOADS:
            arms = {}
            # Identical absolute project path prevents root lexical-score confounding.
            fixture = base / 'control'
            for name, worker in (('baseline', a), ('candidate', b)):
                worker.request({'op': 'prepare', 'base': str(fixture), 'workload': workload})
                arms[name] = worker.request({'op': 'events', 'count': 8})
                steady = worker.request({'op': 'events', 'count': 100})
                arms[name]['steady_outputs'] = steady['outputs']
                arms[name]['integrity'] &= steady['integrity']
                shutil.rmtree(fixture)
            rows.append({'workload': workload, **arms})
        for probe in ('readiness-unavailable', 'A-to-B', 'activity-off', 'no-project-store'):
            arms = {}
            fixture = base / 'probe'
            for name, worker in (('baseline', a), ('candidate', b)):
                worker.request({'op': 'prepare', 'base': str(fixture), 'workload': 'local-small'})
                arms[name] = worker.request({'op': 'probe', 'name': probe})
                shutil.rmtree(fixture)
            expected_candidate = probe != 'readiness-unavailable'
            expected_baseline = probe in ('activity-off', 'readiness-unavailable')
            passed = (arms['candidate']['output']['has_output'] == expected_candidate and
                      arms['baseline']['output']['has_output'] == expected_baseline and
                      all(v['integrity'] for v in arms.values()) and
                      (probe != 'no-project-store' or not arms['candidate']['project_store_created']))
            probes[probe] = {'passed': passed, **arms}
    report = {'controls': rows, 'probes': probes, 'provenance': provenance}
    validate_preflight(report)
    return report


def design(*, batches=5, events=100, cold=20):
    if type(batches) is not int or batches not in (5, 10) or type(events) is not int or events != 100 or type(cold) is not int or cold != 20:
        raise ValueError('acceptance design is fixed at 5 (or one 10) batches, 100 events, 20 cold')
    return {'batches': batches, 'events': events, 'cold': cold, 'workloads': WORKLOADS, 'boundaries': list(BOUNDARIES),
            'samples_per_phase': len(WORKLOADS) * 2 * (batches * events + 2 * cold), 'policy': POLICY}


def code_identity(snapshot):
    return {k: snapshot[k] for k in ('commit', 'hashes', 'archive_sha256')}


def compatibility(report):
    return {'runner_sha256': report['runner_sha256'], 'baseline': report['snapshots']['baseline'],
            'candidate': report['snapshots']['candidate'], 'environment': report['environment'],
            'workloads': WORKLOADS, 'policy': POLICY}


def check_noise_compatibility(report, noise):
    age = report['timeline']['started_unix_ns'] - noise['timeline']['completed_unix_ns']
    if noise['mode'] != 'noise' or compatibility(noise) != compatibility(report) or not 0 <= age < 86_400_000_000_000:
        raise ValueError('stale/incompatible/future noise; require preceding matching artifact within 24 hours')


def cold_command(snapshot, fixture, boundary):
    root = Path(snapshot['root'])
    if boundary == 'cold-node':
        return ['node', str(root / LAUNCHER), '--host', 'codex']
    return [sys.executable, str(root / ENGINE), 'hook', '--host', 'codex', '--data-dir', str(fixture / 'data'), '--home-dir', str(fixture / 'home')]


def collect(old, new, base, phase, proof, batches=5, start_batch=0, include_cold=True):
    """Called only after untimed paired preflight and explicit collection opt-in."""
    base = Path(base)
    validate_preflight(proof)
    frozen = {r['workload']: r['baseline'] for r in proof['controls']}
    rows = []
    with Worker(old, base / 'A-worker') as a, Worker(new, base / 'B-worker') as b:
        workers, snapshots = {'A': a, 'B': b}, {'A': old, 'B': new}
        for workload in WORKLOADS:
            for batch in range(start_batch, batches):
                for arm in (('A', 'B') if batch % 2 == 0 else ('B', 'A')):
                    fixture = base / 'fixture'
                    worker = workers[arm]
                    worker.request({'op': 'prepare', 'base': str(fixture), 'workload': workload})
                    # Imports already persistent; prime on a separate session then discard operational state via re-prepare.
                    worker.request({'op': 'events', 'count': 8})
                    shutil.rmtree(fixture)
                    worker.request({'op': 'prepare', 'base': str(fixture), 'workload': workload})
                    value = worker.request({'op': 'events', 'count': 100, 'timed': True})
                    if value['integrity'] is not True or value['outputs'] != frozen[workload]['steady_outputs'] or any(value[k] != frozen[workload][k] for k in ('inputs', 'settings', 'eligible')):
                        raise ValueError('warm fixture/output changed; stop collection')
                    rows.append({'phase': phase, 'workload': workload, 'boundary': 'warm-engine', 'batch': batch, 'arm': arm,
                                 'command': worker.command, 'provenance': worker.request({'op': 'provenance'}), **value})
                    shutil.rmtree(fixture)
            if not include_cold: continue
            for boundary in ('cold-python', 'cold-node'):
                values = {arm: {'samples_ms': [], 'outputs': [], 'execution': {
                    'environment': None, 'request': None, 'stdin': [],
                    'provenance_scope': 'preparing-persistent-worker-not-cold-child'}} for arm in ('A', 'B')}
                for number in range(20):
                    for arm in (('A', 'B') if number % 2 == 0 else ('B', 'A')):
                        fixture = base / 'fixture'
                        worker = workers[arm]
                        meta = worker.request({'op': 'prepare', 'base': str(fixture), 'workload': workload})
                        env = environment(base / ('cold-env-' + arm))
                        env.update(HOME=str(fixture / 'home'), USERPROFILE=str(fixture / 'home'), PLUGIN_DATA=str(fixture / 'data'))
                        command = cold_command(snapshots[arm], fixture, boundary)
                        event = encoded(payload(fixture / 'project', 'direct', f'cold-{number}')).decode()
                        execution = values[arm]['execution']
                        if execution['environment'] is not None and execution['environment'] != env:
                            raise ValueError('cold execution environment changed within block')
                        execution['environment'] = dict(env)
                        execution['stdin'].append(event)
                        if digest(event.encode()) != meta['event_inputs']['cold_stdin_sha256'][number]:
                            raise ValueError('actual cold stdin differs from concrete event binding')
                        start = time.perf_counter_ns()
                        result = subprocess.run(command, input=event, text=True, capture_output=True, env=env, timeout=5, check=True)
                        elapsed = (time.perf_counter_ns() - start) / 1e6
                        if result.stderr: raise ValueError('cold process stderr: ' + result.stderr)
                        values[arm]['samples_ms'].append(elapsed)
                        output = normalize(json.loads(result.stdout or '{}'))
                        if output != frozen[workload]['outputs'][2] or any(meta[k] != frozen[workload][k] for k in ('inputs', 'settings', 'eligible')):
                            raise ValueError('cold fixture/output changed; stop collection')
                        values[arm]['outputs'].append(output)
                        intact = worker.request({'op': 'verify'})['integrity']
                        if not intact: raise ValueError('cold canonical/derived mutation')
                        values[arm].update(meta, integrity=intact, command=command, provenance=worker.request({'op': 'provenance'}))
                        shutil.rmtree(fixture)
                for arm in ('A', 'B'):
                    value = values[arm]
                    rows.append({'phase': phase, 'workload': workload, 'boundary': boundary, 'batch': 0, 'arm': arm,
                                 **value, 'summary': summarize(value['samples_ms'])})
        for snap in (old, new): check_snapshot(snap)
    validate_rows(rows, phase, batches, start_batch=start_batch, include_cold=include_cold)
    return rows


def validate_rows(rows, phase, batches, *, start_batch=0, include_cold=True):
    expected = {(workload, boundary, batch, arm) for workload in WORKLOADS for boundary in BOUNDARIES
                for batch in (range(start_batch, batches) if boundary == 'warm-engine' else ([0] if include_cold else [])) for arm in ('A', 'B')}
    seen, pairs = set(), {}
    fields = {'phase', 'workload', 'boundary', 'batch', 'arm', 'command', 'provenance', 'inputs', 'settings', 'eligible', 'binding', 'event_inputs', 'execution', 'outputs', 'integrity', 'samples_ms', 'summary'}
    for row in rows:
        if set(row) != fields or row['phase'] != phase: raise ValueError('invalid batch schema/phase')
        if type(row['batch']) is not int: raise ValueError('batch must be an exact integer')
        key = (row['workload'], row['boundary'], row['batch'], row['arm'])
        if key not in expected or key in seen: raise ValueError('unexpected/duplicate batch')
        seen.add(key)
        validate_execution(row)
        count = 100 if row['boundary'] == 'warm-engine' else 20
        if len(row['samples_ms']) != count or len(row['outputs']) != count or not same_json(row['summary'], summarize(row['samples_ms']), numbers=True):
            raise ValueError('sample count/finite/summary mismatch')
        validate_eligible(row['eligible'])
        if row['integrity'] is not True or not row['inputs'] or not all(row['eligible'].values()):
            raise ValueError('input integrity/eligibility failed')
        for output in row['outputs']:
            validate_output(output)
        pattern = [False] * 8 if row['workload'] == 'transaction-blocked' else [False, False, True, False, False, True, True, False]
        observed = [v['has_output'] for v in row['outputs']]
        if (row['boundary'] == 'warm-engine' and (observed[:7] != pattern[:7] or observed[-1] or
            (row['workload'] == 'transaction-blocked' and any(observed)))) or (row['boundary'] != 'warm-engine' and observed != [pattern[2]] * count):
            raise ValueError('positive/cooldown/replay measured control failed')
        comparable = {k: row[k] for k in ('inputs', 'settings', 'eligible', 'binding', 'event_inputs', 'outputs')}
        pair = key[:3]
        if pair in pairs and not same_json(pairs[pair], comparable): raise ValueError('paired output/input inequality')
        pairs[pair] = comparable
    if seen != expected: raise ValueError('incomplete batch matrix')


def paired_statistics(rows):
    pairs = {}
    for row in rows:
        pairs.setdefault((row['workload'], row['boundary'], row['batch']), {})[row['arm']] = row['summary']
    return [{'workload': key[0], 'boundary': key[1], 'batch': key[2],
             'median_delta_ms': arms['B']['median_ms'] - arms['A']['median_ms'],
             'p95_delta_ms': arms['B']['p95_ms'] - arms['A']['p95_ms']}
            for key, arms in sorted(pairs.items())]


def decisions(rows, noise_rows):
    result = []
    for workload in WORKLOADS:
        for boundary in BOUNDARIES:
            selected = [r for r in rows if r['workload'] == workload and r['boundary'] == boundary]
            baseline = [r['summary']['p95_ms'] for r in sorted(selected, key=lambda r: r['batch']) if r['arm'] == 'A']
            candidate = [r['summary']['p95_ms'] for r in sorted(selected, key=lambda r: r['batch']) if r['arm'] == 'B']
            noise = [r['p95_delta_ms'] for r in paired_statistics(noise_rows) if r['workload'] == workload and r['boundary'] == boundary]
            decision = gate(baseline, candidate, noise)
            if boundary != 'warm-engine':
                decision['status'] = 'inconclusive' if decision['exceedances'] else 'within-tolerance-screen'
            result.append({'workload': workload, 'boundary': boundary, **decision, 'acceptance_gate': boundary == 'warm-engine',
                           'tail_confidence': 'batch repeatability, not pooled confidence' if boundary == 'warm-engine' else '20-launch descriptive p95 only'})
    return result


def overall_status(decision_rows):
    if any(d['status'] == 'fail' for d in decision_rows): return 'fail'
    if any(d['status'] == 'inconclusive' for d in decision_rows): return 'inconclusive'
    return 'pass-with-descriptive-cold-screen'


def extension_allowed(report):
    warm = [d for d in report['decisions'] if d['boundary'] == 'warm-engine']
    return (report['design']['batches'] == 5 and not any(d['status'] == 'fail' for d in warm)
            and any(d['status'] == 'inconclusive' for d in warm))


def validate_report(report, noise=None, prior=None):
    try:
        _validate_report(report, noise, prior)
    except (KeyError, TypeError, AttributeError, IndexError) as exc:
        raise ValueError('malformed report') from exc


def _validate_report(report, noise=None, prior=None):
    fields = {'schema_version', 'mode', 'runner_sha256', 'snapshots', 'environment', 'command', 'design', 'preflight',
              'rows', 'paired_statistics', 'noise_sha256', 'decisions', 'retained_prefix_sha256', 'integrity', 'timeline'}
    if set(report) != fields or type(report['schema_version']) is not int or report['schema_version'] != 1 or report['mode'] not in ('preflight', 'noise', 'run'):
        raise ValueError('invalid exact report schema')
    if any(type(report[key]) is not list for key in ('rows', 'paired_statistics', 'decisions')):
        raise ValueError('report row/statistic/decision arrays must be exact lists')
    if report['runner_sha256'] != digest(Path(__file__).read_bytes()): raise ValueError('runner hash mismatch/stale artifact')
    env_keys = {'python', 'executable_sha256', 'node', 'node_sha256', 'platform', 'sanitized', 'path_policy', 'path_sha256'}
    if set(report['environment']) != env_keys:
        raise ValueError('invalid environment schema')
    for key in ('executable_sha256', 'node_sha256', 'path_sha256'):
        if not re.fullmatch('[0-9a-f]{64}', report['environment'][key]): raise ValueError('invalid executable/environment hash')
    allowed_env = {'SystemRoot', 'WINDIR', 'LANG', 'LC_ALL', 'LD_LIBRARY_PATH', 'UV_OFFLINE', 'PYTHONDONTWRITEBYTECODE', 'PYTHONUTF8', 'PYTHONIOENCODING', 'PYTHONNOUSERSITE'}
    sanitized = report['environment']['sanitized']
    if set(sanitized) - allowed_env or any(not isinstance(v, str) for v in sanitized.values()) or any(sanitized.get(k) != v for k, v in dict(UV_OFFLINE='1', PYTHONDONTWRITEBYTECODE='1', PYTHONUTF8='1', PYTHONIOENCODING='utf-8', PYTHONNOUSERSITE='1').items()):
        raise ValueError('invalid sanitized environment')
    command = report['command']
    if (not isinstance(command, list) or len(command) < 9 or not all(isinstance(v, str) for v in command) or
        command[1:3] != [str(Path(__file__).resolve()), report['mode']]):
        raise ValueError('invalid command')
    for flag in ('--candidate-ref', '--work-dir', '--output'):
        if command.count(flag) != 1 or command.index(flag) + 1 >= len(command): raise ValueError('invalid command flag')
    if command[command.index('--candidate-ref') + 1] != report['snapshots']['candidate']['commit']:
        raise ValueError('command must pin full candidate commit')
    if set(report['snapshots']) != {'baseline', 'candidate'}: raise ValueError('invalid snapshots')
    old, new = (report['snapshots'][k] for k in ('baseline', 'candidate'))
    if old['commit'] != BASELINE or old['commit'] == new['commit'] or old['hashes'][ENGINE] == new['hashes'][ENGINE]:
        raise ValueError('same-code fake baseline or wrong baseline')
    for snap in (old, new):
        if set(snap) != {'commit', 'hashes', 'archive_sha256'} or not re.fullmatch('[0-9a-f]{40}', snap['commit']):
            raise ValueError('invalid snapshot identity')
        verify_committed_identity(REPO, snap)
    if set(report['timeline']) != {'started_unix_ns', 'completed_unix_ns'} or any(type(v) is not int or v < 0 for v in report['timeline'].values()) or report['timeline']['completed_unix_ns'] < report['timeline']['started_unix_ns']:
        raise ValueError('invalid timeline')
    if not same_json(report['design'], design(batches=report['design']['batches'])): raise ValueError('design mismatch')
    validate_preflight(report['preflight'])
    if not same_json(report['integrity'], {'snapshots_unchanged': True}): raise ValueError('failed integrity')
    for name in ('baseline', 'candidate'):
        # Verify loaded locations as well as hashes without requiring retained temp snapshot paths.
        info = report['preflight']['provenance'][name]
        engine_path = Path(info['loaded']['engine']['path'])
        root = engine_path.parents[len(Path(ENGINE).parts) - 1]
        verify_provenance({'root': str(root), **report['snapshots'][name]}, info)
    if report['mode'] == 'preflight':
        if report['rows'] or report['paired_statistics'] or report['decisions'] or report['noise_sha256'] is not None:
            raise ValueError('untimed report has timing data')
    else:
        validate_rows(report['rows'], report['mode'], report['design']['batches'])
        if not same_json(report['paired_statistics'], paired_statistics(report['rows']), numbers=True): raise ValueError('paired subtraction mismatch')
        for row in report['rows']:
            name = 'baseline' if row['arm'] == 'A' or report['mode'] == 'noise' else 'candidate'
            control = next(r for r in report['preflight']['controls'] if r['workload'] == row['workload'])['baseline']
            expected_outputs = control['steady_outputs'] if row['boundary'] == 'warm-engine' else [control['outputs'][2]] * 20
            if not same_json(row['outputs'], expected_outputs) or any(not same_json(row[k], control[k]) for k in ('inputs', 'settings', 'eligible')):
                raise ValueError('timed inputs/output differ from frozen untimed preflight')
            info = row['provenance']
            root = Path(info['loaded']['engine']['path']).parents[len(Path(ENGINE).parts) - 1]
            verify_provenance({'root': str(root), **report['snapshots'][name]}, info)
            command = row['command']
            if row['boundary'] == 'warm-engine':
                expected_command = [report['command'][0], str(Path(__file__).resolve()), '_worker', '--snapshot', str(root)]
            elif row['boundary'] == 'cold-node':
                expected_command = cold_command({'root': str(root)}, Path('.'), 'cold-node')
            else:
                if not isinstance(command, list) or len(command) != 9 or not Path(command[6]).is_absolute():
                    raise ValueError('invalid cold command')
                expected_command = cold_command({'root': str(root)}, Path(row['binding']['fixture']), 'cold-python')
                expected_command[0] = report['command'][0]
            if command != expected_command:
                raise ValueError('command does not execute the proven target entry')
        if report['mode'] == 'run':
            if noise is None: raise ValueError('noise artifact required')
            validate_report(noise)
            check_noise_compatibility(report, noise)
            if digest(encoded(noise)) != report['noise_sha256']:
                raise ValueError('noise hash/workload/code/environment mismatch')
            if not same_json(report['decisions'], decisions(report['rows'], noise['rows']), numbers=True): raise ValueError('decision mismatch')
        elif report['decisions'] or report['noise_sha256'] is not None:
            raise ValueError('noise artifact cannot claim candidate acceptance')
    if report['design']['batches'] == 10:
        if prior is None: raise ValueError('retained initial artifact required for extension validation')
        validate_report(prior, noise)
        retained = [r for r in report['rows'] if r['boundary'] != 'warm-engine' or r['batch'] < 5]
        if (report['mode'] != 'run' or not extension_allowed(prior) or compatibility(prior) != compatibility(report) or
            report['retained_prefix_sha256'] != digest(encoded(prior)) or not same_json(retained, prior['rows'])):
            raise ValueError('extension did not retain exact initial rows')
    elif report['retained_prefix_sha256'] is not None:
        raise ValueError('unexpected retained prefix')


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode', choices=('preflight', 'noise', 'run', '_worker'))
    parser.add_argument('--snapshot')
    parser.add_argument('--candidate-ref', help='required exact locally committed target (not working tree)')
    parser.add_argument('--work-dir', type=Path)
    parser.add_argument('--output', type=Path)
    parser.add_argument('--noise', type=Path)
    parser.add_argument('--extend-report', type=Path)
    parser.add_argument('--allow-collection', action='store_true', help='explicit post-review permission; never needed for preflight')
    args = parser.parse_args(argv)
    if args.mode == '_worker': return worker_main(args.snapshot)
    if not args.candidate_ref or not args.work_dir or not args.output: parser.error('candidate-ref, work-dir and output required')
    scratch = Path(os.environ.get('TMPDIR', '/nonexistent')).resolve()
    work = args.work_dir.resolve()
    if not any(work.is_relative_to(root) for root in (scratch, REPO / 'temp_linux_live_fixture')):
        parser.error('work-dir must be under configured scratch or ignored fixture area')
    if work.exists() or args.output.exists(): parser.error('retain artifacts: work-dir/output must not exist')
    if args.mode != 'preflight' and not args.allow_collection: parser.error('timing disabled until explicit --allow-collection after review')
    if args.mode == 'run' and not args.noise: parser.error('fresh preceding noise artifact required')
    if args.mode != 'run' and (args.noise or args.extend_report): parser.error('noise/extend-report are run-only')
    work.mkdir(parents=True)
    started_unix_ns = time.time_ns()
    old = materialize(REPO, BASELINE, work / 'baseline')
    new = materialize(REPO, args.candidate_ref, work / 'candidate', other_commit=old['commit'])
    # Reject different commits with byte-identical runtime engine rather than fake current/current.
    if old['hashes'][ENGINE] == new['hashes'][ENGINE]: raise ValueError('candidate engine equals baseline')
    proof = preflight(old, new, work / 'preflight')
    report = {'schema_version': 1, 'mode': args.mode, 'runner_sha256': digest(Path(__file__).read_bytes()),
              'snapshots': {'baseline': code_identity(old), 'candidate': code_identity(new)},
              'environment': {'python': sys.version, 'executable_sha256': digest(Path(sys.executable).read_bytes()),
                              'node': subprocess.check_output(['node', '--version'], text=True).strip(),
                              'node_sha256': digest(Path(shutil.which('node')).read_bytes()), 'platform': platform.platform(),
                              'path_sha256': digest(os.environ.get('PATH', '').encode()),
                              'sanitized': {k: v for k, v in environment(work / 'env').items() if k not in ('PATH', 'HOME', 'USERPROFILE', 'PLUGIN_DATA', 'TMPDIR', 'TMP', 'TEMP', 'UV_CACHE_DIR')},
                              'path_policy': 'disposable HOME=USERPROFILE, explicit PLUGIN_DATA, ROOT bindings absent; bytecode off; offline uv cache and TMPDIR'},
              'command': [sys.executable, str(Path(__file__).resolve()), *(sys.argv[1:] if argv is None else argv)],
              'design': design(), 'preflight': proof, 'rows': [], 'paired_statistics': [], 'noise_sha256': None,
              'decisions': [], 'retained_prefix_sha256': None, 'integrity': {'snapshots_unchanged': True},
              'timeline': {'started_unix_ns': started_unix_ns, 'completed_unix_ns': started_unix_ns}}
    # Persist a reproducible commit, never a moving HEAD/branch alias.
    report['command'][report['command'].index('--candidate-ref') + 1] = new['commit']
    noise, prior = None, None
    if args.mode == 'run':
        noise = json.loads(args.noise.read_text())
        validate_report(noise)
        check_noise_compatibility(report, noise)
        report['noise_sha256'] = digest(encoded(noise))
        if args.extend_report:
            prior = json.loads(args.extend_report.read_text())
            validate_report(prior, noise)
            if compatibility(prior) != compatibility(report) or not extension_allowed(prior):
                raise ValueError('one extension only after inconclusive nonfailed initial result')
            report['design'] = design(batches=10)
            report['retained_prefix_sha256'] = digest(encoded(prior))
    if args.mode != 'preflight':
        report['rows'] = (prior['rows'] if prior else []) + collect(old, old if args.mode == 'noise' else new,
                         work / 'collection', args.mode, proof, batches=report['design']['batches'],
                         start_batch=5 if prior else 0, include_cold=not bool(prior))
        report['paired_statistics'] = paired_statistics(report['rows'])
        if noise: report['decisions'] = decisions(report['rows'], noise['rows'])
    for snap in (old, new): check_snapshot(snap)
    report['timeline']['completed_unix_ns'] = time.time_ns()
    validate_report(report, noise, prior)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open('x') as stream: stream.write(json.dumps(report, allow_nan=False, indent=2) + '\n')
    print(json.dumps({'mode': args.mode, 'controls': len(proof['controls']), 'rows': len(report['rows']),
                      'acceptance': overall_status(report['decisions']) if args.mode == 'run' else 'not collected'}))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
