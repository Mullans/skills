# U01 C4b.2b.i — shared original capture, owned-claim codec, private writer

Status: **ACCEPTED for the no-canonical-effects C4b.2b.i prerequisite**, after parent execution and sequential independent static SPEC/QUALITY on the reviewed `51f98b3833cba5f63c298186842c0c4169c400da` base. Production nonempty-owned acceptance, physical creation provenance, held canonical ownership, publication and recovery remain **false / not implemented**.

## Exact scope and APIs

Only implementation artifact changed:

- `plugins/mullans-productivity/skills/session-learning/scripts/session_learning_user_store_coordinator.py`

New artifacts:

- `tests/session-learning/test_user_store_owned_scaffolds.py`
- This report.

No B/import, M/migrate, engine/core, hooks, CLI, existing tests, plans, ledger or AGENTS edits were made by this implementation. AGENTS was already dirty at entry. A parent-owned ledger change was also visible at final status inspection; it was not read or modified here. Nothing was staged or committed.

### Shared original capture

`_capture_original_prearm(*, original_raw, approved_plan_file_sha256, transition, home_dir, destination, job_id, authorization_file, action)` returns `_OriginalPrearm(inputs, plan, job, baselines, identities, prepared)`. Its maps are copied private observations, not capabilities. It performs the original forward authority, exact raw equality, clean empty-prefix C2, original C1 binding, physical source/context/readiness and ALL-destination real baseline acquisition/comparison, C3a preparation, ALL-candidate confinement, and actual nofollow preimage-FD checks before returning. It does not require the canonical root/target parents to exist and makes no directories or locks.

`_fresh_prearm` remains the old-signature wrapper. It additionally requires the original canonical lock root and EVERY candidate parent to exist, including ineffective candidates, and returns the old five-item tuple. `_persist_domain_prearm` retains both the initial preflight and repeated preflight under its actual private `_ownership`, exact no-write retry and partial-layout refusal. No postscaffold original capture or live fallback was introduced.

### Shared pure closure / codec

- `_closed_binding_claims` factors the existing closed binding-shape validation. The old `_binding_claims` retains its live absent-parent path safety checks around that shared codec.
- `_lexical_path` rejects invalid absolute spellings without normalization repair or IO.
- `_original_directory_facts` combines original C1 existing/nearest-parent anchors, exact absent-role scaffolding and validated ALL-domain original inventories/context.
- `_scaffold_paths(plan, job, baselines, destination, prepared)` derives deterministic parent-first minimal missing ancestors for effective nonnull outputs and their actual lock confinement: USER store versus project ROOT. It checks ineffective candidates too, but no-op guards/absent deletes require no directories. Transaction metadata and irrelevant default directories are excluded. No current existence/stat/binding sampling supplies ownership facts.
- `_owned_lock_binding` validates exact required owned rows `{path, device, inode, parent_path, parent_device, parent_inode}`: strict nonnegative integer identities, normalized absolute string paths, exact closure/order/uniqueness, unchanged original C1 anchors and linked parent-created records, with alias/contradiction refusal. Created-root lock identity is derived only through its required original-absence chain. These remain **claims**, not proof of creation or a held FD.
- `_evidence(..., *, owned_directories=())` is the same production evidence derivation, extended privately for representational claims. It still uses closed C3a preparation/postinventory, original before inventory, exact journal/effective backup indices, both ALL-original-baseline manifests, and INITIAL C1 maps in both expected worlds.
- `_derive_closed_prearm(raw, plan, job, load_blob)` is the one factored pure decoder/rederivation shared by production empty evidence and nonempty representational tests. It rederives the full envelope and every referenced blob.

**Production stage gate is unchanged:** `_decode_prearm` explicitly rejects any nonempty `owned_directories` BEFORE calling `_derive_closed_prearm`. `_read_forward_inputs`, B's journal/active validators and M's active entry consequently still reject those representations. No flag, phase exception, selected-tree projection, old-layout widening or active-proof expansion was added.

Schema wording clarification for parent review: the actual accepted `_PREARM_FIELDS` set contains **13**, not 14, top-level fields. This cut preserves that exact original set, ordering and default serialized bytes; it does not invent an extra field to satisfy the plan's numeric wording. The independent complete expected-byte test explicitly enumerates the original field set.

### Shared private persistence

`_write_prearm_files(*, home, jobpath, plan, job, value, blobs)` is the extracted single IO body called by the fully preflighted owning wrapper. It does not reacquire ownership, accept a lock capability/skip flag, or create canonical paths. Order remains:

1. Validate all serialized evidence/summary/references in memory; include the initial-ready blob union.
2. Immutable blobs, then exclusive prepared file.
3. Fsynced exclusive temporary summary, atomic `os.replace`, directory fsync.
4. Strict `_read_forward_inputs` exact readback.

Existing 0700/0600, single-link/nofollow/hash checks, 64 MiB original plan and 256-domain bounds remain. Evidence metadata is not narrowed to JOB/AUTH envelope limits. Partial layouts are neither repaired, adopted nor deleted.

## Executed TDD and verification

All runs used `/home/sean/Code/skills`, fresh scratch HOME and USERPROFILE **before imports**, all FOUR plugin root/data variables unset, `PYTHONDONTWRITEBYTECODE=1`, `UV_OFFLINE=1`, `UV_CACHE_DIR=/home/sean/.cache/uv`, scratch TMPDIR, `PYTHONPATH=tests/session-learning`, cached `rtk uv run --no-sync python -m unittest`. No dependency install, network, live-home/store access, CLI smoke, benchmark, historical denied probe, hash/AST/compile launcher or alternate denial route was used.

| Run | Actual result |
| --- | --- |
| Initial new-module RED | 11 tests, 16 assertion failures and 1 test-spy AttributeError; missing capture/closure/writer seams. |
| Corrected intended RED (before production edits) | 11 tests, 17 failures, no errors; behavior assertions require original capture without canonical parents, minimal original-fact closure, shared codec and owning-writer extraction. |
| Initial GREEN | 11 tests passed. |
| Additional behavioral RED | 13 tests, 1 failure: an absent delete incorrectly required the absent lock root despite no effective output. |
| Corrected closure plus initial stable controls | 203 tests passed. |
| Expanded independent expected-byte check | 13 tests, 1 expectation failure: test manifest map order was not the original codec's sorted destination order. Corrected the fixture expectation, not production bytes. |
| Focused new-module GREEN | 13 tests passed. |
| Final new module + unchanged stable C1/C2/C3a/C3b/prearm/active/guarded-core/import controls | **203 tests passed**. |
| Final `discover -s tests/session-learning -p 'test_*.py'`, timeout 600s | **810 tests passed**, actual runner output `Ran 810 tests in 286.703s`, `OK`, exit 0. |
| `rtk proxy git diff --check` | Clean, actual exit 0. |

Stable control modules were `test_user_store_coordinator`, `test_user_store_transitions`, `test_user_store_preparation`, `test_user_store_transition_import`, `test_user_store_prearm`, `test_user_store_active_transition`, `test_user_store_guarded_transactions`, `test_user_store_import`, plus the new module. Full discovery also retained planner/current/unfinalized-link, ordinary core/recovery and all other existing controls.

The new tests verify:

- Real C1 absent USER and project canonical roots, retained real context/source bytes, ALL-original-baseline acquisition and exact comparison, real target descriptor observations, frozen caller raw/views, and fail-on-call canonical/private writers/locks/recovery during read-only capture.
- Missing/extra/partial original views refuse before live fallback/capture or writer use. Source drift refuses. Existing-root and missing-target-parent old persistence restrictions remain.
- Pure USER/project lock-root closure, exact minimal paths, no stat/lstat/exists/open/mkdir or baseline acquisition in the pure phase, original rather than appeared-current directories, ineffective candidates and all-candidate constraints.
- Exact typed, ordered, anchored owned claims and rejection of duplicates, incomplete closure, extra fields, malformed paths, bool/negative identities, replaced parent claims, aliases and contradictory original bindings.
- A structurally valid nonempty representation under an EXISTING canonical root, followed by an isolated FORGED complete private ARMED fixture and newly appeared nested output parents with ALL original C1 role pins still unchanged. Directory modes/layouts, single-link private files, prepared summary digest and complete blob hashes are explicitly closed first. Production decode/forward and all existing B/M active entry checks reject at the nonempty-owned gate before the pure decoder or selected-world projection. This is a negative fixture, not a producer or committed proof.
- A genuinely C1-authorized exactly 17 MiB original through unchanged existing-root persistence and strict forward readback, exact stored raw bytes, independent original-format complete prepared bytes, both original manifests, full blob union/hash closure, candidate versus effective journal rows, preidentities and nonzero backup indices, unchanged ready/canonical state, and no-write exact retry.
- Production empty persistence actually calls shared original capture twice, shared closed codec, and extracted writer once. Real file/directory fsync and replace calls execute under observation. Existing private ordering/fault/nlink/layout corruption controls remain passing, as do early forward rollback rejection and original C1 authorized rollback controls.

## Explicit remaining limits

No canonical mkdir, exclusive-creation provenance collector, private-to-canonical FD controller/yield, positive prewrite acquisition, active owned-root check/callback, core execution, publication/readiness/history/progress, cleanup, recovery or project lifecycle was implemented. No fake committed project receipt or relaxed USER-first selection is used. The pure project test is only closure/lock selection from a real original C1 and closed C3a preparation.

Historical directory identities absent from original C1 are not invented. A missing child below an originally existing directory without a C1 identity anchor fails closed rather than sampling today's inode. Owned codec acceptance alone never proves a newly nested parent was exclusively created; the unchanged production rejection is mandatory until cut ii atomically supplies actual creation plus B/M positive physical checks and real held contexts.

Interruption before durable complete prearm continues to mean fail-closed maintenance, not automatic intent recovery/adoption/deletion. No power-loss, native-platform or hostile ancestor-rename guarantee is claimed. Creation and ownership cut ii remains a separately scoped implementation and review gate.

## Independent acceptance

Parent independently executed the final full isolated suite: **810 tests passed in 285.685s**, exit 0, with raw whitespace verification also passing. Independent static SPEC inspected actual source/tests/evidence and returned PASS, including exact accepted field-set/byte compatibility and the absence of an admitted-output gap in current producer paths. Subsequent independent static QUALITY returned PASS with no confirmed security or logic defects. Neither reviewer ran tests/probes or claimed another actor's execution. Runtime code was unchanged after these verdicts.

QUALITY's suggestion remains binding on cut ii: actual exclusive creation provenance, retained actual checked-lock contexts and positive B/M physical-world checks must land atomically before production nonempty-owned rejection can be removed. Pure codec acceptance or unchanged root-role pins cannot replace those checks. This acceptance enables no creator/controller, ownership capability, publication or recovery.
