# Session Learning Efficiency, Diagnostics, and Retrieval Evaluation Plan

> **For Hermes:** Use subagent-driven-development skill to implement this plan task-by-task.

**Goal:** Evaluate catalog lifecycle, diagnostic reliability, hook efficiency, and difficult-query recall with reproducible evidence; retain only changes whose benefit and maintenance cost justify shipping.

**Architecture:** Preserve canonical JSON lessons, explicit authoring/reflection, read-only advisory hooks, and bounded local diagnostic metadata. Use development-only fixtures and benchmark tools to test one change at a time; do not add embeddings or a service to the runtime without a separately reviewed decision. Keep orchestration readable and avoid tiny one-use abstractions or parallel implementations of retrieval policy.

**Tech Stack:** Existing standard-library Python engine and unittest suite, generated Codex/Claude Node launchers, uv through RTK for tests, Git, and Markdown evidence/decision records. Initially no new dependencies, embedding weights, network services, or model calls.

---

## 1. Scope, authorization, and current state

Execution authorized: begin with E00 and complete that item through measurement and review, stopping for material decisions. The planning-only restriction has ended. Work on `feat/session-learning-retrieval-diagnostics`; never reset user changes or move `main`/`dev`. ZA4Mods remains a read-only source; rebuild only disposable copies. Local implementation/testing is authorized within the current item. Any remote operation or new runtime/model dependency requires explicit authorization. Optional semantic-model evaluation remains gated; approval of a plan is not blanket authorization to download models or ship a provider.

Verified planning baseline:

- Repository `/home/sean/Code/skills`, HEAD `d822c6c`; diagnostics implementation commit `0a1b822`.
- Prior baseline: 306 session-learning tests pass, including 13 diagnostic and 10 corpus test methods. Re-run on the execution checkout; prior results are not a fresh baseline.
- Source data `/home/sean/Code/ZA4Mods`, main commit `7fd5af2cf6604d735beee9ff44103a81e0ad06fa`: 83 lessons, 71 active, 2 candidate, 10 superseded. Source remains read-only.
- Existing durable reports: `docs/session-learning/retrieval-diagnostics-validation.md` and `docs/session-learning/semantic-retrieval-assessment.md`. Avoid copying their inventories or creating competing decision records.
- Six selected synthetic direct/paraphrase pairs yield six direct target hits and no paraphrase hits. This is adversarial exploratory evidence, not a representative behavioral failure rate or an embedding benchmark.
- Prior warm-hook measurements and cProfile clues are preliminary, not acceptance results. Profiler timings must not be compared directly to unprofiled timings.

## 2. Catalog: explanation and unresolved lifecycle question

`retrieval.json` is a generated, bounded projection of eligible active lesson fields for hook selection. Canonical records remain the source of truth; `index.md` is the human-facing derived index. It is not a semantic index or extra learned knowledge.

Facts:

- ZA4Mods `.gitignore:31` explicitly ignores `.session-learning/retrieval.json`.
- Commit `cdaace2f6e885f75104e227aee9fc0b9c83f2153` on October 3, 2026 carried the existing ignore policy forward from `.agents/learning/retrieval.json` when relocating the store. It does not establish why the original ignore policy was chosen.
- The fresh clone consequently lacks this ignored file. The original working machine may have an ignored local copy; no inference about that machine is warranted.
- A disposable rebuild produced 71 entries and 133,806 bytes. This is not a particularly heavy artifact; size alone does not explain the ignore policy.
- `rebuild-index` derives both indexes from canonical lessons with the existing transaction mechanism. Current production rejects unreadable JSON and incompatible schemas but does not enforce full normalized lesson structure before rendering; an in-memory parent/reviewer reproducer generated invalid catalog fields from structurally invalid input. The approved C01 repair must validate normalized lesson structure before derived writes and preserve outputs on invalid input. This is an explicit rebuild-time check, not a new per-hook scan, and not a full-store evidence/relationship audit. It cannot restore missing canonical knowledge. Rebuilding may also change tracked `index.md`, so inspect that diff rather than assuming a cache-only write.
- Hooks intentionally use bounded read-only fallback and do not repair or generate catalogs.

Reasonable inference, not proven historical intent: ignoring a reproducible machine-generated view avoids redundant diffs and merge conflicts. Keep that policy unless evidence establishes a better one. First evaluate a documented explicit post-clone/setup rebuild and visible on-demand catalog health. Do not add hidden hook writes or periodic context reminders.

## 3. One durable tracking system

At execution start, move this approved plan into `docs/plans/2026-12-01-session-learning-evaluation.md` and commit it with the initial tracking setup; do not maintain two editable copies. Create `docs/session-learning/evaluation-ledger.md` as the single experiment tracker. Use the IDs below in test names where helpful, result records, review findings, and commits. Link rather than duplicate the approved plan and existing assessments. Preserve rejected approaches and their reasons, not just successes.

States: `queued -> baselined -> experimenting -> reviewed -> accepted | rejected | deferred`. `blocked` records a concrete prerequisite and next action. Approval to experiment is not acceptance into the shipped skill.

Each row/entry contains:

- ID, hypothesis, scope/owner, status, source commit and dirty-state disclosure.
- Reproduction command, fixture/corpus revision and environment, result artifact path.
- Correctness/privacy evidence, measured benefit or absence of benefit, uncertainty and costs.
- Review finding, decision/rationale, commit if retained, rollback/reconsideration condition, next action.

Initial ledger:

| ID | Piece | Initial state | Dependency / disposition |
| --- | --- | --- | --- |
| E00 | Durable benchmark and result contract | queued | Prerequisite for performance decisions |
| E00-a | Clone-location-invariant tool-path scoring | approved / queued | Separately reviewed correctness repair exposed by E00; recollect baseline afterward |
| D01 | Aggregate diagnostic-detail omissions | queued | Reliability, not a speed claim |
| D02 | Concurrent writer / rotation / project-isolation regressions | queued | Protect current guarantees |
| C01 | Catalog reproducibility, missing/invalid/stale health | queued | Keep ignored; source untouched |
| C02 | Explicit post-clone/setup lifecycle | queued | C01; choose smallest sufficient mechanism |
| P01 | Normalize event inputs once | queued | E00; isolated experiment |
| P02 | Reuse same-event configuration | deferred | Keep current reads for baseline; experiment only if measured cost warrants it |
| P03 | Avoid redundant diagnostic catalog serialization | deferred | Reconsider only if unprofiled evidence justifies compatibility work |
| R01 | Applicability labels and held-out retrieval cases | queued | Before claiming recall improvement |
| R02 | Small deterministic recall remedies | queued | R01; no policy change by stealth |
| R03 | Optional semantic feasibility decision | deferred | Only after R02 and explicit dependency approval |
| U01 | General cross-project home-directory lesson store | queued for later | User-confirmed intent; origin-project provenance must not silo retrieval |
| F01 | Combined validation, reflection/docs, release decision | queued | Only accepted experiments combined |

Refinements discovered during work get a new child ID (for example `P01-a`) and a bounded proposal: observation, hypothesized cause, test, estimated value, scope, and decision gate. Directly relevant, low-risk refinements may be incorporated into the current experiment if they preserve its hypothesis, authorization, invariants, and interpretable measurements; record the change and restart affected baseline/candidate comparisons rather than silently mixing variants. Otherwise defer them as a later experiment. Do not reject a promising discovery merely because it was not anticipated by this plan.

Immediately raise any discovery that materially changes later steps, undermines a baseline/assumption, changes privacy or retrieval semantics, requires a dependency/service or significant scope/cost increase, or creates a consequential tradeoff. Report the evidence, affected experiment IDs, viable options, recommendation, and what is paused so the user can decide. Do not wait for a scheduled milestone, complete an affected downstream step, or quietly resolve the decision in a subagent. Pause affected work only; independently safe work may continue. A subagent that cannot communicate a decision-changing finding mid-task must return it promptly as a partial result rather than finish unrelated review/work first. Urgent correctness defects receive a reproducer and pause acceptance; unrelated polish stays queued. Update the ledger at each milestone and before every handoff.

## 4. Invariants and acceptance policy

Every experiment preserves:

- Canonical authoring, transactional validation, revision/hash guards, and project/local authority boundaries.
- Inactive/conflicted suppression, static visibility, equivalence, cooldowns, budgets, host lifecycle behavior, and fail-open hook delivery.
- Metadata-only bounded local diagnostics, no prompt/tool/transcript/raw-session persistence, no new routine context, and no model calls.
- Explicit distinction between engine emission, host receipt, behavioral application, and effectiveness.
- No canonical writes in hooks, no silent migrations, and no cross-event caching without proven invalidation.
- Test/benchmark/design files remain outside the distributable skill; runtime references contain only operational requirements.

Current path scopes contribute relevance; they are not a universal applicability gate. Literal directories are not implicitly recursive. Tests lock this down. Any proposal to change these semantics is a separately identified correctness/policy experiment, not a performance optimization.

Acceptance categories:

1. Performance: same required behavior, no new dependency or hidden policy change, and repeatable end-to-end improvement above measured noise. Predeclare a materiality gate of at least 0.5 ms or 5% median improvement on a relevant full-hook workload, plus improvement larger than baseline run-to-run variation. A smaller optimization can be accepted only if it simplifies code and review explicitly justifies it. Thresholds are decision policy, not predictions. Do not change them after seeing a result without recording why.
2. Correctness/diagnostic reliability: demonstrated failure/coverage gap and a regression test; no speed improvement required. Measure overhead and reject unbounded work or routine context growth.
3. Recall: pre-labeled positives and negatives improve on held-out queries without added violations of lifecycle/delivery invariants. Report absolute numerators/denominators, irrelevant emissions, and character cost, not just an aggregate recall score. A tiny selected set cannot establish production quality.

For every candidate, inspect p95 and cold-start effects. The approved tail tolerance is `max(noise_p95_ms, 1.0 ms, 0.05 * baseline_p95_ms)`. A repeatable p95 regression beyond that tolerance requires an explicit user tradeoff decision. The median gate remains `(gain_ms >= 0.5 OR gain_ms >= 0.05 * baseline_median_ms) AND gain_ms > noise_median_ms`, unless a smaller change demonstrably simplifies code and review explicitly justifies it. Define noise before candidate runs as the maximum absolute paired-batch difference from repeated baseline-versus-baseline trials, separately for median and p95 in milliseconds. Retain raw batch identity and sample summaries; events within a batch are not independent experimental replicates. Twenty cold launches provide descriptive tail evidence only. Reject speculative complexity for an effect indistinguishable from noise. Rejected experiments are reverted locally while their compact results/reasons remain documented.

## 5. Experiment protocol and milestone reviews

Use a disposable project under `temp_linux_live_fixture` for live fixture validation (repository convention). Other probes must use `$TMPDIR`, never system `/tmp`. Never mutate ZA4Mods or canonical real-user lessons for benchmarking. Keep public/synthetic sanitized fixture contents separate from source provenance; avoid persisting private lesson prose or raw user histories in results.

Create a durable harness at `tools/session-learning/benchmark_retrieval.py`, tests at `tests/session-learning/test_retrieval_benchmark.py`, and compact results under `docs/session-learning/evaluation-results/`. Benchmark code is development-only; no daemon, telemetry service, or generic experiment framework.

Example result structure to implement and test (not a claim of measured values):

```json
{
  "experiment_id": "P01",
  "source_commit": "<full SHA>",
  "dirty": false,
  "workload": "catalog-hit/prompt-silence/71-active",
  "environment": {"python": "<version>", "platform": "<platform>"},
  "samples_ms": [],
  "summary": {"median_ms": null, "p95_ms": null},
  "output_equivalence": null,
  "coverage_limits": []
}
```

Test sample validation and quantile calculation with deterministic numbers before trusting reports. Include wall time, fixture identity, diagnostics/audit settings, process boundaries, and host adapter. Do not include raw prompts, lesson prose, arbitrary environment variables, or absolute private project roots in committed results. Use synthetic workload IDs.

Baseline workloads:

- Empty/small synthetic store; faithful ZA4Mods-sized 71-active pool; valid larger generated pool that remains within entry/byte limits. Report actual catalog bytes/entries. Repeated-record scoring loops are microbenchmarks only, not supported-store scaling claims.
- Catalog present, missing, malformed, unsupported, transaction-in-progress, and correctly formatted but stale after an external source update.
- Prompt silence/direct match, tool path/operation match, cooldown, compact/resume, static visibility, equivalence, and budget competition.
- Diagnostics on/off independently of activity on/off; rotation and lock contention measured separately from steady state.
- Warm in-process timing plus cold Python/Node-launcher end-to-end runs on supported available hosts. Do not infer native Windows results from Linux.

Profile against the current implementation, not an imagined ideal or a microbenchmark substitute. Preserve an immutable original baseline and identify each candidate's exact parent commit plus retained-change set. After accepting a change, rebaseline later candidates against that new current implementation; F01 also compares the final combination with the original baseline. Benchmark exact commits, or retain a sanitized patch and hash sufficient to reproduce dirty code.

Run repeated baseline trials before candidate trials; alternate/randomize paired baseline and candidate batches, isolate one change, and retain seeds/sample counts. Match effective settings, authority stores, projections, catalog bytes, event payloads, session history, diagnostic/audit state, and process boundary. Normalize only explicitly volatile metadata during equivalence checks. Include steady-session lifecycle workloads rather than only fresh-session events. Start with five batches of 100 steady-state events per arm and 20 independent process launches per arm; allow one predeclared doubling of batches if inconclusive, then defer rather than sampling until a desired result appears. Never include fixture/config creation in event timing. Profile separately for attribution, not as acceptance latency. Compare baseline-to-baseline variance and report inconclusive results honestly. Use a small named performance subset per candidate; reserve the full correctness matrix and combined measurements for consequential changes and F01. Distinguish engine, launcher, real-host, and native-OS results; unavailable hosts limit those claims rather than indefinitely blocking Linux-scoped findings.

Milestones:

- M0: baseline/harness review before optimization.
- M1: diagnostics/catalog correctness review, privacy and failure-path check.
- M2: independent review after each performance candidate, before retaining it.
- M3: retrieval labels and holdout design reviewed before tuning.
- M4: deterministic vs optional semantic decision using held-out results.
- M5: combined accepted changes, full regression suite, documentation, and handoff review.

At each milestone update the ledger, results, failed hypotheses, and smallest next step. Commit significant accepted local changes with explicit file staging. Never push, open a PR, or merge without separate authorization.

## 6. Concrete execution tasks

The following are bounded work packages, not promises that every experiment will pass. Split each into test, red verification, minimal implementation, green verification, measurement, and decision/review substeps; keep individual actions small.

### Task E00: Preserve a reproducible baseline

Files: create the ledger, benchmark tool/test, results directory; link existing assessment rather than replacing it.

1. Verify branch/HEAD/dirty state and repo instructions. Record existing user edits without resetting them.
2. Run the full suite and direct CLI help. Capture results as observed; do not assume the prior count remains current.
3. Write failing benchmark-contract tests for result validation, fixture isolation, repeatable workload setup, and sample summaries.
4. Run the focused tests red, implement the smallest runner/report code, run green.
5. Run baseline workloads and baseline-repeat trials, including actual launcher startup; keep ZA4Mods source hashes unchanged.
6. M0 review: confirm results are comparable and no runtime behavior has changed. Commit the harness/ledger/results locally.

Commands (new targets are to be created during execution):

```sh
rtk uv run python -m unittest discover -s tests/session-learning -p 'test_*.py'
rtk uv run python -m unittest discover -s tests/session-learning -p test_retrieval_benchmark.py -v
rtk uv run python tools/session-learning/benchmark_retrieval.py --help
uv run python plugins/mullans-productivity/skills/session-learning/scripts/session_learning.py retrieval-diagnostics --help
```

Expected outcomes: full current suite green; new tests first fail for the intended missing runner/validation behavior, then pass; benchmark reports real samples and isolation coverage. The benchmark CLI should be kept minimal; choose explicit options in its test contract, not a large framework.

### Task E00-a: Repair path normalization exposed by baseline collection

The original E00 paired run was rejected because different absolute fixture-root tokens changed production lesson scores despite identical catalogs. The user approved fixing the underlying skill while deferring user-store redesign. This is a correctness change, not an output-preserving speed optimization. Preserve the original source baseline and invalid-run evidence; publish no gain claim from incomparable outputs.

Files: engine tool-input preparation/path extraction/scoring, focused new regression tests outside the skill, and ledger/results. Prepare a consistent scoring view once per invocation: recognized in-project path values become project-relative, ordinary descriptive text remains meaningful, external paths are not misrepresented as project files, and raw tool requests remain unchanged. Reuse path conversion with real containment checks; account for event working directory without assuming process CWD. Do not broadly rewrite arbitrary commands/source/prose or add per-lesson filesystem work. Both current authorities consume the same normalized event view; do not change store selection, precedence, delivery policy, or other planned optimizations.

Use TDD to demonstrate clone-location independence and absolute/relative equivalence, test nested invocation directories, external paths, similarly named siblings, missing files, unchanged inputs, and direct-score compatibility. Review symlink/native-path behavior and document limits rather than claiming untested cross-platform support. Sequential specification and quality reviews precede retaining the repair. Then rerun E00 on fresh fixtures against the exact current implementation. Keep P01's later event-preparation performance hypothesis distinct from this necessary repair.

### Task D01: Disclose omitted candidate details in summaries

Files: modify `scripts/session_learning_extensions.py` within the skill; test `tests/session-learning/test_retrieval_diagnostics.py`; operational reference `references/configuration-and-activity.md`.

1. Add a case exceeding the candidate-detail cap; assert a summary-only report aggregates valid records' `decisions_omitted` without returning event details or changing any files.
2. Run focused diagnostics tests red.
3. Add the aggregate in the existing inspector/report path; preserve reason counts and bound semantics.
4. Run green, privacy/read-only tests, and inspect the activity summary. No new automatic context.
5. Record overhead if measurable; accept for explicit coverage correctness, not for speed.

### Task D02: Make concurrency and isolation guarantees permanent

Files: `tests/session-learning/test_retrieval_diagnostics.py` only unless a reproduced defect requires production repair.

1. Add real concurrent-writer tests using isolated data directories and reduced segment bounds, checking retained JSON integrity, caps, rotation, and cross-project isolation.
2. Exercise collector lock timeout without making exact event retention or losslessness an assertion. Keep stress loops bounded and use stable synchronization, not arbitrary sleeps.
3. Test malformed tails, write failure, disabled collection, and read-only inspection continue to preserve hook output.
4. Characterization tests may pass immediately; that is correct for coverage of existing behavior. A newly discovered bug needs its own failing reproducer before a fix.
5. Repeat focused runs to check flakiness. Document POSIX/native-Windows limitations. M1 review with D01/C01.

### Task C01: Prove catalog regeneration and expose fallback accurately

Files: engine `scripts/session_learning.py`, extensions only if needed, `tests/session-learning/test_session_learning_commands.py` or a focused new `test_retrieval_catalog_lifecycle.py`, diagnostics tests, maintainer assessment.

1. Add disposable-clone-style fixtures: canonical records and human index present; ignored retrieval catalog absent.
2. Verify fallback and normal catalog paths emit identical guidance for equivalent canonical state, without source mutation.
3. Add a failing reproducer for malformed normalized lesson structure (including wrong statement/trigger types), then implement the approved narrow structural validation before derived writes. Do not require a whole-store evidence/relationship audit. Test explicit `rebuild-index` reconstructs the whole catalog, a second rebuild is byte-idempotent, and invalid sources leave existing outputs unchanged. Measure validation/rebuild overhead separately from hook latency. Preserve the current explicit empty-store error and project/local authority handling.
4. Characterize stale-but-valid catalogs after branch/file changes: document what the hook can and cannot detect cheaply. Do not promise source freshness from formatting checks or a catalog fingerprint.
5. Add a failing diagnostic test for bounded catalog-source/health metadata (project and local separately: loaded, missing/fallback, invalid/fallback, blocked/unknown as applicable). Design backward-compatible inspection of existing schema-v1 records before changing the strict event key set; test old and new records together. Distinguish historical source selection from current health, neither of which proves freshness. Cover absent, empty, and nonempty transaction directories separately; do not silently change their current fallback behavior. Store categories/counts only, never paths, content, or exception text.
6. Implement only enough metadata plumbing to explain the actual selected source without extra source scans. Run green and compare outputs.
7. Measure missing vs rebuilt latency and the metadata overhead. Full canonical freshness checks belong to explicit audit, not every event.

### Task C02: Decide the smallest catalog lifecycle mechanism

Files: `references/configuration-and-activity.md`, relevant setup/installation docs discovered during execution, engine CLI help/tests only if necessary.

1. Trace actual setup and authoring paths; distinguish an absent lifecycle step from a documented one users missed.
2. Trial the existing explicit `rebuild-index` and `audit` workflow on a disposable clone. Inspect tracked `index.md` changes and source integrity.
3. Prefer documenting a post-clone/setup initialization step and on-demand health inspection. If a new setup action is truly needed, specify explicit scope, consent, transaction/failure behavior, and tests before implementing it.
4. Keep `.gitignore` and read-only hooks. Do not rebuild the original ZA4Mods checkout during this experiment.
5. M1 decision: document whether a workflow change alone suffices; do not create a new command merely to wrap a single existing call.

### Task P01: Prepare event text/tool terms once

Files: engine `_lesson_score`, caller in `_handle_hook_event_unlocked`, relevant existing retrieval tests, benchmark tool/results.

Execution finding: accepted E00-a already shares event text and operation tokens outside the lesson loop. Reassess this task against corrected runtime `b131659` before experimenting; do not repeat completed preparation work or claim its gain from the rejected pre-repair baseline. Only independently justified residual work should proceed.

1. Characterize exact normalization and scoring for prompt/tool events, Unicode/case, empty inputs, multiple triggers, path matching, and score ties. Preserve existing supported direct-call surface where tests/scripts rely on it.
2. Add the test that fails for the intended new preparation behavior (for example bounded normalization calls per event rather than per lesson), alongside public output-equivalence tests; do not overfit incidental helper structure.
3. Move repeated event-only preparation into the event workflow. Avoid persistent caches, new runtime dependencies, or extra top-level wrappers without independent purpose.
4. Run focused and full suites, then isolated baseline/candidate benchmarks. Explicitly check diagnostics scores and tie order.
5. M2 decision using the materiality/noise gate. Keep or revert; retain findings either way.

### Task P02: Evaluate configuration reuse only if measurements justify it

Files: engine hook/config path and extensions `finish_hook`/`configuration` callers, extensions tests, benchmark results.

1. Keep current reads in the baseline and measure their cost first. The user agreed that a mid-hook configuration-change race is practically negligible given short hooks and rare configuration changes; do not treat that theoretical race as a blocker or build special freshness machinery for it. If savings warrant an experiment, define one consistent configuration snapshot per invocation, with changes taking effect on the next invocation. Check for concrete contradictory requirements, not hypothetical timing alone.
2. Add tests for consent/config precedence, drafting toggles, disabled retrieval, session boundaries, and unsupported events using the same snapshot.
3. If snapshot semantics are compatible, pass existing values through the orchestration; do not add cross-event state or implicit global caches.
4. Run red/green for the new contract, full tests, and the independent benchmark arm. Review exception behavior and source/error reporting.
5. M2 retain only for justified simplification or repeatable material benefit; otherwise defer/revert.

### Task P03: Avoid redundant catalog fingerprint serialization

Files: catalog loader/fallback and hook in engine; `record_retrieval_diagnostics` in extensions; diagnostics/catalog tests; benchmark results.

1. Establish fingerprint meaning across both authorities, absent/invalid catalogs, normalized fallback, ordering, and equal-content views. Current fingerprint identifies the combined loaded view, not a canonical-store revision.
2. Test determinism and change detection for each relevant input. Ensure an explicit representation/version change does not make old diagnostic records unreadable or silently equate incompatible fingerprints.
3. Prototype reuse of already-read canonical bytes/hash inputs. Preserve formatting validation and exact-source snapshot consistency. Do not trade correctness for a cheaper hash or skip validation.
4. If maintaining the current meaning requires more plumbing than the gain warrants, reject the experiment. A changed representation needs explicit versioning/tests and a documented advantage.
5. Benchmark diagnostics on/off, catalog/fallback, small and mid-size pools. M2 review and retain/revert independently from P01/P02.

### Task R01: Build a labeled, held-out retrieval evaluation

Files: `tests/session-learning/retrieval_corpus_fixtures.json`, `test_retrieval_corpus.py`, optional separate `retrieval_evaluation_cases.json`, assessment/ledger.

1. Review all existing exploratory pairs for whether an additional reminder is actually useful. Distinguish positive, redundant-safe-action, negative, and ambiguous cases.
2. For each case label expected intervention, applicable lesson(s), forbidden lessons, evidence/scope, event stage, acceptable silence, and rationale. Labels are human/reviewer judgments, not fabricated historical outcomes.
3. Have an independent reviewer inspect ambiguous labels before tuning. Resolve or exclude ambiguity rather than count it as a miss.
4. Add representative synthetic adaptations from more ZA4Mods themes, near-topic negatives, exceptions, and prompt-to-tool sequences. Preserve provenance without copying raw transcripts/private prose.
5. Freeze development/holdout membership and case revisions before tuning. Split related scenario families, paraphrases, and session sequences together; wording variants of a tuned scenario are not independent confirmation. Holdout cases must not be used to choose triggers or thresholds; an independent reviewer can author/seal them. If held-out failures drive changes, retire that set into development and reserve fresh holdout cases. The user approved fresh semantic confirmation: R03 must use separate fresh confirmation cases for its locked candidate, not claim independent validation from R02's exposed holdout. Exposed cases remain useful exploratory paired comparisons. Record seeds/generation specifications durably.
6. Test the evaluator itself and retain current contracts separately. Existing `word-overlap-is-not-a-trigger` behavior is a policy boundary, not something to erase merely to improve a score.
7. M3 review; record target/negative denominators, label uncertainty, and baseline outputs.

### Task R02: Compare bounded deterministic remedies first

Files: development-only fixture variants/evaluator/results; production scorer only after a reviewed winning candidate exists.

1. Compare existing matcher against scoped trigger aliases, corrected path patterns, and a bounded lexical candidate strategy independently. Fixture-only improvements are not evidence that runtime architecture must change.
2. Evaluate development cases, near-topic negatives, exceptions, and realistic tool paths. Report actual extra context characters/emissions and runtime cost.
3. Lock the candidate, then run held-out evaluation once. No threshold tuning on the holdout.
4. Separate content refinements from changed runtime matching policy. Real canonical lesson updates require their normal explicit evidence/promotion workflow; this experiment does not authorize rewriting ZA4Mods lessons.
5. M4 accept only if useful misses improve with no invariant violation and acceptable irrelevant emissions/context cost. A negative/inconclusive decision is a valid deliverable.

### Task R03: Decide whether a semantic experiment earns its cost

No embedding runtime in the distributable skill at this stage.

1. Summarize residual useful misses after R02 and why simpler remedies fail.
2. Estimate local storage/runtime/model lifecycle and engineering burden, then request approval for a concrete model/dependency/download and offline-only experiment if justified.
3. Only if approved: use a pinned local encoder, no external processing, compare exact vector search with the development cases and deterministic delivery rules; select/lock the candidate before opening fresh semantic confirmation cases reserved under R01. Report exposed-case comparisons as exploratory and fresh-case confirmation separately. Record cold/warm latency, memory, disk, rebuild cost, stale-index/deletion handling, precision and context cost.
4. Do not infer benefit from lesson count or storage arithmetic. No ANN service, persistent worker, background canonical learning, or automatic hook integration without a separate architecture decision.
5. Record reject/defer/advance and explicit reconsideration conditions. Shipping semantic retrieval is a later decision, not an automatic consequence of an encouraging offline result.

### Task U01: Correct the home-directory lesson store model (later)

User-confirmed intent: general lessons live in a shared user-level home store and are available across projects; project-specific lessons live in the corresponding project store. A lesson may record its origin project as provenance without being restricted to it. Existing path-hashed personal project silos are not the intended long-term model. Do not add an unnecessary permanent private-project tier.

This is deliberately separate from E00-a. Before implementation, inventory old personal partitions and design a stable general store, authoring/routing rules, retrieval from general and project stores, precedence/equivalence/conflict handling, catalog lifecycle, schema compatibility, and bounded diagnostics. Migration must not silently globalize old project-specific lessons: classify/reconcile with explicit acceptance, preserve evidence/provenance/conflict history, retain rollback, and keep private guidance out of repository projections. Tests must cover cross-project availability of general lessons, isolation of project-only lessons, clone-location independence, migration/idempotence/failure handling, and unchanged hook privacy and cost bounds. Record decisions in the ledger and request input on consequential migration choices before acting.

### Task F01: Combine only accepted changes and preserve learning

Files: ledger/results, existing assessment/validation reports, `docs/session-learning/architecture.md`, runtime `SKILL.md`/references only where user-facing behavior changed.

1. Combine accepted experiments in order and rerun the entire workload matrix; individual wins can interact or disappear.
2. Run full session-learning tests, direct CLI smoke tests, launcher checks/performance tests, and `git diff --check`. Exercise setup/rebuild/failure paths on disposable fixtures.
3. Independent spec-compliance review, then code-quality/privacy/performance review. Fix confirmed defects with regression tests and rerun affected milestones.
4. Update one decision ledger and link durable result records. Preserve rejected alternatives, limitations, next actions, and native-host coverage. Replace stale exploratory claims rather than stacking contradictory reports.
5. Persist operational lessons in skill references only after evidence/review; keep raw experiments, profiling notes, and implementation plans outside installed skill resources. Do not create canonical learning records just because an optimization succeeded.
6. Commit accepted changes locally in reviewable increments, verify clean intended state and unchanged `main`/`dev`, report commit IDs. No push/PR/merge or live installation without authorization.

Core verification commands:

```sh
rtk uv run python -m unittest discover -s tests/session-learning -p test_retrieval_diagnostics.py -v
rtk uv run python -m unittest discover -s tests/session-learning -p test_retrieval_corpus.py -v
rtk uv run python tests/session-learning/test_retrieval_corpus.py --explore
rtk uv run python -m unittest discover -s tests/session-learning -p 'test_*.py'
git diff --check
```

Session-learning helper calls must remain unfiltered, for example on a disposable fixture only:

```sh
uv run python plugins/mullans-productivity/skills/session-learning/scripts/session_learning.py rebuild-index --root temp_linux_live_fixture/catalog-project --authority project
uv run python plugins/mullans-productivity/skills/session-learning/scripts/session_learning.py audit --root temp_linux_live_fixture/catalog-project --authority both --json
```

Expected: successful reconstruction from valid complete sources, stable second rebuild, truthful audit health, no unintended canonical changes; explicit failure/unchanged bytes for invalid sources. Actual audit findings must be inspected, not assumed green because rebuilding exited successfully.

## 7. Handoff and completion criteria

A completed evaluation does not require every idea to ship. Completion means every ID has an evidence-backed accepted/rejected/deferred decision or a concrete blocker, all accepted runtime changes meet their gates and combined regression checks, and unresolved work has an owner/next action/reconsideration condition.

At interruption, update the ledger with current experiment, branch/commit, last successful and failed commands, files changed, pending review, result paths, and exact next step. Never rely on chat history or scratch artifacts alone. The ledger/results are the durable record; operational references contain only the portions that earned persistence.

Execution order: E00 -> D01/D02/C01 -> C02 -> P01 -> reconsider P02/P03 only after their gates -> R01 -> R02 -> R03 decision -> F01. Corpus labeling may run alongside performance work with separate file ownership; do not concurrently benchmark noisy competing workloads or mutate production scorers while another experiment is collecting acceptance measurements.

## 8. Review disposition and confirmed configuration decision

Two independent plan reviews identified the rebuild-validation gap (independently reproduced in memory by the parent), fingerprint-representation mismatch, configuration snapshot semantics, strict diagnostic-record compatibility, and experimental-design refinements. The user approved the narrow pre-write structural repair, fresh semantic confirmation cases, the explicit tail-latency tolerance, and profiling against the current implementation. These approvals do not authorize new per-hook source validation, a whole-store audit, or semantic model installation. P01 is the strongest plausible performance candidate; P03 is lowest priority and conditional.

P02 is settled for the baseline: preserve current reads, measure their cost, and consider reuse only if the benefit warrants an experiment. The user considers a configuration edit between reads practically negligible unless deliberately orchestrated, because hooks are quick and configuration rarely changes. No evidence establishes intentional immediate mid-invocation revocation. One snapshot per invocation is a reasonable experimental contract, with changes effective on the next invocation, unless a concrete conflicting requirement is discovered. Do not use this hypothetical race to block evaluation or justify a hybrid freshness mechanism. Defer for lack of demonstrated benefit, not an unsupported consent-safety claim. Future open questions must have one clear explanatory paragraph, explicit options, a recommendation, and its justification. No implementation begins as part of this planning amendment.
