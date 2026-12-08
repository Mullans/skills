#!/usr/bin/env python3
"""Read-only, private legacy inventory and reviewed classification plans.

The CLI remains plan/validate only. The private import_domain Python adapter
loads a separate single-domain runtime backend; no readiness or coordinator CLI
is advertised. Plan validity is not human authorization. All IO roots are explicit.
"""
from __future__ import annotations

import argparse
import copy
from typing import NamedTuple

import hashlib
import json
import os
from pathlib import Path
import re
import stat
import sys

import session_learning as engine

PLAN_VERSION = 6
LINK_VERSION = 2
PROJECT_LINK_VERSION = 3
CURRENT_LINK_VERSION = 4
UNFINALIZED_LINK_VERSION = 5
_OMITTED = object()
COMPLETION_NAMESPACE = 'session-learning-import-completion-v1'
PARTITION = re.compile(r'[0-9a-f]{16}')
CANONICAL = {'lessons': 'lesson', 'evidence': 'evidence', 'cases': 'case'}
TOP_FIELDS = {'plan_schema_version', 'home', 'project_roots', 'source_inventory',
              'source_revision', 'destinations', 'records', 'receipts', 'receipt_collisions',
              'blockers', 'completion_namespace', 'historical_links', 'source_project_roots'}
RECORD_FIELDS = {'source', 'path', 'record', 'references', 'review'}
REVIEW_FIELDS = {'disposition', 'reason', 'targets'}
TARGET_FIELDS = {'destination', 'id', 'payload', 'publish_approved'}


def _hash(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':'),
                                     ensure_ascii=True, allow_nan=False).encode()).hexdigest()


def _absolute(path):
    path = Path(os.path.abspath(os.fspath(path)))
    for item in reversed((path, *path.parents)):
        if item.is_symlink():
            raise ValueError('symlink root or ancestor refused')
    return path


def _read(path, *, limit=None):
    """Do not follow a final symlink, including a swapped-in link."""
    flags = os.O_RDONLY | getattr(os, 'O_NOFOLLOW', 0) | getattr(os, 'O_NONBLOCK', 0)
    with os.fdopen(os.open(path, flags), 'rb') as stream:
        info = os.fstat(stream.fileno())
        if not stat.S_ISREG(info.st_mode) or not info.st_mode & 0o444:
            raise ValueError('unreadable or nonregular file')
        raw = stream.read() if limit is None else stream.read(limit + 1)
        if limit is not None and len(raw) > limit:
            raise ValueError('bounded file exceeds protocol cap')
        return raw


def _tree(root):
    """Inventory every entry, even malformed/non-JSON/empty/unknown entries."""
    inventory, blobs, errors = [], {}, []
    def walk(path, relative):
        try:
            info = path.lstat()
        except FileNotFoundError:
            if not relative:
                inventory.append({'path': '.', 'kind': 'absent'})
                return
            errors.append('inventory changed during read')
            return
        except OSError:
            errors.append('unreadable inventory entry')
            return
        name = relative or '.'
        if stat.S_ISLNK(info.st_mode):
            inventory.append({'path': name, 'kind': 'symlink'})
            errors.append('symlink inventory entry')
        elif stat.S_ISDIR(info.st_mode):
            inventory.append({'path': name, 'kind': 'directory'})
            if not info.st_mode & 0o444 or not info.st_mode & 0o111:
                errors.append('unreadable inventory directory')
                return
            try:
                children = sorted(path.iterdir(), key=lambda p: p.name)
            except OSError:
                errors.append('unreadable inventory directory')
                return
            for child in children:
                walk(child, f'{relative}/{child.name}'.lstrip('/'))
        elif stat.S_ISREG(info.st_mode):
            try:
                bounded = relative.startswith('.import-completions/')
                limit = 65536 if relative in {'config.json', 'config.local.json'} else 1048576 if bounded else None
                raw = _read(path, limit=limit)
            except (OSError, ValueError):
                inventory.append({'path': name, 'kind': 'unreadable'})
                errors.append('unreadable inventory file')
                return
            inventory.append({'path': name, 'kind': 'file', 'sha256': hashlib.sha256(raw).hexdigest()})
            blobs[name] = raw
        else:
            inventory.append({'path': name, 'kind': 'special'})
            errors.append('nonregular inventory entry')
    walk(root, '')
    return inventory, blobs, errors


def _json(raw):
    def pairs(items):
        result = {}
        for key, value in items:
            if key in result:
                raise ValueError('duplicate JSON key')
            result[key] = value
        return result
    def constant(_):
        raise ValueError('nonfinite JSON')
    try:
        return json.loads(raw, object_pairs_hook=pairs, parse_constant=constant)
    except RecursionError as exc:
        raise ValueError('JSON nesting exceeds decoder limit') from exc


def _source(partition, kind, identifier):
    return {'partition': partition, 'type': kind, 'id': identifier}


def _key(source):
    return (source['partition'], source['type'], source['id'])


def _references(record, partition):
    """Trace actual canonical schema fields, never substring/ID-name guessing."""
    refs = []
    def add(field, kind, identifier):
        refs.append({'field': field, 'source': _source(partition, kind, identifier)})
    if record['record_type'] == 'lesson':
        for item in record['provenance']:
            add('provenance', 'evidence', item['evidence_id'])
        for field in ('supersedes', 'related'):
            for identifier in record['relationships'][field]:
                add('relationships.' + field, 'lesson', identifier)
        for field in ('conflict_targets', 'conflict_history'):
            for identifier in record[field]:
                add(field, 'lesson', identifier)
    elif record['record_type'] == 'case':
        for identifier in record['lesson_ids']:
            add('lesson_ids', 'lesson', identifier)
    return refs


def _record_errors(record, path, root, home, *, closed_files=None):
    kind = record.get('record_type')
    common = {'schema_version', 'record_type', 'id'}
    fields = {
        'lesson': common | {'version', 'authority', 'equivalence_key', 'conflict_targets',
            'conflict_history', 'title', 'statement', 'kind', 'status', 'scope', 'triggers',
            'anti_pattern', 'safe_path', 'exceptions', 'provenance', 'relationships', 'usage',
            'timestamps', 'delivery'},
        'evidence': common | {'authority', 'session_id', 'signal', 'situation', 'attempted_behavior',
            'feedback', 'corrected_behavior', 'outcome', 'created_at', 'source', 'behavior_delta'},
        'case': common | {'lesson_ids', 'situation', 'trap', 'expected', 'created_at'},
    }
    if kind not in fields or set(record) - fields[kind]:
        return ['unknown canonical fields require compatibility review']
    if type(record.get('schema_version')) is not int:
        return ['invalid canonical schema version']
    if kind == 'lesson':
        for field, allowed in (
            ('scope', {'type', 'paths'}), ('relationships', {'supersedes', 'related'}),
            ('timestamps', {'created_at', 'updated_at'}),
            ('delivery', {'mode', 'host', 'path', 'instruction_path', 'enforcement_target'}),
            ('usage', {'eligible_sessions', 'confirmations', 'violations', 'repeat_corrections',
                       'last_eligible_at', 'last_confirmed_at', 'last_violated_at'})):
            if not isinstance(record.get(field), dict) or set(record[field]) != allowed:
                return ['unknown or invalid nested canonical fields']
        if not isinstance(record.get('provenance'), list) or any(
                not isinstance(p, dict) or set(p) != {'evidence_id', 'signal'} for p in record['provenance']):
            return ['unknown provenance fields']
        # Reuse installed-major compatibility, but never replace approved bytes
        # with the upgrader's returned (possibly transformed) payload.
        engine.upgrade_lesson_record(record, authority=record.get('authority'))
        return engine._validate_current_lesson_record(
            record, path, root, check_projections=False, _closed_files=closed_files)
    if kind == 'evidence':
        if record.get('signal') != 'recovery_pair' and set(record) & {'source', 'behavior_delta'}:
            return ['unexpected historical fields']
        return engine._validate_evidence_record(record, path, project_root=root, home_dir=home)
    if kind == 'case':
        return engine._validate_case_record(record, path)
    return ['unsupported record type']


def _normalize(record, kind, authority='local'):
    if not isinstance(record, dict):
        raise ValueError('canonical object required')
    if kind == 'lesson':
        record = engine.upgrade_lesson_record(record, authority=authority)
    elif kind == 'evidence':
        record = engine.upgrade_evidence_record(record, authority=authority)
    if record.get('record_type') != kind:
        raise ValueError('canonical type mismatch')
    return record


def _receipt(raw, filename):
    value = _json(raw)
    if (not isinstance(value, dict) or set(value) != {'schema_version', 'operation_id', 'manifest_fingerprint', 'resulting_ids'}
            or type(value['schema_version']) is not int or value['schema_version'] != 1
            or value['operation_id'] + '.json' != filename
            or not engine.ID_PATTERN.fullmatch(value['operation_id'])
            or not re.fullmatch(r'[0-9a-f]{64}', value['manifest_fingerprint'])
            or not isinstance(value['resulting_ids'], list) or not value['resulting_ids']
            or any(not isinstance(i, str) or not engine.ID_PATTERN.fullmatch(i) for i in value['resulting_ids'])
            or len(value['resulting_ids']) != len(set(value['resulting_ids']))):
        raise ValueError('invalid receipt')
    return value


def _completion_marker(raw, filename):
    """Historical protocol only, never authenticate today's surviving payloads.

    Reads are capped at 1 MiB by the destination inventory and direct readers.
    """
    if len(raw) > 1048576:
        raise ValueError('oversized import marker')
    marker = _json(raw)
    _shape(marker, {'schema_version', 'namespace', 'import_id', 'approved_plan_file_sha256', 'targets'}, 'import marker')
    if (type(marker['schema_version']) is not int or marker['schema_version'] != 1
            or marker['namespace'] != COMPLETION_NAMESPACE
            or not isinstance(marker['import_id'], str)
            or not re.fullmatch(r'[0-9a-f]{64}', marker['import_id'])
            or filename != marker['import_id'] + '.json'
            or not isinstance(marker['approved_plan_file_sha256'], str)
            or not re.fullmatch(r'[0-9a-f]{64}', marker['approved_plan_file_sha256'])
            or not isinstance(marker['targets'], list) or len(marker['targets']) > 2000):
        raise ValueError('invalid import marker protocol')
    keys = []
    for target in marker['targets']:
        _shape(target, {'type', 'id', 'payload_sha256'}, 'import target')
        if (not isinstance(target['type'], str) or target['type'] not in CANONICAL.values()
                or not isinstance(target['id'], str) or not engine.ID_PATTERN.fullmatch(target['id'])
                or not isinstance(target['payload_sha256'], str)
                or not re.fullmatch(r'[0-9a-f]{64}', target['payload_sha256'])):
            raise ValueError('invalid import target protocol')
        keys.append((target['type'], target['id']))
    if keys != sorted(set(keys)):
        raise ValueError('import targets must be sorted and unique')
    return marker


def _project_configuration(raw):
    """Pure import compatibility check, never configuration/consent evaluation.

    The ordinary producer is extensions.configure; extensions.configuration
    reads these two project names with a 64 KiB cap. Its fallback-oriented reader
    is not a complete strict validator: use the known DEFAULT_CONFIG fields and
    their supported types here, refusing unknown fields instead of silently
    adopting them. Do not call the writer or rewrite/normalize approved bytes.
    """
    if len(raw) > 65536:
        raise ValueError('oversized project configuration')
    value = _json(raw)
    if (not isinstance(value, dict) or set(value) - (set(engine.DEFAULT_CONFIG) | {'configuration_owner'})
            or type(value.get('schema_version')) is not int
            or value['schema_version'] != engine.CONFIG_SCHEMA_VERSION):
        raise ValueError('unsupported project configuration')
    for key, item in value.items():
        if key in {'schema_version', 'configuration_owner', 'python_path'}:
            continue
        default = engine.DEFAULT_CONFIG[key]
        if type(item) is not type(default) or (type(default) is int and item < 0):
            raise ValueError('invalid project configuration field')
    if 'configuration_owner' in value and not isinstance(value['configuration_owner'], str):
        raise ValueError('invalid project configuration owner')
    executable = value.get('python_path')
    if executable is not None and (not isinstance(executable, str) or not Path(executable).is_absolute()):
        raise ValueError('invalid project configuration executable')


def _destination(root, store, *, _tree_reader=None, _context_reader=None):
    _absolute(store.parent)
    inventory, blobs, errors = (_tree if _tree_reader is None else _tree_reader)(store)
    for entry in inventory:
        if entry['path'] == '.':
            if entry['kind'] not in {'directory', 'absent'}:
                errors.append('invalid destination root layout')
            continue
        parts = entry['path'].split('/')
        top = parts[0]
        if top == '.import-completions':
            if len(parts) == 1 and entry['kind'] == 'directory':
                continue
            try:
                if len(parts) != 2 or entry['kind'] != 'file':
                    raise ValueError('invalid import namespace layout')
                _completion_marker(blobs[entry['path']], parts[-1])
            except (ValueError, KeyError, TypeError):
                errors.append('invalid import completion namespace')
        elif top in {*CANONICAL, 'receipts', '.transactions'}:
            if len(parts) == 1 and entry['kind'] != 'directory':
                errors.append('invalid destination canonical directory')
            elif len(parts) > 1 and (top == '.transactions' or len(parts) != 2
                                   or entry['kind'] != 'file' or not parts[-1].endswith('.json')):
                errors.append('invalid or pending destination canonical layout')
        elif top in {'config.json', 'config.local.json'} and store == root / '.session-learning':
            try:
                if len(parts) != 1 or entry['kind'] != 'file':
                    raise ValueError('invalid project configuration layout')
                _project_configuration(blobs[entry['path']])
            except (ValueError, KeyError, TypeError):
                errors.append('invalid or unsupported project configuration')
        elif len(parts) != 1 or top not in {'index.md', 'retrieval.json', engine.USER_STORE_MARKER} or entry['kind'] != 'file':
            errors.append('unknown or interrupted destination layout')
        elif top == engine.USER_STORE_MARKER:
            try:
                if len(blobs[entry['path']]) > engine.USER_STORE_READY_MAX_BYTES:
                    raise ValueError('oversized readiness')
                marker = _json(blobs[entry['path']])
                if marker != engine.USER_STORE_READY or type(marker.get('schema_version')) is not int:
                    raise ValueError('invalid readiness')
            except (ValueError, KeyError, AttributeError):
                errors.append('invalid destination readiness marker')
    surfaces = {'AGENTS.md', 'CLAUDE.md'}
    for name, raw in blobs.items():
        if not name.startswith('lessons/'):
            continue
        try:
            delivery = _json(raw).get('delivery', {})
            for key in ('path', 'instruction_path', 'enforcement_target'):
                value = delivery.get(key)
                if isinstance(value, str):
                    if Path(value).is_absolute() or '..' in Path(value).parts:
                        errors.append('unsafe destination projection context')
                    else:
                        surfaces.add(value)
        except (ValueError, AttributeError):
            errors.append('invalid destination projection metadata')
    context = []
    for name in sorted(surfaces):
        path = root / name
        if _context_reader is not None:
            raw = _context_reader(root, name)
            context.append([name, None if raw is None else hashlib.sha256(raw).hexdigest()])
        elif path.exists() or path.is_symlink():
            context.append([name, hashlib.sha256(_read(_absolute(path))).hexdigest()])
        else:
            context.append([name, None])
    return {'root': str(root), 'store': str(store), 'inventory': inventory,
            'revision': _hash(inventory), 'context_sha256': _hash(context),
            'context_surfaces': context, 'blockers': errors}, blobs


def _project_roots(project_roots):
    if not isinstance(project_roots, dict):
        raise ValueError('project roots must be a named mapping')
    projects = {}
    for name, root in project_roots.items():
        if not isinstance(name, str) or not engine.ID_PATTERN.fullmatch(name) or name == 'user':
            raise ValueError('invalid named project destination')
        if (not isinstance(root, (str, os.PathLike)) or not isinstance(os.fspath(root), str)
                or not os.fspath(root).strip()):
            raise ValueError('invalid project root value')
        projects[name] = str(_absolute(root))
    if len(set(projects.values())) != len(projects):
        raise ValueError('duplicate project roots')
    return projects


def _origin_read(root, relative=None, *, identities=None) -> bytes:
    """Descriptor-relative nofollow reads; pin directory identity, not contents.

    Open every ancestor without following links, including during a concurrent
    rename. Only the declared checkout and referenced store parents are pinned;
    directory mtime/ctime and unrelated checkout contents are not source guards.
    """
    root = Path(root)
    directory_flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
    fd = os.open(root.anchor, directory_flags)
    try:
        components = list(root.parts[1:])
        if relative is not None:
            components += list(Path(relative).parts[:-1])
        for index, component in enumerate(components):
            child = os.open(component, directory_flags, dir_fd=fd)
            os.close(fd)
            fd = child
            info = os.fstat(fd)
            if not info.st_mode & 0o444 or not info.st_mode & 0o111:
                raise ValueError('unreadable source origin directory')
            if identities is not None and index >= len(root.parts) - 2:
                name = Path(*components[len(root.parts) - 1:index + 1]).as_posix()
                identities[name] = {'path': name, 'device': info.st_dev, 'inode': info.st_ino}
        if relative is None:
            return b''
        flags = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK
        descriptor = os.open(Path(relative).name, flags, dir_fd=fd)
        with os.fdopen(descriptor, 'rb') as stream:
            info = os.fstat(stream.fileno())
            if not stat.S_ISREG(info.st_mode) or not info.st_mode & 0o444:
                raise ValueError('invalid source origin file')
            raw = stream.read(1048577)
            if len(raw) > 1048576:
                raise ValueError('source origin file exceeds protocol cap')
            return raw
    finally:
        os.close(fd)


def _source_project_roots(mapping):
    """Private legacy source associations, never named publication targets."""
    if not isinstance(mapping, dict):
        raise ValueError('source project roots must be a partition mapping')
    result = {}
    for partition, value in mapping.items():
        if not isinstance(partition, str) or not PARTITION.fullmatch(partition):
            raise ValueError('invalid source project partition')
        if (not isinstance(value, (str, os.PathLike)) or not isinstance(os.fspath(value), str)
                or not os.fspath(value).strip()):
            raise ValueError('invalid source project root')
        root = _absolute(value)
        try:
            _origin_read(root)
        except OSError as exc:
            raise ValueError('source project root must be an existing nofollow directory') from exc
        # This is the archived/current project_key protocol, not _project_hash
        # (the latter is a distinct activity-state identity). Never reverse keys.
        if engine.project_key(root) != partition:
            raise ValueError('source project partition association mismatch')
        result[partition] = str(root)
    return result


def _completed_handoff(item, draft, handoffs, home, root, *, current=False, operation_inputs=None):
    """Recognize a closed historical recipe, never apply a patch/preimage.

    The append handler accepts an object; current lesson provenance validation
    requires string evidence_id and supported signal. Exact keys and canonical
    ID/role closure are enforced here without applying to a fabricated record.
    """
    accepted = draft['accepted'] if operation_inputs is None else operation_inputs
    unfinalized = operation_inputs is not None
    authority = accepted['authority']
    partition = item['path'].split('/')[0]
    path = partition + '/staging/acceptance/' + accepted['operation_id'] + '.json'
    if path not in handoffs:
        return None, {}, []
    handoff_item, prepared = handoffs[path]
    if current:
        engine._extensions().validate_prepared_binding(engine, root, prepared, home)
        if prepared['project_key'] != partition:
            raise ValueError('current source partition mismatch')
    else:
        _shape(prepared, {'manifest', 'draft_id', 'draft_sha256', 'authority', 'reason'}, 'legacy completed handoff')
    if (prepared['draft_id'] != draft['id'] or prepared['authority'] != authority
            or (prepared['reason'] not in ('useful_new', 'useful_refinement', 'confirmation') if unfinalized
                else prepared['reason'] != draft['review_reason'])
            or not isinstance(prepared['draft_sha256'], str)
            or not re.fullmatch(r'[0-9a-f]{64}', prepared['draft_sha256'])
            or accepted['operation_id'] != 'accept.' + hashlib.sha256(
                (draft['id'] + prepared['draft_sha256']).encode()).hexdigest()[:24]):
        raise ValueError('invalid historical handoff association')
    if unfinalized and (draft['disposition'] != 'pending' or draft['accepted'] is not None
                        or draft['review_reason'] is not None
                        or engine.canonical_record_sha256(draft) != prepared['draft_sha256']):
        raise ValueError('present pending draft is not the prepared producer input')
    manifest = prepared['manifest']
    if (not isinstance(manifest, dict)
            or set(manifest) - {'manifest_schema_version', 'origin', 'changes', 'operation_id', 'expected_store_revision'}
            or type(manifest.get('manifest_schema_version')) is not int
            or manifest['manifest_schema_version'] != 3
            or manifest.get('operation_id') != accepted['operation_id']
            or manifest.get('origin') != 'current_session'
            or not isinstance(manifest.get('changes'), list) or not manifest['changes']
            or (authority == 'project' and len(manifest['changes']) > 2000)):
        raise ValueError('unsupported historical handoff manifest')
    if 'expected_store_revision' in manifest:
        if current:
            guard = engine._extensions().validate_revision_guard(manifest['expected_store_revision'])
            if guard['context_id'] != hashlib.sha256(engine.normalized_project_root(root).encode()).hexdigest():
                raise ValueError('current historical guard source context mismatch')
        elif (not isinstance(manifest['expected_store_revision'], str)
              or not re.fullmatch(r'[0-9a-f]{64}', manifest['expected_store_revision'])):
            raise ValueError('unsupported historical handoff revision')
    results, references = {}, []
    for change in manifest['changes']:
        if not isinstance(change, dict) or set(change) not in ({'path', 'json'}, {'path', 'lesson_patch'}):
            raise ValueError('unsupported historical change')
        path_value = change['path']
        if not isinstance(path_value, str) or not re.fullmatch(
                r'\.session-learning/(lessons|evidence|cases)/[a-z0-9][a-z0-9._-]*\.json', path_value):
            raise ValueError('invalid historical canonical path')
        kind, identifier = CANONICAL[path_value.split('/')[1]], Path(path_value).stem
        if identifier in results:
            raise ValueError('duplicate historical result ID or path')
        results[identifier] = kind
        if 'json' in change:
            record = _normalize(change['json'], kind, authority)
            if (record.get('id') != identifier or record.get('authority', authority) != authority
                    or _record_errors(record, Path(path_value), root, home)):
                raise ValueError('invalid historical canonical payload')
            continue
        if kind != 'lesson':
            raise ValueError('confirmation requires lesson path')
        patch = change['lesson_patch']
        _shape(patch, {'expected_sha256', 'intent', 'operations'}, 'historical confirmation')
        if (not isinstance(patch['expected_sha256'], str)
                or not re.fullmatch(r'[0-9a-f]{64}', patch['expected_sha256'])
                or patch['intent'] != 'confirm'
                or not isinstance(patch['operations'], list) or len(patch['operations']) != 1):
            raise ValueError('unsupported historical confirmation')
        operation = patch['operations'][0]
        _shape(operation, {'op', 'value'}, 'historical confirmation operation')
        if operation['op'] != 'append_provenance':
            raise ValueError('unsupported historical confirmation operation')
        value = operation['value']
        _shape(value, {'evidence_id', 'signal'}, 'historical confirmation provenance')
        if (not isinstance(value['evidence_id'], str) or not engine.ID_PATTERN.fullmatch(value['evidence_id'])
                or not isinstance(value['signal'], str) or value['signal'] not in engine.SIGNALS):
            raise ValueError('invalid historical confirmation provenance')
        if value not in references:
            references.append(value)
    if accepted['resulting_ids'] is not None and sorted(results) != sorted(accepted['resulting_ids']):
        raise ValueError('historical result IDs mismatch')
    protocol = (('current-completed-confirmation-v1' if references else 'current-completed-creation-v1') if current
                else ('legacy-completed-confirmation-v1' if references else 'legacy-completed-acceptance-v1'))
    if unfinalized:
        protocol = ('current' if current else 'legacy') + '-unfinalized-' + ('confirmation' if references else 'creation') + '-v1'
    return ({'path': path, 'sha256': handoff_item['sha256'], 'protocol': protocol,
             'original': prepared}, results, references)


def _current_link(item, draft, handoffs, home, origins, *, operation_inputs=None):
    """Associate completed current metadata with retained canonical endpoints.

    No old record preimage is asserted. Guard revisions are historical protocol
    data, while raw endpoint bytes and directory identities pin today's truth.
    """
    partition = item['path'].split('/')[0]
    if partition not in origins:
        raise ValueError('current completed association requires verified source root')
    root = Path(origins[partition])
    accepted = draft['accepted'] if operation_inputs is None else operation_inputs
    authority, ids = accepted['authority'], accepted['resulting_ids']
    if (authority not in {'local', 'project'} or not ids or len(ids) > 2000
            or len(ids) != len(set(ids))
            or (operation_inputs is None and (draft['disposition'] != 'accepted'
                or draft['review_reason'] not in {'useful_new', 'useful_refinement', 'confirmation'}))
            or not re.fullmatch(r'accept\.[0-9a-f]{24}', accepted['operation_id'])):
        raise ValueError('invalid current accepted metadata')
    origin_ids, staging_ids, canonical_ids = {}, {}, {}
    reads = []

    def read(base, relative, identities):
        if (Path(relative).is_absolute() or '..' in Path(relative).parts
                or not relative or '.' in Path(relative).parts):
            raise ValueError('unconfined current association path')
        observed = {}
        raw = _origin_read(base, relative, identities=observed)
        if any(name in identities and identities[name] != value for name, value in observed.items()):
            raise ValueError('current association directory changed during read')
        identities.update(observed)
        reads.append((base, relative, raw, identities))
        return raw

    _origin_read(root, identities=origin_ids)
    staging_root = home / '.agents/learning/projects' / partition
    raw = read(staging_root, 'staging/drafts/' + draft['id'] + '.json', staging_ids)
    if hashlib.sha256(raw).hexdigest() != item['sha256']:
        raise ValueError('current draft snapshot changed')
    path = partition + '/staging/acceptance/' + accepted['operation_id'] + '.json'
    handoff_item, prepared = handoffs[path]
    raw = read(staging_root, 'staging/acceptance/' + accepted['operation_id'] + '.json', staging_ids)
    if hashlib.sha256(raw).hexdigest() != handoff_item['sha256']:
        raise ValueError('current handoff snapshot changed')
    handoff, kinds, references = _completed_handoff(item, draft, handoffs, home, root, current=True,
                                                  operation_inputs=operation_inputs)
    store = _absolute(engine.store_path(root, authority=authority, home_dir=home))
    domain = {'authority': authority, 'store': str(store), 'canonical_binding': prepared['canonical_binding']}
    if authority == 'local':
        marker = _json(read(store, engine.USER_STORE_MARKER, canonical_ids))
        if marker != engine.USER_STORE_READY or type(marker.get('schema_version')) is not int:
            raise ValueError('invalid retained user readiness')

    receipt_path = 'receipts/' + accepted['operation_id'] + '.json'
    raw = read(store, receipt_path, canonical_ids)
    receipt = _receipt(raw, Path(receipt_path).name)
    if (receipt['resulting_ids'] != ids or receipt['manifest_fingerprint'] != _hash(
            {key: value for key, value in prepared['manifest'].items() if key != 'operation_id'})):
        raise ValueError('current normal receipt mismatch')
    receipt_binding = {'path': receipt_path, 'sha256': hashlib.sha256(raw).hexdigest()}

    def endpoint(kind, identifier):
        matches = []
        for folder, candidate in CANONICAL.items():
            relative = folder + '/' + identifier + '.json'
            try:
                raw = read(store, relative, canonical_ids)
            except FileNotFoundError:
                continue
            record = _normalize(_json(raw), candidate, authority)
            if (candidate != kind or record.get('id') != identifier
                    or record.get('authority', authority) != authority
                    or _record_errors(record, Path(relative), root, home)):
                raise ValueError('invalid retained current endpoint role')
            matches.append(({'canonical_domain': domain, 'type': kind, 'id': identifier,
                             'path': relative, 'sha256': hashlib.sha256(raw).hexdigest()}, record))
        if len(matches) != 1:
            raise ValueError('unresolved current endpoint')
        return matches[0]

    sources = [endpoint(kinds[identifier], identifier)[0] for identifier in ids]
    reference_sources = []
    for reference in references:
        source, record = endpoint('evidence', reference['evidence_id'])
        if record['signal'] != reference['signal']:
            raise ValueError('current reference signal mismatch')
        if source not in reference_sources:
            reference_sources.append(source)
    # Catch mixed snapshots even when a previously-read directory is renamed
    # before the next role is opened. Final reads do not add new source pins.
    for base, relative, raw, identities in reads:
        observed = {}
        if _origin_read(base, relative, identities=observed) != raw or any(
                identities.get(name) != value for name, value in observed.items()):
            raise ValueError('current association snapshot changed')
    final_origin = {}
    _origin_read(root, identities=final_origin)
    if origin_ids != final_origin:
        raise ValueError('current source checkout identity changed')
    return {'link_schema_version': CURRENT_LINK_VERSION,
            'association': 'retained-user-v1' if authority == 'local' else 'retained-project-v1',
            'canonical_domain': domain,
            'canonical_directories': [canonical_ids[name] for name in sorted(canonical_ids)],
            'origin': {'partition': partition, 'root': str(root),
                       'directory_identities': [origin_ids[name] for name in sorted(origin_ids)]},
            'staging_binding': {'root': str(staging_root),
                                'directory_identities': [staging_ids[name] for name in sorted(staging_ids)]},
            'draft': {'partition': partition, 'id': draft['id'], 'path': item['path'],
                      'sha256': item['sha256'], 'original': draft},
            'handoff': handoff,
            'receipt_identity': {'canonical_domain': domain, 'operation_id': receipt['operation_id'],
                                 'manifest_fingerprint': receipt['manifest_fingerprint']},
            'receipt_binding': receipt_binding, 'result_sources': sources, 'reference_sources': reference_sources,
            'review': {'disposition': 'UNREVIEWED', 'reason': '', 'outcomes': None}}


def _project_source(root, partition, kind, identifier, home, identities):
    """Read a typed current endpoint and merge common-root directory pins."""
    folder = next(folder for folder, value in CANONICAL.items() if value == kind)
    path = '.session-learning/' + folder + '/' + identifier + '.json'
    current = {}
    raw = _origin_read(root, path, identities=current)
    record = _normalize(_json(raw), kind, 'project')
    if (record.get('id') != identifier or record.get('authority', 'project') != 'project'
            or _record_errors(record, Path(path), root, home)):
        raise ValueError('invalid surviving project endpoint')
    if any(name in identities and identities[name] != identity for name, identity in current.items()):
        raise ValueError('source origin directory changed during referenced reads')
    identities.update(current)
    return ({**_source(partition, kind, identifier), 'path': path,
             'sha256': hashlib.sha256(raw).hexdigest()}, record)


def _project_link(item, draft, handoffs, home, origins, *, operation_inputs=None):
    partition = item['path'].split('/')[0]
    accepted = draft['accepted'] if operation_inputs is None else operation_inputs
    ids = accepted['resulting_ids']
    if (not ids or len(ids) > 2000 or len(ids) != len(set(ids))
            or (operation_inputs is None and draft['review_reason'] not in ('useful_new', 'useful_refinement', 'confirmation'))
            or not re.fullmatch(r'accept\.[0-9a-f]{24}', accepted['operation_id'])):
        raise ValueError('invalid project accepted metadata')
    root = Path(origins[partition]) if partition in origins else None
    if operation_inputs is not None and root is None:
        raise ValueError('unfinalized project association requires actual receipt domain')
    handoff, result_kinds, references = _completed_handoff(item, draft, handoffs, home, root or home,
                                                         operation_inputs=operation_inputs)
    receipt_identity, receipt_binding, origin = None, None, None
    sources, reference_sources = [], []
    if root is not None:
        identities = {}
        path = '.session-learning/receipts/' + accepted['operation_id'] + '.json'
        raw = _origin_read(root, path, identities=identities)
        receipt = _receipt(raw, Path(path).name)
        if receipt['resulting_ids'] != ids:
            raise ValueError('project historical receipt results mismatch')
        if handoff is not None and _hash({k: v for k, v in handoff['original']['manifest'].items()
                                         if k != 'operation_id'}) != receipt['manifest_fingerprint']:
            raise ValueError('project historical receipt fingerprint mismatch')
        receipt_identity = {'partition': partition, 'operation_id': receipt['operation_id'],
                            'manifest_fingerprint': receipt['manifest_fingerprint']}
        receipt_binding = {'path': path, 'sha256': hashlib.sha256(raw).hexdigest()}
        for identifier in ids:
            matches = []
            for kind in CANONICAL.values():
                try:
                    source, _ = _project_source(root, partition, kind, identifier, home, identities)
                except FileNotFoundError:
                    continue
                matches.append(source)
            if len(matches) != 1 or (identifier in result_kinds and matches[0]['type'] != result_kinds[identifier]):
                raise ValueError('project historical resulting ID unresolved or ambiguous')
            sources.append(matches[0])
        for reference in references:
            source, record = _project_source(root, partition, 'evidence', reference['evidence_id'], home, identities)
            if record['signal'] != reference['signal']:
                raise ValueError('historical confirmation evidence signal mismatch')
            if any(s['id'] == source['id'] and s != source for s in sources):
                raise ValueError('historical endpoint changed during referenced reads')
            if source not in reference_sources:
                reference_sources.append(source)
        origin = {'partition': partition, 'root': str(root),
                  'directory_identities': [identities[name] for name in sorted(identities)]}
    return {'link_schema_version': PROJECT_LINK_VERSION,
            'association': 'retained-project-v1' if root is not None else 'unverified-private-project-v1',
            'draft': {'partition': partition, 'id': draft['id'], 'path': item['path'],
                      'sha256': item['sha256'], 'original': draft},
            'origin': origin, 'receipt_identity': receipt_identity, 'receipt_binding': receipt_binding,
            'result_sources': sources, 'reference_sources': reference_sources, 'handoff': handoff,
            'review': {'disposition': 'UNREVIEWED', 'reason': '', 'outcomes': None}}


def _pin_unfinalized_legacy(link, home):
    """Pin the present legacy input/domain without reconstructing acceptance.

    The full private inventory supplies raw pins, while descriptor reads bind
    their directories and reject a mixed snapshot, including identical copies.
    """
    partition = link['draft']['partition']
    staging = home / '.agents/learning/projects' / partition
    store = Path(link['canonical_domain']['store'])
    staging_ids, canonical_ids, reads = {}, {}, []

    def read(root, path, digest, identities):
        observed = {}
        raw = _origin_read(root, path, identities=observed)
        if hashlib.sha256(raw).hexdigest() != digest or any(
                name in identities and identities[name] != value for name, value in observed.items()):
            raise ValueError('legacy unfinalized source snapshot changed')
        identities.update(observed)
        reads.append((root, path, raw, identities))

    for binding in (link['draft'], link['handoff']):
        read(staging, binding['path'].split('/', 1)[1], binding['sha256'], staging_ids)
    receipt = link['receipt_binding']
    read(store, 'receipts/' + Path(receipt['path']).name, receipt['sha256'], canonical_ids)
    for source in link['result_sources'] + link['reference_sources']:
        folder = next(folder for folder, kind in CANONICAL.items() if kind == source['type'])
        read(store, folder + '/' + source['id'] + '.json', source['sha256'], canonical_ids)
    if link.get('origin'):
        # Existing project endpoint reads happened before these domain reads.
        # Both must describe the same checkout/store directory identities.
        for identity in link['origin']['directory_identities']:
            path = identity['path']
            relative = '.' if path == '.session-learning' else path.removeprefix('.session-learning/')
            if path.startswith('.session-learning') and canonical_ids.get(relative) != {**identity, 'path': relative}:
                raise ValueError('legacy unfinalized origin snapshot changed')
    for root, path, raw, identities in reads:
        observed = {}
        if _origin_read(root, path, identities=observed) != raw or any(
                identities.get(name) != value for name, value in observed.items()):
            raise ValueError('legacy unfinalized snapshot changed during read')
    if link.get('origin'):
        observed = {}
        _origin_read(Path(link['origin']['root']), identities=observed)
        original = {identity['path']: identity for identity in link['origin']['directory_identities']}
        if any(original.get(name) != value for name, value in observed.items()):
            raise ValueError('legacy unfinalized checkout identity changed')
    link['canonical_directories'] = [canonical_ids[name] for name in sorted(canonical_ids)]
    link['staging_binding'] = {'root': str(staging),
                               'directory_identities': [staging_ids[name] for name in sorted(staging_ids)]}


def _historical_links(drafts, handoffs, receipts, records, home, origins):
    """Historical associations only, not current acceptance or replay authority.

    The old completed acceptance leaves its old prepared envelope on disk. Its
    raw revision string is validated as historical data, never passed to a
    current writer, replaced by a current guard, or asserted fresh.
    """
    links, resolved, errors = [], set(), []
    for item, draft in drafts:
        partition = item['path'].split('/')[0]
        accepted = draft['accepted']
        try:
            operation_inputs = None
            if accepted is None:
                # Ordinary pending input is not historical acceptance; staging
                # alone never proves canonical commit.
                candidates = [p for p, (_, value) in handoffs.items()
                              if p.split('/')[0] == partition and isinstance(value, dict)
                              and value.get('draft_id') == draft['id']]
                if not candidates:
                    continue
                revision = engine.canonical_record_sha256(draft)
                operation = 'accept.' + hashlib.sha256((draft['id'] + revision).encode()).hexdigest()[:24]
                path = partition + '/staging/acceptance/' + operation + '.json'
                if candidates != [path]:
                    raise ValueError('unfinalized handoff does not match present producer input')
                prepared = handoffs[path][1]
                current = bool(set(prepared) & {'prepared_schema_version', 'project_key', 'canonical_binding'})
                root = Path(origins[partition]) if partition in origins else home
                if current and partition not in origins:
                    raise ValueError('unfinalized current association requires verified source root')
                operation_inputs = {'operation_id': operation, 'authority': draft['target_authority'], 'resulting_ids': None}
                _, kinds, _ = _completed_handoff(item, draft, handoffs, home, root, current=current,
                                                 operation_inputs=operation_inputs)
                operation_inputs['resulting_ids'] = sorted(kinds)
                accepted = operation_inputs
            path = partition + '/staging/acceptance/' + accepted['operation_id'] + '.json'
            if path in handoffs and isinstance(handoffs[path][1], dict) and set(handoffs[path][1]) & {
                    'prepared_schema_version', 'project_key', 'canonical_binding'}:
                link = _current_link(item, draft, handoffs, home, origins, operation_inputs=operation_inputs)
                links.append(link)
                resolved.add(path)
                continue
            if accepted['authority'] == 'project':
                link = _project_link(item, draft, handoffs, home, origins, operation_inputs=operation_inputs)
                links.append(link)
                if link['handoff'] is not None:
                    resolved.add(link['handoff']['path'])
                continue
            if accepted['authority'] != 'local':
                raise ValueError('accepted draft unknown project origin requires separate reviewed root mapping')
            ids = accepted['resulting_ids']
            if (not ids or len(ids) != len(set(ids))
                    or (operation_inputs is None and draft['review_reason'] not in ('useful_new', 'useful_refinement', 'confirmation'))
                    or not re.fullmatch(r'accept\.[0-9a-f]{24}', accepted['operation_id'])):
                raise ValueError('invalid accepted draft historical metadata')
            matches = [r for r in receipts if r['identity']['partition'] == partition
                       and r['identity']['operation_id'] == accepted['operation_id']]
            if len(matches) != 1 or matches[0]['original']['resulting_ids'] != ids:
                raise ValueError('accepted draft missing partition-qualified historical receipt association')
            receipt = matches[0]
            sources = []
            for identifier in ids:
                results = [r['source'] for r in records
                           if r['source']['partition'] == partition and r['source']['id'] == identifier]
                if len(results) != 1:
                    raise ValueError('accepted draft historical resulting ID unresolved')
                sources.append(results[0])
            handoff, result_kinds, references = _completed_handoff(item, draft, handoffs, home, home,
                                                                 operation_inputs=operation_inputs)
            reference_sources = []
            if any(s['id'] in result_kinds and s['type'] != result_kinds[s['id']] for s in sources):
                raise ValueError('historical result role mismatch')
            for reference in references:
                matches = [r for r in records if r['source']['partition'] == partition
                           and r['source']['type'] == 'evidence' and r['source']['id'] == reference['evidence_id']]
                if len(matches) != 1 or matches[0]['record']['signal'] != reference['signal']:
                    raise ValueError('historical confirmation evidence unresolved or signal mismatch')
                if matches[0]['source'] not in reference_sources:
                    reference_sources.append(matches[0]['source'])
            if handoff is not None:
                if (_hash({k: v for k, v in handoff['original']['manifest'].items() if k != 'operation_id'})
                        != receipt['identity']['manifest_fingerprint']):
                    raise ValueError('accepted draft historical receipt fingerprint mismatch')
                resolved.add(handoff['path'])
            links.append({'link_schema_version': LINK_VERSION,
                          'draft': {'partition': partition, 'id': draft['id'], 'path': item['path'],
                                    'sha256': item['sha256'], 'original': draft},
                          'receipt_identity': receipt['identity'],
                          'receipt_binding': {'path': receipt['path'], 'sha256': receipt['sha256']},
                          'result_sources': sources, 'reference_sources': reference_sources, 'handoff': handoff,
                          'review': {'disposition': 'UNREVIEWED', 'reason': '', 'outcomes': None}})
        except (ValueError, KeyError, TypeError, AttributeError, OSError):
            errors.append('accepted draft historical linkage unresolved; preserve and review origin, metadata, receipt and handoff')
    for path in handoffs:
        if path not in resolved:
            errors.append('unresolved acceptance handoff requires reviewed maintenance')
    verified_links = []
    for link in links:
        draft = link['draft']['original']
        if draft['accepted'] is not None:
            verified_links.append(link)
            continue
        previous = link['link_schema_version']
        link.update(link_schema_version=UNFINALIZED_LINK_VERSION,
                    acceptance_state='committed-unfinalized',
                    input_revision={'protocol': 'producer-json-record-v1',
                                    'sha256': engine.canonical_record_sha256(draft)},
                    family={LINK_VERSION: 'legacy-local-incoming-v1',
                            PROJECT_LINK_VERSION: 'legacy-project-retained-v1',
                            CURRENT_LINK_VERSION: 'current-retained-v1'}[previous])
        if previous != CURRENT_LINK_VERSION:
            partition = link['draft']['partition']
            if previous == LINK_VERSION:
                link['association'] = 'incoming-private-v1'
                store = home / '.agents/learning/projects' / partition
            else:
                store = Path(origins[partition]) / '.session-learning'
            link['canonical_domain'] = {'authority': draft['target_authority'], 'store': str(store),
                                        'canonical_binding': None}
            try:
                _pin_unfinalized_legacy(link, home)
            except (ValueError, KeyError, TypeError, AttributeError, OSError):
                errors.append('unfinalized legacy source snapshot unresolved; preserve and review')
                continue
        verified_links.append(link)
    return verified_links, errors


def build_plan(*, home_dir, project_roots=None, source_project_roots=_OMITTED):
    """Return private JSON data only; never create a directory or output file."""
    return _build_plan(home_dir=home_dir, project_roots=project_roots,
                       source_project_roots=source_project_roots, _tree_reader=_tree)


def _build_plan(*, home_dir, project_roots=None, source_project_roots=_OMITTED, _tree_reader,
                _context_reader=None):
    """One planner; only private active validation binds a verified acquisition."""
    projects = _project_roots({} if project_roots is None else project_roots)
    origins = _source_project_roots({} if source_project_roots is _OMITTED else source_project_roots)
    home = _absolute(home_dir)
    learning = home / '.agents/learning'
    _absolute(learning)
    inventory, blobs, blockers = _tree_reader(learning / 'projects')
    partitions = {item['path'] for item in inventory
                  if PARTITION.fullmatch(item['path']) and item['kind'] == 'directory'}
    if set(origins) - partitions:
        raise ValueError('source project mapping requires an inventoried legacy partition')
    # Unknown sibling layouts cannot be mistaken for an empty installation.
    if learning.exists():
        for child in sorted(learning.iterdir(), key=lambda p: p.name):
            if child.name not in {'projects', 'user'}:
                blockers.append('unknown learning layout')
    destinations = {}
    destinations['user'], _ = _destination(home, learning / 'user', _tree_reader=_tree_reader,
                                              _context_reader=_context_reader)
    for name, root in projects.items():
        destinations[name], _ = _destination(Path(root), Path(root) / '.session-learning',
                                            _tree_reader=_tree_reader, _context_reader=_context_reader)
    if len({d['store'] for d in destinations.values()}) != len(destinations):
        raise ValueError('destination aliases')
    records, receipts, staged_drafts, handoffs = [], [], [], {}
    for item in inventory:
        parts = item['path'].split('/')
        if item['path'] == '.':
            if item['kind'] not in {'directory', 'absent'}:
                blockers.append('invalid source root layout')
            continue
        if not PARTITION.fullmatch(parts[0]):
            blockers.append('unknown partition layout')
            continue
        if len(parts) == 1:
            if item['kind'] != 'directory': blockers.append('invalid partition layout')
            continue
        category = parts[1]
        if category not in {*CANONICAL, 'receipts', '.transactions', 'staging', 'index.md', 'retrieval.json'}:
            blockers.append('unknown partition entry')
            continue
        if category in {'index.md', 'retrieval.json'}:
            if len(parts) != 2 or item['kind'] != 'file': blockers.append('invalid derived entry')
            continue
        if len(parts) == 2:
            if item['kind'] != 'directory': blockers.append('invalid record directory layout')
            continue
        if category == '.transactions':
            blockers.append('pending canonical journal requires reviewed maintenance')
            continue
        if category == 'staging':
            sub = parts[2]
            if sub == 'acceptance':
                if len(parts) == 4 and item['kind'] == 'file' and parts[-1].endswith('.json'):
                    try:
                        handoffs[item['path']] = (item, _json(blobs[item['path']]))
                    except (ValueError, KeyError):
                        blockers.append('invalid acceptance handoff')
                elif len(parts) != 3 or item['kind'] != 'directory':
                    blockers.append('unresolved acceptance handoff requires reviewed maintenance')
            elif sub in {'drafts', 'activity'}:
                if len(parts) == 3:
                    if item['kind'] != 'directory': blockers.append('invalid staging directory')
                elif len(parts) != 4 or item['kind'] != 'file':
                    blockers.append('invalid staging entry')
                elif sub == 'drafts':
                    try:
                        draft = _json(blobs[item['path']])
                        if parts[-1] != draft['id'] + '.json':
                            raise ValueError('invalid staged draft filename')
                        engine._extensions().validate_draft_record(engine, draft, Path(parts[-1]).stem)
                        staged_drafts.append((item, draft))
                    except (ValueError, KeyError, TypeError, AttributeError):
                        blockers.append('invalid staged draft')
            elif sub in {'configuration-owner.json', 'backlog-warning.json'} and len(parts) == 3 and item['kind'] == 'file':
                try: _json(blobs[item['path']])
                except (ValueError, KeyError): blockers.append('invalid staging metadata')
            else:
                blockers.append('unknown staging layout')
            continue
        if len(parts) != 3 or item['kind'] != 'file' or not parts[-1].endswith('.json'):
            blockers.append('invalid canonical file layout')
            continue
        try:
            if category == 'receipts':
                receipt = _receipt(blobs[item['path']], parts[-1])
                receipts.append({'identity': {'partition': parts[0], 'operation_id': receipt['operation_id'],
                                              'manifest_fingerprint': receipt['manifest_fingerprint']},
                                 'path': item['path'], 'sha256': item['sha256'], 'original': receipt,
                                 'review': {'reason': '', 'outcomes': None}})
            else:
                record = _normalize(_json(blobs[item['path']]), CANONICAL[category])
                if _record_errors(record, Path(parts[-1]), home, home):
                    raise ValueError('invalid canonical record')
                if record.get('authority', 'local') != 'local':
                    raise ValueError('legacy authority mismatch')
                source = {**_source(parts[0], CANONICAL[category], record['id']), 'sha256': item['sha256']}
                records.append({'source': source, 'path': item['path'], 'record': record,
                                'references': _references(record, parts[0]),
                                'review': {'disposition': 'UNREVIEWED', 'reason': '', 'targets': []}})
        except (ValueError, KeyError, TypeError, AttributeError):
            blockers.append('invalid canonical record or receipt')
    identities = [_key(r['source']) for r in records]
    if len(identities) != len(set(identities)):
        blockers.append('duplicate source identity')
    for record in records:
        for reference in record['references']:
            if _key(reference['source']) not in identities:
                blockers.append('missing partition-qualified source reference')
    links, link_errors = _historical_links(staged_drafts, handoffs, receipts, records, home, origins)
    # Destination journal policy already exists (including the backend's exact
    # owned-transaction check). Do not erase immutable association pins merely
    # because that destination transaction is presently validating its outputs.
    # A retained source outside all declared destinations has no such ownership.
    destination_stores = {d['store'] for d in destinations.values()}
    for store in sorted({link['canonical_domain']['store'] for link in links
                         if link['link_schema_version'] == CURRENT_LINK_VERSION
                         or (link['link_schema_version'] == UNFINALIZED_LINK_VERSION
                             and link['family'] != 'legacy-local-incoming-v1')} - destination_stores):
        journal, _, journal_errors = _tree_reader(Path(store) / '.transactions')
        if journal_errors or any(entry['path'] != '.' for entry in journal) or journal[0]['kind'] not in {'absent', 'directory'}:
            blockers.append('pending current source journal requires reviewed maintenance')
    blockers.extend(link_errors)
    collisions = []
    operations = {}
    for receipt in receipts:
        operation = receipt['identity']['operation_id']
        operations.setdefault(operation, []).append(receipt['identity'])
    for name, destination in destinations.items():
        receipt_inventory, dest_blobs, receipt_errors = _tree_reader(Path(destination['store']))
        if receipt_inventory != destination['inventory']:
            raise ValueError('destination receipt inventory changed during acquisition')
        blockers.extend(receipt_errors)
        for path, raw in dest_blobs.items():
            if path.startswith('receipts/'):
                try:
                    value = _receipt(raw, Path(path).name)
                    operations.setdefault(value['operation_id'], []).append({'destination': name, **value})
                except (ValueError, TypeError, KeyError):
                    blockers.append('invalid destination receipt')
    collisions = [{'operation_id': op, 'identities': ids} for op, ids in sorted(operations.items()) if len(ids) > 1]
    for destination in destinations.values():
        blockers.extend(destination['blockers'])
        if any(i['path'].startswith('.transactions/') for i in destination['inventory']):
            blockers.append('pending destination journal requires reviewed maintenance')
    return {'plan_schema_version': PLAN_VERSION, 'home': str(home), 'project_roots': projects,
            'source_project_roots': origins,
            'source_inventory': inventory, 'source_revision': _hash(inventory),
            'destinations': destinations, 'records': records, 'receipts': receipts,
            'receipt_collisions': collisions, 'blockers': sorted(set(blockers)),
            'historical_links': links,
            'completion_namespace': COMPLETION_NAMESPACE}


def _shape(value, fields, label):
    if not isinstance(value, dict) or set(value) != fields:
        raise ValueError('invalid ' + label + ' fields')


def _graph_errors(records):
    errors = []
    by_key = {(r['record_type'], r['id']): r for r in records}
    lessons = [r for r in records if r['record_type'] == 'lesson']
    evidence = [r for r in records if r['record_type'] == 'evidence']
    for record in records:
        for ref in _references(record, ''):
            target = by_key.get((ref['source']['type'], ref['source']['id']))
            if target is None:
                errors.append('destination graph closure missing')
        if record['record_type'] == 'lesson':
            for p in record['provenance']:
                target = by_key.get(('evidence', p['evidence_id']))
                if target and p['signal'] != target['signal']:
                    errors.append('provenance signal mismatch')
    for lesson in lessons:
        for identifier in lesson['relationships']['supersedes']:
            target = by_key.get(('lesson', identifier))
            if lesson['status'] != 'active' or (target and target['status'] != 'superseded'):
                errors.append('supersession requires active replacement and superseded target')
    try:
        engine._validate_proposed_state(lessons)
    except ValueError:
        errors.append('invalid destination conflict or supersession graph')
    active_keys = [r['equivalence_key'] for r in lessons if r['status'] == 'active' and r['equivalence_key'] is not None]
    if len(active_keys) != len(set(active_keys)):
        errors.append('equivalence semantic reconciliation required')
    fingerprints = [r['source']['source_fingerprint'] for r in evidence if r['signal'] == 'recovery_pair']
    if len(fingerprints) != len(set(fingerprints)):
        errors.append('recovery fingerprint reconciliation required')
    return errors


def _plan_request(plan, home_dir):
    """Closed planner-v6 envelope; no acquisition, recovery or mutation."""
    if not isinstance(plan, dict) or type(plan.get('plan_schema_version')) is not int or plan['plan_schema_version'] != PLAN_VERSION:
        raise ValueError('unsupported plan version; regenerate and review')
    _shape(plan, TOP_FIELDS, 'plan')
    if plan['home'] != str(_absolute(home_dir)):
        raise ValueError('plan home mismatch')
    _project_roots(plan['project_roots'])


def _fresh_plan(plan, home_dir):
    return build_plan(home_dir=home_dir, project_roots=plan['project_roots'],
                      source_project_roots=plan['source_project_roots'])


def _compare_plan_snapshot(plan, fresh, expected_destinations):
    """Every source pin is immutable; only explicit domain states may differ."""
    for field in TOP_FIELDS - {'records', 'receipts', 'destinations', 'historical_links'}:
        if _hash(plan[field]) != _hash(fresh[field]):
            raise ValueError('source inventory or plan contract changed: ' + field)
    if _hash(expected_destinations) != _hash(fresh['destinations']):
        raise ValueError('destination revision or context changed')


def validate_plan(plan, *, home_dir):
    """Identity validation only; successful review is never authorization."""
    _plan_request(plan, home_dir)
    fresh = _fresh_plan(plan, home_dir)
    _compare_plan_snapshot(plan, fresh, plan['destinations'])
    return _validate_original_review(plan, fresh)


def _validate_original_review(plan, fresh, *, baseline_files=None, baseline_context=None):
    closed_files = engine._ClosedSnapshotFiles({}) if baseline_files is not None else None
    """Keep original source/retained duplicate decisions, before substitution."""
    if not isinstance(plan['records'], list) or len(plan['records']) != len(fresh['records']):
        raise ValueError('incomplete source record inventory')
    errors = list(plan['blockers'])
    mappings, writes, duplicates, retained_sources = {}, {}, [], {}
    for record, original in zip(plan['records'], fresh['records']):
        _shape(record, RECORD_FIELDS, 'record')
        if _hash({k: v for k, v in record.items() if k != 'review'}) != _hash({k: v for k, v in original.items() if k != 'review'}):
            raise ValueError('source record or graph changed')
        review = record['review']
        _shape(review, REVIEW_FIELDS, 'review')
        disposition = review['disposition']
        if not isinstance(disposition, str) or disposition not in {'UNREVIEWED', 'general', 'project', 'hold', 'duplicate', 'defer'}:
            raise ValueError('unknown disposition')
        if not isinstance(review['reason'], str) or not isinstance(review['targets'], list):
            raise ValueError('invalid review reason or targets')
        if disposition == 'UNREVIEWED' or not review['reason'].strip():
            errors.append('explicit reviewed disposition and reason required')
        if disposition in {'UNREVIEWED', 'hold', 'defer'}:
            if review['targets']: raise ValueError('held source cannot publish')
            mappings[_key(record['source'])] = []
            continue
        if not review['targets']:
            errors.append('publication requires explicit target mapping')
        mapped = []
        for target in review['targets']:
            _shape(target, TARGET_FIELDS, 'target')
            destination, identifier, payload = target['destination'], target['id'], target['payload']
            if not isinstance(destination, str) or destination not in plan['destinations'] or not isinstance(identifier, str) or not engine.ID_PATTERN.fullmatch(identifier):
                raise ValueError('invalid named target mapping')
            if type(target['publish_approved']) is not bool or not isinstance(payload, dict):
                raise ValueError('invalid publication approval or payload')
            if disposition == 'general' and destination != 'user':
                errors.append('general requires user destination')
            if destination != 'user' and not target['publish_approved']:
                errors.append('project publication requires explicit approval')
            if disposition == 'project' and destination == 'user':
                errors.append('project requires named project root')
            authority = 'local' if destination == 'user' else 'project'
            path = Path(identifier + '.json')
            try:
                invalid = (payload.get('id') != identifier or payload.get('record_type') != record['source']['type']
                           or (payload.get('authority', authority) != authority)
                           or _record_errors(payload, path, Path(plan['destinations'][destination]['root']),
                                             Path(plan['home']), closed_files=closed_files))
            except (ValueError, KeyError, TypeError, AttributeError):
                invalid = True
            if invalid:
                errors.append('invalid approved canonical payload')
                continue
            if payload.get('record_type') == 'lesson' and destination != 'user':
                pinned_surfaces = {name for name, _ in plan['destinations'][destination]['context_surfaces']}
                if any(isinstance(payload['delivery'].get(field), str)
                       and payload['delivery'][field] not in pinned_surfaces
                       for field in ('path', 'instruction_path', 'enforcement_target')):
                    errors.append('publication requires pinned projection context; separate review needed for new surfaces')
            if payload.get('usage') != record['record'].get('usage'):
                errors.append('usage history must not be silently combined or changed')
            if set(payload) != set(record['record']):
                errors.append('canonical field additions/removals require separate compatibility review')
            mapped.append((destination, identifier, payload))
            key = (destination, record['source']['type'], identifier)
            if disposition == 'duplicate':
                duplicates.append((key, payload, record['record']))
            elif key in writes:
                errors.append('target ID collision requires explicit duplicate or remap')
            else:
                writes[key] = payload
                retained_sources[key] = record['record']
        mappings[_key(record['source'])] = mapped
    # Every graph edge must be preserved under the partition-qualified target map.
    for record in plan['records']:
        for destination, _, payload in mappings.get(_key(record['source']), []):
            expected = []
            for ref in record['references']:
                candidates = [(d, i, p) for d, i, p in mappings.get(_key(ref['source']), []) if d == destination]
                if len(candidates) != 1:
                    errors.append('partition-qualified graph closure requires one target per edge')
                else:
                    expected.append((ref['field'], ref['source']['type'], candidates[0][1]))
            actual = [(r['field'], r['source']['type'], r['source']['id']) for r in _references(payload, '')]
            if actual != expected:
                errors.append('approved payload does not preserve whole graph remapping')
    prospective = {name: {} for name in plan['destinations']}
    for name, destination in plan['destinations'].items():
        if baseline_files is None:
            _, blobs, _ = _tree(Path(destination['store']))
        else:
            blobs = baseline_files[name]  # Explicit empty is closed, never live.
        for path, raw in blobs.items():
            parts = path.split('/')
            if parts[0] not in CANONICAL: continue
            try:
                authority = 'local' if name == 'user' else 'project'
                record = _normalize(_json(raw), CANONICAL[parts[0]], authority)
                if record.get('authority', authority) != authority:
                    raise ValueError('destination authority mismatch')
                if _record_errors(record, Path(parts[-1]), Path(destination['root']),
                                  Path(plan['home']), closed_files=closed_files):
                    raise ValueError('invalid destination')
                prospective[name][(record['record_type'], record['id'])] = record
                retained_sources[(name, record['record_type'], record['id'])] = record
            except (ValueError, KeyError, TypeError, AttributeError):
                errors.append('invalid existing destination canonical record')
    for (name, kind, identifier), payload in writes.items():
        if (kind, identifier) in prospective[name]:
            errors.append('existing destination ID collision requires explicit duplicate')
        else:
            prospective[name][(kind, identifier)] = payload
    for (name, kind, identifier), payload, source_record in duplicates:
        retained = retained_sources.get((name, kind, identifier))
        if retained is not None and _hash(source_record) != _hash(retained):
            errors.append('duplicate has differing normalized content; explicit remap or hold/defer required')
        if prospective[name].get((kind, identifier)) != payload:
            errors.append('duplicate requires exact explicitly retained payload; explicit remap or hold/defer required')
    for name, records in prospective.items():
        ids = [identifier for _, identifier in records]
        if len(ids) != len(set(ids)):
            errors.append('cross-type destination ID collision')
        errors.extend(_graph_errors(list(records.values())))
        if baseline_files is not None and not any(
                target['destination'] == name for row in plan['records'] for target in row['review']['targets']):
            # A zero-target domain is never repaired by the preparer's derived
            # outputs. Validate its actual original graph/projections as-is.
            domain = plan['destinations'][name]
            store, root = Path(domain['store']), Path(domain['root'])
            selected = {store / path: raw for path, raw in baseline_files[name].items()}
            if baseline_context is None:
                raise ValueError('incomplete original context view')
            selected.update({root / path: raw for path, raw in baseline_context[name].items()})
            for path in ('index.md', 'retrieval.json'):
                selected.setdefault(store / path, None)
            grouped = {}
            for folder, kind in CANONICAL.items():
                grouped[kind] = [{**record, '_path': str(store / folder / (identifier + '.json'))}
                                 for (record_kind, identifier), record in records.items() if record_kind == kind]
            preloaded = (grouped['lesson'], [], grouped['evidence'], [], grouped['case'], [])
            issues = engine._validate_store_snapshot(root, store=store,
                authority='local' if name == 'user' else 'project', home_dir=plan['home'],
                _preloaded=preloaded, _closed_files=engine._ClosedSnapshotFiles(selected))
            errors.extend('zero-target baseline graph: ' + issue for issue in issues)
    if not isinstance(plan['receipts'], list) or len(plan['receipts']) != len(fresh['receipts']):
        raise ValueError('incomplete receipt inventory')
    receipt_outcomes = {}
    for receipt, original in zip(plan['receipts'], fresh['receipts']):
        _shape(receipt, set(original), 'receipt provenance')
        if _hash({k: v for k, v in receipt.items() if k != 'review'}) != _hash({k: v for k, v in original.items() if k != 'review'}):
            raise ValueError('immutable source receipt changed')
        review = receipt['review']
        _shape(review, {'reason', 'outcomes'}, 'receipt review')
        expected = []
        for identifier in receipt['original']['resulting_ids']:
            source_records = [r for r in plan['records'] if r['source']['partition'] == receipt['identity']['partition'] and r['source']['id'] == identifier]
            if len(source_records) != 1:
                errors.append('receipt historical result is unresolved')
                continue
            r = source_records[0]
            expected.append({'source': r['source'], 'disposition': r['review']['disposition'],
                             'targets': [{'destination': d, 'id': i} for d, i, _ in mappings.get(_key(r['source']), [])]})
        receipt_outcomes[_hash(receipt['identity'])] = expected
        if not isinstance(review['reason'], str) or not review['reason'].strip() or _hash(review['outcomes']) != _hash(expected):
            errors.append('receipt requires explicit partition-qualified historical outcomes and collision review')
    if not isinstance(plan['historical_links'], list) or len(plan['historical_links']) != len(fresh['historical_links']):
        raise ValueError('incomplete historical link inventory')
    for link, original in zip(plan['historical_links'], fresh['historical_links']):
        _shape(link, set(original), 'historical link')
        if _hash({k: v for k, v in link.items() if k != 'review'}) != _hash({k: v for k, v in original.items() if k != 'review'}):
            raise ValueError('immutable historical link changed')
        review = link['review']
        _shape(review, {'disposition', 'reason', 'outcomes'}, 'historical link review')
        disposition = review['disposition']
        if (original['link_schema_version'] == CURRENT_LINK_VERSION
                or (original['link_schema_version'] == UNFINALIZED_LINK_VERSION
                    and original['family'] in {'current-retained-v1', 'legacy-project-retained-v1'})):
            expected = 'retained-user' if original['association'] == 'retained-user-v1' else 'retained-project'
            if not isinstance(disposition, str) or disposition not in {'UNREVIEWED', expected}:
                raise ValueError('invalid current retained association disposition')
            outcomes = {'association': original['association'], 'result_sources': original['result_sources'],
                        'reference_sources': original['reference_sources'], 'publication': 'none'}
            if (disposition != expected or not isinstance(review['reason'], str) or not review['reason'].strip()
                    or _hash(review['outcomes']) != _hash(outcomes)):
                errors.append('current metadata requires explicit retained-only association review without publication')
            continue
        if original['link_schema_version'] == PROJECT_LINK_VERSION:
            if not isinstance(disposition, str) or disposition not in {'UNREVIEWED', 'retained-project', 'held-private'}:
                raise ValueError('invalid project association disposition')
            expected = 'retained-project' if original['association'] == 'retained-project-v1' else 'held-private'
            outcomes = {'association': original['association'],
                        'result_sources': original['result_sources'],
                        'reference_sources': original['reference_sources'], 'publication': 'none'}
            if (disposition != expected or not isinstance(review['reason'], str) or not review['reason'].strip()
                    or _hash(review['outcomes']) != _hash(outcomes)):
                errors.append('project metadata requires specific private retained/held association review without publication')
            continue
        if not isinstance(disposition, str) or disposition not in {'UNREVIEWED', 'held', 'mapped', 'split'}:
            raise ValueError('invalid historical link disposition')
        receipt = next(r for r in plan['receipts'] if r['identity'] == link['receipt_identity'])
        outcomes = receipt_outcomes[_hash(link['receipt_identity'])]
        if (disposition == 'UNREVIEWED' or not isinstance(review['reason'], str) or not review['reason'].strip()
                or _hash(receipt['review']['outcomes']) != _hash(outcomes)
                or _hash(review['outcomes']) != _hash(outcomes)):
            errors.append('accepted draft requires explicit partition-qualified historical outcomes')
            continue
        counts = [len(o['targets']) for o in outcomes]
        expected = 'held' if not any(counts) else 'split' if any(c > 1 for c in counts) else 'mapped'
        if disposition != expected:
            errors.append('historical link disposition does not match reviewed held/mapped/split outcomes')
    return {'plan_schema_version': PLAN_VERSION, 'complete': not errors,
            'plan_sha256': _hash(plan), 'errors': sorted(set(errors)),
            'authorization': 'not-granted', 'completion_namespace': COMPLETION_NAMESPACE}


# Shared coordinator authority/proof bounds, not public planner-v6 limits.
COORDINATOR_PLAN_MAX_BYTES = 64 * 1024 * 1024
COORDINATOR_MAX_DOMAINS = 256
_TRANSITION_MAX_PLAN_BYTES = COORDINATOR_PLAN_MAX_BYTES
_TRANSITION_MAX_DOMAINS = COORDINATOR_MAX_DOMAINS


class _ValidatedTransition(NamedTuple):
    """Read-only observation, NOT publication permission or human authority.

    Only immutable values leave validation. No sampled postinventory, arbitrary
    fresh snapshot, or mutable review dictionary becomes a reusable capability.
    C3b must revalidate under actual ownership before any publication.
    """
    original_raw: bytes
    approved_plan_file_sha256: str
    domain_order: tuple[str, ...]
    completed: tuple[str, ...]
    authorization: str = 'not-granted'


def _validate_transition(original_raw, approved_plan_file_sha256, transition, *, home_dir):
    """Validate an exact committed prefix from original raw authority/preimages.

    Closed v1 input: {schema_version:1, kind:'committed-prefix-v1',
    completed:[names], baselines:{ALL names: C3a original preimage envelope}}.
    Zero-target completed domains remain exact baseline (verified-no-write).
    Inflight journals, inverse/finalization states and caller poststates are not
    supported. No filesystem effects, source exemptions or snapshot overrides.
    """
    return _validate_transition_world(original_raw, approved_plan_file_sha256,
        transition, home_dir=home_dir, _tree_reader=None, _active_domain=None)


def _validate_transition_world(original_raw, approved_plan_file_sha256, transition, *,
                               home_dir, _tree_reader, _active_domain, _context_reader=None):
    """Shared C2 protocol, original review and exact whole-world comparison."""
    from session_learning_user_store_import import _baseline_bytes, _digest, _prepare_domain
    try:
        _digest(approved_plan_file_sha256)
        if type(original_raw) is not bytes or len(original_raw) > _TRANSITION_MAX_PLAN_BYTES:
            raise ValueError('invalid transition original raw bytes or cap')
        if hashlib.sha256(original_raw).hexdigest() != approved_plan_file_sha256:
            raise ValueError('approved plan-file SHA256 mismatch')
        plan = _json(original_raw)
        _plan_request(plan, home_dir)
        _hash(plan)
        _shape(transition, {'schema_version', 'kind', 'completed', 'baselines'}, 'transition')
        transition = copy.deepcopy(transition)
        if (type(transition['schema_version']) is not int or transition['schema_version'] != 1
                or transition['kind'] != 'committed-prefix-v1'):
            raise ValueError('unsupported transition version or kind')
        destinations = plan['destinations']
        if (not isinstance(destinations, dict) or 'user' not in destinations
                or len(destinations) > _TRANSITION_MAX_DOMAINS):
            raise ValueError('invalid transition domains or cap')
        if set(destinations) != {'user', *plan['project_roots']}:
            raise ValueError('incomplete transition domain inventory')
        order = ('user', *sorted(name for name in destinations if name != 'user'))
        completed = transition['completed']
        if (not isinstance(completed, list) or len(completed) > len(order)
                or any(not isinstance(name, str) for name in completed)
                or tuple(completed) != order[:len(completed)]):
            raise ValueError('transition must be an exact fixed domain prefix')
        baselines = transition['baselines']
        if not isinstance(baselines, dict) or baselines.keys() != destinations.keys():
            raise ValueError('incomplete transition original baselines')
        # Validate every original byte/absence before fresh acquisition. No
        # destination is sampled as a replacement for an omitted preimage view.
        views = {name: _baseline_bytes(plan, name, baselines[name]) for name in order}
        files = {name: view[0] for name, view in views.items()}
        contexts = {name: view[1] for name, view in views.items()}
        fresh = (_fresh_plan(plan, home_dir) if _tree_reader is None else
                 _build_plan(home_dir=home_dir, project_roots=plan['project_roots'],
                     source_project_roots=plan['source_project_roots'], _tree_reader=_tree_reader,
                     _context_reader=_context_reader))
        # Sources and their historical pins always come from fresh real IO.
        # Review uses original retained bytes, never today's newly imported IDs.
        review = _validate_original_review(plan, fresh, baseline_files=files, baseline_context=contexts)
        if not review['complete']:
            raise ValueError('original review incomplete: ' + '; '.join(review['errors']))
        expected = copy.deepcopy(destinations)
        for name in order:
            has_targets = any(target['destination'] == name for row in plan['records']
                              for target in row['review']['targets'])
            if not has_targets:
                continue  # Original graph checked above; no marker or writes.
            prepared = _prepare_domain(plan, approved_plan_file_sha256, name,
                                       baseline=baselines[name])
            if name not in completed and name != _active_domain:
                continue
            domain = expected[name]
            domain['inventory'] = sorted(prepared['inventory'].values(), key=lambda row: row['path'])
            if name == _active_domain:
                # C3a's postinventory models engine cleanup (which removes the
                # empty parent). While active, preserve an ORIGINAL empty parent
                # in the acquisition; it is not an owned directory exception.
                retained_parent = [row for row in destinations[name]['inventory']
                                   if row['path'] == '.transactions']
                domain['inventory'] = sorted(domain['inventory'] + retained_parent,
                                              key=lambda row: row['path'])
            domain['revision'] = _hash(domain['inventory'])
            domain['context_surfaces'] = prepared['context_surfaces']
            domain['context_sha256'] = _hash(domain['context_surfaces'])
        _compare_plan_snapshot(plan, fresh, expected)
        return _ValidatedTransition(original_raw, approved_plan_file_sha256, order, tuple(completed))
    except (KeyError, TypeError, AttributeError, IndexError, UnicodeError, RecursionError) as exc:
        raise ValueError('malformed transition protocol') from exc


class _ValidatedActiveTransition(NamedTuple):
    """Per-call observation only: active is deliberately NOT committed."""
    original_raw: bytes
    approved_plan_file_sha256: str
    domain_order: tuple[str, ...]
    completed: tuple[str, ...]
    active_domain: str
    transaction_id: str
    authorization: str = 'not-granted'


def _validate_active_transition(original_raw, approved_plan_file_sha256, *, home_dir,
                                destination, job_id, authorization_file, action, active_transaction):
    """Observe the original empty prefix with one exact prearmed live domain.

    No caller-provided verified object, postinventory or tree reader is accepted.
    Every acquisition is real; only independently proven own metadata is removed
    before layout classification. The return value grants no writer authority.
    """
    from session_learning_user_store_import import _verify_active_journal
    facts = dict(original_raw=original_raw, approved_plan_file_sha256=approved_plan_file_sha256,
        home_dir=home_dir, destination=destination, job_id=job_id,
        authorization_file=authorization_file, action=action, active_transaction=active_transaction)
    plan, evidence, baselines = _verify_active_journal(**facts)
    return _active_transition_body(original_raw, approved_plan_file_sha256,
        home_dir=home_dir, destination=destination, facts=facts,
        plan=plan, evidence=evidence, baselines=baselines,
        verify=_verify_active_journal, completed=[])


def _validate_prefix_active_transition(original_raw, approved_plan_file_sha256, *,
        home_dir, destination, job_id, authorization_file, action, active_transaction):
    """Fixed P3 acquisition only: USER complete, exact first PROJECT active."""
    from session_learning_user_store_import import _verify_prefix_active_journal
    facts = dict(original_raw=original_raw, approved_plan_file_sha256=approved_plan_file_sha256,
        home_dir=home_dir, destination=destination, job_id=job_id,
        authorization_file=authorization_file, action=action, active_transaction=active_transaction)
    plan, evidence, baselines = _verify_prefix_active_journal(**facts)
    return _active_transition_body(original_raw, approved_plan_file_sha256,
        home_dir=home_dir, destination=destination, facts=facts,
        plan=plan, evidence=evidence, baselines=baselines,
        verify=_verify_prefix_active_journal, completed=['user'])


def _validate_next_store_active_transition(original_raw, approved_plan_file_sha256, *,
        home_dir, destination, job_id, authorization_file, action, active_transaction):
    """Private exact-next acquisition; no caller prefix, reader or world exception."""
    from session_learning_user_store_import import _verify_next_store_active_journal
    from session_learning_user_store_coordinator import _acquire_next_store_preparation
    facts = dict(original_raw=original_raw, approved_plan_file_sha256=approved_plan_file_sha256,
        home_dir=home_dir, destination=destination, job_id=job_id,
        authorization_file=authorization_file, action=action, active_transaction=active_transaction)
    plan, evidence, baselines = _verify_next_store_active_journal(**facts)
    state = _acquire_next_store_preparation(home_dir=home_dir, job_id=job_id)
    if state.selected != destination or state.evidence[destination] != evidence:
        raise ValueError('active next store changed during acquisition')
    return _active_transition_body(original_raw, approved_plan_file_sha256,
        home_dir=home_dir, destination=destination, facts=facts,
        plan=plan, evidence=evidence, baselines=baselines,
        verify=_verify_next_store_active_journal, completed=list(state.completed))


def _validate_store_progress_active_transition(original_raw, approved_plan_file_sha256, *,
        home_dir, destination, job_id, authorization_file, action, active_transaction):
    """Owning-loop sibling; independently acquires the actual mixed prefix."""
    from session_learning_user_store_import import _verify_store_progress_active_journal
    from session_learning_user_store_coordinator import _acquire_store_progress_preparation
    facts = dict(original_raw=original_raw, approved_plan_file_sha256=approved_plan_file_sha256,
        home_dir=home_dir, destination=destination, job_id=job_id,
        authorization_file=authorization_file, action=action, active_transaction=active_transaction)
    plan, evidence, baselines = _verify_store_progress_active_journal(**facts)
    state = _acquire_store_progress_preparation(home_dir=home_dir, job_id=job_id)
    if state.selected != destination or state.evidence[destination] != evidence:
        raise ValueError('active store progress changed during acquisition')
    return _active_transition_body(original_raw, approved_plan_file_sha256,
        home_dir=home_dir, destination=destination, facts=facts,
        plan=plan, evidence=evidence, baselines=baselines,
        verify=_verify_store_progress_active_journal, completed=list(state.completed))


def _active_transition_body(original_raw, approved_plan_file_sha256, *, home_dir,
        destination, facts, plan, evidence, baselines, verify, completed):
    """Same positive own-journal acquisition at EVERY planner query site."""
    store = Path(plan['destinations'][destination]['store'])
    parent = store / '.transactions'
    prefix = '.transactions/' + evidence['transaction_id']
    original_parent = any(row['path'] == '.transactions'
                          for row in plan['destinations'][destination]['inventory'])

    def verified_tree(root):
        inventory, blobs, errors = _tree(root)
        if root not in (store, parent):
            return inventory, blobs, errors
        # A tuple returned by a previous call is not permission to hide anything.
        current = verify(**facts)
        if current != (plan, evidence, baselines):
            raise ValueError('active evidence changed between acquisitions')
        if root == parent:
            # The exact parent contains only the proven own ID, freshly checked.
            inventory = [row for row in inventory if row['path'] == '.']
            if not original_parent:
                inventory = [dict(path='.', kind='absent')]
            blobs = {}
        else:
            def retained(name):
                return not (name == prefix or name.startswith(prefix + '/')
                            or (name == '.transactions' and not original_parent))
            inventory = [row for row in inventory if retained(row['path'])]
            blobs = {name: raw for name, raw in blobs.items() if retained(name)}
            # Active/post acquisition keeps every real required output parent.
            # Only exact own transaction metadata is excludable, NEVER owned
            # canonical directories (which may now contain approved payloads).
            for row in evidence['owned_directories']:
                path = Path(row['path'])
                if path.is_relative_to(store):
                    name = '.' if path == store else path.relative_to(store).as_posix()
                    if dict(path=name, kind='directory') not in inventory:
                        raise ValueError('owned output parent missing from active acquisition')
        return inventory, blobs, errors  # Never discard a real acquisition error.

    transition = dict(schema_version=1, kind='committed-prefix-v1', completed=completed, baselines=baselines)
    validated = _validate_transition_world(original_raw, approved_plan_file_sha256, transition,
        home_dir=home_dir, _tree_reader=verified_tree, _active_domain=destination)
    verify(**facts)  # Close the fresh whole-world observation.
    return _ValidatedActiveTransition(original_raw, approved_plan_file_sha256,
        validated.domain_order, validated.completed, destination, evidence['transaction_id'])


def import_domain(*, plan_file, approved_plan_file_sha256, home_dir, destination,
                  expected_domain_revision=None):
    """Narrow Python backend; no CLI, readiness or multi-domain authorization."""
    from session_learning_user_store_import import import_domain as backend
    return backend(plan_file=plan_file, approved_plan_file_sha256=approved_plan_file_sha256,
                   home_dir=home_dir, destination=destination,
                   expected_domain_revision=expected_domain_revision)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--home', required=True, help='Explicit private home to inventory; never inferred')
    parser.add_argument('--project', action='append', default=[], metavar='NAME=ROOT', help='Explicit named publication root')
    parser.add_argument('--source-project', action='append', default=[], metavar='PARTITION=ROOT',
                        help='Private existing legacy source checkout; not a publication destination or approval')
    commands = parser.add_subparsers(dest='command', required=True)
    build = commands.add_parser('plan', help='Read-only legacy inventory; default UNREVIEWED')
    build.add_argument('--private-json', action='store_true', help='Explicitly emit private plan payload to stdout')
    validate = commands.add_parser('validate', help='Recheck exact inventory, mappings and graph without applying')
    validate.add_argument('plan_file', help='Private reviewed JSON plan')
    args = parser.parse_args(argv)
    try:
        if args.command == 'plan':
            if not args.private_json:
                raise ValueError('private JSON output requires --private-json; no output file is created')
            projects = {}
            for item in args.project:
                name, root = item.split('=', 1)
                if name in projects: raise ValueError('duplicate project mapping')
                projects[name] = root
            origins = {}
            for item in args.source_project:
                partition, root = item.split('=', 1)
                if partition in origins: raise ValueError('duplicate source project mapping')
                origins[partition] = root
            result = build_plan(home_dir=args.home, project_roots=projects, source_project_roots=origins)
        else:
            if args.project or args.source_project: raise ValueError('validate uses mappings pinned in the plan')
            raw = _read(_absolute(args.plan_file))
            plan = _json(raw)
            result = validate_plan(plan, home_dir=args.home)
            result['plan_file_sha256'] = hashlib.sha256(raw).hexdigest()
        print(json.dumps(result, sort_keys=True, indent=2, allow_nan=False))
        return 0 if args.command == 'plan' or result['complete'] else 2
    except (ValueError, OSError, TypeError, KeyError) as exc:
        # Never echo private paths, record text, or exception payloads.
        if isinstance(exc, ValueError) and str(exc) == 'unsupported plan version; regenerate and review':
            print('Migration plan refused: unsupported plan version; regenerate and review privately.', file=sys.stderr)
        else:
            print('Migration plan refused: malformed input, changed state, or unreadable layout; preserve and review privately.', file=sys.stderr)
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
