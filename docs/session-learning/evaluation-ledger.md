# Session-learning evaluation ledger

Single experiment tracker. Approved plan: [evaluation plan](../plans/2026-12-01-session-learning-evaluation.md). Prior context: [semantic assessment](semantic-retrieval-assessment.md), [diagnostic validation](retrieval-diagnostics-validation.md).

## Execution rules and re-entry

The current authorized work package is **E00**, through implementation, baseline collection, specification review, quality review, and a result report. The user approved the separately identified **E00-a path-normalization correctness repair** after benchmark fixture-root contamination exposed a production scoring defect; do not disguise this behavior change as a performance optimization. Preserve the original implementation lineage, test/review the repair independently, then recollect comparable current-code baselines. No new semantic dependency is authorized. Raise material discoveries promptly with evidence, affected IDs, options, recommendation, and paused work. Directly relevant low-risk refinements may be incorporated with a recorded rationale and fresh comparable measurements. Do not silently tune gates or expand scope.

Branch: `feat/session-learning-retrieval-diagnostics`. Initial runtime/source baseline: `d822c6c5710f022612a9a1902ca1d6eab2599a0c`. Original `dev`: `38788d40148a8cdccc4da407c5bca41f385bd479`; original `main`: `05e7004e8de6ef39e9fe6a05e12f98782310928d`.

Pre-existing user change: `AGENTS.md` adjusts Python command routing (uv for general commands, rtk uv for tests/validation); preserve it, follow it, and do not stage/commit it with experiment work. No runtime source changes were present at entry. The approved plan was untracked under `.hermes/plans/`; moved to the version-controlled documentation path rather than maintaining duplicate copies. ZA4Mods main source is `7fd5af2cf6604d735beee9ff44103a81e0ad06fa`, read-only; never assume this checkout represents ignored files on the original working machine.

## Experiment index

| ID | Piece | Status | Decision / next action |
| --- | --- | --- | --- |
| E00 | Reproducible baseline and benchmark contract | paused: material finding | Runner/tests green; absolute fixture-path tokens invalidate paired source/tool equivalence; review E00-only refinement before recollection |
| E00-a | Normalize in-project tool paths consistently before scoring | accepted correctness repair | Independent spec and quality reviews passed; no speed claim, recollect current-code baseline |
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
| U01 | General cross-project home-directory lesson store | queued for later | User confirmed home lessons are general across projects, with origin provenance but no project-path silo; do not implement during the current repair |
| F01 | Combined validation and persistence decisions | queued | Combine accepted pieces only |

## E00 — baseline/harness

Hypothesis: a small durable runner can reproduce real engine/launcher workloads and measure current behavior without changing runtime, inventing semantic outcomes, or depending on scratch-only artifacts.

Acceptance: valid bounded/isolated fixtures, tested summaries and report validation, actual baseline samples with source/fixture/environment lineage, event/output checks, engine versus process/launcher boundaries clearly labeled, source integrity, and sequential spec then quality review. E00 accepts measurement infrastructure, not an optimization or a recall-quality claim.

Initial fresh suite: **306 tests passed in 32.666s**; unfiltered session CLI help exited 0. TDD: initial eight missing-runner failures; subsequent failing paired-equivalence and privacy/noise assertions; latest benchmark-only run **10 tests passed in 5.114s** (includes actual Python and Node cold smoke paths). New files: `tools/session-learning/benchmark_retrieval.py`, `tests/session-learning/test_retrieval_benchmark.py`; detailed partial evidence: [E00 material finding](evaluation-results/e00-blocker.md).

**Paused, not accepted:** full 5-batch ×100 current/current collection plus 20 cold launches per arm reached validation but failed paired output equivalence. A 1-batch diagnostic isolated source/tool differences to absolute fixture-directory tokens: identical 71-entry catalogs, only token-set difference `a` versus `b`, yet 23 entry scores differ; 23 versus 2 entries qualify. First tool event emits 2 lessons/3521 characters versus 1/1237. Relative tool input qualifies zero source entries. Raw absolute tool-input scoring makes different fixture roots semantically different inputs; this affects benchmark comparability and downstream P01/R01/R02 assumptions. Runtime/source integrity flags remained true. No accepted baseline report or optimization claim was produced.

Decision: the user approved repairing the underlying normalization problem, not merely rearranging fixture directories to avoid it. Implement E00-a as a separate correctness change: one prepared scoring view, project-relative in-project paths for both authorities, unchanged raw tool requests, proper containment, and no broad rewriting of prose/commands. Preserve attempted fixture directories; recollection needs a fresh path and exact current implementation lineage. Final whole-suite rerun and valid durable baseline collection remain outstanding. Sequential specification/quality reviews are pending; no candidate has been accepted. User AGENTS change remains preserved and unstaged.

## E00-a — path-normalization correctness repair

Accepted as a correctness repair after sequential independent specification and quality reviews; not accepted as a performance change or replacement E00 baseline. Parent independently verified 333 tests passing in 37.607 seconds. Hooks now share one event-level scoring view across project/local authorities: recognized structured in-project paths resolve against event cwd and become project-relative consistently for scope, trigger, safe-path, and overlap scoring. Raw requests, prose/source/commands, authority/store routing, thresholds, precedence, cooldowns, and budgets remain unchanged. External paths retain lexical meaning without fake project scope; symlinks follow resolved containment. Explicit field contract and native-Windows limits are documented in the runtime reference. Nonblocking later coverage: explicit malformed/unresolvable path fallback regression.

TDD: initial 12-test run failed with 14 expected assertions/subtests; first green 12/12. A later compatibility test caught and fixed a direct-call casefold regression. Final focused run: **17 passed in 0.340s**. Fresh complete suite, including benchmark tests: **333 passed in 37.449s**; `git diff --check` passed. Tiny copied-ZA4Mods paired smoke (`1` batch, `2` events, `0` cold launches) validated successfully with 24 batch rows/12 probes and all integrity flags true. Original failed baseline lineage remains intact; no long baseline or speed claim. Runtime hash, commands, contract, intended differences, costs, and remaining review/recollection work: [E00-a evidence](evaluation-results/e00-path-normalization.md). U01 remains queued; current project-hashed local-store semantics are preserved.

## U01 — general cross-project user lesson store (later)

User-confirmed intended model: lessons in the home-directory store apply generally across projects; lessons specific to a project remain in that project's store. Origin-project identity may be recorded as provenance, but must not gate retrieval or partition general lessons by absolute project path. Do not add a permanent third private-per-project authority as the target design.

Current gap: `local` lessons reside under `~/.agents/learning/projects/<project-path-hash>/` and retrieval reads only the current partition. Later U01 must define a stable general home store, explicit general-versus-project routing, both-store retrieval, precedence/equivalence/conflict semantics, bounded diagnostics/indexing, and clear operational docs. Origin references are provenance, not permission to import unrelated evidence or expose private guidance in project projections.

Migration must inventory existing partitions, distinguish genuinely general lessons from project-specific historical content, preserve provenance and conflicts, reconcile duplicates, retain rollback, and require explicit acceptance for reclassification. Do not automatically make every old local lesson global or discard old stores. Tests must show one general lesson is available in unrelated projects, project-only lessons stay isolated, clone location does not select a different general store, and malformed/migrating stores fail safely. Review schema/compatibility and privacy impacts before implementation.

Status: queued for later, after current path repair/E00 checkpoint. No storage, authority, migration, or runtime changes for U01 have been made. Raise consequential migration choices with an issue paragraph, options, recommendation, and justification.
