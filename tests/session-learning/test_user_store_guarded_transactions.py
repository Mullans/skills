"""C4 core primitives only; launcher isolates HOME before importing this file."""
import importlib.util
import json
import os
from pathlib import Path
import stat
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

SCRIPT = (Path(__file__).resolve().parents[2] / 'plugins/mullans-productivity/skills/'
          'session-learning/scripts/session_learning.py')
SPEC = importlib.util.spec_from_file_location('c4_guarded_engine', SCRIPT)
assert SPEC is not None and SPEC.loader is not None
e = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(e)
ID = '0123456789abcdef0123456789abcdef'
OTHER = 'f' * 32


def snapshot(root):
    """All fixture entries, including empty dirs and links; never follow links."""
    result = []
    def visit(path):
        info = path.lstat()
        name = path.relative_to(root).as_posix()
        if stat.S_ISLNK(info.st_mode):
            result.append((name, 'link', os.readlink(path)))
        elif stat.S_ISDIR(info.st_mode):
            result.append((name, 'dir', None))
            for child in sorted(path.iterdir()):
                visit(child)
        else:
            result.append((name, 'file', path.read_bytes()))
    visit(root)
    return tuple(result)


class GuardedTransactions(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='c4-core-', dir=os.environ['TMPDIR'])
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        self.root = self.base / 'root'
        self.root.mkdir()
        self.store = self.root / '.session-learning'
        self.target = self.root / 'a'
        self.target.write_bytes(b'old')

    def guarded(self, changes=None, callback=lambda active: [], **kwargs):
        self.assertTrue(callable(getattr(e, '_apply_guarded_file_transaction', None)),
                        'missing C4 private guarded transaction API')
        return e._apply_guarded_file_transaction(
            self.root, {self.target: b'new'} if changes is None else changes,
            transaction_id=kwargs.pop('transaction_id', ID), active_validator=callback,
            transaction_store=kwargs.pop('transaction_store', self.store), **kwargs)

    def pending(self, name=OTHER, store=None):
        directory = (store or self.store) / '.transactions' / name
        directory.mkdir(parents=True)
        (directory / '0000.bak').write_bytes(b'original')
        (directory / 'journal.json').write_bytes(e._json_bytes({
            'transaction_schema_version': 1, 'files': [{
                'path': 'a', 'existed': True, 'backup': '0000.bak',
                'original_sha256': e._sha256_bytes(b'original'),
                'replacement_sha256': e._sha256_bytes(b'old')}]}))
        return directory

    def test_private_api_exists(self):
        self.assertTrue(callable(getattr(e, '_apply_guarded_file_transaction', None)),
                        'missing C4 private guarded transaction API')

    def test_foreign_entries_refuse_before_recovery_normalization_or_writes(self):
        self.assertTrue(callable(getattr(e, '_apply_guarded_file_transaction', None)),
                        'missing C4 private guarded transaction API')
        for kind in ('valid', 'malformed', 'journal-less', 'file', 'symlink', 'equal-id'):
            with self.subTest(kind=kind):
                directory = self.pending(ID if kind == 'equal-id' else OTHER)
                if kind == 'malformed':
                    (directory / 'journal.json').write_bytes(b'{bad')
                elif kind == 'journal-less':
                    (directory / 'journal.json').unlink()
                elif kind in ('file', 'symlink'):
                    import shutil
                    shutil.rmtree(directory)
                    if kind == 'file':
                        directory.write_bytes(b'foreign')
                    else:
                        directory.symlink_to(self.target)
                before = snapshot(self.base)
                with (mock.patch.object(e, 'recover_transactions', side_effect=AssertionError('recovery')),
                      mock.patch.object(e, '_within_root', side_effect=AssertionError('normalization')),
                      mock.patch.object(e, '_atomic_write_bytes', side_effect=AssertionError('write'))):
                    with self.assertRaises((ValueError, OSError)):
                        self.guarded()
                self.assertEqual(snapshot(self.base), before)
                import shutil
                shutil.rmtree(self.store)

    def test_ordinary_entry_still_recovers_valid_pending_before_noop(self):
        self.pending()
        self.assertEqual(e.apply_file_transaction(self.root, {}, transaction_store=self.store), [])
        self.assertEqual(self.target.read_bytes(), b'original')
        self.assertFalse((self.store / '.transactions').exists())

    def test_invalid_id_and_callback_reject_before_path_lookup(self):
        self.assertTrue(callable(getattr(e, '_apply_guarded_file_transaction', None)),
                        'missing C4 private guarded transaction API')
        class NoPath:
            def __fspath__(self):
                raise AssertionError('path lookup before protocol validation')
        invalid = (None, True, 1, b'a' * 32, 'A' * 32, 'a' * 31, 'a' * 33,
                   '../' + 'a' * 29, 'a' * 31 + '\x00', 'a' * 31 + '\n', '')
        before = snapshot(self.base)
        for value in invalid:
            with self.subTest(value=repr(value)), self.assertRaises((TypeError, ValueError)):
                e._apply_guarded_file_transaction(NoPath(), {}, transaction_id=value,
                                                 active_validator=lambda active: [])
        for callback in (None, [], False, 'validator'):
            with self.subTest(callback=callback), self.assertRaises((TypeError, ValueError)):
                e._apply_guarded_file_transaction(NoPath(), {}, transaction_id=ID,
                                                 active_validator=callback)
        self.assertEqual(snapshot(self.base), before)

    def test_actual_active_metadata_sorted_effective_writes_and_cleanup(self):
        same = self.root / 'same'
        same.write_bytes(b'same')
        deleted = self.root / 'delete'
        deleted.write_bytes(b'delete me')
        new = self.root / 'z'
        old_identity = (self.target.stat().st_dev, self.target.stat().st_ino)
        callbacks = []
        changes = {new: b'created', same: b'same', deleted: None, self.target: b'new',
                   self.root / 'absent': None}
        effective = tuple(sorted(((self.target, b'new'), (deleted, None), (new, b'created'))))
        def validate(active):
            callbacks.append(active)
            self.assertEqual(active.transaction_id, ID)
            self.assertEqual((active.root, active.transaction_store, active.transaction_dir),
                             (self.root, self.store, self.store / '.transactions' / ID))
            self.assertTrue(active.transaction_dir.is_dir())
            self.assertEqual(active.journal_raw, (active.transaction_dir / 'journal.json').read_bytes())
            self.assertEqual(active.changes, effective)
            self.assertEqual(active.target_identities[0], (self.target, old_identity))
            self.assertEqual(active.target_identities[-1], (new, None))
            journal = json.loads(active.journal_raw)
            self.assertEqual(journal['transaction_schema_version'], 1)
            self.assertEqual([item['path'] for item in journal['files']], ['a', 'delete', 'z'])
            self.assertEqual([item['backup'] for item in journal['files']], ['0000.bak', '0001.bak', None])
            self.assertEqual((active.transaction_dir / '0000.bak').read_bytes(), b'old')
            self.assertEqual((active.transaction_dir / '0001.bak').read_bytes(), b'delete me')
            for entry, original, replacement in zip(journal['files'], (b'old', b'delete me', None),
                                                     (b'new', None, b'created')):
                self.assertEqual(entry['original_sha256'], e._sha256_bytes(original) if original is not None else None)
                self.assertEqual(entry['replacement_sha256'], e._sha256_bytes(replacement) if replacement is not None else None)
            self.assertEqual(self.target.read_bytes(), b'new')
            self.assertFalse(deleted.exists())
            self.assertEqual(new.read_bytes(), b'created')
            with self.assertRaises(AttributeError):
                active.transaction_id = OTHER
            with self.assertRaises(TypeError):
                active.changes[0] = (new, b'fake')
            return []
        with mock.patch.object(e, 'recover_transactions', side_effect=AssertionError('recovery')):
            self.assertEqual(self.guarded(changes, validate), [path for path, _ in effective])
        self.assertEqual(len(callbacks), 1)
        self.assertFalse((self.store / '.transactions').exists())
        self.assertEqual(same.read_bytes(), b'same')

    def test_callback_refusal_or_exception_restores_outputs(self):
        for raises in (False, True):
            with self.subTest(raises=raises):
                new = self.root / 'new'
                deleted = self.root / 'delete'
                deleted.write_bytes(b'delete')
                def validate(active):
                    self.assertTrue((active.transaction_dir / 'journal.json').exists())
                    if raises:
                        raise RuntimeError('active refusal')
                    return ['active refusal']
                with self.assertRaisesRegex((ValueError, RuntimeError), 'active refusal'):
                    self.guarded({self.target: b'new', new: b'new', deleted: None}, validate)
                self.assertEqual(self.target.read_bytes(), b'old')
                self.assertEqual(deleted.read_bytes(), b'delete')
                self.assertFalse(new.exists())
                self.assertFalse((self.store / '.transactions').exists())

    def test_foreign_inserted_during_active_callback_is_never_cleaned_or_recovered(self):
        for separate in (False, True):
            with self.subTest(separate=separate):
                foreign_store = self.root / 'other-store' if separate else self.store
                foreign = []
                def validate(active):
                    directory = self.pending(store=foreign_store)
                    foreign.append((directory, snapshot(directory)))
                    return ['foreign insertion refused']
                with mock.patch.object(e, 'recover_transactions', side_effect=AssertionError('recovery')):
                    with self.assertRaisesRegex(ValueError, 'foreign insertion refused'):
                        self.guarded(callback=validate)
                self.assertEqual(self.target.read_bytes(), b'old')
                self.assertFalse((self.store / '.transactions' / ID).exists())
                directory, before = foreign[0]
                self.assertEqual(snapshot(directory), before)
                import shutil
                shutil.rmtree(foreign_store)

    def test_rollback_failure_retains_own_real_journal(self):
        write = e._atomic_write_bytes
        def fail_restore(target, content):
            if target == self.target and content == b'old':
                raise OSError('fixture rollback failure')
            return write(target, content)
        with mock.patch.object(e, '_atomic_write_bytes', side_effect=fail_restore):
            with self.assertRaisesRegex(OSError, 'rollback incomplete; recovery journal retained'):
                self.guarded(callback=lambda active: ['reject'])
        directory = self.store / '.transactions' / ID
        self.assertTrue((directory / 'journal.json').is_file())
        self.assertEqual((directory / '0000.bak').read_bytes(), b'old')
        before = snapshot(self.base)
        with self.assertRaises(ValueError):
            self.guarded()
        self.assertEqual(snapshot(self.base), before)

    def test_noop_no_payload_never_allocates_or_calls_back_but_still_refuses_foreign(self):
        callback = mock.Mock(side_effect=AssertionError('noop callback'))
        for changes in ({}, {self.target: b'old', self.root / 'missing': None}):
            before = snapshot(self.base)
            self.assertEqual(self.guarded(changes, callback), [])
            self.assertEqual(snapshot(self.base), before)
        (self.store / '.transactions').mkdir(parents=True)
        before = snapshot(self.base)
        self.assertEqual(self.guarded({}, callback), [])
        self.assertEqual(snapshot(self.base), before)
        self.pending()
        before = snapshot(self.base)
        with self.assertRaises(ValueError):
            self.guarded({}, callback)
        self.assertEqual(snapshot(self.base), before)
        callback.assert_not_called()

    def test_guarded_store_escape_and_symlink_components_are_readonly_refusals(self):
        outside = self.base / 'outside'
        outside.mkdir()
        for location in (outside, self.root / 'link', self.root / 'file-store'):
            if location.name == 'link':
                location.symlink_to(outside, target_is_directory=True)
            elif location.name == 'file-store':
                location.write_bytes(b'file')
            before = snapshot(self.base)
            with self.subTest(location=location), self.assertRaises((ValueError, OSError)):
                self.guarded(transaction_store=location)
            self.assertEqual(snapshot(self.base), before)
        self.store.mkdir()
        for kind in ('symlink', 'file'):
            tr = self.store / '.transactions'
            if kind == 'symlink':
                tr.symlink_to(outside, target_is_directory=True)
            else:
                tr.write_bytes(b'file')
            before = snapshot(self.base)
            with self.subTest(kind=kind), self.assertRaises((ValueError, OSError)):
                self.guarded()
            self.assertEqual(snapshot(self.base), before)
            tr.unlink()

    def test_guarded_root_and_ancestor_links_refuse_without_following(self):
        self.assertTrue(callable(getattr(e, '_apply_guarded_file_transaction', None)),
                        'missing C4 private guarded transaction API')
        alias = self.base / 'alias'
        alias.symlink_to(self.root, target_is_directory=True)
        for root in (alias, alias / 'nested', self.base / 'missing'):
            before = snapshot(self.base)
            with self.subTest(root=root), self.assertRaises((ValueError, OSError)):
                e._apply_guarded_file_transaction(root, {}, transaction_id=ID,
                                                 active_validator=lambda active: [], transaction_store=root)
            self.assertEqual(snapshot(self.base), before)

    def test_invalid_effective_requests_do_not_allocate_metadata(self):
        for changes in ({self.target: 'not bytes'}, {self.base / 'escape': b'bad'}):
            before = snapshot(self.base)
            with self.subTest(changes=changes), self.assertRaises((ValueError, TypeError)):
                self.guarded(changes)
            self.assertEqual(snapshot(self.base), before)

    def test_guarded_invalid_target_types_links_and_metadata_overlap_are_readonly(self):
        directory = self.root / 'directory'
        directory.mkdir()
        link = self.root / 'target-link'
        link.symlink_to(self.target)
        for target in (directory, link, link / 'child',
                       self.store / '.transactions' / ID / 'journal.json'):
            before = snapshot(self.base)
            with self.subTest(target=target), self.assertRaises((ValueError, OSError)):
                self.guarded({target: b'bad'})
            self.assertEqual(snapshot(self.base), before)

    def test_exclusive_id_creation_does_not_adopt_late_foreign_directory(self):
        real_mkdir = Path.mkdir
        directory = self.store / '.transactions' / ID
        foreign = []
        def mkdir(path, *args, **kwargs):
            if path == directory and not foreign:
                real_mkdir(path, parents=True)
                (path / 'foreign').write_bytes(b'untouched')
                foreign.append(snapshot(path))
            return real_mkdir(path, *args, **kwargs)
        with mock.patch.object(Path, 'mkdir', mkdir):
            with self.assertRaises(FileExistsError):
                self.guarded()
        self.assertEqual(snapshot(directory), foreign[0])
        self.assertEqual(self.target.read_bytes(), b'old')

    def test_user_store_equal_root_and_legacy_zeroarg_validator(self):
        seen = []
        def legacy():
            seen.append(self.target.read_bytes())
            self.assertTrue((self.root / '.transactions').is_dir())
            return []
        self.assertEqual(e.apply_file_transaction(self.root, {self.target: b'legacy'},
                         validator=legacy, transaction_store=self.root), [self.target])
        self.assertEqual(seen, [b'legacy'])
        self.assertEqual(self.guarded(transaction_store=self.root), [self.target])
        self.assertFalse((self.root / '.transactions').exists())


@unittest.skipIf(os.name == 'nt', 'directory-FD checking is explicitly unsupported on Windows')
class CheckedWriterLocks(unittest.TestCase):
    root: Path
    base: Path
    setUp = GuardedTransactions.setUp

    def checked(self, root=None, identity=None, **kwargs):
        self.assertTrue(callable(getattr(e, '_checked_writer_lock', None)),
                        'missing C4 private checked writer lock API')
        info = self.root.stat()
        return e._checked_writer_lock(self.root if root is None else root,
            expected_identity=(info.st_dev, info.st_ino) if identity is None else identity,
            **kwargs)

    def test_actual_locked_fd_identity_and_public_yield_none(self):
        import fcntl
        real_open, real_fstat, real_flock = os.open, os.fstat, fcntl.flock
        opened, inspected, locked = [], [], []
        def opening(*args, **kwargs):
            fd = real_open(*args, **kwargs)
            opened.append(fd)
            return fd
        def inspecting(fd):
            inspected.append(fd)
            return real_fstat(fd)
        def locking(fd, operation):
            if operation == fcntl.LOCK_EX | fcntl.LOCK_NB:
                locked.append(fd)
            return real_flock(fd, operation)
        with (mock.patch.object(e.os, 'open', side_effect=opening),
              mock.patch.object(e.os, 'fstat', side_effect=inspecting),
              mock.patch.object(fcntl, 'flock', side_effect=locking)):
            with self.checked() as binding:
                info = self.root.stat()
                self.assertEqual(binding.root, self.root)
                self.assertEqual(binding.identity, (info.st_dev, info.st_ino))
                with self.assertRaises(AttributeError):
                    binding.identity = (0, 0)
        self.assertEqual(len(opened), 1)
        self.assertEqual(locked, opened)
        self.assertEqual(inspected, opened)
        with self.assertRaises(OSError):
            real_fstat(opened[0])
        with e.writer_lock(self.root, authority='project') as ordinary:
            self.assertIsNone(ordinary)

    def test_strict_expected_identity_before_lookup(self):
        self.assertTrue(callable(getattr(e, '_checked_writer_lock', None)),
                        'missing C4 private checked writer lock API')
        class NoPath:
            def __fspath__(self):
                raise AssertionError('lookup before identity validation')
        for bad in (None, (), (1,), (1, 2, 3), [1, 2], (True, 2), (1, False),
                    (-1, 2), (1, -1), ('1', 2), (1.0, 2)):
            with self.subTest(bad=bad), self.assertRaises((ValueError, TypeError)):
                with e._checked_writer_lock(NoPath(), expected_identity=bad):
                    self.fail('yielded malformed binding')

    def test_absent_symlink_wrong_identity_no_writes_and_release(self):
        link = self.base / 'link'
        link.symlink_to(self.root, target_is_directory=True)
        for root, identity in ((self.base / 'missing', (0, 0)), (link, (0, 0)),
                               (self.root, (0, 0))):
            before = snapshot(self.base)
            with self.subTest(root=root), self.assertRaises((ValueError, OSError)):
                with self.checked(root, identity):
                    self.fail('yielded wrong root')
            self.assertEqual(snapshot(self.base), before)
            with self.checked(timeout_seconds=0):
                pass

    def test_real_first_locked_fd_detects_replacement_before_yield(self):
        real_fstat = os.fstat
        old = self.base / 'old-root'
        seen = []
        def replace_during_inspection(fd):
            info = real_fstat(fd)
            seen.append(fd)
            self.root.rename(old)
            self.root.mkdir()
            return info
        before_identity = (self.root.stat().st_dev, self.root.stat().st_ino)
        with mock.patch.object(e.os, 'fstat', side_effect=replace_during_inspection):
            with self.assertRaises((ValueError, OSError)):
                with self.checked(identity=before_identity):
                    self.fail('yielded replaced root')
        self.assertEqual(len(seen), 1)
        with self.assertRaises(OSError):
            real_fstat(seen[0])
        with self.checked(old, before_identity, timeout_seconds=0):
            pass

    def test_busy_timeout_and_exception_release_owned_bounded_subprocess(self):
        code = ('import fcntl,os,sys; fd=os.open(sys.argv[1],os.O_RDONLY); '
                'fcntl.flock(fd,fcntl.LOCK_EX); print("locked",flush=True); '
                'sys.stdin.readline(); os.close(fd)')
        process = subprocess.Popen([sys.executable, '-c', code, str(self.root)],
                                   stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
        try:
            import selectors
            with selectors.DefaultSelector() as selector:
                selector.register(process.stdout, selectors.EVENT_READ)
                self.assertTrue(selector.select(timeout=5), 'owned lock child did not start')
                self.assertEqual(process.stdout.readline().strip(), 'locked')
            with self.assertRaises(TimeoutError):
                with self.checked(timeout_seconds=0.02):
                    self.fail('acquired busy lock')
            process.communicate('\n', timeout=5)
            self.assertEqual(process.returncode, 0)
        finally:
            if process.poll() is None:
                process.kill()
                process.communicate(timeout=5)
            process.stdin.close()
            process.stdout.close()
        with self.assertRaisesRegex(RuntimeError, 'body failure'):
            with self.checked(timeout_seconds=0):
                raise RuntimeError('body failure')
        with self.checked(timeout_seconds=0):
            pass

    def test_checked_windows_strategy_is_explicitly_unsupported(self):
        self.assertTrue(callable(getattr(e, '_checked_writer_lock', None)),
                        'missing C4 private checked writer lock API')
        before = snapshot(self.base)
        with mock.patch.object(e.os, 'name', 'nt'):
            with self.assertRaisesRegex(OSError, 'unsupported'):
                with e._checked_writer_lock(self.root, expected_identity=(0, 0)):
                    self.fail('Windows fabricated directory-FD proof')
        self.assertEqual(snapshot(self.base), before)
