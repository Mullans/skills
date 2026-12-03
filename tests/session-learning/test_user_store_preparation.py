"""C3a derivation only: explicit fixture homes, no transition authority."""
import copy
import hashlib
from pathlib import Path
import unittest
from unittest import mock

import test_user_store_import as fixtures
import session_learning_user_store_import as backend

m, e = fixtures.m, fixtures.e


class PreparationTests(unittest.TestCase):
    base: Path
    home: Path
    project: Path
    sources: Path
    store: Path
    planfile: Path
    sha: str
    inactive_project_lesson = fixtures.DomainImportTests.inactive_project_lesson
    setUp = fixtures.DomainImportTests.setUp
    seed = fixtures.DomainImportTests.seed
    plan = fixtures.DomainImportTests.plan
    save = fixtures.DomainImportTests.save
    snapshot = fixtures.DomainImportTests.snapshot
    apply = fixtures.DomainImportTests.apply

    def capture(self, plan, destination) -> dict:
        domain = plan['destinations'][destination]
        return dict(schema_version=1, destination=destination, store=domain['store'],
                    files=[dict(path=name, raw=raw) for name, raw in
                           m._tree(Path(domain['store']))[1].items()],
                    context=[dict(path=name, raw=(Path(domain['root']) / name).read_bytes()
                                  if digest is not None else None)
                             for name, digest in domain['context_surfaces']])

    def prepare(self, plan, destination, baseline):
        self.assertTrue(callable(getattr(backend, '_prepare_domain', None)),
                        'C3a closed-baseline deterministic preparation seam missing')
        return backend._prepare_domain(plan, self.sha, destination, baseline=baseline)

    def no_reads(self):
        # No resolve/stat/read fallbacks, including missing/empty overlays.
        from contextlib import ExitStack
        stack = ExitStack()
        for name in ('read_bytes', 'read_text', 'exists', 'is_symlink', 'resolve',
                     'stat', 'lstat', 'open', 'iterdir'):
            stack.enter_context(mock.patch.object(Path, name,
                side_effect=AssertionError('closed preparation sampled filesystem: ' + name)))
        stack.enter_context(mock.patch.object(m, '_read', side_effect=AssertionError('live read')))
        stack.enter_context(mock.patch.object(e, '_load_records', side_effect=AssertionError('live load')))
        return stack

    def test_closed_preparation_matches_real_publication_and_ignores_later_disk(self):
        self.seed()
        (self.project / 'AGENTS.md').write_bytes('Original préfix\r\n'.encode())
        plan = self.plan('project', preseed_pointer=False)
        baseline = self.capture(plan, 'project')
        original_plan = copy.deepcopy(plan)
        source = m._tree(self.sources)[0]
        before = self.snapshot()
        with self.no_reads():
            prepared = self.prepare(plan, 'project', baseline)
        self.assertEqual(before, self.snapshot())
        self.assertEqual(original_plan, plan)
        result = self.apply('project')
        self.assertEqual('committed', result['status'])
        for path, raw in prepared['changes'].items():
            self.assertEqual(raw, path.read_bytes() if path.exists() else None)
        actual, _ = m._destination(self.project, self.project / '.session-learning')
        self.assertEqual(prepared['inventory'], {row['path']: row for row in actual['inventory']})
        self.assertEqual(prepared['context_surfaces'], actual['context_surfaces'])
        self.assertEqual(prepared['marker']['import_id'], result['import_id'])
        self.assertEqual(source, m._tree(self.sources)[0])
        # Original absence, not the now-present canonical targets, is authoritative
        # for derivation only. C2 must separately reject unauthorized fresh drift.
        (self.project / 'AGENTS.md').write_bytes(b'Later unrelated context')
        (self.project / '.session-learning/index.md').write_bytes(b'Later derived edit')
        before = self.snapshot()
        with self.no_reads():
            again = self.prepare(plan, 'project', baseline)
        self.assertEqual(prepared, again)
        self.assertEqual(before, self.snapshot())


    def test_explicit_none_is_not_live_acquisition(self):
        self.seed()
        plan = self.plan()
        with self.assertRaisesRegex(ValueError, 'baseline'):
            self.prepare(plan, 'user', None)

    def test_closed_envelopes_refuse_missing_extra_hash_type_and_path(self):
        self.inactive_project_lesson('candidate.retained')
        self.seed()
        plan = self.plan('project', preseed_pointer=False)
        baseline = self.capture(plan, 'project')
        variants = [({}, 'baseline'), ([], 'baseline'), (True, 'baseline')]
        def altered(field, value, message):
            variants.append(({**copy.deepcopy(baseline), field: value}, message))
        altered('schema_version', True, 'version')
        altered('schema_version', 2, 'version')
        altered('destination', 'user', 'domain mismatch')
        altered('store', str(self.store), 'domain mismatch')
        altered('files', [], 'incomplete baseline files')
        altered('context', [], 'incomplete baseline context')
        altered('files', {}, 'invalid baseline files')
        altered('context', {}, 'invalid baseline context')
        altered('unknown', True, 'baseline')
        for field in ('files', 'context'):
            rows = copy.deepcopy(baseline[field])
            altered(field, rows + [rows[0]], 'duplicate')
            altered(field, rows + [dict(path='unapproved.txt', raw=b'fake')], 'extra')
            for path in ('../escape', '/absolute', 'a//b', 'a/./b', 'a\\b', '', [], True):
                altered(field, [dict(path=path, raw=b'fake')], 'relative path')
            for raw in (True, bytearray(b'bytes'), 'bytes', 42, float('nan')):
                edited = copy.deepcopy(rows); edited[0]['raw'] = raw
                altered(field, edited, 'hash or absence mismatch')
            edited = copy.deepcopy(rows); edited[0]['raw'] = b'different bytes'
            altered(field, edited, 'hash or absence mismatch')
            altered(field, [{'path': rows[0]['path']}], 'preimage')
        before = self.snapshot()
        for bad, message in variants:
            with self.subTest(bad=bad), self.no_reads():
                with self.assertRaisesRegex(ValueError, message):
                    self.prepare(plan, 'project', bad)
        self.assertEqual(before, self.snapshot())

    def test_empty_domains_and_explicit_missing_derived_use_only_original_view(self):
        # Every domain pins standard context absence, even a zero-record domain.
        for derived in (False, True):
            if derived:
                self.store.mkdir(parents=True, exist_ok=True)
                (self.store / 'index.md').write_bytes(b'Original orphan index')
                (self.store / 'retrieval.json').write_bytes(b'Original orphan catalog')
            plan = self.plan()
            baseline = self.capture(plan, 'user')
            before = self.snapshot()
            with self.no_reads():
                prepared = self.prepare(plan, 'user', baseline)
            self.assertEqual(before, self.snapshot())
            for name in ('index.md', 'retrieval.json'):
                path = self.store / name
                self.assertEqual(derived, path in prepared['changes'])
                if derived: self.assertIsNone(prepared['changes'][path])
            # Current unrelated files cannot turn the absent original into a load.
            self.store.mkdir(parents=True, exist_ok=True)
            (self.store / 'index.md').write_bytes(b'New live index')
            with self.no_reads():
                self.assertEqual(prepared, self.prepare(plan, 'user', baseline))

    def test_live_no_lesson_orphan_index_keeps_existing_public_refusal(self):
        self.store.mkdir(parents=True)
        (self.store / 'index.md').write_bytes(b'Original orphan index')
        plan = self.plan()
        self.assertTrue(m.validate_plan(plan, home_dir=self.home)['complete'])
        before = self.snapshot()
        with self.assertRaisesRegex(ValueError, 'index exists without lesson records'):
            self.apply()
        self.assertEqual(before, self.snapshot())

    def test_original_retained_content_and_inactive_projection_share_closed_view(self):
        candidate = self.inactive_project_lesson('candidate.retained')
        self.seed()
        plan = self.plan('project', preseed_pointer=False)
        baseline = self.capture(plan, 'project')
        with self.no_reads():
            expected = self.prepare(plan, 'project', baseline)
        retained_path = self.project / '.session-learning/lessons' / (candidate['id'] + '.json')
        self.assertNotIn(retained_path, expected['changes'])
        retained_path.write_bytes(b'{malformed live record')
        (self.project / 'CLAUDE.md').write_bytes(b'session-learning:candidate.retained')
        before = self.snapshot()
        with self.no_reads():
            self.assertEqual(expected, self.prepare(plan, 'project', baseline))
        self.assertEqual(before, self.snapshot())
        # A genuine original inactive collision still fails after its current file
        # is removed; no live disk fallback can waive the original projection.
        bad = copy.deepcopy(plan)
        candidate['id'] = 'index'
        for row in baseline['files']:
            if row['path'].startswith('lessons/'):
                row.update(path='lessons/index.json', raw=e._json_bytes(candidate))
        domain = bad['destinations']['project']
        for entry in domain['inventory']:
            if entry['path'].startswith('lessons/'):
                entry.update(path='lessons/index.json', sha256=hashlib.sha256(e._json_bytes(candidate)).hexdigest())
        domain['revision'] = m._hash(domain['inventory'])
        with self.no_reads(), self.assertRaisesRegex(ValueError, 'inactive lesson remains projected'):
            self.prepare(bad, 'project', baseline)

    def test_baseline_target_collision_is_not_hidden_by_current_absence(self):
        self.seed()
        initial = self.plan()
        # Publish with the real existing transaction, then construct a new pinned
        # baseline. Its original collision remains even after the live target goes.
        self.apply()
        plan = self.plan()
        baseline = self.capture(plan, 'user')
        target = next(row for row in plan['records'] if row['source']['type'] == 'lesson')
        path = self.store / 'lessons' / (target['source']['id'] + '.json')
        path.unlink()
        with self.no_reads(), self.assertRaisesRegex(ValueError, 'existing canonical target'):
            self.prepare(plan, 'user', baseline)
        # Explicit exact duplicates retain original bytes, never rewrite or sum.
        for row in plan['records']:
            row['review']['disposition'] = 'duplicate'
        with self.no_reads():
            prepared = self.prepare(plan, 'user', baseline)
        self.assertFalse(any(p.parent.name in m.CANONICAL for p in prepared['changes']))
        self.assertEqual(initial['records'][0]['record']['usage'] if 'usage' in initial['records'][0]['record'] else None,
                         plan['records'][0]['record'].get('usage'))
        bad = copy.deepcopy(plan)
        lesson = next(row for row in bad['records'] if row['source']['type'] == 'lesson')
        lesson['record']['statement'] += ' Different original source'
        with self.no_reads(), self.assertRaisesRegex(ValueError, 'exact original retained content'):
            self.prepare(bad, 'user', baseline)

    def test_graph_compatibility_and_pinned_surface_requirements_remain_binding(self):
        self.seed()
        plan = self.plan('project', preseed_pointer=False)
        baseline = self.capture(plan, 'project')
        lesson = next(i for i, row in enumerate(plan['records']) if row['source']['type'] == 'lesson')
        for field, value, message in [
            ('version', '99.0.0', 'outside installed major'),
            ('provenance', [{'evidence_id': 'evidence.missing', 'signal': 'correction'}], 'missing evidence'),
            ('delivery', dict(mode='dynamic', host=None, path=None, instruction_path='never-pinned.md', enforcement_target=None), 'closed snapshot'),
        ]:
            bad = copy.deepcopy(plan)
            bad['records'][lesson]['review']['targets'][0]['payload'][field] = value
            with self.subTest(field=field), self.no_reads(), self.assertRaisesRegex(ValueError, message):
                self.prepare(bad, 'project', baseline)
        for approved in (False, 1, 'true', None):
            bad = copy.deepcopy(plan)
            bad['records'][lesson]['review']['targets'][0]['publish_approved'] = approved
            with self.no_reads(), self.assertRaisesRegex(ValueError, 'approved preparation target'):
                self.prepare(bad, 'project', baseline)
        bad = copy.deepcopy(plan)
        bad['records'][lesson]['review']['targets'][0]['payload']['usage']['confirmations'] = float('nan')
        with self.no_reads(), self.assertRaisesRegex(ValueError, 'JSON'):
            self.prepare(bad, 'project', baseline)

    def test_payload_bool_schema_cannot_become_valid_derivation(self):
        self.seed()
        plan = self.plan('project', preseed_pointer=False)
        baseline = self.capture(plan, 'project')
        case = next(row for row in plan['records'] if row['source']['type'] == 'case')
        case['review']['targets'][0]['payload']['schema_version'] = True
        with self.no_reads(), self.assertRaisesRegex(ValueError, 'schema version'):
            self.prepare(plan, 'project', baseline)

    def test_original_plan_version_and_fields_are_closed(self):
        self.seed()
        plan = self.plan()
        baseline = self.capture(plan, 'user')
        for version in (True, 5, 7, None):
            bad = {**plan, 'plan_schema_version': version}
            with self.no_reads(), self.assertRaisesRegex(ValueError, 'plan version'):
                self.prepare(bad, 'user', baseline)
        with self.no_reads(), self.assertRaisesRegex(ValueError, 'plan'):
            self.prepare({**plan, 'unknown': True}, 'user', baseline)

    def test_closed_core_missing_files_do_not_inherit_partial_overlay_semantics(self):
        self.store.mkdir(parents=True)
        (self.store / 'index.md').write_bytes(b'Live index must not be sampled')
        with self.no_reads():
            with self.assertRaisesRegex(ValueError, 'incomplete closed'):
                e._validate_store_snapshot(self.home, store=self.store, authority='local',
                    home_dir=self.home, _preloaded=([], [], [], [], [], []),
                    _closed_files=e._ClosedSnapshotFiles({}))
            with self.assertRaisesRegex(ValueError, 'complete preloaded'):
                e._validate_store_snapshot(self.home, store=self.store, authority='local',
                    home_dir=self.home, _closed_files=e._ClosedSnapshotFiles({}))

    def test_closed_projection_modes_and_explicit_absence_never_fall_back(self):
        label, identifier = 'closed projection', 'lesson.closed'
        marker = ('session-learning:' + identifier).encode()
        for mode, kind, relative, host in [
            ('static', 'guardrail', 'AGENTS.md', 'codex'),
            ('workflow', 'workflow', '.agents/skills/closed/SKILL.md', 'codex'),
            ('automation', 'invariant', 'scripts/enforce.py', None),
        ]:
            delivery = dict(mode=mode, host=host, path=relative if mode != 'automation' else None,
                            instruction_path=None, enforcement_target=relative if mode == 'automation' else None)
            content = b'---\nname: closed\ndescription: closed\n---\n' + marker
            paths = {self.project / 'AGENTS.md': None, self.project / 'CLAUDE.md': None,
                     self.project / relative: content}
            view = e._ClosedSnapshotFiles(paths)
            with self.subTest(mode=mode), self.no_reads():
                self.assertEqual([], e._validate_delivery(self.project, delivery, 'active', kind,
                    identifier, label, _closed_files=view))
                with self.assertRaisesRegex(ValueError, 'incomplete closed'):
                    e._validate_delivery(self.project, delivery, 'active', kind,
                        identifier, label, _closed_files=e._ClosedSnapshotFiles({}))
                paths[self.project / relative] = None
                issues = e._validate_delivery(self.project, delivery, 'active', kind,
                    identifier, label, _closed_files=e._ClosedSnapshotFiles(paths))
                self.assertTrue(any('missing' in issue for issue in issues), issues)
        # A fully provided empty instruction file must not see a live marker.
        (self.project / 'AGENTS.md').write_bytes(marker)
        with self.no_reads():
            self.assertEqual([], e._validate_delivery(self.project,
                dict(mode='none', host=None, path=None, instruction_path=None, enforcement_target=None),
                'candidate', 'guardrail', identifier, label,
                _closed_files=e._ClosedSnapshotFiles({self.project / 'AGENTS.md': b'',
                                                      self.project / 'CLAUDE.md': None})))

    def repin_file(self, plan, baseline, destination, name, raw):
        # Synthetic original-plan pins: exercise the intended semantic boundary,
        # not a stale hash that masks a missing cap/schema/layout check.
        domain = plan['destinations'][destination]
        for entry in domain['inventory']:
            if entry['path'] == name:
                entry['sha256'] = hashlib.sha256(raw).hexdigest()
                break
        else:
            domain['inventory'].append(dict(path=name, kind='file', sha256=hashlib.sha256(raw).hexdigest()))
        domain['revision'] = m._hash(domain['inventory'])
        baseline['files'] = [row for row in baseline['files'] if row['path'] != name]
        baseline['files'].append(dict(path=name, raw=raw))

    def test_original_metadata_caps_and_exact_ready_protocol(self):
        self.store.mkdir(parents=True)
        (self.store / 'ready.json').write_bytes(e._json_bytes(e.USER_STORE_READY))
        plan = self.plan()
        baseline = self.capture(plan, 'user')
        raw = e._json_bytes(e.USER_STORE_READY)
        at_cap = raw + b' ' * (e.USER_STORE_READY_MAX_BYTES - len(raw))
        self.repin_file(plan, baseline, 'user', 'ready.json', at_cap)
        with self.no_reads():
            self.prepare(plan, 'user', baseline)
        for raw, message in [(at_cap + b' ', 'protocol cap'),
                             (b'{"schema_version":true,"kind":"ready"}', 'invalid baseline readiness')]:
            bad, view = copy.deepcopy(plan), copy.deepcopy(baseline)
            self.repin_file(bad, view, 'user', 'ready.json', raw)
            with self.no_reads(), self.assertRaisesRegex(ValueError, message):
                self.prepare(bad, 'user', view)
        for name, raw, message in [
            ('retrieval.json', b' ' * (e.MAX_RETRIEVAL_BYTES + 1), 'catalog exceeds protocol cap'),
            ('config.json', b'{}', 'configuration cap or domain'),
            ('ready.json', b'{"schema_version":NaN}', 'nonfinite'),
        ]:
            bad, view = copy.deepcopy(plan), copy.deepcopy(baseline)
            self.repin_file(bad, view, 'user', name, raw)
            with self.no_reads(), self.assertRaisesRegex(ValueError, message):
                self.prepare(bad, 'user', view)

    def test_live_acquisition_is_pinned_and_nofollow_but_does_not_write(self):
        self.seed()
        plan = self.plan('project')
        before = self.snapshot()
        self.assertEqual(self.capture(plan, 'project'), backend._capture_baseline(plan, 'project'))
        self.assertEqual(before, self.snapshot())
        pointer = self.project / 'AGENTS.md'
        pointer.write_bytes(b'New bytes after original pin')
        before = self.snapshot()
        with self.assertRaisesRegex(ValueError, 'preimage hash'):
            backend._prepare_domain(plan, self.sha, 'project')
        self.assertEqual(before, self.snapshot())
        pointer.unlink()
        pointer.symlink_to(self.planfile)
        with self.assertRaisesRegex(ValueError, 'symlink'):
            backend._prepare_domain(plan, self.sha, 'project')

    def test_first_publication_explicit_absence_and_other_standard_name(self):
        self.seed()
        plan = self.plan('project', preseed_pointer=False)
        lesson = next(row for row in plan['records'] if row['source']['type'] == 'lesson')
        lesson['review']['targets'][0]['payload']['delivery']['instruction_path'] = 'CLAUDE.md'
        self.save(plan)
        baseline = self.capture(plan, 'project')
        with self.no_reads():
            prepared = self.prepare(plan, 'project', baseline)
        self.apply('project')
        for path, raw in prepared['changes'].items():
            self.assertEqual(raw, path.read_bytes())
        self.assertFalse((self.project / 'AGENTS.md').exists())
        actual, _ = m._destination(self.project, self.project / '.session-learning')
        self.assertEqual(prepared['context_surfaces'], actual['context_surfaces'])
        with self.no_reads():
            self.assertEqual(prepared, self.prepare(plan, 'project', baseline))

    def test_verified_input_maps_are_not_reused_after_caller_mutation(self):
        self.seed()
        plan = self.plan('project', preseed_pointer=False)
        baseline = self.capture(plan, 'project')
        with self.no_reads():
            expected = self.prepare(plan, 'project', baseline)
        derive = e._derived_changes
        def mutate_after_validation(*args, **kwargs):
            baseline['context'].clear()
            baseline['files'].append(dict(path='fake', raw=b'fake'))
            plan['records'].clear()
            return derive(*args, **kwargs)
        with self.no_reads(), mock.patch.object(e, '_derived_changes', side_effect=mutate_after_validation):
            actual = self.prepare(plan, 'project', baseline)
        self.assertEqual(expected, actual)
        files = {self.project / 'AGENTS.md': b'Original'}
        view = e._ClosedSnapshotFiles(files)
        files.clear()
        self.assertEqual(b'Original', view.read(self.project / 'AGENTS.md'))
        with self.assertRaisesRegex(ValueError, 'incomplete closed'):
            view.read(self.project / 'missing')

    def test_repinned_original_topology_refuses_at_structural_boundary(self):
        self.inactive_project_lesson('candidate.retained')
        self.seed()
        plan = self.plan('project', preseed_pointer=False)
        baseline = self.capture(plan, 'project')
        mutations = [
            (lambda rows: rows.__setitem__(0, dict(path='.', kind='file', sha256='0' * 64)), 'baseline root'),
            (lambda rows: rows.remove(next(row for row in rows if row['path'] == 'lessons')), 'directory inventory'),
            (lambda rows: rows.append(copy.deepcopy(rows[0])), 'duplicate baseline inventory'),
            (lambda rows: rows.append(dict(path='lessons/nested', kind='directory')), 'unsupported baseline directory'),
        ]
        before = self.snapshot()
        for mutate, message in mutations:
            bad = copy.deepcopy(plan)
            domain = bad['destinations']['project']
            mutate(domain['inventory'])
            domain['revision'] = m._hash(domain['inventory'])
            with self.subTest(message=message), self.no_reads(), self.assertRaisesRegex(ValueError, message):
                self.prepare(bad, 'project', baseline)
        self.assertEqual(before, self.snapshot())


if __name__ == '__main__':
    unittest.main()
