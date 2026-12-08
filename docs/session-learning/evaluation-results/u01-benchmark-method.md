# U01 user-store benchmark: predeclared development method

Status: method and functional validation only; **no acceptance/noise collection or speed claim**. This document records the corrected method before acceptance measurement. It is not a performance result, host receipt, or permission to collect. The frozen E00 runner/report are unchanged.

## Targets and isolation

Use `tools/session-learning/benchmark_user_store.py`. Baseline is the immutable commit `84ecd483fac30e8204264d4e73fb2f6f404a29f5`. Candidate must be a distinct, fully committed runtime containing completed D work, not a working tree or the earlier accepted-C snapshot. Functional tests currently use `04799bee95ec8adcbf257e813a0250e5df90b709`; that is **not** the final acceptance candidate.

Each arm is a full Git archive of `plugins/mullans-productivity` plus its two committed fixture/binding helpers. The runner verifies archive/manifests against the specified commits and verifies snapshot integrity before and after execution. Baseline and candidate engines/extensions/helpers load in separate persistent Python processes; never import both runtimes into one interpreter. Loaded module paths and file hashes attest the persistent workers.

Before any plugin import, use disposable HOME=USERPROFILE, explicit disposable PLUGIN_DATA, no inherited PLUGIN_ROOT/CLAUDE_PLUGIN_ROOT/CLAUDE_PLUGIN_DATA, bytecode disabled, offline uv, and a scratch TMPDIR. The runner creates isolated worker environments by allowlist. Fixture preparation uses the candidate's real `init_user_store` API, when present, outside all clocks; no fake ready marker. Nothing installs, initializes, migrates, or cleans a real user/project store. Node's fixture config pins the resolved Python interpreter used by the Python arm.

Persistent-worker controller IPC uses nonblocking pipes and selector multiplexing, with a 120-second monotonic request deadline covering stdin writes and response reads. It drains stderr while awaiting replies and during shutdown; only the latest 16,384 bytes are retained in memory, with an explicit omitted-byte count. There is no stderr spool file or unbounded diagnostic buffer. A response is capped at 8,388,608 bytes. Unexpected stderr fails closed on otherwise successful context exit, carrying the retained diagnostic tail and omission notice; request failures also include that diagnostic tail.

Constructor/provenance failure, request failure, and context exit all clean up the exact owned `Popen` child. Normal exit closes stdin and allows one second for EOF shutdown, then sends terminate and allows one further second before kill/wait. Exceptional cleanup sends terminate immediately, then allows one second before kill/wait. Final pipe draining is nonblocking and separately deadline-bounded, descriptors/selectors close in `finally`, and the child is reaped rather than merely signalled. Short 0.15-second injected deadlines are used only by disposable-child lifecycle tests. This is Linux functional evidence, not a cross-platform subprocess guarantee. These controller operations remain outside the inner warm clock and add no tracing to timed children.

## Fixture and concrete input identity

Eight workloads: project/local/mixed × small (8 lessons)/larger (500 lessons), local catalog fallback, and transaction-blocked local retrieval. Fixtures contain synthetic lessons/evidence, not user evidence. Every unblocked layout includes a production-catalog-loaded eligible positive competitor; the blocked case deliberately stays silent. Canonical and derived-store hashes are checked before/after. Operational state is a bounded allowlist, not a blanket mutation exception.

Within each pair, both arms use **the same absolute disposable fixture/project/HOME/data paths**, removing root-lexical-score confounding. The first arm's disposable fixture is removed before preparing the second at that same path. This is not a `$PROJECT` template comparison. Each preflight result and warm/Python-cold/Node-cold row records:

- Absolute fixture/project identity and effective HOME, USERPROFILE, PLUGIN_DATA.
- Concrete 100-event sequence hash, each serialized event's SHA-256, and 20 concrete serialized cold-stdin hashes (including actual absolute cwd/file paths and numbered sessions).
- For measurement rows, execution environment, actual warm event request or all cold stdin strings, command, and provenance scope. Node records its concrete environment/input binding as well as the archived launcher command.

Actual warm-event hashes are checked against the recorded binding outside the clock; cold serialized input is checked before launch. Validation reconstructs concrete payload hashes, checks effective environment and Python CLI arguments, verifies archived command entrypoints, and requires exact pair input/binding/output equality. Logical canonical hashes are a **separate** comparison: old/new physical local layouts intentionally differ, and only the readiness marker is excluded from logical identity. Preflight and collection directories may differ; each pair still has identical absolute inputs. Full-report validation compares logical inputs/settings/eligible competitors and normalized outputs to the frozen untimed controls.

Normalized outputs retain only response hash, delivery presence, context length, and selected IDs. Controls enforce meaningful delivery, cooldown/silence, compact/resume replay, blocked retrieval, readiness unavailable, project A→B, activity-off, and no-project-store behavior. Untimed preflight covers both the 8-event control and continuous 100-event session.

## Timing boundaries and exclusions

### Warm engine (repeatable gate)

Five paired batches per workload, each containing 100 events in one continuous session: one startup, direct/silent/tool/compact/resume sequence, and one final end. Do not substitute repeated startup cycles for steady-state delivery. Arm order alternates A/B and B/A by batch. Imports persist; an untimed separate prime session runs before re-preparing a fresh fixture/operational state.

Only `handle_hook_event(..., host='codex', data_dir=..., home_dir=...)` is inside each warm clock. Git archival, imports, initialization/readiness, seeding/catalog validation, priming, re-preparation, request transport, input serialization/hashing, output normalization/hashing, integrity checks, summaries, and report writing are excluded. Raw samples retain event order; no outlier removal or pooled-tail substitution.

### Cold Python and cold Node (descriptive screen only)

One block of 20 fresh subprocess launches per arm/boundary/workload, with alternating arm order by launch. Each launch uses a newly prepared fixture and a direct prompt with a numbered cold session. Python executes the archived engine CLI; Node executes the archived launcher and includes launcher/interpreter startup. The wall clock surrounds `subprocess.run`, including process startup, imports, actual hook execution, output capture and process completion. Preparation, concrete input serialization/hash checks, normalization, integrity/provenance checks, and summaries are outside that clock.

**Cold provenance is from the preparing persistent worker, not direct loaded-module attestation of the timed cold child.** The artifact explicitly labels `preparing-persistent-worker-not-cold-child`. Archived cold entry commands, snapshot manifests, environment/input bindings, interpreter config, and post-execution integrity are checked. No timed tracing is added to pretend otherwise.

Twenty cold launches provide a descriptive p95 screen, not precise tail confidence or a repeatable acceptance gate. They must not be described as equivalent to five independent warm batches.

## Statistics and decisions

Use nearest-rank p95 (`ceil(0.95*n)` in sorted samples), median, mean, sample standard deviation, minimum, maximum, and sample count. Median/deltas are descriptive: no median ceiling or speedup requirement.

Validation distinguishes JSON booleans, integers, strings, arrays, and objects before relying on equality or batch membership. Batch indices, summary `n`, design counts, eligible counts, paired-statistic batch indices, and decision exceedance counts require exact integers; timing/integrity/acceptance flags require exact booleans. The actual worker protocol rejects noninteger event counts and nonboolean `timed` flags before runtime dispatch. Declared numeric duration/statistic fields allow finite `int` or `float` values without coercion, but reject booleans, strings, NaN, and infinities. The small recursive JSON comparator is shared by concrete bindings, paired/frozen input/output checks, design/integrity, summaries, paired statistics, decisions, and retained-prefix checks; numeric equivalence is enabled only for the duration/statistic comparisons, not their integer identifier/count fields. Empty report arrays must be actual lists, not false-like placeholders. Synthetic arithmetic reports remain validation fixtures, never measured observations.

Collect baseline-versus-baseline noise **before candidate timed trials**. Noise uses the same full design/boundaries/workloads and runner, with both arms executing the baseline. Per workload/boundary, use the largest absolute paired noise-batch p95 delta. Noise must finish before the candidate run starts and be strictly **less than 24 hours old**. Validate the artifact and bind its hash, runner hash, committed snapshots/helper hashes, executable/environment identity, workload/policy, and timestamps. Future, expired, changed-runner/code/environment, or mismatched artifacts are invalid.

For each warm batch:

`tol = max(abs_noise_p95_ms, 1.0 ms, 0.05 * baseline_batch_p95_ms)`

An exceedance is strictly `candidate_p95 - baseline_p95 > tol`; equality is within tolerance. Across the retained warm batches for that workload:

- Zero exceedances: PASS.
- One exceedance: INCONCLUSIVE.
- Two or more: FAIL.

No 80% buffer exists. A cold block uses its same boundary-specific tolerance only as a descriptive screen: within tolerance is `within-tolerance-screen`, **not automatic acceptance PASS**; exceeding tolerance is INCONCLUSIVE pending user decision, **never automatic FAIL**. Cold decisions have `acceptance_gate=false`. Overall reporting does not ignore cold inconclusive results: any warm failure fails; otherwise any warm/cold inconclusive requires a user decision; otherwise it reports `pass-with-descriptive-cold-screen`, preserving the cold limitation.

## One retained-prefix extension

Only a warm-engine INCONCLUSIVE with no failing warm workload permits one extension, from five to ten warm batches. Cold-only inconclusive does not permit extension. Keep every original five-batch row, raw sample, concrete binding, output, command, provenance field, and the original 20-launch cold rows unchanged; append batches 5–9. No deleting the apparent outlier, resetting the original five, regenerating cold samples, or second extension. Validate the original artifact/hash and exact retained-prefix rows. Apply the same zero/one/two rule across all ten warm batches. Any remaining inconclusive result requires a user decision; do not repeatedly sample until green.

## Concrete commands

Run from `/home/sean/Code/skills`. The focused development command below has been executed; it invokes the real untimed preflight CLI internally and actual archived Python/Node entries without timing them. All test calculation arrays are explicitly synthetic, in-memory validation fixtures, never persisted as measured reports.

```sh
isolation=$(mktemp -d /home/sean/.hermes/cache/scratch/u01-tests-XXXXXX)
mkdir -p "$isolation/home" "$isolation/tmp"
run_isolated_python() {
  env -u PLUGIN_ROOT -u CLAUDE_PLUGIN_ROOT -u PLUGIN_DATA -u CLAUDE_PLUGIN_DATA \
    HOME="$isolation/home" USERPROFILE="$isolation/home" TMPDIR="$isolation/tmp" \
    UV_OFFLINE=1 UV_CACHE_DIR=/home/sean/.cache/uv PYTHONDONTWRITEBYTECODE=1 \
    uv run --offline --no-project python -B "$@"
}
run_isolated_python tests/session-learning/test_user_store_benchmark.py -v
```

In the same shell, retain `isolation` and `run_isolated_python`; the helper explicitly isolates every invocation without relying on environment changes from a preceding command. Set `CANDIDATE` to the exact final completed-D 40-character commit. Use fresh paths; the CLI refuses to overwrite work/output. The following untimed command is a future final-candidate check, not a claim that final D was exercised here:

```sh
run_isolated_python tools/session-learning/benchmark_user_store.py preflight \
  --candidate-ref "$CANDIDATE" \
  --work-dir "$isolation/tmp/final-preflight" --output "$isolation/tmp/final-preflight.json"
```

The following are **predeclared future commands, not executed and not authorized by this document**. Only after review/collection permission and a stable final candidate, in the same isolated environment:

```sh
run_isolated_python tools/session-learning/benchmark_user_store.py noise \
  --candidate-ref "$CANDIDATE" --allow-collection \
  --work-dir "$isolation/tmp/noise" --output "$isolation/tmp/noise.json"
run_isolated_python tools/session-learning/benchmark_user_store.py run \
  --candidate-ref "$CANDIDATE" --allow-collection --noise "$isolation/tmp/noise.json" \
  --work-dir "$isolation/tmp/run-five" --output "$isolation/tmp/run-five.json"
# Only if warm-inconclusive / no-warm-failure eligibility is validated:
run_isolated_python tools/session-learning/benchmark_user_store.py run \
  --candidate-ref "$CANDIDATE" --allow-collection --noise "$isolation/tmp/noise.json" \
  --extend-report "$isolation/tmp/run-five.json" \
  --work-dir "$isolation/tmp/run-ten" --output "$isolation/tmp/run-ten.json"
```

Retain noise/initial/extended artifacts and immutable runner before interpreting results. The runner refuses collection without `--allow-collection`; preflight has no timing rows. Do not run a full suite or long collection while peer changes are active.

## Platform and evidence limits

Functional execution here exercises local Linux subprocesses with Python and Node; reports record actual Python/Node versions, executable hashes, platform, PATH hash and sanitized environment. This does not establish Windows/macOS behavior, representative hardware distributions, production host callback budgets, concurrent-load behavior, host-mediated receipt/delivery, or cold-tail precision. No live user-home/project store, host integration, network dependency install, or migration was exercised.

The earlier corrected-method functional run passed 18 focused tests in 27.385 seconds of **test harness elapsed time**, not benchmark acceptance samples. This included strict noise-age boundary, synthetic retained-prefix/concrete-binding tamper checks, real untimed CLI preflight, and actual archived Python/Node entry execution. Its first RED run produced three expected assertion failures (warm buffer, cold-only extension, cold automatic fail) and one missing-binding error; the strict exactly-24-hour fixture separately failed before its correction. Those historical runs precede the quality fixes below.

## Quality-fix cycle 1: executed RED/GREEN evidence

Only the two confirmed benchmark quality issues were addressed: bounded worker lifecycle/diagnostics and exact nested JSON types. No policy, workload, immutable baseline, candidate-for-functional-testing, cold provenance claim, or timing boundary changed.

- **Initial RED:** the isolated focused command ran 24 tests in 34.190 seconds and returned `FAILED (failures=14, errors=1)`. New synthetic mutations demonstrated acceptance of boolean/float batch indices, float summary count, boolean duration, integer timing flag, float request count, boolean eligible counts, float design counts, and integer integrity flag. Real disposable children demonstrated failed-provenance leakage, missing short request/shutdown deadlines, and stderr-pipe pressure; the pressure child hit its test-only watchdog and produced the expected worker-exit error rather than a successful response. Test fallback cleanup reaped children even on RED.
- **Additional exact-container RED:** one focused test in 19.841 seconds returned nine expected failures because false-like boolean/object/string placeholders were accepted for empty report arrays.
- **Diagnostic-surfacing RED:** one real-child stderr-pressure test in 0.037 seconds failed because successful exit did not surface its retained diagnostics; normal exit now fails closed with the bounded tail and omission notice.
- **Final GREEN:** the unfiltered isolated focused command above passed **26 tests in 32.164 seconds**. It retains all original 18 functional controls, plus exact nested report/protocol probes and six real-child lifecycle tests. Tests check both non-null child return codes and `os.waitpid(..., WNOHANG)` raising `ChildProcessError`, before test fallback cleanup: the child is already reaped, not simply sent a mocked signal. Coverage includes stalled initialization, stalled response after initialization, blocked stdin writes, failed provenance, stderr pressure with bounded retained diagnostics, and shutdown that ignores terminate and requires kill.

The final GREEN also executed the real untimed preflight CLI and archived baseline/candidate Python and Node entries. All calculation arrays/reports used for arithmetic validation are explicitly **SYNTHETIC**, not measurements. No noise, acceptance run, full suite, source-hash/count/compile probe, network/dependency installation, live-home store operation, commit, or push was performed in this cycle. Earlier approval-blocked ancillary operations were not retried. Fresh independent spec/quality review and final completed-D candidate validation remain parent-owned; this section claims neither an independent re-review pass nor acceptance data.

## Tool acceptance — not performance acceptance

On December 2, 2026 the corrected companion passed sequential independent SPEC/METHOD and QUALITY re-reviews. The specification reviewer independently ran all 26 focused tests in 31.188s; the quality reviewer independently ran all 26 in 31.586s and returned `passed: true` with no security, logic or suggestion findings. Parent independently ran the same 26 tests in 30.982s. These are test-harness elapsed times, not benchmark acceptance samples.

This accepts the development runner, its tests and the predeclared method. Functional runtime evidence targets committed C `04799bee95ec8adcbf257e813a0250e5df90b709` against baseline `84ecd483fac30e8204264d4e73fb2f6f404a29f5`; it does not transfer performance acceptance to unfinished D/E code. The full combined suite is deferred while the independent historical-link implementation is actively changing its own files. A stable completed-D/E candidate, fresh combined validation, untimed candidate preflight, preceding baseline/baseline noise and uncontended paired collection remain required. No noise or acceptance batches have been collected, and no live operation is authorized by this tool acceptance.
