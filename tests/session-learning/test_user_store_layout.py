"""Explicit empty-user-store preparation; never uses the real user home."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

from test_session_learning_v2 import session_learning as e, SCRIPT


class EmptyUserStoreInitialization(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='draft.')
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        self.home = self.base / 'home'
        self.root = self.base / 'project'
        self.home.mkdir()
        self.root.mkdir()
        self.learning = self.home / '.agents/learning'
        self.user = self.learning / 'user'
        self.legacy = self.learning / 'projects' / e.project_key(self.root)

    def snapshot(self):
        return {p.relative_to(self.base).as_posix(): ('link', os.readlink(p)) if p.is_symlink()
                else ('file', p.read_bytes()) if p.is_file() else ('directory', None)
                for p in self.base.rglob('*')}

    def initialize(self, **kwargs):
        return e.init_user_store(self.root, home_dir=self.home, **kwargs)

    def cli(self, *args):
        return subprocess.run([sys.executable, str(SCRIPT), 'init-user-store', '--root', str(self.root),
                               '--home-dir', str(self.home), *args], capture_output=True, text=True, timeout=20)

    def assert_refused_without_change(self):
        before = self.snapshot()
        with self.assertRaisesRegex(ValueError, 'U01-d|readiness|initialization'):
            self.initialize()
        self.assertEqual(before, self.snapshot())
        self.assertFalse((self.user / 'ready.json').exists())

    def test_absent_readiness_is_bounded_read_only(self):
        before = self.snapshot()
        self.assertFalse(e.user_store_ready(home_dir=self.home))
        self.assertEqual(before, self.snapshot())

    def test_explicit_initialization_has_stable_path_private_directory_and_exact_marker(self):
        result = self.initialize()
        self.assertEqual(self.user, e.user_store_path(home_dir=self.home))
        self.assertEqual({'schema_version': 1, 'layout': 'shared-user-v1', 'state': 'ready'},
                         json.loads((self.user / 'ready.json').read_text()))
        self.assertTrue(result['initialized'])
        self.assertTrue(e.user_store_ready(home_dir=self.home))
        if os.name != 'nt':
            self.assertEqual(0o700, self.user.stat().st_mode & 0o777)

    def test_cli_is_real_and_idempotent_without_canonical_creation(self):
        first = self.cli()
        self.assertEqual(0, first.returncode, first.stderr)
        before = self.snapshot()
        again = self.cli()
        self.assertEqual(0, again.returncode, again.stderr)
        self.assertFalse(json.loads(again.stdout)['initialized'])
        self.assertEqual(before, self.snapshot())
        self.assertEqual({'ready.json'}, {p.name for p in self.user.iterdir()})

    def test_ordinary_staging_is_preserved_byte_exact_across_all_partitions(self):
        x = e._extensions()
        for suffix in ('a', 'b'):
            project = self.base / suffix
            project.mkdir()
            x.configure(e, project, home=self.home, drafting=True, audit=False)
            from test_session_learning_extensions import draft
            x.save_draft(e, project, draft(), home=self.home, data_dir=self.base / ('data-' + suffix))
        before = {p: p.read_bytes() for p in self.learning.rglob('*') if p.is_file()}
        self.initialize()
        self.assertTrue(before)
        self.assertEqual(before, {p: p.read_bytes() for p in before})

    def ordinary_cli_partitions(self):
        from test_session_learning_extensions import draft
        records = []
        for name in ('a', 'b'):
            project = self.base / name
            project.mkdir()
            # Embedded relative text contains C's full path as a substring:
            # generic redaction accepts it, but C's contextual normalizer would
            # rewrite it. C also has an escaping scope symlink absent in A/B.
            payload = draft(statement='Verify relative' + str(self.root) + ' contract checks before regenerating.')
            payload['proposed_guidance']['scope']['paths'] = ['schemas/**']
            for command, extra, stdin in (
                    ('configure', ['--drafting', 'on', '--audit', 'off'], None),
                    ('save-draft', ['-'], json.dumps(payload))):
                result = subprocess.run(
                    [sys.executable, str(SCRIPT), command, '--root', str(project),
                     '--home-dir', str(self.home), '--data-dir', str(self.base / ('data-' + name)), *extra],
                    input=stdin, capture_output=True, text=True, timeout=20)
                self.assertEqual(0, result.returncode, result.stderr)
            saved = json.loads(result.stdout)
            self.assertTrue(saved['saved'], saved)
            path = e._extensions().staging(e, project, self.home) / 'drafts' / (saved['id'] + '.json')
            records.append((project, path, json.loads(path.read_text())))
        (self.root / 'schemas').symlink_to(self.base, target_is_directory=True)
        return records

    def test_cli_ordinary_drafts_are_root_independent_and_byte_exact(self):
        records = self.ordinary_cli_partitions()
        for project, path, record in records:
            self.assertEqual(record, e._extensions().read_draft(e, project, path.stem, home=self.home)['record'])
        # A real review writes the same updated_at timestamp used by the reader;
        # there is no independent reviewed_at field in the ordinary contract.
        project, path, record = records[1]
        e._extensions().review_draft(e, project, path.stem, e.canonical_record_sha256(record),
                                    'deferred', 'low_impact', home=self.home, data_dir=self.base / 'data-b')
        before = self.snapshot()
        result = self.cli()
        self.assertEqual(0, result.returncode, result.stderr)
        self.assertTrue(e.user_store_ready(home_dir=self.home))
        after = self.snapshot()
        self.assertEqual(before, {key: after[key] for key in before})
        self.assertEqual({'ready.json'}, {p.name for p in self.user.iterdir()})

    def test_cli_malformed_ordinary_draft_contract_refuses_normal_and_recovery(self):
        import copy
        records = self.ordinary_cli_partitions()
        mutations = [
            ('authority enum', ('target_authority',), 'unknown'),
            ('authority type', ('target_authority',), []),
            ('signal enum', ('signal',), 'recovery_pair'),
            ('signal type', ('signal',), {}),
            ('source structure', ('source',), {}),
            ('host enum', ('source', 'host'), 'unknown'),
            ('host type', ('source', 'host'), []),
            ('session id', ('source', 'session_id'), '../private'),
            ('events type', ('source', 'event_ids'), 'event'),
            ('events empty', ('source', 'event_ids'), []),
            ('event id type', ('source', 'event_ids'), [None]),
            ('observation structure', ('observation',), {}),
            ('observation empty', ('observation', 'outcome'), ' '),
            ('observation type', ('observation', 'feedback'), []),
            ('guidance structure', ('proposed_guidance',), {}),
            ('statement empty', ('proposed_guidance', 'statement'), ' '),
            ('scope enum', ('proposed_guidance', 'scope', 'type'), 'unknown'),
            ('scope type', ('proposed_guidance', 'scope', 'type'), []),
            ('scope escape', ('proposed_guidance', 'scope', 'paths'), ['../outside']),
            ('scope paths type', ('proposed_guidance', 'scope', 'paths'), [None]),
            ('triggers empty', ('proposed_guidance', 'triggers'), []),
            ('safe path empty', ('proposed_guidance', 'safe_path'), []),
            ('exceptions type', ('proposed_guidance', 'exceptions'), [False]),
            ('gaps type', ('verification_gaps',), [False]),
            ('text bound', ('observation', 'feedback'), 'x' * (e.MAX_RECOVERY_TEXT_CHARS + 1)),
            ('text privacy', ('observation', 'feedback'), 'password=private-value'),
            ('list bound', ('verification_gaps',), ['unverified'] * 21),
            ('fingerprint', ('content_fingerprint',), 'invalid'),
            ('created malformed', ('created_at',), 'not-a-time'),
            ('created timezone', ('created_at',), '2026-12-02T12:00:00'),
            ('created type', ('created_at',), None),
            ('updated malformed', ('updated_at',), 'not-a-time'),
            ('review timestamp timezone', ('updated_at',), '2026-12-02T12:00:00'),
            ('review reason', ('review_reason',), 'unknown'),
            ('review reason type', ('review_reason',), []),
            ('acceptance metadata', ('accepted',), {}),
            ('accepted disposition', ('disposition',), 'accepted'),
        ]
        # Alternate the malformed source partition; the other remains valid.
        for index, (name, keys, replacement) in enumerate(mutations):
            project, path, original = records[index % len(records)]
            value = copy.deepcopy(original)
            if keys[0] in {'updated_at', 'review_reason'}:
                value.update(disposition='deferred', review_reason='low_impact')
            target = value
            for key in keys[:-1]:
                target = target[key]
            target[keys[-1]] = replacement
            if keys[0] in {'target_authority', 'source', 'signal', 'observation', 'proposed_guidance', 'verification_gaps'}:
                value['content_fingerprint'] = e._extensions().fingerprint({
                    key: value[key] for key in ('target_authority', 'signal', 'observation', 'proposed_guidance', 'verification_gaps')})
            path.write_text(json.dumps(value))
            with self.subTest(mutation=name, reader=True):
                with self.assertRaises((ValueError, TypeError)):
                    e._extensions().read_draft(e, project, path.stem, home=self.home)
            try:
                for recover in (False, True):
                    with self.subTest(mutation=name, recovery=recover):
                        if recover:
                            self.user.mkdir(parents=True, exist_ok=True)
                            (self.user / e.USER_STORE_PENDING).write_text(json.dumps(e.USER_STORE_READY))
                        before = self.snapshot()
                        result = self.cli(*(['--recover-empty-initialization'] if recover else []))
                        self.assertNotEqual(0, result.returncode, result.stdout)
                        self.assertIn('U01-d', result.stderr)
                        self.assertNotIn('Traceback', result.stderr)
                        self.assertEqual(before, self.snapshot())
                        self.assertFalse(e.user_store_ready(home_dir=self.home))
            finally:
                path.write_text(json.dumps(original))
                if self.user.exists():
                    for entry in self.user.iterdir():
                        entry.unlink()
                    self.user.rmdir()

    def test_every_nonempty_canonical_location_refuses_even_unparseable_bytes(self):
        for folder in ('lessons', 'evidence', 'cases', 'receipts', '.transactions'):
            with self.subTest(folder=folder):
                path = self.legacy / folder / 'unknown.json'
                path.parent.mkdir(parents=True)
                path.write_bytes(b'not JSON\xff')
                self.assert_refused_without_change()
                path.unlink()
                path.parent.rmdir()

    def test_pending_acceptance_refuses_even_project_destination(self):
        path = self.legacy / 'staging/acceptance/accept.test.json'
        path.parent.mkdir(parents=True)
        path.write_text('{"authority":"project"}')
        self.assert_refused_without_change()

    def test_unknown_root_partition_and_staging_layouts_refuse(self):
        for path in (self.learning / 'unknown', self.learning / 'projects/unknown-partition',
                     self.legacy / 'archive', self.legacy / 'staging/unknown'):
            with self.subTest(path=path):
                path.mkdir(parents=True)
                path.joinpath('data').write_bytes(b'preserve')
                self.assert_refused_without_change()
                path.joinpath('data').unlink()
                path.rmdir()

    def test_empty_legacy_record_directories_are_not_cleaned(self):
        for folder in ('lessons', 'evidence', 'cases', 'receipts', '.transactions'):
            (self.legacy / folder).mkdir(parents=True)
        before = self.snapshot()
        self.initialize()
        for path, value in before.items():
            self.assertEqual(value, self.snapshot()[path])

    def test_destination_nonempty_without_marker_refuses_including_journal_or_archive(self):
        for name in ('lessons', '.transactions', 'archive'):
            with self.subTest(name=name):
                (self.user / name).mkdir(parents=True)
                self.assert_refused_without_change()
                (self.user / name).rmdir()

    def test_existing_empty_destination_can_resume_after_rechecking_legacy(self):
        self.user.mkdir(parents=True, mode=0o700)
        self.initialize()
        self.assertTrue(e.user_store_ready(home_dir=self.home))

    def test_malformed_or_oversized_marker_is_not_healed(self):
        self.user.mkdir(parents=True)
        for value in (b'{}', b'{"schema_version":true,"layout":"shared-user-v1","state":"ready"}',
                      b'[]', b'x' * 1025):
            with self.subTest(value=value[:30]):
                (self.user / 'ready.json').write_bytes(value)
                before = self.snapshot()
                self.assertFalse(e.user_store_ready(home_dir=self.home))
                with self.assertRaisesRegex(ValueError, 'readiness'):
                    self.initialize()
                self.assertEqual(before, self.snapshot())

    def test_symbolic_links_and_file_in_directory_positions_refuse(self):
        targets = [self.learning, self.learning / 'projects', self.legacy,
                   self.legacy / 'lessons', self.legacy / 'staging', self.user]
        for target in targets:
            with self.subTest(target=target):
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(b'not a directory')
                self.assert_refused_without_change()
                target.unlink()
                target.symlink_to(self.root, target_is_directory=True)
                self.assert_refused_without_change()
                target.unlink()

    def test_unreadable_preflight_refuses_without_destination_creation(self):
        self.legacy.mkdir(parents=True)
        original = Path.iterdir
        def denied(path):
            if path == self.legacy:
                raise PermissionError('fixture denied')
            return original(path)
        before = self.snapshot()
        with mock.patch.object(Path, 'iterdir', denied):
            with self.assertRaisesRegex(ValueError, 'U01-d'):
                self.initialize()
        self.assertEqual(before, self.snapshot())

    def test_published_ready_state_is_idempotent_even_with_new_canonical_records(self):
        self.initialize()
        (self.user / 'evidence').mkdir()
        (self.user / 'evidence/evidence.test.json').write_bytes(b'canonical bytes validated by canonical readers')
        legacy = self.legacy / 'receipts/legacy.json'
        legacy.parent.mkdir(parents=True)
        legacy.write_bytes(b'old-writer state is preserved, not fenced or migrated')
        before = self.snapshot()
        with mock.patch.object(e, '_preflight_empty_user_store', side_effect=AssertionError('ready repeat must not scan legacy')):
            self.assertFalse(self.initialize()['initialized'])
        self.assertEqual(before, self.snapshot())

    def test_interrupted_marker_publication_requires_explicit_empty_recovery(self):
        with mock.patch.object(e.os, 'replace', side_effect=OSError('fixture publication interrupted')):
            with self.assertRaisesRegex(OSError, 'interrupted'):
                self.initialize()
        self.assertFalse(e.user_store_ready(home_dir=self.home))
        self.assertTrue((self.user / '.ready.pending.json').exists())
        self.assert_refused_without_change()
        result = self.cli('--recover-empty-initialization')
        self.assertEqual(0, result.returncode, result.stderr)
        self.assertTrue(e.user_store_ready(home_dir=self.home))
        self.assertFalse((self.user / '.ready.pending.json').exists())

    def test_accepted_or_malformed_staging_drafts_are_not_empty_sources(self):
        for payload in ({'disposition': 'accepted', 'accepted': {'operation_id': 'accept.old'}},
                        {'disposition': 'pending'}, {'disposition': 'pending', 'accepted': {}},
                        {'disposition': 'dismissed', 'accepted': False}):
            with self.subTest(payload=payload):
                path = self.legacy / 'staging/drafts/draft.old.json'
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(json.dumps(payload))
                self.assert_refused_without_change()
                path.unlink()

    def test_malformed_full_staging_state_refuses_with_clear_cli_error(self):
        from test_session_learning_extensions import draft
        x = e._extensions()
        x.configure(e, self.root, home=self.home, drafting=True, audit=False)
        saved = x.save_draft(e, self.root, draft(), home=self.home, data_dir=self.base / 'data')
        path = x.staging(e, self.root, self.home) / 'drafts' / (saved['id'] + '.json')
        value = json.loads(path.read_text())
        for disposition in ([], {}, True, None):
            with self.subTest(disposition=disposition):
                path.write_text(json.dumps({**value, 'disposition': disposition}))
                before = self.snapshot()
                result = self.cli()
                self.assertNotEqual(0, result.returncode)
                self.assertIn('U01-d', result.stderr)
                self.assertNotIn('Traceback', result.stderr)
                self.assertEqual(before, self.snapshot())
                self.assertFalse(e.user_store_ready(home_dir=self.home))

    def test_staging_folder_position_files_symlinks_and_unknown_children_refuse(self):
        for folder in ('drafts', 'activity', 'acceptance'):
            path = self.legacy / 'staging' / folder
            path.parent.mkdir(parents=True, exist_ok=True)
            for kind in ('file', 'symlink', 'nested'):
                with self.subTest(folder=folder, kind=kind):
                    if kind == 'file':
                        path.write_bytes(b'preserve directory-position bytes')
                    elif kind == 'symlink':
                        path.symlink_to(self.root, target_is_directory=True)
                    else:
                        path.mkdir()
                        (path / 'unexpected-folder').mkdir()
                    try:
                        self.assert_refused_without_change()
                    finally:
                        if kind == 'nested':
                            (path / 'unexpected-folder').rmdir()
                            path.rmdir()
                        else:
                            path.unlink()

    def test_initializer_lock_owner_is_private_and_stable_and_marker_is_published_last(self):
        original = e.os.replace
        observed = []
        def replace(source, destination):
            self.assertFalse(e.user_store_ready(home_dir=self.home))
            self.assertEqual({'.ready.pending.json'}, {p.name for p in self.user.iterdir()})
            observed.append(self.user.stat().st_ino)
            return original(source, destination)
        with mock.patch.object(e.os, 'replace', replace):
            self.initialize()
        self.assertEqual([self.user.stat().st_ino], observed)
        if os.name != 'nt':
            self.assertEqual(0o700, self.user.stat().st_mode & 0o777)
        self.assertEqual({'ready.json'}, {p.name for p in self.user.iterdir()})

    def test_empty_recovery_never_approves_unknown_legacy_or_partial_marker(self):
        self.user.mkdir(parents=True)
        pending = self.user / '.ready.pending.json'
        pending.write_text('{')
        self.assert_refused_without_change()
        before = self.snapshot()
        with self.assertRaisesRegex(ValueError, 'initialization'):
            self.initialize(recover_empty_initialization=True)
        self.assertEqual(before, self.snapshot())
        pending.write_text(json.dumps({'schema_version': 1, 'layout': 'shared-user-v1', 'state': 'ready'}))
        (self.legacy / 'cases').mkdir(parents=True)
        (self.legacy / 'cases/case.only.json').write_text('{}')
        before = self.snapshot()
        with self.assertRaisesRegex(ValueError, 'U01-d'):
            self.initialize(recover_empty_initialization=True)
        self.assertEqual(before, self.snapshot())


class SharedUserStoreRouting(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        self.a, self.b, self.home = [self.base / name for name in ('a', 'b', 'home')]
        for path in (self.a, self.b, self.home):
            path.mkdir()

    def test_production_local_path_is_shared_but_staging_is_project_bound(self):
        self.assertEqual(e.store_path(self.a, authority='local', home_dir=self.home),
                         e.store_path(self.b, authority='local', home_dir=self.home))
        self.assertEqual(self.home / '.agents/learning/user', e.store_path(self.a, authority='local', home_dir=self.home))
        self.assertNotEqual(e._extensions().staging(e, self.a, self.home), e._extensions().staging(e, self.b, self.home))

    def test_uninitialized_local_maintenance_refuses_without_writing(self):
        for call in (lambda: e.apply_manifest(self.a, {'manifest_schema_version': 3, 'origin': 'current_session', 'changes': []}, authority='local', home_dir=self.home),
                     lambda: e.read_record(self.a, 'lesson.missing', authority='local', home_dir=self.home),
                     lambda: e.rebuild_index(self.a, authority='local', home_dir=self.home)):
            with self.subTest(call=call), self.assertRaisesRegex(ValueError, 'init-user-store'):
                call()
            self.assertEqual([], list(self.home.iterdir()))

    def test_node_does_not_inherit_outer_python_config_across_operational_owner(self):
        import shutil
        node = shutil.which('node')
        self.assertIsNotNone(node, 'Node is required by the hook contract')
        assert node is not None
        x = e._extensions()
        x.configure(e, self.a, home=self.home, drafting=True)
        config = e.store_path(self.a) / 'config.local.json'
        value = json.loads(config.read_text())
        value['python_path'] = sys.executable
        config.write_text(json.dumps(value))
        child = self.a / 'inner-owned'
        child.mkdir()
        x.configure(e, child, home=self.home, drafting=True)
        shutil.rmtree(e.store_path(child))
        self.assertEqual(child, e._hook_project_root(child, home_dir=self.home))
        self.assertFalse(e._load_config(child, self.home)['drafting_enabled'])
        launcher = SCRIPT.parents[3] / 'bin/session-learning-hook.js'
        env = {**os.environ, 'HOME': str(self.home), 'USERPROFILE': str(self.home), 'PATH': '',
               'PLUGIN_DATA': str(self.base / 'node-data')}
        result = subprocess.run([node, str(launcher), '--host', 'codex', '--warn-missing-python'],
            input=json.dumps({'cwd': str(child), 'session_id': 'node-owner', 'hook_event_name': 'SessionStart', 'source': 'startup'}),
            capture_output=True, text=True, timeout=8, env=env)
        self.assertEqual(0, result.returncode, result.stderr)
        self.assertIn('Python 3.10+', result.stdout)

    def test_global_directory_never_claims_project_ownership_or_outer_consent(self):
        e.init_user_store(self.a, home_dir=self.home)
        nested = self.a / 'nested'
        nested.mkdir()
        self.assertIsNone(e.find_learning_root(nested, home_dir=self.home))
        subprocess.run(['git', 'init', str(self.a)], check=True, capture_output=True, timeout=10)
        self.assertEqual(self.a, e._hook_project_root(nested, home_dir=self.home))
        child = nested / 'worktree'
        child.mkdir()
        (child / '.git').write_text('gitdir: /unavailable/git/worktrees/test')
        e._extensions().configure(e, self.a, home=self.home, drafting=True)
        self.assertIsNone(e.find_learning_root(child, home_dir=self.home))
        self.assertEqual(child, e._hook_project_root(child, home_dir=self.home))
        self.assertFalse(e._load_config(child, self.home)['drafting_enabled'])

    def test_general_local_retrieval_across_unrelated_and_moved_projects_with_no_project_store(self):
        from test_session_learning_v2 import evidence, v1_lesson
        e.init_user_store(self.a, home_dir=self.home)
        proof = {**evidence(), 'authority': 'local'}
        lesson = {**v1_lesson(scope_type='repository'), 'authority': 'local',
                  'delivery': {'mode': 'dynamic', 'host': None, 'path': None, 'instruction_path': None, 'enforcement_target': None}}
        e.apply_manifest(self.a, {'manifest_schema_version': 3, 'origin': 'current_session', 'changes': [
            {'path': f".session-learning/evidence/{proof['id']}.json", 'json': proof},
            {'path': f".session-learning/lessons/{lesson['id']}.json", 'json': lesson}]}, authority='local', home_dir=self.home)
        config = self.home / '.agents/session-learning/config.json'
        config.parent.mkdir(parents=True, exist_ok=True)
        config.write_text(json.dumps({'schema_version': 1, 'activity_audit_enabled': False}))
        self.a.rename(self.base / 'moved-a')
        for root in (self.b, self.base / 'moved-a'):
            with self.subTest(root=root), mock.patch.object(e.subprocess, 'run', side_effect=AssertionError('no Git in hook')):
                result = e.handle_hook_event({'cwd': str(root), 'hook_event_name': 'UserPromptSubmit',
                    'session_id': root.name, 'prompt': 'generated clients API schema code generation'},
                    host='codex', home_dir=self.home, data_dir=self.base / 'data')
                self.assertIn('Update the schema', result['hookSpecificOutput']['additionalContext'])
                self.assertFalse(e.store_path(root).exists())
                self.assertFalse(e._load_config(root, self.home)['drafting_enabled'])

    def test_fresh_hook_process_transfers_only_matching_shared_guidance(self):
        from test_session_learning_v2 import evidence, v1_lesson

        def cli(*args, event=None):
            result = subprocess.run(
                [sys.executable, str(SCRIPT), *args],
                input=json.dumps(event) if event is not None else None,
                capture_output=True, text=True, timeout=30,
            )
            self.assertEqual(0, result.returncode, result.stderr or result.stdout)
            if event is not None and not result.stdout.strip():
                return {}
            return json.loads(result.stdout)

        cli('init-user-store', '--root', str(self.a), '--home-dir', str(self.home))
        for authority in ('local', 'project'):
            proof = {**evidence(), 'authority': authority}
            lesson = {**v1_lesson(scope_type='repository'), 'authority': authority}
            lesson['delivery'] = dict.fromkeys(lesson['delivery'])
            lesson['delivery']['mode'] = 'dynamic'
            if authority == 'project':
                lesson['delivery']['instruction_path'] = 'AGENTS.md'
                lesson['statement'] = 'Use the project A generator config for these clients.'
            e.apply_manifest(self.a, {
                'manifest_schema_version': 3, 'origin': 'current_session', 'changes': [
                    {'path': f".session-learning/{part}/{record['id']}.json", 'json': record}
                    for part, record in (('evidence', proof), ('lessons', lesson))
                ],
            }, authority=authority, home_dir=self.home)
        cli('audit', '--authority', 'both', '--json', '--root', str(self.a),
            '--home-dir', str(self.home))

        def canonical():
            return {path: path.read_bytes() for store in
                    (e.store_path(self.a), e.user_store_path(home_dir=self.home))
                    for part in ('lessons', 'evidence') for path in (store / part).glob('*.json')}

        before = canonical()
        other_home = self.base / 'uninitialized-home'
        other_home.mkdir()
        for session, root, home, prompt in (
            ('project-control', self.a, self.home, 'generated clients API schema code generation'),
            ('transfer', self.b, self.home, 'generated clients API schema code generation'),
            ('irrelevant', self.b, self.home, 'describe the weather'),
            ('isolated', self.b, other_home, 'generated clients API schema code generation'),
        ):
            with self.subTest(session=session):
                output = cli('hook', '--host', 'codex', '--home-dir', str(home),
                             '--data-dir', str(self.base / 'data'), event={
                                 'cwd': str(root), 'hook_event_name': 'UserPromptSubmit',
                                 'session_id': session, 'prompt': prompt,
                             })
                context = output.get('hookSpecificOutput', {}).get('additionalContext', '')
                self.assertEqual(session == 'project-control', 'project A generator config' in context)
                if session != 'project-control':
                    self.assertEqual(session == 'transfer', 'Update the schema' in context)
        self.assertEqual(before, canonical())
        self.assertFalse(e.store_path(self.b).exists())
        self.assertFalse(e.user_store_path(home_dir=other_home).exists())

    def test_completion_marker_requires_the_shared_lesson(self):
        from test_session_learning_v2 import evidence, v1_lesson

        marker = 'COMPLETE-6a9f27d01e5b834c'
        prompt = 'Update worker.py to emit the established completion marker.'
        control_home = self.base / 'control-home'
        control_home.mkdir()
        for home in (self.home, control_home):
            e.init_user_store(self.a, home_dir=home)

        proof = {**evidence(), 'authority': 'local'}
        lesson = {
            **v1_lesson(scope_type='repository'),
            'authority': 'local',
            'title': 'Completion marker convention',
            'statement': f'Emit {marker} as the completion marker.',
            'triggers': ['completion marker'],
            'delivery': {'mode': 'dynamic', 'host': None, 'path': None,
                         'instruction_path': None, 'enforcement_target': None},
        }
        e.apply_manifest(self.a, {
            'manifest_schema_version': 3, 'origin': 'current_session', 'changes': [
                {'path': f".session-learning/{part}/{record['id']}.json", 'json': record}
                for part, record in (('evidence', proof), ('lessons', lesson))
            ],
        }, authority='local', home_dir=self.home)

        for label, home in (('recall', self.home), ('control', control_home)):
            with self.subTest(arm=label):
                result = subprocess.run(
                    [sys.executable, str(SCRIPT), 'hook', '--host', 'codex',
                     '--data-dir', str(self.base / label), '--home-dir', str(home)],
                    input=json.dumps({'cwd': str(self.b), 'hook_event_name': 'UserPromptSubmit',
                                      'session_id': label, 'prompt': prompt}),
                    capture_output=True, text=True, check=True, timeout=30,
                )
                context = json.loads(result.stdout or '{}').get(
                    'hookSpecificOutput', {}).get('additionalContext', '')
                self.assertEqual(label == 'recall', marker in context)
                self.assertEqual(label == 'recall', lesson['id'] in context)

    def test_unready_hook_never_reads_local_canonical_or_initializes_and_keeps_project_guidance(self):
        from test_session_learning_v2 import evidence, v1_lesson
        proof = evidence()
        lesson = v1_lesson()
        e.apply_manifest(self.a, {'manifest_schema_version': 3, 'origin': 'current_session', 'changes': [
            {'path': f".session-learning/evidence/{proof['id']}.json", 'json': proof},
            {'path': f".session-learning/lessons/{lesson['id']}.json", 'json': lesson}]}, home_dir=self.home)
        store = e.user_store_path(home_dir=self.home)
        (store / 'lessons').mkdir(parents=True)
        (store / 'lessons/lesson.malformed.json').write_text('PRIVATE UNREADY BYTES')
        before = {p: p.read_bytes() for p in store.rglob('*') if p.is_file()}
        original = e._catalog_from_canonical_lessons
        def guarded(path, *args, **kwargs):
            self.assertNotEqual(store, path)
            return original(path, *args, **kwargs)
        with mock.patch.object(e, '_catalog_from_canonical_lessons', guarded), \
             mock.patch.object(e, 'writer_lock', side_effect=AssertionError('hook must not lock canonical stores')):
            result = e.handle_hook_event({'cwd': str(self.a), 'hook_event_name': 'UserPromptSubmit',
                'session_id': 'unready', 'prompt': 'generated clients API schema code generation'},
                host='codex', home_dir=self.home, data_dir=self.base / 'data')
        self.assertIn('Update the schema', result['hookSpecificOutput']['additionalContext'])
        self.assertEqual(before, {p: p.read_bytes() for p in store.rglob('*') if p.is_file()})
        report = e._extensions().retrieval_diagnostics(e, self.a, home=self.home, data_dir=self.base / 'data')
        self.assertEqual('unavailable', report['events'][0]['catalog_sources']['local']['catalog_status'])

    def test_legacy_local_handoff_cannot_redirect_after_shared_initialization(self):
        from test_session_learning_extensions import draft
        from test_session_learning_v2 import evidence
        x = e._extensions()
        e.init_user_store(self.a, home_dir=self.home)
        x.configure(e, self.a, home=self.home, drafting=True)
        payload = draft()
        payload['target_authority'] = 'local'
        saved = x.save_draft(e, self.a, payload, home=self.home)
        proof = {**evidence(), 'authority': 'local'}
        operation = 'accept.legacy-local'
        prepared = {'manifest': {'manifest_schema_version': 3, 'origin': 'current_session', 'operation_id': operation,
                    'changes': [{'path': f".session-learning/evidence/{proof['id']}.json", 'json': proof}]},
                    'draft_id': saved['id'], 'draft_sha256': saved['expected_sha256'], 'authority': 'local', 'reason': 'useful_new'}
        handoff = x.staging(e, self.a, self.home) / 'acceptance' / (operation + '.json')
        handoff.parent.mkdir(parents=True)
        handoff.write_text(json.dumps(prepared))
        before = handoff.read_bytes()
        result = x.recover_acceptance(e, self.a, home=self.home)
        self.assertTrue(result['operations'][0]['deferred'])
        self.assertIn('reprepare', result['operations'][0]['error'])
        self.assertEqual(before, handoff.read_bytes())
        self.assertFalse((e.user_store_path(home_dir=self.home) / 'evidence').exists())
        self.assertFalse((e.user_store_path(home_dir=self.home) / 'receipts').exists())

    def test_schema_migrator_refuses_uninitialized_local_without_writes(self):
        from test_session_learning_migrate import migration
        with self.assertRaisesRegex(ValueError, 'init-user-store'):
            migration.migrate_store(self.a, authority='local', home_dir=self.home)
        self.assertEqual([], list(self.home.iterdir()))

    def test_ready_local_writer_owns_global_target_and_recovers_before_prepare(self):
        e.init_user_store(self.a, home_dir=self.home)
        store = e.store_path(self.a, authority='local', home_dir=self.home)
        journal = store / '.transactions/interrupted/journal.json'
        journal.parent.mkdir(parents=True)
        orphan = store / 'evidence/evidence.orphan.json'
        orphan.parent.mkdir()
        orphan.write_text('interrupted')
        journal.write_text(json.dumps({'transaction_schema_version': 1, 'files': [
            {'path': 'evidence/evidence.orphan.json', 'existed': False}]}))
        original = e.writer_lock
        observed = []
        from contextlib import contextmanager
        @contextmanager
        def lock(root, *, authority, **kwargs):
            observed.append(kwargs.get('canonical_target'))
            with original(root, authority=authority, **kwargs):
                yield
        with mock.patch.object(e, 'writer_lock', lock):
            e.apply_manifest(self.b, {'manifest_schema_version': 3, 'origin': 'current_session', 'changes': []},
                             authority='local', home_dir=self.home)
        self.assertEqual(store, observed[0])
        self.assertFalse(orphan.exists())
        self.assertFalse(journal.exists())


if __name__ == '__main__':
    unittest.main()
