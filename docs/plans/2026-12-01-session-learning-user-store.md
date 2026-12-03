# General User Lesson Store Design and Implementation Plan

> **For Hermes:** Use subagent-driven-development to implement approved slices with specification review before quality review. This document currently authorizes no implementation or live migration.

**Goal:** Make explicitly general home-directory lessons available across projects without mixing project-specific knowledge or operational state.

**Architecture:** Retain two canonical authorities, `project` and `local`. Route general `local` canonical records to one stable user directory; retain project-keyed private operational staging separately. Establish shared locking, root-independent validation/revisions, explicit initialization and reviewed migration before activating the new layout.

**Tech stack:** Existing standard-library Python engine/extensions/history/schema migrator, Node hook launcher, JSON canonical records and derived catalog; no new service, model, dependency, or semantic index.

**Status:** Repository implementation authorized following the user-requested fresh subagent review and required remediations, contingent on validation/performance gates. Exact pre-implementation baseline is `84ecd483fac30e8204264d4e73fb2f6f404a29f5`; its runtime matches the earlier traced `067ecf72445577f3e833ec2e8c961f1ef815a503`. Live initialization, migration/reclassification, installation, and remote publication remain unauthorized. All commands described as proposed below are future interfaces, not commands that currently exist.

**Path notation:** `scripts/` and `references/` paths are relative to `plugins/mullans-productivity/skills/session-learning/`; `bin/` is relative to `plugins/mullans-productivity/`. Bare test filenames below are under `tests/session-learning/`. Development documents use repository-relative `docs/` paths.

---

## 1. Requirements and observed state

Binding user intent: general lessons belong in the home store and apply across projects; project-specific lessons belong in the project store. Origin may be provenance, never an applicability partition. Do not introduce a permanent third private-project canonical authority.

The [read-only inventory](../session-learning/evaluation-results/u01-home-store-inventory.md) found 625 project-hashed home partitions containing 625 staging files / 58385 bytes, with zero canonical lessons or evidence. Two passes matched; no raw private paths or contents are published. There are no observed home lessons to classify on this machine at that snapshot. Do not delete staging or assume its cause. Other machines/future snapshots still require safe legacy handling.

This is not a path-only repair. Current `store_path()` (`session_learning.py:353–381`) routes local lessons to the project-hashed directory; `staging()` (`session_learning_extensions.py:60–61`) derives private staging from that same store. Root discovery, writer locks, revisions and some validation assume project-local canonical ownership.

## 2. Proposed storage contract

| Domain | Target | Meaning |
| --- | --- | --- |
| Project canonical | `<project>/.session-learning/` | Project-specific lessons/evidence/cases, derived index/catalog, its receipts/journals and existing projections |
| User canonical (`local`) | `~/.agents/learning/user/` | Explicitly general lessons/evidence/cases; derived index/catalog; user canonical receipts/journals |
| Project-private operational | `~/.agents/learning/projects/<existing-project-key>/staging/` | Configuration owner, drafts, capture/backlog, acceptance handoffs and fallback activity; not a third canonical lesson authority |
| Settings/error reports | Existing `.agents/session-learning/` paths | Keep configuration precedence, consent and error routing separate |
| Host data | Existing explicit/host directory or operational fallback | Project/session state, cooldowns, activity and diagnostic segments remain isolated |

Retain serialized `project` / `local` identities and CLI authority choices. `local` means user-wide general canonical guidance in the new layout; do not rename it to `user` throughout the schema merely for terminology. Keep `--root` as invoking project/review context and `--home-dir` as explicit user-home selection.

Keep existing project-key algorithms for operational state; `project_key()` and `_project_hash()` currently differ. U01 is not permission to normalize hashes or move unrelated state. Canonical receipts follow their transaction domain; acceptance handoffs remain operational. A receipt is not generic telemetry to move independently.

### Alternatives considered

- Changing only `store_path()` is rejected: it would combine staging, leave cross-project writers unsynchronized and break root discovery.
- Using `~/.agents/session-learning/` for canonical records is rejected: that location already has a distinct settings/errors role.
- Reading every legacy partition on each hook is rejected: unbounded work and accidental generalization of private project lessons.
- Permanent project-private canonical home stores are rejected as the target design; held legacy data is a migration exception, not another retrieval authority.
- Adding embedding search or a generalized storage abstraction is out of scope.

## 3. Locking and publication domains

Current `writer_lock()` (`session_learning.py:966–1029`) locks the invoking root: POSIX uses that directory inode; Windows hashes root and authority. Therefore different projects would not serialize shared user-store writes after a routing-only change. This is a future regression to prevent, not a claim that a shared store already exists.

Before switching routing, make user canonical mutating/recovering maintenance entry points and explicitly guarded canonical read commands use the same resolved user canonical lock identity, independent of invoking project. Hook catalog reads remain nonblocking and read-only, using existing transaction-blocked handling; they must not acquire this writer lock. Internal validators/revision calculations run under their maintenance caller's ownership where applicable and do not recursively acquire a fresh directory lock: existing transaction validation already runs inside `_apply_manifest_transaction()` ownership. Project canonical operations retain the project-root domain because they can update project projections. Operational acceptance/configuration locks retain their own project identities. A reused canonical-lock-target selector is justified by multiple canonical callers; do not make all existing operational `writer_lock(..., authority='local')` calls global.

Explicit initialization may create the user directory privately before acquiring its OS-owned directory lock. Hooks never create it. Keep the lock target stable: do not swap/rename the live directory inode during migration. All canonical writers, rebuilds, schema upgrades and recovery must use the same selected lock domain, including explicitly selected homes.

For operations requiring both acceptance/configuration ownership and canonical ownership, prescribe operational acceptance-directory ownership before canonical ownership, release canonical ownership before updating a draft, and do not acquire acceptance/configuration ownership while holding a canonical lock. This prohibition does not include the existing short bounded telemetry `_state_lock`: manifest completion currently calls `add_activity()` while canonical ownership is held. Retain fail-open telemetry and verify no reverse telemetry-to-canonical acquisition; do not introduce a broad lock-order refactor without need. Review the actual nested completion/cancellation/recovery call graph before retaining this ordering. Multi-store migration may publish one destination at a time; do not claim a multi-directory atomic transaction. Its reviewed migration journal tracks completion and compensating actions.

## 4. Root discovery and bounded retrieval

`find_learning_root()` (`session_learning.py:2511–2535`) currently accepts an ancestor with a local store. A global store must never count as a project marker: otherwise any nested cwd would become the apparent project root.

Resolve project context from existing project markers, explicit operational ownership and Git/worktree boundaries, preserving nested repository isolation and Python/Node agreement. With no project marker, use the existing Git-boundary/cwd fallback for event context; do not walk into another repository to inherit consent. The presence of a global user store does not change that context.

After context/config resolution, retrieve applicable user guidance even when the project has no canonical store or activity collection is disabled. Activity is measurement, not permission to retrieve an explicitly approved general lesson. Preserve retrieval-disabled behavior and project-scoped drafting enrollment separately.

Read exactly project plus user canonical authority. Keep qualified identities, score thresholds, budgets, cooldowns, precedence and existing explicit project-equivalence suppression. `scope.paths` describes applicability in the current task, not a source project. Origin metadata must not gate retrieval. Generality is an explicit author/reviewer decision, not something inferred from `authority:'local'`, a hash, lesson kind, or trigger words.

Maintain current bounded catalog loading/fallback and read-only hook behavior. No migration, initialization, freshness audit, all-partition scan or source repair in a hook. C01b source metadata remains historical selection, not current health or delivery/usefulness proof.

## 5. Root-independent canonical validation and review guards

Trace points: `_validate_delivery()` (`session_learning.py:3509–3590`), `validate_store()`/audit (`3958–4167`), and `store_revision()` / `reflection_context()` (`session_learning_extensions.py:930–1014`).

User canonical validation/rebuild/audit must produce the same canonical result from projects A and B. Today inactive local records can be checked against invoking project markers, and local revisions deliberately include project instruction surfaces. Remove neither protection blindly: separate canonical integrity from review context.

Proposed maintenance guard is a versioned structured token with:

- a canonical user-store revision independent of current project surfaces;
- a project-context revision covering the existing applicable instruction/projection surfaces when performing project-context authoring/reconciliation.

Both are checked when a review depends on both. Changing A's instructions invalidates A's pending review but does not change the canonical user revision or invalidate B's unrelated context. A true user canonical edit invalidates all reviews of that canonical revision. An unrelated current project must not make a valid local record malformed or a user audit fail because it happens to contain a similarly named project marker. Preserve project validation and explicitly audit an affected project's projections separately.

Version the guard protocol where reflection paging, manifests and acceptance handoffs exchange it; reject incompatible/stale prepared operations clearly. Do not keep presenting a project-dependent hash as a global canonical revision or silently weaken its old meaning. This protocol versioning is separate from lesson/evidence record versions.

Keep self-contained evidence valid without requiring the original checkout, raw session, or referenced source files to remain present. Existing ordinary evidence validation already does not require those files. Historical reinterpretation is different: explicitly select and verify the original session/source endpoints, normalize under its verified origin cwd, and reject unavailable/mismatching origins. Never reinterpret using unrelated invocation project B merely because B requested the operation. Do not search every project/history source on a hook. No new raw absolute origin path is required in canonical records for this first design.

**User-approved verification strength (Option A):** verify session/endpoint identity and source-project context against the selected current raw history, then freshly validate the causal relationship. Trust the selected session's current metadata/content; do not claim historical raw bytes or cwd are immutable/authenticated. Existing source fingerprints identify host/session/endpoint IDs; content fingerprints describe an editable interpretation, so neither is an immutable raw-source commitment. A prior explicit reinterpretation changing its interpretation hash remains valid. Keep canonical schemas unchanged for this work; tamper-evident history is explicitly unnecessary. Missing, ambiguous, mismatching or no-longer-causal sources fail without rewriting evidence, while self-contained audit/retrieval remains available without history.

Local manifests retain logical-record-only targets, dynamic/none delivery and no project instruction/skill projections. Cases, provenance, conflict history, relationships and supersession must continue resolving within their chosen canonical authority. U01 does not add cross-authority graph references or change conflict/precedence policy.

## 6. Explicit initialization and upgrade boundary

New-layout activation is explicit maintenance, not an automatic response to a missing catalog or session start. Propose a small versioned layout/readiness marker under the user canonical directory. The marker is operational layout metadata, not a lesson schema or an origin applicability filter. Exact CLI spelling is deferred to implementation review; do not document a nonexistent executable command as available.

The explicit initialization/preflight operation:

1. Inspects all legacy partitions once under explicit maintenance scope, plus user destination state and pending canonical/acceptance transactions. Empty preflight must account for cases, receipts, journals and acceptance handoffs, not just parseable lessons/evidence. Cases-only, receipts-only, pending transactions/handoffs, interrupted destination state, unexpected file/symlink locations, malformed/unreadable state or unknown layouts cannot establish emptiness; refuse readiness pending explicit maintenance/review. Ordinary unprepared project staging is retained, not reclassified. A failed/refused preflight preserves source bytes and publishes no readiness marker.
2. If no legacy canonical records exist, reports that fact and can initialize the empty shared store after authorization; it does not move staging.
3. If legacy canonical records exist, requires a hash-guarded reviewed classification plan. Unclassified records block activation. Explicitly held records are enumerated as intentionally not retrieved after cutover, never silently treated as migrated.
4. Validates the destination and writes readiness only after the accepted work succeeds. Broken/in-progress layouts produce a clear local maintenance error rather than triggering repair/fallback to legacy partitions.

Without readiness, project guidance still works; the new-layout local CLI must report initialization required, and hook local retrieval must fail open with bounded unavailable-source/error metadata, not read legacy partitions or modify state. Reuse existing configuration/loading boundaries for a bounded marker check; no new scans or per-lesson validation. Test and disclose any added fixed hook I/O. Initializers and all local canonical writers must agree on readiness and transaction recovery; never publish readiness before durable completion.

This is an intentional upgrade compatibility boundary: old and new writers must not run concurrently against mixed layouts. The upgrade workflow must stop old writers before inventory/activation and explain rollback/downgrade limits. A marker is not a magical lock against an old binary. Do not enable default production routing or claim a completed U01 release until the explicit initialization/migration boundary and documentation are implemented and tested together.

## 7. Reviewed legacy migration and privacy

The existing `session_learning_migrate.py` performs in-place schema upgrades; do not silently turn it into scope classification/location migration. Keep the new migration planner separate and explicitly invoked, using a small reviewed JSON plan rather than a general migration framework.

Identify each source as `(opaque partition, record type, ID, source SHA-256)`. Privately record complete mappings and source/destination revisions; never commit private plan payloads to this repository. Resolve the full graph closure: evidence, cases, relationships, conflicts/history, supersession, source identity and canonical receipts. Do not infer original filesystem roots from an irreversible project hash; require an explicit origin/target mapping when needed.

Each record group gets an explicit disposition:

| Disposition | Behavior |
| --- | --- |
| General | Copy approved self-contained records into the user canonical authority with reviewed graph mapping |
| Project-specific, approved for project storage | Copy only explicitly reviewed/sanitized records into the named project authority |
| Private project-specific or ambiguous | Hold in preserved legacy/migration-private state; not retrieved by the new layout |
| Duplicate/reconcile | Explicitly select retained records and mappings; do not overwrite or silently combine |
| Reject/defer | Preserve source and record a reason; do not activate it |

Private project-specific content must not become repository material merely because the target architecture has two authorities. The conservative default is hold, with later explicit sanitize/publish approval. No actual lesson classification is required by the observed zero-canonical inventory; this remains a portable migration safeguard.

Duplicate IDs with identical normalized content still require an explicit dedupe mapping and preserved evidence identity. Different content under the same ID blocks publication until reviewed remapping; rewrite every affected reference, not just filenames. For recovery evidence whose IDs derive from source fingerprints, respect those invariants: do not invent a new ID alone. If a valid remap cannot be constructed without changing source semantics, keep it held for a separate compatibility decision. Matching equivalence keys require semantic reconciliation, not automatic dedupe. Preserve historical usage; never sum counts by default. Splitting evidence between destinations needs explicit sanitized copies and source mappings.

Pending canonical journals and acceptance handoffs require their own recovery/review before cutover. Keep operational handoffs tied to the canonical receipt they reference. Never redirect an old prepared operation to the new store solely because it has `authority:'local'`. Incompatible old prepared operations must be completed/canceled under the old layout or re-prepared under reviewed new guards, never silently re-signed.

Legacy receipt identity is `(source partition, operation_id, original manifest fingerprint)`, not merely `operation_id`. Preserve original receipts immutably as migration provenance with explicit partition-qualified mappings; publish separate import/migration completion receipts. Do not rewrite an original receipt/fingerprint or replay an old operation against a changed graph merely to make acceptance checks pass. Same operation IDs across two sources or an existing destination require deliberate reconciliation even when fingerprints match. Accepted/interrupted drafts whose resulting records are remapped, held or split must retain an explicit historical linkage/outcome; unresolved groups may remain held. Resume must never accept another source partition's receipt as its own completion.

**User-confirmed historical lifecycle scope:** preserve original sources during initial migration, but permit later separately explicit receipt-backed bookkeeping that does not reapply canonical records. This is not perpetual draft immutability or a permanent ban on deliberate new authoring. Loss of all private migration annotations is not universally detectable; existing normal receipt idempotence and legacy/current protocol refusal remain the canonical safety boundary. Recognized malformed/stale private history must still fail clearly rather than silently becoming absence. Do not introduce a canonical activation marker, global normal-operation blocking, or a new producer generation merely to enforce the rejected stronger permanent-terminal guarantee. Current receipt-backed completion must be distinguished from payload reapplication; generic recovery with a separate surviving journal remains its own guarded maintenance condition.

### Interruption, idempotence and rollback

- Every source/destination action is hash/revision guarded. Re-running a completed action is a proven no-op; a changed destination is a conflict, not permission to overwrite.
- Publish through existing per-domain transaction/recovery mechanisms, with a migration-level durable completion journal and source mapping. Validate the complete destination graph before marking a group complete. Source data remains untouched by default.
- Never claim atomicity across user and project directories. Resume from verified completion receipts, not guessed file existence.
- No source deletion is part of initial migration. Retain originals and private pre-migration snapshots until explicit later cleanup approval.
- Rollback must verify current destination hashes/revisions and reference closure. If new post-cutover writes changed a destination or reference imported records, stop for reconciliation; restoring an old snapshot blindly would lose new work.
- Downgrading to an old binary is not automatically safe after new writes. Preserve both layouts and explicitly reconcile/export new data; no dual writes or automatic legacy reactivation.

No new lesson/evidence schema version is inherently required for storage relocation. Keep lesson v4/evidence v2 unless approved new fields or constraints actually demand a versioned change. A new layout marker, migration-plan schema and revision/acceptance protocol are separate versioned contracts. Existing schemas must not be claimed to support unimplemented origin fields.

## 8. Implementation slices and gates

All slices use the current runtime as baseline; protect the user's unstaged `AGENTS.md` changes. Tests and maintainer artifacts stay outside the installed skill. Use isolated HOME/USERPROFILE, explicit home/data arguments, cleared inherited plugin routing, and `$TMPDIR` fixtures. Never exercise writes against actual user/project stores. No remote publication or live installation is authorized by this plan.

### U01 performance protocol — fixed before candidate measurements

Use a development-only companion `tools/session-learning/benchmark_user_store.py` with focused tests under `tests/session-learning/`, reusing existing summary/output helpers where compatible. Preserve E00 runner/report bytes and its current/current schema; do not reinterpret historical E00 timings as a new U01 baseline.

- Materialize exact baseline `84ecd483fac30e8204264d4e73fb2f6f404a29f5` and exact candidate sources locally from Git, including engine/extensions/launcher and relative plugin layout. Retain full commit or sanitized patch/runtime/runner hashes sufficient to reproduce measured bytes. No checkout reset, network, live installation, or real-store mutation.
- Use separate worker processes per runtime, including persistent workers for warm engine timing: `_extensions()` uses a fixed module cache name, so differently named engine imports in one interpreter cannot establish isolation. Check loaded engine/extension provenance explicitly.
- Collect fresh baseline/baseline noise before candidate trials. Start with five paired batches of 100 warm events per arm and 20 independent launches per arm for each cold boundary. Alternate baseline/candidate batch order. Predeclare at most one doubling to ten warm batches if inconclusive, then report inconclusive/seek a tradeoff decision rather than sampling until a desired result appears. Retain batch IDs, raw samples, summaries, fixture hashes/settings, commands and sanitized environment.
- Match effective records, catalog bytes, projections, settings, event sequences and lifecycle state across controls. Baseline local canonical data is project-hashed; candidate data is in an explicitly initialized shared store. Disclose that intentional layout difference; initialization/readiness setup is outside timing. Use synthetic small and bounded larger project-only, local-only and mixed controls. Cover readiness unavailable and missing/fallback/transaction-blocked local catalogs, plus steady-session delivery/cooldown/replay. Cases without a genuinely equivalent baseline are correctness probes, not paired equivalence claims.
- Require exact output and selection equivalence for equivalent controls. Separately prove intentional new A-to-B availability and user retrieval without a project store/activity collection. Baseline silence versus new guidance is a correctness result, not a functionality-preserving speed comparison.
- Measure separately warm engine calls in persistent workers, fresh Python-process completion, and fresh Node-launcher-to-engine completion. Repeated Node subprocesses are cold-launch evidence, not warm-host timing. Twenty cold launches provide descriptive p95, not a precise tail estimate. Real host receipt/native OS coverage is claimed only if actually exercised.
- Retention uses the already-approved p95 regression tolerance `max(noise_p95_ms, 1.0 ms, 0.05 * baseline_p95_ms)`, with noise defined before candidate trials as the largest absolute paired baseline/baseline batch p95 difference for that workload/boundary. Repeatable exceedance pauses retention for a user tradeoff decision. **Median remains descriptive for this correctness feature; no new median ceiling or optimization-gain requirement is introduced.** Report median/noise transparently and review bounded hot-path work. This policy is selected before observing candidate results. Report infrequent explicit maintenance costs separately, not as hook latency.

Pre-measurement implementation clarification: warm repeatable exceedance means at least two independent paired batches over their existing tolerance; zero exceedances passes and a single exceedance is inconclusive, not an automatic failure. At most one retained-prefix extension to ten warm batches is allowed; any remaining inconclusive result requires an explicit decision, never deletion of the original outlier or sampling until pass. The single 20-launch cold block is descriptive screening: within-tolerance is reported as such, an exceedance is inconclusive pending a decision, not proof of repeatable regression. Do not silently turn a cold inconclusive into pass. There is no extra 80%-of-tolerance pass buffer. This clarification is fixed before acceptance timing and remains subject to the benchmark-tool review gate.

### U01-a: Split operational routing while preserving existing behavior

**Files:** `scripts/session_learning_extensions.py:60–61` and existing operational callers; `tests/session-learning/test_session_learning_extensions.py`, `test_catalog_lifecycle.py`.

1. Add characterization tests for unchanged staging/owner, consent, drafts, activity, acceptance and explicit-home isolation across A/B and clone locations.
2. Extract the one reused operational-path selector, with the existing project-key layout. Canonical routing remains unchanged in this slice.
3. Run focused/full isolated tests; inspect actual target bytes. There may be no feature RED because this slice is behavior-preserving characterization/refactoring; do not fabricate one.
4. Independent spec then quality review; local commit of task-owned paths only.

### U01-b: Establish canonical lock domains and revision/context guards

**Files:** `scripts/session_learning.py:966–1029`, canonical reader/manifest/rebuild callers; `scripts/session_learning_extensions.py:834–1014`; `scripts/session_learning_migrate.py`; existing command/concurrency/acceptance tests plus a focused `tests/session-learning/test_user_store.py`.

1. Provision a synthetic shared canonical directory explicitly, then write failing helper/ownership tests proving A/B contexts select the same canonical lock while unrelated homes and project canonical targets do not. Exercise guarded transaction/recovery helpers on that fixture; do not expect baseline production A/B stores to share contents yet.
2. Introduce and exercise the smallest reused canonical-lock/revision helpers against an explicitly provisioned synthetic shared directory. Keep production canonical routing and its existing lock targets unchanged until U01-c activates the new layout; do not open a nonexistent future POSIX lock directory. Preserve operational locking and test acceptance lock order without recursively locking internal validators.
3. Write failing root-independent revision/canonical audit helper tests on that synthetic shared fixture plus project-context review invalidation tests. Implement versioned guards across paging/manifest/prepared acceptance together, without weakening project checks. End-to-end A/B shared-store writer/revision tests belong at U01-c's routing boundary, not before shared canonical routing exists.
4. Test stale/incompatible payload rejection, receipt domains, cancellation, pending journal recovery and explicit-home handling. Linux results do not substitute for native Windows locking verification.
5. Review both gates; commit independently. Do not activate global default routing yet.

### U01-c: Implement shared canonical routing and project discovery together

**Files:** `scripts/session_learning.py:353–381,2511–2535,3313–3488,3509–4167`; `scripts/session_learning_extensions.py`; `scripts/session_learning_history.py:1519–1607`; `bin/session-learning-hook.js`; `test_storage_location.py`, `test_catalog_source_diagnostics.py`, `test_catalog_lifecycle.py`, `test_hook_launch_contract.py`, `test_session_learning_v2.py`.

1. Define the minimal versioned readiness schema, bounded read check and explicit **empty-store initializer first**. Feature RED covers absent readiness, malformed/in-progress layouts, staging-only preservation, and cases-only/receipts-only/pending canonical or acceptance transactions/malformed-unreadable record locations/interrupted destination refusals with unchanged source bytes and no readiness publication. This slice can initialize known-empty synthetic installations but must not silently handle nonempty/unknown legacy state.
2. Feature RED: after explicit fixture initialization, one approved general preference is retrieved from unrelated projects A/B and relocated A; project lessons remain isolated. User guidance must work without a project store and with activity off. A nested Git repository must not inherit outer consent; a user directory must not force cwd to be project root.
3. Implement the stable user path, production canonical lock-domain selection, root-independent local validation, context discovery, project-bound config/drafting and preserved two-authority selection. Run end-to-end cross-project writer/revision/recovery tests here. No automatic imports or legacy fallback. Slice remains unreleased until U01-d completes nonempty-upgrade handling.
4. RED/GREEN historical reinterpretation using verified origin rather than invocation root; missing history never invalidates otherwise self-contained user evidence.
5. Check exact output equivalence for unaffected project cases, local privacy/projection guards, supported legacy record normalization, finite diagnostics, hook read-only behavior and bounded load counts. Measure only fixed added hook work; do not re-open accepted maintenance-cost debates.
6. Review both gates; commit without installation/release.

### U01-d: Explicit initialization/classification plan and reversible application

The independently reviewed [coordinator implementation subplan](2026-12-02-session-learning-coordinator.md) owns the remaining multidomain transition/progress/history/readiness/compensation details and dependency-ordered C1–C11 tasks. Its corrected design passed re-review after the user-confirmed lifecycle scope above; it does not expand live-action authorization or establish implementation/performance acceptance. Interruption guarantees concern process failure with the kernel/filesystem alive, not power/system/storage-failure durability.

**Files:** a separate development/runtime migration helper only if justified by actual functionality (exact module selected during implementation review), existing core transaction interfaces, `tests/session-learning/test_user_store_migration.py`.

1. Define versioned classification-plan/import-receipt schemas and extend U01-c's existing readiness/initializer contract for nonempty legacy installations; commands must have real tests/help before operational docs claim availability. Do not defer the basic readiness check/empty initializer back out of U01-c.
2. Feature RED on no-canonical initialization, general/project/held classifications, unknown origins, private non-publication, graph closure, identical/different ID collisions, evidence fingerprint invariants and equivalence conflicts. Include same operation IDs in two legacy partitions with matching/differing fingerprints, collisions with existing destination receipts, accepted/interrupted drafts whose resulting IDs are remapped/held/split, and resume rejecting another partition's receipt as its own completion. Preserve original receipt/fingerprint bytes; test separate import-completion mappings.
3. Implement a read-only dry-run planner and explicit hash-guarded apply, preserving old source bytes. Existing maintenance manifests reject evidence authoring (`session_learning.py:2353–2355`): a narrowly validated reviewed-import adapter around existing transaction primitives is needed for a complete canonical graph. Do not claim unchanged maintenance manifests can import evidence or broaden all maintenance authoring permissions. Human classification/approval is not inferred from a successful tool call.

   D2b1 implementation contract: strictly recognize versioned `<store>/.import-completions/<opaque-import-id>.json` in migration destination layout. Each marker contains only its namespace/version, opaque import identity, exact approved plan-file digest and sorted approved target type/ID/payload digests; no original private provenance or source identities. Commit it with canonical changes and projections in the same existing destination transaction, preserving normal confinement/recovery roots. Keep normal acceptance receipts, guard-v1 and hook behavior unchanged. Use a separate import-domain revision covering the entire destination inventory, all import markers and pinned context for future coordinator/rollback dependency checks. A marker describes historical completion, not perpetual equality of surviving payloads: generic compatibility validates its protocol, while own-import completion/rollback separately verifies expected current state. Marker presence never authorizes readiness or bypasses interrupted-store refusal. This is a controller-approved realization of the already-reviewed separate import-completion requirement, not approval for live execution.
   Project projection authorization is narrow and explicit: a literal `publish_approved: true` target whose approved active-project dynamic delivery names exactly `AGENTS.md` or `CLAUDE.md`, already present in the pinned context even if absent on disk, permits the deterministic standard index-pointer projection needed by that target. Preserve all existing pinned bytes; do not author arbitrary/unpinned surfaces or automation/static enforcement. Validate the prospective surface through the shared validator, commit it in the same project transaction, and compare its exact authorized post-context during validation/retry while retaining every unrelated context guard. An existing-pointer fixture alone does not prove first publication. This clarifies the original approved-project/projection requirement; it grants no live publication permission.
4. Inject failures before/after each destination commit, before readiness and during resume. Verify no-op retries, changed-source/destination rejection, guard compatibility, old prepared-operation handling and rollback refusal after new writes/references. Include a combined multi-current-domain regression proving that an unrelated domain's pending journal remains blocking while another source-equals-destination domain commits; separate single-domain positives do not establish that combined boundary (D2a4 QUALITY follow-up).
5. Test an archived synthetic legacy installation; do not migrate actual stores. Run actual CLI subprocesses with isolated home/data and verify all source inventories.
6. Review spec then quality, and combined U01-a–d integration. Default routing remains unreleased until all boundaries pass.

### U01-e: Runtime guidance and final retention decision

**Files:** `docs/session-learning/architecture.md`, installed `SKILL.md` and `references/authority-routing.md`, `configuration-and-activity.md`, `catalog-lifecycle.md`, `drafting.md`, history and schema references identified in execution; repository installation guidance; exact packaging-link consistency tests; this ledger and new versioned evidence, never rewriting accepted E00/C01/C01b/C02 artifacts.

1. Update all current project-hashed-local descriptions consistently when the behavior actually changes, including source schemas and new layout/guard protocol distinctions.
2. Verify real help, explicit initialization/repair/audit and no automatic installer/hook migration. Confirm source-originals and private state remain protected.
3. Fresh full suite and independently reproduced fixture matrix, plus supported-host launcher checks. State native-platform and real-host receipt limits explicitly.
4. Sequential independent spec/quality and final integration review; parent verifies artifacts and hashes, then commits only owned files. Runtime installation and remote actions need separate authorization.

## 9. Acceptance and stop criteria

Required: A/B/relocated-A general retrieval; isolation of project knowledge, consent, drafts/cooldowns and host state; root-independent user audit/revision; explicit context guard; cross-project writer serialization; no user projections; safe self-contained evidence and origin-specific reinterpretation; no legacy hook scan; reviewed migration graph/collision handling; private hold; interrupted application/resume/rollback guards; supported record/host contracts; complete docs and real CLI verification.

Stop and raise a user decision if meeting these invariants requires a new permanent authority, automatic disclosure, changed conflict precedence, new dependency/model, unbounded hook work, irreversible deletion, or a real canonical record whose classification cannot be made safely. A small explicit-maintenance time increase is not itself such a decision. Mark only reviewed/verified slices complete; the present design is not runtime acceptance.

## 10. Proposed decisions for approval

Recommended defaults: stable `user/` canonical directory; project-keyed operational staging retained; unchanged serialized authorities; explicit initialization with no hidden legacy fallback; private/ambiguous legacy lessons held until approved; self-contained existing evidence with explicitly verified original-session reinterpretation; canonical revision separated from project review context; no lesson/evidence schema bump solely for relocation.

Approval to implement this design on the repository branch is separate from approval to initialize a live user store, apply a classification plan, publish project lessons, install the skill, or push. With the observed empty canonical inventory, the current machine's later initialization can be a no-lesson migration, but must still be explicitly authorized and preserve staging.

## 11. Design review and verification

Independent technical feasibility and migration/privacy reviews initially requested concrete corrections, all now incorporated: stage helper tests on provisioned synthetic shared directories; establish minimal readiness/empty initialization before shared routing; keep hook reads nonblocking and internal validators unlocked under existing ownership; distinguish acceptance/configuration ordering from existing bounded telemetry locks; sanitize inventory failure output and preserve the exact aggregate stdout shape. The technical review also identified maintenance evidence-authoring restrictions; U01-d now specifies a narrow reviewed import adapter rather than weakening ordinary maintenance permissions.

Both reviewers re-reviewed and returned **PASS**, with no remaining required design/evidence gaps. These are design approvals, not user implementation authorization or runtime acceptance. No lesson-engine CLI, hooks, engine test suite, migration, live initialization, or private-record interpretation were run for this package. Parent independently executed the exact retained inventory probe and its six isolated structural/failure cases; the real-store aggregate payload matched its original snapshot except timestamp. Runtime baseline's earlier 368-test result remains historical and was not relabeled as a U01 full-suite run. The final document-only diff and links are checked before committing, excluding the user's existing AGENTS edits.

The user subsequently requested a fresh subagent plan review and authorized implementation after remediation, conditional on validation/performance. That review required the concrete U01 benchmark protocol, namespace-qualified historical receipt handling, and fail-closed empty initialization coverage now specified above. Re-review returned **PASS** on all three amendments. The existing p95-only hard gate and descriptive median were chosen before candidate results; no optimization gain is required for correctness. Parent reran the exact pre-implementation suite in isolated HOME/USERPROFILE with inherited plugin routing scrubbed: **368 tests passed in 51.660s**. Implementation now proceeds in gated slices; neither plan approval nor this baseline suite establishes final runtime/performance acceptance.
