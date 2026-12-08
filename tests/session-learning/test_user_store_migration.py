"""Private, synthetic, read-only U01-d1 migration contract tests."""
import copy
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

from test_session_learning_v2 import session_learning as e, evidence, v1_lesson

SCRIPT = Path(e.__file__).with_name('session_learning_user_store_migrate.py')
sys.path.insert(0, str(SCRIPT.parent))


class MigrationPlanTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        self.home = self.base / 'home'
        self.root = self.base / 'project'
        self.root.mkdir()
        self.home.mkdir()
        self.sources = self.home / '.agents/learning/projects'
        self.assertTrue(SCRIPT.is_file(), 'missing read-only user-store migration helper')
        spec = importlib.util.spec_from_file_location('user_store_migration_test', SCRIPT)
        self.m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.m)

    def write(self, partition, folder, value, name=None):
        path = self.sources / partition / folder / (name or (value['id'] + '.json'))
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(value) + '\n')
        return path

    def seed(self, partition='a' * 16):
        ev = {**evidence(), 'authority': 'local'}
        lesson = e.upgrade_lesson_record(v1_lesson(), authority='local')
        lesson['authority'] = 'local'
        lesson['delivery'] = {'mode': 'dynamic', 'host': None, 'path': None,
                              'instruction_path': None, 'enforcement_target': None}
        for folder, record in (('evidence', ev), ('lessons', lesson)):
            self.write(partition, folder, record)
        return lesson, ev

    def build(self, **kwargs):
        return self.m.build_plan(home_dir=self.home, project_roots=kwargs.get('project_roots', {}))

    def snapshot(self):
        return {str(p.relative_to(self.base)): p.read_bytes() for p in self.base.rglob('*') if p.is_file()}

    def review(self, plan, disposition='general', target='user'):
        for entry in plan['records']:
            entry['review'] = {'disposition': disposition, 'reason': 'Synthetic explicit review',
                               'targets': [{'destination': target, 'id': entry['source']['id'],
                                            'payload': copy.deepcopy(entry['record']), 'publish_approved': disposition == 'project'}]}
        return plan

    def test_no_canonical_plan_does_not_initialize_or_create_anything(self):
        before = self.snapshot()
        plan = self.build()
        self.assertEqual([], plan['records'])
        self.assertEqual([{'path': '.', 'kind': 'absent'}], plan['source_inventory'])
        self.assertTrue(self.m.validate_plan(plan, home_dir=self.home)['complete'])
        self.assertEqual(before, self.snapshot())
        self.assertFalse((self.home / '.agents').exists())

    def test_ready_size_fresh_review_matches_engine_boundary_without_writes(self):
        self.seed()
        store = self.home / '.agents/learning/user'
        store.mkdir(parents=True)
        marker = store / 'ready.json'
        payload = json.dumps(e.USER_STORE_READY, indent=3).encode() + b'\n'
        for size in (1024, 1025, 2048, 4096):
            with self.subTest(size=size):
                raw = payload + b' ' * (size - len(payload))
                marker.write_bytes(raw)
                self.assertEqual(size, len(raw))
                expected = size == 1024
                # Characterizes unchanged engine behavior; not a new engine RED.
                self.assertEqual(expected, e.user_store_ready(home_dir=self.home))
                before = self.snapshot()
                directories = sorted(str(p) for p in self.base.rglob('*') if p.is_dir())
                plan = self.review(self.build())
                result = self.m.validate_plan(plan, home_dir=self.home)
                self.assertEqual(expected, result['complete'])
                self.assertEqual(not expected, 'invalid destination readiness marker' in
                                 plan['destinations']['user']['blockers'])
                self.assertEqual(raw, marker.read_bytes())
                self.assertEqual(before, self.snapshot())
                self.assertEqual(directories, sorted(str(p) for p in self.base.rglob('*') if p.is_dir()))

    def test_source_root_kind_requires_directory_or_absent_api(self):
        self.sources.parent.mkdir(parents=True)
        for kind in ('file', 'symlink', 'special'):
            with self.subTest(kind=kind):
                if kind == 'file':
                    self.sources.write_bytes(b'PRIVATE_SENTINEL source root\n')
                elif kind == 'symlink':
                    self.sources.symlink_to(self.root, target_is_directory=True)
                else:
                    os.mkfifo(self.sources)
                before = self.snapshot()
                directories = sorted(str(p) for p in self.base.rglob('*') if p.is_dir())
                try:
                    plan = self.build()
                    self.assertIn('invalid source root layout', plan['blockers'])
                    result = self.m.validate_plan(plan, home_dir=self.home)
                    self.assertFalse(result['complete'])
                    self.assertEqual(before, self.snapshot())
                    self.assertEqual(directories, sorted(str(p) for p in self.base.rglob('*') if p.is_dir()))
                finally:
                    self.sources.unlink()

    def test_source_root_kinds_cli_and_empty_controls_are_read_only(self):
        self.sources.parent.mkdir(parents=True)
        private = self.base / 'private-plan.json'
        args = [sys.executable, str(SCRIPT), '--home', str(self.home)]
        for kind in ('absent', 'directory', 'file', 'symlink', 'special'):
            with self.subTest(kind=kind):
                if kind == 'directory':
                    self.sources.mkdir()
                elif kind == 'file':
                    self.sources.write_bytes(b'PRIVATE_SENTINEL source root\n')
                elif kind == 'symlink':
                    self.sources.symlink_to(self.root, target_is_directory=True)
                elif kind == 'special':
                    os.mkfifo(self.sources)
                try:
                    before = self.snapshot()
                    directories = sorted(str(p) for p in self.base.rglob('*') if p.is_dir())
                    result = subprocess.run(args + ['plan', '--private-json'], capture_output=True,
                                            text=True, env=os.environ.copy(), timeout=15)
                    self.assertEqual(0, result.returncode, result.stderr)
                    plan = json.loads(result.stdout)
                    complete = kind in ('absent', 'directory')
                    private.write_text(json.dumps(plan))
                    result = subprocess.run(args + ['validate', str(private)], capture_output=True,
                                            text=True, env=os.environ.copy(), timeout=15)
                    self.assertEqual(0 if complete else 2, result.returncode, result.stderr)
                    self.assertEqual(complete, json.loads(result.stdout)['complete'])
                    self.assertEqual(complete, self.m.validate_plan(plan, home_dir=self.home)['complete'])
                    self.assertEqual('not-granted', json.loads(result.stdout)['authorization'])
                    private.unlink()
                    self.assertEqual(before, self.snapshot())
                    self.assertEqual(directories, sorted(str(p) for p in self.base.rglob('*') if p.is_dir()))
                    self.assertFalse((self.home / '.agents/learning/user').exists())
                finally:
                    private.unlink(missing_ok=True)
                    if self.sources.is_symlink() or self.sources.is_file() or kind == 'special':
                        self.sources.unlink()
                    elif self.sources.is_dir():
                        self.sources.rmdir()

    def test_review_membership_bad_types_raise_sanitized_value_error(self):
        self.seed()
        plan = self.review(self.build())
        before = self.snapshot()
        for field, message in (('disposition', 'unknown disposition'),
                               ('destination', 'invalid named target mapping')):
            for value in ([], ['PRIVATE_SENTINEL'], {}, {'PRIVATE_SENTINEL': True}, None, True, False):
                with self.subTest(field=field, value=value):
                    bad = copy.deepcopy(plan)
                    review = bad['records'][0]['review']
                    if field == 'disposition':
                        review[field] = value
                    else:
                        review['targets'][0][field] = value
                    with self.assertRaises(ValueError) as raised:
                        self.m.validate_plan(bad, home_dir=self.home)
                    self.assertEqual(message, str(raised.exception))
                    self.assertEqual(before, self.snapshot())

    def test_cli_review_membership_bad_types_are_sanitized_exit_two(self):
        self.seed()
        plan = self.review(self.build())
        private = self.base / 'PRIVATE_SENTINEL-plan.json'
        args = [sys.executable, str(SCRIPT), '--home', str(self.home), 'validate', str(private)]
        for field in ('disposition', 'destination'):
            for value in ([], ['PRIVATE_SENTINEL'], {}, {'PRIVATE_SENTINEL': True}, None, True, False):
                with self.subTest(field=field, value=value):
                    bad = copy.deepcopy(plan)
                    review = bad['records'][0]['review']
                    if field == 'disposition':
                        review[field] = value
                    else:
                        review['targets'][0][field] = value
                    private.write_text(json.dumps(bad))
                    before = self.snapshot()
                    result = subprocess.run(args, capture_output=True, text=True,
                                            env=os.environ.copy(), timeout=15)
                    self.assertEqual(2, result.returncode, result.stderr)
                    self.assertEqual('', result.stdout)
                    self.assertEqual('Migration plan refused: malformed input, changed state, or unreadable layout; preserve and review privately.\n', result.stderr)
                    for secret in ('PRIVATE_SENTINEL', str(self.base), 'Traceback', 'TypeError'):
                        self.assertNotIn(secret, result.stderr)
                    self.assertEqual(before, self.snapshot())

    def test_inventory_default_is_unreviewed_and_read_only(self):
        self.seed()
        before = self.snapshot()
        plan = self.build()
        self.assertEqual(6, plan['plan_schema_version'])
        self.assertEqual(2, len(plan['records']))
        self.assertTrue(all(r['review']['disposition'] == 'UNREVIEWED' for r in plan['records']))
        self.assertFalse(self.m.validate_plan(plan, home_dir=self.home)['complete'])
        self.assertEqual(before, self.snapshot())
        self.assertFalse((self.home / '.agents/learning/user').exists())

    def test_reviewed_general_and_hold_and_defer(self):
        self.seed()
        plan = self.review(self.build())
        self.assertTrue(self.m.validate_plan(plan, home_dir=self.home)['complete'])
        for disposition in ('hold', 'defer'):
            for r in plan['records']:
                r['review'] = {'disposition': disposition, 'reason': 'Retain private source', 'targets': []}
            self.assertTrue(self.m.validate_plan(plan, home_dir=self.home)['complete'])

    def test_inventory_and_payload_tampering_and_source_drift(self):
        self.seed()
        plan = self.review(self.build())
        for change in ('inventory', 'record', 'graph', 'extra', 'version'):
            bad = copy.deepcopy(plan)
            if change == 'inventory': bad['source_inventory'] = []
            elif change == 'record': bad['records'][0]['record']['feedback'] = 'altered'
            elif change == 'graph': bad['records'][1]['references'] = []
            elif change == 'extra': bad['authorization'] = True
            else: bad['plan_schema_version'] = True
            with self.subTest(change=change), self.assertRaises(ValueError):
                self.m.validate_plan(bad, home_dir=self.home)
        self.write('b' * 16, 'evidence', {**evidence(), 'authority': 'local'})
        with self.assertRaisesRegex(ValueError, 'source.*changed'):
            self.m.validate_plan(plan, home_dir=self.home)

    def test_full_partition_qualified_graph_and_missing_closure(self):
        lesson, ev = self.seed()
        other = {**lesson, 'id': 'lesson.other'}
        other['relationships'] = {'supersedes': [], 'related': [lesson['id']]}
        other['conflict_history'] = [lesson['id']]
        self.write('a' * 16, 'lessons', other)
        self.write('a' * 16, 'cases', {'schema_version': 1, 'record_type': 'case', 'id': 'case.test',
                   'lesson_ids': [other['id']], 'situation': 'Synthetic', 'trap': 'Synthetic',
                   'expected': 'Synthetic', 'created_at': '2026-12-01'})
        plan = self.review(self.build())
        refs = [ref for r in plan['records'] for ref in r['references']]
        self.assertEqual({'provenance', 'relationships.related', 'conflict_history', 'lesson_ids'}, {r['field'] for r in refs})
        self.assertTrue(all(ref['source']['partition'] == 'a' * 16 for ref in refs))
        plan['records'][0]['review'] = {'disposition': 'hold', 'reason': 'Private', 'targets': []}
        self.assertFalse(self.m.validate_plan(plan, home_dir=self.home)['complete'])

    def test_project_requires_named_mapping_and_explicit_publish_payload(self):
        self.seed()
        plan = self.review(self.build(project_roots={'named': self.root}), 'project', 'named')
        for record in plan['records']:
            payload = copy.deepcopy(record['record'])
            payload['authority'] = 'project'
            if payload['record_type'] == 'lesson':
                payload['delivery']['instruction_path'] = 'AGENTS.md'
            record['review']['targets'][0]['payload'] = payload
        self.assertTrue(self.m.validate_plan(plan, home_dir=self.home)['complete'])
        plan['records'][0]['review']['targets'][0]['publish_approved'] = False
        self.assertFalse(self.m.validate_plan(plan, home_dir=self.home)['complete'])
        self.assertTrue(all(b'Synthetic explicit review' not in raw for raw in self.snapshot().values()))

    def test_collision_never_auto_deduplicates_or_sums_usage(self):
        self.seed()
        self.seed('b' * 16)
        plan = self.review(self.build())
        result = self.m.validate_plan(plan, home_dir=self.home)
        self.assertFalse(result['complete'])
        self.assertIn('collision', ' '.join(result['errors']))
        # Explicit duplicates select the already reviewed target without overwriting it.
        for record in plan['records']:
            if record['source']['partition'] == 'b' * 16:
                record['review']['disposition'] = 'duplicate'
        self.assertTrue(self.m.validate_plan(plan, home_dir=self.home)['complete'])
        first = next(r for r in plan['records'] if r['source']['partition'] == 'b' * 16 and r['source']['type'] == 'lesson')
        first['review']['targets'][0]['payload']['usage']['confirmations'] = 10
        self.assertFalse(self.m.validate_plan(plan, home_dir=self.home)['complete'])

    def test_duplicate_cannot_hide_differing_source_content_with_retained_payload(self):
        lesson, _ = self.seed()
        self.seed('b' * 16)
        changed = copy.deepcopy(lesson)
        changed['statement'] = 'Different synthetic guidance'
        self.write('b' * 16, 'lessons', changed)
        before = self.snapshot()
        plan = self.review(self.build())
        for record in plan['records']:
            if record['source']['partition'] == 'b' * 16:
                record['review']['disposition'] = 'duplicate'
                if record['source']['type'] == 'lesson':
                    record['review']['targets'][0]['payload'] = copy.deepcopy(lesson)
        result = self.m.validate_plan(plan, home_dir=self.home)
        self.assertFalse(result['complete'])
        self.assertIn('differing normalized content', ' '.join(result['errors']))
        # Replacing the first approved payload too cannot hide either source.
        for record in plan['records']:
            if record['source']['type'] == 'lesson':
                record['review']['targets'][0]['payload'] = copy.deepcopy(changed)
        self.assertFalse(self.m.validate_plan(plan, home_dir=self.home)['complete'])
        for disposition in ('hold', 'defer'):
            held = self.review(self.build())
            for record in held['records']:
                if record['source']['partition'] == 'b' * 16:
                    record['review'] = {'disposition': disposition, 'reason': 'Preserve differing source', 'targets': []}
            self.assertTrue(self.m.validate_plan(held, home_dir=self.home)['complete'])
        self.assertEqual(before, self.snapshot())

    def test_duplicate_cannot_hide_differing_existing_destination_content(self):
        lesson, _ = self.seed()
        destination = self.home / '.agents/learning/user'
        for folder in ('lessons', 'evidence'):
            (destination / folder).mkdir(parents=True)
        for entry in self.build()['records']:
            folder = 'lessons' if entry['source']['type'] == 'lesson' else 'evidence'
            (destination / folder /
             (entry['source']['id'] + '.json')).write_text(json.dumps(entry['record']))
        identical = self.review(self.build())
        for entry in identical['records']:
            entry['review']['disposition'] = 'duplicate'
        self.assertTrue(self.m.validate_plan(identical, home_dir=self.home)['complete'])
        changed = copy.deepcopy(lesson)
        changed['statement'] = 'Different retained synthetic guidance'
        (destination / 'lessons' / (lesson['id'] + '.json')).write_text(json.dumps(changed))
        before = self.snapshot()
        plan = self.review(self.build())
        for entry in plan['records']:
            entry['review']['disposition'] = 'duplicate'
            if entry['source']['type'] == 'lesson':
                entry['review']['targets'][0]['payload'] = copy.deepcopy(changed)
        result = self.m.validate_plan(plan, home_dir=self.home)
        self.assertFalse(result['complete'])
        self.assertIn('differing normalized content', ' '.join(result['errors']))
        self.assertEqual(before, self.snapshot())

    def test_approved_lesson_rejects_unsupported_installed_major_without_mutation(self):
        self.seed()
        plan = self.review(self.build())
        target = next(r for r in plan['records'] if r['source']['type'] == 'lesson')['review']['targets'][0]
        target['payload']['version'] = '999.0.0'
        original = copy.deepcopy(plan)
        before = self.snapshot()
        result = self.m.validate_plan(plan, home_dir=self.home)
        self.assertFalse(result['complete'])
        self.assertIn('invalid approved canonical payload', result['errors'])
        self.assertEqual(original, plan)
        self.assertEqual(before, self.snapshot())

    def test_project_roots_invalid_types_raise_value_error_before_inventory(self):
        self.seed()
        plan = self.build()
        self.assertEqual(plan, self.m.build_plan(home_dir=self.home))
        self.assertEqual(plan, self.m.build_plan(home_dir=self.home, project_roots=None))
        invalid = (['PRIVATE_SENTINEL'], [], 'PRIVATE_SENTINEL', '', True, False,
                   {'named': []}, {'named': {}}, {'named': True}, {'named': None}, {'named': ''})
        before = self.snapshot()
        for value in invalid:
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    self.m.build_plan(home_dir=self.home, project_roots=value)
                bad = copy.deepcopy(plan)
                bad['project_roots'] = value
                with mock.patch.object(self.m, '_tree', side_effect=AssertionError('must preflight before inventory')):
                    with self.assertRaises(ValueError):
                        self.m.validate_plan(bad, home_dir=self.home)
        bad = copy.deepcopy(plan)
        bad['project_roots'] = None
        with mock.patch.object(self.m, '_tree', side_effect=AssertionError('must preflight before inventory')):
            with self.assertRaises(ValueError):
                self.m.validate_plan(bad, home_dir=self.home)
        self.assertEqual(before, self.snapshot())

    def test_cli_malformed_project_roots_are_sanitized_exit_two(self):
        self.seed()
        plan = self.build()
        private = self.base / 'PRIVATE_SENTINEL-plan.json'
        args = [sys.executable, str(SCRIPT), '--home', str(self.home), 'validate', str(private)]
        for value in (['PRIVATE_SENTINEL'], [], 'PRIVATE_SENTINEL', '', True, False, None,
                      {'named': []}, {'named': {}}, {'named': True}, {'named': None}, {'named': ''}):
            with self.subTest(value=value):
                bad = copy.deepcopy(plan)
                bad['project_roots'] = value
                private.write_text(json.dumps(bad))
                before = self.snapshot()
                result = subprocess.run(args, capture_output=True, text=True, env=os.environ.copy(), timeout=15)
                self.assertEqual(2, result.returncode, result.stderr)
                self.assertEqual('', result.stdout)
                self.assertIn('Migration plan refused:', result.stderr)
                for secret in ('PRIVATE_SENTINEL', str(self.base), 'Traceback', 'AttributeError'):
                    self.assertNotIn(secret, result.stderr)
                self.assertEqual(before, self.snapshot())

    def test_unknown_invalid_pending_symlink_and_unreadable_block(self):
        for kind in ('invalid', 'unknown', 'pending', 'symlink', 'unreadable', 'badpartition', 'badlayout'):
            with self.subTest(kind=kind):
                self.seed()
                partition = self.sources / ('a' * 16)
                path = partition / 'unexpected'
                if kind == 'invalid':
                    path = partition / 'lessons/bad.json'; path.write_text('{')
                elif kind == 'pending':
                    path = partition / '.transactions/op/journal.json'; path.parent.mkdir(parents=True); path.write_text('{}')
                elif kind == 'symlink': path.symlink_to(self.root, target_is_directory=True)
                elif kind == 'unreadable': path.write_bytes(b'private'); path.chmod(0)
                elif kind == 'badpartition': path = self.sources / 'not-a-partition'; path.mkdir()
                elif kind == 'badlayout': path = partition / 'cases'; path.write_text('{}')
                else: path.write_text('{}')
                before = self.snapshot() if kind != 'unreadable' else None
                plan = self.build()
                self.assertTrue(plan['blockers'])
                self.assertFalse(self.m.validate_plan(self.review(plan), home_dir=self.home)['complete'])
                if before is not None: self.assertEqual(before, self.snapshot())
                if path.is_dir() and not path.is_symlink(): path.rmdir()
                else: path.chmod(0o600) if kind == 'unreadable' else None; path.unlink()
                if kind == 'pending': path.parent.rmdir(); path.parent.parent.rmdir()

    def test_receipts_are_qualified_immutable_provenance_and_collision_guarded(self):
        lesson, ev = self.seed()
        self.seed('b' * 16)
        receipt = {'schema_version': 1, 'operation_id': 'op.test', 'manifest_fingerprint': '1' * 64,
                   'resulting_ids': [lesson['id'], ev['id']]}
        for partition in ('a' * 16, 'b' * 16):
            self.write(partition, 'receipts', receipt, 'op.test.json')
        before = self.snapshot()
        plan = self.build()
        self.assertEqual(2, len(plan['receipts']))
        self.assertNotEqual(plan['receipts'][0]['identity'], plan['receipts'][1]['identity'])
        self.assertEqual('session-learning-import-completion-v1', plan['completion_namespace'])
        self.assertTrue(plan['receipt_collisions'])
        self.assertEqual(before, self.snapshot())
        # Receipt collisions require explicit per-receipt review even for matching fingerprints.
        reviewed = self.review(plan)
        self.assertFalse(self.m.validate_plan(reviewed, home_dir=self.home)['complete'])

    def test_acceptance_handoffs_are_never_replayed_or_resigned(self):
        self.seed()
        self.write('a' * 16, 'staging/acceptance', {'private': 'Synthetic'}, 'op.old.json')
        before = self.snapshot()
        plan = self.build()
        self.assertTrue(any('handoff' in b for b in plan['blockers']))
        self.assertEqual(before, self.snapshot())

    def test_destination_revision_drift_and_equivalence(self):
        lesson, ev = self.seed()
        plan = self.review(self.build(project_roots={'named': self.root}))
        target = self.root / '.session-learning/evidence/extra.json'
        target.parent.mkdir(parents=True); target.write_text('{}')
        with self.assertRaisesRegex(ValueError, 'destination.*changed'):
            self.m.validate_plan(plan, home_dir=self.home)
        target.unlink()
        other = {**lesson, 'id': 'lesson.other', 'equivalence_key': 'same'}
        lesson['equivalence_key'] = 'same'
        self.write('a' * 16, 'lessons', lesson); self.write('a' * 16, 'lessons', other)
        self.assertFalse(self.m.validate_plan(self.review(self.build()), home_dir=self.home)['complete'])

    def test_strict_unknown_schema_and_malformed_payload_are_not_complete(self):
        lesson, _ = self.seed()
        lesson['unrecognized_history'] = ['lesson.hidden']
        self.write('a' * 16, 'lessons', lesson)
        self.assertTrue(self.build()['blockers'])
        del lesson['unrecognized_history']
        self.write('a' * 16, 'lessons', lesson)
        plan = self.review(self.build())
        target = plan['records'][1]['review']['targets'][0]
        target['payload']['relationships'] = {'related': [None], 'supersedes': []}
        self.assertFalse(self.m.validate_plan(plan, home_dir=self.home)['complete'])

    def test_supersession_status_is_checked_not_just_reference_existence(self):
        lesson, _ = self.seed()
        other = copy.deepcopy(lesson)
        other['id'] = 'lesson.other'
        other['relationships']['supersedes'] = [lesson['id']]
        self.write('a' * 16, 'lessons', other)
        self.assertFalse(self.m.validate_plan(self.review(self.build()), home_dir=self.home)['complete'])

    def test_source_and_destination_different_content_ids_require_explicit_remap(self):
        lesson, ev = self.seed()
        self.seed('b' * 16)
        changed = copy.deepcopy(lesson)
        changed['statement'] = 'Different synthetic guidance'
        self.write('b' * 16, 'lessons', changed)
        plan = self.review(self.build())
        self.assertFalse(self.m.validate_plan(plan, home_dir=self.home)['complete'])
        for record in plan['records']:
            if record['source']['partition'] != 'b' * 16: continue
            target = record['review']['targets'][0]
            target['id'] += '.remapped'
            target['payload']['id'] = target['id']
            if record['source']['type'] == 'lesson':
                target['payload']['provenance'][0]['evidence_id'] += '.remapped'
        self.assertTrue(self.m.validate_plan(plan, home_dir=self.home)['complete'])
        destination = self.home / '.agents/learning/user/lessons'
        destination.mkdir(parents=True)
        (destination / (lesson['id'] + '.json')).write_text(json.dumps(lesson))
        plan = self.review(self.build())
        self.assertFalse(self.m.validate_plan(plan, home_dir=self.home)['complete'])

    def test_receipt_review_supports_held_remapped_and_split_results_without_copy(self):
        lesson, ev = self.seed()
        receipt = {'schema_version': 1, 'operation_id': 'op.test', 'manifest_fingerprint': '1' * 64,
                   'resulting_ids': [lesson['id'], ev['id']]}
        self.write('a' * 16, 'receipts', receipt, 'op.test.json')
        plan = self.build()
        for record in plan['records']:
            record['review'] = {'disposition': 'hold', 'reason': 'Private synthetic hold', 'targets': []}
        entry = plan['receipts'][0]
        entry['review'] = {'reason': 'Explicit historical hold, no normal replay', 'outcomes': [
            {'source': r['source'], 'disposition': 'hold', 'targets': []}
            for identifier in receipt['resulting_ids'] for r in plan['records'] if r['source']['id'] == identifier]}
        self.assertTrue(self.m.validate_plan(plan, home_dir=self.home)['complete'])
        before = self.snapshot()
        self.m.validate_plan(plan, home_dir=self.home)
        self.assertEqual(before, self.snapshot())
        self.assertFalse((self.home / '.agents/learning/user/receipts').exists())
        other = self.base / 'project-other'; other.mkdir()
        split = self.review(self.build(project_roots={'one': self.root, 'two': other}), 'project', 'one')
        for record in split['records']:
            first = record['review']['targets'][0]
            first['id'] += '.mapped'
            first['payload']['id'] = first['id']
            first['payload']['authority'] = 'project'
            if record['source']['type'] == 'lesson':
                first['payload']['delivery']['instruction_path'] = 'AGENTS.md'
                first['payload']['provenance'][0]['evidence_id'] += '.mapped'
            second = copy.deepcopy(first); second['destination'] = 'two'
            record['review']['targets'].append(second)
        split['receipts'][0]['review'] = {'reason': 'Explicit remapped and split historical outcomes', 'outcomes': [
            {'source': copy.deepcopy(r['source']), 'disposition': r['review']['disposition'],
             'targets': [{'destination': t['destination'], 'id': t['id']} for t in r['review']['targets']]}
            for identifier in receipt['resulting_ids'] for r in split['records'] if r['source']['id'] == identifier]}
        self.assertTrue(self.m.validate_plan(split, home_dir=self.home)['complete'])
        wrong = copy.deepcopy(split)
        wrong['receipts'][0]['review']['outcomes'][0]['source']['partition'] = 'b' * 16
        self.assertFalse(self.m.validate_plan(wrong, home_dir=self.home)['complete'])

    def test_matching_and_differing_receipts_and_destination_receipt_collisions(self):
        lesson, _ = self.seed()
        self.seed('b' * 16)
        for partition, fingerprint in (('a' * 16, '1' * 64), ('b' * 16, '2' * 64)):
            self.write(partition, 'receipts', {'schema_version': 1, 'operation_id': 'op.test',
                'manifest_fingerprint': fingerprint, 'resulting_ids': [lesson['id']]}, 'op.test.json')
        destination = self.home / '.agents/learning/user/receipts'
        destination.mkdir(parents=True)
        (destination / 'op.test.json').write_text(json.dumps({'schema_version': 1, 'operation_id': 'op.test',
                 'manifest_fingerprint': '1' * 64, 'resulting_ids': [lesson['id']]}))
        plan = self.build()
        self.assertEqual(3, len(plan['receipt_collisions'][0]['identities']))
        self.assertEqual(2, len(plan['receipts']))
        self.assertFalse(self.m.validate_plan(self.review(plan), home_dir=self.home)['complete'])

    def test_real_accepted_and_ordinary_drafts_and_interrupted_old_handoff(self):
        from test_session_learning_extensions import draft
        x = e._extensions()
        x.configure(e, self.root, home=self.home, drafting=True)
        saved = x.save_draft(e, self.root, draft(), home=self.home)
        self.assertFalse(self.build()['blockers'])
        path = x.staging(e, self.root, self.home) / 'drafts' / (saved['id'] + '.json')
        value = json.loads(path.read_text())
        value.update(disposition='accepted', accepted={'authority': 'project', 'operation_id': 'op.old',
                                                    'resulting_ids': ['lesson.old']})
        path.write_text(json.dumps(value))
        plan = self.build()
        self.assertTrue(any('accepted draft' in b for b in plan['blockers']))
        self.assertFalse(self.m.validate_plan(plan, home_dir=self.home)['complete'])
        handoff = x.staging(e, self.root, self.home) / 'acceptance/op.old.json'
        handoff.parent.mkdir(); handoff.write_text('{"manifest": {"authority": "local"}}')
        before = self.snapshot()
        self.assertTrue(any('handoff' in b for b in self.build()['blockers']))
        self.assertEqual(before, self.snapshot())

    def test_invalid_recovery_identity_is_never_approved(self):
        self.seed()
        plan = self.review(self.build())
        target = next(r for r in plan['records'] if r['source']['type'] == 'evidence')['review']['targets'][0]
        target['payload']['signal'] = 'recovery_pair'
        target['payload']['source'] = {'source_fingerprint': '1' * 64}
        self.assertFalse(self.m.validate_plan(plan, home_dir=self.home)['complete'])

    def test_destination_bad_layout_and_pending_readiness_are_blocked(self):
        self.seed()
        destination = self.home / '.agents/learning/user'
        destination.mkdir(parents=True)
        bad = destination / 'cases'
        bad.write_text('{}')
        self.assertTrue(self.build()['blockers'])
        bad.unlink()
        bad = destination / 'ready.json'
        bad.write_text('{"schema_version": 9}')
        self.assertTrue(self.build()['blockers'])
        bad.unlink()
        (destination / 'initializing.json').write_text('{}')
        self.assertTrue(self.build()['blockers'])

    def test_cross_type_ids_collide_and_duplicate_target_mapping_is_rejected(self):
        lesson, ev = self.seed()
        plan = self.review(self.build())
        ev_target = plan['records'][0]['review']['targets'][0]
        ev_target['id'] = lesson['id']
        ev_target['payload']['id'] = lesson['id']
        lesson_target = plan['records'][1]['review']['targets'][0]
        lesson_target['payload']['provenance'][0]['evidence_id'] = lesson['id']
        self.assertFalse(self.m.validate_plan(plan, home_dir=self.home)['complete'])
        plan = self.review(self.build())
        plan['records'][0]['review']['targets'].append(copy.deepcopy(plan['records'][0]['review']['targets'][0]))
        self.assertFalse(self.m.validate_plan(plan, home_dir=self.home)['complete'])

    def test_recovery_fingerprint_identity_survives_copy_and_id_only_remap_fails(self):
        from test_session_learning_history import RecoveryEvidenceValidationTests
        recovery = RecoveryEvidenceValidationTests().record()
        recovery['authority'] = 'local'
        self.write('a' * 16, 'evidence', recovery)
        plan = self.review(self.build())
        self.assertFalse(plan['blockers'])
        self.assertTrue(self.m.validate_plan(plan, home_dir=self.home)['complete'])
        target = plan['records'][0]['review']['targets'][0]
        target['id'] = 'evidence.remapped'
        target['payload']['id'] = target['id']
        self.assertFalse(self.m.validate_plan(plan, home_dir=self.home)['complete'])

    def test_destination_context_pins_projection_surfaces_and_rejects_unpinned(self):
        self.seed()
        plan = self.review(self.build(project_roots={'named': self.root}), 'project', 'named')
        for r in plan['records']:
            payload = r['review']['targets'][0]['payload']
            payload['authority'] = 'project'
            if payload['record_type'] == 'lesson':
                payload['delivery']['instruction_path'] = 'custom/AGENTS.md'
        self.assertFalse(self.m.validate_plan(plan, home_dir=self.home)['complete'])
        (self.root / 'AGENTS.md').write_text('Synthetic context')
        with self.assertRaisesRegex(ValueError, 'destination.*changed'):
            self.m.validate_plan(plan, home_dir=self.home)

    def test_existing_destination_authority_mismatch_blocks_completion(self):
        self.seed()
        destination = self.home / '.agents/learning/user/evidence'
        destination.mkdir(parents=True)
        value = evidence()
        (destination / (str(value['id']) + '.json')).write_text(json.dumps(value))
        plan = self.build()
        for record in plan['records']:
            record['review'] = {'disposition': 'hold', 'reason': 'Preserve source', 'targets': []}
        self.assertFalse(self.m.validate_plan(plan, home_dir=self.home)['complete'])

    def test_source_record_comparison_is_json_type_strict(self):
        self.seed()
        plan = self.review(self.build())
        plan['records'][1]['record']['usage']['confirmations'] = False
        with self.assertRaises(ValueError):
            self.m.validate_plan(plan, home_dir=self.home)

    def test_cli_private_stdout_opt_in_exit_codes_and_preservation(self):
        self.seed()
        before = self.snapshot()
        args = [sys.executable, str(SCRIPT), '--home', str(self.home)]
        result = subprocess.run(args + ['plan'], capture_output=True, text=True, env=os.environ.copy(), timeout=15)
        self.assertNotEqual(0, result.returncode)
        self.assertNotIn('API response', result.stderr + result.stdout)
        result = subprocess.run(args + ['plan', '--private-json'], capture_output=True, text=True, env=os.environ.copy(), timeout=15)
        self.assertEqual(0, result.returncode, result.stderr)
        plan = json.loads(result.stdout)
        private = self.base / 'private-plan.json'; private.write_text(json.dumps(self.review(plan)))
        result = subprocess.run(args + ['validate', str(private)], capture_output=True, text=True, env=os.environ.copy(), timeout=15)
        self.assertEqual(0, result.returncode, result.stderr)
        self.assertTrue(json.loads(result.stdout)['complete'])
        self.assertEqual(hashlib.sha256(private.read_bytes()).hexdigest(), json.loads(result.stdout)['plan_file_sha256'])
        private.unlink()
        self.assertEqual(before, self.snapshot())
        self.assertEqual(hashlib.sha256(result.stdout.encode()).hexdigest().__len__(), 64)


if __name__ == '__main__':
    unittest.main()
