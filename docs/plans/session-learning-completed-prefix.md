# C5.3 recorded USER prefix → next PROJECT read-only preparation plan

> **For Hermes:** Use subagent-driven-development task-by-task after independent plan review; SPEC before QUALITY. Existing conditional implementation authorization need not be requested again unless a new consequential decision arises.

**Goal:** Freshly verify the real C5.2 U2 committed-USER prefix and prepare only its next pending PROJECT, without advancing private state or enabling a writer.

**Architecture:** A fixed U2 observation wrapper reacquires independent external authority and the complete private closure, then reuses the accepted clean USER postproof. A separate fixed adapter reuses C3a candidate derivation from persisted original baselines. Public C1/C3b and all existing writer/active admissions remain strict.

**Tech stack:** Existing Python/stdlib, immutable bytes/pairs, planner-v6/C2 and POSIX physical checks; no dependency, service, CLI or new persistence protocol.

## 1. Binding scope and consequential source findings

Grounded by local source reads in the supplied accepted `bd079136e1aa42355acdd73347e0613bbf42cca7` context, not a Git/runtime verification. Binding documents: `2026-12-02-session-learning-coordinator.md`, `session-learning-c4b-boundary.md`, `session-learning-private-completion.md` in this directory; accepted report: `docs/session-learning/evaluation-results/u01-coordinator-private-completion-execution.md`. Those artifacts remain unchanged.

Notation: S = `plugins/mullans-productivity/skills/session-learning/scripts/`; T = `tests/session-learning/`; C/B/M/E = `session_learning_user_store_coordinator.py`, `session_learning_user_store_import.py`, `session_learning_user_store_migrate.py`, `session_learning.py` under S. Source ranges below describe inspected code, not future line numbers.

**Confirmed dependency:** C `_evidence:932–933,1025–1026` accepts only `job.domain_order[0]`, with before-manifest completed `[]` and after `[destination]`. M `_validate_active_transition:1515` likewise starts from `[]`. Neither is a PROJECT-prefix protocol. This does **not** block independent read-only C5.3: USER already persisted every original baseline, and ordinary public C2 can freshly prove `['user']`. Prefix-aware prearm/progress must precede later PROJECT publication; do not widen them here.

**Confirmed assurance boundary:** B `_validate_clean_user_completion_poststate:809–845` requires exact prepared/committed/summary bytes from the live writer invocation. A later observer has no such historical memory. Do not manufacture that expectation from mutable input and call it independent authority. A fixed new observation wrapper may instead close current U2 metadata against original approval, external AUTHv2 and fresh actual endpoints, using the SAME `_clean_user_poststate_body:848–873`. It proves current consistency under Option A, not historical invocation identity or writer permission.

Fully rehashed, semantically equivalent pre-call claims may remain inspectable when all current endpoints/pins match. No historical authentication is invented; exact writer-invocation rejection remains the existing writers' stronger lifetime check. In-call raw substitution must refuse. Semantically invalid repinned claims must fail the intended derivation/physical guard, not merely a stale digest. If implementation requires stronger historical provenance, pause that dependency rather than invent an anchor.

This plan writes only this document. No imports, tests, probes, CLI, timing, network, live-home/store reads, staging or commits are performed. User `AGENTS.md` is protected. Future changes below are proposed, not implemented results.

## 2. Actual acceptance chain and reuse map

| Existing seam | Source-grounded role and C5.3 treatment |
| --- | --- |
| C `_authority_inputs:667–704`, `_revalidate_completion_authority:1284–1290` | Independently read external AUTHv2 before private reader; exact external/retained raw equality, requested forward action, home/job/raw approval and asserted original locator. Reuse unchanged. Missing/changed regular original requires `action='resume'` plus explicit retain-true; this selects retained authority bytes, NOT progressed-job execution. |
| C `_read_completion_inputs:1259–1281` | Five raw fields: job, retained plan, retained auth, prepared-or-None, committed-or-None. Accepts only exact P0/A1/U2; new observer additionally requires U2, never infers it from tuple type/marker. |
| C `_read_domain_inputs:1164–1208`, `_close_domain_layout:1211–1231` | Reconstruct original C1 from asserted original/raw plan/readiness/original role claims; decode USER preparation and every original baseline; exact blob-reference union, private tree/permissions/jobs bounds. No temp/orphan/other-domain files admitted. |
| C `_derive_closed_prearm:1038–1086`, `_derive_private_completion:1089–1153` | Re-derive 13-field prearm and seven-field completion; raw preparation hash distinct from logical C3a afterstate hash. Nested key order is not an independent logical hash. Use existing codecs, no second serializer. |
| B `_clean_user_poststate_body:848–873` | Fresh ordinary C2 `['user']`, physical sources/all destinations, exact complete USER inventory/context/revision, exact raw AND parsed original-derived marker, current graph and C `_check_owned_bindings`. Reuse whole body, not a copied subset. |
| C `_check_owned_bindings:377–390`, `_check_directory_appearances:349–374`, `_owned_lock_binding:881–919` | Original C1 role/nearest-parent anchors plus exact parent-first USER owned rows and actual current child/parent identities. Handles formerly absent USER now filled; preserve pending PROJECT and source-only roles as actual original bindings. No new historical pins sampled today. |
| B `_physical_transition_world:477–560` | Original real source files/context and source-only retained roots; completed USER uses C3a-derived postinventory. Ordinary unprojected acquisition already fits clean U2. No blocker filtering or caller reader required. |
| B `_prepare_domain:310–408`, `_baseline_bytes:189–307` | Explicit complete baseline validated against original inventory/context, including supported project config. `_LIVE_BASELINE` sentinel differs from supplied empty; closed mode has no live fallback. Reuse marker, graph, derived and standard-pointer algorithm. |
| E `_ClosedSnapshotFiles:3869–3892`, `_derived_changes:4294–4314`, `_validate_store_snapshot:4400–4614` | Missing closed entries raise; explicit absence and no-lesson/inactive branches stay closed. Original instruction/projection/config bytes remain pinned; do not preseed missing outputs or silently repair zero-target graphs. |
| M `_validate_transition_world:1379–1451` | Original raw SHA, USER-first/ASCII project order, exact ordered prefix, ALL original baselines, original duplicate/graph/publication/compatibility decisions, real fresh whole-world comparison. Public C2 unchanged and authoritative. |
| M `_build_plan:910–1061`, `_current_link:534–646`, `_pin_unfinalized_legacy:724–772` | Real raw source/receipt/reference/origin pins, source-only journal query at 1025–1031 and repeated destination receipt inventory at 1038–1049. Preserve every acquisition and error. |

Positive provenance starts at B `_publish_and_complete_first_user:960–986`: pristine C1 → C `_owned_first_user_completion:1672–1761` → shared `_owned_domain_prearm_body:1506–1650` → B `_publish_first_user_held:912–957` → actual E guarded core/callback → cleanup → full A1 proof → exclusive committed/temp writes, replace/fsync, exact invocation readback/full U2 proof → normal contexts close. Result has six keys and reports `published-recorded`/`applying-user-committed`, not job completion.

The observer runs AFTER those contexts close, without acquiring private/canonical writer locks. Quiescence plus repeated freshness observations is not a lease, atomic snapshot or reusable authorizing world. Current prearm's descriptive active-journal blob remains immutable and does not imply a surviving actual journal.

## 3. Exact proposed internal interface and closure

Add only B internals and `T/test_user_store_completed_prefix.py`; no C/M/E runtime changes, producers, accepted tests/reports, other plans or ledger edits in this implementation cut. The first implementation edit is the deferred B entry docstring correction (§5).

```python
B._observe_committed_user_prefix(*, original_raw, approved_plan_file_sha256,
    home_dir, job_id, authorization_file, action)
# Internal acquisition/proof helper only; fresh local facts, not a capability.
B._prepare_after_committed_user(*, original_raw, approved_plan_file_sha256,
    home_dir, destination, job_id, authorization_file, action) -> B._TransitionPreparation
```

No caller transition/baselines, expected writer summary, receipt, authority object, owner map, reader, phase/checkstate/skip flag, callback or cached validated observation. Unknown kwargs refuse. Both fixed entries reject malformed/excluded action before invoking the broader authority reader, including independently rollback-authorized assertions. Validate exact raw input against independent approval and freshly retained raw; no caller poststate.

Observation helper steps:
1. Reuse C `_revalidate_completion_authority`, then fresh `_read_completion_inputs`; compare the first three raw fields with authority acquisition. Require nonnull prepared AND committed, and exact typed U2 (`applying`, sequence 2, USER committed, every other domain pending/null, original history/readiness/rollback unchanged), relying on the closed reader's full reconstruction, not hand-validating a subset.
2. Use C `_plan_input` and a fixed private hash-checking blob loader as in B's U2 wrapper; C `_decode_prearm` rehydrates ALL original baselines; the closed completion reader also independently verifies the seven-field receipt. Build paths from AUTHv2's asserted original and external assertion, not mutable job locator.
3. Call existing `_clean_user_poststate_body` for USER with these freshly acquired facts. Its actual positive owned check covers original anchors, every recorded child and parent; do not replace it with C's weaker logical-prefix observation alone. Metadata is verified current claims under Option A, not cryptographic creation history.
4. Close acquisition with fresh external/retained/private reads, full closure and original/owned physical pins; compare the five raw fields and authority locator/status against this call's starting observation. These are stability checks within a query, not reconstructed writer expectations. Do not cache facts across calls or print raw data/private session identities.

Adapter steps:
1. Obtain the fresh USER proof above, derive order from the original plan via public C2; construct only `{schema_version:1,kind:'committed-prefix-v1',completed:['user'],baselines:ALL persisted originals}` internally. Never accept caller-selected completions, active A/completed B composition, marker discovery or A1 canonical-afterstate adoption.
2. Require a remaining next domain and exact string `destination == domain_order[1]`, not USER/unknown/later ASCII project. No remaining domain raises explicit `no pending domain`; even USER-only U2 remains applying, never ready/finalized.
3. Factor only B `_prepare_transition_domain:596–635`'s common candidate/explicit-preimage/encoding body into a private helper fed internal validated facts. Old entry still performs its original C1 authority/C2/physical checks and returns its old field schema. New wrapper supplies positive U2 physical facts, never a caller-selectable reader or permissive C1 flag.
4. For writing PROJECT call `_prepare_domain(..., baseline=baselines[destination])`; use original PROJECT inventory/context as before, exact C3a afterinventory/context/marker and project-root confinement. Compare actual candidate prebytes to original closed preimages with C's nofollow/single-link reads; no `_capture_baseline`, afterstate-as-before or missing-entry fallback.
5. For zero-target next PROJECT, ordinary C2's original as-is graph/projection proof remains mandatory: return `verified-no-write`, empty changes/preimages and null marker, identical before/after; do not invoke selected-domain `_prepare_domain` to generate a repair/marker. No private verified count/phase changes.
6. Repeat the fixed USER/world proof after candidate derivation and compare same-call raw closure plus candidate preimages/selected physical pins before returning. A late source/receipt/journal/context/identity drift refuses, not a cached-success result. No lock or claim of immunity between checks.

Return the existing immutable `_TransitionPreparation` fieldset unchanged: `status,destination,original_raw,approved_plan_file_sha256,changes,preimages,marker_raw,before_inventory_raw,after_inventory_raw,before_context_raw,after_context_raw,confinement,physical_expectations_raw,authorization='not-granted'`. Changes/preimages are immutable sorted Path/bytes-or-None pairs; JSON facts remain bytes, no mutable dict escapes. Preserve exact approved raw bytes.

For the NEW wrapper's physical JSON specify exactly `initial_bindings,current_bindings,prospective_target_parents,observed_prefix_directories_not_owned,verified_user_owned_directories,locked_fd_proof,scaffold_ownership_proof`. `verified_user_owned_directories` contains copied existing USER rows checked against actual current endpoints; observed prefix paths come from `_check_transition_bindings`, never supply ownership. Both booleans stay false: no current held FD or selected PROJECT scaffold provenance. New sampled current/parent bindings are observations, never original/creation authority. Old wrapper's physical JSON remains unchanged.

## 4. Future TDD tasks and adversarial acceptance

Each numbered task is RED → smallest B-only implementation → focused GREEN plus unchanged controls. Characterization may be initially GREEN; missing helper/fixture errors are not semantic RED. All tests import fixture modules, never bind old TestCases into discovery. Do not run discovery while another worker edits/owns RED.

### Task 1 — real producer fixture and docstring clarification

**Files:** B docstring only; create T new module. Change `_publish_and_complete_first_user` wording to `no progressed-job resume/adoption/progress loop`, preserving pristine C1 explicit retain-true resume and every A1/partial/U2 refusal; no error-semantics changes.

Add `CompletedPrefixTests.test_real_u2_next_project_matches_original_c3a`: module-qualified reuse of `test_user_store_private_completion_execution.CompletionExecutionTests`/`test_user_store_transition_publication.PublicationTests`, whose `job(existing=False,large=True)` uses `test_user_store_transitions.TransitionViewTests.reviewed` (both USER and real writing PROJECT mappings, lesson/evidence/case graph). Run actual new C5.2 publisher, not `commit_first` plus forged U2. Compare PROJECT candidates/preimages/context/marker against an independent pre-USER C3a derivation retained by the test. Assert project pointer absent remains absent, USER real marker/receipt and all raw approved/prearm/blob bytes preserved.

Add configured/retained-project variant before original approval: real `test_user_store_current_links.CurrentLinkTests.fixture('project',confirmation=True)`/`approve`, with `test_user_store_owned_execution.OwnedExecutionTests.source_job` as the source-only/declared scaffold recipe. That existing helper maps incoming rows only to USER: the NEW fixture must add distinct-ID PROJECT incoming graph and review it with the existing classification factory BEFORE C1, not edit the approved plan afterward. Retain actual config/configuration-owner/current receipt/reference-only endpoints; never delete legitimate producer metadata to make a whitelist pass. Use direct real producer helpers or existing bounded isolated fixture producer calls, no new ad-hoc launcher.

### Task 2 — fixed current-U2 proof without writer invocation parameters

**Files:** B new fixed observer; T new tests. Add `test_u2_current_closure_not_writer_capability`, then implement §3 observation steps using the shared proof body. No public/old wrapper signature changes. Test calls after actual contexts close with no expected-summary argument; old U2 writer-invocation tests remain unchanged controls.

Add `test_refuses_unrecorded_partial_unknown_and_wrong_identity`: real P0, real published-unrecorded A1, A1 orphan receipt, temp summary, U2 missing reference, extra blob/domain/file, wrong job/home/hash/header/types/sequence/order/domain-map/context counts, unknown progress/history/readiness/inverse; exact snapshots preserved and no repair/adoption. Retain strict private bounds and exact referenced union, not filename-shape acceptance.

Add `test_authority_locator_retention_and_excluded_action`: fresh external AUTHv2 required; exact-byte alternate original location in mutable job refuses, private retained auth is not external assertion, raw substituted assertions refuse. Apply requires exact original; missing/changed regular original query accepts only explicit resume+retain-true, retain-false/symlink/FIFO/hardlink refuse. Independently rollback-authorized malformed/excluded actions refuse BEFORE reader spy. This is a read-only query, never progressed execution.

### Task 3 — shared candidate extraction, next order and no-write closure

**Files:** B narrow candidate helper/new adapter; T tests. Add `test_next_ascii_domain_only_and_no_more_domains`, `test_zero_project_as_is_without_progress`, `test_all_original_baselines_no_live_capture` and implement adapter steps. Include two projects named in reverse insertion order; only ASCII-first is selectable. USER-only U2 explicitly refuses no-next, preserving readiness. Zero PROJECT still has actual USER publication/receipt and independent original graph validation, not a wholly empty migration.

Require unchanged old C3b/C1 preparation signatures/receipts/physical JSON; default importer and both pristine publishers refuse U2 before effects. Spy `_capture_baseline` to fail during inspection; complete closed data reaches `_prepare_domain` for every required writing derivation. Empty/missing/extra/repinned malformed baseline/context topology must reach intended closed guard, never filesystem fallback. Preserve original project root/nearest-parent pins and exact instruction prefixes/config bytes; absent output setup stays absent.

### Task 4 — whole-world freshness, pins and read-only proof

**Files:** T new tests; only minimal B corrections. All successes AND refusals compare complete relevant bytes, directory/node kinds, modes and device/inode snapshots (`snapshot_nodes` plus fixture-root entry); record intentional injected drift separately, then require no further effects. Fail-on-call spies cover C ownership/mkdir/exclusive/fsync/prearm writers/owners and E all writer/checked/POSIX locks, atomic writes, ordinary/guarded/shared transactions, recovery, initialization; also Path mkdir and os replace/rename/unlink at the query boundary. Spies begin AFTER actual producer publication.

Add `test_foreign_journals_declared_and_source_only`: real foreign guarded-core retained-journal recipe from `OwnedExecutionTests.test_foreign_real_pending_declared_and_source_only_preserved_after_own_rollback`; original config restored before proof so stale payload/root appearance does not mask journal rejection. Snapshot foreign subtree and verify query never recovers/deletes it. Inject after initial positive proof and at repeated inventory/end-proof boundaries too; no own-journal exception exists here.

Add `test_raw_source_and_context_drift_after_positive_proof`: raw handoff, configuration owner, current receipt and reference-only evidence whitespace mutations that preserve parsed meaning; other destinations, pending project config/instructions, USER whole inventory/marker/graph/readiness drift. Reuse `CompletionExecutionTests.test_all_protected_raw_sources_at_actual_execution_boundaries` fixture paths, but inject during the new query. Every call re-reads the world, no prior observation acceptance.

Add `test_original_root_owned_child_and_repinned_claims`: source origin/canonical/project root or original nearest-parent replacement; genuine USER owned directory/descendant replaced while USER root unchanged; symlink/hardlink and extra descendant refusal. Repin outer prepared/committed/summary/blob references so invalid inner path/owned-parent/context claims fail semantic/pin guards, not stale hashes. During-query substitute another valid repinned transaction/preparation/receipt/raw summary; require same-call raw stability refusal. Separate pre-call valid whitespace/nested-key re-encoding positive: retain exact raw SHA semantics and independently derived logical hash; do NOT promise detection of all history-equivalent substitution without an anchor.

Add `test_large_raw_immutability_and_noncapability`: carry actual exactly 17 MiB approved raw through C1 → real C5.2 USER → fresh U2 → PROJECT query, preserving exact bytes throughout; shared 64 MiB/256 domains, JOB 1 MiB/AUTH 16 KiB/evidence 32*PLAN unchanged, separate over-limit refusal. Tuple/bytes are immutable, supplied result/view/reader/status kwargs refuse, no prompt/private-session output. No new large persisted blobs.

## 5. Later dependency cuts — mapped, NOT implemented here

1. **Prefix-aware private preparation/progress codec BEFORE PROJECT arm.** Explicitly design closed USER-committed + PROJECT-prepared (and eventual PROJECT-committed) summaries, sequences, exact paths/references/blob unions and finalizers. C `_evidence`, `_derive_closed_prearm`, `_derive_private_completion`, `_read_domain_inputs`, `_close_domain_layout`, `_armed_summary`, `_write_prearm_files` currently encode first-domain/P0/A1/U2 only. Keep their current production admissions until the next separately reviewed positive controller/world proof lands; a pure representational codec must not enable production adoption.
2. **Prefix-aware retained owner/prewrite/active proof.** C `_capture_original_prearm` rejects nonempty prefix and captures clean originals; `_fresh_owned_prewrite` selects order[0] and compares every original baseline to live bytes, incompatible with completed USER. Future path must reuse persisted originals and verified USER poststate while acquiring actual PROJECT root FD, exclusively creating only PROJECT parents and retaining memory-owned pins. B `_read_armed_domain`, `_verify_active_journal` and M `_validate_active_transition` need fixed prefix-aware siblings/shared internals: complete USER proof plus exact PROJECT journal/backup/effective candidates inside the REAL callback, all other/source-only journals blocking. No generic recovery/string filtering.
3. **Guarded PROJECT publication + private completion only after both prerequisites.** Reuse one canonical engine, project-root confinement/standard pointer authority; actual FD and active callback, clean whole prefix and exact invocation prepared/committed/summary lifetime checks together. Map old/new owner finalizers before writing another private file. Add actual completed USER + active PROJECT combined foreign-journal tests then; C5.3 cannot claim them from synthetic claims. No writer consumes C5.3 observation as permission.

General N-domain loop/receipts, zero-target private progress, readiness/history, clean lost-return classification, interrupted/mixed-journal recovery, inverse/rollback and CLI stay separate later gates. Preserve every producer/source file during migration; later separately explicit valid receipt-backed bookkeeping without canonical payload reapplication remains allowed, not an exception to this job's source pins. No permanent activation marker/generation/global fence after optional history loss and no tamper-evident history guarantee.

## 6. Future commands, review and limits

Run only after parent independent plan review/dispatch, from `/home/sean/Code/skills`; not run during planning. For EACH launch create a fresh HOME=USERPROFILE before imports; scrub all four routing variables. Use cached offline no-sync unittest discovery only:

```sh
fixture_home=$(mktemp -d /home/sean/.hermes/cache/scratch/u01-completed-prefix.XXXXXXXX)
env -u PLUGIN_ROOT -u PLUGIN_DATA -u CLAUDE_PLUGIN_ROOT -u CLAUDE_PLUGIN_DATA \
  HOME="$fixture_home" USERPROFILE="$fixture_home" PYTHONDONTWRITEBYTECODE=1 \
  UV_OFFLINE=1 UV_CACHE_DIR=/home/sean/.cache/uv TMPDIR=/home/sean/.hermes/cache/scratch \
  timeout 900s rtk uv run --no-sync python -m unittest discover \
  -s tests/session-learning -p 'test_user_store_completed_prefix.py' -v
```

Focused RED/GREEN use that new module pattern. Unchanged controls, each with fresh setup: patterns `test_user_store_private_completion.py` (accepted 15), `test_user_store_transition_publication.py` (12), `test_user_store_private_completion_execution.py` (17), then `test_user_store*.py`. Parent independently runs full `test_*.py` after edits settle, same isolation/900s process bound and tool allowance; previously accepted full duration was about 587s, not a benchmark or future predicted output/count. Track any promoted background process with notification/process wait to ACTUAL exit; wait-window timeout is not process timeout. Do not relaunch a still-running gate.

Missing cached runtime/new denial stops and is reported unexecuted: no install/network/alternate launcher or retry of historical denied extract/AST/hash/count/compile/focused probes. Static SPEC then QUALITY inspect exact diff/binding sources; parent final real full and sequential reviews per accepted cut, with actual evidence attributed separately. Parent stages only authorized owned paths, excludes AGENTS, checks raw tracked AND staged new-file whitespace via `rtk proxy git diff --check` / `rtk proxy git diff --cached --check`; this planning task stages nothing.

Failure model remains explicit all-writer quiescence and process interruption with kernel/filesystem alive; no power/kernel/storage, hostile ancestor rename or native Windows/macOS assurance, no multi-directory atomicity. Preserve C5.2 ordinary postpublication Exception/partial-U2 uncertainty semantics. Performance checkpoint is DEFERRABLE per `docs/session-learning/evaluation-results/u01-pre-c5-performance-isolation.md`; no sample/noise collection now. Frozen baseline `84ecd483fac30e8204264d4e73fb2f6f404a29f5` and tool `ee3a8275ddeb3e8e4647cceb6a817114188a8252` immutable; final paired gates remain open. Existing exit-0 zle/TERM warnings remain undiagnosed; do not investigate here.
