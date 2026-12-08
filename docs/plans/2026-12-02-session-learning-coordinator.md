# U01 Multi-domain Migration Coordinator Implementation Subplan

> **For Hermes:** Use subagent-driven-development task-by-task, specification review before quality review. This design passed independent re-review; repository implementation proceeds under the existing user authorization, never live-action authorization.

**Goal:** Complete the approved planner-v6 migration across named canonical domains, with recoverable private progress, qualified historical outcomes, guarded compensation, and readiness last.

**Architecture:** Retain one immutable reviewed plan and one private operational job. Derive checked transition views from its original baseline plus exact owned commits; never replace the reviewed plan with an updated inventory. Publish one canonical domain at a time using the existing transaction mechanism. Historical outcomes remain a private interpretation of preserved source files, not normal acceptance receipts or canonical publication authority.

**Tech stack:** Existing standard-library Python, JSON, directory locks, raw-byte inventories and transactions. No service, dependency, model, semantic index, or new canonical lesson/evidence schema.

**Status:** Independent DESIGN re-review passed after all four required corrections and the explicit user lifecycle decision. No coordinator implementation or test execution is asserted here. Grounded in the source supplied at HEAD `86222c133eace021bfdc3983a07b7e6fa51856a4`. The main authority remains [the U01 plan](2026-12-01-session-learning-user-store.md), especially sections 3, 6, 7 and U01-d/e. This document owns only the coordinator design; do not duplicate the overall plan or modify its accepted evidence. Implementation proceeds in the dependency-ordered reviewed slices below, with parent execution and independent SPEC/QUALITY gates for each.

**Resolved user decision D-HISTORY-ANCHOR:** “Keep the original scope: preserve sources during migration; allow later explicit receipt-backed bookkeeping, without reapplying canonical records.” The earlier index-loss-implies-canonical-replay premise is **withdrawn**. Preserved current normal receipts already make matching canonical application a no-op; incompatible legacy wrappers still refuse before publication. Private history supplies qualified annotations and effective-terminal presentation, not a new publication fence. Complete disappearance can lose annotations/raw-pending suppression without requiring universal detection. Present malformed/stale/referenced-missing history is not silently absence. No new canonical metadata, readiness protocol, global block or producer protocol is authorized. Section 5 states the exact distinction and later-maintenance limits. This correction implements the explicit user decision; it does not reopen the anchor question. Independent re-review passed before implementation.

**Interruption scope:** All forward/resume/rollback guarantees here concern process interruption (fault injection or process kill while kernel/filesystem remain alive), not power, system or storage failure. Existing core file-fsync+rename/journal behavior has no containing-directory fsync guarantee. Private fsyncs do not strengthen canonical durability. Stronger core persistence barriers are deferred new work, not part of this subplan.

**Path notation:** `S/` = `plugins/mullans-productivity/skills/session-learning/scripts/`; `T/` = `tests/session-learning/`. All source references below are repository-relative and refer to the inspected revision, not promised future line numbers.

---

## 1. Existing boundaries and concrete gaps

| Boundary | Implemented behavior / inspected trace | Coordinator work proposed here |
| --- | --- | --- |
| Original approval | `S/session_learning_user_store_import.py:27–44` reads exact file bytes, checks the supplied raw SHA-256, planner version and exact fields. `S/session_learning_user_store_migrate.py:1088–1106,1287–1289` returns validation, explicitly not authorization. | Persist the exact bytes and explicit external review authorization; distinguish that authorization from validation, opaque job/import identities and target payload digests. |
| Full plan | Planner `build_plan():900–1047` inventories legacy projects, destinations, source-root associations, receipts and historical links; `validate_plan():1088–1289` checks classification, original-vs-retained duplicate content, compatibility, graph mapping, receipts and outcomes. | Reuse all these checks against a validated baseline/transition view. Today validation compares **all** destination inventories to the original plan; it cannot apply the second domain after the first changes. |
| Domain publication | Backend `_snapshot():163–195`, `_post_inventory():203–224`, `import_domain():281–338` prevalidate a whole prospective graph, create marker v1, derived files and narrow approved pointers in the same domain transaction. | Keep this path; add a private transition input, deterministic expected poststate and pre-armed transaction identity. Do not create a second canonical writer implementation. |
| Completion/retry | Backend `_marker():47–63` makes the opaque import ID from namespace, exact approved-file digest and named destination. `_revision():66–70` covers whole inventory/context. Retry `:242–280` requires exact expected revision, marker, payloads and current graph. | Recover a lost return from a privately persisted prospective poststate plus exact own marker, never from marker presence alone. Recheck every other domain/source. |
| Fresh source pins | Backend `_source_guards():129–160` and `_fresh():198–200`; planner `_origin_read():367–404`, `_current_link():530–642`, `build_plan():1008–1020`. | Preserve link/raw-source/directory pins through every phase. Replace only comparisons expressly accounted for by owned output transitions; preserve exact own-journal exception, not blanket journal suppression. |
| Projection ownership | Backend `_project_surfaces():73–126` derives approved deterministic `AGENTS.md`/`CLAUDE.md` pointer bytes. Backend `:241,335–336` confines project transactions to project root, local transactions to user store. | Include these out-of-store project bytes, absence preimages and context revisions in progress/compensation. Do not move confinement to project `.session-learning/` alone. |
| Transactions/recovery | `S/session_learning.py:1228–1330` writes journal/backups then files; `recover_transactions():1333–1383` restores journal preimages. `apply_file_transaction():1242` invokes recovery automatically. | Before entering this function, prove zero foreign journals or positively identify an exact pre-armed own transaction. Raw recovery is not a safe coordinator resume policy: it restores without checking for subsequent writers. |
| Readiness | `S/session_learning.py:367–415` recognizes exact ready v1 with bounded read-only checks. `init_user_store():494–531` initializes **known empty** stores only, existing valid ready is a no-op. | Add a separately guarded nonempty migration finalization, not a call to empty initialization after copying records. Never remove preexisting readiness or change ready-v1 protocol for private history. |
| History | Planner recognizes links v2/v3/v4/v5. Engine `:2466–2478` returns matching normal receipt as `changed=False,replayed=True`. Extensions `:902–907,963–975` check current eight-field binding before completion; `:759–761` rejects nonreviewable preparation. | Integrate private qualified display/counts and coordinator no-source-write handling at actual callers. Preserve later explicit valid normal receipt-backed bookkeeping; annotations are not the canonical replay barrier. |

No source inspection here establishes continuous protection against hostile filesystem renames or old binaries. Current planner rejects normalized string destination aliases (`:921–922`) and duplicate project roots (`:351–364`); that is not proof against nested physical destinations, directory replacement, or distinct path/lock aliases. Those remain preflight/test requirements, not reported existing defects.

### Supported historical input remains closed

Keep planner version **6**, completed legacy-local link **2**, legacy-project **3**, current-retained **4**, committed-unfinalized **5**, with the accepted families `legacy-local-incoming-v1`, `legacy-project-retained-v1`, `current-retained-v1`. The coordinator does not extend the recognized creation/provenance-confirmation patch subset. Unsupported intents, evidence patches, pending-without-receipt, unknown/unproven associations and foreign journals remain explicit maintenance blockers. Tagged verified and unverified private holds are not interchangeable. A current-retained association supplies no new migration payload or publication permission.

The producer input proof is `e.canonical_record_sha256` (`S/session_learning.py:1799`), not planner `_hash`: insertion-order JSON, indent 2, default ASCII escaping, trailing newline. Preserve raw file SHA-256 separately. A pending wrapper reason outside the operation/fingerprint inputs is only observed and pinned; do not call it receipt-authenticated original authorship. Option A still trusts selected current source metadata/content; this design adds no tamper-evident session history.

## 2. Versioned coordinator contract

### 2.1 Proposed modules and interface (not existing commands)

Create `S/session_learning_user_store_coordinator.py` for explicit maintenance orchestration and private job IO. Create `S/session_learning_effective_history.py` only for the shared, read-only exact lookup/validation used by extensions and the coordinator. Keep pure plan/graph rules in `S/session_learning_user_store_migrate.py`, domain publication in `S/session_learning_user_store_import.py`. No generalized migration registry or runtime history framework.

Proposed Python interface:

```text
start_job(plan_file, approved_plan_file_sha256, authorization, home_dir)
resume_job(job_id, approved_plan_file_sha256, authorization, home_dir)
inspect_job(job_id, home_dir)             # read-only; no recovery/repair
rollback_job(job_id, approved_plan_file_sha256, authorization, home_dir)
```

A later CLI in the coordinator module exposes `apply`, `resume`, `status`, `rollback`, with explicit `--home`, `--job-id` (except apply), `--approved-plan-file-sha256`, `--authorization-file` for mutating commands and `--plan-file` for apply. This spelling is **proposed**, not currently available. No automatic invocation by installer, engine/hook, `plan` or `validate`. Real help/subprocess tests must precede operational documentation.

The job ID is a deterministic opaque SHA-256 of `["session-learning-coordinator-v1", approved_raw_digest, normalized_explicit_home]` using planner's canonical hash recipe. It is a namespace identity, not consent or receipt proof. Domain import IDs remain the existing backend recipe and markers remain v1 unchanged.

### 2.2 Private locations and permissions

Use `<explicit-home>/.agents/session-learning/migrations-v1/`, outside both `.agents/learning/projects/` (fully inventoried source) and every canonical store/project publication root. Refuse overlap with **any** inventoried source root, canonical destination or projection root; do not add an “ignore migration files” exception to planner source inventories. Existing settings/errors retain their roles; recognize only this exact private maintenance subtree where needed, not arbitrary siblings.

Layout:

```text
migrations-v1/
  jobs/<job-id>/
    approved-plan.json                 # exact retained original file bytes
    authorization.json                 # explicit external assertion, private
    job.json                           # atomic current progress envelope
    domains/<name>/prepared.json        # exact prospective transition/txn ID
    domains/<name>/committed.json       # historical result + exact poststate
    controls/history/activate.intent.json
    controls/history/activate.result.json
    controls/readiness/publish.intent.json
    controls/readiness/publish.result.json
    rollback/intent.json
    rollback/domains/<name>/prepared.json
    rollback/domains/<name>/committed.json
    rollback/controls/readiness/remove.intent.json
    rollback/controls/readiness/remove.result.json
    rollback/controls/history/restore.intent.json
    rollback/controls/history/restore.result.json
    blobs/<raw-sha256>                  # raw preimages, receipts, source wrappers
    history-staged/...                 # complete generation before activation
  history/active.json                  # private generation pointer, optional
  history/generations/<generation>/contexts.json
  history/generations/<generation>/contexts/<context-id>.json
  history/generations/<generation>/entries/<entry-id>.json
```

Directories mode 0700, files 0600 on supported POSIX fixtures. Use exclusive creation for immutable files, reject symlinks/nonregular nodes and unexpected fields, pin stable directory identities; never replace a live locked directory inode. Private job IO flushes/fsyncs new files, renames atomically and fsyncs containing directories before the next recorded boundary; report IO errors. These are ordering checks, not proof of system-failure durability. Core `_atomic_write_bytes` (`S/session_learning.py:1114–1124`) fsyncs the file then renames without directory fsync; core journal creation/removal (`:1258–1329`) similarly does not establish all directory-entry persistence barriers. A private `committed.json` fsync cannot prove canonical directory entries survived power loss. Here “durable,” “persisted” and “committed progress” mean recoverable across process interruption with kernel/filesystem alive. Power/system/storage failure guarantees and broader core barriers are explicitly deferred. Fault/kill tests must not claim to establish them. Native Windows/macOS locking/persistence remain unverified.

### 2.3 Exact envelopes

All new JSON envelopes have closed fields, exact integer versions (not bool), bounded strings/arrays, finite values, unknown-version refusal and explicit absence represented by null rather than omitted keys. Operational envelopes use `schema_version: 1`; the externally supplied authorization uses version 2 below. Reject malformed types before dict access/path conversion. Private payloads and exception paths never appear in default stdout/stderr.

`authorization.json` fields:

```text
schema_version=2, kind="reviewed-multidomain-migration-v2",
approved_plan_file_sha256, job_id, home, original_plan_path,
actions=["apply","resume","rollback"], review_reference,
quiescence_acknowledged=true, retain_exact_copy_for_resume=true
```

Require an explicit nonempty private `review_reference`; supported actions are an explicit nonempty subset, never default all. Authorization asserts external human/controller review; software cannot verify human intent from a digest or arbitrary text. This envelope is **not** generated as consent by successful validation. Approval permits exact retained-copy resume if the original path later disappears/changes; it does not authorize a replacement plan. At start require original file path and exact bytes. On resume, verify retained exact bytes+digest and authorization independently, report original-path drift privately; never read replacement bytes as the new authority. If retained-copy use was not expressly authorized, missing/changed original blocks resume. Do not silently repair authorization or countersign a new plan.

`original_plan_path` is an independently asserted normalized absolute location, validated with the existing nofollow path contract. At preparation it must match the supplied original plan location. Inspection and action revalidation derive the expected original location from the retained validated authorization (and independently supplied external assertion for action authority), never from mutable `job.json`. `job.original_plan_path` must match that assertion before it is used. An exact-byte alternate file is not the original merely because mutable progress points to it; retained-copy permission permits approved absence/drift, not redefining original identity. Version-1 assertions lacking this binding refuse with regenerate/review guidance before private effects; they are not silently upgraded. This corrects the confirmed C1 QUALITY original-location bypass without expanding publication authority.

`job.json` fields:

```text
schema_version, kind="multidomain-job-v1", job_id,
approved_plan_file_sha256, authorization_sha256,
original_plan_path, home, domain_order,
initial_directory_bindings, initial_ready,
phase, sequence, domains, history, readiness, rollback
```

* `domain_order`: all declared destination names, **`user` first, then project names in ascending ASCII order**; record this exact list before any publication, including zero-target domains. No resume reordering or command-selected subset. Zero-target domains are validated and privately marked `verified-no-write`, not given unnecessary canonical import markers.
* `initial_directory_bindings`: private `(absolute path, device, inode)` bindings for existing home/operational/source/checkouts/canonical/lock roots; absent destinations additionally pin the nearest existing parent and exact authorized scaffolding. Compare source checkout and canonical directory separately. Refuse normalized/physical alias, nested canonical stores, a canonical store under another domain's transaction confinement, overlapping projection paths, symlink components, or a domain whose canonical and OS lock identities cannot be uniquely established. Retain project-root ownership because projections live there. No moving a canonical root to acquire a different inode lock.
* `initial_ready`: `{existed, raw_sha256, raw_blob}`; all fields explicit with nulls for absence. Invalid/preexisting pending readiness blocks start. Existing valid ready stays byte-identical throughout.
* `phase`: `prepared | applying | history-durable | finalized | rolling-back | rolled-back | blocked`. These are private observations, never evidence overriding files/markers. `sequence` increases only on durable state replacement; do not use it instead of byte/state validation.
* `domains[name]`: `{state, prepared_sha256, committed_sha256, inverse_prepared_sha256, inverse_committed_sha256}` with state `pending | prepared | committed | verified-no-write | inverse-prepared | compensated`; referenced immutable envelope digests or nulls. Forward and inverse envelopes have separate paths and may never overwrite each other. A job state that disagrees with exact canonical state is a blocker or a specified lost-bookkeeping recovery, never “latest wins.”
* `history`: `{generation, contexts_sha256, state}`; `state=absent | staged | active | retired`; complete bounded maps and private-pointer activation are specified in section 5.
* `readiness`: `{created_by_job, expected_before_sha256, expected_after_sha256, state}`; `state=unchanged | prepared | published | removed`. No ownership inference solely from ready v1's public fixed bytes.
* `rollback`: `{requested, domain_order, intent_sha256, state}`; reverse original order; `state=not-requested | prepared | compensating | history-restored | complete`; forward resume cannot silently resume a job already rolling back. The immutable rollback intent, not this summary flag alone, supplies inverse authorization/guards (section 6).

`domains/<name>/prepared.json` fields:

```text
schema_version, job_id, approved_plan_file_sha256, destination,
import_id, transaction_id, confinement, lock_binding,
baseline_revision, expected_before, expected_after,
changes, owned_directories
```

`expected_before/after` each include complete non-journal inventory (files, directories, absence), complete pinned context surfaces, import-domain revision, directory bindings and exact expected journal state. `changes` enumerate every canonical/derived/marker/projection target as `{relative_to_confinement, before_sha256, before_blob, after_sha256, after_blob}`; null bytes mean approved absence/deletion. Preimages are captured fresh under ownership and compared to the original authorized baseline, not accepted merely because captured. This includes unchanged duplicates as guards, but not writes. `transaction_id` is a pre-armed opaque UUID naming exactly one core journal directory. Immutable `committed.json` additionally contains `{schema_version, job_id, destination, prepared_sha256, import_id, domain_revision, poststate_sha256}`; it proves only the recorded domain transition, not whole-job success.

No private partition, origin root, draft, wrapper, prose, historical mapping or private blob digest is added to canonical records/project markers. Canonical completion remains the existing namespace/import ID/approved-file digest/sorted target digests only. Private linkage to that marker stays private.

## 3. Immutable plan and validated transition views

### 3.1 Required refactor seam

Do **not** call `validate_plan(updated_plan)` where destination guards are replaced with today's inventories. Do not remove completed targets, drop historical links, update expected review guards or exempt all source checks.

Split existing `validate_plan` internally into:

1. Closed-schema/request validation, independently of filesystem mutation/recovery.
2. Fresh snapshot acquisition, with descriptor/nofollow source bindings as today.
3. Comparison of fresh snapshot to an **explicit expected transition**.
4. Original review/mapping/publication/compatibility/receipt/complete-graph validation against the **original baseline**, with planned writes applied exactly once.

Keep public planner-v6 `validate_plan(plan, home_dir=...)` equivalent to the identity transition, so existing read-only CLI behavior remains unchanged. Add an internal `validate_transition(original_plan, original_bytes_sha256, transition, fresh_snapshot)` returning a validated object; only that object may enter the backend's new private coordinator path. No public arbitrary-snapshot override or `skip_source_guards` flag.

An acceptable transition is a prefix of the fixed domain order, with at most one current exact owned transaction, plus documented finalization/compensation phases. For each domain, choose exactly one: original pinned baseline; its deterministic owned poststate backed by original target mappings and own marker; or its guarded compensated baseline. Derived indexes/catalog/pointers are computed from original approved payloads and baseline retained records, not reverse-inferred from arbitrary current records. Validate every target/disposition and original source-vs-retained duplicate decision against baseline retained records even after commit (otherwise imported IDs become accidental collisions/duplicates).

The implementation may expose an in-memory baseline read view backed by the private raw preimages. It must not write a temporary changed plan or temporarily restore on-disk destinations to satisfy existing validators. A supplied empty view is explicit, not permission to fall back to live disk. All validator branches, including inactive records and project projections, consume the same selected view.

### 3.2 What may change during the job; later maintenance is separate

Allowed job deltas are exact owned canonical writes, derived files, marker bytes, approved standard project-pointer append, exact created parents, and separately authorized readiness finalization. During migration, source legacy projects inventory, operational drafts/configuration/owners/activity, original receipts/wrappers and historical association pins remain unchanged. Staged job/history files outside that tree cannot invalidate its inventory. This is not a forever-immutability policy: later explicit normal receipt-backed bookkeeping may legitimately update a pending draft and activity; a deliberately authored revision may follow normal review gates. Neither is an authorized transition of this original migration job. Such drift prevents exact job retry/rollback and requires explicit maintenance/review, not fabricated original bytes or a relaxed transition view.

A current retained canonical source may also be a destination for **different-ID additions**. Permit only the enumerated additions/derived/context changes, while requiring all pinned source receipts/results/reference-only evidence/root identities to remain exactly original. Do not compare a historical patch's preimage to today's lesson or treat historical endpoint SHA as authority to restore its old content. Later valid endpoint edits may be recognized by a freshly generated reviewed plan, but **not** by an existing partially progressed job.

On every initial/locked/in-transaction/retry/resume validation, independently validate:

* Original plan bytes/digest and authorization/action binding.
* All legacy source bytes/inventory; source-project root mappings and both directory identities.
* Every pinned original receipt, wrapper, draft raw SHA and producer input proof; all result and reference-only bindings, even if current lessons no longer mention them.
* All destination inventories/contexts against their exact expected transition state, including other domains and zero-target domains.
* Every canonical source-only domain's journals, even when it is not a declared destination.
* Full prospective/current canonical graph and installed-version compatibility, plus exact publication/pointer authorization.

The existing own-journal exception is restricted to the current pre-armed transaction **in the same locked domain**, its exact journal/backup set and expected write set. Do not subtract aggregate blocker strings globally before knowing their domain/provenance. Preserve unrelated pending destination and source-only journal blockers. The D2a4 combined multi-current-domain case is mandatory, not satisfied by independent single-domain tests.

## 4. Progress, resume, recovery and readiness

### 4.1 Ownership and quiescence

Require explicit stop/quiescence of old **and new** writers for the migration window, including draft/activity writers whose files are inventory-pinned. An acknowledgment is operational authorization, not a technical fence. OS locks serialize cooperating new writers within their actual domains; no existing marker or job lock stops old binaries. Refuse observed drift. Do not introduce a global scan or global writer lock into hooks.

Use a stable private migration directory lock to serialize coordinators for the selected home. Acquire any necessary operational acceptance ownership before canonical ownership; do not acquire acceptance/configuration ownership while canonical ownership is held (main plan section 3). Work on one canonical domain at a time; release it before progress for the next domain. Private job IO may occur under canonical ownership because it does not acquire reverse runtime locks. Retain stable directory descriptors; compare device/inode/path bindings on lock acquisition, before transaction entry, during validator and on resume. These checks detect observed replacements; they are not a hostile rename-proof filesystem sandbox. If stronger protection requires changing all core path IO to descriptor-relative operations, stop for a separate implementation design rather than claiming the existing path-based core provides it.

### 4.2 Forward algorithm

```text
validate request/authorization/exact original bytes (no writes/recovery)
validate identity-transition whole plan and physical ownership topology
create private job + exact retained bytes/preimages, durably
for domain in fixed order:
    validate complete expected transition and all original source pins
    acquire selected canonical ownership; repeat complete checks
    derive exact changes, graph, standard-pointer post-context and own marker
    persist+fsync prepared envelope, all preimages and pre-armed transaction ID
    enter narrow backend with validated transition and this transaction identity
    validate again inside transaction (own journal exception only)
    after core cleanup, read exact poststate/marker/graph under ownership
    persist+fsync committed envelope before considering domain complete
stage, validate and activate complete bounded private qualified history
revalidate all destinations, sources and history after the final domain
publish readiness last if absent at start; otherwise prove existing bytes unchanged
persist finalized; only then report whole job complete
```

A zero-target domain still passes graph/layout/context checks and remains pinned; no marker is invented just to count it. Held-only migrations can finalize only after explicit complete hold review plus private historical state durability; no canonical output is inferred from “held.” Failed preflight produces no job success/readiness. Once a private job exists, refusal preserves it for inspection, not automatic cleanup.

Extend the core with an **internal optional preselected transaction ID** (default current random UUID for normal callers), validated strictly and exclusive-created; backend/coordinator persist it before core entry. Keep normal transaction schema/recovery semantics unchanged. This makes orphan journal ownership checkable without guessing which random journal belongs to the job. No receipt or marker permits recovery before request validation.

### 4.3 Resume decision table

Resume always starts from exact retained original authority and a fresh whole transition check, not the job phase alone.

| Durable evidence observed | Permitted behavior |
| --- | --- |
| Prepared state, no own journal, full exact beforestate, no own marker | Retry that domain after all guards; do not skip it. |
| Exact own marker, full exact afterstate/context, no journal; committed envelope absent | Lost return/bookkeeping gap: reconstruct deterministic expected revision from prepared afterstate, validate marker+all sources+other domains+graph, then durably record committed without rewriting canonical files. |
| Committed envelope and exact afterstate | Verified no-op; reuse exact-poststate backend validation through transition-aware path. Never supply a newly sampled arbitrary revision as retry authority. |
| Marker but changed/missing target, changed context, extra file/receipt/marker/directory or changed source | Block; marker is historical completion, not current postimage authorization. |
| Own pre-armed journal survives | Before any core recovery, verify exact journal directory/entries/backup hashes/confinement and whole inventory/context against only the prepared transaction's possible per-file before/after states. No other outputs or new references/writes. Under ownership, perform guarded rollback to exact prepared beforestate, revalidate complete state, then retry; do not call generic recovery on an unvalidated journal. |
| Foreign journal, extra journal, missing/malformed prepared file or mismatched transaction contents | Explicit maintenance blocker; no adopt/rebuild/automatic cleanup. |
| Crash after all domains, before history activation | Verify every poststate, finish only staged private history; no canonical replay. |
| Crash during private history activation or after readiness before final job bookkeeping | Compare exact private control intent/preimages and desired bytes (sections 5.4/6), revalidate all dependencies, finish only owned bookkeeping; no source finalization. |
| Rollback already requested | Continue compensation only; never infer forward authorization from partial committed markers. |

Core journals can exist in source-only canonical domains: they remain blockers, never owned merely because another domain commits. For mixed states, validate **all** file entries first before restoring any. A crash before complete journal creation is recoverable only if the pre-armed directory contains the exact permitted prefix of planned backups and no canonical file was changed; otherwise block. Do not let core's current “missing journal => delete directory” branch guess on coordinator behalf.

### 4.4 Readiness last and already-ready installations

For initially unready nonempty migration, do not use `_preflight_empty_user_store`/`init_user_store`. Proposed `finalize_migration_readiness(validated_job)` reuses the exact `USER_STORE_READY` bytes and chosen existing lock domain. It requires all declared domains complete/verified, durable valid qualified history and activation, all source/destination transition guards, no pending journal/initialization, and preserved directory identity. Durably record the ownership intent/preimage before publishing. Publishing the same public bytes is not proof of ownership; a concurrent/preexisting ready marker must not be claimed as job-created.

For an initially valid already-ready user store, retain ready v1 bytes; do not remove it temporarily, invoke empty initialization, or claim that local retrieval is hidden until the job ends. Per-domain outputs can be visible between transactions. Quiescence and migration errors are honest operational boundaries, not multi-directory isolation. Finalization is a private job/history boundary, not a second readiness publication. No canonical marker/producer protocol changes are added to detect later private annotation loss.

Neither ready v1 nor import marker v1 alone proves job completion. Hooks continue existing bounded canonical catalog behavior; no history lookup, source scan, initialization/recovery or canonical writer lock is added to ordinary general retrieval.

## 5. Private effective-terminal history and actual callers

### 5.1 Meaning and qualified payload

The index records **historical effective terminality**, not a fabricated `draft.disposition="accepted"`. During migration preserve the original JSON object/raw bytes. For committed-unfinalized source drafts display `historical-committed-unfinalized` with `effective_terminal=true`, not a new normal acceptance result. Outcomes `held`, `mapped`, `split`, `retained-user`, `retained-project`, `held-private` retain the original version/family/verification tag. An unverified held project association stays explicitly unverified and never gains canonical endpoints by inference. Later explicit valid normal maintenance may finalize actual draft bookkeeping (section 5.4); the migration must not invoke it or use it to modify its sources.

Proposed closed entry fields:

```text
schema_version, kind="qualified-effective-terminal-v1",
job_id, approved_plan_file_sha256, generation,
context={partition, origin_root, origin_directory_bindings},
draft={id, relative_path, raw_sha256, blob_sha256},
handoff={relative_path, raw_sha256, blob_sha256} | null,
qualified_receipt_identity, receipt_binding | null,
link_schema_version, family, association, verification,
producer_input={draft_sha256, operation_id, manifest_fingerprint} | null,
source_result_bindings, source_reference_bindings,
reviewed_outcomes, target_domain_import_ids,
historical_status, effective_terminal=true
```

Use the exact validated planner link as provenance; payload values come from original approved link/review data, never ordinary `read_receipt` against today's routed store. Receipt identity explicitly distinguishes partition-qualified legacy identity from `canonical_domain`-qualified current identity; partition alone or operation alone is insufficient. Store draft raw SHA and producer pre-review input hash independently. For unverified terminal holds, null unproven fields remain null. Never manufacture producer proof from an accepted draft by reversing metadata.

Normal listing can show a private projection `{record: original, effective_history: ...}`; do not mutate `record` to trick normal validators or callers. Canonical records, project instructions/catalog/index/import markers contain none of these private fields. Current endpoint hashes are observed migration pins, not guarantees that canonical endpoints never change after finalized cutover. Ordinary history lookup checks preserved draft/wrapper/source receipt identity; it does not continually require old canonical endpoint bytes to survive or become a dependency of canonical retrieval. Explicit coordinator resume/rollback, unlike ordinary historical display, requires exact whole expected poststate.

### 5.2 Simple bounded complete private maps, not a history scan

`lookup_effective_history(home, context, draft_id=None, operation_id=None)` is read-only. Keys use explicit current context plus exact draft/operation; never search legacy partitions, infer roots from hashes, follow another domain's receipt, mine sessions, rebuild or recover. Origin association must equal the supplied context. Unrelated/relocated contexts do not inherit entries by ID collision. Context identity is the complete `{partition, origin_root}` pair, with `context_id=m._hash([partition, origin_root])`; verify the full pair as well as its key and the applicable directory bindings. Unknown-origin held entries retain `origin_root=null` and are available only through explicit private inspection of that exact partition, not ordinary invoking-root inference.

Use three immutable JSON levels and a private optional pointer, all strict closed schemas/version 1:

* `history/active.json`: `{schema_version, generation, contexts_sha256}`; **4096 bytes** maximum. It references a generation, not canonical authority. `generation=m._hash(["effective-history-generation-v1", job_id, predecessor_pointer_sha256])`, where predecessor is null if absent. No mutable in-place generation updates.
* `history/generations/<generation>/contexts.json`: `{schema_version, generation, complete:true, contexts}`; **1,048,576 bytes**, **1024 contexts** maximum. `contexts` maps exact context IDs to `{identity:{partition,origin_root}, index_sha256}`. Its filename is fixed; verify its entire raw-file SHA against active pointer, exact types/keys, all context IDs/identities and `complete` before using a missing key as absence.
* `.../contexts/<context-id>.json`: `{schema_version, generation, context_id, identity, complete:true, entries, by_draft, by_operation}`; **4,194,304 bytes**, **4096 entries**, **4096 keys per lookup map** maximum. `entries[entry_id]={entry_sha256}`; `by_draft[draft_id]` and `by_operation[operation_id]` reference exact entry IDs. Validate the entire file hash from manifest, identity, all map shapes, reference closure and uniqueness before lookup. Both maps are complete for this context/generation; absent key in this validated complete index means no annotation for that key. Conflicting mappings or ambiguous same-context operation identities refuse generation construction, not first-match selection. `entry_id=m._hash([context_id,draft_id,operation_id])` with explicit null only where the accepted historical contract lacks a proven operation.
* `.../entries/<entry-id>.json`: the section 5.1 closed payload, **1,048,576 bytes** maximum; verify whole-file raw SHA from `entries` and requested context/draft/op identity. No missing-file-as-negative-cache behavior.

Enforce byte caps by bounded read of cap+1 before parsing; reject duplicate JSON keys, bool-as-integer versions, nonfinite values, extra fields, malformed IDs and count caps before lookup. No truncation, pagination masquerading as completeness, per-partition scan, radix/Merkle framework or global source fallback. Cap excess is an explicit maintenance refusal; future cap/schema changes require review, not an automatic alternate format. One exact lookup reads at most pointer, complete bounded manifest, one complete bounded context index and one entry, plus only that entry's bounded original draft/wrapper/receipt. Reuse existing source caps, including draft `MAX_DRAFT_BYTES` and 1 MiB origin-read caps; do not load all other entries. This fixed upper bound is O(1) with respect to total legacy source history; it deliberately does bounded whole-map validation rather than claiming unlimited-size constant-time indexing. Explicit project listing may reuse validated bounded maps in memory within that call; no hook cache/rebuild framework.

Return distinct results: `annotations-unavailable` if the optional active pointer is wholly absent; `absent-in-complete-map` for a missing context/key only after validating the complete referenced maps; `present` for a validated matching entry; `invalid-present-history` for malformed/stale present data or any missing referenced file. Missing referenced generations/indexes/entries is an error, never `annotations-unavailable`. A missing expected generation also blocks coordinator resume/finalization even if active pointer disappeared. Complete disappearance of all annotation expectation/data outside a running job need not be universally detectable (section 5.4).

On positive match, verify selected source draft/wrapper/receipt raw identity and directory pins; allow only the explicitly recognizable later receipt-backed bookkeeping transition in section 5.4. Any other present stale/malformed association is reported for that affected operation and must not silently fall through as absence/current publication. Ordinary general retrieval/hooks read **none** of these files. Ordinary no-history operations retain normal protocols when annotations are unavailable or their key is absent in validated complete maps. These private hashes check current generation consistency and reviewed maintenance bindings, not original-history authentication.

### 5.3 Actual integration map

There is no separate installed prepare/commit CLI: the normal command is `accept-draft`, dispatching to preparation plus completion. `S/session_learning_extensions.py:1218–1251` is its dispatch path. “History” below means private draft/acceptance history, not raw-session mining in `S/session_learning_history.py`; do not redirect that unrelated evidence-mining module.

| Actual caller / current behavior | Required proposed change |
| --- | --- |
| `drafts():573–591` structurally validates all drafts and for accepted drafts computes today's receipt path at `:585–587` (this call alone does not read/verify a receipt). | Resolve exact qualified history first. Preserve original record and attach effective outcome separately. Recognized historical association must not be represented as normal current acceptance; bad required index/link produces an issue, not a fabricated empty backlog. |
| `read_draft():613–626` restricts to one ID and returns producer-hash guard. | Exact draft lookup only; return original record/hash plus explicit history projection or affected-operation maintenance error. No backlog/global scan. |
| `pending():629–645`, `draft_overview():594–610`, `activity():1160–1171` count/filter by on-disk disposition. | Share an `is_effectively_reviewable` predicate backed by qualified projection, not rewrite raw pending to accepted. Exclude committed-unfinalized historical entries from actionable/recovery counts; preserve historical status and issue counts. Overview's existing project-local handoff loop may remain, with an exact lookup per encountered op. |
| `save_draft():657–704` dedupes through `drafts` then scans handoffs before revising old pending. | Surface qualified historical duplicate status without rewriting source during migration. Preserve existing normal revision/dedupe/prepared-handoff gates; do not impose permanent no-reopening policy. Present stale annotation needs explicit reviewed maintenance, not invisible absence. New events/IDs remain ordinary. |
| `review_draft():711–748` allows REVIEWABLE and accepted branch confirms a normal receipt. | Coordinator must never invoke it to finalize migrated sources. Later explicit normal receipt-backed completion may invoke it and emit actual bookkeeping/activity. Preserve normal receipt/operation/result-ID checks. Qualified historical data itself cannot satisfy accepted-receipt requirements. Deliberate new revision remains distinct from automatic replay. |
| `accept_draft():751–782` reads pending, constructs current binding/wrapper, persists it, calls `complete_acceptance`. | Integrate qualified status before writing a handoff so matched historical work is not automatically offered as fresh pending publication. Raw nonreviewable rejection `:759–761` remains. Do not reinterpret or re-sign a five-field legacy wrapper as current. Normal no-history input retains existing preparation, and later explicit valid current receipt-backed completion remains available through completion/recovery. |
| `complete_acceptance():902–917` validates modern guard/binding before acceptance ownership; `_complete_acceptance():938–960` calls `e.apply_manifest`, then writes accepted draft. | Keep current eight-field protocol/binding validation and handoff equality mandatory before normal completion; legacy refusal is not replaced by private history. Read-only history projection may accompany a valid call; invalid present annotation is not absence. For later **explicit** valid current completion, retain matching normal receipt replay/no-op followed by normal bookkeeping. Do not add an index-presence gate that forbids that user-selected workflow. Coordinator never calls this source-writing path. |
| `recover_acceptance():963–978` loops `accept.*.json`, validates current binding, skips raw accepted, completes raw pending. | Expose qualified historical status without widening legacy recovery; preserve current-binding checks. A later explicit current receipt-backed recovery may update raw pending metadata/activity and report that bookkeeping separately from canonical `changed=False,replayed=True`. Missing optional annotation does not by itself block valid normal recovery. Present invalid data defers the affected association instead of masquerading as absent. Existing local maintenance loop is not license for global source/history scans. |
| `cancel_acceptance():920–935` might unlink a prepared wrapper after current receipt check. | Historical effective terminality refuses cancellation/unlink. Keep wrapper/source bytes. Exact history lookup before current-domain receipt lookup. |
| `receipt_path/read_receipt():985–1003`, engine `apply_manifest():2420–2478` | Preserve normal receipt schema/domain/FP checks and original receipts; never copy a legacy receipt into another domain or treat private entry as receipt. Engine matching receipt already returns without canonical payload reapplication. Direct deliberately authored `apply-manifest` remains normal explicit authoring, not automatic history replay. Generic recovery before receipt lookup is a separate journal-state condition (section 5.4). |

Refactor presentation callers to consume a small internal validated draft-view object, not hidden fields fed to producer hashing. Read/list/status and migration must remain source-writing-free. Tests for later explicit normal maintenance must instead permit actual receipt-backed bookkeeping/activity and assert no canonical payload reapplication. Do not demand that legitimate completion never calls `apply_manifest`: a matching receipt makes that call a no-op. Characterize each boundary rather than inventing a missing-index vulnerability.

### 5.4 Resolved lifecycle: annotations versus later explicit bookkeeping

**Authoritative user choice:** “Keep the original scope: preserve sources during migration; allow later explicit receipt-backed bookkeeping, without reapplying canonical records.” D-HISTORY-ANCHOR is resolved by this scope boundary, not new canonical metadata, global blocking or new normal producer protocols. The prior claim that loss of private index alone exposes canonical replay is withdrawn.

Existing protection is concrete: engine `S/session_learning.py:2466–2478` checks the matching retained normal receipt and returns `changed=False,replayed=True` without reapplying its payload. Current extensions `:902–907,963–975` require current eight-field prepared binding; a five-field legacy wrapper does not become current simply because private history is absent. Raw accepted/nonreviewable preparation refuses at `:759–761`. Raw pending counts at `:594–645` are presentation, not canonical publication. `_complete_acceptance():938–960` can legitimately call `review_draft():711–748` and activity after the canonical no-op: later **explicit normal maintenance**, not initial migration, is allowed to perform that bookkeeping. Do not re-sign old wrappers or synthesize normal receipts for held/remapped/split outcomes.

Separate caveat: engine `:2448–2449` invokes generic canonical journal recovery **before** matching receipt lookup. That may restore canonical files when an additional pending journal exists; it is not an index-loss-only counterexample. Coordinator quiescence and foreign/source-only journal refusals remain mandatory. Preserve ordinary explicit recovery's existing behavior; tests state whether a journal is present and do not claim arbitrary recovery is side-effect-free merely because a receipt exists.

Private `active.json` is only an annotation pointer. Complete disappearance of it and its expectation outside an active job may yield `annotations-unavailable`, raw-pending presentation, and later explicit valid receipt-backed bookkeeping. It must not be described as canonical publication or universally detectable corruption. If a present pointer references a missing manifest/index/entry, or a present association is malformed/stale, return an affected-operation error, not absence. Normal protocols remain protection when annotations are unavailable; no global acceptance fence or hook read is added. Coordinator resume/finalization knows its own expected private files and still refuses their loss rather than assuming completion.

Generation lifecycle: build a complete immutable generation under the job's staging area, enforce all caps/closure/identity hashes, then copy exact bytes to the private generation paths and validate them before pointer replacement. Record `controls/history/activate.intent.json` using the control envelope in section 6.2, pinning any preexisting active pointer raw bytes+generation. Under private coordinator ownership, compare exact expected prebytes, replace with exact desired pointer, read it back, then write `activate.result.json`. No source files change. An already-active generation is preserved; merging/replacing annotations is reviewed explicit maintenance that builds a complete successor generation with an exact predecessor pointer preimage. Reject stale predecessor/ambiguous keys/cap excess; no in-place edits, automatic rebuild or truncation. This is consistency of the current reviewed generation, not authentication of original history.

Later bookkeeping and stale-entry rules:

1. If the current draft raw SHA still equals the indexed original, annotation is unchanged. Receipt/wrapper/domain identity must match the indexed association.
2. A present committed-unfinalized **current** association may recognize a later normal bookkeeping-only transition as `bookkept-current-receipt-v1`: validate the retained original raw blob and its already-established producer-input proof; validate the unchanged current eight-field wrapper and same-domain normal receipt/operation/FP/result IDs; validate the current draft's accepted schema. All draft fields except `disposition`, `review_reason`, `accepted`, `updated_at` must equal the actual retained original object. Require `disposition=accepted`, `review_reason` equal the actual prepared reason, `accepted` equal the normal receipt's authority/operation/result IDs, and valid updated timestamp. Report original historical status and current bookkeeping separately. Do **not** manufacture a pending preimage by resetting current accepted metadata, rehash a reconstructed draft as proof, or rewrite the immutable annotation generation. Observed prepared reason retains its original limited assurance.
3. Any other source-byte change makes a present association stale: affected annotation/operation returns explicit maintenance error, not silent absence. A deliberately authored new revision is not automatic replay and is not banned forever. If an annotation now conflicts with an intentional revision, explicit reviewed maintenance may retire/replace that annotation in a complete successor generation while retaining its original private provenance. Ordinary protocol/review gates still govern the new revision.
4. Recognition of later bookkeeping for **display** never extends the original migration's transition authority. Exact coordinator resume/retry/rollback still compares its original source inventory/raw pins; after such bookkeeping/activity changes it refuses for reconciliation. It may not restore original pending bytes or fabricate historical preimages to regain a matching migration state.

Rollback restores only its owned private pointer to exact predecessor bytes (or removes it if originally absent), using section 6 intent/result guards. Immutable generations and original private blobs are retained for audit. Losing/retiring annotations does not unlock legacy publication or require a new replay-prevention fence: normal receipt/protocol protections remain. Existing-ready and originally-unready readiness use unchanged v1 behavior; history activation is not canonical readiness metadata.

## 6. Strict compensating rollback

Rollback is explicit and separately action-authorized. Validate the entire expected forward state and reference closure **before the first inverse write**; otherwise refuse without canonical mutation. Require quiescence again. A changed destination, context, source binding, receipt/import marker, extra record/derived edit, new reference or unknown directory/journal is reconciliation work, not permission to restore a snapshot.

Compensate in reverse fixed domain order, one ownership domain at a time, persisting **separate inverse** prepared/committed progress as specified below. Restore only enumerated owned writes to their exact private raw preimages; delete only outputs originally absent and created by this job. Never remove retained/duplicate records, preexisting normal receipts, existing ready data or other writers' markers. Validate the prospective inverse graph before transaction entry and resulting graph afterward. Domain whole-state equality prevents erasing unrelated edits; explicit closure checking additionally documents that surviving records cannot reference deleted imported outputs. Derived files and narrow project pointer appends are restored only when their whole current bytes equal the recorded job postbytes, preserving original prefixes exactly.

For job-created readiness, record/guard an owned removal **before** compensating canonical data so local routing cannot remain ready against rolled-back state. This removes availability, not source data; it is not automatic legacy reactivation. Remove only when exact current marker and recorded ownership prove job creation and all rollback preflight guards passed. A matching fixed ready payload without ownership is insufficient. Never remove preexisting ready; an already-ready store remains ready and its existing general data remains intact. Reject rollback after any new writes rather than pausing/removing that existing readiness. Private history is annotation, not an additional canonical replay fence.

Compensation crash resumes against the exact inverse transition prefix; no whole-directory replacement, inode swap, blind snapshot restoration or automatic source cleanup. Remove only empty created scaffolding; retained private history/preimages are not a cleanup target. After new post-cutover edits, downgrade/export/reconciliation is a different authorized operation.

### 6.1 Exact inverse progress and identity

All following paths are relative to `jobs/<job-id>/`; version fields are exact integer 1, digests are full lowercase SHA-256, nulls are explicit. Create immutable envelopes exclusively with private process-interruption ordering. Do not reuse `domains/<name>/prepared.json` or `committed.json` for inverse state.

`rollback/intent.json` has exactly:

```text
schema_version, kind="compensating-rollback-v1", job_id,
approved_plan_file_sha256, authorization_sha256, operation_id,
forward_job_snapshot_sha256, expected_forward_state_sha256,
domain_order, readiness_publish_result_sha256,
history_activate_result_sha256
```

Set `operation_id=m._hash(["coordinator-rollback-v1",job_id,expected_forward_state_sha256])`. The forward snapshot is the actual retained `job.json` bytes captured before changing its phase; store at `blobs/<forward_job_snapshot_sha256>` and validate it and every referenced forward envelope. `domain_order` is exactly the reverse original order filtered to domains that actually committed writes. Pending/unwritten/verified-no-write domains remain pinned and are not inverse targets. Store the complete transition snapshot at `blobs/<expected_forward_state_sha256>`; its exact shape is `{schema_version, source_inventory, historical_bindings, domains, directory_bindings, history_pointer, readiness, forward_prefix, inverse_prefix, controls}`. `domains` contains every name's full inventory/context/import revision; `historical_bindings` retains all original association pins, and `controls` contains only exact specified control progress. Pointer/readiness values include raw hashes/absence and proven ownership. Snapshots are private validated data, not filesystem restore authority. Missing evidence prevents rollback intent creation, not inferred ownership. Rollback may start from an exactly verified forward prefix, not only a fully finalized job; the intent freezes that prefix. For missing forward bookkeeping, first establish completion under section 4.3 or refuse. A null history/readiness result means no such forward mutation occurred and its inverse control is omitted; it never licenses removal of someone else's pointer/ready marker.

`rollback/domains/<name>/prepared.json` has exactly:

```text
schema_version, kind="inverse-domain-prepared-v1", job_id,
rollback_intent_sha256, approved_plan_file_sha256, destination,
operation_id, transaction_id, forward_prepared_sha256,
forward_committed_sha256, confinement, lock_binding,
expected_before, expected_after, changes, owned_directories
```

Set inverse `operation_id=m._hash(["inverse-domain-v1",rollback_operation_id,destination,forward_committed_sha256])`; pre-arm a distinct strict core transaction UUID in `transaction_id` before core entry. Neither identity is a normal canonical receipt or new canonical marker. `expected_before/after` have the same complete inventory/context/directory/journal shape as forward preparation, incorporating the current inverse prefix and any prior owned-ready removal. `changes` has the same exact target/raw-blob schema as forward preparation with authorized owned pre/postbytes reversed, never freshly sampled restore bytes. Domain afterstate is its original baseline except separately recorded control changes, not an unconditional copy of an old whole store. All other domains/sources/history/control state remain independently pinned. Validate every inverse target, owned marker removal and full inverse graph before any write. A zero-byte diff is not ownership evidence.

`rollback/domains/<name>/committed.json` has exactly:

```text
schema_version, kind="inverse-domain-committed-v1", job_id,
rollback_intent_sha256, destination, operation_id,
inverse_prepared_sha256, domain_revision, poststate_sha256
```

Read and validate exact inverse afterstate under canonical ownership before writing it. Then update `job.domains[name]` inverse digest fields/state; retain all forward receipts/envelopes. Crash after canonical inverse commit/journal cleanup but before this file or `job.json`: revalidate all sources/other-domain inverse-prefix states, exact inverse afterstate/context and original inverse prepared/forward bindings; write only the missing inverse receipt/summary. Never infer inverse success from absence of import marker alone. Exact beforestate with no own journal permits retry; exact validated own inverse journal permits section 4.3 guarded mixed-state recovery to the inverse **beforestate**, then retry. Unknown/mixed-without-journal/foreign journal or new writer blocks without recovery. This is the same process-interruption model, not a power-loss guarantee.

### 6.2 Exact control intent/result records and ordering

Control targets are limited to the private `history/active.json` pointer and the user store's existing `ready.json`; control records live **only** in the private job. Forward paths are `controls/history/activate.intent.json`, `.result.json`, and `controls/readiness/publish.intent.json`, `.result.json`. Inverse paths are `rollback/controls/readiness/remove.intent.json`, `.result.json`, and `rollback/controls/history/restore.intent.json`, `.result.json`. A literal `.result.json` here replaces the corresponding `.intent.json` suffix, not a new directory. No wildcard path or general delete capability.

Each intent has exactly:

```text
schema_version, kind="coordinator-control-intent-v1", job_id,
approved_plan_file_sha256, authorization_sha256,
direction, action, operation_id, rollback_intent_sha256,
forward_control_result_sha256, target, ownership,
expected_before_sha256, before_blob, expected_after_sha256,
after_blob, expected_transition_sha256, directory_bindings
```

`direction=forward|inverse`; supported pairs are `forward/activate-history`, `forward/publish-ready`, `inverse/remove-owned-ready`, `inverse/restore-history-pointer`. `target=private-history-active|user-ready` maps to the two fixed locations, not a user-provided path. `ownership=created-by-job|replaced-by-job` for forward intents; inverse ownership must equal the validated forward ownership. No intent is emitted to publish/remove preexisting ready; that case is recorded unchanged in job state. For inverse, require nonnull `rollback_intent_sha256` and the exact forward result digest; forward uses null for both. `operation_id=m._hash(["coordinator-control-v1",job_id,direction,action,expected_transition_sha256])`. Before/after hashes and blobs are raw-byte bindings, with both null for approved absence; absence-after is permitted only for job-created ready removal or restoration of originally absent private pointer. A history restore of a preexisting pointer uses its exact retained beforeblob. Store the complete section 6.1-shaped pretransition at `blobs/<expected_transition_sha256>`; derive its allowed aftertransition only by replacing this fixed target with the intent's exact afterbytes/absence and recording the specified control-prefix step. Store result `observed_transition_sha256` snapshots in the same blob namespace and validate that equality, not a fresh sampled arbitrary state. Exclude this operation's private progress files from its own snapshot to avoid self-reference; immutable intent/result writes are enumerated operational progress, never exemptions for source-tree drift.

Each corresponding result has exactly:

```text
schema_version, kind="coordinator-control-result-v1", job_id,
operation_id, intent_sha256, observed_after_sha256,
observed_transition_sha256
```

Protocol: validate complete transition+ownership, persist intent/preimages, acquire/check the actual private-pointer or canonical-user ownership as appropriate, recheck exact target/directory/whole-transition prestate, perform only specified replace/unlink, read back exact afterstate, persist result, then update job summary. Canonical ready operations remain under user canonical ownership with unchanged ready-v1 bytes and no broad core durability changes. Private pointer operations are under stable private coordinator ownership. Never delete generation files during pointer restore. Under quiescence, the saved exclusive forward publish intent+absent preimage, same target/inode bindings and exact afterbytes can establish a lost forward-result gap; if another creator/initializer cannot be excluded or guards drift, refuse rather than claim its ready marker.

Forward order is domains, private history activation, job-created ready publication (if needed), final job bookkeeping. Inverse order is whole-rollback preflight/intent, owned ready removal (if any), reverse-domain compensation, private history pointer restore (only if this job activated it), final rollback summary. For an already-ready store there is no readiness removal/publication control; for a forward prefix before history activation there is no inverse history mutation. Private pointer restoration does not alter normal receipt/protocol guards.

For process interruption between any control mutation and result/job bookkeeping: exact afterbytes **plus** valid saved intent/ownership and exact whole expected aftertransition permit bookkeeping-only completion; exact beforebytes permit retry; any other state refuses. For absent-after inverse removal, the intent, validated forward ownership/result and complete guarded aftertransition are required—absence alone is insufficient. Crash after inverse canonical commit and before inverse bookkeeping uses section 6.1, not this control rule. Crash before a complete intent means no destructive action is authorized; refuse unexplained afterstate. Persisted intent/result digests, not guesses from current file existence, determine the resumable inverse prefix.

## 7. Failure matrix (required synthetic checks)

Each negative case asserts the intended boundary and complete relevant file bytes/inventory before/after, not merely any exception. Recompute fixture fingerprints when testing deeper semantics; retain separate digest mismatch tests. All positive history fixtures originate in actual supported producers (including real committed-before-finalization interruption), not synthesized accepted metadata. Interruption means process fault/kill with kernel/filesystem alive; no row or fsync spy establishes power/system/storage-failure durability. Existing safe behavior is characterization, not a demanded vulnerability RED.

| Case | Expected outcome / boundary |
| --- | --- |
| Wrong/missing digest, malformed plan/auth, bool-as-version, unknown fields/actions, unauthorized rollback | Refuse before recovery, locks/scaffolding/canonical writes; sanitized error, nonzero CLI. |
| Same JSON semantics but changed approved raw bytes | Refuse start; retained-copy resume only with original exact-copy authorization, never approval of changed bytes. |
| Missing/changed original path after private job creation | Authorized retained exact copy can resume; bad/missing retained copy/auth cannot. |
| Two or three domains, mixed general/project/hold, split/remapped IDs | Same reviewed original file used throughout; exact closure, no canonical private metadata, all source bytes unchanged. |
| Zero-target/user-absent and held-only cases | No needless domain marker; still validate every declared destination, holds and history; readiness only at final gate. |
| Initial unready nonempty, existing-ready populated user, invalid ready, pending empty-init marker | First two use explicit appropriate flow; preserve existing ready/general data. Invalid/pending requires maintenance, not initializer repair. |
| First project pointer absent/plain/empty; both standard names; inactive `index` collision | Exact approved pointer append and prefix preservation; full validator rejection before transaction on invalid prospective surface. |
| Alias/physical nested stores, shared projection path, swapped root/canonical inode, symlink component or private-workspace overlap | Refuse topology/drift before next write; lock target remains stable. Tests distinguish observed check-point protection from hostile-rename immunity. |
| Crash before each domain; after prepared fsync; mid-target write; after marker write; after core journal removal; before private committed receipt | Resume follows section 4.3, never guessed completion; exact own journal only. |
| Journal contents/new writer diverge after interruption | Refuse before any rollback/recovery; no newly written bytes lost. |
| **Multi-current-domain combined regression (D2a4 follow-up)** | While domain A is source=destination committing different-ID approved additions with its exact own journal, domain B's pending journal must still block. Include B as declared destination and separately as source-only canonical domain; old/current/unfinalized link dispatch cannot waive it. Inject B's journal after initial validation too, so the in-transaction exception is exercised. Assert only exact A outputs roll back and B bytes/journal survive. |
| Reference-only/source result/root/receipt/wrapper drift before lock, inside validator, on no-op retry or after partial multi-domain progress | Every relevant pin rechecked; full refusal; source=dest exact additions remain the positive control. |
| Same op IDs/FPs in two partitions or current domains; matching destination receipt | Never substitute identities or call normal receipt replay as migration completion. |
| Unsupported historical intent/evidence patch, pending without actual receipt, malformed producer input | Same planner-v6 maintenance blockers; no source rewriting or transient accepted object. |
| Accepted/current-retained endpoint later valid edit before new plan vs after job started | New reviewed plan may pin current valid endpoint; existing job's exact resume/rollback refuses drift, not historical invalidation or postimage restoration. |
| Private staged files during planner reinventory | Source inventory unchanged, no ignore-all-source workaround. |
| Present malformed/stale manifest/index/entry, referenced missing file, wrong context/op/draft, unrecognized raw-source change | Affected annotation/operation error; no silent absence or current-publication fallback. Complete validated-map absent key permits normal no-history behavior. Explicit caps/count/hash/duplicate-key/completeness failures refuse without scan/truncation. |
| Whole optional annotation pointer/history loss; current matching receipt; no pending journal | Annotations may be unavailable and raw pending may reappear. Later explicit current recovery returns canonical `changed=False,replayed=True`; normal bookkeeping/activity may change source pending metadata. No canonical payload reapplication, marker/producer changes or global block. |
| Whole annotation loss; incompatible legacy wrapper or raw accepted preparation | Existing binding/nonreviewable refusal before publication, not a manufactured missing-index vulnerability. Never re-sign legacy wrappers. |
| Matching receipt with additional canonical journal | Characterize generic recovery-before-receipt separately; journal restoration is not index-loss-only replay. Coordinator still refuses every foreign/source-only pending journal. |
| `read-draft`, pending/overview/activity, migration versus later explicit complete/recover | Read/list/migration writes no source metadata/activity; annotations adjust presentation only. Later valid explicit normal receipt-backed bookkeeping is allowed and distinguished from canonical change. |
| Present indexed pending becomes accepted by validated same-domain receipt-backed bookkeeping | Recognize only section 5.4 comparison against actual retained original blob; preserve immutable original annotation, no reconstructed pending preimage. Coordinator exact retry/rollback refuses changed source/activity. Other stale changes require reviewed maintenance; deliberate new revision is not forbidden forever. |
| Crash before/after history activation, readiness publication, final private bookkeeping | Exact ownership/byte guards finish only authorized gap; no premature whole-job completion. |
| Rollback before readiness, after job-created ready, existing ready, partial inverse crash | Guarded compensation; separate inverse prepared/committed paths and op/txn identities; remove only owned ready; preserve preexisting ready/data/sources. Crash after inverse canonical commit before inverse receipt reconstructs only exact inverse afterstate bookkeeping. |
| Crash after readiness removal or private-pointer restore before result/summary | Persisted exact intent+forward ownership and full inverse-prefix afterstate required; missing target/import marker alone cannot prove completion. Missing intent or another writer refuses. |
| New record/reference/receipt/marker/context edit after completion | Rollback and exact retry refuse before destructive work, including identical imported targets plus unrelated new write. |
| Hook with ready/unready/history missing | Existing bounded fail-open local catalog behavior; no history source/index lookup, legacy scan, rebuild, initialization, recovery or canonical writer lock. |

## 8. Dependency-ordered TDD tasks

These are small reviewable units, not a single catch-all implementation dispatch. Each test name below is **proposed**. Write the named failing test, run the explicit isolated command, establish the intended failure, implement only that seam, rerun GREEN plus the task-owned existing controls, then independent SPEC and QUALITY. Do not invent a RED for an unchanged characterization. Parent handles staging/commits only after independent verification; never stage/edit user `AGENTS.md`. Do not run combined discovery while another worker owns a RED/editing seam.

### Isolated command contract (future authorized execution only)

No command below was executed during this planning task. These are **new coordinator task selectors**, not retries of previously denied historical extractors, AST/hash/count/compile probes or focused launchers. A new denial stops execution and is reported; do not substitute an equivalent launcher.

From `/home/sean/Code/skills`, use the existing standard-library unittest runner with a fresh scratch home before imports. Example full, explicit command for task C1:

```bash
fixture=$(mktemp -d /home/sean/.hermes/cache/scratch/u01-coordinator.XXXXXXXX) &&
mkdir -p "$fixture/home" "$fixture/data" &&
env -u CLAUDE_PLUGIN_ROOT -u CLAUDE_PLUGIN_DATA \
    -u PLUGIN_ROOT -u PLUGIN_DATA \
    HOME="$fixture/home" USERPROFILE="$fixture/home" \
    PYTHONDONTWRITEBYTECODE=1 UV_OFFLINE=1 UV_CACHE_DIR=/home/sean/.cache/uv \
    TMPDIR=/home/sean/.hermes/cache/scratch \
    PYTHONPATH=tests/session-learning \
    timeout 120s rtk uv run --no-sync python -m unittest \
    test_user_store_coordinator.CoordinatorAuthorityTests.test_exact_authority_and_private_location -v
```

For the subsequent selectors below, use **that exact environment/setup** and replace only the final unittest selector; these are not bare shell commands against the real HOME. Keep each scratch fixture for explicit inspection as needed; no cleanup of real stores. All CLI subprocesses inside tests must inherit the scrubbed environment, use explicit fixture `--home` (planner/coordinator), and explicit `--root`, `--home-dir`, `--data-dir` (engine); set a subprocess timeout (30s) and verify exit code and sanitized output. Do not install/download on missing offline interpreter/dependency; report blocker. `uv run` may itself fail offline; expected outcomes below describe tests **after an available existing interpreter is selected**, not invented execution results. No benchmarks/timings or frozen-runner changes.

### C1 — Authority and private job envelope

**Files:** Create `S/session_learning_user_store_coordinator.py`; create `T/test_user_store_coordinator.py`.

1. Test `CoordinatorAuthorityTests.test_exact_authority_and_private_location`: exact raw-file digest + explicit auth, wrong digest/review/action/home, source/canonical overlap and symlink refusals. Assert no canonical/source writes.
2. Run selector above. Expected initial RED: coordinator module/API absent (then semantic failures as implemented); do not accept an unrelated import/environment failure as feature RED.
3. Implement closed envelopes, retained exact copy and private paths only; no domain writes.
4. GREEN selector; then add/run `CoordinatorAuthorityTests.test_retained_copy_resume_authorization` for original missing/changed vs retained-copy permission. Test private ordering through spies/fault injection, not elapsed timings or power-loss durability claims; preserve existing core persistence behavior.

### C3a prerequisite — Shared closed-baseline preparation (before C2)

Source discovery at `9a1bb9d` established that existing backend `_snapshot` and `_project_surfaces` load live retained/context bytes, while the engine's partial surface/derived overlays deliberately retain live fallback behavior, including empty-record branches. C2 cannot derive an approved prefix from those APIs without either trusting live changes or duplicating preparation. Execution order is therefore **C1 → C3a → C2 → C3b → C4–C11**. This is a dependency reorder within the reviewed design, not a publication or policy expansion.

**Files:** Import backend; narrowly selected core snapshot/derived/projection readers only where a separate internal closed view is required; focused preparation tests. Keep public/direct single-domain acquisition and existing partial-overlay semantics unchanged.

1. Write failing read-only preparation tests using exact original canonical/context preimages with explicit absence. Cover retained-plus-approved records, standard pointer/derived/import-marker outputs, inactive records and no-lesson cases; change live files after capture and prove they cannot become closed-view inputs.
2. Implement one shared deterministic preparation seam. Validate every supplied preimage/absence against the original pinned inventory/context; reject missing/extra/mismatched view data rather than reading live files. Ordinary callers retain their current live default and use the shared preparation rules, not a second writer.
3. Run GREEN plus existing direct import/overlay controls and the isolated full suite. No canonical writes by the pure preparer. Its output is derivation evidence, not an authorization or a validated coordinator transition.
4. Independent SPEC then QUALITY. Leave the coordinator publication adapter, transaction identity/recovery, progress/history/readiness and rollback outside this prerequisite. If the original plan lacks a necessary context pin or another essential contract is missing, escalate before weakening the view or expanding schemas.

### C2 — Pure transition view without weakening planner-v6

**Files:** Modify `S/session_learning_user_store_migrate.py:1088–1289`; add tests in `T/test_user_store_coordinator.py`.

1. `TransitionViewTests.test_prefix_view_retains_original_review_and_all_guards`: two domains, immutable original, original sources and baseline duplicate comparisons. Expect RED: no transition validator / second-domain baseline drift.
2. Implement split snapshot/compare/review logic and validated transition type; public `validate_plan` uses identity transition.
3. GREEN selector; add `TransitionViewTests.test_completed_domain_cannot_waive_source_or_other_domain_drift` and malformed empty-view tests. Existing planner tests are unchanged controls; no planner version/family expansion.
4. Include the C3a QUALITY follow-up: directly repin malformed baseline topology to exercise invalid root kind, missing parent directories, duplicate inventory entries and unsupported nesting, so earlier digest mismatches do not mask those structural guards.

### C3b — Validated publication adapter and physical ownership (after C2)

**Approved dependency cut after C2 (`ca22310`):** the user approved the sequence **C3b read-only authority/physical/preparation adapter → narrow C4 guarded transaction plumbing → C3b publication → remaining C4 recovery/C5–C11**. The source trace is `docs/session-learning/evaluation-results/u01-coordinator-c3b-boundary.md`. C1's public prepared-only identity gate cannot validate progressed canonical state, and core invokes validation before journal cleanup while C2 deliberately rejects in-flight journals. Core also invokes generic recovery on entry. These are prerequisites, not grounds to subtract journal blockers or validate only after commit.

The first slice modifies only coordinator/import internals and adds `T/test_user_store_transition_import.py` plus a new validation report. Extract a private immutable authority-input reader preserving independent external assertion-v2/original-path binding and exact retained bytes; leave public prepared-only APIs unchanged. The read-only adapter freshly checks that authority and C2's original raw/baselines/prefix, selects only the next domain, checks physical roles/confinement/hardlinks, and reuses C3a for deterministic outputs and explicit preimages. Zero-target domains remain verified-no-write without marker or scaffolding. It neither locks/creates canonical roots nor invokes a transaction, recovery, progress writer or CLI. Originally existing root identities remain pinned; observing a new completed-domain root does not prove ownership of its inode. Actual locked-FD and owned-scaffold/active-journal proof remain prerequisites for publication. TDD focused/full execution, independent parent verification, then SPEC and QUALITY are required before acceptance.

The next narrowly scoped C4 work must supply guarded entry before generic recovery, exact active transaction identity/metadata to the validator, and positive per-domain owned-journal/scaffold proof while retaining every other-domain and source-only guard. Normal core callers keep their current defaults. Any surviving journal refuses until guarded recovery exists; no resumability or publication is claimed by the read-only slice. Original C3b publication requirements below remain open until these prerequisites pass.

**Files:** Modify `S/session_learning_user_store_import.py:73–224,227–338`; coordinator module; `T/test_user_store_coordinator.py`.

1. `CoordinatorDomainTests.test_prepared_poststate_and_physical_domains`: original baseline, deterministic canonical/derived/marker/pointer bytes, absent preimages, fixed domain order; alias/nesting/lock/root replacement negatives.
2. Expected RED: backend only accepts original all-domain state and has no persisted prepared transition.
3. Expose pure preparation and narrow validated-transition backend seam; existing direct single-domain API retains identity behavior. Pin both checkout and store directory identities; preserve confinement and full graph validator.
4. GREEN selector and task-owned single-domain import controls (`test_user_store_import` once no peer is editing it). Do not claim broader rename-proof IO.

### C4 — Pre-armed transaction identity and guarded interruption

**First enabling slice (after read-only C3b `8042d337`):** core-only private recovery-free guarded entry, strict preselected UUID-hex transaction identity, immutable actual active-journal callback inside the existing rollback boundary, and actual locked-FD identity verification. Share implementation with ordinary callers without changing their recovery/default callback/journal-schema behavior. Add a dedicated `T/test_user_store_guarded_transactions.py` and new evidence report; no coordinator/backend/planner publication or recovery changes in this first slice. The descriptor is not authority, and a caller-provided ID is not durable pre-arming. Subsequent C4 work must persist independently bound prepared evidence and positively verify active journal/backups/effective targets, exact owned scaffolds and all-source/all-domain transition guards before C3b publication. Full guarded interruption recovery remains a separate acceptance criterion below.

**Files:** Modify `S/session_learning.py:1228–1383` only at the narrow optional identity/validated recovery seam; import/coordinator modules; `T/test_user_store_coordinator.py`.

1. `CoordinatorRecoveryTests.test_prearmed_journal_and_lost_commit_return`: inject before journal, after backups, after each output, after cleanup and before committed private receipt; verify exact reconstruction/no-op.
2. Expected RED: current UUID is chosen inside core and generic recovery restores without coordinator current-state guards.
3. Add optional strict transaction ID and guarded coordinator recovery preflight; normal callers keep default journal protocol. Persist own prepared ID before invoking core. Validate all backups/targets before recovery side effects.
4. GREEN; `CoordinatorRecoveryTests.test_foreign_or_changed_interrupted_state_is_never_restored` asserts no call to generic recovery until ownership/mixed-state proof succeeds. Never broaden core's public recovery authority.

### C5 — Multi-domain progress and the queued combined journal boundary

**Files:** Coordinator/import/planner modules; `T/test_user_store_coordinator.py`; existing `T/test_user_store_current_links.py` / `test_user_store_unfinalized_links.py` only if a shared realistic fixture needs a minimal extraction.

1. `CoordinatorProgressTests.test_three_domains_resume_every_commit_boundary`: user + two projects, fixed order, all-domain prefix guard, preserved source tree, zero-target domain.
2. Expected RED: no coordinator loop/durable progress; implement one-domain-at-a-time forward/resume with exact poststate receipts.
3. GREEN; separately `CoordinatorProgressTests.test_other_current_domain_journal_blocks_owned_source_destination_commit` implements **both** declared-destination and source-only variants, including journal insertion during transaction validation. Expected RED may be a missing integration test only; do not assume existing backend necessarily fails. Preserve positive owned-journal retry controls.
4. Add changed metadata/root/reference-only pin and other-domain poststate drift across partial progress. Check all original source links remain present in validation, not selectively dropped.

### C6 — Qualified immutable historical payloads and bounded complete maps

**Files:** Create `S/session_learning_effective_history.py`; coordinator module; create `T/test_user_store_effective_history.py`.

1. `QualifiedHistoryTests.test_all_supported_links_preserve_private_outcomes`: actual producer-derived v2/v3/v4/v5 fixtures, hold verification tags, mapped/split/current retained, raw SHA vs producer revision proof.
2. Expected RED: no private qualified mapper; implement staged payloads and section 5.2 complete context manifest/per-context draft/op maps, exact identities and full raw-file hashes. No activation or source mutations yet.
3. GREEN; `QualifiedHistoryTests.test_complete_map_absence_and_referenced_missing_error` verifies positive match, valid absent key, referenced missing-file error, exact byte/context/entry/map caps and no truncation/fallback, duplicate-key rejection, wrong context/op/FP and stale raw source. Preserve all source files; scan canonical outputs for forbidden private fields.
4. Independent review of bounded whole-map reads and schema/cap refusals. No radix/Merkle framework, unlimited global index or source scan. Add `QualifiedHistoryTests.test_later_bookkeeping_uses_original_blob_not_reconstructed_preimage` for the narrowly permitted display transition; do not relax migration pins.

### C7 — Characterize normal receipt protection; activate private annotations only

**Files:** Coordinator/effective-history modules; `T/test_user_store_effective_history.py`. D-HISTORY-ANCHOR is already resolved; do not ask for another anchor decision or modify canonical metadata/readiness/producer schemas.

1. Add `NormalHistoryBoundaryTests.test_matching_receipt_is_canonical_noop_without_annotations`, `test_legacy_binding_refuses_before_publication`, and `test_raw_pending_counts_do_not_publish_but_explicit_recovery_bookkeeps`. Use real pending-after-commit fixtures, preserved normal receipts and no canonical journals for the index-loss-only controls. Expected: existing behavior characterization, **not feature RED or evidence of a vulnerability**. Assert `changed=False,replayed=True`, canonical bytes unchanged and allowed later actual metadata/activity effects separately. Add a journal-present control that names recovery-before-receipt behavior without conflating the conditions.
2. Add `HistoryActivationTests.test_private_complete_generation_activation_and_gap_resume`. Expected feature RED: private activation/intent/result implementation absent. Implement section 5.4/6.2 private-pointer flow with exact predecessor raw bytes, complete bounded maps, immutable generation and process-interruption resume. No new canonical anchor.
3. GREEN; `HistoryActivationTests.test_complete_annotation_loss_is_unavailable_not_global_block` distinguishes complete optional-pointer loss from malformed present/referenced-missing data. `test_no_history_new_operation_remains_normal` and hook IO spies prove no ordinary retrieval/history dependency. Coordinator expected-generation loss still refuses its own resume/finalization; later normal maintenance remains governed by normal protocols.

### C8 — Integrate historical presentation and explicit normal bookkeeping

**Files:** Modify `S/session_learning_extensions.py:573–978,1160–1171`; effective-history module; `T/test_user_store_effective_history.py`.

1. `EffectiveHistoryCallerTests.test_read_list_counts_keep_raw_records_unchanged`: shared validated draft views for `drafts/read_draft/pending/draft_overview/activity`; history-labeled output, effective pending counts and issue propagation.
2. Expected feature RED: valid annotations do not yet adjust presentation/counts or expose historical outcomes. Implement minimal shared projection; never feed added fields into producer hashing. Annotation absence may retain raw-pending presentation; do not demand permanent suppression after complete loss.
3. GREEN; `EffectiveHistoryCallerTests.test_migration_and_display_do_not_finalize_sources` spies on accepted writes/activity, and `test_explicit_current_recovery_keeps_receipt_noop_and_bookkeeping` permits the actual normal completion calls while proving canonical payloads are not reapplied. Preserve current binding/receipt gates and legacy refusal before publication.
4. Add only the section 5.3 annotation integration, including invalid-present error propagation, exact current-context lookup and present recognized later-bookkeeping display. No new normal producer protocol or permanent reopening ban. `test_other_source_edit_stales_annotation_and_blocks_exact_job_retry` distinguishes explicit reviewed successor-generation maintenance from source drift silently waived by coordinator.
5. GREEN; actual `accept-draft`, `read-draft`, `pending-drafts`, `recover-acceptance` CLI subprocess tests using explicit fixture directories, with/without annotations. Assert migration/read-only calls preserve sources, later explicit valid recovery can bookkeep, and no fictional prepare/commit command is introduced.

### C9 — Readiness finalization and activation/bookkeeping gaps

**Files:** Coordinator/effective-history modules; reuse unchanged ready-v1 constants/locking from `S/session_learning.py:367–531`; `T/test_user_store_coordinator.py`. A nonempty coordinator finalizer is not a new readiness schema/anchor or a changed empty initializer.

1. `CoordinatorFinalizationTests.test_readiness_last_nonempty_and_already_ready`: process-interruption-safe private history/control progress first, final full guard, preserve existing ready/general data; no empty-initializer invocation or stronger core persistence claim.
2. Expected RED: coordinator finalizer absent; implement exact guarded finalization and lost-readiness-bookkeeping resume. Keep existing empty initializer behavior.
3. GREEN; `CoordinatorFinalizationTests.test_history_or_ready_gap_requires_exact_ownership` tests expected private-generation loss/staleness **for this job**, malformed/pending ready, exact publish intent/result, interruption before/after publication and non-owned matching ready bytes. No whole-job success until its complete guards hold. Separate later normal annotation disappearance is governed by resolved section 5.4, not a new readiness/global block.

### C10 — Compensating rollback and inverse interruption

**Files:** Coordinator/import/effective-history modules; `T/test_user_store_coordinator.py`.

1. `CoordinatorRollbackTests.test_owned_outputs_only_reverse_domain_order`: exact whole poststate, graph closure, project pointer raw prefix, import markers, private activation, owned-vs-existing ready, duplicates untouched.
2. Expected RED: no inverse transition; implement exact section 6.1 separate inverse paths/op/txn identities, full expected-prefix guards and section 6.2 owned-ready removal/private-pointer restore intents/results. Annotation retirement is not a replay fence.
3. GREEN; `CoordinatorRollbackTests.test_new_writer_or_reference_refuses_before_inverse_write` and `test_inverse_crash_resumes_without_overwriting_new_data` include unrelated new receipt/marker/record/context edit, later normal source bookkeeping, missing preimage/journal and every partial inverse phase. Add `test_inverse_commit_before_receipt_gap_records_only_exact_afterstate` and `test_control_removal_gap_requires_intent_and_forward_ownership` for inverse commit/result/summary gaps, absent-after target, missing intent and preexisting-ready refusal. Preserve source bytes/private audit state; no cleanup command, guessed ownership or power-loss claim.

### C11 — Real proposed CLI and integration review

**Files:** Coordinator CLI; `T/test_user_store_coordinator.py`, `T/test_user_store_effective_history.py`; only after behavior passes, update runtime guidance under `plugins/mullans-productivity/skills/session-learning/references/` and `docs/session-learning/` in the parent-owned U01-e slice.

1. `CoordinatorCliTests.test_help_apply_resume_status_rollback_isolated`: proposed help and four commands, pure protocol refusals, subprocess timeouts, sanitized output; no live home selection by default.
2. Expected RED: CLI absent; implement explicit argument parsing around reviewed APIs, no new publication/reclassification defaults. Then GREEN.
3. Run the new modules together under the exact isolated environment above: final selector `test_user_store_coordinator test_user_store_effective_history -v` (increase outer timeout deliberately to 300s for this combined correctness gate; not a timing study). Follow with relevant stable existing modules: `test_user_store_migration test_user_store_import test_user_store_historical_links test_user_store_historical_patches test_user_store_project_origins test_user_store_current_links test_user_store_unfinalized_links test_user_store_completion test_user_store_layout test_session_learning_extensions -v`, using a separately declared 900s outer timeout and the same isolation. These are planned acceptance suites, not claims of passing results.
4. Parent independently verifies refused-byte preservation, process-interruption recovery, actual reader integration and no hook history/legacy IO; SPEC before QUALITY; final combined gate after shared edits settle. The full U01 release/packaging/performance acceptance stays with the main plan. Do not recollect noise/benchmarks, modify frozen baseline `84ecd483...`, `ee3` runner/E00 or accepted reports here. Native Windows/macOS and live-host behavior remain unverified.

## 9. Handoff and completion criteria

The explicit user decision resolves D-HISTORY-ANCHOR and the earlier replay premise is withdrawn throughout this subplan. Independent design re-review passed; that approval is not evidence that any new command/module exists. Parent also aligned the proposed test command with the established four-variable plugin scrub and project-native `rtk uv run --no-sync` runner. Repository implementation and synthetic validation remain distinct from live initialization/migration, source sanitization/publication, installation, cleanup and push. None of the latter is authorized. No new policy decision is implied by the corrected design.

Before claiming coordinator acceptance, require actual tool evidence for every row of section 7, exact source/original-plan preservation **during migration**, the combined multi-current-domain journal negative, bounded complete-map history integration at the named explicit callers, characterization of canonical receipt no-op versus permitted later bookkeeping, process-interruption lost-return/inverse-control recovery, strict new-writer/source-drift rollback refusal, and last-step readiness with existing-ready preservation. Existing reviewed single-domain guarantees remain accepted; do not relabel them full historical normalization, power/system/storage-failure durability or a multi-domain release.
