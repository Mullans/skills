"""Private qualified historical display, never acceptance/publication authority.

Construction returns immutable bytes, not permission to write them. The owner must
independently validate the reviewed plan/world and publish under its own protocol.
Only explicit draft/status callers use lookup; retrieval/hooks must not call here.
No initialization, locking, recovery, scanning, or writes occur in this module.
"""
from collections import namedtuple
from datetime import datetime
import hashlib
import json
import math
import os
from pathlib import Path
import re
import stat

POINTER_BYTES = 4096
CONTEXTS_BYTES = 1048576
INDEX_BYTES = 4194304
ENTRY_BYTES = 1048576
DRAFT_BYTES = 8192
SOURCE_BYTES = 1048576
MAX_CONTEXTS = 1024
MAX_ENTRIES = 4096
PLAN_BYTES = 64 * 1024 * 1024
MAX_FILES = 100000
DIGEST = re.compile(r'[0-9a-f]{64}')
PARTITION = re.compile(r'[0-9a-f]{16}')
DRAFT = re.compile(r'draft\.[a-z0-9._-]{1,94}')
OPERATION = re.compile(r'accept\.[0-9a-f]{24}')
ENTRY_FIELDS = set('schema_version kind job_id approved_plan_file_sha256 generation context draft handoff qualified_receipt_identity receipt_binding link_schema_version family association verification producer_input source_result_bindings source_reference_bindings reviewed_outcomes target_domain_import_ids historical_status effective_terminal'.split())
Generation = namedtuple('Generation', 'generation contexts_sha256 files')


def _sha(raw):
    return hashlib.sha256(raw).hexdigest()


def _json_bytes(value):
    return (json.dumps(value, sort_keys=True, indent=2, ensure_ascii=True, allow_nan=False) + '\n').encode()


def _hash(value):
    return _sha(json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=True, allow_nan=False).encode())


_ENGINE = None


def _runtime_engine():
    global _ENGINE
    if _ENGINE is None:
        import importlib.util
        spec = importlib.util.spec_from_file_location('_effective_history_engine',
            Path(__file__).with_name('session_learning.py'))
        if spec is None or spec.loader is None: raise ValueError('history validator unavailable')
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        _ENGINE = module
    return _ENGINE


def _producer_sha(value):
    # Use the actual producer, not the planner's sorted compact JSON hash.
    return _runtime_engine().canonical_record_sha256(value)


def _validate_draft(value, identifier):
    engine = _runtime_engine()
    engine._extensions().validate_draft_record(engine, value, identifier)


def _shape(value, fields):
    if type(value) is not dict or set(value) != set(fields):
        raise ValueError('invalid closed history shape')


def _digest(value):
    if type(value) is not str or not DIGEST.fullmatch(value):
        raise ValueError('invalid history digest')
    return value


def _identifier(value, pattern):
    if type(value) is not str or not pattern.fullmatch(value):
        raise ValueError('invalid qualified history identity')
    return value


def _relative(value):
    if type(value) is not str or not value or len(value) > 4096:
        raise ValueError('invalid history relative path')
    path = Path(value)
    if path.is_absolute() or path.as_posix() != value or any(p in {'.', '..'} for p in value.split('/')):
        raise ValueError('unconfined history relative path')
    return value


def _absolute(value):
    if type(value) is not str or not value or len(value) > 4096 or os.path.abspath(value) != value:
        raise ValueError('explicit normalized history root required')
    return Path(value)


def _identity(value):
    _shape(value, {'partition', 'origin_root'})
    _identifier(value['partition'], PARTITION)
    if value['origin_root'] is not None:
        _absolute(value['origin_root'])
    return _hash([value['partition'], value['origin_root']])


def _closed(raw, cap):
    if type(raw) is not bytes or len(raw) > cap:
        raise ValueError('history byte cap exceeded')
    def pairs(items):
        result = {}
        for key, value in items:
            if key in result:
                raise ValueError('duplicate history key')
            result[key] = value
        return result
    def bad(_):
        raise ValueError('nonfinite history value')
    try:
        value = json.loads(raw, object_pairs_hook=pairs, parse_constant=bad)
        nodes = 0
        def visit(item, depth=0):
            nonlocal nodes
            nodes += 1
            if nodes > MAX_FILES or depth > 64:
                raise ValueError('history structural cap exceeded')
            if type(item) is float and not math.isfinite(item):
                raise ValueError('nonfinite history value')
            if isinstance(item, dict):
                for child in item.values(): visit(child, depth + 1)
            elif isinstance(item, list):
                for child in item: visit(child, depth + 1)
        visit(value)
        return value
    except (UnicodeError, json.JSONDecodeError, RecursionError) as exc:
        raise ValueError('invalid history JSON') from exc


def _version(value):
    if type(value['schema_version']) is not int or value['schema_version'] != 1:
        raise ValueError('unsupported history version')


def _read(path, cap):
    """Read cap+1 through nofollow descriptors; no directory enumeration."""
    path = Path(path)
    if not path.is_absolute():
        raise ValueError('absolute read required')
    flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
    fd = os.open(path.anchor, flags)
    try:
        for component in path.parts[1:-1]:
            child = os.open(component, flags, dir_fd=fd)
            os.close(fd); fd = child
        child = os.open(path.name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=fd)
        with os.fdopen(child, 'rb') as stream:
            info = os.fstat(stream.fileno())
            if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or not info.st_mode & 0o444:
                raise ValueError('invalid history/source file')
            raw = stream.read(cap + 1)
            if len(raw) > cap:
                raise ValueError('history/source byte cap exceeded')
            return raw
    finally:
        os.close(fd)


def _pinned_read(path, cap, digest):
    raw = _read(path, cap)
    if _sha(raw) != _digest(digest):
        raise ValueError('history raw digest mismatch')
    return raw


def _pins(value, *, check=False):
    if type(value) is not list or len(value) > MAX_ENTRIES:
        raise ValueError('invalid history directory bindings')
    seen = set()
    for binding in value:
        _shape(binding, {'root', 'directory_identities'})
        root = _absolute(binding['root'])
        identities = binding['directory_identities']
        if type(identities) is not list or len(identities) > MAX_ENTRIES:
            raise ValueError('invalid history directory identities')
        for pin in identities:
            _shape(pin, {'path', 'device', 'inode'})
            relative = pin['path']
            if relative != '.': _relative(relative)
            key = (str(root), relative)
            if key in seen or any(type(pin[k]) is not int or pin[k] < 0 for k in ('device', 'inode')):
                raise ValueError('invalid or duplicate history directory pin')
            seen.add(key)
            if check:
                path = root if relative == '.' else root / relative
                fd = os.open(path.anchor, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
                try:
                    for component in path.parts[1:]:
                        child = os.open(component, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=fd)
                        os.close(fd); fd = child
                    info = os.fstat(fd)
                    if (info.st_dev, info.st_ino) != (pin['device'], pin['inode']):
                        raise ValueError('history source directory changed')
                finally:
                    os.close(fd)


def _binding(value, draft=False):
    _shape(value, {'id', 'relative_path', 'raw_sha256', 'blob_sha256'} if draft else
                  {'relative_path', 'raw_sha256', 'blob_sha256'})
    if draft: _identifier(value['id'], DRAFT)
    _relative(value['relative_path'])
    if _digest(value['raw_sha256']) != _digest(value['blob_sha256']):
        raise ValueError('history original blob mismatch')


def _receipt_identity(value, partition):
    if value is None: return None
    if type(value) is not dict: raise ValueError('invalid receipt identity')
    qualifier = 'canonical_domain' if 'canonical_domain' in value else 'partition'
    _shape(value, {qualifier, 'operation_id', 'manifest_fingerprint'})
    _identifier(value['operation_id'], OPERATION); _digest(value['manifest_fingerprint'])
    if qualifier == 'partition':
        if value['partition'] != partition: raise ValueError('wrong receipt partition')
    else:
        domain = value['canonical_domain']
        _shape(domain, {'authority', 'store', 'canonical_binding'})
        if domain['authority'] not in ('local', 'project'): raise ValueError('wrong receipt authority')
        _absolute(domain['store']); _digest(domain['canonical_binding'])
        expected = _hash({'authority': domain['authority'], 'canonical': os.path.normcase(os.path.realpath(domain['store']))})
        if domain['canonical_binding'] != expected:
            raise ValueError('wrong canonical receipt domain')
    return value['operation_id']


def _entry(value, generation, identity, entry_id):
    _shape(value, ENTRY_FIELDS); _version(value)
    for field in ('job_id', 'approved_plan_file_sha256', 'generation'): _digest(value[field])
    if value['kind'] != 'qualified-effective-terminal-v1' or value['generation'] != generation or value['effective_terminal'] is not True:
        raise ValueError('invalid effective terminal claim')
    ctx = value['context']; _shape(ctx, {'partition', 'origin_root', 'origin_directory_bindings'})
    if {k: ctx[k] for k in identity} != identity: raise ValueError('wrong history context')
    _pins(ctx['origin_directory_bindings'])
    _binding(value['draft'], True)
    if value['draft']['relative_path'] != identity['partition'] + '/staging/drafts/' + value['draft']['id'] + '.json':
        raise ValueError('wrong history draft path')
    op = _receipt_identity(value['qualified_receipt_identity'], identity['partition'])
    if entry_id != _hash([_identity(identity), value['draft']['id'], op]):
        raise ValueError('wrong history entry identity')
    version = value['link_schema_version']
    if type(version) is not int or version not in (2, 3, 4, 5): raise ValueError('unsupported historical link')
    families = {2: 'legacy-local-incoming-v1', 3: 'legacy-project-retained-v1', 4: 'current-retained-v1'}
    if value['family'] not in (families.values() if version == 5 else (families[version],)):
        raise ValueError('wrong history family')
    association = value['association']
    allowed = {'legacy-local-incoming-v1': ('incoming-private-v1',),
               'legacy-project-retained-v1': ('retained-project-v1', 'unverified-private-project-v1'),
               'current-retained-v1': ('retained-user-v1', 'retained-project-v1')}
    if association not in allowed[value['family']]: raise ValueError('wrong history association')
    verified = association != 'unverified-private-project-v1'
    receipt_identity = value['qualified_receipt_identity']
    if receipt_identity is not None and ('canonical_domain' in receipt_identity) != (value['family'] == 'current-retained-v1'):
        raise ValueError('wrong historical receipt qualifier')
    if value['verification'] != ('verified' if verified else 'unverified'):
        raise ValueError('wrong history verification')
    if not verified and (op is not None or value['receipt_binding'] is not None or value['producer_input'] is not None
                         or ctx['origin_root'] is not None or value['source_result_bindings'] or value['source_reference_bindings']):
        raise ValueError('unproven private history claim')
    if verified and (op is None or value['receipt_binding'] is None): raise ValueError('missing qualified receipt')
    if value['handoff'] is not None:
        _binding(value['handoff'])
        expected_op = op
        if expected_op is None:
            expected_op = Path(value['handoff']['relative_path']).stem
            _identifier(expected_op, OPERATION)
        if value['handoff']['relative_path'] != identity['partition'] + '/staging/acceptance/' + expected_op + '.json':
            raise ValueError('wrong history handoff path')
    if value['receipt_binding'] is not None:
        receipt = value['receipt_binding']; _shape(receipt, {'path', 'sha256', 'blob_sha256'})
        _relative(receipt['path'])
        if _digest(receipt['sha256']) != _digest(receipt['blob_sha256']): raise ValueError('receipt blob mismatch')
        if Path(receipt['path']).name != op + '.json': raise ValueError('wrong receipt path')
    producer = value['producer_input']
    if version == 5:
        _shape(producer, {'draft_sha256', 'operation_id', 'manifest_fingerprint'})
        _digest(producer['draft_sha256'])
        if producer['operation_id'] != op or producer['manifest_fingerprint'] != value['qualified_receipt_identity']['manifest_fingerprint']:
            raise ValueError('wrong producer operation')
        expected = 'accept.' + _sha((value['draft']['id'] + producer['draft_sha256']).encode())[:24]
        if expected != op: raise ValueError('wrong producer revision identity')
    elif producer is not None: raise ValueError('unproven accepted producer input')
    expected_status = 'historical-committed-unfinalized' if version == 5 else 'historical-accepted'
    if value['historical_status'] != expected_status: raise ValueError('wrong historical status')
    for field in ('source_result_bindings', 'source_reference_bindings'):
        sources = value[field]
        if type(sources) is not list or len(sources) > MAX_ENTRIES or len({_hash(s) for s in sources}) != len(sources):
            raise ValueError('invalid history source bindings')
        if len({source['id'] for source in sources}) != len(sources): raise ValueError('ambiguous historical source IDs')
        for source in sources:
            qualifier = 'canonical_domain' if 'canonical_domain' in source else 'partition'
            if (qualifier == 'canonical_domain') != (value['family'] == 'current-retained-v1'):
                raise ValueError('wrong historical source qualifier')
            fields = {qualifier, 'type', 'id', 'sha256'}
            if value['family'] != 'legacy-local-incoming-v1': fields.add('path')
            _shape(source, fields)
            if 'path' in source: _relative(source['path'])
            _digest(source['sha256'])
            if type(source['id']) is not str or not re.fullmatch(r'[a-z0-9][a-z0-9._-]{0,127}', source['id']) or source['type'] not in ('lesson', 'evidence', 'case'):
                raise ValueError('invalid historical endpoint')
            if 'path' in source:
                folder = {'lesson': 'lessons', 'evidence': 'evidence', 'case': 'cases'}[source['type']]
                prefix = '' if value['family'] == 'current-retained-v1' else '.session-learning/'
                if source['path'] != prefix + folder + '/' + source['id'] + '.json': raise ValueError('wrong historical endpoint path')
            if qualifier == 'partition' and source['partition'] != identity['partition']: raise ValueError('wrong source partition')
            if qualifier == 'canonical_domain' and source['canonical_domain'] != value['qualified_receipt_identity'].get('canonical_domain'):
                raise ValueError('wrong source canonical domain')
    outcomes = value['reviewed_outcomes']
    _shape(outcomes, {'disposition', 'reason', 'outcomes'})
    disposition = outcomes['disposition']
    if type(disposition) is not str or not isinstance(outcomes['reason'], str) or not outcomes['reason'].strip():
        raise ValueError('missing historical review')
    if association == 'incoming-private-v1':
        if type(outcomes['outcomes']) is not list: raise ValueError('invalid incoming outcomes')
        counts, reviewed_sources = [], set()
        for item in outcomes['outcomes']:
            _shape(item, {'source', 'disposition', 'targets'})
            if item['source'] not in value['source_result_bindings'] or type(item['targets']) is not list:
                raise ValueError('wrong incoming outcome source')
            source_key = _hash(item['source'])
            if source_key in reviewed_sources or item['disposition'] not in ('general', 'project', 'hold', 'duplicate', 'defer'):
                raise ValueError('ambiguous or invalid incoming review')
            reviewed_sources.add(source_key)
            if len({_hash(target) for target in item['targets']}) != len(item['targets']): raise ValueError('duplicate incoming target')
            if item['disposition'] in ('hold', 'defer') and item['targets']: raise ValueError('held incoming target')
            counts.append(len(item['targets']))
            for target in item['targets']:
                _shape(target, {'destination', 'id'})
                if type(target['destination']) is not str or type(target['id']) is not str: raise ValueError('invalid target identity')
        if len(counts) != len(value['source_result_bindings']) or disposition != ('held' if not any(counts) else 'split' if any(n > 1 for n in counts) else 'mapped'):
            raise ValueError('wrong incoming outcome disposition')
    else:
        expected = 'held-private' if not verified else 'retained-user' if association == 'retained-user-v1' else 'retained-project'
        expected_outcomes = {'association': association, 'result_sources': value['source_result_bindings'],
                             'reference_sources': value['source_reference_bindings'], 'publication': 'none'}
        if disposition != expected or outcomes['outcomes'] != expected_outcomes: raise ValueError('wrong retained outcomes')
    imports = value['target_domain_import_ids']
    if type(imports) is not dict or len(imports) > 256: raise ValueError('invalid target import identities')
    expected_targets = {t['destination'] for o in outcomes['outcomes'] for t in o['targets']} if association == 'incoming-private-v1' else set()
    if set(imports) != expected_targets: raise ValueError('wrong target import closure')
    for domain, import_id in imports.items():
        if import_id != _hash(['session-learning-import-completion-v1', value['approved_plan_file_sha256'], domain]):
            raise ValueError('wrong target import identity')
    return op


def _manifest(value, generation):
    _shape(value, {'schema_version', 'generation', 'complete', 'contexts'}); _version(value)
    if value['generation'] != generation or value['complete'] is not True: raise ValueError('incomplete history manifest')
    contexts = value['contexts']
    if type(contexts) is not dict or len(contexts) > MAX_CONTEXTS: raise ValueError('history context count cap')
    for key, item in contexts.items():
        _digest(key); _shape(item, {'identity', 'index_sha256'}); _digest(item['index_sha256'])
        if _identity(item['identity']) != key: raise ValueError('wrong history context key')


def _index(value, generation, identity):
    _shape(value, {'schema_version', 'generation', 'context_id', 'identity', 'complete', 'entries', 'by_draft', 'by_operation'}); _version(value)
    if value['generation'] != generation or value['identity'] != identity or value['context_id'] != _identity(identity) or value['complete'] is not True:
        raise ValueError('wrong or incomplete history index')
    for field in ('entries', 'by_draft', 'by_operation'):
        if type(value[field]) is not dict or len(value[field]) > MAX_ENTRIES: raise ValueError('history map count cap')
    for key, item in value['entries'].items():
        _digest(key); _shape(item, {'entry_sha256'}); _digest(item['entry_sha256'])
    for field, pattern in (('by_draft', DRAFT), ('by_operation', OPERATION)):
        refs = value[field]
        for key, ref in refs.items():
            _identifier(key, pattern); _digest(ref)
            if ref not in value['entries']: raise ValueError('history map reference not closed')
        if len(set(refs.values())) != len(refs): raise ValueError('ambiguous history lookup map')
    if set(value['by_draft'].values()) != set(value['entries']) or not set(value['by_operation'].values()) <= set(value['entries']):
        raise ValueError('incomplete history map closure')
    # Every index entry has exactly one draft and at most one operation. Prove
    # its key recipe without loading any entry, including null-operation holds.
    reverse = {v: k for k, v in value['by_operation'].items()}
    for draft, ref in value['by_draft'].items():
        if ref != _hash([value['context_id'], draft, reverse.get(ref)]):
            raise ValueError('wrong history map identity')


def _capture_directories(root, relatives):
    """Observe only declared selected source ancestors, without enumeration."""
    pins = {}
    for relative in relatives:
        parts = [] if relative == '.' else Path(_relative(relative)).parts
        path = _absolute(str(root))
        fd = os.open(path.anchor, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        try:
            for part in path.parts[1:]:
                child = os.open(part, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=fd)
                os.close(fd); fd = child
            info = os.fstat(fd)
            pins['.'] = {'path': '.', 'device': info.st_dev, 'inode': info.st_ino}
            for n, part in enumerate(parts):
                child = os.open(part, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=fd)
                os.close(fd); fd = child
                info = os.fstat(fd); name = Path(*parts[:n + 1]).as_posix()
                pins[name] = {'path': name, 'device': info.st_dev, 'inode': info.st_ino}
        finally:
            os.close(fd)
    return {'root': str(root), 'directory_identities': [pins[name] for name in sorted(pins)]}


def _merge_pins(bindings):
    merged = {}
    for binding in bindings:
        root = binding['root']; target = merged.setdefault(root, {})
        for identity in binding['directory_identities']:
            path = identity['path']
            if path in target and target[path] != identity: raise ValueError('conflicting history source directory pins')
            target[path] = identity
    return [{'root': root, 'directory_identities': [pins[name] for name in sorted(pins)]}
            for root, pins in sorted(merged.items())]


def preflight_file_union(*filemaps):
    """Representation-only union for a future publisher, never disk adoption.

    The controller must supply its exact owned existing files and independently
    prove physical layout/authority. Equal bytes do not prove ownership. Returns
    immutable filenames/bytes and refuses conflicting bytes, node/depth/fanout
    excess BEFORE the controller attempts any staging/publication writes.
    """
    result, children, nodes = {}, {}, set()
    for filemap in filemaps:
        items = filemap.items() if isinstance(filemap, dict) else filemap
        for name, raw in items:
            _relative(name)
            if type(raw) is not bytes or len(raw) > PLAN_BYTES: raise ValueError('invalid history file bytes')
            if name in result and result[name] != raw: raise ValueError('conflicting immutable history file')
            result[name] = raw
            parts = Path(name).parts
            if len(parts) > 64: raise ValueError('history path depth cap')
            for n in range(len(parts)):
                nodes.add(parts[:n + 1])
                names = children.setdefault(parts[:n], set())
                names.add(parts[n])
                if len(names) > MAX_ENTRIES: raise ValueError('history fanout cap')
            if len(nodes) > MAX_FILES: raise ValueError('history node cap')
    if any(Path(name).parts in children for name in result): raise ValueError('history file/directory collision')
    return tuple(sorted(result.items()))


def derive_generation(plan, *, home, job_id, approved_plan_file_sha256, predecessor_pointer_sha256=None):
    """Derive immutable prospective files, including original job blobs.

    Requires the approved ORIGINAL planner data; does not grant authority, assert
    that stores completed, or validate a later controller world. Source reads are
    selected raw evidence only. Step-C must enforce owner/world/predecessor pins.
    `files` is a tuple of (private-base-relative filename, exact bytes), not IO.
    """
    _digest(job_id); _digest(approved_plan_file_sha256)
    if predecessor_pointer_sha256 is not None: _digest(predecessor_pointer_sha256)
    home = _absolute(str(home))
    if len(_json_bytes(plan)) > PLAN_BYTES: raise ValueError('history original plan cap')
    if job_id != _hash(['session-learning-coordinator-v1', approved_plan_file_sha256, str(home)]):
        raise ValueError('wrong history job identity')
    generation = _hash(['effective-history-generation-v1', job_id, predecessor_pointer_sha256])
    files, contexts, indexes = {}, {}, {}
    def add(name, raw, cap):
        if len(raw) > cap: raise ValueError('history output byte cap')
        if name in files and files[name] != raw: raise ValueError('conflicting immutable history file')
        files[name] = raw
        if len(files) > MAX_FILES: raise ValueError('history file count cap')
    for link in plan['historical_links']:
        draft = link['draft']; partition = draft['partition']; origin = link.get('origin')
        identity = {'partition': partition, 'origin_root': origin['root'] if origin else plan['source_project_roots'].get(partition)}
        cid = _identity(identity)
        pins = []
        if origin: pins.append({'root': origin['root'], 'directory_identities': origin['directory_identities']})
        if link.get('staging_binding'): pins.append(link['staging_binding'])
        staging_root = home / '.agents/learning/projects' / partition
        selected_parents = ['staging/drafts']
        if link.get('handoff'): selected_parents.append('staging/acceptance')
        if link.get('receipt_binding') and not link.get('origin') and not link.get('canonical_domain'):
            selected_parents.append('receipts')
        pins.append(_capture_directories(staging_root, selected_parents))
        if identity['origin_root'] is not None and origin is None:
            pins.append(_capture_directories(identity['origin_root'], ['.']))
        if link.get('canonical_domain'):
            pins.append({'root': link['canonical_domain']['store'],
                         'directory_identities': [pin for pin in link['canonical_directories']
                                                  if pin['path'] in ('.', 'receipts')]})
        pins = _merge_pins(pins)
        _pins(pins, check=True)
        def blob(binding, kind):
            if binding is None: return None
            path = _relative(binding['path'])
            if kind == 'receipt' and 'canonical_domain' in link['receipt_identity']:
                source = Path(link['receipt_identity']['canonical_domain']['store']) / path
            elif kind == 'receipt' and path.startswith('.session-learning/'):
                if identity['origin_root'] is None: raise ValueError('unproven receipt origin')
                source = Path(identity['origin_root']) / path
            else:
                source = home / '.agents/learning/projects' / path
            raw = _pinned_read(source, DRAFT_BYTES if kind == 'draft' else SOURCE_BYTES, binding['sha256'])
            digest = _sha(raw)
            if kind == 'draft':
                parsed = _closed(raw, DRAFT_BYTES)
                _validate_draft(parsed, draft['id'])
                if parsed != draft['original']: raise ValueError('wrong approved original draft')
                if link['link_schema_version'] == 5 and _producer_sha(parsed) != link['input_revision']['sha256']:
                    raise ValueError('wrong approved producer revision')
            add('jobs/' + job_id + '/blobs/' + digest, raw, DRAFT_BYTES if kind == 'draft' else SOURCE_BYTES)
            if kind == 'receipt': return {'path': path, 'sha256': digest, 'blob_sha256': digest}
            result = {'relative_path': path, 'raw_sha256': digest, 'blob_sha256': digest}
            if kind == 'draft': result = {'id': draft['id'], **result}
            return result
        receipt_identity = link['receipt_identity']
        op = receipt_identity['operation_id'] if receipt_identity else None
        version = link['link_schema_version']
        family = link.get('family') or {2: 'legacy-local-incoming-v1', 3: 'legacy-project-retained-v1', 4: 'current-retained-v1'}[version]
        association = link.get('association', 'incoming-private-v1')
        reviewed = link['review']
        targets = {t['destination'] for o in reviewed['outcomes'] for t in o['targets']} if association == 'incoming-private-v1' else set()
        entry = dict(schema_version=1, kind='qualified-effective-terminal-v1', job_id=job_id,
                     approved_plan_file_sha256=approved_plan_file_sha256, generation=generation,
                     context={**identity, 'origin_directory_bindings': pins}, draft=blob(draft, 'draft'),
                     handoff=blob(link.get('handoff'), 'handoff'), qualified_receipt_identity=receipt_identity,
                     receipt_binding=blob(link.get('receipt_binding'), 'receipt'), link_schema_version=version,
                     family=family, association=association,
                     verification='unverified' if association == 'unverified-private-project-v1' else 'verified',
                     producer_input={'draft_sha256': link['input_revision']['sha256'], 'operation_id': op,
                                     'manifest_fingerprint': receipt_identity['manifest_fingerprint']} if version == 5 else None,
                     source_result_bindings=link['result_sources'], source_reference_bindings=link['reference_sources'],
                     reviewed_outcomes=reviewed,
                     target_domain_import_ids={d: _hash(['session-learning-import-completion-v1', approved_plan_file_sha256, d]) for d in sorted(targets)},
                     historical_status='historical-committed-unfinalized' if version == 5 else 'historical-accepted', effective_terminal=True)
        eid = _hash([cid, draft['id'], op]); _entry(entry, generation, identity, eid)
        raw = _json_bytes(entry)
        add('history/generations/' + generation + '/entries/' + eid + '.json', raw, ENTRY_BYTES)
        index = indexes.setdefault(cid, dict(schema_version=1, generation=generation, context_id=cid, identity=identity,
                                            complete=True, entries={}, by_draft={}, by_operation={}))
        if draft['id'] in index['by_draft'] or op is not None and op in index['by_operation']:
            raise ValueError('ambiguous qualified history association')
        index['entries'][eid] = {'entry_sha256': _sha(raw)}
        index['by_draft'][draft['id']] = eid
        if op is not None: index['by_operation'][op] = eid
    for cid, index in sorted(indexes.items()):
        _index(index, generation, index['identity'])
        raw = _json_bytes(index)
        add('history/generations/' + generation + '/contexts/' + cid + '.json', raw, INDEX_BYTES)
        contexts[cid] = {'identity': index['identity'], 'index_sha256': _sha(raw)}
    manifest = dict(schema_version=1, generation=generation, complete=True, contexts=contexts)
    _manifest(manifest, generation); raw = _json_bytes(manifest)
    add('history/generations/' + generation + '/contexts.json', raw, CONTEXTS_BYTES)
    digest = _sha(raw)
    add('history/active.json', _json_bytes(dict(schema_version=1, generation=generation, contexts_sha256=digest)), POINTER_BYTES)
    # The future publisher must also preflight its exact owned existing union.
    return Generation(generation, digest, preflight_file_union(files))


def _selected_evidence(base, home, entry):
    partition = entry['context']['partition']
    if entry['job_id'] != _hash(['session-learning-coordinator-v1', entry['approved_plan_file_sha256'], str(home)]):
        raise ValueError('wrong selected history job')
    staging_root = home / '.agents/learning/projects' / partition
    required = {(str(staging_root), '.'), (str(staging_root), 'staging'),
                (str(staging_root), 'staging/drafts')}
    permitted_roots = {str(staging_root)}
    origin_root = entry['context']['origin_root']
    if origin_root is not None:
        permitted_roots.add(origin_root); required.add((origin_root, '.'))
        # v5 legacy-project producers also pin the same canonical directory
        # relative to its store root, while retaining partition receipt identity.
        if entry['family'] == 'legacy-project-retained-v1':
            permitted_roots.add(str(Path(origin_root) / '.session-learning'))
    if entry['handoff'] is not None: required.add((str(staging_root), 'staging/acceptance'))
    receipt_identity = entry['qualified_receipt_identity']
    if receipt_identity is not None:
        if 'canonical_domain' in receipt_identity:
            receipt_root = receipt_identity['canonical_domain']['store']
            receipt_parent = str(Path(entry['receipt_binding']['path']).parent)
        elif entry['receipt_binding']['path'].startswith('.session-learning/'):
            receipt_root = origin_root; receipt_parent = '.session-learning/receipts'
        else:
            receipt_root = str(staging_root); receipt_parent = 'receipts'
        permitted_roots.add(receipt_root)
        required |= {(receipt_root, '.'), (receipt_root, receipt_parent)}
    bindings = entry['context']['origin_directory_bindings']
    actual = {(binding['root'], pin['path']) for binding in bindings for pin in binding['directory_identities']}
    if not required <= actual or any(binding['root'] not in permitted_roots for binding in bindings):
        raise ValueError('missing or foreign selected history directory pins')
    blobs = base / 'jobs' / entry['job_id'] / 'blobs'
    original_raw = _pinned_read(blobs / entry['draft']['blob_sha256'], DRAFT_BYTES, entry['draft']['raw_sha256'])
    original = _closed(original_raw, DRAFT_BYTES)
    _validate_draft(original, entry['draft']['id'])
    authority = 'local' if entry['association'] in ('incoming-private-v1', 'retained-user-v1') else 'project'
    if original['target_authority'] != authority: raise ValueError('wrong historical source authority')
    if original.get('id') != entry['draft']['id']: raise ValueError('wrong original draft')
    current_raw = _read(home / '.agents/learning/projects' / entry['draft']['relative_path'], DRAFT_BYTES)
    _pins(entry['context']['origin_directory_bindings'], check=True)
    handoff = None
    if entry['handoff'] is not None:
        binding = entry['handoff']
        raw = _pinned_read(blobs / binding['blob_sha256'], SOURCE_BYTES, binding['raw_sha256'])
        _pinned_read(home / '.agents/learning/projects' / binding['relative_path'], SOURCE_BYTES, binding['raw_sha256'])
        handoff = _closed(raw, SOURCE_BYTES)
        if handoff.get('draft_id') != original['id']: raise ValueError('wrong original wrapper')
    identity = entry['qualified_receipt_identity']
    receipt = None
    if identity is not None:
        binding = entry['receipt_binding']
        raw = _pinned_read(blobs / binding['blob_sha256'], SOURCE_BYTES, binding['sha256'])
        if 'canonical_domain' in identity:
            path = Path(identity['canonical_domain']['store']) / binding['path']
        elif binding['path'].startswith('.session-learning/'):
            path = Path(entry['context']['origin_root']) / binding['path']
        else:
            path = home / '.agents/learning/projects' / binding['path']
        _pinned_read(path, SOURCE_BYTES, binding['sha256'])
        receipt = _closed(raw, SOURCE_BYTES)
        _shape(receipt, {'schema_version', 'operation_id', 'manifest_fingerprint', 'resulting_ids'})
        if type(receipt['schema_version']) is not int or receipt['schema_version'] != 1 or any(
                receipt[k] != identity[k] for k in ('operation_id', 'manifest_fingerprint')):
            raise ValueError('wrong retained receipt identity')
        ids = receipt['resulting_ids']
        if type(ids) is not list or not ids or len(ids) != len(set(ids)) or sorted(ids) != sorted(s['id'] for s in entry['source_result_bindings']):
            raise ValueError('wrong retained receipt results')
        if entry['producer_input'] is None and original['accepted'] != {
                'authority': original['target_authority'], 'operation_id': identity['operation_id'],
                'resulting_ids': ids}:
            raise ValueError('wrong original accepted receipt metadata')
        if handoff is not None:
            current_family = entry['family'] == 'current-retained-v1'
            fields = {'manifest', 'draft_id', 'draft_sha256', 'authority', 'reason'}
            if current_family: fields |= {'prepared_schema_version', 'project_key', 'canonical_binding'}
            _shape(handoff, fields)
            if handoff['authority'] != original['target_authority'] or handoff['reason'] not in ('useful_new', 'useful_refinement', 'confirmation'):
                raise ValueError('wrong original wrapper metadata')
            if current_family:
                domain = identity['canonical_domain']
                if type(handoff['prepared_schema_version']) is not int or handoff['prepared_schema_version'] != 1 or handoff['project_key'] != partition or handoff['canonical_binding'] != domain['canonical_binding'] or handoff['authority'] != domain['authority']:
                    raise ValueError('wrong retained current wrapper domain')
            if entry['producer_input'] is None and handoff['reason'] != original['review_reason']:
                raise ValueError('wrong original review reason')
            references = set()
            results = {}
            manifest = handoff['manifest']
            if type(manifest) is not dict or set(manifest) - {'manifest_schema_version', 'origin', 'changes', 'operation_id', 'expected_store_revision'} or type(manifest.get('manifest_schema_version')) is not int or manifest['manifest_schema_version'] != 3 or manifest.get('origin') != 'current_session' or type(manifest.get('changes')) is not list:
                raise ValueError('invalid retained manifest')
            for change in manifest['changes']:
                if type(change) is not dict or set(change) not in ({'path', 'json'}, {'path', 'lesson_patch'}):
                    raise ValueError('invalid retained change')
                path = change['path']
                if type(path) is not str or not re.fullmatch(r'\.session-learning/(lessons|evidence|cases)/[a-z0-9][a-z0-9._-]*\.json', path):
                    raise ValueError('invalid retained canonical path')
                identifier = Path(path).stem
                if identifier in results: raise ValueError('duplicate retained result')
                results[identifier] = {'lessons': 'lesson', 'evidence': 'evidence', 'cases': 'case'}[path.split('/')[1]]
                if 'lesson_patch' in change:
                    patch = change['lesson_patch']; _shape(patch, {'expected_sha256', 'intent', 'operations'})
                    _digest(patch['expected_sha256'])
                    if patch['intent'] != 'confirm' or type(patch['operations']) is not list or len(patch['operations']) != 1:
                        raise ValueError('invalid historical confirmation')
                    operation = patch['operations'][0]; _shape(operation, {'op', 'value'})
                    _shape(operation['value'], {'evidence_id', 'signal'})
                    if operation['op'] != 'append_provenance': raise ValueError('invalid confirmation operation')
                    references.add(operation['value']['evidence_id'])
            if results != {source['id']: source['type'] for source in entry['source_result_bindings']} or references != {source['id'] for source in entry['source_reference_bindings']}:
                raise ValueError('wrong historical result/reference bindings')
            if handoff['manifest']['operation_id'] != identity['operation_id'] or _hash({k: v for k, v in handoff['manifest'].items() if k != 'operation_id'}) != identity['manifest_fingerprint']:
                raise ValueError('wrong retained wrapper manifest')
    if entry['producer_input'] is not None:
        proof = entry['producer_input']
        if _producer_sha(original) != proof['draft_sha256'] or original['disposition'] != 'pending' or original['accepted'] is not None or original['review_reason'] is not None or handoff is None or handoff['draft_sha256'] != proof['draft_sha256']:
            raise ValueError('unproven original producer input')
    if _sha(current_raw) == entry['draft']['raw_sha256']:
        return 'original'
    if entry['family'] != 'current-retained-v1' or entry['link_schema_version'] != 5 or handoff is None or receipt is None or 'canonical_domain' not in identity:
        raise ValueError('historical source changed')
    _shape(handoff, {'prepared_schema_version', 'project_key', 'canonical_binding', 'manifest', 'draft_id', 'draft_sha256', 'authority', 'reason'})
    domain = identity['canonical_domain']
    if type(handoff['prepared_schema_version']) is not int or handoff['prepared_schema_version'] != 1 or handoff['project_key'] != partition or handoff['canonical_binding'] != domain['canonical_binding'] or handoff['authority'] != domain['authority'] or handoff['reason'] not in ('useful_new', 'useful_refinement', 'confirmation'):
        raise ValueError('wrong current bookkeeping wrapper')
    current = _closed(current_raw, DRAFT_BYTES)
    _validate_draft(current, entry['draft']['id'])
    allowed = {'disposition', 'review_reason', 'accepted', 'updated_at'}
    if set(current) != set(original) or {k: v for k, v in current.items() if k not in allowed} != {k: v for k, v in original.items() if k not in allowed}:
        raise ValueError('bookkeeping changed immutable draft fields')
    accepted = {'authority': domain['authority'], 'operation_id': identity['operation_id'], 'resulting_ids': receipt['resulting_ids']}
    if current['disposition'] != 'accepted' or current['review_reason'] != handoff['reason'] or current['accepted'] != accepted:
        raise ValueError('invalid later receipt bookkeeping')
    stamp = datetime.fromisoformat(current['updated_at'])
    if stamp.tzinfo is None: raise ValueError('invalid bookkeeping timestamp')
    return 'bookkept-current-receipt-v1'


def _read_context_maps(home, context):
    cid = _identity(context)
    base = home / '.agents/session-learning/migrations-v1'
    try:
        raw = _read(base / 'history/active.json', POINTER_BYTES)
    except FileNotFoundError:
        return 'annotations-unavailable', None, None
    pointer = _closed(raw, POINTER_BYTES)
    _shape(pointer, {'schema_version', 'generation', 'contexts_sha256'}); _version(pointer)
    generation = _digest(pointer['generation']); _digest(pointer['contexts_sha256'])
    root = base / 'history/generations' / generation
    manifest = _closed(_pinned_read(root / 'contexts.json', CONTEXTS_BYTES, pointer['contexts_sha256']), CONTEXTS_BYTES)
    _manifest(manifest, generation)
    if cid not in manifest['contexts']: return 'absent-in-complete-map', root, None
    info = manifest['contexts'][cid]
    if info['identity'] != context: raise ValueError('wrong selected context')
    index = _closed(_pinned_read(root / 'contexts' / (cid + '.json'), INDEX_BYTES, info['index_sha256']), INDEX_BYTES)
    _index(index, generation, context)
    return 'present', root, index


def context_map_issues(home, context):
    """Explicit empty-backlog status health, maps only, never entry enumeration."""
    try:
        _read_context_maps(_absolute(str(home)), context)
        return []
    except (OSError, ValueError, KeyError, TypeError, AttributeError, RecursionError):
        return [{'kind': 'effective-history', 'error': 'qualified history requires reviewed maintenance'}]


def lookup_effective_history(home, context, draft_id=None, operation_id=None):
    """Four explicit outcomes; selected bounded reads only, never fallback IO.

    Null origin is accepted only as an explicit {partition, origin_root: None}
    inspection. Ordinary invoking callers always supply their exact actual root.
    Errors intentionally contain no private source prose, IDs or absolute paths.
    """
    try:
        home = _absolute(str(home)); cid = _identity(context)
        if draft_id is not None: _identifier(draft_id, DRAFT)
        if operation_id is not None: _identifier(operation_id, OPERATION)
        if draft_id is None and operation_id is None: raise ValueError('exact history key required')
        base = home / '.agents/session-learning/migrations-v1'
        outcome, root, index = _read_context_maps(home, context)
        if outcome != 'present': return {'outcome': outcome}
        generation = index['generation']
        refs = [index[field].get(key) for field, key in (('by_draft', draft_id), ('by_operation', operation_id)) if key is not None]
        if all(ref is None for ref in refs): return {'outcome': 'absent-in-complete-map'}
        if None in refs or len(set(refs)) != 1: raise ValueError('conflicting selected history keys')
        eid = refs[0]
        entry = _closed(_pinned_read(root / 'entries' / (eid + '.json'), ENTRY_BYTES, index['entries'][eid]['entry_sha256']), ENTRY_BYTES)
        op = _entry(entry, generation, context, eid)
        if draft_id is not None and entry['draft']['id'] != draft_id or operation_id is not None and op != operation_id:
            raise ValueError('wrong selected history entry')
        bookkeeping = _selected_evidence(base, home, entry)
        return {'outcome': 'present', 'entry': entry, 'bookkeeping': bookkeeping}
    except (OSError, ValueError, KeyError, TypeError, AttributeError, OverflowError, RecursionError):
        return {'outcome': 'invalid-present-history', 'error': 'qualified history requires reviewed maintenance'}
