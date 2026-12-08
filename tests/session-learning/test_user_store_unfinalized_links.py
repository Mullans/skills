"""D2a5: real producer interruptions; readonly input/receipt association."""
import copy
import hashlib
import importlib
import json
import os
import shutil
from pathlib import Path
import subprocess
import sys
import unittest
from unittest import mock
from typing import Any
from contextlib import contextmanager, nullcontext

import test_user_store_current_links as current
import test_user_store_historical_links as historical
import test_user_store_project_origins as projects
import test_user_store_migration as migration
from test_session_learning_v2 import session_learning as e


class UnfinalizedLinkTests(unittest.TestCase):
    base: Path
    home: Path
    root: Path
    sources: Path
    temp: Any
    m: Any
    setUp = migration.MigrationPlanTests.setUp
    write = migration.MigrationPlanTests.write
    seed = migration.MigrationPlanTests.seed
    env = current.CurrentLinkTests.env
    snapshot = current.CurrentLinkTests.snapshot
    cli = current.CurrentLinkTests.cli
    accept = current.CurrentLinkTests.accept
    build = current.CurrentLinkTests.build
    readonly = current.CurrentLinkTests.readonly
    cli_plan = current.CurrentLinkTests.cli_plan
    old_accepted = historical.HistoricalLinkTests.old_accepted
    old_project = projects.ProjectOriginTests.old_project
    current_fixture: Any = current.CurrentLinkTests.fixture
    review_records: Any = migration.MigrationPlanTests.review
    review_legacy: Any = historical.HistoricalLinkTests.approve_links
    review_retained: Any = current.CurrentLinkTests.approve

    def fixture(self, authority='local', confirmation=False, mixed=False, legacy=False):
        self.legacy = legacy
        self.authority = authority
        if legacy:
            if authority == 'local':
                self.old_accepted(); self.partition = e.project_key(self.root)
            else:
                self.old_project()
            self.store = self.root / '.session-learning' if authority == 'project' else self.sources / self.partition
            scripts = self.base / 'archived' / historical.PLUGIN / 'scripts'
        else:
            self.current_fixture(authority)
            scripts = migration.SCRIPT.parent
        code = '''import contextlib,io,json,sys
from pathlib import Path
from unittest import mock
import session_learning as e
root,home,data,store=map(Path,sys.argv[1:5]); authority,confirmation,mixed=sys.argv[5:8]
def cli(command,*args):
 out=io.StringIO()
 with contextlib.redirect_stdout(out):
  status=e.main([command,*map(str,args),'--root',str(root),'--home-dir',str(home),'--data-dir',str(data)])
 if status: raise RuntimeError(out.getvalue())
 return json.loads(out.getvalue())
x=e._extensions()
d=json.loads(next((home/'.agents/learning/projects'/e.project_key(root)/'staging/drafts').glob('*.json')).read_text())
d={k:d[k] for k in ('target_authority','source','signal','observation','proposed_guidance','verification_gaps')}
d['source']['event_ids']=['event-unfinalized']; d['observation']['situation']+=' Unicode café interrupted input.'
p=home.parent/'pending-input.json'; p.write_text(json.dumps(d)); saved=cli('save-draft',p)
pending=json.loads((home/'.agents/learning/projects'/e.project_key(root)/'staging/drafts'/(saved['id']+'.json')).read_text())
print(json.dumps({'saved':saved,'producer_revision':e.canonical_record_sha256(pending)}),flush=True)
ev=json.loads(next((store/'evidence').glob('*.json')).read_text()); ev['id']+=('.independent' if confirmation=='True' else '.unfinalized'); ev['session_id']+='.unfinalized'
lesson=json.loads(next((store/'lessons').glob('*.json')).read_text())
change={'path':'.session-learning/evidence/'+ev['id']+'.json','json':ev}
if confirmation=='True':
 changes=[change] if mixed=='True' else []
 if mixed!='True': e.apply_manifest(root,{'manifest_schema_version':3,'origin':'current_session','operation_id':'seed.unfinalized','changes':[change]},authority=authority,home_dir=home)
 changes.append({'path':'.session-learning/lessons/'+lesson['id']+'.json','lesson_patch':{'expected_sha256':e.canonical_record_sha256(lesson),'intent':'confirm','operations':[{'op':'append_provenance','value':{'evidence_id':ev['id'],'signal':ev['signal']}}]}})
else:
 lesson['id']+='.unfinalized'; lesson['provenance']=[{'evidence_id':ev['id'],'signal':ev['signal']}]
 changes=[change,{'path':'.session-learning/lessons/'+lesson['id']+'.json','json':lesson}]
manifest={'manifest_schema_version':3,'origin':'current_session','changes':changes,'expected_store_revision':x.store_revision(e,root,authority,home)}
p=home.parent/'pending-manifest.json'; p.write_text(json.dumps(manifest))
with mock.patch.object(x,'review_draft',side_effect=RuntimeError('fixture bookkeeping interruption')):
 sys.exit(e.main(['accept-draft',str(p),'--draft-id',saved['id'],'--expected-sha256',saved['expected_sha256'],'--root',str(root),'--home-dir',str(home),'--data-dir',str(data)]))
'''
        env = self.env(); env['PYTHONPATH'] = str(scripts)
        result = subprocess.run([sys.executable, '-B', '-c', code, str(self.root), str(self.home),
            str(self.base / 'data'), str(self.store), authority, str(confirmation), str(mixed)],
            env=env, capture_output=True, text=True, timeout=30)
        self.assertEqual(1, result.returncode, result.stderr)
        self.assertIn('fixture bookkeeping interruption', result.stderr)
        proof = json.loads(result.stdout); saved = proof['saved']
        self.pending = self.sources / self.partition / 'staging/drafts' / (saved['id'] + '.json')
        original = json.loads(self.pending.read_text())
        self.assertEqual('pending', original['disposition'])
        self.assertIsNone(original['accepted']); self.assertIsNone(original['review_reason'])
        self.assertEqual(saved['expected_sha256'], proof['producer_revision'])
        self.assertEqual(proof['producer_revision'], e.canonical_record_sha256(original))
        operation = e._extensions().acceptance_operation_id(saved['id'], saved['expected_sha256'])
        self.handoff = self.sources / self.partition / 'staging/acceptance' / (operation + '.json')
        self.assertEqual(saved['expected_sha256'], json.loads(self.handoff.read_text())['draft_sha256'])
        self.assertTrue((self.store / 'receipts' / self.handoff.name).is_file())
        return self.handoff

    def pending_link(self, plan):
        return next(l for l in plan['historical_links'] if l['draft']['id'] == self.pending.stem)

    def approve(self, plan):
        if self.legacy and self.authority == 'local':
            if any(r['review']['disposition'] == 'UNREVIEWED' for r in plan['records']):
                self.review_records(plan)
            self.review_legacy(plan)
            for link in plan['historical_links']:
                counts = [len(o['targets']) for o in link['review']['outcomes']]
                link['review']['disposition'] = 'held' if not any(counts) else 'split' if any(n > 1 for n in counts) else 'mapped'
        else:
            self.review_retained(plan)
        return plan

    def test_real_cli_interruption_input_proof_and_readonly_creation_confirmation(self):
        for legacy in (False, True):
            for authority in ('local', 'project'):
                for confirmation, mixed in ((False, False), (True, False), (True, True)):
                    if hasattr(self, 'authority'): self.temp.cleanup(); self.setUp()
                    with self.subTest(legacy=legacy, authority=authority, confirmation=confirmation, mixed=mixed):
                        self.fixture(authority, confirmation, mixed, legacy)
                        plan = self.cli_plan(); self.assertFalse(plan['blockers'], plan['blockers'])
                        self.assertEqual(6, plan['plan_schema_version'])
                        link = self.pending_link(plan)
                        self.assertEqual(5, link['link_schema_version'])
                        self.assertEqual('committed-unfinalized', link['acceptance_state'])
                        family = 'legacy-local-incoming-v1' if legacy and authority == 'local' else 'legacy-project-retained-v1' if legacy else 'current-retained-v1'
                        self.assertEqual(family, link['family'])
                        self.assertEqual({'protocol': 'producer-json-record-v1', 'sha256': e.canonical_record_sha256(json.loads(self.pending.read_text()))}, link['input_revision'])
                        tag = ('legacy' if legacy else 'current') + '-unfinalized-' + ('confirmation' if confirmation else 'creation') + '-v1'
                        self.assertEqual(tag, link['handoff']['protocol'])
                        self.assertIsNone(link['draft']['original']['accepted'])
                        self.assertIsNone(link['draft']['original']['review_reason'])
                        self.assertEqual(int(confirmation), len(link['reference_sources']))
                        if confirmation:
                            self.assertEqual(mixed, link['reference_sources'][0] in link['result_sources'])
                        before = self.snapshot(); self.readonly(self.approve(plan))
                        self.assertEqual(before, self.snapshot())
                        self.assertFalse(list(self.base.rglob('.import-completions')))

    def test_producer_input_changes_block_even_with_normal_receipt_and_whitespace_is_distinct(self):
        for legacy in (False, True):
            if hasattr(self, 'authority'): self.temp.cleanup(); self.setUp()
            self.fixture(legacy=legacy)
            raw = self.pending.read_bytes(); plan = self.approve(self.build())
            value = json.loads(raw)
            changes = [lambda v: v.update(updated_at='2026-12-01T00:00:00+00:00'),
                       lambda v: v.update(review_reason='confirmation'),
                       lambda v: v.update(disposition='deferred'),
                       lambda v: v.update(disposition='dismissed'),
                       lambda v: v.update(source={**v['source'], 'event_ids': ['edited-event']})]
            for mutate in changes:
                candidate = copy.deepcopy(value); mutate(candidate)
                self.pending.write_text(json.dumps(candidate))
                self.assertTrue(self.build()['blockers'])
                with self.assertRaises(ValueError): self.m.validate_plan(plan, home_dir=self.home)
            candidate = dict(reversed(list(value.items())))
            self.pending.write_text(json.dumps(candidate))
            self.assertTrue(self.build()['blockers'])
            self.pending.write_bytes(raw + b' ')
            with self.assertRaises(ValueError): self.m.validate_plan(plan, home_dir=self.home)
            fresh = self.build(); self.assertFalse(fresh['blockers'], fresh['blockers'])
            self.assertEqual(self.pending_link(plan)['input_revision'], self.pending_link(fresh)['input_revision'])
            self.readonly(self.approve(fresh))

    def test_reason_is_observed_not_receipt_authenticated(self):
        self.fixture(); plan = self.approve(self.build())
        value = json.loads(self.handoff.read_text())
        value['reason'] = 'useful_refinement'; self.handoff.write_text(json.dumps(value))
        with self.assertRaises(ValueError): self.m.validate_plan(plan, home_dir=self.home)
        fresh = self.build(); self.assertFalse(fresh['blockers'], fresh['blockers']); self.readonly(self.approve(fresh))
        value['reason'] = 'unsupported'; self.handoff.write_text(json.dumps(value))
        self.readonly(self.build(), False)

    def test_unknown_project_and_no_receipt_are_not_private_hold_shortcuts(self):
        self.fixture('project', legacy=True)
        plan = self.build(False); self.assertTrue(plan['blockers'])
        self.assertNotIn(self.pending.stem, [l['draft']['id'] for l in plan['historical_links']])
        receipt = self.store / 'receipts' / self.handoff.name; receipt.unlink()
        self.readonly(self.build(), False)

    # Exercise existing adversarial and backend phase controls against real
    # interrupted fixtures instead of duplicating their assertions.
    mutate_handoff = current.CurrentLinkTests.mutate_handoff
    def test_exact_current_wrapper_guard_and_closed_recipe_negative_controls(self):
        self.fixture(confirmation=True)
        mutations = [lambda v: v.update(extra=True), lambda v: v.pop('canonical_binding'),
            lambda v: v.update(prepared_schema_version=True), lambda v: v.update(prepared_schema_version=2),
            lambda v: v.update(project_key='b'*16), lambda v: v.update(canonical_binding='f'*64),
            lambda v: v.update(authority='project'), lambda v: v.update(draft_id='draft.other'),
            lambda v: v.update(draft_sha256='f'*64), lambda v: v.update(reason=None),
            lambda v: v['manifest'].update(operation_id='accept.'+'f'*24),
            lambda v: v['manifest'].update(origin='maintenance'),
            lambda v: v['manifest'].update(manifest_schema_version=True),
            lambda v: v['manifest']['changes'].append(copy.deepcopy(v['manifest']['changes'][0])),
            lambda v: v['manifest']['changes'][0].update(path='.session-learning/lessons/../bad.json'),
            lambda v: v['manifest']['changes'][0].update(evidence_patch={}),
            lambda v: v['manifest']['changes'][0]['lesson_patch'].update(intent='refine'),
            lambda v: v['manifest']['changes'][0]['lesson_patch'].update(usage_update={}),
            lambda v: v['manifest']['changes'][0]['lesson_patch'].update(operations=[]),
            lambda v: v['manifest']['changes'][0]['lesson_patch']['operations'][0].update(op='append_exception')]
        for guard in (None, 'f'*64, {}, {'version': True, 'canonical_sha256': 'f'*64,
                      'context_sha256': 'f'*64, 'context_id': 'f'*64}):
            mutations.append(lambda v, guard=guard: v['manifest'].update(expected_store_revision=guard))
        mutations += [lambda v: v['manifest']['expected_store_revision'].update(version=2),
                      lambda v: v['manifest']['expected_store_revision'].update(extra=1),
                      lambda v: v['manifest']['expected_store_revision'].update(context_id='f'*64)]
        for i, mutation in enumerate(mutations):
            with self.subTest(index=i): self.mutate_handoff(mutation)
    test_normal_receipt_identity_filename_results_and_wrong_domain = current.CurrentLinkTests.test_normal_receipt_identity_filename_results_and_wrong_domain
    test_reference_roles_signals_symlinks_and_current_directory_replacement = current.CurrentLinkTests.test_reference_roles_signals_symlinks_and_current_directory_replacement
    test_mixed_snapshot_directory_swap_is_not_verified = current.CurrentLinkTests.test_mixed_snapshot_directory_swap_is_not_verified
    def import_fixture(self, authority='project'):
        self.fixture(authority, confirmation=True, legacy=getattr(self, 'backend_legacy', False))
        self.seed('a'*16)
        plan = self.build(project_roots={'target': self.root} if authority == 'project' else {})
        for row in plan['records']:
            if self.legacy and row['source']['partition'] == self.partition:
                row['review'] = {'disposition': 'hold', 'reason': 'Keep old canonical partition private', 'targets': []}
                continue
            payload = copy.deepcopy(row['record']); payload['id'] += '.new'; payload['authority'] = authority
            if payload['record_type'] == 'lesson':
                for item in payload['provenance']: item['evidence_id'] += '.new'
                if authority == 'project': payload['delivery']['instruction_path'] = 'AGENTS.md'
            row['review'] = {'disposition': 'project' if authority == 'project' else 'general', 'reason': 'Explicit independent new-ID import',
                'targets': [{'destination': 'target' if authority == 'project' else 'user', 'id': payload['id'],
                             'payload': payload, 'publish_approved': authority == 'project'}]}
        self.approve(plan); self.readonly(plan)
        approved = self.base / 'approved.json'; approved.write_text(json.dumps(plan))
        return plan, dict(plan_file=approved, approved_plan_file_sha256=hashlib.sha256(approved.read_bytes()).hexdigest(),
                          home_dir=self.home, destination='target' if authority == 'project' else 'user')
    test_same_canonical_destination_different_ids_and_exact_retry = current.CurrentLinkTests.test_same_canonical_destination_different_ids_and_exact_retry
    test_reference_only_drift_rejected_initial_locked_commit_rollback_and_both_retry_tokens = current.CurrentLinkTests.test_reference_only_drift_rejected_initial_locked_commit_rollback_and_both_retry_tokens
    test_project_source_journal_and_source_root_symlink_fail_closed = current.CurrentLinkTests.test_project_source_journal_and_source_root_symlink_fail_closed
    _retry_controls: Any = current.CurrentLinkTests.test_same_canonical_destination_different_ids_and_exact_retry

    def test_legacy_reference_pins_initial_locked_transaction_rollback_and_retry(self):
        backend = importlib.import_module('session_learning_user_store_import')
        self.backend_legacy = True
        for authority in ('local', 'project'):
            if hasattr(self, 'authority'): self.temp.cleanup(); self.setUp()
            plan, args = self.import_fixture(authority)
            reference = self.pending_link(plan)['reference_sources'][0]
            path = self.store / 'evidence' / (reference['id'] + '.json'); raw = path.read_bytes()
            for phase in ('initial', 'locked', 'transaction'):
                with self.subTest(authority=authority, phase=phase):
                    before = self.snapshot()
                    if phase == 'initial':
                        path.write_bytes(raw + b' '); patch = nullcontext()
                    elif phase == 'locked':
                        original_lock = backend.e.writer_lock
                        @contextmanager
                        def changed_lock(*a, **kw):
                            with original_lock(*a, **kw):
                                path.write_bytes(raw + b' '); yield
                        patch = mock.patch.object(backend.e, 'writer_lock', changed_lock)
                    else:
                        original_transaction = backend.e.apply_file_transaction
                        def changed_transaction(*a, **kw):
                            validator = kw['validator']
                            def check():
                                path.write_bytes(raw + b' '); return validator()
                            return original_transaction(*a, **{**kw, 'validator': check})
                        patch = mock.patch.object(backend.e, 'apply_file_transaction', changed_transaction)
                    with patch, self.assertRaises(ValueError): self.m.import_domain(**args)
                    path.write_bytes(raw); self.assertEqual(before, self.snapshot())
            result = self.m.import_domain(**args); self.assertEqual('committed', result['status'])
            path.write_bytes(raw + b' '); before = self.snapshot()
            fresh, _ = self.m._destination(self.root if authority == 'project' else self.home,
                self.root / '.session-learning' if authority == 'project' else self.home / '.agents/learning/user')
            for token in (result['domain_revision'], backend._revision(fresh)):
                with self.subTest(authority=authority, token=token), self.assertRaises(ValueError):
                    self.m.import_domain(**args, expected_domain_revision=token)
                self.assertEqual(before, self.snapshot())
            path.write_bytes(raw)
            self.assertEqual('already-committed', self.m.import_domain(**args, expected_domain_revision=result['domain_revision'])['status'])

    def test_legacy_different_id_import_and_exact_retry_preserve_pending_history(self):
        self.backend_legacy = True
        self._retry_controls()

    def test_legacy_project_out_of_destination_journal_and_plan5_refused(self):
        self.fixture('project', legacy=True)
        plan = self.approve(self.build()); self.readonly(plan)
        old = copy.deepcopy(plan); old['plan_schema_version'] = 5
        with self.assertRaisesRegex(ValueError, 'regenerate and review'): self.m.validate_plan(old, home_dir=self.home)
        journal = self.store / '.transactions/pending.json'; journal.parent.mkdir(); journal.write_text('{}')
        self.readonly(self.build(), False)

    def test_ordinary_pending_without_handoff_stays_ordinary(self):
        self.fixture()
        self.handoff.unlink()
        plan = self.build(); self.assertFalse(plan['blockers'], plan['blockers'])
        self.assertNotIn(self.pending.stem, [l['draft']['id'] for l in plan['historical_links']])
        self.readonly(self.approve(plan))

    def test_valid_content_edit_with_matching_fingerprint_still_is_not_producer_input(self):
        self.fixture()
        value = json.loads(self.pending.read_text())
        value['proposed_guidance']['statement'] += ' Edited but valid.'
        value['content_fingerprint'] = e._extensions().fingerprint({k: value[k] for k in
            ('target_authority', 'signal', 'observation', 'proposed_guidance', 'verification_gaps')})
        e._extensions().validate_draft_record(e, value, value['id'])
        self.pending.write_text(json.dumps(value))
        self.readonly(self.build(), False)

    def test_closed_new_link_fields_and_retained_only_review(self):
        self.fixture('project'); plan = self.approve(self.build())
        for field, value in (('link_schema_version', 4), ('family', 'legacy-local-incoming-v1'),
                             ('acceptance_state', 'accepted'), ('input_revision', {'protocol': 'unknown', 'sha256': 'f'*64}),
                             ('handoff', None), ('draft', {})):
            candidate = copy.deepcopy(plan); link = self.pending_link(candidate)
            link[field] = value
            with self.subTest(field=field), self.assertRaises(ValueError): self.m.validate_plan(candidate, home_dir=self.home)
        for disposition in ('held-private', 'held', 'mapped', 'split', 'retained-user'):
            candidate = copy.deepcopy(plan); self.pending_link(candidate)['review']['disposition'] = disposition
            with self.subTest(disposition=disposition), self.assertRaises(ValueError): self.m.validate_plan(candidate, home_dir=self.home)

    def test_legacy_retained_and_incoming_directory_identity_and_mixed_snapshot(self):
        for authority in ('local', 'project'):
            if hasattr(self, 'authority'): self.temp.cleanup(); self.setUp()
            self.fixture(authority, confirmation=True, legacy=True)
            plan = self.approve(self.build())
            directory = self.store / 'evidence'; moved = self.base / 'old-evidence'
            directory.rename(moved); shutil.copytree(moved, directory)
            with self.assertRaises(ValueError): self.m.validate_plan(plan, home_dir=self.home)
            shutil.rmtree(directory); moved.rename(directory)
            original = self.m._origin_read; swapped = False
            def read(root, relative=None, **kwargs):
                nonlocal swapped
                raw = original(root, relative, **kwargs)
                if not swapped and relative and relative.endswith('.independent.json'):
                    swapped = True; directory.rename(moved); shutil.copytree(moved, directory)
                return raw
            with mock.patch.object(self.m, '_origin_read', read):
                candidate = self.build()
            self.assertTrue(swapped); self.assertTrue(candidate['blockers'])

    def test_legacy_closed_wrapper_receipt_and_reference_roles(self):
        for authority in ('local', 'project'):
            if hasattr(self, 'authority'): self.temp.cleanup(); self.setUp()
            self.fixture(authority, confirmation=True, legacy=True)
            for mutation in (lambda v: v.update(extra=True), lambda v: v.update(prepared_schema_version=1),
                lambda v: v.update(reason=[]), lambda v: v.update(authority='local' if authority == 'project' else 'project'),
                lambda v: v['manifest'].update(expected_store_revision={}),
                lambda v: v['manifest']['changes'][0]['lesson_patch']['operations'][0]['value'].update(signal='unsupported')):
                self.mutate_handoff(mutation)
            receipt = self.store / 'receipts' / self.handoff.name; raw = receipt.read_bytes()
            for field, value in (('manifest_fingerprint', 'f'*64), ('operation_id', 'accept.'+'f'*24),
                                  ('resulting_ids', ['evidence.not-result']), ('schema_version', True)):
                candidate = json.loads(raw); candidate[field] = value; receipt.write_text(json.dumps(candidate))
                self.readonly(self.build(), False); receipt.write_bytes(raw)
            receipt.unlink(); self.readonly(self.build(), False); receipt.write_bytes(raw)
            proof = next((self.store / 'evidence').glob('*.independent.json')); raw = proof.read_bytes()
            candidate = json.loads(raw); candidate['signal'] = 'positive_feedback'; proof.write_text(json.dumps(candidate))
            self.readonly(self.build(), False); proof.write_bytes(raw)

    def test_legacy_incoming_held_remapped_split_outcomes_are_explicit(self):
        self.fixture(legacy=True)
        for mode in ('hold', 'remap', 'split'):
            with self.subTest(mode=mode):
                other = self.base / 'other'; other.mkdir(exist_ok=True)
                plan = self.build(project_roots={'one': self.root, 'two': other} if mode == 'split' else {})
                if mode == 'hold':
                    for row in plan['records']:
                        row['review'] = {'disposition': 'hold', 'reason': 'Preserve private', 'targets': []}
                else:
                    self.review_records(plan, 'project' if mode == 'split' else 'general', 'one' if mode == 'split' else 'user')
                    for row in plan['records']:
                        target = row['review']['targets'][0]
                        if mode == 'remap':
                            target['id'] += '.mapped'; target['payload']['id'] = target['id']
                            if row['source']['type'] == 'lesson':
                                for edge in target['payload']['provenance']: edge['evidence_id'] += '.mapped'
                        else:
                            target['payload']['authority'] = 'project'
                            if row['source']['type'] == 'lesson': target['payload']['delivery']['instruction_path'] = 'AGENTS.md'
                            second = copy.deepcopy(target); second['destination'] = 'two'; row['review']['targets'].append(second)
                self.approve(plan); self.readonly(plan)
                self.assertEqual({'hold': 'held', 'remap': 'mapped', 'split': 'split'}[mode], self.pending_link(plan)['review']['disposition'])

    def test_backend_success_and_exact_retry_preserve_pending_wrapper_refs_and_normal_receipts(self):
        for legacy in (False, True):
            self.backend_legacy = legacy
            for authority in ('local', 'project'):
                if hasattr(self, 'authority'): self.temp.cleanup(); self.setUp()
                with self.subTest(legacy=legacy, authority=authority):
                    _, args = self.import_fixture(authority)
                    paths = [self.pending, self.handoff] + [p for folder in ('lessons', 'evidence', 'receipts')
                        for p in (self.store / folder).glob('*.json')]
                    original = {p: p.read_bytes() for p in paths}
                    result = self.m.import_domain(**args); self.assertEqual('committed', result['status'])
                    self.assertEqual(original, {p: p.read_bytes() for p in paths})
                    value = json.loads(self.pending.read_text())
                    self.assertIsNone(value['accepted']); self.assertIsNone(value['review_reason'])
                    self.assertEqual('pending', value['disposition'])
                    before = self.snapshot()
                    self.assertEqual('already-committed', self.m.import_domain(**args,
                        expected_domain_revision=result['domain_revision'])['status'])
                    self.assertEqual(before, self.snapshot())

    def test_pending_filename_handoff_filename_partition_and_no_receipt_controls(self):
        for legacy in (False, True):
            if hasattr(self, 'authority'): self.temp.cleanup(); self.setUp()
            self.fixture(legacy=legacy)
            for path in (self.pending, self.handoff):
                for name in (path.stem + '.txt', 'draft.other.json' if path == self.pending else 'accept.'+'f'*24+'.json'):
                    changed = path.with_name(name); path.rename(changed)
                    self.readonly(self.build(), False); changed.rename(path)
            receipt = self.store / 'receipts' / self.handoff.name
            other = self.sources / ('b'*16) / 'receipts' / receipt.name
            other.parent.mkdir(parents=True); receipt.rename(other)
            self.readonly(self.build(), False)
            other.rename(receipt); other.parent.rmdir(); other.parent.parent.rmdir()
            raw = receipt.read_bytes(); receipt.unlink()
            plan = self.build(); self.assertNotIn(self.pending.stem, [l['draft']['id'] for l in plan['historical_links']])
            self.readonly(plan, False); receipt.write_bytes(raw)

    def test_legacy_project_checkout_swap_cannot_reuse_unmoved_canonical_directory(self):
        self.fixture('project', confirmation=True, legacy=True)
        original = self.m._origin_read; swapped = False
        def read(root, relative=None, **kwargs):
            nonlocal swapped
            raw = original(root, relative, **kwargs)
            if not swapped and relative and relative.endswith('.independent.json'):
                swapped = True
                moved = self.base / 'original-checkout'; self.root.rename(moved); self.root.mkdir()
                (moved / '.session-learning').rename(self.root / '.session-learning')
            return raw
        with mock.patch.object(self.m, '_origin_read', read):
            plan = self.build()
        self.assertTrue(swapped); self.assertTrue(plan['blockers'])
