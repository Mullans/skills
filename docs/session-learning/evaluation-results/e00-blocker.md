# E00 partial result — fixture-path contamination (review needed)

**Baseline collection is paused, not accepted. No runtime changes, commits, installs or network calls.**

The first full 5 × 100 current/current run (plus 20 cold launches per arm per boundary) reached report validation but was rejected for paired output mismatch. Its in-memory timing arrays were not published as an accepted report. A follow-up 1 × 100 / no-cold diagnostic reproduced the mismatch in the source-active tool arm. Diagnostic samples remain only in ignored `temp_linux_live_fixture/e00-equivalence-probe/sanitized-report.json`; this is not a valid baseline report.

## Material evidence

- Runtime/source commit: `2e8b0304e8b17b60a0c0791e669daebe0395a80c`; source clone commit: `7fd5af2cf6604d735beee9ff44103a81e0ad06fa`.
- Both copied source catalogs have SHA-256 `6c811705d8fde1fa3b44a87a457463df5766329b8690a4897ebf1970d507d5f9` (71 active entries).
- The only differences in the synthetic absolute tool-path token sets are `a` versus `b`, from the fixture arm directory names.
- Scoring the same relative `clients/generated.json` target with those different absolute tool strings changes **23 of 71 entry scores**. Eligible counts (score ≥25): A **23**, B **2**. With only the relative tool string, eligible count is **0**.
- In the source-active tool sequence, event 0 emits 2 lessons / 3521 context characters for A versus 1 / 1237 for B. Events 1–7 emit 3 lessons each for A versus silence for B. Other diagnostic workload pairs match.
- Current `_lesson_score` uses the raw absolute tool-input text in both trigger and safe-path token matching; `_relative_event_paths` normalization does not remove the absolute string from that scoring text. This is observed current behavior, **not** a proposed runtime fix.
- The diagnostic integrity flags for fixture/source/runtime were all true. Source checkout remained read-only. A Git diff of runtime versus `d822c6c5710f022612a9a1902ca1d6eab2599a0c` was empty before collection.

## Why this changes downstream assumptions

Different disposable project roots are not output-equivalent inputs for current retrieval. Thus using arm-labelled absolute paths can create apparent arm differences unrelated to optimization. It also matters to P01 normalization equivalence and R01/R02 relevance labels: ancestor-directory tokens can manufacture matches. No semantic improvement or performance gain is inferred.

Options:

1. **Recommended E00-only refinement:** use identical relative tool inputs across paired fixtures for the main benchmark; add a separate untimed absolute-path sensitivity characterization with sanitized counts. Explicitly distinguish relative-input performance from actual absolute-input host behavior. Rerun the complete baseline after tests.
2. Use the identical physical project path sequentially for both arms, resetting isolated host state outside timers; stronger absolute-input comparability, but requires more fixture lifecycle code and source-integrity tests.
3. Fix production scoring/normalization now — **not authorized under E00**, so do not do this.

No unrelated work was completed after recognizing the material mismatch. Parent specification/quality review and decision on the refinement are pending.

## Executed checks (actual outputs)

```text
rtk uv run python -m unittest discover -s tests/session-learning -p 'test_*.py'
Ran 306 tests in 32.666s
OK

rtk uv run python -m unittest discover -s tests/session-learning -p 'test_retrieval_benchmark.py'
Initial RED: Ran 8 tests in 0.001s; FAILED (failures=8)
Feature RED: Ran 10 tests in 5.128s; FAILED (failures=1): missing paired equivalence
Privacy/noise RED: Ran 10 tests in 5.398s; FAILED (failures=3)
Latest GREEN: Ran 10 tests in 5.114s; OK
```

Session CLI `uv run python plugins/mullans-productivity/skills/session-learning/scripts/session_learning.py --help` and benchmark `--help` both exited 0, unfiltered. Python was 3.14.9; Node v24.14.0; Linux. The new tests exercise actual Python and Node cold process paths with one launch per arm, alongside synthetic-only fixture and correctness checks.

Attempted full collection:

```sh
uv run python tools/session-learning/benchmark_retrieval.py \
  --work-dir temp_linux_live_fixture/e00-baseline \
  --output docs/session-learning/evaluation-results/e00-baseline.json \
  --source /home/sean/Code/ZA4Mods
```

It exited 1: `ValueError: paired output mismatch`. That output file was never written. The fresh-workdir guard intentionally prevents overwriting/reusing the attempted run; any rerun must choose a new work directory.

## Current artifact status / limitations

Runner and ten contract tests are implemented but **not yet an E00-complete deliverable**. The runner reuses existing extension-benchmark engine loading and canonical seed, adds synthetic fixture evidence, and never copies source prose into its report fields. Coverage includes present/missing/malformed/unsupported/stale catalogs, absent/empty/nonempty transaction state, prompt silence/direct/tool events, cooldown/compact/resume/end sequence, static projection, project/local equivalence, budgets, settings output equivalence and source-integrity snapshots. Larger pool is 500 entries and checked against both runtime caps. There is no real-host, native Windows/macOS, semantic-quality, independent-session usefulness or optimization acceptance claim. The final fresh whole-suite run, durable valid baseline numbers, complete reconstruction/reproduction polish, and sequential reviews remain outstanding. Known rebuild structural validation and transaction-empty behavior are characterized, not fixed.
