"""Private single-domain import adapter. Not a migration coordinator or CLI.

The caller supplies external approval of exact private plan-file bytes. This
module does not establish human consent, fence legacy binaries, publish ready,
copy old receipts, or own multi-domain recovery/rollback bookkeeping.
"""
from __future__ import annotations

import copy
import hashlib
from pathlib import Path
import re

import session_learning_user_store_migrate as m

e = m.engine
HEX = re.compile(r'[0-9a-f]{64}')
FOLDERS = {kind: folder for folder, kind in m.CANONICAL.items()}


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


def _marker(plan, approved, destination):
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


def _project_surfaces(plan, destination, *, retry=False):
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
        raw = m._read(path) if path.exists() or path.is_symlink() else None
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


def _snapshot(plan, destination, *, importing):
    domain = plan['destinations'][destination]
    store, root = Path(domain['store']), Path(domain['root'])
    authority = 'local' if destination == 'user' else 'project'
    records, errors, changes = {}, [], {}
    for folder, kind in m.CANONICAL.items():
        loaded, issues = e._load_records(store, folder)
        errors.extend(issues)
        records[kind] = loaded
    if importing:
        for row in plan['records']:
            for target in row['review']['targets']:
                if target['destination'] != destination or row['review']['disposition'] == 'duplicate':
                    continue
                payload = copy.deepcopy(target['payload'])
                path = store / FOLDERS[payload['record_type']] / (target['id'] + '.json')
                if path.exists():
                    raise ValueError('import refuses existing canonical target')
                changes[path] = e._json_bytes(payload)
                records[payload['record_type']].append({**payload, '_path': str(path)})
    preloaded = (records['lesson'], errors, records['evidence'], [], records['case'], [])
    surfaces, _ = _project_surfaces(plan, destination) if importing else ({}, None)
    derived = e._derived_changes(store, records['lesson'], authority=authority)
    errors = e._validate_store_snapshot(root, store=store, authority=authority,
                                       home_dir=plan['home'], _preloaded=preloaded,
                                       _derived=derived if importing else None,
                                       _surfaces=surfaces if importing else None)
    if errors:
        raise ValueError('complete prospective canonical graph validation failed: ' + '; '.join(errors))
    if importing:
        changes.update(derived)
        changes.update(surfaces)
    return changes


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
                _snapshot(plan, destination, importing=False)
                return dict(status='already-committed', import_id=marker['import_id'], domain_revision=expected_domain_revision)
        validation = m.validate_plan(plan, home_dir=home_dir)
        if not validation['complete']:
            raise ValueError('reviewed plan is incomplete or unsupported')
        marker = _marker(plan, approved_plan_file_sha256, destination)
        changes = _snapshot(plan, destination, importing=True)
        marker_path = store / '.import-completions' / (marker['import_id'] + '.json')
        if marker_path.exists():
            raise ValueError('completion requires exact expected domain revision')
        changes[marker_path] = e._json_bytes(marker)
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
            changes = _snapshot(guarded, destination, importing=True)
            changes[marker_path] = e._json_bytes(marker)
            surfaces, expected_context = _project_surfaces(guarded, destination)
            expected_inventory = _post_inventory(guarded['destinations'][destination], changes,
                                                 project_surfaces=surfaces)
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
