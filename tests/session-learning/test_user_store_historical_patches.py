"""D2a3: completed old confirmations are historical input, never replay."""
import copy
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import unittest
from typing import Any
from unittest import mock

import test_user_store_historical_links as historical
import test_user_store_project_origins as projects
import test_user_store_migration as migration


class HistoricalPatchTests(unittest.TestCase):
    base: Path
    home: Path
    root: Path
    sources: Path

    m: Any
    temp: Any
    old_project = projects.ProjectOriginTests.old_project
    old_accepted = historical.HistoricalLinkTests.old_accepted
    setUp = migration.MigrationPlanTests.setUp
    snapshot = migration.MigrationPlanTests.snapshot
    write = migration.MigrationPlanTests.write
    seed = migration.MigrationPlanTests.seed
    review = migration.MigrationPlanTests.review
    env = projects.ProjectOriginTests.env
    approve_links = historical.HistoricalLinkTests.approve_links

    def fixture(self, authority='local', reason='confirmation', mixed=False, revision=True):
        if authority == 'project':
            self.old_project()
        else:
            self.old_accepted()
            self.partition = next(self.sources.iterdir()).name
        # Run the complete archived plugin in a separate interpreter. Only the
        # normal CLI producer accepts the confirmation; no hand-built wrapper.
        code = '''import json,sys,subprocess
from pathlib import Path
import session_learning as e
root,home,data=map(Path,sys.argv[1:4]); authority,reason,mixed,revision=sys.argv[4:8]
store=root/'.session-learning' if authority=='project' else home/'.agents/learning/projects'/e.project_key(root)
def cli(command,*args):
 r=subprocess.run([sys.executable,e.__file__,command,*map(str,args),'--root',str(root),'--home-dir',str(home),'--data-dir',str(data)],capture_output=True,text=True,timeout=15)
 if r.returncode: raise RuntimeError(r.stderr)
 return json.loads(r.stdout)
d=json.loads(next((home/'.agents/learning/projects'/e.project_key(root)/'staging/drafts').glob('*.json')).read_text())
d={k:d[k] for k in ('target_authority','source','signal','observation','proposed_guidance','verification_gaps')}
d['observation']['situation']+=' A separate confirmation observation.'
d['source']['event_ids']=['event-confirmation']
p=home.parent/'confirm-draft.json'; p.write_text(json.dumps(d)); saved=cli('save-draft',p)
lesson=json.loads(next((store/'lessons').glob('*.json')).read_text())
ev=json.loads(next((store/'evidence').glob('*.json')).read_text())
changes=[]
ev['id']+='.confirmation'; ev['session_id']+='.confirmation'
if mixed=='True':
 changes.append({'path':'.session-learning/evidence/'+ev['id']+'.json','json':ev})
else:
 # Archived API seed: the evidence exists before normal acceptance and is not
 # a result of any accepted draft. This makes its independent binding material.
 e.apply_manifest(root,{'manifest_schema_version':3,'origin':'current_session',
  'operation_id':'seed.confirmation-evidence','changes':[{'path':'.session-learning/evidence/'+ev['id']+'.json','json':ev}]},authority=authority,home_dir=home)
patch={'expected_sha256':e.canonical_record_sha256(lesson),'intent':'confirm',
 'operations':[{'op':'append_provenance','value':{'evidence_id':ev['id'],'signal':ev['signal']}}]}
changes.append({'path':'.session-learning/lessons/'+lesson['id']+'.json','lesson_patch':patch})
manifest={'manifest_schema_version':3,'origin':'current_session','changes':changes,
 'expected_store_revision':e._extensions().store_revision(e,root,authority,home)}
if revision=='False': manifest.pop('expected_store_revision')
p=home.parent/'confirm-manifest.json'; p.write_text(json.dumps(manifest))
result=cli('accept-draft',p,'--draft-id',saved['id'],'--expected-sha256',saved['expected_sha256'],'--reason',reason)
print(json.dumps(result))
'''
        env = self.env()
        env['PYTHONPATH'] = str(self.base / 'archived' / historical.PLUGIN / 'scripts')
        result = subprocess.run([sys.executable, '-B', '-c', code, str(self.root), str(self.home),
                                 str(self.base / 'data'), authority, reason, str(mixed), str(revision)],
                                capture_output=True, text=True, env=env, timeout=30)
        self.assertEqual(0, result.returncode, result.stderr)
        self.assertEqual('accepted', json.loads(result.stdout)['disposition'])
        self.authority = authority
        self.store = (self.root / '.session-learning' if authority == 'project'
                      else self.sources / self.partition)
        self.handoff = next(p for p in self.sources.glob('*/staging/acceptance/*.json')
                            if any('lesson_patch' in c for c in json.loads(p.read_text())['manifest']['changes']))
        return self.handoff

    def build(self, known=True, **kwargs):
        return self.m.build_plan(home_dir=self.home,
            source_project_roots={self.partition: self.root} if self.authority == 'project' and known else {},
            **kwargs)

    def approve(self, plan, known=True):
        self.review(plan)
        if self.authority == 'local':
            self.approve_links(plan)
        else:
            for link in plan['historical_links']:
                link['review'] = {'disposition': 'retained-project' if known else 'held-private',
                    'reason': 'Private historical association, no publication',
                    'outcomes': {'association': link['association'], 'result_sources': copy.deepcopy(link['result_sources']),
                                 'reference_sources': copy.deepcopy(link['reference_sources']), 'publication': 'none'}}
        return plan

    def confirmation(self, plan):
        return next(link for link in plan['historical_links']
                    if link['handoff']['path'].endswith(self.handoff.name))

    def check_read_only(self, plan, complete=True):
        before = self.snapshot()
        dirs = sorted(str(p) for p in self.base.rglob('*') if p.is_dir())
        result = self.m.validate_plan(plan, home_dir=self.home)
        self.assertEqual(complete, result['complete'], result['errors'])
        self.assertEqual('not-granted', result['authorization'])
        self.assertEqual(before, self.snapshot())
        self.assertEqual(dirs, sorted(str(p) for p in self.base.rglob('*') if p.is_dir()))
        self.assertFalse((self.home / '.agents/learning/user').exists())

    def cli_validate(self, plan, complete=True):
        path = self.base / 'private-plan.json'; path.write_text(json.dumps(plan))
        before = self.snapshot(); dirs = sorted(str(p) for p in self.base.rglob('*') if p.is_dir())
        result = subprocess.run([sys.executable, '-B', str(migration.SCRIPT), '--home', str(self.home),
                                 'validate', str(path)], capture_output=True, text=True, env=self.env(), timeout=15)
        self.assertEqual(0 if complete else 2, result.returncode, result.stderr)
        self.assertEqual(complete, json.loads(result.stdout)['complete'])
        self.assertEqual(before, self.snapshot())
        self.assertEqual(dirs, sorted(str(p) for p in self.base.rglob('*') if p.is_dir()))
        self.assertFalse((self.home / '.agents/learning/user').exists())
        path.unlink()

    def cli_plan(self, known=True):
        args = [sys.executable, '-B', str(migration.SCRIPT), '--home', str(self.home)]
        if known and self.authority == 'project':
            args += ['--source-project', self.partition + '=' + str(self.root)]
        before = self.snapshot(); dirs = sorted(str(p) for p in self.base.rglob('*') if p.is_dir())
        result = subprocess.run(args + ['plan', '--private-json'], capture_output=True, text=True,
                                env=self.env(), timeout=15)
        self.assertEqual(0, result.returncode, result.stderr)
        self.assertEqual(before, self.snapshot())
        self.assertEqual(dirs, sorted(str(p) for p in self.base.rglob('*') if p.is_dir()))
        plan = json.loads(result.stdout)
        self.assertEqual(self.build(known), plan)
        return plan

    def test_real_local_confirmation_all_review_reasons_are_not_patch_intents(self):
        for index, reason in enumerate(('useful_new', 'useful_refinement', 'confirmation')):
            if index:
                self.temp.cleanup(); self.setUp()
            with self.subTest(reason=reason):
                self.fixture(reason=reason)
                before = self.snapshot()
                plan = self.cli_plan()
                self.assertFalse(plan['blockers'], plan['blockers'])
                self.assertEqual(5, plan['plan_schema_version'])
                link = self.confirmation(plan)
                self.assertEqual(2, link['link_schema_version'])
                self.assertEqual('legacy-completed-confirmation-v1', link['handoff']['protocol'])
                self.assertEqual(['lesson'], [s['type'] for s in link['result_sources']])
                self.assertEqual(['evidence'], [s['type'] for s in link['reference_sources']])
                self.assertNotIn(link['reference_sources'][0]['id'], link['draft']['original']['accepted']['resulting_ids'])
                self.check_read_only(plan, False)
                self.check_read_only(self.approve(plan)); self.cli_validate(plan)
                self.assertEqual(before, self.snapshot())

    def test_real_mixed_new_evidence_and_project_mapped_private_hold(self):
        self.fixture('project', mixed=True)
        before = self.snapshot()
        plan = self.cli_plan()
        self.assertFalse(plan['blockers'], plan['blockers'])
        link = self.confirmation(plan)
        self.assertEqual(3, link['link_schema_version'])
        self.assertEqual(1, len(link['reference_sources']))
        self.assertIn(link['reference_sources'][0], link['result_sources'])
        self.assertEqual([], plan['records']); self.assertEqual([], plan['receipts'])
        self.check_read_only(self.approve(plan)); self.cli_validate(plan)
        with mock.patch.object(self.m, '_origin_read', side_effect=AssertionError('unmapped hold read origin')):
            held = self.build(False)
            self.assertEqual([], self.confirmation(held)['reference_sources'])
            self.check_read_only(self.approve(held, False))
        self.cli_validate(held)
        self.assertEqual(held, self.approve(self.cli_plan(False), False))
        self.assertEqual(before, self.snapshot())

    def test_real_local_mixed_creation_keeps_creation_tag_disjoint(self):
        self.fixture(mixed=True, revision=False)
        self.assertNotIn('expected_store_revision', json.loads(self.handoff.read_text())['manifest'])
        plan = self.approve(self.build())
        self.assertFalse(plan['blockers'], plan['blockers'])
        self.check_read_only(plan)
        creation = next(l for l in plan['historical_links'] if l != self.confirmation(plan))
        self.assertEqual('legacy-completed-acceptance-v1', creation['handoff']['protocol'])
        self.assertEqual([], creation['reference_sources'])

    def test_current_lesson_can_later_change_and_remove_historical_provenance(self):
        self.fixture(mixed=True)
        path = next((self.store / 'lessons').glob('*.json'))
        value = json.loads(path.read_text())
        value['statement'] = 'Later compatible guidance, no historical postimage claim.'
        value['provenance'] = value['provenance'][:1]
        path.write_text(json.dumps(value))
        with mock.patch.object(self.m.engine, 'apply_manifest', side_effect=AssertionError('must not replay')), \
             mock.patch.object(self.m.engine, 'apply_lesson_patch', side_effect=AssertionError('must not apply')):
            plan = self.approve(self.build())
            self.assertFalse(plan['blockers'], plan['blockers'])
            self.check_read_only(plan)
        reference = self.confirmation(plan)['reference_sources'][0]
        evidence_path = self.store / 'evidence' / (reference['id'] + '.json')
        evidence_path.unlink()
        self.assertTrue(self.build()['blockers'])

    def mutate_handoff(self, mutate):
        raw = self.handoff.read_bytes(); value = json.loads(raw)
        receipt_path = self.store / 'receipts' / self.handoff.name
        receipt_raw = receipt_path.read_bytes()
        mutate(value)
        self.handoff.write_text(json.dumps(value))
        # Keep the negative fixture's receipt internally matching so stale FP
        # rejection cannot mask a missing structural/semantic rejection.
        receipt = json.loads(receipt_raw)
        receipt['manifest_fingerprint'] = self.m._hash({k: v for k, v in value['manifest'].items() if k != 'operation_id'})
        receipt_path.write_text(json.dumps(receipt))
        try:
            before = self.snapshot()
            plan = self.build()
            self.assertTrue(plan['blockers'])
            self.check_read_only(plan, False)
            self.assertEqual(before, self.snapshot())
        finally:
            self.handoff.write_bytes(raw)
            receipt_path.write_bytes(receipt_raw)

    def test_malformed_typed_patch_and_provenance_remain_blocking(self):
        self.fixture()
        patches = [None, [], True, {},
            {'expected_sha256': 'f'*64, 'intent': 'confirm', 'operations': []}]
        original = json.loads(self.handoff.read_text())['manifest']['changes'][-1]['lesson_patch']
        for field, values in (('expected_sha256', [None, [], True, 'f'*63, 'F'*64]),
                              ('intent', [[], {}, True, 'replace_action', 'measure']),
                              ('operations', [None, {}, True, [None], [], original['operations']*2])):
            for value in values:
                patch = copy.deepcopy(original); patch[field] = value; patches.append(patch)
        for field in ('usage_update', 'equivalence_update', 'unknown'):
            patch = copy.deepcopy(original); patch[field] = {}; patches.append(patch)
        for value in (None, [], True, {}, {'evidence_id': [] ,'signal': 'correction'},
                      {'evidence_id': '../bad', 'signal': 'correction'},
                      {'evidence_id': 'evidence.missing', 'signal': 'correction'},
                      {'evidence_id': original['operations'][0]['value']['evidence_id'], 'signal': []},
                      {'evidence_id': original['operations'][0]['value']['evidence_id'], 'signal': 'unknown'},
                      {**original['operations'][0]['value'], 'extra': True}):
            patch = copy.deepcopy(original); patch['operations'][0]['value'] = value; patches.append(patch)
        for op in ({'op': 'append_exception', 'value': 'bad'},
                   {**original['operations'][0], 'extra': 1}):
            patch = copy.deepcopy(original); patch['operations'] = [op]; patches.append(patch)
        for index, patch in enumerate(patches):
            with self.subTest(index=index):
                self.mutate_handoff(lambda v: v['manifest']['changes'][-1].update(lesson_patch=patch))

    def test_wrapper_manifest_and_unsupported_protocol_mutations(self):
        self.fixture('project')
        mutations = [lambda v: v.update(prepared_schema_version=1),
                     lambda v: v.update(authority='local'),
                     lambda v: v.update(draft_sha256='f'*64),
                     lambda v: v.update(reason='useful_new'),
                     lambda v: v['manifest'].update(expected_store_revision={}),
                     lambda v: v['manifest'].update(origin='maintenance'),
                     lambda v: v['manifest'].update(manifest_schema_version=True),
                     lambda v: v['manifest']['changes'].append(v['manifest']['changes'][0]),
                     lambda v: v['manifest']['changes'][0].update(path='.session-learning/lessons/../bad.json'),
                     lambda v: v['manifest']['changes'][0].update(path='.session-learning/evidence/lesson.example.json'),
                     lambda v: v['manifest']['changes'][0].update(evidence_patch={})]
        for i, mutation in enumerate(mutations):
            with self.subTest(index=i): self.mutate_handoff(mutation)
        raw = self.handoff.read_bytes(); value = json.loads(raw)
        value['manifest']['changes'][0]['lesson_patch']['usage_update'] = {}
        self.handoff.write_text(json.dumps(value))
        self.assertTrue(self.build(False)['blockers'])
        self.handoff.write_bytes(raw)

    def test_reference_bytes_role_signal_missing_symlink_and_guards(self):
        for index, authority in enumerate(('local', 'project')):
            if index: self.temp.cleanup(); self.setUp()
            self.fixture(authority)
            plan = self.approve(self.build()); self.check_read_only(plan)
            ref = self.confirmation(plan)['reference_sources'][0]
            path = self.store / 'evidence' / (ref['id'] + '.json'); raw = path.read_bytes()
            path.write_bytes(raw + b' ')
            with self.assertRaises(ValueError): self.m.validate_plan(plan, home_dir=self.home)
            path.write_bytes(raw)
            for mode in ('missing', 'role', 'authority', 'signal', 'symlink'):
                with self.subTest(authority=authority, mode=mode):
                    path.unlink()
                    if mode == 'symlink':
                        target = self.base / 'reference-copy.json'; target.write_bytes(raw); path.symlink_to(target)
                    elif mode != 'missing':
                        value = json.loads(raw)
                        if mode == 'role': value['record_type'] = 'lesson'
                        elif mode == 'authority': value['authority'] = 'project' if authority == 'local' else 'local'
                        else: value['signal'] = 'positive_feedback' if value['signal'] != 'positive_feedback' else 'correction'
                        path.write_text(json.dumps(value))
                    self.assertTrue(self.build()['blockers'])
                    if path.exists() or path.is_symlink(): path.unlink()
                    path.write_bytes(raw)
            bad = copy.deepcopy(plan); self.confirmation(bad)['reference_sources'] = []
            with self.assertRaises(ValueError): self.m.validate_plan(bad, home_dir=self.home)
            if authority == 'project':
                moved = self.base / 'moved'; self.root.rename(moved); shutil.copytree(moved, self.root)
                with self.assertRaises(ValueError): self.m.validate_plan(plan, home_dir=self.home)

    def test_local_confirmation_hold_remap_split_keep_typed_reference_bindings(self):
        self.fixture(mixed=True)
        one = self.base / 'one'; one.mkdir()
        two = self.base / 'two'; two.mkdir()
        plan = self.build()
        for row in plan['records']:
            row['review'] = {'disposition': 'hold', 'reason': 'Keep private', 'targets': []}
        self.approve_links(plan)
        for link in plan['historical_links']: link['review']['disposition'] = 'held'
        self.check_read_only(plan)
        for split in (False, True):
            plan = self.review(self.build(project_roots={'one': one, 'two': two} if split else {}),
                               'project' if split else 'general', 'one' if split else 'user')
            for row in plan['records']:
                target = row['review']['targets'][0]
                target['id'] += '.remapped'; target['payload']['id'] = target['id']
                if row['source']['type'] == 'lesson':
                    for item in target['payload']['provenance']: item['evidence_id'] += '.remapped'
                if split:
                    target['payload']['authority'] = 'project'
                    if row['source']['type'] == 'lesson': target['payload']['delivery']['instruction_path'] = 'AGENTS.md'
                    other = copy.deepcopy(target); other['destination'] = 'two'; row['review']['targets'].append(other)
            self.approve_links(plan)
            if split:
                for link in plan['historical_links']: link['review']['disposition'] = 'split'
            self.check_read_only(plan)
            link = self.confirmation(plan)
            self.assertEqual('evidence', link['reference_sources'][0]['type'])
            self.assertFalse(link['reference_sources'][0]['id'].endswith('.remapped'))

    def test_confirmation_receipt_partition_fingerprint_results_and_filename_controls(self):
        for index, authority in enumerate(('local', 'project')):
            if index: self.temp.cleanup(); self.setUp()
            self.fixture(authority)
            receipt = self.store / 'receipts' / self.handoff.name
            raw = receipt.read_bytes()
            for mode in ('fingerprint', 'results', 'operation', 'partition'):
                with self.subTest(authority=authority, mode=mode):
                    other = self.sources / ('b' * 16) / 'receipts' / receipt.name
                    if mode == 'partition':
                        other.parent.mkdir(parents=True, exist_ok=True); receipt.rename(other)
                    else:
                        value = json.loads(raw)
                        if mode == 'fingerprint': value['manifest_fingerprint'] = 'f' * 64
                        elif mode == 'operation': value['operation_id'] = 'accept.' + 'f' * 24
                        else: value['resulting_ids'] = ['lesson.other']
                        receipt.write_text(json.dumps(value))
                    before = self.snapshot()
                    plan = self.build(); self.assertTrue(plan['blockers']); self.check_read_only(plan, False)
                    self.cli_validate(plan, False)
                    self.assertEqual(before, self.snapshot())
                    if mode == 'partition': other.rename(receipt)
                    else: receipt.write_bytes(raw)
            link = self.confirmation(self.build())
            draft_path = self.sources / link['draft']['path']; draft_raw = draft_path.read_bytes()
            renamed = draft_path.with_suffix('.txt'); draft_path.rename(renamed)
            self.assertTrue(self.build()['blockers']); renamed.rename(draft_path)
            for mode in ('authority', 'pending'):
                value = json.loads(draft_raw)
                if mode == 'authority': value['accepted']['authority'] = 'project' if authority == 'local' else 'local'
                else: value.update(accepted=None, disposition='pending', review_reason=None)
                draft_path.write_text(json.dumps(value))
                plan = self.build(); self.assertTrue(plan['blockers']); self.check_read_only(plan, False)
                draft_path.write_bytes(draft_raw)

    def test_project_reference_only_endpoint_guard_and_cli(self):
        self.fixture('project', reason='useful_refinement')
        plan = self.approve(self.build()); self.check_read_only(plan); self.cli_validate(plan)
        link = self.confirmation(plan); reference = link['reference_sources'][0]
        self.assertNotIn(reference['id'], [s['id'] for l in plan['historical_links'] for s in l['result_sources']])
        self.assertIn(reference['path'].rsplit('/', 1)[0], [i['path'] for i in link['origin']['directory_identities']])
        path = self.root / reference['path']; raw = path.read_bytes()
        # A compatible later lesson can remove that historical edge; its
        # reference-only evidence remains independently pinned and required.
        lesson_path = next((self.store / 'lessons').glob('*.json'))
        lesson = json.loads(lesson_path.read_text()); lesson['provenance'] = lesson['provenance'][:1]
        lesson_path.write_text(json.dumps(lesson))
        plan = self.approve(self.build()); self.check_read_only(plan)
        path.write_bytes(raw + b' ')
        with self.assertRaises(ValueError): self.m.validate_plan(plan, home_dir=self.home)
        path.write_bytes(raw)
        path.unlink()
        self.assertTrue(self.build()['blockers'])
        path.write_bytes(raw)
        # Directory replacement between the result and evidence-reference
        # reads must not combine two origin identities into a verified link.
        original = self.m._origin_read; swapped = False
        def read(root, relative=None, **kwargs):
            nonlocal swapped
            result = original(root, relative, **kwargs)
            if not swapped and relative == reference['path']:
                swapped = True
                directory = self.store / 'evidence'; moved = self.base / 'old-evidence'
                directory.rename(moved); shutil.copytree(moved, directory)
            return result
        # The ref-only directory is already pinned by the earlier creation
        # link, but each link also shares the store/root pins across roles.
        with mock.patch.object(self.m, '_origin_read', read):
            changed = self.build()
        with self.assertRaises(ValueError): self.m.validate_plan(changed, home_dir=self.home)

    def test_reference_guard_is_regenerated_before_lock_in_transaction_and_retry(self):
        import hashlib
        import session_learning_user_store_import as backend
        from contextlib import contextmanager, nullcontext
        self.fixture('project')
        # Add synthetic local input for the unchanged private backend. Only the
        # fixture destination can be written; no live store or readiness exists.
        self.seed('a' * 16)
        plan = self.approve(self.build())
        for receipt in plan['receipts']:
            receipt['review'] = {'reason': 'Explicit synthetic receipt review', 'outcomes': []}
        self.check_read_only(plan)
        approved = self.base / 'approved.json'; approved.write_text(json.dumps(plan))
        args = dict(plan_file=approved, approved_plan_file_sha256=hashlib.sha256(approved.read_bytes()).hexdigest(),
                    home_dir=self.home, destination='user')
        path = self.root / self.confirmation(plan)['reference_sources'][0]['path']; raw = path.read_bytes()
        for phase in ('initial', 'lock', 'transaction'):
            with self.subTest(phase=phase):
                before = self.snapshot()
                if phase == 'initial':
                    path.write_bytes(raw + b' '); patch = nullcontext()
                elif phase == 'lock':
                    original = backend.e.writer_lock
                    @contextmanager
                    def changed_lock(*a, **kw):
                        with original(*a, **kw):
                            path.write_bytes(raw + b' '); yield
                    patch = mock.patch.object(backend.e, 'writer_lock', changed_lock)
                else:
                    original = backend.e.apply_file_transaction
                    def changed_transaction(*a, **kw):
                        validator = kw['validator']
                        def check():
                            path.write_bytes(raw + b' '); return validator()
                        return original(*a, **{**kw, 'validator': check})
                    patch = mock.patch.object(backend.e, 'apply_file_transaction', changed_transaction)
                with patch, self.assertRaises(ValueError): self.m.import_domain(**args)
                path.write_bytes(raw)
                self.assertEqual(before, self.snapshot())
        result = self.m.import_domain(**args)
        self.assertEqual('committed', result['status'])
        path.write_bytes(raw + b' '); before = self.snapshot()
        fresh, _ = self.m._destination(self.home, self.home / '.agents/learning/user')
        for token in (result['domain_revision'], backend._revision(fresh)):
            with self.assertRaises(ValueError): self.m.import_domain(**args, expected_domain_revision=token)
            self.assertEqual(before, self.snapshot())
        path.write_bytes(raw)
        self.assertEqual('already-committed', self.m.import_domain(**args, expected_domain_revision=result['domain_revision'])['status'])
        self.assertFalse((self.home / '.agents/learning/user/ready.json').exists())

    def test_old_plan3_requires_regenerate(self):
        self.fixture()
        plan = self.build(); plan['plan_schema_version'] = 3
        with self.assertRaisesRegex(ValueError, 'regenerate and review'):
            self.m.validate_plan(plan, home_dir=self.home)


if __name__ == '__main__':
    unittest.main()
