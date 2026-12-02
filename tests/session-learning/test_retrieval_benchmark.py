"""Contract tests for the development-only E00 runner (no external clone)."""
import copy
import importlib.util
import json
import math
import os
from pathlib import Path
import tempfile
import unittest
from unittest import mock
import shlex
import inspect

REPO = Path(__file__).resolve().parents[2]
PATH = REPO / 'tools/session-learning/benchmark_retrieval.py'


class BenchmarkTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        assert PATH.is_file(), 'E00 benchmark runner is not implemented'
        spec = importlib.util.spec_from_file_location('retrieval_benchmark', PATH)
        assert spec is not None and spec.loader is not None
        cls.b = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cls.b)

    def setUp(self):
        self.assertIsNotNone(self.b, 'E00 benchmark runner is not implemented')
        self.tmp = tempfile.TemporaryDirectory(dir=os.environ['TMPDIR'])
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        original_fixture = self.b.fixture
        prepared_targets = set()
        original_mkdir = Path.mkdir
        def fixture_mkdir(path, *args, **kwargs):
            # The frozen E00 correctness fixture creates its destination with
            # exist_ok=False. U01-c now provisions that exact empty directory
            # explicitly first. Adapt only that already-provisioned fixture
            # directory, not record reads, routing, readiness or output checks.
            if path in prepared_targets and path.is_dir():
                return None
            return original_mkdir(path, *args, **kwargs)
        directory_patch = mock.patch.object(Path, 'mkdir', fixture_mkdir)
        directory_patch.start()
        self.addCleanup(directory_patch.stop)
        def prepared_fixture(*args, **kwargs):
            result = original_fixture(*args, **kwargs)
            self.b.E.init_user_store(result['root'], home_dir=result['home'])
            prepared_targets.add(self.b.E.user_store_path(home_dir=result['home']))
            return result
        self.fixture_patch = mock.patch.object(self.b, 'fixture', prepared_fixture)
        self.fixture_patch.start()
        self.addCleanup(self.fixture_patch.stop)

    def test_quantile_nearest_rank_and_median(self):
        self.assertEqual(self.b.summarize([5, 1, 4, 2, 3]),
                         dict(n=5, median_ms=3, p95_ms=5, minimum_ms=1, maximum_ms=5))
        self.assertEqual(self.b.summarize(list(range(1, 101)))['p95_ms'], 95)

    def test_samples_reject_nonfinite_negative_bool_and_empty(self):
        for samples in ([], [float('nan')], [float('inf')], [-1], [True], ['1'], None):
            with self.subTest(samples=samples), self.assertRaises(ValueError):
                self.b.summarize(samples)

    def test_fixture_repeatable_bounded_and_isolated(self):
        a = self.b.fixture(self.root / 'a', 8, seed=17)
        b = self.b.fixture(self.root / 'b', 8, seed=17)
        self.assertEqual(a['identity'], b['identity'])
        self.assertEqual(a['catalog_entries'], 8)
        self.assertLessEqual(a['catalog_bytes'], 1048576)
        self.assertEqual(self.b.snapshot(a['root']), self.b.snapshot(b['root']))
        self.assertNotEqual(a['home'], b['home'])
        self.assertEqual({'ready.json'}, {p.name for p in self.b.E.user_store_path(home_dir=a['home']).iterdir()})

    def test_relative_fixture_argument_still_exercises_in_project_tool_path(self):
        relative = Path(os.path.relpath(self.root / 'relative', Path.cwd()))
        f = self.b.fixture(relative, 1)
        self.assertTrue(f['root'].is_absolute(), 'hook cwd and file_path must not duplicate a relative fixture prefix')
        payload = self.b.event(f, 'tool')
        self.assertTrue(Path(payload['tool_input']['file_path']).is_relative_to(f['root']))
        self.assertEqual(self.b.normalize_output(self.b.invoke(f, 'tool'))['lesson_count'], 1)

    def test_fixture_rejects_existing_and_out_of_caps(self):
        self.b.fixture(self.root / 'a', 0)
        with self.assertRaises((ValueError, FileExistsError)):
            self.b.fixture(self.root / 'a', 0)
        for count in (-1, 2001):
            with self.assertRaises(ValueError):
                self.b.fixture(self.root / str(count), count)

    def test_source_integrity_and_allowlisted_metadata(self):
        source = self.b.fixture(self.root / 'source', 2)
        before = self.b.snapshot(source['root'])
        target = self.b.fixture(self.root / 'target', source=source['root'])
        self.assertEqual(before, self.b.snapshot(source['root']))
        self.assertEqual(target['catalog_entries'], 2)
        metadata = self.b.fixture_metadata(target)
        self.assertEqual(set(metadata), {'identity', 'catalog_entries', 'catalog_bytes', 'canonical_records'})
        self.assertNotIn(str(self.root), json.dumps(metadata))

    def test_output_normalization_never_copies_arbitrary_fields(self):
        result = {'hookSpecificOutput': {'additionalContext': 'secret prose', 'hookEventName': 'UserPromptSubmit'},
                  'unexpected': str(self.root), 'session_id': 'private'}
        normalized = self.b.normalize_output(result)
        self.assertEqual(set(normalized), {'sha256', 'context_characters', 'lesson_count', 'has_output'})
        self.assertNotIn('secret', json.dumps(normalized))
        self.assertNotIn(str(self.root), json.dumps(normalized))
        self.assertEqual(normalized, self.b.normalize_output(copy.deepcopy(result)))

    def test_report_roundtrip_and_reject_inconsistent_summary_and_caps(self):
        report = self.b.run(self.root / 'run', batches=1, events=2, cold=0)
        self.b.validate_report(report)
        for mutation in ('summary', 'cap', 'samples', 'extra', 'count', 'lineage', 'probe'):
            bad = copy.deepcopy(report)
            if mutation == 'summary': bad['batches'][0]['summary']['p95_ms'] += 1
            if mutation == 'cap': bad['fixtures']['small']['catalog_entries'] = 2001
            if mutation == 'samples': bad['batches'][0]['samples_ms'][0] = math.nan
            if mutation == 'extra': bad['private_prompt'] = 'secret'
            if mutation == 'count': bad['batches'][0]['outputs'].pop()
            if mutation == 'lineage': bad['lineage']['source_record'] = {'statement':'secret'}
            if mutation == 'probe': bad['correctness'][0]['prompt'] = 'secret'
            with self.subTest(mutation=mutation), self.assertRaises(ValueError):
                self.b.validate_report(bad)

    def test_report_requires_output_equivalence_and_complete_contract(self):
        report = self.b.run(self.root / 'contract', batches=1, events=1, cold=1)
        self.assertTrue(report.get('equivalence', {}).get('all_paired_outputs_equal', False))
        self.assertTrue(report.get('baseline_noise'))
        self.assertEqual(len([r for r in report['batches'] if r['boundary'] == 'node-launcher']), 2)
        for mutate in ('equivalence', 'empty', 'missing', 'numeric'):
            bad = copy.deepcopy(report)
            if mutate == 'equivalence': bad['batches'][0]['outputs'][0]['sha256'] = '0' * 64
            if mutate == 'empty': bad['batches'] = []
            if mutate == 'missing': del bad['batches'][0]['samples_ms']
            if mutate == 'numeric': bad['batches'][0]['outputs'][0]['lesson_count'] = 'bad'
            with self.subTest(mutate=mutate), self.assertRaises(ValueError):
                self.b.validate_report(bad)

    def test_synthetic_fixture_passes_structural_validation(self):
        f = self.b.fixture(self.root / 'valid', 8)
        self.assertEqual(self.b.E.validate_store(f['root']), [])

    def test_budget_and_equivalence_load_intended_catalogs_without_fallback(self):
        fallback = self.b.E._catalog_from_canonical_lessons
        with mock.patch.object(self.b.E, '_catalog_from_canonical_lessons', wraps=fallback) as spy:
            rows = {row['probe']: row for row in self.b.correctness(self.root / 'catalog-contract')}
        unintended = [str(call.args[0]) for call in spy.call_args_list
                      if ('budget' in str(call.args[0]) and call.args[1] == 'project')
                      or 'equivalence' in str(call.args[0])]
        self.assertEqual(unintended, [], 'budget/equivalence must not silently use canonical fallback')
        self.assertEqual(rows['budget']['checks']['loaded_entries'], 8)
        self.assertEqual(rows['budget']['checks']['eligible_entries'], 8)
        self.assertEqual(rows['budget']['checks']['emitted_identities'],
                         ['project:lesson.benchmark.0000', 'project:lesson.benchmark.0001'])
        self.assertEqual(rows['equivalence']['checks']['loaded_entries'], {'project': 1, 'local': 1})
        self.assertEqual(rows['equivalence']['checks']['eligible_entries'], {'project': 1, 'local': 1})
        self.assertEqual(rows['equivalence']['checks']['local_alone_emitted'], ['local:lesson.benchmark.0000'])
        self.assertEqual(rows['equivalence']['checks']['paired_emitted'], ['project:lesson.benchmark.0000'])

    def test_probe_fails_if_local_equivalent_was_not_loaded(self):
        loader = self.b.E._load_retrieval_catalog
        def broken_local(store, authority, **kwargs):
            if authority == 'local' and 'equivalence' in str(store):
                return []
            return loader(store, authority, **kwargs)
        with mock.patch.object(self.b.E, '_load_retrieval_catalog', side_effect=broken_local):
            with self.assertRaises(AssertionError):
                self.b.correctness(self.root / 'missing-local')

    def test_report_parameters_and_settings_are_complete_and_private(self):
        output = self.root / 'private-output.json'
        self.assertIn('output', inspect.signature(self.b.run).parameters)
        report = self.b.run(self.root / 'private-work', batches=1, events=3, cold=0, seed=23, output=output)
        design = report['design']
        argv = shlex.split(design['command'])
        for key, value in (('--batches','1'), ('--events','3'), ('--cold','0'), ('--seed','23')):
            self.assertEqual(argv[argv.index(key)+1], value)
        self.assertEqual(argv[argv.index('--work-dir')+1], '${WORK_DIR}')
        self.assertEqual(argv[argv.index('--output')+1], '${REPORT_OUTPUT}')
        self.assertEqual(design['path_bindings']['WORK_DIR'], self.b.digest(str(self.root / 'private-work').encode()))
        self.assertEqual(design['path_bindings']['REPORT_OUTPUT'], self.b.digest(str(output).encode()))
        self.assertEqual(len(design['effective_settings']), 6)
        self.assertTrue(all(value == self.b.E.DEFAULT_CONFIG for value in design['effective_settings'].values()))
        self.assertNotIn(str(self.root), json.dumps(report))
        for key in ('events_per_arm', 'seed'):
            bad = copy.deepcopy(report)
            bad['design'][key] += 1
            with self.subTest(key=key), self.assertRaises(ValueError):
                self.b.validate_report(bad)

    def test_dirty_runtime_is_disclosed_without_claiming_commit_reconstruction(self):
        real_git = self.b.git
        def dirty_git(*args, **kwargs):
            if args[:2] == ('diff', '--binary'):
                return 'synthetic runtime patch'
            return real_git(*args, **kwargs)
        with mock.patch.object(self.b, 'git', side_effect=dirty_git):
            report = self.b.run(self.root / 'dirty', batches=1, events=1, cold=0)
        lineage = report['lineage']
        self.assertIs(lineage.get('runtime_matches_head'), False)
        self.assertEqual(lineage['runtime_diff_sha256'], self.b.digest(b'synthetic runtime patch'))
        self.assertNotIn('runtime unchanged', lineage['dirty_disclosure'])
        self.assertEqual(lineage['benchmark_sha256'], self.b.digest(PATH.read_bytes()))

    def test_report_rejects_missing_paired_batches_and_missing_settings(self):
        report = self.b.run(self.root / 'complete', batches=1, events=1, cold=0)
        for mutation in ('pair', 'settings', 'sample-count', 'unsafe-check'):
            bad = copy.deepcopy(report)
            if mutation == 'pair':
                bad['batches'] = [r for r in bad['batches'] if not (r['pool'] == 'empty' and r['workload'] == 'silence')]
                bad['equivalence'] = self.b.paired_equivalence(bad['batches'])
                bad['baseline_noise'] = self.b.baseline_noise(bad['batches'])
            if mutation == 'settings': bad['design']['effective_settings'].popitem()
            if mutation == 'sample-count':
                for row in bad['batches']:
                    row['samples_ms'] *= 2
                    row['outputs'] *= 2
                    row['summary'] = self.b.summarize(row['samples_ms'])
                bad['baseline_noise'] = self.b.baseline_noise(bad['batches'])
            if mutation == 'unsafe-check': bad['correctness'][0]['checks'] = {'raw_prompt':'secret'}
            with self.subTest(mutation=mutation), self.assertRaises(ValueError):
                self.b.validate_report(bad)

    def test_correctness_catalog_and_sequence_probes(self):
        matrix = self.b.correctness(self.root / 'matrix')
        names = {row['probe'] for row in matrix}
        self.assertTrue({'present', 'missing', 'malformed', 'unsupported', 'stale',
                         'transaction-empty', 'transaction-nonempty', 'sequence',
                         'static', 'equivalence', 'budget', 'settings'} <= names)
        self.assertTrue(all(row['passed'] for row in matrix))
        self.assertNotIn(str(self.root), json.dumps(matrix))


if __name__ == '__main__':
    unittest.main()
