# U01 migration store coordination — Task 3 validation evidence

Status: **Task 3 increment accepted after targeted gates, sequential independent static SPEC/QUALITY, the parent-owned full integration milestone and scoped staged whitespace passed.** This is store application progress only, not migration finalization, readiness, history, recovery, CLI delivery, or performance acceptance.

Runtime baseline: `029ca73b4b982e19bd5780833808f5c04412f145`. The documentation-only successor `6a43d65d7ef48f3c0e5512f7b4ece3c83d6bbf5c` resolved the original ordering ambiguity. Its corrected §1 rule 4 and Task 3 step 3 were read before implementation.

## Implemented scope

- Strict opt-in pristine/mixed-prefix replay reconstructs J0, derives sequence from individual preparation/commit/no-write steps, and preserves unchanged controls and the pending suffix. Existing finite/writing-only readers retain their old defaults and admission.
- A pristine/no-write-only prefix has only the original three root files and optional referenced initial-ready blob directory. No domains directory, separate baseline file, unreferenced blob, empty extra directory, or leftover temporary is accepted.
- Before the first writing store, ordinary original-plan validation, original bindings/absence guards, complete independently checked baseline capture, and real all-store C2/source/graph/physical proofs run. Captured raw original bytes/absence remain stable throughout the outer invocation. Clean no-write-only cross-call reacquisition remains current-consistency verification, not authenticated history.
- No-write advancement changes only `job.json`: exact five-field `verified-no-write` row, sequence increment once, applying phase, null preparation/completion/inverse digests. Outcomes use the original import ID and null transaction/preparation/completion values. There is no per-no-write preparation, receipt, marker, journal, canonical scaffold, or canonical ownership descriptor.
- The first writing userstore or projectstore freezes every original before canonical mkdir. It then follows the accepted exclusive empty lock-root bootstrap → actual canonical FD → remaining empty scaffolds → real-inode 13-field preparation/manifests/blobs and durable exact readback → guarded core order. No manifest-only intermediate publication was introduced.
- The existing next-projectstore owner shares its substantive held body with the new internal loop. The old locator-only wrapper still acquires its fixed writing-only prefix under its own private owner; the loop retains one actual private owner and releases each actual canonical FD between stores. Internal route selection is not a caller-owned ownership flag or a publisher permission parameter.
- Each writing store uses one actual guarded engine transaction and real callback. PREWRITE/ACTIVE/CLEAN and terminal proof machinery remains shared. All-store C2/source proof includes no-write stores; actual marker/poststate proof and owned rows apply only to writing stores. Original manifests include preceding no-write names and all original baselines.
- The loop accepts only independently bound locators, plus optional original plan path for start through the existing preparation protocol. It selects userstore first, then ASCII projectstores; callers cannot supply order, subset, originals, proofs, readers, or completed-prefix permission.
- Whole authority RAW, private physical identity, original snapshots, and independently derived own successor closure are checked across every store boundary and normal terminal proof. Valid rehashed replacements cannot become a new invocation baseline. Existing initial-ready bytes and inode are retained; absent readiness remains absent.
- Completed clean progress is verified without replay or summary rewrite. Success returns only per-store outcomes and `stores-complete-finalization-pending`, after actual owner exits. Errors retain confirmed earlier outcomes, separately identify canonical cleanup observed in this invocation, preserve the original exception as cause and actual partial state, and never compensate after publication.

## Files

Modified runtime:

- `plugins/mullans-productivity/skills/session-learning/scripts/session_learning_user_store_coordinator.py`
- `plugins/mullans-productivity/skills/session-learning/scripts/session_learning_user_store_import.py`
- `plugins/mullans-productivity/skills/session-learning/scripts/session_learning_user_store_migrate.py` — narrow fixed mixed-prefix active acquisition sibling only.

New task-owned composition tests: `tests/session-learning/test_user_store_migration_coordination.py`. Existing Task 1/2 test modules, engine, old tests, canonical schemas, hooks, CLI, protected `AGENTS.md`, parent plan/ledger, and accepted reports were not edited. This new report is the other task artifact.

## Execution policy and process records

Every test launch used repository cwd `/home/sean/Code/skills`, a fresh scratch `HOME=USERPROFILE` before imports, four plugin variables unset, and this environment/launcher:

```sh
fixture_home=$(mktemp -d /home/sean/.hermes/cache/scratch/u01-task3-<gate>.XXXXXXXX) &&
env -u PLUGIN_ROOT -u PLUGIN_DATA -u CLAUDE_PLUGIN_ROOT -u CLAUDE_PLUGIN_DATA \
  HOME="$fixture_home" USERPROFILE="$fixture_home" PYTHONDONTWRITEBYTECODE=1 \
  UV_OFFLINE=1 UV_CACHE_DIR=/home/sean/.cache/uv \
  TMPDIR=/home/sean/.hermes/cache/scratch \
  timeout 900s rtk uv run --no-sync python -m unittest <selectors> -v
```

Qualified-method launches additionally set `PYTHONPATH=tests/session-learning`. Runtime/fixtures were frozen during each command. All commands completed in the foreground; the terminal tool returned exit codes but **no process handles**, so no handles are invented here. No timed-out or active process was relaunched. No network/install, live-home/store access, import/AST/compile/hash/discovery-count probe, broad store/full run, or performance gate was used.

### Final passing evidence

`N` below means `test_user_store_migration_coordination.NoWriteProgressTests`; `S` means `test_user_store_migration_coordination.StoreCoordinationTests`.

| Gate / exact selection | Tests | unittest duration | Exit |
| --- | ---: | ---: | ---: |
| `discover -s tests/session-learning -p 'test_user_store_migration_coordination.py' -k NoWriteProgressTests` at the 11-method revision listed below | 11 | 45.690s | 0 |
| Same discovery, `-k StoreCoordinationTests`, at the nine-method revision listed below | 9 | 94.828s | 0 |
| `N.test_pristine_pure_wire_types_caps_holes_and_extra_raw_are_closed N.test_initial_user_and_all_no_write_pristine_reacquisition` | 2 | 1.727s | 0 |
| Same discovery, `-k test_two_projectstores_after_initial_no_write_userstore` | 1 | 26.510s | 0 |
| Same discovery, `-k test_no_write_graph_drift_and_summary_io_faults`, after adding the explicit no-fake-canonical-publications assertion | 1 | 2.728s | 0 |
| Six exact existing controls listed below | 6 | 109.498s | 0 |

The first class gate's exact eleven methods:

- `N.test_between_and_trailing_no_write_only_replace_private_summary`
- `N.test_clean_only_no_write_cross_call_reacquires_original_world`
- `N.test_initial_ready_same_byte_replacement_is_not_stable`
- `N.test_initial_user_and_all_no_write_pristine_reacquisition`
- `N.test_initial_user_project_before_writer_and_initial_ready`
- `N.test_no_write_final_proof_rechecks_raw_authority`
- `N.test_no_write_flush_file_and_directory_barriers_preserve_partials`
- `N.test_no_write_graph_drift_and_summary_io_faults`
- `N.test_no_write_late_source_at_closing_readback`
- `N.test_no_write_source_destination_and_nearest_parent_drift`
- `N.test_pristine_layout_and_substituted_originals_refuse`

The second class gate's exact nine methods:

- `S.test_between_store_drift_and_later_failure_preserve_earlier_outcomes`
- `S.test_between_store_source_drift_preserves_private_no_write`
- `S.test_clean_writing_prefix_cross_call_never_reapplies_userstore`
- `S.test_final_outer_source_proof_after_positive_complete_body`
- `S.test_first_userstore_canonical_exit_failure_remains_published`
- `S.test_fixed_entries_and_caller_permission_arguments_remain_closed`
- `S.test_mixed_order_complete_prefix_reentry_and_no_reapplication`
- `S.test_start_uses_existing_preparation_protocol`
- `S.test_valid_nested_prefix_substitution_and_private_inode_replacement`

The two later opt-in selectors extend these to **22 unique new methods with passing evidence**, not a claim that a final containing-module run occurred. Only the tested all-no-write method's fail-on-call spies were strengthened after the class gates; that exact method was rerun. The raw-baseline fixture type cast was annotation-only. No runtime changes followed the final class gates. Independent opt-in additions did not invalidate the other actual selector evidence.

The existing-control command used these exact qualified methods in one fresh environment:

- `test_user_store_transitions.TransitionViewTests.test_zero_target_prefix_is_verified_no_write_not_a_false_marker`
- `test_user_store_transitions.TransitionViewTests.test_zero_target_original_graph_must_not_be_silently_repaired`
- `test_user_store_transitions.TransitionViewTests.test_original_duplicate_decision_survives_first_commit`
- `test_user_store_transitions.TransitionViewTests.test_ascii_order_includes_all_zero_target_domains`
- `test_user_store_migration_progress.NextStorePublicationTests.test_second_project_actual_core_fd_completion_and_original_oracle`
- `test_user_store_migration_progress.NextStorePublicationTests.test_foreign_declared_and_source_only_journals_at_repeated_queries`

Selection rationale: four cheap original/no-target transition contracts; one actual writing continuation through the extracted shared owner; and declared/source-only repeated-query journal rejection through the shared active body. The existing first-userstore held body/finalizer was not changed, so its old module was not rerun. The new first-userstore route has its own actual positive engine/FD test and actual canonical-exit uncertainty test. No old 14-method ladder, new 17 MiB case, or broad containing-store gate was run.

### RED and intermediate history — not additional final acceptance

| Selection at that revision | Tests / duration / exit | Classification |
| --- | --- | --- |
| Initial coordination-file discovery | 2 / 0.223s / 1 | Mixed behavior genuinely failed for missing coordinator; all-no-write fixture errored because absent source subtree was read as existing. |
| Same discovery after absent-source fixture correction | 2 / 0.193s / 1 | Both genuine semantic RED: missing locator-only coordinator. No runtime implementation preceded this RED. |
| Initial minimal implementation discovery | 2 / 27.978s / 0 | Initial shared GREEN, superseded by terminal guard additions. |
| No-write class, then five methods | 5 / 4.383s / 1 | Genuine closing-readback late-source RED; separate runtime error showed JSON hashing was invalid for baseline dictionaries containing raw bytes. Fixed by comparing already-validated raw baseline structures, not JSON serialization. |
| No-write class, then nine methods | 9 / 39.990s / 1 | Fixture failures: a nested core spy bypassed the lifetime recorder, and a write-stream fault wrapper wrongly wrapped read descriptors. Other selectors passed. No runtime checks were weakened. |
| `N.test_initial_user_project_before_writer_and_initial_ready N.test_no_write_flush_file_and_directory_barriers_preserve_partials` | 2 / 8.866s / 0 | Corrected spy composition and write-mode-only fault wrapper. |
| Store coordination class, then five methods | 5 / 55.043s / 0 | Passing intermediate evidence, superseded by final class gate. |
| `N.test_no_write_final_proof_rechecks_raw_authority` | 1 / 0.213s / 1 | Genuine semantic RED: decoder-valid AUTH/J0 substitution after the last positive proof escaped terminal raw reacquisition. |
| `N.test_initial_ready_same_byte_replacement_is_not_stable` | 1 / 1.167s / 1 | Genuine semantic RED: same-byte readiness inode replacement escaped invocation mementos. |

The latter REDs led to terminal real-proof/raw closure pairing and an invocation-local readiness identity observation in the new progress route. Both are passing in the final class gate.

## Case accounting and actual effects

- Required six Task 3 behaviors are represented explicitly: between/trailing no-write, no-write graph/source/destination/IO drift, initial userstore/all-no-write, pristine layout/valid substitution, ordered loop/reentry, and later failure retaining earlier outcomes.
- Positive fixtures construct distinct real producer graphs and review mappings before approval. Original C3a oracles and all original baseline bytes are captured independently before publication. There are no fabricated commitments, preseeded pointers, deleted legitimate configurations, or postapproval mapping edits.
- Initial no-write userstore with absent canonical root and multiple actual writing projectstores is exercised. First-projectstore and later-projectstore manifests include the preceding no-write names and all identical originals. Existing-ready userstore/no-write-project-before-first-writer is separately exercised, including byte/inode preservation and completed read-only reentry without recapturing afterstate.
- Actual private owner lifetime and canonical descriptor identities are observed around real contexts, not replaced with dummy ownership. Core calls occur only for writing stores; no-write transaction/init/recovery/lock APIs fail on call in the all-no-write case.
- Pure closure cases cover typed fields, nonfinite/duplicate JSON, unsupported version, holes/order/pending suffix, unchanged controls, missing/extra files, fake no-write preparation/receipt/blob, and plan/job/domain/fanout caps. Accepted raw caps were not reduced. Old accepted larger-plan evidence is reused, not rerun here.
- Both nested preparation/receipt RAW substitution and AUTH/J0 substitution pass the independent new decoder **before** the outer invocation rejects them. Same-byte private and readiness replacements, late source whitespace after positive closing proof, and late final whole-world proof are exercised.
- Actual no-write temp partial write, flush, file fsync, directory fsync, replace, readback, and private-exit failures are checked. Before replace, the old summary remains and the real partial/complete temp remains; future entry refuses without repair. After replace or normal-exit failure, actual advanced summary can remain. Errors report private progress unconfirmed, with no fabricated canonical publications.
- A later projectstore pre-core failure leaves the earlier userstore committed and no-write projectstore recorded, with the selected projectstore prepared/empty scaffolds retained. Reentry rejects the partial/prepared state unchanged. Canonical owner-exit failure after userstore publication leaves the genuine committed writing evidence and records publication uncertainty without compensation. Clean fully closed cross-call progress is separately supported and never reapplies userstore records.

## Limits and remaining acceptance work

No known Task 3 runtime behavior is intentionally left as a stub. At worker handoff, independent SPEC/QUALITY and the parent's stabilized full milestone remained pending; the parent disposition below records their actual subsequent results. The worker did not run the full/store suite, full failure cross-product, or performance acceptance. Existing repeated-query foreign-journal controls exercise the shared active body through its retained writing-only entry; the mixed entry has real positive ACTIVE/core coverage rather than duplicating that entire foreign-journal fixture matrix.

At worker handoff, changes remained unstaged/uncommitted. Final scoped tracked-runtime `git diff --check` produced no whitespace errors (command exit 0). Read-only status showed only protected `AGENTS.md`, the three authorized runtime files, and the two task-owned new files; HEAD remained the parent's documentation-only `6a43d65`. Parent staging/raw whitespace validation of the new files is separate.

The accepted full baseline **949 tests / 2111.817s** and Task 2's **1063.027s** focused evidence are historical scheduling facts, not forecasts for this revision. At worker handoff, a changed full-gate budget required an explicit decision after stabilization/reviews. This worker did not launch, schedule, raise, or automatically retry it.

## Parent review and full integration milestone

Independent static SPEC, then independent static QUALITY passed on the Task 3 implementation and composition tests. Both reviews were read-only; neither ran tests or changed files. Parent reused the worker's separately scoped targeted evidence above rather than repeating it. Before review, parent removed only a trailing blank line at coordinator EOF after an actual raw tracked-whitespace exit 2; recheck exited 0. Runtime/test behavior otherwise remained fixed through both reviews and the full milestone.

After the user explicitly approved one 4500-second/75-minute process cap, parent launched exactly one stabilized full integration run from `/home/sean/Code/skills`, using a fresh isolated scratch HOME=USERPROFILE, the four plugin routing variables unset, offline cached uv, bytecode disabled, and scratch TMPDIR. Exact test launcher: `timeout 4500s rtk uv run --no-sync python -m unittest discover -s tests/session-learning -p 'test_*.py' -v`.

Process `proc_b53baa6c7362` completed; parent read back that same handle: **996 tests in 3700.952s, exit 0, unittest OK**. The frozen source was Task 3's working-tree runtime/test cut over documentation-only HEAD `6a43d65d7ef48f3c0e5512f7b4ece3c83d6bbf5c`. Subsequent plan/ledger/report changes are documentation only. No overlapping containing-store gate, duplicate full execution, automatic retry or performance collection occurred. This is correctness integration evidence, not benchmark/performance acceptance.

Parent staged only the three runtime files, new composition test/report and parent plan/ledger. Raw `rtk proxy git diff --cached --check` exited 0, covering the new files; protected `AGENTS.md` remained unstaged. Final disposition edits are documentation only and receive the same staged gate before local commit. All Task 3 acceptance gates are satisfied without a second runtime suite. No installation, remote publication or actual-store migration is implied.

Guarantees remain cooperating-writer/current-consistency POSIX checks, not hostile-ancestor protection, authenticated historical metadata, cross-store atomicity, power-loss durability, new native-platform support, or recovery/adoption of interrupted private state. Readiness/history/finalization/CLI/live use remain deferred. All mutation/fault evidence is from isolated scratch fixtures.

## Historical source-ordering finding and resolution

Before the corrected plan, the wording appeared to require the complete 13-field preparation before canonical scaffolds. At runtime baseline `029ca73`, `_prefix_evidence:953–1055` calls `_owned_lock_binding` at `:988`; `_owned_lock_binding:896–934` requires the exact scaffold closure, real device/inode/parent identities, and the real lock-root identity when originally absent. The accepted first-userstore path created scaffolds at `:2081–2091`, then evidence at `:2104–2105`, then persisted at `:2110–2111`. The accepted next-projectstore path created scaffolds at `:2929–2939`, derived evidence at `:2941–2943`, and persisted at `:2966–2987`.

The worker paused before runtime/test changes and initially considered whether early manifest-only persistence would resolve the contradictory wording. The parent independently confirmed the ambiguity and corrected the active plan. The resolution explicitly preserves the accepted mkdir→memory→durable-prearm gap: original bytes/absence are frozen in memory before mkdir, real scaffold identities become durable in existing complete preparation before core, and interruption in the gap is fail-closed maintenance because no canonical payload has been overwritten. **No manifest-only persistence, extra baseline file, schema, orphan-adoption rule, or stronger guarantee was approved or introduced.** The original paused report had no tests or runtime changes; its then-entire remaining-work list is superseded by the implementation and exact evidence above.
