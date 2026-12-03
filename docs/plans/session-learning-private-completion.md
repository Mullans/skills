# C5 first-USER private completion implementation plan

> **For Hermes:** Use subagent-driven-development only after independent plan review and explicit dispatch; SPEC before QUALITY for every cut.

**Goal:** Record the first real writing USER transition privately before its actual ownership contexts close, without claiming job completion or resumability.

**Architecture:** Share the accepted owning/publishing bodies; retain the old unrecorded entry unchanged. A fixed internal sibling completes bookkeeping only after independently rederived clean-poststate proof under the same private-outer/canonical-inner ownership. Closed private data is evidence, never consent or a writer capability.

**Tech stack:** Existing Python/stdlib, private JSON/raw blobs, POSIX checked directory-FD ownership and guarded core. Process interruption with kernel/filesystem alive only.

## 1. Authority, scope and findings

Grounded in supplied accepted HEAD `4294fb6166b604c3fff492a5d42234bba703ca92`; no Git/runtime verification was performed here. Binding design: `docs/plans/2026-12-02-session-learning-coordinator.md` §§2–4, C5; boundary: `docs/plans/session-learning-c4b-boundary.md`. Accepted publication evidence is `docs/session-learning/evaluation-results/u01-coordinator-publication.md`; accepted reports remain immutable.

Notation: `S/` = `plugins/mullans-productivity/skills/session-learning/scripts/`; `T/` = `tests/session-learning/`; C/B/M/E = `session_learning_user_store_coordinator.py`, `session_learning_user_store_import.py`, `session_learning_user_store_migrate.py`, `session_learning.py` under S.

**Confirmed ownership prerequisite:** B returns after contexts close (`B:864–866`), while C's finalizer requires ARMED-only forward authority, identical prepared bytes and actual owned pins (`C:1511–1519`). Its reader reconstructs exactly sequence 1/applying/prepared and allows only prepared.json (`C:1124–1160`). Adding committed.json/summary inside the unchanged context fails its exit; appending after return loses canonical ownership. Options: narrow shared-body sibling, or defer for a broader controller rewrite. Recommend the sibling below; no authorization expansion or stronger persistence policy is needed. Plan review must confirm that seam before implementation.

Actual accepted flow: `B._publish_transition_domain:781–871` permits only first writing USER, pristine C1, empty prefix. `_owned_domain_prearm` owns private outside actual `_checked_writer_lock` (`C:1427,1484`); `_decode_prearm` independently derives the full 13-field evidence, all original baselines, candidate afterblobs and pins. `_fresh_owned_prewrite` is immediately before real guarded core (`B:830–838`); callback invokes `_validate_active_domain` then returns `[]`. After cleanup B checks external authority, exact preparation, clean public C2 completed=['user'], physical world, whole inventory/context/revision, marker, graph and pins (`B:842–860`). Old result remains `published-unrecorded`/`applying-prepared`; ARMED retries refuse before effects.

C5 here is **only** pristine C1 → real USER publication → private USER committed bookkeeping → normal exit. No ARMED entry/adoption, retry classification, progress loop, project publication, zero-target progress, CLI, history/readiness/control records, compensation or generic recovery. No hooks/services/dependency/framework/new canonical metadata. Parent authorizes and verifies each future cut; this document authorizes no execution.

## 2. Exhaustive impacted strict-reader/control map

Every listed entry must be covered by controls; do not widen acceptance indirectly through a helper or a filename allowlist.

| Actual seam | Current strict check; required treatment |
| --- | --- |
| C `_layout:486–519`, `prepare_job:539–596` existing-job branch | Exact C1 root/job/ready-blob layout, permissions, regular single-link files; existing job calls inspect_job. Remain C1-only and reject completion/partials. |
| C `_read_prepared_inputs:599–637`, `inspect_job:640–649`, `_revalidate_job_authority:707–711`, public `revalidate_authority:723–730` | Exact `_job` reconstruction at phase prepared/sequence 0; original bindings/world at inspection. Remain unchanged prepared-only. |
| C `_job:439–451`, JOB_FIELDS and nested maps | Fixed USER-first ASCII order, all domain digest slots, history/readiness/rollback, initial readiness/bindings. Reconstruct explicit supported successors, never accept a selected subset of fields. |
| C `_read_forward_inputs:1097–1161`, `_private_directory:1089–1094` | C1 or exactly one ARMED first domain; domains directory and prepared-only child exact; referenced blob union exact, jobs sibling identifiers/permissions/count checked. Keep this entry strict; factor its shared decoding/layout body for the new fixed completion reader rather than making existing callers accept committed state. |
| C `_evidence:922–1028`, `_derive_closed_prearm:1038–1086`, `_decode_prearm:1031–1035` | Original first-domain-only and effective-write requirements; complete baselines, raw manifest/journal/candidate blob derivation, typed equality, owned directory closure. Reuse unchanged 13-field prearm; no committed bypass or second serializer. |
| C `_authority_inputs:667–704`, `_revalidate_forward_authority:714–720` | Fresh external AUTHv2 must equal exact retained assertion, original independent locator, raw approval/job/home/action, retained-copy policy. New fixed `_revalidate_completion_authority` uses the same `_authority_inputs` with only its internal completion reader, no caller reader/phase/skip switch. |
| C `_locations:192–252`, `_binding_claims/_closed_binding_claims:302–334` | All original role paths, allocated private job, source/origin checkouts, source canonical locks, retained canonical roots, overlap/nesting/physical aliases; original pins remain independent. Do not recapture bindings from mutable summary or today. |
| C `_original_directory_facts:772`, `_scaffold_paths:819–878`, `_owned_lock_binding:881`, `_check_directory_appearances:349–374`, `_check_owned_bindings:377–390` | Original topology + exact parent-first owned creation identities and actual parents; preserve memory-owned chain through completion, reject newly appeared descendants even under unchanged roots. |
| C `_capture_original_prearm:1174–1236`, `_persist_domain_prearm:1254`, `_fresh_owned_prewrite:1290–1373`, `_owned_domain_prearm:1377–1519`, `_write_prearm_files:1522–1563` | Pristine/empty-prefix entry, original capture before creation, exact sequence-1 persistence/readback and lifetime prepared bytes. Keep old wrappers strict; shared held-body extraction and new terminal checks are specified below. Never run PREWRITE proof after core. |
| B `_prepare_transition_domain:563–635` | Public prepared-only authority, C2 next-domain selection; observed prefix directories explicitly not owned. Remain read-only/non-authorizing. |
| B `_read_armed_domain:638–670`, `_verify_active_journal:673–770`, `_validate_active_domain:773–778`; M `_validate_active_transition:1465–1520` | ARMED-only authority/layout, exact real live metadata plus empty original prefix. Keep strict; do not feed committed state into active proof or fake a completed-prefix fixture. |
| B `_publish_transition_domain:781–871` and `import_domain:874–991` | Old result/error/defaults and importer revision/marker/graph retry policy remain unchanged. New sibling uses shared publisher body; neither accepts result/status/observation as authorization. |
| M `_validate_transition/_validate_transition_world:1366–1451` | Exact four-field committed-prefix-v1, ALL original baselines, real fresh acquisition, original review and every destination/source/journal. Public C2 already observes ['user']; it does not establish private ownership or permit writers. No schema/flag change here. |
| E `_checked_writer_lock:1254–1279`, guarded engine `1320–1468` | Actual FD checked at acquisition, retained context; descriptor not exposed for repeated fstat. Shared engine callback precedes journal cleanup. No core changes/reentry/recovery during bookkeeping. Tests may observe actual FD liveness without claiming production repeated-FD checks. |

There is no private completion index yet. `job.domains` is the complete summary index: require exact destinations, states/digests, fixed prefix and sequence, not marker discovery. Optional later history indexes are not C5 prerequisites or permission sources.

Proposed new API shapes (internal names, not claims they exist today):

```python
C._read_completion_inputs(*, home_dir, job_id)
# -> (job_raw, retained_plan_raw, retained_auth_raw, prepared_raw_or_None,
#     committed_raw_or_None); P0/A1 delegation preserves existing readers.
C._revalidate_completion_authority(*, home_dir, job_id,
    approved_plan_file_sha256, authorization_file, action)
# -> existing _AuthorityInputs; fixed completion reader, forward actions only.
B._validate_clean_user_poststate(*, original_raw, approved_plan_file_sha256,
    home_dir, destination, job_id, authorization_file, action, expected_prepared_raw)
# ARMED entry. A separate fixed completion-state wrapper uses the SAME proof
# body with completion authority; no caller-supplied reader or phase selector.
```

The common postproof body consumes freshly acquired private facts, never a caller poststate. Its two fixed acquisition wrappers bind A1 versus U2; the U2 wrapper additionally requires exact expected committed and summary raw bytes from the invocation. `_read_armed_domain` itself does not broaden. New state-bearing postproof facts, like existing observations, carry no permission.

## 3. Supported closure and one codec

Initial supported states for the new internal closed completion reader (proposed `C._read_completion_inputs`):

- **P0:** exact original C1 (sequence 0), delegated to the original reader, no new files.
- **A1:** exact current first writing USER ARMED (sequence 1/applying/USER prepared), delegated through the shared forward decoder; others pending, inverse slots null.
- **U2:** sequence exactly 2, phase still applying, USER state committed with original prepared_sha256 and exact new committed_sha256; all other domains pending/null. Original immutable fields/bindings/initial_ready and history/readiness/rollback remain exactly C1 values. This is a one-element private committed prefix, not finalized, even with only USER declared.

U2 exact file tree = A1 tree plus `domains/user/committed.json`; no new blob required. `blobs/` remains exactly the union loaded by independent prearm derivation plus initial readiness, no hash-shaped extras; domains has only user and its two exact immutable files. Reuse C's jobs-root bounds, permissions, `_read(...,private=True)`, nofollow/nlink checks and `_private_directory`. No temporary file belongs to any supported closure.

`committed.json` has exactly the binding design's seven fields, in this order:

```text
schema_version, job_id, destination, prepared_sha256,
import_id, domain_revision, poststate_sha256
```

Version is exact int 1 (not bool); destination exactly 'user'; job_id/import_id/prepared_sha256/poststate_sha256 exact lowercase SHA-256; revision exact B._revision schema {schema_version,inventory_sha256,context_sha256,domain_id}, typed version 1/full digests. Job/raw approval/AUTH/home/transaction/confinement/lock/owned provenance are transitively bound through exact prepared_sha256 and independently rederived preparation, never independently supplied completion fields.

Define `clean_poststate` deterministically, with exact ordered keys `{inventory, context_surfaces, domain_revision}` from independently rederived `prearm.expected_after`, not sampled arbitrary current data. `poststate_sha256 = C._sha(E._json_bytes(clean_poststate))`. This binds the full logical selected afterstate; original/owned physical bindings and no-journal proof are separately mandatory, not claimed authenticated by that hash. No reference/blob field or canonical snapshot is added. Expected-after's persisted journal state remains 'active' describing prearm: never rewrite it to 'absent' or treat its journal_blob as evidence a journal still exists after cleanup.

Proposed pure `C._derive_private_completion(prepared_raw, plan, original_job, load_blob)` calls the existing `_decode_prearm`, enforces first writing USER/empty original prefix, and derives this seven-field object/bytes with E._json_bytes. Its decoder compares exact typed fields and all references against this derivation. Reuse this one seam for preflight, persistence and closed readback. Raw hashes use C._sha on actual E._json_bytes outputs; m._hash remains typed structural comparison/revision machinery, never a substitute raw-file digest. Preserve exact raw approved/prepared bytes, including whitespace.

Bounds stay PLAN_BYTES=64 MiB, MAX_DOMAINS=256, JOB_BYTES=1 MiB, AUTH_BYTES=16 KiB, ready protocol cap, `_EVIDENCE_BYTES=32*PLAN_BYTES`, existing MAX_ITEMS/MAX_NODES/MAX_STRING and strict JSON duplicate-key/nonfinite/type checks. Completion metadata uses `_EVIDENCE_BYTES`, not JOB_BYTES for its full inventory derivation; summary still passes JOB_BYTES preflight. No new smaller raw-plan/baseline cap. Snapshot inventories are derived once, not copied into a new large persisted envelope.

Every other state refuses: sequence skip/bool, altered immutable job field, reordered/incomplete prefix, committed-without-prepared, A1+orphan committed file, U2 missing receipt/blob, extra domain/temporary/blob, any inverse/history/readiness phase. Do not adopt or repair. Syntactically valid, fully rehashed data proves consistency only; actual owning controller must produce provenance before any production U2 admission is enabled.

## 4. Smallest independently safe dependency cuts

### Cut C5.1 — pure derivation and clean-postproof extraction, production gate retained

**Files:** modify C/B only; create `T/test_user_store_private_completion.py`. No M/core/producer edits.

Write failing tests for seven-field derivation, typed/key/reference/order/limit failures and shared exact baseline derivation; implement `_derive_private_completion` using existing codec. Factor B:842–860 into proposed `_validate_clean_user_poststate` returning read-only derived facts. It freshly uses `_read_armed_domain`, external authority, ALL original baselines, public C2 ['user'], physical checks, exact inventory/context/revision, actual marker bytes/parsed marker, `_snapshot` graph and original/owned pins. Require exact invocation prepared bytes, not merely any valid claim. Route old publisher through this extraction, unchanged result/failure ordering.

Pure future U2 decoding may be tested with synthetic input, but `_read_forward_inputs`, the production completion reader if present, all authority/controllers and old finalizers MUST still reject U2 until C5.2 supplies positive world/persistence/ownership together. Regression: valid alternate transaction/preparation plus recomputed summary/receipt hashes, unchanged root pins, and changed inner owned claim must reach the intended production phase rejection, not stale-hash failure. No speculative provenance grant.

Future RED → minimal implementation → focused GREEN + unchanged publication/prearm/owned/active/C1/C2/importer controls; parent independent full → SPEC → QUALITY. This cut is not completion acceptance.

### Cut C5.2 — retained-owner first-USER completion, one atomic reviewed composition

**Files:** C/B; new test module above. Preserve old public/private signatures and default behavior.

1. Extract C's existing owning generator into proposed `_owned_domain_prearm_body` retaining ALL early C1 checks, creation provenance, private lock and checked canonical context. Preserve the old outward context's exact prepared-byte yield. The shared internal body may carry invocation-local original facts to the two fixed wrappers so they can compare against the actual controller's captured job/authority/owned identities; no writer accepts that constructible carrier from callers or treats it as a capability. Keep unconditional actual creation-chain/owned-pin lifetime checks inside the shared generator's retained canonical scope. Move phase-specific authority/same-prearm exit checks into fixed wrappers, still inside that scope.
2. Existing `_owned_domain_prearm` wraps that body and performs its SAME current A1 finally checks on success/error. New `_owned_first_user_completion` wraps the same body, accepts identical locators only, and has no caller callback/owner map/status/reader/skip arguments. On normal body return it freshly executes `_validate_clean_user_poststate`, persists completion, validates exact U2/clean world, then exits. On body failure before completion it does not write a receipt; lifetime guards and explicit fail-closed error remain. No body result is used as proof.
3. Factor B's one canonical execution body (current 805–863) into proposed `_publish_first_user_held`; two fixed wrappers select the old owner or `_owned_first_user_completion` internally. New entry `_publish_and_complete_first_user` takes exactly the existing publisher's request keywords. It always starts pristine C1/empty prefix/writing USER; arbitrary extra arguments refuse. Shared code still executes exactly one guarded core and actual active callback. No duplicated canonical writer, caller-selectable owner, or public completion callback.
4. Inside new owner's normal-exit branch, repeat independent external/retained authority and exact held preparation before any private write. Compare preparation with the invocation's captured raw bytes AND owned rows/initial authority from the actual shared controller, not a new constructible tuple. Use the extracted fresh clean-postproof; never run `_fresh_owned_prewrite` here.
5. Preflight committedraw and exact sequence-2 summaryraw before IO; ensure current A1 summary/prepared/retained raw authority exactly equal this invocation. Use `_exclusive` for immutable `domains/user/committed.json`; it flushes/fsyncs file and directory. Create `.job.json.completing` exclusively using `_exclusive`; `os.replace` to job.json; `_fsync_directory(jobpath)`. Existing prepared/blob writes are never repeated or changed. No canonical IO mutation/recovery/annotation rewrite.
6. Enable the new fixed completion reader and `_revalidate_completion_authority` only with this controller. Read back exact committedraw, summaryraw and preparedraw against invocation expectations, then independently decode/derive all references and U2. Repeat full clean-postproof using the same shared algorithm with the fixed completion authority acquisition (internal reader binding only); canonical acquisition remains real and read-only. Recheck original/owned pins, external assertion/raw originals and retained authority. Do not merely accept a self-consistent substituted U2 claim.
7. New wrapper finalizer requires the exact U2 terminal bytes and fresh completion authority/owned pins on normal success; partial IO/error never counts as terminal. Return only AFTER this and both actual contexts' normal exits: same observation fields as old result except `status='published-recorded'`, `job_private_state='applying-user-committed'`. This is proposed internal output, not a completed job or reusable capability. Old API keeps exactly `published-unrecorded`/`applying-prepared` and ARMED retry refusal.

Independent plan review passed with two cautions made explicit acceptance criteria: preserve publication-phase tracking across the extracted body AND owner-context exit, including a postcleanup helper failure before it returns. Keep every exception branch explicit: shared creation-chain/pin checks always run; the old wrapper retains its A1 checks; the new wrapper must neither apply A1 closure to partial completion nor convert an exception into successful U2 completion. Fault tests must cover helper-before-return and owner-exit failures, not only successful helper return followed by private IO failure.

Do not expose shared-body internals as a writer grant. A caller can construct every NamedTuple or call a private pure function; only real wrappers own provenance and run checks. No fresh lock reacquisition or reverse acceptance/configuration lock under canonical ownership. Retaining existing checked FD context proves its lifetime; do not claim repeated fstat without changing the actual core API (not authorized here).

### Private failure boundaries (required in C5.2)

- Before committed creation: A1 and canonical clean poststate; fail explicitly unrecorded, no false success/replay. Postcleanup error never invokes rollback/recovery/delete.
- During immutable committed write/fsync: incomplete/orphan file with A1 is unsupported; preserve it and block retry. Even complete receipt with A1 is a known fail-closed partial, not adopted.
- After committed fsync/before temporary summary, during temporary write/fsync, before replace: A1+extra receipt/temp refuses. No cleanup/repair.
- After summary replacement/before directory fsync or readback: U2 may be complete but this invocation reports IO failure; reread-only classification can recognize structural closure, no automatic success/adoption or reentry. After fresh readback/final guard failure preserve U2/canonical state and refuse success.
- Fault after readback or at context normal exit: never return success before exit. An existing fully valid U2 is not authorization for a second canonical call. Unknown partial history waits for separately reviewed guarded classification, possibly C6; C5 here is not full recovery.

## 5. Concrete integration acceptance (proposed tests, not executed)

Use `PrivateCompletionTests` in the new module; borrow module-qualified helpers from `test_user_store_transition_publication`/`test_user_store_owned_execution`, not imported TestCase classes or discovered inheritance. RED must identify missing intended seam, not fixture/import failure. Repin all outer/inner hashes for deeper negatives; keep stale-digest negatives separate.

| Proposed method | Required real assertion |
| --- | --- |
| `test_real_first_user_completion_retains_actual_contexts` | Actual new publisher, actual C1/prearm/core/active callback/cleanup/postproof → immutable committed+summary → exact fresh readback → normal context exit. Instrument actual lock FD lifetime through write/fsync/readback/postproof/exit; no synthetic marker/tuple acceptance. |
| `test_bookkeeping_is_canonical_and_source_readonly` | Snapshot clean canonical target bytes, full inventory/context/marker and source producer tree at bookkeeping entry/exit; equality throughout bookkeeping, no second core/recover/annotation/projection write. Original prearm/raw blobs unchanged; existing ready identical/absent ready absent. |
| `test_17mib_exact_original_crosses_completion` | Real C1-authorized exactly 17 MiB padded original through actual new publication/persistence/fresh U2 reader byte-for-byte; assert shared 64 MiB/256 defaults and separate over-limit refusal before effects. |
| `test_closed_reader_and_every_partial_boundary` | P0/A1/U2 positives only at supported gates; every real exclusive write/flush/fsync/replace/directory-fsync/readback boundary fault yields listed known state, no falsecomplete/replay/adoption; old C1/forward/active/default importer controls stay strict. |
| `test_exact_invocation_not_different_selfconsistent_claim` | Substitute valid repinned preparation/transaction, committed/summary, baseline/context or owned child claims while original roots unchanged; intended exact-invocation/independent derivation/pin gate fails, no incidental stale hash masks test. |
| `test_original_and_assertion_substitution_refuse` | Exact-byte alternate original path in mutable job, substituted external/retained assertion, wrong action/home/job/hash/version; independent AUTHv2 asserted original remains binding. Include postclean and between-private-write/readback substitutions; preserve canonical poststate, no success. |
| `test_explicit_retained_copy_resume_is_distinct` | Pristine C1 resume with explicit retain-true and missing/changed regular original can publish+record exact retained bytes; apply and retain-false refuse. Symlink/FIFO/aliased original never silently treated as ordinary drift. A1/U2 resume entry still refuses without effects. |
| `test_all_source_and_foreign_journal_guards_survive_completion` | Real source-only and pending destination foreign core journals at preentry, actual active callback, and postclean/private boundaries. Callback restores only own payload; postclean preserves canonical outputs but refuses completion/success; foreign subtree bytes/inodes untouched. Include raw handoff/config-owner/current receipt/reference-only/origin/root drift with meaningful producer fixtures. |
| `test_old_api_defaults_and_untrusted_arguments` | Old 12 publication methods remain controls; old exact result keys/state and ARMED refusal. New entry refuses supplied result/status/view/prepared/owner/callback/skip flags, nonempty prefix, project/zero targets. Zero-target refusal no marker/scaffold/journal. |

## 6. Deferred gates and execution handoff

C5.2 QUALITY's nonblocking docstring clarification is assigned to the next progression slice: change `_publish_and_complete_first_user`'s shorthand `no resume` to `no progressed-job resume/adoption/progress loop`. Acceptance must preserve explicit pristine-C1 retained-copy `action='resume'` positives and A1/partial/U2 reentry refusals. This is a documentation correction, not new resume support; defer it rather than edit runtime files during the independently executing final suite.

Only after a legitimate job-owned U2 producer/controller exists may a later reviewed cut admit completed-prefix readers and next-domain preparation, completed B + active A composition, project publication and progress/resume loops. They must independently validate full prefix preparation/committed records, real original-derived world and creation provenance; no broad skip-verification flag. Clean lost-return annotation is a separate positive proof/controller cut, not implied by new receipts. Future zero-target progress uses independent original C2 no-write graph; no synthetic marker/scaffold/journal. Do not expand C6–C11 here.

Canonical immutable normal receipts remain domain-qualified and distinct from private completion. Keep all producer source files unchanged during migration. Later separately explicit valid current receipt-backed bookkeeping remains permitted WITHOUT canonical payload reapplication: E:2587 recovers before receipt lookup, E:2609–2616 matching receipt is no-op; extensions:902–917 validate real current binding, :938–960 perform later draft bookkeeping. This slice never calls those writers or relaxes migration source pins. Option A trusts verified current source metadata/endpoints, not tamper-evident history; no terminal marker/generation/global fence after annotation loss.

Planner 6, links 2/3/4/5, 13-field prearm, canonical schemas 4/2/3, guard 1, ready 1 stay unchanged. No multi-directory atomicity, power/kernel/storage durability, hostile-ancestor-rename protection or native Windows/macOS claim. Frozen baseline `84ecd483fac30e8204264d4e73fb2f6f404a29f5` and tool `ee3a8275ddeb3e8e4647cceb6a817114188a8252` remain immutable; final paired performance gate unchanged, no timing collection now.

Future commands only, from `/home/sean/Code/skills` (not run in this planning task):

```sh
fixture_home=$(mktemp -d /home/sean/.hermes/cache/scratch/u01-private-completion.XXXXXXXX)
env -u PLUGIN_ROOT -u PLUGIN_DATA -u CLAUDE_PLUGIN_ROOT -u CLAUDE_PLUGIN_DATA \
  HOME="$fixture_home" USERPROFILE="$fixture_home" PYTHONDONTWRITEBYTECODE=1 \
  UV_OFFLINE=1 UV_CACHE_DIR=/home/sean/.cache/uv TMPDIR=/home/sean/.hermes/cache/scratch \
  timeout 900s rtk uv run --no-sync python -m unittest discover \
  -s tests/session-learning -p 'test_user_store_private_completion.py' -v
```

For unchanged controls replace pattern with `test_user_store*.py`; parent independent full uses `test_*.py`, same fresh environment/setup and timeout. Expected GREEN: all selected tests pass, not an asserted count. Missing cached runtime/new denial stops; no installs/network/retry via another launcher. Parent independently executes full and SPEC then QUALITY per cut, verifies raw diff/staged scope excluding AGENTS, and owns any later report/ledger/commit. No tests/imports/probes/CLI/network/baselines/timing or staging were performed here; only this new plan was written. Remaining approval is plan/seam review, not a new user lifecycle/persistence policy decision.
