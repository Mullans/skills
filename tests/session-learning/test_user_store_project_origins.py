"""D2a2: explicit private source origins, never publication authorization."""
import copy
import hashlib
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile
import unittest
from unittest import mock
from typing import Any

import test_user_store_historical_links as historical
import test_user_store_migration as migration
from test_session_learning_extensions import draft
from test_session_learning_v2 import REPO_ROOT, evidence, v1_lesson


class ProjectOriginTests(unittest.TestCase):
    base: Path
    home: Path
    root: Path
    sources: Path
    temp: Any
    m: Any
    setUp = migration.MigrationPlanTests.setUp
    snapshot = migration.MigrationPlanTests.snapshot
    seed = migration.MigrationPlanTests.seed
    write = migration.MigrationPlanTests.write
    review = migration.MigrationPlanTests.review

    def old_project(self):
        archive = subprocess.run(['git', 'archive', historical.OLD, historical.PLUGIN],
                                 cwd=REPO_ROOT, capture_output=True, check=True, timeout=15).stdout
        archived = self.base / 'archived'
        with tarfile.open(fileobj=io.BytesIO(archive)) as stream:
            stream.extractall(archived, filter='data')
        value = draft(); value['target_authority'] = 'project'
        ev = evidence(); ev['authority'] = 'project'
        lesson = v1_lesson(); lesson['authority'] = 'project'
        inputs = self.base / 'inputs.json'; inputs.write_text(json.dumps([value, ev, lesson]))
        code = '''import json, sys, subprocess
from pathlib import Path
import session_learning as e
root,home,data=map(Path,sys.argv[1:4])
d,ev,lesson=json.loads(Path(sys.argv[4]).read_text())
def cli(command,*args):
    result=subprocess.run([sys.executable,e.__file__,command,*map(str,args),'--root',str(root),'--home-dir',str(home),'--data-dir',str(data)],capture_output=True,text=True,timeout=15)
    if result.returncode: raise RuntimeError(result.stderr)
    return json.loads(result.stdout)
cli('configure','--drafting','on')
source=home.parent/'draft-input.json'; source.write_text(json.dumps(d))
saved=cli('save-draft',source)
lesson=e.upgrade_lesson_record(lesson,authority='project')
manifest={'manifest_schema_version':3,'origin':'current_session',
 'expected_store_revision':e._extensions().store_revision(e,root,'project',home),
 'changes':[{'path':'.session-learning/evidence/'+ev['id']+'.json','json':ev},
            {'path':'.session-learning/lessons/'+lesson['id']+'.json','json':lesson}]}
source=home.parent/'manifest-input.json'; source.write_text(json.dumps(manifest))
result=cli('accept-draft',source,'--draft-id',saved['id'],'--expected-sha256',saved['expected_sha256'])
print(json.dumps({'result':result,'partition':e.project_key(root)}))
'''
        env = self.env(); env['PYTHONPATH'] = str(archived / historical.PLUGIN / 'scripts')
        result = subprocess.run([sys.executable, '-B', '-c', code, str(self.root), str(self.home),
                                 str(self.base / 'data'), str(inputs)], env=env,
                                capture_output=True, text=True, timeout=30)
        self.assertEqual(0, result.returncode, result.stderr)
        result = json.loads(result.stdout)
        self.assertEqual('accepted', result['result']['disposition'])
        self.partition = result['partition']
        self.assertEqual(self.partition, self.m.engine.project_key(self.root))
        return next(self.sources.glob('*/staging/drafts/*.json'))

    def env(self):
        env = os.environ.copy()
        env.update(HOME=str(self.home), USERPROFILE=str(self.home), PYTHONDONTWRITEBYTECODE='1')
        for key in ('PLUGIN_DATA', 'CLAUDE_PLUGIN_DATA', 'PLUGIN_ROOT', 'CLAUDE_PLUGIN_ROOT'):
            env.pop(key, None)
        return env

    def build(self, known=True, **kwargs):
        return self.m.build_plan(home_dir=self.home,
            source_project_roots={self.partition: self.root} if known else {}, **kwargs)

    def approve(self, plan, known=True):
        link = plan['historical_links'][0]
        link['review'] = {'disposition': 'retained-project' if known else 'held-private',
                          'reason': 'Keep this specific project metadata private; no publication',
                          'outcomes': {'association': link['association'],
                                       'result_sources': copy.deepcopy(link['result_sources']),
                                       'reference_sources': copy.deepcopy(link['reference_sources']),
                                       'publication': 'none'}}
        return plan

    def assert_complete(self, plan, expected=True):
        result = self.m.validate_plan(plan, home_dir=self.home)
        self.assertEqual(expected, result['complete'], result['errors'])
        return result

    def cli(self, *args):
        return subprocess.run([sys.executable, '-B', str(migration.SCRIPT), '--home', str(self.home), *args],
                              capture_output=True, text=True, env=self.env(), timeout=15)

    def test_real_project_default_and_explicit_map_review_are_read_only(self):
        self.old_project()
        before = self.snapshot(); dirs = sorted(str(p) for p in self.base.rglob('*') if p.is_dir())
        unknown = self.build(False)
        self.assert_complete(unknown, False)
        plan = self.build()
        self.assertEqual(5, plan['plan_schema_version'])
        self.assertEqual({self.partition: str(self.root)}, plan['source_project_roots'])
        self.assertEqual({}, plan['project_roots'])
        self.assertEqual([], plan['records']); self.assertEqual([], plan['receipts'])
        link = plan['historical_links'][0]
        self.assertEqual(3, link['link_schema_version'])
        self.assertEqual('retained-project-v1', link['association'])
        self.assertEqual(str(self.root), link['origin']['root'])
        self.assertEqual('.session-learning/receipts/' + link['receipt_identity']['operation_id'] + '.json',
                         link['receipt_binding']['path'])
        self.assert_complete(plan, False)
        self.assert_complete(self.approve(plan))
        self.assertEqual(before, self.snapshot())
        self.assertEqual(dirs, sorted(str(p) for p in self.base.rglob('*') if p.is_dir()))
        self.assertFalse((self.home / '.agents/learning/user').exists())

    def test_unknown_specific_private_hold_has_no_verified_origin_or_receipt(self):
        self.old_project()
        before = self.snapshot()
        plan = self.build(False); link = plan['historical_links'][0]
        self.assertEqual('unverified-private-project-v1', link['association'])
        self.assertIsNone(link['origin']); self.assertIsNone(link['receipt_identity'])
        self.assertIsNone(link['receipt_binding']); self.assertEqual([], link['result_sources'])
        self.assert_complete(self.approve(plan, False))
        bad = copy.deepcopy(plan); bad['historical_links'][0]['review']['disposition'] = 'retained-project'
        self.assert_complete(bad, False)
        self.assertEqual(before, self.snapshot())

    def test_wrong_root_cross_partition_and_malformed_mapping_refuse(self):
        self.old_project()
        other = self.base / 'other'; other.mkdir()
        for mapping in ({self.partition: other}, {'b' * 16: self.root},
                        [], None, True, 'PRIVATE_SENTINEL', {'user': self.root},
                        {True: self.root}, {self.partition: True}, {self.partition: []},
                        {self.partition: ''}, {self.partition: self.base / 'absent'}):
            with self.subTest(mapping=mapping), self.assertRaises(ValueError):
                self.m.build_plan(home_dir=self.home, source_project_roots=mapping)

    def test_publication_mapping_is_not_source_origin_and_source_is_not_publication(self):
        self.old_project()
        plan = self.build(False, project_roots={'target': self.root})
        self.assertEqual('unverified-private-project-v1', plan['historical_links'][0]['association'])
        self.assert_complete(plan, False)
        plan = self.approve(self.build())
        self.assertEqual(['user'], list(plan['destinations']))
        plan['historical_links'][0]['review']['outcomes']['publication'] = 'user'
        self.assert_complete(plan, False)

    def test_project_receipt_missing_wrong_fingerprint_or_wrong_domain_never_substitutes(self):
        self.old_project()
        path = next((self.root / '.session-learning/receipts').glob('*.json'))
        raw = path.read_bytes()
        for mode in ('global', 'legacy-local', 'fingerprint', 'ids'):
            with self.subTest(mode=mode):
                path.write_bytes(raw)
                if mode in ('global', 'legacy-local'):
                    target = ((self.home / '.agents/learning/user/receipts') if mode == 'global'
                              else (self.sources / self.partition / 'receipts')) / path.name
                    target.parent.mkdir(parents=True, exist_ok=True); target.write_bytes(raw); path.unlink()
                else:
                    value = json.loads(raw)
                    if mode == 'fingerprint': value['manifest_fingerprint'] = 'f' * 64
                    else: value['resulting_ids'] = ['lesson.other']
                    path.write_text(json.dumps(value))
                before = self.snapshot()
                plan = self.build()
                self.assertTrue(plan['blockers'])
                self.assert_complete(plan, False)
                self.assertEqual(before, self.snapshot())
                if mode in ('global', 'legacy-local'): target.unlink()
        path.write_bytes(raw)

    def test_unknown_hold_cannot_waive_unknown_or_malformed_handoff(self):
        self.old_project()
        path = next(self.sources.glob('*/staging/acceptance/*.json')); raw = path.read_bytes()
        for mode in ('protocol', 'patch', 'revision', 'authority', 'ids', 'operation', 'payload'):
            value = json.loads(raw)
            if mode == 'protocol': value['prepared_schema_version'] = 1
            elif mode == 'patch': value['manifest']['changes'][0] = {'path': value['manifest']['changes'][0]['path'], 'evidence_patch': {}}
            elif mode == 'revision': value['manifest']['expected_store_revision'] = {}
            elif mode == 'authority': value['authority'] = 'local'
            elif mode == 'ids': value['manifest']['changes'][0]['path'] = '.session-learning/evidence/evidence.other.json'
            elif mode == 'operation': value['draft_sha256'] = 'f' * 64
            else: value['manifest']['changes'][0]['json']['schema_version'] = True
            path.write_text(json.dumps(value))
            for known in (False, True):
                with self.subTest(mode=mode, known=known):
                    plan = self.build(known)
                    self.assertTrue(plan['blockers'])
                    self.assert_complete(plan, False)
        path.write_bytes(raw)

    def test_referenced_origin_symlinks_or_types_never_hold_waived(self):
        self.old_project()
        receipt = next((self.root / '.session-learning/receipts').glob('*.json'))
        raw = receipt.read_bytes()
        other = self.base / 'copy.json'; other.write_bytes(raw)
        receipt.unlink(); receipt.symlink_to(other)
        before = self.snapshot()
        plan = self.build()
        self.assertTrue(plan['blockers']); self.assert_complete(plan, False)
        self.assertEqual(before, self.snapshot())
        receipt.unlink(); receipt.write_text('[]')
        plan = self.build(); self.assertTrue(plan['blockers']); self.assert_complete(plan, False)
        receipt.write_bytes(raw)
        rootlink = self.base / 'root-link'; rootlink.symlink_to(self.root, target_is_directory=True)
        with self.assertRaises(ValueError):
            self.m.build_plan(home_dir=self.home, source_project_roots={self.partition: rootlink})

    def test_missing_handoff_and_later_payload_bytes_have_honest_separate_binding(self):
        self.old_project()
        path = next((self.root / '.session-learning/lessons').glob('*.json'))
        value = json.loads(path.read_bytes()); value['statement'] = 'Later compatible project guidance, not historical accepted bytes.'
        path.write_text(json.dumps(value))
        plan = self.approve(self.build()); self.assert_complete(plan)
        source = next(s for s in plan['historical_links'][0]['result_sources'] if s['type'] == 'lesson')
        self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), source['sha256'])
        self.assertNotEqual(value, next(c['json'] for c in plan['historical_links'][0]['handoff']['original']['manifest']['changes'] if c['json']['record_type'] == 'lesson'))
        next(self.sources.glob('*/staging/acceptance/*.json')).unlink()
        plan = self.approve(self.build()); self.assertIsNone(plan['historical_links'][0]['handoff'])
        self.assert_complete(plan)

    def test_origin_guard_pins_referenced_bytes_and_directory_identity_not_whole_tree(self):
        self.old_project()
        plan = self.approve(self.build()); self.assert_complete(plan)
        unrelated = self.root / 'unrelated.txt'; unrelated.write_text('new unrelated work')
        ignored = self.root / '.session-learning/lessons/lesson.unrelated.json'; ignored.write_text('{}')
        self.assert_complete(plan)
        ignored.unlink()
        path = next((self.root / '.session-learning/lessons').glob('*.json'))
        raw = path.read_bytes(); path.write_bytes(raw + b' ')
        with self.assertRaises(ValueError): self.m.validate_plan(plan, home_dir=self.home)
        path.write_bytes(raw)
        moved = self.base / 'moved'; self.root.rename(moved)
        shutil.copytree(moved, self.root)
        with self.assertRaises(ValueError): self.m.validate_plan(plan, home_dir=self.home)

    def test_cli_explicit_origin_and_bad_mappings_are_sanitized_read_only(self):
        self.old_project()
        before = self.snapshot()
        result = self.cli('--source-project', self.partition + '=' + str(self.root), 'plan', '--private-json')
        self.assertEqual(0, result.returncode, result.stderr)
        plan = self.approve(json.loads(result.stdout))
        self.assertEqual(before, self.snapshot())
        path = self.base / 'private-plan.json'; path.write_text(json.dumps(plan)); before = self.snapshot()
        result = self.cli('validate', str(path))
        self.assertEqual(0, result.returncode, result.stderr); self.assertTrue(json.loads(result.stdout)['complete'])
        for items in (['PRIVATE_SENTINEL'], ['PRIVATE_SENTINEL=PRIVATE_SENTINEL'],
                      [self.partition + '='], [self.partition + '=' + str(self.root)] * 2):
            args = [arg for item in items for arg in ('--source-project', item)]
            result = self.cli(*args, 'plan', '--private-json')
            self.assertEqual(2, result.returncode); self.assertEqual('', result.stdout)
            self.assertNotIn('PRIVATE_SENTINEL', result.stderr)
        self.assertEqual(before, self.snapshot())

    def test_origin_replacement_between_referenced_reads_is_blocked(self):
        self.old_project()
        original = self.m._origin_read
        swapped = False
        def read(root, relative=None, **kwargs):
            nonlocal swapped
            raw = original(root, relative, **kwargs)
            if not swapped and relative is not None and '/receipts/' in relative:
                swapped = True
                moved = self.base / 'old-origin'
                self.root.rename(moved)
                shutil.copytree(moved, self.root)
            return raw
        with mock.patch.object(self.m, '_origin_read', read):
            plan = self.build()
        self.assertTrue(plan['blockers'])
        # The transient mixed snapshot is refused, not silently repaired when
        # a later read sees a stable replacement checkout.
        with self.assertRaises(ValueError):
            self.m.validate_plan(plan, home_dir=self.home)

    def test_actual_cli_unknown_unreviewed_then_specific_hold_and_malformed_plan_mapping(self):
        self.old_project()
        result = self.cli('plan', '--private-json')
        self.assertEqual(0, result.returncode, result.stderr)
        plan = json.loads(result.stdout)
        path = self.base / 'private-plan.json'; path.write_text(json.dumps(plan))
        before = self.snapshot()
        result = self.cli('validate', str(path))
        self.assertEqual(2, result.returncode); self.assertFalse(json.loads(result.stdout)['complete'])
        self.assertEqual(before, self.snapshot())
        self.approve(plan, False); path.write_text(json.dumps(plan)); before = self.snapshot()
        result = self.cli('validate', str(path))
        self.assertEqual(0, result.returncode, result.stderr)
        self.assertEqual(before, self.snapshot())
        for value in (None, [], True, 'PRIVATE_SENTINEL', {'PRIVATE_SENTINEL': str(self.root)},
                      {self.partition: False}, {self.partition: {}}):
            bad = copy.deepcopy(plan); bad['source_project_roots'] = value
            with self.subTest(value=value), self.assertRaises(ValueError):
                self.m.validate_plan(bad, home_dir=self.home)
            path.write_text(json.dumps(bad)); before = self.snapshot()
            result = self.cli('validate', str(path))
            self.assertEqual(2, result.returncode); self.assertEqual('', result.stdout)
            self.assertNotIn('PRIVATE_SENTINEL', result.stderr)
            self.assertEqual(before, self.snapshot())

    def test_project_result_missing_ambiguous_wrong_type_and_parent_symlink_are_blockers(self):
        self.old_project()
        path = next((self.root / '.session-learning/lessons').glob('*.json'))
        raw = path.read_bytes()
        path.unlink()
        self.assertTrue(self.build()['blockers'])
        path.write_text('[]'); self.assertTrue(self.build()['blockers'])
        path.write_bytes(raw)
        duplicate = self.root / '.session-learning/cases' / path.name
        duplicate.parent.mkdir(exist_ok=True)
        duplicate.write_bytes(raw); self.assertTrue(self.build()['blockers']); duplicate.unlink()
        directory = path.parent
        saved = self.base / 'lessons'; directory.rename(saved)
        directory.symlink_to(saved, target_is_directory=True)
        self.assertTrue(self.build()['blockers'])

    def test_review_and_association_tampering_cannot_grant_publication_or_verify_held(self):
        self.old_project()
        plan = self.approve(self.build())
        for field, value in (('association', 'mapped-local-v1'), ('origin', None),
                             ('receipt_binding', None), ('result_sources', []),
                             ('link_schema_version', 1)):
            bad = copy.deepcopy(plan); bad['historical_links'][0][field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                self.m.validate_plan(bad, home_dir=self.home)
        for value in ([], {}, None, True, 'PRIVATE_SENTINEL'):
            bad = copy.deepcopy(plan); bad['historical_links'][0]['review']['disposition'] = value
            with self.subTest(value=value), self.assertRaises(ValueError):
                self.m.validate_plan(bad, home_dir=self.home)
        for value in ([], {}, None, True):
            bad = copy.deepcopy(plan); bad['historical_links'][0]['review']['outcomes'] = value
            self.assert_complete(bad, False)

    def test_plan2_refused_with_regenerate_review_message(self):
        self.old_project()
        plan = self.build(); plan['plan_schema_version'] = 2
        with self.assertRaisesRegex(ValueError, 'regenerate and review'):
            self.m.validate_plan(plan, home_dir=self.home)
        path = self.base / 'private-plan.json'; path.write_text(json.dumps(plan))
        result = self.cli('validate', str(path))
        self.assertEqual(2, result.returncode); self.assertIn('regenerate and review', result.stderr)

    def import_plan(self, same_target=False):
        self.old_project()
        # Keep the ordinary archived configure output intact. Removing it here
        # previously hid the configured-project publication compatibility gap.
        self.seed('a' * 16)
        plan = self.review(self.build(project_roots={'target': self.root} if same_target else {}),
                           'project' if same_target else 'general', 'target' if same_target else 'user')
        if same_target:
            for row in plan['records']:
                target = row['review']['targets'][0]
                target['id'] += '.new'; target['payload']['id'] = target['id']
                target['payload']['authority'] = 'project'
                if row['source']['type'] == 'lesson':
                    target['payload']['provenance'][0]['evidence_id'] += '.new'
                    target['payload']['delivery']['instruction_path'] = 'AGENTS.md'
        self.approve(plan); self.assert_complete(plan)
        path = self.base / 'approved.json'; path.write_text(json.dumps(plan))
        return plan, dict(plan_file=path, approved_plan_file_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                          home_dir=self.home, destination='target' if same_target else 'user')

    def test_backend_changed_origin_refuses_before_mutation(self):
        plan, args = self.import_plan()
        path = next((self.root / '.session-learning/receipts').glob('*.json'))
        path.write_bytes(path.read_bytes() + b' ')
        before = self.snapshot()
        with self.assertRaises(ValueError): self.m.import_domain(**args)
        self.assertEqual(before, self.snapshot())
        self.assertFalse((self.home / '.agents/learning/user').exists())

    def test_backend_result_bytes_and_retry_origin_guards_remain_read_only(self):
        plan, args = self.import_plan()
        path = next((self.root / '.session-learning/lessons').glob('*.json'))
        raw = path.read_bytes(); path.write_bytes(raw + b' ')
        before = self.snapshot()
        with self.assertRaises(ValueError): self.m.import_domain(**args)
        self.assertEqual(before, self.snapshot())
        path.write_bytes(raw)
        result = self.m.import_domain(**args)
        for path in (path, next((self.root / '.session-learning/receipts').glob('*.json'))):
            raw = path.read_bytes(); path.write_bytes(raw + b' ')
            before = self.snapshot()
            with self.assertRaises(ValueError):
                self.m.import_domain(**args, expected_domain_revision=result['domain_revision'])
            self.assertEqual(before, self.snapshot())
            path.write_bytes(raw)
        self.assertEqual('already-committed', self.m.import_domain(
            **args, expected_domain_revision=result['domain_revision'])['status'])

    def test_origin_same_as_publication_target_new_outputs_and_exact_retry_allowed(self):
        plan, args = self.import_plan(True)
        sources = {p: p.read_bytes() for folder in ('receipts', 'lessons', 'evidence')
                   for p in (self.root / '.session-learning' / folder).glob('*.json')}
        config = self.root / '.session-learning/config.local.json'
        raw_config = config.read_bytes()
        effective = self.m.engine._extensions().configuration(self.m.engine, self.root, self.home)
        self.assertTrue(effective['effective']['drafting_enabled'])
        self.assertIn({'path': 'config.local.json', 'kind': 'file',
                       'sha256': hashlib.sha256(raw_config).hexdigest()},
                      plan['destinations']['target']['inventory'])
        result = self.m.import_domain(**args)
        self.assertEqual('committed', result['status'])
        self.assertEqual(sources, {p: p.read_bytes() for p in sources})
        retry = self.m.import_domain(**args, expected_domain_revision=result['domain_revision'])
        self.assertEqual('already-committed', retry['status'])
        self.assertEqual(raw_config, config.read_bytes())
        self.assertEqual(effective, self.m.engine._extensions().configuration(self.m.engine, self.root, self.home))
        self.assertEqual(sources, {p: p.read_bytes() for p in sources})

    def test_supported_project_config_names_are_pinned_without_publication_consent(self):
        self.old_project()
        shared = self.root / '.session-learning/config.json'
        settings = dict(self.m.engine.DEFAULT_CONFIG, retrieval_enabled=False,
                        cooldown_user_prompts=0, python_path=sys.executable)
        shared.write_bytes(json.dumps(settings, indent=3).encode() + b'\n')
        before = self.snapshot()
        plan = self.approve(self.build(project_roots={'target': self.root}))
        self.assert_complete(plan)
        self.assertEqual([], plan['records'])
        self.assertEqual(before, self.snapshot())
        self.assertEqual([], [target for row in plan['records'] for target in row['review']['targets']])
        # Source-origin association never substitutes for per-record approval.
        self.seed()
        plan = self.review(self.build(project_roots={'target': self.root}), 'project', 'target')
        for row in plan['records']:
            row['review']['targets'][0]['publish_approved'] = False
        self.assert_complete(self.approve(plan), False)

    def test_config_metadata_strict_validation_and_scope_are_read_only(self):
        self.old_project()
        store = self.root / '.session-learning'
        private = store / 'config.local.json'
        original = private.read_bytes()
        invalid = [b'[]', b'{', b'{"schema_version":1,"schema_version":1}',
                   b'{"schema_version":NaN}', b'{}',
                   b'{"schema_version":1}' + b' ' * 65536]
        for value in ({'schema_version': True}, {'schema_version': 2},
                      {'schema_version': 1, 'unknown': False},
                      {'schema_version': 1, 'drafting_enabled': 1},
                      {'schema_version': 1, 'activity_audit_enabled': None},
                      {'schema_version': 1, 'retrieval_diagnostics_enabled': 'on'},
                      {'schema_version': 1, 'retrieval_enabled': []},
                      {'schema_version': 1, 'cooldown_user_prompts': True},
                      {'schema_version': 1, 'max_lessons_per_event': -1},
                      {'schema_version': 1, 'max_context_characters': 1.5},
                      {'schema_version': 1, 'configuration_owner': 123},
                      {'schema_version': 1, 'python_path': ''},
                      {'schema_version': 1, 'python_path': 'relative/python'},
                      {'schema_version': 1, 'python_path': []}):
            invalid.append(json.dumps(value).encode())
        for name in ('config.local.json', 'config.json'):
            path = store / name
            for raw in invalid:
                with self.subTest(name=name, raw=raw[:80]):
                    path.write_bytes(raw)
                    before = self.snapshot()
                    plan = self.build(project_roots={'target': self.root})
                    self.assertTrue(plan['blockers'])
                    self.assert_complete(self.approve(plan), False)
                    self.assertEqual(before, self.snapshot())
            path.unlink()
            outside = self.base / 'outside-config.json'; outside.write_bytes(original)
            path.symlink_to(outside)
            before = self.snapshot()
            plan = self.build(project_roots={'target': self.root})
            self.assertTrue(plan['blockers']); self.assert_complete(self.approve(plan), False)
            self.assertEqual(before, self.snapshot())
            path.unlink()
            for kind in ('directory', 'special'):
                with self.subTest(name=name, kind=kind):
                    path.mkdir() if kind == 'directory' else os.mkfifo(path)
                    before = self.snapshot()
                    plan = self.build(project_roots={'target': self.root})
                    self.assertTrue(plan['blockers']); self.assert_complete(self.approve(plan), False)
                    self.assertEqual(before, self.snapshot())
                    path.rmdir() if kind == 'directory' else path.unlink()
            private.write_bytes(original)
        for name in ('config.other.json', 'config.local.json.bak'):
            path = store / name; path.write_bytes(original)
            self.assertTrue(self.build(project_roots={'target': self.root})['blockers'])
            path.unlink()
        user = self.home / '.agents/learning/user'; user.mkdir()
        for name in ('config.json', 'config.local.json'):
            path = user / name; path.write_bytes(original)
            before = self.snapshot()
            plan = self.build(project_roots={'target': self.root})
            self.assertIn('unknown or interrupted destination layout', plan['blockers'])
            self.assertEqual(before, self.snapshot()); path.unlink()

    def test_configuration_edits_before_lock_and_during_transaction_refuse(self):
        import session_learning_user_store_import as backend
        from contextlib import contextmanager, nullcontext
        for phase in ('before', 'lock', 'transaction'):
            if phase != 'before':
                self.temp.cleanup(); self.setUp()
            with self.subTest(phase=phase):
                plan, args = self.import_plan(True)
                path = self.root / '.session-learning/config.local.json'
                raw = path.read_bytes()
                before = self.snapshot()
                if phase == 'before':
                    path.write_bytes(raw + b' ')
                    patch = nullcontext()
                elif phase == 'lock':
                    original = backend.e.writer_lock
                    @contextmanager
                    def changed(*a, **kw):
                        with original(*a, **kw):
                            path.write_bytes(raw + b' ')
                            yield
                    patch = mock.patch.object(backend.e, 'writer_lock', changed)
                else:
                    original = backend.e.apply_file_transaction
                    def changed(*a, **kw):
                        validator = kw['validator']
                        def check():
                            path.write_bytes(raw + b' ')
                            return validator()
                        return original(*a, **{**kw, 'validator': check})
                    patch = mock.patch.object(backend.e, 'apply_file_transaction', changed)
                with patch, self.assertRaises(ValueError):
                    self.m.import_domain(**args)
                self.assertEqual(raw + b' ', path.read_bytes())
                path.write_bytes(raw)
                self.assertEqual(before, self.snapshot())
                self.assertFalse((self.root / '.session-learning/.import-completions').exists())

    def test_stale_and_fresh_retry_tokens_cannot_approve_configuration_edit(self):
        import session_learning_user_store_import as backend
        plan, args = self.import_plan(True)
        result = self.m.import_domain(**args)
        path = self.root / '.session-learning/config.local.json'
        raw = path.read_bytes()
        # Semantically equivalent whitespace is still unapproved raw-byte drift.
        path.write_bytes(raw + b' ')
        fresh, _ = self.m._destination(self.root, self.root / '.session-learning')
        for token in (result['domain_revision'], backend._revision(fresh)):
            before = self.snapshot()
            with self.assertRaises(ValueError):
                self.m.import_domain(**args, expected_domain_revision=token)
            self.assertEqual(before, self.snapshot())
        path.write_bytes(raw)
        self.assertEqual('already-committed', self.m.import_domain(
            **args, expected_domain_revision=result['domain_revision'])['status'])

    def test_backend_rechecks_origin_under_lock_and_transaction(self):
        import session_learning_user_store_import as backend
        for phase in ('lock', 'transaction'):
            with self.subTest(phase=phase):
                plan, args = self.import_plan()
                path = next((self.root / '.session-learning/receipts').glob('*.json'))
                raw = path.read_bytes()
                before = self.snapshot()
                if phase == 'lock':
                    original = backend.e.writer_lock
                    from contextlib import contextmanager
                    @contextmanager
                    def changed(*a, **kw):
                        with original(*a, **kw):
                            path.write_bytes(raw + b' ')
                            yield
                    patch = mock.patch.object(backend.e, 'writer_lock', changed)
                else:
                    original = backend.e.apply_file_transaction
                    def changed(*a, **kw):
                        validator = kw['validator']
                        def check():
                            path.write_bytes(raw + b' ')
                            return validator()
                        return original(*a, **{**kw, 'validator': check})
                    patch = mock.patch.object(backend.e, 'apply_file_transaction', changed)
                with patch, self.assertRaises(ValueError): self.m.import_domain(**args)
                path.write_bytes(raw)
                self.assertEqual(before, self.snapshot())
                # A fresh isolated fixture for the next subcase.
                if phase == 'lock':
                    self.temp.cleanup(); self.setUp()


if __name__ == '__main__':
    unittest.main()
