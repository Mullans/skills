#!/usr/bin/env python3
"""E00 current-to-current baseline, not an optimization or host acceptance test.

No network, dependencies or model calls. Fixture setup is outside event timers.
Nearest-rank p95; independent batch summaries, not pooled confidence intervals.
"""
from __future__ import annotations
import argparse
import copy
import hashlib
import json
import math
import os
from pathlib import Path
import platform
import random
import re
import shlex
import shutil
import statistics
import subprocess
import sys
import time
from typing import Any

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / 'tests/session-learning'))
from benchmark_extension_hooks import seed as seed_one
from run_extension_behavioral import engine, SKILL
E = engine(SKILL, 'retrieval_benchmark_engine')
PLUGIN = SKILL.parents[1]
SEED = 1701


def digest(value):
    return hashlib.sha256(value).hexdigest()


def snapshot(root):
    """Relative names/hashes only; never serialize record contents."""
    return {p.relative_to(root).as_posix(): digest(p.read_bytes())
            for p in sorted(Path(root).rglob('*')) if p.is_file()}


def summarize(samples):
    if not isinstance(samples, list) or not samples or any(
        type(v) not in (int, float) or not math.isfinite(v) or v < 0 for v in samples
    ):
        raise ValueError('samples must be a nonempty finite nonnegative numeric array')
    ordered = sorted(samples)
    return dict(n=len(samples), median_ms=statistics.median(samples),
                p95_ms=ordered[math.ceil(len(samples) * .95) - 1],
                minimum_ms=min(samples), maximum_ms=max(samples))


def fixture(base, count=8, *, seed=SEED, source=None) -> dict[str, Any]:
    if type(count) is not int or not 0 <= count <= 2000:
        raise ValueError('pool outside entry cap')
    base = Path(base).resolve()
    base.mkdir(parents=True, exist_ok=False)
    root, home, data = (base / v for v in ('project', 'home', 'data'))
    for path in (root, home, data): path.mkdir()
    seed_one(E, root)  # Reuse the existing extension benchmark's canonical seed.
    store = root / '.session-learning'
    template = json.loads((store / 'lessons/lesson.source.json').read_text())
    (store / 'evidence').mkdir(exist_ok=True)
    proof = dict(schema_version=2, record_type='evidence', id='evidence.source', authority='project',
                 session_id='synthetic-fixture', signal='explicit_user_correction', situation='Synthetic benchmark fixture.',
                 attempted_behavior='Synthetic operation.', feedback='Synthetic correction.', corrected_behavior='Synthetic safe operation.',
                 outcome='Synthetic fixture only; not user evidence.', created_at='2026-10-01T00:00:00Z')
    (store / 'evidence/evidence.source.json').write_text(json.dumps(proof))
    (store / 'lessons/lesson.source.json').unlink()
    if source is not None:
        for path in sorted((Path(source) / '.session-learning/lessons').glob('*.json')):
            shutil.copyfile(path, store / 'lessons' / path.name)
    else:
        rng = random.Random(seed)
        for i in range(count):
            lesson = copy.deepcopy(template)
            lesson['id'] = f'lesson.benchmark.{i:04d}'
            if i:
                token = rng.randrange(10**9)
                lesson.update(title=f'Unrelated {i}', statement=f'Use operation {token}.',
                              triggers=[f'operation-{token}'], scope={'type': 'paths', 'paths': [f'area-{i}/**']})
            (store / 'lessons' / (lesson['id'] + '.json')).write_text(json.dumps(lesson), encoding='utf-8')
    if list((store / 'lessons').glob('*.json')):
        E.rebuild_index(root)
    else:
        (store / 'retrieval.json').write_bytes(E.render_retrieval_catalog([]))
    catalog = (store / 'retrieval.json').read_bytes()
    entries = len(json.loads(catalog)['lessons'])
    if entries > E.MAX_RETRIEVAL_ENTRIES or len(catalog) > E.MAX_RETRIEVAL_BYTES:
        raise ValueError('pool outside byte/entry caps')
    return dict(root=root, home=home, data=data, identity=digest(catalog),
                catalog_entries=entries, catalog_bytes=len(catalog),
                canonical_records=len(list((store / 'lessons').glob('*.json'))))


def fixture_metadata(f):
    return {key: f[key] for key in ('identity', 'catalog_entries', 'catalog_bytes', 'canonical_records')}


def normalize_output(result) -> dict[str, Any]:
    context = result.get('hookSpecificOutput', {}).get('additionalContext', '')
    return dict(sha256=digest(json.dumps(result, sort_keys=True, separators=(',', ':')).encode()),
                context_characters=len(context), lesson_count=context.count('- ['), has_output=bool(result))


def event(f, kind='direct', session='measurement'):
    payload: dict[str, Any] = dict(hook_event_name='UserPromptSubmit', cwd=str(f['root']), session_id=session)
    if kind == 'direct': payload['prompt'] = 'Update a generated client.'
    elif kind == 'silence': payload['prompt'] = 'Discuss the weather.'
    elif kind == 'tool': payload.update(hook_event_name='PreToolUse', tool_name='Edit', tool_input={'file_path': str(f['root'] / 'clients/generated.json')})
    elif kind in ('startup', 'compact', 'resume'): payload.update(hook_event_name='SessionStart', source=kind)
    elif kind == 'end': payload['hook_event_name'] = 'SessionEnd'
    else: raise ValueError('unknown event')
    return payload


def invoke(f, kind='direct', session='measurement'):
    return E.handle_hook_event(event(f, kind, session), host='codex', data_dir=f['data'], home_dir=f['home'])


def settings(f, **values):
    (f['root'] / '.session-learning/config.json').write_text(json.dumps({'schema_version': 1, **values}))


def correctness(base):
    base = Path(base).resolve()
    base.mkdir(parents=True, exist_ok=False)
    rows = []
    for state in ('present', 'missing', 'malformed', 'unsupported', 'stale', 'transaction-empty', 'transaction-nonempty'):
        f = fixture(base / state, 1)
        catalog = f['root'] / '.session-learning/retrieval.json'
        if state in ('missing', 'transaction-empty', 'transaction-nonempty'): catalog.unlink()
        if state == 'malformed': catalog.write_text('{')
        if state == 'unsupported': catalog.write_text('{"schema_version":999,"lessons":[]}')
        if state == 'stale':
            path = next((f['root'] / '.session-learning/lessons').glob('*.json'))
            lesson = json.loads(path.read_text()); lesson['triggers'] = ['different trigger']; lesson['statement'] = 'Different operation.'
            path.write_text(json.dumps(lesson))
        if state.startswith('transaction-'):
            transaction = f['root'] / '.session-learning/.transactions'
            transaction.mkdir()
            if state.endswith('nonempty'): (transaction / 'pending').mkdir()
        before = snapshot(f['root'])
        output = normalize_output(invoke(f))
        expected = not state.startswith('transaction-')
        rows.append(dict(probe=state, passed=output['has_output'] == expected and snapshot(f['root']) == before,
                         outputs=[output], observed='fallback blocked by any transaction directory' if not expected else 'context delivered'))
    f = fixture(base / 'sequence', 1)
    outputs = [normalize_output(invoke(f, kind)) for kind in ('startup', 'silence', 'direct', 'direct', 'tool', 'compact', 'resume', 'end')]
    rows.append(dict(probe='sequence', passed=[o['has_output'] for o in outputs] == [False, False, True, False, False, True, True, False], outputs=outputs))
    f = fixture(base / 'budget', 8)
    # Identical matching catalogs test count and character budgets without timing setup.
    catalog_path = f['root'] / '.session-learning/retrieval.json'
    records = [json.loads(path.read_text()) for path in sorted((f['root'] / '.session-learning/lessons').glob('*.json'))]
    for record in records:
        record.update(triggers=['generated client'], scope={'type': 'paths', 'paths': ['clients/**']})
    catalog_path.write_bytes(E.render_retrieval_catalog(records))
    loaded = E._load_retrieval_catalog(catalog_path.parent, 'project', report_errors=True)
    assert loaded == json.loads(catalog_path.read_bytes())['lessons'] and len(loaded) == 8
    eligible = [entry for entry in loaded if E._lesson_score(entry, text=event(f)['prompt'], event_paths=[], tool_input=None) >= 25]
    assert len(eligible) == 8
    settings(f, max_lessons_per_event=2, max_context_characters=600)
    result = invoke(f)
    emitted = re.findall(r'^- \[([^]]+)\]', result.get('hookSpecificOutput', {}).get('additionalContext', ''), re.M)
    expected_ids = ['project:lesson.benchmark.0000', 'project:lesson.benchmark.0001']
    output = normalize_output(result)
    rows.append(dict(probe='budget', passed=emitted == expected_ids and output['context_characters'] <= 600,
                     outputs=[output], checks=dict(loaded_entries=len(loaded), eligible_entries=len(eligible), emitted_identities=emitted)))
    f = fixture(base / 'static', 1)
    record_path = next((f['root'] / '.session-learning/lessons').glob('*.json'))
    record = json.loads(record_path.read_text())
    E.set_delivery(f['root'], record['id'], mode='static', host='codex', home_dir=f['home'])
    output = normalize_output(invoke(f))
    rows.append(dict(probe='static', passed=not output['has_output'], outputs=[output]))
    f = fixture(base / 'equivalence', 1)
    catalog_path = f['root'] / '.session-learning/retrieval.json'
    record = json.loads(next((catalog_path.parent / 'lessons').glob('*.json')).read_text())
    record['equivalence_key'] = 'benchmark-equivalence'
    project_bytes = E.render_retrieval_catalog([record])
    catalog_path.write_bytes(project_bytes)
    local = E.store_path(f['root'], authority='local', home_dir=f['home'])
    local.mkdir(parents=True)
    local_record = copy.deepcopy(record)
    local_record['authority'] = 'local'
    (local / 'retrieval.json').write_bytes(E.render_retrieval_catalog([local_record]))
    loaded_counts, eligible_counts = {}, {}
    for authority, store in (('project', catalog_path.parent), ('local', local)):
        loaded = E._load_retrieval_catalog(store, authority, report_errors=True)
        assert loaded == json.loads((store / 'retrieval.json').read_bytes())['lessons'] and len(loaded) == 1
        assert loaded[0]['equivalence_key'] == 'benchmark-equivalence' and loaded[0]['authority'] == authority
        loaded_counts[authority] = len(loaded)
        eligible_counts[authority] = sum(E._lesson_score(entry, text=event(f)['prompt'], event_paths=[], tool_input=None) >= 25 for entry in loaded)
    assert eligible_counts == {'project': 1, 'local': 1}
    # Prove the local lesson really emits alone, then is suppressed by its project equivalent.
    catalog_path.write_bytes(E.render_retrieval_catalog([]))
    alone = invoke(f, session='local-control')
    catalog_path.write_bytes(project_bytes)
    paired = invoke(f, session='equivalence-control')
    local_emitted = re.findall(r'^- \[([^]]+)\]', alone.get('hookSpecificOutput', {}).get('additionalContext', ''), re.M)
    paired_emitted = re.findall(r'^- \[([^]]+)\]', paired.get('hookSpecificOutput', {}).get('additionalContext', ''), re.M)
    rows.append(dict(probe='equivalence', passed=local_emitted == ['local:lesson.benchmark.0000'] and paired_emitted == ['project:lesson.benchmark.0000'],
                     outputs=[normalize_output(alone), normalize_output(paired)],
                     checks=dict(loaded_entries=loaded_counts, eligible_entries=eligible_counts,
                                 local_alone_emitted=local_emitted, paired_emitted=paired_emitted)))
    outputs = []
    for audit in (False, True):
        for diagnostics in (False, True):
            f = fixture(base / f'settings-{audit}-{diagnostics}', 1)
            settings(f, activity_audit_enabled=audit, retrieval_diagnostics_enabled=diagnostics)
            outputs.append(normalize_output(invoke(f)))
    rows.append(dict(probe='settings', passed=len({o['sha256'] for o in outputs}) == 1, outputs=outputs))
    if not all(row['passed'] for row in rows): raise AssertionError('correctness matrix failed: ' + ','.join(r['probe'] for r in rows if not r['passed']))
    return rows


def paired_equivalence(rows):
    pairs = {}
    for row in rows:
        key = (row['pool'], row['batch'], row['workload'], row['boundary'])
        pairs.setdefault(key, {})[row['arm']] = row['outputs']
    return dict(pairs=len(pairs), all_paired_outputs_equal=bool(pairs) and all(
        set(arms) == {'A', 'B'} and arms['A'] == arms['B'] for arms in pairs.values()))


def baseline_noise(rows):
    pairs = {}
    for row in rows:
        key = (row['pool'], row['batch'], row['workload'], row['boundary'])
        pairs.setdefault(key, {})[row['arm']] = row['summary']
    return [dict(pool=key[0], batch=key[1], workload=key[2], boundary=key[3],
                 median_B_minus_A_ms=arms['B']['median_ms']-arms['A']['median_ms'],
                 p95_B_minus_A_ms=arms['B']['p95_ms']-arms['A']['p95_ms'])
            for key, arms in pairs.items() if set(arms) == {'A', 'B'}]


def validate_report(report):
    try:
        _validate_report(report)
    except (KeyError, TypeError, AttributeError, IndexError) as exc:
        raise ValueError('malformed report') from exc


def _validate_report(report):
    if set(report) != {'schema_version', 'lineage', 'design', 'fixtures', 'batches', 'correctness', 'integrity', 'equivalence', 'baseline_noise'} or report['schema_version'] != 1:
        raise ValueError('invalid report schema')
    if set(report['lineage']) != {'commit','runtime_hashes','tracked_dirty','dirty_disclosure','runtime_matches_head','runtime_diff_sha256','source_path','source_commit','source_store_sha256','benchmark_sha256','python','node','platform'}:
        raise ValueError('invalid lineage schema')
    if set(report['design']) != {'seed','batches','events_per_arm','cold_per_arm','arms','order','quantile','effective_settings','path_bindings','host','setup_timed','command','limitations'}:
        raise ValueError('invalid design schema')
    design = report['design']
    if (type(design['batches']) is not int or not 1 <= design['batches'] <= 10
            or type(design['events_per_arm']) is not int or not 1 <= design['events_per_arm'] <= 200
            or type(design['cold_per_arm']) is not int or not 0 <= design['cold_per_arm'] <= 40 or type(design['seed']) is not int):
        raise ValueError('invalid design parameters')
    if design['command'] != reproduction_command(batches=design['batches'], events=design['events_per_arm'], cold=design['cold_per_arm'], seed=design['seed'], source=report['lineage']['source_path']):
        raise ValueError('command/design mismatch')
    if set(design['path_bindings']) != {'WORK_DIR', 'REPORT_OUTPUT'}:
        raise ValueError('invalid private path bindings')
    for probe in report['correctness']:
        if not {'probe','passed','outputs'} <= set(probe) or set(probe) - {'probe','passed','outputs','observed','checks'}:
            raise ValueError('unsafe correctness fields')
        expected_checks = {
            'budget': dict(loaded_entries=8, eligible_entries=8, emitted_identities=['project:lesson.benchmark.0000', 'project:lesson.benchmark.0001']),
            'equivalence': dict(loaded_entries={'project': 1, 'local': 1}, eligible_entries={'project': 1, 'local': 1},
                                local_alone_emitted=['local:lesson.benchmark.0000'], paired_emitted=['project:lesson.benchmark.0000']),
        }
        if probe.get('checks') != expected_checks.get(probe['probe']):
            raise ValueError('invalid synthetic probe checks')
    if not report['fixtures'] or not isinstance(report['batches'], list) or not report['batches']:
        raise ValueError('empty report')
    expected_pools = {'empty', 'small', 'larger'} | ({'source-active'} if report['lineage']['source_path'] is not None else set())
    if set(report['fixtures']) != expected_pools:
        raise ValueError('missing or unexpected pool')
    expected_rows = {f'{pool}-{batch}-{arm}-{kind}' for pool in expected_pools
                     for batch in range(design['batches']) for arm in ('A', 'B') for kind in ('silence', 'direct', 'tool')}
    expected_settings = {f'warm-{pool}-{batch}-{arm}' for pool in expected_pools
                         for batch in range(design['batches']) for arm in ('A', 'B')}
    if design['cold_per_arm']:
        expected_rows.update(f'cold-{boundary}-{arm}' for boundary in ('python-process', 'node-launcher') for arm in ('A', 'B'))
        expected_settings.update(f'cold-{boundary}-{arm}-{number}' for boundary in ('python-process', 'node-launcher')
                                 for arm in ('A', 'B') for number in range(design['cold_per_arm']))
    if {row['id'] for row in report['batches']} != expected_rows:
        raise ValueError('incomplete batch matrix')
    if set(design['effective_settings']) != expected_settings or any(settings != E.DEFAULT_CONFIG for settings in design['effective_settings'].values()):
        raise ValueError('incomplete or unexpected effective fixture settings')
    for f in report['fixtures'].values():
        if set(f) != {'identity', 'catalog_entries', 'catalog_bytes', 'canonical_records'}: raise ValueError('invalid fixture metadata')
        if not isinstance(f['identity'], str) or len(f['identity']) != 64: raise ValueError('invalid fixture identity')
        for key, cap in (('catalog_entries', 2000), ('catalog_bytes', 1048576), ('canonical_records', 2000)):
            if type(f[key]) is not int or not 0 <= f[key] <= cap: raise ValueError('pool outside caps')
    identities = set()
    for row in report['batches']:
        if set(row) != {'id','pool','batch','arm','workload','boundary','samples_ms','summary','outputs'}: raise ValueError('invalid batch schema')
        if row['id'] in identities: raise ValueError('duplicate batch')
        identities.add(row['id'])
        if row['arm'] not in ('A','B') or row['pool'] not in report['fixtures']: raise ValueError('invalid arm/pool')
        if summarize(row['samples_ms']) != row['summary']: raise ValueError('inconsistent summary')
        if len(row['outputs']) != len(row['samples_ms']): raise ValueError('output/sample count mismatch')
        expected_count = design['events_per_arm'] if row['boundary'] == 'warm-in-process' else design['cold_per_arm']
        if len(row['samples_ms']) != expected_count: raise ValueError('sample/design count mismatch')
        for output in row['outputs']:
            if set(output) != {'sha256','context_characters','lesson_count','has_output'}: raise ValueError('unsafe output')
            if not isinstance(output['sha256'], str) or len(output['sha256']) != 64 or any(c not in '0123456789abcdef' for c in output['sha256']): raise ValueError('invalid output digest')
            if type(output['has_output']) is not bool or any(type(output[k]) is not int or output[k] < 0 for k in ('context_characters','lesson_count')): raise ValueError('invalid output counts')
    if report['baseline_noise'] != baseline_noise(report['batches']): raise ValueError('inconsistent baseline noise')
    if report['equivalence'] != paired_equivalence(report['batches']) or not report['equivalence']['all_paired_outputs_equal']: raise ValueError('paired output mismatch')
    if not report['correctness'] or not all(r['passed'] is True for r in report['correctness']) or not all(v is True for v in report['integrity'].values()): raise ValueError('failed verification')


def git(*args, cwd=REPO):
    return subprocess.check_output(['git', '-C', str(cwd), *args], text=True).strip()


def runtime_hashes():
    hashes = {p.relative_to(REPO).as_posix(): digest(p.read_bytes())
              for p in sorted(SKILL.rglob('*')) if p.is_file() and '__pycache__' not in p.parts}
    hashes['plugins/mullans-productivity/bin/session-learning-hook.js'] = digest((PLUGIN / 'bin/session-learning-hook.js').read_bytes())
    return hashes


def reproduction_command(*, batches, events, cold, seed, source):
    # Private roots are rebindable logical references, never concrete temp paths.
    command = ('uv run python tools/session-learning/benchmark_retrieval.py '
               '--work-dir "${WORK_DIR}" --output "${REPORT_OUTPUT}" '
               f'--batches {batches} --events {events} --cold {cold} --seed {seed}')
    if source is not None:
        command += ' --source ' + shlex.quote(str(source))
    return command


def run(base, *, batches=5, events=100, cold=20, source=None, seed=SEED, output=None) -> dict[str, Any]:
    if not (1 <= batches <= 10 and 1 <= events <= 200 and 0 <= cold <= 40): raise ValueError('invalid run size')
    base = Path(base); base.mkdir(parents=True, exist_ok=False)
    source_before = snapshot(Path(source) / '.session-learning') if source else None
    runtime_before = runtime_hashes()
    benchmark_before = digest(Path(__file__).read_bytes())
    commit_before = git('rev-parse', 'HEAD')
    tracked_dirty = git('status', '--porcelain', '--untracked-files=no')
    runtime_diff = git('diff', '--binary', 'HEAD', '--', str(SKILL.relative_to(REPO)), 'plugins/mullans-productivity/bin/session-learning-hook.js')
    source_commit = git('rev-parse', 'HEAD', cwd=source) if source else None
    effective_settings = {}
    metadata, rows, intact = {}, [], True
    pools = [('empty', 0), ('small', 8), ('larger', 500)]
    if source: pools.append(('source-active', 0))
    # Paired alternating current/current arms. Three small steady-state workloads;
    # Each workload reuses one session per batch; workloads have separate state.
    for pool, size in pools:
        for batch in range(batches):
            arms = ('A','B') if batch % 2 == 0 else ('B','A')
            for arm in arms:
                f = fixture(base / f'{pool}-{batch}-{arm}', size, source=source if pool == 'source-active' else None, seed=seed)
                metadata[pool] = fixture_metadata(f)
                effective_settings[f'warm-{pool}-{batch}-{arm}'] = E._load_config(f['root'], f['home'])
                before = snapshot(f['root'])
                # Warm extension import/filesystem; exclude five events, no config in timer.
                for i in range(5): invoke(f, 'silence', 'warmup')
                for kind in ('silence', 'direct', 'tool'):
                    samples, outputs = [], []
                    for number in range(events):
                        payload = event(f, kind, f'steady-{kind}')
                        start = time.perf_counter_ns()
                        result = E.handle_hook_event(payload, host='codex', data_dir=f['data'], home_dir=f['home'])
                        samples.append((time.perf_counter_ns()-start)/1e6)
                        outputs.append(normalize_output(result))
                    rows.append(dict(id=f'{pool}-{batch}-{arm}-{kind}', pool=pool, batch=batch, arm=arm, workload=kind,
                                     boundary='warm-in-process', samples_ms=samples, summary=summarize(samples), outputs=outputs))
                intact &= snapshot(f['root']) == before
    for boundary in ('python-process', 'node-launcher'):
        if not cold:
            continue
        measurements = {arm: ([], []) for arm in ('A', 'B')}
        for number in range(cold):
            for arm in (('A', 'B') if number % 2 == 0 else ('B', 'A')):
                samples, outputs = measurements[arm]
                f = fixture(base / f'cold-{boundary}-{arm}-{number}', 8, seed=seed)
                effective_settings[f'cold-{boundary}-{arm}-{number}'] = E._load_config(f['root'], f['home'])
                before = snapshot(f['root'])
                env = {**os.environ, 'HOME':str(f['home']), 'USERPROFILE':str(f['home']), 'PLUGIN_DATA':str(f['data']), 'PYTHONDONTWRITEBYTECODE':'1'}
                command = [sys.executable, str(SKILL / 'scripts/session_learning.py'), 'hook', '--host', 'codex', '--data-dir', str(f['data']), '--home-dir', str(f['home'])]
                if boundary == 'node-launcher': command = ['node', str(PLUGIN / 'bin/session-learning-hook.js'), '--host', 'codex']
                payload = json.dumps(event(f))
                start = time.perf_counter_ns()
                result = subprocess.run(command, input=payload, text=True, capture_output=True, env=env, timeout=3, check=True)
                samples.append((time.perf_counter_ns()-start)/1e6)
                output = json.loads(result.stdout or '{}')
                if not output: raise AssertionError('cold engine did not deliver context')
                outputs.append(normalize_output(output))
                intact &= snapshot(f['root']) == before
        for arm, (samples, outputs) in measurements.items():
            rows.append(dict(id=f'cold-{boundary}-{arm}', pool='small', batch=0, arm=arm, workload='direct-fresh-state', boundary=boundary,
                             samples_ms=samples, summary=summarize(samples), outputs=outputs))
    matrix = correctness(base / 'correctness')
    source_after = snapshot(Path(source) / '.session-learning') if source else None
    dirty_disclosure = ('User AGENTS instruction edit present; ' if 'AGENTS.md' in tracked_dirty else 'No tracked AGENTS edit; ')
    dirty_disclosure += ('runtime matches HEAD' if not runtime_diff else 'runtime differs from HEAD; commit alone cannot reconstruct runtime')
    report = dict(schema_version=1, lineage=dict(commit=commit_before, runtime_hashes=runtime_before,
        tracked_dirty=tracked_dirty, dirty_disclosure=dirty_disclosure, runtime_matches_head=not bool(runtime_diff),
        runtime_diff_sha256=digest(runtime_diff.encode()), source_path=str(source) if source is not None else None,
        source_commit=source_commit, source_store_sha256=digest(json.dumps(source_before,sort_keys=True).encode()) if source else None,
        benchmark_sha256=benchmark_before, python=sys.version.split()[0], node=subprocess.check_output(['node','--version'],text=True).strip(), platform=platform.platform()),
        design=dict(seed=seed, batches=batches, events_per_arm=events, cold_per_arm=cold, arms='current A versus current B; no gains claimed',
                    order='alternating AB/BA warm batches and cold launch pairs', quantile='nearest-rank p95; median arithmetic middle',
                    effective_settings=effective_settings, host='codex', setup_timed=False,
                    path_bindings={'WORK_DIR': digest(str(base).encode()), 'REPORT_OUTPUT': digest(str(output).encode()) if output is not None else None},
                    command=reproduction_command(batches=batches, events=events, cold=cold, seed=seed, source=source),
                    limitations=['Linux local process only; no real-host receipt, Windows or macOS acceptance', 'Events correlated within batch; tails descriptive; no pooled significance or optimization claim', 'Source pool uses copied canonical lessons, rebuilt catalog and default configuration; not original machine state', 'No semantic recall/usefulness labels; no model calls', 'No doubling performed; descriptive baseline has no candidate decision']),
        fixtures=metadata, batches=rows, correctness=matrix, equivalence=paired_equivalence(rows), baseline_noise=baseline_noise(rows),
        integrity=dict(fixtures_unchanged=bool(intact), source_unchanged=source_before == source_after,
                       source_commit_unchanged=source_commit == (git('rev-parse', 'HEAD', cwd=source) if source else None),
                       runtime_unchanged=runtime_before == runtime_hashes(), commit_unchanged=commit_before == git('rev-parse', 'HEAD'),
                       benchmark_unchanged=benchmark_before == digest(Path(__file__).read_bytes())))
    validate_report(report)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--work-dir', type=Path, required=True, help='fresh directory under temp_linux_live_fixture (live fixtures remain ignored)')
    parser.add_argument('--output', type=Path, required=True, help='sanitized durable JSON report')
    parser.add_argument('--source', type=Path, help='optional read-only clone; copy only canonical lessons into fixture')
    parser.add_argument('--batches', type=int, default=5)
    parser.add_argument('--events', type=int, default=100)
    parser.add_argument('--cold', type=int, default=20)
    parser.add_argument('--seed', type=int, default=SEED)
    args = parser.parse_args()
    if not args.work_dir.resolve().is_relative_to(REPO / 'temp_linux_live_fixture'): parser.error('work-dir must be under temp_linux_live_fixture')
    if args.output.exists(): parser.error('output already exists; retain prior reports')
    report = run(args.work_dir, batches=args.batches, events=args.events, cold=args.cold, source=args.source, seed=args.seed, output=args.output)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, separators=(',', ':'), allow_nan=False) + '\n')
    print(json.dumps(dict(batches=len(report['batches']), correctness=len(report['correctness']), integrity=report['integrity'])))


if __name__ == '__main__':
    main()
