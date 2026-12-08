# Project-store publication and private completion execution

## Disposition

Accepted the approved project-store write and private-completion increment after independent static SPEC then QUALITY PASS and the parent's single stabilized full integration run: **949 tests in 2111.817 seconds, exit 0**. Parent read back completed handle `proc_52f5167c7a32`; code/tests stayed unchanged during the run, and no overlapping store suite or duplicate full run was performed. Raw scoped staged whitespace checks, including the new test/report, exited 0 with AGENTS.md excluded. Final disposition edits are documentation only, not another runtime change requiring verification.

This accepts one migration increment, not the entire migration workflow or a change to everyday learning/retrieval. It does not authorize live migration, installation or remote publication, and does not provide general multi-store progress, readiness/history/job-finished, recovery/rollback or CLI integration. No final performance acceptance is claimed. Targeted worker evidence below remains worker-attributed; both reviewers inspected files without executing tests, and the milestone full run is parent execution.

Implementation base: branch `feat/session-learning-retrieval-diagnostics`, HEAD `8060315`. The worker changed/created only these paths and returned them unstaged/uncommitted for review:

- `plugins/mullans-productivity/skills/session-learning/scripts/session_learning_user_store_coordinator.py`
- `plugins/mullans-productivity/skills/session-learning/scripts/session_learning_user_store_import.py`
- `tests/session-learning/test_user_store_project_completion_execution.py`
- This report.

M, E/core, extensions, hooks, CLI, schemas, old tests and accepted evidence are unchanged. Protected `AGENTS.md`, parent plan and ledger were already dirty and are not edited/staged by this worker.

## Implementation and boundary

B's fixed production `_publish_and_complete_first_project` accepts only original raw approval, digest, home/job/destination/external-authorization/action locators. It does not accept an observation, transition, preparation, proof, phase, reader, lock, owner, or skip flag. The same real private outer owner freshly reacquires genuine completed user-store state, original persisted baselines, independent authority, original/owned anchors and the whole raw prefix. The shared substantive owner body then retains the one actual checked project-root FD through preparation, the existing guarded transaction/callback/cleanup, private commitment/readback, full terminal proofs and canonical-owner exit. Old preparation-only and first-user gates stay fixed. New entry does not adopt prepared/completed project state.

The existing original-derived project preparation is persisted and exactly read back before the immediate pre-core recheck. B directly invokes the existing guarded core once, with the real ACTIVE callback. The outer B invocation sets `published` as its first operation after actual core cleanup returns, before any helper/postproof/context exit. Ordinary `Exception`, including `RuntimeError`, after this point reports canonical project publication completed but private completion unconfirmed, preserving the actual prepared/partial/completed private state. No compensation or repair is performed after cleanup; success is returned only after both real owners exit normally.

The completion wrapper uses the existing pure `_derive_project_completion`, `_decode_project_completion` and `_validate_project_file_map` rather than introducing a parallel schema. It independently derives the seven-field commitment and exact completed summary from the original job, captured whole user prefix and own raw project preparation. Under the same owners it performs fresh combined clean/source/whole-prefix checks, exclusive committed-file write/flush/file+directory fsync, exclusive completing-summary temp with the same barriers, summary replace/job-directory fsync, exact physical complete readback, and repeated real clean-world terminal proof. Captured user-prefix RAW remains compared against exact independently derived successors; reconstruction of logical user metadata is codec input, not replacement invocation memory.

The physical acquisition algorithm is shared behind fixed preparation and completed readers. Its completed reader alone closes the exact project commitment/layout and seven-field evidence; old physical/authority readers still reject completed project state. Normal preparation-only finalization repeats PREWRITE; successful publication finalization repeats real CLEAN, never falls back after failed CLEAN, and refuses unfinished ACTIVE/cleanup. Exceptional unwind preserves the original failure/partial state and expires guards.

## Execution environment and command family

Every test launch used a fresh scratch `HOME=USERPROFILE` before imports and scrubbed all four plugin routing variables. Commands ran from `/home/sean/Code/skills`, offline with cached uv, bytecode disabled, scratch TMPDIR, no installs/network/alternative launchers:

```sh
fixture_home=$(mktemp -d /home/sean/.hermes/cache/scratch/u01-project-completion.XXXXXXXX)
env -u PLUGIN_ROOT -u PLUGIN_DATA -u CLAUDE_PLUGIN_ROOT -u CLAUDE_PLUGIN_DATA \
  HOME="$fixture_home" USERPROFILE="$fixture_home" PYTHONDONTWRITEBYTECODE=1 \
  UV_OFFLINE=1 UV_CACHE_DIR=/home/sean/.cache/uv TMPDIR=/home/sean/.hermes/cache/scratch \
  timeout 900s rtk uv run --no-sync python -m unittest discover \
  -s tests/session-learning -p PATTERN SELECTORS -v
```

All focused process bounds remain 900 seconds. A process-management wait-window timeout does not mean process failure or permission to relaunch; actual handles are retained through actual exits. No containing store suite, full suite, unchanged-five-module ladder, ad-hoc import/AST/compile/hash/count probes, or performance acceptance samples are run by this worker.

## Actual execution record

| Launch / selector | Actual result | unittest duration | Actual exit / handle |
| --- | --- | --- | --- |
| Initial missing-API attempt, new module `-k test_absent_store_production_completion` | 1 failure: missing production callable, masked on unwind by fixture lifetime's expected-FD assertion; not the clean semantic RED | 2.084s | 1; synchronous |
| Corrected RED, same selector, API assertion before lifetime observer; before production edits | 1 expected assertion failure, `missing production project completion publisher` | 2.057s | 1; synchronous |
| First implementation execution, same selector | 1 fixture/oracle error: successful production return followed by test's nonexistent preparation `domain_revision` key; not semantic RED | 14.907s | 1; synchronous |
| Initial new success module | 3 passed: absent/configured/exact 17 MiB | 63.673s | 0; synchronous |
| Expanded owned module | 11 passed | 578.606s | 0; `proc_853c0b3e0b9f` |

The expanded module ran all its then-present own methods, without discovering inherited/imported TestCases. Subsequent narrow additions/strengthening and directly affected existing contract selections are recorded in the final appendix when their actual commands exit. No broader/full verification is claimed. The only runtime change after the expanded execution is clarified reader rejection text/docstrings; write/ownership/guard behavior remains the exercised implementation.

Nonfatal background shell warnings: `can't change option: zle`. These are recorded separately from actual test results/exits.

## What the owned tests exercise

The new TestCase composes `ProjectPrefixExecutionTests` by module qualification, never subclasses it or imports its TestCase name into discovery. Fixtures use genuine producer approval, actual first-user publication/private completion, closed user owner, and the new production publisher. Configured retained and absent project stores use independent pre-user project C3a candidates, without preseeded instructions, removed config or edited approved plans. Exact 17 MiB approved bytes traverse the completed production path.

Success assertions compare canonical project changes, inventory/context/revision and the seven-field logical poststate digest against the independent pre-user oracle; check exact completed summary and unchanged user raw envelopes; preserve original blob identities; and independently run ordinary full-prefix C2. Real private-outer/project-root-inner observers inspect `os.fstat` of the actual `_posix_writer_lock` FD through preparation, private IO, core, actual callback, cleanup, completed readback and terminal proof, then verify closure. There is exactly one core invocation, no ordinary writer/recovery route and no second canonical FD. Ordinary public C2 refuses actual ACTIVE metadata while the private combined proof succeeds. Reordered nested preparation evidence distinguishes raw preparation SHA from independently deterministic logical completion SHA.

The IO matrix injects before/after actual exclusive create, before/after write, partial write, before/after flush, file fsync and directory fsync separately for the committed file and completing-summary temp. It verifies absent/empty/partial/full actual file bytes, retained prepared summary until replacement, full committed orphan when temp fails, unchanged user/source state and original blob identities, preserved partials and refused reentry. No blanket unchanged snapshot hides legitimate preparation/publication or deliberate faults. Summary replacement before/after and postreplace directory-fsync before/after preserve the appropriate temp/prepared or exact completed state.

Completed-readback before/after, terminal full-proof failure, actual checked-owner exit failure and private-owner exit failure never report success or rollback after publication; canonical project-after and exact completed private evidence survive. Source/world faults include meaning-preserving raw handoff, configuration-owner and complete user inventory at newly added before-completion/readback/normal-finalizer boundaries. Canonical state and explicit injected bytes are preserved according to the real boundary. Structurally consistent rederived user/project preparation and whole prefix substitutions are accepted by the closed decoder first, then rejected by the invocation memento; a completed substitution also closes physically before the original captured whole-prefix check refuses it. Stale hashes are not the intended guard.

## Final targeted appendix

The final additions/strengthening and affected contracts completed normally. No process remains running and no command hit its 900-second process bound. Runtime/test files were not edited while these commands ran. The two background commands overlapped only isolated correctness fixtures; durations are actual unittest observations, not benchmark/performance attribution.

| Pattern / exact selection | Actual result | unittest duration | Actual exit / handle |
| --- | --- | --- | --- |
| New completion module; six selectors below | 6 passed | 202.373s | 0; `proc_36037f92646b` |
| Existing project-prefix execution module; five methods selected below | 5 passed | 106.066s | 0; first command in `proc_b526b65d52bb` |
| Existing pure project-prefix module, `-k test_prospective_disk_states_remain_rejected_by_all_old_production_entries` | 1 passed | 3.017s | 0; second command in `proc_b526b65d52bb` |
| Existing private-completion execution module, `-k test_completion_reader_p0_a1_u2_and_old_readers_remain_strict` | 1 passed | 2.365s | 0; third command in `proc_b526b65d52bb` |

The existing commands were joined with `&&`, each with a newly created scratch HOME and its own 900-second process bound; overall tracked command exit was 0. Complete outputs for all background runs were retained/retrieved through their handles, including the full expanded-module log, not inferred from partial progress. The actual completion summaries were:

```text
proc_853c0b3e0b9f: Ran 11 tests in 578.606s — OK — exit 0
proc_36037f92646b: Ran 6 tests in 202.373s — OK — exit 0
proc_b526b65d52bb:
  Ran 5 tests in 106.066s — OK
  Ran 1 test in 3.017s — OK
  Ran 1 test in 2.365s — OK
  overall exit 0
```

New-module exact repeated `-k` selectors (OR selection confirmed by actual six-method output):

- `test_absent_store_production_completion`: strengthened immutable user raw-file and blob inode assertions under the genuine completion/FD observer.
- `test_prepared_user_and_prepared_project_are_not_new_entry_states`: genuine first-user published-but-unrecorded state and genuine project preparation-only state refuse the new publisher without adoption/effects.
- `test_explicit_retained_copy_resume_with_original_missing`: apply refuses missing original without effects; explicitly authorized retained-copy resume completes, leaving the original absent.
- `test_actual_active_refusal_rolls_back_project_without_false_completion_classification`: real combined ACTIVE proof then `RuntimeError` exercises real core rollback of project targets only; does not mislabel a prepublication failure as private-completion uncertainty.
- `test_completed_readback_and_normal_finalizer_failures_are_uncertain`: same five real completed-readback/full-proof/owner-exit fault subcases, now also retaining the actual yielded guards and confirming all expire after exceptional exit.
- `test_sources_and_user_world_stay_real_at_new_completion_boundaries`: prior four source/world subcases plus meaning-preserving independent external authorization drift at completed readback; explicit drift and real canonical-after state survive, without success.

The previously passing configured/17 MiB/logical-hash/IO/substitution cases are not relabeled as a second complete run after these additions. Their runtime implementation is unchanged except reader rejection text/docstrings. The finite IO methods only gained an assertion narrowing a value already checked nonnull by their context helper; no IO behavior or boundary changed. All current named behavior is covered by the expanded run plus the selected final additions; parent retains the stabilized full-run milestone.

Affected existing project-prefix execution selectors and reasons:

- `-k test_normal_finalization_` selects both accepted normal-finalizer regressions: source drift after positive cleanup and unfinished core without cleanup proof. These protect the changed shared owner's full CLEAN/no-fallback semantics.
- `-k test_prewrite_ordinary_c2_refusal_and_actual_empty_scaffold_projection` protects unchanged preparation-only PREWRITE finalization.
- `-k test_active_journal_backup_descriptor_and_candidate_tamper_roll_back` retains its existing finite journal/backup/descriptor/candidate/foreign-child cases, protecting exceptional unwind and project-only rollback of the now-shared owner.
- `-k test_p3_reader_physical_closure_and_pure_valid_p4_stays_unsupported` protects the old fixed reader's phase gate after extracting shared physical acquisition.

The selected pure project-prefix control checks old first-user/read-only/default/publisher/authority routes against structurally valid progressed private states. The selected private-completion control protects the unchanged first-user producer/readers across pristine/prepared/completed user states. These selections follow actual sharing/reader risks; no unchanged-module ladder or broad suite was substituted.

Raw scoped tracked whitespace check `rtk proxy git diff --check --` followed by the two owned runtime paths exited 0. This excludes untracked tests/report; parent owns their raw staged/new-file gate. Final raw status shows only the original protected/parent dirty paths, these two runtime paths, and the new test/report. Nothing was staged or committed by this worker. No remaining implementation/test blocker was observed; independent acceptance and full-suite verification remain unperformed.

## Limits and remaining parent work

These are Linux/POSIX exception/process-interruption ordering checks with kernel/filesystem alive and cooperating writers, not power-loss/kernel/storage durability, hostile-ancestor, native macOS/Windows, atomic-world or authenticated-history proof. No crash-kill experiment or performance sample is claimed. Source preservation is exercised; no source cleanup runs. There is no zero-target progress, generalized multi-store loop, continuation/adoption/retry/repair, recovery, readiness/history or CLI.

Historical 933-test execution predates the accepted finalizer remediation and is baseline evidence only. It is not validation of this implementation. Parent owns independent static SPEC then QUALITY, their scoped remediations and ONE full session-learning integration run on stabilized code. Parent also owns staged/new-file whitespace inspection and any commit. This worker leaves all work unstaged/uncommitted.
