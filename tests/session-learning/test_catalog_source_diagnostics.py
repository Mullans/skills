"""Historical source selection from existing hook operations, never a health audit."""
import json
import shutil
from pathlib import Path
from typing import Any
import unittest
from unittest import mock

import test_retrieval_diagnostics as diagnostics_helpers
from test_session_learning_v2 import session_learning as e, v1_lesson


class CatalogSourceDiagnosticsTests(unittest.TestCase):
    root: Path
    home: Path
    data: Path
    ext: Any
    engine: Any

    setUp = diagnostics_helpers.RetrievalDiagnosticsTests.setUp
    tearDown = diagnostics_helpers.RetrievalDiagnosticsTests.tearDown
    seed = diagnostics_helpers.RetrievalDiagnosticsTests.seed
    hook = diagnostics_helpers.RetrievalDiagnosticsTests.hook
    def settings(self, **values):
        path = self.home / '.agents/session-learning/config.json'
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({'schema_version': 1, **values}))
    report = diagnostics_helpers.RetrievalDiagnosticsTests.report
    snapshot = diagnostics_helpers.RetrievalDiagnosticsTests.snapshot

    def store(self, authority):
        return e.store_path(self.root, authority=authority, home_dir=self.home)

    def canonical(self, authority):
        lesson = e.upgrade_lesson_record(v1_lesson(), authority=authority)
        lesson['authority'] = authority
        if authority == 'local':
            lesson['delivery']['instruction_path'] = None
        else:
            (self.root / 'AGENTS.md').write_text('<!-- session-learning:index -->\n')
        path = self.store(authority) / 'lessons' / (lesson['id'] + '.json')
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(e._json_bytes(lesson))

    def expected(self, source: Any = 'catalog', catalog='loaded', fallback='not_attempted'):
        return {'source': source, 'catalog_status': catalog, 'fallback_status': fallback}

    def test_actual_source_matrix_and_diagnostics_toggle_preserve_selection(self):
        # Keep the fixture rooted here even when the project store is absent.
        (self.root / '.git').mkdir()
        cases = ['valid', 'empty', 'missing', 'invalid', 'unsupported', 'stale',
                 'empty_transactions', 'blocked', 'missing_empty_transactions',
                 'missing_blocked', 'failed', 'absent']
        for authority in ('project', 'local'):
            for case in cases:
                with self.subTest(authority=authority, case=case):
                    # Isolate every observation without touching a real store.
                    self.data = self.root.parent / f"host-data-{authority}-{case}"
                    for name in ('project', 'local'):
                        shutil.rmtree(self.store(name), ignore_errors=True)
                    self.seed(authority='project', count=0)
                    self.seed(authority='local', count=0)
                    store = self.store(authority)
                    self.seed(authority=authority)
                    expected = self.expected()
                    if case in {'empty', 'empty_transactions'}:
                        self.canonical(authority)
                        self.seed(authority=authority, count=0)
                    if case in {'missing', 'invalid', 'unsupported', 'failed'}:
                        self.canonical(authority)
                        expected = self.expected('canonical_fallback', 'missing', 'loaded')
                    if case in {'missing', 'failed', 'missing_empty_transactions', 'missing_blocked'}:
                        (store / 'retrieval.json').unlink()
                    if case in {'invalid', 'unsupported'}:
                        (store / 'retrieval.json').write_text('SECRET_INVALID' if case == 'invalid' else '{"schema_version":999}')
                        expected['catalog_status'] = 'invalid'
                    if case == 'stale':
                        self.canonical(authority)
                        # Well formatted catalog differs from canonical; no freshness scan.
                    if case in {'empty_transactions', 'blocked', 'missing_empty_transactions', 'missing_blocked'}:
                        transactions = store / '.transactions'
                        transactions.mkdir()
                        if case in {'blocked', 'missing_blocked'}:
                            (transactions / 'pending').write_text('SECRET_TRANSACTION')
                            expected = self.expected('none', 'transaction_blocked', 'not_attempted')
                        if case in {'missing_empty_transactions', 'missing_blocked'}:
                            expected = self.expected('none', 'missing' if case == 'missing_empty_transactions' else 'transaction_blocked', 'transaction_blocked')
                    if case == 'failed':
                        next((store / 'lessons').glob('*.json')).write_text('SECRET_FAILURE')
                        expected = self.expected('none', 'missing', 'failed')
                    if case == 'absent':
                        shutil.rmtree(store)
                        if authority == 'local':
                            # Canonical inputs absent, but explicitly ready; unready is tested separately.
                            e.init_user_store(self.root, home_dir=self.home)
                        expected = self.expected('canonical_fallback', 'missing', 'loaded')
                    self.settings(retrieval_diagnostics_enabled=True)
                    before = {p: p.read_bytes() for name in ('project', 'local') for p in self.store(name).rglob('*') if p.is_file()}
                    with mock.patch.object(e, '_load_retrieval_catalog', wraps=e._load_retrieval_catalog) as load, \
                         mock.patch.object(e, '_catalog_from_canonical_lessons', wraps=e._catalog_from_canonical_lessons) as fallback, \
                         mock.patch.object(e, '_validate_current_lesson_record', wraps=e._validate_current_lesson_record) as validate, \
                         mock.patch.object(e, '_hook_context', wraps=e._hook_context) as context, \
                         mock.patch.object(e, 'rebuild_index', side_effect=AssertionError('hook rebuild')):
                        enabled = self.hook(session_id=f'{authority}-{case}-on')
                        selected_on = context.call_args
                        on_calls = (load.call_count, fallback.call_count, validate.call_count)
                        self.assertEqual(int(case in {'missing', 'invalid', 'unsupported', 'failed', 'absent'}), fallback.call_count)
                        self.assertEqual(int(case in {'missing', 'invalid', 'unsupported'}), validate.call_count)
                        event = self.report()['events'][0]
                        self.assertEqual(2, event['schema_version'])
                        self.assertEqual(expected, event['catalog_sources'][authority])
                        self.assertEqual(2, load.call_count)
                        self.settings(retrieval_diagnostics_enabled=False)
                        load.reset_mock(); fallback.reset_mock(); validate.reset_mock()
                        disabled = self.hook(session_id=f'{authority}-{case}-off')
                        self.assertEqual(selected_on, context.call_args)
                        self.assertEqual(on_calls, (load.call_count, fallback.call_count, validate.call_count))
                        self.assertTrue(all('source_status' not in c.kwargs for c in load.call_args_list))
                    self.assertEqual(enabled, disabled)
                    for path, raw in before.items():
                        if path.name != 'config.json':
                            self.assertEqual(raw, path.read_bytes())
                    self.assertEqual(1, event['algorithm_version'])
                    # Catalog count/identities continue to describe the actual selected view.
                    emitted = event['counts'].get('emitted', 0)
                    self.assertEqual(emitted > 0, bool(enabled))

    def test_mixed_schema_one_and_two_preserve_counts_and_legacy_unknown(self):
        self.hook()
        path = next(self.data.glob('retrieval-*.jsonl'))
        new = json.loads(path.read_text())
        self.assertEqual(2, new['schema_version'])
        old = {k: v for k, v in new.items() if k != 'catalog_sources'}
        old['schema_version'] = 1
        path.write_text('\n'.join(json.dumps(v) for v in (old, new)) + '\n')
        before = self.snapshot()
        report = self.report(limit=0)
        self.assertEqual(2, report['observed_events'])
        self.assertEqual({'emitted': 2}, report['decision_counts'])
        self.assertEqual({'catalog': 1, 'unknown': 1}, report['catalog_source_counts']['project'])
        self.assertEqual({'canonical_fallback': 1, 'unknown': 1}, report['catalog_source_counts']['local'])
        events = self.report()['events']
        self.assertEqual(self.expected('unknown', 'unknown', 'unknown'), events[0]['catalog_sources']['project'])
        self.assertEqual(old['catalog_fingerprint'], events[0]['catalog_fingerprint'])
        self.assertEqual(before, self.snapshot())
        self.assertEqual(report, self.ext.activity(self.engine, self.root, home=self.home, data_dir=self.data)['retrieval_diagnostics'])

    def test_strict_new_metadata_rejects_corruption_without_echo(self):
        self.hook()
        path = next(self.data.glob('retrieval-*.jsonl'))
        valid = json.loads(path.read_text())
        self.assertIn('catalog_sources', valid)
        bad = []
        for value in (None, [], {'project': self.expected()},
                      {'project': self.expected(), 'local': self.expected(), 'SECRET': {}},
                      {'project': {**self.expected(), 'private_path': 'SECRET'}, 'local': self.expected()},
                      {'project': self.expected(catalog='SECRET'), 'local': self.expected()},
                      {'project': self.expected(source=True), 'local': self.expected()},
                      {'project': self.expected(source=[]), 'local': self.expected()}):
            bad.append({**valid, 'catalog_sources': value})
        unknown = {**valid, 'schema_version': 3}
        old_extra = {**valid, 'schema_version': 1}
        path.write_text('\n'.join(json.dumps(v) for v in [valid, *bad, unknown, old_extra]) + '\n')
        before = self.snapshot()
        report = self.report()
        self.assertEqual(1, report['observed_events'])
        self.assertEqual(len(bad) + 2, report['invalid_records_or_files'])
        self.assertNotIn('SECRET', json.dumps(report))
        self.assertEqual(before, self.snapshot())

    def test_summary_disclaims_current_health_and_source_freshness(self):
        self.hook()
        coverage = self.report(limit=0)['coverage']
        self.assertIn('not current health or freshness', coverage)

    def test_observed_transaction_read_failure_is_unavailable_without_audit(self):
        for authority in ('project', 'local'):
            with self.subTest(authority=authority):
                self.seed(authority=authority)
                transactions = self.store(authority) / '.transactions'
                transactions.mkdir()
                original = Path.iterdir

                def observed(path):
                    if path == transactions:
                        raise PermissionError('SECRET_PRIVATE_PATH')
                    return original(path)

                with mock.patch.object(Path, 'iterdir', observed), \
                     mock.patch.object(e, '_catalog_from_canonical_lessons', wraps=e._catalog_from_canonical_lessons) as fallback:
                    self.hook(session_id=f'unavailable-{authority}')
                event = self.report()['events'][0]
                self.assertEqual(self.expected('none', 'unavailable'), event['catalog_sources'][authority])
                self.assertEqual(int(authority == 'project'), fallback.call_count)
                self.assertNotIn('SECRET', json.dumps(self.report()))

    def test_direct_loader_and_recorder_defaults_remain_usable(self):
        self.assertTrue(e._load_retrieval_catalog(self.store('project'), 'project'))
        self.ext.record_retrieval_diagnostics(self.engine, self.root, home=self.home, data_dir=self.data,
            host='codex', event='UserPromptSubmit', mode='scored', config=e.DEFAULT_CONFIG, active=[], decisions=[])
        event = self.report()['events'][0]
        self.assertEqual(self.expected('unknown', 'unknown', 'unknown'), event['catalog_sources']['project'])


if __name__ == '__main__':
    unittest.main()
