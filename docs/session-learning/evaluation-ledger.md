# Session-learning evaluation ledger

Single experiment tracker. Approved plan: [evaluation plan](../plans/2026-12-01-session-learning-evaluation.md). Prior context: [semantic assessment](semantic-retrieval-assessment.md), [diagnostic validation](retrieval-diagnostics-validation.md).

## Execution rules and re-entry

The current authorized work package is **E00**, through implementation, baseline collection, specification review, quality review, and a result report. No runtime optimization or new semantic dependency is part of E00. Raise material discoveries promptly with evidence, affected IDs, options, recommendation, and paused work. Directly relevant low-risk refinements may be incorporated with a recorded rationale and fresh comparable measurements. Do not silently tune gates or expand scope.

Branch: `feat/session-learning-retrieval-diagnostics`. Initial runtime/source baseline: `d822c6c5710f022612a9a1902ca1d6eab2599a0c`. Original `dev`: `38788d40148a8cdccc4da407c5bca41f385bd479`; original `main`: `05e7004e8de6ef39e9fe6a05e12f98782310928d`.

Pre-existing user change: `AGENTS.md` adjusts Python command routing (uv for general commands, rtk uv for tests/validation); preserve it, follow it, and do not stage/commit it with experiment work. No runtime source changes were present at entry. The approved plan was untracked under `.hermes/plans/`; moved to the version-controlled documentation path rather than maintaining duplicate copies. ZA4Mods main source is `7fd5af2cf6604d735beee9ff44103a81e0ad06fa`, read-only; never assume this checkout represents ignored files on the original working machine.

## Experiment index

| ID | Piece | Status | Decision / next action |
| --- | --- | --- | --- |
| E00 | Reproducible baseline and benchmark contract | experimenting | Preserve plan/tracker, implement/test durable runner, collect current-code baselines, complete M0 reviews |
| D01 | Summary candidate-detail omissions | queued | After E00 |
| D02 | Concurrent collection/rotation/isolation regressions | queued | After E00 |
| C01 | Structural rebuild validation and catalog-source diagnostics | queued | Approved narrow rebuild-time check, not per-hook scanning or full-store audit |
| C02 | Explicit catalog initialization workflow | queued | C01 prerequisite; no hidden hook writes |
| P01 | Event normalization reuse | queued | Strongest candidate; compare with current implementation |
| P02 | Configuration reuse | deferred | Measure existing reads first; rare mid-event edit race is not a blocker |
| P03 | Catalog fingerprint reuse | deferred | Require material remaining cost; preserve/version fingerprint meaning |
| R01 | Useful-intervention labels and independent holdouts | queued | Fresh semantic confirmation set approved |
| R02 | Bounded deterministic recall remedies | queued | R01; no stealth policy changes |
| R03 | Optional semantic feasibility | deferred | Evidence plus explicit model/dependency approval required |
| F01 | Combined validation and persistence decisions | queued | Combine accepted pieces only |

## E00 — baseline/harness

Hypothesis: a small durable runner can reproduce real engine/launcher workloads and measure current behavior without changing runtime, inventing semantic outcomes, or depending on scratch-only artifacts.

Acceptance: valid bounded/isolated fixtures, tested summaries and report validation, actual baseline samples with source/fixture/environment lineage, event/output checks, engine versus process/launcher boundaries clearly labeled, source integrity, and sequential spec then quality review. E00 accepts measurement infrastructure, not an optimization or a recall-quality claim.

Initial result: pending fresh full-suite run. Planned durable artifacts: `tools/session-learning/benchmark_retrieval.py`, `tests/session-learning/test_retrieval_benchmark.py`, and `docs/session-learning/evaluation-results/`. Results must distinguish original baseline repeats from future candidate gains and unavailable real-host/native-OS coverage. Existing extension benchmark should be reused where its responsibilities match; do not build a general experiment framework.

Last completed action: inspected branch, user instruction change, source checkout, and moved approved plan. Next: implement E00 using TDD, record real red/green outputs, and collect baseline results. No experiment candidate has been accepted.
