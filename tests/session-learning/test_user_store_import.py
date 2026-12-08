"""Synthetic per-domain imports; HOME is isolated by the test launcher before imports."""
import copy
import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile
import subprocess
import unittest
from unittest import mock

from test_session_learning_v2 import evidence, v1_lesson
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'plugins/mullans-productivity/skills/session-learning/scripts'))
import session_learning_user_store_migrate as m

e = m.engine


class DomainImportTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(dir=os.environ['TMPDIR'])
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name)
        self.home = self.base / 'home'
        self.home.mkdir()
        self.project = self.base / 'project'
        self.project.mkdir()
        self.sources = self.home / '.agents/learning/projects'
        self.store = self.home / '.agents/learning/user'
        self.planfile = self.base / 'reviewed.json'

    def seed(self, partition='a' * 16):
        ev = {**evidence(), 'authority': 'local'}
        lesson = e.upgrade_lesson_record(v1_lesson(), authority='local')
        lesson['authority'] = 'local'
        lesson['delivery'] = dict(mode='dynamic', host=None, path=None, instruction_path=None, enforcement_target=None)
        case = dict(schema_version=1, record_type='case', id='case.synthetic', lesson_ids=[lesson['id']], situation='Synthetic', trap='Synthetic', expected='Synthetic', created_at='2026-12-01')
        for folder, value in [('evidence', ev), ('lessons', lesson), ('cases', case)]:
            p = self.sources / partition / folder / (value['id'] + '.json')
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(json.dumps(value))

    def plan(self, destination='user', ready=False, preseed_pointer=True):
        if destination != 'user' and preseed_pointer:
            (self.project / 'AGENTS.md').write_text(e._instruction_pointer_block())
        if ready:
            self.store.mkdir(parents=True)
            (self.store / 'ready.json').write_bytes(e._json_bytes(e.USER_STORE_READY))
        plan = m.build_plan(home_dir=self.home, project_roots={'project': self.project} if destination != 'user' else {})
        for r in plan['records']:
            payload = copy.deepcopy(r['record'])
            if destination != 'user' and 'authority' in payload:
                payload['authority'] = 'project'
            if destination != 'user' and payload['record_type'] == 'lesson':
                payload['delivery']['instruction_path'] = 'AGENTS.md'
            r['review'] = dict(disposition='general' if destination == 'user' else 'project', reason='Explicit synthetic review', targets=[dict(destination=destination, id=payload['id'], payload=payload, publish_approved=destination != 'user')])
        self.save(plan)
        return plan

    def save(self, plan):
        self.planfile.write_text(json.dumps(plan))
        self.sha = hashlib.sha256(self.planfile.read_bytes()).hexdigest()

    def snapshot(self):
        return {p.relative_to(self.base).as_posix(): p.read_bytes() if p.is_file() else None for p in self.base.rglob('*')}

    def apply(self, destination='user', **kwargs):
        return m.import_domain(plan_file=self.planfile, approved_plan_file_sha256=self.sha, home_dir=self.home, destination=destination, **kwargs)

    def first_publication(self, prefix=None, instruction='AGENTS.md'):
        self.seed()
        path = self.project / instruction
        if prefix is not None:
            path.write_bytes(prefix)
        plan = self.plan('project', preseed_pointer=False)
        for row in plan['records']:
            if row['source']['type'] == 'lesson':
                row['review']['targets'][0]['payload']['delivery']['instruction_path'] = instruction
        self.save(plan)
        self.assertTrue(m.validate_plan(plan, home_dir=self.home)['complete'])
        return plan, path

    def check_first_publication(self, prefix=None, instruction='AGENTS.md'):
        plan, path = self.first_publication(prefix, instruction)
        source = m._tree(self.sources)[0]
        approved = self.planfile.read_bytes()
        result = self.apply('project')
        self.assertEqual('committed', result['status'])
        raw = path.read_bytes()
        self.assertEqual((prefix or b'') + (b'\n\n' if prefix else b'') + e._instruction_pointer_block().encode(), raw)
        other = 'CLAUDE.md' if instruction == 'AGENTS.md' else 'AGENTS.md'
        self.assertFalse((self.project / other).exists())
        self.assertEqual([], e.validate_store(self.project, home_dir=self.home))
        self.assertEqual(source, m._tree(self.sources)[0])
        self.assertEqual(approved, self.planfile.read_bytes())
        before = self.snapshot()
        self.assertEqual('already-committed', self.apply('project', expected_domain_revision=result['domain_revision'])['status'])
        self.assertEqual(before, self.snapshot())
        path.write_bytes(raw + b'Unexpected later instruction\n')
        current, _ = m._destination(self.project, self.project / '.session-learning')
        import session_learning_user_store_import as backend
        for revision in [result['domain_revision'], backend._revision(current)]:
            before = self.snapshot()
            with self.assertRaises(ValueError):
                self.apply('project', expected_domain_revision=revision)
            self.assertEqual(before, self.snapshot())

    def inactive_project_lesson(self, identifier='index'):
        record = e.upgrade_lesson_record(v1_lesson(), authority='project')
        record.update(id=identifier, status='candidate')
        record['delivery'] = dict(mode='none', host=None, path=None, instruction_path=None, enforcement_target=None)
        ev = {**evidence(), 'id': 'evidence.existing.candidate'}
        record['provenance'][0]['evidence_id'] = ev['id']
        store = self.project / '.session-learning'
        for folder, value in [('evidence', ev), ('lessons', record)]:
            path = store / folder / (value['id'] + '.json')
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(e._json_bytes(value))
        for path, raw in e._derived_changes(store, [record], authority='project').items():
            path.write_bytes(raw)
        self.assertEqual([], e.validate_store(self.project, home_dir=self.home))
        return record

    def test_inactive_index_first_pointer_refuses_before_transaction(self):
        candidate = self.inactive_project_lesson()
        self.first_publication()
        before = self.snapshot()
        with mock.patch.object(e, 'apply_file_transaction', wraps=e.apply_file_transaction) as transaction:
            with self.assertRaises(ValueError) as refused:
                self.apply('project')
        transaction.assert_not_called()
        self.assertIn('complete prospective', str(refused.exception))
        self.assertIn('inactive lesson remains projected with marker session-learning:index', str(refused.exception))
        self.assertEqual(before, self.snapshot())
        self.assertEqual(candidate, json.loads((self.project / '.session-learning/lessons/index.json').read_bytes()))
        self.assertFalse((self.project / 'AGENTS.md').exists())
        self.assertFalse((self.project / '.session-learning/.import-completions').exists())

    def test_inactive_other_id_allows_first_pointer(self):
        candidate = self.inactive_project_lesson('candidate.other')
        self.check_first_publication()
        self.assertEqual(candidate, json.loads((self.project / '.session-learning/lessons/candidate.other.json').read_bytes()))

    def test_inactive_projection_supplied_surfaces_match_actual_standard_files(self):
        self.inactive_project_lesson()
        store = self.project / '.session-learning'
        def validate(surfaces=None):
            return e._validate_store_snapshot(self.project, store=store, authority='project',
                                              home_dir=self.home, _surfaces=surfaces)
        for name in ['AGENTS.md', 'CLAUDE.md']:
            path = self.project / name
            for raw in [e._instruction_pointer_block().encode(), b'Plain instructions\r\n']:
                with self.subTest(name=name, raw=raw):
                    prospective = validate({path: raw})
                    direct = e._validate_delivery(self.project, dict(mode='none', host=None, path=None,
                        instruction_path=None, enforcement_target=None), 'candidate', 'guardrail', 'index',
                        'direct', surfaces={path: raw})
                    path.write_bytes(raw)
                    actual = validate()
                    self.assertEqual(actual, prospective)
                    self.assertEqual(bool(actual), bool(direct))
                    self.assertEqual(b'session-learning:index' in raw, bool(actual))
                    # An explicitly supplied empty byte surface takes precedence
                    # over the actual marker; an unrelated/empty view falls back.
                    self.assertEqual([], validate({path: b''}))
                    self.assertEqual(actual, validate({}))
                    other = self.project / ('CLAUDE.md' if name == 'AGENTS.md' else 'AGENTS.md')
                    self.assertEqual(actual, validate({other: b''}))
                    path.unlink()
                    self.assertEqual([], validate())

    def test_first_publication_absent_standard_pointer(self):
        self.check_first_publication()

    def test_first_publication_preserves_plaintext_prefix(self):
        self.check_first_publication('Préexisting instructions\r\n\r\n  '.encode())

    def test_first_publication_empty_pinned_file(self):
        self.check_first_publication(b'')

    def test_first_publication_preserves_trailing_lf_bytes(self):
        self.check_first_publication(b'Existing instructions\n\n\n')

    def test_first_publication_claude_no_final_newline(self):
        self.check_first_publication(b'Existing instructions', 'CLAUDE.md')

    def test_first_publication_requires_exact_standard_approved_pinned_target(self):
        plan, path = self.first_publication()
        for defect in ['unapproved', 'nonliteral', 'unnamed', 'unpinned']:
            with self.subTest(defect=defect):
                changed = copy.deepcopy(plan)
                target = next(row for row in changed['records'] if row['source']['type'] == 'lesson')['review']['targets'][0]
                if defect == 'unapproved': target['publish_approved'] = False
                elif defect == 'nonliteral': target['publish_approved'] = 1
                elif defect == 'unnamed': target['payload']['delivery']['instruction_path'] = 'OTHER.md'
                else:
                    changed['destinations']['project']['context_surfaces'] = [['CLAUDE.md', None]]
                    changed['destinations']['project']['context_sha256'] = m._hash([['CLAUDE.md', None]])
                self.save(changed)
                before = self.snapshot()
                with self.assertRaises(ValueError): self.apply('project')
                self.assertEqual(before, self.snapshot())
                self.assertFalse(path.exists())
        self.save(plan)

    def test_valid_current_pointer_is_not_in_transaction(self):
        prefix = b'Nonowned\r\n  ' + e._instruction_pointer_block().encode()
        self.first_publication(prefix)
        original = e.apply_file_transaction
        def inspect(root, changes, **kwargs):
            self.assertNotIn(self.project / 'AGENTS.md', changes)
            return original(root, changes, **kwargs)
        with mock.patch.object(e, 'apply_file_transaction', side_effect=inspect):
            result = self.apply('project')
        self.assertEqual(prefix, (self.project / 'AGENTS.md').read_bytes())
        self.assertEqual('already-committed', self.apply('project', expected_domain_revision=result['domain_revision'])['status'])

    def test_prospective_pointer_bytes_are_checked_before_any_publication(self):
        self.first_publication()
        before = self.snapshot()
        with mock.patch.object(e, '_instruction_pointer_block', return_value='Invalid deterministic output\n'):
            with self.assertRaisesRegex(ValueError, 'complete prospective'):
                self.apply('project')
        self.assertEqual(before, self.snapshot())

    def test_first_publication_stale_context_and_source_before_ownership_are_pure(self):
        self.first_publication()
        for path in [self.project / 'AGENTS.md', self.project / 'CLAUDE.md', self.sources / ('a' * 16) / 'later']:
            path.write_bytes(b'Later writer')
            before = self.snapshot()
            with self.assertRaises(ValueError): self.apply('project')
            self.assertEqual(before, self.snapshot())
            path.unlink()

    def test_first_publication_during_transaction_drift_rolls_back_all_owned_outputs(self):
        self.first_publication(b'Original\r\n  ')
        prefix = (self.project / 'AGENTS.md').read_bytes()
        source = m._tree(self.sources)[0]
        original = e._atomic_write_bytes
        drift_path = self.project / 'CLAUDE.md'
        def drift(path, raw):
            original(path, raw)
            if path == self.project / 'AGENTS.md' and b'session-learning:index' in raw:
                drift_path.write_bytes(b'Unrelated concurrent instruction')
        with mock.patch.object(e, '_atomic_write_bytes', side_effect=drift):
            with self.assertRaises(ValueError): self.apply('project')
        self.assertEqual(prefix, (self.project / 'AGENTS.md').read_bytes())
        self.assertEqual(b'Unrelated concurrent instruction', drift_path.read_bytes())
        self.assertEqual(source, m._tree(self.sources)[0])
        self.assertFalse((self.project / '.session-learning').exists())

    def test_retry_fresh_token_cannot_waive_unrelated_store_poststate(self):
        self.first_publication()
        self.apply('project')
        store = self.project / '.session-learning'
        path = next((store / '.import-completions').glob('*.json'))
        marker = json.loads(path.read_bytes())
        marker['import_id'] = '0' * 64
        (path.parent / ('0' * 64 + '.json')).write_bytes(e._json_bytes(marker))
        current, _ = m._destination(self.project, store)
        import session_learning_user_store_import as backend
        before = self.snapshot()
        with self.assertRaises(ValueError):
            self.apply('project', expected_domain_revision=backend._revision(current))
        self.assertEqual(before, self.snapshot())

    def test_first_publication_source_drift_during_transaction_rolls_back_pointer(self):
        self.first_publication()
        original = e._atomic_write_bytes
        path = self.sources / ('a' * 16) / 'later'
        def drift(target, raw):
            original(target, raw)
            if target == self.project / 'AGENTS.md': path.write_bytes(b'Later source writer')
        with mock.patch.object(e, '_atomic_write_bytes', side_effect=drift):
            with self.assertRaises(ValueError): self.apply('project')
        self.assertEqual(b'Later source writer', path.read_bytes())
        self.assertFalse((self.project / 'AGENTS.md').exists())
        self.assertFalse((self.project / '.session-learning').exists())

    def test_first_publication_hard_crash_recovers_pointer_marker_and_graph_together(self):
        for prefix in [None, b'Original nonowned\r\n\r\n  ']:
            with self.subTest(prefix=prefix):
                plan, path = self.first_publication(prefix)
                source = m._tree(self.sources)[0]
                code = '''import os,sys
sys.path.insert(0,sys.argv[1])
import session_learning_user_store_migrate as m
e=m.engine
original=e._atomic_write_bytes
def crash(path,raw):
    original(path,raw)
    if str(path)==sys.argv[5]: os._exit(75)
e._atomic_write_bytes=crash
m.import_domain(plan_file=sys.argv[2],approved_plan_file_sha256=sys.argv[3],home_dir=sys.argv[4],destination='project')
'''
                child = subprocess.run([sys.executable, '-c', code, str(Path(m.__file__).parent), str(self.planfile), self.sha, str(self.home), str(path)], capture_output=True, timeout=20)
                self.assertEqual(75, child.returncode, child.stderr)
                store = self.project / '.session-learning'
                self.assertIn(b'session-learning:index', path.read_bytes())
                self.assertTrue(list((store / '.import-completions').glob('*.json')))
                self.assertTrue(list((store / 'lessons').glob('*.json')))
                before = self.snapshot()
                with self.assertRaises(ValueError): self.apply('project')
                self.assertEqual(before, self.snapshot())
                with e.writer_lock(self.project, authority='project'):
                    self.assertEqual(1, e.recover_transactions(self.project, transaction_store=store))
                self.assertEqual(prefix, path.read_bytes() if path.exists() else None)
                self.assertFalse(list((store / '.import-completions').glob('*.json')))
                self.assertFalse(list((store / 'lessons').glob('*.json')))
                self.assertFalse(list((store / 'evidence').glob('*.json')))
                self.assertFalse(list((store / 'cases').glob('*.json')))
                self.assertFalse((store / 'index.md').exists())
                self.assertFalse((store / 'retrieval.json').exists())
                self.assertEqual(source, m._tree(self.sources)[0])

    def test_fresh_full_graph_import_unready_and_marker_revision(self):
        self.seed()
        plan = self.plan()
        sources = m._tree(self.sources)[0]
        result = self.apply()
        self.assertEqual('committed', result['status'])
        self.assertFalse(e.user_store_ready(home_dir=self.home))
        with self.assertRaises(ValueError):
            e.validate_store(self.project, authority='local', home_dir=self.home)
        self.assertEqual(sources, m._tree(self.sources)[0])
        markers = list((self.store / '.import-completions').glob('*.json'))
        self.assertEqual(1, len(markers))
        marker = json.loads(markers[0].read_bytes())
        self.assertEqual({'schema_version', 'namespace', 'import_id', 'approved_plan_file_sha256', 'targets'}, set(marker))
        self.assertEqual(self.sha, marker['approved_plan_file_sha256'])
        self.assertEqual(3, len(marker['targets']))
        self.assertNotIn(str(self.home), markers[0].read_text())
        self.assertEqual([], m.build_plan(home_dir=self.home)['blockers'])
        before = self.snapshot()
        self.assertEqual('already-committed', self.apply(expected_domain_revision=result['domain_revision'])['status'])
        self.assertEqual(before, self.snapshot())
        with self.assertRaises(ValueError):
            self.apply()
        with self.assertRaises(ValueError):
            e.init_user_store(self.project, home_dir=self.home, recover_empty_initialization=True)

    def test_ready_user_and_approved_project_audit(self):
        for dest in ['user', 'project']:
            with self.subTest(destination=dest):
                self.seed()
                self.plan(dest, ready=dest == 'user')
                self.apply(dest)
                report = e.audit_store(self.project, authority='local' if dest == 'user' else 'project', home_dir=self.home)
                self.assertEqual([], report['validation_errors'])
                self.assertEqual([], report['load_errors'])
                if dest == 'user':
                    import shutil
                    shutil.rmtree(self.store)

    def test_hash_protocol_and_stale_guards_are_pure(self):
        self.seed()
        plan = self.plan()
        for bad in [None, True, [], '', '0' * 64, self.sha.upper()]:
            before = self.snapshot()
            with self.assertRaises((ValueError, TypeError)):
                m.import_domain(plan_file=self.planfile, approved_plan_file_sha256=bad, home_dir=self.home, destination='user')
            self.assertEqual(before, self.snapshot())
        for field in ['source', 'context', 'destination', 'protocol']:
            with self.subTest(field=field):
                changed = copy.deepcopy(plan)
                p = None
                if field == 'source':
                    p = self.sources / ('a' * 16) / 'activity'
                    p.mkdir()
                elif field == 'context':
                    p = self.home / 'AGENTS.md'
                    p.write_text('changed')
                elif field == 'destination':
                    self.store.mkdir()
                    p = self.store / 'unknown'
                    p.write_text('changed')
                else:
                    changed['records'][0]['review']['disposition'] = []
                    self.save(changed)
                before = self.snapshot()
                with self.assertRaises(ValueError):
                    self.apply()
                self.assertEqual(before, self.snapshot())
                if p:
                    p.rmdir() if p.is_dir() else p.unlink()
                if field == 'destination': self.store.rmdir()
                self.save(plan)

    def test_later_updates_are_marker_compatible_but_not_safe_retry(self):
        self.seed()
        self.plan(ready=True)
        result = self.apply()
        p = next((self.store / 'lessons').glob('*.json'))
        value = json.loads(p.read_bytes())
        value['statement'] = 'Later legitimate record update.'
        p.write_text(json.dumps(value))
        e.rebuild_index(self.project, authority='local', home_dir=self.home)
        self.assertEqual([], m.build_plan(home_dir=self.home)['blockers'])
        before = self.snapshot()
        with self.assertRaises(ValueError):
            self.apply(expected_domain_revision=result['domain_revision'])
        self.assertEqual(before, self.snapshot())

    def test_transaction_failure_rolls_back_marker_and_owned_directories(self):
        self.seed()
        self.plan()
        before = self.snapshot()
        original = e._atomic_write_bytes
        def fail(path, raw):
            if path.parent.name == 'lessons':
                raise OSError('synthetic interrupted import')
            return original(path, raw)
        with mock.patch.object(e, '_atomic_write_bytes', side_effect=fail):
            with self.assertRaises(OSError): self.apply()
        self.assertEqual(before, self.snapshot())
        self.assertEqual('committed', self.apply()['status'])

    def test_marker_protocol_rejects_malformed_namespace_and_stale_digest_is_historical(self):
        self.seed()
        self.plan()
        self.apply()
        path = next((self.store / '.import-completions').glob('*.json'))
        original = path.read_bytes()
        marker = json.loads(original)
        for field, value in [('schema_version', True), ('namespace', 'receipts'), ('import_id', 'bad'),
                             ('approved_plan_file_sha256', []), ('targets', [dict(type=[], id='x', payload_sha256='0' * 64)])]:
            bad = {**marker, field: value}
            path.write_text(json.dumps(bad))
            before = self.snapshot()
            self.assertTrue(m.build_plan(home_dir=self.home)['blockers'])
            self.assertEqual(before, self.snapshot())
        path.write_bytes(b' ' * 1048577)
        self.assertTrue(m.build_plan(home_dir=self.home)['blockers'])
        path.write_bytes(original)
        path.unlink()
        path.symlink_to(self.planfile)
        self.assertTrue(m.build_plan(home_dir=self.home)['blockers'])
        path.unlink()
        path.write_bytes(original)
        lesson = next((self.store / 'lessons').glob('*.json'))
        lesson.unlink()
        self.assertEqual([], m.build_plan(home_dir=self.home)['blockers'])

    def test_duplicate_only_import_advances_revision_without_overwrite_or_usage_sum(self):
        self.seed()
        self.plan(ready=True)
        first = self.apply()
        canonical = {p: p.read_bytes() for folder in m.CANONICAL for p in (self.store / folder).glob('*.json')}
        plan = self.plan()
        for row in plan['records']:
            row['review']['disposition'] = 'duplicate'
        self.save(plan)
        second = self.apply()
        self.assertNotEqual(first['domain_revision'], second['domain_revision'])
        self.assertEqual(canonical, {p: p.read_bytes() for p in canonical})
        self.assertEqual(2, len(list((self.store / '.import-completions').glob('*.json'))))
        before = self.snapshot()
        with self.assertRaises(ValueError):
            self.apply(expected_domain_revision=first['domain_revision'])
        self.assertEqual(before, self.snapshot())

    def test_qualified_collisions_remap_and_hold_preserve_sources_and_receipts(self):
        self.seed('a' * 16)
        self.seed('b' * 16)
        receipt = dict(schema_version=1, operation_id='operation.shared', manifest_fingerprint='1' * 64,
                       resulting_ids=[evidence()['id']])
        for partition in ['a' * 16, 'b' * 16]:
            p = self.sources / partition / 'receipts' / 'operation.shared.json'
            p.parent.mkdir()
            p.write_text(json.dumps({**receipt, 'manifest_fingerprint': ('1' if partition[0] == 'a' else '2') * 64}))
        plan = self.plan()
        for row in plan['records']:
            if row['source']['partition'][0] == 'b':
                row['review'] = dict(disposition='hold', reason='Retain second qualified graph privately', targets=[])
        for receipt in plan['receipts']:
            row = next(r for r in plan['records'] if r['source']['partition'] == receipt['identity']['partition'] and r['source']['id'] == receipt['original']['resulting_ids'][0])
            receipt['review'] = dict(reason='Explicit qualified historical result', outcomes=[dict(source=row['source'], disposition=row['review']['disposition'], targets=[dict(destination=t['destination'], id=t['id']) for t in row['review']['targets']])])
        self.save(plan)
        before = m._tree(self.sources)[0]
        self.apply()
        self.assertEqual(before, m._tree(self.sources)[0])
        self.assertFalse((self.store / 'receipts').exists())
        self.assertEqual(1, len(list((self.store / 'lessons').glob('*.json'))))

    def test_complete_validator_checks_real_pinned_project_projections_before_mutation(self):
        self.seed()
        plan = self.plan('project')
        (self.project / 'AGENTS.md').write_text('Pinned but invalid static projection')
        for row in plan['records']:
            if row['source']['type'] == 'lesson':
                row['review']['targets'][0]['payload']['delivery'] = dict(
                    mode='static', host='codex', path='AGENTS.md', instruction_path=None, enforcement_target=None)
        # Re-review the changed surface so only the complete graph/projection seam
        # (not freshness) can catch the missing instruction projection.
        plan['destinations']['project'] = m.build_plan(home_dir=self.home, project_roots={'project': self.project})['destinations']['project']
        self.save(plan)
        self.assertTrue(m.validate_plan(plan, home_dir=self.home)['complete'])
        before = self.snapshot()
        with self.assertRaisesRegex(ValueError, 'complete prospective'):
            self.apply('project')
        self.assertEqual(before, self.snapshot())

    def test_hard_exit_leaves_same_root_recoverable_marker_and_graph_transaction(self):
        for destination in ['user', 'project']:
            with self.subTest(destination=destination):
                self.seed()
                self.plan(destination)
                source = m._tree(self.sources)[0]
                code = '''import os,sys
sys.path.insert(0,sys.argv[1])
import session_learning_user_store_migrate as m
e=m.engine
original=e._atomic_write_bytes
def crash(path,raw):
    original(path,raw)
    if path.parent.name == 'lessons': os._exit(73)
e._atomic_write_bytes=crash
m.import_domain(plan_file=sys.argv[2],approved_plan_file_sha256=sys.argv[3],home_dir=sys.argv[4],destination=sys.argv[5])
'''
                result = subprocess.run([sys.executable, '-c', code, str(Path(m.__file__).parent), str(self.planfile), self.sha, str(self.home), destination], capture_output=True, timeout=20)
                self.assertEqual(73, result.returncode, result.stderr)
                store = self.store if destination == 'user' else self.project / '.session-learning'
                confinement = store if destination == 'user' else self.project
                self.assertTrue(list((store / '.transactions').glob('*/journal.json')))
                self.assertTrue(list((store / '.import-completions').glob('*.json')))
                before = self.snapshot()
                with self.assertRaises(ValueError): self.apply(destination)
                self.assertEqual(before, self.snapshot())
                with e.writer_lock(self.project, authority='local' if destination == 'user' else 'project', canonical_target=store if destination == 'user' else None):
                    self.assertEqual(1, e.recover_transactions(confinement, transaction_store=store))
                self.assertFalse(list((store / '.import-completions').glob('*.json')))
                self.assertFalse(list((store / 'lessons').glob('*.json')))
                self.assertFalse(list((store / 'evidence').glob('*.json')))
                self.assertEqual(source, m._tree(self.sources)[0])
                self.assertFalse(e.user_store_ready(home_dir=self.home))
                # A fresh reviewed snapshot can import after ordinary recovery;
                # this backend never automatically recovers stale approved plans.
                self.plan(destination)
                self.assertEqual('committed', self.apply(destination)['status'])
                if destination == 'user':
                    import shutil
                    shutil.rmtree(store)

    def test_unrelated_drift_after_owned_lock_scaffolding_is_not_waived(self):
        self.seed()
        self.plan()
        original = e.writer_lock
        from contextlib import contextmanager
        @contextmanager
        def drift(*args, **kwargs):
            with original(*args, **kwargs):
                (self.store / 'unrelated').write_text('Unrelated later writer')
                yield
        source = m._tree(self.sources)[0]
        with mock.patch.object(e, 'writer_lock', side_effect=drift):
            with self.assertRaises(ValueError): self.apply()
        self.assertEqual(source, m._tree(self.sources)[0])
        self.assertEqual(b'Unrelated later writer', (self.store / 'unrelated').read_bytes())
        self.assertFalse((self.store / '.import-completions').exists())

    def test_differing_source_id_cannot_duplicate_by_substituting_retained_payload(self):
        self.seed()
        self.plan(ready=True)
        self.apply()
        self.seed('b' * 16)
        path = next((self.sources / ('b' * 16) / 'lessons').glob('*.json'))
        value = json.loads(path.read_bytes())
        value['statement'] = 'Different source content is not a duplicate.'
        path.write_text(json.dumps(value))
        plan = self.plan()
        for row in plan['records']:
            row['review']['disposition'] = 'duplicate'
            if row['source']['type'] == 'lesson':
                row['review']['targets'][0]['payload'] = json.loads(next((self.store / 'lessons').glob('*.json')).read_bytes())
        self.save(plan)
        before = self.snapshot()
        with self.assertRaises(ValueError): self.apply()
        self.assertEqual(before, self.snapshot())

    def test_current_plan_wrong_hash_does_not_recover_interrupted_journal(self):
        self.seed()
        self.plan()
        self.store.mkdir()
        journal = self.store / '.transactions' / 'interrupted'
        journal.mkdir(parents=True)
        (journal / 'journal.json').write_text('{}')
        before = self.snapshot()
        with self.assertRaises(ValueError):
            m.import_domain(plan_file=self.planfile, approved_plan_file_sha256='0' * 64,
                            home_dir=self.home, destination='user')
        self.assertEqual(before, self.snapshot())

    def test_marker_filename_schema_and_sorted_unique_targets_are_strict(self):
        self.seed()
        self.plan()
        self.apply()
        path = next((self.store / '.import-completions').glob('*.json'))
        raw = path.read_bytes()
        marker = json.loads(raw)
        for targets in [list(reversed(marker['targets'])), marker['targets'] * 2,
                        [dict(type='lesson', id=True, payload_sha256='0' * 64)]]:
            bad = {**marker, 'targets': targets}
            with self.assertRaises(ValueError): m._completion_marker(json.dumps(bad).encode(), path.name)
        with self.assertRaises(ValueError): m._completion_marker(raw, 'wrong.json')
        p = self.sources / ('a' * 16) / '.import-completions'
        p.mkdir()
        (p / path.name).write_bytes(raw)
        self.assertTrue(m.build_plan(home_dir=self.home)['blockers'])


    def test_committed_marker_survives_lost_return_before_coordinator_bookkeeping(self):
        self.seed()
        self.plan()
        code = '''import os,sys
sys.path.insert(0,sys.argv[1])
import session_learning_user_store_migrate as m
original=m.engine.apply_file_transaction
def lost_return(*args,**kwargs):
    original(*args,**kwargs)
    os._exit(74)
m.engine.apply_file_transaction=lost_return
m.import_domain(plan_file=sys.argv[2],approved_plan_file_sha256=sys.argv[3],home_dir=sys.argv[4],destination='user')
'''
        result = subprocess.run([sys.executable, '-c', code, str(Path(m.__file__).parent), str(self.planfile), self.sha, str(self.home)], capture_output=True, timeout=20)
        self.assertEqual(74, result.returncode, result.stderr)
        self.assertFalse((self.store / '.transactions').exists())
        self.assertEqual(1, len(list((self.store / '.import-completions').glob('*.json'))))
        self.assertEqual([], e._validate_store_snapshot(self.home, store=self.store, authority='local', home_dir=self.home))
        self.assertFalse(e.user_store_ready(home_dir=self.home))

    def test_fully_remapped_second_qualified_graph_and_exact_payloads(self):
        self.seed()
        self.seed('b' * 16)
        plan = self.plan()
        for row in plan['records']:
            if row['source']['partition'][0] != 'b': continue
            target = row['review']['targets'][0]
            target['id'] += '.second'
            target['payload']['id'] = target['id']
            payload = target['payload']
            if payload['record_type'] == 'lesson':
                for provenance in payload['provenance']:
                    provenance['evidence_id'] += '.second'
            elif payload['record_type'] == 'case':
                payload['lesson_ids'] = [i + '.second' for i in payload['lesson_ids']]
        self.save(plan)
        self.apply()
        for row in plan['records']:
            target = row['review']['targets'][0]
            folder = next(folder for folder, kind in m.CANONICAL.items() if kind == target['payload']['record_type'])
            self.assertEqual(target['payload'], json.loads((self.store / folder / (target['id'] + '.json')).read_bytes()))

    def test_unrelated_invalid_layout_during_transaction_is_not_waived_as_owned_journal(self):
        self.seed()
        self.plan()
        original = e._atomic_write_bytes
        def drift(path, raw):
            original(path, raw)
            if path.parent.name == 'lessons':
                (self.store / 'lessons' / 'unrelated.txt').write_text('{}')
        with mock.patch.object(e, '_atomic_write_bytes', side_effect=drift):
            with self.assertRaises(ValueError): self.apply()
        self.assertFalse(list((self.store / '.import-completions').glob('*.json')))
        self.assertEqual('{}', (self.store / 'lessons' / 'unrelated.txt').read_text())

    def test_postwrite_validation_failure_restores_ready_store_exactly(self):
        self.seed()
        self.plan(ready=True)
        before = self.snapshot()
        original = e._validate_store_snapshot
        def fail(*args, **kwargs):
            if kwargs.get('_preloaded') is None:
                return ['Synthetic postwrite validation failure']
            return original(*args, **kwargs)
        with mock.patch.object(e, '_validate_store_snapshot', side_effect=fail):
            with self.assertRaises(ValueError): self.apply()
        self.assertEqual(before, self.snapshot())
        self.assertTrue(e.user_store_ready(home_dir=self.home))


if __name__ == '__main__':
    unittest.main()
