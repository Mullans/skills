# U01 interrupted migration recovery — implementation execution evidence

Status: **Bounded recovery increment accepted after assigned targeted evidence, sequential independent SPEC/QUALITY and scoped staged whitespace passed.** Execution remains attributed to the designated runners below; static review is not test execution, full integration/performance acceptance, installation approval, or readiness/finalization acceptance.

## Authority, scope and revision

- Reviewed specification: `docs/plans/session-learning-migration-recovery.md`, including §8's corrected transient new-case-before-referenced-lesson boundary. Broader binding contracts: coordinator plan §4.3/§7/C4/C5 and accepted migration-progress plan/report.
- Branch: `feat/session-learning-retrieval-diagnostics`. Dispatch and final HEAD: `548dc86df7b73ec21a774f07a7e3a243c9e41299`; runtime baseline: `cee6eb0a5833de55d4e081c0bee767e82f6c2639`.
- At initial implementation handoff all task changes were **unstaged and uncommitted**. Protected pre-existing `AGENTS.md` changes were neither edited nor staged. The worker did not modify parent plans/ledger, old reports/tests, frozen benchmarks, installed skills or actual stores; later parent disposition/staging is recorded below.
- Modified runtime: `session_learning_user_store_coordinator.py` (C), `session_learning_user_store_import.py` (B), `session_learning_user_store_migrate.py` (M), and narrowly `session_learning.py` (E), all under `plugins/mullans-productivity/skills/session-learning/scripts/`.
- New files: `tests/session-learning/test_user_store_migration_recovery.py` and this report.
- Reuse the parent-verified historical **996 tests / 3700.952s / exit 0**, process `proc_b53baa6c7362`, for unchanged baseline contracts only. This worker did not rerun that suite or claim it proves recovery.

Initial implementation-handoff SHA-256 values, obtained with `sha256sum` (historical; remediation bindings follow below):

| File | SHA-256 |
| --- | --- |
| E | `520af30ed3a2a9cd68196184d52985dd8b51b18144e64c3769bc2c2de7340b18` |
| C | `8eacceadb4149689c179fb9fc5d808dcb3d7cd9ce1a017d6dfd47da238b1a467` |
| B | `4b43bf058af44a69f6a25aecd33d2b8a135cbd300cfa52efb3a40fdfdfc1339d` |
| M | `9aea616074e4f2d535bad8ad4df778aaca26820361c5503f292886f23e665cfc` |
| New recovery test | `4b31244f10b963eca62dd3a7559a0b2b28083632e2f558a36ae62492921f2097` |

Evidence is bound to changed bodies, not merely HEAD. Groups A–E ran on the stabilized initial recovery implementation; later corrections and added coverage were rerun only at affected selectors, as detailed below. The final changes after the group runs were: exact actual restored-graph validation confined to selected rollback; an equivalent linear-size pre-journal prefix comparison; reuse of the unchanged outcome constructor for recovery errors; independent source-only/continuation tests; and EOF whitespace removal. No runtime/test edits occurred during any running gate. No functional changes followed the final affected-selector executions. This is deliberately **not** a claim that every selector was run again against the final whole-file hashes.

## Implemented behavior

1. Normal `action='resume'` uses the same locator-only coordinator and its single actual private owner. It closes retained authority/preparation/blob evidence independently, selects only the exact next prepared writing store, and acquires its existing canonical directory FD without creating/adopting scaffolds. Original/owned/all-role pins and the actual held FD are rechecked.
2. Dedicated fixed recovery/recording readers admit only the exact prepared/completion-summary gap. Old finite/clean readers and caller signatures stay strict. All preceding writing/no-write progress, original baselines, exact private RAW/physical closure, initial readiness and external assertion/original-locator status remain bound throughout the invocation.
3. A real physical mixed-world classifier checks every selected file, unrelated retained file, protected context, directory and exact selected metadata before any recovery mutation. Every full-journal backup is required; pre-journal metadata must be exactly a complete-backup emission prefix and the entire canonical world must still be beforestate. Backup names use effective sorted indices, including gaps for absent originals.
4. The whole-plan comparator receives a logical original view **only after** actual mixed bytes/topology/descriptors have been proved. Every planner tree/context query repeats that physical proof; unrelated and source/source=destination reads remain real. Both complete original/derived-after graphs validate. A permitted mixed graph may temporarily lack the new lesson referenced by its already-written case.
5. The small selected-only E executor rechecks the full observation before its first effect, skips already-before targets, restores only selected effective targets in reverse order, and retains all journal/backups until whole beforestate, unchanged metadata/untouched physical identities and the **actual real complete restored graph** have been checked. It removes only exact selected metadata and retains an originally existing empty transaction parent until retry. It never scans or calls generic recovery.
6. Retry uses the exact persisted preparation/UUID/originals. Fresh invocation target identities are captured after atomic rollback and checked against the actual new engine descriptor; immutable byte authority is not rewritten. Real PREWRITE/ACTIVE/CLEAN/receipt/summary logic is shared with fresh publication.
7. Exact clean afterstate with no journal performs only missing private recording. An exact existing completion is not recreated; its bytes/inode remain unchanged. Missing/changed outputs/context, unrelated writes and nonexact selected completion RAW refuse before recording/replay.
8. The shared completion body rechecks authority and the real clean world between completion readback and summary replacement. Its fixed recording closure supports that known intermediate gap without broadening old readers. A rehashed replacement cannot be overwritten with a stale summary or become a new baseline across selected-owner exit.
9. Exceptions preserve their causes, prior outcome schema, actual canonical cleanup observations, separately observed recovered prior publication, and uncertain private state. There is no compensating cleanup after publication/private-recording uncertainty. Success still returns only `stores-complete-finalization-pending`, followed by the existing ordered loop/no-op verification.

## Launcher and execution ownership

The implementation worker was the only test runner. Every launch used repository cwd `/home/sean/Code/skills`, a new scratch HOME before imports, and exactly this runner/environment (only scratch prefix and exact selector tail varied):

```sh
fixture_home=$(mktemp -d /home/sean/.hermes/cache/scratch/u01-recovery-<gate>.XXXXXXXX) &&
env -u PLUGIN_ROOT -u PLUGIN_DATA -u CLAUDE_PLUGIN_ROOT -u CLAUDE_PLUGIN_DATA \
  HOME="$fixture_home" USERPROFILE="$fixture_home" PYTHONDONTWRITEBYTECODE=1 \
  UV_OFFLINE=1 UV_CACHE_DIR=/home/sean/.cache/uv TMPDIR=/home/sean/.hermes/cache/scratch \
  PYTHONPATH=tests/session-learning \
  timeout 900s rtk uv run --no-sync python -m unittest <exact-selectors> -v
```

All launches completed in the foreground with actual terminal exit codes. No process handle was returned or invented; no observation timeout, process cutoff, still-running gate, or relaunch of an active process occurred. There was no dependency/network/install fallback, containing-store/full discovery, overlapping broad gate, performance benchmark, or new 17 MiB/no-write-suite run.

The test module defines only its own `MigrationRecoveryTests(unittest.TestCase)` and composes helper instances through module-qualified imports/cleanup registration. It does not bind/import or subclass another discovered TestCase. The required twelve method names were also checked with source search; selected unittest outputs had exactly the requested method counts.

## Exact selector key and executed subcases

`R` = `test_user_store_migration_recovery.MigrationRecoveryTests`.

| Number | Exact method after `R.` | Executed cases |
| --- | --- | --- |
| 1 | `test_prepared_beforestate_retries_same_preparation_and_transaction` | Prepared user; prepared project after completed user + no-write prefix, including missing original path with explicit retained-copy permission; prepared user followed by ordinary no-write and later writing continuation; real automatic exception rollback leaving no journal and an existing context target with a new inode. Same persisted preparation/UUID; no original recapture. |
| 2 | `test_exact_afterstate_records_only_missing_completion_or_summary` | Missing receipt vs existing exact receipt; completed reentry; missing case/context and unrelated later file refuse; semantically equal but nonexact selected receipt RAW refuses before private IO; recovered-publication bookkeeping failure preserves cause/effect attribution. Canonical core/atomic-write/mkdir/unlink/generic-recovery fail-on-call controls; canonical subtree stable; existing completion byte/inode stable. |
| 3 | `test_own_mixed_journal_rolls_back_then_reuses_real_forward_path` | User and project real producer process exits after writing a new case but before its new lesson. Exact rollback before one actual same-UUID forward retry. An actual real restored-graph read is observed while selected metadata still exists; no mixed-state complete-graph admission check. |
| 4 | `test_prejournal_backup_prefix_requires_complete_unchanged_beforestate` | Empty, partial and full complete-backup emission prefixes; originally existing transaction parent preserved at retry entry; unknown temp, truncated backup, skipped-prefix backup and source raw-whitespace drift refuse without cleanup. Real engine mkdir/backup/pre-journal operations produce the metadata. These prefix producer probes call the real core on an already genuinely prepared synthetic state; the recovery controller itself holds real owners. |
| 5 | `test_all_entries_are_validated_before_any_restore` | Configured source=destination fixture with existing outputs/backups and new case; corrupt final backup, nonexact final journal bytes, extra nested directory, backup hardlink and symlink all refuse before executor/core/private effects. Restored valid fixture then succeeds. |
| 6 | `test_foreign_extra_and_source_only_journals_never_recover` | Own selected journal plus real failed-rollback foreign journal in same store, prior declared user store, legacy source partition, and separately a genuinely mapped source-only canonical project store outside all destinations. Foreign bytes retained; remove only deliberate fixture injection, then positive recovery. |
| 7 | `test_changed_outputs_context_sources_and_prior_prefix_fail_closed` | Changed new case, context, legitimate config.local, raw source, retained receipt, prior user output and retained lesson/reference endpoint; new formerly absent protected context; selected/prior root inode replacement and unrelated file. Refusals snapshot bytes/nodes and assert zero recovery/core/private writer calls, then restored fixture succeeds. |
| 8 | `test_recovery_authority_private_layout_and_physical_ownership_are_closed` | Extra private file, unknown phase, missing blob/preparation, wrong actual held FD; traversal/transaction ID/confinement/owned-parent/journal-identity semantic claims with summary digest recomputed; malformed domain mappings; invalid action rejected before private ownership. |
| 9 | `test_repeated_queries_source_destination_and_late_foreign_journal` | After a positive repeated selected receipt inventory: context/raw-source drift or real foreign journal insertion. Separately inject a real journal after the positive `.transactions` query of a current source-only canonical store. Preserve real source/receipt reads, fail before rollback/core, snapshot exact injected state. |
| 10 | `test_rollback_failure_and_partial_cleanup_preserve_evidence` | Actual restore IO failure, partial metadata cleanup failure, and same-byte journal inode substitution during rollback. Preserve exact causes/prior completed outcome fields; no forward retry on failure; intact metadata allows later fresh recovery, incomplete cleanup remains maintenance-only. |
| 11 | `test_bookkeeping_faults_and_real_terminal_proofs_report_actual_effects` | Receipt creation, summary replace, post-replace directory fsync, actual completion-readback raw-source drift, consistently rehashed authority/prefix substitution at readback and selected-owner exit, canonical-owner exit and private-owner exit. Assert real publication/evidence/cause and later classification rather than compensation. |
| 12 | `test_owned_child_interruption_and_interrupted_rollback_resume` | Two real SIGKILL compositions: new-case-before-new-lesson followed by killed rollback after selected case unlink; all-after/context journal followed by killed rollback after atomic restoration of an originally existing context file. Four child kills total, explicit pipe handshake, separate owned process groups, bounded wait/kill/reap/descendant cleanup. Same private preparation/metadata retained; retry passes refreshed target-inode checks and actual final complete-graph validation. |

Deterministic process exits in 3/4/5/etc. do not execute Python engine unwind and are not mislabeled SIGKILL evidence. Only 12 supplies the explicit killed-child guarantee. Deliberate fixture source-byte mutations are restored explicitly; timestamp-sensitive helper oracles are restored/reset only after independent byte equality, not used to waive migration guards. Legitimate configuration and current-link history remain in the fixtures.

## Actual execution ledger

The following is the complete launch ledger. Counts are unittest methods, not subtest totals. Durations are unittest-reported elapsed seconds; separate rows are **not** a combined-suite or performance measurement. All rows used the launcher above. The prefix listed identifies the actual command's scratch prefix.

| Scratch suffix / exact selection | Methods | Seconds | Exit | Disposition |
| --- | ---: | ---: | ---: | --- |
| `red`: R1 | 1 | 14.469 | 1 | Genuine semantic RED, both user/project prepared states rejected at the real resume boundary before any production edit. |
| `red23`: R2,R3 | 2 | 13.369 | 1 | Genuine semantic RED: valid lost-recording and own interrupted-journal states rejected by clean-only progress admission. |
| `a1`: R1–R3 | 3 | 57.864 | 0 | Initial GREEN; later body/case extensions supersede relevant rows. |
| `b1`: R4,R5,R6,R8 | 4 | 81.142 | 1 | R5/R8 passed. Fixture errors: pre-journal core call lacked required callback; deliberate source-directory timestamp change affected helper oracle. Not feature RED. |
| `bfix`: R4,R6 | 2 | 89.790 | 0 | Corrected callback and explicit fixture timestamp restoration. |
| `c1`: R7,R9,R10,R11 | 4 | 104.674 | 1 | R9 passed. Fixture issues: nonexistent config/CLAUDE assumptions, restore fault not reached at sorted case boundary, fsync injected before intended replacement. Real authority bug: stale summary could overwrite substituted evidence after completion readback. |
| `cfix`: R7,R10,R11 | 3 | 60.175 | 1 | R7/R11 passed after actual guard correction. R10 fixture's static delivery was rejected by unchanged prospective projection validation; not repaired or claimed supported. |
| `10fix`: R10 | 1 | 1.553 | 1 | Fixture-only context-revision mismatch: patch targeted a different dynamically loaded planner instance. Corrected the actual fixture producer boundary before review/save. |
| `10fixture`: R10 | 1 | 29.429 | 1 | Cleanup case passed; restore injection still did not run because `.session-learning/...` sorts before root context. Corrected injection to actual all-after/context journal boundary. |
| `red1011`: R10,R11 | 2 | 92.146 | 1 | Genuine semantic REDs: replaced selected metadata identity could reach forward retry; valid rehashed authority at canonical-owner exit was silently accepted as a new baseline. |
| `red2raw`: R2 | 1 | 14.117 | 1 | Genuine semantic RED: nonexact selected completion RAW reached private summary IO. |
| `A`: R1,R2,R3 | 3 | 61.652 | 0 | Required group A GREEN. R1/R3 later strengthened and individually rerun; unchanged R2 evidence retained. |
| `B`: R4,R5,R6,R8 | 4 | 144.629 | 0 | Required group B GREEN; unchanged R8 remains covered here. |
| `C`: R7,R9,R10,R11 | 4 | 162.313 | 0 | Required group C GREEN; unchanged R11 remains covered here. |
| `D`: R12 | 1 | 48.148 | 0 | Required group D GREEN, including actual owned SIGKILL and interrupted rollback. |
| `E`: seven prescribed neighbors plus one affected finalizer below | 8 | 265.062 | 0 | Existing-behavior characterization/neighbor contracts GREEN, not new-feature RED. |
| `source-only`: R6,R9 | 2 | 92.777 | 0 | Added independent actual source-only canonical/subroot cases; ordinary default fixture branch unchanged. |
| `red-actualgraph`: R3 | 1 | 14.355 | 1 | Genuine semantic RED: only original-derived logical graph proof, no actual restored graph read before metadata cleanup. |
| `green-actualgraph`: R3 | 1 | 14.985 | 0 | Actual real complete restored graph added only after physical beforestate proof; no mixed-state graph requirement. |
| `B-graph`: R4,R5,R6 | 3 | 168.142 | 0 | All affected B rollback routes rerun; R6 includes actual source-only canonical case. |
| `C-graph`: R7,R9,R10 | 3 | 137.938 | 0 | All affected C rollback routes rerun; R9 includes actual source-only subroot drift. |
| `D-graph`: R12 | 1 | 50.035 | 0 | Actual killed-child/rollback routes rerun after actual graph correction. |
| `prefix-refactor`: R4 | 1 | 96.872 | 0 | Same permitted-prefix rule expressed without constructing every possible prefix set; only pre-journal branch changed. |
| `continuation`: R1 | 1 | 74.331 | 0 | Added recovered-user → later no-write/writing continuation and real automatic-rollback/no-journal fresh-inode cases. |
| `red-outcomes`: R10 | 1 | 40.761 | 1 | Genuine semantic RED: recovery error exposed abbreviated prior outcomes with `committed` instead of the established `published-recorded` result schema. |
| `green-outcomes`: R10 | 1 | 65.539 | 0 | Reused the unchanged normal outcome constructor for recovery errors; real prior metadata fields/status and failure/retry cases pass. |

Initial R1–R3 establish the feature's semantic RED before implementation. New refusal/composition tests added after initial GREEN are post-implementation regression evidence unless a specific RED is recorded above; they are not retroactively claimed as pre-change failures. Fixture/import/setup failures are explicitly separated. The ledger contains **26 actual launches**, with **12 unique new methods and 8 unique existing controls** having passing relevant-body evidence. No claim of one final combined 20-method run is made.

### Exact group E selectors and scope rationale

1. `test_user_store_guarded_transactions.GuardedTransactions.test_ordinary_entry_still_recovers_valid_pending_before_noop`
2. `test_user_store_guarded_transactions.GuardedTransactions.test_actual_active_metadata_sorted_effective_writes_and_cleanup`
3. `test_user_store_guarded_transactions.GuardedTransactions.test_rollback_failure_retains_own_real_journal`
4. `test_user_store_migration_progress.NextStorePublicationTests.test_second_project_actual_core_fd_completion_and_original_oracle`
5. `test_user_store_migration_progress.NextStorePublicationTests.test_foreign_declared_and_source_only_journals_at_repeated_queries`
6. `test_user_store_migration_coordination.StoreCoordinationTests.test_clean_writing_prefix_cross_call_never_reapplies_userstore`
7. `test_user_store_migration_coordination.StoreCoordinationTests.test_fixed_entries_and_caller_permission_arguments_remain_closed`
8. `test_user_store_migration_progress.NextStorePublicationTests.test_late_source_and_raw_prefix_substitution_at_readback_and_finalizer`

The first seven are exactly reviewed group E. The eighth is specifically justified because the shared completion body gained a real authority/world check between receipt readback and summary IO, beyond mere extraction. It exercises the affected old readback/finalizer boundary without selecting its class/module. Control 2 also covers real ordinary deletion/equal/absent candidates, sorted effective writes and backups. Migration's producer-valid recovery fixtures exercise additions, existing derived/context replacement and sparse backup indices; they do not pretend that the migration importer authorizes arbitrary canonical deletion.

## Self-inspection, limits and handoff

- Raw tracked task-only `rtk proxy git diff --check` initially found C's extra EOF blank (exit 2); raw new-test no-index check found its EOF blank (exit 3). Removed only those blanks. Rechecks: tracked runtime **exit 0/no diagnostics**; new-test and new-report no-index checks each **exit 1/no diagnostics** (difference-only no-index status, not a whitespace failure or a staged gate). Parent still owns final staged raw whitespace over all task-owned files, including this new report.
- Added-line runtime diff plus new-test static pattern scan found no literal credential assignment, shell=True/os.system, eval/exec, or pickle loading. This is worker self-inspection, not independent security/QUALITY approval.
- No known implementation stub is left for the recognized-state controller. The specified twelve selectors and directly affected neighbors have real passing evidence with the changed-body qualifications above. Unknown partial immutable writes, atomic temps, mkdir-before-durable-prearm gaps and cleanup remnants remain explicit blockers; no generalized repair/history/schema/durability protocol was added.
- Not exhaustively exercised: every permutation of metadata IO/node kind/platform/race, every possible byte-by-byte process-kill point, maximum-size recovery performance, or a full integration suite. Existing accepted limits/serializer/no-write evidence is reused; those were not changed. This report does not turn targeted evidence into full acceptance.
- Guarantees remain Option A/current verified metadata and cooperating quiescent writers on Linux/POSIX with live kernel/filesystem. No authenticated historical tamper evidence, hostile-ancestor sandbox, cross-store atomicity, power/kernel/storage-failure durability, native Windows/macOS support or live-store guarantee is claimed.
- Deferred unchanged: whole-migration compensation, history maps/activation/presentation, readiness/final job status, public CLI, installation/real-store migration/publication, final integration and performance acceptance. Hooks/default ordinary producer recovery are unchanged. Later explicit receipt-backed source bookkeeping remains allowed by normal protocols and makes these exact migration pins stale rather than authorizing source restoration.
- At initial worker handoff, parent next gates were independent static **SPEC**, then independent static **QUALITY**, using this exact owned diff and attributed execution evidence. Subsequent findings/corrections and actual parent disposition follow below; no independent verdict or full acceptance is self-certified by the implementer.

## Independent-review remediation cycle 1 — qualified delta evidence

Remediation-handoff status: **P1/P2 corrected with affected synthetic evidence; independent SPEC delta and fresh QUALITY were pending.** This appendix supersedes the original blanket out-of-store atomic-temp and bounded error-cleanup claims, not the original execution history. The preceding hashes/26-launch ledger remain historical evidence, not a fabricated combined final run. Actual parent disposition follows below.

### Minimal correction and ownership

- P1 (independent SPEC `deleg_3d02dc1d`): canonical-store inventory did not cover the actual engine's `tempfile.mkstemp(prefix=f'.{target.name}.', suffix='.tmp', dir=target.parent)` namespace beside selected out-of-store project context. The fresh fix agent added only a local parent/prefix map and a fresh name-only scan to `_resume_selected_store`'s existing live `pins()` closure in C. Matching entries of any node kind are maintenance blockers; nothing is read as authority, adopted, removed, or normalized. No random-name length is assumed. Nonmatching project contents are not inventoried; a positive control retains an unrelated adjacent `.tmp` file.
- The same existing pins are invoked at recovery ownership/acquisition, repeated whole-world queries, rollback/retry prechecks, ACTIVE/CLEAN proof, completion readback, summary recording and terminal rechecks. Thus a late remnant cannot pass merely because the initial selected-world classification was clean. Existing authority/physical/descriptor pins remain intact. B/E/M and ordinary producer/forward defaults were not changed by remediation; no shared acquisition-seam change was necessary.
- P2: `wait_owned()` and `killed_owned()` previously had blocking `waitpid(pid, 0)` in error cleanup despite their normal deadlines. Both now call one small shared `cleanup_owned()` helper: nonblocking ownership probe before signalling, verified own group or direct-owned-PID fallback, then a separate explicit **5-second cleanup deadline**, only `WNOHANG` polling, and actual terminal PID/status validation. A missing/reaped/nonchild PID raises before signalling; deadline exhaustion is a clear failure, not successful cleanup or an invented status. Successful cleanup requires actual reap; normal exit-73 and SIGKILL assertions/deadlines are unchanged. This corrects, rather than retroactively validates, the original bounded-cleanup wording for R12.
- Modified only C, the new recovery test, and this appended report. Protected `AGENTS.md`, parent ledger, original reports/plans/tests, installed skills and actual stores were not edited. No staging, commits, branches, installation or remote action occurred. All fixtures/processes were synthetic and scratch-owned. Source/tests remained fixed throughout every gate.

### Selected coverage and RED/GREEN attribution

New focused selectors (all under `test_user_store_migration_recovery.MigrationRecoveryTests`, abbreviated R above):

- `test_project_context_atomic_temps_block_selected_recovery` (**T1**): six cases, actual AGENTS/CLAUDE produced targets × own mixed journal / exact prepared-before / exact clean-after with missing project completion. Real producer interruption/preparation/publication constructs each state. Exact engine-prefix/suffix `mkstemp` creates the deliberate owned remnant. Refusal checks the *chained intended cause*, zero rollback/core/atomic/generic/private-create calls, empty invocation publication/recovered lists, retained prior-user outcome, and unchanged whole fixture nodes (including remnant, source, prior store and private evidence). Remove only the deliberate remnant; real resume then completes, even with unrelated adjacent project content retained.
- `test_late_project_context_atomic_temps_stop_terminal_recording` (**T2**): CLAUDE remnant immediately after real canonical core returns; AGENTS remnant during the exact selected project's new completion readback. Both assert actual `canonical_publications=('project',)`, no recovered-publication claim, intended cause, no compensating rollback or subsequent private-create calls, exact injected-state snapshot retention and real authorized afterbytes. Removing only the remnant permits fresh completion. Canonical publication before late injection is correctly **not** labeled zero-effect refusal.
- `test_owned_child_error_cleanup_never_uses_blocking_wait` (**T3**): six cheap deterministic cases through the existing two helper APIs (delayed reap / reap deadline / not-child). Mocked fork/pipe/close/select/clock/sleep/signal/wait/group IO uses no real child and rejects blocking wait flags instead of hanging. Checks propagate the original deadline when cleanup succeeds, expose cleanup deadline failure, and never signal a nonchild. Real exit/SIGKILL positives remain R3/R12.

Separate focused selectors avoid rerunning the unchanged large refusal/finalizer matrices. Existing **R3** and **R12** were selected for actual producer exits/SIGKILL and the two affected lifecycle helpers. Existing **R9** was additionally selected because its repeated tree/context-query proof invokes the changed recovery `pins()` closure: it verifies late context/source/foreign-journal/source-only drift still refuses without suppressing actual source/receipt reads. No ordinary/shared forward finalizer body changed; original group E evidence is reused without reexecution. No all-12, containing-store/full, performance or original group A–E launch was made.

Before production edits, T1 genuinely admitted the remnant at actual resume in all six valid final-fixture cases; T2's post-publication CLAUDE case also genuinely returned success; T3 exposed the existing blocking cleanup waits. The first runs also contained fixture-only failures, preserved below. T2's initial AGENTS probe matched an earlier prior-user receipt; before its GREEN run it was narrowed to the exact selected project receipt. That precise late selected-readback subcase is strengthened post-fix regression evidence, **not** falsely claimed as a separately observed pre-fix selected-readback RED. T1's final assertion was corrected to inspect the established `_StoreProgressUnconfirmed.__cause__`, rather than demand the cause text in the outer progress message; no runtime exception/schema behavior was changed to satisfy it.

### Actual remediation launch ledger and raw provenance

The fresh remediation agent alone executed these gates, with repository cwd and the reviewed launcher above, changing only the scratch prefix to `u01-recovery-reviewfix-<gate>.XXXXXXXX` and the exact selector tail below. Each command retained the **900-second outer limit**, fresh isolated HOME/USERPROFILE, scrubbed plugin variables, bytecode suppression, offline uv/cache/TMPDIR/PYTHONPATH and `rtk uv run --no-sync python -m unittest ... -v`. All returned actual foreground exits; no cutoff, active-process relaunch, silent deadline increase or source edit during a gate occurred.

Each raw JSON below is under `/home/sean/.hermes/cache/scratch/` and preserves the actual tool-return `command`, `result.output`, `result.exit_code` and `result.error`; no output was regenerated from memory. Counts/durations are actual unittest method counts/elapsed seconds, not a combined-suite/performance measure.

| Gate / exact selectors | Methods | Seconds | Exit | Actual disposition / raw JSON basename |
| --- | ---: | ---: | ---: | --- |
| `red`: T1,T2,T3 | 3 | 96.465 | 1 | Genuine CLAUDE admission/post-publication and cleanup defects; four AGENTS fixture checks incorrectly assumed configured AGENTS was a changed target. Killed-helper spy initially failed before wait on unverified signal ordering. `u01-recovery-reviewfix-red-tool.json` |
| `red-corrected`: T1,T2,T3 | 3 | 133.737 | 1 | AGENTS switched to real fresh-project producer. Genuine remaining semantic failures and both helpers' blocking-wait failures; one journal fixture stopped the prior user case before project preparation (KeyError), not feature RED. `u01-recovery-reviewfix-red-corrected-tool.json` |
| `red-admission`: T1 | 1 | 114.187 | 1 | Project-confined producer stop corrected; all six valid cases fail solely because actual resume accepts the orphan (`ValueError not raised`), before runtime edits. `u01-recovery-reviewfix-red-admission-tool.json` |
| `green`: T1,T2,T3,R3,R12 | 5 | 171.420 | 1 | T2,T3,R3,R12 pass on final runtime/helper bodies. T1 guard correctly refused all six, but test wrongly expected cause text in outer exception. Preserve this failed gate; not claimed all-GREEN. `u01-recovery-reviewfix-green-tool.json` |
| `green-admission`: T1 | 1 | 116.367 | 0 | Correct outer-progress/chained-cause assertions; all six refusal/zero-effect/snapshot/remnant-removal positive cases pass. No runtime edit followed the previous gate. `u01-recovery-reviewfix-green-admission-tool.json` |
| `rechecks`: R9 | 1 | 45.882 | 0 | Actual affected repeated-query source/context/journal controls pass. `u01-recovery-reviewfix-rechecks-tool.json` |

The four passing selectors in the mixed-result `green` gate are retained as their actual qualified passing evidence; only corrected T1 was rerun, not the already-valid expensive selectors. Six distinct affected methods now have passing relevant-body evidence across the explicitly separate scopes. No claim of one final combined GREEN gate is made.

### Final remediation binding and remaining gates

Hashes obtained from actual `sha256sum` after execution:

| File | SHA-256 |
| --- | --- |
| C | `7b3a1b5ebbce31895b6cde601d181460ed1988e37ef2b29f244cdc568fbe9dd1` |
| New recovery test | `2b2b46524e886dcc742d627f2734b271f9733542e114ad42ba406907d470a7d6` |

B/E/M still exactly match the original report's hashes. Later T1-only assertion edits do not invalidate T2/T3/R3/R12's unchanged selector/helper/runtime evidence. The original broader evidence remains attributed to its original runner and body revisions, not this agent. The narrow implementation adds no schema, public bypass, framework, persisted authority, compensation or generalized repair; Linux/POSIX/quiescent-writer and durability/platform limits above remain unchanged. Exhaustive node-kind/race/kill-point permutations and full integration/performance remain unexercised here. Parent must perform independent **SPEC delta**, then fresh **QUALITY**, before acceptance; neither is self-certified.

Static checks: C/test parse successfully with `ast.parse`; source enumeration confirms the six distinct selected methods. Raw tracked C whitespace check returned exit 0/no diagnostics; new-test no-index check returned exit 1/no diagnostics (difference-only). The appended report initially had a new EOF blank (exit 3), then corrected it; the raw correction recheck is preserved separately as `u01-recovery-reviewfix-static-recheck-tool.json`. Initial exact commands/output/exits are retained as `u01-recovery-reviewfix-static-tool.json`. These unstaged checks are not a staged gate or independent QUALITY approval.

## Parent evidence verification and review disposition

Parent verified the owned pending paths, inspected all runtime diffs and the appended correction, and independently parsed the actual saved remediation command/result JSON (rather than the long-line-clipped `read_file` presentation). Actual outputs confirm six intended pre-fix missing-refusal failures; T2/T3/R3/R12 individually passed in the mixed-result five-method gate; corrected T1 and affected R9 then passed separately at the reported durations/exits. The failed mixed gate remains failed; unchanged passing selectors were not reexecuted for a combined GREEN label. Original worker evidence retains its historical changed-body/runner qualifications. No parent runtime suite was run.

Independent static SPEC `deleg_3d02dc1d` returned NEEDS_CORRECTION for the out-of-store atomic-temp admission gap. Parent also required bounded error-cleanup reaping, confirmed from actual source. Fresh correction was performed by `deleg_27d886cf` with the attributed evidence above. Independent read-only SPEC delta `deleg_dd50b34a` subsequently returned **PASS** for both corrections, with prior surrounding inspection retained and no remaining required or optional delta follow-up. Neither SPEC pass is test execution or full integration acceptance.

Fresh independent static QUALITY `deleg_0d827d16` is pending on the frozen runtime/tests. Parent controls final scoped staging/raw whitespace over all task-owned new files and any local commit only after that verdict. History/readiness/finalization, whole-migration compensation, CLI, final full integration/performance, installation and real-store operations remain deferred.

## Independent-review remediation cycle 2 — initial recovery acquisition binding

The preceding pending QUALITY status is historical. Parent reported fresh static QUALITY `deleg_0d827d16` **failed** for one initial authority/state acquisition-binding gap, with no security or maintainability blockers/suggestions. A fresh second/final correction agent implemented only that finding. Independent **QUALITY delta** and any required narrow **SPEC delta** remain pending; this appendix is execution evidence, not self-acceptance or full integration approval.

### Root cause and exact correction scope

B `_coordinate_stores` acquired real recovery authority, then independently acquired recovery state, but compared only approved-original bytes before selected recovery. A different valid preparation/UUID plus consistently rehashed summary between those acquisitions could therefore become the selected state's captured `expected_summary`. C's later explicit successor comparison substituted that captured summary into the older authority inputs, laundering an unowned initial replacement as though it were an invocation-derived successor.

The entire production delta for this cycle is the existing initial guard in B: retain `original_raw != recovery_inputs.original_raw` and additionally require `recovery.closure[:3] == (recovery_inputs.job_raw, original_raw, recovery_inputs.authorization_raw)`, otherwise raise `ValueError('fresh store recovery authority changed')`. This mirrors B `_observe_store_progress`'s existing acquisition-pair pattern and runs before selected outcome capture, `private_attempted`, or `_resume_selected_store`. Explicit derived invocation-owned successor handling is unchanged. No helper, flag, schema, persisted record, C lifetime change or unrelated body change was added.

Only B, one new recovery-test method, and this report appendix were edited in this cycle. All previous uncommitted changes were retained. C/E/M, parent ledger/plans, protected `AGENTS.md`, old tests/reports, installed skills and actual stores were not modified. Nothing was staged, committed, installed, published, pushed or branched.

### New behavioral regression and actual gates

New exact selector **Q1** is `test_user_store_migration_recovery.MigrationRecoveryTests.test_resume_binds_initial_authority_to_acquired_preparation`. It first completes an unchanged genuinely prepared exact-before fixture and checks its preparation bytes remain unchanged. A second real exact-before fixture is resumed through `_coordinate_stores(action='resume')`. Only its first `_revalidate_store_recovery_authority` result is intercepted: obtain the real old inputs, rederive a different UUID preparation using the existing `_prefix_evidence` codec (including both nested journal identities), verify its blob map exactly matches retained blobs, then install its preparation and matching summary digest before returning those old inputs. The ordinary real `_acquire_store_recovery` independently accepts this replacement and reports its different UUID. Thus stale fingerprints, invalid nested claims, unsupported layout or an invalid fixture cannot explain refusal.

The in-flight call must refuse with the exact acquisition-binding cause, not merely any `ValueError` or wrapped progress uncertainty. Seven fail-on-call spies are checked individually: selected canonical `_posix_writer_lock`, rollback, guarded core, generic recovery, atomic writer, private `_exclusive`, and `os.replace`. The exact whole-fixture substituted node/byte snapshot must remain unchanged. The surrounding private coordinator owner is intentionally real; the claim is refusal before **selected canonical ownership/effects**, not before all private ownership. After removing interception/spies, a fresh independently initiated invocation accepts and completes the fully valid replacement with its substituted UUID, preserving Option A rather than inventing authenticated historical identity.

The fresh correction agent alone owned all executions, from `/home/sean/Code/skills`. Each gate used a NEW `mktemp -d /home/sean/.hermes/cache/scratch/u01-recovery-qualityfix-<gate>.XXXXXXXX` HOME/USERPROFILE, scrubbed `PLUGIN_ROOT`, `PLUGIN_DATA`, `CLAUDE_PLUGIN_ROOT`, `CLAUDE_PLUGIN_DATA`, bytecode suppression, `UV_OFFLINE=1`, `/home/sean/.cache/uv`, scratch TMPDIR, `PYTHONPATH=tests/session-learning`, and `timeout 900s rtk uv run --no-sync python -m unittest <exact selectors> -v`. All mutations/ownership fixtures were synthetic; no network, dependency installation or real-data fallback was used. Every launch returned an actual foreground exit; no active handles remain, no actual cutoff occurred, and no limit increase/relaunch was needed. Runtime/test bodies stayed fixed throughout each gate; only the tiny B guard changed between RED and GREEN.

Raw proof files below are under `/home/sean/.hermes/cache/scratch/`. Each preserves the actual tool-return `command` and `result` JSON (`output`, `exit_code`, `error`), not a model-regenerated output summary.

| Gate / exact scope | Methods | Seconds | Exit | Actual result / raw JSON basename |
| --- | ---: | ---: | ---: | --- |
| `red`: Q1 only, before production edit | 1 | 6.153 | 1 | Genuine semantic RED: valid replacement independently accepted; coordinator reaches selected `_posix_writer_lock` once, violating checked zero-owner assertion. Unchanged control and substituted snapshot assertions already passed. No fixture/import/setup correction was needed. `u01-recovery-qualityfix-red-tool.json` |
| `green`: unchanged Q1 only, tiny B guard applied | 1 | 9.309 | 0 | Initial binding refusal, all seven zero-effect/owner spies, exact substituted snapshot, unchanged preparation control and fresh-invocation Option A positive all pass. `u01-recovery-qualityfix-green-tool.json` |
| `controls`: R1, R2, R3 only | 3 | 107.987 | 0 | Directly affected real resume entry states pass. `u01-recovery-qualityfix-controls-tool.json` |

Exact `controls` selectors, all under `test_user_store_migration_recovery.MigrationRecoveryTests`:

1. `test_prepared_beforestate_retries_same_preparation_and_transaction` (R1): three user/project/order subcases plus existing-context real ordinary rollback retry; retained preparation/UUID and original-byte authority remain valid.
2. `test_exact_afterstate_records_only_missing_completion_or_summary` (R2): receipt absent/present subcases, real missing-completion/summary recovery without canonical replay.
3. `test_own_mixed_journal_rolls_back_then_reuses_real_forward_path` (R3): user/project subcases, actual selected rollback and retained-UUID forward retry.

No 15-method module, original groups A–E/eight controls, context-temp/lifecycle matrix, containing store/full suite or performance gate was repeated. Prior worker and cycle-1 results above remain attributed to their original runner and exact body revisions; their hashes/failed launches are retained as historical evidence. They are not claimed as a final combined run on this new B hash. Current evidence consists precisely of separate Q1 GREEN and R1–R3 GREEN scopes, with Q1's real prior RED retained.

### Binding, static limits and remaining review

Actual post-execution `sha256sum` values:

| File | SHA-256 |
| --- | --- |
| B | `a9b3c8f333f7c9e97b79c36b1ac67efc12151c68f9df66f536cb34930f4fe1ee` |
| Recovery test | `a55f033f7cb2d7b312c1787e4e93713ea11abb9e67338d0e2d59324c92e36b11` |

`u01-recovery-qualityfix-static-tool.json` preserves raw tracked B whitespace exit **0/no diagnostics**, untracked test no-index whitespace exit **1/no diagnostics** (difference-only, not a whitespace failure), actual hashes and pending status. This is an unstaged limited self-check, not a staged gate, security approval or independent review. New-report no-index whitespace evidence is saved separately as `u01-recovery-qualityfix-report-static-tool.json`; parent still owns final scoped staged/raw whitespace if staging is later authorized. Patch-tool syntax checks passed on the edited Python bodies; no broad lint/suite claim is made.

No new authority, persistence, privacy or guarantee decision was necessary. Existing Linux/POSIX, cooperating quiescent-writer, current verified Option A metadata and durability/platform limitations remain unchanged. At this correction's handoff, focused independent QUALITY delta and any required narrow SPEC delta remained pending. Their actual subsequent disposition is recorded below. History/readiness/finalization, whole-migration compensation, public CLI, final full integration/performance, installation and real-store operations remain deferred.

## Final bounded-increment disposition

Parent independently read back the actual cycle-2 raw JSON: Q1 RED1/6.153s/exit1, unchanged Q1 GREEN1/9.309s/exit0, affected R1–R3 controls3/107.987s/exit0. Independent read-only SPEC delta `deleg_58022281` then returned **PASS**, preserving prior surrounding conclusions and requiring no additional correction or optional follow-up. Independent read-only QUALITY delta `deleg_2b0ca624` subsequently returned **PASS**, with empty security, logic, maintainability and suggestion lists. The initial QUALITY failure remains the historical finding that motivated this correction; it is not relabeled as an original PASS. Neither reviewer executed tests, and parent did not repeat the assigned runners' runtime gates.

Parent explicitly staged only the four authorized runtime files, the new recovery test/report and its evaluation ledger. Raw `rtk proxy git diff --cached --check` exited **0**, including both new files; protected `AGENTS.md` remained excluded. Final disposition edits are documentation only and receive the same scoped raw staged gate before local commit. All required gates for this bounded repository increment are satisfied; actual failed/fixture attempts, changed-body evidence scopes and deferred checks remain intact.

Accepted behavior is safe resumption of the same approved migration from recognized prepared-before, exact published-but-unrecorded, positively validated own-journal and closed pre-journal states, preserving sources and prior stores. Unknown evidence/remnants in relevant selected namespaces remain maintenance blockers; no general repair or stronger durability guarantee is implied. Success still means `stores-complete-finalization-pending`, not whole-job completion/readiness. Finalization/history/readiness, whole-migration compensation, public CLI, final full integration/performance, installation, remote publication and real-store actions remain outside this acceptance.