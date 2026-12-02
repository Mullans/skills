# Session-learning evaluation ledger

Single experiment tracker. Approved plan: [evaluation plan](../plans/2026-12-01-session-learning-evaluation.md). Prior context: [semantic assessment](semantic-retrieval-assessment.md), [diagnostic validation](retrieval-diagnostics-validation.md).

## Execution rules and re-entry

The current authorized work package is **D01/D02 diagnostic reliability followed by C01's narrow rebuild-time structural-validation repair**, through tests, independent specification then quality review, verification, local commits, and a result report. E00/E00-a are complete historical baselines; preserve their measured runner and runtime lineage. C01 must not add a new per-hook canonical validation scan or a whole-store evidence audit. Catalog-source diagnostic schema/lifecycle changes and later optimizations remain separately tracked, not silently included in this narrow repair. U01 is queued for later, and no new semantic dependency is authorized. Raise material discoveries promptly with evidence, affected IDs, options, recommendation, and paused work. Directly relevant low-risk refinements may be incorporated with a recorded rationale and fresh comparable measurements. Do not silently tune gates or expand scope.

Branch: `feat/session-learning-retrieval-diagnostics`. Initial runtime/source baseline: `d822c6c5710f022612a9a1902ca1d6eab2599a0c`. Original `dev`: `38788d40148a8cdccc4da407c5bca41f385bd479`; original `main`: `05e7004e8de6ef39e9fe6a05e12f98782310928d`.

Pre-existing user change: `AGENTS.md` adjusts Python command routing (uv for general commands, rtk uv for tests/validation); preserve it, follow it, and do not stage/commit it with experiment work. No runtime source changes were present at entry. The approved plan was untracked under `.hermes/plans/`; moved to the version-controlled documentation path rather than maintaining duplicate copies. ZA4Mods main source is `7fd5af2cf6604d735beee9ff44103a81e0ad06fa`, read-only; never assume this checkout represents ignored files on the original working machine.

## Experiment index

| ID | Piece | Status | Decision / next action |
| --- | --- | --- | --- |
| E00 | Reproducible baseline and benchmark contract | accepted / complete | Corrected-current baseline at b131659; parent verification and independent spec then quality reviews passed |
| E00-a | Normalize in-project tool paths consistently before scoring | accepted correctness repair | Committed b131659; current-code E00 baseline recollected, no speed claim |
| D01 | Summary candidate-detail omissions | accepted / complete | Read-only aggregate; independent spec/quality passed, no added collector work |
| D02 | Concurrent collection/rotation/isolation regressions | accepted / complete | Permanent bounded process/rotation/isolation tests; no lossless-telemetry promise |
| C01 | Structural rebuild validation and catalog-source diagnostics | narrow repair experimenting | Approved pre-write structural check next; catalog-source schema changes separately tracked, no per-hook scanning/full-store audit |
| C02 | Explicit catalog initialization workflow | queued | C01 prerequisite; no hidden hook writes |
| P01 | Residual event preparation efficiency | reassess before experimenting | E00-a already hoisted event text/token preparation; profile corrected code, do not repeat the original refactor |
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

Initial fresh suite: **306 tests passed in 32.666s**; unfiltered session CLI help exited 0. Initial TDD had eight missing-runner failures, followed by paired-equivalence/privacy/noise failures and ten passing tests. Historical rejected baseline and material path-contamination evidence remain in [E00 material finding](evaluation-results/e00-blocker.md); they are not a speedup comparison. The separately reviewed E00-a repair was committed before recollection.

Harness polishing used fresh failing tests to expose noncanonical budget/equivalence catalogs and vacuous local eligibility, hardcoded reproduction/dirty disclosure, missing matrix/settings counts and relative fixture-path setup. Corrected probes use the runtime canonical renderer, assert actual loaded/eligible entries and exact synthetic emissions, and prove local-alone emission before project-equivalence suppression. Destination references are privacy-safe logical bindings; all effective measurement parameters and all measured-fixture settings are recorded. Six additional tests now cover these contracts. No production runtime or E00-a ledger changes were made by this harness work.

**Accepted after sequential independent reviews:** current/current baseline at exact runtime commit `b13165987a5e56de3773b5d11046b012537dbda7`, benchmark SHA `81864f7562443deddedddf22fc870b904bfef3c9edeb4b399fd9f2459910f2b1`. Four pools (0/8/71/500 catalog entries, all within entry/byte caps), three steady workloads, five alternating 100-event batches per arm; 20 fresh Python and Node launches per arm per boundary. **124 rows / 12,080 timed samples / 62 matching output pairs / 12 passing correctness probes**. Source/store/runtime/launcher/commit/runner integrity checks pass. Durable [summary and reproduction](evaluation-results/e00-corrected-current-b131659.md) and [raw sanitized batches](evaluation-results/e00-corrected-current-b131659.json) preserve exact source, code and fixture lineage.

Observed batch/arm median ranges: small direct **4.580–6.125 ms**; 500-entry tool **12.606–12.888 ms**; source tool **8.533–12.849 ms**. Cold Python median A/B **126.701/127.688 ms**, Node **169.216/152.750 ms**. Largest absolute paired warm median/p95 noise **4.070/7.398 ms**; no gains or pooled-significance claim, no doubling. Fixed source-pool probes are silent after normalization, so those rows characterize scan/scoring cost, not real source intervention quality. Synthetic matching, cooldown/replay/static/equivalence/budget and audit/diagnostic on/off output checks run separately. Real-host receipt, native Windows/macOS, semantic quality, independent-session usefulness and function-level profiling remain unclaimed. Known transaction-empty and structural rebuild limitations are characterized, not fixed.

Fresh whole suite before collection: **339 passed in 44.752s**; after collection: **339 passed in 44.251s**. Parent independently reran **339 tests in 44.317s**, validated report counts/digests, and checked source/runtime integrity. Sequential independent spec review passed (16 focused tests, 9.531s), then quality review approved (16 focused tests, 11.462s); both recomputed the complete report. All 80 cold outputs match the expected context, both CLI helps and `git diff --check` passed; ZA4Mods clean and runtime diff empty. Only the pre-existing user AGENTS edit was tracked dirty at collection, preserved and unstaged. **E00 is complete and accepted as measurement infrastructure, not an optimization.** Preserve the exact reviewed runner/report blobs in the local commit.

New findings and next recommendation: E00-a already implements much of P01's original event-preparation proposal, so reassess rather than repeat it. Noise is substantial and workload-specific; do not claim small future gains from one run or pooled event samples. Next queued work is D01/D02 diagnostic reliability followed by C01/C02 catalog correctness/lifecycle. P02/P03 remain conditional on measured benefit; U01 remains later. Nonblocking hardening from review: exact probe/integrity inventory validation and malformed-path fallback coverage. No further user decision is required to close E00. Later-item execution is not part of this first-item completion report.

## E00-a — path-normalization correctness repair

Accepted as a correctness repair after sequential independent specification and quality reviews; not accepted as a performance change or replacement E00 baseline. Parent independently verified 333 tests passing in 37.607 seconds. Hooks now share one event-level scoring view across project/local authorities: recognized structured in-project paths resolve against event cwd and become project-relative consistently for scope, trigger, safe-path, and overlap scoring. Raw requests, prose/source/commands, authority/store routing, thresholds, precedence, cooldowns, and budgets remain unchanged. External paths retain lexical meaning without fake project scope; symlinks follow resolved containment. Explicit field contract and native-Windows limits are documented in the runtime reference. Nonblocking later coverage: explicit malformed/unresolvable path fallback regression.

TDD: initial 12-test run failed with 14 expected assertions/subtests; first green 12/12. A later compatibility test caught and fixed a direct-call casefold regression. Final focused run: **17 passed in 0.340s**. Fresh complete suite, including benchmark tests: **333 passed in 37.449s**; `git diff --check` passed. Tiny copied-ZA4Mods paired smoke (`1` batch, `2` events, `0` cold launches) validated successfully with 24 batch rows/12 probes and all integrity flags true. Original failed baseline lineage remains intact; no long baseline or speed claim. Runtime hash, commands, contract, intended differences, costs, and remaining review/recollection work: [E00-a evidence](evaluation-results/e00-path-normalization.md). U01 remains queued; current project-hashed local-store semantics are preserved.

## D01/D02 — diagnostic reliability

Accepted after independent specification review (18 focused tests in 1.088s) then quality review (18 in 1.033s), with no required fixes. Parent independently ran the full suite: **344 tests passed in 45.019s**, and `git diff --check` passed. Runtime is a single added aggregate over existing validated reader events; hook recording, output, schema, persistence, and model-call behavior are unchanged. Five permanent tests cover omission/read-only/expiry/bounds plus real spawned concurrency, rotation, shared-directory project isolation, and forced lock-timeout fail-open with meaningful child-output controls. Focused repeats passed; no lossless counts or native Windows claim. Full RED/GREEN and process-lifecycle evidence: [D01/D02 report](evaluation-results/d01-d02-diagnostic-reliability.md).

Decision: retain the reader clarification and regression coverage; no speed claim or E00 baseline rewrite. Next: narrow C01 normalized lesson validation on explicit rebuild, with existing outputs preserved on invalid input and separately measured rebuild overhead. User AGENTS edits remain unstaged; U01 and optimizations remain deferred.

## U01 — general cross-project user lesson store (later)

User-confirmed intended model: lessons in the home-directory store apply generally across projects; lessons specific to a project remain in that project's store. Origin-project identity may be recorded as provenance, but must not gate retrieval or partition general lessons by absolute project path. Do not add a permanent third private-per-project authority as the target design.

Current gap: `local` lessons reside under `~/.agents/learning/projects/<project-path-hash>/` and retrieval reads only the current partition. Later U01 must define a stable general home store, explicit general-versus-project routing, both-store retrieval, precedence/equivalence/conflict semantics, bounded diagnostics/indexing, and clear operational docs. Origin references are provenance, not permission to import unrelated evidence or expose private guidance in project projections.

Migration must inventory existing partitions, distinguish genuinely general lessons from project-specific historical content, preserve provenance and conflicts, reconcile duplicates, retain rollback, and require explicit acceptance for reclassification. Do not automatically make every old local lesson global or discard old stores. Tests must show one general lesson is available in unrelated projects, project-only lessons stay isolated, clone location does not select a different general store, and malformed/migrating stores fail safely. Review schema/compatibility and privacy impacts before implementation.

Status: queued for later, after current path repair/E00 checkpoint. No storage, authority, migration, or runtime changes for U01 have been made. Raise consequential migration choices with an issue paragraph, options, recommendation, and justification.
