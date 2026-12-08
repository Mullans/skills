"""Development runner contracts; functional clocks are NOT acceptance samples."""
import copy
import importlib.util
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest import mock
import time


class WorkerLifecycleTests(unittest.TestCase):
    """Real disposable children; watchdogs bound even the pre-fix RED run."""
    @classmethod
    def setUpClass(cls):
        spec = importlib.util.spec_from_file_location('u01_worker_quality', TOOL)
        assert spec is not None and spec.loader is not None
        cls.b = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cls.b)

    def exercise(self, body, check):
        b = self.b
        with tempfile.TemporaryDirectory(dir=os.environ['TMPDIR']) as directory:
            root = Path(directory)
            script = root / 'child.py'
            script.write_text('import sys, os, signal, time, json\nsignal.alarm(2)\n' + body)
            children = []
            real_popen = subprocess.Popen
            def spawn(command, **kwargs):
                process = real_popen([sys.executable, '-B', str(script)], **kwargs)
                children.append(process)
                return process
            with mock.patch.object(b, 'check_snapshot'), mock.patch.object(b, 'verify_provenance', side_effect=check.get('provenance_error')), \
                 mock.patch.object(b.subprocess, 'Popen', side_effect=spawn), \
                 mock.patch.object(b.Worker, 'REQUEST_TIMEOUT', .15, create=True), \
                 mock.patch.object(b.Worker, 'SHUTDOWN_TIMEOUT', .15, create=True):
                try:
                    check['run'](lambda: b.Worker({'root': str(root)}, root / 'env'), children)
                finally:
                    # Test-owned fallback only; assertions below precede this cleanup.
                    for child in children:
                        if child.poll() is None: child.kill()
                        child.wait(timeout=3)
                        for stream in (child.stdin, child.stdout, child.stderr):
                            if stream and not stream.closed: stream.close()

    def assert_reaped(self, children):
        self.assertEqual(len(children), 1)
        self.assertIsNotNone(children[0].returncode)
        with self.assertRaises(ChildProcessError):
            os.waitpid(children[0].pid, os.WNOHANG)

    def test_stalled_request_is_deadline_bounded_and_reaped(self):
        def run(factory, children):
            start = time.monotonic()
            with self.assertRaisesRegex(RuntimeError, 'deadline|timeout'):
                factory()
            self.assertLess(time.monotonic() - start, 1.2)
            self.assert_reaped(children)
        self.exercise('sys.stdin.readline()\ntime.sleep(10)\n', {'run': run})

    def test_failed_provenance_initialization_reaps_child(self):
        def run(factory, children):
            with self.assertRaisesRegex(ValueError, 'bad provenance'):
                factory()
            self.assert_reaped(children)
        self.exercise("sys.stdin.readline()\nprint('{}', flush=True)\ntime.sleep(10)\n",
                      {'run': run, 'provenance_error': ValueError('bad provenance')})

    def test_stalled_request_after_initialization_reaps_before_context_exit(self):
        def run(factory, children):
            with factory() as worker:
                with self.assertRaisesRegex(RuntimeError, 'deadline'):
                    worker.request({'op': 'stall'})
                self.assert_reaped(children)
        self.exercise("sys.stdin.readline()\nprint('{}', flush=True)\nsys.stdin.readline()\ntime.sleep(10)\n", {'run': run})

    def test_stderr_pressure_is_drained_with_bounded_diagnostic_tail(self):
        def run(factory, children):
            with self.assertRaisesRegex(RuntimeError, 'stderr.*omitted.*diagnostic-end'):
                with factory() as worker:
                    self.assertEqual(worker.request({'op': 'test'}), {'ok': True})
                    self.assertLessEqual(len(worker.stderr_tail), worker.STDERR_LIMIT)
                    self.assertGreater(worker.stderr_discarded, 0)
                    self.assertIn('diagnostic-end', worker.diagnostics())
                    self.assertIn('omitted', worker.diagnostics())
            self.assert_reaped(children)
        self.exercise("sys.stdin.readline()\nsys.stderr.write('x' * 262144 + 'diagnostic-end'); sys.stderr.flush()\nprint('{}', flush=True)\nsys.stdin.readline()\nprint('{\"ok\": true}', flush=True)\nfor line in sys.stdin: pass\n", {'run': run})

    def test_stalled_stdin_write_is_deadline_bounded_and_reaped(self):
        def run(factory, children):
            with factory() as worker:
                with self.assertRaisesRegex(RuntimeError, 'deadline'):
                    worker.request({'op': 'stall', 'large': 'x' * 1_048_576})
                self.assert_reaped(children)
        self.exercise("sys.stdin.readline()\nprint('{}', flush=True)\ntime.sleep(10)\n", {'run': run})

    def test_shutdown_timeout_kills_and_reaps_owned_child(self):
        def run(factory, children):
            worker = factory()
            start = time.monotonic()
            with self.assertRaisesRegex(RuntimeError, 'shutdown|timeout'):
                with worker: pass
            self.assertLess(time.monotonic() - start, 1.2)
            self.assert_reaped(children)
        self.exercise("signal.signal(signal.SIGTERM, signal.SIG_IGN)\nsys.stdin.readline()\nprint('{}', flush=True)\nfor line in sys.stdin: pass\ntime.sleep(10)\n", {'run': run})

REPO = Path(__file__).resolve().parents[2]
TOOL = REPO / 'tools/session-learning/benchmark_user_store.py'
BASE = '84ecd483fac30e8204264d4e73fb2f6f404a29f5'
CANDIDATE = '04799bee95ec8adcbf257e813a0250e5df90b709'


class UserStoreBenchmarkTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        assert TOOL.is_file(), 'U01 real paired runner not implemented'
        spec = importlib.util.spec_from_file_location('u01_benchmark', TOOL)
        cls.b = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cls.b)
        cls.tmp = tempfile.TemporaryDirectory(dir=os.environ['TMPDIR'])
        cls.addClassCleanup(cls.tmp.cleanup)
        cls.root = Path(cls.tmp.name)
        cls.old = cls.b.materialize(REPO, BASE, cls.root / 'old')
        cls.new = cls.b.materialize(REPO, CANDIDATE, cls.root / 'new')
        cls.cli_output = cls.root / 'cli-report.json'
        command = [sys.executable, str(TOOL), 'preflight', '--candidate-ref', CANDIDATE,
                   '--work-dir', str(cls.root / 'cli-env/tmp/cli'), '--output', str(cls.cli_output)]
        cls.cli_result = subprocess.run(command, capture_output=True, text=True,
                                      env=cls.b.environment(cls.root / 'cli-env'), timeout=120)
        assert cls.cli_result.returncode == 0, cls.cli_result.stderr
        cls.report = json.loads(cls.cli_output.read_text())

    def test_statistics_and_predeclared_gate(self):
        b = self.b
        self.assertEqual(b.summarize(list(range(1, 101)))['p95_ms'], 95)
        self.assertEqual(b.summarize([1, 3])['median_ms'], 2)
        for value in ([], [True], [math.nan], [math.inf], [-1], ['1']):
            with self.subTest(value=value), self.assertRaises(ValueError):
                b.summarize(value)
        self.assertEqual(b.gate([20] * 5, [20.5] * 5, [0.1, -0.4])['status'], 'pass')
        self.assertEqual(b.gate([20] * 5, [20.9] * 5, [0.1])['status'], 'pass')
        self.assertEqual(b.gate([20] * 5, [21.1, 20, 20, 20, 20], [0.1])['status'], 'inconclusive')
        self.assertEqual(b.gate([20] * 5, [21.1, 21.1, 20, 20, 20], [0.1])['status'], 'fail')
        self.assertEqual(b.gate([20] * 5, [21] * 5, [0.1])['status'], 'pass')
        self.assertEqual(b.gate([20] * 5, [21.1] * 5, [0.1])['status'], 'fail')
        self.assertEqual(b.gate([100] * 5, [101] * 5, [-6])['threshold_ms'], 6)

    def test_environment_scrubs_all_plugin_bindings_before_import(self):
        before = dict(os.environ, HOME='/DO-NOT-READ', USERPROFILE='/DO-NOT-READ',
                      PLUGIN_ROOT='bad', CLAUDE_PLUGIN_ROOT='bad', PLUGIN_DATA='bad', CLAUDE_PLUGIN_DATA='bad')
        env = self.b.environment(self.root / 'env', before)
        for key in ('PLUGIN_ROOT', 'CLAUDE_PLUGIN_ROOT', 'CLAUDE_PLUGIN_DATA'):
            self.assertNotIn(key, env)
        self.assertNotEqual(env['HOME'], before['HOME'])
        self.assertEqual(env['HOME'], env['USERPROFILE'])
        self.assertEqual(env['UV_OFFLINE'], '1')
        self.assertEqual(env['PYTHONDONTWRITEBYTECODE'], '1')
        self.assertTrue(Path(env['TMPDIR']).is_relative_to(self.root))

    def test_real_snapshots_full_layout_and_worker_provenance(self):
        b = self.b
        self.assertNotEqual(self.old['hashes'], self.new['hashes'])
        for snap in (self.old, self.new):
            self.assertTrue((Path(snap['root']) / b.LAUNCHER).is_file())
            with b.Worker(snap, self.root / ('prov-' + snap['commit'][:8])) as worker:
                info = worker.request({'op': 'provenance'})
                b.verify_provenance(snap, info)
                self.assertNotEqual(info['pid'], os.getpid())
                self.assertEqual(set(info['loaded']), {'engine', 'extensions', 'seed_helper', 'binding_helper'})
                for entry in info['loaded'].values():
                    self.assertTrue(Path(entry['path']).is_relative_to(Path(snap['root'])))
                bad = copy.deepcopy(info)
                bad['loaded']['extensions']['sha256'] = '0' * 64
                with self.assertRaises(ValueError):
                    b.verify_provenance(snap, bad)
        with self.assertRaises(ValueError):
            b.materialize(REPO, CANDIDATE, self.root / 'same', other_commit=CANDIDATE)

    def test_untimed_preflight_positive_controls_and_intentional_probes(self):
        report = copy.deepcopy(self.report['preflight'])
        self.b.validate_preflight(report)
        self.assertEqual(len(report['controls']), len(self.b.WORKLOADS))
        for row in report['controls']:
            self.assertEqual(row['baseline']['inputs'], row['candidate']['inputs'])
            self.assertEqual(row['baseline']['outputs'], row['candidate']['outputs'])
            self.assertTrue(row['baseline']['integrity'])
            self.assertTrue(row['candidate']['integrity'])
            if row['workload'] != 'transaction-blocked':
                self.assertEqual([v['has_output'] for v in row['candidate']['outputs']],
                                 [False, False, True, False, False, True, True, False])
                self.assertTrue(row['candidate']['eligible'])
        self.assertEqual(set(report['probes']), {'readiness-unavailable', 'A-to-B', 'activity-off', 'no-project-store'})
        self.assertTrue(all(v['passed'] for v in report['probes'].values()))
        bad = copy.deepcopy(report)
        bad['controls'][0]['candidate']['outputs'][2]['sha256'] = '0' * 64
        with self.assertRaises(ValueError):
            self.b.validate_preflight(bad)

    def test_raw_cli_preflight_and_stale_snapshot_rejection(self):
        self.assertEqual(self.cli_result.returncode, 0, self.cli_result.stderr)
        report = self.report
        self.b.validate_preflight(report['preflight'])
        self.assertEqual(report['mode'], 'preflight')
        self.assertNotIn('samples_ms', self.cli_output.read_text())
        self.assertEqual(report['snapshots']['candidate']['commit'], CANDIDATE)
        altered = self.root / 'new' / self.b.ENGINE
        original = altered.read_bytes()
        try:
            altered.write_bytes(original + b'\n# stale\n')
            with self.assertRaises(ValueError):
                self.b.check_snapshot(self.new)
        finally:
            altered.write_bytes(original)

    def test_actual_python_and_node_entries_untimed(self):
        for snap in (self.old, self.new):
            with self.b.Worker(snap, self.root / ('cold-worker-' + snap['commit'][:8])) as worker:
                for boundary in ('cold-python', 'cold-node'):
                    fixture = self.root / ('entry-' + snap['commit'][:8] + '-' + boundary)
                    meta = worker.request({'op': 'prepare', 'base': str(fixture), 'workload': 'local-small'})
                    self.assertEqual(meta['settings']['python_path'], str(Path(sys.executable).resolve()))
                    env = self.b.environment(fixture / 'isolated')
                    env.update(HOME=str(fixture / 'home'), USERPROFILE=str(fixture / 'home'), PLUGIN_DATA=str(fixture / 'data'))
                    command = self.b.cold_command(snap, fixture, boundary)
                    result = subprocess.run(command, input=self.b.encoded(self.b.payload(fixture / 'project', 'direct', 'cold-0')).decode(),
                                            env=env, text=True, capture_output=True, timeout=8)
                    self.assertEqual(meta['binding']['environment'], {k: env[k] for k in ('HOME', 'USERPROFILE', 'PLUGIN_DATA')})
                    self.assertEqual(meta['event_inputs']['direct_sha256'], self.b.digest(self.b.encoded(self.b.payload(fixture / 'project', 'direct', 'cold-0'))))
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertEqual(result.stderr, '')
                    out = self.b.normalize(json.loads(result.stdout))
                    self.assertTrue(out['has_output'])
                    self.assertEqual(out['selected_ids'], ['local:lesson.benchmark.0000'])
                    self.assertTrue(worker.request({'op': 'verify'})['integrity'])

    def test_operational_state_is_bounded_not_an_unchecked_exception(self):
        with self.b.Worker(self.new, self.root / 'bounded-worker') as worker:
            fixture = self.root / 'bounded-fixture'
            worker.request({'op': 'prepare', 'base': str(fixture), 'workload': 'local-small'})
            value = worker.request({'op': 'events', 'count': 100})
            self.assertTrue(value['integrity'])
            self.assertNotIn('samples_ms', value)
            (fixture / 'data/unexpected-write.json').write_text('{}')
            self.assertFalse(worker.request({'op': 'verify'})['integrity'])

    def test_committed_identity_rejects_forged_blob_manifest(self):
        self.b.verify_committed_identity(REPO, self.b.code_identity(self.new))
        bad = copy.deepcopy(self.b.code_identity(self.new))
        bad['hashes'][self.b.ENGINE] = '0' * 64
        with self.assertRaises(ValueError):
            self.b.verify_committed_identity(REPO, bad)

    def test_noise_compatibility_rejects_stale_workload_code_and_environment(self):
        # Arithmetic identities only; no clocks or acceptance samples.
        artifact = dict(runner_sha256='r', snapshots={'baseline': self.b.code_identity(self.old),
                        'candidate': self.b.code_identity(self.new)}, environment={'python': 'controlled'})
        noise = copy.deepcopy(artifact)
        noise.update(mode='noise', timeline={'started_unix_ns': 1, 'completed_unix_ns': 2})
        artifact.update(timeline={'started_unix_ns': 3, 'completed_unix_ns': 4})
        self.b.check_noise_compatibility(artifact, noise)
        for change in ('code', 'env', 'runner', 'future', 'expired', 'exactly-24-hours'):
            bad = copy.deepcopy(noise)
            if change == 'code': bad['snapshots']['candidate']['commit'] = '0' * 40
            if change == 'env': bad['environment']['python'] = 'different'
            if change == 'runner': bad['runner_sha256'] = 'changed'
            if change == 'future': bad['timeline']['completed_unix_ns'] = 5
            if change == 'expired': bad['timeline']['completed_unix_ns'] = -100000000000000
            if change == 'exactly-24-hours': bad['timeline']['completed_unix_ns'] = 3 - 86_400_000_000_000
            with self.subTest(change=change), self.assertRaises(ValueError):
                self.b.check_noise_compatibility(artifact, bad)

    def test_single_extension_requires_retained_prefix_and_inconclusive_nonfailure(self):
        initial = {'design': {'batches': 5}, 'decisions': [{'boundary': 'warm-engine', 'status': 'inconclusive'}]}
        self.assertTrue(self.b.extension_allowed(initial))
        self.assertFalse(self.b.extension_allowed({'design': {'batches': 5}, 'decisions': [
            {'boundary': 'cold-python', 'status': 'inconclusive'}, {'boundary': 'warm-engine', 'status': 'pass'}]}))
        for bad in ({'design': {'batches': 10}, 'decisions': [{'boundary': 'warm-engine', 'status': 'inconclusive'}]},
                    {'design': {'batches': 5}, 'decisions': [{'boundary': 'warm-engine', 'status': 'pass'}]},
                    {'design': {'batches': 5}, 'decisions': [{'boundary': 'warm-engine', 'status': 'inconclusive'}, {'boundary': 'warm-engine', 'status': 'fail'}]}):
            self.assertFalse(self.b.extension_allowed(bad))

    def test_warm_delivery_sequence_hash_and_events_are_recorded(self):
        kinds = self.b.event_kinds(100)
        self.assertEqual(len(kinds), 100)
        self.assertEqual(kinds.count('startup'), 1)
        self.assertEqual(kinds.count('end'), 1)
        self.assertEqual(kinds[-1], 'end')
        with self.b.Worker(self.new, self.root / 'payload-worker') as worker:
            meta = worker.request({'op': 'prepare', 'base': str(self.root / 'payload-fixture'), 'workload': 'mixed-small'})
            self.assertEqual(meta['event_inputs'], self.b.event_metadata(self.root / 'payload-fixture/project'))
            self.assertEqual(meta['event_inputs']['sequence'], kinds)
            self.assertEqual(meta['event_inputs']['session'], 'steady')

    def test_arithmetic_batch_validator_rejects_incomplete_unequal_nonfinite(self):
        # These are explicit arithmetic unit fixtures, NEVER measured results.
        proof = self.report['preflight']
        rows = []
        for control in proof['controls']:
            value = control['baseline']
            for boundary in self.b.BOUNDARIES:
                for batch in (range(5) if boundary == 'warm-engine' else (0,)):
                    for arm in ('A', 'B'):
                        n = 100 if boundary == 'warm-engine' else 20
                        samples = list(range(n))
                        outputs = value['steady_outputs'] if boundary == 'warm-engine' else [value['outputs'][2]] * n
                        rows.append(copy.deepcopy(dict(phase='run', workload=control['workload'], boundary=boundary, batch=batch, arm=arm,
                                         command=['ARITHMETIC-NOT-EXECUTED'], provenance=proof['provenance']['baseline'],
                                         execution=self._synthetic_execution(value, boundary),
                                         **{k: v for k, v in value.items() if k not in ('outputs', 'steady_outputs')},
                                         outputs=outputs, samples_ms=samples, summary=self.b.summarize(samples))))
        for row in rows:
            self._bind_arithmetic_command(row, proof['provenance']['baseline'])
        self.b.validate_rows(rows, 'run', 5)
        numeric_equivalent = copy.deepcopy(rows)
        numeric_equivalent[0]['summary']['minimum_ms'] = 0.0
        self.b.validate_rows(numeric_equivalent, 'run', 5)
        self.assertEqual(len(self.b.paired_statistics(rows)), len(self.b.WORKLOADS) * 7)
        # Full-schema arithmetic fixtures exercise provenance/statistical checks;
        # do not persist or present these arrays as benchmark observations.
        noise = copy.deepcopy(self.report)
        noise.update(mode='noise', rows=copy.deepcopy(rows), timeline={'started_unix_ns': 1, 'completed_unix_ns': 2})
        noise['command'][2] = 'noise'
        for row in noise['rows']:
            row['phase'] = 'noise'
            self._bind_arithmetic_command(row, noise['preflight']['provenance']['baseline'])
        noise['paired_statistics'] = self.b.paired_statistics(noise['rows'])
        self.b.validate_report(noise)
        run = copy.deepcopy(noise)
        run.update(mode='run', timeline={'started_unix_ns': 3, 'completed_unix_ns': 4}, noise_sha256=self.b.digest(self.b.encoded(noise)))
        run['command'][2] = 'run'
        for row in run['rows']:
            row['phase'] = 'run'
            name = 'baseline' if row['arm'] == 'A' else 'candidate'
            self._bind_arithmetic_command(row, run['preflight']['provenance'][name])
        run['decisions'] = self.b.decisions(run['rows'], noise['rows'])
        self.b.validate_report(run, noise)
        self._check_synthetic_extension(run, noise)
        for mutation in ('subtraction', 'noise-hash', 'command', 'binding', 'node-env', 'node-stdin', 'node-command', 'python-home', 'paired-batch-bool', 'paired-duration-bool', 'decision-exceedances-float', 'decision-flag-int', 'decision-duration-nan'):
            bad = copy.deepcopy(run)
            if mutation == 'subtraction': bad['paired_statistics'][0]['p95_delta_ms'] += 1
            if mutation == 'noise-hash': bad['noise_sha256'] = '0' * 64
            if mutation == 'command': bad['rows'][0]['command'] = ['fabricated']
            if mutation == 'binding': bad['rows'][1]['provenance'] = noise['rows'][1]['provenance']
            if mutation == 'paired-batch-bool': bad['paired_statistics'][0]['batch'] = False
            if mutation == 'paired-duration-bool': bad['paired_statistics'][0]['p95_delta_ms'] = False
            if mutation == 'decision-exceedances-float': bad['decisions'][0]['exceedances'] = 0.0
            if mutation == 'decision-flag-int': bad['decisions'][0]['acceptance_gate'] = 1
            if mutation == 'decision-duration-nan': bad['decisions'][0]['threshold_ms'] = math.nan
            node = next(r for r in bad['rows'] if r['boundary'] == 'cold-node')
            if mutation == 'node-env': node['execution']['environment']['PLUGIN_DATA'] += '-wrong'
            if mutation == 'node-stdin': node['execution']['stdin'][0] = '{}'
            if mutation == 'node-command': node['command'][1] += '-wrong'
            if mutation == 'python-home':
                python_row = next(r for r in bad['rows'] if r['boundary'] == 'cold-python')
                python_row['command'][8] += '-wrong'
            with self.subTest(full_report=mutation), self.assertRaises(ValueError):
                self.b.validate_report(bad, noise)
        for mutation in ('missing', 'duplicate', 'count', 'nonfinite', 'summary', 'output', 'input', 'extra', 'silent', 'root-binding', 'env-binding', 'request-binding', 'stdin-binding', 'paired-absolute-root', 'batch-bool', 'batch-float', 'batch-string', 'summary-n-float', 'summary-n-bool', 'duration-bool', 'duration-string', 'duration-inf', 'duration-nan', 'timed-int', 'count-float', 'eligible-bool'):
            bad = copy.deepcopy(rows)
            if mutation == 'batch-bool': bad[0]['batch'] = False
            if mutation == 'batch-float': bad[0]['batch'] = 0.0
            if mutation == 'batch-string': bad[0]['batch'] = '0'
            if mutation == 'summary-n-float': bad[0]['summary']['n'] = 100.0
            if mutation == 'summary-n-bool': bad[0]['summary']['n'] = True
            if mutation == 'duration-bool': bad[0]['summary']['minimum_ms'] = False
            if mutation == 'duration-string': bad[0]['summary']['minimum_ms'] = '0'
            if mutation == 'duration-inf': bad[0]['summary']['minimum_ms'] = math.inf
            if mutation == 'duration-nan': bad[0]['summary']['minimum_ms'] = math.nan
            if mutation == 'timed-int': bad[0]['execution']['request']['timed'] = 1
            if mutation == 'count-float': bad[0]['execution']['request']['count'] = 100.0
            if mutation == 'eligible-bool':
                for row in bad:
                    for key in row['eligible']: row['eligible'][key] = True
            if mutation == 'missing': bad.pop()
            if mutation == 'duplicate': bad.append(copy.deepcopy(bad[0]))
            if mutation == 'count': bad[0]['samples_ms'].pop()
            if mutation == 'nonfinite': bad[0]['samples_ms'][0] = math.nan
            if mutation == 'summary': bad[0]['summary']['p95_ms'] += 1
            if mutation == 'output': bad[0]['outputs'][2]['sha256'] = '0' * 64
            if mutation == 'input': bad[0]['inputs']['pointer'] = '0' * 64
            if mutation == 'extra': bad[0]['secret'] = 'private'
            if mutation == 'root-binding': bad[0]['binding']['project'] += '-wrong'
            if mutation == 'env-binding': bad[0]['execution']['environment']['HOME'] += '-wrong'
            if mutation == 'request-binding': bad[0]['execution']['request']['count'] = 99
            if mutation == 'stdin-binding': bad[-1]['execution']['stdin'][0] = '{}'
            if mutation == 'paired-absolute-root':
                row = bad[1]
                fixture = Path(row['binding']['fixture'] + '-other-absolute-root')
                env = dict(HOME=str(fixture / 'home'), USERPROFILE=str(fixture / 'home'), PLUGIN_DATA=str(fixture / 'data'))
                row['binding'] = self.b.fixture_binding(fixture, env)
                row['event_inputs'] = self.b.event_metadata(fixture / 'project')
                row['execution'] = self._synthetic_execution(row, row['boundary'])
                self._bind_arithmetic_command(row, proof['provenance']['baseline'])
            if mutation == 'silent':
                for row in bad:
                    if row['workload'] != 'transaction-blocked':
                        row['outputs'] = [self.b.normalize({}) for _ in row['outputs']]
            with self.subTest(mutation=mutation), self.assertRaises(ValueError):
                self.b.validate_rows(bad, 'run', 5)

    def _check_synthetic_extension(self, run, noise):
        # Retained-prefix arithmetic only: no collection, clocks, or persisted results.
        initial = copy.deepcopy(run)
        first = next(r for r in initial['rows'] if r['boundary'] == 'warm-engine' and r['arm'] == 'B')
        first['samples_ms'] = [v + 10 for v in first['samples_ms']]
        first['summary'] = self.b.summarize(first['samples_ms'])
        initial['paired_statistics'] = self.b.paired_statistics(initial['rows'])
        initial['decisions'] = self.b.decisions(initial['rows'], noise['rows'])
        self.b.validate_report(initial, noise)
        self.assertTrue(self.b.extension_allowed(initial))
        extended = copy.deepcopy(initial)
        extended['design'] = self.b.design(batches=10)
        extended['retained_prefix_sha256'] = self.b.digest(self.b.encoded(initial))
        extra = [copy.deepcopy(r) for r in run['rows'] if r['boundary'] == 'warm-engine']
        for row in extra: row['batch'] += 5
        extended['rows'] += extra
        extended['paired_statistics'] = self.b.paired_statistics(extended['rows'])
        extended['decisions'] = self.b.decisions(extended['rows'], noise['rows'])
        self.b.validate_report(extended, noise, initial)
        self.assertEqual(extended['rows'][:len(initial['rows'])], initial['rows'])
        self.assertEqual(self.b.overall_status(extended['decisions']), 'inconclusive')
        self.assertFalse(self.b.extension_allowed(extended))
        for mutation in ('raw-sample', 'environment', 'event-hash', 'scope'):
            bad = copy.deepcopy(extended)
            row = bad['rows'][0]
            if mutation == 'raw-sample': row['samples_ms'][0] += 1
            if mutation == 'environment': row['execution']['environment']['HOME'] += '-wrong'
            if mutation == 'event-hash': row['event_inputs']['event_sha256'][0] = '0' * 64
            if mutation == 'scope': row['execution']['provenance_scope'] = 'cold-child'
            with self.subTest(extension=mutation), self.assertRaises(ValueError):
                self.b.validate_report(bad, noise, initial)

    def _synthetic_execution(self, value, boundary):
        # Synthetic validation fixture, never executed or persisted as measurements.
        env = dict(value['binding']['environment'], UV_OFFLINE='1', PYTHONDONTWRITEBYTECODE='1')
        return dict(environment=env,
            request={'op': 'events', 'count': 100, 'timed': True} if boundary == 'warm-engine' else None,
            stdin=[] if boundary == 'warm-engine' else [self.b.encoded(self.b.payload(
                Path(value['binding']['project']), 'direct', f'cold-{n}')).decode() for n in range(20)],
            provenance_scope='executing-persistent-worker' if boundary == 'warm-engine' else 'preparing-persistent-worker-not-cold-child')

    def test_execution_binding_rejects_tampered_command_request_env_and_stdin(self):
        value = self.report['preflight']['controls'][0]['baseline']
        for boundary in self.b.BOUNDARIES:
            row = dict(boundary=boundary, binding=value['binding'], event_inputs=value['event_inputs'],
                       execution=self._synthetic_execution(value, boundary))
            self._bind_arithmetic_command(row, self.report['preflight']['provenance']['baseline'])
            self.b.validate_execution(row)
            for mutation in ('environment', 'request', 'stdin', 'scope'):
                bad = copy.deepcopy(row)
                if mutation == 'environment': bad['execution']['environment']['PLUGIN_DATA'] += '-wrong'
                if mutation == 'request': bad['execution']['request'] = {'op': 'events', 'count': 99, 'timed': True}
                if mutation == 'stdin': bad['execution']['stdin'] = ['{}']
                if mutation == 'scope': bad['execution']['provenance_scope'] = 'direct-cold-child-attestation'
                with self.subTest(boundary=boundary, mutation=mutation), self.assertRaises(ValueError):
                    self.b.validate_execution(bad)

    def _bind_arithmetic_command(self, row, provenance):
        row['provenance'] = copy.deepcopy(provenance)
        root = Path(provenance['loaded']['engine']['path']).parents[len(Path(self.b.ENGINE).parts) - 1]
        if row['boundary'] == 'warm-engine':
            row['command'] = [sys.executable, str(TOOL), '_worker', '--snapshot', str(root)]
        else:
            row['command'] = self.b.cold_command({'root': str(root)}, Path(row['binding']['fixture']), row['boundary'])

    def test_artifact_schema_provenance_hashes_and_gated_collection(self):
        report = self.report
        self.b.validate_report(report)
        for mutation in ('extra', 'runner', 'same-code', 'provenance', 'schema', 'settings', 'output-shape', 'probe', 'probe-extra', 'env', 'command', 'worker-pid', 'event-hash'):
            bad = copy.deepcopy(report)
            if mutation == 'extra': bad['secret'] = 'private'
            if mutation == 'runner': bad['runner_sha256'] = '0' * 64
            if mutation == 'same-code': bad['snapshots']['candidate'] = bad['snapshots']['baseline']
            if mutation == 'provenance': bad['preflight']['provenance']['candidate']['loaded']['extensions']['path'] = '/wrong/path.py'
            if mutation == 'schema': bad['schema_version'] = True
            if mutation == 'settings': bad['design']['policy']['median'] = 'new ceiling'
            if mutation == 'output-shape':
                for arm in ('baseline', 'candidate'):
                    bad['preflight']['controls'][0][arm]['outputs'][0]['arbitrary'] = 'bad'
            if mutation == 'probe': bad['preflight']['probes']['A-to-B']['candidate']['output']['has_output'] = False
            if mutation == 'probe-extra': bad['preflight']['probes']['A-to-B']['secret'] = 'bad'
            if mutation == 'env': bad['environment']['private'] = 'bad'
            if mutation == 'command': bad['command'] = ['fabricated']
            if mutation == 'worker-pid': bad['preflight']['provenance']['candidate']['pid'] = bad['preflight']['provenance']['baseline']['pid']
            if mutation == 'event-hash':
                for arm in ('baseline', 'candidate'):
                    bad['preflight']['controls'][0][arm]['event_inputs']['sequence_sha256'] = '0' * 64
            with self.subTest(mutation=mutation), self.assertRaises(ValueError):
                self.b.validate_report(bad)
        cmd = [sys.executable, str(TOOL), 'noise', '--candidate-ref', CANDIDATE,
               '--work-dir', str(self.root / 'gated-env/tmp/run'), '--output', str(self.root / 'no-timing.json')]
        result = subprocess.run(cmd, capture_output=True, text=True, env=self.b.environment(self.root / 'gated-env'))
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('timing disabled', result.stderr)
        self.assertFalse((self.root / 'no-timing.json').exists())

    def test_cold_screen_is_descriptive_and_never_an_acceptance_gate(self):
        # Explicitly synthetic calculation fixtures; never persisted as measurements.
        rows, noise = [], []
        for workload in self.b.WORKLOADS:
            for boundary in self.b.BOUNDARIES:
                for batch in (range(5) if boundary == 'warm-engine' else (0,)):
                    for arm in ('A', 'B'):
                        value = dict(workload=workload, boundary=boundary, batch=batch, arm=arm,
                                     summary={'p95_ms': 20, 'median_ms': 20})
                        noise.append(copy.deepcopy(value))
                        if arm == 'B' and boundary != 'warm-engine': value['summary']['p95_ms'] = 22
                        rows.append(value)
        decisions = self.b.decisions(rows, noise)
        for decision in decisions:
            if decision['boundary'] != 'warm-engine':
                self.assertEqual(decision['status'], 'inconclusive')
                self.assertFalse(decision['acceptance_gate'])
                self.assertIn('descriptive', decision['tail_confidence'])
        self.assertEqual(self.b.overall_status(decisions), 'inconclusive')
        self.assertFalse(self.b.extension_allowed({'design': {'batches': 5}, 'decisions': decisions}))
        for row in rows: row['summary']['p95_ms'] = 20
        for decision in self.b.decisions(rows, noise):
            if decision['boundary'] != 'warm-engine':
                self.assertEqual(decision['status'], 'within-tolerance-screen')

    def test_concrete_fixture_and_serialized_event_binding(self):
        for control in self.report['preflight']['controls']:
            for arm in ('baseline', 'candidate'):
                value = control[arm]
                binding = value['binding']
                fixture = Path(binding['fixture'])
                self.assertTrue(fixture.is_absolute())
                self.assertEqual(binding['project'], str(fixture / 'project'))
                self.assertEqual(binding['environment'], dict(HOME=str(fixture / 'home'),
                    USERPROFILE=str(fixture / 'home'), PLUGIN_DATA=str(fixture / 'data')))
                expected = self.b.event_metadata(fixture / 'project')
                self.assertEqual(value['event_inputs'], expected)
                self.assertEqual(expected['sequence_sha256'], self.b.digest(self.b.encoded([
                    self.b.payload(fixture / 'project', kind) for kind in self.b.event_kinds(100)])))
        for mutation in ('root', 'home', 'data', 'event'):
            bad = copy.deepcopy(self.report['preflight'])
            for arm in ('baseline', 'candidate'):
                value = bad['controls'][0][arm]
                if mutation == 'root': value['binding']['project'] += '-tampered'
                if mutation == 'home': value['binding']['environment']['HOME'] += '-tampered'
                if mutation == 'data': value['binding']['environment']['PLUGIN_DATA'] += '-tampered'
                if mutation == 'event': value['event_inputs']['direct_sha256'] = '0' * 64
            with self.subTest(mutation=mutation), self.assertRaises(ValueError):
                self.b.validate_preflight(bad)

    def test_normalization_selected_ids_and_no_prose(self):
        output = self.b.normalize({'hookSpecificOutput': {'additionalContext': '- [local:lesson.x] secret'}})
        self.assertEqual(output['selected_ids'], ['local:lesson.x'])
        self.assertNotIn('secret', json.dumps(output))

    def test_exact_nested_design_and_integrity_types(self):
        for field, value in (('events', 100.0), ('cold', '20'), ('samples_per_phase', float(self.report['design']['samples_per_phase']))):
            bad = copy.deepcopy(self.report)
            bad['design'][field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                self.b.validate_report(bad)
        bad = copy.deepcopy(self.report)
        bad['integrity']['snapshots_unchanged'] = 1
        with self.assertRaises(ValueError): self.b.validate_report(bad)
        for field in ('rows', 'paired_statistics', 'decisions'):
            for value in (False, {}, ''):
                bad = copy.deepcopy(self.report)
                bad[field] = value
                with self.subTest(field=field, value=value), self.assertRaises(ValueError):
                    self.b.validate_report(bad)

    def test_worker_protocol_rejects_nonexact_counts_and_timing_flags(self):
        for number, request in enumerate(({'op': 'events', 'count': 100.0},
                {'op': 'events', 'count': True}, {'op': 'events', 'count': '100'},
                {'op': 'events', 'count': 8, 'timed': 1}, {'op': 'events', 'count': 8, 'timed': 'false'})):
            with self.b.Worker(self.new, self.root / f'protocol-{number}') as worker:
                worker.request({'op': 'prepare', 'base': str(self.root / f'protocol-fixture-{number}'), 'workload': 'local-small'})
                with self.assertRaisesRegex(RuntimeError, 'request|count|timed'):
                    worker.request(request)

    def test_design_counts_and_reject_nonacceptance_sizes(self):
        self.assertEqual(self.b.design()['batches'], 5)
        self.assertEqual(self.b.design()['events'], 100)
        self.assertEqual(self.b.design()['cold'], 20)
        expected = len(self.b.WORKLOADS) * 2 * (5 * 100 + 2 * 20)
        self.assertEqual(self.b.design()['samples_per_phase'], expected)
        for kwargs in ({'batches': 1}, {'events': 1}, {'cold': 1}, {'batches': 11}):
            with self.assertRaises(ValueError):
                self.b.design(**kwargs)


if __name__ == '__main__':
    unittest.main()
