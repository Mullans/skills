# U01 C4b.2a — existing-root active observation

Status: **ACCEPTED for existing-root, read-only C4b.2a**, after parent execution and sequential independent static SPEC/QUALITY. This is not full C4b.2 acceptance. No publication, scaffolding, recovery, private progress, or lock-FD capability was added.

## Scope and API

Only runtime changes are in `session_learning_user_store_migrate.py` (M) and `session_learning_user_store_import.py` (B). New tests are `tests/session-learning/test_user_store_active_transition.py`.

B adds:

```python
_verify_active_journal(*, original_raw, approved_plan_file_sha256, home_dir,
    destination, job_id, authorization_file, action, active_transaction)
_validate_active_domain(*, original_raw, approved_plan_file_sha256, home_dir,
    destination, job_id, authorization_file, action, active_transaction)
```

M adds:

```python
_validate_active_transition(original_raw, approved_plan_file_sha256, *, home_dir,
    destination, job_id, authorization_file, action, active_transaction)
```

These take locators and actual observations, not caller-provided authority, prepared-evidence capabilities, baselines, tree readers, cached transitions, or locked-root tuples. M reobtains the original baselines from independently persisted evidence; it constructs the supported empty `committed-prefix-v1` input internally. There is no new caller transition schema or postinventory override.

The M result is an immutable `_ValidatedActiveTransition` with original raw bytes/SHA, domain order, original `completed=()`, separate `active_domain`/transaction ID, and `authorization='not-granted'`. B's lower helper returns internal facts, not reusable permission. M calls its fresh verifier itself and repeats it before each selected-store metadata exclusion and at the final boundary.

The real core consumes an **iterable of validation errors**. The tested bridge is a closure which calls B, then returns `[]`; it does not return the observation tuple as errors.

## Independent positive proof

Every proof calls actual C `_revalidate_forward_authority` and `_read_forward_inputs`. Forward action rejection remains before private lookup. External AUTH v2, exact original/retained plan bytes, approved raw SHA, home/job identity, selected prepared SHA in the ARMED summary, strict layout and complete private blob closure are rechecked. Resume retains C4b.1's original-locator rules; no authority is inferred from a raw ID or marker.

The strict private blob reader checks references, nofollow/regular/nlink/0600 reads and raw hashes. C `_decode_prearm` rehydrates original every-domain baselines and rederives accepted C3a outputs/evidence. The original codec and authority implementation are reused, not reproduced. `owned_directories` remains exactly `[]`.

B compares descriptor root/store/transaction directory/ID, complete effective sorted changes and **pre-replacement** target identities with the independent evidence. Every candidate, including ineffective candidates, is reread for exact postbytes/absence and existing nofollow parents. Post-atomic target inodes are not compared with pre-replacement inodes.

The real `.transactions` parent must contain exactly the preselected ID. Its directory must contain exactly the independently predicted engine-format `journal.json` and referenced backups. All journal and backup bytes are compared; backup numbering uses effective indices including absent-preimage gaps. Files are regular, readable, nlink 1 and 0600; directory identities/readability and file identities/bytes are checked again after the physical pass. Exact serialized journal equality also enforces the accepted schema/entries/paths/existed/hash/backup representation; agreement between a caller descriptor and a changed live journal is insufficient.

B compares the **entire real store inventory** with independently rederived `expected_after.inventory` plus exactly the live engine metadata entries, then reuses B `_physical_transition_inputs` for source/domain/context nofollow/nlink/byte checks. C original directory bindings are rechecked before and after. Original graph validity plus exact derived bytes/inventory is not replaced by sampling a marker or selected targets.

### Original empty transaction parent

Accepted C3a `_post_inventory` and the persisted afterinventory describe engine cleanup, which removes an empty `.transactions` parent even if it originally existed. The active acquisition must nevertheless preserve an **original** empty parent. Accordingly:

* physical live proof adds exactly parent/ID/journal/backup entries to the persisted cleanup inventory;
* the active logical expected inventory adds back only an original parent row while active;
* the private acquisition removes the proven own ID subtree, but retains that original parent row;
* an originally absent parent is projected absent only after proof that it contains solely the own ID;
* ordinary C2 after core cleanup uses the unchanged cleanup expectation.

No prearm fields, codec, core cleanup semantics, directory ownership claims, or user bytes are changed to implement this distinction.

## Acquisition routing

There is one planner body, extracted to private `_build_plan`. Public `build_plan`, `validate_plan`, `_fresh_plan`, and `_validate_transition` retain their signatures and bind the real tree. C2's protocol/original-review/preimage/expected-world comparison is shared through private `_validate_transition_world`.

| Acquisition | Active route | Other roots / ordinary public route |
| --- | --- | --- |
| Legacy source inventory | private reader calls actual `_tree`, unchanged | actual `_tree` |
| Initial `_destination` inventory and layout classification | real tree, fresh positive proof, exact own subtree exclusion before classification | unchanged real tree/classification |
| Repeated destination receipt inventory | same private reader; observed inventory must equal first acquisition; read errors retained | real acquisition; same consistency check, errors remain blockers |
| Selected `.transactions` subroot | real acquisition, fresh positive proof, exact original empty/absent parent view | all other metadata subroots unchanged |
| Source-only pending-journal check | private reader, but source-only root is not selected so no exclusion | unchanged pending-source policy |
| Current/historical result, reference-only, receipt, draft/handoff, producer binding and configuration-owner reads | original real `_origin_read`/binding paths, no projected endpoint bytes | unchanged |
| Original review / duplicate / zero-target graph decisions | verified original baseline files and context explicitly supplied | unchanged C2 original views |
| Physical canonical/retained source and context reads | existing B physical seam; selected state derived from original C3a baseline | unchanged strict reads and existing original directory pins |

This source has the receipt-map loop inline in the planner, not a function named `_receipt_map`. Both its acquisition and the initial destination acquisition are routed. No aggregate blocker subtraction, temporary hiding, global `_tree` replacement, caller postinventory, or live `_capture_baseline` recapture is used by runtime validation. Ordinary import `_source_guards` and its older aggregate handling were not changed or reused here.

Raw project configuration bytes are pinned where the original plan inventories that project destination; source staging configuration-owner bytes remain in the original source inventory. Existing retained source bindings/read contracts are retained; this cut does not invent additional raw source-only configuration pins absent from the original plan schema.

## Real callback coverage

All positive active observations in the new module occur inside the actual accepted core callback after real outputs/journal/backups exist, under actual private ownership then `_checked_writer_lock` contexts. The stale-observation rejection is also checked after cleanup. Validator calls have fail-on-call canonical/private writer, recovery and lock spies, plus before/after node snapshots. Intentional concurrent-mutation tests separately preserve/check their injected foreign state.

Executed cases include:

* exact 17 MiB whitespace-padded approved plan through real C1, C4b.1 persistence and positive active callback, with retained canonical catalog and readiness;
* public clean-prefix refusal at that same live-journal point, followed by ordinary advanced C2 success after real core cleanup; private summary remains applying/prepared;
* original empty metadata parent retained, originally absent parent projected absent, absent readiness remaining absent;
* independently rehashed semantic prearm corruption; wrong authority/action/home/job/raw bytes/SHA/domain and rejected cached or constructed permission inputs;
* copied exact descriptors observable, but wrong descriptor fields/pre-inodes/effective targets refused; stale descriptor after cleanup refused;
* changed journal schema/keys/entries/paths/existed/backup/hash fields even when live journal and descriptor agree; every backup changed or missing, extra backups, symlinks, hardlinks and wrong file mode refused;
* candidate/marker/derived output/source bytes/context changes, target hardlinks, canonical parent symlinks, original root/source-directory replacement refused;
* real ineffective C3a candidates remain guarded; real backup gaps account for earlier absent preimages. Rare deletion remains the explicitly labelled accepted codec-seam control, not a claimed real import producer;
* real current and committed-unfinalized normal producers, retained source equal to selected user destination, current receipt and historical reference-only endpoint mutations, pending input/handoff/configuration-owner and declared project config mutations refused;
* own A plus foreign pending B, both a journal-less directory and an actual accepted-core journal/backups retained after a narrowly injected B rollback failure. Public aggregate labels deduplicate to one copy, but A still refuses and core rolls back only A payload bytes; B bytes/inodes and original A root pin survive;
* pending B in the same retained source checkout, and source-only canonical B not declared as any destination, injected after A outputs and before validation: A rollback leaves B bytes/inodes untouched;
* late foreign pending-domain journal and late valid normal receipt injected at repeated inventory boundaries, not just initial planning.

No claim is made that A target file inodes survive rollback: atomic restoration can replace them.

## Execution evidence

All final runs used a fresh scratch `HOME=USERPROFILE` before imports, `PLUGIN_ROOT`, `PLUGIN_DATA`, `CLAUDE_PLUGIN_ROOT`, and `CLAUDE_PLUGIN_DATA` unset, `PYTHONDONTWRITEBYTECODE=1`, `UV_OFFLINE=1`, `UV_CACHE_DIR=/home/sean/.cache/uv`, and scratch `TMPDIR`. Commands used cached `rtk uv run python -m unittest discover -s tests/session-learning` with the indicated pattern and a 600-second bound.

* Initial missing-helper RED: 1 test, failure `read-only active-domain validator missing`, inside actual core callback. That first launcher unset the CLAUDE variables plus SESSION_LEARNING variables rather than the two generic PLUGIN variables; later RED/GREEN and all controls/full runs corrected the four-variable isolation. All fixture paths and HOME were synthetic.
* Semantic RED: 3 tests, 2 failures `ValueError not raised`: foreign pending-domain insertion at receipt reinventory and a valid late selected normal receipt. Initial positive was already green. This led to complete postinventory proof and repeated-inventory consistency checking, not blocker subtraction.
* Intermediate store controls: **406 tests passed**, 220.676 seconds (`test_user_store_*.py`, including the then-13 owned tests).
* Final owned module: **14 tests passed**, 21.335 seconds (`test_user_store_active_transition.py`).
* Final complete suite: **797 tests passed**, 278.520 seconds (`test_*.py`). Old C1/C2/C3a/C3b/direct-import/core/prearm controls were not edited.
* Final raw `rtk proxy git diff --check`: **exit 0**, no diagnostics, without an output formatter. New owned test/report files remain untracked and unstaged for the parent; this command checks the tracked working diff.

No network, dependencies/install, nonfixture home/init/migrate/recovery operation, benchmark, push, or forbidden ancillary extraction/AST/hash/compile launcher was run. Normal synthetic producer/core setup effects are confined to the existing isolated fixtures; the new runtime validator cannot invoke recovery or writers. Existing accepted/frozen reports were not edited. Parent-owned plan/ledger changes appeared during execution and were left untouched; AGENTS remained untouched.

## Remaining gates / explicit unexecuted criterion

**Completed-other-domain B plus own active A was not executed.** Accepted C4b.1 permits only an empty original committed prefix and the first domain. It cannot legitimately persist prearm for a later active domain while proving an independently job-owned completed prefix. Queue for C5: obtain real committed B job/physical evidence, arm the next domain through the accepted progress protocol, inject completed B drift/journal inside A's actual callback, require A rollback and unchanged B. No fabricated private committed receipts or adoption of an observed logical prefix was introduced to force this case.

Also still open: C4b.2b exclusive scaffolds and ownership-held persistence, a publisher/controller retaining actual private-to-canonical lock contexts, publication wiring and post-cleanup bookkeeping, held canonical FD proof from any standalone validator, project-next-domain publication, interrupted/mixed-state recovery and all C5 progress/orchestration/adoption rules. Existing-root-only is a prerequisite cut, not a final policy. Constructing `_LockedRoot`, an active descriptor or this observation does not establish OS ownership or permit a later writer.

## Independent acceptance

Parent independently executed the final full isolated suite: **797 tests passed in 277.775s**, exit 0, with raw `rtk proxy git diff --check` also clean. Independent static SPEC inspected the actual fresh proof, complete acquisition routing, empty-parent/public semantics and callback tests and returned PASS without required gaps. Subsequent independent static QUALITY reviewed the actual runtime/tests/report and surrounding authority/prearm/planner/core paths and returned PASS with no confirmed security or logic defects. Neither reviewer executed tests/probes or claimed the parent/worker runs. Runtime code was unchanged after these verdicts.

QUALITY's suggestion is retained as a binding integration condition: C4b.2b ownership/controller and C5 completed-other-domain composition remain publication prerequisites at their respective gates. The queued C5 test above is not exercised by this acceptance. A read-only observation is never a reusable writer capability. This accepts only the existing-root active proof/acquisition slice, not publication, scaffold ownership or guarded recovery.
