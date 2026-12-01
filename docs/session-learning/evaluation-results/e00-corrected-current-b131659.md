# E00 corrected-current baseline — accepted measurement infrastructure

**Outcome:** the repaired-current runtime completed the prescribed current/current baseline. All **62 paired output sequences match**, all **12 correctness probes pass**, and all source/runtime/fixture integrity checks pass. This is baseline infrastructure evidence, **not an optimization gain or semantic-quality result**. E00 passed sequential independent specification and quality reviews and is accepted as measurement infrastructure.

Raw samples, batch IDs, output hashes/counts, summaries, per-pair noise, fixture identities, runtime hashes and effective settings: [`e00-corrected-current-b131659.json`](e00-corrected-current-b131659.json). The compact JSON contains 124 batch rows and 12,080 timed samples: 120 warm rows of 100 events, plus four cold rows of 20 launches. No lesson prose, raw prompts/tool arguments or session IDs are stored.

## Lineage and reconstruction

- Runtime commit: `b13165987a5e56de3773b5d11046b012537dbda7` (accepted E00-a path repair; no runtime changes in this work package).
- Engine SHA-256: `472dcab259ff8dee0815e1bcd556ff313e706c44ef5b9f3ddbf1f2254b9bd3db`. The JSON records hashes for the complete skill and actual Node launcher.
- Benchmark content SHA-256: `81864f7562443deddedddf22fc870b904bfef3c9edeb4b399fd9f2459910f2b1`. Runner/tests passed review without changes to this blob. The local E00 harness commit preserves this exact content; verify its hash rather than rewriting historical runtime lineage to the later documentation/harness commit. If subsequent work changes the runner, recollect or explicitly distinguish the new harness version.
- At collection, tracked dirty state was exactly `M AGENTS.md`: the pre-existing user instruction change, not runtime. Runtime matches HEAD; runtime diff hash is SHA-256 of empty bytes. Untracked benchmark/tests/report artifacts were not falsely represented as committed.
- Read-only ZA4Mods source: `/home/sean/Code/ZA4Mods`, commit `7fd5af2cf6604d735beee9ff44103a81e0ad06fa`; source-store snapshot digest `c24d31d480a1ce0bcb19ccaaa56e422336f54bf84957720c8f712b6d9d61ddb2`. Commit plus actual snapshot digest distinguish the source checkout from ignored state on the original user's machine.
- Python 3.14.9; Node v24.14.0; Linux 7.3.6-300.fc45.x86_64 / glibc 2.44. No network, model calls, dependencies or downloads.

## Exact reproduction

From the repository root, with the runtime above and matching benchmark blob, run the following. Both destinations must be fresh: reports and fixture directories intentionally cannot overwrite prior runs. For another reproduction, change only those destination bindings, retaining measurement parameters and source revision.

```sh
export WORK_DIR=temp_linux_live_fixture/e00-corrected-current-b131659
export REPORT_OUTPUT=docs/session-learning/evaluation-results/e00-corrected-current-b131659.json
uv run python tools/session-learning/benchmark_retrieval.py \
  --work-dir "${WORK_DIR}" --output "${REPORT_OUTPUT}" \
  --batches 5 --events 100 --cold 20 --seed 1701 \
  --source /home/sean/Code/ZA4Mods
```

The collected invocation used these same values explicitly. JSON `design.command` records every effective numerical argument and source path, using `${WORK_DIR}` / `${REPORT_OUTPUT}` instead of private absolute temporary roots. `design.path_bindings` hashes the actual supplied destination values, allowing exact local invocation checking without publishing those roots. This is shell-environment substitution, not a hardcoded default command. API-only tests may leave the report-output binding null because they return a report without writing it.

Actual command output:

```json
{"batches":124,"correctness":12,"integrity":{"fixtures_unchanged":true,"source_unchanged":true,"source_commit_unchanged":true,"runtime_unchanged":true,"commit_unchanged":true,"benchmark_unchanged":true}}
```

## Design, fixtures and settings

Five independent batches per pool/workload; 100 correlated events per arm/batch; current/current arms alternate AB/BA. Only three named warm workloads are timed: irrelevant prompt, direct synthetic trigger, and structured tool path. Each workload has its own session, reused for its 100 events, so cooldown behavior is part of the measured workload. Five warmup events per fixture, all fixture/config construction and output normalization are outside event timers. Warm timers cover the real engine call, including its actual config/catalog/state/diagnostic work.

Cold measurements use 20 independent fresh fixtures and process launches per arm **for each boundary**, with alternating AB/BA launch pairs. Python-process means the real CLI engine in a fresh interpreter. Node-launcher means the uninstrumented packaged JavaScript launcher, including interpreter discovery/probe and child engine. Each uses an isolated home/plugin-data directory and a fresh direct synthetic match. `HOME`/`USERPROFILE` and plugin-data bindings point to the disposable fixture; the Python CLI additionally receives the explicit fixture home. The Node launcher has its normal 1.4-second internal budget; the harness process timeout is three seconds. These are fresh process launches, not flushed filesystem/page-cache cold starts or actual Codex/Claude host invocations.

| Pool | Canonical lesson files | Catalog entries | Catalog bytes |
| --- | ---: | ---: | ---: |
| empty | 0 | 0 | 43 |
| small | 8 | 8 | 5,289 |
| larger | 500 | 500 | 326,255 |
| source-active | 83 | 71 | 133,806 |

All pools are below both runtime limits: 2,000 entries and 1,048,576 catalog bytes. Synthetic pools have fixture-only evidence and pass structural validation. Source fixtures copy canonical lesson files only, then rebuild their derived catalog; they do not import source config, static projections, local stores or original host state. Full source evidence/audit validation is not claimed by this performance harness. Catalog SHA identities and canonical record counts are in JSON; original source bytes are unchanged.

All **120 measured fixture instances** have separately recorded effective settings, not merely the final fixture's settings:

```json
{"schema_version":1,"retrieval_enabled":true,"drafting_enabled":false,"activity_audit_enabled":true,"retrieval_diagnostics_enabled":true,"cooldown_user_prompts":5,"max_lessons_per_event":3,"max_context_characters":4000,"python_path":null}
```

The separate correctness matrix also exercises all four audit/diagnostic on/off combinations, and a budget override of two lessons / 600 characters. Configuration is changed only during untimed probe setup.

## Warm observations

Each cell is the **range across ten separate batch/arm summaries**, not a pooled quantile or confidence interval. Milliseconds; nearest-rank p95; ordinary sample median.

| Pool | Workload | Batch/arm median range (ms) | Batch/arm p95 range (ms) |
| --- | --- | ---: | ---: |
| empty | silence | 4.329–5.735 | 5.808–11.938 |
| empty | direct | 4.367–5.751 | 5.505–11.698 |
| empty | tool | 4.437–5.849 | 5.320–11.977 |
| small | silence | 4.806–6.688 | 5.681–12.595 |
| small | direct | 4.580–6.125 | 4.876–12.027 |
| small | tool | 4.657–5.885 | 5.467–12.752 |
| larger | silence | 12.165–12.459 | 12.605–20.438 |
| larger | direct | 12.188–12.366 | 12.923–24.879 |
| larger | tool | 12.606–12.888 | 13.262–19.878 |
| source-active | silence | 8.091–12.542 | 11.261–23.349 |
| source-active | direct | 8.316–12.965 | 11.354–23.696 |
| source-active | tool | 8.533–12.849 | 8.938–24.087 |

Synthetic small/larger direct sequences emit on 20 of 100 events; tool sequences emit on one of 100 events because tool calls do not advance the user-prompt cooldown. Every paired sequence agrees. The fixed synthetic prompt/tool probes produce **no context in the source-derived pool** after normalization: those rows measure scanning/scoring of real lesson content, not source intervention delivery. Matching behavior, compact replay and useful intervention labels must not be inferred from those silent source rows; synthetic matching/replay is covered separately.

JSON `baseline_noise` retains **per-pair, per-batch B−A median and p95 differences**, separate from any future candidate comparison. Largest absolute warm median difference: **4.070 ms**; largest absolute warm p95 difference: **7.398 ms**. Source silence batch 1 is a conspicuous median-noise example (B−A −4.070 ms). This and the cold-arm spread show why pooled event independence or small apparent gains would be misleading. No predeclared doubling was used: there is no candidate acceptance comparison to resolve in E00.

## Independent cold launches (descriptive tails only)

| Boundary | Arm | Launches | Median (ms) | p95 (ms) | Maximum (ms) |
| --- | --- | ---: | ---: | ---: | ---: |
| python-process | A | 20 | 126.701 | 156.830 | 167.834 |
| python-process | B | 20 | 127.688 | 154.432 | 154.985 |
| node-launcher | A | 20 | 169.216 | 201.963 | 205.639 |
| node-launcher | B | 20 | 152.750 | 192.591 | 194.386 |

All cold launches emitted the expected synthetic context and paired output hashes/counts agree. Fresh subprocesses and launcher overhead are materially different boundaries from the warm engine; differences between A and B are baseline noise, not gains. Twenty samples make these tails descriptive, not production tail-latency guarantees.

## Correctness and TDD evidence

The first harness version's budget/equivalence probes were false positives: noncanonical `json.dumps` catalogs were rejected, permitting fallback to canonical lessons. They are corrected before this collection:

- Both probes use the runtime canonical renderer and explicitly assert actual loaded entries, with loader error reporting enabled.
- Budget: eight matching loaded/eligible entries; exactly synthetic project identities `0000` and `0001` emitted under a two-lesson / 600-character cap. A spy test ensures no project-catalog fallback masks this setup.
- Equivalence: one loaded/eligible project and local equivalent each; local emits alone in a separate control session; paired invocation emits exactly the project identity. A fault-injection test removes the local loaded view and proves the probe fails rather than passing vacuously.
- Fixtures resolve to absolute paths even when CLI work-dir is relative. A regression test proves structured tool input remains genuinely in-project and matches, rather than duplicating a relative fixture prefix.
- Report tests enforce finite/nonnegative samples, deterministic summary consistency, complete batch/sample/settings counts, pool caps, paired equivalence, privacy allowlists, actual parameter/command consistency and truthful dirty-runtime disclosure.
- Other single-pass probes: present/missing/malformed/unsupported/stale catalog; absent/empty/nonempty transaction state; startup, prompt silence/direct match, cooldown, tool, compact/resume replay and session end; static delivery suppression; audit/diagnostic settings output equivalence. Empty-transaction fallback blocking and structurally invalid rebuild concerns remain observed current behavior, not changes made here.

Actual TDD sequence for this polishing pass:

```text
14 tests: RED, 4 failures in 7.996s (catalog fallback, vacuous local equivalence,
          missing invocation output parameter, dishonest dirty-runtime lineage)
14 tests: GREEN in 10.116s
15 tests: RED, 4 subtest failures in 10.787s (missing pairs/settings,
          inconsistent sample count, unsafe probe checks)
15 tests: GREEN in 11.794s
16 tests: RED, 1 failure in 11.299s (relative fixture cwd/tool-path setup)
Fresh complete suite before collection: 339 tests passed in 44.752s
```

Both unfiltered CLI help commands and `git diff --check` passed. **Final post-collection full suite: 339 tests passed in 44.251s.** Independent report validation passed; runtime/runner hashes match, the source snapshot digest still matches, and all 80 cold outputs equal the expected warm direct-match output. A supplementary privacy scan found none of 164 source title/statement strings of at least 40 characters, no concrete fixture-root binding and no emitted measurement session IDs in JSON. Construction/allowlist tests, rather than that limited substring scan alone, enforce report privacy. Runtime diff remains empty and ZA4Mods remains clean.

Report file SHA-256: `7208fc2c3ab4b96e904ddc3bc3099adb9a9bce95d1eb732d1177af6c6877cc75` (1,850,106 bytes). The raw output sequence metadata is deliberately retained alongside timing arrays for exact pair validation; there is no transcript logging.

## Limits and review status

No actual host receipt, native Windows/macOS run, model-based semantic evaluation, new general user-store semantics, concurrent-host stress result, independent-session usefulness claim or performance optimization acceptance is supplied. No setup/configuration cost is hidden in event timers, but no function-level profile attribution was attempted. Source/runtime/hash integrity is checked before/after collection, including the launcher, commit and runner blob. Failed pre-repair timing attempts are preserved as historical rejected evidence and are not compared as a speedup baseline.

**Status: accepted after runner validation, parent verification, sequential independent specification review, and independent quality review.** Parent independently ran **339 tests in 44.317 seconds**, validated/recomputed report counts and hashes, and checked unchanged runtime/source. Specification review passed with **16 focused tests in 9.531 seconds**; quality review approved with **16 focused tests in 11.462 seconds**. Both independently recomputed the report, verified 80 cold output controls, and found no blocking defects. Nonblocking future hardening: exact probe/integrity inventory and recursive probe-output validation in the purpose-built report validator; this is not a reason to rewrite the accepted measured runner. Production runtime, ZA4Mods source and the user AGENTS modification remain untouched by E00 harness work.

Next-step implications: timings are current/current observations, not before/after repair gains. Repeat workload-specific baseline controls before evaluating small improvements because the observed noise can exceed the proposed benefit. E00-a already hoisted event text/token preparation out of lesson scoring, so P01's original proposal is partly subsumed; reprofile the corrected implementation before proposing additional changes. Complete queued diagnostic/catalog correctness work independently from any speed claim. U01 remains a separate later storage/routing correction, not part of this baseline.
