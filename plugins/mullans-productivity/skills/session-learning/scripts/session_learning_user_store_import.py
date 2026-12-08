"""Private import adapter and locator-only reviewed migration controller.

The caller supplies external approval of exact private plan-file bytes. The
ordinary adapter remains stores-only; the explicit private whole-job entry owns
history and readiness finalization. No CLI, implicit consent, legacy fencing,
old receipt copying or whole-job compensating rollback is provided here.
"""
from __future__ import annotations

import copy
import hashlib
import json
import os
from pathlib import Path
import re
from typing import Callable, NamedTuple, TYPE_CHECKING

if TYPE_CHECKING:
    from session_learning_user_store_coordinator import _AuthorityInputs, _CompletedStorePrefix

import session_learning_user_store_migrate as m

e = m.engine
HEX = re.compile(r'[0-9a-f]{64}')
FOLDERS = {kind: folder for folder, kind in m.CANONICAL.items()}
_LIVE_BASELINE = object()


def _digest(value):
    if not isinstance(value, str) or not HEX.fullmatch(value):
        raise ValueError('explicit exact approved plan-file SHA256 required')
    return value


def _request(plan_file, approved, home, destination):
    _digest(approved)
    if not isinstance(home, (str, Path)) or not str(home).strip():
        raise ValueError('explicit home required')
    if not isinstance(destination, str) or not e.ID_PATTERN.fullmatch(destination):
        raise ValueError('explicit named destination required')
    if not isinstance(plan_file, (str, Path)) or not str(plan_file).strip():
        raise ValueError('explicit private plan-file required')
    raw = m._read(m._absolute(plan_file))
    if hashlib.sha256(raw).hexdigest() != approved:
        raise ValueError('approved plan-file SHA256 mismatch')
    plan = m._json(raw)
    if not isinstance(plan, dict) or type(plan.get('plan_schema_version')) is not int or plan['plan_schema_version'] != m.PLAN_VERSION:
        raise ValueError('unsupported plan version; regenerate and review')
    m._shape(plan, m.TOP_FIELDS, 'plan')
    if plan['home'] != str(m._absolute(home)) or not isinstance(plan['destinations'], dict) or destination not in plan['destinations']:
        raise ValueError('home or destination mismatch')
    return plan


def _marker(plan, approved, destination) -> dict:
    targets = {}
    for row in plan['records']:
        for target in row['review']['targets']:
            if target['destination'] == destination:
                key = (target['payload']['record_type'], target['id'])
                digest = m._hash(target['payload'])
                if key in targets and targets[key] != digest:
                    raise ValueError('conflicting import target')
                targets[key] = digest
    marker = dict(schema_version=1, namespace=m.COMPLETION_NAMESPACE,
                  import_id=m._hash([m.COMPLETION_NAMESPACE, approved, destination]),
                  approved_plan_file_sha256=approved,
                  targets=[dict(type=kind, id=identifier, payload_sha256=digest)
                           for (kind, identifier), digest in sorted(targets.items())])
    m._completion_marker(e._json_bytes(marker), marker['import_id'] + '.json')
    return marker


def _revision(destination):
    """Separate import revision: full inventory (all markers) plus pinned context."""
    return dict(schema_version=1, inventory_sha256=destination['revision'],
                context_sha256=destination['context_sha256'],
                domain_id=m._hash([destination['root'], destination['store']]))


def _project_surfaces(plan, destination, *, retry=False, _baseline_context=None):
    """Derive only approved standard pointers, retaining every pinned prefix byte.

    Plans pin hashes, not plaintext. On retry the deterministic append is
    reversible: recover the prefix and verify its original pinned digest before
    deriving the authorized post-context. No new marker/approval fields needed.
    """
    domain = plan['destinations'][destination]
    context = dict(domain['context_surfaces'])
    changes = {}
    if destination == 'user':
        return changes, domain['context_surfaces']
    names = set()
    for row in plan['records']:
        if row['review']['disposition'] not in {'project', 'duplicate'}:
            continue
        for target in row['review']['targets']:
            payload = target['payload']
            delivery = payload.get('delivery', {})
            name = delivery.get('instruction_path')
            if (target['destination'] == destination and target['publish_approved'] is True
                    and payload.get('record_type') == 'lesson'
                    and payload.get('authority') == 'project' and payload.get('status') == 'active'
                    and delivery.get('mode') == 'dynamic' and name in {'AGENTS.md', 'CLAUDE.md'}):
                if name not in context:
                    raise ValueError('publication requires pinned standard instruction context')
                names.add(name)
    block = e._instruction_pointer_block().encode('utf-8')
    for name in sorted(names):
        path = Path(domain['root']) / name
        original = context[name]
        raw = (_baseline_context[name] if _baseline_context is not None
               else m._read(path) if path.exists() or path.is_symlink() else None)
        if original is None:
            if raw is not None and (not retry or raw != block):
                raise ValueError('destination instruction context changed')
            prefix = b''
        elif raw is not None and hashlib.sha256(raw).hexdigest() == original:
            prefix = raw
        elif retry and raw is not None:
            suffix = b'\n\n' + block
            prefix = b'' if raw == block else raw[:-len(suffix)] if raw.endswith(suffix) else None
            if prefix is None or hashlib.sha256(prefix).hexdigest() != original:
                raise ValueError('destination instruction prefix changed')
        else:
            raise ValueError('destination instruction context changed')
        prefix.decode('utf-8')
        proposed = prefix if b'session-learning:index' in prefix else prefix + (b'\n\n' if prefix else b'') + block
        context[name] = hashlib.sha256(proposed).hexdigest()
        if proposed != raw:
            changes[path] = proposed
        elif retry:
            # Include exact postbytes for source guards even on a completed retry.
            changes[path] = proposed
    return changes, [[name, digest] for name, digest in sorted(context.items())]


def _source_guards(plan, fresh, destination, *, expected_inventory=None, expected_context=None,
                   owned_transaction=False):
    # Includes operational files/directories and original immutable history.
    for field in m.TOP_FIELDS - {'destinations', 'records', 'receipts', 'historical_links', 'receipt_collisions', 'blockers'}:
        if plan[field] != fresh[field]:
            raise ValueError('source inventory or plan contract changed')
    for field in ('records', 'receipts', 'historical_links'):
        strip = lambda rows: [{k: v for k, v in row.items() if k != 'review'} for row in rows]
        if strip(plan[field]) != strip(fresh[field]):
            raise ValueError('source history changed')
    for name, original in plan['destinations'].items():
        current = fresh['destinations'][name]
        if name != destination and original != current:
            raise ValueError('other destination changed')
        context = original['context_surfaces'] if expected_context is None else expected_context
        if name == destination and (context != current['context_surfaces']
                                    or original['root'] != current['root'] or original['store'] != current['store']):
            raise ValueError('destination context changed')
    blockers = set(fresh['blockers'])
    if expected_inventory is not None:
        actual = {entry['path']: entry for entry in fresh['destinations'][destination]['inventory']
                  if entry['path'].split('/')[0] != '.transactions'}
        if actual != expected_inventory:
            raise ValueError('destination changed outside exact owned transaction outputs')
        # Preflight under this same lock refused every prior journal. The core
        # transaction currently owns its journal. Exact non-journal inventory
        # equality above prevents this exception waiving unrelated layout drift.
        if owned_transaction:
            blockers -= {'pending destination journal requires reviewed maintenance',
                         'invalid or pending destination canonical layout'}
    if blockers:
        raise ValueError('unsupported or interrupted current layout')


def _relative(name):
    if (not isinstance(name, str) or not name or name == '.' or '\\' in name
            or Path(name).is_absolute() or any(part in {'', '.', '..'} for part in name.split('/'))):
        raise ValueError('invalid baseline relative path')
    return name


def _capture_baseline(plan, destination):
    """Read-only live acquisition; preparation itself only consumes pinned bytes."""
    domain = plan['destinations'][destination]
    inventory, files, errors = m._tree(m._absolute(domain['store']))
    if errors or inventory != domain['inventory']:
        raise ValueError('destination baseline inventory changed')
    context = []
    for name, digest in domain['context_surfaces']:
        path = m._absolute(Path(domain['root']) / _relative(name))
        raw = m._read(path) if path.exists() or path.is_symlink() else None
        context.append(dict(path=name, raw=raw))
    return dict(schema_version=1, destination=destination, store=domain['store'],
                files=[dict(path=name, raw=raw) for name, raw in files.items()], context=context)


def _baseline_bytes(plan, destination, baseline):
    """Verify a complete original preimage envelope, never caller postinventory.

    Inventory absence is closed-world: absent child names under an inventoried
    directory (or an absent root) are absent. Every pinned context name instead
    has its own explicit bytes-or-None entry. No input collection is retained.
    """
    m._shape(baseline, {'schema_version', 'destination', 'store', 'files', 'context'}, 'baseline')
    if type(baseline['schema_version']) is not int or baseline['schema_version'] != 1:
        raise ValueError('unsupported baseline version')
    domain = plan['destinations'][destination]
    if baseline['destination'] != destination or baseline['store'] != domain['store']:
        raise ValueError('baseline domain mismatch')
    m._shape(domain, {'root', 'store', 'inventory', 'revision', 'context_sha256',
                      'context_surfaces', 'blockers'}, 'baseline domain')
    for key in ('root', 'store'):
        value = domain[key]
        if not isinstance(value, str) or not Path(value).is_absolute() or str(Path(value)) != value or '..' in Path(value).parts:
            raise ValueError('invalid baseline domain path')
    if domain['blockers'] != []:
        raise ValueError('unsupported baseline layout')
    inventory = domain['inventory']
    if not isinstance(inventory, list) or not inventory or m._hash(inventory) != domain['revision']:
        raise ValueError('invalid baseline inventory revision')
    entries = {}
    for entry in inventory:
        if not isinstance(entry, dict) or not isinstance(entry.get('path'), str):
            raise ValueError('invalid baseline inventory entry')
        name, kind = entry['path'], entry.get('kind')
        if name != '.': _relative(name)
        if not isinstance(kind, str) or kind not in {'file', 'directory', 'absent'} or name in entries:
            raise ValueError('invalid or duplicate baseline inventory entry')
        m._shape(entry, {'path', 'kind', 'sha256'} if kind == 'file' else {'path', 'kind'}, 'baseline inventory entry')
        if kind == 'file': _digest(entry['sha256'])
        if kind == 'absent' and name != '.':
            raise ValueError('invalid baseline absence')
        entries[name] = entry
    if '.' not in entries or entries['.']['kind'] not in {'directory', 'absent'}:
        raise ValueError('invalid baseline root')
    for name, entry in entries.items():
        if name == '.': continue
        parent = str(Path(name).parent)
        if parent not in entries or entries[parent]['kind'] != 'directory':
            raise ValueError('incomplete baseline directory inventory')
        top = name.split('/')[0]
        if top not in {*m.CANONICAL, 'receipts', '.import-completions', '.transactions',
                       'index.md', 'retrieval.json', e.USER_STORE_MARKER, 'config.json', 'config.local.json'}:
            raise ValueError('unsupported baseline layout')
        if entry['kind'] == 'directory' and (name != top or top not in {*m.CANONICAL, 'receipts', '.import-completions', '.transactions'}):
            raise ValueError('unsupported baseline directory')
        if top == '.transactions' and name != top:
            raise ValueError('pending baseline journal')
        if entry['kind'] == 'file':
            parts = name.split('/')
            if top in {*m.CANONICAL, 'receipts', '.import-completions'}:
                if len(parts) != 2 or not parts[-1].endswith('.json'):
                    raise ValueError('invalid baseline canonical filename')
            elif len(parts) != 1 or top == '.transactions':
                raise ValueError('unsupported baseline file')
    files = _preimage_rows(baseline['files'], {name: entry['sha256'] for name, entry in entries.items()
                                            if entry['kind'] == 'file'}, 'files')
    for name, raw in files.items():
        top = name.split('/')[0]
        if top in {'config.json', 'config.local.json'}:
            if destination == 'user' or len(raw) > 65536:
                raise ValueError('invalid baseline configuration cap or domain')
            m._project_configuration(raw)
        elif top == e.USER_STORE_MARKER:
            if len(raw) > e.USER_STORE_READY_MAX_BYTES:
                raise ValueError('baseline readiness exceeds protocol cap')
            ready = m._json(raw)
            if ready != e.USER_STORE_READY or type(ready.get('schema_version')) is not int:
                raise ValueError('invalid baseline readiness')
        elif top == '.import-completions':
            if len(raw) > 1048576:
                raise ValueError('baseline completion exceeds protocol cap')
            m._completion_marker(raw, Path(name).name)
        elif top == 'receipts':
            m._receipt(raw, Path(name).name)
        elif top == 'retrieval.json' and len(raw) > e.MAX_RETRIEVAL_BYTES:
            raise ValueError('baseline catalog exceeds protocol cap')
    pinned = domain['context_surfaces']
    if not isinstance(pinned, list) or m._hash(pinned) != domain['context_sha256']:
        raise ValueError('invalid baseline context revision')
    context_hashes = {}
    for row in pinned:
        if not isinstance(row, list) or len(row) != 2:
            raise ValueError('invalid baseline context entry')
        name, digest = row
        _relative(name)
        if name in context_hashes:
            raise ValueError('duplicate baseline context path')
        if digest is not None: _digest(digest)
        context_hashes[name] = digest
    if not {'AGENTS.md', 'CLAUDE.md'} <= context_hashes.keys():
        raise ValueError('incomplete baseline standard context')
    context = _preimage_rows(baseline['context'], context_hashes, 'context')
    return files, context


def _preimage_rows(rows, expected, label):
    if not isinstance(rows, list):
        raise ValueError('invalid baseline ' + label)
    result = {}
    for row in rows:
        m._shape(row, {'path', 'raw'}, 'baseline preimage')
        name, raw = row['path'], row['raw']
        _relative(name)
        if name in result or name not in expected:
            raise ValueError('extra or duplicate baseline ' + label + ' path')
        digest = expected[name]
        if ((raw is not None and type(raw) is not bytes)
                or (digest is None and raw is not None)
                or (digest is not None and (raw is None or hashlib.sha256(raw).hexdigest() != digest))):
            raise ValueError('baseline ' + label + ' preimage hash or absence mismatch')
        result[name] = raw
    if result.keys() != expected.keys():
        raise ValueError('incomplete baseline ' + label)
    return result


def _prepare_domain(plan, approved, destination, *, baseline=_LIVE_BASELINE) -> dict:
    """Derive a single-domain import, read-only; NOT transition validation/consent.

    An omitted baseline selects live acquisition before the same algorithm. An
    explicitly supplied empty/malformed baseline refuses, never falls back.
    C2 must separately bind original authority and every fresh source/domain pin.
    """
    try:
        _digest(approved)
        plan = copy.deepcopy(plan)
        if (not isinstance(plan, dict) or type(plan.get('plan_schema_version')) is not int
                or plan['plan_schema_version'] != m.PLAN_VERSION):
            raise ValueError('unsupported plan version; regenerate and review')
        m._shape(plan, m.TOP_FIELDS, 'plan')
        m._hash(plan)  # Reject nonfinite/unsafe data before deriving any bytes.
        if not isinstance(destination, str) or destination not in plan['destinations']:
            raise ValueError('invalid preparation destination')
        live = baseline is _LIVE_BASELINE
        if live:
            baseline = _capture_baseline(plan, destination)
        files, context = _baseline_bytes(plan, destination, baseline)
        prepared = _prepare_from_baseline(plan, approved, destination, files, context)
        # The old live preflight refused an orphan index even though derivation
        # proposes removing it. Preserve that public refusal; closed derivation
        # evidence is not permission to publish such a change.
        index = Path(plan['destinations'][destination]['store']) / 'index.md'
        if live and index in prepared['changes'] and prepared['changes'][index] is None:
            raise ValueError('complete prospective canonical graph validation failed: '
                             'index exists without lesson records')
        return prepared
    except (KeyError, TypeError, AttributeError) as exc:
        raise ValueError('malformed preparation protocol') from exc


def _prepare_from_baseline(plan, approved, destination, files, context) -> dict:
    domain = plan['destinations'][destination]
    store, root = Path(domain['store']), Path(domain['root'])
    authority = 'local' if destination == 'user' else 'project'
    records = {kind: [] for kind in FOLDERS}
    retained = {}
    for name, raw in files.items():
        folder = name.split('/')[0]
        if folder not in m.CANONICAL: continue
        kind = m.CANONICAL[folder]
        original = m._json(raw)
        if not isinstance(original, dict) or type(original.get('schema_version')) is not int:
            raise ValueError('invalid baseline canonical schema version')
        record = m._normalize(original, kind, authority)
        path = store / name
        records[kind].append({**record, '_path': str(path)})
        retained[(kind, record['id'])] = record
    changes = {}
    for row in plan['records']:
        review = row['review']
        for target in review['targets']:
            if target['destination'] != destination: continue
            payload, identifier = target['payload'], target['id']
            if (not isinstance(identifier, str) or not e.ID_PATTERN.fullmatch(identifier)
                    or not isinstance(payload, dict) or payload.get('id') != identifier
                    or payload.get('record_type') not in FOLDERS
                    or review['disposition'] not in {'general', 'project', 'duplicate'}
                    or type(target['publish_approved']) is not bool
                    or (destination != 'user' and target['publish_approved'] is not True)):
                raise ValueError('invalid approved preparation target')
            if type(payload.get('schema_version')) is not int:
                raise ValueError('invalid approved canonical schema version')
            kind = payload['record_type']
            path = store / FOLDERS[kind] / (identifier + '.json')
            if review['disposition'] == 'duplicate':
                original = retained.get((kind, identifier))
                if original != payload or m._hash(row['record']) != m._hash(original):
                    raise ValueError('duplicate requires exact original retained content')
                continue
            if path.relative_to(store).as_posix() in files or path in changes:
                raise ValueError('import refuses existing canonical target')
            changes[path] = e._json_bytes(payload)
            records[kind].append({**copy.deepcopy(payload), '_path': str(path)})
    surfaces, expected_context = _project_surfaces(plan, destination, _baseline_context=context)
    selected = {store / name: raw for name, raw in files.items()}
    selected.update({root / name: raw for name, raw in context.items()})
    # Complete inventory proves exact absence of these derived names.
    for name in ('index.md', 'retrieval.json'):
        selected.setdefault(store / name, None)
    derived = e._derived_changes(store, records['lesson'], authority=authority,
                                 _closed_files=e._ClosedSnapshotFiles(selected))
    selected.update(derived)
    selected.update(surfaces)
    preloaded = (records['lesson'], [], records['evidence'], [], records['case'], [])
    errors = e._validate_store_snapshot(root, store=store, authority=authority,
                                       home_dir=plan['home'], _preloaded=preloaded,
                                       _closed_files=e._ClosedSnapshotFiles(selected))
    if errors:
        raise ValueError('complete prospective canonical graph validation failed: ' + '; '.join(errors))
    changes.update(derived)
    changes.update(surfaces)
    marker = _marker(plan, approved, destination)
    changes[store / '.import-completions' / (marker['import_id'] + '.json')] = e._json_bytes(marker)
    return dict(changes=changes, marker=marker, context_surfaces=expected_context,
                inventory=_post_inventory(domain, changes, project_surfaces=surfaces))


def _snapshot(plan, destination):
    """Existing current-state retry check; preparation uses the shared seam."""
    domain = plan['destinations'][destination]
    errors = e._validate_store_snapshot(Path(domain['root']), store=Path(domain['store']),
                                       authority='local' if destination == 'user' else 'project',
                                       home_dir=plan['home'])
    if errors:
        raise ValueError('complete prospective canonical graph validation failed: ' + '; '.join(errors))
    return {}


def _fresh(plan):
    return m.build_plan(home_dir=plan['home'], project_roots=plan['project_roots'],
                        source_project_roots=plan['source_project_roots'])


def _post_inventory(domain, changes, *, project_surfaces=None):
    """Exact prospective raw-byte inventory, excluding only transaction metadata."""
    store = Path(domain['store'])
    result = {entry['path']: entry for entry in domain['inventory']
              if entry['path'].split('/')[0] != '.transactions'}
    result['.'] = {'path': '.', 'kind': 'directory'}
    for path, raw in changes.items():
        if not path.is_relative_to(store):
            if project_surfaces is None or path not in project_surfaces or raw != project_surfaces[path]:
                raise ValueError('unapproved out-of-store transaction output')
            continue  # Exact approved project bytes are guarded as context.
        name = path.relative_to(store).as_posix()
        if raw is None:
            result.pop(name, None)
            continue
        result[name] = dict(path=name, kind='file', sha256=hashlib.sha256(raw).hexdigest())
        parent = path.parent
        while parent != store:
            name = parent.relative_to(store).as_posix()
            result[name] = dict(path=name, kind='directory')
            parent = parent.parent
    return result


class _TransitionPreparation(NamedTuple):
    """Immutable observation, NEVER reusable write authorization.

    Inventories/context/physical claims use canonical JSON bytes; changes and
    preimages are sorted pairs. C4 must acquire real locks and recheck at entry.
    """
    status: str
    destination: str
    original_raw: bytes
    approved_plan_file_sha256: str
    changes: tuple[tuple[Path, bytes | None], ...]
    preimages: tuple[tuple[Path, bytes | None], ...]
    marker_raw: bytes | None
    before_inventory_raw: bytes
    after_inventory_raw: bytes
    before_context_raw: bytes
    after_context_raw: bytes
    confinement: Path
    physical_expectations_raw: bytes
    authorization: str = 'not-granted'


def _physical_transition_inputs(plan, approved, transition):
    return _physical_transition_world(plan, approved, transition, _canonical_tree_reader=None)


def _physical_transition_world(plan, approved, transition, *, _canonical_tree_reader,
                               _selected_world=None):
    """Fresh descriptors for declared inputs, not an unrelated home scan.

    Only the live owning controller supplies its verified empty-scaffold tree
    acquisition. Raw source endpoints and every file/context descriptor remain
    real. This private reader seam is not a public ownership capability.

    C2 separately proves logical state. No source=destination exemption: even
    an identical lexical role passes the same nlink/no-follow checks.
    """
    import session_learning_user_store_coordinator as c
    count = 0

    def inventory(root, entries):
        nonlocal count
        count += len(entries)
        if count > c.MAX_NODES:
            raise ValueError('physical input inventory cap exceeded')
        for entry in entries:
            path = c._path(root if entry['path'] == '.' else root / _relative(entry['path']))
            if entry['kind'] == 'file':
                raw = c._read(path, c.PLAN_BYTES)
                if c._sha(raw) != entry['sha256']:
                    raise ValueError('physical input bytes changed')
            elif entry['kind'] == 'directory':
                c._identity(path)
            elif entry['kind'] != 'absent' or path.exists():
                raise ValueError('physical input absence changed')

    def context(root, store, surfaces):
        nonlocal count
        count += len(surfaces)
        if count > c.MAX_NODES:
            raise ValueError('physical input inventory cap exceeded')
        for name, digest in surfaces:
            path = c._path(root / _relative(name))
            protected = [c._base(Path(plan['home'])),
                         Path(plan['home']) / '.agents/learning/projects']
            protected.extend(Path(d['store']) for d in plan['destinations'].values()
                             if Path(d['store']) != store)
            protected.extend(Path(p) for p in [*plan['project_roots'].values(),
                                               *plan['source_project_roots'].values()]
                             if Path(p) != root)
            if any(c._overlap(path, item) for item in protected):
                raise ValueError('context overlaps protected operational/source/domain location')
            if digest is None:
                if path.exists():
                    raise ValueError('physical context absence changed')
            elif c._sha(c._read(path, c.PLAN_BYTES)) != digest:
                raise ValueError('physical context bytes changed')

    inventory(Path(plan['home']) / '.agents/learning/projects', plan['source_inventory'])
    stores = set()
    for name, domain in plan['destinations'].items():
        entries, surfaces = domain['inventory'], domain['context_surfaces']
        writing = any(t['destination'] == name for r in plan['records'] for t in r['review']['targets'])
        if name in transition['completed'] and writing:
            prepared = _prepare_domain(plan, approved, name, baseline=transition['baselines'][name])
            entries = list(prepared['inventory'].values())
            surfaces = prepared['context_surfaces']
        store = Path(domain['store'])
        if _selected_world is not None and store == _selected_world[0]:
            # Independently checked REAL mixed inventory/context, never the
            # logical baseline view used by the whole-plan comparator.
            entries, surfaces = _selected_world[1:]
            inventory(store, entries)
        elif _canonical_tree_reader is not None:
            acquired, _, errors = _canonical_tree_reader(store)
            if errors or acquired != sorted(entries, key=lambda row: row['path']):
                raise ValueError('physical canonical prestate changed')
            # Directory absences may be projected by the controller only after
            # proving actual empty owned inode chains. Files still use nofollow
            # single-link descriptors below; no raw source endpoint is projected.
            inventory(store, [entry for entry in entries if entry['kind'] != 'absent'])
        else:
            inventory(store, entries)
        context(Path(domain['root']), store, surfaces)
        stores.add(str(store))
    # Exactly declared retained inputs already inspected by C2's fresh planner,
    # not arbitrary checkouts under home or every source-project mapping.
    retained, source_pins = c._historical_location_claims(plan, Path(plan['home']))
    for path, expected in source_pins.items():
        if c._identity(path) != expected:
            raise ValueError('historical source directory identity changed')
    # Source files already passed the real descriptor inventory above. Their
    # staging layout is not a destination schema or projection context.
    for name in sorted(str(path) for path in retained if str(path) not in stores):
        store = c._path(name)
        domain, _ = m._destination(store.parent, store)
        if domain['blockers']:
            raise ValueError('invalid retained physical canonical inputs')
        inventory(store, domain['inventory'])
        context(store.parent, store, domain['context_surfaces'])


def _prepare_transition_domain(*, original_raw, approved_plan_file_sha256, transition,
                               home_dir, destination, job_id, authorization_file, action):
    """Read-only next-domain preparation from fresh authority + C2 + C3a.

    Accept locators, never caller authority observations, sampled bindings or a
    cached _ValidatedTransition. No locks, scaffolds, progress, recovery or core
    transaction calls. Source/private binding is distinct from C2 world proof.
    """
    import session_learning_user_store_coordinator as c
    inputs = c._revalidate_job_authority(home_dir=home_dir, job_id=job_id,
        approved_plan_file_sha256=approved_plan_file_sha256,
        authorization_file=authorization_file, action=action)
    if action not in {'apply', 'resume'}:
        raise ValueError('explicit forward preparation action required')
    if type(original_raw) is not bytes or original_raw != inputs.original_raw:
        raise ValueError('supplied original raw bytes differ from immutable authority')
    # Snapshot the protocol, not the world. No caller can redirect derivation
    # by mutating maps after fresh C2 validation consumes the original views.
    transition = copy.deepcopy(transition)
    validated = m._validate_transition(original_raw, approved_plan_file_sha256,
                                        transition, home_dir=home_dir)
    offset = len(validated.completed)
    if (offset == len(validated.domain_order) or type(destination) is not str
            or destination != validated.domain_order[offset]):
        raise ValueError('only the exact next domain may be prepared')
    plan = m._json(original_raw)
    home = c._path(home_dir)
    paths = c._locations(plan, home, approved_plan_file_sha256,
                         c._path(inputs.original_plan_path), c._path(inputs.authorization_file))
    job = c._bounded_json(inputs.job_raw, c.JOB_BYTES)
    initial = job['initial_directory_bindings']
    observed = c._check_transition_bindings(initial, paths, plan, validated.completed)
    _physical_transition_inputs(plan, approved_plan_file_sha256, transition)
    return _prepare_transition_candidate(plan=plan, approved=approved_plan_file_sha256,
        original_raw=original_raw, transition=transition, home=home, destination=destination,
        initial=initial, paths=paths, observed=observed)[0]


def _prepare_transition_candidate(*, plan, approved, original_raw, transition, home,
        destination, initial, paths, observed, verified_user_owned_directories=None):
    """Shared closed candidate/preimage/encoding body, not an authority gate."""
    import session_learning_user_store_coordinator as c
    domain = plan['destinations'][destination]
    root, store = Path(domain['root']), Path(domain['store'])
    confinement = store if destination == 'user' else root
    writing = any(t['destination'] == destination for r in plan['records'] for t in r['review']['targets'])
    if writing:
        prepared = _prepare_domain(plan, approved, destination,
                                    baseline=transition['baselines'][destination])
        changes, marker = prepared['changes'], e._json_bytes(prepared['marker'])
        after = sorted(prepared['inventory'].values(), key=lambda row: row['path'])
        context = prepared['context_surfaces']
    else:
        changes, marker = {}, None
        after, context = domain['inventory'], domain['context_surfaces']
    files, contexts = _baseline_bytes(plan, destination, transition['baselines'][destination])
    before = {store / name: raw for name, raw in files.items()}
    before.update({root / name: raw for name, raw in contexts.items()})
    preimages, target_observations = {}, []
    for path in changes:
        path = c._path(path)
        if not path.is_relative_to(confinement) or path == confinement or c._overlap(path, c._base(home)):
            raise ValueError('unconfined preparation target')
        if not path.is_relative_to(store) and path not in {root / 'AGENTS.md', root / 'CLAUDE.md'}:
            raise ValueError('unapproved preparation context target')
        if path.exists():
            actual, info = c._read_checked(path, c.PLAN_BYTES)
            identity = (info.st_dev, info.st_ino, info.st_mode)
        else:
            actual, identity = None, None
        if actual != before.get(path):
            raise ValueError('actual target preimage differs from original baseline')
        preimages[path] = actual
        target_observations.append((path, identity))
    physical = dict(initial_bindings=initial, current_bindings=c._bindings(paths),
        prospective_target_parents=c._bindings({str(path.parent): path.parent for path in changes}),
        observed_prefix_directories_not_owned=observed,
        locked_fd_proof=False, scaffold_ownership_proof=False)
    if verified_user_owned_directories is not None:
        physical['verified_user_owned_directories'] = copy.deepcopy(verified_user_owned_directories)
    def encoded(value):
        return json.dumps(value, sort_keys=True, separators=(',', ':'),
                          ensure_ascii=True, allow_nan=False).encode('utf-8')
    return _TransitionPreparation('prepared-readonly' if writing else 'verified-no-write',
        destination, original_raw, approved,
        tuple(sorted(changes.items())), tuple(sorted(preimages.items())), marker,
        encoded(domain['inventory']), encoded(after),
        encoded(domain['context_surfaces']), encoded(context), confinement,
        encoded(physical)), tuple(sorted(target_observations))


def _observe_committed_user_prefix(*, original_raw, approved_plan_file_sha256,
        home_dir, job_id, authorization_file, action):
    """Fresh current U2 + complete USER/world proof, never a writer capability.

    Retained claims are checked against approval and actual original/owned pins
    (Option A), not authenticated historical invocation memory. Repeated reads
    close this query only; no lease, lock, progress or adoption is established.
    """
    import session_learning_user_store_coordinator as c
    if type(action) is not str or action not in {'apply', 'resume'}:
        raise ValueError('explicit forward prefix observation action required')
    approved = _digest(approved_plan_file_sha256)
    if (type(original_raw) is not bytes or len(original_raw) > c.PLAN_BYTES
            or c._sha(original_raw) != approved):
        raise ValueError('exact approved original raw bytes required within plan cap')
    authority = dict(home_dir=home_dir, job_id=job_id,
        approved_plan_file_sha256=approved, authorization_file=authorization_file, action=action)
    inputs = c._revalidate_completion_authority(**authority)
    closure = c._read_completion_inputs(home_dir=home_dir, job_id=job_id)
    if (original_raw != inputs.original_raw
            or closure[:3] != (inputs.job_raw, original_raw, inputs.authorization_raw)):
        raise ValueError('fresh committed prefix authority changed')
    if closure[3] is None or closure[4] is None:
        raise ValueError('recorded USER U2 prefix required')
    # The fixed reader reconstructed all typed P0/A1/U2 fields and independently
    # derived the seven-field receipt plus exact referenced private blob union.
    home = c._path(home_dir)
    plan = c._plan_input(original_raw, approved, home)
    job = c._bounded_json(closure[0], c.JOB_BYTES)
    jobpath = c._base(home) / 'jobs' / job_id
    def load_blob(reference):
        digest = c._blob_reference(reference)
        raw = c._read(jobpath / reference, c._EVIDENCE_BYTES, private=True)
        if c._sha(raw) != digest:
            raise ValueError('private blob SHA256 mismatch')
        return raw
    evidence, baselines, _ = c._decode_prearm(closure[3], plan, job, load_blob)
    paths = c._locations(plan, home, approved, c._path(inputs.original_plan_path),
                          c._path(inputs.authorization_file))
    bindings = c._bindings(paths)
    proof = dict(original_raw=original_raw, approved_plan_file_sha256=approved,
        home_dir=home_dir, destination='user', plan=plan, job=job,
        evidence=evidence, baselines=baselines, paths=paths)
    _clean_user_poststate_body(**proof)
    # Reacquire the whole world at the closing boundary too: private raw
    # stability and directory pins alone cannot detect late source/journal drift.
    # This is a second fresh observation, not a lease or historical writer proof.
    _clean_user_poststate_body(**proof)
    closing_inputs = c._revalidate_completion_authority(**authority)
    closing = c._read_completion_inputs(home_dir=home_dir, job_id=job_id)
    if closing_inputs != inputs or closing != closure:
        raise ValueError('committed prefix raw closure changed during query')
    c._check_owned_bindings(job['initial_directory_bindings'], paths, plan, baselines,
                            'user', evidence['owned_directories'])
    if c._bindings(paths) != bindings:
        raise ValueError('committed prefix physical observations changed during query')
    # Private facts consumed only by the fixed adapter. No writer accepts this
    # tuple, and callers cannot inject it into a later query.
    return inputs, closure, plan, job, evidence, baselines, paths, bindings


class _CompletedPrefixObservation(NamedTuple):
    """Invocation-local observations, not permission for a future owner."""
    inputs: _AuthorityInputs
    state: _CompletedStorePrefix
    paths: dict
    bindings: dict
    completed: tuple
    authorization: str = 'not-granted'


def _completed_store_world_body(*, original_raw, approved, home, state, paths):
    """Ordinary real C2/source proof plus EVERY completed store and owned union."""
    import session_learning_user_store_coordinator as c
    transition = dict(schema_version=1, kind='committed-prefix-v1',
                      completed=list(state.completed), baselines=state.baselines)
    m._validate_transition(original_raw, approved, transition, home_dir=home)
    _physical_transition_inputs(state.plan, approved, transition)
    c._check_completed_store_bindings(state.plan, state.original_job, state.baselines,
                                      paths, state.completed, state.evidence)
    for name in state.completed:
        if name not in state.evidence:
            continue  # The strict codec independently proved zero reviewed targets.
        _domain_poststate_body(plan=state.plan, approved=approved, destination=name,
            evidence=state.evidence[name], baselines=state.baselines)


def _observe_completed_store_prefix(*, original_raw, approved_plan_file_sha256,
        home_dir, job_id, authorization_file, action):
    """Locator-only read-only complete writing-prefix observation (Option A).

    Fresh independent authority and retained originals, two real full-world
    proofs and exact closing RAW/physical closure. No locks or effects, no
    active-state admission, recovery, publication or reusable writer capability.
    Future writers must reacquire these facts inside their actual ownership.
    """
    import session_learning_user_store_coordinator as c
    approved = _digest(approved_plan_file_sha256)
    if type(action) is not str or action not in {'apply', 'resume'}:
        raise ValueError('explicit forward completed prefix observation action required')
    if (type(original_raw) is not bytes or len(original_raw) > c.PLAN_BYTES
            or c._sha(original_raw) != approved):
        raise ValueError('exact approved original raw bytes required within plan cap')
    authority = dict(home_dir=home_dir, job_id=job_id,
        approved_plan_file_sha256=approved, authorization_file=authorization_file, action=action)
    inputs = c._revalidate_completed_store_authority(**authority)
    state = c._acquire_completed_store_prefix(home_dir=home_dir, job_id=job_id)
    if (original_raw != inputs.original_raw
            or state.closure[:3] != (inputs.job_raw, original_raw, inputs.authorization_raw)):
        raise ValueError('fresh completed prefix authority changed')
    home = c._path(home_dir)
    paths = c._locations(state.plan, home, approved, c._path(inputs.original_plan_path),
                          c._path(inputs.authorization_file))
    bindings = c._bindings(paths)
    proof = dict(original_raw=original_raw, approved=approved, home=home, state=state, paths=paths)
    _completed_store_world_body(**proof)
    _completed_store_world_body(**proof)
    closing_inputs = c._revalidate_completed_store_authority(**authority)
    closing = c._acquire_completed_store_prefix(home_dir=home_dir, job_id=job_id)
    if closing_inputs != inputs or closing != state:
        raise ValueError('completed prefix raw closure or physical inputs changed during query')
    c._check_completed_store_bindings(state.plan, state.original_job, state.baselines,
                                      paths, state.completed, state.evidence)
    if c._bindings(paths) != bindings:
        raise ValueError('completed prefix physical observations changed during query')
    return _CompletedPrefixObservation(inputs, state, paths, bindings, state.completed)


def _observe_store_progress(*, original_raw, approved_plan_file_sha256,
        home_dir, job_id, authorization_file, action):
    """Fresh mixed/pristine proof; observations never grant publication permission."""
    import session_learning_user_store_coordinator as c
    approved = _digest(approved_plan_file_sha256)
    if type(original_raw) is not bytes or len(original_raw) > c.PLAN_BYTES or c._sha(original_raw) != approved:
        raise ValueError('exact approved original raw bytes required')
    authority = dict(home_dir=home_dir, job_id=job_id, approved_plan_file_sha256=approved,
                     authorization_file=authorization_file, action=action)
    inputs = c._revalidate_store_progress_authority(**authority)
    state = c._acquire_store_progress(home_dir=home_dir, job_id=job_id)
    if original_raw != inputs.original_raw or state.closure[:3] != (
            inputs.job_raw, original_raw, inputs.authorization_raw):
        raise ValueError('fresh store progress authority changed')
    home = c._path(home_dir)
    paths = c._locations(state.plan, home, approved, c._path(inputs.original_plan_path),
                        c._path(inputs.authorization_file))
    bindings = c._bindings(paths)
    if not state.evidence:
        # No canonical payload has been overwritten. Reacquisition proves the
        # approved original world, not a stronger authenticated historical copy.
        c._check_bindings(state.original_job['initial_directory_bindings'], paths)
        validation = m.validate_plan(state.plan, home_dir=home)
        if not validation['complete']:
            raise ValueError('pristine original review incomplete: ' + '; '.join(validation['errors']))
        baselines = {name: _capture_baseline(state.plan, name) for name in state.plan['destinations']}
        for name, baseline in baselines.items():
            _baseline_bytes(state.plan, name, baseline)
        state = state._replace(baselines=baselines)
    proof = dict(original_raw=original_raw, approved=approved, home=home, state=state, paths=paths)
    _completed_store_world_body(**proof)
    _completed_store_world_body(**proof)
    closing_inputs = c._revalidate_store_progress_authority(**authority)
    closing = c._acquire_store_progress(home_dir=home, job_id=job_id)
    if not closing.evidence:
        closing = closing._replace(baselines=state.baselines)
    if closing_inputs != inputs or closing != state:
        raise ValueError('store progress raw closure or physical inputs changed during query')
    c._check_completed_store_bindings(state.plan, state.original_job, state.baselines,
                                      paths, state.completed, state.evidence)
    if c._bindings(paths) != bindings:
        raise ValueError('store progress physical bindings changed during query')
    # Closing private readback is not a substitute for a real source/graph
    # acquisition. Drift after the earlier positive proof must still refuse.
    _completed_store_world_body(**proof)
    terminal_inputs = c._revalidate_store_progress_authority(**authority)
    terminal = c._acquire_store_progress(home_dir=home, job_id=job_id)
    if not terminal.evidence:
        terminal = terminal._replace(baselines=state.baselines)
    if terminal_inputs != inputs or terminal != state or c._bindings(paths) != bindings:
        raise ValueError('store progress terminal authority/raw/physical closure changed')
    return _CompletedPrefixObservation(inputs, state, paths, bindings, state.completed)


class _RecoveryWorld(NamedTuple):
    kind: str
    inventory: list
    surfaces: list
    observations: tuple
    metadata: tuple
    originals: tuple
    before: bool
    after: bool


def _recovery_selected_world(*, state, pins):
    """Prove real physical closure BEFORE supplying any logical baseline view.

    No complete-current-graph requirement: an exact permitted per-file mixture
    may contain a case whose new lesson has not yet been written. Both complete
    graphs are independently validated by the original/derived plan machinery.
    """
    import session_learning_user_store_coordinator as c
    pins()
    name, plan = state.selected, state.plan
    evidence = state.evidence[name]
    domain = plan['destinations'][name]
    store, root = Path(domain['store']), Path(domain['root'])
    confinement = Path(evidence['confinement'])
    parent, txndir = store / '.transactions', store / '.transactions' / evidence['transaction_id']
    load = lambda reference: state.blobs[c._blob_reference(reference)]
    files, contexts = _baseline_bytes(plan, name, state.baselines[name])
    original = {store / key: raw for key, raw in files.items()}
    original.update({root / key: raw for key, raw in contexts.items()})
    changes = {confinement / row['relative_to_confinement']:
               None if row['after_blob'] is None else load(row['after_blob'])
               for row in evidence['changes']}
    observations = {}
    def file(path, *, private=False):
        try:
            raw, info = c._read_checked(path, c._EVIDENCE_BYTES, private=private)
        except FileNotFoundError:
            c._path(path)  # A dangling link is not approved absence.
            observations[str(path)] = None
            return None
        observations[str(path)] = (info.st_dev, info.st_ino, info.st_mode, info.st_nlink)
        return raw
    def directory(path):
        c._identity(path)
        info = path.lstat()
        if not info.st_mode & 0o444 or not info.st_mode & 0o111:
            raise ValueError('unreadable recovery directory')
        observations[str(path)] = (info.st_dev, info.st_ino, info.st_mode, info.st_nlink)

    effective = [(path, original.get(path)) for path, after in sorted(changes.items())
                 if original.get(path) != after]
    backups = {f'{index:04d}.bak': raw for index, (_, raw) in enumerate(effective) if raw is not None}
    metadata, kind = {}, 'clean'
    if parent.exists():
        directory(parent)
        children = {path.name for path in parent.iterdir()}
        if children:
            if children != {evidence['transaction_id']}:
                raise ValueError('foreign or extra recovery transaction')
            directory(txndir)
            present = {path.name for path in txndir.iterdir()}
            if 'journal.json' in present:
                metadata = dict(backups, **{'journal.json': load(evidence['expected_after']['journal']['journal_blob'])})
                kind = 'journal'
                if present != set(metadata):
                    raise ValueError('incomplete or extra selected journal metadata')
            else:
                sequence = list(backups)
                if present != set(sequence[:len(present)]):
                    raise ValueError('invalid selected prejournal backup prefix')
                metadata = {key: backups[key] for key in sequence if key in present}
                kind = 'prejournal'
            # Enumerate and check EVERY entry before restoring even one target.
            for key, raw in metadata.items():
                if file(txndir / key, private=True) != raw:
                    raise ValueError('selected journal or backup differs from original evidence')

    expected = {row['path']: row for row in domain['inventory'] if row['kind'] != 'absent'}
    for row in evidence['owned_directories']:
        path = Path(row['path'])
        if path.is_relative_to(store):
            key = '.' if path == store else path.relative_to(store).as_posix()
            expected[key] = dict(path=key, kind='directory')
    is_before, is_after = True, True
    for path, after in changes.items():
        actual = file(path)
        before = original.get(path)
        if actual not in (before, after):
            raise ValueError('recovery target is neither approved before nor after bytes')
        is_before &= actual == before
        is_after &= actual == after
        if path.is_relative_to(store):
            key = path.relative_to(store).as_posix()
            if actual is None:
                expected.pop(key, None)
            else:
                expected[key] = dict(path=key, kind='file', sha256=c._sha(actual))
    if kind != 'clean':
        expected['.transactions'] = dict(path='.transactions', kind='directory')
        prefix = '.transactions/' + evidence['transaction_id']
        expected[prefix] = dict(path=prefix, kind='directory')
        for key, raw in metadata.items():
            key = prefix + '/' + key
            expected[key] = dict(path=key, kind='file', sha256=c._sha(raw))
    elif not parent.exists():
        # Engine cleanup legitimately removes even an originally empty parent.
        # This is an AFTER topology only; beforestate still requires its original.
        expected.pop('.transactions', None)
        if any(row['path'] == '.transactions' for row in domain['inventory']):
            is_before = False
    inventory, _, errors = m._tree(store)
    if errors or inventory != sorted(expected.values(), key=lambda row: row['path']):
        raise ValueError('recovery complete physical store layout differs')
    for row in inventory:
        path = store if row['path'] == '.' else store / row['path']
        if row['kind'] == 'directory':
            directory(path)
        elif row['kind'] == 'file':
            if c._sha(file(path)) != row['sha256']:
                raise ValueError('recovery physical store changed during acquisition')
        else:
            raise ValueError('unsupported recovery node')
    surfaces = []
    after_surfaces = dict(evidence['expected_after']['context_surfaces'])
    for key, before in sorted(contexts.items()):
        path, actual = root / key, file(root / key)
        if path not in changes and actual != before:
            raise ValueError('unrelated recovery context changed')
        if (None if actual is None else c._sha(actual)) not in (
                None if before is None else c._sha(before), after_surfaces[key]):
            raise ValueError('recovery context differs from approved sides')
        surfaces.append([key, None if actual is None else c._sha(actual)])
    if kind == 'prejournal' and not is_before:
        raise ValueError('prejournal recovery requires complete unchanged beforestate')
    if kind == 'clean' and not (is_before or is_after):
        raise ValueError('no-journal recovery requires complete exact before or afterstate')
    if ('domains/' + name + '/committed.json' in dict(state.closure[3])
            and (kind != 'clean' or not is_after)):
        raise ValueError('retained completion requires clean exact afterstate')
    pins()
    return _RecoveryWorld(kind, inventory, surfaces, tuple(sorted(observations.items())),
                          tuple(sorted(metadata.items())), tuple(effective), is_before, is_after)


def _recovery_whole_world(*, original_raw, approved, home, state, pins):
    """Checked mixed physical acquisition + closed logical original comparison.

    Every planner query repeats actual selected IO; all source IO remains real.
    The selected physical helper consumes actual mixed bytes, not the projection.
    """
    first = _recovery_selected_world(state=state, pins=pins)
    name = state.selected
    domain = state.plan['destinations'][name]
    store, root = Path(domain['store']), Path(domain['root'])
    files, contexts = _baseline_bytes(state.plan, name, state.baselines[name])
    def check():
        current = _recovery_selected_world(state=state, pins=pins)
        if current != first:
            raise ValueError('selected recovery world changed between queries')
    def tree(path):
        check()
        if path == store:
            return list(domain['inventory']), dict(files), []
        if path == store / '.transactions':
            existed = any(row['path'] == '.transactions' for row in domain['inventory'])
            return [dict(path='.', kind='directory' if existed else 'absent')], {}, []
        return m._tree(path)
    def context(path, key):
        check()
        if path == root:
            if key not in contexts:
                raise ValueError('unapproved recovery context query')
            return contexts[key]
        target = path / key
        import session_learning_user_store_coordinator as c
        try:
            return c._read(target, c.PLAN_BYTES)
        except FileNotFoundError:
            c._path(target)
            return None
    transition = dict(schema_version=1, kind='committed-prefix-v1',
                      completed=list(state.completed), baselines=state.baselines)
    m._validate_transition_world(original_raw, approved, transition, home_dir=home,
        _tree_reader=tree, _context_reader=context, _active_domain=None)
    _physical_transition_world(state.plan, approved, transition, _canonical_tree_reader=None,
                              _selected_world=(store, first.inventory, first.surfaces))
    for completed in state.completed:
        if completed in state.evidence:
            _domain_poststate_body(plan=state.plan, approved=approved, destination=completed,
                evidence=state.evidence[completed], baselines=state.baselines)
    check()
    return first


class _StoreProgressUnconfirmed(ValueError):
    def __init__(self, outcomes, published, recovered=()):
        super().__init__('store progress unconfirmed; earlier outcomes retained; '
            'completed writing stores remain published; '
            'private partial state preserved; completed stores: ' +
            ', '.join(row['destination'] for row in outcomes) +
            '; canonical cleanup observed: ' + ', '.join(published) +
            '; recovered exact prior publication observed: ' + ', '.join(recovered))
        self.completed_outcomes = copy.deepcopy(outcomes)
        self.canonical_publications = tuple(published)
        self.recovered_publications = tuple(recovered)


def _coordinate_stores(*, original_raw, approved_plan_file_sha256, home_dir,
                       job_id, authorization_file, action, plan_file=None):
    """Apply all approved stores in fixed order under ONE actual private owner.

    No subset, caller proof, baseline, reader or lock permission is accepted.
    Completion here is stores-only: history/readiness/finalization stay unchanged.
    """
    import session_learning_user_store_coordinator as c
    approved = _digest(approved_plan_file_sha256)
    _digest(job_id)
    home = c._path(home_dir)
    if job_id != c._job_id(approved, home):
        raise ValueError('external job identity mismatch')
    if type(action) is not str or action not in {'apply', 'resume'}:
        raise ValueError('explicit forward store coordination action required')
    if type(original_raw) is not bytes or len(original_raw) > c.PLAN_BYTES or c._sha(original_raw) != approved:
        raise ValueError('exact approved original raw bytes required')
    request = dict(original_raw=original_raw, approved_plan_file_sha256=approved,
        home_dir=home, job_id=job_id, authorization_file=authorization_file, action=action)
    jobpath = c._base(home) / 'jobs' / job_id
    if plan_file is not None:
        if action != 'apply' or c._read(c._path(plan_file), c.PLAN_BYTES) != original_raw:
            raise ValueError('start requires the exact approved original plan')
        if not jobpath.exists():
            c.prepare_job(plan_file=plan_file, approved_plan_file_sha256=approved,
                          authorization_file=authorization_file, home_dir=home)
    outcomes, published, recovered = [], [], []
    effects = {'private_attempted': False}
    try:
        with c._ownership(c._base(home)):
            _coordinate_stores_held(request=request, outcomes=outcomes,
                published=published, recovered=recovered, effects=effects)
        return dict(status='stores-complete-finalization-pending', outcomes=outcomes)
    except Exception as exc:
        if effects['private_attempted'] or published or outcomes:
            raise _StoreProgressUnconfirmed(outcomes, published, recovered) from exc
        raise


def _observe_ready_finalization(**request):
    """Fresh separate authority/physical and real whole-world acquisitions."""
    import session_learning_user_store_coordinator as c
    authority = {key: value for key, value in request.items() if key != 'original_raw'}
    inputs = c._revalidate_ready_finalization_authority(**authority)
    state = c._acquire_ready_finalization(home_dir=request['home_dir'], job_id=request['job_id'])
    prefix = 'jobs/' + request['job_id'] + '/'
    files = dict(state.files)
    if (request['original_raw'] != inputs.original_raw or tuple(files[prefix + name]
            for name in ('job.json', 'approved-plan.json', 'authorization.json')) !=
            (inputs.job_raw, inputs.original_raw, inputs.authorization_raw)):
        raise ValueError('fresh finalization authority changed')
    home = c._path(request['home_dir'])
    paths = c._locations(state.store.plan, home, request['approved_plan_file_sha256'],
        c._path(inputs.original_plan_path), c._path(inputs.authorization_file))
    bindings = c._bindings(paths)
    store = state.store
    if not store.evidence:
        c._check_bindings(store.original_job['initial_directory_bindings'], paths)
        validation = m.validate_plan(store.plan, home_dir=home)
        if not validation['complete']:
            raise ValueError('pristine original review incomplete')
        baselines = {name: _capture_baseline(store.plan, name) for name in store.plan['destinations']}
        for name, baseline in baselines.items():
            _baseline_bytes(store.plan, name, baseline)
        store = store._replace(baselines=baselines)
        state = state._replace(store=store)
    proof = dict(original_raw=request['original_raw'], approved=request['approved_plan_file_sha256'],
        home=home, state=store, paths=paths)
    _completed_store_world_body(**proof)
    closing_inputs = c._revalidate_ready_finalization_authority(**authority)
    closing = c._acquire_ready_finalization(home_dir=home, job_id=request['job_id'])
    if not closing.store.evidence:
        closing = closing._replace(store=closing.store._replace(baselines=store.baselines))
    if closing_inputs != inputs or closing != state or c._bindings(paths) != bindings:
        raise ValueError('finalization authority/raw/physical closure changed')
    _completed_store_world_body(**proof)
    terminal_inputs = c._revalidate_ready_finalization_authority(**authority)
    terminal = c._acquire_ready_finalization(home_dir=home, job_id=request['job_id'])
    if not terminal.store.evidence:
        terminal = terminal._replace(store=terminal.store._replace(baselines=store.baselines))
    if terminal_inputs != inputs or terminal != state or c._bindings(paths) != bindings:
        raise ValueError('finalization terminal authority/raw/physical closure changed')
    return inputs, state, bindings


def _unready_world_body(*, original_raw, approved, home, state, paths):
    """Prove the real target/control closure before each projected acquisition.

    Only the fixed proved ready row is removed. Sources, context, receipts and
    retained domains remain actual IO, including repeated planner queries.
    """
    import session_learning_user_store_coordinator as c
    def target_proof():
        current = c._acquire_unready_finalization(home_dir=home,
                                                 job_id=state.store.original_job['job_id'])
        if current != state:
            raise ValueError('unready control/target closure changed during world acquisition')
    _unready_world_checked(original_raw=original_raw, approved=approved, home=home,
                           state=state, paths=paths, target_proof=target_proof)


def _unready_pointer_prewrite_world(*, original_raw, approved, home, state, paths,
                                   temporary, written, owner):
    """Only the real live owner's exact pointer temporary; never resume admission."""
    import session_learning_user_store_coordinator as c
    def target_proof():
        owner.require_alive()
        files, physical = c._unready_finalization_tree(home, state.store.original_job['job_id'])
        identity = (written.st_dev, written.st_ino, written.st_mode, written.st_nlink)
        if (files.pop('history/.active.json.activating', None) != state.pointer_raw
                or physical.pop(str(temporary), None) != identity
                or files != dict(state.files) or physical != dict(state.physical)
                or c._ready(home)[0] != state.store.original_job['initial_ready']):
            raise ValueError('live unready pointer temporary/control/ready closure changed')
    _unready_world_checked(original_raw=original_raw, approved=approved, home=home,
                           state=state, paths=paths, target_proof=target_proof)


def _unready_world_checked(*, original_raw, approved, home, state, paths, target_proof,
                            _creator=None):
    """Shared comparator body; only fixed internal live/closed acquisition callers."""
    import session_learning_user_store_coordinator as c
    store = state.store
    readiness_rows = c._unready_readiness_rows(state)
    if _creator is None:
        c._check_completed_store_bindings(store.plan, store.original_job, store.baselines,
            paths, store.completed, store.evidence, _readiness_rows=readiness_rows)
    else:
        _creator.check()
        readiness_rows = _creator.owned
    expected_user = store.evidence.get('user', {}).get('expected_after',
        store.plan['destinations']['user'])['inventory']
    def tree(root):
        target_proof()
        inventory, blobs, errors = m._tree(root)
        if Path(root) != home / '.agents/learning/user':
            return inventory, blobs, errors
        # The closed reader has already proved exact intent, absence/preimage,
        # raw ready bytes, all snapshot references and the legal summary level.
        inventory, blobs = list(inventory), dict(blobs)
        if 'ready.json' in blobs:
            ready = e._json_bytes(e.USER_STORE_READY)
            if blobs.pop('ready.json') != ready:
                raise ValueError('unready published target changed')
            inventory = [row for row in inventory if row['path'] != 'ready.json']
        if (readiness_rows is not None and expected_user == [dict(path='.', kind='absent')]
                and inventory != expected_user):
            if inventory != [dict(path='.', kind='directory')]:
                raise ValueError('readiness-only USER root is not exactly empty')
            inventory = [dict(path='.', kind='absent')]
        if errors or inventory != expected_user:
            raise ValueError('unready real complete user afterworld differs')
        return inventory, blobs, errors
    store = state.store
    transition = dict(schema_version=1, kind='committed-prefix-v1',
                      completed=list(store.completed), baselines=store.baselines)
    m._validate_transition_world(original_raw, approved, transition, home_dir=home,
        _tree_reader=tree, _active_domain=None)
    _physical_transition_world(store.plan, approved, transition, _canonical_tree_reader=tree)
    if _creator is None:
        c._check_completed_store_bindings(store.plan, store.original_job, store.baselines,
            paths, store.completed, store.evidence, _readiness_rows=readiness_rows)
    else:
        _creator.check()
    for name in store.completed:
        _snapshot(store.plan, name)  # Actual payload graph, also for no-write domains.
        domain_plan = store.plan['destinations'][name]
        if name not in store.evidence:
            actual, _ = m._destination(Path(domain_plan['root']), Path(domain_plan['store']),
                                        _tree_reader=tree)
            if actual != domain_plan:
                raise ValueError('unready unchanged complete domain changed')
            continue
        domain_plan = store.plan['destinations'][name]
        canonical = Path(domain_plan['store'])
        actual, _ = m._destination(Path(domain_plan['root']), canonical, _tree_reader=tree)
        after = store.evidence[name]['expected_after']
        if (actual['inventory'] != after['inventory']
                or actual['context_surfaces'] != after['context_surfaces']
                or _revision(actual) != after['domain_revision'] or actual['blockers']):
            raise ValueError('unready completed domain changed')
        prepared = _prepare_domain(store.plan, approved, name, baseline=store.baselines[name])
        marker = canonical / '.import-completions' / (store.evidence[name]['import_id'] + '.json')
        if c._read(marker, 1048576) != e._json_bytes(prepared['marker']):
            raise ValueError('unready completed import marker changed')
        _snapshot(store.plan, name)  # Actual complete graph/projections, not logical inventory.


def _observe_unready_finalization(**request):
    """Fresh separate authority/physical and real whole-world acquisitions."""
    import session_learning_user_store_coordinator as c
    authority = {key: value for key, value in request.items() if key != 'original_raw'}
    inputs = c._revalidate_unready_finalization_authority(**authority)
    state = c._acquire_unready_finalization(home_dir=request['home_dir'], job_id=request['job_id'])
    prefix = 'jobs/' + request['job_id'] + '/'
    files = dict(state.files)
    if (request['original_raw'] != inputs.original_raw or tuple(files[prefix + name]
            for name in ('job.json', 'approved-plan.json', 'authorization.json')) !=
            (inputs.job_raw, inputs.original_raw, inputs.authorization_raw)):
        raise ValueError('fresh finalization authority changed')
    home = c._path(request['home_dir'])
    paths = c._locations(state.store.plan, home, request['approved_plan_file_sha256'],
        c._path(inputs.original_plan_path), c._path(inputs.authorization_file))
    bindings = c._bindings(paths)
    store = state.store
    proof = dict(original_raw=request['original_raw'], approved=request['approved_plan_file_sha256'],
        home=home, state=state, paths=paths)
    _unready_world_body(**proof)
    closing_inputs = c._revalidate_unready_finalization_authority(**authority)
    closing = c._acquire_unready_finalization(home_dir=home, job_id=request['job_id'])
    if closing_inputs != inputs or closing != state or c._bindings(paths) != bindings:
        raise ValueError('finalization authority/raw/physical closure changed')
    _unready_world_body(**proof)
    terminal_inputs = c._revalidate_unready_finalization_authority(**authority)
    terminal = c._acquire_unready_finalization(home_dir=home, job_id=request['job_id'])
    if terminal_inputs != inputs or terminal != state or c._bindings(paths) != bindings:
        raise ValueError('finalization terminal authority/raw/physical closure changed')
    return inputs, state, bindings


class _FinalizationUnconfirmed(ValueError):
    def __init__(self, outcomes, published, recovered, effects):
        super().__init__('migration finalization unconfirmed; retained evidence; no compensation')
        self.completed_outcomes = copy.deepcopy(outcomes)
        self.canonical_publications = tuple(published)
        self.recovered_publications = tuple(recovered)
        self.effects = dict(effects)


def _inspect_unready_migration(**request):
    """Read-only fixed initially-unready inspector, never writer ownership."""
    _, state, _ = _observe_unready_finalization(**request)
    return dict(status='finalized' if state.level == 5 else 'finalization-pending',
                job=copy.deepcopy(state.summary))


def _inspect_ready_migration(**request):
    """Read-only real-world inspection; no owners, recovery or publication."""
    _, state, _ = _observe_ready_finalization(**request)
    return dict(status='finalized' if state.level == 3 else 'finalization-pending',
        job=copy.deepcopy(state.summary))


def _finish_ready_migration_held(*, request, prior, effects, owner):
    """Fixed stage/copy/arm/activate/result/summary sequence under actual owner."""
    import stat
    import session_learning_user_store_coordinator as c
    home, job_id = c._path(request['home_dir']), request['job_id']
    base = c._base(home)
    prefix = 'jobs/' + job_id + '/'
    inputs, first, bindings = _observe_ready_finalization(**request)
    if prior is not None:
        if inputs != prior.inputs or first.store.closure != prior.state.closure:
            raise ValueError('store completion changed before finalization')
        for path, identity in prior.state.physical:
            if dict(first.physical).get(path) != identity:
                raise ValueError('store completion physical successor changed')
        if first.store.baselines != prior.state.baselines or bindings != prior.bindings:
            raise ValueError('store completion originals/bindings changed')
    expected_files, expected_physical = dict(first.files), dict(first.physical)
    expected_inputs = inputs
    originals = copy.deepcopy(first.store.baselines)
    def boundary():
        owner.require_alive()
        current_inputs, current, current_bindings = _observe_ready_finalization(**request)
        if (current_inputs != expected_inputs or dict(current.files) != expected_files
                or dict(current.physical) != expected_physical or current_bindings != bindings
                or current.store.baselines != originals):
            raise ValueError('finalization invocation raw/physical authority successor changed')
        return current
    def parent_identity(path, before, *, directory_added=False):
        info = path.lstat()
        after = (info.st_dev, info.st_ino, info.st_mode, info.st_nlink)
        # Some supported Linux filesystems keep directory link counts fixed.
        allowed_links = {before[3], before[3] + 1} if directory_added else {before[3]}
        if after[:3] != before[:3] or after[3] not in allowed_links:
            raise ValueError('private parent changed during owned write')
        expected_physical[str(path)] = after
    def mkdir(path):
        if str(path) in expected_physical:
            if not stat.S_ISDIR(expected_physical[str(path)][2]):
                raise ValueError('private file/directory collision')
            return
        mkdir(path.parent)
        before = expected_physical[str(path.parent)]
        effects['private_attempted'] = True
        path.mkdir(mode=0o700)  # Exclusive; never adopt an unexpected directory.
        c._fsync_directory(path)
        c._fsync_directory(path.parent)
        info = path.lstat()
        if not stat.S_ISDIR(info.st_mode) or stat.S_IMODE(info.st_mode) != 0o700:
            raise ValueError('created private directory differs')
        expected_physical[str(path)] = (info.st_dev, info.st_ino, info.st_mode, info.st_nlink)
        parent_identity(path.parent, before, directory_added=True)
    def immutable(name, raw):
        if name in expected_files:
            if expected_files[name] != raw:
                raise ValueError('immutable finalization collision')
            return
        path = base / name
        mkdir(path.parent)
        before = expected_physical[str(path.parent)]
        effects['private_attempted'] = True
        written = c._exclusive(path, raw)
        actual, info = c._read_checked(path, c._EVIDENCE_BYTES, private=True)
        if actual != raw or (info.st_dev, info.st_ino) != (written.st_dev, written.st_ino):
            raise ValueError('owned immutable write readback differs')
        expected_files[name] = raw
        expected_physical[str(path)] = (info.st_dev, info.st_ino, info.st_mode, info.st_nlink)
        parent_identity(path.parent, before)
    def summary(level):
        nonlocal expected_inputs
        # Always derive from the independently replayed completed store summary.
        value = c._bounded_json(first.store.closure[0], c.JOB_BYTES)
        value['sequence'] += level
        value['history'] = dict(generation=first.generation.generation,
            contexts_sha256=first.generation.contexts_sha256, state='staged' if level == 1 else 'active')
        value['phase'] = 'applying' if level == 1 else 'history-durable' if level == 2 else 'finalized'
        raw = e._json_bytes(value)
        boundary()
        name = prefix + 'job.json'
        temporary = base / (prefix + '.job.json.finalizing')
        effects['private_attempted'] = True
        written = c._exclusive(temporary, raw)
        actual, info = c._read_checked(temporary, c.JOB_BYTES, private=True)
        if actual != raw or (info.st_dev, info.st_ino) != (written.st_dev, written.st_ino):
            raise ValueError('owned summary readback differs')
        os.replace(temporary, base / name)
        c._fsync_directory((base / name).parent)
        expected_files[name] = raw
        expected_physical[str(base / name)] = (info.st_dev, info.st_ino, info.st_mode, info.st_nlink)
        expected_inputs = expected_inputs._replace(job_raw=raw)
        boundary()
        effects['summary_confirmed'] = level
    current = boundary()
    if current.level == 0:
        for name, raw in first.staged:
            immutable(name, raw)
        boundary()  # Complete staging, not an unknown partial tree.
        for name, raw in first.copied:
            immutable(name, raw)
        boundary()
        summary(1)
    current = boundary()
    intentname = prefix + 'controls/history/activate.intent.json'
    if intentname not in expected_files:
        for name, raw in first.arm:
            if name != intentname:
                immutable(name, raw)
        immutable(intentname, first.intent_raw)  # Intent last; all references durable.
        boundary()
    if 'history/active.json' not in expected_files:
        boundary()  # Exact prestate and complete arm/world immediately before effect.
        temporary = base / 'history/.active.json.activating'
        effects['private_attempted'] = True
        written = c._exclusive(temporary, first.pointer_raw)
        raw, info = c._read_checked(temporary, c._EVIDENCE_BYTES, private=True)
        if raw != first.pointer_raw or (info.st_dev, info.st_ino) != (written.st_dev, written.st_ino):
            raise ValueError('history pointer temporary readback differs')
        def prewrite():
            owner.require_alive()
            # Only this actual invocation's exact temporary is operational
            # progress. Fresh entry/inspectors still reject every temporary.
            files, physical = c._ready_finalization_tree(home, job_id)
            if files.pop('history/.active.json.activating', None) != first.pointer_raw:
                raise ValueError('owned pointer temporary changed')
            identity = physical.pop(str(temporary), None)
            if identity != (info.st_dev, info.st_ino, info.st_mode, info.st_nlink):
                raise ValueError('owned pointer temporary identity changed')
            if files != expected_files or physical != expected_physical:
                raise ValueError('activation prewrite private closure changed')
            authraw = c._read(c._path(expected_inputs.authorization_file), c.AUTH_BYTES)
            c._authorization(authraw, expected_inputs.approved_plan_file_sha256,
                home, job_id, request['action'])
            if authraw != expected_inputs.authorization_raw:
                raise ValueError('activation prewrite external authority changed')
            try:
                status = 'exact' if c._read(c._path(expected_inputs.original_plan_path), c.PLAN_BYTES) == request['original_raw'] else 'changed'
            except FileNotFoundError:
                status = 'missing'
            if status != expected_inputs.original_plan_status:
                raise ValueError('activation prewrite original locator changed')
            paths = c._locations(first.store.plan, home, expected_inputs.approved_plan_file_sha256,
                c._path(expected_inputs.original_plan_path), c._path(expected_inputs.authorization_file))
            _completed_store_world_body(original_raw=request['original_raw'],
                approved=expected_inputs.approved_plan_file_sha256, home=home,
                state=first.store, paths=paths)
            if c._bindings(paths) != bindings:
                raise ValueError('activation prewrite role bindings changed')
            closing_files, closing_physical = c._ready_finalization_tree(home, job_id)
            if (closing_files.pop('history/.active.json.activating', None) != first.pointer_raw
                    or closing_physical.pop(str(temporary), None) != identity
                    or closing_files != expected_files or closing_physical != expected_physical
                    or c._read(c._path(expected_inputs.authorization_file), c.AUTH_BYTES) != authraw):
                raise ValueError('activation terminal prewrite authority/physical closure changed')
        prewrite()
        prewrite()
        effects['history_attempted'] = True
        os.replace(temporary, base / 'history/active.json')
        effects['history_activated'] = True  # First operation after real replace.
        c._fsync_directory(base / 'history')
        expected_files['history/active.json'] = first.pointer_raw
        expected_physical[str(base / 'history/active.json')] = (
            info.st_dev, info.st_ino, info.st_mode, info.st_nlink)
        boundary()  # Actual complete afterworld, not pointer-byte equality alone.
    else:
        effects['history_activated'] = True
    resultname = prefix + 'controls/history/activate.result.json'
    if resultname not in expected_files:
        boundary()
        immutable(resultname, first.result_raw)
        boundary()
    effects['history_result_confirmed'] = True
    current = boundary()
    if current.level < 2:
        summary(2)
    current = boundary()
    if current.level < 3:
        summary(3)
    boundary()
    return boundary


class _UnreadyReadyOwner:
    """Invocation-only guard for the actual ready writer's canonical FD."""
    def __init__(self, root, descriptor, identity, private_owner):
        self.root, self.descriptor, self.identity = root, descriptor, identity
        self.private_owner = private_owner
        self.active = True
        self.terminal: Callable | None = None

    def require_alive(self):
        import stat
        self.private_owner.require_alive()
        if not self.active:
            raise ValueError('ready canonical owner guard expired')
        actual = os.fstat(self.descriptor)
        current = self.root.lstat()
        if (not stat.S_ISDIR(actual.st_mode) or not stat.S_ISDIR(current.st_mode)
                or (actual.st_dev, actual.st_ino) != self.identity
                or (current.st_dev, current.st_ino, current.st_mode) !=
                   (actual.st_dev, actual.st_ino, actual.st_mode)):
            raise ValueError('actual ready canonical descriptor/path identity changed')


def _owned_unready_ready(*, request, expected, owner):
    """Fixed real owner; normal terminal callback runs BEFORE actual FD release."""
    from contextlib import contextmanager
    import time
    import session_learning_user_store_coordinator as c
    @contextmanager
    def acquire():
        owner.require_alive()
        observed = _observe_unready_finalization(**request)
        if observed != expected:
            raise ValueError('ready canonical acquisition authority/world changed')
        root = c._path(request['home_dir']) / '.agents/learning/user'
        identity = c._identity(root)
        if os.name == 'nt':
            raise OSError('ready directory-FD ownership requires POSIX')
        with e._posix_writer_lock(root, time.monotonic() + e.WRITER_LOCK_TIMEOUT_SECONDS) as fd:
            held = _UnreadyReadyOwner(root, fd, identity, owner)
            try:
                held.require_alive()
                if _observe_unready_finalization(**request) != expected:
                    raise ValueError('ready canonical locked authority/world changed')
                yield held
                held.require_alive()
                if held.terminal is None:
                    raise ValueError('ready canonical terminal proof was not registered')
                held.terminal()
                held.require_alive()
            finally:
                held.active = False
                held.terminal = None
    return acquire()


def _finish_unready_migration_held(*, request, prior, effects, owner):
    """Fixed stage/copy/arm/activate/result/summary sequence under actual owner."""
    import stat
    import time
    import session_learning_user_store_coordinator as c
    home, job_id = c._path(request['home_dir']), request['job_id']
    base = c._base(home)
    prefix = 'jobs/' + job_id + '/'
    inputs, first, bindings = _observe_unready_finalization(**request)
    if prior is not None:
        if inputs != prior.inputs or first.store.closure != prior.state.closure:
            raise ValueError('store completion changed before finalization')
        for path, identity in prior.state.physical:
            if dict(first.physical).get(path) != identity:
                raise ValueError('store completion physical successor changed')
        if first.store.baselines != prior.state.baselines or bindings != prior.bindings:
            raise ValueError('store completion originals/bindings changed')
    expected_files, expected_physical = dict(first.files), dict(first.physical)
    expected_inputs = inputs
    originals = copy.deepcopy(first.store.baselines)
    descriptor = None
    root = home / '.agents/learning/user'
    def fd_check():
        if descriptor is None:
            return
        actual = os.fstat(descriptor)
        if ((actual.st_dev, actual.st_ino) != c._identity(root)
                or not stat.S_ISDIR(actual.st_mode)):
            raise ValueError('actual ready writer descriptor/path changed')
    def boundary():
        owner.require_alive()
        fd_check()
        current_inputs, current, current_bindings = _observe_unready_finalization(**request)
        if (current_inputs != expected_inputs or dict(current.files) != expected_files
                or dict(current.physical) != expected_physical or current_bindings != bindings
                or current.store.baselines != originals):
            raise ValueError('finalization invocation raw/physical authority successor changed')
        return current
    def parent_identity(path, before, *, directory_added=False):
        info = path.lstat()
        after = (info.st_dev, info.st_ino, info.st_mode, info.st_nlink)
        # Some supported Linux filesystems keep directory link counts fixed.
        allowed_links = {before[3], before[3] + 1} if directory_added else {before[3]}
        if after[:3] != before[:3] or after[3] not in allowed_links:
            raise ValueError('private parent changed during owned write')
        expected_physical[str(path)] = after
    def mkdir(path):
        if str(path) in expected_physical:
            if not stat.S_ISDIR(expected_physical[str(path)][2]):
                raise ValueError('private file/directory collision')
            return
        mkdir(path.parent)
        before = expected_physical[str(path.parent)]
        effects['private_attempted'] = True
        path.mkdir(mode=0o700)  # Exclusive; never adopt an unexpected directory.
        c._fsync_directory(path)
        c._fsync_directory(path.parent)
        info = path.lstat()
        if not stat.S_ISDIR(info.st_mode) or stat.S_IMODE(info.st_mode) != 0o700:
            raise ValueError('created private directory differs')
        expected_physical[str(path)] = (info.st_dev, info.st_ino, info.st_mode, info.st_nlink)
        parent_identity(path.parent, before, directory_added=True)
    def immutable(name, raw):
        if name in expected_files:
            if expected_files[name] != raw:
                raise ValueError('immutable finalization collision')
            return
        path = base / name
        mkdir(path.parent)
        before = expected_physical[str(path.parent)]
        effects['private_attempted'] = True
        written = c._exclusive(path, raw)
        actual, info = c._read_checked(path, c._EVIDENCE_BYTES, private=True)
        if actual != raw or (info.st_dev, info.st_ino) != (written.st_dev, written.st_ino):
            raise ValueError('owned immutable write readback differs')
        expected_files[name] = raw
        expected_physical[str(path)] = (info.st_dev, info.st_ino, info.st_mode, info.st_nlink)
        parent_identity(path.parent, before)
    def summary(level):
        nonlocal expected_inputs
        value = c._unready_summary(first.store, first.generation, level)
        raw = e._json_bytes(value)
        boundary()
        name = prefix + 'job.json'
        temporary = base / (prefix + '.job.json.finalizing')
        effects['private_attempted'] = True
        written = c._exclusive(temporary, raw)
        actual, info = c._read_checked(temporary, c.JOB_BYTES, private=True)
        if actual != raw or (info.st_dev, info.st_ino) != (written.st_dev, written.st_ino):
            raise ValueError('owned summary readback differs')
        os.replace(temporary, base / name)
        c._fsync_directory((base / name).parent)
        expected_files[name] = raw
        expected_physical[str(base / name)] = (info.st_dev, info.st_ino, info.st_mode, info.st_nlink)
        expected_inputs = expected_inputs._replace(job_raw=raw)
        boundary()
        effects['summary_confirmed'] = level
    current = boundary()
    if current.level == 0:
        for name, raw in first.staged:
            immutable(name, raw)
        boundary()  # Complete staging, not an unknown partial tree.
        for name, raw in first.copied:
            immutable(name, raw)
        boundary()
        summary(1)
    current = boundary()
    intentname = prefix + 'controls/history/activate.intent.json'
    if intentname not in expected_files:
        for name, raw in first.arm:
            if name != intentname:
                immutable(name, raw)
        immutable(intentname, first.intent_raw)  # Intent last; all references durable.
        boundary()
    if 'history/active.json' not in expected_files:
        pointer_prestate = boundary()  # Exact prestate and complete arm/world immediately before effect.
        temporary = base / 'history/.active.json.activating'
        effects['private_attempted'] = True
        written = c._exclusive(temporary, first.pointer_raw)
        raw, info = c._read_checked(temporary, c._EVIDENCE_BYTES, private=True)
        if raw != first.pointer_raw or (info.st_dev, info.st_ino) != (written.st_dev, written.st_ino):
            raise ValueError('history pointer temporary readback differs')
        def prewrite():
            owner.require_alive()
            # Only this actual invocation's exact temporary is operational
            # progress. Fresh entry/inspectors still reject every temporary.
            files, physical = c._unready_finalization_tree(home, job_id)
            if files.pop('history/.active.json.activating', None) != first.pointer_raw:
                raise ValueError('owned pointer temporary changed')
            identity = physical.pop(str(temporary), None)
            if identity != (info.st_dev, info.st_ino, info.st_mode, info.st_nlink):
                raise ValueError('owned pointer temporary identity changed')
            if files != expected_files or physical != expected_physical:
                raise ValueError('activation prewrite private closure changed')
            authraw = c._read(c._path(expected_inputs.authorization_file), c.AUTH_BYTES)
            c._authorization(authraw, expected_inputs.approved_plan_file_sha256,
                home, job_id, request['action'])
            if authraw != expected_inputs.authorization_raw:
                raise ValueError('activation prewrite external authority changed')
            try:
                status = 'exact' if c._read(c._path(expected_inputs.original_plan_path), c.PLAN_BYTES) == request['original_raw'] else 'changed'
            except FileNotFoundError:
                status = 'missing'
            if status != expected_inputs.original_plan_status:
                raise ValueError('activation prewrite original locator changed')
            paths = c._locations(first.store.plan, home, expected_inputs.approved_plan_file_sha256,
                c._path(expected_inputs.original_plan_path), c._path(expected_inputs.authorization_file))
            _unready_pointer_prewrite_world(original_raw=request['original_raw'],
                approved=expected_inputs.approved_plan_file_sha256, home=home,
                state=pointer_prestate, paths=paths, temporary=temporary,
                written=info, owner=owner)
            if c._bindings(paths) != bindings:
                raise ValueError('activation prewrite role bindings changed')
            closing_files, closing_physical = c._unready_finalization_tree(home, job_id)
            if (closing_files.pop('history/.active.json.activating', None) != first.pointer_raw
                    or closing_physical.pop(str(temporary), None) != identity
                    or closing_files != expected_files or closing_physical != expected_physical
                    or c._read(c._path(expected_inputs.authorization_file), c.AUTH_BYTES) != authraw):
                raise ValueError('activation terminal prewrite authority/physical closure changed')
        prewrite()
        prewrite()
        effects['history_attempted'] = True
        os.replace(temporary, base / 'history/active.json')
        effects['history_activated'] = True  # First operation after real replace.
        c._fsync_directory(base / 'history')
        expected_files['history/active.json'] = first.pointer_raw
        expected_physical[str(base / 'history/active.json')] = (
            info.st_dev, info.st_ino, info.st_mode, info.st_nlink)
        boundary()  # Actual complete afterworld, not pointer-byte equality alone.
    else:
        effects['history_activated'] = True
    resultname = prefix + 'controls/history/activate.result.json'
    if resultname not in expected_files:
        boundary()
        immutable(resultname, first.result_raw)
        boundary()
    effects['history_result_confirmed'] = True
    current = boundary()
    if current.level < 2:
        summary(2)
    current = boundary()
    if current.level == 5:
        return boundary  # Finalized reentry performs no canonical ownership/IO.
    # The unarmed N+3 is closed with ORIGINAL roots. A real creator bridges the
    # mkdir -> complete-intent interval; fresh readers never adopt that interval.
    if 'user' not in first.store.evidence:
        intentname = prefix + 'controls/readiness/publish.intent.json'
        if intentname not in expected_files:
            if current.level < 3:
                summary(3)
            current = boundary()
            paths = c._locations(first.store.plan, home, expected_inputs.approved_plan_file_sha256,
                c._path(expected_inputs.original_plan_path), c._path(expected_inputs.authorization_file))
            prefix_rows = [row for value in first.store.evidence.values()
                           for row in value['owned_directories']]
            creator = c._DirectoryCreation(first.store.plan, first.store.original_job,
                originals, 'user', None, paths, prefix_rows=prefix_rows)
            # Capacity reservation is representation-only: no guessed inode rows.
            # Three future blobs plus intent/result; each snapshot grows only by
            # the bounded six-field ownership rows and fixed ready/control fields.
            import session_learning_effective_history as h
            largest = max([len(raw) for _, raw in current.arm] + [0])
            allowance = sum(2 * len(str(path)) + 512 for path in creator.required) * 4 + 8192
            reserve = {prefix + 'blobs/' + ('%064x' % n): b' ' * (largest + allowance)
                       for n in range(3)}
            reserve.update({prefix + 'controls/readiness/' + name: b' ' * (largest + allowance)
                for name in ('publish.intent.json', 'publish.result.json')})
            h.preflight_file_union(expected_files, reserve)
            def live():
                owner.require_alive()
                creator.check()
                files, physical = c._unready_finalization_tree(home, job_id)
                if files != expected_files or physical != expected_physical:
                    raise ValueError('live readiness creator private/target closure changed')
                if c._ready(home)[0] != first.store.original_job['initial_ready']:
                    raise ValueError('foreign readiness appeared during directory creation')
                if c._read(c._path(expected_inputs.authorization_file), c.AUTH_BYTES) != expected_inputs.authorization_raw:
                    raise ValueError('readiness creator external authority changed')
                try:
                    status = 'exact' if c._read(c._path(expected_inputs.original_plan_path), c.PLAN_BYTES) == request['original_raw'] else 'changed'
                except FileNotFoundError:
                    status = 'missing'
                if status != expected_inputs.original_plan_status:
                    raise ValueError('readiness creator original locator changed')
            def world():
                _unready_world_checked(original_raw=request['original_raw'],
                    approved=expected_inputs.approved_plan_file_sha256, home=home,
                    state=current, paths=paths, target_proof=live, _creator=creator)
                live()
            world()
            for path in creator.required:
                world()  # Every exclusive mkdir still pins source/earlier stores.
                effects['directories_attempted'] = True
                creator.create(path)
                effects['directories_confirmed'] += 1
                world()
            c._check_completed_store_bindings(first.store.plan, first.store.original_job,
                originals, paths, first.store.completed, first.store.evidence,
                _readiness_rows=creator.owned)
            readyarm, _, _, _ = c._unready_publish_model(first.store, first.pointer_raw,
                                                        readiness_rows=creator.owned)
            h.preflight_file_union(expected_files, {prefix + key: raw for key, raw in readyarm.items()})
            for name, raw in readyarm.items():
                if name != 'controls/readiness/publish.intent.json':
                    world()
                    immutable(prefix + name, raw)
            world()
            immutable(intentname, readyarm['controls/readiness/publish.intent.json'])
            # Rebase ONLY the exact actual creator rows, never wholesale sampling.
            bindings = c._directory_successor_bindings(bindings, creator.owned)
            boundary()
    # Select canonical ownership only after COMPLETE saved ownership evidence.
    current = boundary()
    with _owned_unready_ready(request=request,
            expected=(expected_inputs, current, bindings), owner=owner) as held:
        descriptor = held.descriptor
        held.terminal = boundary
        fd_check()
        boundary()
        current = boundary()
        if current.level < 3:
            summary(3)
        rows = c._unready_readiness_rows(current)
        readyarm, _, readyresult, readyraw = c._unready_publish_model(first.store, first.pointer_raw,
            readiness_rows=() if rows is None else rows)
        intentname = prefix + 'controls/readiness/publish.intent.json'
        if intentname not in expected_files:
            for name, raw in readyarm.items():
                if name != 'controls/readiness/publish.intent.json':
                    immutable(prefix + name, raw)
            immutable(intentname, readyarm['controls/readiness/publish.intent.json'])
            boundary()
        target = root / 'ready.json'
        if str(target) not in expected_physical:
            boundary()  # Durable absent preimage + intent + all real world/FD proofs.
            effects['ready_attempted'] = True
            written = c._exclusive(target, readyraw)  # Absent-only, never replace an initializer.
            effects['ready_published'] = True
            raw, info = c._read_checked(target, c.READY_BYTES)
            if raw != readyraw or (info.st_dev, info.st_ino) != (written.st_dev, written.st_ino):
                raise ValueError('owned ready effect/readback identity differs')
            expected_physical[str(target)] = (info.st_dev, info.st_ino, info.st_mode, info.st_nlink)
            boundary()  # Target/full afterworld before result; no public-byte adoption.
        else:
            effects['ready_published'] = True
        resultname = prefix + 'controls/readiness/publish.result.json'
        if resultname not in expected_files:
            boundary()
            immutable(resultname, readyresult)
            boundary()
        effects['ready_result_confirmed'] = True
        current = boundary()
        if current.level < 4:
            summary(4)
        current = boundary()
        if current.level < 5:
            summary(5)
        boundary()  # Normal canonical-exit real world proof while actual FD is held.
        fd_check()
    descriptor = None
    boundary()  # Private-held proof after actual canonical release.
    return boundary


def _coordinate_migration(*, original_raw, approved_plan_file_sha256, home_dir,
                          job_id, authorization_file, action, plan_file=None):
    """Locator-only ready/unready finalization; stores-only API is unchanged."""
    import session_learning_user_store_coordinator as c
    approved = _digest(approved_plan_file_sha256)
    _digest(job_id)
    if type(action) is not str or action not in {'apply', 'resume'}:
        raise ValueError('explicit forward migration apply/resume required')
    home = c._path(home_dir)
    if job_id != c._job_id(approved, home):
        raise ValueError('external job identity mismatch')
    if type(original_raw) is not bytes or len(original_raw) > c.PLAN_BYTES or c._sha(original_raw) != approved:
        raise ValueError('exact approved original raw bytes required')
    request = dict(original_raw=original_raw, approved_plan_file_sha256=approved,
        home_dir=home, job_id=job_id, authorization_file=authorization_file, action=action)
    jobpath = c._base(home) / 'jobs' / job_id
    if plan_file is not None:
        if action != 'apply' or c._read(c._path(plan_file), c.PLAN_BYTES) != original_raw:
            raise ValueError('start requires exact approved original plan')
        if not jobpath.exists():
            c.prepare_job(plan_file=plan_file, approved_plan_file_sha256=approved,
                authorization_file=authorization_file, home_dir=home)
    outcomes, published, recovered = [], [], []
    effects = dict(private_attempted=False, history_attempted=False,
        history_activated=False, history_result_confirmed=False, summary_confirmed=None,
        ready_attempted=False, ready_published=False, ready_result_confirmed=False,
        directories_attempted=False, directories_confirmed=0)
    terminal = None
    try:
        with c._ownership(c._base(home)) as owner:
            # Select a strict reader, not a caller-selected permission/skip flag.
            claimed = c._bounded_json(c._read(jobpath / 'job.json', c.JOB_BYTES, private=True), c.JOB_BYTES)
            late = (claimed.get('history', {}).get('state') != 'absent'
                    or (jobpath / 'history-staged').exists()
                    or (c._base(home) / 'history').exists())
            if late:
                prior = None
                # This claim selects only a strict reader; it grants no authority.
                unready = claimed.get('initial_ready', {}).get('existed') is False
            else:
                authority = {key: value for key, value in request.items() if key != 'original_raw'}
                reader = c._revalidate_store_recovery_authority if action == 'resume' else c._revalidate_store_progress_authority
                acquire = c._acquire_store_recovery if action == 'resume' else c._acquire_store_progress
                inputs = reader(**authority)
                state = acquire(home_dir=home, job_id=job_id)
                if original_raw != inputs.original_raw or state.closure[:3] != (
                        inputs.job_raw, original_raw, inputs.authorization_raw):
                    raise ValueError('initial migration authority changed')
                unready = not state.original_job['initial_ready']['existed']
                entry = (inputs, state.closure, state.physical)
                prior = _coordinate_stores_held(request=request, outcomes=outcomes,
                    published=published, recovered=recovered, effects=effects, entry=entry)
            finish = _finish_unready_migration_held if unready else _finish_ready_migration_held
            terminal = finish(request=request, prior=prior, effects=effects, owner=owner)
            owner.terminal = terminal
            terminal()  # Also repeated by the real descriptor-owning normal exit.
        return dict(status='finalized', outcomes=outcomes)
    except Exception as exc:
        if (effects['private_attempted'] or effects['history_attempted']
                or effects['history_activated'] or effects['ready_attempted']
                or effects['ready_published'] or effects['directories_attempted'] or published or outcomes):
            raise _FinalizationUnconfirmed(outcomes, published, recovered, effects) from exc
        raise
    finally:
        terminal = None


def _coordinate_stores_held(*, request, outcomes, published, recovered, effects, entry=None):
    """Substantive ordered/recovery loop for internally owning entries only.

    The caller retains the ONE actual private owner through this entire body and
    any future dependent finalization. This is not an ownership-acquiring entry, and no
    public caller can select an alternate lock, reader, phase or world view.
    Mutable effect tracking belongs to the outer invocation: helper or owner
    exit failures must not erase the last observed canonical/private operation.
    """
    import session_learning_user_store_coordinator as c
    original_raw = request['original_raw']
    approved = request['approved_plan_file_sha256']
    home = c._path(request['home_dir'])
    job_id, action = request['job_id'], request['action']
    jobpath = c._base(home) / 'jobs' / job_id
    def outcome(state, name):
        row = c._bounded_json(state.closure[0], c.JOB_BYTES)['domains'][name]
        value = state.evidence.get(name)
        return dict(status='published-recorded' if value else 'verified-no-write',
            destination=name, import_id=_marker(state.plan, approved, name)['import_id'],
            transaction_id=None if value is None else value['transaction_id'],
            prepared_sha256=row['prepared_sha256'], committed_sha256=row['committed_sha256'])
    recovered_successor = None
    if action == 'resume':
        authority = {key: val for key, val in request.items() if key != 'original_raw'}
        recovery_inputs = c._revalidate_store_recovery_authority(**authority)
        recovery = c._acquire_store_recovery(home_dir=home, job_id=job_id)
        if original_raw != recovery_inputs.original_raw or recovery.closure[:3] != (
                recovery_inputs.job_raw, original_raw, recovery_inputs.authorization_raw):
            raise ValueError('fresh store recovery authority changed')
        if entry is not None and (recovery_inputs, recovery.closure, recovery.physical) != entry:
            raise ValueError('migration entry authority changed before recovery ownership')
        if recovery.selected is not None:
            outcomes.extend(outcome(recovery, name) for name in recovery.completed)
            effects['private_attempted'] = True
            recovered_successor = c._resume_selected_store(request=request, inputs=recovery_inputs,
                state=recovery, published=published, recovered=recovered)
    initial = _observe_store_progress(**request)
    if entry is not None and recovered_successor is None and (
            initial.inputs, initial.state.closure, initial.state.physical) != entry:
        raise ValueError('migration entry authority changed before store ownership')
    if recovered_successor is not None and (initial.inputs, initial.state.closure,
            initial.state.physical) != recovered_successor:
        raise ValueError('recovery successor changed across selected owner exit')
    outcomes.clear()
    originals = copy.deepcopy(initial.state.baselines)
    original_job = copy.deepcopy(initial.state.original_job)
    expected = (initial.inputs, initial.state.closure, initial.state.physical)

    def boundary():
        current = _observe_store_progress(**request)
        if (current.inputs, current.state.closure, current.state.physical) != expected:
            raise ValueError('whole store invocation authority/raw/physical prefix changed')
        if current.state.baselines != originals:
            raise ValueError('whole invocation frozen originals changed')
        c._evidence_equal(current.state.original_job, original_job, 'whole invocation original J0')
        return current

    outcomes.extend(outcome(initial.state, name) for name in initial.completed)
    while len(outcomes) < len(original_job['domain_order']):
        observed = boundary()
        destination = original_job['domain_order'][len(observed.completed)]
        writing = any(t['destination'] == destination for r in observed.state.plan['records']
                      for t in r['review']['targets'])
        if writing:
            completed_result = []
            effects['private_attempted'] = True
            with c._held_store_completion(request=request, destination=destination,
                    observed=observed, coordinated=True, completed_result=completed_result) as held:
                evidence = c._closed_json(held.prepared_raw, c._EVIDENCE_BYTES)
                confinement = c._path(evidence['confinement'])
                store = c._path(observed.state.plan['destinations'][destination]['store'])
                def validate(transaction):
                    held.active(transaction)
                    return []
                held.prewrite()
                e._apply_guarded_file_transaction(confinement, dict(held.changes),
                    transaction_store=store, transaction_id=evidence['transaction_id'],
                    active_validator=validate)
                published.append(destination)  # FIRST operation after actual cleanup.
                held.after_cleanup()
            expected = completed_result[0]
        else:
            summary = copy.deepcopy(c._bounded_json(observed.state.closure[0], c.JOB_BYTES))
            summary['phase'] = 'applying'
            summary['sequence'] += 1
            summary['domains'][destination]['state'] = 'verified-no-write'
            raw = e._json_bytes(summary)
            files = dict(observed.state.closure[3], **{'job.json': raw})
            c._validate_store_progress_file_map(files, original_plan_raw=original_raw,
                original_plan_path=initial.inputs.original_plan_path, home_dir=home, job_id=job_id)
            boundary()  # Real source/graph/absence/authority proof immediately before IO.
            temporary = jobpath / '.job.json.no-write'
            effects['private_attempted'] = True
            c._exclusive(temporary, raw)
            actual, info = c._read_checked(temporary, c.JOB_BYTES, private=True)
            if actual != raw:
                raise ValueError('no-write private summary exact readback differs')
            os.replace(temporary, jobpath / 'job.json')
            c._fsync_directory(jobpath)
            physical = dict(observed.state.physical)
            physical[str(jobpath / 'job.json')] = (info.st_dev, info.st_ino, info.st_mode, info.st_nlink)
            expected = (initial.inputs._replace(job_raw=raw),
                (raw, *initial.state.closure[1:3], tuple(sorted(files.items()))),
                tuple(sorted(physical.items())))
        current = boundary()  # Exact own successor, not any currently valid rehash.
        outcomes.append(outcome(current.state, destination))
    boundary()
    return boundary()  # Last real whole-world proof under actual private ownership.


def _prepare_after_committed_user(*, original_raw, approved_plan_file_sha256,
        home_dir, destination, job_id, authorization_file, action):
    """Read-only exact-next PROJECT from persisted originals after real USER U2.

    No progressed-job execution/resume, recovery, readiness or ownership grant.
    A fresh repeated whole-world proof is not an atomic snapshot or future lease.
    """
    import session_learning_user_store_coordinator as c
    request = dict(original_raw=original_raw,
        approved_plan_file_sha256=approved_plan_file_sha256, home_dir=home_dir,
        job_id=job_id, authorization_file=authorization_file, action=action)
    first = _observe_committed_user_prefix(**request)
    inputs, closure, plan, job, evidence, baselines, paths, _ = first
    transition = dict(schema_version=1, kind='committed-prefix-v1',
                      completed=['user'], baselines=baselines)
    validated = m._validate_transition(original_raw, approved_plan_file_sha256,
                                        transition, home_dir=home_dir)
    if len(validated.domain_order) == 1:
        raise ValueError('no pending domain after committed USER')
    if type(destination) is not str or destination != validated.domain_order[1]:
        raise ValueError('only the exact next PROJECT may be prepared')
    def candidate(facts):
        _, _, current_plan, current_job, current_evidence, current_baselines, current_paths, _ = facts
        initial = current_job['initial_directory_bindings']
        observed = c._check_transition_bindings(initial, current_paths, current_plan, ('user',))
        return _prepare_transition_candidate(plan=current_plan, approved=approved_plan_file_sha256,
            original_raw=original_raw, transition=dict(transition, baselines=current_baselines),
            home=c._path(home_dir), destination=destination, initial=initial,
            paths=current_paths, observed=observed,
            verified_user_owned_directories=current_evidence['owned_directories'])
    prepared = candidate(first)
    last = _observe_committed_user_prefix(**request)
    if last != first:
        raise ValueError('committed prefix facts changed during candidate preparation')
    if candidate(last) != prepared:
        raise ValueError('selected candidate preimages or physical observations changed')
    return prepared[0]


def _read_armed_domain(*, original_raw, approved_plan_file_sha256, home_dir,
                       destination, job_id, authorization_file, action):
    """One real closed authority/prearm acquisition shared with active proof.

    Read-only observations, not caller-supplied permission or held ownership.
    """
    import session_learning_user_store_coordinator as c
    inputs = c._revalidate_forward_authority(home_dir=home_dir, job_id=job_id,
        approved_plan_file_sha256=approved_plan_file_sha256,
        authorization_file=authorization_file, action=action)
    if type(original_raw) is not bytes or original_raw != inputs.original_raw:
        raise ValueError('supplied original raw bytes differ from immutable authority')
    jobraw, rawplan, authraw, preparedraw = c._read_forward_inputs(home_dir=home_dir, job_id=job_id)
    if (jobraw != inputs.job_raw or rawplan != original_raw or authraw != inputs.authorization_raw
            or preparedraw is None):
        raise ValueError('fresh armed authority changed or prearm missing')
    plan = c._plan_input(rawplan, approved_plan_file_sha256, c._path(home_dir))
    job = c._bounded_json(jobraw, c.JOB_BYTES)
    jobpath = c._base(c._path(home_dir)) / 'jobs' / job_id
    def load_blob(reference):
        digest = c._blob_reference(reference)
        raw = c._read(jobpath / reference, c._EVIDENCE_BYTES, private=True)
        if c._sha(raw) != digest:
            raise ValueError('private blob SHA256 mismatch')
        return raw
    evidence, baselines, _ = c._decode_prearm(preparedraw, plan, job, load_blob)
    if type(destination) is not str or destination != evidence['destination']:
        raise ValueError('active destination differs from exact armed domain')
    paths = c._locations(plan, c._path(home_dir), approved_plan_file_sha256,
        c._path(inputs.original_plan_path), c._path(inputs.authorization_file))
    c._check_owned_bindings(job['initial_directory_bindings'], paths, plan, baselines,
                            destination, evidence['owned_directories'])
    return inputs, plan, job, evidence, baselines, load_blob, preparedraw, paths


def _verify_active_journal(*, original_raw, approved_plan_file_sha256, home_dir,
                           destination, job_id, authorization_file, action, active_transaction):
    """Fresh evidence + live IO observation, never ownership or writer permission.

    No locks are acquired here. The eventual controller must retain its actual
    private -> checked canonical lock contexts through the core callback. A
    constructible descriptor (or this return value) cannot establish a held FD.
    """
    import session_learning_user_store_coordinator as c
    inputs, plan, job, evidence, baselines, load_blob, _, paths = _read_armed_domain(
        original_raw=original_raw, approved_plan_file_sha256=approved_plan_file_sha256,
        home_dir=home_dir, destination=destination, job_id=job_id,
        authorization_file=authorization_file, action=action)
    def pins():
        c._check_owned_bindings(job['initial_directory_bindings'], paths, plan, baselines,
                                destination, evidence['owned_directories'])
    return _active_journal_body(plan=plan, evidence=evidence, baselines=baselines,
        load_blob=load_blob, destination=destination, active_transaction=active_transaction,
        approved=approved_plan_file_sha256, completed=[destination], pins=pins)


def _active_journal_body(*, plan, evidence, baselines, load_blob, destination,
                         active_transaction, approved, completed, pins, _target_identities=None):
    """Actual journal/backup/candidate/topology algorithm shared by fixed gates."""
    import session_learning_user_store_coordinator as c
    domain = plan['destinations'][destination]
    root, store = Path(evidence['confinement']), Path(domain['store'])
    parent = store / '.transactions'
    txndir = parent / evidence['transaction_id']
    active = active_transaction
    try:
        if (active.transaction_id != evidence['transaction_id'] or active.root != root
                or active.transaction_store != store or active.transaction_dir != txndir):
            raise ValueError('active transaction locator mismatch')
        journal = load_blob(evidence['expected_after']['journal']['journal_blob'])
        if type(active.journal_raw) is not bytes or active.journal_raw != journal:
            raise ValueError('active journal differs from persisted engine bytes')
        effective, identities, backups = [], [], {}
        for row in evidence['changes']:
            path = root / row['relative_to_confinement']
            c._identity(path.parent)  # Real existing output parents; owned pins checked above.
            after = None if row['after_blob'] is None else load_blob(row['after_blob'])
            actual = c._read(path, c.PLAN_BYTES) if c._path(path).exists() else None
            if actual != after:
                raise ValueError('active candidate does not match exact derived postbytes')
            if row['before_sha256'] != row['after_sha256']:
                index = len(effective)
                effective.append((path, after))
                if row['before_blob'] is not None:
                    backups[f'{index:04d}.bak'] = load_blob(row['before_blob'])
        for row in evidence['expected_before']['journal']['target_identities']:
            identity = None if row['device'] is None else (row['device'], row['inode'])
            identities.append((root / row['relative_to_confinement'], identity))
        if _target_identities is not None:
            identities = _target_identities
        if active.changes != tuple(effective) or active.target_identities != tuple(identities):
            raise ValueError('active effective candidates or pre-replacement identities differ')
        # Inodes in the descriptor are PRE replacement; comparing them with the
        # current atomically replaced target inodes would reject valid execution.
        for _, identity in active.target_identities:
            if identity is not None and (type(identity) is not tuple or len(identity) != 2
                    or any(type(number) is not int for number in identity)):
                raise ValueError('invalid active target identity observation')
    except (AttributeError, TypeError) as exc:
        raise ValueError('malformed active transaction observation') from exc
    directory_ids = {}
    for path in (parent, txndir):
        directory_ids[path] = c._identity(path)
        mode = path.lstat().st_mode
        if not mode & 0o444 or not mode & 0o111:
            raise ValueError('unreadable active metadata directory')
    if {p.name for p in parent.iterdir()} != {evidence['transaction_id']}:
        raise ValueError('foreign or incomplete active transaction parent')
    expected_files = {'journal.json': journal, **backups}
    if {p.name for p in txndir.iterdir()} != set(expected_files):
        raise ValueError('extra or missing active journal children')
    file_ids = {}
    for name, expected in expected_files.items():
        raw, info = c._read_checked(txndir / name, c._EVIDENCE_BYTES, private=True)
        if raw != expected:
            raise ValueError('active journal or backup bytes differ from independent prearm')
        file_ids[name] = (info.st_dev, info.st_ino)
    # Prove the COMPLETE real store, not just the guarded target subset. The
    # codec's afterinventory models cleanup; add only actual engine metadata to
    # that derived inventory for this live comparison. No caller afterinventory.
    metadata = '.transactions/' + evidence['transaction_id']
    expected_inventory = list(evidence['expected_after']['inventory'])
    expected_inventory.extend([dict(path='.transactions', kind='directory'),
                               dict(path=metadata, kind='directory')])
    expected_inventory.extend(dict(path=metadata + '/' + name, kind='file', sha256=c._sha(raw))
                              for name, raw in expected_files.items())
    actual_inventory, _, inventory_errors = m._tree(store)
    if inventory_errors or actual_inventory != sorted(expected_inventory, key=lambda row: row['path']):
        raise ValueError('active store differs from complete derived postinventory and exact metadata')
    # Fresh physical source/other-domain checks use the shared C3b reader. The
    # selected domain is the derived poststate, not a committed progress claim.
    physical = dict(schema_version=1, kind='committed-prefix-v1',
                    completed=completed, baselines=baselines)
    _physical_transition_inputs(plan, approved, physical)
    for path, identity in directory_ids.items():
        if c._identity(path) != identity:
            raise ValueError('active metadata directory changed during proof')
    if ({p.name for p in parent.iterdir()} != {evidence['transaction_id']}
            or {p.name for p in txndir.iterdir()} != set(expected_files)):
        raise ValueError('active metadata layout changed during proof')
    for name, identity in file_ids.items():
        raw, info = c._read_checked(txndir / name, c._EVIDENCE_BYTES, private=True)
        if (info.st_dev, info.st_ino) != identity or raw != expected_files[name]:
            raise ValueError('active metadata file changed during proof')
    pins()
    return plan, evidence, baselines


def _validate_prefix_prewrite(*, original_raw, approved, home, plan, job, baselines,
                              paths, user_evidence, project_owned, pins):
    return _writing_prefix_prewrite(original_raw=original_raw, approved=approved,
        home=home, plan=plan, baselines=baselines, completed=('user',),
        evidence={'user': user_evidence}, destination=job['domain_order'][1],
        project_owned=project_owned, pins=pins)


def _writing_prefix_prewrite(*, original_raw, approved, home, plan, baselines,
        completed, evidence, destination, project_owned, pins):
    """Positive USER-complete/PROJECT-original acquisition under actual owners.

    Every planner inventory/receipt/subroot query uses this same verified reader.
    Sources and all unrelated stores retain real IO and error channels.
    """
    store = Path(plan['destinations'][destination]['store'])
    owned_paths = {Path(row['path']) for row in project_owned}
    def verified_tree(root):
        inventory, blobs, errors = m._tree(root)
        pins()
        if root != store:
            return inventory, blobs, errors
        for entry in inventory:
            path = root if entry['path'] == '.' else root / entry['path']
            if any(path == own or own in path.parents for own in owned_paths):
                if path not in owned_paths or entry['kind'] != 'directory':
                    raise ValueError('PROJECT prewrite subtree is not exclusively empty own scaffolds')
        projected = [entry for entry in inventory
            if (root if entry['path'] == '.' else root / entry['path']) not in owned_paths]
        if root in owned_paths and not projected:
            projected = [dict(path='.', kind='absent')]
        return projected, blobs, errors
    transition = dict(schema_version=1, kind='committed-prefix-v1',
                      completed=list(completed), baselines=baselines)
    m._validate_transition_world(original_raw, approved, transition,
        home_dir=home, _tree_reader=verified_tree, _active_domain=None)
    _physical_transition_world(plan, approved, transition, _canonical_tree_reader=verified_tree)
    for name in completed:
        if name not in evidence:
            if any(t['destination'] == name for r in plan['records'] for t in r['review']['targets']):
                raise ValueError('writing store missing completed evidence')
            continue
        _domain_poststate_body(plan=plan, approved=approved, destination=name,
                               evidence=evidence[name], baselines=baselines)
    pins()


def _verify_prefix_active_journal(*, original_raw, approved_plan_file_sha256,
        home_dir, destination, job_id, authorization_file, action, active_transaction):
    """Fixed first-PROJECT closed P3 + exact real journal; no ownership grant."""
    import session_learning_user_store_coordinator as c
    authority = dict(home_dir=home_dir, job_id=job_id,
        approved_plan_file_sha256=approved_plan_file_sha256,
        authorization_file=authorization_file, action=action)
    inputs = c._revalidate_prefix_authority(**authority)
    state = c._acquire_project_prefix(home_dir=home_dir, job_id=job_id)
    if (type(original_raw) is not bytes or original_raw != inputs.original_raw
            or state.closure[:3] != (inputs.job_raw, original_raw, inputs.authorization_raw)
            or state.project_evidence is None):
        raise ValueError('fresh first PROJECT P3 authority required')
    plan, job, evidence, baselines = state.plan, state.original_job, state.project_evidence, state.baselines
    if type(destination) is not str or destination != job['domain_order'][1]:
        raise ValueError('only exact armed first PROJECT active domain supported')
    paths = c._locations(plan, c._path(home_dir), approved_plan_file_sha256,
        c._path(inputs.original_plan_path), c._path(inputs.authorization_file))
    def pins():
        c._check_prefix_owned_bindings(plan, job, baselines, paths,
            state.user_evidence['owned_directories'], evidence['owned_directories'])
    def load(reference):
        digest = c._blob_reference(reference)
        raw = c._read(c._base(c._path(home_dir)) / 'jobs' / job_id / reference,
                      c._EVIDENCE_BYTES, private=True)
        if raw != state.blobs[digest]:
            raise ValueError('active prefix blob changed during acquisition')
        return raw
    pins()
    result = _active_journal_body(plan=plan, evidence=evidence, baselines=baselines,
        load_blob=load, destination=destination, active_transaction=active_transaction,
        approved=approved_plan_file_sha256, completed=['user', destination], pins=pins)
    _domain_poststate_body(plan=plan, approved=approved_plan_file_sha256, destination='user',
                           evidence=state.user_evidence, baselines=baselines)
    if c._revalidate_prefix_authority(**authority) != inputs:
        raise ValueError('active prefix authority changed during acquisition')
    return result


def _validate_prefix_active(*, original_raw, approved_plan_file_sha256, home_dir,
        destination, job_id, authorization_file, action, active_transaction):
    return m._validate_prefix_active_transition(original_raw, approved_plan_file_sha256,
        home_dir=home_dir, destination=destination, job_id=job_id,
        authorization_file=authorization_file, action=action, active_transaction=active_transaction)


def _validate_prefix_clean(*, original_raw, approved, home, plan, job, baselines,
                           paths, user_evidence, project_evidence, pins):
    """Ordinary public full-prefix C2 plus BOTH complete physical/domain proofs."""
    destination = job['domain_order'][1]
    return _writing_prefix_clean(original_raw=original_raw, approved=approved,
        home=home, plan=plan, baselines=baselines, completed=('user', destination),
        evidence={'user': user_evidence, destination: project_evidence}, pins=pins)


def _writing_prefix_clean(*, original_raw, approved, home, plan, baselines,
                          completed, evidence, pins):
    transition = dict(schema_version=1, kind='committed-prefix-v1',
                      completed=list(completed), baselines=baselines)
    m._validate_transition(original_raw, approved, transition, home_dir=home)
    _physical_transition_inputs(plan, approved, transition)
    for name in completed:
        if name not in evidence:
            if any(t['destination'] == name for r in plan['records'] for t in r['review']['targets']):
                raise ValueError('writing store missing completed evidence')
            continue
        _domain_poststate_body(plan=plan, approved=approved, destination=name,
                               evidence=evidence[name], baselines=baselines)
    pins()


def _verify_next_store_active_journal(*, original_raw, approved_plan_file_sha256,
        home_dir, destination, job_id, authorization_file, action, active_transaction):
    return _verify_held_store_active_journal(original_raw=original_raw,
        approved_plan_file_sha256=approved_plan_file_sha256, home_dir=home_dir,
        destination=destination, job_id=job_id, authorization_file=authorization_file,
        action=action, active_transaction=active_transaction, progress=False)


def _verify_store_progress_active_journal(*, original_raw, approved_plan_file_sha256,
        home_dir, destination, job_id, authorization_file, action, active_transaction):
    return _verify_held_store_active_journal(original_raw=original_raw,
        approved_plan_file_sha256=approved_plan_file_sha256, home_dir=home_dir,
        destination=destination, job_id=job_id, authorization_file=authorization_file,
        action=action, active_transaction=active_transaction, progress=True)


def _verify_held_store_active_journal(*, original_raw, approved_plan_file_sha256,
        home_dir, destination, job_id, authorization_file, action, active_transaction, progress):
    """Fresh actual full prefix and exact own live journal at EVERY query."""
    import session_learning_user_store_coordinator as c
    authority = dict(home_dir=home_dir, job_id=job_id,
        approved_plan_file_sha256=approved_plan_file_sha256,
        authorization_file=authorization_file, action=action)
    revalidate = (c._revalidate_store_progress_preparation_authority if progress
                  else c._revalidate_next_store_authority)
    acquire = c._acquire_store_progress_preparation if progress else c._acquire_next_store_preparation
    inputs = revalidate(**authority)
    state = acquire(home_dir=home_dir, job_id=job_id)
    if (type(original_raw) is not bytes or original_raw != inputs.original_raw
            or state.closure[:3] != (inputs.job_raw, original_raw, inputs.authorization_raw)
            or type(destination) is not str or state.selected != destination):
        raise ValueError('fresh exact next project preparation authority required')
    paths = c._locations(state.plan, c._path(home_dir), approved_plan_file_sha256,
        c._path(inputs.original_plan_path), c._path(inputs.authorization_file))
    names = (*state.completed, destination)
    def pins():
        c._check_completed_store_bindings(state.plan, state.original_job, state.baselines,
                                          paths, names, state.evidence)
    def load(reference):
        digest = c._blob_reference(reference)
        raw = c._read(c._base(c._path(home_dir)) / 'jobs' / job_id / reference,
                      c._EVIDENCE_BYTES, private=True)
        if raw != state.blobs[digest]:
            raise ValueError('active prefix blob changed during acquisition')
        return raw
    pins()
    result = _active_journal_body(plan=state.plan, evidence=state.evidence[destination],
        baselines=state.baselines, load_blob=load, destination=destination,
        active_transaction=active_transaction, approved=approved_plan_file_sha256,
        completed=list(names), pins=pins)
    for name in state.completed:
        if name not in state.evidence:
            continue
        _domain_poststate_body(plan=state.plan, approved=approved_plan_file_sha256,
            destination=name, evidence=state.evidence[name], baselines=state.baselines)
    if (revalidate(**authority) != inputs
            or acquire(home_dir=home_dir, job_id=job_id) != state):
        raise ValueError('active full prefix authority or physical closure changed')
    return result


def _validate_active_domain(*, original_raw, approved_plan_file_sha256, home_dir,
                            destination, job_id, authorization_file, action, active_transaction):
    """Read-only fresh callback observation; no publication, progress or locks."""
    return m._validate_active_transition(original_raw, approved_plan_file_sha256,
        home_dir=home_dir, destination=destination, job_id=job_id,
        authorization_file=authorization_file, action=action, active_transaction=active_transaction)


def _validate_clean_user_poststate(*, original_raw, approved_plan_file_sha256, home_dir,
                                   destination, job_id, authorization_file, action,
                                   expected_prepared_raw):
    """Fresh read-only clean USER observation while private A1 remains armed.

    Reacquire real authority, all original baselines and the full blob closure;
    never accept a caller world, completed-prefix claim, owner or writer grant.
    This function takes no locks and changes no state. Its revision return is
    only an observation, not private completion or permission to publish again.
    """
    import session_learning_user_store_coordinator as c
    if type(destination) is not str or destination != 'user':
        raise ValueError('only original first USER clean poststate is supported')
    if type(action) is not str or action not in {'apply', 'resume'}:
        raise ValueError('explicit forward clean poststate action required')
    if type(expected_prepared_raw) is not bytes:
        raise ValueError('exact invocation prepared bytes required')
    _, plan, job, evidence, baselines, _, observed_raw, paths = _read_armed_domain(
        original_raw=original_raw, approved_plan_file_sha256=approved_plan_file_sha256,
        home_dir=home_dir, destination=destination, job_id=job_id,
        authorization_file=authorization_file, action=action)
    if observed_raw != expected_prepared_raw:
        raise ValueError('exact held prearm changed after canonical cleanup')
    return _clean_user_poststate_body(original_raw=original_raw,
        approved_plan_file_sha256=approved_plan_file_sha256, home_dir=home_dir,
        destination=destination, plan=plan, job=job, evidence=evidence, baselines=baselines, paths=paths)


def _validate_clean_user_completion_poststate(*, original_raw, approved_plan_file_sha256,
        home_dir, destination, job_id, authorization_file, action,
        expected_prepared_raw, expected_committed_raw, expected_summary_raw):
    """Fixed U2 authority acquisition plus the SAME full clean-world proof.

    Exact invocation outputs are mandatory, not a previous publication result.
    No writer/ownership/replay permission follows from this observation.
    """
    import session_learning_user_store_coordinator as c
    if type(destination) is not str or destination != 'user':
        raise ValueError('only original first USER clean completion is supported')
    if any(type(raw) is not bytes for raw in
           (original_raw, expected_prepared_raw, expected_committed_raw, expected_summary_raw)):
        raise ValueError('exact invocation completion bytes required')
    inputs = c._revalidate_completion_authority(home_dir=home_dir, job_id=job_id,
        approved_plan_file_sha256=approved_plan_file_sha256,
        authorization_file=authorization_file, action=action)
    observed = c._read_completion_inputs(home_dir=home_dir, job_id=job_id)
    if (original_raw != inputs.original_raw or inputs.job_raw != expected_summary_raw
            or observed != (expected_summary_raw, original_raw, inputs.authorization_raw,
                            expected_prepared_raw, expected_committed_raw)):
        raise ValueError('exact invocation completion bytes differ before clean proof')
    plan = c._plan_input(original_raw, approved_plan_file_sha256, c._path(home_dir))
    job = c._bounded_json(expected_summary_raw, c.JOB_BYTES)
    jobpath = c._base(c._path(home_dir)) / 'jobs' / job_id
    def load_blob(reference):
        digest = c._blob_reference(reference)
        raw = c._read(jobpath / reference, c._EVIDENCE_BYTES, private=True)
        if c._sha(raw) != digest:
            raise ValueError('private blob SHA256 mismatch')
        return raw
    evidence, baselines, _ = c._decode_prearm(expected_prepared_raw, plan, job, load_blob)
    paths = c._locations(plan, c._path(home_dir), approved_plan_file_sha256,
        c._path(inputs.original_plan_path), c._path(inputs.authorization_file))
    return _clean_user_poststate_body(original_raw=original_raw,
        approved_plan_file_sha256=approved_plan_file_sha256, home_dir=home_dir,
        destination=destination, plan=plan, job=job, evidence=evidence, baselines=baselines, paths=paths)


def _clean_user_poststate_body(*, original_raw, approved_plan_file_sha256, home_dir,
                              destination, plan, job, evidence, baselines, paths):
    """One ordinary public C2/physical/whole-world/marker/graph/pin algorithm."""
    import session_learning_user_store_coordinator as c
    completed = dict(schema_version=1, kind='committed-prefix-v1',
                     completed=['user'], baselines=baselines)
    m._validate_transition(original_raw, approved_plan_file_sha256, completed, home_dir=home_dir)
    _physical_transition_inputs(plan, approved_plan_file_sha256, completed)
    revision = _domain_poststate_body(plan=plan, approved=approved_plan_file_sha256,
                                     destination=destination, evidence=evidence, baselines=baselines)
    c._check_owned_bindings(job['initial_directory_bindings'], paths, plan, baselines,
                            destination, evidence['owned_directories'])
    return revision


def _domain_poststate_body(*, plan, approved, destination, evidence, baselines):
    """Shared actual complete domain proof, deliberately WITHOUT whole-world C2.

    Fixed old wrappers supply ordinary C2; the actual prefix owner supplies its
    positive combined acquisition. This body alone grants no world exception.
    """
    import session_learning_user_store_coordinator as c
    store = Path(plan['destinations'][destination]['store'])
    domain, _ = m._destination(Path(plan['destinations'][destination]['root']), store)
    after = evidence['expected_after']
    if (domain['inventory'] != after['inventory']
            or domain['context_surfaces'] != after['context_surfaces']
            or _revision(domain) != after['domain_revision']):
        raise ValueError('postcleanup whole-domain inventory/context/revision differs')
    prepared = _prepare_domain(plan, approved, destination,
                               baseline=baselines[destination])
    marker_path = store / '.import-completions' / (evidence['import_id'] + '.json')
    marker_raw = c._read(marker_path, 1048576)
    if (marker_raw != e._json_bytes(prepared['marker'])
            or m._completion_marker(marker_raw, marker_path.name) != prepared['marker']):
        raise ValueError('postcleanup marker differs from original approval')
    _snapshot(plan, destination)
    return _revision(domain)


def _publish_transition_domain(*, original_raw, approved_plan_file_sha256, transition,
                               home_dir, destination, job_id, authorization_file, action):
    """Publish ONLY first writing USER, leaving private ARMED/PREPARED evidence.

    Exact C1 authority is checked by the actual owning context before effects.
    Return follows successful postcleanup validation AND normal context exit.
    Result is an observation in import_domain's dict style, not completion or a
    replay capability. No progress, readiness, recovery or lost-return adoption.

    Pre-entry refusal may leave owned scaffolds/prearm. Callback failure uses
    the guarded core's rollback. After core cleanup an error MUST NOT trigger
    compensating rollback: canonical postbytes and private evidence remain for
    fail-closed maintenance, never an automatic retry or success claim.
    """
    import session_learning_user_store_coordinator as c
    if type(destination) is not str or destination != 'user':
        raise ValueError('only first writing USER publication is supported')
    transition = copy.deepcopy(transition)
    request = dict(original_raw=original_raw, approved_plan_file_sha256=approved_plan_file_sha256,
        transition=transition, home_dir=home_dir, destination=destination, job_id=job_id,
        authorization_file=authorization_file, action=action)
    publication = {'published': False}
    try:
        with c._owned_domain_prearm(**request) as prepared_raw:
            result = _publish_first_user_held(request=request, prepared_raw=prepared_raw,
                                              publication=publication)
        # Do NOT return from inside the context: its existing finally checks and
        # actual canonical FD/private ownership release must first succeed.
        return result
    except (ValueError, OSError) as exc:
        if publication['published']:
            raise ValueError('canonical publication completed; private state remains unrecorded; '
                             'maintenance required after postcleanup failure') from exc
        raise


def _publish_first_user_held(*, request, prepared_raw, publication):
    """Single canonical execution body, called only INSIDE fixed real owners.

    Publication tracking belongs to the outer invocation, before any postproof
    can fail and throughout normal owner exit; a returned result is not proof.
    """
    import session_learning_user_store_coordinator as c
    locators = {key: value for key, value in request.items() if key != 'transition'}
    original_raw = request['original_raw']
    approved_plan_file_sha256 = request['approved_plan_file_sha256']
    home_dir, destination, job_id = request['home_dir'], request['destination'], request['job_id']
    inputs, plan, job, evidence, baselines, load_blob, observed_raw, _ = _read_armed_domain(**locators)
    if observed_raw != prepared_raw:
        raise ValueError('exact held prearm differs from independently persisted bytes')
    confinement = c._path(evidence['confinement'])
    store = c._path(plan['destinations'][destination]['store'])
    changes = {confinement / _relative(row['relative_to_confinement']):
               None if row['after_blob'] is None else load_blob(row['after_blob'])
               for row in evidence['changes']}
    prepared = _prepare_domain(plan, approved_plan_file_sha256, destination,
                               baseline=baselines[destination])
    if prepared['changes'] != changes:
        raise ValueError('persisted candidates differ from original derivation')
    original_transition = dict(schema_version=1, kind='committed-prefix-v1',
                               completed=[], baselines=baselines)
    frozen = c._OriginalPrearm(inputs, plan, job, baselines,
        evidence['expected_before']['journal']['target_identities'], prepared)

    def validate(active_transaction):
        _validate_active_domain(**locators, active_transaction=active_transaction)
        return []  # Proof observation is NOT an engine error collection.

    c._fresh_owned_prewrite(frozen=frozen, owned=evidence['owned_directories'],
                           transition=original_transition,
                           authority={key: value for key, value in locators.items()
                                      if key not in {'original_raw', 'destination'}})
    if c._read_forward_inputs(home_dir=home_dir, job_id=job_id)[3] != prepared_raw:
        raise ValueError('exact held prearm changed immediately before core entry')
    e._apply_guarded_file_transaction(confinement, changes,
        transaction_id=evidence['transaction_id'], active_validator=validate,
        transaction_store=store)
    publication['published'] = True
    revision = _validate_clean_user_poststate(**locators, expected_prepared_raw=prepared_raw)
    return dict(status='published-unrecorded', destination=destination,
        import_id=evidence['import_id'], transaction_id=evidence['transaction_id'],
        domain_revision=revision, job_private_state='applying-prepared')


def _publish_and_complete_first_user(*, original_raw, approved_plan_file_sha256, transition,
                                     home_dir, destination, job_id, authorization_file, action):
    """Pristine first writing USER only; no progressed-job resume/adoption/progress loop.

    A successful observation follows exact private U2, full fresh postproof and
    both actual context exits. U2 is still applying, NOT ready or job-finished.
    Errors preserve canonical poststate and any private partials for maintenance.
    """
    import session_learning_user_store_coordinator as c
    if type(destination) is not str or destination != 'user':
        raise ValueError('only first writing USER publication is supported')
    request = dict(original_raw=original_raw, approved_plan_file_sha256=approved_plan_file_sha256,
        transition=copy.deepcopy(transition), home_dir=home_dir, destination=destination,
        job_id=job_id, authorization_file=authorization_file, action=action)
    publication = {'published': False}
    try:
        with c._owned_first_user_completion(**request) as prepared_raw:
            result = _publish_first_user_held(request=request, prepared_raw=prepared_raw,
                                              publication=publication)
        result['status'] = 'published-recorded'
        result['job_private_state'] = 'applying-user-committed'
        return result
    except Exception as exc:
        if publication['published']:
            raise ValueError('canonical publication completed; private completion not confirmed; '
                             'private phase may be A1, partial or U2; maintenance required') from exc
        raise


def _publish_and_complete_first_project(*, original_raw, approved_plan_file_sha256,
                                       home_dir, destination, job_id, authorization_file, action):
    """Publish exactly next writing project from genuine completed user state.

    This invocation, not a helper result or phase claim, owns publication tracking.
    No continuation, readiness, history, recovery or ordinary import changes.
    """
    import session_learning_user_store_coordinator as c
    request = dict(original_raw=original_raw, approved_plan_file_sha256=approved_plan_file_sha256,
        home_dir=home_dir, destination=destination, job_id=job_id,
        authorization_file=authorization_file, action=action)
    published = False
    try:
        with c._owned_first_project_completion(**request) as held:
            evidence = c._closed_json(held.prepared_raw, c._EVIDENCE_BYTES)
            confinement = c._path(evidence['confinement'])
            # The owner derives candidates from original persisted baselines and
            # retains the genuine checked root FD; no second lock/descriptor.
            store = confinement / '.session-learning'
            def validate(transaction):
                held.active(transaction)
                return []
            held.prewrite()
            e._apply_guarded_file_transaction(confinement, dict(held.changes),
                transaction_store=store, transaction_id=evidence['transaction_id'],
                active_validator=validate)
            published = True  # FIRST operation after actual core cleanup returns.
            held.after_cleanup()
            result = dict(status='published-recorded', destination=destination,
                import_id=evidence['import_id'], transaction_id=evidence['transaction_id'],
                domain_revision=evidence['expected_after']['domain_revision'],
                job_private_state='applying-project-committed')
        # Both actual contexts and their terminal proof must finish normally.
        return result
    except Exception as exc:
        if published:
            raise ValueError('canonical project publication completed; private completion not confirmed; '
                             'private phase may be prepared, partial or completed; maintenance required') from exc
        raise


def _publish_and_complete_next_store(*, original_raw, approved_plan_file_sha256,
        home_dir, destination, job_id, authorization_file, action):
    """Publish only the exact next writing project; never replay or adopt partials."""
    import session_learning_user_store_coordinator as c
    request = dict(original_raw=original_raw, approved_plan_file_sha256=approved_plan_file_sha256,
        home_dir=home_dir, destination=destination, job_id=job_id,
        authorization_file=authorization_file, action=action)
    published = False
    try:
        with c._owned_next_project_completion(**request) as held:
            evidence = c._closed_json(held.prepared_raw, c._EVIDENCE_BYTES)
            confinement = c._path(evidence['confinement'])
            def validate(transaction):
                held.active(transaction)
                return []
            held.prewrite()
            e._apply_guarded_file_transaction(confinement, dict(held.changes),
                transaction_store=confinement / '.session-learning',
                transaction_id=evidence['transaction_id'], active_validator=validate)
            published = True
            held.after_cleanup()
            result = dict(status='published-recorded', destination=destination,
                import_id=evidence['import_id'], transaction_id=evidence['transaction_id'],
                domain_revision=evidence['expected_after']['domain_revision'],
                job_private_state='applying-project-committed')
        return result
    except Exception as exc:
        if published:
            raise ValueError('canonical project publication completed; private completion not confirmed; '
                             'earlier completed stores remain published; maintenance required') from exc
        raise


def import_domain(*, plan_file, approved_plan_file_sha256, home_dir, destination,
                  expected_domain_revision=None):
    """Apply exactly one approved domain or verify an exact-poststate retry.

    Retry requires the domain revision returned by the original successful call.
    A marker alone never authorizes a no-op claim. Lost-return discovery and
    recovery decisions belong to the future private coordinator. No recovery is
    attempted before pure protocol and complete snapshot validation.
    """
    try:
        plan = _request(plan_file, approved_plan_file_sha256, home_dir, destination)
        domain = plan['destinations'][destination]
        store, root = m._absolute(domain['store']), m._absolute(domain['root'])
        authority = 'local' if destination == 'user' else 'project'
        confinement = store if authority == 'local' else root
        if expected_domain_revision is not None:
            m._shape(expected_domain_revision, {'schema_version', 'inventory_sha256', 'context_sha256', 'domain_id'}, 'domain revision')
            if type(expected_domain_revision['schema_version']) is not int or expected_domain_revision['schema_version'] != 1:
                raise ValueError('unsupported domain revision')
            for key in ('inventory_sha256', 'context_sha256', 'domain_id'):
                _digest(expected_domain_revision[key])
            marker = _marker(plan, approved_plan_file_sha256, destination)
            if not store.is_dir():
                raise ValueError('completion domain missing')
            with e.writer_lock(root, authority=authority, canonical_target=store if authority == 'local' else None):
                _request(plan_file, approved_plan_file_sha256, home_dir, destination)
                fresh = _fresh(plan)
                _, expected_context = _project_surfaces(plan, destination, retry=True)
                retry_changes = {}
                for row in plan['records']:
                    if row['review']['disposition'] == 'duplicate':
                        continue
                    for target in row['review']['targets']:
                        if target['destination'] == destination:
                            payload = target['payload']
                            retry_changes[store / FOLDERS[payload['record_type']] / (target['id'] + '.json')] = e._json_bytes(payload)
                lessons, issues = e._load_records(store, 'lessons')
                if issues:
                    raise ValueError('completion canonical load failed')
                retry_changes.update(e._derived_changes(store, lessons, authority=authority))
                retry_changes[store / '.import-completions' / (marker['import_id'] + '.json')] = e._json_bytes(marker)
                _source_guards(plan, fresh, destination, expected_context=expected_context,
                               expected_inventory=_post_inventory(domain, retry_changes))
                if _revision(fresh['destinations'][destination]) != expected_domain_revision:
                    raise ValueError('completion domain revision changed')
                path = store / '.import-completions' / (marker['import_id'] + '.json')
                if m._completion_marker(m._read(path, limit=1048576), path.name) != marker:
                    raise ValueError('completion does not match approved import')
                for target in marker['targets']:
                    path = store / FOLDERS[target['type']] / (target['id'] + '.json')
                    if m._hash(m._json(m._read(path))) != target['payload_sha256']:
                        raise ValueError('completion target changed')
                _snapshot(plan, destination)
                return dict(status='already-committed', import_id=marker['import_id'], domain_revision=expected_domain_revision)
        validation = m.validate_plan(plan, home_dir=home_dir)
        if not validation['complete']:
            raise ValueError('reviewed plan is incomplete or unsupported')
        prepared = _prepare_domain(plan, approved_plan_file_sha256, destination)
        marker, changes = prepared['marker'], prepared['changes']
        marker_path = store / '.import-completions' / (marker['import_id'] + '.json')
        if marker_path.exists():
            raise ValueError('completion requires exact expected domain revision')
    except (KeyError, TypeError, AttributeError) as exc:
        raise ValueError('malformed import protocol') from exc

    # Only now may approved lock scaffolding be created. Track exact owned new
    # directories, never waive any other destination inventory/context drift.
    owned = []
    try:
        if authority == 'local' and not store.exists():
            missing = []
            path = store
            while not path.exists():
                missing.append(path)
                path = path.parent
            for path in reversed(missing):
                path.mkdir(mode=0o700)
                owned.append(path)
        with e.writer_lock(root, authority=authority, canonical_target=store if authority == 'local' else None):
            _request(plan_file, approved_plan_file_sha256, home_dir, destination)
            guarded = copy.deepcopy(plan)
            if store in owned:
                original = guarded['destinations'][destination]
                if original['inventory'] != [{'path': '.', 'kind': 'absent'}]:
                    raise ValueError('unexpected destination scaffolding')
                original['inventory'] = [{'path': '.', 'kind': 'directory'}]
                original['revision'] = m._hash(original['inventory'])
            validation = m.validate_plan(guarded, home_dir=home_dir)
            if not validation['complete']:
                raise ValueError('reviewed plan changed under ownership')
            prepared = _prepare_domain(guarded, approved_plan_file_sha256, destination)
            changes = prepared['changes']
            expected_context = prepared['context_surfaces']
            expected_inventory = prepared['inventory']
            # These exact transaction-created parents are owned only if absent
            # under the canonical lock. Rollback cleanup removes empty ones only.
            for target in changes:
                path = target.parent
                while path != confinement and not path.exists():
                    if path not in owned:
                        owned.append(path)
                    path = path.parent
            def validate_commit():
                _request(plan_file, approved_plan_file_sha256, home_dir, destination)
                _source_guards(plan, _fresh(plan), destination, expected_inventory=expected_inventory,
                               expected_context=expected_context, owned_transaction=True)
                return e._validate_store_snapshot(root, store=store, authority=authority, home_dir=home_dir)
            e.apply_file_transaction(confinement, changes, transaction_store=store, validator=validate_commit)
            current, _ = m._destination(root, store)
            return dict(status='committed', import_id=marker['import_id'], domain_revision=_revision(current))
    finally:
        # Never remove populated paths, a journal, pre-existing directories, or
        # another writer's files. Successful publication naturally keeps parents.
        for path in sorted(set(owned), key=lambda item: len(item.parts), reverse=True):
            try:
                path.rmdir()
            except OSError:
                pass
