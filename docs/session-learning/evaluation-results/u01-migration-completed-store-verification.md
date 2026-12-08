# U01 — Completed-store migration-prefix verification (Task 1)

## Outcome and attribution

Accepted a **read-only independent observation** of the completed user store and completed project stores in their complete recorded writing prefix. This is one substep of the existing migration feature, not continuation publication or migration finalization. The worker performed the targeted executions below; independent static SPEC then QUALITY passed with no reviewer test execution. Parent inspected the actual code/report and raw scoped staged whitespace check passed, including the new test/report and excluding AGENTS.md. Final acceptance edits are documentation only. No broad/full suite was rerun for this substep; the next such milestone remains the stabilized mixed-store coordinator.

Starting repository HEAD: `b4ba404c3de1cfebe6969ac878f578dbb3ef82ea`, branch `feat/session-learning-retrieval-diagnostics`; accepted runtime ancestor recorded in the reviewed plan: `ffa598ffc0a1a93af3c82b2d4ee4414e74afd7bc`. The evidence below exercises the uncommitted Task 1 additions, not just that ancestor. Protected `AGENTS.md` was already dirty and was not written by this worker. The parent-owned plan/ledger, M/E, old tests, accepted reports, hooks, CLI and schemas were not edited.

## Exact changed interfaces

All names are internal Python interfaces, not commands or public writer grants.

* B `_observe_completed_store_prefix(*, original_raw, approved_plan_file_sha256, home_dir, job_id, authorization_file, action)` accepts only original approval bytes and authority locators. Unknown prefix/baseline/observation/reader/phase/proof/skip arguments fail at the signature. It returns `_CompletedPrefixObservation(inputs, state, paths, bindings, completed, authorization='not-granted')` only after the closing checks. No writer consumes this result; future writers must freshly reacquire inside actual ownership.
* B `_completed_store_world_body(...)` supplies ordinary M `_validate_transition`, real `_physical_transition_inputs`, independent per-store owned-closure/all-role union validation, and **each** completed writing store's actual `_domain_poststate_body`. The observer calls this full body twice, then compares freshly revalidated authority and the entire freshly acquired prefix with invocation-local captures and repeats binding validation.
* C `_derive_completed_store_prefix(...)` is the shared pure writing-prefix replay. It reconstructs J0 from original raw approval, independently asserted locator, retained AUTHv2 and immutable original assertion metadata/bindings, rather than recapturing afterstate as original. It walks original user-first/ASCII order, explicitly checks each preparation selects the exact next store, calls the existing `_closed_prefix_prearm(raw, plan, J0, loader, preceding_names)` and `_prefix_completion(...)` signatures, and separately replays preparation and commitment sequence increments. Every manifest carries all the same original baselines and its exact before/after prefix; the baseline-backed original review runs independently.
* C `_validate_completed_prefix_file_map(files, *, original_plan_raw, original_plan_path, home_dir, job_id)` closes a nonphysical memory representation with no permission result or filesystem fallback. It supports synthetic longer writing-prefix representation without granting publication permission.
* C `_acquire_completed_store_prefix(*, home_dir, job_id)`, `_read_completed_store_inputs(...)` and `_revalidate_completed_store_authority(...)` provide a new fixed physical reader/authority path. Old finite readers and owners are unchanged. Exact raw root/preparation/receipt/blob closure is captured together with checked private directory/file identities; each actual private file uses nofollow regular/single-link/0600 checks, directories use 0700 and bounded fanout. Initial-ready raw references join the full blob union. Missing, orphan, extra, temporary, dangling or mismatched content refuses.
* C `_check_completed_store_bindings(...)` validates every store's original-derived minimal closure independently before checking the union against all original roles, anchors and live appearances. It does not infer historical descendant-file inode claims.

The observer retains original raw plan/digest/home/job/external authorization/action/original-locator and retained-copy checks through the existing authority protocol. It checks the entire real world and sources, not an expected-inventory stand-in or repeated user-only proof. Actual inventory, context, revision, raw and parsed marker, graph, current receipt, reference-only, owner/configuration and raw handoff acquisition remain real. Source=destination and source-only journal errors have no exemption. Current, meaning-preserving, fully rederived private metadata can be valid **before entry** under Option A; whole RAW/authority replacement after capture refuses even when independently decoded first.

## Fixture lineage and covered seams

`CompleteStorePrefixTests` composes the existing completion/execution fixture helpers by module qualification. It neither subclasses nor imports their TestCases into discovery. Real completed output comes from the accepted production user-store publisher/private commitment, then the accepted production first-project publisher/private commitment under their real owners; observation runs after those owners have closed. Transparent spies call the actual bodies; mocks forbid locks/effects or inject fixture drift, never replace successful readers, ownership or world proof.

* Real completed user-store-only prefix with an existing initial-ready blob and a pending project; genuine user-plus-first-project completion; unchanged initial readiness and absence; locator-only signature; old fixed readers still refuse progressed states.
* Separate pure longer-prefix test: three distinct real source graphs and their references/IDs are built and reviewed **before** approval. Only the in-memory later private claims/owned rows are synthetic. Complete one-, two- and three-store representations are decoded without IO, while the physical C1 job remains unmodified and unsupported by the observer.
* Pure closed-summary/file-map cases: missing and extra files/blobs, holes, order, prepared/no-write/unknown phases, typed booleans and versions, nonfinite/duplicate JSON, wrong counters/controls/history/readiness/inverse fields, stale exact prepared RAW receipts, mutated receipts, independent exact-next selection, both manifests' original baseline and prefix mismatches, referenced-byte digest mismatch, and shared plan/domain/job caps. No new 17 MiB case was run; that production continuation case belongs to Task 2.
* Physical layout cases: missing files, symlink/hardlink/permission failures across root/evidence/blob inputs, extra temp/file/blob/empty directory, wrong directory modes, bounded fanout, early action/digest/job/retained-authority refusals.
* Real whole-world cases: both stores' lesson/inventory/index/context/marker drift; real raw marker formatting drift; raw handoff, configuration-owner, reference-only and current-receipt drift; separate owned closure and cross-store alias refusal. Actual poststate proof visits user/project/user/project.
* Separate same-byte directory-pin selector replaces only checked directory inodes while preserving all contents and descendant inodes. Ordinary real C2 still succeeds first; the new observer refuses changed user/project owned pins, original project root and original nearest-parent identity.
* Genuine failed-rollback foreign journals use the accepted `setup_foreign_prefix` producer recipe, for both declared and source-only stores. Initial and repeated closing ordinary world acquisition refuse the real journal. No fabricated API response or mocked success is used.
* Whole-prefix rederivation changes transaction metadata, preparation RAW key order, receipts, summary and blob union. Equivalent current metadata passes before entry, refuses during a captured invocation, then passes a later fresh query. A separate test substitutes external+retained AUTH and the entire consistently rederived prefix after capture, and tests same-byte private receipt inode replacement. Late raw source drift after the first positive world proof is caught by the second real proof.

## Executed commands and receipts

Working directory for every launch: `/home/sean/Code/skills`.

Each launch independently used this exact fresh setup (before any imports), with the selector tail listed below:

```sh
fixture_home=$(mktemp -d /home/sean/.hermes/cache/scratch/u01-migration-prefix.XXXXXXXX) && env -u PLUGIN_ROOT -u PLUGIN_DATA -u CLAUDE_PLUGIN_ROOT -u CLAUDE_PLUGIN_DATA HOME="$fixture_home" USERPROFILE="$fixture_home" PYTHONDONTWRITEBYTECODE=1 UV_OFFLINE=1 UV_CACHE_DIR=/home/sean/.cache/uv TMPDIR=/home/sean/.hermes/cache/scratch timeout 900s rtk uv run --no-sync python -m unittest discover -s tests/session-learning -p 'test_user_store_migration_progress.py' -v
```

The focused extension launch inserted `-k pure_all_prefix -k real_user_prefix -k foreign_declared` before `-v`. The final directory-pin launch inserted `-k original_and_owned_directory_pins` before `-v`. The two-control launch added `PYTHONPATH=tests/session-learning` before `timeout` and replaced the discovery tail with:

```sh
python -m unittest test_user_store_private_completion_execution.CompletionExecutionTests.test_completion_reader_p0_a1_u2_and_old_readers_remain_strict test_user_store_project_prefix.ProjectPrefixTests.test_prospective_disk_states_remain_rejected_by_all_old_production_entries -v
```

### Execution ledger (actual unittest counts/runtimes and process exits)

| Stage | Scope | Actual result | Attribution/qualification |
| --- | --- | --- | --- |
| Semantic RED, before production edit | Initial new module, one method | `Ran 1 test in 0.001s`; `FAILED (failures=1)`; exit **1** | Tracked handle `proc_5ef2c9e07242`, waited to verified exit. Expected assertion: `missing independent completed-store prefix observer`. This is the genuine missing-behavior RED. Shell startup also emitted `(eval):1: can't change option: zle` twice; tests still executed. |
| Initial GREEN | Initial new module, one method | `Ran 1 test in 15.318s`; `OK`; exit **0** | Foreground tool completed; no background handle. Real production first-project output passed observation. |
| Expanded development gate | Then-current six-method new module | `Ran 6 tests in 72.272s`; `FAILED (errors=1)`; exit **1** | Five methods passed. Pure-prefix test's final real-C1 refusal expected only ValueError, but correctly received `FileNotFoundError` for absent private `blobs/`. Test expectation expanded to existing `(ValueError, OSError)` refusal contract. **Fixture/assertion error, not a semantic RED or a runtime fix.** |
| Focused extension/reproducer GREEN | `-k pure_all_prefix -k real_user_prefix -k foreign_declared` | `Ran 3 tests in 44.452s`; `OK`; exit **0** | Fixed pure-C1 refusal plus newly added real user/authority and genuine foreign journal cases. |
| Final unchanged-runtime new-module gate | All then-current eight methods | `Ran 8 tests in 116.389s`; `OK`; exit **0** | Includes final runtime optional-baseline typing guard and pre-acquisition domain-directory bound. No production edits followed this gate. |
| Fixed-reader controls | Exact two selectors above | `Ran 2 tests in 5.394s`; `OK`; exit **0** | Independent isolated launch, same stable runtime; batched with the final eight-method gate. No whole old module was run. |
| Additional directory-pin seam GREEN | `-k original_and_owned_directory_pins` | `Ran 1 test in 15.977s`; `OK`; exit **0** | Added only this test after the eight-method gate; existing eight methods and runtime were unchanged. This was not a repeat full gate. |

Final eight-method output:

```text
test_foreign_declared_and_source_only_journals_remain_real (test_user_store_migration_progress.CompleteStorePrefixTests.test_foreign_declared_and_source_only_journals_remain_real) ... ok
test_original_baselines_receipts_raw_layout_and_order_are_closed (test_user_store_migration_progress.CompleteStorePrefixTests.test_original_baselines_receipts_raw_layout_and_order_are_closed) ... ok
test_physical_prefix_layout_is_closed (test_user_store_migration_progress.CompleteStorePrefixTests.test_physical_prefix_layout_is_closed) ... ok
test_pure_all_prefix_lengths_do_not_grant_publication (test_user_store_migration_progress.CompleteStorePrefixTests.test_pure_all_prefix_lengths_do_not_grant_publication) ... ok
test_real_first_project_output_and_pure_longer_prefix (test_user_store_migration_progress.CompleteStorePrefixTests.test_real_first_project_output_and_pure_longer_prefix) ... ok
test_real_user_prefix_initial_ready_and_fresh_authority (test_user_store_migration_progress.CompleteStorePrefixTests.test_real_user_prefix_initial_ready_and_fresh_authority) ... ok
test_repinned_equivalent_before_entry_but_not_after_capture (test_user_store_migration_progress.CompleteStorePrefixTests.test_repinned_equivalent_before_entry_but_not_after_capture) ... ok
test_whole_prefix_world_sources_and_ownership_union_are_real (test_user_store_migration_progress.CompleteStorePrefixTests.test_whole_prefix_world_sources_and_ownership_union_are_real) ... ok

----------------------------------------------------------------------
Ran 8 tests in 116.389s

OK
```

Fixed-reader control output:

```text
test_completion_reader_p0_a1_u2_and_old_readers_remain_strict (test_user_store_private_completion_execution.CompletionExecutionTests.test_completion_reader_p0_a1_u2_and_old_readers_remain_strict) ... ok
test_prospective_disk_states_remain_rejected_by_all_old_production_entries (test_user_store_project_prefix.ProjectPrefixTests.test_prospective_disk_states_remain_rejected_by_all_old_production_entries) ... ok

----------------------------------------------------------------------
Ran 2 tests in 5.394s

OK
```

Additional directory-pin output:

```text
test_original_and_owned_directory_pins_survive_logically_identical_world (test_user_store_migration_progress.CompleteStorePrefixTests.test_original_and_owned_directory_pins_survive_logically_identical_world) ... ok

----------------------------------------------------------------------
Ran 1 test in 15.977s

OK
```

All processes exited; none hit the 900-second bound. There were no installs, network calls, alternate launchers, standalone import/AST/compile/hash/count probes, live-home/source-store operations or ZA4Mods operations. Source was stable while tests ran. Raw tracked `git diff --check` passed before report creation; parent-owned new-file/staging checks remain pending. A transient language-server optional-baseline diagnostic was resolved by the explicit non-None guard and covered by the final runtime gate; it is not a separate claimed verification run.

## Limits and remaining gates

* **No** continuation publisher, active/prepared-state admission, no-write advancement, private summary/file write, canonical or private writer lock, initialization/recovery, readiness/history/CLI or schema extension was added. Existing finite publishers/owners remain strict.
* Longer completed prefixes were verified as pure representations only. No new later-store production publication result is claimed. Real first-project and user-store results come from the existing accepted production callables.
* Option A remains present consistency under asserted quiescence, not authenticated history, a future lease, hostile-ancestor protection, native-platform expansion, cross-store atomicity, or power/system/storage durability.
* No broad/full suite or performance acceptance was run. The historical parent **949 tests / 2111.817s / exit 0** remains ancestor evidence, not proof of these additions. The next full integration milestone remains after the mixed-store coordinator.
* Independent static SPEC and QUALITY passed; parent raw scoped staged whitespace passed, covering new files. No blocker or consequential source-contract discovery remained. The development-gate refusal-exception mismatch was fixed in the task-owned test only. These approvals cover Task 1 only, not later writing/no-write/recovery/finalization admission.

## Implementation-worker owned paths

Modified:

* `plugins/mullans-productivity/skills/session-learning/scripts/session_learning_user_store_coordinator.py`
* `plugins/mullans-productivity/skills/session-learning/scripts/session_learning_user_store_import.py`

Created:

* `tests/session-learning/test_user_store_migration_progress.py`
* `docs/session-learning/evaluation-results/u01-migration-completed-store-verification.md`
