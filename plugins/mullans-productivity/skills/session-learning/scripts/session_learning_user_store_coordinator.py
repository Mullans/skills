"""Explicit private store coordination and history/readiness finalization.

Old C1/finite/prepared inspectors retain their exact per-job phase contracts.
Dedicated finalization readers derive closed stage/copy/control/world
expectations; they do not grant ownership. The owning controller supports
initially-ready stores and initially-unready readiness publication. No public
CLI, rollback expansion, or successor-history maintenance is provided.
Linux/POSIX process-interruption ordering only (kernel/filesystem remain alive).
Quiescence is an explicit human assertion, not fencing of other writers. Path
checks do not promise protection against hostile concurrent ancestor renames.
"""
from __future__ import annotations

from contextlib import contextmanager
import hashlib
import json
import os
import re
from pathlib import Path
import stat
import time
from typing import NamedTuple, Callable, Any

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
MAX_PROJECT_PREARM_BLOBS = MAX_ITEMS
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


def _closed_json(raw, cap):
    """Shared duplicate/nonfinite rejection, without envelope-only string caps."""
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
    # json.loads can turn an overflowing exponent into infinity as well.
    def finite(item):
        if isinstance(item, float):
            import math
            if not math.isfinite(item):
                raise ValueError('nonfinite JSON value')
        elif isinstance(item, dict):
            for child in item.values():
                finite(child)
        elif isinstance(item, list):
            for child in item:
                finite(child)
    try:
        finite(value)
    except RecursionError as exc:
        raise ValueError('invalid JSON depth') from exc
    return value


def _bounded_json(raw, cap):
    value = _closed_json(raw, cap)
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


def _read_checked(path, cap, *, private=False):
    """Return bytes and metadata from the same nofollow checked descriptor."""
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
        return raw, info


def _read(path, cap, *, private=False):
    return _read_checked(path, cap, private=private)[0]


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
    value = _authorization_claims(raw, approved, home, job_id, action)
    _path(value['original_plan_path'])  # Preserve the old physical path safety gate.
    return value


def _authorization_claims(raw, approved, home, job_id, action=None):
    """Assertion representation only; never supplies or implies action consent."""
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
    if type(original) is not str or str(_lexical_path(original)) != original:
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


class _LocationClaims(dict):
    """Pure paths with historical source inode claims, not live authority."""
    def __init__(self, paths, source_pins):
        super().__init__(paths)
        self.source_pins = source_pins


def _historical_location_claims(plan, home):
    """Separate exact legacy incoming provenance from publication inputs.

    This is a structural codec over the bound plan, NOT fresh producer proof.
    Raw originals/hashes and full producer schemas are independently re-derived
    by M on acquisition; normalized records are never serialized as raw input.
    """
    canonical, pins = set(), {}
    source = home / '.agents/learning/projects'
    inventory = {row['path']: row for row in plan['source_inventory']}
    if len(inventory) != len(plan['source_inventory']):
        raise ValueError('duplicate source inventory path')

    def require(condition):
        if not condition:
            raise ValueError('invalid legacy incoming source provenance')

    def endpoint(path, digest):
        require(type(digest) is str and re.fullmatch(r'[0-9a-f]{64}', digest) is not None)
        require(inventory.get(path) == dict(path=path, kind='file', sha256=digest))

    def directories(rows: list[dict], expected: set[str], store: Path):
        require(type(rows) is list and len(rows) == len(expected))
        require([row['path'] for row in rows] == sorted(expected))
        for row in rows:
            require(set(row) == {'path', 'device', 'inode'})
            require(all(type(row[k]) is int and row[k] >= 0 for k in ('device', 'inode')))
            path = store if row['path'] == '.' else store / row['path']
            require(inventory.get(path.relative_to(source).as_posix()) ==
                    dict(path=path.relative_to(source).as_posix(), kind='directory'))
            pair = row['device'], row['inode']
            require(path not in pins or pins[path] == pair)
            pins[path] = pair

    for link in plan['historical_links']:
        if 'canonical_domain' not in link:
            require(link.get('family') != 'legacy-local-incoming-v1')
            continue
        domain = link['canonical_domain']
        require(isinstance(domain, dict) and type(domain.get('store')) is str)
        store = _lexical_path(domain['store'])
        candidate = (link.get('family') == 'legacy-local-incoming-v1'
                     or link.get('association') == 'incoming-private-v1'
                     or _overlap(store, source))
        if not candidate:
            canonical.add(store)
            continue
        try:
            require(type(link['link_schema_version']) is int and link['link_schema_version'] == 5)
            require(link['family'] == 'legacy-local-incoming-v1'
                    and link['association'] == 'incoming-private-v1'
                    and link['acceptance_state'] == 'committed-unfinalized')
            require(set(link) == {'link_schema_version', 'draft', 'receipt_identity', 'receipt_binding',
                    'result_sources', 'reference_sources', 'handoff', 'review', 'acceptance_state',
                    'input_revision', 'family', 'association', 'canonical_domain',
                    'canonical_directories', 'staging_binding'})
            draft_binding, handoff = link['draft'], link['handoff']
            require(set(draft_binding) == {'partition', 'id', 'path', 'sha256', 'original'})
            partition = draft_binding['partition']
            require(type(partition) is str and re.fullmatch(r'[0-9a-f]{16}', partition) is not None)
            require(domain == dict(authority='local', store=str(source / partition), canonical_binding=None))
            require(store == source / partition)
            draft = draft_binding['original']
            require(draft_binding['id'] == draft['id'] and draft['target_authority'] == 'local'
                    and draft['accepted'] is None and draft['review_reason'] is None
                    and draft['disposition'] == 'pending')
            require(draft_binding['path'] == partition + '/staging/drafts/' + draft['id'] + '.json')
            endpoint(draft_binding['path'], draft_binding['sha256'])
            revision = m.engine.canonical_record_sha256(draft)
            require(link['input_revision'] == dict(protocol='producer-json-record-v1', sha256=revision))
            operation = 'accept.' + _sha((draft['id'] + revision).encode())[:24]
            require(set(handoff) == {'path', 'sha256', 'protocol', 'original'})
            require(handoff['path'] == partition + '/staging/acceptance/' + operation + '.json')
            endpoint(handoff['path'], handoff['sha256'])
            prepared = handoff['original']
            require(set(prepared) == {'manifest', 'draft_id', 'draft_sha256', 'authority', 'reason'})
            require(prepared['draft_id'] == draft['id'] and prepared['draft_sha256'] == revision
                    and prepared['authority'] == 'local'
                    and prepared['reason'] in ('useful_new', 'useful_refinement', 'confirmation'))
            manifest = prepared['manifest']
            require(manifest['operation_id'] == operation and manifest['origin'] == 'current_session'
                    and type(manifest['manifest_schema_version']) is int
                    and manifest['manifest_schema_version'] == 3)
            fingerprint = m._hash({k: v for k, v in manifest.items() if k != 'operation_id'})
            identity = dict(partition=partition, operation_id=operation, manifest_fingerprint=fingerprint)
            require(link['receipt_identity'] == identity)
            receipt = link['receipt_binding']
            require(set(receipt) == {'path', 'sha256'}
                    and receipt['path'] == partition + '/receipts/' + operation + '.json')
            endpoint(receipt['path'], receipt['sha256'])
            receipts = [r for r in plan['receipts'] if r['identity'] == identity]
            require(len(receipts) == 1)
            archived = receipts[0]
            require(archived['path'] == receipt['path'] and archived['sha256'] == receipt['sha256'])
            require(archived['original']['operation_id'] == operation
                    and archived['original']['manifest_fingerprint'] == fingerprint)
            results, references = {}, []
            for change in manifest['changes']:
                require(set(change) in ({'path', 'json'}, {'path', 'lesson_patch'}))
                match = re.fullmatch(r'\.session-learning/(lessons|evidence|cases)/([a-z0-9][a-z0-9._-]*)\.json', change['path'])
                if match is None:
                    raise ValueError('invalid legacy incoming source provenance')
                folder, identifier = match.groups()
                require(identifier not in results)
                results[identifier] = m.CANONICAL[folder]
                if 'json' in change:
                    require(change['json']['id'] == identifier)
                else:
                    require(folder == 'lessons')
                    patch = change['lesson_patch']
                    require(set(patch) == {'expected_sha256', 'intent', 'operations'}
                            and patch['intent'] == 'confirm' and len(patch['operations']) == 1)
                    append = patch['operations'][0]
                    require(set(append) == {'op', 'value'} and append['op'] == 'append_provenance'
                            and set(append['value']) == {'evidence_id', 'signal'})
                    if append['value'] not in references:
                        references.append(append['value'])
            require(sorted(results) == sorted(archived['original']['resulting_ids']))
            require(handoff['protocol'] == 'legacy-unfinalized-' +
                    ('confirmation-v1' if references else 'creation-v1'))
            require(len(link['result_sources']) == len(results))
            require({s['id']: s['type'] for s in link['result_sources']} == results)
            require({s['id'] for s in link['reference_sources']} == {r['evidence_id'] for r in references}
                    and len(link['reference_sources']) == len({r['evidence_id'] for r in references}))
            canonical_paths = ['receipts/' + operation + '.json']
            for binding in link['result_sources'] + link['reference_sources']:
                require(set(binding) == {'partition', 'type', 'id', 'sha256'}
                        and binding['partition'] == partition and binding['type'] in m.CANONICAL.values())
                folder = next(k for k, v in m.CANONICAL.items() if v == binding['type'])
                relative = folder + '/' + binding['id'] + '.json'
                endpoint(partition + '/' + relative, binding['sha256'])
                records = [r for r in plan['records'] if r['source'] == binding]
                require(len(records) == 1 and records[0]['path'] == partition + '/' + relative)
                for reference in references:
                    if reference['evidence_id'] == binding['id']:
                        require(binding['type'] == 'evidence'
                                and records[0]['record']['signal'] == reference['signal'])
                canonical_paths.append(relative)
            canonical_dirs = {'.', *[str(Path(p).parent) for p in canonical_paths]}
            directories(link['canonical_directories'], canonical_dirs, store)
            staging = link['staging_binding']
            require(set(staging) == {'root', 'directory_identities'} and staging['root'] == str(store))
            directories(staging['directory_identities'],
                        {'.', 'staging', 'staging/acceptance', 'staging/drafts'}, store)
        except (KeyError, TypeError, AttributeError, StopIteration) as exc:
            raise ValueError('invalid legacy incoming source provenance') from exc
    return canonical, pins


def _locations(plan, home, approved, original=None, authorization=None):
    """Original physical path checks, over the same closed lexical role map."""
    paths = _location_claims(plan, home, approved, original, authorization)
    _identity(home)
    for path in {*paths.values(), *[p for p in (original, authorization) if p is not None]}:
        _path(path)
    for path, expected in paths.source_pins.items():
        if _identity(path) != expected:
            raise ValueError('historical source directory identity changed')
    if paths.source_pins:
        # M has already inventoried/derived the producer. Reuse that inventory,
        # not another tree scan, for C1's nofollow/single-link descriptors before
        # private preparation effects. Never serialize normalized source rows.
        source = home / '.agents/learning/projects'
        partitions = {path.relative_to(source).parts[0] for path in paths.source_pins}
        for row in plan['source_inventory']:
            if row['kind'] == 'file' and row['path'].split('/')[0] in partitions:
                if _sha(_read(source / row['path'], PLAN_BYTES)) != row['sha256']:
                    raise ValueError('physical historical source bytes changed')
        for path, expected in paths.source_pins.items():
            if _identity(path) != expected:
                raise ValueError('historical source directory identity changed')
    identities = {}
    for path in {home, *paths.values()}:
        if path.exists():
            identity = _identity(path)
            if identity in identities and identities[identity] != path:
                raise ValueError('physical directory alias')
            identities[identity] = path
    return paths


def _location_claims(plan, home, approved, original=None, authorization=None):
    """One confinement/role derivation, without filesystem acquisition."""
    base = _lexical_path(_base(home))
    source = _lexical_path(home / '.agents/learning/projects')
    roots = {name: _lexical_path(path) for name, path in plan['project_roots'].items()}
    origins = {name: _lexical_path(path) for name, path in plan['source_project_roots'].items()}
    stores = {name: _lexical_path(d['store']) for name, d in plan['destinations'].items()}
    source_stores = {name: _lexical_path(root / '.session-learning') for name, root in origins.items()}
    canonical = [*stores.values(), *source_stores.values()]
    retained, source_pins = _historical_location_claims(plan, home)
    canonical = sorted({*canonical, *retained})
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
    for path in sorted(source_pins):
        paths['legacy-source:' + path.relative_to(source).as_posix()] = path
    if len(paths) > MAX_ITEMS:
        raise ValueError('directory binding cap exceeded')
    return _LocationClaims(paths, source_pins)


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
    """Retained shape plus the old live absent-parent path safety check."""
    _closed_binding_claims(bindings, paths)
    for value in bindings.values():
        if not value['existed']:
            _path(value['parent_path'])


def _closed_binding_claims(bindings, paths):
    """Shared closed binding codec; no filesystem acquisition or permissions."""
    m._shape(bindings, set(paths), 'directory bindings')
    for value in bindings.values():
        m._shape(value, BINDING_FIELDS, 'directory binding')
    for role, path in paths.items():
        if path in getattr(paths, 'source_pins', {}):
            row = bindings[role]
            if (row['existed'] is not True or (row['device'], row['inode']) != paths.source_pins[path]):
                raise ValueError('historical source binding identity mismatch')
    for role, value in bindings.items():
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
            parent = _lexical_path(value['parent_path'])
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


def _check_directory_appearances(bindings, paths, owned_directories):
    """Check original pins plus exact positive appearances, including aliases.

    Used with partial in-memory creation rows too; it never samples a new map
    to replace initial C1 claims. Complete row closure is checked separately.
    """
    _binding_claims(bindings, paths)
    owned = {row['path']: row for row in owned_directories}
    for role, value in bindings.items():
        if value['existed']:
            _check_bindings({role: value}, {role: paths[role]})
            continue
        if _identity(value['parent_path']) != (value['parent_device'], value['parent_inode']):
            raise ValueError('original closest parent identity changed')
        for name in value['scaffolding']:
            path = _path(name)
            if path.exists() and name not in owned:
                raise ValueError('unowned absent directory appeared')
    for row in owned_directories:
        path, parent = _path(row['path']), _path(row['parent_path'])
        info = path.lstat()
        if (not stat.S_ISDIR(info.st_mode) or stat.S_IMODE(info.st_mode) != 0o700
                or not info.st_mode & 0o444 or not info.st_mode & 0o111
                or (info.st_dev, info.st_ino) != (row['device'], row['inode'])
                or _identity(parent) != (row['parent_device'], row['parent_inode'])):
            raise ValueError('owned directory or parent identity changed')


def _check_owned_bindings(bindings, paths, plan, baselines, destination, owned_directories):
    """Strict closed original claims + current positive owned inode-chain proof.

    This is read-only evidence, never creation provenance or a held-lock token.
    Existing roles, including source=canonical aliases, have NO exception.
    """
    # This validator derives paths, not import bytes/authority. The logical
    # plan digest only supplies the marker's filename; its parent is invariant
    # under the approved raw-file digest (which is checked by every entrypoint).
    prepared = backend._prepare_domain(plan, m._hash(plan), destination,
                                       baseline=baselines[destination])
    _owned_lock_binding(plan, dict(initial_directory_bindings=bindings), baselines,
                        destination, prepared, owned_directories, _paths=paths)
    _check_directory_appearances(bindings, paths, owned_directories)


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
        identity = os.fstat(stream.fileno())
    _fsync_directory(path.parent)
    current = _path(path).lstat()
    if ((current.st_dev, current.st_ino, current.st_mode, current.st_nlink) !=
            (identity.st_dev, identity.st_ino, identity.st_mode, identity.st_nlink)):
        raise ValueError('exclusive private write identity changed')
    return identity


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
    _private_namespace(base)
    directory(base, [name for name in ('jobs', 'history') if (base / name).exists()])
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


class _PrivateOwner:
    """Invocation-only terminal guard, bound to the actually locked descriptor."""
    def __init__(self):
        self.active = True
        self.terminal: Callable | None = None

    def require_alive(self):
        if not self.active:
            raise ValueError('private owner guard expired')


@contextmanager
def _ownership(base):
    """Lock the stable actual private base inode, never a global user store."""
    import fcntl
    descriptor = os.open(_path(base), os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    owner = _PrivateOwner()
    try:
        try:
            fcntl.flock(descriptor, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as exc:
            raise TimeoutError('coordinator private ownership is busy') from exc
        def pin():
            info = os.fstat(descriptor)
            if ((info.st_dev, info.st_ino) != _identity(base)
                    or stat.S_IMODE(info.st_mode) != 0o700):
                raise ValueError('private lock directory identity changed')
        pin()
        yield owner
        pin()
        if owner.terminal is not None:
            owner.terminal()
        pin()
    finally:
        owner.active = False
        owner.terminal = None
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


def _authority_inputs(*, home_dir, job_id, approved_plan_file_sha256,
                      authorization_file, action, reader):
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
    jobraw, rawplan, retained_auth = reader(home_dir=home, job_id=job_id)[:3]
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


def _revalidate_job_authority(*, home_dir, job_id, approved_plan_file_sha256,
                              authorization_file, action):
    return _authority_inputs(home_dir=home_dir, job_id=job_id,
        approved_plan_file_sha256=approved_plan_file_sha256,
        authorization_file=authorization_file, action=action, reader=_read_prepared_inputs)


def _revalidate_forward_authority(*, home_dir, job_id, approved_plan_file_sha256,
                                  authorization_file, action):
    if not isinstance(action, str) or action not in ('apply', 'resume'):
        raise ValueError('explicit forward prearm action required')
    return _authority_inputs(home_dir=home_dir, job_id=job_id,
        approved_plan_file_sha256=approved_plan_file_sha256,
        authorization_file=authorization_file, action=action, reader=_read_forward_inputs)


def revalidate_authority(*, home_dir, job_id, approved_plan_file_sha256,
                         authorization_file, action):
    """Public prepared-only C1 authority observation; never executes an action."""
    inputs = _revalidate_job_authority(home_dir=home_dir, job_id=job_id,
        approved_plan_file_sha256=approved_plan_file_sha256,
        authorization_file=authorization_file, action=action)
    result = inspect_job(home_dir=home_dir, job_id=job_id)
    return dict(inspection=result, original_plan_status=inputs.original_plan_status)


# Metadata refers to raw blobs, never encodes their bytes. This generous metadata
# ceiling covers expansion of the admitted 64 MiB original inventory (including
# every-domain baseline rows); it is not the 1 MiB job/16 KiB assertion ceiling.
_EVIDENCE_BYTES = 32 * PLAN_BYTES
_PREARM_FIELDS = {'schema_version', 'job_id', 'approved_plan_file_sha256',
    'destination', 'import_id', 'transaction_id', 'confinement', 'lock_binding',
    'baseline_revision', 'expected_before', 'expected_after', 'changes', 'owned_directories'}
_MANIFEST_FIELDS = {'schema_version', 'kind', 'job_id', 'approved_plan_file_sha256',
    'authorization_sha256', 'home', 'completed', 'baselines'}


def _evidence_equal(actual, expected, label):
    # Typed canonical comparison: e.g. True is not schema version 1.
    if m._hash(actual) != m._hash(expected):
        raise ValueError('invalid ' + label)


def _blob_reference(value):
    if type(value) is not str or not value.startswith('blobs/'):
        raise ValueError('invalid private blob reference')
    digest = backend._digest(value[6:])
    if value != 'blobs/' + digest:
        raise ValueError('invalid private blob reference')
    return digest


# Pure finalization representation only. None of these codecs is an authority
# reader, phase admission, ownership proof, or permission to perform IO. Expected
# values are constructible data: the live owner must independently derive the
# complete original/after physical states, nested semantics and ownership.
_TRANSITION_FIELDS = {'schema_version', 'source_inventory', 'historical_bindings',
    'domains', 'directory_bindings', 'history_pointer', 'readiness',
    'forward_prefix', 'inverse_prefix', 'controls'}
_CONTROL_INTENT_FIELDS = {'schema_version', 'kind', 'job_id',
    'approved_plan_file_sha256', 'authorization_sha256', 'direction', 'action',
    'operation_id', 'rollback_intent_sha256', 'forward_control_result_sha256',
    'target', 'ownership', 'expected_before_sha256', 'before_blob',
    'expected_after_sha256', 'after_blob', 'expected_transition_sha256',
    'directory_bindings'}
_CONTROL_RESULT_FIELDS = {'schema_version', 'kind', 'job_id', 'operation_id',
    'intent_sha256', 'observed_after_sha256', 'observed_transition_sha256'}


def _representation_bytes(value):
    """Existing serializer, with strict JSON input types (no coercing keys)."""
    def check(item, depth=0):
        if depth > MAX_DEPTH:
            raise ValueError('representation depth exceeded')
        if type(item) is dict:
            for key, child in item.items():
                if type(key) is not str:
                    raise ValueError('representation requires string keys')
                check(child, depth + 1)
        elif type(item) is list:
            for child in item:
                check(child, depth + 1)
        elif item is not None and type(item) not in (str, bool, int, float):
            raise ValueError('representation requires JSON types')
    check(value)
    try:
        raw = m.engine._json_bytes(value)
    except (ValueError, TypeError, OverflowError, RecursionError) as exc:
        raise ValueError('invalid representation') from exc
    _closed_json(raw, _EVIDENCE_BYTES)
    return raw


def _representation_blob(reference, blobs):
    """Read ONLY an explicitly supplied in-memory reference-keyed byte map."""
    digest = _blob_reference(reference)
    if type(blobs) is not dict:
        raise ValueError('explicit raw blob map required')
    raw = blobs.get(reference)
    if type(raw) is not bytes or len(raw) > _EVIDENCE_BYTES or _sha(raw) != digest:
        raise ValueError('representation blob SHA256/content mismatch')
    return raw


def _snapshot_shape(value):
    m._shape(value, _TRANSITION_FIELDS, 'transition snapshot')
    if type(value['schema_version']) is not int or value['schema_version'] != 1:
        raise ValueError('invalid transition snapshot version')
    # No new nested wire format: retain the independently supplied complete
    # inventory/context/binding/control representations, compared without loss.
    for key in _TRANSITION_FIELDS - {'schema_version'}:
        if type(value[key]) not in (dict, list):
            raise ValueError('complete nested transition representation required')
    for key in ('domains', 'directory_bindings', 'history_pointer', 'readiness'):
        if type(value[key]) is not dict:
            raise ValueError('named transition mapping required')


def _encode_transition_snapshot(value):
    """Encode complete prospective data; does NOT validate a live world."""
    _snapshot_shape(value)
    return _representation_bytes(value)


def _decode_transition_snapshot(raw, *, expected, reference, blobs):
    """Pin exact saved RAW and every nested blobs/ reference, then typed data.

    expected is mandatory, independently constructed complete data, never an IO
    authority. Reordered JSON can compare logically equal but has a DIFFERENT raw
    reference. No sampling/normalizing the retained bytes or filesystem fallback.
    """
    _encode_transition_snapshot(expected)
    value = _closed_json(raw, _EVIDENCE_BYTES)
    _snapshot_shape(value)
    if _representation_blob(reference, blobs) != raw:
        raise ValueError('transition raw reference mismatch')
    _evidence_equal(value, expected, 'complete expected transition')
    def references(item):
        if type(item) is dict:
            for child in item.values():
                references(child)
        elif type(item) is list:
            for child in item:
                references(child)
        elif type(item) is str and item.startswith('blobs/'):
            _representation_blob(item, blobs)
    references(value)
    return value


def _control_intent_shape(value):
    m._shape(value, _CONTROL_INTENT_FIELDS, 'forward control intent')
    if type(value['schema_version']) is not int or value['schema_version'] != 1:
        raise ValueError('invalid control version')
    for field in ('kind', 'direction', 'action', 'target', 'ownership'):
        if type(value[field]) is not str:
            raise ValueError('invalid control enum type')
    if value['kind'] != 'coordinator-control-intent-v1' or value['direction'] != 'forward':
        raise ValueError('unsupported control kind/direction')
    targets = {'activate-history': 'private-history-active', 'publish-ready': 'user-ready'}
    if value['action'] not in targets or value['target'] != targets[value['action']]:
        raise ValueError('unsupported fixed control action/target')
    if value['rollback_intent_sha256'] is not None or value['forward_control_result_sha256'] is not None:
        raise ValueError('forward controls require explicit null inverse bindings')
    for field in ('job_id', 'approved_plan_file_sha256', 'authorization_sha256',
                  'operation_id', 'expected_transition_sha256'):
        backend._digest(value[field])
    if type(value['directory_bindings']) is not dict:
        raise ValueError('explicit control directory bindings required')
    absent = value['expected_before_sha256'] is None
    ownership = 'created-by-job' if absent else 'replaced-by-job'
    if value['ownership'] != ownership or (value['action'] == 'publish-ready' and not absent):
        raise ValueError('invalid forward control ownership/prestate')
    operation = m._hash(['coordinator-control-v1', value['job_id'], 'forward',
                         value['action'], value['expected_transition_sha256']])
    if value['operation_id'] != operation:
        raise ValueError('invalid forward control operation identity')


def _control_raw_pair(digest, reference, raw, blobs, *, absence_allowed):
    if digest is None or reference is None:
        if not (absence_allowed and digest is None and reference is None and raw is None):
            raise ValueError('invalid control absence/hash/blob pair')
    else:
        backend._digest(digest)
        if _blob_reference(reference) != digest or type(raw) is not bytes:
            raise ValueError('invalid control raw binding')
        if _representation_blob(reference, blobs) != raw:
            raise ValueError('control raw bytes mismatch')


def _decode_forward_control_intent(raw, *, expected, before_raw, after_raw,
                                   transition_raw, expected_transition, blobs):
    """Decode a forward proposal, NOT a write capability or ownership proof.

    before_raw is bytes or None (approved absence); after_raw is bytes. blobs
    maps exact 'blobs/<sha256>' strings to bytes, including saved transition_raw.
    expected is a complete independently constructed intent, never {} as skip.
    """
    _representation_bytes(expected)
    _control_intent_shape(expected)
    value = _closed_json(raw, _EVIDENCE_BYTES)
    _control_intent_shape(value)
    _evidence_equal(value, expected, 'expected forward control intent')
    _control_raw_pair(value['expected_before_sha256'], value['before_blob'],
                      before_raw, blobs, absence_allowed=True)
    _control_raw_pair(value['expected_after_sha256'], value['after_blob'],
                      after_raw, blobs, absence_allowed=False)
    _decode_transition_snapshot(transition_raw, expected=expected_transition,
        reference='blobs/' + value['expected_transition_sha256'], blobs=blobs)
    return value


def _encode_forward_control_intent(*, expected, before_raw, after_raw,
                                   transition_raw, expected_transition, blobs):
    """Same keyword inputs as decoder except raw; return deterministic bytes."""
    raw = _representation_bytes(expected)
    _decode_forward_control_intent(raw, expected=expected, before_raw=before_raw,
        after_raw=after_raw, transition_raw=transition_raw,
        expected_transition=expected_transition, blobs=blobs)
    return raw


def _decode_forward_control_result(raw, *, expected, intent_raw, expected_intent,
        before_raw, after_raw, transition_raw, expected_transition,
        after_transition_raw, expected_after_transition, blobs):
    """Bind exact intent RAW, target afterbytes and independently expected RAW.

    The owning controller must derive expected_after_transition AND its exact
    after_transition_raw recipe independently, changing only the fixed target
    and specified progress; this codec neither samples nor proves that world.
    Returned dictionaries are detached observations, not persisted permissions.
    """
    _representation_bytes(expected)
    m._shape(expected, _CONTROL_RESULT_FIELDS, 'expected control result')
    value = _closed_json(raw, _EVIDENCE_BYTES)
    m._shape(value, _CONTROL_RESULT_FIELDS, 'control result')
    if (type(value['schema_version']) is not int or value['schema_version'] != 1
            or type(value['kind']) is not str or value['kind'] != 'coordinator-control-result-v1'):
        raise ValueError('invalid control result version/kind')
    for field in _CONTROL_RESULT_FIELDS - {'schema_version', 'kind'}:
        backend._digest(value[field])
    _evidence_equal(value, expected, 'expected control result')
    intent = _decode_forward_control_intent(intent_raw, expected=expected_intent,
        before_raw=before_raw, after_raw=after_raw, transition_raw=transition_raw,
        expected_transition=expected_transition, blobs=blobs)
    if (value['job_id'] != intent['job_id'] or value['operation_id'] != intent['operation_id']
            or value['intent_sha256'] != _sha(intent_raw)
            or value['observed_after_sha256'] != intent['expected_after_sha256']):
        raise ValueError('control result intent/afterstate mismatch')
    _decode_transition_snapshot(after_transition_raw, expected=expected_after_transition,
        reference='blobs/' + value['observed_transition_sha256'], blobs=blobs)
    return value


def _encode_forward_control_result(*, expected, intent_raw, expected_intent,
        before_raw, after_raw, transition_raw, expected_transition,
        after_transition_raw, expected_after_transition, blobs):
    """Same keyword inputs as decoder except raw; return deterministic bytes."""
    raw = _representation_bytes(expected)
    _decode_forward_control_result(raw, expected=expected, intent_raw=intent_raw,
        expected_intent=expected_intent, before_raw=before_raw, after_raw=after_raw,
        transition_raw=transition_raw, expected_transition=expected_transition,
        after_transition_raw=after_transition_raw,
        expected_after_transition=expected_after_transition, blobs=blobs)
    return raw


def _lexical_path(value):
    """Strict absolute spelling only; never resolve/stat or repair input tokens."""
    if not isinstance(value, (str, Path)):
        raise ValueError('normalized absolute path required')
    token = str(value)
    path = Path(token)
    if (not token or len(token) > MAX_STRING or '\x00' in token
            or not path.is_absolute() or str(path) != token or '..' in path.parts
            or token.startswith('//')):
        raise ValueError('normalized absolute path required')
    return path


def _original_directory_facts(plan, job, baselines, *, _paths=None):
    """Closed logical nodes and ONLY original C1 physical anchors, without IO."""
    m._shape(baselines, set(plan['destinations']), 'original baselines')
    nodes, anchors, identities = {}, {}, {}
    def node(path, kind):
        if path in nodes and nodes[path] != kind:
            raise ValueError('contradictory original directory facts')
        nodes[path] = kind
    def anchor(path, device, inode):
        pair = (device, inode)
        if path in anchors and anchors[path] != pair:
            raise ValueError('contradictory original directory identity')
        if pair in identities and identities[pair] != path:
            raise ValueError('aliased original directory identity')
        anchors[path], identities[pair] = pair, path
        node(path, 'directory')
    bindings = job['initial_directory_bindings']
    # Binding-only live appearance callers already carry the exact derived
    # role map. Full retained jobs derive it afresh, never from their own keys.
    paths = _paths
    if paths is None:
        paths = _location_claims(plan, _lexical_path(job['home']), job['approved_plan_file_sha256'],
                                 _lexical_path(job['original_plan_path']))
    elif not isinstance(paths, _LocationClaims):
        raise ValueError('derived original location claims required')
    _closed_binding_claims(bindings, paths)
    for binding in bindings.values():
        path = _lexical_path(binding['path'])
        if binding['existed']:
            anchor(path, binding['device'], binding['inode'])
        else:
            parent = _lexical_path(binding['parent_path'])
            anchor(parent, binding['parent_device'], binding['parent_inode'])
            for item in binding['scaffolding']:
                node(_lexical_path(item), 'absent')
    for name, domain in plan['destinations'].items():
        backend._baseline_bytes(plan, name, baselines[name])
        store, root = _lexical_path(domain['store']), _lexical_path(domain['root'])
        lock = store if name == 'user' else root
        for role, expected in [('canonical:' + name, store), ('canonical-lock:' + name, lock)]:
            if bindings[role]['path'] != str(expected):
                raise ValueError('original canonical binding path mismatch')
        for row in domain['inventory']:
            path = store if row['path'] == '.' else store / row['path']
            node(path, row['kind'])
        for path, digest in domain['context_surfaces']:
            node(root / path, 'absent' if digest is None else 'file')
    for path, kind in nodes.items():
        if any(nodes.get(parent) in {'file', 'absent'} for parent in path.parents):
            # An absent role chain legitimately records absent descendants.
            if kind != 'absent' or any(nodes.get(parent) == 'file' for parent in path.parents):
                raise ValueError('contradictory original ancestor facts')
    return nodes, anchors


def _scaffold_paths(plan, job, baselines, destination, prepared, *, _paths=None):
    """Minimal missing output-parent + actual lock-root closure from originals.

    This is a derivation of required paths, NEVER an observation of creation.
    All candidate constraints apply even to absent deletes/unchanged guards.
    """
    nodes, anchors = _original_directory_facts(plan, job, baselines, _paths=_paths)
    domain = plan['destinations'][destination]
    store, root = _lexical_path(domain['store']), _lexical_path(domain['root'])
    confinement = store if destination == 'user' else root
    stores = [_lexical_path(d['store']) for d in plan['destinations'].values()]
    if any(_overlap(store, other) for other in stores if other != store) or len(stores) != len(set(stores)):
        raise ValueError('nested or aliased canonical stores')
    home = _lexical_path(plan['home'])
    protected = [_base(home), home / '.agents/learning/projects']
    protected.extend(other for other in stores if other != store)
    protected.extend(_lexical_path(p) for p in [*plan['project_roots'].values(),
                                               *plan['source_project_roots'].values()] if Path(p) != root)
    if any(_overlap(store, path) for path in protected):
        raise ValueError('canonical overlap with protected original location')
    files, context = backend._baseline_bytes(plan, destination, baselines[destination])
    original = {store / name: raw for name, raw in files.items()}
    original.update({root / name: raw for name, raw in context.items()})
    candidates, required = set(), set()
    def kind(path):
        if path in nodes:
            return nodes[path]
        if path.is_relative_to(store):
            # Complete original inventory establishes every unlisted child absent.
            return 'absent'
        raise ValueError('unanchored original ancestor absence')
    def need(path):
        missing = False
        while kind(path) == 'absent':
            missing = True
            if any(_overlap(path, item) and not (prepared is None
                    and path in store.parents and path in item.parents) for item in protected):
                # Readiness may need a shared absent learning ancestor, never
                # the protected source/private/other-store endpoint or subtree.
                raise ValueError('scaffold overlaps protected original location')
            required.add(path)
            path = path.parent
        if kind(path) != 'directory':
            raise ValueError('non-directory original candidate parent')
        if missing and path not in anchors:
            raise ValueError('missing original C1 parent identity anchor')
    # None is the fixed readiness-only lock-root requirement, not a synthetic
    # payload preparation. Writing callers retain the exact existing algorithm.
    if prepared is None:
        if destination != 'user':
            raise ValueError('readiness scaffolding is USER-only')
        need(confinement)
        return tuple(sorted(required, key=lambda path: (len(path.parts), str(path))))
    for token, after in prepared['changes'].items():
        path = _lexical_path(token)
        if (path == confinement or not path.is_relative_to(confinement)
                or (not path.is_relative_to(store) and path not in {root / 'AGENTS.md', root / 'CLAUDE.md'})
                or any(_overlap(path, item) for item in protected)
                or (path.is_relative_to(store) and path.relative_to(store).parts[0] == '.transactions')
                or path in candidates or after is not None and type(after) is not bytes):
            raise ValueError('unconfined or aliased prearm candidate')
        if any(_overlap(path, other) for other in candidates):
            raise ValueError('nested prearm candidates')
        candidates.add(path)
        if nodes.get(path) == 'directory' or any(nodes.get(p) == 'file' for p in path.parents):
            raise ValueError('candidate contradicts original node kind')
        if original.get(path) != after and after is not None:
            need(confinement)
            need(path.parent)
    return tuple(sorted(required, key=lambda path: (len(path.parts), str(path))))


def _owned_lock_binding(plan, job, baselines, destination, prepared, owned_directories, *, _paths=None):
    """Validate exact closed owned CLAIMS and derive a lock identity from facts.

    Claimed inode chains are representational inputs, not live provenance.
    Only the live creation controller may write newly owned claims.
    """
    import copy
    if type(owned_directories) not in (list, tuple):
        raise ValueError('owned directory rows required')
    required = _scaffold_paths(plan, job, baselines, destination, prepared, _paths=_paths)
    if len(owned_directories) != len(required):
        raise ValueError('owned directory closure mismatch')
    _, anchors = _original_directory_facts(plan, job, baselines, _paths=_paths)
    identities = {pair: path for path, pair in anchors.items()}
    rows = []
    for path, row in zip(required, owned_directories):
        m._shape(row, {'path', 'device', 'inode', 'parent_path', 'parent_device', 'parent_inode'},
                 'owned directory')
        if (type(row['path']) is not str or type(row['parent_path']) is not str
                or _lexical_path(row['path']) != path or _lexical_path(row['parent_path']) != path.parent):
            raise ValueError('owned directory order/path/parent mismatch')
        for key in ('device', 'inode', 'parent_device', 'parent_inode'):
            if type(row[key]) is not int or row[key] < 0:
                raise ValueError('invalid owned directory identity')
        parent = (row['parent_device'], row['parent_inode'])
        pair = (row['device'], row['inode'])
        if anchors.get(path.parent) != parent or pair in identities or path in anchors:
            raise ValueError('unanchored or aliased owned directory identity')
        anchors[path], identities[pair] = pair, path
        rows.append(copy.deepcopy(row))
    binding = job['initial_directory_bindings']['canonical-lock:' + destination]
    path = _lexical_path(binding['path'])
    if binding['existed']:
        pair = binding['device'], binding['inode']
    else:
        if path not in required or path not in anchors:
            raise ValueError('canonical scaffolding requires C4b.2 exclusive ownership')
        pair = anchors[path]
    return dict(path=str(path), device=pair[0], inode=pair[1]), rows


def _evidence(plan, job, baselines, destination, transaction_id, identities, *, owned_directories=()):
    """Deterministic closed C3a evidence; no live acquisition or write authority.

    The sole physical input is a checked pre-replacement effective-target inode
    observation. Readers validate its shape; persistence independently reacquires
    it. Original C1 lock identity is never replaced by an observation of today.
    """
    if (type(transaction_id) is not str or len(transaction_id) != 32
            or any(ch not in '0123456789abcdef' for ch in transaction_id)):
        raise ValueError('exact 32 lowercase hex transaction_id required')
    if type(destination) is not str or destination != job['domain_order'][0]:
        raise ValueError('only the original next domain is supported; job-owned prefix proof missing')
    return _prefix_evidence(plan, job, baselines, destination, transaction_id, identities,
                            (), owned_directories)


def _prefix_evidence(plan, job, baselines, destination, transaction_id, identities,
                     completed, owned_directories):
    """One original-baseline algorithm; fixed wrappers select the only prefixes.

    Completed names change manifest representation, never ownership or consent.
    """
    if (type(transaction_id) is not str or len(transaction_id) != 32
            or any(ch not in '0123456789abcdef' for ch in transaction_id)):
        raise ValueError('exact 32 lowercase hex transaction_id required')
    m._shape(baselines, set(plan['destinations']), 'original baselines')
    blobs = {}
    def blob(raw):
        if type(raw) is not bytes or len(raw) > _EVIDENCE_BYTES:
            raise ValueError('invalid evidence blob bytes')
        digest = _sha(raw)
        if digest in blobs and blobs[digest] != raw:
            raise ValueError('blob digest collision')
        blobs[digest] = raw
        return 'blobs/' + digest
    encoded_baselines = {}
    for name in sorted(baselines):
        files, context = backend._baseline_bytes(plan, name, baselines[name])
        def rows(values):
            return [dict(path=path, sha256=None if raw is None else _sha(raw),
                         blob=None if raw is None else blob(raw))
                    for path, raw in sorted(values.items())]
        encoded_baselines[name] = dict(schema_version=1, destination=name,
            store=plan['destinations'][name]['store'], files=rows(files), context=rows(context))
    domain = plan['destinations'][destination]
    if not any(t['destination'] == destination for r in plan['records'] for t in r['review']['targets']):
        raise ValueError('verified-no-write domain is not armed')
    prepared = backend._prepare_domain(plan, job['approved_plan_file_sha256'], destination,
                                       baseline=baselines[destination])
    store, root = Path(domain['store']), Path(domain['root'])
    confinement = store if destination == 'user' else root
    binding, owned = _owned_lock_binding(plan, job, baselines, destination, prepared, owned_directories)
    files, context = backend._baseline_bytes(plan, destination, baselines[destination])
    original = {store / path: raw for path, raw in files.items()}
    original.update({root / path: raw for path, raw in context.items()})
    changes, effective = [], []
    names = set()
    for path, after in sorted(prepared['changes'].items()):
        if (not path.is_relative_to(confinement) or path == confinement
                or (not path.is_relative_to(store) and path not in {root / 'AGENTS.md', root / 'CLAUDE.md'})):
            raise ValueError('unconfined prearm candidate')
        relative = backend._relative(path.relative_to(confinement).as_posix())
        if relative in names:
            raise ValueError('aliased prearm candidate')
        names.add(relative)
        before = original.get(path)
        row = dict(relative_to_confinement=relative,
            before_sha256=None if before is None else _sha(before),
            before_blob=None if before is None else blob(before),
            after_sha256=None if after is None else _sha(after),
            after_blob=None if after is None else blob(after))
        changes.append(row)
        if before != after:
            effective.append(row)
    if not effective:
        raise ValueError('verified-no-write domain is not armed')
    if type(identities) is not list or len(identities) != len(effective):
        raise ValueError('effective target identity set mismatch')
    journal_entries = []
    for index, (row, identity) in enumerate(zip(effective, identities)):
        m._shape(identity, {'relative_to_confinement', 'device', 'inode'}, 'target identity')
        if identity['relative_to_confinement'] != row['relative_to_confinement']:
            raise ValueError('effective target identity order mismatch')
        for key in ('device', 'inode'):
            number = identity[key]
            if row['before_sha256'] is None:
                if number is not None:
                    raise ValueError('absent original target identity must be null')
            elif type(number) is not int or number < 0:
                raise ValueError('invalid original target identity')
        journal_entries.append(dict(path=row['relative_to_confinement'],
            existed=row['before_sha256'] is not None,
            backup=None if row['before_sha256'] is None else f'{index:04d}.bak',
            original_sha256=row['before_sha256'], replacement_sha256=row['after_sha256']))
    journal_blob = blob(m.engine._json_bytes(dict(transaction_schema_version=1, files=journal_entries)))
    def manifest(completed):
        return blob(m.engine._json_bytes(dict(schema_version=1, kind='domain-prearm-baselines-v1',
            job_id=job['job_id'], approved_plan_file_sha256=job['approved_plan_file_sha256'],
            authorization_sha256=job['authorization_sha256'], home=job['home'],
            completed=completed, baselines=encoded_baselines)))
    before_inventory = domain['inventory']
    after_inventory = sorted(prepared['inventory'].values(), key=lambda row: row['path'])
    def expected(inventory, surfaces, state, completed):
        revision_domain = dict(domain, revision=m._hash(inventory), context_sha256=m._hash(surfaces))
        return dict(inventory=inventory, context_surfaces=surfaces,
            domain_revision=backend._revision(revision_domain),
            directory_bindings=job['initial_directory_bindings'],
            journal=dict(state=state, transaction_id=transaction_id,
                         journal_blob=journal_blob, target_identities=identities),
            transition_blob=manifest(completed))
    value = dict(schema_version=1, job_id=job['job_id'],
        approved_plan_file_sha256=job['approved_plan_file_sha256'], destination=destination,
        import_id=prepared['marker']['import_id'], transaction_id=transaction_id,
        confinement=str(confinement),
        lock_binding={key: binding[key] for key in ('path', 'device', 'inode')},
        baseline_revision=backend._revision(domain),
        expected_before=expected(before_inventory, domain['context_surfaces'], 'absent', list(completed)),
        expected_after=expected(after_inventory, prepared['context_surfaces'], 'active', [*completed, destination]),
        changes=changes, owned_directories=owned)
    return value, blobs


def _decode_prearm(raw, plan, job, load_blob):
    """Re-derive rather than trusting self-consistent caller postinventories."""
    # Closed claims are inspectable facts, NOT permission to create, resume or
    # publish. The owning controller independently refuses every ARMED entry.
    return _derive_closed_prearm(raw, plan, job, load_blob)


def _derive_closed_prearm(raw, plan, job, load_blob):
    """Shared pure codec for empty and owned closed claims.

    Acceptance here proves only closed derivation, never physical creation,
    held ownership, forward reader acceptance, or permission to project a tree.
    """
    value = _closed_json(raw, _EVIDENCE_BYTES)
    m._shape(value, _PREARM_FIELDS, 'domain prearm')
    if type(value['destination']) is not str or value['destination'] != job['domain_order'][0]:
        raise ValueError('only the original next domain is supported; job-owned prefix proof missing')
    return _closed_prefix_prearm(raw, plan, job, load_blob, ())


def _closed_prefix_prearm(raw, plan, job, load_blob, completed):
    """Shared parsed-return decoder; only private fixed wrappers select prefix."""
    value = _closed_json(raw, _EVIDENCE_BYTES)
    m._shape(value, _PREARM_FIELDS, 'domain prearm')
    if type(value['owned_directories']) is not list:
        raise ValueError('owned directory list required')
    expected = value['expected_before']
    m._shape(expected, {'inventory', 'context_surfaces', 'domain_revision',
                       'directory_bindings', 'journal', 'transition_blob'}, 'expected before')
    manifest = _closed_json(load_blob(expected['transition_blob']), _EVIDENCE_BYTES)
    m._shape(manifest, _MANIFEST_FIELDS, 'baseline manifest')
    m._shape(manifest['baselines'], set(plan['destinations']), 'manifest baselines')
    baselines = {}
    for name, baseline in manifest['baselines'].items():
        m._shape(baseline, {'schema_version', 'destination', 'store', 'files', 'context'}, 'encoded baseline')
        decoded = {key: baseline[key] for key in ('schema_version', 'destination', 'store')}
        for key in ('files', 'context'):
            rows = baseline[key]
            if type(rows) is not list:
                raise ValueError('invalid encoded baseline rows')
            decoded[key] = []
            for row in rows:
                m._shape(row, {'path', 'sha256', 'blob'}, 'encoded preimage')
                if row['sha256'] is None:
                    if row['blob'] is not None or key == 'files':
                        raise ValueError('invalid encoded preimage absence')
                    content = None
                else:
                    digest = backend._digest(row['sha256'])
                    if _blob_reference(row['blob']) != digest:
                        raise ValueError('encoded preimage hash/reference mismatch')
                    content = load_blob(row['blob'])
                decoded[key].append(dict(path=row['path'], raw=content))
        backend._baseline_bytes(plan, name, decoded)
        baselines[name] = decoded
    journal = expected['journal']
    m._shape(journal, {'state', 'transaction_id', 'journal_blob', 'target_identities'}, 'prearm journal')
    derived, blobs = _prefix_evidence(plan, job, baselines, value['destination'],
        value['transaction_id'], journal['target_identities'], completed, value['owned_directories'])
    _evidence_equal(value, derived, 'domain prearm derivation')
    for digest, content in blobs.items():
        if load_blob('blobs/' + digest) != content:
            raise ValueError('derived evidence blob mismatch')
    return value, baselines, blobs


def _original_completion_job(plan, original_job, load_blob):
    """Validate the exact original C1 envelope, never mutable phase metadata."""
    job = _bounded_json(m.engine._json_bytes(original_job), JOB_BYTES)
    m._shape(job, JOB_FIELDS, 'original completion job')
    m._shape(plan, m.TOP_FIELDS, 'original completion plan')
    if type(plan['plan_schema_version']) is not int or plan['plan_schema_version'] != m.PLAN_VERSION:
        raise ValueError('unsupported original completion plan version')
    home = _lexical_path(job['home'])
    original = _lexical_path(job['original_plan_path'])
    approved = backend._digest(job['approved_plan_file_sha256'])
    authsha = backend._digest(job['authorization_sha256'])
    if (plan['home'] != str(home) or type(plan['destinations']) is not dict
            or type(plan['project_roots']) is not dict
            or not 1 <= len(plan['destinations']) <= MAX_DOMAINS
            or set(plan['destinations']) != {'user', *plan['project_roots']}):
        raise ValueError('original completion plan domain/home mismatch')
    ready = job['initial_ready']
    m._shape(ready, {'existed', 'raw_sha256', 'raw_blob'}, 'original readiness')
    if type(ready['existed']) is not bool:
        raise ValueError('invalid original readiness existence')
    if ready['existed']:
        digest = backend._digest(ready['raw_sha256'])
        if _blob_reference(ready['raw_blob']) != digest:
            raise ValueError('invalid original readiness reference')
        ready_raw = load_blob(ready['raw_blob'])
        if _sha(ready_raw) != digest:
            raise ValueError('original readiness blob SHA256 mismatch')
        _evidence_equal(_bounded_json(ready_raw, READY_BYTES), m.engine.USER_STORE_READY,
                        'original readiness blob')
    elif ready['raw_sha256'] is not None or ready['raw_blob'] is not None:
        raise ValueError('invalid original readiness absence')
    expected_job = _job(approved, authsha, home, original, plan,
                        job['initial_directory_bindings'], ready)
    _evidence_equal(job, expected_job, 'original C1 completion job')
    return job


def _derive_private_completion(prepared_raw, plan, original_job, load_blob):
    """Fixed first USER seven-field representation, never a publication grant."""
    job = _original_completion_job(plan, original_job, load_blob)
    evidence, baselines, _ = _decode_prearm(prepared_raw, plan, job, load_blob)
    if evidence['destination'] != 'user':
        raise ValueError('only original first USER completion representation is supported')
    return _prefix_completion(prepared_raw, plan, job, evidence, baselines, ())


def _prefix_completion(prepared_raw, plan, job, evidence, baselines, completed):
    """Hash the deterministic derivation, NOT the parsed nested key ordering."""
    derived: dict
    derived, _ = _prefix_evidence(plan, job, baselines, evidence['destination'],
        evidence['transaction_id'], evidence['expected_before']['journal']['target_identities'],
        completed, evidence['owned_directories'])
    after = derived['expected_after']
    revision = after['domain_revision']
    clean = dict(inventory=after['inventory'], context_surfaces=after['context_surfaces'],
                 domain_revision=revision)
    return dict(schema_version=1, job_id=job['job_id'], destination=derived['destination'],
        prepared_sha256=_sha(prepared_raw), import_id=derived['import_id'],
        domain_revision=revision, poststate_sha256=_sha(m.engine._json_bytes(clean)))


def _decode_private_completion(raw, prepared_raw, plan, original_job, load_blob):
    """Strict typed comparison to the same pure derivation; no IO fallback."""
    actual = _bounded_json(raw, _EVIDENCE_BYTES)
    expected = _derive_private_completion(prepared_raw, plan, original_job, load_blob)
    _evidence_equal(actual, expected, 'private completion derivation')
    return expected


def _project_prefix_inputs(*, plan, original_job, baselines, user_summary_raw,
                           user_prepared_raw, user_committed_raw, load_blob):
    """Close original facts and complete U2 raw references, without acquiring IO.

    This checks present representational consistency, not authenticated history.
    The explicit loader must supply memory bytes; no filesystem fallback exists.
    """
    import copy
    plan, baselines = copy.deepcopy(plan), copy.deepcopy(baselines)
    referenced = {}
    def checked(reference):
        digest = _blob_reference(reference)
        raw = load_blob(reference)
        if type(raw) is not bytes or len(raw) > _EVIDENCE_BYTES or _sha(raw) != digest:
            raise ValueError('prefix blob SHA256/content mismatch')
        if digest in referenced and referenced[digest] != raw:
            raise ValueError('prefix blob changed during derivation')
        referenced[digest] = raw
        return raw
    job = _original_completion_job(plan, original_job, checked)
    for field in ('project_roots', 'source_project_roots'):
        if type(plan[field]) is not dict:
            raise ValueError('original named project roots required')
        for token, root in plan[field].items():
            if type(token) is not str or token == 'user' or not m.engine.ID_PATTERN.fullmatch(token):
                raise ValueError('invalid named project destination')
            _lexical_path(root)
    for name, domain in plan['destinations'].items():
        root = _lexical_path(domain['root'])
        store = _lexical_path(domain['store'])
        if (name == 'user' and (root != Path(job['home']) or store != root / '.agents/learning/user')
                or name != 'user' and (str(root) != plan['project_roots'][name]
                                      or store != root / '.session-learning')):
            raise ValueError('original destination root/store mismatch')
    paths = _location_claims(plan, Path(job['home']), job['approved_plan_file_sha256'],
                             _lexical_path(job['original_plan_path']))
    _closed_binding_claims(job['initial_directory_bindings'], paths)
    if len(job['domain_order']) < 2:
        raise ValueError('no next PROJECT domain')
    m._shape(baselines, set(plan['destinations']), 'original prefix baselines')
    original_files, original_context = {}, {}
    for name in plan['destinations']:
        original_files[name], original_context[name] = backend._baseline_bytes(plan, name, baselines[name])
    review = m._validate_original_review(plan, plan, baseline_files=original_files,
                                          baseline_context=original_context)
    if not review['complete']:
        raise ValueError('incomplete original prefix review: ' + '; '.join(review['errors']))
    _, user_baselines, user_blobs = _decode_prearm(user_prepared_raw, plan, job, checked)
    for name in baselines:
        if backend._baseline_bytes(plan, name, user_baselines[name]) != (original_files[name], original_context[name]):
            raise ValueError('USER prefix original baseline mismatch')
    _decode_private_completion(user_committed_raw, user_prepared_raw, plan, job, checked)
    summary = _armed_summary(job, user_prepared_raw)
    summary['sequence'] = 2
    summary['domains']['user'].update(state='committed', committed_sha256=_sha(user_committed_raw))
    _evidence_equal(_bounded_json(user_summary_raw, JOB_BYTES), summary, 'USER prefix U2 summary')
    # Include readiness as well as the independently derived USER reference set.
    referenced.update(user_blobs)
    return plan, job, baselines, referenced, checked


def _project_evidence(*, plan, original_job, baselines, user_summary_raw,
                      user_prepared_raw, user_committed_raw, load_blob, destination,
                      transaction_id, identities, owned_directories=()):
    """Fixed first-PROJECT pure claims only; NEVER a production prearm entry."""
    import copy
    plan, job, baselines, _, _ = _project_prefix_inputs(plan=plan, original_job=original_job,
        baselines=baselines, user_summary_raw=user_summary_raw, user_prepared_raw=user_prepared_raw,
        user_committed_raw=user_committed_raw, load_blob=load_blob)
    if type(destination) is not str or destination != job['domain_order'][1]:
        raise ValueError('exact next PROJECT required')
    return _prefix_evidence(plan, job, baselines, destination, transaction_id,
        copy.deepcopy(identities), ('user',), copy.deepcopy(owned_directories))


def _decode_project_prearm(raw, *, plan, original_job, baselines, user_summary_raw,
                           user_prepared_raw, user_committed_raw, load_blob):
    """Pure parsed-return PROJECT codec; whole U2 closure is mandatory input."""
    plan, job, baselines, _, checked = _project_prefix_inputs(plan=plan, original_job=original_job,
        baselines=baselines, user_summary_raw=user_summary_raw, user_prepared_raw=user_prepared_raw,
        user_committed_raw=user_committed_raw, load_blob=load_blob)
    claim = _closed_json(raw, _EVIDENCE_BYTES)
    m._shape(claim, _PREARM_FIELDS, 'PROJECT prearm')
    if type(claim['destination']) is not str or claim['destination'] != job['domain_order'][1]:
        raise ValueError('exact next PROJECT required')
    value, decoded, blobs = _closed_prefix_prearm(raw, plan, job, checked, ('user',))
    for name in baselines:
        if backend._baseline_bytes(plan, name, decoded[name]) != backend._baseline_bytes(plan, name, baselines[name]):
            raise ValueError('PROJECT prefix original baseline mismatch')
    return value, decoded, blobs


def _derive_project_completion(prepared_raw, *, plan, original_job, baselines, user_summary_raw,
                               user_prepared_raw, user_committed_raw, load_blob):
    """Same seven-field completion algorithm, fixed nonauthorizing PROJECT seam."""
    value, decoded, _ = _decode_project_prearm(prepared_raw, plan=plan, original_job=original_job,
        baselines=baselines, user_summary_raw=user_summary_raw, user_prepared_raw=user_prepared_raw,
        user_committed_raw=user_committed_raw, load_blob=load_blob)
    return _prefix_completion(prepared_raw, plan, original_job, value, decoded, ('user',))


def _decode_project_completion(raw, prepared_raw, *, plan, original_job, baselines, user_summary_raw,
                               user_prepared_raw, user_committed_raw, load_blob):
    """Strict logical comparison plus exact RAW prepared digest, no IO authority."""
    actual = _bounded_json(raw, _EVIDENCE_BYTES)
    expected = _derive_project_completion(prepared_raw, plan=plan, original_job=original_job,
        baselines=baselines, user_summary_raw=user_summary_raw, user_prepared_raw=user_prepared_raw,
        user_committed_raw=user_committed_raw, load_blob=load_blob)
    _evidence_equal(actual, expected, 'PROJECT completion derivation')
    return expected


def _validate_project_file_map(files, *, original_plan_raw, original_job,
                               original_plan_path, user_summary_raw):
    """NONPHYSICAL prospective P3/P4 closure over an exact memory file map.

    Relative filenames map only to raw bytes; directories are implicit parents.
    No permissions, nlinks, inode/provenance, current-world, or lock assertion is
    made. The fixed physical P3 reader separately acquires its whole checked
    tree; this result is never accepted as ownership or writer permission.
    """
    import copy
    if type(files) is not dict or any(type(k) is not str or type(v) is not bytes for k, v in files.items()):
        raise ValueError('memory raw file map required')
    files = dict(files)
    job = _bounded_json(m.engine._json_bytes(original_job), JOB_BYTES)
    m._shape(job, JOB_FIELDS, 'original prospective job')
    if (type(original_plan_raw) is not bytes or len(original_plan_raw) > PLAN_BYTES
            or _sha(original_plan_raw) != job['approved_plan_file_sha256']):
        raise ValueError('original approved raw plan mismatch')
    plan = _closed_json(original_plan_raw, PLAN_BYTES)
    if str(_lexical_path(original_plan_path)) != job['original_plan_path']:
        raise ValueError('independently asserted original plan path mismatch')
    def required(name):
        if name not in files:
            raise ValueError('missing prospective file: ' + name)
        return files[name]
    if required('approved-plan.json') != original_plan_raw:
        raise ValueError('prospective approved plan bytes differ')
    authraw = required('authorization.json')
    if _sha(authraw) != job['authorization_sha256']:
        raise ValueError('prospective authorization bytes differ')
    auth = _authorization_claims(authraw, job['approved_plan_file_sha256'],
                                  _lexical_path(job['home']), job['job_id'])
    if auth['original_plan_path'] != original_plan_path:
        raise ValueError('prospective original locator differs from assertion')
    referenced = {}
    def load(reference):
        digest = _blob_reference(reference)
        raw = required(reference)
        if len(raw) > _EVIDENCE_BYTES or _sha(raw) != digest:
            raise ValueError('prospective blob SHA256 mismatch')
        referenced[digest] = raw
        return raw
    # Recover all originals from USER, independently close them, then require
    # PROJECT to carry the SAME original bytes in both of its manifests.
    user_raw = required('domains/user/prepared.json')
    user_commit = required('domains/user/committed.json')
    job = _original_completion_job(plan, job, load)
    _, baselines, _ = _decode_prearm(user_raw, plan, job, load)
    args = dict(plan=plan, original_job=job, baselines=baselines,
        user_summary_raw=user_summary_raw, user_prepared_raw=user_raw,
        user_committed_raw=user_commit, load_blob=load)
    # Prefix validation also checks token spelling before it enters a filename.
    plan, job, baselines, _, _ = _project_prefix_inputs(**args)
    destination = job['domain_order'][1]
    prepared_path = 'domains/' + destination + '/prepared.json'
    committed_path = 'domains/' + destination + '/committed.json'
    prepared_raw = required(prepared_path)
    _decode_project_prearm(prepared_raw, **args)
    summary = _bounded_json(required('job.json'), JOB_BYTES)
    expected = copy.deepcopy(_bounded_json(user_summary_raw, JOB_BYTES))
    committed = committed_path in files
    expected['sequence'] = 4 if committed else 3
    expected['domains'][destination].update(state='committed' if committed else 'prepared',
                                            prepared_sha256=_sha(prepared_raw))
    if committed:
        committed_raw = required(committed_path)
        _decode_project_completion(committed_raw, prepared_raw, **args)
        expected['domains'][destination]['committed_sha256'] = _sha(committed_raw)
    _evidence_equal(summary, expected, 'prospective PROJECT job envelope')
    allowed = {'approved-plan.json', 'authorization.json', 'job.json',
               'domains/user/prepared.json', 'domains/user/committed.json', prepared_path}
    if committed:
        allowed.add(committed_path)
    allowed.update('blobs/' + digest for digest in referenced)
    if set(files) != allowed:
        raise ValueError('unexpected or incomplete prospective file map')
    return dict(job=summary, authorization='not-granted')


def _private_directory(path, allowed):
    _identity(path)
    if stat.S_IMODE(path.lstat().st_mode) != 0o700:
        raise ValueError('private directory permissions must be 0700')
    if {p.name for p in path.iterdir()} != set(allowed):
        raise ValueError('unexpected or incomplete private forward layout')


class _CompletedStorePrefix(NamedTuple):
    """Current checked facts only; never a lease, capability or writer input."""
    closure: tuple
    plan: dict
    original_job: dict
    completed: tuple
    evidence: dict
    baselines: dict
    blobs: dict
    physical: tuple = ()
    selected: str | None = None


def _derive_completed_store_prefix(*, summary_raw, original_plan_raw, authorization_raw,
        original_plan_path, home, job_id, load_file):
    return _derive_writing_store_prefix(summary_raw=summary_raw,
        original_plan_raw=original_plan_raw, authorization_raw=authorization_raw,
        original_plan_path=original_plan_path, home=home, job_id=job_id,
        load_file=load_file, prepared=False)


def _derive_writing_store_prefix(*, summary_raw, original_plan_raw, authorization_raw,
        original_plan_path, home, job_id, load_file, prepared, progress=False):
    """One ordered writing-only replay from independently reconstructed J0.

    The loader supplies bytes, not expected inventories or a world proof. This
    codec makes no historical metadata, physical ownership or IO assertion.
    """
    import copy
    try:
        summary = _bounded_json(summary_raw, JOB_BYTES)
        m._shape(summary, JOB_FIELDS, 'completed prefix job')
        approved = backend._digest(summary['approved_plan_file_sha256'])
        if (type(original_plan_raw) is not bytes or len(original_plan_raw) > PLAN_BYTES
                or _sha(original_plan_raw) != approved):
            raise ValueError('original approved raw plan mismatch')
        plan = _closed_json(original_plan_raw, PLAN_BYTES)
        m._shape(plan, m.TOP_FIELDS, 'original prefix plan')
        home, original = _lexical_path(home), _lexical_path(original_plan_path)
        backend._digest(job_id)
        auth = _authorization_claims(authorization_raw, approved, home, job_id)
        if (auth['original_plan_path'] != str(original)
                or job_id != _job_id(approved, home)):
            raise ValueError('independent original prefix locator mismatch')
        files = {'job.json': summary_raw, 'approved-plan.json': original_plan_raw,
                 'authorization.json': authorization_raw}
        def required(name):
            raw = load_file(name)
            if type(raw) is not bytes or len(raw) > _EVIDENCE_BYTES:
                raise ValueError('invalid completed prefix file bytes or cap')
            if name in files and files[name] != raw:
                raise ValueError('completed prefix file changed during derivation')
            files[name] = raw
            return raw
        blobs = {}
        def load(reference):
            digest = _blob_reference(reference)
            raw = required(reference)
            if _sha(raw) != digest:
                raise ValueError('completed prefix blob SHA256 mismatch')
            blobs[digest] = raw
            return raw
        job = _job(approved, _sha(authorization_raw), home, original, plan,
                   copy.deepcopy(summary['initial_directory_bindings']),
                   copy.deepcopy(summary['initial_ready']))
        job = _original_completion_job(plan, job, load)
        # Validate safe domain spelling and original role paths BEFORE filenames.
        for field in ('project_roots', 'source_project_roots'):
            if type(plan[field]) is not dict:
                raise ValueError('original named project roots required')
            for name, root in plan[field].items():
                if (type(name) is not str or name == 'user'
                        or not m.engine.ID_PATTERN.fullmatch(name)):
                    raise ValueError('invalid original project name')
                _lexical_path(root)
        for name, domain in plan['destinations'].items():
            root, store = _lexical_path(domain['root']), _lexical_path(domain['store'])
            if (name == 'user' and (root != home or store != home / '.agents/learning/user')
                    or name != 'user' and (str(root) != plan['project_roots'][name]
                                          or store != root / '.session-learning')):
                raise ValueError('original prefix destination root/store mismatch')
        paths = _location_claims(plan, home, approved, original)
        _closed_binding_claims(job['initial_directory_bindings'], paths)
        m._shape(summary['domains'], set(job['domain_order']), 'completed prefix domains')
        expected, completed, evidence, baselines = copy.deepcopy(job), [], {}, None
        selected = None
        for name in job['domain_order']:
            row = summary['domains'][name]
            m._shape(row, set(job['domains'][name]), 'completed prefix row')
            if row['state'] == 'pending':
                break
            if progress and row['state'] == 'verified-no-write':
                if any(t['destination'] == name for r in plan['records'] for t in r['review']['targets']):
                    raise ValueError('verified-no-write requires no original reviewed targets')
                expected['phase'] = 'applying'
                expected['sequence'] += 1
                expected['domains'][name]['state'] = 'verified-no-write'
                completed.append(name)
                continue
            if row['state'] != 'committed' and not (prepared and row['state'] == 'prepared' and (completed or progress)):
                raise ValueError('only a clean completed writing prefix is supported')
            prepared_raw = required('domains/' + name + '/prepared.json')
            claim = _closed_json(prepared_raw, _EVIDENCE_BYTES)
            m._shape(claim, _PREARM_FIELDS, 'completed prefix preparation')
            if type(claim['destination']) is not str or claim['destination'] != name:
                raise ValueError('completed preparation must select the exact next store')
            value, originals, _ = _closed_prefix_prearm(
                prepared_raw, plan, job, load, tuple(completed))
            if baselines is None:
                baselines = originals
                views = {key: backend._baseline_bytes(plan, key, baseline)
                         for key, baseline in baselines.items()}
                review = m._validate_original_review(plan, plan,
                    baseline_files={key: view[0] for key, view in views.items()},
                    baseline_context={key: view[1] for key, view in views.items()})
                if not review['complete']:
                    raise ValueError('incomplete original prefix review: ' + '; '.join(review['errors']))
            elif originals != baselines:
                raise ValueError('completed prefix original baselines differ')
            # Replay preparation and commitment separately, never infer from
            # parity or trust a claimed sequence or logical receipt digest.
            expected['phase'] = 'applying'
            expected['sequence'] += 1
            expected['domains'][name].update(state='prepared', prepared_sha256=_sha(prepared_raw))
            evidence[name] = value
            if row['state'] == 'prepared':
                selected = name
                break
            committed_raw = required('domains/' + name + '/committed.json')
            receipt = _prefix_completion(prepared_raw, plan, job, value, originals, tuple(completed))
            _evidence_equal(_bounded_json(committed_raw, _EVIDENCE_BYTES), receipt,
                            'completed store receipt')
            expected['sequence'] += 1
            expected['domains'][name].update(state='committed', committed_sha256=_sha(committed_raw))
            completed.append(name)
            evidence[name] = value
        if not progress and (not completed or baselines is None):
            raise ValueError('recorded completed writing prefix required')
        if prepared and selected is None:
            raise ValueError('exact next prepared project store required')
        _evidence_equal(summary, expected, 'completed writing prefix envelope')
        return _CompletedStorePrefix((summary_raw, original_plan_raw, authorization_raw,
            tuple(sorted(files.items()))), plan, job, tuple(completed), evidence, baselines or {}, blobs,
            selected=selected)
    except (KeyError, TypeError, AttributeError, IndexError, UnicodeError, RecursionError) as exc:
        raise ValueError('malformed completed writing prefix') from exc


def _validate_completed_prefix_file_map(files, *, original_plan_raw,
        original_plan_path, home_dir, job_id):
    """NONPHYSICAL complete writing-prefix representation, never permission."""
    if type(files) is not dict or any(type(k) is not str or type(v) is not bytes
                                     for k, v in files.items()):
        raise ValueError('memory raw file map required')
    files = dict(files)
    def required(name):
        if name not in files:
            raise ValueError('missing completed prefix file: ' + name)
        return files[name]
    if required('approved-plan.json') != original_plan_raw:
        raise ValueError('completed prefix approved raw bytes differ')
    state = _derive_completed_store_prefix(summary_raw=required('job.json'),
        original_plan_raw=original_plan_raw, authorization_raw=required('authorization.json'),
        original_plan_path=original_plan_path, home=home_dir, job_id=job_id, load_file=required)
    if set(files) != {name for name, _ in state.closure[3]}:
        raise ValueError('unexpected or incomplete completed prefix file map')
    return state


def _acquire_completed_store_prefix(*, home_dir, job_id):
    """Dedicated read-only physical closure; old finite readers stay strict."""
    return _acquire_writing_store_prefix(home_dir=home_dir, job_id=job_id, prepared=False)


def _acquire_next_store_preparation(*, home_dir, job_id):
    """Closed completed prefix plus exactly one next prepared project store."""
    return _acquire_writing_store_prefix(home_dir=home_dir, job_id=job_id, prepared=True)


def _acquire_writing_store_prefix(*, home_dir, job_id, prepared, progress=False, recovery=False):
    backend._digest(job_id)
    home = _path(home_dir)
    jobpath = _base(home) / 'jobs' / job_id
    physical = {}
    def directory(path):
        _identity(path)
        info = path.lstat()
        if stat.S_IMODE(info.st_mode) != 0o700:
            raise ValueError('private directory permissions must be 0700')
        children = list(path.iterdir())
        if len(children) > MAX_ITEMS:
            raise ValueError('private prefix directory entry cap exceeded')
        physical[str(path)] = (info.st_dev, info.st_ino, info.st_mode, info.st_nlink)
        return children
    for path in (_base(home), _base(home) / 'jobs', jobpath):
        directory(path)
    if not progress:
        directory(jobpath / 'blobs')
        directory(jobpath / 'domains')
    checked_domains = set()
    def read(name, cap=_EVIDENCE_BYTES):
        if name.startswith('domains/'):
            parent = (jobpath / name).parent
            if parent not in checked_domains:
                directory(parent)  # Bound/verify each store tree before file acquisition.
                checked_domains.add(parent)
        raw, info = _read_checked(jobpath / name, cap, private=True)
        physical[str(jobpath / name)] = (info.st_dev, info.st_ino, info.st_mode, info.st_nlink)
        return raw
    summary_raw, rawplan, authraw = (read('job.json', JOB_BYTES),
        read('approved-plan.json', PLAN_BYTES), read('authorization.json', AUTH_BYTES))
    summary = _bounded_json(summary_raw, JOB_BYTES)
    m._shape(summary, JOB_FIELDS, 'completed prefix job')
    approved = backend._digest(summary['approved_plan_file_sha256'])
    auth = _authorization(authraw, approved, home, job_id, 'apply')
    if recovery:
        if type(summary['domains']) is not dict:
            raise ValueError('recovery domains mapping required')
        prepared = any(type(row) is dict and row.get('state') == 'prepared'
                       for row in summary['domains'].values())
    state = _derive_writing_store_prefix(summary_raw=summary_raw, original_plan_raw=rawplan,
        authorization_raw=authraw, original_plan_path=auth['original_plan_path'],
        home=home, job_id=job_id, load_file=read, prepared=prepared, progress=progress)
    completion = None
    if recovery and state.selected is not None:
        name = 'domains/' + state.selected + '/committed.json'
        if (jobpath / name).exists():
            completion = read(name)
            raw = dict(state.closure[3])['domains/' + state.selected + '/prepared.json']
            expected = _prefix_completion(raw, state.plan, state.original_job,
                state.evidence[state.selected], state.baselines, state.completed)
            if completion != m.engine._json_bytes(expected):
                raise ValueError('selected recovery completion exact raw bytes differ')
            files = dict(state.closure[3], **{name: completion})
            state = state._replace(closure=(*state.closure[:3], tuple(sorted(files.items()))))
    if state.evidence:
        _close_private_domain_tree(home, job_id, state.blobs, tuple(state.evidence))
        directory(jobpath / 'blobs')
        directory(jobpath / 'domains')
    else:
        _layout(_base(home), jobpath, state.original_job['initial_ready'])
        if state.original_job['initial_ready']['existed']:
            directory(jobpath / 'blobs')
    for name in state.evidence:
        path = jobpath / 'domains' / name
        directory(path)
        _private_directory(path, ('prepared.json',) if name == state.selected and completion is None
                           else ('prepared.json', 'committed.json'))
    ready, readyraw = _ready(home)
    _evidence_equal(ready, state.original_job['initial_ready'], 'unchanged initial readiness')
    if readyraw is not None and state.blobs[ready['raw_sha256']] != readyraw:
        raise ValueError('initial readiness raw bytes differ')
    if readyraw is not None:
        path = home / '.agents/learning/user/ready.json'
        raw, info = _read_checked(path, READY_BYTES)
        if raw != readyraw:
            raise ValueError('initial readiness changed during physical acquisition')
        physical[str(path)] = (info.st_dev, info.st_ino, info.st_mode, info.st_nlink)
    return state._replace(physical=tuple(sorted(physical.items())))


def _private_namespace(base):
    """Shared roots only, never a relaxation of an existing job's phase."""
    _identity(base)
    names = {p.name for p in base.iterdir()}
    if names - {'jobs', 'history'}:
        raise ValueError('unexpected private namespace')
    _private_directory(base, names)
    if 'history' in names:
        _identity(base / 'history')
        if stat.S_IMODE((base / 'history').lstat().st_mode) != 0o700:
            raise ValueError('private history directory permissions must be 0700')


class _ReadyFinalization(NamedTuple):
    store: _CompletedStorePrefix
    summary: dict
    level: int
    generation: Any
    files: tuple
    physical: tuple
    staged: tuple
    copied: tuple
    arm: tuple
    intent_raw: bytes
    result_raw: bytes
    pointer_raw: bytes


def _private_finalization_tree(home, job_id):
    """Bounded nofollow private acquisition, including empty/unknown nodes."""
    base = _base(home)
    _private_namespace(base)
    files, physical = {}, {}
    def directory(path):
        _identity(path)
        info = path.lstat()
        if stat.S_IMODE(info.st_mode) != 0o700:
            raise ValueError('private finalization directory permissions must be 0700')
        physical[str(path)] = (info.st_dev, info.st_ino, info.st_mode, info.st_nlink)
        children = list(path.iterdir())
        if len(children) > MAX_ITEMS:
            raise ValueError('private finalization fanout cap')
        return children
    def walk(path, depth=0):
        if depth > 32 or len(physical) > 100000:
            raise ValueError('private finalization tree cap')
        for child in directory(path):
            info = _path(child).lstat()
            if stat.S_ISDIR(info.st_mode):
                walk(child, depth + 1)
            else:
                relative = child.relative_to(base).as_posix()
                cap = PLAN_BYTES if relative.endswith('/approved-plan.json') else _EVIDENCE_BYTES
                raw, info = _read_checked(child, cap, private=True)
                files[relative] = raw
                physical[str(child)] = (info.st_dev, info.st_ino, info.st_mode, info.st_nlink)
    directory(base)
    for child in directory(base / 'jobs'):
        backend._digest(child.name)
        _identity(child)
        if stat.S_IMODE(child.lstat().st_mode) != 0o700:
            raise ValueError('private job directory permissions must be 0700')
    walk(base / 'jobs' / job_id)
    if (base / 'history').exists():
        walk(base / 'history')
    return files, physical


def _ready_finalization_tree(home, job_id):
    files, physical = _private_finalization_tree(home, job_id)
    ready = home / '.agents/learning/user/ready.json'
    _, info = _read_checked(ready, READY_BYTES)
    physical[str(ready)] = (info.st_dev, info.st_ino, info.st_mode, info.st_nlink)
    return files, physical


def _unready_finalization_tree(home, job_id):
    files, physical = _private_finalization_tree(home, job_id)
    ready = _path(home / '.agents/learning/user/ready.json')
    if ready.exists():
        _, info = _read_checked(ready, READY_BYTES)
        physical[str(ready)] = (info.st_dev, info.st_ino, info.st_mode, info.st_nlink)
    return files, physical


def _ready_control_model(state, pointer):
    """Independent expected snapshots from original review/completed proofs."""
    import copy
    job, plan = state.original_job, state.plan
    domains = {}
    for name in job['domain_order']:
        domain = plan['destinations'][name]
        after = state.evidence.get(name, {}).get('expected_after', domain)
        revision_domain = dict(domain, revision=m._hash(after['inventory']),
            context_sha256=m._hash(after['context_surfaces']))
        domains[name] = dict(inventory=after['inventory'],
            context_surfaces=after['context_surfaces'],
            import_revision=backend._revision(revision_domain),
            owned_directories=state.evidence.get(name, {}).get('owned_directories', []))
    pre: dict = dict(schema_version=1, source_inventory=plan['source_inventory'],
        historical_bindings=plan['historical_links'], domains=domains,
        directory_bindings=job['initial_directory_bindings'],
        history_pointer=dict(raw_sha256=None, raw_blob=None, ownership=None),
        readiness=dict(job['initial_ready'], ownership=None),
        forward_prefix=list(state.completed), inverse_prefix=[], controls={})
    pre_raw = _encode_transition_snapshot(pre)
    post = copy.deepcopy(pre)
    post['history_pointer'] = dict(raw_sha256=_sha(pointer),
        raw_blob='blobs/' + _sha(pointer), ownership='created-by-job')
    post['forward_prefix'].append('activate-history')
    post_raw = _encode_transition_snapshot(post)
    blobs = {'blobs/' + key: raw for key, raw in state.blobs.items()}
    for raw in (pointer, pre_raw, post_raw):
        blobs['blobs/' + _sha(raw)] = raw
    intent = dict(schema_version=1, kind='coordinator-control-intent-v1',
        job_id=job['job_id'], approved_plan_file_sha256=job['approved_plan_file_sha256'],
        authorization_sha256=job['authorization_sha256'], direction='forward',
        action='activate-history', operation_id=m._hash(['coordinator-control-v1',
            job['job_id'], 'forward', 'activate-history', _sha(pre_raw)]),
        rollback_intent_sha256=None, forward_control_result_sha256=None,
        target='private-history-active', ownership='created-by-job',
        expected_before_sha256=None, before_blob=None, expected_after_sha256=_sha(pointer),
        after_blob='blobs/' + _sha(pointer), expected_transition_sha256=_sha(pre_raw),
        directory_bindings=job['initial_directory_bindings'])
    args = dict(expected=intent, before_raw=None, after_raw=pointer,
        transition_raw=pre_raw, expected_transition=pre, blobs=blobs)
    intent_raw = _encode_forward_control_intent(**args)
    result = dict(schema_version=1, kind='coordinator-control-result-v1',
        job_id=job['job_id'], operation_id=intent['operation_id'], intent_sha256=_sha(intent_raw),
        observed_after_sha256=_sha(pointer), observed_transition_sha256=_sha(post_raw))
    result_raw = _encode_forward_control_result(expected=result, intent_raw=intent_raw,
        expected_intent=intent, before_raw=None, after_raw=pointer,
        transition_raw=pre_raw, expected_transition=pre, after_transition_raw=post_raw,
        expected_after_transition=post, blobs=blobs)
    arm = {'blobs/' + _sha(raw): raw for raw in (pointer, pre_raw, post_raw)}
    arm['controls/history/activate.intent.json'] = intent_raw
    return arm, intent_raw, result_raw


def _acquire_ready_finalization(*, home_dir, job_id):
    """Dedicated fixed initially-ready phase reader. No caller state permissions."""
    import copy
    import session_learning_effective_history as h
    backend._digest(job_id)
    home = _path(home_dir)
    files, physical = _ready_finalization_tree(home, job_id)
    prefix = 'jobs/' + job_id + '/'
    def read(name):
        try:
            return files[prefix + name]
        except KeyError as exc:
            raise ValueError('missing finalization file: ' + name) from exc
    summary = _bounded_json(read('job.json'), JOB_BYTES)
    m._shape(summary, JOB_FIELDS, 'finalization job')
    authraw, original_raw = read('authorization.json'), read('approved-plan.json')
    approved = backend._digest(summary['approved_plan_file_sha256'])
    auth = _authorization(authraw, approved, home, job_id, 'apply')
    # Replay the complete store prefix independently; later fields are checked
    # below, not fed into an old inspector with relaxed assertions.
    completed = copy.deepcopy(summary)
    completed['phase'] = 'applying'
    completed['sequence'] = sum(2 if row['state'] == 'committed' else 1
                                for row in summary['domains'].values())
    completed['history'] = dict(generation=None, contexts_sha256=None, state='absent')
    state = _derive_writing_store_prefix(summary_raw=m.engine._json_bytes(completed),
        original_plan_raw=original_raw, authorization_raw=authraw,
        original_plan_path=auth['original_plan_path'], home=home, job_id=job_id,
        load_file=read, prepared=False, progress=True)
    job = state.original_job
    if not job['initial_ready']['existed']:
        raise ValueError('initially-ready migration required; unready finalization unavailable')
    if tuple(job['domain_order']) != state.completed:
        raise ValueError('all stores must be complete before history finalization')
    ready, readyraw = _ready(home)
    _evidence_equal(ready, job['initial_ready'], 'initial ready unchanged')
    if readyraw != state.blobs[ready['raw_sha256']]:
        raise ValueError('initial ready bytes changed')
    built = h.derive_generation(state.plan, home=home, job_id=job_id,
        approved_plan_file_sha256=approved, predecessor_pointer_sha256=None)
    candidate = dict(built.files)
    pointer = candidate.pop('history/active.json')
    generation_prefix = 'history/generations/' + built.generation + '/'
    copied = {key: raw for key, raw in candidate.items() if key.startswith(generation_prefix)}
    staged = {prefix + 'history-staged/' + key[len(generation_prefix):]: raw
              for key, raw in copied.items()}
    source_blobs = {key: raw for key, raw in candidate.items() if key.startswith(prefix + 'blobs/')}
    arm, intentraw, resultraw = _ready_control_model(state, pointer)
    arm = {prefix + key: raw for key, raw in arm.items()}
    expected = {prefix + key: raw for key, raw in state.closure[3]}
    expected[prefix + 'job.json'] = read('job.json')
    h.preflight_file_union(expected, source_blobs, staged, copied, arm,
        {prefix + 'controls/history/activate.result.json': resultraw})
    stage_present = any(key.startswith(prefix + 'history-staged/') for key in files)
    copy_present = any(key.startswith('history/generations/') for key in files)
    armed = prefix + 'controls/history/activate.intent.json' in files
    resultname = prefix + 'controls/history/activate.result.json'
    result_present = resultname in files
    active = 'history/active.json' in files
    if stage_present:
        expected.update(source_blobs)
        expected.update(staged)
        if copy_present:
            expected.update(copied)
    elif copy_present:
        raise ValueError('generation copy without complete staging')
    if armed:
        if not stage_present or not copy_present:
            raise ValueError('history intent requires complete stage and generation copy')
        expected.update(arm)
    if active:
        if not armed or files['history/active.json'] != pointer:
            raise ValueError('unrelated or unowned active history; successor maintenance required')
        expected['history/active.json'] = pointer
    if result_present:
        if not armed or not active:
            raise ValueError('history result without owned activation')
        expected[resultname] = resultraw
    choices = []
    for level in range(4):
        value = copy.deepcopy(completed)
        if level:
            value['history'] = dict(generation=built.generation,
                contexts_sha256=built.contexts_sha256, state='staged' if level == 1 else 'active')
            value['sequence'] += level
            value['phase'] = 'applying' if level == 1 else 'history-durable' if level == 2 else 'finalized'
        if m._hash(value) == m._hash(summary):
            choices.append(level)
    if len(choices) != 1:
        raise ValueError('illegal ready finalization summary/evidence phase')
    level = choices[0]
    if ((level and not (stage_present and copy_present)) or (armed and not level)
            or (level >= 2 and not (result_present and active))):
        raise ValueError('finalization summary lacks phase evidence')
    if files != expected:
        raise ValueError('unknown partial or substituted finalization evidence')
    # Exact implicit directory closure. Empty or temporary trees are not gaps.
    directories = {str(_base(home)), str(_base(home) / 'jobs')}
    for name in expected:
        parent = (_base(home) / name).parent
        while parent != _base(home):
            directories.add(str(parent))
            parent = parent.parent
    actual_dirs = {name for name, info in physical.items() if stat.S_ISDIR(info[2])}
    if actual_dirs != directories:
        raise ValueError('unknown or incomplete finalization directory closure')
    return _ReadyFinalization(state, summary, level, built, tuple(sorted(files.items())),
        tuple(sorted(physical.items())), tuple(sorted(dict(source_blobs, **staged).items())),
        tuple(sorted(copied.items())), tuple(sorted(arm.items())), intentraw, resultraw, pointer)


def _read_ready_finalization_inputs(*, home_dir, job_id):
    value = _acquire_ready_finalization(home_dir=home_dir, job_id=job_id)
    files = dict(value.files)
    prefix = 'jobs/' + job_id + '/'
    return tuple(files[prefix + name] for name in ('job.json', 'approved-plan.json', 'authorization.json'))


def _revalidate_ready_finalization_authority(**locators):
    if type(locators.get('action')) is not str or locators['action'] not in {'apply', 'resume'}:
        raise ValueError('explicit forward migration action required')
    return _authority_inputs(**locators, reader=_read_ready_finalization_inputs)


def _unready_publish_model(state, pointer, *, readiness_rows=()):
    """Exact absent-ready control from retained originals and owned store pins."""
    import copy
    job = state.original_job
    if job['initial_ready'] != dict(existed=False, raw_sha256=None, raw_blob=None):
        raise ValueError('publish-ready requires independently derived initial absence')
    if 'user' in state.evidence:
        if readiness_rows:
            raise ValueError('writing USER cannot add readiness-only ownership')
    else:
        _owned_lock_binding(state.plan, job, state.baselines, 'user', None, readiness_rows)
    history_arm, history_intent, history_result = _ready_control_model(state, pointer)
    history = _closed_json(history_result, _EVIDENCE_BYTES)
    pre = _closed_json(history_arm['blobs/' + history['observed_transition_sha256']], _EVIDENCE_BYTES)
    bindings = dict(initial=job['initial_directory_bindings'],
        stores={name: state.evidence[name]['owned_directories'] for name in state.completed
                if name in state.evidence})
    if 'user' not in state.evidence:
        bindings['stores']['user'] = list(readiness_rows)
        user = pre['domains']['user']
        user['owned_directories'] = list(readiness_rows)
        if state.plan['destinations']['user']['inventory'] == [dict(path='.', kind='absent')]:
            user['inventory'] = [dict(path='.', kind='directory')]
            domain = dict(state.plan['destinations']['user'], revision=m._hash(user['inventory']))
            user['import_revision'] = backend._revision(domain)
    pre['directory_bindings'] = bindings
    pre['controls'] = {'activate-history': dict(intent_sha256=_sha(history_intent),
                                              result_sha256=_sha(history_result))}
    ready = m.engine._json_bytes(m.engine.USER_STORE_READY)
    pre_raw = _encode_transition_snapshot(pre)
    post = copy.deepcopy(pre)
    post['readiness'] = dict(existed=True, raw_sha256=_sha(ready),
        raw_blob='blobs/' + _sha(ready), ownership='created-by-job')
    user = post['domains']['user']
    user['inventory'] = sorted(user['inventory'] + [dict(path='ready.json', kind='file',
        sha256=_sha(ready))], key=lambda row: row['path'])
    domain = dict(state.plan['destinations']['user'], revision=m._hash(user['inventory']),
                  context_sha256=m._hash(user['context_surfaces']))
    user['import_revision'] = backend._revision(domain)
    post['forward_prefix'].append('publish-ready')
    intent = dict(schema_version=1, kind='coordinator-control-intent-v1',
        job_id=job['job_id'], approved_plan_file_sha256=job['approved_plan_file_sha256'],
        authorization_sha256=job['authorization_sha256'], direction='forward', action='publish-ready',
        operation_id=m._hash(['coordinator-control-v1', job['job_id'], 'forward',
                             'publish-ready', _sha(pre_raw)]),
        rollback_intent_sha256=None, forward_control_result_sha256=None,
        target='user-ready', ownership='created-by-job', expected_before_sha256=None,
        before_blob=None, expected_after_sha256=_sha(ready), after_blob='blobs/' + _sha(ready),
        expected_transition_sha256=_sha(pre_raw), directory_bindings=bindings)
    blobs = {'blobs/' + key: raw for key, raw in state.blobs.items()}
    blobs.update({key: raw for key, raw in history_arm.items() if key.startswith('blobs/')})
    blobs.update({'blobs/' + _sha(raw): raw for raw in (ready, pre_raw)})
    intent_raw = _encode_forward_control_intent(expected=intent, before_raw=None,
        after_raw=ready, transition_raw=pre_raw, expected_transition=pre, blobs=blobs)
    post['controls']['publish-ready'] = dict(intent_sha256=_sha(intent_raw))
    post_raw = _encode_transition_snapshot(post)
    blobs['blobs/' + _sha(post_raw)] = post_raw
    result = dict(schema_version=1, kind='coordinator-control-result-v1', job_id=job['job_id'],
        operation_id=intent['operation_id'], intent_sha256=_sha(intent_raw),
        observed_after_sha256=_sha(ready), observed_transition_sha256=_sha(post_raw))
    result_raw = _encode_forward_control_result(expected=result, intent_raw=intent_raw,
        expected_intent=intent, before_raw=None, after_raw=ready, transition_raw=pre_raw,
        expected_transition=pre, after_transition_raw=post_raw,
        expected_after_transition=post, blobs=blobs)
    arm = {'blobs/' + _sha(raw): raw for raw in (ready, pre_raw, post_raw)}
    arm['controls/readiness/publish.intent.json'] = intent_raw
    return arm, intent_raw, result_raw, ready


def _unready_summary(state, generation, level):
    import copy
    value = copy.deepcopy(_bounded_json(state.closure[0], JOB_BYTES))
    if level:
        value['sequence'] += level
        value['history'] = dict(generation=generation.generation,
            contexts_sha256=generation.contexts_sha256, state='staged' if level == 1 else 'active')
        value['phase'] = 'applying' if level == 1 else 'finalized' if level == 5 else 'history-durable'
    if level >= 3:
        value['readiness'] = dict(created_by_job=level >= 4, expected_before_sha256=None,
            expected_after_sha256=_sha(m.engine._json_bytes(m.engine.USER_STORE_READY)),
            state='published' if level >= 4 else 'prepared')
    return value


def _original_unwritten_baselines(plan):
    """Read ONLY enumerated unchanged original bytes, never capture an aftertree.

    The caller must separately prove the complete real control/world and pins.
    This has no persistence or source-overlay authority.
    """
    baselines = {}
    for name, domain in plan['destinations'].items():
        files = []
        for row in domain['inventory']:
            if row['kind'] == 'file':
                raw = _read(_path(Path(domain['store']) / row['path']), PLAN_BYTES)
                if _sha(raw) != row['sha256']:
                    raise ValueError('unchanged original canonical bytes changed')
                files.append(dict(path=row['path'], raw=raw))
        context = []
        for token, digest in domain['context_surfaces']:
            path = _path(Path(domain['root']) / token)
            raw = _read(path, PLAN_BYTES) if digest is not None else None
            if (digest is None and path.exists()) or (raw is not None and _sha(raw) != digest):
                raise ValueError('unchanged original context changed')
            context.append(dict(path=token, raw=raw))
        baseline = dict(schema_version=1, destination=name, store=domain['store'],
                        files=files, context=context)
        backend._baseline_bytes(plan, name, baseline)
        baselines[name] = baseline
    return baselines


def _unready_readiness_rows(state):
    """Claims only from an already closed exact readiness arm."""
    if 'user' in state.store.evidence:
        return None
    prefix = 'jobs/' + state.store.original_job['job_id'] + '/'
    raw = dict(state.files).get(prefix + 'controls/readiness/publish.intent.json')
    return None if raw is None else _closed_json(raw, _EVIDENCE_BYTES)['directory_bindings']['stores']['user']


def _acquire_unready_finalization(*, home_dir, job_id):
    """Closed initially-unready reader; no caller world permissions."""
    import copy
    import session_learning_effective_history as h
    backend._digest(job_id)
    home = _path(home_dir)
    files, physical = _unready_finalization_tree(home, job_id)
    prefix = 'jobs/' + job_id + '/'
    def read(name):
        try:
            return files[prefix + name]
        except KeyError as exc:
            raise ValueError('missing finalization file: ' + name) from exc
    summary = _bounded_json(read('job.json'), JOB_BYTES)
    m._shape(summary, JOB_FIELDS, 'finalization job')
    authraw, original_raw = read('authorization.json'), read('approved-plan.json')
    approved = backend._digest(summary['approved_plan_file_sha256'])
    auth = _authorization(authraw, approved, home, job_id, 'apply')
    # Replay the complete store prefix independently; later fields are checked
    # below, not fed into an old inspector with relaxed assertions.
    completed = copy.deepcopy(summary)
    completed['phase'] = 'applying'
    completed['sequence'] = sum(2 if row['state'] == 'committed' else 1
                                for row in summary['domains'].values())
    completed['history'] = dict(generation=None, contexts_sha256=None, state='absent')
    completed['readiness'] = dict(created_by_job=False, expected_before_sha256=None,
                                  expected_after_sha256=None, state='unchanged')
    state = _derive_writing_store_prefix(summary_raw=m.engine._json_bytes(completed),
        original_plan_raw=original_raw, authorization_raw=authraw,
        original_plan_path=auth['original_plan_path'], home=home, job_id=job_id,
        load_file=read, prepared=False, progress=True)
    job = state.original_job
    if job['initial_ready'] != dict(existed=False, raw_sha256=None, raw_blob=None):
        raise ValueError('initially-unready migration required')
    if any(row['path'] == 'ready.json' for row in state.plan['destinations']['user']['inventory']):
        raise ValueError('original inventory contradicts initial ready absence')
    if tuple(job['domain_order']) != state.completed:
        raise ValueError('all stores must be complete before finalization')
    if not state.evidence:
        state = state._replace(baselines=_original_unwritten_baselines(state.plan))
    built = h.derive_generation(state.plan, home=home, job_id=job_id,
        approved_plan_file_sha256=approved, predecessor_pointer_sha256=None)
    candidate = dict(built.files)
    pointer = candidate.pop('history/active.json')
    generation_prefix = 'history/generations/' + built.generation + '/'
    copied = {key: raw for key, raw in candidate.items() if key.startswith(generation_prefix)}
    staged = {prefix + 'history-staged/' + key[len(generation_prefix):]: raw
              for key, raw in copied.items()}
    source_blobs = {key: raw for key, raw in candidate.items() if key.startswith(prefix + 'blobs/')}
    arm, intentraw, resultraw = _ready_control_model(state, pointer)
    ready_intent_name = prefix + 'controls/readiness/publish.intent.json'
    readiness_rows = []
    if ready_intent_name in files and 'user' not in state.evidence:
        claim = _closed_json(files[ready_intent_name], _EVIDENCE_BYTES)
        try:
            readiness_rows = claim['directory_bindings']['stores']['user']
        except (KeyError, TypeError) as exc:
            raise ValueError('complete readiness directory claims required') from exc
    if ready_intent_name in files or 'user' in state.evidence:
        readyarm, _, readyresult, readyraw = _unready_publish_model(state, pointer,
            readiness_rows=readiness_rows)
        readyarm = {prefix + key: raw for key, raw in readyarm.items()}
    else:
        # An UNARMED N+3 still demands original roots. Never invent future
        # inode-bearing claims merely to compute a possible arm.
        readyarm, readyresult = {}, b''
        readyraw = m.engine._json_bytes(m.engine.USER_STORE_READY)
    arm = {prefix + key: raw for key, raw in arm.items()}
    expected = {prefix + key: raw for key, raw in state.closure[3]}
    expected[prefix + 'job.json'] = read('job.json')
    h.preflight_file_union(expected, source_blobs, staged, copied, arm,
        {prefix + 'controls/history/activate.result.json': resultraw}, readyarm,
        {prefix + 'controls/readiness/publish.result.json': readyresult})
    stage_present = any(key.startswith(prefix + 'history-staged/') for key in files)
    copy_present = any(key.startswith('history/generations/') for key in files)
    armed = prefix + 'controls/history/activate.intent.json' in files
    resultname = prefix + 'controls/history/activate.result.json'
    result_present = resultname in files
    active = 'history/active.json' in files
    if stage_present:
        expected.update(source_blobs)
        expected.update(staged)
        if copy_present:
            expected.update(copied)
    elif copy_present:
        raise ValueError('generation copy without complete staging')
    if armed:
        if not stage_present or not copy_present:
            raise ValueError('history intent requires complete stage and generation copy')
        expected.update(arm)
    if active:
        if not armed or files['history/active.json'] != pointer:
            raise ValueError('unrelated or unowned active history; successor maintenance required')
        expected['history/active.json'] = pointer
    if result_present:
        if not armed or not active:
            raise ValueError('history result without owned activation')
        expected[resultname] = resultraw
    ready_intent = prefix + 'controls/readiness/publish.intent.json'
    ready_result = prefix + 'controls/readiness/publish.result.json'
    ready_armed, ready_recorded = ready_intent in files, ready_result in files
    observed_ready, observed_raw = _ready(home)
    if ready_armed:
        if not (result_present and active):
            raise ValueError('readiness requires durable history result')
        expected.update(readyarm)
    if observed_ready['existed']:
        if not ready_armed or observed_raw != readyraw:
            raise ValueError('unowned or substituted user readiness')
    if ready_recorded:
        if not ready_armed or not observed_ready['existed']:
            raise ValueError('readiness result without owned publication')
        expected[ready_result] = readyresult
    choices = [level for level in range(6)
               if m._hash(_unready_summary(state, built, level)) == m._hash(summary)]
    if len(choices) != 1:
        raise ValueError('illegal ready finalization summary/evidence phase')
    level = choices[0]
    if ((level and not (stage_present and copy_present)) or (armed and not level)
            or (level >= 2 and not (result_present and active))):
        raise ValueError('finalization summary lacks phase evidence')
    if ((ready_armed and level < 3) or (level >= 4 and not ready_recorded)
            or (observed_ready['existed'] and level < 3)):
        raise ValueError('readiness summary lacks exact phase evidence')
    if files != expected:
        raise ValueError('unknown partial or substituted finalization evidence')
    # Exact implicit directory closure. Empty or temporary trees are not gaps.
    directories = {str(_base(home)), str(_base(home) / 'jobs')}
    for name in expected:
        parent = (_base(home) / name).parent
        while parent != _base(home):
            directories.add(str(parent))
            parent = parent.parent
    actual_dirs = {name for name, info in physical.items() if stat.S_ISDIR(info[2])}
    if actual_dirs != directories:
        raise ValueError('unknown or incomplete finalization directory closure')
    paths = _locations(state.plan, home, approved, _path(auth['original_plan_path']))
    _check_completed_store_bindings(state.plan, job, state.baselines, paths,
        state.completed, state.evidence,
        _readiness_rows=readiness_rows if ready_armed and 'user' not in state.evidence else None)
    return _ReadyFinalization(state, summary, level, built, tuple(sorted(files.items())),
        tuple(sorted(physical.items())), tuple(sorted(dict(source_blobs, **staged).items())),
        tuple(sorted(copied.items())), tuple(sorted(arm.items())), intentraw, resultraw, pointer)


def _read_unready_finalization_inputs(*, home_dir, job_id):
    value = _acquire_unready_finalization(home_dir=home_dir, job_id=job_id)
    files = dict(value.files)
    prefix = 'jobs/' + job_id + '/'
    return tuple(files[prefix + name] for name in ('job.json', 'approved-plan.json', 'authorization.json'))


def _revalidate_unready_finalization_authority(**locators):
    if type(locators.get('action')) is not str or locators['action'] not in {'apply', 'resume'}:
        raise ValueError('explicit forward migration action required')
    return _authority_inputs(**locators, reader=_read_unready_finalization_inputs)


def _read_completed_store_inputs(*, home_dir, job_id):
    return _acquire_completed_store_prefix(home_dir=home_dir, job_id=job_id).closure


def _read_next_store_inputs(*, home_dir, job_id):
    return _acquire_next_store_preparation(home_dir=home_dir, job_id=job_id).closure


def _revalidate_next_store_authority(*, home_dir, job_id, approved_plan_file_sha256,
                                    authorization_file, action):
    if type(action) is not str or action not in {'apply', 'resume'}:
        raise ValueError('explicit forward next store action required')
    return _authority_inputs(home_dir=home_dir, job_id=job_id,
        approved_plan_file_sha256=approved_plan_file_sha256,
        authorization_file=authorization_file, action=action, reader=_read_next_store_inputs)


def _revalidate_completed_store_authority(*, home_dir, job_id, approved_plan_file_sha256,
                                        authorization_file, action):
    if type(action) is not str or action not in {'apply', 'resume'}:
        raise ValueError('explicit forward completed prefix action required')
    return _authority_inputs(home_dir=home_dir, job_id=job_id,
        approved_plan_file_sha256=approved_plan_file_sha256,
        authorization_file=authorization_file, action=action, reader=_read_completed_store_inputs)


def _check_completed_store_bindings(plan, job, baselines, paths, completed, evidence,
                                    *, _readiness_rows=None):
    """Independently validate each original/owned closure, THEN all-role union."""
    _, anchors = _original_directory_facts(plan, job, baselines)
    identities = {pair: path for path, pair in anchors.items()}
    union = []
    for name in completed:
        if not any(t['destination'] == name for r in plan['records'] for t in r['review']['targets']):
            if name in evidence:
                raise ValueError('no-write store cannot have ownership evidence')
            continue
        prepared = backend._prepare_domain(plan, job['approved_plan_file_sha256'], name,
                                           baseline=baselines[name])
        _, rows = _owned_lock_binding(plan, job, baselines, name, prepared,
                                      evidence[name]['owned_directories'])
        for row in rows:
            path, pair = Path(row['path']), (row['device'], row['inode'])
            if path in anchors or pair in identities:
                raise ValueError('cross-store owned directory alias or overlap')
            anchors[path], identities[pair] = pair, path
            union.append(row)
    if _readiness_rows is not None:
        if 'user' in evidence:
            raise ValueError('readiness rows cannot replace writing evidence')
        _, rows = _owned_lock_binding(plan, job, baselines, 'user', None, _readiness_rows)
        for row in rows:
            path, pair = Path(row['path']), (row['device'], row['inode'])
            if path in anchors or pair in identities:
                raise ValueError('readiness directory alias or overlap')
            anchors[path], identities[pair] = pair, path
            union.append(row)
    _check_directory_appearances(job['initial_directory_bindings'], paths, union)
    for path, pair in anchors.items():
        mode = _path(path).lstat().st_mode
        if not mode & 0o444 or not mode & 0o111 or _identity(path) != pair:
            raise ValueError('original or owned prefix anchor changed or unreadable')
    return union


def _acquire_store_recovery(*, home_dir, job_id):
    """Fixed recovery closure; no relaxation of existing finite/clean readers."""
    return _acquire_writing_store_prefix(home_dir=home_dir, job_id=job_id,
        prepared=False, progress=True, recovery=True)


def _read_store_recovery_inputs(*, home_dir, job_id):
    return _acquire_store_recovery(home_dir=home_dir, job_id=job_id).closure


def _revalidate_store_recovery_authority(*, home_dir, job_id, approved_plan_file_sha256,
                                       authorization_file, action):
    if type(action) is not str or action != 'resume':
        raise ValueError('explicit migration resume action required')
    return _authority_inputs(home_dir=home_dir, job_id=job_id,
        approved_plan_file_sha256=approved_plan_file_sha256,
        authorization_file=authorization_file, action=action, reader=_read_store_recovery_inputs)


def _revalidate_store_recording_authority(*, home_dir, job_id, approved_plan_file_sha256,
                                        authorization_file, action):
    """Fixed missing-summary closure used only by the live completion body."""
    if type(action) is not str or action not in {'apply', 'resume'}:
        raise ValueError('explicit forward completion recording action required')
    return _authority_inputs(home_dir=home_dir, job_id=job_id,
        approved_plan_file_sha256=approved_plan_file_sha256,
        authorization_file=authorization_file, action=action, reader=_read_store_recovery_inputs)


def _acquire_store_progress(*, home_dir, job_id):
    """Fixed clean acquisition: C1, pristine no-write, or mixed complete prefix."""
    return _acquire_writing_store_prefix(home_dir=home_dir, job_id=job_id,
                                         prepared=False, progress=True)


def _acquire_store_progress_preparation(*, home_dir, job_id):
    return _acquire_writing_store_prefix(home_dir=home_dir, job_id=job_id,
                                         prepared=True, progress=True)


def _read_store_progress_inputs(*, home_dir, job_id):
    return _acquire_store_progress(home_dir=home_dir, job_id=job_id).closure


def _read_store_progress_preparation_inputs(*, home_dir, job_id):
    return _acquire_store_progress_preparation(home_dir=home_dir, job_id=job_id).closure


def _revalidate_store_progress_authority(*, home_dir, job_id, approved_plan_file_sha256,
                                        authorization_file, action):
    if type(action) is not str or action not in {'apply', 'resume'}:
        raise ValueError('explicit forward store progress action required')
    return _authority_inputs(home_dir=home_dir, job_id=job_id,
        approved_plan_file_sha256=approved_plan_file_sha256,
        authorization_file=authorization_file, action=action, reader=_read_store_progress_inputs)


def _revalidate_store_progress_preparation_authority(*, home_dir, job_id, approved_plan_file_sha256,
                                                    authorization_file, action):
    if type(action) is not str or action not in {'apply', 'resume'}:
        raise ValueError('explicit forward store progress action required')
    return _authority_inputs(home_dir=home_dir, job_id=job_id,
        approved_plan_file_sha256=approved_plan_file_sha256,
        authorization_file=authorization_file, action=action,
        reader=_read_store_progress_preparation_inputs)


def _validate_store_progress_file_map(files, *, original_plan_raw,
                                     original_plan_path, home_dir, job_id, prepared=False):
    """Pure mixed-prefix replay; no caller-supplied originals or world proof."""
    if type(files) is not dict or any(type(k) is not str or type(v) is not bytes
                                     for k, v in files.items()):
        raise ValueError('memory raw file map required')
    def required(name):
        if name not in files:
            raise ValueError('missing store progress file: ' + name)
        return files[name]
    if required('approved-plan.json') != original_plan_raw:
        raise ValueError('store progress approved raw bytes differ')
    state = _derive_writing_store_prefix(summary_raw=required('job.json'),
        original_plan_raw=original_plan_raw, authorization_raw=required('authorization.json'),
        original_plan_path=original_plan_path, home=home_dir, job_id=job_id,
        load_file=required, prepared=prepared, progress=True)
    if dict(state.closure[3]) != files:
        raise ValueError('unexpected or incomplete store progress file map')
    return state


def _read_domain_inputs(*, home_dir, job_id):
    """Shared retained domain acquisition; fixed readers close phase/layout.

    This intermediate observation is not authority, world proof or a writer.
    Reconstruct originals before decoding evidence; never coerce mutable progress.
    """
    backend._digest(job_id)
    home = _path(home_dir)
    base = _base(home)
    jobpath = base / 'jobs' / job_id
    jobraw = _read(jobpath / 'job.json', JOB_BYTES, private=True)
    value = _bounded_json(jobraw, JOB_BYTES)
    m._shape(value, JOB_FIELDS, 'job')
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
    ready, readyraw = _ready(home)
    expected = _job(approved, authsha, home, original, plan, value['initial_directory_bindings'], ready)
    destination = expected['domain_order'][0]
    preparedraw = _read(jobpath / 'domains' / destination / 'prepared.json', _EVIDENCE_BYTES, private=True)
    referenced = {}
    def load_blob(reference):
        digest = _blob_reference(reference)
        if digest not in referenced:
            content = _read(jobpath / reference, _EVIDENCE_BYTES, private=True)
            if _sha(content) != digest:
                raise ValueError('private blob SHA256 mismatch')
            referenced[digest] = content
        return referenced[digest]
    _decode_prearm(preparedraw, plan, expected, load_blob)
    if readyraw is not None and load_blob(ready['raw_blob']) != readyraw:
        raise ValueError('initial readiness blob differs')
    return (jobraw, rawplan, authraw, preparedraw), expected, plan, referenced, load_blob


def _close_domain_layout(home, job_id, referenced):
    """Fixed original USER layout; never admits a PROJECT phase."""
    _close_private_domain_tree(home, job_id, referenced, ('user',))


def _close_private_domain_tree(home, job_id, referenced, names):
    """Shared physical directories; fixed readers select exact closed names."""
    base = _base(home)
    jobpath = base / 'jobs' / job_id
    # Shared namespace only; each old per-job reader remains phase-exact.
    _private_namespace(base)
    jobs = base / 'jobs'
    _identity(jobs)
    if stat.S_IMODE(jobs.lstat().st_mode) != 0o700:
        raise ValueError('private directory permissions must be 0700')
    children = list(jobs.iterdir())
    if len(children) > MAX_ITEMS:
        raise ValueError('private job entry cap exceeded')
    for child in children:
        backend._digest(child.name)
        _identity(child)
        if stat.S_IMODE(child.lstat().st_mode) != 0o700:
            raise ValueError('private directory permissions must be 0700')
    _private_directory(jobpath, ['approved-plan.json', 'authorization.json', 'job.json', 'blobs', 'domains'])
    _private_directory(jobpath / 'blobs', referenced)
    _private_directory(jobpath / 'domains', names)


def _armed_summary(original, prepared_raw):
    import copy
    value = copy.deepcopy(original)
    value['phase'], value['sequence'] = 'applying', 1
    value['domains']['user'].update(state='prepared', prepared_sha256=_sha(prepared_raw))
    return value


def _read_forward_inputs(*, home_dir, job_id):
    """Close exactly original C1 or one private armed domain; no world waiver."""
    backend._digest(job_id)
    home = _path(home_dir)
    jobpath = _base(home) / 'jobs' / job_id
    value = _bounded_json(_read(jobpath / 'job.json', JOB_BYTES, private=True), JOB_BYTES)
    m._shape(value, JOB_FIELDS, 'job')
    if value['phase'] == 'prepared':
        return (*_read_prepared_inputs(home_dir=home, job_id=job_id), None)
    inputs, original, _, referenced, _ = _read_domain_inputs(home_dir=home, job_id=job_id)
    _evidence_equal(_bounded_json(inputs[0], JOB_BYTES), _armed_summary(original, inputs[3]),
                    'armed job envelope')
    _close_domain_layout(home, job_id, referenced)
    _private_directory(jobpath / 'domains/user', ['prepared.json'])
    return inputs


def _read_completion_inputs(*, home_dir, job_id):
    """Fixed P0/A1/U2 closure, not current-world or creation-provenance proof.

    U2 is only USER committed, still applying, with no history/ready progress.
    Partial files and temporary summaries are refused, never repaired/adopted.
    """
    backend._digest(job_id)
    home = _path(home_dir)
    jobpath = _base(home) / 'jobs' / job_id
    value = _bounded_json(_read(jobpath / 'job.json', JOB_BYTES, private=True), JOB_BYTES)
    m._shape(value, JOB_FIELDS, 'job')
    if value['phase'] == 'prepared' or value['sequence'] == 1:
        return (*_read_forward_inputs(home_dir=home, job_id=job_id), None)
    inputs, original, plan, referenced, load_blob = _read_domain_inputs(home_dir=home, job_id=job_id)
    committed = _read(jobpath / 'domains/user/committed.json', _EVIDENCE_BYTES, private=True)
    _decode_private_completion(committed, inputs[3], plan, original, load_blob)
    expected = _armed_summary(original, inputs[3])
    expected['sequence'] = 2
    expected['domains']['user'].update(state='committed', committed_sha256=_sha(committed))
    _evidence_equal(_bounded_json(inputs[0], JOB_BYTES), expected, 'USER committed job envelope')
    _close_domain_layout(home, job_id, referenced)
    _private_directory(jobpath / 'domains/user', ['prepared.json', 'committed.json'])
    return (*inputs, committed)


def _revalidate_completion_authority(*, home_dir, job_id, approved_plan_file_sha256,
                                     authorization_file, action):
    if type(action) is not str or action not in {'apply', 'resume'}:
        raise ValueError('explicit forward completion action required')
    return _authority_inputs(home_dir=home_dir, job_id=job_id,
        approved_plan_file_sha256=approved_plan_file_sha256,
        authorization_file=authorization_file, action=action, reader=_read_completion_inputs)


class _OriginalPrearm(NamedTuple):
    """Copied original facts, not creation provenance or a lock capability."""
    inputs: _AuthorityInputs
    plan: dict
    job: dict
    baselines: dict
    identities: list
    prepared: dict


def _capture_original_prearm(*, original_raw, approved_plan_file_sha256, transition, home_dir,
                             destination, job_id, authorization_file, action):
    """Fresh original clean IO, before any canonical-parent existence gate.

    All maps are private copies. Missing canonical directories remain absent;
    this observation neither permits their creation nor waives a future check.
    """
    import copy
    inputs = _revalidate_forward_authority(home_dir=home_dir, job_id=job_id,
        approved_plan_file_sha256=approved_plan_file_sha256,
        authorization_file=authorization_file, action=action)
    if action not in {'apply', 'resume'}:
        raise ValueError('explicit forward prearm action required')
    if type(original_raw) is not bytes or original_raw != inputs.original_raw:
        raise ValueError('supplied original raw bytes differ from immutable authority')
    transition = copy.deepcopy(transition)
    validated = m._validate_transition(original_raw, approved_plan_file_sha256,
                                        transition, home_dir=home_dir)
    if validated.completed:
        raise ValueError('job-owned physical prefix proof missing; cannot arm observed logical prefix')
    if type(destination) is not str or destination != validated.domain_order[0]:
        raise ValueError('only the exact next domain may be armed')
    plan = m._json(original_raw)
    job = _bounded_json(inputs.job_raw, JOB_BYTES)
    home = _path(home_dir)
    paths = _locations(plan, home, approved_plan_file_sha256,
                       _path(inputs.original_plan_path), _path(inputs.authorization_file))
    _check_bindings(job['initial_directory_bindings'], paths)
    backend._physical_transition_inputs(plan, approved_plan_file_sha256, transition)
    # Capture only in the freshly proven original world. No postscaffold or
    # poststate capture, and no live fallback for a missing caller preimage.
    baselines = {}
    for name in plan['destinations']:
        supplied = backend._baseline_bytes(plan, name, transition['baselines'][name])
        actual = backend._capture_baseline(plan, name)
        if backend._baseline_bytes(plan, name, actual) != supplied:
            raise ValueError('original baseline changed')
        baselines[name] = actual
    domain = plan['destinations'][destination]
    if not any(t['destination'] == destination for r in plan['records'] for t in r['review']['targets']):
        raise ValueError('verified-no-write domain is not armed')
    prepared = backend._prepare_domain(plan, approved_plan_file_sha256, destination,
                                       baseline=baselines[destination])
    confinement = Path(domain['store'] if destination == 'user' else domain['root'])
    files, context = backend._baseline_bytes(plan, destination, baselines[destination])
    originals = {Path(domain['store']) / name: raw for name, raw in files.items()}
    originals.update({Path(domain['root']) / name: raw for name, raw in context.items()})
    identities = []
    # The same pure closure checks ALL candidates, including ineffective guards.
    _scaffold_paths(plan, job, baselines, destination, prepared)
    for path, after in sorted(prepared['changes'].items()):
        _path(path)
        try:
            before, info = _read_checked(path, PLAN_BYTES)
        except FileNotFoundError:
            before, info = None, None
        if before != originals.get(path):
            raise ValueError('actual target preimage differs from original baseline')
        if before != after:
            identities.append(dict(relative_to_confinement=path.relative_to(confinement).as_posix(),
                device=None if info is None else info.st_dev,
                inode=None if info is None else info.st_ino))
    return _OriginalPrearm(inputs, plan, job, baselines, identities, prepared)


def _fresh_prearm(*, original_raw, approved_plan_file_sha256, transition, home_dir,
                  destination, job_id, authorization_file, action):
    """Old existing-root/all-candidate-parent preflight, without canonical effects."""
    observed = _capture_original_prearm(original_raw=original_raw,
        approved_plan_file_sha256=approved_plan_file_sha256, transition=transition,
        home_dir=home_dir, destination=destination, job_id=job_id,
        authorization_file=authorization_file, action=action)
    binding = observed.job['initial_directory_bindings']['canonical-lock:' + destination]
    if not binding['existed']:
        raise ValueError('canonical scaffolding requires C4b.2 exclusive ownership')
    for path in observed.prepared['changes']:
        _identity(path.parent)
    return observed[:5]


def _persist_domain_prearm(*, original_raw, approved_plan_file_sha256, transition,
                           home_dir, destination, job_id, authorization_file, action):
    """Persist evidence only, never lock/create/write a canonical destination.

    Zero-target domains explicitly refuse (verified-no-write, not a fabricated
    empty journal). Complete exact retries revalidate all inputs and write
    nothing. Interrupted private artifacts remain fail-closed maintenance state.
    """
    import copy
    import uuid
    # Snapshot caller protocol, not filesystem state, before repeated validation.
    transition = copy.deepcopy(transition)
    kwargs = dict(original_raw=original_raw,
        approved_plan_file_sha256=approved_plan_file_sha256, transition=transition,
        home_dir=home_dir, destination=destination, job_id=job_id,
        authorization_file=authorization_file, action=action)
    initial = _fresh_prearm(**kwargs)
    home = _path(home_dir)
    base, jobpath = _base(home), _base(home) / 'jobs' / job_id
    with _ownership(base):
        inputs, plan, job, baselines, identities = _fresh_prearm(**kwargs)
        if inputs != initial[0]:
            raise ValueError('private authority changed under ownership')
        existing = _read_forward_inputs(home_dir=home, job_id=job_id)[3]
        transaction_id = uuid.uuid4().hex if existing is None else _closed_json(existing, _EVIDENCE_BYTES)['transaction_id']
        value, blobs = _evidence(plan, job, baselines, destination, transaction_id, identities)
        raw = m.engine._json_bytes(value)
        _closed_json(raw, _EVIDENCE_BYTES)
        if existing is not None:
            if raw != existing:
                raise ValueError('fresh prearm differs from immutable persisted evidence')
            return existing
        return _write_prearm_files(home=home, jobpath=jobpath, plan=plan, job=job,
                                   value=value, blobs=blobs)


def _fresh_owned_prewrite(*, frozen, owned, transition, authority):
    """Shared actual prewrite proof; no acquisition, recapture, or write grant.

    Controller passes original memory-owned facts. The private publisher may
    reconstruct facts only from its exact persisted closed prearm while that
    SAME actual context remains held. No arbitrary tree-reader injection.
    """
    original_raw = frozen.inputs.original_raw
    approved_plan_file_sha256 = frozen.inputs.approved_plan_file_sha256
    home = _path(frozen.inputs.home)
    plan, job, baselines, prepared = frozen.plan, frozen.job, frozen.baselines, frozen.prepared
    destination = job['domain_order'][0]
    bindings = job['initial_directory_bindings']
    paths = _locations(plan, home, approved_plan_file_sha256,
        _path(frozen.inputs.original_plan_path), _path(frozen.inputs.authorization_file))

    def checked_bindings():
        _check_owned_bindings(bindings, paths, plan, baselines, destination, owned)
        _, anchors = _original_directory_facts(plan, job, baselines)
        for path, identity in anchors.items():
            mode = _path(path).lstat().st_mode
            if not mode & 0o444 or not mode & 0o111 or _identity(path) != identity:
                raise ValueError('original creation anchor changed or unreadable')

    def verified_owned_tree(root):
        # Never expected-inventory substitution: start with actual IO,
        # reject errors/foreign descendants, remove exact own EMPTY nodes.
        inventory, blobs, errors = m._tree(root)
        checked_bindings()
        if root != Path(plan['destinations'][destination]['store']):
            return inventory, blobs, errors
        owned_paths = {Path(row['path']) for row in owned}
        for entry in inventory:
            path = root if entry['path'] == '.' else root / entry['path']
            if any(path == own or own in path.parents for own in owned_paths):
                if path not in owned_paths or entry['kind'] != 'directory':
                    raise ValueError('owned prewrite subtree is not exclusively empty scaffold')
        projected = [entry for entry in inventory
                     if (root if entry['path'] == '.' else root / entry['path']) not in owned_paths]
        if root in owned_paths and not projected:
            projected = [dict(path='.', kind='absent')]
        return projected, blobs, errors

    inputs = _revalidate_forward_authority(**authority)
    if (inputs.original_raw != frozen.inputs.original_raw
            or inputs.authorization_raw != frozen.inputs.authorization_raw
            or inputs.original_plan_path != frozen.inputs.original_plan_path):
        raise ValueError('forward authority changed under canonical ownership')
    checked_bindings()
    m._validate_transition_world(original_raw, approved_plan_file_sha256, transition,
        home_dir=home, _tree_reader=verified_owned_tree, _active_domain=None)
    backend._physical_transition_world(plan, approved_plan_file_sha256, transition,
                                       _canonical_tree_reader=verified_owned_tree)
    # Every original file/context/preimage is reacquired, never a
    # second baseline capture, including non-effective candidates.
    for name, domain in plan['destinations'].items():
        files, contexts = backend._baseline_bytes(plan, name, baselines[name])
        for root, view in [(Path(domain['store']), files), (Path(domain['root']), contexts)]:
            for relative, expected in view.items():
                path = _path(root / relative)
                actual = _read(path, PLAN_BYTES) if path.exists() else None
                if actual != expected:
                    raise ValueError('original baseline bytes changed under ownership')
    identities = []
    domain = plan['destinations'][destination]
    confinement = Path(domain['store'] if destination == 'user' else domain['root'])
    files, contexts = backend._baseline_bytes(plan, destination, baselines[destination])
    before = {Path(domain['store']) / name: raw for name, raw in files.items()}
    before.update({Path(domain['root']) / name: raw for name, raw in contexts.items()})
    for path, after in sorted(prepared['changes'].items()):
        try:
            raw, info = _read_checked(path, PLAN_BYTES)
        except FileNotFoundError:
            raw, info = None, None
        if raw != before.get(path):
            raise ValueError('actual target preimage changed under ownership')
        _identity(path.parent)
        if raw != after:
            identities.append(dict(relative_to_confinement=path.relative_to(confinement).as_posix(),
                device=None if info is None else info.st_dev,
                inode=None if info is None else info.st_ino))
    if identities != frozen.identities:
        raise ValueError('original target descriptor identity changed')
    checked_bindings()


@contextmanager
def _owned_domain_prearm_body(*, original_raw, approved_plan_file_sha256, transition,
                              home_dir, destination, job_id, authorization_file, action):
    """Create ONLY required directories and retain real private -> canonical IO.

    Pristine C1 entry only. Returned bytes/rows are observations, not reusable
    ownership. Interruption, including mkdir before memory append, preserves all
    artifacts for fail-closed maintenance; there is no adoption or cleanup here.
    No canonical payload, core execution, readiness or progress publication.
    """
    import copy
    import uuid
    transition = copy.deepcopy(transition)
    kwargs = dict(original_raw=original_raw,
        approved_plan_file_sha256=approved_plan_file_sha256, transition=transition,
        home_dir=home_dir, destination=destination, job_id=job_id,
        authorization_file=authorization_file, action=action)
    # All early external action/identity/assertion checks precede private lookup.
    # C1's closed reader rejects ARMED even if claims match today's inodes.
    if type(action) is not str or action not in {'apply', 'resume'}:
        raise ValueError('explicit forward prearm action required')
    authority = dict(home_dir=home_dir, job_id=job_id,
        approved_plan_file_sha256=approved_plan_file_sha256,
        authorization_file=authorization_file, action=action)
    # Validate supplied bytes and the REAL external asserted original before
    # consulting any retained job. Resume may use the retained exact copy only
    # for ordinary missing/changed files with explicit v2 permission, never a
    # symlink, FIFO, directory or aliased descriptor.
    home = _path(home_dir)
    approved = backend._digest(approved_plan_file_sha256)
    backend._digest(job_id)
    if job_id != _job_id(approved, home):
        raise ValueError('external job identity mismatch')
    if type(original_raw) is not bytes or len(original_raw) > PLAN_BYTES or _sha(original_raw) != approved:
        raise ValueError('approved original raw SHA256 mismatch or cap')
    authpath = _path(authorization_file)
    if _overlap(authpath, _base(home)):
        raise ValueError('external assertion cannot be replaced by private job state')
    assertion = _authorization(_read(authpath, AUTH_BYTES), approved, home, job_id, action)
    try:
        exact = _read(_path(assertion['original_plan_path']), PLAN_BYTES) == original_raw
    except FileNotFoundError:
        exact = False
    if not exact and (action != 'resume' or not assertion['retain_exact_copy_for_resume']):
        raise ValueError('exact original plan required by explicit authority')
    initial = _revalidate_job_authority(**authority)
    if type(original_raw) is not bytes or original_raw != initial.original_raw:
        raise ValueError('supplied original raw bytes differ from immutable authority')
    original = _capture_original_prearm(**kwargs)
    home = _path(home_dir)
    base, jobpath = _base(home), _base(home) / 'jobs' / job_id
    with _ownership(base):
        if _revalidate_job_authority(**authority) != initial:
            raise ValueError('private authority changed under ownership')
        frozen = _capture_original_prearm(**kwargs)
        if frozen != original:
            raise ValueError('original world changed under ownership')
        plan, job, baselines, prepared = frozen.plan, frozen.job, frozen.baselines, frozen.prepared
        bindings = job['initial_directory_bindings']
        paths = _locations(plan, home, approved_plan_file_sha256,
                           _path(initial.original_plan_path), _path(initial.authorization_file))
        required = _scaffold_paths(plan, job, baselines, destination, prepared)
        if not frozen.identities:
            raise ValueError('verified-no-write domain is not armed')
        creator = _DirectoryCreation(plan, job, baselines, destination, prepared, paths)
        anchors, owned = creator.anchors, creator.owned
        creation_chain, create = creator.check, creator.create

        lockpath = Path(bindings['canonical-lock:' + destination]['path'])
        # User's absent root must exist before its checked FD can be acquired;
        # create no target-parent sibling until that actual FD is held.
        for path in required:
            if path == lockpath or path in lockpath.parents:
                create(path)
        creation_chain()
        expected_identity = anchors.get(lockpath)
        if expected_identity is None:
            raise ValueError('original or exclusively created lock root required')
        with m.engine._checked_writer_lock(lockpath, expected_identity=expected_identity):
            for path in required:
                if path not in anchors:
                    create(path)

            def checked_bindings():
                creation_chain()
                _check_owned_bindings(bindings, paths, plan, baselines, destination, owned)

            def fresh():
                creation_chain()
                _fresh_owned_prewrite(frozen=frozen, owned=owned,
                                     transition=transition, authority=authority)
                creation_chain()

            fresh()
            value, blobs = _evidence(plan, job, baselines, destination, uuid.uuid4().hex,
                                    frozen.identities, owned_directories=owned)
            # No partially/fully progressed foreign private layout may slip into
            # the one writer after preflight. This is still pristine C1.
            if _revalidate_job_authority(**authority) != frozen.inputs:
                raise ValueError('private C1 authority changed before evidence write')
            raw = _write_prearm_files(home=home, jobpath=jobpath, plan=plan, job=job,
                                      value=value, blobs=blobs)
            fresh()
            armed_raw = m.engine._json_bytes(_armed_summary(job, raw))
            observed = _read_forward_inputs(home_dir=home, job_id=job_id)
            if (raw != m.engine._json_bytes(value) or observed[3] != raw
                    or observed[0] != armed_raw):
                raise ValueError('exact own prearm changed after persisted readback')
            try:
                # Invocation-local carrier, obtained only from THIS actual
                # creator. Neither its type nor constructing a copy grants IO.
                yield frozen, tuple(copy.deepcopy(owned)), raw, armed_raw
            finally:
                # Unconditional on A1, U2 or unsupported partial IO; NEVER
                # apply PREWRITE or A1 layout closure to committed payloads.
                checked_bindings()


@contextmanager
def _owned_domain_prearm(*, original_raw, approved_plan_file_sha256, transition,
                         home_dir, destination, job_id, authorization_file, action):
    """Original outward raw-byte yield and A1-only exit checks, unchanged."""
    request = dict(original_raw=original_raw, approved_plan_file_sha256=approved_plan_file_sha256,
        transition=transition, home_dir=home_dir, destination=destination, job_id=job_id,
        authorization_file=authorization_file, action=action)
    authority = {k: v for k, v in request.items()
                 if k not in {'original_raw', 'transition', 'destination'}}
    with _owned_domain_prearm_body(**request) as (_, _, raw, _):
        try:
            yield raw
        finally:
            _revalidate_forward_authority(**authority)
            if _read_forward_inputs(home_dir=home_dir, job_id=job_id)[3] != raw:
                raise ValueError('exact own prearm changed during held context')


@contextmanager
def _owned_first_user_completion(*, original_raw, approved_plan_file_sha256, transition,
                                 home_dir, destination, job_id, authorization_file, action):
    """One pristine first USER: complete ONLY normal return under same owners.

    Receipt creation then summary replacement intentionally permits fail-closed
    partials. No adoption, compensation, cleanup, replay or all-files atomicity.
    """
    if type(destination) is not str or destination != 'user':
        raise ValueError('only original first USER completion is supported')
    request = dict(original_raw=original_raw, approved_plan_file_sha256=approved_plan_file_sha256,
        transition=transition, home_dir=home_dir, destination=destination, job_id=job_id,
        authorization_file=authorization_file, action=action)
    authority = {k: v for k, v in request.items()
                 if k not in {'original_raw', 'transition', 'destination'}}
    locators = {k: v for k, v in request.items() if k != 'transition'}
    with _owned_domain_prearm_body(**request) as (frozen, owned, raw, armed_raw):
        # Exceptions injected at yield skip ALL completion IO. Shared finally
        # always checks real creation-chain/pins, including partial failures.
        yield raw
        home = _path(home_dir)
        jobpath = _base(home) / 'jobs' / job_id

        def same_original(inputs):
            initial = frozen.inputs
            if (inputs.original_raw != initial.original_raw
                    or inputs.authorization_raw != initial.authorization_raw
                    or inputs.original_plan_path != initial.original_plan_path
                    or inputs.authorization_file != initial.authorization_file
                    or inputs.approved_plan_file_sha256 != initial.approved_plan_file_sha256
                    or inputs.home != initial.home or inputs.job_id != initial.job_id
                    or inputs.action != initial.action):
                raise ValueError('invocation original authority changed during completion')

        def pins():
            paths = _locations(frozen.plan, home, approved_plan_file_sha256,
                _path(frozen.inputs.original_plan_path), _path(frozen.inputs.authorization_file))
            _check_owned_bindings(frozen.job['initial_directory_bindings'], paths,
                frozen.plan, frozen.baselines, 'user', owned)

        inputs = _revalidate_forward_authority(**authority)
        same_original(inputs)
        observed = _read_forward_inputs(home_dir=home, job_id=job_id)
        if (inputs.job_raw != armed_raw or observed !=
                (armed_raw, frozen.inputs.original_raw, frozen.inputs.authorization_raw, raw)):
            raise ValueError('exact invocation A1 bytes changed before completion')
        pins()
        def load_blob(reference):
            digest = _blob_reference(reference)
            content = _read(jobpath / reference, _EVIDENCE_BYTES, private=True)
            if _sha(content) != digest:
                raise ValueError('private blob SHA256 mismatch')
            return content
        evidence, _, _ = _decode_prearm(raw, frozen.plan, frozen.job, load_blob)
        _evidence_equal(evidence['owned_directories'], list(owned), 'invocation owned creation rows')
        backend._validate_clean_user_poststate(**locators, expected_prepared_raw=raw)
        # Preflight both exact outputs from ACTUAL captured C1, never mutable A1.
        committed = m.engine._json_bytes(_derive_private_completion(raw, frozen.plan, frozen.job, load_blob))
        _decode_private_completion(committed, raw, frozen.plan, frozen.job, load_blob)
        summary = _armed_summary(frozen.job, raw)
        summary['sequence'] = 2
        summary['domains']['user'].update(state='committed', committed_sha256=_sha(committed))
        summary_raw = m.engine._json_bytes(summary)
        _bounded_json(summary_raw, JOB_BYTES)
        # Reacquire after the fresh world proof, immediately before private IO.
        inputs = _revalidate_forward_authority(**authority)
        same_original(inputs)
        if inputs.job_raw != armed_raw or _read_forward_inputs(home_dir=home, job_id=job_id)[3] != raw:
            raise ValueError('exact invocation A1 bytes changed before private write')
        pins()
        _exclusive(jobpath / 'domains/user/committed.json', committed)
        temporary = jobpath / '.job.json.completing'
        _exclusive(temporary, summary_raw)
        os.replace(temporary, jobpath / 'job.json')
        _fsync_directory(jobpath)

        def terminal():
            inputs = _revalidate_completion_authority(**authority)
            same_original(inputs)
            observed = _read_completion_inputs(home_dir=home, job_id=job_id)
            if (inputs.job_raw != summary_raw or observed != (summary_raw,
                    frozen.inputs.original_raw, frozen.inputs.authorization_raw, raw, committed)):
                raise ValueError('exact invocation U2 readback differs')
            pins()

        terminal()
        backend._validate_clean_user_completion_poststate(**locators,
            expected_prepared_raw=raw, expected_committed_raw=committed, expected_summary_raw=summary_raw)
        # Normal-success finalizer still INSIDE both actual contexts. Do not
        # suppress errors or impose terminal closure on partial/error branches.
        terminal()


def _write_prearm_files(*, home, jobpath, plan, job, value, blobs):
    """One private IO body. Caller retains ownership and finishes fresh preflight.

    This function neither acquires ownership nor creates canonical directories.
    It is not a public alternative to the owning persistence wrapper.
    """
    import copy
    from types import MappingProxyType
    # Reacquire the closed C1 before capturing its only possible blob reference.
    # An absent initial-ready snapshot means the C1 blobs directory is absent,
    # not an existing directory that this writer may repair or adopt.
    _read_prepared_inputs(home_dir=home, job_id=job['job_id'])
    known = {}
    destination = value['destination']
    raw = m.engine._json_bytes(value)
    _closed_json(raw, _EVIDENCE_BYTES)
    blobs = dict(blobs)
    if job['initial_ready']['existed']:
        reference = job['initial_ready']['raw_blob']
        digest = _blob_reference(reference)
        known[digest] = _read(jobpath / reference, READY_BYTES, private=True)
        blobs[digest] = known[digest]
    known_existing = MappingProxyType(known)
    summary = copy.deepcopy(job)
    summary['phase'], summary['sequence'] = 'applying', 1
    summary['domains'][destination]['state'] = 'prepared'
    summary['domains'][destination]['prepared_sha256'] = _sha(raw)
    summaryraw = m.engine._json_bytes(summary)
    _bounded_json(summaryraw, JOB_BYTES)
    # Serialize and validate every reference before even private creation.
    _decode_prearm(raw, plan, job, lambda reference: blobs[_blob_reference(reference)])
    for path in (jobpath / 'blobs', jobpath / 'domains', jobpath / 'domains' / destination):
        _path(path)
    if not job['initial_ready']['existed']:
        (jobpath / 'blobs').mkdir(mode=0o700)
        _fsync_directory(jobpath / 'blobs')
        _fsync_directory(jobpath)
    _write_missing_prearm_blobs(jobpath, blobs, known_existing=known_existing)
    _mkdirs(jobpath / 'domains' / destination)
    _exclusive(jobpath / 'domains' / destination / 'prepared.json', raw)
    temporary = jobpath / '.job.json.prearming'
    _exclusive(temporary, summaryraw)
    os.replace(temporary, jobpath / 'job.json')
    _fsync_directory(jobpath)
    observed = _read_forward_inputs(home_dir=home, job_id=job['job_id'])
    if observed[3] != raw:
        raise ValueError('persisted prearm readback differs')
    return raw


def _directory_successor_bindings(bindings, owned):
    """Pure expected role successor from actual validated created rows only."""
    import copy
    result = copy.deepcopy(bindings)
    rows = {row['path']: row for row in owned}
    for value in result.values():
        if value['existed']:
            continue
        chain = value['scaffolding']
        created = [name for name in chain if name in rows]
        if not created:
            continue
        if created != chain[:len(created)]:
            raise ValueError('non-prefix owned binding successor')
        row = rows[created[-1]]
        if len(created) == len(chain):
            value.update(existed=True, device=row['device'], inode=row['inode'],
                parent_path=None, parent_device=None, parent_inode=None, scaffolding=[])
        else:
            value.update(parent_path=row['path'], parent_device=row['device'],
                         parent_inode=row['inode'], scaffolding=chain[len(created):])
    return result


class _DirectoryCreation:
    """Exclusive creator shared by the fixed USER and PROJECT owners.

    Prefix rows are independently verified current claims; only own rows record
    this invocation's creation. No consumer accepts this object as permission.
    """
    def __init__(self, plan, job, baselines, destination, prepared, paths, prefix_rows=()):
        import copy
        self.bindings, self.paths = job['initial_directory_bindings'], paths
        self.required = _scaffold_paths(plan, job, baselines, destination, prepared)
        _, self.anchors = _original_directory_facts(plan, job, baselines)
        self.prefix_rows = tuple(copy.deepcopy(prefix_rows))
        self.owned = []
        for row in self.prefix_rows:
            self.anchors[Path(row['path'])] = row['device'], row['inode']

    def check(self):
        _check_directory_appearances(self.bindings, self.paths, (*self.prefix_rows, *self.owned))
        for path, identity in self.anchors.items():
            mode = _path(path).lstat().st_mode
            if not mode & 0o444 or not mode & 0o111 or _identity(path) != identity:
                raise ValueError('original creation anchor changed or unreadable')
        recorded = {row['path'] for row in self.owned}
        for path in self.required:
            if str(path) not in recorded and _path(path).exists():
                raise ValueError('unowned required directory appeared')

    def create(self, path):
        self.check()
        parent = _identity(path.parent)
        if self.anchors.get(path.parent) != parent:
            raise ValueError('unanchored canonical parent identity')
        try:
            path.mkdir(mode=0o700)
        except FileExistsError as exc:
            raise ValueError('canonical directory collision; no adoption') from exc
        info = _path(path).lstat()
        if (not stat.S_ISDIR(info.st_mode) or stat.S_IMODE(info.st_mode) != 0o700
                or _identity(path.parent) != parent):
            raise ValueError('new directory or parent changed during creation')
        self.owned.append(dict(path=str(path), device=info.st_dev, inode=info.st_ino,
            parent_path=str(path.parent), parent_device=parent[0], parent_inode=parent[1]))
        self.anchors[path] = info.st_dev, info.st_ino
        _fsync_directory(path)
        _fsync_directory(path.parent)
        self.check()


def _check_prefix_owned_bindings(plan, job, baselines, paths, user_rows, project_rows):
    """EACH minimal domain closure first, then ALL-role validated union checks."""
    destination = job['domain_order'][1]
    _, anchors = _original_directory_facts(plan, job, baselines)
    identities = {identity: path for path, identity in anchors.items()}
    union = []
    for name, rows in (('user', user_rows), (destination, project_rows)):
        prepared = backend._prepare_domain(plan, job['approved_plan_file_sha256'], name,
                                           baseline=baselines[name])
        _owned_lock_binding(plan, job, baselines, name, prepared, rows)
        for row in rows:
            path, pair = Path(row['path']), (row['device'], row['inode'])
            if path in anchors or pair in identities:
                raise ValueError('cross-domain owned directory alias or overlap')
            anchors[path], identities[pair] = pair, path
            union.append(row)
    _check_directory_appearances(job['initial_directory_bindings'], paths, union)
    for path, pair in anchors.items():
        mode = _path(path).lstat().st_mode
        if not mode & 0o444 or not mode & 0o111 or _identity(path) != pair:
            raise ValueError('original or owned prefix anchor changed or unreadable')


class _ProjectPrefixState(NamedTuple):
    closure: tuple
    plan: dict
    original_job: dict
    user_evidence: dict
    project_evidence: dict | None
    baselines: dict
    blobs: dict


def _acquire_project_prefix(*, home_dir, job_id):
    """Fixed original U2/P3 reader; completed PROJECT remains unsupported."""
    return _acquire_project_prefix_body(home_dir=home_dir, job_id=job_id, completed=False)


def _acquire_completed_project_prefix(*, home_dir, job_id):
    """Fixed P4 physical closure, not entry permission or historical identity."""
    return _acquire_project_prefix_body(home_dir=home_dir, job_id=job_id, completed=True)


def _acquire_project_prefix_body(*, home_dir, job_id, completed):
    """Shared physical acquisition behind fixed U2/P3 and completed readers.

    Neither fixed reader admits partials. Reconstructed logical U2 is codec
    input ONLY, never a replacement for the owning invocation's RAW memory.
    """
    backend._digest(job_id)
    home = _path(home_dir)
    jobpath = _base(home) / 'jobs' / job_id
    summary_raw = _read(jobpath / 'job.json', JOB_BYTES, private=True)
    summary = _bounded_json(summary_raw, JOB_BYTES)
    m._shape(summary, JOB_FIELDS, 'prefix job')
    if (summary['phase'] != 'applying' or type(summary['sequence']) is not int
            or summary['sequence'] not in ((4,) if completed else (2, 3))):
        raise ValueError('only completed first PROJECT is supported' if completed
                         else 'only actual U2 or first PROJECT P3 is supported')
    # Bound physical fanout BEFORE reading any referenced blob collection.
    for directory in (_base(home), _base(home) / 'jobs', jobpath,
                      jobpath / 'blobs', jobpath / 'domains', jobpath / 'domains/user'):
        _identity(directory)
        if stat.S_IMODE(directory.lstat().st_mode) != 0o700:
            raise ValueError('private directory permissions must be 0700')
        if len(list(directory.iterdir())) > MAX_ITEMS:
            raise ValueError('private prefix directory entry cap exceeded')
    inputs, original, plan, referenced, load = _read_domain_inputs(home_dir=home, job_id=job_id)
    if summary_raw != inputs[0]:
        raise ValueError('prefix summary changed during acquisition')
    user_commit = _read(jobpath / 'domains/user/committed.json', _EVIDENCE_BYTES, private=True)
    _decode_private_completion(user_commit, inputs[3], plan, original, load)
    user_evidence, baselines, _ = _decode_prearm(inputs[3], plan, original, load)
    logical_user = _armed_summary(original, inputs[3])
    logical_user['sequence'] = 2
    logical_user['domains']['user'].update(state='committed', committed_sha256=_sha(user_commit))
    if summary['sequence'] == 2:
        closure = _read_completion_inputs(home_dir=home, job_id=job_id)
        if closure != (*inputs, user_commit):
            raise ValueError('U2 prefix changed during acquisition')
        return _ProjectPrefixState((*closure, None), plan, original, user_evidence,
                                   None, baselines, dict(referenced))
    args = dict(plan=plan, original_job=original, baselines=baselines,
        user_summary_raw=m.engine._json_bytes(logical_user), user_prepared_raw=inputs[3],
        user_committed_raw=user_commit, load_blob=load)
    # Validate safe literal domain spelling BEFORE putting it in a disk path.
    _project_prefix_inputs(**args)
    destination = original['domain_order'][1]
    project_raw = _read(jobpath / 'domains' / destination / 'prepared.json',
                        _EVIDENCE_BYTES, private=True)
    project_evidence, _, _ = _decode_project_prearm(project_raw, **args)
    files = {'job.json': summary_raw, 'approved-plan.json': inputs[1],
        'authorization.json': inputs[2], 'domains/user/prepared.json': inputs[3],
        'domains/user/committed.json': user_commit,
        'domains/' + destination + '/prepared.json': project_raw}
    project_commit = None
    if completed:
        project_commit = _read(jobpath / 'domains' / destination / 'committed.json',
                               _EVIDENCE_BYTES, private=True)
        _decode_project_completion(project_commit, project_raw, **args)
        files['domains/' + destination + '/committed.json'] = project_commit
    files.update(('blobs/' + digest, raw) for digest, raw in referenced.items())
    _validate_project_file_map(files, original_plan_raw=inputs[1], original_job=original,
        original_plan_path=original['original_plan_path'],
        user_summary_raw=m.engine._json_bytes(logical_user))
    _close_private_domain_tree(home, job_id, referenced, ('user', destination))
    _private_directory(jobpath / 'domains/user', ('prepared.json', 'committed.json'))
    _private_directory(jobpath / 'domains' / destination,
                       ('prepared.json', 'committed.json') if completed else ('prepared.json',))
    for directory in (_base(home), _base(home) / 'jobs', jobpath, jobpath / 'blobs',
                      jobpath / 'domains', jobpath / 'domains/user', jobpath / 'domains' / destination):
        if len(list(directory.iterdir())) > MAX_ITEMS:
            raise ValueError('private prefix directory entry cap exceeded')
    closure = (*inputs, user_commit, project_raw)
    if completed:
        closure = (*closure, project_commit)
    return _ProjectPrefixState(closure, plan, original,
                               user_evidence, project_evidence, baselines, dict(referenced))


def _read_prefix_inputs(*, home_dir, job_id):
    return _acquire_project_prefix(home_dir=home_dir, job_id=job_id).closure


def _revalidate_prefix_authority(*, home_dir, job_id, approved_plan_file_sha256,
                                 authorization_file, action):
    if type(action) is not str or action not in {'apply', 'resume'}:
        raise ValueError('explicit forward prefix action required')
    return _authority_inputs(home_dir=home_dir, job_id=job_id,
        approved_plan_file_sha256=approved_plan_file_sha256,
        authorization_file=authorization_file, action=action, reader=_read_prefix_inputs)


def _read_completed_project_inputs(*, home_dir, job_id):
    return _acquire_completed_project_prefix(home_dir=home_dir, job_id=job_id).closure


def _revalidate_completed_project_authority(*, home_dir, job_id, approved_plan_file_sha256,
                                          authorization_file, action):
    if type(action) is not str or action not in {'apply', 'resume'}:
        raise ValueError('explicit forward project completion action required')
    return _authority_inputs(home_dir=home_dir, job_id=job_id,
        approved_plan_file_sha256=approved_plan_file_sha256,
        authorization_file=authorization_file, action=action, reader=_read_completed_project_inputs)


def _write_missing_prearm_blobs(jobpath, blobs, *, known_existing):
    """Dedup only captured verified references, never existence observed at IO.

    Both fixed controllers retain ownership and supply their complete captured
    mapping. Missing members are faults, including references unused by this
    domain; matching new collisions do not establish writer provenance.
    """
    known = dict(known_existing)
    _private_directory(jobpath / 'blobs', known)
    for digest, content in sorted(known.items()):
        backend._digest(digest)
        if (_sha(content) != digest
                or _read(jobpath / 'blobs' / digest, _EVIDENCE_BYTES, private=True) != content):
            raise ValueError('immutable captured shared blob differs')
    for digest, content in sorted(blobs.items()):
        backend._digest(digest)
        if _sha(content) != digest:
            raise ValueError('new private blob SHA256 mismatch')
        if digest in known:
            if content != known[digest]:
                raise ValueError('immutable shared blob differs')
        else:
            _exclusive(jobpath / 'blobs' / digest, content)


class _HeldProjectPrearm(NamedTuple):
    """Internal facts/guards, not accepted by any production publisher."""
    prepared_raw: bytes
    changes: tuple
    prewrite: Callable[[], None]
    active: Callable[[object], None]
    after_cleanup: Callable[[], None]


@contextmanager
def _owned_first_project_prearm(*, original_raw, approved_plan_file_sha256,
                                home_dir, destination, job_id, authorization_file, action):
    """Preparation-only entry; no completed-state admission or completion IO."""
    with _owned_first_project_body(original_raw=original_raw,
            approved_plan_file_sha256=approved_plan_file_sha256, home_dir=home_dir,
            destination=destination, job_id=job_id, authorization_file=authorization_file,
            action=action, complete=False) as held:
        yield held


@contextmanager
def _owned_first_project_completion(*, original_raw, approved_plan_file_sha256,
                                   home_dir, destination, job_id, authorization_file, action):
    """Fixed U2 entry; normal published return records completion under SAME owners."""
    with _owned_first_project_body(original_raw=original_raw,
            approved_plan_file_sha256=approved_plan_file_sha256, home_dir=home_dir,
            destination=destination, job_id=job_id, authorization_file=authorization_file,
            action=action, complete=True) as held:
        yield held


@contextmanager
def _owned_first_project_body(*, original_raw, approved_plan_file_sha256,
                             home_dir, destination, job_id, authorization_file, action, complete):
    """Shared fixed next-project owner, always entering from genuine U2.

    Only this real invocation captures the whole U2 RAW closure. Guards close
    over that memory and expire on exit; callers supply no proof or phase.
    The completion wrapper records the independently derived successor only
    after normal published/clean return. Preparation-only keeps its old gates.
    No progressed entry, retry, compensation or partial-state adoption.
    """
    import copy
    import uuid
    if type(action) is not str or action not in {'apply', 'resume'}:
        raise ValueError('explicit forward PROJECT prearm action required')
    home = _path(home_dir)
    approved = backend._digest(approved_plan_file_sha256)
    backend._digest(job_id)
    if job_id != _job_id(approved, home):
        raise ValueError('external job identity mismatch')
    if type(original_raw) is not bytes or len(original_raw) > PLAN_BYTES or _sha(original_raw) != approved:
        raise ValueError('approved original raw SHA256 mismatch or cap')
    authpath = _path(authorization_file)
    if _overlap(authpath, _base(home)):
        raise ValueError('external assertion cannot be replaced by private job state')
    authraw = _read(authpath, AUTH_BYTES)
    assertion = _authorization(authraw, approved, home, job_id, action)
    try:
        exact = _read(_path(assertion['original_plan_path']), PLAN_BYTES) == original_raw
    except FileNotFoundError:
        exact = False
    if not exact and (action != 'resume' or not assertion['retain_exact_copy_for_resume']):
        raise ValueError('exact original plan required by explicit authority')
    request = dict(original_raw=original_raw, approved_plan_file_sha256=approved,
        home_dir=home, job_id=job_id, authorization_file=authpath, action=action)
    authority = {k: v for k, v in request.items() if k != 'original_raw'}
    jobpath = _base(home) / 'jobs' / job_id
    with _ownership(_base(home)):
        inputs, closure, plan, user_job, user_evidence, baselines, paths, _ = \
            backend._observe_committed_user_prefix(**request)
        if inputs.authorization_raw != authraw:
            raise ValueError('external assertion changed before private ownership')
        if (len(user_job['domain_order']) < 2 or type(destination) is not str
                or destination != user_job['domain_order'][1]):
            raise ValueError('only the exact next PROJECT may be armed')
        original_job = _job(approved, user_job['authorization_sha256'], home,
            Path(inputs.original_plan_path), plan, user_job['initial_directory_bindings'],
            user_job['initial_ready'])
        memory = tuple(closure)
        user_rows = copy.deepcopy(user_evidence['owned_directories'])
        if not any(target['destination'] == destination for row in plan['records']
                   for target in row['review']['targets']):
            raise ValueError('verified-no-write domain is not armed')
        prepared = backend._prepare_domain(plan, approved, destination, baseline=baselines[destination])
        required = _scaffold_paths(plan, original_job, baselines, destination, prepared)
        domain = plan['destinations'][destination]
        confinement, store = Path(domain['root']), Path(domain['store'])
        files, contexts = backend._baseline_bytes(plan, destination, baselines[destination])
        before = {store / name: raw for name, raw in files.items()}
        before.update({confinement / name: raw for name, raw in contexts.items()})
        identities, observations = [], []
        for path, after in sorted(prepared['changes'].items()):
            try:
                raw, info = _read_checked(path, PLAN_BYTES)
            except FileNotFoundError:
                raw, info = None, None
            if raw != before.get(path):
                raise ValueError('PROJECT target preimage differs from original baseline')
            observations.append((path, raw, None if info is None else
                                 (info.st_dev, info.st_ino, info.st_mode)))
            if raw != after:
                identities.append(dict(relative_to_confinement=path.relative_to(confinement).as_posix(),
                    device=None if info is None else info.st_dev, inode=None if info is None else info.st_ino))
        if not identities:
            raise ValueError('verified-no-write domain is not armed')
        _owned_lock_binding(plan, original_job, baselines, 'user',
            backend._prepare_domain(plan, approved, 'user', baseline=baselines['user']), user_rows)
        creator = _DirectoryCreation(plan, original_job, baselines, destination, prepared, paths, user_rows)
        expected_summary, expected_prepared, alive = memory[0], None, True
        expected_committed = None

        def pins():
            creator.check()
            _check_prefix_owned_bindings(plan, original_job, baselines, paths, user_rows, creator.owned)

        def same_prefix():
            if not alive:
                raise ValueError('PROJECT guard no longer belongs to a live invocation')
            revalidate = (_revalidate_completed_project_authority if expected_committed is not None
                          else _revalidate_prefix_authority)
            acquire = (_acquire_completed_project_prefix if expected_committed is not None
                       else _acquire_project_prefix)
            current = revalidate(**authority)
            if current != inputs._replace(job_raw=expected_summary):
                raise ValueError('whole prefix invocation authority or summary changed')
            state = acquire(home_dir=home, job_id=job_id)
            expected = (expected_summary, *memory[1:], expected_prepared)
            if expected_committed is not None:
                expected = (*expected, expected_committed)
            if state.closure != expected:
                raise ValueError('whole prefix invocation raw closure changed')
            _evidence_equal(state.original_job, original_job, 'immutable original C1 prefix')
            pins()
            return state

        def prewrite():
            same_prefix()
            backend._validate_prefix_prewrite(original_raw=original_raw, approved=approved,
                home=home, plan=plan, job=original_job, baselines=baselines, paths=paths,
                user_evidence=user_evidence, project_owned=creator.owned, pins=pins)
            for path, expected, identity in observations:
                try:
                    raw, info = _read_checked(path, PLAN_BYTES)
                except FileNotFoundError:
                    raw, info = None, None
                current = None if info is None else (info.st_dev, info.st_ino, info.st_mode)
                if raw != expected or current != identity:
                    raise ValueError('PROJECT invocation target preimage or descriptor identity changed')
                _identity(path.parent)
            same_prefix()

        lockpath = Path(original_job['initial_directory_bindings']['canonical-lock:' + destination]['path'])
        for path in required:
            if path == lockpath or path in lockpath.parents:
                creator.create(path)
        creator.check()
        with m.engine._checked_writer_lock(lockpath, expected_identity=creator.anchors[lockpath]):
            for path in required:
                if path not in creator.anchors:
                    creator.create(path)
            prewrite()
            value, new_blobs = _project_evidence(plan=plan, original_job=original_job,
                baselines=baselines, user_summary_raw=memory[0], user_prepared_raw=memory[3],
                user_committed_raw=memory[4], load_blob=lambda ref: _read(jobpath / ref,
                    _EVIDENCE_BYTES, private=True), destination=destination,
                transaction_id=uuid.uuid4().hex, identities=identities, owned_directories=creator.owned)
            raw = m.engine._json_bytes(value)
            summary = copy.deepcopy(user_job)
            summary['sequence'] = 3
            summary['domains'][destination].update(state='prepared', prepared_sha256=_sha(raw))
            summary_raw = m.engine._json_bytes(summary)
            _bounded_json(summary_raw, JOB_BYTES)
            _closed_json(raw, _EVIDENCE_BYTES)
            state = same_prefix()
            from types import MappingProxyType
            known_existing = MappingProxyType(dict(state.blobs))
            union = dict(state.blobs)
            for digest, content in new_blobs.items():
                if digest in union and union[digest] != content:
                    raise ValueError('immutable shared prefix blob differs')
                union[digest] = content
            if len(union) > MAX_PROJECT_PREARM_BLOBS:
                raise ValueError('PROJECT prearm blob union entry cap exceeded')
            prospective = {'job.json': summary_raw, 'approved-plan.json': memory[1],
                'authorization.json': memory[2], 'domains/user/prepared.json': memory[3],
                'domains/user/committed.json': memory[4],
                'domains/' + destination + '/prepared.json': raw}
            prospective.update(('blobs/' + digest, content) for digest, content in union.items())
            _validate_project_file_map(prospective, original_plan_raw=original_raw,
                original_job=original_job, original_plan_path=inputs.original_plan_path,
                user_summary_raw=memory[0])
            prewrite()
            _write_missing_prearm_blobs(jobpath, new_blobs, known_existing=known_existing)
            project_dir = jobpath / 'domains' / destination
            project_dir.mkdir(mode=0o700)
            _fsync_directory(project_dir)
            _fsync_directory(project_dir.parent)
            _exclusive(project_dir / 'prepared.json', raw)
            temporary = jobpath / '.job.json.prearming'
            _exclusive(temporary, summary_raw)
            os.replace(temporary, jobpath / 'job.json')
            _fsync_directory(jobpath)
            expected_summary, expected_prepared = summary_raw, raw
            same_prefix()
            prewrite()

            needs_clean_proof, clean_proven = False, False

            def active(transaction):
                nonlocal needs_clean_proof, clean_proven
                needs_clean_proof, clean_proven = True, False
                same_prefix()
                backend._validate_prefix_active(**request, destination=destination,
                                                active_transaction=transaction)
                same_prefix()  # Inside the actual rollback boundary too.

            def after_cleanup():
                nonlocal needs_clean_proof, clean_proven
                needs_clean_proof, clean_proven = True, False
                same_prefix()
                backend._validate_prefix_clean(original_raw=original_raw, approved=approved,
                    home=home, plan=plan, job=original_job, baselines=baselines,
                    paths=paths, user_evidence=user_evidence, project_evidence=value, pins=pins)
                same_prefix()
                clean_proven = True

            try:
                yield _HeldProjectPrearm(raw, tuple(sorted(prepared['changes'].items())),
                                         prewrite, active, after_cleanup)
                # Normal return must repeat REAL world proof while the checked
                # PROJECT FD is held. Failed/missing clean proof never falls
                # back to prewrite; exceptional rollback/unwind skips both.
                if complete:
                    if not clean_proven:
                        raise ValueError('PROJECT completion requires successful cleanup proof')
                    after_cleanup()
                    args = dict(plan=plan, original_job=original_job, baselines=baselines,
                        user_summary_raw=memory[0], user_prepared_raw=memory[3],
                        user_committed_raw=memory[4], load_blob=lambda ref: _read(jobpath / ref,
                            _EVIDENCE_BYTES, private=True))
                    committed = m.engine._json_bytes(_derive_project_completion(raw, **args))
                    _decode_project_completion(committed, raw, **args)
                    completed_summary = copy.deepcopy(summary)
                    completed_summary['sequence'] = 4
                    completed_summary['domains'][destination].update(state='committed',
                                                                     committed_sha256=_sha(committed))
                    completed_raw = m.engine._json_bytes(completed_summary)
                    _bounded_json(completed_raw, JOB_BYTES)
                    completed_files = dict(prospective)
                    completed_files['job.json'] = completed_raw
                    completed_files['domains/' + destination + '/committed.json'] = committed
                    _validate_project_file_map(completed_files, original_plan_raw=original_raw,
                        original_job=original_job, original_plan_path=inputs.original_plan_path,
                        user_summary_raw=memory[0])
                    # Fresh full world/source/whole-prefix proof immediately before IO.
                    after_cleanup()
                    _exclusive(project_dir / 'committed.json', committed)
                    temporary = jobpath / '.job.json.completing'
                    _exclusive(temporary, completed_raw)
                    os.replace(temporary, jobpath / 'job.json')
                    _fsync_directory(jobpath)
                    expected_summary, expected_committed = completed_raw, committed
                    # Exact physical readback and real complete-world terminal proof.
                    # Do not catch a failed CLEAN and fall back to PREWRITE.
                    after_cleanup()
                    after_cleanup()
                elif clean_proven:
                    after_cleanup()
                elif needs_clean_proof:
                    raise ValueError('PROJECT normal exit requires successful cleanup proof')
                else:
                    prewrite()
            finally:
                alive = False


@contextmanager
def _owned_next_project_completion(*, original_raw, approved_plan_file_sha256,
        home_dir, destination, job_id, authorization_file, action):
    """One writing-only exact-next owner after any complete writing prefix.

    Old finite owners remain fixed. All preparation/completion derives from J0;
    the private invocation retains RAW and physical mementos, not codec replay
    as a replacement for observed history. Exceptional unwind never records.
    """
    import copy
    import uuid
    from types import MappingProxyType
    home = _path(home_dir)
    approved = backend._digest(approved_plan_file_sha256)
    backend._digest(job_id)
    if job_id != _job_id(approved, home):
        raise ValueError('external job identity mismatch')
    if (type(original_raw) is not bytes or len(original_raw) > PLAN_BYTES
            or _sha(original_raw) != approved):
        raise ValueError('exact approved original raw bytes required')
    if type(action) is not str or action not in {'apply', 'resume'}:
        raise ValueError('explicit forward next project action required')
    request = dict(original_raw=original_raw, approved_plan_file_sha256=approved,
        home_dir=home, job_id=job_id, authorization_file=authorization_file, action=action)
    authority = {key: value for key, value in request.items() if key != 'original_raw'}
    jobpath = _base(home) / 'jobs' / job_id
    with _ownership(_base(home)):
        observed = backend._observe_completed_store_prefix(**request)
        with _held_store_completion(request=request, destination=destination,
                observed=observed, coordinated=False, completed_result=[]) as held:
            yield held


@contextmanager
def _held_store_completion(*, request, destination, observed, coordinated, completed_result):
    """Trusted held body shared by fixed owner and internally owned store loop.

    Neither a caller observation nor `coordinated` grants private ownership:
    only the two locator-only owning entries call this substantive body.
    """
    import copy
    import uuid
    from types import MappingProxyType
    original_raw = request['original_raw']
    home = _path(request['home_dir'])
    approved, job_id = request['approved_plan_file_sha256'], request['job_id']
    authority = {key: value for key, value in request.items() if key != 'original_raw'}
    jobpath = _base(home) / 'jobs' / job_id
    inputs, prefix, paths = observed.inputs, observed.state, observed.paths
    plan, job, baselines = prefix.plan, prefix.original_job, prefix.baselines
    names = prefix.completed
    if (len(names) == len(job['domain_order']) or type(destination) is not str
            or destination != job['domain_order'][len(names)] or (destination == 'user' and not coordinated)):
        raise ValueError('only exact next writing project store may be published')
    prepared = backend._prepare_domain(plan, approved, destination, baseline=baselines[destination])
    if not any(t['destination'] == destination for r in plan['records'] for t in r['review']['targets']):
        raise ValueError('verified-no-write store is not armed')
    prior_rows = _check_completed_store_bindings(plan, job, baselines, paths, names, prefix.evidence)
    creator = _DirectoryCreation(plan, job, baselines, destination, prepared, paths, prior_rows)
    context_root = Path(plan['destinations'][destination]['root'])
    store = Path(plan['destinations'][destination]['store'])
    root = store if destination == 'user' else context_root
    files, contexts = backend._baseline_bytes(plan, destination, baselines[destination])
    before = {store / key: raw for key, raw in files.items()}
    before.update({context_root / key: raw for key, raw in contexts.items()})
    observations, identities = [], []
    for path, after in sorted(prepared['changes'].items()):
        try:
            raw, info = _read_checked(path, PLAN_BYTES)
        except FileNotFoundError:
            raw, info = None, None
        if raw != before.get(path):
            raise ValueError('project target differs from original baseline')
        observations.append((path, raw, None if info is None else
                             (info.st_dev, info.st_ino, info.st_mode)))
        if raw != after:
            identities.append(dict(relative_to_confinement=path.relative_to(root).as_posix(),
                device=None if info is None else info.st_dev, inode=None if info is None else info.st_ino))
    expected_files = dict(prefix.closure[3])
    expected_physical = dict(prefix.physical)
    expected_summary = prefix.closure[0]
    evidence = copy.deepcopy(prefix.evidence)
    phase, alive, descriptor = 'prefix', True, None

    def pins():
        if not alive:
            raise ValueError('next project guard no longer belongs to a live invocation')
        creator.check()
        if len(creator.owned) == len(creator.required):
            _check_completed_store_bindings(plan, job, baselines, paths,
                (*names, destination), dict(evidence, **{destination: dict(owned_directories=creator.owned)}))
        else:
            # During the minimal lock-root creation chain the selected
            # closure is legitimately partial. Creator checks the actual
            # all-role union/anchors; independently rederive every prior
            # store's minimal original closure, never a prior-only world.
            for name in prefix.evidence:
                _owned_lock_binding(plan, job, baselines, name,
                    backend._prepare_domain(plan, approved, name, baseline=baselines[name]),
                    prefix.evidence[name]['owned_directories'])
        if descriptor is not None:
            info = os.fstat(descriptor)
            if (not stat.S_ISDIR(info.st_mode) or (info.st_dev, info.st_ino) != creator.anchors[root]
                    or _identity(root) != creator.anchors[root]):
                raise ValueError('actual held project descriptor identity changed')
        if phase != 'prefix':
            _check_completed_store_bindings(plan, job, baselines, paths,
                                            (*names, destination), evidence)

    def same():
        pins()
        acquire = _acquire_next_store_preparation if phase == 'prepared' else _acquire_completed_store_prefix
        revalidate = _revalidate_next_store_authority if phase == 'prepared' else _revalidate_completed_store_authority
        if coordinated:
            acquire = _acquire_store_progress_preparation if phase == 'prepared' else _acquire_store_progress
            revalidate = (_revalidate_store_progress_preparation_authority if phase == 'prepared'
                          else _revalidate_store_progress_authority)
        if phase == 'recording':
            acquire, revalidate = _acquire_store_recovery, _revalidate_store_recording_authority
        current_inputs = revalidate(**authority)
        if current_inputs != inputs._replace(job_raw=expected_summary):
            raise ValueError('next project invocation authority or summary changed')
        current = acquire(home_dir=home, job_id=job_id)
        if current.closure != (expected_summary, *prefix.closure[1:3], tuple(sorted(expected_files.items()))):
            raise ValueError('next project invocation raw prefix closure changed')
        if dict(current.physical) != expected_physical:
            raise ValueError('next project invocation physical prefix changed')
        _evidence_equal(current.original_job, job, 'original next project J0')
        if current.evidence and current.baselines != baselines:
            raise ValueError('frozen original store baselines changed')
        pins()
        return current

    def prewrite():
        same()
        backend._writing_prefix_prewrite(original_raw=original_raw, approved=approved,
            home=home, plan=plan, baselines=baselines, completed=names,
            evidence=evidence, destination=destination, project_owned=creator.owned, pins=pins)
        for path, expected, identity in observations:
            try:
                raw, info = _read_checked(path, PLAN_BYTES)
            except FileNotFoundError:
                raw, info = None, None
            if (raw != expected or (None if info is None else
                    (info.st_dev, info.st_ino, info.st_mode)) != identity):
                raise ValueError('project target invocation bytes or identity changed')
            _identity(path.parent)
        same()

    def record_file(path, raw):
        actual, info = _read_checked(path, _EVIDENCE_BYTES, private=True)
        if actual != raw:
            raise ValueError('new private file exact readback differs')
        expected_physical[str(path)] = (info.st_dev, info.st_ino, info.st_mode, info.st_nlink)
        expected_files[path.relative_to(jobpath).as_posix()] = raw

    def replace_summary(raw, suffix):
        nonlocal expected_summary
        temporary = jobpath / ('.job.json.' + suffix)
        _exclusive(temporary, raw)
        actual, info = _read_checked(temporary, JOB_BYTES, private=True)
        if actual != raw:
            raise ValueError('new private summary exact readback differs')
        os.replace(temporary, jobpath / 'job.json')
        _fsync_directory(jobpath)
        expected_summary = raw
        expected_files['job.json'] = raw
        expected_physical[str(jobpath / 'job.json')] = (info.st_dev, info.st_ino, info.st_mode, info.st_nlink)

    # As in the finite owner, exclusively create only a missing lock-root
    # chain first. No output scaffold/prearm/core precedes its checked FD.
    pins()
    if os.name == 'nt':
        raise OSError('checked directory-FD writer locking is unsupported on Windows')
    for path in creator.required:
        if path == root or path in root.parents:
            creator.create(path)
    m.engine._guarded_directory_path(root)
    try:
        with m.engine._posix_writer_lock(root, time.monotonic() + m.engine.WRITER_LOCK_TIMEOUT_SECONDS) as fd:
            descriptor = fd
            pins()  # Actual FD is checked before ANY selected scaffold.
            for path in creator.required:
                if path not in creator.anchors:
                    creator.create(path)
            prewrite()
            value, added = _prefix_evidence(plan, job, baselines, destination,
                uuid.uuid4().hex, identities, names, creator.owned)
            raw = m.engine._json_bytes(value)
            summary = copy.deepcopy(_bounded_json(expected_summary, JOB_BYTES))
            summary['phase'] = 'applying'
            summary['sequence'] += 1
            summary['domains'][destination].update(state='prepared', prepared_sha256=_sha(raw))
            summary_raw = m.engine._json_bytes(summary)
            union = dict(prefix.blobs)
            for digest, content in added.items():
                if digest in union and union[digest] != content:
                    raise ValueError('immutable prefix blob differs')
                union[digest] = content
            if len(union) > MAX_ITEMS:
                raise ValueError('next project prearm blob union cap exceeded')
            prospective = dict(expected_files)
            prospective.update({'job.json': summary_raw,
                'domains/' + destination + '/prepared.json': raw})
            prospective.update(('blobs/' + key, content) for key, content in union.items())
            derived = _derive_writing_store_prefix(summary_raw=summary_raw,
                original_plan_raw=original_raw, authorization_raw=inputs.authorization_raw,
                original_plan_path=inputs.original_plan_path, home=home, job_id=job_id,
                load_file=prospective.__getitem__, prepared=True, progress=coordinated)
            if dict(derived.closure[3]) != prospective:
                raise ValueError('prospective next store layout differs')
            prewrite()
            # Only the first actual writer creates these existing protocol trees.
            # Frozen originals precede canonical mkdir; durable prearm precedes core.
            for directory in (jobpath / 'blobs', jobpath / 'domains'):
                if str(directory) not in expected_physical:
                    directory.mkdir(mode=0o700)
                    info = directory.lstat()
                    expected_physical[str(directory)] = (info.st_dev, info.st_ino, info.st_mode, info.st_nlink)
                    parent_info = jobpath.lstat()
                    old = expected_physical[str(jobpath)]
                    current_parent = (parent_info.st_dev, parent_info.st_ino, parent_info.st_mode, parent_info.st_nlink)
                    if current_parent[:3] != old[:3] or current_parent[3] not in (old[3], old[3] + 1):
                        raise ValueError('private job parent identity or link count changed')
                    expected_physical[str(jobpath)] = current_parent
                    _fsync_directory(directory)
                    _fsync_directory(jobpath)
            _write_missing_prearm_blobs(jobpath, added, known_existing=MappingProxyType(dict(prefix.blobs)))
            for digest, content in added.items():
                if digest not in prefix.blobs:
                    record_file(jobpath / 'blobs' / digest, content)
            project_dir = jobpath / 'domains' / destination
            project_dir.mkdir(mode=0o700)
            info = project_dir.lstat()
            expected_physical[str(project_dir)] = (info.st_dev, info.st_ino, info.st_mode, info.st_nlink)
            parent = str(project_dir.parent)
            old = expected_physical[parent]
            parent_info = project_dir.parent.lstat()
            current_parent = (parent_info.st_dev, parent_info.st_ino, parent_info.st_mode, parent_info.st_nlink)
            # Some Linux filesystems keep directory link counts at one.
            # Only the selected new child can change this existing parent.
            if current_parent[:3] != old[:3] or current_parent[3] not in (old[3], old[3] + 1):
                raise ValueError('private domains parent identity or link count changed')
            expected_physical[parent] = current_parent
            _fsync_directory(project_dir)
            _fsync_directory(project_dir.parent)
            _exclusive(project_dir / 'prepared.json', raw)
            record_file(project_dir / 'prepared.json', raw)
            replace_summary(summary_raw, 'prearming')
            evidence[destination], phase = value, 'prepared'
            same()
            prewrite()
            def active_check(transaction):
                validate_active = (m._validate_store_progress_active_transition if coordinated
                                   else m._validate_next_store_active_transition)
                validate_active(original_raw, approved,
                    **{key: val for key, val in request.items() if key not in
                       {'original_raw', 'approved_plan_file_sha256'}},
                    destination=destination, active_transaction=transaction)

            def set_completed():
                nonlocal phase
                phase = 'completed'

            def set_recording():
                nonlocal phase
                phase = 'recording'

            with _held_store_finish(raw=raw, changes=prepared['changes'],
                    original_raw=original_raw, approved=approved, home=home, plan=plan,
                    job=job, baselines=baselines, names=names, destination=destination,
                    evidence=evidence, same=same, pins=pins, prewrite=prewrite,
                    active_check=active_check, summary=summary, prospective=prospective,
                    inputs=inputs, job_id=job_id, project_dir=project_dir,
                    record_file=record_file, replace_summary=replace_summary,
                    set_completed=set_completed, set_recording=set_recording,
                    coordinated=coordinated) as held:
                yield held
        completed_result.append((inputs._replace(job_raw=expected_summary),
            (expected_summary, *prefix.closure[1:3], tuple(sorted(expected_files.items()))),
            tuple(sorted(expected_physical.items()))))
    finally:
        alive = False

class _CheckedSelectedRollback(NamedTuple):
    originals: tuple
    metadata: tuple
    transaction_dir: Path
    retain_parent: bool
    recheck: Callable[[], None]
    restored: Callable[[], None]


def _resume_selected_store(*, request, inputs, state, published, recovered):
    """Adopt only an independently verified retained next-store preparation.

    Called by the locator-only coordinator under its actual private owner. No
    scaffold creator, baseline recapture or new preparation/UUID is permitted.
    The actual selected canonical descriptor stays live through terminal proof.
    """
    home, job_id = _path(request['home_dir']), request['job_id']
    original_raw, approved = request['original_raw'], request['approved_plan_file_sha256']
    authority = {key: val for key, val in request.items() if key != 'original_raw'}
    if request['action'] != 'resume' or state.selected is None:
        raise ValueError('retained selected migration resume required')
    plan, job, baselines = state.plan, state.original_job, state.baselines
    names, destination = state.completed, state.selected
    value = state.evidence[destination]
    evidence = state.evidence
    root = Path(value['confinement'])
    store = Path(plan['destinations'][destination]['store'])
    jobpath = _base(home) / 'jobs' / job_id
    project_dir = jobpath / 'domains' / destination
    raw = dict(state.closure[3])['domains/' + destination + '/prepared.json']
    expected_files, expected_physical = dict(state.closure[3]), dict(state.physical)
    expected_summary = state.closure[0]
    phase, alive, descriptor = 'prepared', True, None
    paths = _locations(plan, home, approved, _path(inputs.original_plan_path),
                       _path(inputs.authorization_file))
    # The canonical inventory cannot see atomic-writer remnants adjacent to
    # out-of-store context. Only inspect those namespaces, never project contents.
    context_temp_names = {}
    domain = plan['destinations'][destination]
    for name, _ in domain['context_surfaces']:
        target = Path(domain['root']) / name
        if not target.is_relative_to(store):
            context_temp_names.setdefault(target.parent, set()).add('.' + target.name + '.')

    def pins():
        if not alive:
            raise ValueError('recovery owner expired')
        _check_completed_store_bindings(plan, job, baselines, paths,
                                        (*names, destination), evidence)
        for parent, prefixes in context_temp_names.items():
            _path(parent)
            try:
                with os.scandir(parent) as entries:
                    for entry in entries:
                        if entry.name.endswith('.tmp') and any(
                                entry.name.startswith(prefix) for prefix in prefixes):
                            raise ValueError('recovery context atomic temporary requires maintenance')
            except FileNotFoundError:
                # An absent context parent supplies no adjacent namespace.
                _path(parent)
        binding = value['lock_binding']
        if _identity(root) != (binding['device'], binding['inode']):
            raise ValueError('recovery selected lock root changed')
        if descriptor is not None:
            info = os.fstat(descriptor)
            if (not stat.S_ISDIR(info.st_mode)
                    or (info.st_dev, info.st_ino) != (binding['device'], binding['inode'])):
                raise ValueError('actual held recovery descriptor differs from saved root')

    def same():
        pins()
        current_inputs = _revalidate_store_recovery_authority(**authority)
        current = _acquire_store_recovery(home_dir=home, job_id=job_id)
        if (current_inputs != inputs._replace(job_raw=expected_summary)
                or current.closure != (expected_summary, *state.closure[1:3], tuple(sorted(expected_files.items())))
                or dict(current.physical) != expected_physical):
            raise ValueError('recovery invocation authority/raw/physical closure changed')
        _evidence_equal(current.original_job, job, 'recovery original J0')
        if current.baselines != baselines:
            raise ValueError('recovery immutable originals changed')
        if phase == 'completed' and current.selected is not None:
            raise ValueError('recovery completion readback is not clean')
        pins()

    def world():
        same()
        result = backend._recovery_whole_world(original_raw=original_raw,
            approved=approved, home=home, state=state, pins=pins)
        same()
        return result

    def record_file(path, content):
        actual, info = _read_checked(path, _EVIDENCE_BYTES, private=True)
        if actual != content:
            raise ValueError('recovery completion exact readback differs')
        expected_physical[str(path)] = (info.st_dev, info.st_ino, info.st_mode, info.st_nlink)
        expected_files[path.relative_to(jobpath).as_posix()] = content

    def replace_summary(content, suffix):
        nonlocal expected_summary
        temporary = jobpath / ('.job.json.' + suffix)
        _exclusive(temporary, content)
        actual, info = _read_checked(temporary, JOB_BYTES, private=True)
        if actual != content:
            raise ValueError('recovery summary exact readback differs')
        os.replace(temporary, jobpath / 'job.json')
        _fsync_directory(jobpath)
        expected_summary = content
        expected_files['job.json'] = content
        expected_physical[str(jobpath / 'job.json')] = (info.st_dev, info.st_ino, info.st_mode, info.st_nlink)

    def set_completed():
        nonlocal phase
        phase = 'completed'

    pins()
    if os.name == 'nt':
        raise OSError('checked recovery directory-FD locking unsupported on Windows')
    try:
        with m.engine._posix_writer_lock(root, time.monotonic() + m.engine.WRITER_LOCK_TIMEOUT_SECONDS) as fd:
            descriptor = fd
            pins()
            observed = world()
            if observed.kind != 'clean':
                def recheck():
                    if world() != observed:
                        raise ValueError('selected transaction changed before rollback')
                def restored():
                    current = world()
                    targets = {str(path) for path, _ in observed.originals}
                    retained = lambda value: tuple((path, identity) for path, identity
                        in value.observations if path not in targets)
                    if retained(current) != retained(observed):
                        raise ValueError('selected metadata or untouched physical inputs changed during rollback')
                    if not current.before:
                        raise ValueError('selected rollback did not restore whole original beforestate')
                    errors = m.engine._validate_store_snapshot(
                        Path(plan['destinations'][destination]['root']), store=store,
                        authority='local' if destination == 'user' else 'project', home_dir=home)
                    if errors:
                        raise ValueError('actual restored canonical graph invalid: ' + '; '.join(errors))
                    if world() != current:
                        raise ValueError('restored world changed during actual graph validation')
                checked = _CheckedSelectedRollback(observed.originals,
                    tuple(key for key, _ in observed.metadata),
                    store / '.transactions' / value['transaction_id'],
                    any(row['path'] == '.transactions' for row in plan['destinations'][destination]['inventory']),
                    recheck, restored)
                m.engine._rollback_owned_file_transaction(checked=checked)
                observed = world()
                if not observed.before or observed.kind != 'clean':
                    raise ValueError('selected metadata cleanup did not leave exact beforestate')

            # New invocation target identities bind actual retry IO; immutable
            # preparation still binds ORIGINAL bytes, journal, UUID and backups.
            identities, target_observations = [], []
            changes = backend._prepare_domain(plan, approved, destination,
                                              baseline=baselines[destination])['changes']
            for path, after in sorted(changes.items()):
                try:
                    before, info = _read_checked(path, PLAN_BYTES)
                except FileNotFoundError:
                    before, info = None, None
                identity = None if info is None else (info.st_dev, info.st_ino)
                target_observations.append((path, before, None if info is None else
                    (info.st_dev, info.st_ino, info.st_mode)))
                if before != after:
                    identities.append((path, identity))

            def prewrite():
                if not world().before:
                    raise ValueError('recovery retry requires exact beforestate')
                backend._writing_prefix_prewrite(original_raw=original_raw, approved=approved,
                    home=home, plan=plan, baselines=baselines, completed=names,
                    evidence=evidence, destination=destination,
                    project_owned=value['owned_directories'], pins=pins)
                for path, expected, identity in target_observations:
                    try:
                        actual, info = _read_checked(path, PLAN_BYTES)
                    except FileNotFoundError:
                        actual, info = None, None
                    if actual != expected or (None if info is None else
                            (info.st_dev, info.st_ino, info.st_mode)) != identity:
                        raise ValueError('fresh recovery retry target identity or bytes changed')
                same()

            def active_check(transaction):
                current = world()
                if current.kind != 'journal' or not current.after:
                    raise ValueError('recovery forward callback requires full afterstate and own journal')
                backend._active_journal_body(plan=plan, evidence=value, baselines=baselines,
                    load_blob=lambda reference: state.blobs[_blob_reference(reference)],
                    destination=destination, active_transaction=transaction, approved=approved,
                    completed=list((*names, destination)), pins=pins, _target_identities=identities)

            with _held_store_finish(raw=raw, changes=changes, original_raw=original_raw,
                    approved=approved, home=home, plan=plan, job=job, baselines=baselines,
                    names=names, destination=destination, evidence=evidence, same=same,
                    pins=pins, prewrite=prewrite, active_check=active_check,
                    summary=_bounded_json(expected_summary, JOB_BYTES), prospective=expected_files,
                    inputs=inputs, job_id=job_id, project_dir=project_dir, record_file=record_file,
                    replace_summary=replace_summary, set_completed=set_completed,
                    set_recording=lambda: None, coordinated=True) as held:
                if observed.after:
                    recovered.append(destination)  # Observed prior publication, NOT core cleanup here.
                else:
                    held.prewrite()
                    def validate(transaction):
                        held.active(transaction)
                        return []
                    m.engine._apply_guarded_file_transaction(root, dict(held.changes),
                        transaction_store=store, transaction_id=value['transaction_id'], active_validator=validate)
                    published.append(destination)  # FIRST operation after actual canonical cleanup.
                held.after_cleanup()
            # Shared completion performed fresh clean proof while same FD live.
            same()
            backend._writing_prefix_clean(original_raw=original_raw, approved=approved,
                home=home, plan=plan, baselines=baselines, completed=(*names, destination),
                evidence=evidence, pins=pins)
            same()
        return (inputs._replace(job_raw=expected_summary),
            (expected_summary, *state.closure[1:3], tuple(sorted(expected_files.items()))),
            tuple(sorted(expected_physical.items())))
    finally:
        alive = False


@contextmanager
def _held_store_finish(*, raw, changes, original_raw, approved, home, plan, job,
        baselines, names, destination, evidence, same, pins, prewrite, active_check,
        summary, prospective, inputs, job_id, project_dir, record_file,
        replace_summary, set_completed, set_recording, coordinated):
    """Shared held forward callbacks, clean proof and missing completion IO."""
    import copy
    needs_clean_proof, clean_proven = False, False

    def active(transaction):
        nonlocal needs_clean_proof, clean_proven
        needs_clean_proof, clean_proven = True, False
        same()
        active_check(transaction)
        same()
        active_check(transaction)
        same()

    def after_cleanup():
        nonlocal needs_clean_proof, clean_proven
        needs_clean_proof, clean_proven = True, False
        same()
        backend._writing_prefix_clean(original_raw=original_raw, approved=approved,
            home=home, plan=plan, baselines=baselines, completed=(*names, destination),
            evidence=evidence, pins=pins)
        same()
        clean_proven = True

    yield _HeldProjectPrearm(raw, tuple(sorted(changes.items())), prewrite, active, after_cleanup)
    if not clean_proven:
        if needs_clean_proof:
            raise ValueError('next project completion requires successful cleanup proof')
        prewrite()
        raise ValueError('next project completion requires publication and cleanup proof')
    after_cleanup()
    value = evidence[destination]
    committed = m.engine._json_bytes(_prefix_completion(raw, plan, job, value, baselines, names))
    completed_summary = copy.deepcopy(summary)
    completed_summary['sequence'] += 1
    completed_summary['domains'][destination].update(state='committed', committed_sha256=_sha(committed))
    completed_raw = m.engine._json_bytes(completed_summary)
    receipt_name = 'domains/' + destination + '/committed.json'
    existing = prospective.get(receipt_name)
    prospective = dict(prospective, **{'job.json': completed_raw, receipt_name: committed})
    validate_files = _validate_store_progress_file_map if coordinated else _validate_completed_prefix_file_map
    validate_files(prospective, original_plan_raw=original_raw,
        original_plan_path=inputs.original_plan_path, home_dir=home, job_id=job_id)
    after_cleanup()
    if existing is None:
        _exclusive(project_dir / 'committed.json', committed)
        record_file(project_dir / 'committed.json', committed)
        set_recording()
        # Recording/readback may have exposed source or authority drift. Never
        # overwrite a substituted valid prefix with a stale summary afterwards.
        after_cleanup()
    else:
        _evidence_equal(_bounded_json(existing, _EVIDENCE_BYTES),
                        _bounded_json(committed, _EVIDENCE_BYTES), 'retained selected completion')
    replace_summary(completed_raw, 'completing')
    set_completed()
    after_cleanup()
    after_cleanup()
