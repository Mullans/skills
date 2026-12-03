"""C1: explicit authority and private prepared jobs, not an apply coordinator.

Linux/POSIX process-interruption ordering only (kernel/filesystem remain alive).
No CLI, domain writes, readiness publication, history, or canonical recovery.
Quiescence is an explicit human assertion, not fencing of other writers. Path
checks do not promise protection against hostile concurrent ancestor renames.
"""
from __future__ import annotations

from contextlib import contextmanager
import hashlib
import json
import os
from pathlib import Path
import stat
from typing import NamedTuple

import session_learning_user_store_migrate as m
import session_learning_user_store_import as backend

# Caps reject, never truncate. Plan bytes retain the existing planner format.
PLAN_BYTES = m.COORDINATOR_PLAN_MAX_BYTES
AUTH_BYTES = 16 * 1024
JOB_BYTES = 1024 * 1024
READY_BYTES = m.engine.USER_STORE_READY_MAX_BYTES
MAX_DEPTH = 64
MAX_NODES = 100000
MAX_STRING = 4096
MAX_ITEMS = 4096
MAX_DOMAINS = m.COORDINATOR_MAX_DOMAINS
AUTH_FIELDS = {'schema_version', 'kind', 'approved_plan_file_sha256', 'job_id',
               'home', 'original_plan_path', 'actions', 'review_reference', 'quiescence_acknowledged',
               'retain_exact_copy_for_resume'}
JOB_FIELDS = {'schema_version', 'kind', 'job_id', 'approved_plan_file_sha256',
              'authorization_sha256', 'original_plan_path', 'home', 'domain_order',
              'initial_directory_bindings', 'initial_ready', 'phase', 'sequence',
              'domains', 'history', 'readiness', 'rollback'}
BINDING_FIELDS = {'path', 'existed', 'device', 'inode', 'parent_path',
                  'parent_device', 'parent_inode', 'scaffolding'}


def _sha(raw):
    return hashlib.sha256(raw).hexdigest()


def _path(value):
    if not isinstance(value, (str, Path)) or not str(value).strip() or len(str(value)) > MAX_STRING:
        raise ValueError('explicit bounded path required')
    path = m._absolute(value)
    for part in path.parents:
        if part.exists() and not part.is_dir():
            raise ValueError('non-directory path component')
    return path


def _bounded_json(raw, cap):
    if not isinstance(raw, bytes) or len(raw) > cap:
        raise ValueError('envelope exceeds byte cap')
    def pairs(items):
        result = {}
        for key, value in items:
            if key in result:
                raise ValueError('duplicate JSON key')
            result[key] = value
        return result
    def nonfinite(_):
        raise ValueError('nonfinite JSON value')
    try:
        value = json.loads(raw, object_pairs_hook=pairs, parse_constant=nonfinite)
    except (UnicodeError, json.JSONDecodeError, RecursionError) as exc:
        raise ValueError('invalid bounded JSON') from exc
    count = 0
    def visit(item, depth):
        nonlocal count
        count += 1
        if count > MAX_NODES or depth > MAX_DEPTH:
            raise ValueError('envelope complexity cap exceeded')
        if isinstance(item, str) and len(item) > MAX_STRING:
            raise ValueError('envelope string cap exceeded')
        if isinstance(item, (list, dict)):
            if len(item) > MAX_ITEMS:
                raise ValueError('envelope container cap exceeded')
            for child in (list(item.keys()) + list(item.values()) if isinstance(item, dict) else item):
                visit(child, depth + 1)
        elif item is not None and type(item) not in {str, bool, int, float}:
            raise ValueError('unsupported envelope value')
        if isinstance(item, float):
            # Reject finite-looking overflow (e.g. 1e999) as well as NaN.
            import math
            if not math.isfinite(item):
                raise ValueError('nonfinite JSON value')
    visit(value, 0)
    return value


def _read(path, cap, *, private=False):
    path = _path(path)
    descriptor = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(descriptor, 'rb') as stream:
        info = os.fstat(stream.fileno())
        if (not stat.S_ISREG(info.st_mode) or not info.st_mode & 0o444
                or info.st_nlink != 1):
            raise ValueError('unreadable, aliased or nonregular private input')
        if private and stat.S_IMODE(info.st_mode) != 0o600:
            raise ValueError('private file must be regular exclusive 0600')
        raw = stream.read(cap + 1)
        if len(raw) > cap:
            raise ValueError('bounded file exceeds protocol cap')
        return raw


def _identity(path):
    path = _path(path)
    info = path.stat(follow_symlinks=False)
    if not stat.S_ISDIR(info.st_mode):
        raise ValueError('directory identity required')
    return info.st_dev, info.st_ino


def _base(home):
    return home / '.agents/session-learning/migrations-v1'


def _job_id(approved, home):
    return m._hash(['session-learning-coordinator-v1', approved, str(home)])


def _authorization(raw, approved, home, job_id, action=None) -> dict:
    value = _bounded_json(raw, AUTH_BYTES)
    if isinstance(value, dict) and (value.get('schema_version') == 1
            or value.get('kind') == 'reviewed-multidomain-migration-v1'
            or 'original_plan_path' not in value):
        raise ValueError('obsolete authorization: regenerate and review explicit v2 assertion')
    m._shape(value, AUTH_FIELDS, 'authorization')
    if type(value['schema_version']) is not int or value['schema_version'] != 2 or value['kind'] != 'reviewed-multidomain-migration-v2':
        raise ValueError('unsupported authorization version or kind')
    backend._digest(value['approved_plan_file_sha256'])
    backend._digest(value['job_id'])
    if (value['approved_plan_file_sha256'] != approved or value['home'] != str(home)
            or value['job_id'] != job_id):
        raise ValueError('authorization identity mismatch')
    original = value['original_plan_path']
    if type(original) is not str or str(_path(original)) != original:
        raise ValueError('authorization original plan path must be a normalized absolute string')
    actions = value['actions']
    if (not isinstance(actions, list) or not actions
            or any(type(a) is not str or a not in {'apply', 'resume', 'rollback'} for a in actions)
            or len(actions) != len(set(actions))):
        raise ValueError('explicit unique authorization actions required')
    if action is not None and action not in actions:
        raise ValueError('requested action not explicitly authorized')
    if not isinstance(value['review_reference'], str) or not value['review_reference'].strip():
        raise ValueError('explicit human review reference required')
    if value['quiescence_acknowledged'] is not True:
        raise ValueError('explicit all-writer quiescence acknowledgement required')
    if type(value['retain_exact_copy_for_resume']) is not bool:
        raise ValueError('explicit retained-copy permission required')
    return value


def _overlap(a, b):
    return a == b or a in b.parents or b in a.parents


def _locations(plan, home, approved, original=None, authorization=None):
    """Confinement and role paths, independent from file-content validation."""
    base = _path(_base(home))
    _identity(home)
    source = _path(home / '.agents/learning/projects')
    roots = {name: _path(path) for name, path in plan['project_roots'].items()}
    origins = {name: _path(path) for name, path in plan['source_project_roots'].items()}
    stores = {name: _path(d['store']) for name, d in plan['destinations'].items()}
    source_stores = {name: _path(root / '.session-learning') for name, root in origins.items()}
    canonical = [*stores.values(), *source_stores.values()]
    for link in plan['historical_links']:
        if 'canonical_domain' in link:
            canonical.append(_path(link['canonical_domain']['store']))
    canonical = sorted(set(canonical))
    for protected in [source, *canonical, *roots.values(), *origins.values()]:
        if _overlap(base, protected):
            raise ValueError('private operational location overlaps source or publication root')
    for index, store in enumerate(canonical):
        if _overlap(store, source):
            raise ValueError('source and canonical stores overlap')
        for other in canonical[index + 1:]:
            if _overlap(store, other):
                raise ValueError('nested or aliased canonical stores')
        for name, root in roots.items():
            if store != stores[name] and _overlap(store, root):
                raise ValueError('canonical store overlaps another publication confinement')
    for index, root in enumerate(roots.values()):
        if _overlap(root, source) or any(_overlap(root, other) for other in list(roots.values())[index + 1:]):
            raise ValueError('overlapping publication roots or legacy sources')
    for input_path in [original, authorization]:
        if input_path is not None and any(_overlap(input_path, p) for p in [base, source, *canonical, *roots.values(), *origins.values()]):
            raise ValueError('authority input overlaps protected location')
    paths = {'home': home, 'operational': base, 'coordinator-lock': base, 'sources': source,
             'agents-parent': home / '.agents',
             'operational-parent': home / '.agents/session-learning',
             'learning-parent': home / '.agents/learning',
             'private-jobs': base / 'jobs',
             'private-job': base / 'jobs' / _job_id(approved, home)}
    for name, root in roots.items():
        paths['project:' + name] = root
    for name, root in origins.items():
        paths['source-checkout:' + name] = root
        paths['source-canonical:' + name] = source_stores[name]
        paths['source-canonical-lock:' + name] = root
    for name, store in stores.items():
        paths['canonical:' + name] = store
        paths['canonical-lock:' + name] = store if name == 'user' else roots[name]
    for index, store in enumerate(canonical):
        paths['retained-canonical:' + str(index)] = store
    # Physical alias check in addition to normalized path overlap. Duplicated
    # roles for the SAME path are intentional; different paths are not aliases.
    identities = {}
    for path in {home, *paths.values()}:
        if path.exists():
            identity = _identity(path)
            if identity in identities and identities[identity] != path:
                raise ValueError('physical directory alias')
            identities[identity] = path
    if len(paths) > MAX_ITEMS:
        raise ValueError('directory binding cap exceeded')
    return paths


def _plan_input(raw, approved, home):
    """Exact retained identity/shape only; no original-world validation."""
    if len(raw) > PLAN_BYTES or _sha(raw) != approved:
        raise ValueError('approved plan-file SHA256 mismatch or byte cap exceeded')
    plan = m._json(raw)
    m._plan_request(plan, home)
    m._hash(plan)
    if (not isinstance(plan['destinations'], dict) or 'user' not in plan['destinations']
            or not 1 <= len(plan['destinations']) <= MAX_DOMAINS
            or set(plan['destinations']) != {'user', *plan['project_roots']}):
        raise ValueError('destination count cap or identity mismatch')
    return plan


def _plan(raw, approved, home):
    # Public C1 retains the complete original-world identity/review gate.
    plan = _plan_input(raw, approved, home)
    try:
        result = m.validate_plan(plan, home_dir=home)
    except (KeyError, TypeError, AttributeError, RecursionError) as exc:
        raise ValueError('malformed reviewed plan') from exc
    if not result['complete']:
        raise ValueError('complete reviewed plan required')
    if not 1 <= len(plan['destinations']) <= MAX_DOMAINS:
        raise ValueError('destination count cap exceeded')
    return plan


def _bindings(paths):
    bindings = {}
    for role, path in sorted(paths.items()):
        if path.exists():
            device, inode = _identity(path)
            bindings[role] = dict(path=str(path), existed=True, device=device, inode=inode,
                                  parent_path=None, parent_device=None, parent_inode=None, scaffolding=[])
        else:
            parent = path.parent
            while not parent.exists():
                parent = parent.parent
            device, inode = _identity(parent)
            scaffold = list(reversed([str(p) for p in (path, *path.parents) if p != parent and parent in p.parents]))
            bindings[role] = dict(path=str(path), existed=False, device=None, inode=None,
                                  parent_path=str(parent), parent_device=device, parent_inode=inode,
                                  scaffolding=scaffold)
    return bindings


def _binding_claims(bindings, paths):
    """Closed retained binding shape, independent of today's filesystem."""
    m._shape(bindings, set(paths), 'directory bindings')
    for role, value in bindings.items():
        m._shape(value, BINDING_FIELDS, 'directory binding')
        if value['path'] != str(paths[role]) or type(value['existed']) is not bool:
            raise ValueError('directory binding path mismatch')
        for field in ('device', 'inode', 'parent_device', 'parent_inode'):
            if value[field] is not None and (type(value[field]) is not int or value[field] < 0):
                raise ValueError('invalid directory identity number')
        if value['existed']:
            if (value['parent_path'] is not None or value['parent_device'] is not None
                    or value['parent_inode'] is not None or value['scaffolding'] != []
                    or value['device'] is None or value['inode'] is None):
                raise ValueError('invalid existing directory binding')
        else:
            if value['device'] is not None or value['inode'] is not None:
                raise ValueError('invalid absent directory binding')
            parent = _path(value['parent_path'])
            path = paths[role]
            if (str(parent) != value['parent_path'] or parent not in path.parents
                    or value['parent_device'] is None or value['parent_inode'] is None
                    or value['scaffolding'] != list(reversed([str(p) for p in (path, *path.parents)
                        if p != parent and parent in p.parents]))):
                raise ValueError('invalid absent directory scaffolding')


def _check_bindings(bindings, paths):
    _binding_claims(bindings, paths)
    for role, value in bindings.items():
        if value['existed']:
            if _identity(paths[role]) != (value['device'], value['inode']):
                raise ValueError('directory identity changed')
        else:
            # Current C1 has no canonical scaffolding. Any appearance is drift.
            if value != _bindings({role: paths[role]})[role]:
                raise ValueError('absent directory or parent identity changed')


def _check_transition_bindings(bindings, paths, plan, completed):
    """Pin every existing C1 role; newly observed prefix inodes are NOT owned.

    C2 must have just proven the logical prefix. Only originally absent exact
    store scaffolds for completed writing domains may now appear. No journal,
    lock-FD identity or created-inode ownership is inferred from these bytes.
    """
    _binding_claims(bindings, paths)
    allowed = set()
    for name in completed:
        domain = plan['destinations'][name]
        writing = any(t['destination'] == name for r in plan['records'] for t in r['review']['targets'])
        if writing and domain['inventory'] == [dict(path='.', kind='absent')]:
            allowed.update(bindings['canonical:' + name]['scaffolding'])
    observed = set()
    for role, path in paths.items():
        value = bindings[role]
        if value['existed']:
            _check_bindings({role: value}, {role: path})
            continue
        parent = _path(value['parent_path'])
        if _identity(parent) != (value['parent_device'], value['parent_inode']):
            raise ValueError('absent directory or parent identity changed')
        for name in value['scaffolding']:
            item = _path(name)
            if item.exists():
                _identity(item)
                if name not in allowed:
                    raise ValueError('unproven absent directory appeared')
                observed.add(name)
    return sorted(observed)


def _ready(home) -> tuple[dict, bytes | None]:
    path = home / '.agents/learning/user/ready.json'
    _path(path)
    if not path.exists():
        return dict(existed=False, raw_sha256=None, raw_blob=None), None
    raw = _read(path, READY_BYTES)
    value = _bounded_json(raw, READY_BYTES)
    if value != m.engine.USER_STORE_READY or type(value.get('schema_version')) is not int:
        raise ValueError('invalid or pending initial readiness')
    digest = _sha(raw)
    return dict(existed=True, raw_sha256=digest, raw_blob='blobs/' + digest), raw


def _job(approved, auth_sha, home, original, plan, bindings, ready) -> dict:
    order = ['user', *sorted(set(plan['destinations']) - {'user'})]
    return dict(schema_version=1, kind='multidomain-job-v1', job_id=_job_id(approved, home),
                approved_plan_file_sha256=approved, authorization_sha256=auth_sha,
                original_plan_path=str(original), home=str(home), domain_order=order,
                initial_directory_bindings=bindings, initial_ready=ready, phase='prepared', sequence=0,
                domains={name: dict(state='pending', prepared_sha256=None, committed_sha256=None,
                    inverse_prepared_sha256=None, inverse_committed_sha256=None) for name in order},
                history=dict(generation=None, contexts_sha256=None, state='absent'),
                readiness=dict(created_by_job=False, expected_before_sha256=ready['raw_sha256'],
                    expected_after_sha256=None, state='unchanged'),
                rollback=dict(requested=False, domain_order=list(reversed(order)), intent_sha256=None,
                    state='not-requested'))


def _fsync_directory(path):
    descriptor = os.open(_path(path), os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        os.fsync(descriptor)
    finally:
        os.close(descriptor)


def _mkdirs(path):
    path = _path(path)
    if path.exists():
        _identity(path)
        return
    _mkdirs(path.parent)
    try:
        path.mkdir(mode=0o700)
    except FileExistsError:
        _identity(path)
    else:
        _fsync_directory(path)
        _fsync_directory(path.parent)


def _exclusive(path, raw):
    descriptor = os.open(_path(path), os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    with os.fdopen(descriptor, 'wb') as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())
    _fsync_directory(path.parent)


def _layout(base, job=None, ready=None):
    """Only C1 files exist; partial preparation is a refusal, never a reset."""
    def directory(path, allowed=None):
        _identity(path)
        if stat.S_IMODE(path.stat().st_mode) != 0o700:
            raise ValueError('private directory permissions must be 0700')
        children = list(path.iterdir())
        if len(children) > MAX_ITEMS:
            raise ValueError('private directory entry cap exceeded')
        if allowed is not None and {p.name for p in children} != set(allowed):
            raise ValueError('unexpected or incomplete private layout')
        return children
    if not base.exists():
        return
    directory(base, ['jobs'] if (base / 'jobs').exists() else [])
    jobs = base / 'jobs'
    if jobs.exists():
        for child in directory(jobs):
            backend._digest(child.name)
            directory(child)
    if job is None or not job.exists():
        return
    allowed = {'approved-plan.json', 'authorization.json', 'job.json'}
    if ready is not None and ready['existed']:
        allowed.add('blobs')
    directory(job, allowed)
    files = [job / name for name in allowed - {'blobs'}]
    if 'blobs' in allowed and ready is not None:
        directory(job / 'blobs', [ready['raw_sha256']])
        files.append(job / ready['raw_blob'])
    for path in files:
        info = _path(path).lstat()
        if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or stat.S_IMODE(info.st_mode) != 0o600:
            raise ValueError('private file must be regular exclusive 0600')


@contextmanager
def _ownership(base):
    """Lock the stable actual private base inode, never a global user store."""
    import fcntl
    descriptor = os.open(_path(base), os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        try:
            fcntl.flock(descriptor, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as exc:
            raise TimeoutError('coordinator private ownership is busy') from exc
        if (os.fstat(descriptor).st_dev, os.fstat(descriptor).st_ino) != _identity(base):
            raise ValueError('private lock directory identity changed')
        yield
    finally:
        os.close(descriptor)


def prepare_job(*, plan_file, approved_plan_file_sha256, authorization_file, home_dir):
    """Prepare a private C1 job. No apply/resume/rollback or canonical writes.

    Authorization input is a bounded JSON FILE; exact validated bytes are retained.
    A partial private I/O failure is left in place and refused on retry. Complete
    exact prepared retries validate everything and do not rewrite any file.
    """
    approved = backend._digest(approved_plan_file_sha256)  # Before any lookup.
    home = _path(home_dir)
    original, authpath = _path(plan_file), _path(authorization_file)
    raw, authraw = _read(original, PLAN_BYTES), _read(authpath, AUTH_BYTES)
    job_id = _job_id(approved, home)
    authorization = _authorization(authraw, approved, home, job_id, 'apply')
    if str(original) != authorization['original_plan_path']:
        raise ValueError('plan input differs from authorized original plan path')
    ready, readyraw = _ready(home)
    plan = _plan(raw, approved, home)
    paths = _locations(plan, home, approved, original, authpath)
    # The absent-path representation is conservative (at least as large as
    # its post-mkdir binding). Reject unrepresentable jobs before side effects.
    preflight_bindings = _bindings(paths)
    provisional = _job(approved, _sha(authraw), home, original, plan, preflight_bindings, ready)
    _bounded_json(m.engine._json_bytes(provisional), JOB_BYTES)
    base = _base(home)
    _layout(base)
    # All request/authority/content/location checks precede creation and locking.
    _mkdirs(base)
    with _ownership(base):
        for role, binding in preflight_bindings.items():
            if binding['existed'] and _identity(paths[role]) != (binding['device'], binding['inode']):
                raise ValueError('preflight directory identity changed')
        plan = _plan(raw, approved, home)
        paths = _locations(plan, home, approved, original, authpath)
        if _read(original, PLAN_BYTES) != raw or _read(authpath, AUTH_BYTES) != authraw or _ready(home)[0] != ready:
            raise ValueError('preparation input changed')
        jobpath = base / 'jobs' / job_id
        if jobpath.exists():
            result = inspect_job(home_dir=home, job_id=job_id)
            if (_read(jobpath / 'authorization.json', AUTH_BYTES) != authraw
                    or result['job']['original_plan_path'] != str(original)):
                raise ValueError('existing private authority differs')
            return result
        _layout(base)
        _mkdirs(jobpath)
        bindings = _bindings(paths)
        value = _job(approved, _sha(authraw), home, original, plan, bindings, ready)
        jobraw = m.engine._json_bytes(value)
        _bounded_json(jobraw, JOB_BYTES)
        _exclusive(jobpath / 'approved-plan.json', raw)
        _exclusive(jobpath / 'authorization.json', authraw)
        if readyraw is not None:
            _mkdirs(jobpath / 'blobs')
            _exclusive(jobpath / ready['raw_blob'], readyraw)
        temporary = jobpath / '.job.json.preparing'
        _exclusive(temporary, jobraw)
        os.rename(temporary, jobpath / 'job.json')
        _fsync_directory(jobpath)
        return inspect_job(home_dir=home, job_id=job_id)


def _read_prepared_inputs(*, home_dir, job_id):
    """Closed C1 envelope/layout and immutable bytes, not world validation.

    No progress phases or extra files are accepted. Binding claims are retained
    as input; the public reader or fresh C2/physical adapter checks their world.
    """
    backend._digest(job_id)
    home = _path(home_dir)
    base = _base(home)
    jobpath = base / 'jobs' / job_id
    jobraw = _read(jobpath / 'job.json', JOB_BYTES, private=True)
    value = _bounded_json(jobraw, JOB_BYTES)
    m._shape(value, JOB_FIELDS, 'job')
    if type(value['schema_version']) is not int or value['schema_version'] != 1 or value['kind'] != 'multidomain-job-v1':
        raise ValueError('unsupported job version or kind')
    approved = backend._digest(value['approved_plan_file_sha256'])
    authsha = backend._digest(value['authorization_sha256'])
    if value['job_id'] != job_id or value['home'] != str(home) or job_id != _job_id(approved, home):
        raise ValueError('job identity mismatch')
    authraw = _read(jobpath / 'authorization.json', AUTH_BYTES, private=True)
    if _sha(authraw) != authsha:
        raise ValueError('stored authorization SHA256 mismatch')
    authorization = _authorization(authraw, approved, home, job_id, 'apply')
    if value['original_plan_path'] != authorization['original_plan_path']:
        raise ValueError('job original plan path differs from authorization')
    rawplan = _read(jobpath / 'approved-plan.json', PLAN_BYTES, private=True)
    plan = _plan_input(rawplan, approved, home)
    original = _path(authorization['original_plan_path'])
    paths = _locations(plan, home, approved, original)
    _binding_claims(value['initial_directory_bindings'], paths)
    ready, raw = _ready(home)
    _layout(base, jobpath, ready)
    if raw is not None and _read(jobpath / ready['raw_blob'], READY_BYTES, private=True) != raw:
        raise ValueError('initial readiness blob differs')
    expected = _job(approved, authsha, home, original, plan, value['initial_directory_bindings'], ready)
    # Exact typed JSON comparison avoids bool == int and closed nested map gaps.
    if m._hash(value) != m._hash(expected):
        raise ValueError('invalid or progressed C1 job envelope')
    return jobraw, rawplan, authraw


def inspect_job(*, home_dir, job_id) -> dict:
    """Read-only, fully checked prepared C1 observation; grants no authority."""
    jobraw, rawplan, _ = _read_prepared_inputs(home_dir=home_dir, job_id=job_id)
    home = _path(home_dir)
    value = _bounded_json(jobraw, JOB_BYTES)
    approved = value['approved_plan_file_sha256']
    plan = _plan(rawplan, approved, home)
    paths = _locations(plan, home, approved, _path(value['original_plan_path']))
    _check_bindings(value['initial_directory_bindings'], paths)
    return dict(job_file=str(_base(home) / 'jobs' / job_id / 'job.json'), job=value)


class _AuthorityInputs(NamedTuple):
    """Immutable locator/identity observation; constructing it grants nothing."""
    original_raw: bytes
    approved_plan_file_sha256: str
    home: str
    job_id: str
    authorization_file: str
    action: str
    original_plan_path: str
    original_plan_status: str
    authorization_raw: bytes
    job_raw: bytes
    authorization: str = 'not-granted'


def _revalidate_job_authority(*, home_dir, job_id, approved_plan_file_sha256,
                              authorization_file, action):
    """Recheck external/private authority INPUTS, not current world or consent.

    The supplied assertion must match the exact immutable stored assertion.
    Original-file drift is returned privately, never emitted to stdout/stderr.
    Retained bytes never acquire consent from validation or the job identifier.
    """
    approved = backend._digest(approved_plan_file_sha256)
    backend._digest(job_id)
    if type(action) is not str or action not in {'apply', 'resume', 'rollback'}:
        raise ValueError('explicit known authority action required')
    home = _path(home_dir)
    if job_id != _job_id(approved, home):
        raise ValueError('external job identity mismatch')
    authpath = _path(authorization_file)
    if _overlap(authpath, _base(home)):
        raise ValueError('external assertion cannot be replaced by private job state')
    authraw = _read(authpath, AUTH_BYTES)
    authorization = _authorization(authraw, approved, home, job_id, action)
    jobraw, rawplan, retained_auth = _read_prepared_inputs(home_dir=home, job_id=job_id)
    value = _bounded_json(jobraw, JOB_BYTES)
    if value['approved_plan_file_sha256'] != approved:
        raise ValueError('external approved plan identity mismatch')
    plan = _plan_input(rawplan, approved, home)
    original = _path(authorization['original_plan_path'])
    _locations(plan, home, approved, original, authpath)
    if (_sha(authraw) != value['authorization_sha256']
            or authraw != retained_auth):
        raise ValueError('external authorization differs from immutable assertion')
    try:
        status = 'exact' if _read(original, PLAN_BYTES) == rawplan else 'changed'
    except FileNotFoundError:
        status = 'missing'
    if status != 'exact' and (action != 'resume' or not authorization['retain_exact_copy_for_resume']):
        raise ValueError('exact original plan required by explicit authority')
    return _AuthorityInputs(rawplan, approved, str(home), job_id, str(authpath), action,
                            str(original), status, authraw, jobraw)


def revalidate_authority(*, home_dir, job_id, approved_plan_file_sha256,
                         authorization_file, action):
    """Public prepared-only C1 authority observation; never executes an action."""
    inputs = _revalidate_job_authority(home_dir=home_dir, job_id=job_id,
        approved_plan_file_sha256=approved_plan_file_sha256,
        authorization_file=authorization_file, action=action)
    result = inspect_job(home_dir=home_dir, job_id=job_id)
    return dict(inspection=result, original_plan_status=inputs.original_plan_status)
