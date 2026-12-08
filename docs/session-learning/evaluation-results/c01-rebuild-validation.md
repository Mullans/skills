# C01 — explicit rebuild structural validation

## Outcome and boundary

Status: accepted after sequential independent specification and quality reviews and parent verification; retained as an explicit-maintenance correctness repair, not a performance optimization.

`rebuild-index` now upgrades each supported lesson once in memory, validates the
normalized record with `_validate_current_lesson_record(...,
check_projections=False)`, and only then renders either derived file and uses the
existing file transaction. Errors identify the canonical file and field. No
canonical lesson is migrated on disk. `_derived_changes` and other writer flows
are unchanged; no hook validation, scans, collector, routing, or model work was
added. No catalog-health/diagnostics extension schema work is included.

This checks lesson structure, including delivery field combinations, provenance
reference shape, relationships' field types, and usage consistency. It does not
read evidence/relationship targets or require projections/automation files to
exist: those remain full `validate`/`audit` responsibilities. Recovery still runs
first under the existing writer lock. Therefore an interrupted transaction can
restore prior bytes before a malformed lesson is rejected; rejection itself does
not render or publish anything.

A narrow validator robustness fix guards unhashable JSON container values in
kind/status/authority, scope type, delivery mode/host, provenance signal and
conflict-list subset checks. These previously produced actual `TypeError`s when
the existing validator was exercised. They now produce validation errors; no
blanket exception-to-validation fallback was added.

Spec re-review follow-up: schema-1 active `destination.type` is explicitly
required to be a string before any destination-type membership test. Lists,
objects, null, numbers and booleans now raise a field-specific `ValueError`;
rebuild supplies the canonical file path. Existing string aliases, unknown-string
fallback and inactive-record normalization are unchanged. No `TypeError` catch
was added.

## TDD and verification

Commands run from repository root:

```text
rtk uv run python -m unittest discover -s tests/session-learning -p test_rebuild_validation.py -v
rtk uv run python -m unittest discover -s tests/session-learning -q
git diff --check
```

- Initial RED, before runtime edits: **9 tests**, **30 failing subtests and 2
  errors**, 1.467 s. In particular both `statement: 123` and string `triggers`
  were accepted; the CLI returned zero, and a last invalid record reached
  rendering. Existing valid/legacy/rollback tests passed.
- After wiring the existing validator: 9 tests, **8 errors**, 0.926 s, reproducing
  the unhashable-container validator defects. Those actual failures drove the
  minimal type guards.
- Focused GREEN after those fixes: **9 tests passed**, 0.845 s.
- First full run: **353 tests**, 7 errors from old tests that used structurally
  invalid sources as setup for `rebuild-index`. Four validation tests now assert
  rebuild rejection before still checking the full validator's diagnostics. Two
  hook-size fixtures retain their existing valid provenance instead of clearing
  it. The excluded-delivery hook fixture now uses workflow/invariant kinds and a
  candidate for `none`, rather than invalid active guardrail combinations.
- Full GREEN after fixture correction: **353 tests passed**, 47.077 s.
- Added recovery-order and invalid-legacy regression coverage and expanded real
  CLI malformed-input checks: pre-review **355 tests passed**, 47.403 s (344 accepted
  baseline tests plus 11 new tests). `git diff --check` passed.
- Spec-fix RED, before the legacy type guard: **13 tests**, **24 failing
  subtests**, 3.902 s. Actual CLI executions reproduced list/dict `TypeError`
  tracebacks; other scalar types produced a non-field-specific error or were
  incorrectly accepted in local storage.
- Spec-fix GREEN: **13 focused tests passed**, 3.701 s; **357 full-suite tests
  passed**, 48.516 s. New regressions cover list/dict/null/integer/boolean/float
  destination types, both authorities, existing/absent derived outputs, exact CLI
  exit 1, field+path diagnostics without traceback, canonical source preservation,
  and unchanged valid string alias/inactive normalization behavior.

New coverage includes both project and local stores, all five statuses,
unchanged existing bytes and absent outputs remaining absent, a multi-record
last-invalid input rejected before either renderer, schemas 1–4 normalized
without source migration, invalid legacy structure, missing projections and
unresolved evidence/relationship targets not blocking rebuild, malformed JSON,
non-object JSON, newer schema/incompatible writing version, repeated stable
valid output, existing empty-store error, real CLI nonzero/no-traceback errors,
transaction write rollback, interrupted rollback recovery before validation,
and a frequent prompt hook with rebuild/structural-validator calls forbidden.
Valid CLI rebuild smokes on both measured pools returned zero with empty stderr;
paths and stdout are retained in the raw results.

## Reproducible overhead measurement

Development-only tool (not shipped in the skill):

```text
uv run python tests/session-learning/benchmark_rebuild_validation.py --source /home/sean/Code/ZA4Mods --output docs/session-learning/evaluation-results/c01-rebuild-validation-final.json
```

The baseline is the actual engine bytes fetched locally by `git show` from
`9925dbbef2ad8e699630564486692d5609d6299f`, executed as a separate module, not a
mock or a validator-disabled candidate. Candidate lineage is that same parent
plus the exact runtime patch embedded in each result JSON.

| Identity | SHA-256 |
|---|---|
| Baseline engine | `472dcab259ff8dee0815e1bcd556ff313e706c44ef5b9f3ddbf1f2254b9bd3db` |
| Final corrected candidate engine | `a44f1c40f2dd194a62b1f20e2d9b5887633ea1e0e7b5ba3c0807d589c585b0ce` |
| Final measurement tool | `8138f390f4cd6520b251abf539626f45424563c633c723dabee3d87fb2b0a604` |

Source: read-only ZA4Mods HEAD
`7fd5af2cf6604d735beee9ff44103a81e0ad06fa`, 83 lesson JSON files. The small
synthetic pool is five structurally valid schema-3 lessons from the existing
fixture with distinct IDs. Raw JSON records every input hash, source store and
AGENTS hashes, source git status, exact code patch, environment and all samples.
All batches' before/after source integrity comparisons passed; source git status was
clean. No E00 runner/artifact, historical `b131659` baseline, or ledger was edited.

Each batch uses 30 paired samples per pool, alternating baseline/candidate
order. Both engines use the same disposable copied root, with both outputs
removed before **every** timed call (always publication, not an existing-output
no-op). Copying/setup, normalization for the microbenchmark, output removal,
imports/warmup, source/output verification, and CLI smoke are untimed. Every
sample verifies identical baseline/candidate output bytes and unchanged
canonical inputs. Full timing includes load, normalization, locking/recovery,
rendering, transactional publication and, for the candidate, validation.
Validation-only timing uses preloaded, already normalized lessons with the same
validator and `check_projections=False`; it excludes loading, normalization,
rendering, locking and writes, and is not an additive decomposition of full time.

### Final corrected runtime — current measurements

`c01-rebuild-validation-final.json`, Linux x86-64, CPython 3.14.9,
`perf_counter_ns`; collected 2026-12-02 03:03:08 UTC, after focused/full tests
finished, with no concurrent test-suite command. Same 30 alternating paired
samples per pool and unchanged measurement-tool hash. This artifact embeds the
corrected candidate's exact full runtime patch against `9925dbb`, including the
legacy destination type guard. Values are milliseconds.

| Pool / metric | Mean | Median | Sample stddev | Min–max |
|---|---:|---:|---:|---:|
| ZA4Mods 83 baseline full | 18.613 | 16.170 | 5.773 | 15.789–45.728 |
| ZA4Mods 83 candidate full | 24.729 | 22.273 | 4.495 | 21.762–35.983 |
| ZA4Mods 83 paired delta | 6.116 | 6.056 | 4.601 | -10.610–16.810 |
| ZA4Mods 83 validation only | 7.204 | 5.028 | 5.398 | 4.788–23.435 |
| Synthetic 5 baseline full | 14.183 | 15.031 | 2.545 | 10.175–18.280 |
| Synthetic 5 candidate full | 16.176 | 16.926 | 3.860 | 10.194–21.159 |
| Synthetic 5 paired delta | 1.993 | 1.716 | 2.799 | -6.268–8.257 |
| Synthetic 5 validation only | 1.433 | 1.529 | 0.753 | 0.358–2.667 |

Final source HEAD remains `7fd5af2cf6604d735beee9ff44103a81e0ad06fa`,
git status is clean, and store/AGENTS hashes match before and after. Both final
pool CLI smokes returned zero with empty stderr. Original raw batches below were
not overwritten and are **historical pre-final evidence**, not measurements of
the corrected candidate.

### Historical pre-final isolated batch

Candidate engine SHA-256:
`c3c1c125e13cefd26194fc5afc3a30093cd7b0cafb8033ab8d1f5ab38a92165e`.

`c01-rebuild-validation-isolated.json`, Linux x86-64, CPython 3.14.9,
`perf_counter_ns`; collected 2026-12-02 02:55:10 UTC. Values are milliseconds.

| Pool / metric | Mean | Median | Sample stddev | Min–max |
|---|---:|---:|---:|---:|
| ZA4Mods 83 baseline full | 17.835 | 16.256 | 3.443 | 15.543–26.937 |
| ZA4Mods 83 candidate full | 23.179 | 21.992 | 4.122 | 21.496–44.175 |
| ZA4Mods 83 paired delta | 5.344 | 5.765 | 4.137 | -5.184–21.508 |
| ZA4Mods 83 validation only | 6.827 | 5.023 | 4.753 | 4.819–22.376 |
| Synthetic 5 baseline full | 13.491 | 14.685 | 2.296 | 10.046–17.732 |
| Synthetic 5 candidate full | 15.171 | 16.268 | 2.916 | 10.470–20.239 |
| Synthetic 5 paired delta | 1.680 | 1.575 | 1.476 | -1.207–5.866 |
| Synthetic 5 validation only | 1.379 | 1.545 | 0.591 | 0.399–2.234 |

A first batch, `c01-rebuild-validation.json`, ran concurrently with the test
suite and is retained rather than silently discarded. Its mean paired overhead
was 6.969 ms for 83 records (stddev 6.551 ms), and 1.623 ms for five (stddev
1.683 ms). It embeds the earlier tool hash before an annotation/import-only
cleanup; candidate runtime bytes are identical across those two historical
batches, but differ from the final corrected runtime measured above.

The measured increase is small in absolute explicit-maintenance time, but noisy;
negative individual paired differences and large outliers show scheduler/cache
variation. No CPU isolation, cold-cache/interpreter-startup, native Windows, or
production filesystem measurements were attempted. No hook-latency claim follows
from these rebuild timings. Accepted E00 measurements were not recollected or
rewritten, and no optimization/model dependency is proposed here.

## Final acceptance verification

The parent independently ran the full final suite: **357 tests passed in 49.776 seconds**, checked `git diff --check`, and verified the final runtime SHA, tool SHA, and exact embedded patch against the working tree. Independent specification re-review passed with 13 focused tests in 3.775 seconds after the legacy-type fix. Subsequent independent quality review approved with 13 focused tests in 3.770 seconds plus 270 malformed normalization/validator probes, with no blocking or material optional findings. Reviewers independently reproduced the embedded patches and recomputed every stored summary statistic, checked alternating pairs/valid CLI smokes, and verified the live read-only source against its recorded hashes. These acceptance checks did not rerun or alter the timing batches. No new frequent-hook validation callsites were added, and no real-host, native Windows, or hook-latency acceptance is implied.
