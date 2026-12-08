"""Explicit reinterpretation trusts current source history, not historical bytes."""
import copy
import json
import shutil
import subprocess
import sys
import unittest

import test_session_learning_history as fixtures

history, e, SESSION_SCRIPT = fixtures.history, fixtures.session_learning, fixtures.SESSION_SCRIPT


class UserStoreOriginTests(unittest.TestCase):
    def setUp(self):
        fixture = fixtures.EvidencePatchTests()
        fixture.setUp()
        self.addCleanup(fixture.tearDown)
        self.root, self.home = fixture.root, fixture.home
        self.evidence, self.candidate, self.path = fixture.evidence, fixture.candidate, fixture.path
        self.a = self.root
        self.b = self.a.parent / 'other-project'
        self.b.mkdir()
        self.raw = self.home / '.codex/sessions/session.jsonl'
        records = self.records()
        # Only the source origin correctly equates the absolute and portable paths.
        records[1]['targets'] = [str(self.a / 'src/widget.py')]
        for record in records[2:]:
            record['targets'] = ['<project>/src/widget.py']
        self.write_records(records)
        self.path.unlink()
        self.evidence['authority'] = 'local'
        e.init_user_store(self.a, home_dir=self.home)
        e.apply_manifest(self.a, {'manifest_schema_version': 2, 'origin': 'historical_mining',
            'changes': [{'path': '.session-learning/evidence/' + self.path.name,
                         'json': self.evidence}]}, authority='local', home_dir=self.home)
        self.path = e.store_path(self.a, authority='local', home_dir=self.home) / 'evidence' / self.path.name
        self.evidence = json.loads(self.path.read_bytes())

    def records(self):
        return [json.loads(line) for line in self.raw.read_text().splitlines()]

    def write_records(self, records):
        self.raw.write_text(''.join(json.dumps(record) + '\n' for record in records))

    def patch(self, suffix=' revised'):
        return {'manifest_schema_version': 2, 'origin': 'historical_mining', 'changes': [{
            'path': '.session-learning/evidence/' + self.path.name,
            'evidence_patch': {
                'expected_sha256': e.canonical_record_sha256(self.evidence),
                'replace_interpretation': {
                    'contrast': self.candidate.contrast + ' verified' + suffix,
                    'causal_roles': {
                        'failure_event_id': self.candidate.failure_id,
                        'repair_event_ids': list(self.candidate.repair_ids),
                        'verification_event_id': self.candidate.verification_id,
                        'supporting_event_ids': list(self.candidate.supporting_ids),
                    },
                    'behavior_delta': self.candidate.behavior_delta, 'analyzer_version': '2',
                },
            },
        }]}

    def apply(self, manifest=None, **kwargs):
        return e.apply_manifest(self.b, manifest or self.patch(), authority='local', home_dir=self.home, **kwargs)

    def cli(self, manifest, *extra):
        return subprocess.run([sys.executable, str(SESSION_SCRIPT), 'apply-manifest', '-',
            '--root', str(self.b), '--authority', 'local', '--home-dir', str(self.home), *extra],
            input=json.dumps(manifest), text=True, capture_output=True, timeout=30)

    def snapshot(self):
        return {str(p.relative_to(self.a.parent)): p.read_bytes() for p in self.a.parent.rglob('*')
                if p.is_file() and '.codex' not in p.parts}

    def test_api_uses_selected_metadata_origin_not_invoking_project(self):
        result = self.apply()
        self.assertTrue(result['changed'])
        updated = json.loads(self.path.read_bytes())
        self.assertEqual(self.evidence['source']['source_fingerprint'], updated['source']['source_fingerprint'])
        self.assertEqual(self.evidence['id'], updated['id'])
        self.assertNotEqual(self.evidence['source']['content_fingerprint'], updated['source']['content_fingerprint'])
        self.assertEqual(set(self.evidence), set(updated))
        self.assertEqual(set(self.evidence['source']), set(updated['source']))

    def test_raw_codex_tool_events_reinterpret_from_other_project(self):
        records = self.records()[:1]
        for call_id, strategy, exit_code in (
            ('failed-call', 'direct', 1), ('repair-call', 'corrected_command', 0),
            ('verify-call', 'targeted', 0),
        ):
            arguments = {'cmd': 'check', 'path': str(self.a / 'src/widget.py'), 'strategy': strategy}
            records.extend([
                {'type': 'response_item', 'payload': {'type': 'function_call',
                    'call_id': call_id, 'name': 'exec_command', 'arguments': json.dumps(arguments)}},
                {'type': 'response_item', 'payload': {'type': 'function_call_output',
                    'call_id': call_id, 'output': json.dumps({'exit_code': exit_code})}},
            ])
        self.write_records(records)
        scan = history.CodexSessionScanner().scan(self.a, home_dir=self.home)
        self.assertEqual(1, len(scan.candidates))
        self.candidate = scan.candidates[0]
        self.path.unlink()
        self.evidence.update({
            'id': 'evidence.recovery.' + self.candidate.source_fingerprint[:20],
            'feedback': self.candidate.contrast, 'behavior_delta': self.candidate.behavior_delta,
            'source': {'host': 'codex', 'failure_event_id': self.candidate.failure_id,
                'repair_event_ids': list(self.candidate.repair_ids),
                'verification_event_id': self.candidate.verification_id,
                'supporting_event_ids': list(self.candidate.supporting_ids),
                'source_fingerprint': self.candidate.source_fingerprint,
                'content_fingerprint': self.candidate.content_fingerprint,
                'analyzer_version': self.candidate.analyzer_version},
        })
        self.path = self.path.with_name(self.evidence['id'] + '.json')
        self.path.write_text(json.dumps(self.evidence))
        result = self.cli(self.patch(), '--source-root', str(self.a))
        self.assertEqual(0, result.returncode, result.stderr)
        self.assertTrue(json.loads(result.stdout)['changed'])

    def test_cli_explicit_source_root_success_and_mismatch_read_only(self):
        before = self.snapshot()
        bad = self.cli(self.patch(), '--source-root', str(self.b))
        self.assertNotEqual(0, bad.returncode)
        self.assertIn('source context', bad.stderr)
        self.assertEqual(before, self.snapshot())
        good = self.cli(self.patch(), '--source-root', str(self.a))
        self.assertEqual(0, good.returncode, good.stderr)
        self.assertTrue(json.loads(good.stdout)['changed'])

    def test_missing_and_ambiguous_source_are_read_only(self):
        contents = self.raw.read_bytes()
        self.raw.unlink()
        before = self.snapshot()
        with self.assertRaisesRegex(ValueError, 'missing or ambiguous'):
            self.apply()
        rejected = self.cli(self.patch())
        self.assertNotEqual(0, rejected.returncode)
        self.assertIn('missing or ambiguous', rejected.stderr)
        self.assertEqual(before, self.snapshot())
        self.raw.write_bytes(contents)
        archived = self.home / '.codex/archived_sessions'
        archived.mkdir()
        duplicate = self.records()
        duplicate[0]['payload']['cwd'] = str(self.b)
        (archived / 'duplicate.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in duplicate))
        with self.assertRaisesRegex(ValueError, 'missing or ambiguous'):
            self.apply()
        rejected = self.cli(self.patch())
        self.assertNotEqual(0, rejected.returncode)
        self.assertIn('missing or ambiguous', rejected.stderr)
        self.assertEqual(before, self.snapshot())

    def test_current_origin_cwd_mismatch_is_read_only(self):
        records = self.records()
        records[0]['payload']['cwd'] = str(self.b)
        self.write_records(records)
        before = self.snapshot()
        with self.assertRaisesRegex(ValueError, 'source context'):
            self.apply(source_root=self.a)
        self.assertEqual(before, self.snapshot())

    def test_source_identity_and_endpoint_changes_are_read_only(self):
        original_evidence = copy.deepcopy(self.evidence)
        for change in ('host', 'fingerprint', 'session', 'endpoint', 'event-session', 'duplicate-event'):
            with self.subTest(change=change):
                original = self.raw.read_bytes()
                evidence = copy.deepcopy(original_evidence)
                records = self.records()
                if change == 'host':
                    evidence['source']['host'] = 'claude'
                elif change == 'fingerprint':
                    evidence['source']['source_fingerprint'] = '0' * 64
                elif change == 'session':
                    records[0]['payload']['id'] = 'another-session'
                elif change == 'endpoint':
                    records[-1]['event_id'] = 'another-verification'
                elif change == 'event-session':
                    records[-1]['session_id'] = 'another-session'
                else:
                    records.append(copy.deepcopy(records[-1]))
                self.write_records(records)
                self.path.write_text(json.dumps(evidence))
                self.evidence = evidence
                before = self.snapshot()
                with self.assertRaises(ValueError):
                    self.apply()
                self.assertEqual(before, self.snapshot())
                self.raw.write_bytes(original)
                self.evidence = copy.deepcopy(original_evidence)
                self.path.write_text(json.dumps(self.evidence))

    def test_no_longer_causal_rejects_cli_and_api_without_writes(self):
        for change in ('verification-failed', 'user-boundary', 'dependency-install'):
            with self.subTest(change=change):
                original = self.raw.read_bytes()
                records = self.records()
                if change == 'verification-failed':
                    records[-1]['outcome'] = 'failure'
                else:
                    for record in records[1:]:
                        record['ordinal'] *= 2
                    barrier = {'kind': 'user_boundary', 'session_id': 'session-1',
                               'event_id': 'boundary', 'ordinal': 3}
                    if change == 'dependency-install':
                        barrier = {**records[2], 'event_id': 'install', 'ordinal': 3,
                                   'operation': 'install_dependency'}
                    records.insert(2, barrier)
                self.write_records(records)
                before = self.snapshot()
                with self.assertRaises(ValueError):
                    self.apply()
                cli = self.cli(self.patch())
                self.assertNotEqual(0, cli.returncode)
                self.assertIn('ERROR:', cli.stderr)
                self.assertEqual(before, self.snapshot())
                self.raw.write_bytes(original)

    def test_origin_rescan_rejects_forged_identity(self):
        replacement = self.patch()['changes'][0]['evidence_patch']['replace_interpretation']
        forged = copy.deepcopy(self.evidence)
        forged['source']['source_fingerprint'] = '0' * 64
        with self.assertRaisesRegex(ValueError, 'source identity'):
            history.validate_interpretation_references(self.a, forged, replacement, home_dir=self.home)

    def test_origin_rescan_rejects_user_boundary(self):
        replacement = self.patch()['changes'][0]['evidence_patch']['replace_interpretation']
        records = self.records()
        for record in records[1:]:
            record['ordinal'] *= 2
        records.insert(2, {'kind': 'user_boundary', 'session_id': 'session-1',
                           'event_id': 'boundary', 'ordinal': 3})
        self.write_records(records)
        with self.assertRaisesRegex(ValueError, 'no longer causal'):
            history.validate_interpretation_references(self.a, self.evidence, replacement, home_dir=self.home)

    def test_prior_reinterpretation_and_changed_current_input_are_supported(self):
        self.assertTrue(self.apply()['changed'])
        self.evidence = json.loads(self.path.read_bytes())
        records = self.records()
        records[2]['input'] = {'identity': 'new current raw input still causally valid'}
        self.write_records(records)
        self.assertTrue(self.apply(self.patch(' twice'), source_root=self.a)['changed'])
        updated = json.loads(self.path.read_bytes())
        self.assertEqual(self.evidence['source']['source_fingerprint'], updated['source']['source_fingerprint'])
        self.assertNotEqual(self.evidence['source']['content_fingerprint'], updated['source']['content_fingerprint'])

    def test_project_authority_cannot_override_invoking_context(self):
        project_path = self.b / '.session-learning/evidence' / self.path.name
        project_path.parent.mkdir(parents=True, exist_ok=True)
        self.evidence['authority'] = 'project'
        project_path.write_text(json.dumps(self.evidence))
        before = self.snapshot()
        for kwargs in ({}, {'source_root': self.a}):
            with self.assertRaisesRegex(ValueError, 'source context'):
                e.apply_manifest(self.b, self.patch(), home_dir=self.home, **kwargs)
            self.assertEqual(before, self.snapshot())

    def test_local_validation_and_audit_need_neither_source_checkout_nor_history(self):
        self.apply()
        from test_session_learning_v2 import v1_lesson
        lesson = v1_lesson()
        lesson['authority'] = 'local'
        lesson['delivery']['instruction_path'] = None
        lesson['provenance'] = [{'evidence_id': self.evidence['id'], 'signal': 'recovery_pair'}]
        e.apply_manifest(self.b, {'manifest_schema_version': 2, 'origin': 'historical_mining',
            'changes': [{'path': '.session-learning/lessons/' + lesson['id'] + '.json',
                         'json': lesson}]}, authority='local', home_dir=self.home)
        shutil.rmtree(self.home / '.codex')
        shutil.rmtree(self.a)
        # Canonical evidence is self-contained after explicit authoring.
        self.assertEqual([], e.validate_store(self.b, authority='local', home_dir=self.home))
        self.assertEqual([], e.audit_store(self.b, authority='local', home_dir=self.home,
                         data_dir=self.b / 'data')['validation_errors'])
        self.assertEqual([lesson['id']], [item['id'] for item in e.search_lessons(
            self.b, 'generated clients', authority='local', home_dir=self.home)])


if __name__ == '__main__':
    unittest.main()
