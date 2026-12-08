# First-PROJECT P2 execution — bounded ownership/prearm acceptance

## Parent acceptance — latest disposition

The bounded P2 cut is accepted after independent static SPEC (including finalizer-delta re-review) and independent static QUALITY PASS, and the parent's raw scoped staged whitespace check, including the new test/report, exited 0. AGENTS.md is excluded. These reviews inspected code without executing tests. Earlier checkpoint/pending statements below describe their historical point in the sequence and are superseded by this disposition; their results and limitations are not rewritten.

Execution remains accurately separated: the parent read back the worker's pre-finalizer 933-test full run as exited 0; the later finalizer change has two genuine RED-to-GREEN regressions and five selected affected phase/rollback controls passing. That historical full run is not validation of the later fix. No duplicate parent or new broad/full run was performed. The corrected targeted/milestone policy governs future verification.

Acceptance covers held PROJECT ownership/private prearm and combined-world guards only. It does not complete U01, authorize a live migration or another stage, provide a production PROJECT publisher/P4/progress/recovery route, or establish final performance acceptance. Work pauses at this checkpoint before further implementation scope is selected.

## Current disposition and user-directed stop

The confirmed late-blob provenance defect is fixed in the uncommitted working tree, with real held-context RED/GREEN evidence. The remediation worker's owned, unchanged-control, broad-store and full-suite runs below all completed successfully. **This is not P2 acceptance or SPEC/QUALITY approval.** Work stops at this checkpoint for parent/user scope review; no feature stage, publisher, P4 writer, continuation or recovery was added.

During the already-running full suite, the user superseded the earlier per-fix broad/full instructions: use risk-based targeted verification for actual changes, with broad/full runs only at significant named milestones and one designated full runner. The same already-running bounded full run was allowed to finish. No new test launch, duplicate control run or verification cycle was started after that direction. No duplicate parent full run is automatically required by this report; absence of one is not a per-fix verification defect.

Elapsed time came mainly from the serial, overlapping correctness gates required by the earlier dispatch: the owned module took 706.022s, broad store 1423.868s, and full 1457.169s, in addition to the finite method and focused controls. These are actual unittest correctness durations, not performance samples or an attribution of the earlier timeout's cause.

## Exact scoped remediation

Only these three task-owned files were edited by this remediation worker:

- `plugins/mullans-productivity/skills/session-learning/scripts/session_learning_user_store_coordinator.py`
- `tests/session-learning/test_user_store_project_prefix_execution.py`
- `docs/session-learning/evaluation-results/u01-coordinator-project-prefix-execution.md`

The preexisting B/M changes, protected `AGENTS.md`, parent plan and ledger were not edited or staged. Nothing was staged or committed. Runtime/test sources stayed fixed throughout the final broad and full runs.

`_write_missing_prearm_blobs` now requires an explicit captured `known_existing` mapping, with no optional existence-based fallback. The PROJECT controller copies the complete freshly verified U2 blob mapping into an immutable mapping before its final prewrite boundary. The old USER writer freshly validates closed C1 and captures only its verified initial-ready reference, if present. Actual C1 without initial readiness requires an absent blobs directory; that writer exclusively creates it, rather than adopting an existing directory. Neither path repairs a required existing blobs directory.

At IO, the shared helper requires the exact captured namespace and private 0700 directory, validates every captured member (including USER references unused by PROJECT) through existing private checked-file reads, exact bytes and content digest, and refuses missing members. Only captured members can deduplicate. Every new digest uses `_exclusive`, even if matching bytes appear after the namespace check. The helper does not infer writer ownership from content or add a historical blob-inode guarantee. Existing private file mode/nofollow/single-link checks, 13/7 metadata, raw versus logical hash semantics and phase gates remain unchanged.

## Remediation execution evidence

All rows are remediation-worker executed, using the original cached unittest family with fresh scratch HOME=USERPROFILE before imports, all four plugin routing variables scrubbed, bytecode disabled and offline uv settings. Focused commands retained `timeout 900s`; the fresh broad/full commands used the explicitly authorized `timeout 2400s`. No dependency/network fallback, manual producer probe or performance benchmark was used.

| Selector / stage | Actual result | Unittest duration | Actual exit |
| --- | --- | --- | --- |
| `test_late_blob` before runtime fix | 3 intentional assertion failures | 16.914s | 1 |
| First post-fix finite `test_raw_protected_sources_stay_real_prewrite_active_and_after_cleanup` | 1 passed | 150.007s | 0 |
| `test_late_blob` after fix | 3 passed | 12.754s | 0 |
| `test_p3_readback_raw_sources_and_separate_origin_checkout_stay_real` first execution | 1 passed, five fault subcases; characterization, not RED | 34.846s | 0 |
| Entire owned `test_user_store_project_prefix_execution.py` | 27 passed | 706.022s | 0 |
| Unchanged `test_user_store_private_completion.py` | 15 passed | 25.390s | 0 |
| Unchanged `test_user_store_transition_publication.py` | 12 passed | 37.744s | 0 |
| Unchanged `test_user_store_private_completion_execution.py` | 17 passed | 181.256s | 0 |
| Unchanged `test_user_store_completed_prefix.py` | 18 passed | 100.498s | 0 |
| Unchanged `test_user_store_project_prefix.py` | 14 passed | 40.924s | 0 |
| Fresh broad `test_user_store*.py` | 561 passed | 1423.868s | 0 |
| Already-running full `test_*.py`, completed without relaunch | 933 passed | 1457.169s | 0 |

Tracked handles: RED `proc_e06d0998448b`; finite method `proc_a8be5c52d49f`; targeted GREEN/first-GREEN source characterization `proc_a4bf54343590`; owned module `proc_cf9a229788b4`; serial unchanged controls `proc_cf4c7db92e81`; fresh broad store `proc_a9c0b947510f`; full `proc_f945b0bad488`. All reached actual process exit. Wait-window timeouts were not test exits. Nonfatal zle/TERM warnings remain separately classified.

The real RED injected valid producer-derived bytes only after the actual final production preflight, at the shared IO wrapper while real private ownership and the actual PROJECT-root FD were held. For an unknown new digest with exact expected PROJECT bytes, old IO returned and the owner yielded: adoption was observed, not inferred from a later generic parse failure. For a removed verified shared USER digest, old IO recreated the same content with a different inode and the owner yielded; an open FD kept the removed inode allocated to exclude reuse ambiguity. Removing a USER-only reference also showed old IO returning before a later closure refusal. All three now refuse at shared IO before PROJECT preparation/temp/summary advancement, without restoring the deliberately removed reference. Original USER canonical files and all unaffected private files/blob identities remain unchanged. Injected collision bytes/inode are preserved; earlier legitimate empty canonical scaffolds are not falsely described as globally absent effects.

The owned module also characterizes a matching new collision injected inside `_exclusive`, after the namespace check: exclusive creation refuses and preserves the injected file, without adopting or deleting it. Its existing private-IO matrix continues to verify unchanged known USER blob/file identities on the valid dedup path and faults.

The new P3 readback characterization uses the genuine configured fixture with a distinct next PROJECT root. After exact P3 physical acquisition and a positive complete production prewrite proof, it injects meaning-preserving whitespace into raw handoff, configuration-owner, reference-only and current-receipt files, separately. A fifth subcase replaces the other protected source-origin checkout root while retaining the actual selected PROJECT root and source canonical-store identity/content. Production guards refuse before core. The explicit source fault, exact P3 private state and USER state survive without repair. This covers those named readback combinations, not every source/phase/alias permutation.

## Checkpoint limits and pending decisions

No runtime blocker was observed in the completed remediation gates. Independent SPEC/QUALITY review, user/parent checkpoint review and any eventual scoped staging/commit remain unperformed; no acceptance is claimed. The remediation did not start a new raw Git whitespace gate after the stop instruction. The historical tracked-files-only check below is not relabeled as a current remediation check, and no staged/new-file whitespace PASS is claimed.

No further broad/full or duplicate control run was launched after user steering. Future checks are to be chosen by the parent under the corrected targeted/milestone policy, not automatically repeated from this worker's output. Further source/authority/IO combinations remain possible independent review findings; this is not an exhaustive cross-product, hostile-ancestor/crash-durability proof or new historical ownership guarantee. Sources, unsupported partials and deliberate test-fault evidence are preserved according to their actual phase; no production PROJECT publisher/P4 or repair/adoption route was added.

## Historical initial dispatch report — INCOMPLETE, NOT ACCEPTED

The following original report is retained as historical evidence. Its earlier timeout, static-only finding, unexecuted full gate and then-remaining work are not retroactively GREEN. Current remediation results and the superseding verification policy are recorded above.

## Disposition and stop condition

**Do not land this cut as complete.** The scoped implementation and owned execution tests are uncommitted and unstaged. The owned module passed 22 tests, and all five requested unchanged focused controls passed. The broad `test_user_store*.py` gate then exhausted its explicitly declared **1200-second process bound**, returning **124** without a unittest completion summary. Work stopped at that actual process exit; the gate was not relaunched, its bound was not increased, and `test_*.py` was **not launched**.

A separate **blocking static finding remains unfixed**: the shared `_write_missing_prearm_blobs` routine distinguishes paths by their existence at IO time, rather than by membership in the actual controller's previously verified USER blob set. Consequently, if a new expected PROJECT blob appears with matching bytes after the last preflight but before that routine handles it, its existing-file branch can adopt it. Conversely, a shared, USER-referenced blob that disappears at that boundary can be recreated by its missing-file branch. This does not satisfy P2's explicit known-USER-only deduplication and no-adoption requirements. The finding was reported while the broad gate was still running, before any further admission broadening or source edits. It is source inspection evidence, **not a newly executed exploit regression**.

The local new P3 entry is therefore not ready for acceptance despite the focused GREEN. No fallback/stub, completion writer, or production PROJECT publisher was added to conceal the gap. No SPEC/QUALITY approval is claimed.

Base and final observed Git HEAD: `643fa4cd139e79bfc027d847b371801a18d0b049`. Protected user `AGENTS.md`, parent-owned plan clarification, and parent ledger changes were not edited or staged by this worker.

## Scoped implementation present in the working tree

Only the following runtime files were modified, under `plugins/mullans-productivity/skills/session-learning/scripts/`:

- `session_learning_user_store_coordinator.py`: fixed `_owned_first_project_prearm` request; private-outer/actual checked PROJECT-root-inner lifetime; real U2 capture and original J0 reconstruction; invocation-local whole-prefix memory; separate USER/PROJECT ownership closure validation followed by ALL-role union checks; shared exclusive directory creator; fixed physical U2/P3 acquisition and P1 file-map closure; exclusive PROJECT preparation and sequence-3 summary publication/readback; lifetime-bound prewrite/active/after-cleanup guards. The late blob IO issue above remains blocking.
- `session_learning_user_store_import.py`: extracted the actual common complete-domain inventory/context/revision/raw-plus-parsed-marker/graph proof without baking ordinary USER C2 into that shared body; preserved the old USER wrapper's ordinary C2 and physical checks; added positive combined prewrite, fixed P3 active acquisition, and full-prefix clean proofs. Shared the actual journal/backup/candidate/topology algorithm rather than substituting an expected inventory for acquisition.
- `session_learning_user_store_migrate.py`: shared the existing positive active acquisition/comparator body behind fixed old empty-prefix and new USER-complete/first-PROJECT-active entries. Initial destination classification, repeated receipt inventory, and transaction-subroot queries continue through the verified private acquisition; unrelated roots/errors and direct source/receipt/endpoint reads remain real.

New files:

- `tests/session-learning/test_user_store_project_prefix_execution.py`
- This report, written after the final gate exit.

The execution driver exists **only in the new test module**. It invokes exactly one existing guarded core transaction per successful driver invocation and retains private P3. There is no production PROJECT publisher, PROJECT committed writer/P4 admission, progress loop, ready/history/inverse output, CLI/default importer change, or E/core/extensions/hook/schema change.

## Execution record

All rows below are worker-executed, not parent- or reviewer-executed. Durations are unittest correctness-run observations, **not performance measurements**.

| Gate / stage | Actual methods and result | Unittest duration | Actual command exit |
| --- | --- | --- | --- |
| Initial owned RED | 3 failures: missing actual U2-to-PROJECT owning context; genuine producer fixture setup succeeded | 12.891s | 1 |
| Initial composition GREEN | 3 passed | 49.783s | 0 |
| Expanded owned characterization | 11 passed | 194.714s | 0 |
| Expanded characterization with union-cap test | 16 run; 1 fixture/selector failure: tightening the general envelope cap masked the intended blob-union cap boundary | 407.496s | 1 |
| Semantic/observation RED | 19 run; 2 failures, classified below | 447.261s | 1 |
| Final owned focused module | **22 passed**, only the new module's own methods | **668.049s** | **0** |
| Unchanged `test_user_store_private_completion.py` | 15 passed | 25.906s | 0 |
| Unchanged `test_user_store_transition_publication.py` | 12 passed | 38.023s | 0 |
| Unchanged `test_user_store_private_completion_execution.py` | 17 passed | 183.148s | 0 |
| Unchanged `test_user_store_completed_prefix.py` | 18 passed | 100.536s | 0 |
| Unchanged `test_user_store_project_prefix.py` | 14 passed | 40.128s | 0 |
| Broad `test_user_store*.py` | **Interrupted by declared process bound; no completed-suite count or PASS** | No unittest summary | **124** |
| Full `test_*.py` | **Unexecuted after mandatory stop** | — | — |

The semantic RED was the zero-target PROJECT refusal test: the initial implementation eventually rejected representation, but had already created canonical scaffolds. A writing-target gate was added before PROJECT preparation/creation, and the final focused run passed the exact no-effect snapshot assertion. The other failure in that run was an observation-fixture error: the FD observer compared the retained actual locked descriptor to a deliberately replaced path before production could enforce its original root pin. The observer now compares the actual FD to its captured acquisition identity, allowing the intended production pin refusal to execute. It does not manufacture a second FD or ownership from returned lock facts.

The union-cap test was corrected to tighten the bound only at the named union-preflight boundary, after the normal bounded U2 acquisitions. It uses actual producer-derived blobs; it does not replace the actual inventory or invent an oversized payload. This is not a physical 4097-file fanout experiment.

Tracked process handles: initial RED `proc_499ebe0c0544`; initial GREEN `proc_c8a5c62f4d7c`; expanded runs `proc_8f7a8a37d385`, `proc_4d8c0ed942b2`, `proc_333d60330af7`; final focused `proc_55a5effa7157`; unchanged controls `proc_39a4d2d9886f`; broad store `proc_a5b4dd60f6be`. Each was retained until its actual exit. The last broad output was inside `test_raw_protected_sources_stay_real_prewrite_active_and_after_cleanup`; there was no final suite summary. Observation-window timeouts were not treated as process failures or used to relaunch a gate.

Nonfatal shell/output warnings included `can't change option: zle` and `TERM environment variable not set.` These are not substitutes for, or explanations of, the actual test exits above.

## What the owned GREEN actually exercised

- Genuine C1 AUTHv2 to actual C5.2 USER publication/U2; those USER contexts return before the new PROJECT owner starts. Independent PROJECT C3a candidates are derived before USER publication, not by calling the new controller twice.
- An absent PROJECT canonical store and required nested target parents under an unchanged project root, and a configured retained PROJECT with distinct incoming classification established before raw approval/C1. No instruction pointer was preseeded or producer configuration deleted by the new tests.
- Actual PROJECT-root `_posix_writer_lock` descriptor observation while mkdir, evidence, private IO, P3 readback, prewrite, guarded callback, cleanup and final guard occur. Normal and injected failure paths verify descriptor closure. This is observation of the actual locked FD, not `_LockedRoot` facts or a second descriptor; E's existing production guarantee remains acquisition-time FD checking, not a newly added repeated-fstat API guarantee.
- Exact 17 MiB approved raw bytes through genuine USER publication, PROJECT P3 persistence/readback, actual PROJECT guarded core/ACTIVE callback and cleanup, with unchanged raw approval digest.
- Ordinary public C2 refusal with actual own prewrite scaffolds and ACTIVE metadata; private combined acceptance of exact own artifacts; ordinary public `['user','project']` C2 and both complete physical/domain proofs after cleanup while owners remain held. Private P3 remains prepared, with no PROJECT committed file or job-finished result.
- Real guarded-core journal/backups, effective ordering/pre-replacement observations and full candidate checks. Journal bytes, backup bytes, descriptor locator, candidate bytes and extra metadata-child fault cases execute inside actual PROJECT rollback. USER remains complete and unchanged by that rollback.
- Real foreign guarded-core rollback-failure journals prepared outside A's callback, with restored original config bytes and intact original pins. Their exact metadata is inserted during A's ACTIVE acquisition: a different declared domain at repeated receipt inventory, and separately a source-only transaction-subroot query. The actual PROJECT rollback preserves foreign bytes/inodes. There is no callback recovery or second/reverse A lock.
- Meaning-preserving raw handoff, configuration-owner, reference-only and current-receipt mutations after positive proofs at prewrite, actual ACTIVE and postcleanup boundaries. Prewrite refuses before core; ACTIVE faults roll back PROJECT; postcleanup faults preserve PROJECT-after/P3 instead of inventing undo. USER/source snapshots distinguish deliberate injection from publication effects.
- USER whole inventory, canonical/context projections, raw marker/graph bytes and actual owned-child identity checks; original PROJECT-root and producer-recorded current-link parent replacement refusals; an unrecorded pre-call empty descendant replacement positive without inventing a historical inode pin; selected PROJECT same-byte inode replacement refusal within the invocation.
- Fully rederived alternate USER transaction/preparation/seven-field commitment, whole P3 summary and exact blob union. The new closed P3 decoder accepts the changed structural closure first; the captured invocation memento rejects at prewrite, inside the actual ACTIVE rollback boundary, postcleanup and finalizer. A separate equivalent pre-call USER encoding is accepted as current Option-A evidence, not authenticated history. A valid PROJECT raw repin at P3 readback is independently closed before the invocation guard refuses it.
- Fixed request/action/type/unknown-kwargs gates, independent external/retained authority checks, original-file symlink/hardlink/FIFO refusals, explicit missing-original retained-copy resume positive, no P0/A1/later-domain/P3 adoption, and zero-target no-effect refusal.
- Actual producer-derived P3 then physical mode/link/missing/orphan/layout refusals; a pure-consistent P4 fixture still rejected by the fixed P3 reader. The unchanged pure control module retains old all-reader/publisher/default/query P3/P4 rejection checks.
- Exception injection before/after blob/prepared/temp create/write/flush/file-fsync/directory-fsync; partial writes of those files; exclusive PROJECT private-dir mkdir and child/parent fsync; summary replace/job-dir fsync; and P3 readback. No core executes until complete exact P3 readback. USER private files and original blobs retain their bytes/inodes in those fault cases; U2 plus private orphans, or exact P3 after replacement, are left in place with retry refusal and no adoption/cleanup.
- An actual checked-owner exit RuntimeError after core cleanup leaves canonical PROJECT-after and private P3, with no compensation or false successful return. Saved guards expire when the actual invocation exits.

These tests are not an exhaustive cross-product of every source, phase and IO mutation. In particular, late known/new blob provenance at the shared IO seam remains untested and unsound as noted above; new P2 source-origin checkout replacement, all raw source mutations specifically at P3 IO/readback, every directory/link alias permutation, and all authority retain-false/original-locator combinations were not separately injected in the new owner. Passing unchanged USER/C5.3 controls does not relabel them as new PROJECT execution coverage.

## Environment, commands and hygiene

Each test launch set a fresh scratch `HOME=USERPROFILE` **before imports**, scrubbed `PLUGIN_ROOT`, `PLUGIN_DATA`, `CLAUDE_PLUGIN_ROOT`, `CLAUDE_PLUGIN_DATA`, and set:

```text
PYTHONDONTWRITEBYTECODE=1
UV_OFFLINE=1
UV_CACHE_DIR=/home/sean/.cache/uv
TMPDIR=/home/sean/.hermes/cache/scratch
```

Only the authorized cached command family was used from `/home/sean/Code/skills`: `rtk uv run --no-sync python -m unittest discover -s tests/session-learning -p PATTERN -v`, with `timeout 900s` for focused launches and `timeout 1200s` for the broad store gate. The five focused controls were serial invocations, each with its own fresh HOME and process bound. No install, network, cache fallback, ad-hoc import/AST/hash/compile/count probe, live user store, or ZA4Mods operation was used. All producer data was synthetic disposable fixture data.

`rtk proxy git diff --check` initially reported an added blank line at C's EOF (exit 2); that was corrected before the final focused run. The last raw **tracked-files-only** whitespace check returned 0. The new test and this new report were not staged, so no staged/new-file whitespace PASS is claimed. Parent staging and the raw staged gate remain pending.

## Remaining work and limits

After a new authorized dispatch, the blocking IO change needs actual held-context RED/GREEN cases for (1) an unknown, correctly encoded same-content PROJECT blob appearing after preflight and (2) a shared USER-referenced blob disappearing at that boundary. The P3 writer must use its actual captured verified existing set: dedup only that set, refuse missing members rather than recreate them, and exclusively create every genuinely new digest even if a matching collision appears. Preserve the old USER path's contract and wire bytes. Then refresh focused/unchanged controls and complete bounded broad/full verification under an explicitly reviewed execution budget; do not silently lift or retry the exhausted bound. Independent parent SPEC followed by QUALITY and scoped staging remain required.

No production PROJECT publisher/P4 writer or resume/progress/recovery route is supplied. Sources remain preserved; later separately explicit receipt-backed bookkeeping without canonical payload reapplication remains permitted but was not called. There is no authenticated history, generation/terminal/activation fence, lost-return adoption, or global fencing after evidence loss.

All ordering claims concern exception injection with the process/kernel/filesystem alive and quiesced cooperating writers. There was no owned crash-kill durability experiment, power/kernel/storage failure test, hostile ancestor guarantee, native Windows/macOS verification, or atomic-world guarantee. The broad verification timeout is not a crash-recovery experiment. No performance samples were collected.

## Current normal-finalizer remediation — superseding checkpoint disposition

This section supersedes the earlier pending-remediation/checkpoint disposition for the confirmed P2 normal-finalization gap; historical reports and execution results above remain historical. The confirmed source/world-proof defect is now fixed in the uncommitted working tree with targeted RED→GREEN evidence. This is not independent SPEC/QUALITY approval or P2 acceptance. No further review dispatch, staging or commit was performed.

### Defect and minimal runtime change

Previously, normal finalization called only `same_prefix()`: independent authority, exact private RAW closure and directory pins were checked, but no complete current source/world proof ran. Meaning-preserving raw-handoff drift injected AFTER the driver's successful `held.after_cleanup()` and its public full-prefix C2/source/USER assertions could therefore return success. A core that completed without a cleanup proof also returned normally.

Only C's `_owned_first_project_prearm` finalization/guard bookkeeping changed in this remediation. Two invocation-local booleans record whether ACTIVE/cleanup has been attempted and whether the latest complete cleanup proof succeeded; neither is persisted or accepted from the caller. ACTIVE or cleanup entry invalidates the prior clean result. Normal finalization repeats the actual `after_cleanup()` guard after a successful cleanup, including `same_prefix()` before/after B's complete `_validate_prefix_clean`. That existing backend performs ordinary public full-prefix C2, real physical transition/source checks, both complete domain inventory/context/revision/marker/graph proofs and pins. An invocation that has entered ACTIVE/cleanup without a successful cleanup proof refuses normal return explicitly: no failed-clean-to-prewrite fallback. A prearm-only invocation instead repeats the actual complete prewrite proof, including captured target preimage/descriptor identities.

The normal-success checks remain inside the actual checked PROJECT-FD context. Exceptional yield unwind skips normal-success world proofs, preserving rollback/partial state and original exception classification rather than imposing postwrite prewrite checks. The unconditional `finally` expires saved guards; actual enclosing owners close the FD. The existing blob-provenance design and old USER owner were not changed. No additional writer, persisted phase, permission, compensation, recovery or P4/completion route was introduced.

### Exact targeted execution evidence

All commands ran from `/home/sean/Code/skills` using the authorized cached discovery family, fresh scratch HOME=USERPROFILE before imports for EACH launch, all four plugin routing variables unset, `PYTHONDONTWRITEBYTECODE=1`, `UV_OFFLINE=1`, `UV_CACHE_DIR=/home/sean/.cache/uv`, `TMPDIR=/home/sean/.hermes/cache/scratch`, and `timeout 900s`. Each synchronous terminal call returned its actual exit and complete unittest summary; no background process handle was returned for these calls, and none remains running.

| Launch / exact selectors | Actual result | Unittest duration | Actual exit |
| --- | --- | --- | --- |
| RED, `-k test_normal_finalization_`, before any finalizer runtime edit | 2 tests; 2 expected assertion failures, both `ValueError not raised` | 23.892s | 1 |
| GREEN, identical `-k test_normal_finalization_`, after runtime edit | 2 passed | 23.571s | 0 |
| Selected existing phase/rollback controls, five explicit `-k` selectors listed below | 5 passed | 136.843s | 0 |

The two new exact methods are:

- `test_normal_finalization_rechecks_raw_source_after_positive_cleanup`: configured genuine fixture, existing real driver and core; injects meaning-preserving raw-handoff whitespace only in `before_exit`, after all driver source assertions. The old code's RED is therefore missing finalizer refusal, not a fixture snapshot failure. GREEN verifies the deliberate source bytes remain, USER canonical snapshot is unchanged, every PROJECT oracle change retains its aftercontents, private sequence 3 remains PROJECT-prepared with the exact prepared digest, no PROJECT committed file or journal exists, no `exit` success event occurs, and the captured cleanup guard expires. Existing `lifetimes()` observes the actual held PROJECT FD and verifies closure, not a substitute descriptor.
- `test_normal_finalization_refuses_core_without_cleanup_proof`: genuine guarded E/core with the real `held.active` validator, deliberately omits `held.after_cleanup()` and attempts normal owner exit. RED observed success; GREEN requires explicit cleanup-proof refusal while preserving PROJECT aftercontents, unchanged USER, sequence-3 P3 and no PROJECT commitment. Actual FD release is checked by the same lifetime observer.

The five existing controls were selected together with separate repeated `-k` flags (OR selection confirmed by the actual five-method output):

- `test_configured_project_retains_original_metadata_and_missing_pointer_publication` — successful configured PROJECT core/cleanup/normal finalizer and retained metadata; exercises CLEAN rather than erroneous postwrite PREWRITE finalization.
- `test_prewrite_ordinary_c2_refusal_and_actual_empty_scaffold_projection` — prewrite-only normal exit without core remains valid, including restored foreign-child refusal; exercises PREWRITE finalization.
- `test_active_journal_backup_descriptor_and_candidate_tamper_roll_back` — existing five concrete fault subcases; directly verifies ACTIVE exceptional rollback remains PROJECT-only and is not masked by new final proofs. The whole finite method was retained because it directly covers the changed exceptional guard lifetime, not as a broad unrelated matrix.
- `test_valid_whole_prefix_substitution_prewrite_active_and_postcleanup_memento` — existing prewrite/active/cleanup/finalizer subcases preserve the invocation memento refusal across normal and exceptional paths.
- `test_actual_owner_exit_error_preserves_canonical_after_and_guards_expire` — actual owner-exit RuntimeError remains the surfaced classification, preserving canonical afterstate/P3, suppressing success and expiring saved guards.

The new raw-source regression supplies the directly relevant postcleanup-finalizer failure-preserves-after control; the configured success control supplies normal CLEAN finalization. No 12-case raw-source matrix, 17 MiB case, containing module, old five-module ladder, store suite or full suite was launched. These are correctness observations, not performance samples.

### Hygiene, reused evidence and remaining limits

`rtk proxy git diff --check` completed with exit 0 after the final source changes (tracked-files-only; no untracked/new-file or staged whitespace coverage is claimed). Git status retains the original protected/parent/B/M dirty paths and the two existing untracked task files. `rtk proxy git diff --cached --name-only` returned no paths. This worker edited only C, the existing untracked execution test and this existing untracked report; AGENTS, B/M, plan and ledger remained untouched by this worker. Everything remains unstaged and uncommitted at HEAD `643fa4cd139e79bfc027d847b371801a18d0b049`.

C and the execution tests changed AFTER the historical 933-test/1457.169s full run (`proc_f945b0bad488`, exit 0, parent-verified). That full result is reused only as broader old-code evidence, NOT validation of this finalizer fix. The new diff is covered by the targeted RED/GREEN and five selected controls above. No full rerun or automatic parent duplicate was made, per the user-directed policy. Independent acceptance/review remains a parent decision. This is not exhaustive source/phase/concurrency coverage, a crash-durability test, or an atomic-world guarantee; no further admission or feature work was performed.
