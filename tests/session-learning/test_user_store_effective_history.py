"""Qualified history construction/lookup and actual explicit caller contracts.

Original Step-A RED/characterization selectors are retained and extended below.
Only MODULES are imported; existing TestCases are composed with cleanup.
"""
import copy
import hashlib
import importlib.util
import json
from pathlib import Path
import unittest
from typing import Any
from unittest import mock


def history_module():
    path = Path(producers.e.__file__).with_name('session_learning_effective_history.py')
    spec = importlib.util.spec_from_file_location('isolated_effective_history', path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def annotated(case, *, authority='local', legacy=False, confirmation=False):
    fixture = interrupted_current(case, authority=authority, legacy=legacy, confirmation=confirmation)
    plan = fixture.approve(fixture.build())
    return materialize(case, fixture, plan)


def materialize(case, fixture, plan):
    case.assertTrue(fixture.m.validate_plan(plan, home_dir=fixture.home)['complete'])
    h = history_module()
    raw = producers.e._json_bytes(plan)
    approved = hashlib.sha256(raw).hexdigest()
    job = fixture.m._hash(['session-learning-coordinator-v1', approved, str(fixture.home)])
    before = fixture.snapshot()
    built = h.derive_generation(plan, home=fixture.home, job_id=job,
                                approved_plan_file_sha256=approved)
    case.assertEqual(before, fixture.snapshot())
    # Synthetic materialization ONLY: no production publisher/phase admission.
    base = fixture.home / '.agents/session-learning/migrations-v1'
    for relative, content in built.files:
        path = base / relative
        path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        path.write_bytes(content); path.chmod(0o600)
    return fixture, h, built


def rehash_entry(fixture, h, mutate):
    base = fixture.home / '.agents/session-learning/migrations-v1/history'
    pointer = json.loads((base / 'active.json').read_bytes())
    generation = base / 'generations' / pointer['generation']
    manifest = json.loads((generation / 'contexts.json').read_bytes())
    cid = h._identity(context(fixture))
    index = json.loads((generation / 'contexts' / (cid + '.json')).read_bytes())
    eid = index['by_draft'][fixture.pending.stem]
    entry_path = generation / 'entries' / (eid + '.json')
    entry = json.loads(entry_path.read_bytes()); mutate(entry)
    raw = h._json_bytes(entry); entry_path.write_bytes(raw)
    index['entries'][eid]['entry_sha256'] = h._sha(raw)
    raw = h._json_bytes(index); (generation / 'contexts' / (cid + '.json')).write_bytes(raw)
    manifest['contexts'][cid]['index_sha256'] = h._sha(raw)
    raw = h._json_bytes(manifest); (generation / 'contexts.json').write_bytes(raw)
    pointer['contexts_sha256'] = h._sha(raw)
    (base / 'active.json').write_bytes(h._json_bytes(pointer))


def context(fixture):
    return {'partition': fixture.partition, 'origin_root': str(fixture.root)}


class QualifiedHistoryTests(unittest.TestCase):
    def test_supported_links_and_complete_qualified_maps(self):
        fixture, h, built = annotated(self)
        before = fixture.snapshot()
        found = h.lookup_effective_history(fixture.home, context(fixture), draft_id=fixture.pending.stem)
        self.assertEqual('present', found['outcome'])
        entry = found['entry']
        self.assertEqual(5, entry['link_schema_version'])
        self.assertEqual('historical-committed-unfinalized', entry['historical_status'])
        self.assertTrue(entry['effective_terminal'])
        self.assertEqual(producers.e.canonical_record_sha256(json.loads(fixture.pending.read_bytes())),
                         entry['producer_input']['draft_sha256'])
        self.assertEqual('absent-in-complete-map', h.lookup_effective_history(
            fixture.home, {**context(fixture), 'origin_root': str(fixture.base)},
            draft_id=fixture.pending.stem)['outcome'])
        self.assertEqual(before, fixture.snapshot())
        original_raw = fixture.pending.read_bytes()
        fixture.pending.write_bytes(original_raw + b' ')
        self.assertEqual(producers.e.canonical_record_sha256(json.loads(original_raw)),
                         producers.e.canonical_record_sha256(json.loads(fixture.pending.read_bytes())))
        self.assertEqual('invalid-present-history', h.lookup_effective_history(
            fixture.home, context(fixture), draft_id=fixture.pending.stem)['outcome'])
        fixture.pending.write_bytes(original_raw)
        observed = {(5, 'current-retained-v1'), (4, 'current-retained-v1')}
        for authority, legacy in (('project', False), ('local', True), ('project', True)):
            with self.subTest(authority=authority, legacy=legacy):
                other, oh, ob = annotated(self, authority=authority, legacy=legacy, confirmation=True)
                for relative, raw in ob.files:
                    if '/entries/' not in relative: continue
                    entry = json.loads(raw)
                    result = oh.lookup_effective_history(other.home,
                        {'partition': entry['context']['partition'], 'origin_root': entry['context']['origin_root']},
                        draft_id=entry['draft']['id'])
                    if result['outcome'] != 'present':
                        # Report the precise synthetic-fixture validation gate.
                        oh._entry(entry, ob.generation,
                                  {'partition': entry['context']['partition'], 'origin_root': entry['context']['origin_root']},
                                  Path(relative).stem)
                        oh._selected_evidence(other.home / '.agents/session-learning/migrations-v1', other.home, entry)
                    self.assertEqual('present', result['outcome'])
                    observed.add((entry['link_schema_version'], entry['family']))
                selected = oh.lookup_effective_history(other.home, context(other), draft_id=other.pending.stem)
                self.assertTrue(selected['entry']['source_reference_bindings'])
                self.assertNotEqual(selected['entry']['source_reference_bindings'], selected['entry']['source_result_bindings'])
        self.assertEqual({2, 3, 4, 5}, {v for v, _ in observed})
        old = producers.historical.HistoricalLinkTests(); old.setUp(); self.addCleanup(old.doCleanups)
        old.old_accepted()
        first = old.base / 'first'; first.mkdir()
        second = old.base / 'second'; second.mkdir()
        for disposition in ('held', 'split'):
            with self.subTest(disposition=disposition):
                plan = old.build(project_roots={'one': first, 'two': second})
                if disposition == 'held':
                    for record in plan['records']:
                        record['review'] = {'disposition': 'hold', 'reason': 'Keep private', 'targets': []}
                else:
                    old.review(plan, 'project', 'one')
                    for record in plan['records']:
                        target = record['review']['targets'][0]; target['payload']['authority'] = 'project'
                        if record['source']['type'] == 'lesson': target['payload']['delivery']['instruction_path'] = 'AGENTS.md'
                        target2 = copy.deepcopy(target); target2['destination'] = 'two'; record['review']['targets'].append(target2)
                old.approve_links(plan); plan['historical_links'][0]['review']['disposition'] = disposition
                old, oh, ob = materialize(self, old, plan)
                entry = next(json.loads(raw) for name, raw in ob.files if '/entries/' in name)
                self.assertEqual(disposition, entry['reviewed_outcomes']['disposition'])
                self.assertEqual('present', oh.lookup_effective_history(old.home,
                    {'partition': entry['context']['partition'], 'origin_root': entry['context']['origin_root']},
                    draft_id=entry['draft']['id'])['outcome'])
        # Same actual archived operation/fingerprint in another explicit source
        # partition remains two qualified associations, not an operation registry.
        source_partition = plan['historical_links'][0]['draft']['partition']
        import shutil
        shutil.copytree(old.sources / source_partition, old.sources / ('f' * 16))
        plan = old.m.build_plan(home_dir=old.home)
        for record in plan['records']:
            record['review'] = {'disposition': 'hold', 'reason': 'Keep each exact partition private', 'targets': []}
        old.approve_links(plan)
        for link in plan['historical_links']: link['review']['disposition'] = 'held'
        old, oh, ob = materialize(self, old, plan)
        entries = [json.loads(raw) for name, raw in ob.files if '/entries/' in name]
        self.assertEqual(2, len(entries))
        self.assertEqual(1, len({entry['qualified_receipt_identity']['operation_id'] for entry in entries}))
        self.assertEqual(1, len({entry['qualified_receipt_identity']['manifest_fingerprint'] for entry in entries}))
        for entry in entries:
            found = oh.lookup_effective_history(old.home,
                {'partition': entry['context']['partition'], 'origin_root': None},
                operation_id=entry['qualified_receipt_identity']['operation_id'])
            self.assertEqual('present', found['outcome'])
            self.assertEqual(entry['context']['partition'], found['entry']['qualified_receipt_identity']['partition'])
        # A genuine accepted legacy project with no declared origin remains an
        # unverified private hold, accessible only through exact null inspection.
        other = producers.projects.ProjectOriginTests(); other.setUp(); self.addCleanup(other.doCleanups)
        other.old_project()
        plan = other.approve(other.build(False), False)
        other, oh, ob = materialize(self, other, plan)
        entry = next(json.loads(raw) for name, raw in ob.files if '/entries/' in name)
        self.assertIsNone(entry['qualified_receipt_identity']); self.assertIsNone(entry['producer_input'])
        self.assertEqual('unverified', entry['verification'])
        self.assertEqual('present', oh.lookup_effective_history(other.home,
            {'partition': other.partition, 'origin_root': None}, draft_id=entry['draft']['id'])['outcome'])
        self.assertEqual('absent-in-complete-map', oh.lookup_effective_history(other.home,
            {'partition': other.partition, 'origin_root': str(other.root)}, draft_id=entry['draft']['id'])['outcome'])

    def test_caps_closed_maps_and_exact_bounded_lookup(self):
        fixture, h, built = annotated(self)
        with mock.patch.object(h, '_read', wraps=h._read) as reads, \
             mock.patch.object(Path, 'glob', side_effect=AssertionError('history scan')), \
             mock.patch.object(Path, 'rglob', side_effect=AssertionError('history scan')), \
             mock.patch.object(producers.e, 'writer_lock', side_effect=AssertionError('history lock')), \
             mock.patch.object(producers.e, 'recover_transactions', side_effect=AssertionError('history recovery')):
            self.assertEqual('present', h.lookup_effective_history(
                fixture.home, context(fixture), draft_id=fixture.pending.stem)['outcome'])
        self.assertLessEqual(reads.call_count, 10)
        read_names = [str(call.args[0]) for call in reads.call_args_list]
        self.assertEqual(1, sum('/entries/' in path for path in read_names))
        self.assertEqual(1, sum('/contexts/' in path for path in read_names))
        # Cheap exact/+1 serialized caps; each actual reader uses cap+1, not
        # unbounded read followed by parse. No producer permutation needed.
        probe = fixture.base / 'cap-probe'
        for cap in (h.POINTER_BYTES, h.CONTEXTS_BYTES, h.INDEX_BYTES, h.ENTRY_BYTES, h.DRAFT_BYTES, h.SOURCE_BYTES):
            with self.subTest(cap=cap):
                raw = b'{}' + b' ' * (cap - 2); probe.write_bytes(raw)
                self.assertEqual(raw, h._read(probe, cap)); self.assertEqual({}, h._closed(raw, cap))
                probe.write_bytes(raw + b' ')
                with self.assertRaises(ValueError): h._read(probe, cap)
                with self.assertRaises(ValueError): h._closed(raw + b' ', cap)
        for bad in (b'{"a":1,"a":2}', b'{"a":NaN}', b'{"a":1e9999}'):
            with self.assertRaises(ValueError): h._closed(bad, h.ENTRY_BYTES)
        self.assertEqual(built.files, h.preflight_file_union(built.files, built.files))
        with self.assertRaises(ValueError): h.preflight_file_union({'a': b'a'}, {'a': b'b'})
        with self.assertRaises(ValueError): h.preflight_file_union({'a': b'a', 'a/b': b'b'})
        fanout = {'blobs/' + format(n, '064x'): b'' for n in range(h.MAX_ENTRIES)}
        h.preflight_file_union(fanout)
        fanout['blobs/' + 'f' * 64] = b''
        with self.assertRaises(ValueError): h.preflight_file_union(fanout)
        generation = built.generation
        manifest_value = {'schema_version': 1, 'generation': generation, 'complete': True, 'contexts': {}}
        for n in range(h.MAX_CONTEXTS):
            identity = {'partition': format(n, '016x'), 'origin_root': None}
            manifest_value['contexts'][h._identity(identity)] = {'identity': identity, 'index_sha256': 'a' * 64}
        h._manifest(manifest_value, generation)
        identity = {'partition': format(h.MAX_CONTEXTS, '016x'), 'origin_root': None}
        manifest_value['contexts'][h._identity(identity)] = {'identity': identity, 'index_sha256': 'a' * 64}
        with self.assertRaises(ValueError): h._manifest(manifest_value, generation)
        index = dict(schema_version=1, generation=generation, context_id=h._identity(context(fixture)),
                     identity=context(fixture), complete=True, entries={}, by_draft={}, by_operation={})
        for n in range(h.MAX_ENTRIES):
            draft = 'draft.fixture-' + str(n); op = 'accept.' + format(n, '024x')
            eid = h._hash([index['context_id'], draft, op])
            index['entries'][eid] = {'entry_sha256': 'a' * 64}
            index['by_draft'][draft] = eid; index['by_operation'][op] = eid
        h._index(index, generation, context(fixture))
        for field in ('entries', 'by_draft', 'by_operation'):
            bad = copy.deepcopy(index); bad[field]['extra'] = 'a' * 64
            with self.assertRaises(ValueError): h._index(bad, generation, context(fixture))
        for field, value in (('complete', False), ('schema_version', True), ('generation', 'b' * 64)):
            bad = copy.deepcopy(index); bad[field] = value
            with self.assertRaises(ValueError): h._index(bad, generation, context(fixture))
        original_files = dict(built.files)
        base = fixture.home / '.agents/session-learning/migrations-v1'
        for mutate in (
            lambda entry: entry.update(schema_version=True),
            lambda entry: entry.update(extra='closed'),
            lambda entry: entry['context'].update(origin_root=str(fixture.base)),
            lambda entry: entry['qualified_receipt_identity']['canonical_domain'].update(store=str(fixture.base)),
            lambda entry: entry['producer_input'].update(operation_id='accept.' + '0' * 24),
            lambda entry: entry.update(source_reference_bindings=[{**entry['source_result_bindings'][0], 'id': 'other'}]),
            lambda entry: entry['context'].update(origin_directory_bindings=[]),
        ):
            rehash_entry(fixture, h, mutate)
            self.assertEqual('invalid-present-history', h.lookup_effective_history(
                fixture.home, context(fixture), draft_id=fixture.pending.stem)['outcome'])
            for relative, raw in original_files.items(): (base / relative).write_bytes(raw)
        # A same-operation/fingerprint receipt copied to another canonical
        # domain cannot substitute for the unchanged actual current wrapper.
        foreign = fixture.base / 'foreign-canonical'; (foreign / 'receipts').mkdir(parents=True)
        (foreign / 'receipts' / fixture.handoff.name).write_bytes((fixture.store / 'receipts' / fixture.handoff.name).read_bytes())
        def foreign_domain(entry):
            domain = {'authority': 'local', 'store': str(foreign),
                      'canonical_binding': h._hash({'authority': 'local', 'canonical': str(foreign)})}
            entry['qualified_receipt_identity']['canonical_domain'] = domain
            for source in entry['source_result_bindings'] + entry['source_reference_bindings']:
                source['canonical_domain'] = domain
            entry['reviewed_outcomes']['outcomes']['result_sources'] = copy.deepcopy(entry['source_result_bindings'])
            entry['reviewed_outcomes']['outcomes']['reference_sources'] = copy.deepcopy(entry['source_reference_bindings'])
            pins = entry['context']['origin_directory_bindings']
            entry['context']['origin_directory_bindings'] = [pin for pin in pins if pin['root'] != str(fixture.store)]
            entry['context']['origin_directory_bindings'].append(h._capture_directories(foreign, ['receipts']))
        rehash_entry(fixture, h, foreign_domain)
        self.assertEqual('invalid-present-history', h.lookup_effective_history(
            fixture.home, context(fixture), draft_id=fixture.pending.stem)['outcome'])
        for relative, raw in original_files.items(): (base / relative).write_bytes(raw)
        # Missing any referenced level is invalid, not a negative cache.
        cid = h._identity(context(fixture))
        selected_index = json.loads((base / ('history/generations/' + built.generation + '/contexts/' + cid + '.json')).read_bytes())
        eid = selected_index['by_draft'][fixture.pending.stem]
        for relative in ('history/generations/' + built.generation + '/contexts.json',
                         'history/generations/' + built.generation + '/contexts/' + cid + '.json',
                         'history/generations/' + built.generation + '/entries/' + eid + '.json'):
            path = base / relative; raw = path.read_bytes(); path.unlink()
            self.assertEqual('invalid-present-history', h.lookup_effective_history(
                fixture.home, context(fixture), draft_id=fixture.pending.stem)['outcome'])
            path.write_bytes(raw)
        pointer = fixture.home / '.agents/session-learning/migrations-v1/history/active.json'
        raw = pointer.read_bytes()
        for bad in (b'{"schema_version":true}', b'{"schema_version":1,"schema_version":1}',
                    b'{"x":NaN}', raw + b' ' * h.POINTER_BYTES):
            with self.subTest(bad=bad[:40]):
                pointer.write_bytes(bad)
                self.assertEqual('invalid-present-history', h.lookup_effective_history(
                    fixture.home, context(fixture), draft_id=fixture.pending.stem)['outcome'])
        pointer.write_bytes(raw)
        manifest = next(p for p, _ in built.files if p.endswith('/contexts.json'))
        (pointer.parent.parent / manifest).unlink()
        self.assertEqual('invalid-present-history', h.lookup_effective_history(
            fixture.home, context(fixture), draft_id=fixture.pending.stem)['outcome'])
        pointer.unlink()
        self.assertEqual('annotations-unavailable', h.lookup_effective_history(
            fixture.home, context(fixture), draft_id=fixture.pending.stem)['outcome'])

    def test_original_blob_and_later_bookkeeping_are_distinct(self):
        fixture, h, built = annotated(self)
        prepared = json.loads(fixture.handoff.read_bytes())
        x = producers.e._extensions()
        result = x.complete_acceptance(producers.e, fixture.root, prepared, home=fixture.home,
                                       data_dir=fixture.base / 'data')
        self.assertTrue(result['canonical']['replayed'])
        found = h.lookup_effective_history(fixture.home, context(fixture), draft_id=fixture.pending.stem)
        self.assertEqual('present', found['outcome'])
        self.assertEqual('bookkept-current-receipt-v1', found['bookkeeping'])
        raw = fixture.pending.read_bytes()
        current = json.loads(raw); current['source']['event_ids'] = ['edited-fixture']
        fixture.pending.write_bytes(producers.e._json_bytes(current))
        self.assertEqual('invalid-present-history', h.lookup_effective_history(
            fixture.home, context(fixture), draft_id=fixture.pending.stem)['outcome'])
        fixture.pending.write_bytes(raw)
        current_good = fixture.pending.read_bytes()
        for field, bad in (('review_reason', 'confirmation' if prepared['reason'] != 'confirmation' else 'useful_new'),
                           ('updated_at', 'not-a-timestamp'), ('updated_at', '2026-12-01T00:00:00'),
                           ('accepted', {**json.loads(current_good)['accepted'], 'resulting_ids': ['other-fixture']})):
            current = json.loads(current_good); current[field] = bad
            fixture.pending.write_bytes(producers.e._json_bytes(current))
            self.assertEqual('invalid-present-history', h.lookup_effective_history(
                fixture.home, context(fixture), draft_id=fixture.pending.stem)['outcome'])
        fixture.pending.write_bytes(current_good)
        # Display does not eternally pin endpoint bytes. This is not coordinator
        # resume permission; its exact original world still detects source edits.
        endpoint = fixture.store / next(source['path'] for source in found['entry']['source_result_bindings']
                                        if source['type'] == 'lesson')
        value = json.loads(endpoint.read_bytes()); value['title'] += ' maintained'
        endpoint.write_bytes(producers.e._json_bytes(value))
        self.assertEqual('present', h.lookup_effective_history(
            fixture.home, context(fixture), draft_id=fixture.pending.stem)['outcome'])
        entry = found['entry']
        blob = fixture.home / '.agents/session-learning/migrations-v1/jobs' / entry['job_id'] / 'blobs' / entry['draft']['blob_sha256']
        original_blob = blob.read_bytes(); blob.write_bytes(original_blob + b' ')
        self.assertEqual('invalid-present-history', h.lookup_effective_history(
            fixture.home, context(fixture), draft_id=fixture.pending.stem)['outcome'])
        blob.unlink()
        self.assertEqual('invalid-present-history', h.lookup_effective_history(
            fixture.home, context(fixture), draft_id=fixture.pending.stem)['outcome'])

import test_user_store_unfinalized_links as producers


def interrupted_current(case, *, authority='local', legacy=False, confirmation=False):
    fixture = producers.UnfinalizedLinkTests()
    fixture.setUp()
    case.addCleanup(fixture.doCleanups)
    fixture.fixture(authority=authority, legacy=legacy, confirmation=confirmation)
    plan = fixture.approve(fixture.build())
    case.assertTrue(fixture.m.validate_plan(plan, home_dir=fixture.home)['complete'])
    link = fixture.pending_link(plan)
    case.assertEqual(5, link['link_schema_version'])
    case.assertEqual('legacy-local-incoming-v1' if legacy and authority == 'local' else
                     'legacy-project-retained-v1' if legacy else 'current-retained-v1', link['family'])
    case.assertEqual('committed-unfinalized', link['acceptance_state'])
    return fixture


def subtree(path):
    return {p.relative_to(path).as_posix(): p.read_bytes()
            for p in path.rglob('*') if p.is_file()}


def accepted_legacy(case, *, history=True):
    fixture: Any = producers.historical.HistoricalLinkTests()
    fixture.setUp(); case.addCleanup(fixture.doCleanups)
    fixture.pending = fixture.old_accepted()
    fixture.partition = producers.e.project_key(fixture.root)
    case.assertEqual('accepted', json.loads(fixture.pending.read_bytes())['disposition'])
    if history:
        plan = fixture.m.build_plan(home_dir=fixture.home,
                                   source_project_roots={fixture.partition: fixture.root})
        for record in plan['records']:
            record['review'] = {'disposition': 'hold', 'reason': 'Preserve private history', 'targets': []}
        fixture.approve_links(plan)
        for link in plan['historical_links']:
            link['review']['disposition'] = 'held'
        materialize(case, fixture, plan)
    return fixture


def preserved_nodes(fixture):
    # Exact protected source/private/canonical bytes and physical identities;
    # the escaped route itself is recorded without following its target.
    return {p.relative_to(fixture.base).as_posix():
            (p.lstat().st_dev, p.lstat().st_ino, p.lstat().st_mode,
             str(p.readlink()) if p.is_symlink() else p.read_bytes() if p.is_file() else None)
            for parent in (fixture.home, fixture.root) for p in (parent, *parent.rglob('*'))}


class EffectiveHistoryCallerTests(unittest.TestCase):
    def test_accepted_legacy_history_precedes_current_receipt_route(self):
        fixture = accepted_legacy(self)
        e = producers.e; x = e._extensions()
        record = json.loads(fixture.pending.read_bytes())
        store = e.store_path(fixture.root, authority='local', home_dir=fixture.home)
        store.mkdir(parents=True)
        outside = fixture.base / 'outside-receipts'; outside.mkdir()
        (store / 'receipts').symlink_to(outside, target_is_directory=True)
        with self.assertRaises(ValueError):
            x.receipt_path(e, fixture.root, 'local', record['accepted']['operation_id'], fixture.home)
        self.assertEqual('present', x.effective_history(e, fixture.root,
            home=fixture.home, draft_id=record['id'])['outcome'])
        before = preserved_nodes(fixture)
        with mock.patch.object(x, 'receipt_path', side_effect=AssertionError('current receipt route consulted')):
            selected = x.read_draft(e, fixture.root, record['id'], home=fixture.home)
            views, issues = x.drafts(e, fixture.root, fixture.home, views=True)
            raw_records, raw_issues = x.drafts(e, fixture.root, fixture.home)
            pending = x.pending(e, fixture.root, home=fixture.home)
            overview = x.draft_overview(e, fixture.root, home=fixture.home)
        self.assertEqual(before, preserved_nodes(fixture))
        self.assertEqual(record, selected['record'])
        self.assertEqual(e.canonical_record_sha256(record), selected['expected_sha256'])
        self.assertEqual('historical-accepted', selected['effective_history']['historical_status'])
        self.assertEqual([record], raw_records); self.assertFalse(raw_issues)
        self.assertEqual([record], [v['record'] for v in views]); self.assertFalse(issues)
        for report in (pending, overview):
            self.assertFalse(report['issues'])
            self.assertEqual({'accepted': 1}, report['draft_dispositions'])
            self.assertEqual(1, report['historical_terminal'])
            self.assertEqual({'historical-accepted': 1}, report['historical_statuses'])
        self.assertEqual([], pending['items']); self.assertEqual(0, overview['reviewable'])

    def test_accepted_without_history_keeps_current_receipt_confinement(self):
        fixture = accepted_legacy(self, history=False)
        e = producers.e; x = e._extensions()
        record = json.loads(fixture.pending.read_bytes())
        before = preserved_nodes(fixture)
        with mock.patch.object(x, 'receipt_path', wraps=x.receipt_path) as route:
            selected = x.read_draft(e, fixture.root, record['id'], home=fixture.home)
        route.assert_called_once_with(e, fixture.root, 'local', record['accepted']['operation_id'], fixture.home)
        self.assertEqual('annotations-unavailable', selected['effective_history']['outcome'])
        self.assertEqual(record, selected['record'])
        self.assertEqual(before, preserved_nodes(fixture))
        store = e.store_path(fixture.root, authority='local', home_dir=fixture.home)
        store.mkdir(parents=True)
        outside = fixture.base / 'outside-receipts'; outside.mkdir()
        (store / 'receipts').symlink_to(outside, target_is_directory=True)
        before = preserved_nodes(fixture)
        with mock.patch.object(x, 'receipt_path', wraps=x.receipt_path) as route:
            with self.assertRaises(ValueError):
                x.read_draft(e, fixture.root, record['id'], home=fixture.home)
            records, issues = x.drafts(e, fixture.root, fixture.home)
        self.assertEqual(2, route.call_count)
        self.assertFalse(records); self.assertTrue(issues)
        self.assertEqual(before, preserved_nodes(fixture))

    def test_accepted_invalid_present_history_keeps_maintenance_visible(self):
        fixture = accepted_legacy(self)
        e = producers.e; x = e._extensions()
        pointer = fixture.home / '.agents/session-learning/migrations-v1/history/active.json'
        pointer.write_bytes(b'{"schema_version":1,"generation":')
        record = json.loads(fixture.pending.read_bytes())
        before = preserved_nodes(fixture)
        with mock.patch.object(x, 'receipt_path', side_effect=AssertionError('current receipt masks maintenance')):
            views, issues = x.drafts(e, fixture.root, fixture.home, views=True)
            pending = x.pending(e, fixture.root, home=fixture.home)
            overview = x.draft_overview(e, fixture.root, home=fixture.home)
            with self.assertRaisesRegex(ValueError, 'reviewed maintenance'):
                x.read_draft(e, fixture.root, record['id'], home=fixture.home)
        self.assertEqual(before, preserved_nodes(fixture))
        self.assertEqual([record], [v['record'] for v in views])
        self.assertEqual('invalid-present-history', views[0]['effective_history']['outcome'])
        for report_issues in (issues, pending['issues'], overview['issues']):
            self.assertTrue(report_issues)
            self.assertEqual('effective-history', report_issues[0]['kind'])
        self.assertEqual({'accepted': 1}, pending['draft_dispositions'])
        self.assertFalse(pending['items'])

    def test_actual_read_list_counts_and_cli_preserve_sources(self):
        fixture, h, built = annotated(self)
        e = producers.e; x = e._extensions()
        raw = fixture.pending.read_bytes(); record = json.loads(raw)
        self.assertEqual('present', h.lookup_effective_history(
            fixture.home, context(fixture), draft_id=record['id'])['outcome'])
        before = fixture.snapshot()
        selected = fixture.cli('read-draft', record['id'])
        pending = fixture.cli('pending-drafts', '--summary')
        detail = x.pending(e, fixture.root, home=fixture.home)
        overview = x.draft_overview(e, fixture.root, home=fixture.home)
        preflight = e.retrospective_context(fixture.root, 'fixture', home_dir=fixture.home)
        self.assertEqual(overview, preflight['drafts'])
        activity = x.activity(e, fixture.root, home=fixture.home, data_dir=fixture.base / 'data')
        self.assertEqual(before, fixture.snapshot())
        self.assertEqual(record, selected['record'])
        self.assertEqual(e.canonical_record_sha256(record), selected['expected_sha256'])
        self.assertNotIn(record['id'], [v['id'] for v in pending['items']],
                         'valid historical committed-unfinalized work is not actionable')
        self.assertNotIn(record['id'], [v['id'] for v in detail['items']])
        self.assertEqual('historical-committed-unfinalized', selected['effective_history']['historical_status'])
        self.assertEqual(0, overview['interrupted_acceptance'])
        for report in (overview, activity, pending, detail):
            self.assertEqual(1, report['historical_statuses']['historical-committed-unfinalized'])
            self.assertTrue(report['historical_outcomes'])
        self.assertEqual(1, activity['draft_dispositions']['pending'])
        self.assertNotIn(record['id'], [v['id'] for v in activity['oldest_reviewable']])
        value = {k: record[k] for k in ('target_authority','source','signal','observation','proposed_guidance','verification_gaps')}
        duplicate = x.save_draft(e, fixture.root, value, home=fixture.home, data_dir=fixture.base / 'data')
        self.assertEqual('historical-duplicate', duplicate['reason'])
        self.assertEqual(raw, fixture.pending.read_bytes())

    def test_preparation_review_cancel_and_explicit_receipt_bookkeeping(self):
        fixture, h, built = annotated(self)
        e = producers.e; x = e._extensions()
        original = fixture.pending.read_bytes(); prepared = json.loads(fixture.handoff.read_bytes())
        guard = e.canonical_record_sha256(json.loads(original)); operation = fixture.handoff.stem
        for action in (
            lambda: x.accept_draft(e, fixture.root, fixture.pending.stem, guard, prepared['manifest'], home=fixture.home),
            lambda: x.cancel_acceptance(e, fixture.root, operation, home=fixture.home),
            lambda: x.review_draft(e, fixture.root, fixture.pending.stem, guard, 'dismissed', 'duplicate', home=fixture.home)):
            before = fixture.snapshot()
            with self.assertRaisesRegex(ValueError, 'historical'):
                action()
            self.assertEqual(before, fixture.snapshot())
        canonical = subtree(fixture.store); wrapper = fixture.handoff.read_bytes()
        recovery = x.recover_acceptance(e, fixture.root, home=fixture.home, data_dir=fixture.base / 'data')
        result = next(item for item in recovery['operations'] if item.get('id') == fixture.pending.stem)
        self.assertTrue(result['canonical']['replayed']); self.assertFalse(result['canonical']['changed'])
        self.assertEqual(canonical, subtree(fixture.store)); self.assertEqual(wrapper, fixture.handoff.read_bytes())
        self.assertEqual('bookkept-current-receipt-v1', h.lookup_effective_history(
            fixture.home, context(fixture), draft_id=fixture.pending.stem)['bookkeeping'])
        current = json.loads(fixture.pending.read_bytes()); current['updated_at'] = '2026-12-02T00:00:00+00:00'
        current['review_reason'] = 'confirmation' if prepared['reason'] != 'confirmation' else 'useful_new'
        fixture.pending.write_bytes(e._json_bytes(current))
        with mock.patch.object(e, 'apply_manifest', side_effect=AssertionError('invalid association publication')):
            with self.assertRaisesRegex(ValueError, 'historical'):
                x.complete_acceptance(e, fixture.root, prepared, home=fixture.home)
            recovered = x.recover_acceptance(e, fixture.root, home=fixture.home)
        self.assertTrue(any(v.get('deferred') for v in recovered['operations']))
        # An invalid selected association is not a global annotation fence.
        value = {k: current[k] for k in ('target_authority','source','signal','observation','proposed_guidance','verification_gaps')}
        value = copy.deepcopy(value); value['source']['event_ids'] = ['unrelated-history-fixture']
        value['proposed_guidance']['statement'] += ' Unrelated explicit work.'
        value['observation']['situation'] += ' Unrelated.'
        saved = x.save_draft(e, fixture.root, value, home=fixture.home, data_dir=fixture.base / 'data')
        self.assertTrue(saved['saved'])
        manifest = copy.deepcopy(prepared['manifest'])
        manifest.pop('operation_id')
        manifest['expected_store_revision'] = x.store_revision(e, fixture.root, 'local', fixture.home)
        for change in manifest['changes']:
            identifier = change['json']['id'] + '.unrelated-history'
            change['json']['id'] = identifier
            change['path'] = str(Path(change['path']).with_name(identifier + '.json'))
            if change['json']['record_type'] == 'lesson':
                for provenance in change['json']['provenance']: provenance['evidence_id'] += '.unrelated-history'
        accepted = x.accept_draft(e, fixture.root, saved['id'], saved['expected_sha256'], manifest,
                                 home=fixture.home, data_dir=fixture.base / 'data')
        self.assertEqual('accepted', accepted['disposition']); self.assertTrue(accepted['canonical']['changed'])

    def test_optional_loss_and_hooks_have_no_history_dependency(self):
        fixture, h, built = annotated(self)
        e = producers.e; x = e._extensions()
        pointer = fixture.home / '.agents/session-learning/migrations-v1/history/active.json'
        pointer.unlink()
        self.assertEqual('annotations-unavailable', h.lookup_effective_history(
            fixture.home, context(fixture), draft_id=fixture.pending.stem)['outcome'])
        self.assertIn(fixture.pending.stem, [v['id'] for v in x.pending(e, fixture.root, home=fixture.home)['items']])
        with mock.patch.object(x, 'effective_history', side_effect=AssertionError('hook history IO')):
            e.search_lessons(fixture.root, 'fixture', authority='local', home_dir=fixture.home)
            e.handle_hook_event({'cwd': str(fixture.root), 'session_id': 'history-fixture-hook',
                                 'hook_event_name': 'SessionStart'}, host='claude',
                                home_dir=fixture.home, data_dir=fixture.base / 'hook-data')
        # Additional journal state is NOT an annotation-loss-only scenario.
        # Exercise ordinary recovery before the retained receipt no-op.
        lesson = next((fixture.store / 'lessons').glob('*.json')); original = lesson.read_bytes()
        transaction = fixture.store / '.transactions/history-fixture-journal'
        transaction.mkdir(parents=True)
        (transaction / '0000.bak').write_bytes(original)
        partial = b'partial journal-fixture replacement\n'
        journal = {'transaction_schema_version': 1, 'files': [{
            'path': lesson.relative_to(fixture.store).as_posix(), 'existed': True, 'backup': '0000.bak',
            'original_sha256': hashlib.sha256(original).hexdigest(),
            'replacement_sha256': hashlib.sha256(partial).hexdigest()}]}
        (transaction / 'journal.json').write_text(json.dumps(journal)); lesson.write_bytes(partial)
        recovered = x.recover_acceptance(e, fixture.root, home=fixture.home, data_dir=fixture.base / 'data')
        selected = next(item for item in recovered['operations'] if item.get('id') == fixture.pending.stem)
        self.assertTrue(selected['canonical']['replayed']); self.assertFalse(selected['canonical']['changed'])
        self.assertEqual(original, lesson.read_bytes()); self.assertFalse(transaction.exists())
        # A real archived five-field handoff is not re-signed as modern when
        # annotations disappear; refusal is before canonical publication.
        old = interrupted_current(self, legacy=True)
        prepared = json.loads(old.handoff.read_bytes()); before = old.snapshot()
        with mock.patch.object(e, 'apply_manifest', side_effect=AssertionError('legacy publication')):
            with self.assertRaises(ValueError): x.complete_acceptance(e, old.root, prepared, home=old.home)
        self.assertEqual(before, old.snapshot())

    def test_present_malformed_history_is_not_pending_success(self):
        fixture = interrupted_current(self)
        e = producers.e
        x = e._extensions()  # Use the engine's real dynamic extension loader.
        history = fixture.home / '.agents/session-learning/migrations-v1/history'
        history.mkdir(parents=True, mode=0o700)
        pointer = history / 'active.json'
        pointer.write_bytes(b'{"schema_version":1,"generation":')
        pointer.chmod(0o600)
        original = json.loads(fixture.pending.read_bytes())
        expected = e.canonical_record_sha256(original)
        before = fixture.snapshot()
        # Both API and real CLI are exercised before asserting, so an API RED
        # cannot conceal a broken CLI launch. The fixture CLI supplies explicit
        # --root/--home-dir/--data-dir and scrubbed HOME/USERPROFILE.
        pending = x.pending(e, fixture.root, home=fixture.home, summary=True)
        cli_pending = fixture.cli('pending-drafts', '--summary')
        overview = x.draft_overview(e, fixture.root, home=fixture.home)
        activity = x.activity(e, fixture.root, home=fixture.home, data_dir=fixture.base / 'data')
        try:
            selected = x.read_draft(e, fixture.root, fixture.pending.stem, home=fixture.home)
        except ValueError:
            # A selected read may refuse instead of returning an issue-bearing
            # projection. Exact refusal diagnostics are a separate later case.
            selected = None
        self.assertEqual(before, fixture.snapshot())
        self.assertEqual(original, json.loads(fixture.pending.read_bytes()))
        self.assertEqual(expected, e.canonical_record_sha256(original))
        self.assertTrue(e.retrospective_context(fixture.root, 'fixture', home_dir=fixture.home)['drafts']['issues'])
        if selected is not None:
            self.assertEqual(original, selected['record'])
            self.assertEqual(expected, selected['expected_sha256'])
        for surface, result in (('pending-api', pending), ('pending-cli', cli_pending),
                                ('overview', overview), ('activity', activity)):
            with self.subTest(surface=surface):
                self.assertTrue(result['issues'],
                                'present invalid history must not silently become pending/no-history success')
        # A malformed required map must remain visible even with no encountered
        # drafts; no global entry scan is needed to validate its closed maps.
        files = list(fixture.pending.parent.glob('draft.*.json'))
        saved = [(path, path.read_bytes()) for path in files]
        try:
            for path, _ in saved: path.unlink()
            self.assertTrue(x.pending(e, fixture.root, home=fixture.home)['issues'])
        finally:
            for path, raw in saved: path.write_bytes(raw)

    def test_optional_pointer_absence_preserves_explicit_receipt_noop_bookkeeping(self):
        fixture = interrupted_current(self)
        e = producers.e
        x = e._extensions()
        prepared = json.loads(fixture.handoff.read_bytes())
        pointer = fixture.home / '.agents/session-learning/migrations-v1/history/active.json'
        self.assertFalse(pointer.exists())
        self.assertFalse(any((fixture.store / '.transactions').glob('*')))
        canonical_before = subtree(fixture.store)
        original = fixture.pending.read_bytes()
        raw = json.loads(original)
        wrapper = fixture.handoff.read_bytes()
        # Absence is only annotation loss/unavailability. It does not remove
        # the real same-domain receipt created by the interrupted producer.
        receipt = fixture.store / 'receipts' / fixture.handoff.name
        self.assertTrue(receipt.is_file())
        selected = fixture.cli('read-draft', fixture.pending.stem)
        self.assertEqual(raw, selected['record'])
        pending = fixture.cli('pending-drafts', '--summary')
        self.assertFalse(pending['issues'])
        self.assertIn(raw['id'], [item['id'] for item in pending['items']])
        result = x.complete_acceptance(e, fixture.root, prepared, home=fixture.home,
                                       data_dir=fixture.base / 'data')
        self.assertFalse(result['canonical']['changed'])
        self.assertTrue(result['canonical']['replayed'])
        self.assertEqual(canonical_before, subtree(fixture.store))
        self.assertEqual(wrapper, fixture.handoff.read_bytes())
        current = json.loads(fixture.pending.read_bytes())
        self.assertEqual('accepted', current['disposition'])
        self.assertEqual(prepared['reason'], current['review_reason'])
        self.assertNotEqual(original, fixture.pending.read_bytes())
        allowed = {'disposition', 'review_reason', 'accepted', 'updated_at'}
        self.assertEqual({key: value for key, value in raw.items() if key not in allowed},
                         {key: value for key, value in current.items() if key not in allowed})
        self.assertFalse(pointer.exists())
