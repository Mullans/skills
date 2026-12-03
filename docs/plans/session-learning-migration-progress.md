# Remaining-store migration progress implementation plan

> **For Hermes:** Use subagent-driven-development after independent plan review and parent dispatch; SPEC before QUALITY. Implementation is conditionally authorized. Independent review cleared Task 1 and corrected the initial-no-write design: use pristine-world verification until the first actual write, not an extra baseline file or a new user decision. Do not add new persisted layout implicitly.

**Goal:** Continue ONE migration workflow across the remaining approved user and project stores, preserve original sources, record each completed store, and advance stores needing no changes without canonical writes.

**Architecture:** Reconstruct the original job (J0) and every original baseline, independently verify the complete recorded prefix, then publish only the exact next store under private-outer/canonical-inner ownership. Reuse the current original-derived preparation, 13-field preparation and seven-field completion protocols for writing stores; completed stores are verified, never reapplied. No-write progress uses private state only. Before any canonical write, reverify the pristine world against original approved pins; persist all originals through the first actual writer's existing preparation, then never recapture changed canonical state as original.

**Tech stack:** Existing Python/stdlib, closed JSON/raw blobs, checked POSIX directory-FD locks, existing guarded transaction engine. No dependency, canonical schema, trust-model or everyday learning/retrieval changes.

## 1. Baseline, scope and reviewed no-change start

Source inspected at accepted HEAD `ffa598ffc0a1a93af3c82b2d4ee4414e74afd7bc`, branch `feat/session-learning-retrieval-diagnostics`. Read-only Git showed only protected user `AGENTS.md` dirty before this new document. No code imported, parsed with AST, compiled, tested, probed or timed; no network, live store, stage or commit action. Only this new plan is written.

Binding: `docs/plans/2026-12-02-session-learning-coordinator.md` §§4/5/8 (remaining progress scope and later dependencies), and accepted/current-policy `docs/plans/session-learning-project-prefix-prerequisites.md` §6. Reuse `docs/session-learning/evaluation-results/u01-coordinator-project-completion-execution.md` and the project-prefix execution report, not new executions. First-project production publication/private completion is accepted: parent full **949 tests / 2111.817s / exit 0**, handle `proc_52f5167c7a32`, readback verified, static SPEC/QUALITY PASS.

Notation: `S/ = plugins/mullans-productivity/skills/session-learning/scripts/`, `T/ = tests/session-learning/`; C/B/M/E denote `session_learning_user_store_coordinator.py`, `session_learning_user_store_import.py`, `session_learning_user_store_migrate.py`, `session_learning.py`. These are internal identifiers, not extra user-facing features. References below describe current source, not future line numbers.

### Reviewed finding: no extra baseline file is required

The draft correctly found that C1 does not persist every original byte: `_layout` admits only original authority/summary files and the optional initial-ready blob, while current writing preparations carry the original-baseline manifests. Independent source review rejected the inference that this requires a new `baselines.json`. No-write private progress has not overwritten any canonical originals.

B `_capture_baseline:174–186`, `_baseline_bytes:189–285` and `_preimage_rows:289–307` verify complete approved file/context sets, raw digests and explicit absence. M `validate_plan:1126–1131`/`_compare_plan_snapshot:1117–1123` and C `_check_bindings:351–360` retain original world/source/directory assertions. The accepted `_capture_original_prearm:1552–1573` already captures originals after C1 and before canonical mutation. Its fixed first-user API restriction is not a stronger historical-snapshot guarantee.

Use these bounded rules:

1. A dedicated strict reader reconstructs J0 and admits only a contiguous no-write prefix, null preparation/completion fields, derived sequence, unchanged controls and later pending rows. Its exact layout is three root files plus only the existing initial-ready blob directory/reference when applicable; no domains directory, manifest, unrelated blobs, extra empty directory or temp file.
2. At each boundary, revalidate external/retained authority, original locator and bindings, ordinary original-plan/world/source/physical checks, and complete original review. Capture ephemeral originals, validate every baseline with `_baseline_bytes`, and run ordinary C2 with the actual no-write prefix. Ordinary `validate_plan` alone is insufficient: baseline-backed original review also checks no-target graph/projection validity (M `1253–1273`).
3. Advance only the summary with exact readback and repeated real world/source/authority proof at normal exit. Keep captured originals and whole authority/prefix RAW stable across the entire outer invocation, not merely each store frame.
4. Before the first actual writing store creates any canonical scaffold, capture/verify every original against the still-pristine approved world and persist them through that writer's existing preparation/manifests, including preceding no-write names. Thereafter obtain originals from persisted writing evidence: **never recapture originals after canonical mutation**. Pristine no-write-only reacquisition must match original approved pins.
5. All-no-write jobs need no destination-preimage persistence for this increment and return only stores complete, migration finalization pending. Later history/finalization still requires its separately reviewed checks.

Do not create a fake empty preparation/commitment, overload `committed_sha256`, admit unreferenced blobs, or accept caller-provided originals. No new private baseline file/field/version or stronger authentication is proposed. This preserves Option A's current-consistency/quiescence model, not proof that files never changed and returned between observations or historical descendant-inode pins. Independent review cleared Task 1 separately; no new user decision is required for this correction.

## 2. Current contracts and exact extension points

| Actual source | Finding and required paired changes |
| --- | --- |
| C `_job`, `_original_completion_job:1124–1158` | Reconstruct exact J0 from retained approval/AUTHv2, independently asserted original location, original directory bindings and initial-ready bytes. Keep all declared names, user first then ASCII projects; never sample current afterstate as J0. General prefix summaries are derived from J0, not accepted flags. |
| C `_prefix_evidence`, `_closed_prefix_prearm`, `_prefix_completion:952–1182` | Shared deterministic algorithm already takes `completed`; existing fixed wrappers enforce empty prefix/user or `['user']`/first project. Reuse exact serializer/order, blob limits and raw preparation digest versus logical poststate hash. Add bounded prefix wrappers without broadening old wrappers. |
| C `_project_prefix_inputs`, `_project_evidence`, `_decode_project_prearm`, `_derive_project_completion`, `_validate_project_file_map:1193–1381` | Hard-coded user preparation/receipt, user-only reconstructed summary, index 1, sequence 3/4, exact two-store file map. Generalization needs independent validation of EVERY earlier pair and its original manifest prefix, not repeated calls to the current two-store wrapper. |
| C `_read_domain_inputs`, `_read_forward_inputs`, `_read_completion_inputs:1392–1514`; `_layout`, `_read_prepared_inputs`, `inspect_job`, `prepare_job` existing-job branch; all `_revalidate_*` wrappers | Old readers close C1/user states; project readers close only user-completed/first-project prepared/completed. Leave these accepted entry gates fixed. Add one dedicated closed prefix acquisition and fixed authority wrapper (same external locator signature); never expose `_authority_inputs(reader=...)` to a caller as permission. `prepare_job` is not generalized status/resume. |
| C `_acquire_project_prefix_body:2108–2182`, `_close_private_domain_tree:1444–1464` | Current physical tree always requires `domains/user`; completed reader accepts sequence 4 only. Reuse nofollow/0600/single-link/0700 checks, directory fanout limits and exact referenced blob union. Add full-prefix physical closure and optional one active preparation TOGETHER with usable owners/finalizers in Task 2; Task 1 admits only clean complete prefixes to a new read-only path. |
| C `_check_prefix_owned_bindings:2065–2085`, `_DirectoryCreation:2017–2062` | Validate each writing store's minimal original-derived closure with `_owned_lock_binding`, then alias/overlap check union and all original role appearances/anchors. Currently exactly user+first project. No-write stores contribute NO owned rows. Pass only an already independently validated union to the creator; do not concatenate claims into the old single-store validator. |
| B `_observe_committed_user_prefix:654–712`, `_prepare_after_committed_user:715–751` | Read-only two-sided real world proof, no permission/lease. New complete-prefix observer must verify all completed stores together; unchanged user-only whole-world proof rejects later legitimate project changes. Keep old queries fixed. |
| B `_validate_prefix_prewrite:900–932`, `_verify_prefix_active_journal:935–971`, `_validate_prefix_clean:981–992`; `_domain_poststate_body:1085–1107` | Hard-coded prefix/index and two-store proofs. Factor shared actual bodies: complete prefix + selected original/empty owned scaffolds before core; complete prefix + selected exact active journal/poststate inside rollback boundary; extended ordinary prefix after cleanup. Repeat individual actual poststate/marker/graph proof for EVERY completed writing store. No-write stores instead retain baseline inventory/context/graph, no marker lookup. |
| M `_validate_transition_world:1379–1451`, `_active_transition_body:1498–1543` | Clean C2 ALREADY checks any exact prefix and keeps zero-target stores at original state; every original baseline is mandatory. Active wrapper fixes completed `['user']`; add a private authority-acquiring sibling with internally obtained actual prefix. Reuse `_active_transition_body` and its verified store/transaction-subroot queries, never expose a reader/completed override to publishers. |
| B `_physical_transition_world:477–560`, `_active_journal_body:810–897` | All-store physical checks already loop; active journal body already takes internally selected complete post-prefix. Keep raw sources/endpoints real, exact journal/backups/effective changes/pre-replacement identities/candidates/metadata inventory, source-only roots and all error channels. Do not subtract aggregate blockers. |
| B `_publish_and_complete_first_user:1194–1220`, `_publish_and_complete_first_project:1223–1261`; C fixed owners | Accepted finite entry paths are not continuation APIs. New exact-next publisher accepts locators only, reacquires prefix inside its actual owner, selects exact next itself, and shares substantive owner/IO/core body where useful. Old publishers still refuse progressed reentry. Never call public finite wrappers recursively while private ownership is held. |
| B `_prepare_transition_candidate:601–651`; M `:1427–1430` | Existing no-write predicate is **no reviewed targets for that destination**, with `{}` changes, null marker, unchanged inventory/context. Duplicate targets are not automatically no-write: preparation can still derive pointers/marker. Preserve this predicate; broadening “nothing to do” to duplicate-only or equal canonical content is an unapproved semantic change. |
| E `_checked_writer_lock:1254–1279`, `_apply_guarded_file_transaction:1320–1363`, shared engine `:1366–1468` | Reuse unchanged, one actual selected canonical FD and one guarded core invocation per writing store. No generic recovery; actual callback before cleanup; normalized changes/rollback are current engine behavior. Directory-FD protection remains POSIX and observed identity checks, not hostile-rename immunity. |

M `_build_plan` uses the same selected real/positively verified acquisition for destination classification, canonical-source journal checks (`:1029`), repeated receipt inventories (`:1039`) and full original review. Keep all historical links, receipts, raw producer pins, reference-only endpoints, configuration/owners, source checkout and canonical roots. Source=destination permits only exact reviewed different-ID additions; no source exemption.

### Closed progress representation (expected bounded API extension)

* Original fixed `domain_order` never changes. A complete prefix contains only `committed` writing rows and `verified-no-write` zero-target rows; all later rows are original `pending`. At most the exact next writing row may be `prepared` inside its owning invocation. Reject holes, reordering, inverse/control/history phases and unknown states.
* Derive sequence by replaying the validated private progress boundaries from J0: preparation increments once, commitment increments once, no-write summary advancement increments once. Do not accept a sampled counter, infer completion from parity, or use counter as authority. Existing writing-only bytes/sequences remain identical.
* Writing row and files remain exact current 13/7 protocol, inverse digests null. Each preparation's before manifest has precisely its preceding prefix (including no-write names), after manifest appends itself; BOTH contain every identical original baseline. Independently rederive each seven-field receipt from original baseline and exact prepared RAW; do not trust claimed afterinventory.
* Proposed no-write row uses existing fields: `{state:'verified-no-write', prepared_sha256:null, committed_sha256:null, inverse_prepared_sha256:null, inverse_committed_sha256:null}`. No `domains/<name>/` directory, receipt, journal, marker, inverse or canonical scaffold. This shape is a proposal for new strict readers, not an existing runtime writer.
* Layout after writing progress: exact three root files + `blobs/` + `domains/` containing ONLY writing-prefix directories (plus exact next prepared writer while live). Each completed writing directory has exactly `prepared.json,committed.json`; current prepared has only `prepared.json`. Blobs equal initial-ready reference plus union independently derived by all manifest/preparation closures. No temp, orphan, extra/missing or dangling reference is admitted. A prefix with no writing store has the pristine layout in §1, with no domains/baseline-manifest files and only the optional initial-ready blob; close prospective and physical layouts explicitly, including empty-directory rules.
* `history`, `readiness`, `rollback`, initial-ready raw bytes and all immutable J0 metadata remain exactly unchanged. Even all stores complete returns **stores complete, migration finalization pending**, not ready/finalized/job-finished. All-no-write still needs later reviewed hold/history work.

## 3. Three cohesive implementation tasks

### Task 1 — Independently verified complete writing prefix (next reviewable task)

**Status:** accepted after the task-owned eight-method gate, added directory-pin selector, two directly affected fixed-reader controls, independent static SPEC/QUALITY and parent raw scoped staged whitespace. No broad/full rerun. These are read-only additions; Task 2's writing admission remains separate and must freshly acquire the full prefix inside actual ownership.

**Files:** Modify S/C and S/B; create `T/test_user_store_migration_progress.py`. Reuse M/E unchanged. No production owner/writer admission yet.

1. Add failing pure and read-only tests, then one original-derived prefix/file-map algorithm and dedicated clean physical reader/observer. It accepts existing real user-completed and first-project-completed states plus representable longer writing prefixes; it does not acquire canonical ownership, persist, recover or authorize IO. Old APIs remain strict.
2. Walk original order, validate each preparation with `_closed_prefix_prearm(raw, plan, J0, load_blob, preceding_names)` and each completion with `_prefix_completion(...)`; separately enforce selected name equals next, exact full original baselines, complete original review, all raw references/typed summary/layout. The low-level codec does not enforce order itself; the new wrapper must. Reconstruct J0 independently before any walk.
3. Share whole-prefix clean proof: ordinary M `_validate_transition(original_raw, approved, transition, home_dir=home)`; B `_physical_transition_inputs`; every writing store's `_domain_poststate_body`; independently validated ownership union; repeat real source/world proof at closing boundary and compare exact authority/summary/raw file/blob closure. Not a loop calling user-only `_clean_user_poststate_body`.
4. Capture complete raw map (summary, approval, retained/external AUTH and locator/status, every earlier preparation/commitment and blob) in invocation-local memory for later owner reuse. Before-entry semantically equivalent valid current metadata stays Option A; substitution after capture must reject exact bytes, even if all hashes and inner receipts have been consistently recomputed.
5. GREEN task-owned selectors and directly affected fixed-reader controls; independent static review. Longer synthetic pure prefixes must not become production publication permission.

**Substantive proposed interface sketch (new names, not current commands):**

```python
# Locators only; no supplied prefix, baseline, proof, reader, phase or lock.
def _observe_completed_store_prefix(*, original_raw, approved_plan_file_sha256,
        home_dir, job_id, authorization_file, action):
    # Fresh authority -> closed physical prefix -> original-derived full proof
    # -> repeated full proof + exact raw closure/authority equality.
    ...

# Pure internal derivation uses EXISTING signatures, not a second serializer:
value, originals, blobs = c._closed_prefix_prearm(
    prepared_raw, plan, J0, load_blob, tuple(preceding_names))
expected_commit = c._prefix_completion(
    prepared_raw, plan, J0, value, originals, tuple(preceding_names))
c._evidence_equal(c._bounded_json(committed_raw, c._EVIDENCE_BYTES),
                  expected_commit, 'completed store')
```

`...` denotes the ordered algorithm above, not permission to implement a stub. An observer return never becomes a caller-provided writer capability.

**Acceptance:** genuine accepted first-project output passes the independent new observer unchanged; changed earlier canonical inventory/context/marker/graph, sources, original/owned roots, receipt/reference-only endpoints or any declared/source-only journal refuses without writes. Old preparation/user/first-project gates still refuse later states.

### Task 2 — Reusable exact-next writing publication and recorded progress

**Files:** Modify S/C, S/B and narrowly S/M active acquisition; extend the new test module. E unchanged. This task groups new prepared/completed readers, authority wrappers, publisher and finalizers; do not admit an active state halfway through.

1. RED real three-writing-store continuation and fault controls. New owning entry has the first-project publisher's locator-only signature; selected destination must equal `order[len(verified_prefix)]` (never skip or replay). Fresh complete-prefix observer runs INSIDE actual private ownership. Capture raw prefix there, reconstruct all originals, compute selected C3a outputs only from selected ORIGINAL baseline.
2. Generalize current owner/creator substantively, not one copied implementation per project. Verify EACH prefix writing store's closure separately, then selected creator rows and all-role union. Hold actual selected root FD (project root, not `.session-learning`; user canonical store for first user) from before prearm through core, cleanup, private commitment, readback and real normal terminal proof. No reacquisition or second canonical FD; release canonical ownership before next store.
3. Use current exclusive blob/prepared/temp/replace/fsync/readback ordering. Reuse `_write_missing_prearm_blobs(..., known_existing=...)` with the complete captured validated blob set; no adoption of new same-content files or recreation of missing earlier references. Preflight union caps before writing. Derive summaries from original J0 + exact prefix steps, not `_write_prearm_files` resetting sequence 1.
4. Shared combined PREWRITE/ACTIVE/CLEAN acquisition checks EVERY prior writing store; pending/no-write stores remain original. New active wrapper reacquires its own closed prefix + selected preparation from disk and authority; passes internally derived preceding names to M `_active_transition_body`, and complete-plus-selected names to B `_active_journal_body`. Exact own journal exception only for selected live engine descriptor. Repeated receipt/subroot queries stay fresh.
5. Invoke E `_apply_guarded_file_transaction(confinement, dict(held.changes), transaction_store=store, transaction_id=evidence['transaction_id'], active_validator=validate)` exactly once. Outer publisher sets `published=True` immediately after actual core cleanup returns, before helper/owner exit. Use current exact seven-field completion and normal private completion order under SAME owners, followed by full repeated clean/source/raw-prefix proof. Return only after both owners exit normally.
6. Preserve old fixed wrappers with their original admission/results. New clean completed-prefix entry is legitimate continuation to a different store, not adoption of an unfinished prepared store, a partial file or a lost-return gap. Existing selected `prepared`/partial/journal states still refuse; no general recovery/resume algorithm is claimed. An already all-complete exact prefix is verified with zero writes/core calls.

```python
# Proposed new publisher: same request shape as today's first-project path.
def _publish_and_complete_next_store(*, original_raw, approved_plan_file_sha256,
        home_dir, destination, job_id, authorization_file, action):
    # Owner independently reacquires full prefix; caller cannot provide it.
    # Shared held prewrite/active/after_cleanup lifecycle, existing guarded core,
    # seven-field private completion, then normal owner exits.
    ...
```

**Acceptance:** user + first project + second project succeeds in exact order using the same original approval; source tree, earlier raw preparation/commitment/blob bytes and inodes remain unchanged. Later-state canonical/source checks and owning context finalizers remain real, not purely structural. First-user/first-project accepted behavior stays compatible without rerunning every unchanged expensive integration case.

### Task 3 — No-write advancement and outer store coordination

**Files:** S/C and S/B, narrowly S/M only if shared acquisition requires it; extend new test module. Use §1's reviewed pristine-prefix layout and first-writing capture rules. Do not implement readiness/history/recovery/CLI here.

1. RED a no-write destination between writing stores and a trailing no-write destination. Under private ownership, independently derive no-target predicate from the immutable reviewed plan, verify complete prefix + selected original baseline/graph/context/physical pins, preflight exact successor summary and layout, exclusive temp -> replace/fsync -> exact new readback -> repeat real full-prefix/source proof -> normal private-owner exit. No canonical lock/scaffold creation is needed to pretend ownership of absent roots: retain original nearest-parent/absence checks and operational quiescence, not a fabricated FD guarantee. Existing no-write root may remain absent.
2. Set the five-field no-write row above and increment sequence once. After-writing prefixes already have all originals reachable; do not add per-no-write preparation/manifests/blobs. Inject stale no-target source/destination/graph and summary IO/readback/finalizer faults; no canonical/source writes on either positive or refused paths. Repeated completed no-write verification is read-only.
3. Add initial no-write user, no-write project before first writing project, and all-no-write cases through the strict pristine-prefix reader. Freshly prove original approved bytes/absence, bindings and source/world/graph before and after private advancement; keep captured originals stable within the outer invocation. Persist them only in the first actual writer's existing preparation, before scaffolds, then rehydrate rather than recapture. Update exact prospective/physical readers, prefix raw capture, blob union, authority closure and owner finalizers together. The first writing project store works without a fabricated user commitment or standalone baseline file; confinement follows the actual destination. Existing finite user-first APIs remain strict.
4. One outer internal coordinator accepts only authority locators and, for start, original plan path; no caller-selected subset/order. It dispatches exact next store or privately advances no-write, releases canonical owner between stores and reacquires/revalidates full state at every boundary. Hold stable private outer ownership through the loop (or share a private held body, never recursively flock separate descriptors). At entry accept pristine C1 or a fully closed clean completed prefix; reject current prepared/partial/unknown states. After each successful store, retain exact new raw closure in this invocation; next capture must equal that expected closure, not merely another valid rehashed state. Cross-call Option A stays current-consistency, not historical authentication.
5. Normal outer exit repeats full clean prefix/source/authority/raw checks under private ownership and emits only per-store outcomes and `stores-complete-finalization-pending`. Already-complete invocation verifies without reapplying records or rewriting progress. No synthetic inverse list for no-write stores; later rollback filters actual committed writes as the accepted design requires.

**Acceptance:** mixed fixed order, zero-target user, all-no-write and already-complete paths have explicit outcomes; no marker/transaction/receipt/canonical parent is created to count an unwritten store. Each no-write summary is still checked against original source/world guards. No finalization success is implied.

## 4. Normal/error finalizer and failure contract (paired implementation requirement)

| Actual owner/finalizer | Preserve or generalize |
| --- | --- |
| C `_ownership:537–550`, E `_checked_writer_lock` | Actual descriptors always close; successful return occurs after normal exits. Errors at canonical or private owner exit invalidate success. Do not claim runtime lease/FD revalidation beyond actual code. |
| C `_owned_domain_prearm_body:1846–1853` | Unconditional original/created-chain pin finalizer is currently shared with user completion; never run its old single-store closure on a longer prefix. Either leave fixed wrapper untouched or provide independently validated union internally. Do not replace the original body exception with a success-phase check during unwind. |
| C `_owned_domain_prearm:1865–1871` | Its unconditional fixed forward-reader/prearm check remains for old A1 path only. New owner must not inherit this reader on progressed/completed summaries. |
| C `_owned_first_user_completion:1890–1964` | Completion only on normal yield return, exact raw original/prepared/summary/commit and fresh world proof while owners remain held. Accepted finite path stays fixed; extracted shared IO cannot drop guards or reset progress. |
| C `_owned_first_project_body:2352–2510` | Generalize captured whole prefix, phase-appropriate reader selection, prewrite, active, after-cleanup and normal completion together. Preserve `needs_clean_proof/clean_proven`: no successful ACTIVE/unfinished cleanup exit, no fallback from failed CLEAN to PREWRITE; preparation-only exit repeats PREWRITE; completed normal exit repeats real CLEAN after readback and before canonical FD closes. `finally` expires guards; error unwind does not run success checks/commit IO. |
| B all publication wrappers | Outer `published` tracking survives helper exceptions and owner exits. Before cleanup failure: existing core rollback only selected actual targets; failed rollback retains journal. After cleanup failure: canonical publication may exist, private completion uncertain; preserve evidence, no compensation/reapply/cleanup. Report already completed stores separately; do not claim entire invocation had no effects. |
| E shared transaction `:1442–1467` | Current BaseException rollback/failed-rollback journal retention/cleanup remain unchanged. No new guarantee for ignored metadata cleanup errors: subsequent full clean proof must still catch residual layout. |
| New no-write and outer owner | Summary replace may have occurred before fsync/readback/exit failure. Report private progress unconfirmed, preserve exact observed partial/full state, do not undo or fabricate canonical effects. A later complete-prefix verifier may recognize exact complete state, but partials and unexplained extra files still refuse until deferred recovery work. |

Failure injections: before/after actual mkdir/create/write/partial-write/flush/file-fsync/directory-fsync/temp/replace/readback, immediate pre-core, actual callback, after cleanup, final source/world proof, canonical exit, private exit, and between stores. Reuse existing finite IO machinery tests; add representative later-prefix private-IO cases and pure summary transition tests, not a cross-product of every old expensive case for every store. Inject fully consistent raw-prefix substitutions and same-byte selected-target inode changes to reach intended memory/ownership guards. Check late source drift AFTER the last positive cleanup/body proof at the actual normal finalizer.

These are cooperating-writer, exception/process-interruption ordering boundaries while kernel/filesystem remain alive. No cross-store atomicity, hostile-ancestor protection, authenticated original metadata, power/system/storage durability or new crash recovery guarantee. Earlier stores remain published if a later one fails. Source preservation during migration and separately explicit later valid receipt-backed bookkeeping without canonical reapplication remain binding.

## 5. Targeted TDD, commands and gates

Create `T/test_user_store_migration_progress.py` with **new** `CompleteStorePrefixTests`, `NextStorePublicationTests`, `NoWriteProgressTests`, `StoreCoordinationTests`. Compose fixture helpers by module qualification, never inherit/import discovered TestCases. Start from genuine current production first-user/first-project output (`ProjectCompletionExecutionTests` composes `ProjectPrefixExecutionTests`); extract a small fixture helper if needed. Build multi-project reviewed input BEFORE approval, with distinct real payload graph IDs and pre-user C3a expected results. No postapproval mapping edits, fabricated commitment, removed config or preseeded pointers to evade authorization. Pure fixtures cover codecs/transitions without repeatedly invoking costly publication.

Proposed exact method selectors (all required; split expensive finite subcases into separate launches if necessary, never omit them to fit time):

* Task 1: `CompleteStorePrefixTests.test_real_first_project_output_and_pure_longer_prefix`; `test_original_baselines_receipts_raw_layout_and_order_are_closed`; `test_whole_prefix_world_sources_and_ownership_union_are_real`; `test_repinned_equivalent_before_entry_but_not_after_capture`.
* Task 2: `NextStorePublicationTests.test_second_project_actual_core_fd_completion_and_original_oracle`; `test_prewrite_active_cleanup_and_all_prior_store_proofs`; `test_foreign_declared_and_source_only_journals_at_repeated_queries`; `test_late_source_and_raw_prefix_substitution_at_readback_and_finalizer`; `test_later_private_io_and_owner_exit_uncertainty`; `test_prepared_partial_wrong_next_and_unknown_permission_arguments_refuse`.
* Task 3: `NoWriteProgressTests.test_between_and_trailing_no_write_only_replace_private_summary`; `test_no_write_graph_drift_and_summary_io_faults`; `test_initial_user_and_all_no_write_pristine_reacquisition`; `test_pristine_layout_and_substituted_originals_refuse`; `StoreCoordinationTests.test_mixed_order_complete_prefix_reentry_and_no_reapplication`; `test_between_store_drift_and_later_failure_preserve_earlier_outcomes`.

Required case accounting inside these methods: missing/extra/hole/bool/nonfinite/unknown version/type/count/cap and manifest mismatch; arbitrary prefix lengths including user-only/all complete; per-store ownership/alias/source-root/nearest-parent replacement; full earlier marker/inventory/context/graph; reference-only/current receipt/configuration-owner/raw handoff drift; exact real ACTIVE journal/backups/candidates and foreign declared/source-only journal injected at repeated queries; selected inode pin; actual checked FD/private lifetime; completion/summary readback and both exits; immutable sources/earlier raw files/blob inodes; fixed exact approval preservation. Carry the existing exact 17 MiB fixture once through the newly generalized production continuation path (not every permutation), plus pure over-limit/default-sharing controls. Initial-ready bytes must remain identical and absent readiness stays absent. Preserve negative old zero-target publishers as strict controls, not change them to implement no-write progress.

Reuse only directly affected exact existing controls, chosen after diff inspection:

* `test_user_store_transitions.TransitionViewTests.test_zero_target_prefix_is_verified_no_write_not_a_false_marker`, `test_zero_target_original_graph_must_not_be_silently_repaired`, `test_original_duplicate_decision_survives_first_commit`, `test_ascii_order_includes_all_zero_target_domains` protect clean original/no-write semantics.
* `test_user_store_project_prefix_execution.ProjectPrefixExecutionTests.test_normal_finalization_rechecks_raw_source_after_positive_cleanup`, `test_normal_finalization_refuses_core_without_cleanup_proof`, `test_prewrite_ordinary_c2_refusal_and_actual_empty_scaffold_projection` protect shared lifecycle changes.
* `test_user_store_project_completion_execution.ProjectCompletionExecutionTests.test_absent_store_production_completion`, `test_completed_readback_and_normal_finalizer_failures_are_uncertain` protect accepted publication/finalization sharing.
* `test_user_store_private_completion_execution.CompletionExecutionTests.test_completion_reader_p0_a1_u2_and_old_readers_remain_strict` and `test_user_store_project_prefix.ProjectPrefixTests.test_prospective_disk_states_remain_rejected_by_all_old_production_entries` protect fixed gates. Add first-user focused control only if its shared body actually changes; do not rerun entire unchanged modules.

Every actual runtime change: owned semantic RED -> minimal shared implementation -> targeted GREEN plus directly affected controls -> independent static SPEC then QUALITY. Characterization need not fail first. Reviewers/parent reuse same-revision actual execution evidence, not duplicate targeted/full execution. Parent owns reports/ledger/commits and scoped new-file whitespace checks; never stage AGENTS.md.

Exact future command template, from `/home/sean/Code/skills` (not executed here):

```sh
fixture_home=$(mktemp -d /home/sean/.hermes/cache/scratch/u01-migration-progress.XXXXXXXX) &&
env -u PLUGIN_ROOT -u PLUGIN_DATA -u CLAUDE_PLUGIN_ROOT -u CLAUDE_PLUGIN_DATA \
  HOME="$fixture_home" USERPROFILE="$fixture_home" PYTHONDONTWRITEBYTECODE=1 \
  UV_OFFLINE=1 UV_CACHE_DIR=/home/sean/.cache/uv TMPDIR=/home/sean/.hermes/cache/scratch \
  PYTHONPATH=tests/session-learning \
  timeout 900s rtk uv run --no-sync python -m unittest \
  test_user_store_migration_progress.CompleteStorePrefixTests.test_real_first_project_output_and_pure_longer_prefix -v
```

Use the same fresh setup for EACH launch; replace the selector with exact qualified methods listed above, batching only scopes justified by the diff and their known cost. Fresh `HOME=USERPROFILE` and four-variable scrub must precede imports/subprocesses. No network/install/alternate launcher if offline prerequisites fail. Retain actual process handle/exit; a wait timeout is not a process timeout or permission to relaunch. No code edits while execution is active.

**Next significant full milestone:** only after the mixed writing/no-write coordinator and pristine-prefix/first-writing capture handling stabilize, one parent-owned full session-learning integration run; not one full per task or a containing-store ladder. Future command uses the same environment and `timeout 2400s rtk uv run --no-sync python -m unittest discover -s tests/session-learning -p 'test_*.py' -v`, but scheduling is a gate, NOT a promise it fits. Accepted 2111.817s is close to the existing 2400s bound; assess added focused cost/case duplication before launch. If evidence makes that bound inadequate, report scheduling options and obtain an explicit decision BEFORE changing it; never silently increase a failed bound, prune required cases or rerun an active process. Focused bound stays 900s. Accepted full949 evidence is reused for untouched current behavior, not represented as proof of future code.

## 6. Review/acceptance boundary and handoff

**Necessary:** closed complete-prefix original/raw/layout/ownership/world validation; shared exact-next publication with paired readers/writers/finalizers; no-write summary progress with pristine original verification until first-writing persistence; outer coordinator that never reapplies completed records. These complete the remaining store-application part of ONE migration workflow, not the entire finalized migration feature.

**Not necessary / deferred:** stronger history authentication, new canonical metadata/generation/fence, true multi-store atomicity, new filesystem durability or platform support, duplicate-only reclassification, extra helper features or optimization/benchmark framework. History payloads/maps/activation, caller presentation and later receipt-backed bookkeeping, readiness-last, owned-journal/lost-return recovery, compensation and public CLI remain dependent later work under original sections C6–C11/C4 recovery. Do not claim those APIs exist or finish them early. User-store canonical lessons stay general cross-project; operational job state stays private.

Independent source review cleared **Task 1** as safe and implementable and required the §1 correction, now applied. Task 1 may proceed under existing conditional authorization; it need not solve initial no-write admission. Task 3 must follow the reviewed pristine-prefix rules, not the rejected extra-file proposal. No new user decision or stronger policy is required. This planning deliverable changes no runtime/test/report/ledger/prior plan and records no new test result.
