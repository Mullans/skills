"""Read-only linkage of real pre-U01 accepted operations; no dual runtime imports."""
import copy
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tarfile
import unittest
from typing import Any

import test_user_store_migration as migration_tests
SCRIPT = migration_tests.SCRIPT
from test_session_learning_extensions import draft
from test_session_learning_v2 import REPO_ROOT, evidence, v1_lesson

OLD = '84ecd483fac30e8204264d4e73fb2f6f404a29f5'
PLUGIN = 'plugins/mullans-productivity/skills/session-learning'


class HistoricalLinkTests(unittest.TestCase):
    base: Path
    home: Path
    root: Path
    sources: Path
    m: Any
    setUp = migration_tests.MigrationPlanTests.setUp
    write = migration_tests.MigrationPlanTests.write
    build = migration_tests.MigrationPlanTests.build
    review = migration_tests.MigrationPlanTests.review
    snapshot = migration_tests.MigrationPlanTests.snapshot

    def old_accepted(self):
        archive = subprocess.run(['git', 'archive', OLD, PLUGIN], cwd=REPO_ROOT,
                                 capture_output=True, check=True, timeout=15).stdout
        archived = self.base / 'archived'
        with tarfile.open(fileobj=io.BytesIO(archive)) as stream:
            stream.extractall(archived, filter='data')
        inputs = self.base / 'inputs.json'
        value = draft(); value['target_authority'] = 'local'
        ev = evidence(); ev['authority'] = 'local'
        lesson = v1_lesson(); lesson['authority'] = 'local'
        lesson['delivery'] = {'mode': 'dynamic', 'host': None, 'path': None,
                              'instruction_path': None, 'enforcement_target': None}
        inputs.write_text(json.dumps([value, ev, lesson]))
        code = '''import json, sys, subprocess
from pathlib import Path
import session_learning as e
x=e._extensions()
root,home,data=map(Path,sys.argv[1:4])
d,ev,lesson=json.loads(Path(sys.argv[4]).read_text())
def cli(command,*args):
    result=subprocess.run([sys.executable,e.__file__,command,*map(str,args),'--root',str(root),'--home-dir',str(home),'--data-dir',str(data)],capture_output=True,text=True,timeout=15)
    if result.returncode: raise RuntimeError(result.stderr)
    return json.loads(result.stdout)
cli('configure','--drafting','on')
draft_input=home.parent/'draft-input.json'; draft_input.write_text(json.dumps(d))
saved=cli('save-draft',draft_input)
lesson=e.upgrade_lesson_record(lesson,authority='local')
manifest={'manifest_schema_version':3,'origin':'current_session',
 'expected_store_revision':x.store_revision(e,root,'local',home),
 'changes':[{'path':'.session-learning/evidence/'+ev['id']+'.json','json':ev},
            {'path':'.session-learning/lessons/'+lesson['id']+'.json','json':lesson}]}
manifest_input=home.parent/'manifest-input.json'; manifest_input.write_text(json.dumps(manifest))
print(json.dumps(cli('accept-draft',manifest_input,'--draft-id',saved['id'],'--expected-sha256',saved['expected_sha256'])))
'''
        env = os.environ.copy()
        env.update(HOME=str(self.home), USERPROFILE=str(self.home), PYTHONDONTWRITEBYTECODE='1',
                   PYTHONPATH=str(archived / PLUGIN / 'scripts'))
        for key in ('PLUGIN_DATA', 'CLAUDE_PLUGIN_DATA', 'PLUGIN_ROOT', 'CLAUDE_PLUGIN_ROOT'):
            env.pop(key, None)
        result = subprocess.run([sys.executable, '-c', code, str(self.root), str(self.home),
                                 str(self.base / 'data'), str(inputs)], env=env,
                                capture_output=True, text=True, timeout=15)
        self.assertEqual(0, result.returncode, result.stderr)
        self.assertEqual('accepted', json.loads(result.stdout)['disposition'])
        return next(self.sources.glob('*/staging/drafts/*.json'))

    def approve_links(self, plan):
        for receipt in plan['receipts']:
            receipt['review'] = {'reason': 'Explicit historical receipt mapping', 'outcomes': [
                {'source': copy.deepcopy(r['source']), 'disposition': r['review']['disposition'],
                 'targets': [{'destination': t['destination'], 'id': t['id']} for t in r['review']['targets']]}
                for identifier in receipt['original']['resulting_ids'] for r in plan['records']
                if r['source']['partition'] == receipt['identity']['partition'] and r['source']['id'] == identifier]}
        for link in plan['historical_links']:
            receipt = next(r for r in plan['receipts'] if r['identity'] == link['receipt_identity'])
            link['review'] = {'disposition': 'mapped', 'reason': 'Historical association only; never replay',
                              'outcomes': copy.deepcopy(receipt['review']['outcomes'])}
        return plan

    def test_real_old_accepted_default_unreviewed_then_complete_preserves_every_byte(self):
        self.old_accepted()
        before = self.snapshot()
        directories = sorted(str(p) for p in self.base.rglob('*') if p.is_dir())
        plan = self.build()
        self.assertEqual(5, plan['plan_schema_version'])
        self.assertFalse(plan['blockers'], plan['blockers'])
        self.assertEqual(1, len(plan['historical_links']))
        link = plan['historical_links'][0]
        self.assertEqual(2, link['link_schema_version'])
        self.assertEqual('UNREVIEWED', link['review']['disposition'])
        self.assertFalse(self.m.validate_plan(plan, home_dir=self.home)['complete'])
        self.review(plan)
        self.assertFalse(self.m.validate_plan(plan, home_dir=self.home)['complete'])
        self.approve_links(plan)
        result = self.m.validate_plan(plan, home_dir=self.home)
        self.assertTrue(result['complete'], result['errors'])
        self.assertEqual('not-granted', result['authorization'])
        self.assertEqual(before, self.snapshot())
        self.assertEqual(directories, sorted(str(p) for p in self.base.rglob('*') if p.is_dir()))
        self.assertFalse((self.home / '.agents/learning/user').exists())

    def test_real_old_link_hold_remap_split_and_normal_receipt_collision_cli(self):
        self.old_accepted()
        first = self.base / 'first'; first.mkdir()
        second = self.base / 'second'; second.mkdir()
        plan = self.build(project_roots={'one': first, 'two': second})
        for r in plan['records']:
            r['review'] = {'disposition': 'hold', 'reason': 'Keep private', 'targets': []}
        self.approve_links(plan)
        plan['historical_links'][0]['review']['disposition'] = 'held'
        self.assertTrue(self.m.validate_plan(plan, home_dir=self.home)['complete'])
        plan = self.review(self.build())
        for r in plan['records']:
            t = r['review']['targets'][0]; t['id'] += '.mapped'; t['payload']['id'] = t['id']
            if r['source']['type'] == 'lesson': t['payload']['provenance'][0]['evidence_id'] += '.mapped'
        self.approve_links(plan)
        self.assertTrue(self.m.validate_plan(plan, home_dir=self.home)['complete'])
        plan = self.review(self.build(project_roots={'one': first, 'two': second}), 'project', 'one')
        for r in plan['records']:
            t = r['review']['targets'][0]; t['payload']['authority'] = 'project'
            if r['source']['type'] == 'lesson': t['payload']['delivery']['instruction_path'] = 'AGENTS.md'
            other = copy.deepcopy(t); other['destination'] = 'two'; r['review']['targets'].append(other)
        self.approve_links(plan)
        plan['historical_links'][0]['review']['disposition'] = 'split'
        self.assertTrue(self.m.validate_plan(plan, home_dir=self.home)['complete'])
        receipt = plan['receipts'][0]['original']
        dest = self.home / '.agents/learning/user/receipts'; dest.mkdir(parents=True)
        (dest / (receipt['operation_id'] + '.json')).write_text(json.dumps(receipt))
        args = [sys.executable, str(SCRIPT), '--home', str(self.home)]
        before = self.snapshot()
        directories = sorted(str(p) for p in self.base.rglob('*') if p.is_dir())
        result = subprocess.run(args + ['plan', '--private-json'], capture_output=True, text=True, timeout=15)
        self.assertEqual(0, result.returncode, result.stderr)
        plan = self.review(json.loads(result.stdout))
        for r in plan['records']:
            r['review'] = {'disposition': 'hold', 'reason': 'Preserve private', 'targets': []}
        self.assertFalse(self.m.validate_plan(plan, home_dir=self.home)['complete'])
        self.approve_links(plan); plan['historical_links'][0]['review']['disposition'] = 'held'
        private = self.base / 'plan.json'; private.write_text(json.dumps(plan))
        result = subprocess.run(args + ['validate', str(private)], capture_output=True, text=True, timeout=15)
        self.assertEqual(0, result.returncode, result.stderr)
        self.assertTrue(json.loads(result.stdout)['complete']); private.unlink()
        self.assertEqual(before, self.snapshot())
        self.assertEqual(directories, sorted(str(p) for p in self.base.rglob('*') if p.is_dir()))
        self.assertFalse((dest.parent / 'ready.json').exists())

    def test_renamed_archived_draft_filename_is_blocked_api_without_writes(self):
        path = self.old_accepted()
        raw = path.read_bytes()
        for suffix in ('.txt', '.JSON', ''):
            with self.subTest(suffix=suffix):
                renamed = path.with_name(json.loads(raw)['id'] + suffix)
                path.rename(renamed)
                try:
                    before = self.snapshot()
                    directories = sorted(str(p) for p in self.base.rglob('*') if p.is_dir())
                    plan = self.approve_links(self.review(self.build()))
                    result = self.m.validate_plan(plan, home_dir=self.home)
                    self.assertFalse(result['complete'])
                    self.assertIn('invalid staged draft', plan['blockers'])
                    self.assertEqual([], plan['historical_links'])
                    self.assertEqual(raw, renamed.read_bytes())
                    self.assertEqual(before, self.snapshot())
                    self.assertEqual(directories, sorted(str(p) for p in self.base.rglob('*') if p.is_dir()))
                    self.assertFalse((self.home / '.agents/learning/user').exists())
                finally:
                    renamed.rename(path)

    def test_renamed_archived_draft_filename_is_blocked_actual_cli_without_writes(self):
        path = self.old_accepted()
        raw = path.read_bytes()
        args = [sys.executable, str(SCRIPT), '--home', str(self.home)]
        env = os.environ.copy()
        env.update(HOME=str(self.home), USERPROFILE=str(self.home))
        for key in ('PLUGIN_DATA', 'CLAUDE_PLUGIN_DATA', 'PLUGIN_ROOT', 'CLAUDE_PLUGIN_ROOT'):
            env.pop(key, None)
        private = self.base / 'filename-plan.json'
        for suffix in ('.txt', '.JSON', ''):
            with self.subTest(suffix=suffix):
                renamed = path.with_name(json.loads(raw)['id'] + suffix)
                path.rename(renamed)
                try:
                    before = self.snapshot()
                    directories = sorted(str(p) for p in self.base.rglob('*') if p.is_dir())
                    result = subprocess.run(args + ['plan', '--private-json'], capture_output=True,
                                            text=True, env=env, timeout=15)
                    self.assertEqual(0, result.returncode, result.stderr)
                    plan = self.approve_links(self.review(json.loads(result.stdout)))
                    self.assertEqual(before, self.snapshot())
                    private.write_text(json.dumps(plan))
                    with_plan = self.snapshot()
                    result = subprocess.run(args + ['validate', str(private)], capture_output=True,
                                            text=True, env=env, timeout=15)
                    self.assertEqual(2, result.returncode, result.stderr)
                    self.assertFalse(json.loads(result.stdout)['complete'])
                    self.assertIn('invalid staged draft', plan['blockers'])
                    self.assertEqual([], plan['historical_links'])
                    self.assertEqual(with_plan, self.snapshot())
                    private.unlink()
                    self.assertEqual(raw, renamed.read_bytes())
                    self.assertEqual(before, self.snapshot())
                    self.assertEqual(directories, sorted(str(p) for p in self.base.rglob('*') if p.is_dir()))
                    self.assertFalse((self.home / '.agents/learning/user').exists())
                finally:
                    private.unlink(missing_ok=True)
                    renamed.rename(path)

    def test_link_metadata_and_association_tampering_fail_closed(self):
        path = self.old_accepted()
        plan = self.approve_links(self.review(self.build()))
        for field, value in (('receipt_identity', {}), ('draft', {}), ('handoff', None), ('link_schema_version', True)):
            bad = copy.deepcopy(plan); bad['historical_links'][0][field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                self.m.validate_plan(bad, home_dir=self.home)
        for value in ([], {}, True, None, 'unknown'):
            bad = copy.deepcopy(plan); bad['historical_links'][0]['review']['disposition'] = value
            with self.subTest(value=value), self.assertRaises(ValueError):
                self.m.validate_plan(bad, home_dir=self.home)
        for change in ('ids', 'authority', 'reason', 'operation'):
            original = path.read_bytes(); value = json.loads(original)
            if change == 'ids': value['accepted']['resulting_ids'] = []
            elif change == 'authority': value['accepted']['authority'] = 'project'
            elif change == 'reason': value['review_reason'] = None
            else: value['accepted']['operation_id'] = 'op.other'
            path.write_text(json.dumps(value))
            with self.subTest(change=change):
                self.assertFalse(self.m.validate_plan(self.review(self.build()), home_dir=self.home)['complete'])
            path.write_bytes(original)

    def test_same_operation_partitions_matching_and_differing_fingerprints_never_substitute(self):
        import shutil
        self.old_accepted()
        source = next(self.sources.iterdir())
        other = self.sources / ('b' * 16)
        shutil.copytree(source, other)
        for differing in (False, True):
            if differing:
                path = next((other / 'receipts').glob('*.json'))
                value = json.loads(path.read_text()); value['manifest_fingerprint'] = 'f' * 64
                path.write_text(json.dumps(value))
            plan = self.build()
            if differing:
                self.assertTrue(plan['blockers'])
                self.assertFalse(self.m.validate_plan(plan, home_dir=self.home)['complete'])
            else:
                self.assertEqual(2, len(plan['historical_links']))
                self.assertNotEqual(plan['historical_links'][0]['receipt_identity'], plan['historical_links'][1]['receipt_identity'])
                for r in plan['records']:
                    r['review'] = {'disposition': 'hold', 'reason': 'Private', 'targets': []}
                self.approve_links(plan)
                for link in plan['historical_links']: link['review']['disposition'] = 'held'
                self.assertTrue(self.m.validate_plan(plan, home_dir=self.home)['complete'])
                wrong = copy.deepcopy(plan)
                wrong['historical_links'][0]['review']['outcomes'][0]['source']['partition'] = (
                    wrong['historical_links'][1]['draft']['partition'])
                self.assertFalse(self.m.validate_plan(wrong, home_dir=self.home)['complete'])

    def test_old_plan_requires_regeneration(self):
        plan = self.build(); plan['plan_schema_version'] = 1
        with self.assertRaisesRegex(ValueError, 'regenerate'):
            self.m.validate_plan(plan, home_dir=self.home)
        private = self.base / 'old-plan.json'; private.write_text(json.dumps(plan))
        result = subprocess.run([sys.executable, str(SCRIPT), '--home', str(self.home),
                                 'validate', str(private)], capture_output=True, text=True, timeout=15)
        self.assertEqual(2, result.returncode)
        self.assertIn('regenerate and review', result.stderr)

    def test_cli_unreviewed_and_bad_link_types_are_sanitized_and_preserved(self):
        self.old_accepted()
        args = [sys.executable, str(SCRIPT), '--home', str(self.home)]
        private = self.base / 'PRIVATE_SENTINEL-plan.json'
        plan = self.build(); private.write_text(json.dumps(plan))
        before = self.snapshot()
        result = subprocess.run(args + ['validate', str(private)], capture_output=True, text=True, timeout=15)
        self.assertEqual(2, result.returncode, result.stderr)
        self.assertFalse(json.loads(result.stdout)['complete'])
        self.assertEqual(before, self.snapshot())
        reviewed = self.approve_links(self.review(plan))
        for value in ([], {}, None, True, 'PRIVATE_SENTINEL'):
            bad = copy.deepcopy(reviewed)
            bad['historical_links'][0]['review']['disposition'] = value
            private.write_text(json.dumps(bad)); before = self.snapshot()
            result = subprocess.run(args + ['validate', str(private)], capture_output=True, text=True, timeout=15)
            self.assertEqual(2, result.returncode)
            self.assertEqual('', result.stdout)
            self.assertEqual('Migration plan refused: malformed input, changed state, or unreadable layout; preserve and review privately.\n', result.stderr)
            self.assertEqual(before, self.snapshot())

    def test_same_operation_different_valid_manifest_fingerprints_can_be_explicitly_held(self):
        import shutil
        self.old_accepted()
        source = next(self.sources.iterdir())
        other = self.sources / ('b' * 16)
        shutil.copytree(source, other)
        handoff = next((other / 'staging/acceptance').glob('*.json'))
        prepared = json.loads(handoff.read_text())
        prepared['manifest']['expected_store_revision'] = 'f' * 64
        handoff.write_text(json.dumps(prepared))
        receipt = next((other / 'receipts').glob('*.json'))
        value = json.loads(receipt.read_text())
        value['manifest_fingerprint'] = self.m._hash({k: v for k, v in prepared['manifest'].items() if k != 'operation_id'})
        receipt.write_text(json.dumps(value))
        before = self.snapshot()
        plan = self.build()
        self.assertFalse(plan['blockers'], plan['blockers'])
        self.assertEqual(2, len(plan['historical_links']))
        self.assertNotEqual(plan['receipts'][0]['identity']['manifest_fingerprint'], plan['receipts'][1]['identity']['manifest_fingerprint'])
        for r in plan['records']:
            r['review'] = {'disposition': 'hold', 'reason': 'Retain private history', 'targets': []}
        self.approve_links(plan)
        for link in plan['historical_links']: link['review']['disposition'] = 'held'
        self.assertTrue(self.m.validate_plan(plan, home_dir=self.home)['complete'])
        self.assertEqual(before, self.snapshot())

    def test_malformed_matching_outcomes_are_incomplete_not_runtime_errors(self):
        self.old_accepted()
        plan = self.approve_links(self.review(self.build()))
        for value in ([None], [{}], [{'targets': True}], ['private']):
            bad = copy.deepcopy(plan)
            bad['receipts'][0]['review']['outcomes'] = value
            bad['historical_links'][0]['review']['outcomes'] = copy.deepcopy(value)
            with self.subTest(value=value):
                self.assertFalse(self.m.validate_plan(bad, home_dir=self.home)['complete'])

    def test_missing_handoff_does_not_claim_manifest_or_current_acceptance(self):
        self.old_accepted()
        next(self.sources.glob('*/staging/acceptance/*.json')).unlink()
        before = self.snapshot()
        plan = self.approve_links(self.review(self.build()))
        self.assertIsNone(plan['historical_links'][0]['handoff'])
        self.assertTrue(self.m.validate_plan(plan, home_dir=self.home)['complete'])
        self.assertEqual(before, self.snapshot())

    def test_link_is_historical_id_association_not_claim_surviving_payload_was_accepted(self):
        self.old_accepted()
        path = next(self.sources.glob('*/lessons/*.json'))
        lesson = json.loads(path.read_text())
        lesson['statement'] = 'Later compatible synthetic guidance, not the originally accepted bytes.'
        path.write_text(json.dumps(lesson))
        before = self.snapshot()
        plan = self.approve_links(self.review(self.build()))
        self.assertTrue(self.m.validate_plan(plan, home_dir=self.home)['complete'])
        link = plan['historical_links'][0]
        original_lesson = next(c['json'] for c in link['handoff']['original']['manifest']['changes']
                               if c['json']['record_type'] == 'lesson')
        self.assertNotEqual(lesson['statement'], original_lesson['statement'])
        surviving = next(s for s in link['result_sources'] if s['type'] == 'lesson')
        self.assertEqual(self.m.hashlib.sha256(path.read_bytes()).hexdigest(), surviving['sha256'])
        self.assertEqual(before, self.snapshot())

    def test_receipt_in_other_partition_or_destination_cannot_resolve_local_link(self):
        self.old_accepted()
        path = next(self.sources.glob('*/receipts/*.json'))
        raw = path.read_bytes(); path.unlink()
        other = self.sources / ('b' * 16) / 'receipts' / path.name
        other.parent.mkdir(parents=True); other.write_bytes(raw)
        dest = self.home / '.agents/learning/user/receipts' / path.name
        dest.parent.mkdir(parents=True); dest.write_bytes(raw)
        before = self.snapshot()
        plan = self.build()
        self.assertTrue(plan['blockers'])
        self.assertEqual([], plan['historical_links'])
        self.assertFalse(self.m.validate_plan(plan, home_dir=self.home)['complete'])
        self.assertEqual(before, self.snapshot())

    def test_unknown_project_origin_and_unsupported_pending_protocol_remain_blockers(self):
        path = self.old_accepted()
        original = path.read_bytes(); value = json.loads(original)
        value['target_authority'] = 'project'; value['accepted']['authority'] = 'project'
        content = {k: value[k] for k in ('target_authority', 'signal', 'observation', 'proposed_guidance', 'verification_gaps')}
        value['content_fingerprint'] = self.m._hash(content)
        path.write_text(json.dumps(value))
        self.assertTrue(self.build()['blockers'])
        path.write_bytes(original)
        handoff = next(self.sources.glob('*/staging/acceptance/*.json'))
        for mutation in ('prepared', 'operation', 'revision', 'fingerprint', 'patch', 'ids', 'draft_sha'):
            raw = handoff.read_bytes(); prepared = json.loads(raw)
            if mutation == 'prepared': prepared['prepared_schema_version'] = 1
            elif mutation == 'operation': prepared['manifest']['operation_id'] = 'op.other'
            elif mutation == 'revision': prepared['manifest']['expected_store_revision'] = {'guard_schema_version': 1}
            elif mutation == 'fingerprint': prepared['manifest']['origin'] = 'maintenance'
            elif mutation == 'ids': prepared['manifest']['changes'][0]['path'] = '.session-learning/evidence/evidence.other.json'
            elif mutation == 'draft_sha': prepared['draft_sha256'] = 'f' * 64
            else: prepared['manifest']['changes'][0] = {'path': prepared['manifest']['changes'][0]['path'], 'evidence_patch': {}}
            handoff.write_text(json.dumps(prepared))
            with self.subTest(mutation=mutation):
                before = self.snapshot()
                plan = self.build()
                self.assertTrue(plan['blockers'])
                self.assertFalse(self.m.validate_plan(plan, home_dir=self.home)['complete'])
                self.assertEqual(before, self.snapshot())
            handoff.write_bytes(raw)


if __name__ == '__main__':
    unittest.main()
