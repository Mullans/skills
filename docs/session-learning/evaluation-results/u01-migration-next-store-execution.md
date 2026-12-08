# Exact-next writing project-store continuation — execution evidence

## Outcome and scope

Accepted reviewed migration-progress Task 2 on branch `feat/session-learning-retrieval-diagnostics`, implementation base `09e77ee2be85d451d09e9abb56f3dfbd69b84534`. Independent static SPEC passed; independent static QUALITY passed after its sole early-ID finding was corrected and re-reviewed. The reviewers ran no tests. Worker execution below is reused for unchanged bodies; the three-line input-validation delta has its own two-method regression and one actual success control. No broad/full suite was rerun and no full-suite/performance or entire-migration acceptance is claimed.

Parent inspected actual code/evidence and scoped staged paths, excluding AGENTS.md. Initial raw staged whitespace exited 2 for an extra EOF blank line in this report; parent removed only that blank line and the raw staged check exited 0, including the new report. This current disposition supersedes earlier pending handoff statements below while preserving all actual execution/failure history. Task 3 remains separate implementation under the existing reviewed migration plan, not functionality provided by this increment.

The new locator-only writing entry is:

```python
b._publish_and_complete_next_store(
    original_raw=..., approved_plan_file_sha256=..., home_dir=...,
    destination=..., job_id=..., authorization_file=..., action=...)
```

It freshly observes a complete writing prefix **inside actual private ownership**, derives the exact next project store from the original fixed order, and refuses another destination, a zero-target next store, or an unfinished private state. It supports user-only and later completed writing prefixes through one reusable owner, rather than one controller per prefix length. It does not admit a new first user-store writer.

An all-complete prefix is verified read-only through the existing `_observe_completed_store_prefix`; the new publisher refuses because there is no next store. It does not ignore a requested destination or manufacture an already-complete publication result.

No no-write advancement, outer loop, extra baseline file, readiness/history/finalization, recovery, CLI, canonical schema, ordinary import, or guarded-engine modification was made.

## Implementation interfaces and shared bodies

Owned source paths, under `plugins/mullans-productivity/skills/session-learning/scripts/`:

- `session_learning_user_store_coordinator.py`: shared original-derived writing-prefix replay/physical acquisition; fixed completed-only and next-prepared readers; fixed next-prepared authority wrapper; `_owned_next_project_completion`; invocation RAW/authority/physical mementos and exact prospective/completed file-map validation.
- `session_learning_user_store_import.py`: shared `_writing_prefix_prewrite` and `_writing_prefix_clean` actual-world bodies also used by the finite first-project wrappers; `_verify_next_store_active_journal`; `_publish_and_complete_next_store` with outer publication tracking.
- `session_learning_user_store_migrate.py`: only the private `_validate_next_store_active_transition` sibling. It obtains the actual closed prefix internally and reuses `_active_transition_body`, including its repeated real store/transaction-subroot acquisitions.

The existing `_ownership`, `_DirectoryCreation`, `_owned_lock_binding`, all-role directory checks, `_write_missing_prearm_blobs`, `_exclusive`, directory barriers, original preparation/completion serializers, actual active-journal algorithm, and guarded transaction engine remain shared substantive primitives. Old public/default/finite readers and publishers retain fixed admission gates.

The generic owner uses the existing engine POSIX lock primitive directly so it retains the **actual descriptor** for repeated `fstat` checks; the finite `_checked_writer_lock` exposes root identity but not that descriptor. There is one selected project-root canonical FD, not a second lock/FD. Its path and actual FD are checked against original/created identity. An originally missing lock-root chain is exclusively created first, as in the finite owner; output scaffolds, preparation and core follow the checked project-root FD. Original and creator anchors are retained throughout.

## Execution and preservation contract

1. Private ownership encloses a fresh independent completed-prefix observation. The retained original approval, external/retained authority, original locator/status, J0, every original baseline, exact earlier preparations/commitments, complete referenced blob map and private physical identities are captured in invocation memory.
2. Each earlier store's minimal original-owned closure is independently rederived before its union is used by the selected creator. Real original/all-role/owned anchors remain checked; the selected creator adds only its actual exclusive creations.
3. Selected preparation comes from its **original** baseline. Original target bytes plus device/inode/mode are captured and checked immediately before core. The repeated whole-world prewrite body permits only the actual selected empty scaffold projection; earlier stores undergo real inventory/context/marker/graph checks.
4. Prospective private files are independently replayed before IO. The complete captured blob mapping is the only deduplication authority. Missing old references refuse without repair; new same-content late collisions still fail exclusive creation. Existing caps remain unchanged.
5. Private successor physical checks preserve every earlier file/directory identity and RAW value. The authorized summary replacement has its own new inode pin. Only the new selected private directory can change `domains/` link count; its identity/mode remain pinned and its permitted count is unchanged or incremented by one (the observed Linux filesystem keeps some directory counts at one). New private files/directories are captured for subsequent exact checks. Prior physical checks are not discarded after preparation.
6. Exactly one selected `_apply_guarded_file_transaction` runs under the same owners. ACTIVE proof reacquires real authority, the complete prior prefix plus selected preparation, all prior domain poststates, exact own descriptor/journal/backups/candidates/metadata, and physical sources. Ordinary planner acquisition repeats the positive own-journal proof at classification and receipt/subroot queries. Real errors and foreign journals remain visible. The owning callback repeats real full ACTIVE acquisition before leaving the rollback boundary, rather than checking only private RAW after its first body proof.
7. The outer publisher sets its `published` flag immediately after actual core cleanup returns. Real CLEAN proof precedes private recording. The seven-field commitment and summary are independently derived from J0, validated prefix and own preparation; exclusive commitment, file/directory barriers, exclusive temporary summary, replacement, directory barrier and exact readback occur under the same owners.
8. Normal completion repeats real CLEAN/source/each-store/RAW/physical proof before the canonical FD closes. Success follows both normal owner exits. Saved guards expire on normal and exceptional exit. Exceptional unwind skips successful recording/finalizer work and preserves partial evidence and the originating exception chain.

Before publication, actual guarded rollback affects the selected store only. Failed rollback preserves its real journal and refuses reentry. After publication, including `RuntimeError` during private IO/readback or either owner exit, the caller receives canonical-project-publication/private-completion uncertainty; no compensation, repair, adoption or canonical reapplication is attempted. Earlier stores remain published. Deliberate test injections are excluded explicitly from unchanged assertions rather than mislabeled unchanged.

## Test fixtures and coverage

Extended only `tests/session-learning/test_user_store_migration_progress.py` with the new `NextStorePublicationTests`. It composes `completion.ProjectCompletionExecutionTests` by module qualification; it does not inherit the Task 1 class or rerun its discovered methods. Real preapproval fixture construction creates user + two project stores with distinct payload graphs/IDs/references. The normal lineage is accepted real user-store publication, accepted finite first-project publication with owners closed, then the new exact-next second-project writer. Another case uses the same new writer for both project positions. No fabricated private completion reaches disk. The existing pure RAW-substitution helper is reused solely to create decoder-valid substitution faults, not synthetic production permission.

Coverage includes:

- Independent pre-user original-baseline/C3a oracle and independent seven-field completion oracle; exact summary/readback, prior preparation/commitment/blob bytes and inodes, source bytes, absent readiness, and unchanged applying/finalization controls. A separate positive initial-ready case preserves its exact noncanonical RAW bytes and inode through continuation and checks the retained ready blob and original readiness controls.
- Actual private/canonical lifetime, one actual core callback, checked real project-root FD, both prior-store proofs at prepared/completed boundaries, configured and genuinely absent selected project roots, and one exact-17-MiB fixture case through continuation.
- Both earlier stores' actual inventory/context/raw marker/graph surfaces; raw handoff, current receipt, reference-only endpoint and configuration-owner drift. PREWRITE, ACTIVE and CLEAN source substitutions refuse at their actual owning boundaries; ACTIVE refusal rolls back only selected targets.
- Genuine producer-generated failed-rollback foreign journals, both declared and source-only, inserted at repeated planner queries inside an actual ACTIVE callback. Foreign journal contents are preserved and selected publication rolls back.
- Decoder-valid complete nested-prefix and authority substitutions before invocation-memory refusal; same-byte earlier private inode substitution; source drift at completed readback and after a positive completed CLEAN body in the normal finalizer.
- Selected target same-byte inode replacement before core; complete captured blob mapping; missing prior blob without recreation; same-content new-digest collision without adoption.
- Actual own descriptor and backup tamper; selected failed rollback with retained journal; actual incomplete cleanup cannot become PREWRITE fallback or private completion.
- Representative later-prefix commitment partial write, temporary-summary flush, commitment file-fsync, commitment directory-fsync, summary replace/directory-fsync, completed readback, canonical exit and private exit failures. Exact partial/full private states and prior outcomes are asserted. This is not every old IO fault crossed with every prefix length.
- Prepared/partial/wrong-next/unknown permission argument refusal; exact-next zero-target refusal without skipping; already-complete independent read-only observation and no reapplication.

## Launcher and final targeted gates

Every test launch used repository cwd `/home/sean/Code/skills`, fresh scratch `HOME=USERPROFILE` **before imports**, all four plugin variables unset, bytecode disabled, offline cached uv, and the requested RTK launcher. No network, install, alternate launcher, live store/home, ad-hoc import/AST/compile/hash/count probe, broad module/full suite, staging or commit was used.

Common discovery launcher:

```sh
fixture_home=$(mktemp -d /home/sean/.hermes/cache/scratch/u01-next-store.XXXXXXXX) &&
env -u PLUGIN_ROOT -u PLUGIN_DATA -u CLAUDE_PLUGIN_ROOT -u CLAUDE_PLUGIN_DATA \
  HOME="$fixture_home" USERPROFILE="$fixture_home" PYTHONDONTWRITEBYTECODE=1 \
  UV_OFFLINE=1 UV_CACHE_DIR=/home/sean/.cache/uv TMPDIR=/home/sean/.hermes/cache/scratch \
  timeout 900s rtk uv run --no-sync python -m unittest discover \
  -s tests/session-learning -p 'test_user_store_migration_progress.py' \
  <the -k selectors below> -v
```

All launches were synchronous foreground tool executions. **No persistent process handle was issued, and no execution remained active when source was edited.** No launch hit the 900-second focused bound.

Final gates (all exit 0):

| Gate | Exact `-k` selectors, each prefixed `NextStorePublicationTests.` | Methods | Runtime |
| --- | --- | ---: | ---: |
| A | `test_second_project`, `test_absent_selected`, `test_user_only_prefix` | 4 | 180.674s |
| B | `test_prewrite_active_cleanup`, `test_foreign_declared`, `test_late_source` | 4 | 339.432s |
| C | `test_later_private`, `test_selected_identity`, `test_active_metadata`, `test_incomplete_cleanup`, `test_prepared_partial` | 5 | 515.566s |
| D | `test_existing_initial_ready` | 1 | 27.355s |

These gates enumerate **14 new methods / 1063.027s**, not a full-suite run. Gate A preceded the test-helper `typing.cast` annotation adjustment; Gates B/C exercised that adjustment. Gate D then added/exercised only the opt-in positive initial-ready fixture branch and its method; defaults and previous methods were unchanged. Production behavior was unchanged across all final gates.

Directly affected existing controls were launched together with the same fresh environment plus `PYTHONPATH=tests/session-learning`, using `python -m unittest` and these exact qualified methods:

- `test_user_store_project_prefix_execution.ProjectPrefixExecutionTests.test_prewrite_ordinary_c2_refusal_and_actual_empty_scaffold_projection`
- `test_user_store_project_prefix_execution.ProjectPrefixExecutionTests.test_normal_finalization_rechecks_raw_source_after_positive_cleanup`
- `test_user_store_project_completion_execution.ProjectCompletionExecutionTests.test_absent_store_production_completion`
- `test_user_store_private_completion_execution.CompletionExecutionTests.test_completion_reader_p0_a1_u2_and_old_readers_remain_strict`
- `test_user_store_project_prefix.ProjectPrefixTests.test_prospective_disk_states_remain_rejected_by_all_old_production_entries`

Result: **5 methods / 42.790s / exit 0**, foreground, no persistent handle. They protect the extracted prewrite/clean bodies and unchanged finite gates. Later edits changed only new test fixture construction/annotations; these production-control results were reused rather than duplicated.

## RED / correction lineage

The following earlier launches are retained as development evidence, not silently represented as final passing gates. Discovery used the same launcher/environment; shorthand selectors refer to the exact method prefixes above.

| Selected scope | Methods | Runtime | Exit | Classification/result |
| --- | ---: | ---: | ---: | --- |
| Initial second-project oracle | 1 | 19.445s | 1 | Genuine semantic RED: missing `_publish_and_complete_next_store` assertion, after real accepted user + first-project production chain. |
| Same oracle, first implementation | 1 | 22.883s | 1 | Real new physical-successor mismatch; unconditional directory link-count increment was incorrect for this filesystem. Kept identity/mode and bounded only the expected selected-child count change. |
| Same oracle | 1 | 31.085s | 0 | Initial behavior GREEN. |
| Both second-project methods | 2 | 32.334s | 1 | Configured fixture mistake: rebuilt plan had not copied receipt/historical-link reviews before approval. No runtime bypass added. |
| Configured exact-17-MiB method | 1 | 59.493s | 0 | Correct preapproval fixture passed. |
| Five primary fault/refusal methods | 5 | 459.646s | 1 | Three methods passed. Foreign-journal helper was incorrectly called after first-project completion, when its user-only original-pin helper legitimately refuses; moved real foreign producer before first-project publication. ACTIVE late source injection exposed a real missing repeated full body proof before leaving rollback boundary; added actual reacquisition, not a fake proof. |
| Foreign-journal + prewrite/active/clean methods | 2 | 177.197s | 0 | Corrected fixture and ACTIVE behavior GREEN. |
| Absent selected-root method | 1 | 0.007s | 1 | Fixture-only error: temporary build wrapper attempted repeated root deletion during validation. |
| Same absent-root method after fixture correction | 1 | 19.927s | 1 | Genuine semantic RED: writer tried opening the originally absent project root without the finite owner's minimal exclusive lock-root creation sequence. |
| Absent-root + late finalizer + late readback methods | 3 | 195.979s | 0 | Original-derived minimal lock-root creation and observed-FD path GREEN; decoder-valid authority/prefix substitution and late source controls passed. |
| Own ACTIVE metadata + incomplete cleanup + main oracle + blob/target substitutions | 4 | 236.217s | 0 | Actual engine, rollback/journal retention, cleanup and substitution controls passed. |
| Public/root/user-only gates before zero-target fixture correction | 4 | 159.581s | 1 | Three methods passed; zero-target fixture remapping to user had not preserved approved graph semantics. Corrected review before approval to preserve project authority and graph edges in first project; no postapproval edits. |
| User-only/zero-target + later private IO + prepared/partial refusal | 3 | 363.896s | 0 | Corrected zero-target fixture and representative IO/refusal cases passed. |

After those gates, new test setup was simplified to direct module-qualified production-fixture composition and real-only preapproval graph construction; it no longer calls Task 1's synthetic pure-chain fixture at all. Final A/B/C/D above exercise all new methods with that fixture structure. No Task 1 discovered tests or old module/store/full-suite ladder was rerun.

Scoped tracked `git diff --check` for the three source files and extended test file exited 0. The parent owns the new-file whitespace gate, ledger, plan, staging and commits. Protected `AGENTS.md` was not edited or staged by this task.

## Limits, scheduling and handoff

This retains **Option A valid current consistency/endpoints**, not authenticated historical metadata or proof that files never changed and returned between observations. It assumes cooperating writers and operational quiescence. Directory-FD observations and path checks do not establish hostile-ancestor immunity. Ordering/partial-state evidence applies while Linux kernel/filesystem remain alive; it is not power-loss, host/storage durability, native-platform, cross-store atomicity or recovery certification.

The old **949 / 2111.817s** full result is ancestor evidence only. No new full test run was attempted. New-method final gates alone took **1063.027s**; the arithmetic ancestor-plus-new total is **3174.844s**, explicitly **not** a measured full-suite prediction. This raises a material scheduling concern for the future 2400-second full bound. Parent assessment/explicit scheduling decision is needed at the later mixed-writing/no-write milestone; the bound was not raised and required cases were not pruned.

Implementation and targeted execution are delivered for review. Independent SPEC then QUALITY review and parent acceptance remain outstanding. Task 3, later full-suite scheduling, readiness/history/finalization/recovery and user-facing coordination remain outside this increment.

## QUALITY remediation — early migration job-ID validation

This section records the fresh fix agent's execution only; earlier execution and fixture history above are preserved. Parent handoff reports SPEC previously PASS. QUALITY delta acceptance remains pending independent review and parent acceptance; this agent does not claim it.

The confirmed defect was a validation/early-refusal contract mismatch, not a demonstrated traversal bypass: malformed job IDs could produce `TypeError` during path joining, and path-compatible or format-valid wrong IDs could reach private ownership before downstream rejection.

The only runtime delta for this remediation is three lines immediately after approved-digest validation in `_owned_next_project_completion`:

```python
backend._digest(job_id)
if job_id != _job_id(approved, home):
    raise ValueError('external job identity mismatch')
```

These copy the finite owner's existing early checks before constructing the job path or acquiring private ownership. The identifier is not normalized or repaired. The publisher body, store proofs, transaction sequence and completion recording are otherwise unchanged by this remediation.

Added standalone `NextStoreJobIdLocatorTests(unittest.TestCase)` with a temporary existing home, actual publisher calls, `b'{}'` and the real `c._sha` digest, explicit `apply`/project destination, and an unread external authorization path. It does not inherit or construct the real producer chain. It requires `ValueError` for `None`, `True`, empty/nonempty lists and dictionaries, integer, bytes, a path-compatible nonstring, an invalid digest string, and a separately derived format-valid wrong job ID. Fail-on-call private ownership and completed-prefix observation plus filesystem snapshots enforce refusal before effects. Temporary fixture cleanup is explicitly registered. Minimal non-plan bytes ensure these refusals do not depend on a valid migration plan.

All three launches below were executed by the fresh fix agent, synchronously in repository cwd, using the exact common discovery launcher above with fresh scratch prefix `u01-job-id.XXXXXXXX`, a new `HOME=USERPROFILE` before imports for each launch, four plugin variables unset, offline cached uv, bytecode disabled and `timeout 900s`. No alternate launcher, install, network, bound increase, omitted case or persistent process was used.

| Phase | Exact `-k` selector | Actual output | Exit |
| --- | --- | --- | ---: |
| Genuine pre-fix RED | `NextStoreJobIdLocatorTests.` | `Ran 2 tests in 0.014s`; `FAILED (failures=3, errors=8)` | 1 |
| Post-fix GREEN | `NextStoreJobIdLocatorTests.` | `Ran 2 tests in 0.006s`; `OK` | 0 |
| Existing actual success control | `NextStorePublicationTests.test_second_project_actual_core_fd_completion_and_original_oracle` | `Ran 1 test in 33.547s`; `OK` | 0 |

The RED trace reached the real publisher and coordinator: eight malformed nonstring cases raised `TypeError` at job-path construction; the path object, invalid digest string and format-valid wrong identity hit the forbidden private-owner assertion. These were the intended semantic failures, not fixture/import failures. Filesystem snapshot and prefix-not-called checks held. GREEN requires all cases to raise `ValueError` with neither ownership nor prefix observation called and no filesystem changes.

The selected positive control performs the real accepted user-store/first-project chain and actual next project-store publication, checks one real core/ACTIVE call, the project-root descriptor lifetime, original-derived completion and previous-store preservation, then checks all-complete read-only observation/refusal. It is not mocked publication success and does not select the configured exact-17-MiB method.

Earlier **14-method / 1063.027s** gates and five existing controls are reused as evidence for unchanged bodies, not relabeled as rerun at this delta. No Task 1, larger Task 2 group, store or full-suite test was run for this fix. Only the coordinator, this test module and this report were edited by the fix agent. Import/migrate modules, parent ledger/plan, protected `AGENTS.md` and old tests were not edited or staged by this agent. Work remains uncommitted; independent QUALITY delta acceptance is the remaining handoff.
