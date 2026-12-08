"""D2a4: current completed associations, real isolated CLI producers."""
import copy
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import unittest
from contextlib import contextmanager, nullcontext
from unittest import mock
from typing import Any

import test_user_store_migration as migration
from test_session_learning_extensions import draft
from test_session_learning_v2 import session_learning as e, evidence, v1_lesson


class CurrentLinkTests(unittest.TestCase):
    base: Path
    root: Path
    home: Path
    sources: Path
    temp: Any
    m: Any
    setUp = migration.MigrationPlanTests.setUp
    write = migration.MigrationPlanTests.write
    seed = migration.MigrationPlanTests.seed

    def env(self):
        env = os.environ.copy()
        env.update(HOME=str(self.home), USERPROFILE=str(self.home), PYTHONDONTWRITEBYTECODE='1',
                   UV_OFFLINE='1', UV_CACHE_DIR='/home/sean/.cache/uv',
                   TMPDIR='/home/sean/.hermes/cache/scratch')
        for key in ('PLUGIN_DATA', 'CLAUDE_PLUGIN_DATA', 'PLUGIN_ROOT', 'CLAUDE_PLUGIN_ROOT'):
            env.pop(key, None)
        return env

    def snapshot(self):
        return {p.relative_to(self.base).as_posix(): ('link', os.readlink(p)) if p.is_symlink()
                else ('file', p.read_bytes()) if p.is_file() else ('directory', None)
                for p in self.base.rglob('*')}

    def cli(self, command, *args):
        data_args = [] if command == 'init-user-store' else ['--data-dir', str(self.base / 'data')]
        result = subprocess.run([sys.executable, '-B', str(migration.SCRIPT.with_name('session_learning.py')),
            command, *map(str, args), '--root', str(self.root), '--home-dir', str(self.home),
            *data_args], capture_output=True, text=True, env=self.env(), timeout=15)
        self.assertEqual(0, result.returncode, result.stderr)
        return json.loads(result.stdout)

    def accept(self, changes, event, reason='useful_new', guard=True):
        value = draft(event=event); value['target_authority'] = self.authority
        value['observation']['situation'] += ' ' + event
        path = self.base / 'input-draft.json'; path.write_text(json.dumps(value))
        saved = self.cli('save-draft', path)
        manifest = {'manifest_schema_version': 3, 'origin': 'current_session', 'changes': changes}
        if guard:
            manifest['expected_store_revision'] = e._extensions().store_revision(e, self.root, self.authority, self.home)
        path = self.base / 'input-manifest.json'; path.write_text(json.dumps(manifest))
        result = self.cli('accept-draft', path, '--draft-id', saved['id'],
                          '--expected-sha256', saved['expected_sha256'], '--reason', reason)
        self.assertEqual('accepted', result['disposition'])
        operation = e._extensions().acceptance_operation_id(saved['id'], saved['expected_sha256'])
        return self.sources / self.partition / 'staging/acceptance' / (operation + '.json')

    def fixture(self, authority='local', confirmation=False, mixed=False, reason='confirmation', guard=True):
        self.authority = authority; self.partition = e.project_key(self.root)
        if authority == 'local':
            self.cli('init-user-store')
        self.cli('configure', '--drafting', 'on')
        self.store = e.store_path(self.root, authority=authority, home_dir=self.home)
        proof = {**evidence(), 'authority': authority}
        lesson = e.upgrade_lesson_record(v1_lesson(scope_type='repository' if authority == 'local' else 'paths'), authority=authority)
        lesson['authority'] = authority
        if authority == 'local':
            lesson['delivery'] = {'mode': 'dynamic', 'host': None, 'path': None,
                                  'instruction_path': None, 'enforcement_target': None}

        self.creation = self.accept([{'path': '.session-learning/evidence/' + proof['id'] + '.json', 'json': proof},
            {'path': '.session-learning/lessons/' + lesson['id'] + '.json', 'json': lesson}], 'creation', guard=guard)
        self.handoff = self.creation
        if confirmation:
            proof['id'] += '.independent'; proof['session_id'] += '.independent'
            change = {'path': '.session-learning/evidence/' + proof['id'] + '.json', 'json': proof}
            changes = [change] if mixed else []
            if not mixed:
                e.apply_manifest(self.root, {'manifest_schema_version': 3, 'origin': 'current_session',
                    'operation_id': 'seed.independent', 'changes': [change]}, authority=authority, home_dir=self.home)
            lesson = json.loads((self.store / 'lessons' / (lesson['id'] + '.json')).read_text())
            changes.append({'path': '.session-learning/lessons/' + lesson['id'] + '.json',
                'lesson_patch': {'expected_sha256': e.canonical_record_sha256(lesson), 'intent': 'confirm',
                    'operations': [{'op': 'append_provenance', 'value': {'evidence_id': proof['id'], 'signal': proof['signal']}}]}})
            self.handoff = self.accept(changes, 'confirmation', reason=reason, guard=guard)
        return self.handoff

    def build(self, mapped=True, **kwargs):
        return self.m.build_plan(home_dir=self.home,
            source_project_roots={self.partition: self.root} if mapped else {}, **kwargs)

    def approve(self, plan):
        for link in plan['historical_links']:
            link['review'] = {'disposition': 'retained-user' if link['association'] == 'retained-user-v1' else 'retained-project',
                'reason': 'Retain already canonical endpoints without publication',
                'outcomes': {'association': link['association'], 'result_sources': copy.deepcopy(link['result_sources']),
                             'reference_sources': copy.deepcopy(link['reference_sources']), 'publication': 'none'}}
        return plan

    def readonly(self, plan, complete=True):
        before = self.snapshot()
        result = self.m.validate_plan(plan, home_dir=self.home)
        self.assertEqual(complete, result['complete'], result['errors'])
        self.assertEqual('not-granted', result['authorization'])
        self.assertEqual(before, self.snapshot())
        path = self.base / 'private-plan.json'; path.write_text(json.dumps(plan))
        before = self.snapshot()
        result = subprocess.run([sys.executable, '-B', str(migration.SCRIPT), '--home', str(self.home),
            'validate', str(path)], env=self.env(), capture_output=True, text=True, timeout=15)
        self.assertEqual(0 if complete else 2, result.returncode, result.stderr)
        self.assertEqual(complete, json.loads(result.stdout)['complete'])
        self.assertEqual(before, self.snapshot()); path.unlink()

    def cli_plan(self):
        before = self.snapshot()
        result = subprocess.run([sys.executable, '-B', str(migration.SCRIPT), '--home', str(self.home),
            '--source-project', self.partition + '=' + str(self.root), 'plan', '--private-json'],
            env=self.env(), capture_output=True, text=True, timeout=15)
        self.assertEqual(0, result.returncode, result.stderr)
        self.assertEqual(before, self.snapshot())
        plan = json.loads(result.stdout); self.assertEqual(self.build(), plan)
        return plan

    def test_real_current_creation_is_retained_not_incoming(self):
        for authority in ('local', 'project'):
            if authority == 'project':
                self.temp.cleanup(); self.setUp()
            with self.subTest(authority=authority):
                self.fixture(authority)
                before = self.snapshot(); plan = self.cli_plan()
                self.assertFalse(plan['blockers'], plan['blockers'])
                self.assertEqual(6, plan['plan_schema_version'])
                self.assertEqual([], plan['records']); self.assertEqual([], plan['receipts'])
                link = plan['historical_links'][0]
                self.assertEqual(4, link['link_schema_version'])
                self.assertEqual('retained-user-v1' if authority == 'local' else 'retained-project-v1', link['association'])
                self.assertEqual('current-completed-creation-v1', link['handoff']['protocol'])
                self.assertEqual(str(self.store), link['canonical_domain']['store'])
                self.assertEqual(authority, link['receipt_identity']['canonical_domain']['authority'])
                self.assertEqual([], link['reference_sources'])
                self.assertEqual({'disposition': 'UNREVIEWED', 'reason': '', 'outcomes': None}, link['review'])
                self.readonly(plan, False); self.readonly(self.approve(plan))
                self.assertEqual(before, self.snapshot())
                self.assertFalse(list(self.base.rglob('.import-completions')))
                self.assertEqual(authority == 'local', (self.home / '.agents/learning/user/ready.json').is_file())

    def test_current_confirmation_independent_and_mixed_references(self):
        for authority, mixed, reason in (('local', False, 'useful_new'), ('local', True, 'useful_refinement'),
                                         ('project', False, 'confirmation'), ('project', True, 'confirmation')):
            if hasattr(self, 'authority'):
                self.temp.cleanup(); self.setUp()
            with self.subTest(authority=authority, mixed=mixed, reason=reason):
                self.fixture(authority, True, mixed, reason)
                plan = self.build(); self.assertFalse(plan['blockers'], plan['blockers'])
                link = next(l for l in plan['historical_links'] if l['handoff']['path'].endswith(self.handoff.name))
                self.assertEqual('current-completed-confirmation-v1', link['handoff']['protocol'])
                self.assertEqual(1, len(link['reference_sources']))
                self.assertEqual(mixed, link['reference_sources'][0] in link['result_sources'])
                self.assertEqual(mixed, link['reference_sources'][0]['id'] in link['draft']['original']['accepted']['resulting_ids'])
                self.readonly(self.approve(plan))

    def test_current_mapping_is_required_even_for_local(self):
        self.fixture()
        plan = self.build(False)
        self.assertTrue(plan['blockers']); self.assertEqual([], plan['historical_links'])
        self.readonly(plan, False)

    def test_optional_guard_and_later_valid_endpoint_edits(self):
        self.fixture(confirmation=True, guard=False)
        lesson = next((self.store / 'lessons').glob('*.json'))
        record = json.loads(lesson.read_text()); record['title'] += ' revised'; record['provenance'] = record['provenance'][:1]
        lesson.write_text(json.dumps(record))
        plan = self.build(); self.assertFalse(plan['blockers'], plan['blockers']); self.readonly(self.approve(plan))

    def test_review_does_not_allow_remap_hold_or_publication(self):
        self.fixture(); plan = self.approve(self.build())
        for disposition in ('held', 'held-private', 'mapped', 'split', 'retained-project'):
            candidate = copy.deepcopy(plan); candidate['historical_links'][0]['review']['disposition'] = disposition
            with self.subTest(disposition=disposition), self.assertRaises(ValueError):
                self.m.validate_plan(candidate, home_dir=self.home)
        candidate = copy.deepcopy(plan); candidate['historical_links'][0]['review']['outcomes']['publication'] = 'approved'
        self.readonly(candidate, False)

    def mutate_handoff(self, mutation):
        raw = self.handoff.read_bytes()
        receipt = self.store / 'receipts' / self.handoff.name
        receipt_raw = receipt.read_bytes()
        value = json.loads(raw); mutation(value)
        self.handoff.write_text(json.dumps(value))
        # Bind the mutated recipe to the normal receipt to avoid fingerprint
        # mismatch masking wrapper, guard, path or patch subset validation.
        r = json.loads(receipt_raw)
        r['manifest_fingerprint'] = self.m._hash({k: v for k, v in value['manifest'].items() if k != 'operation_id'})
        receipt.write_text(json.dumps(r))
        try:
            before = self.snapshot(); plan = self.build()
            self.assertTrue(plan['blockers']); self.readonly(plan, False)
            self.assertEqual(before, self.snapshot())
        finally:
            self.handoff.write_bytes(raw); receipt.write_bytes(receipt_raw)

    def test_exact_current_wrapper_guard_and_closed_recipe_negative_controls(self):
        self.fixture(confirmation=True)
        mutations = [lambda v: v.update(extra=True), lambda v: v.pop('canonical_binding'),
            lambda v: v.update(prepared_schema_version=True), lambda v: v.update(prepared_schema_version=2),
            lambda v: v.update(project_key='b'*16), lambda v: v.update(canonical_binding='f'*64),
            lambda v: v.update(authority='project'), lambda v: v.update(draft_id='draft.other'),
            lambda v: v.update(draft_sha256='f'*64), lambda v: v.update(reason='useful_new'),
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

    def test_historical_guard_revision_is_not_freshness_authority(self):
        self.fixture(confirmation=True)
        value = json.loads(self.handoff.read_text())
        value['manifest']['expected_store_revision'].update(canonical_sha256='a'*64, context_sha256='b'*64)
        self.handoff.write_text(json.dumps(value))
        receipt = self.store / 'receipts' / self.handoff.name; r = json.loads(receipt.read_text())
        r['manifest_fingerprint'] = self.m._hash({k: v for k, v in value['manifest'].items() if k != 'operation_id'})
        receipt.write_text(json.dumps(r))
        plan = self.build(); self.assertFalse(plan['blockers'], plan['blockers']); self.readonly(self.approve(plan))

    def test_normal_receipt_identity_filename_results_and_wrong_domain(self):
        self.fixture()
        path = self.store / 'receipts' / self.handoff.name; raw = path.read_bytes()
        for field, value in (('operation_id', 'accept.'+'f'*24), ('manifest_fingerprint', 'f'*64),
                             ('resulting_ids', ['lesson.other']), ('resulting_ids', []), ('schema_version', True)):
            with self.subTest(field=field, value=value):
                record = json.loads(raw); record[field] = value; path.write_text(json.dumps(record))
                self.readonly(self.build(), False); path.write_bytes(raw)
        other = self.root / '.session-learning/receipts' / path.name
        other.parent.mkdir(parents=True); path.rename(other)
        self.readonly(self.build(), False)
        other.rename(path)
        renamed = path.with_suffix('.txt'); path.rename(renamed)
        self.readonly(self.build(), False); renamed.rename(path)
        # Same operation and result IDs in another authority do not collide in
        # current identity, and cannot replace the bound-domain normal receipt.
        other.write_bytes(raw)
        plan = self.build(); self.assertFalse(plan['blockers'], plan['blockers'])
        self.assertEqual('local', plan['historical_links'][0]['receipt_identity']['canonical_domain']['authority'])
        plan = self.approve(plan)
        new_home = self.base / 'other-home'; shutil.copytree(self.home, new_home)
        copied = self.m.build_plan(home_dir=new_home, source_project_roots={self.partition: self.root})
        self.assertTrue(copied['blockers'])
        with self.assertRaises(ValueError): self.m.validate_plan(plan, home_dir=new_home)
        unrelated = self.base / 'other-project'; unrelated.mkdir()
        with self.assertRaises(ValueError): self.m.build_plan(home_dir=self.home, source_project_roots={self.partition: unrelated})

    def test_reference_roles_signals_symlinks_and_current_directory_replacement(self):
        for authority in ('local', 'project'):
            if hasattr(self, 'authority'): self.temp.cleanup(); self.setUp()
            self.fixture(authority, confirmation=True)
            plan = self.approve(self.build())
            link = next(l for l in plan['historical_links'] if l['handoff']['path'].endswith(self.handoff.name))
            reference = link['reference_sources'][0]; path = self.store / reference['path']; raw = path.read_bytes()
            for mode in ('bytes', 'missing', 'type', 'authority', 'signal', 'symlink', 'collision'):
                with self.subTest(authority=authority, mode=mode):
                    target = self.base / 'outside.json'
                    if mode == 'bytes': path.write_bytes(raw+b' ')
                    elif mode == 'missing': path.unlink()
                    elif mode == 'symlink':
                        target = self.base / 'outside.json'; target.write_bytes(raw); path.unlink(); path.symlink_to(target)
                    elif mode == 'collision':
                        target = self.store / 'cases' / path.name; target.parent.mkdir(exist_ok=True); target.write_bytes(raw)
                    else:
                        value = json.loads(raw)
                        value[{'type': 'record_type', 'authority': 'authority', 'signal': 'signal'}[mode]] = {
                            'type': 'lesson', 'authority': 'project' if authority == 'local' else 'local', 'signal': 'positive_feedback'}[mode]
                        path.write_text(json.dumps(value))
                    if mode != 'bytes': self.assertTrue(self.build()['blockers'])
                    with self.assertRaises(ValueError): self.m.validate_plan(plan, home_dir=self.home)
                    if mode == 'collision': target.unlink()
                    if path.exists() or path.is_symlink(): path.unlink()
                    path.write_bytes(raw)
            directory = path.parent; moved = self.base / 'old-evidence'; directory.rename(moved); shutil.copytree(moved, directory)
            with self.assertRaises(ValueError): self.m.validate_plan(plan, home_dir=self.home)
            fresh = self.approve(self.build()); self.readonly(fresh)

    def test_mixed_snapshot_directory_swap_is_not_verified(self):
        self.fixture(confirmation=True)
        original = self.m._origin_read; swapped = False
        reference = next(p for p in (self.store / 'evidence').glob('*independent.json'))
        def read(root, relative=None, **kwargs):
            nonlocal swapped
            raw = original(root, relative, **kwargs)
            if not swapped and root == self.store and relative == 'evidence/' + reference.name:
                swapped = True
                moved = self.base / 'old-evidence'; reference.parent.rename(moved); shutil.copytree(moved, reference.parent)
            return raw
        with mock.patch.object(self.m, '_origin_read', read):
            plan = self.build()
        self.assertTrue(swapped); self.assertTrue(plan['blockers'])

    def test_pending_unfinalized_and_journal_remain_blockers(self):
        self.fixture()
        draft_path = next((self.sources / self.partition / 'staging/drafts').glob('*.json'))
        raw = draft_path.read_bytes(); value = json.loads(raw)
        value.update(accepted=None, disposition='pending', review_reason=None)
        draft_path.write_text(json.dumps(value))
        self.readonly(self.build(), False)
        receipt = self.store / 'receipts' / self.handoff.name; receipt_raw = receipt.read_bytes(); receipt.unlink()
        self.readonly(self.build(), False)
        receipt.write_bytes(receipt_raw); draft_path.write_bytes(raw)
        for store in (self.store, self.sources / self.partition):
            journal = store / '.transactions/pending.json'; journal.parent.mkdir(exist_ok=True); journal.write_text('{}')
            self.readonly(self.build(), False); journal.unlink(); journal.parent.rmdir()

    def import_fixture(self, authority='project'):
        self.fixture(authority, confirmation=True)
        self.seed('a'*16)
        plan = self.build(project_roots={'target': self.root} if authority == 'project' else {})
        for row in plan['records']:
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

    def test_same_canonical_destination_different_ids_and_exact_retry(self):
        for authority in ('local', 'project'):
            if hasattr(self, 'authority'): self.temp.cleanup(); self.setUp()
            plan, args = self.import_fixture(authority)
            originals = {p: p.read_bytes() for folder in ('lessons', 'evidence', 'receipts') for p in (self.store / folder).glob('*.json')}
            result = self.m.import_domain(**args)
            self.assertEqual('committed', result['status'])
            self.assertEqual(originals, {p: p.read_bytes() for p in originals})
            before = self.snapshot()
            self.assertEqual('already-committed', self.m.import_domain(**args, expected_domain_revision=result['domain_revision'])['status'])
            self.assertEqual(before, self.snapshot())

    def test_reference_only_drift_rejected_initial_locked_commit_rollback_and_both_retry_tokens(self):
        import session_learning_user_store_import as backend
        for authority in ('local', 'project'):
            if hasattr(self, 'authority'): self.temp.cleanup(); self.setUp()
            plan, args = self.import_fixture(authority)
            link = next(l for l in plan['historical_links'] if l['handoff']['path'].endswith(self.handoff.name))
            reference = link['reference_sources'][0]
            self.assertNotIn(reference['id'], [s['id'] for l in plan['historical_links'] for s in l['result_sources']])
            path = self.store / reference['path']; raw = path.read_bytes()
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
                    path.write_bytes(raw)
                    self.assertEqual(before, self.snapshot())
            result = self.m.import_domain(**args); self.assertEqual('committed', result['status'])
            path.write_bytes(raw + b' '); before = self.snapshot()
            fresh, _ = self.m._destination(self.root if authority == 'project' else self.home, self.store)
            for token in (result['domain_revision'], backend._revision(fresh)):
                with self.subTest(authority=authority, token=token), self.assertRaises(ValueError):
                    self.m.import_domain(**args, expected_domain_revision=token)
                self.assertEqual(before, self.snapshot())
            path.write_bytes(raw)
            self.assertEqual('already-committed', self.m.import_domain(**args, expected_domain_revision=result['domain_revision'])['status'])

    def test_real_committed_but_unfinalized_current_cli_state_has_disjoint_association(self):
        self.fixture()
        value = draft(event='unfinalized'); value['target_authority'] = 'local'
        value['observation']['situation'] += ' interrupted bookkeeping'
        path = self.base / 'interrupted-draft.json'; path.write_text(json.dumps(value))
        saved = self.cli('save-draft', path)
        proof = {**evidence(), 'authority': 'local', 'id': 'evidence.unfinalized'}
        manifest = {'manifest_schema_version': 3, 'origin': 'current_session', 'changes': [
            {'path': '.session-learning/evidence/' + proof['id'] + '.json', 'json': proof}],
            'expected_store_revision': e._extensions().store_revision(e, self.root, 'local', self.home)}
        path = self.base / 'interrupted-manifest.json'; path.write_text(json.dumps(manifest))
        code = '''import sys
from unittest import mock
import session_learning as e
with mock.patch.object(e._extensions(), 'review_draft', side_effect=RuntimeError('fixture bookkeeping interruption')):
    sys.exit(e.main(sys.argv[1:]))
'''
        env = self.env(); env['PYTHONPATH'] = str(migration.SCRIPT.parent)
        result = subprocess.run([sys.executable, '-B', '-c', code, 'accept-draft', str(path), '--draft-id', saved['id'],
            '--expected-sha256', saved['expected_sha256'], '--root', str(self.root), '--home-dir', str(self.home),
            '--data-dir', str(self.base / 'data')], env=env, capture_output=True, text=True, timeout=15)
        self.assertEqual(1, result.returncode, result.stderr)
        self.assertIn('fixture bookkeeping interruption', result.stderr)
        operation = e._extensions().acceptance_operation_id(saved['id'], saved['expected_sha256'])
        self.assertTrue((self.store / 'receipts' / (operation + '.json')).is_file())
        draft_path = self.sources / self.partition / 'staging/drafts' / (saved['id'] + '.json')
        original = json.loads(draft_path.read_text())
        self.assertEqual('pending', original['disposition'])
        self.assertIsNone(original['accepted']); self.assertIsNone(original['review_reason'])
        self.assertEqual(saved['expected_sha256'], e.canonical_record_sha256(original))
        plan = self.build(); self.assertFalse(plan['blockers'], plan['blockers'])
        link = next(l for l in plan['historical_links'] if l['draft']['id'] == saved['id'])
        self.assertEqual(5, link['link_schema_version'])
        self.assertEqual('committed-unfinalized', link['acceptance_state'])
        self.readonly(self.approve(plan))

    def test_project_source_journal_and_source_root_symlink_fail_closed(self):
        self.fixture('project')
        journal = self.store / '.transactions/pending.json'; journal.parent.mkdir(); journal.write_text('{}')
        self.readonly(self.approve(self.build()), False)
        journal.unlink(); journal.parent.rmdir()
        moved = self.base / 'moved-project'; self.root.rename(moved); self.root.symlink_to(moved, target_is_directory=True)
        before = self.snapshot()
        with self.assertRaises(ValueError): self.build()
        self.assertEqual(before, self.snapshot())

    def test_every_current_link_pin_is_immutable_and_old_plan4_is_refused(self):
        self.fixture(confirmation=True)
        plan = self.approve(self.build())
        for field, value in (('link_schema_version', 3), ('association', 'unverified-private-project-v1'),
                ('canonical_domain', {}), ('canonical_directories', []), ('origin', None),
                ('staging_binding', {}), ('receipt_identity', {}), ('receipt_binding', None),
                ('reference_sources', []), ('result_sources', []), ('handoff', None)):
            candidate = copy.deepcopy(plan); candidate['historical_links'][0][field] = value
            if field == 'reference_sources':
                next(link for link in candidate['historical_links'] if link['handoff']['path'].endswith(self.handoff.name))[field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                self.m.validate_plan(candidate, home_dir=self.home)
        plan['plan_schema_version'] = 4
        with self.assertRaisesRegex(ValueError, 'regenerate and review'):
            self.m.validate_plan(plan, home_dir=self.home)

    def test_symlinked_canonical_parents_and_checkout_identity_replacement(self):
        self.fixture(confirmation=True)
        plan = self.approve(self.build())
        for directory in (self.store / 'evidence', self.store / 'receipts', self.store):
            moved = self.base / ('moved-' + directory.name); directory.rename(moved)
            directory.symlink_to(moved, target_is_directory=True)
            try:
                self.assertTrue(self.build()['blockers'])
                with self.assertRaises(ValueError): self.m.validate_plan(plan, home_dir=self.home)
            finally:
                directory.unlink(); moved.rename(directory)
        moved = self.base / 'old-root'; self.root.rename(moved); shutil.copytree(moved, self.root)
        with self.assertRaises(ValueError): self.m.validate_plan(plan, home_dir=self.home)
