# C01b — historical catalog-source diagnostics

Local validation: December 1, 2026 (CST; UTC event records are December 2).
Baseline: `fd72fcfdbdee1a0f0f3aa45969fe349d0395c461`.

Implementation worker made no commits, installed-runtime changes, dependency changes, network calls, real-store rebuilds, benchmark edits, or changes to earlier E00/C01 evidence. Existing AGENTS and evaluation-ledger edits belong to the parent and were not touched by the worker.

Accepted after sequential independent specification and quality reviews. Parent independently ran **363 tests in 48.677s** and `git diff --check`. Specification review passed six focused plus 18 existing diagnostic tests and reproduced all 18 baseline/current hooks, exact sampled byte deltas, and runtime hashes. Subsequent quality review approved with 24 focused diagnostic tests in 1.449s, including process rotation/lock contention, and verified both hashes. Neither review found required or material optional changes. No latency claim or current-health guarantee follows from these checks.

## Contract and scope

New retrieval event schema **2**, unchanged algorithm **1**, unchanged configuration/catalog fingerprint semantics. Exactly two authority objects (`project`, `local`) under `catalog_sources`, each with exactly three string fields:

- `source`: `catalog | canonical_fallback | none | unknown`.
- `catalog_status`: `loaded | missing | invalid | transaction_blocked | unavailable | unknown`.
- `fallback_status`: `loaded | not_attempted | transaction_blocked | failed | unknown`.

Values come only from existing load/fallback control flow. No extra catalog or canonical reads/scans, freshness validation, automatic rebuild/audit, context injection, or model calls. Invalid includes unreadable/malformed, unsupported, oversized, entry-shape, and canonical-format failures; transaction iteration errors are `unavailable`. Missing means the existing file check found no catalog file, not necessarily a nonexistent store. Empty successful fallback is selected `canonical_fallback`; absent stores and empty canonical directories are deliberately not distinguished. A loaded empty catalog is selected `catalog`; formatted-but-stale catalogs remain loaded and cannot establish freshness. `none` means no source selected in that authority's attempt, not no useful guidance in the project.

The existing asymmetry is preserved: loading blocks nonempty transaction directories; fallback blocks any existing transaction path, including an empty directory. A nonempty transaction directory with an existing catalog file leaves fallback `not_attempted`; with a missing catalog file the existing fallback gate observes `transaction_blocked`. No transaction recovery or silent behavior fix was added.

Schema-1 exact-whitelist records remain readable with unchanged decisions/counts/fingerprints and all three source fields explicitly `unknown`, added in memory only. Schema-2 metadata requires exact authority/field whitelists and finite string values. Unknown event schemas, missing/extra metadata fields, invalid types/values, and malformed records are counted as invalid and not echoed. Direct loader calls keep prior return values/default behavior; direct recorder calls without metadata write explicit unknown source metadata. Disabled diagnostics allocate no per-authority metadata and pass no metadata into the loader.

`catalog_source_counts` aggregates source selection per authority across valid retained-tail events, independent of requested event-detail limit; `--limit 0` and `activity` include it. Reflection guidance is explicit-request operational advice only. History is not present health/freshness, host receipt, application, or effectiveness. No old file is rewritten by inspection.

Existing bounds remain: two 1,000,000-byte segments, 8,192 bytes/event, 20 candidate details, 262,144-byte tail/segment, 30-day retention, event-detail limit 0..100, fail-open recording and no recursive hook-error logging. Extra fields consume the existing byte budget rather than increasing it. Existing rotation/concurrency/read-only/privacy tests now exercise schema-2 writer output as well.

## Strict TDD and execution evidence

Commands:

```text
rtk uv run --no-project python -m unittest discover -s tests/session-learning -p test_catalog_source_diagnostics.py
rtk uv run --no-project python -m unittest discover -s tests/session-learning
```

- Feature RED after fixture/import cleanup, before production edits: 4 tests, 26 failures and 1 missing-field KeyError. Matrix expected schema 2 but writer emitted schema 1; mixed-record/new-metadata assertions failed for absent fields. The initial attempt also exposed an absent-project fixture configuration-path error, corrected before this feature RED.
- First GREEN: 4 focused tests passed in 0.379s; full suite 361 passed in 48.293s. During GREEN validation, canonical project fixture needed its required AGENTS index pointer; that was a fixture correction, not a runtime behavior change.
- Additional RED for explicit coverage disclaimer: 6 focused tests, 1 expected failure (`not current health or freshness` absent). Added disclaimer only.
- Final focused repeats: 6 passed in 0.439s; 6 passed in 0.500s.
- Fresh final full suite: **363 passed in 48.529s**; `git diff --check` clean.

The focused matrix runs 12 conditions independently in both authorities (24 subcases), each diagnostics on/off with distinct sessions: valid nonempty/empty catalog, missing catalog with canonical fallback, malformed/unsupported catalog with fallback, formatted stale catalog, valid empty catalog with empty transaction directory, nonempty transaction directory, missing catalog with empty/nonempty transaction directory, fallback failure, absent store. Assertions compare selected entries passed into context construction and exact emitted output on/off; loader/fallback/validation counts match and canonical/derived bytes remain unchanged. The loader is called twice/event; fallback and validation have exact branch-specific expectations. A rebuild spy fails immediately if called. Additional tests cover transaction iteration failure, direct helper defaults, exact mixed legacy/new counts and legacy unknowns, invalid schema/metadata rejection without private echoes, and read-only summaries/activity.

Linux isolated fixtures only. No native Windows acceptance, real host delivery, semantic usefulness, race-exhaustive filesystem proof, current-store health check, or grand performance acceptance is claimed.

## Untimed paired HEAD smoke and cost

A separate isolated smoke executes actual baseline engine **and extension** source from `git show` against current on/off. Six fixture cases / 18 hooks; exact output, selected entries, loader/fallback/validation calls, and selected source-operation counters match in every case. Path methods are counted only inside load/fallback, including `read_bytes`, `stat`, `is_file`, `is_dir`, `iterdir`, `glob`, not all OS syscalls or host startup. Original short-circuit catalog-file/fallback-transaction checks remain at the same call sites; they were only nested to observe the existing transaction gate.

Raw small counts below are **per hook**, identical for actual HEAD baseline/current-on/current-off. Omitted counters are zero. `bytes` includes JSONL newline; delta compares identical fields serialized as schema 1 without source metadata.

| Authority / case | load | fallback | validate | is_dir | is_file | read_bytes | stat | glob | iterdir | bytes | delta |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| project / valid | 2 | 1 | 0 | 3 | 2 | 1 | 1 | 0 | 0 | 877 | 205 |
| project / missing | 2 | 2 | 1 | 4 | 2 | 1 | 0 | 1 | 0 | 882 | 210 |
| project / missing_empty_transactions | 2 | 1 | 0 | 3 | 2 | 0 | 0 | 0 | 1 | 791 | 209 |
| local / valid | 2 | 0 | 0 | 2 | 2 | 2 | 2 | 0 | 0 | 950 | 200 |
| local / missing | 2 | 1 | 1 | 3 | 2 | 2 | 1 | 1 | 0 | 955 | 205 |
| local / missing_empty_transactions | 2 | 0 | 0 | 2 | 2 | 1 | 1 | 0 | 1 | 876 | 204 |

No hook latency timing was measured. There is bounded dictionary/validation/JSON work and extra diagnostic bytes; no zero-cost claim. These small records added 200–210 bytes. Previous C01 rebuild timing and E00 measurements remain immutable historical evidence, not measurements of this change.

Final raw runtime SHA-256:

```text
0a49dedff514c5b52ca3ad63476639e4d6e55519864191771e9e869fa416d07c  session_learning.py
f967a2ea89db6b3de95f06d8d1c51aa7b1ffea3e24a2d1aab23f5c77d7ac17cd  session_learning_extensions.py
```

### Reproduce the untimed smoke

Save this development-only probe under `$TMPDIR/c01b_selection_smoke.py` (not inside the distributable skill), adjust `REPO` if needed, and run `uv run --no-project python "$TMPDIR/c01b_selection_smoke.py"`. It reads the specified Git baseline without checkout/worktree/installation or network access. Fixtures are deleted per case; it does not use ZA4Mods or any real learning store. The probe was executed successfully from `/home/sean/.hermes/cache/scratch/c01b_selection_smoke.py`.

```python
"""Untimed HEAD/current selection-call smoke on isolated disposable fixtures."""
import collections
import json
from pathlib import Path
import subprocess
import sys
import types
from unittest import mock

REPO = Path('/home/sean/Code/skills')
sys.path.insert(0, str(REPO / 'tests/session-learning'))
from test_catalog_source_diagnostics import CatalogSourceDiagnosticsTests as Fixture
from test_session_learning_v2 import session_learning as current

base_ref = 'fd72fcfdbdee1a0f0f3aa45969fe349d0395c461'
base_path = 'plugins/mullans-productivity/skills/session-learning/scripts/'

def baseline(name, filename):
    module = types.ModuleType(name)
    module.__file__ = str(REPO / base_path / filename)
    sys.modules[name] = module
    source = subprocess.check_output(['git', 'show', f'{base_ref}:{base_path}{filename}'], cwd=REPO)
    exec(compile(source, module.__file__, 'exec'), module.__dict__)
    return module

old = baseline('c01b_baseline_engine', 'session_learning.py')
old_ext = baseline('c01b_baseline_extensions', 'session_learning_extensions.py')
old._extensions = lambda: old_ext

def run(engine, fixture, tag, enabled):
    fixture.settings(retrieval_diagnostics_enabled=enabled)
    calls = collections.Counter()
    depth = [0]
    original_load = engine._load_retrieval_catalog
    original_fallback = engine._catalog_from_canonical_lessons
    original_validate = engine._validate_current_lesson_record

    def selection(name, function):
        def wrapped(*args, **kwargs):
            calls[name] += 1
            depth[0] += 1
            try:
                return function(*args, **kwargs)
            finally:
                depth[0] -= 1
        return wrapped

    def path_method(name, function):
        def wrapped(*args, **kwargs):
            if depth[0]:
                calls['path.' + name] += 1
            return function(*args, **kwargs)
        return wrapped

    import contextlib
    with contextlib.ExitStack() as stack:
        for method in ('read_bytes', 'stat', 'is_file', 'exists', 'is_dir', 'iterdir', 'glob'):
            stack.enter_context(mock.patch.object(Path, method, path_method(method, getattr(Path, method))))
        stack.enter_context(mock.patch.object(engine, '_load_retrieval_catalog', selection('load', original_load)))
        stack.enter_context(mock.patch.object(engine, '_catalog_from_canonical_lessons', selection('fallback', original_fallback)))
        stack.enter_context(mock.patch.object(engine, '_validate_current_lesson_record', selection('validate', original_validate)))
        context = stack.enter_context(mock.patch.object(engine, '_hook_context', wraps=engine._hook_context))
        output = engine.handle_hook_event({'hook_event_name': 'UserPromptSubmit', 'cwd': str(fixture.root),
            'session_id': tag, 'prompt': 'API schema SECRET_PROMPT'}, host='codex', data_dir=fixture.data / tag, home_dir=fixture.home)
        selected = context.call_args
    return output, selected, dict(sorted(calls.items()))

results = []
for authority in ('project', 'local'):
    for case in ('valid', 'missing', 'missing_empty_transactions'):
        fixture = Fixture()
        fixture.setUp()
        try:
            fixture.seed(authority=authority)
            if case != 'valid':
                fixture.canonical(authority)
                (fixture.store(authority) / 'retrieval.json').unlink()
            if case == 'missing_empty_transactions':
                (fixture.store(authority) / '.transactions').mkdir()
            baseline_result = run(old, fixture, 'baseline', True)
            enabled = run(current, fixture, 'current_on', True)
            disabled = run(current, fixture, 'current_off', False)
            assert baseline_result == enabled == disabled, (authority, case, baseline_result, enabled, disabled)
            files = list((fixture.data / 'current_on').glob('retrieval-*.jsonl'))
            raw = files[0].read_bytes()
            new = json.loads(raw)
            old_event = {key: value for key, value in new.items() if key != 'catalog_sources'}
            old_event['schema_version'] = 1
            old_size = len(json.dumps(old_event, sort_keys=True, separators=(',', ':'), ensure_ascii=True).encode()) + 1
            results.append({'authority': authority, 'case': case, 'calls_per_hook': enabled[2],
                'new_event_bytes': len(raw), 'source_metadata_byte_delta': len(raw) - old_size})
        finally:
            fixture.tearDown()
print(json.dumps({'baseline': base_ref, 'timed': False, 'fixture_cases': len(results), 'hooks': len(results) * 3,
                  'all_outputs_selected_entries_and_counts_equal': True, 'results': results}, indent=2))
```
