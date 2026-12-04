# Interrupted store migration resumption Implementation Plan

> **For Hermes:** Use subagent-driven-development skill to implement this plan task-by-task. Independent plan review and remediation precede implementation; after implementation require independent static SPEC, then independent static QUALITY. The author of this plan is not its independent reviewer.

**Goal:** Resume the same approved migration safely from a closed preparation, exact published-but-unrecorded state, or positively identified interrupted transaction, preserving sources and earlier completed stores.

**Architecture:** Extend the existing migration's private, original-derived progress acquisition with a narrowly closed recovery entry. Under private-outer/selected-canonical-inner ownership, independently classify real state before effects; either retry through the existing guarded forward path, finish only missing private completion bookkeeping, or validate the entire selected transaction before rolling it back and retrying. Recovery remains a subpart of ONE migration feature, not a new general repair service.

**Tech Stack:** Existing Python/stdlib, original-baseline preparation, 13-field preparation/seven-field completion protocols, POSIX directory-FD locks and engine journal v1. No dependencies, persisted files, trust anchors or canonical schema changes.

---

## 1. Authority, scope and retained evidence

Binding sources are `docs/plans/2026-12-02-session-learning-coordinator.md` §4.3, §7, remaining C4 recovery and C5; `docs/plans/session-learning-migration-progress.md`; and `docs/session-learning/evaluation-results/u01-migration-store-coordination.md`. The old blanket test ladders/timeouts do not override current risk-based verification.

Accepted repository baseline supplied for this task: branch `feat/session-learning-retrieval-diagnostics`, commit `cee6eb0a5833de55d4e081c0bee767e82f6c2639`. The accepted single full checkpoint is **996 tests / 3700.952s / exit 0**, process `proc_b53baa6c7362`. Reuse it for unchanged contracts; **do not rerun it** or describe it as recovery implementation/evidence. This planning task read source only and writes only this document; it imports no code, runs no tests/experiments/inventory/hash/count probes and stages/commits nothing.

Implementation authorization already exists contingent on independent plan review/remediation. Routine choices below require no repeat user approval. Repository implementation and synthetic-fixture verification do not authorize installed-skill changes, actual-store initialization/migration, installation, publication or push. Protected user-owned `AGENTS.md` is outside scope; keep its bytes and staging state unchanged. Main/dev and historical evidence/frozen benchmarks remain untouched. The parent alone owns ledger/report disposition and eventual staging/commit decisions.

Assurance remains **Option A: trust selected current verified metadata**, not authenticated historical metadata. Prove current exact state and same-invocation stability; do not claim detection of an unobserved edit reverted before acquisition. Quiescence of old and new writers remains required. Guarantees cover **process interruption on Linux/POSIX with kernel/filesystem alive**, not power/kernel/storage failure, hostile ancestor races or native Windows/macOS. Existing core rename/file-fsync behavior gains no stronger durability claim from private fsyncs.

## 2. Actual gaps and dependency map

Here `S/` means `plugins/mullans-productivity/skills/session-learning/scripts/`, `T/` means `tests/session-learning/`. C/B/M/E refer respectively to coordinator/import/migrate/engine files listed below. These aliases name code only; user-facing stores remain **user store** and **project store**.

| Current source seam | Established behavior and recovery gap |
| --- | --- |
| C `session_learning_user_store_coordinator.py:_authority_inputs:682–719` | Independent external assertion, retained/external equality, original asserted locator, exact retained RAW and action checks already exist. Original missing/changed path is usable only for `resume` with explicit retained-copy permission. New fixed recovery authority wrapper must preserve this chain, not derive the original locator from mutable job metadata. Existing physical prefix acquisition also checks retained assertion for `apply`; preserve existing apply-authorized job creation, do not manufacture a new resume-only job protocol. |
| C `_derive_writing_store_prefix:1414–1536`, `_acquire_writing_store_prefix:1572–1634`, `_acquire_store_progress[_preparation]:1691–1699` | Closed mixed completed prefix and exactly next prepared row exist. Prepared physical closure allows only `prepared.json`; a legitimate completion file with still-prepared summary currently fails. Pure derivation is not ownership/world proof. Keep old clean/finite readers strict and introduce a fixed recovery-specific closure, not caller-supplied phase/reader permission. |
| C `_closed_prefix_prearm:1079–1122`, `_prefix_evidence:953–1055`, `_prefix_completion:1171` | Reconstruct all originals and deterministic changes/journal/backups, exact prepared RAW and logical completion. Before/after manifests include every original baseline and preceding names, including no-write stores. Reuse these; never capture today's mixed/poststate as a new original. |
| B `session_learning_user_store_import.py:_coordinate_stores:851–958` | Holds one private owner, observes only clean progress, chooses exact next store and releases canonical ownership between stores. Its initial `_observe_store_progress` rejects prepared state, so `action='resume'` currently does not implement interruption recovery. Existing clean completed reentry is already accepted, not new recovery work. |
| C `_held_store_completion:2905–3180` | Computes new prearm/UUID, creates scaffolds, acquires actual selected FD, persists preparation, yields guarded callbacks, then writes completion/summary. It cannot simply reenter a retained preparation: it expects a clean prefix and creates new immutable evidence. Factor the substantive held forward/completion body; add adoption only through freshly proved recovery ownership, not a permission flag exposed to callers. |
| B `_active_journal_body:1056–1143`, `_verify_held_store_active_journal:1280–1322`; M `session_learning_user_store_migrate.py:_active_transition_body:1534–1579` | Positive live ACTIVE proof expects every candidate at its afterbytes and actual engine descriptor. It is not a mixed-state recovery validator; do not forge `_ActiveFileTransaction` from disk and call it live evidence. Reuse deterministic journal/backup derivation and full-world comparison through private checked acquisition instead. |
| M `_validate_transition_world:1379–1451`, `_destination:285–352`, `_build_plan:910` | Whole transition/original review already uses closed baselines. The tree reader covers initial inventories, repeated receipt inventories and transaction-subroot queries, but `_destination` reads context directly at 343–349. Mixed project instruction files therefore need a narrow private context acquisition seam as well as tree acquisition; a tree overlay alone cannot prove a mixed project store. This is an inseparable validation dependency, not authority to replace real source reads or weaken public validation. |
| B `_physical_transition_world:481–563`, `_writing_prefix_prewrite:1154–1190`, `_writing_prefix_clean:1248–1261` | Existing proofs compare real complete sources, retained endpoints, context and all completed stores. Physical context/file checks still read disk, so do not pass a baseline-projected logical tree to this helper and pretend it validated mixed physical bytes. Factor/use its actual descriptor checks with the independently validated mixed expectation, while retaining all other roles unchanged. |
| E `session_learning.py:_apply_guarded_file_transaction:1320–1363`, shared `_apply_file_transaction:1366–1468` | Guarded entry refuses any preexisting transaction entries, including no-op requests. Journal generation is all backups in sorted effective order, then exact journal, then replacements, callback, cleanup. Exclusive selected directory creation is outside cleanup boundary. Keep forward semantics/defaults unchanged. |
| E `recover_transactions:1471–1521` | Generic recovery deletes a directory without a journal and restores entries incrementally while parsing. It neither proves a selected job nor validates all entries/current mixed state before mutation. **Never call it from migration recovery**, even after a marker match; use a narrow selected-transaction executor after complete preflight. Ordinary producer behavior remains unchanged. |
| E `_atomic_write_bytes:1119–1135` | Random adjacent `.tmp` files can survive a process kill before rename; cleanup can also stop halfway. Such extras/partial metadata are not a recognized closed transaction. Preserve them and block, rather than promising every possible killed-process state is automatically recoverable. |

Existing tests to compose, not subclass/import as discovered TestCases: `T/test_user_store_migration_coordination.py:StoreFixture`, `T/test_user_store_migration_progress.py:NextStorePublicationTests` helpers and the qualified fixture modules they compose. Use module-qualified helper composition with cleanup registration. Produce preparation and interrupted states through real owners/core; pure malformed-map tests may edit synthetic metadata with recomputed enclosing digests to reach deeper gates.

### Important compatible identity dependency

Prepared `expected_before.journal.target_identities` record original **pre-replacement** file inodes. A rollback uses atomic replacements and can legitimately change them; the existing ACTIVE comparison at B 1085–1089 would reject a fresh retry descriptor if reused unchanged. Do not rewrite immutable preparation to record new inodes or waive actual-FD checks. In the new recovery-only held route, after exact beforebytes/absence and all original directory/source/ownership pins are proven, capture fresh current target identities in invocation memory, repeat them immediately before core, and compare the actual new engine descriptor to those observations. Continue comparing the exact journal/backups/changes to original-derived persisted evidence. Existing live publication paths retain their persisted-invocation identity comparison. This distinguishes original byte authority from the identity of a fresh retry's actual IO; it adds no persisted trust anchor. The same rule handles a no-journal beforestate left by a successful automatic rollback. Tests must reach this boundary with an originally existing file, not only newly added outputs.

## 3. Minimal deliverable: one cohesive implementation task

### Task 1 — Resume exactly the selected interrupted store, then continue existing ordered migration

**Objective:** Add one internal locator-only resumption path with coupled closed readers, physical owner, mixed-state proof, selected rollback, forward reuse and private completion. These pieces are not independently useful publication permissions and must land together. Do not dispatch one helper/phase per feature or require another full-suite checkpoint per phase.

**Implementation owner:** One designated worker owns runtime/tests and all bounded targeted executions. Parent dispatches independent plan review before implementation, then sequential independent static SPEC and QUALITY after actual evidence. Reviewers and parent do not repeat passing worker tests by default.

**Exact files:**

- Modify `S/session_learning_user_store_coordinator.py`: fixed recovery closure/authority, existing-owner acquisition from verified preparation, shared held forward/completion IO and phase-appropriate finalizers.
- Modify `S/session_learning_user_store_import.py`: locator-only resume controller integrated with `_coordinate_stores` for `action='resume'`, independently checked mixed-world acquisition, reuse of existing forward publication/completion machinery and uncertainty tracking.
- Modify `S/session_learning_user_store_migrate.py` narrowly: internal checked mixed tree/context acquisition through `_destination`, `_build_plan`, `_validate_transition_world`; public/default readers and ordinary ACTIVE proofs remain strict.
- Modify `S/session_learning.py` narrowly: private selected rollback executor using the existing atomic restore/unlink primitives, not a general recovery-policy flag or changed ordinary API. Share a small internal restore primitive only if this avoids duplicated IO while preserving ordinary behavior and journal protocol.
- Create `T/test_user_store_migration_recovery.py` with the selectors in §6. Existing test files need no edits unless extracting a minimal non-discovered helper is genuinely necessary; retain all existing assertions.
- This plan is the only file created by its author. Worker reports and parent ledger updates are later parent-assigned artifacts; do not edit historical reports.

### Step 1 — RED semantic boundaries with actual producer states

Add the first three end-to-end selectors in §6 and relevant pure closed-layout cases. Generate the real prepared state by interrupting after durable preparation and before core, not by fabricating a receipt or controller capability. For real crash cases, a test-owned child stops at an explicit handshake after an actual authoritative operation; parent snapshots the synthetic fixture, terminates only that child, waits/reaps it, then calls the normal resume entry. Exceptions that run engine `finally`/rollback are not substitutes for surviving journal evidence.

Run only the new reproducer(s) with §6 environment before implementation. Genuine RED is current `action='resume'` rejecting valid prepared/missing-bookkeeping/owned-journal state, or failure of the newly specified composition after minimal entry exists. A missing proposed helper alone is not proof of the semantic defect; imports/environment failures do not count. Existing refusal controls may be first-run GREEN characterization; record that honestly.

### Step 2 — Closed recovery request and private evidence acquisition (read-only until owned)

Proposed APIs below are names for implementation review, **not existing callable APIs or CLI commands**:

```python
# Same independently bound locator shape as existing coordination; no caller
# destination, order, originals, journal descriptor, reader, phase or lock flag.
def _resume_stores(*, original_raw, approved_plan_file_sha256, home_dir,
                   job_id, authorization_file, action): ...

# Fixed internal authority/acquisition wrappers, used only by owning controller.
def _acquire_store_recovery(*, home_dir, job_id): ...
def _revalidate_store_recovery_authority(*, home_dir, job_id,
        approved_plan_file_sha256, authorization_file, action): ...

# Internal executor: controller has already acquired actual ownership and fully
# checked every target/metadata entry; executor rechecks the captured observation
# before its first effect. A constructible observation is never public authority.
def _rollback_owned_file_transaction(*, checked): ...
```

The ellipses denote the ordered substantive implementation specified here, not permission to land stubs. Use a held-body function rather than public nested lock reacquisition. `_resume_stores` requires `type(action) is str and action == 'resume'` before authority lookup/ownership and validates identifiers/argument types before constructing paths. `_coordinate_stores` may delegate its resume branch to this owning controller, sharing its current private-held clean loop internally, never recursively flocking another FD. Apply and finite user/first-project/next-store publishers remain strict for interrupted entry.

Acquire external assertion/retained original exactly with `_authority_inputs` behind the fixed reader. Reconstruct J0 with original authority, initial ready bytes and original directory bindings. Independently derive every completed pair/no-write row and all original manifests through the current codecs, prefix order, sequence, full original review, exact referenced-blob union and bounds. At most the exact next writing store may be selected; reject later prepared rows, holes, inverse/rollback/history/control states and unknown phases.

Admit only these closed private shapes:

1. Existing clean C1/pristine/mixed/all-complete progress: unchanged current behavior; continue or verify no-op via existing clean loop.
2. Completed prefix + exact next `prepared` row, exact `prepared.json`, all referenced originals/blobs; no selected completion file.
3. Same prepared summary with the exact deterministic selected `committed.json` already present. Validate it using `_prefix_completion` and exact prepared RAW; this known completion-file/summary gap permits summary-only closure **only after exact canonical afterstate/no-journal proof**.
4. Existing exact completed summary + corresponding completion file: ordinary verified prefix, no replay/rewrite.

No arbitrary extra-file allowlist: exact physical closure also checks permissions, single-link/no-follow files, directory identities/fanout and initial ready bytes. Missing preparation/blob, wrong completion, partial immutable writes, `.job.json.*` remnants, orphan scaffold/prearm directories and unreferenced blobs fail closed. A prepared completion file plus before/mixed state is not a valid intermediate state. The accepted canonical mkdir→durable-prearm gap remains maintenance-only; this work does not invent provenance for it. No-write private summary interrupted before replace with an extra temp likewise blocks; exact replaced valid summary is already clean progress.

Capture invocation-local full authority RAW, summary, preparations/completions/blobs, physical identities and independently derived expectations. Later reads must equal the captured exact closure or a specifically derived own successor; a fully rehashed replacement during the invocation cannot become a new baseline. Retained-copy original-path status remains checked through the actual final phase.

### Step 3 — Acquire real selected ownership without creating/adopting directories

Under one actual C `_ownership(_base(home))`, select the next writing store from the verified original order and prefix. Validate its saved `lock_binding`, original anchors and every owned-directory row against `_owned_lock_binding`/`_check_completed_store_bindings`, including all-role alias/overlap/source-only checks. Do not pass an arbitrary union as single-store proof. On recovery all required prepared directories must already exist with their recorded identities; **no creator, mkdir, initializer or scaffold repair runs**.

Acquire the actual selected canonical FD using the existing checked POSIX lock machinery: user canonical store for user store; project root for project store. Validate `fstat(fd)` against saved binding and fresh path before yielding and at pre-mutation/final boundaries. Keep private outer and canonical inner ownership through classification, rollback/forward callback/cleanup, private completion and normal real-world terminal proof; release selected canonical ownership before advancing another store. Do not hold canonical ownership while acquiring acceptance/configuration locks. Matching content or a reopened second descriptor does not prove ownership of the locked inode.

Repeat full authority/private closure, all source bytes/history/receipt/reference-only/configuration-owner pins, initial-ready and entire completed-prefix proofs **inside** ownership before classifying any selected mutation. Sources remain real even for source=destination. Do not call the clean observer on a mixed world and suppress its blockers.

### Step 4 — Classify exact real canonical state and prove every mixed entry before mutation

Derive selected before/after bytes, complete inventories, context surfaces, marker, journal bytes, effective sorted entries, backup indices and permitted owned directories from original baselines and the current verified preparation. No caller supplies expected afterstate. A selected marker is one derived output, not independent recovery authority.

| Real selected state, with all other stores/sources exactly proven | Authorized action |
| --- | --- |
| No journal/metadata; complete exact beforestate and no own marker | Retry existing preparation through shared guarded forward body. Do not create another preparation/UUID or skip the store. |
| No journal; exact complete afterstate/context/own marker/graph | Finish deterministic missing completion and/or summary only. Fail-on-call spies must prove zero canonical write/unlink/transaction/recovery/mkdir calls. |
| Exact selected pre-armed full journal and backups, each protected output at its permitted exact before OR after bytes/absence | Validate all rows and entire world, then roll back only this transaction; prove exact beforestate; retry. Even all-after with a surviving own journal follows rollback/retry, not lost-return completion. |
| No `journal.json`, selected directory contains exactly an allowed prefix of complete expected backups, complete beforestate/no marker | Prove pre-write interruption from actual engine ordering; remove only that validated selected metadata, preserving original transaction-parent semantics; prove beforestate and retry. Empty prefix is allowed; missing backups are allowed only as a legal backup-emission prefix before journal publication. |
| Anything else | Maintenance blocker; preserve every byte/node, no guessed repair, generic recovery, compensating rollback or canonical replay. |

For a **full journal**, validate its exact raw bytes against the prearm journal blob, schema/types/order/path spelling, transaction ID, root/store/confinement, effective-only change set, backup indices/hashes/raw bytes and exact directory/file set. Backups for absent originals do not exist; gaps in backup names follow sorted effective indices, not a dense independent counter. No missing backup is acceptable once `journal.json` exists. Validate readable/searchable real directories, regular single-link metadata, symlinks/hardlinks and no metadata overlap/escape. Enumerate every row first; an invalid final row must result in zero restoration of earlier valid rows.

For **pre-journal backup prefix**, derive the legal emitted backup filename sequences from E 1396–1421, including absent-original entries which emit no file. Every present backup must be complete original bytes. The directory may contain only that prefix: no journal, partial backup, arbitrary skipped expected backup, random atomic temp, foreign file or nested directory. Require complete unchanged canonical beforestate/context/no marker. Never invoke generic missing-journal cleanup. If provenance or engine ordering cannot establish one of these conditions, block.

For **mixed outputs**, enumerate the complete real selected store **and** protected project context, not just changed targets. Each effective file is exactly one original-derived side, including deletion/absence only where that side permits it. Equal-before/after candidates and all unrelated files/receipts/import markers/configuration/context remain exact. Required parent topology is original plus precisely recorded owned directories; reject extra/missing nodes, unapproved record/reference bytes and alternate changed/missing targets even if a marker is intact. Permit transient reference incompleteness caused solely by this independently verified before/after mixture: sorted target publication can write a new case before its referenced new lesson, and selected rollback can likewise pass through a temporary incomplete graph. The complete original graph and independently derived complete after graph must both validate; validate the actual complete graph again after restoration and publication. Do not apply complete-current-graph closure as an admission requirement to the proven mixed state. Unrelated records and pinned source endpoints remain exact; this is not permission for unapproved references or a logical projection to stand in for physical proof. Verify real file descriptors/raw bytes, current identity/mode observations and all pinned directory identities; repeat observations before the first destructive operation. Never infer ownership from a sole plausible journal name.

Implement a private recovery acquisition that positively proves this complete physical mixed world, then supplies a **closed logical original-baseline view** for the selected store/context to the existing whole-plan comparator. It may replace only individually verified selected transaction outputs with their approved before representation and exclude only exact verified selected metadata/owned empty scaffolds. This is validation, not disk restoration or a sampled new inventory. All source files/endpoints remain real; unrelated stores/read errors remain untouched. The view must be rebuilt/verified at **every** `_build_plan` inventory, repeated receipt and `.transactions` subroot query, including source-only/current-link dispatch.

Because M `_destination` reads context outside `_tree_reader`, add a private optional context acquisition seam propagated through `_build_plan`/`_validate_transition_world` with unchanged real-IO default. Recovery-only callback must return only fully verified selected before-context; unrelated roots use real context acquisition. Do not expose the callback on public plan/validate/resume signatures. Keep original review, canonical compatibility, graph, history bindings and blocker/error channels unchanged. Likewise perform actual mixed descriptor/context verification before invoking any logical projection; the physical helper's original-byte reads cannot validate a mixed file by fiat. Share the existing physical checks narrowly rather than copy a second planner. Test drift after an earlier positive query and a source=destination case to show these seams cannot hide foreign writes or project context changes.

### Step 5 — Selected rollback, exact beforestate and existing forward reuse

The proposed E executor is private and selected-only: no home/store scan, no generic `recover_transactions`, no cleanup based solely on missing journal. Before its first effect recheck the complete captured transaction observation under the held owners. Restore exactly approved effective targets in the engine-compatible reverse order using retained validated original bytes or unlink originally absent outputs, skipping entries already exact beforebytes where possible. Never restore source files, earlier stores, entire directories or arbitrary snapshots. Keep full validated journal/backups until every target has been restored and exact whole beforestate has been proven. Preserve original exception causes and evidence on any IO/validation failure; no forward retry after incomplete rollback.

After restoration, repeat the real selected beforestate/context, full earlier prefix/source/world and physical pin proofs **while the own metadata still exists**, using the verified metadata exception. Remove only the validated selected transaction directory after this proof. Remove its empty transaction parent only if original approved topology requires absence; retain an originally existing empty `.transactions` parent. Recheck ordinary prepared-before proof without the journal and retained owned empty scaffolds. Canonical output directory inodes stay pinned; do not remove/recreate their roots.

Interruption while restoring leaves full journal/backups and permitted before/after bytes: next resume revalidates every entry and may retry rollback. Interruption during metadata deletion can leave incomplete backups/journal: that unknown/incomplete shape blocks; do not promise automatic progress across it. Random adjacent atomic temp leftovers also block. Cleanup errors are errors, not ignored success. No stronger persistence protocol is added merely to remove these honest maintenance boundaries.

Then reuse the existing guarded forward body with the **same persisted preparation, transaction ID, baselines and approved changes**. Refresh per-invocation target observations as described in §2; do not recapture originals or republish preparation. Call `_apply_guarded_file_transaction` once for this retry, with real ACTIVE callback verification before cleanup and all-source/other-store guards intact. Refactor `_held_store_completion` so fresh publication and recovered retry share substantive prewrite/active/after-cleanup/completion logic without exposing a caller-selected recovery bypass. Old entry paths keep their original admission and persisted identity checks.

Once the actual core cleanup returns, set outer publication tracking immediately, before any helper, readback or owning-context exit can fail. After cleanup prove full independently derived afterstate/marker/context/graph, then use existing `_prefix_completion`, exclusive completion creation if absent, temp-summary replace, directory barriers and exact readback. For an exact existing completion file, preserve its bytes/inode and write only missing summary; never recreate a missing earlier prefix reference. Preflight prospective closure before IO, derive sequence from original steps, and preserve all preceding preparation/completion/blob bytes and identities.

For the no-journal exact-afterstate branch, reuse the same held completion body but **never call guarded forward core**. Mark recovered canonical publication as observed from existing evidence, not a cleanup executed in this invocation. Distinguish prior completed outcomes, recovered exact-afterstate outcomes, actual new canonical cleanup observations and uncertain private recording in failures. An exception after publication cannot be reported as no canonical changes or definitely unrecorded bookkeeping; retain evidence, do not compensate.

### Step 6 — Pair finalizers with actual phases and continue existing loop

Supported live phases are recovery-inspected, rollback-active, restored-before, forward-ACTIVE, clean-after and completed. These are in-memory control states, **not new persisted phases**. Each normal successful exit must repeat the actual applicable proof under the same FD: restored-before for a supported retry boundary; clean-after for bookkeeping/publication; completed-prefix for loop continuation. ACTIVE, unfinished rollback/cleanup or a failed CLEAN proof cannot return success or fall back to PREWRITE. Exact private closure and inode pins are necessary but not substitutes for fresh source/world proof.

After missing bookkeeping is recorded, reacquire the exact derived clean successor and resume the existing private-held ordered loop. Preserve all original source bytes and completed user/project stores, including no-write prefix names. Do not recursively call the outer coordinator under its private lock. All-complete reentry verifies without canonical or private rewrite and still returns only `stores-complete-finalization-pending`, never whole-job readiness.

Inject raw-source whitespace drift **after the last positive body/cleanup proof**, at actual completion readback and before normal owner exit; also substitute consistently rehashed authority/prefix data. Terminal checks must catch both. Expire guards and release both actual descriptors on every path; success checks/commit IO must not mask the original exception during unwind. A failure during private replace/fsync/readback/exit may leave an actual completion or advanced summary; a later invocation classifies its exact closed state rather than guessing what returned.

## 4. Explicit failure-closed and deferred boundaries

Before any recovery mutation refuse changed/missing preparation/blob, unauthorized action/digest/original locator, changed sources or source bookkeeping/activity, changed initial-ready/config/owner/receipt/reference-only pins, changed earlier poststate, replaced original/owned root, extra/foreign journal in selected or any other declared/source-only store, malformed metadata, unknown private state, or unrelated later canonical/context writes. No marker or matching normal receipt substitutes for these proofs. Snapshot refused synthetic worlds and assert zero canonical/private recovery mutations at the intended boundary.

Later separately explicit valid receipt-backed source bookkeeping remains allowed by ordinary protocols without canonical reapplication; it simply makes this job's exact resume pins stale. Do not restore those source bytes to regain migration authority or weaken normal producer recovery/hooks to accommodate migration.

Deferred: full migration compensating rollback/inverse envelopes, readiness removal/publication/final readiness, history payload/maps/presentation/activation, final job status, public CLI, installation/live rollout and performance/final integration acceptance. Selected transaction rollback is inseparable here because §4.3 requires restoring its beforestate to retry; it is **not** C10 whole-migration compensation. The narrow private context seam, fresh retry target observations and shared completion extraction above are the only enabling behavior pulled in, justified by actual call boundaries. No stronger history authentication, global fence or new platform/durability guarantee is proposed.

No consequential new user decision is identified by this source inspection. If implementation discovers that any required proof needs a new persisted intent, trust anchor, broader source mutation, different guarantees or reordered later feature, pause affected work and return evidence/options/recommendation promptly. Ordinary internal naming/helper choices remain worker decisions subject to review.

## 5. Acceptance cases and synthetic fixture design

Use synthetic names such as `a-first`, `m-no-write`, `z-last`; publish no personal lesson/session identifiers, contents or paths. Compose `StoreFixture` and existing real current-link fixtures, with reviewed graphs/mappings before approval and independent original-baseline oracles before publication. Retain legitimate project config and initially absent standard instruction files; never preseed derived pointers, fabricate completed receipts or edit review mappings after approval to make recovery pass.

Minimum coverage, without an expensive Cartesian product:

- Real prepared/no-write retry for writing user store and project store; mixed completed/no-write prefix followed by selected writing store. Exactly same prepared RAW/UUID and original blobs survive; earlier outputs/sources unchanged.
- Exact published-after-cleanup before private receipt; exact receipt present before summary; exact completed reentry. No canonical effects/core calls in bookkeeping-only cases; missing/changed target/context/unrelated addition refuses rather than restoring afterbytes.
- Real engine journal with selected output prefix interrupted between replacements, after all replacements/marker and during rollback. Explicitly interrupt after a producer-created new case is published but before its referenced new lesson: selector 3 must prove that this exact permitted incomplete mixture passes physical admission, rolls back and retries through the actual forward path. Include an originally existing output plus a newly created output, deletion/equal candidate in pure/engine fixtures where producer-valid, sorted backup gaps and ordinary configured project context. Retry must pass real descriptor comparison after rollback-created new inodes. Both complete before/after graphs and the actual restored/published complete graphs must validate.
- Exact pre-journal empty/full/partial legal backup-emission prefixes with complete beforestate; malformed/skipped/partial/extra entries block without deletion. Missing journal is not automatic permission.
- Every journal row checked before first effect; corrupt a late backup/entry, recomputing synthetic enclosing metadata when testing deeper gates. Distinguish stale-digest from semantic tests. Cover traversal, alternate confinement/ID, symlink/hardlink, wrong root FD, extra directory, `.tmp`, cleanup partial, missing preparation/reference and unknown phase.
- Own journal plus foreign journal in same store, another declared store and source-only store. At least one real combined source=destination current-link fixture preserves approved different-ID additions and foreign bytes; inject foreign state at repeated-query/pre-rollback boundary too. No subtraction of aggregate blockers. Reuse accepted foreign fixture technique with real journal/rollback fault, not fabricated ordinary receipts.
- Source raw-whitespace-only drift, historical receipt/reference-only endpoint, project context/configuration-owner, earlier completion inventory/graph and inode changes. Fresh positive control precedes drift so an unrelated invalid fixture cannot conceal a missing guard.
- Late authority/prefix substitution with recomputed hashes and actual finalizer drift, rollback failure, completion IO/readback and both owner exits. Assert actual phase/effects/error cause, not merely an exception.
- One bounded killed-child producer case for canonical mixed state at the new-case-before-referenced-lesson boundary (selector 12); deterministic boundary injection for remaining permutations. After validated selected rollback and forward retry, require complete graph validity and unchanged sources/prior stores. Child owns only synthetic scratch paths; explicit handshake/wait/kill/reap deadlines and cleanup ensure no surviving descendants. Process-kill evidence is not power-loss evidence.

## 6. Targeted RED/GREEN execution proposal — not executed

Create `T/test_user_store_migration_recovery.py` with **proposed** class `MigrationRecoveryTests` and these exact new selectors:

1. `test_prepared_beforestate_retries_same_preparation_and_transaction`
2. `test_exact_afterstate_records_only_missing_completion_or_summary`
3. `test_own_mixed_journal_rolls_back_then_reuses_real_forward_path`
4. `test_prejournal_backup_prefix_requires_complete_unchanged_beforestate`
5. `test_all_entries_are_validated_before_any_restore`
6. `test_foreign_extra_and_source_only_journals_never_recover`
7. `test_changed_outputs_context_sources_and_prior_prefix_fail_closed`
8. `test_recovery_authority_private_layout_and_physical_ownership_are_closed`
9. `test_repeated_queries_source_destination_and_late_foreign_journal`
10. `test_rollback_failure_and_partial_cleanup_preserve_evidence`
11. `test_bookkeeping_faults_and_real_terminal_proofs_report_actual_effects`
12. `test_owned_child_interruption_and_interrupted_rollback_resume`

Add pure-layout subtests to 4/5/8, using cheap real closed preparations once per logical fixture. Selectors 3 and 12 explicitly cover the verified new-case-before-referenced-lesson mixture described in §5: deterministic interruption/rollback/forward composition in 3, actual bounded child termination in 12. Reuse their existing groups; add no selector group or broader gate for this correction. Keep expensive producer permutations finite and separately report executed subcases. Compose test helpers through module objects rather than importing TestCase classes for discovery. Do not run a containing-store/full gate or duplicate parent gate.

**Exact future launch contract, from `/home/sean/Code/skills`:** Each command gets a new scratch HOME before any imports. No network/install fallback if the offline runtime is missing. The single implementation worker owns these gates. Example initial semantic RED (then rerun it for GREEN):

```sh
fixture_home=$(mktemp -d /home/sean/.hermes/cache/scratch/u01-recovery-red.XXXXXXXX) &&
env -u PLUGIN_ROOT -u PLUGIN_DATA -u CLAUDE_PLUGIN_ROOT -u CLAUDE_PLUGIN_DATA \
  HOME="$fixture_home" USERPROFILE="$fixture_home" PYTHONDONTWRITEBYTECODE=1 \
  UV_OFFLINE=1 UV_CACHE_DIR=/home/sean/.cache/uv TMPDIR=/home/sean/.hermes/cache/scratch \
  PYTHONPATH=tests/session-learning \
  timeout 900s rtk uv run --no-sync python -m unittest \
  test_user_store_migration_recovery.MigrationRecoveryTests.test_prepared_beforestate_retries_same_preparation_and_transaction -v
```

For each subsequent launch, repeat that entire fresh setup, replacing the scratch prefix and selector tail with exactly one of these bounded groups. All groups have the same **900-second process cap**, not an assertion about measured runtime:

**A — core resumption composition:**
```text
test_user_store_migration_recovery.MigrationRecoveryTests.test_prepared_beforestate_retries_same_preparation_and_transaction
test_user_store_migration_recovery.MigrationRecoveryTests.test_exact_afterstate_records_only_missing_completion_or_summary
test_user_store_migration_recovery.MigrationRecoveryTests.test_own_mixed_journal_rolls_back_then_reuses_real_forward_path
```
**B — complete selected evidence and refusal:**
```text
test_user_store_migration_recovery.MigrationRecoveryTests.test_prejournal_backup_prefix_requires_complete_unchanged_beforestate
test_user_store_migration_recovery.MigrationRecoveryTests.test_all_entries_are_validated_before_any_restore
test_user_store_migration_recovery.MigrationRecoveryTests.test_foreign_extra_and_source_only_journals_never_recover
test_user_store_migration_recovery.MigrationRecoveryTests.test_recovery_authority_private_layout_and_physical_ownership_are_closed
```
**C — whole-world freshness and error lifetime:**
```text
test_user_store_migration_recovery.MigrationRecoveryTests.test_changed_outputs_context_sources_and_prior_prefix_fail_closed
test_user_store_migration_recovery.MigrationRecoveryTests.test_repeated_queries_source_destination_and_late_foreign_journal
test_user_store_migration_recovery.MigrationRecoveryTests.test_rollback_failure_and_partial_cleanup_preserve_evidence
test_user_store_migration_recovery.MigrationRecoveryTests.test_bookkeeping_faults_and_real_terminal_proofs_report_actual_effects
```
**D — real process interruption, alone:**
```text
test_user_store_migration_recovery.MigrationRecoveryTests.test_owned_child_interruption_and_interrupted_rollback_resume
```

Groups are the GREEN acceptance selection; during RED or correction run only the actual affected reproducer. First-run GREEN characterization stays labeled characterization. If a group cannot fit the finite cap, preserve output/exit and investigate its finite fixtures; do not silently raise the limit or drop cases. Split independent remaining selectors into fresh bounded launches only with explicit accounting, not overlapping reruns. Keep test sources/runtime frozen while a gate runs. Retain actual exit/output and tracked handle if background execution is required; an observation timeout is not completion or permission to relaunch. Child timeout is shorter than group cap (e.g. 60-second handshake and 60-second exit wait; always reap/kill owned descendants).

**E — directly affected neighboring contracts, one fresh setup with the same launcher/cap:**
```text
test_user_store_guarded_transactions.GuardedTransactions.test_ordinary_entry_still_recovers_valid_pending_before_noop
test_user_store_guarded_transactions.GuardedTransactions.test_actual_active_metadata_sorted_effective_writes_and_cleanup
test_user_store_guarded_transactions.GuardedTransactions.test_rollback_failure_retains_own_real_journal
test_user_store_migration_progress.NextStorePublicationTests.test_second_project_actual_core_fd_completion_and_original_oracle
test_user_store_migration_progress.NextStorePublicationTests.test_foreign_declared_and_source_only_journals_at_repeated_queries
test_user_store_migration_coordination.StoreCoordinationTests.test_clean_writing_prefix_cross_call_never_reapplies_userstore
test_user_store_migration_coordination.StoreCoordinationTests.test_fixed_entries_and_caller_permission_arguments_remain_closed
```

Rationale: three narrow engine defaults/shared-journal controls, real unchanged forward ACTIVE/FD/completion and foreign-journal composition, clean reentry and strict fixed gates. No new 17 MiB or entire no-write-suite run is mandated: preserve caps/serializer and reuse unchanged accepted boundary evidence. If the implementation changes shared limit/serialization or no-write logic rather than merely routing resume, add the exact affected existing selector and justify it; do not broaden automatically. Existing publication finalizer regressions are covered directly by new recovery finalizer tests and the real shared forward control; add a specific old finalizer reproducer only if its body changes beyond the shared extraction. Do not select whole classes/modules containing expensive inherited fixtures.

All commands above are a proposal, not execution claims. No extra full checkpoint is scheduled here. Later final integration/performance remains explicitly pending at its owning milestone and must be budgeted separately; the accepted 996-test run is immutable historical evidence.

## 7. Review and completion gate

1. Parent obtains **independent source-grounded plan review**, resolves necessary corrections, then dispatches this one task under existing authorization. Author does not self-certify that review.
2. Worker establishes semantic RED, implements coupled production admission/proofs/owners/executor/finalizers, runs A–E plus only explained affected additions. Report exact selectors/revision/fixtures/environment, genuine RED vs characterization, actual exits, failures and recovered effects. Source-read-only analysis is not implementation.
3. Independent static **SPEC first**, with binding §4.3/§7/C4/C5, every admission/reader/finalizer call boundary, deferred limits and real execution records. Then independent static **QUALITY** on the resulting fixed diff. Neither reviewer reruns tests merely to be independent. A correction reruns only affected selectors; preserve unchanged evidence and attribute it correctly.
4. Parent checks task-owned tracked and new-file raw whitespace before any authorized local commit; explicitly exclude protected `AGENTS.md`. Preserve historical reports/benchmarks. Do not install/publish/push or mutate actual stores.
5. Accept this increment only when the existing same-approved-job migration really resumes all specified recognized states, exact-afterstate bookkeeping causes zero canonical replay, invalid late evidence causes zero recovery mutation, prior stores/sources are preserved, actual normal owner exits pass fresh proofs and uncertainty is honestly reported. Final output still says stores complete/finalization pending. Unknown states remain explicit maintenance blockers, not undocumented automatic recovery.

**Handoff:** Minimal deliverable is one usable internal interrupted-store resumption path integrated into the existing migration, with its targeted synthetic evidence and independent reviews. Dependencies are the mixed context acquisition, true retained-preparation owner, fresh retry file observations and shared missing-completion path identified above; none requires a new persisted protocol. History/compensation/readiness/CLI/final integration/performance stay deferred. There are no genuine unresolved user decisions at planning handoff; implementation/API details remain constrained by the reviewed contract. Independent plan-review disposition is recorded in §8; plan approval is not implementation acceptance.

## 8. Independent plan review and correction

Independent read-only source review `deleg_7eb804f8` returned **NEEDS_CORRECTION** for one admission contradiction: requiring a complete current reference graph in a physically verified interrupted mixture would reject a supported new-case-before-referenced-lesson write boundary. Parent confirmed the sorted replacement loop at E 1423–1430, case lesson references at M 151–153, and producer fixture at `T/test_user_store_import.py:33–42`. Parent corrected §3 Step 4 to admit only proven per-file mixtures while requiring complete original/derived-after graphs and real complete graph proof after restoration/publication; §5/§6 now explicitly require the matching deterministic and killed-child subcases in selectors 3/12. No new selector group, protocol, scope or user decision was added. No runtime/test execution occurred. Independent delta review `deleg_bc975a85` subsequently returned **PASS**: the mixed-state admission correction and explicit selectors 3/12 resolve the original blocker, and prior surrounding review conclusions remain valid. This clears the plan-review gate only, not implementation or execution acceptance. No broader verification, new protocol or user decision is required. The parent may now dispatch implementation under the existing authorization.
