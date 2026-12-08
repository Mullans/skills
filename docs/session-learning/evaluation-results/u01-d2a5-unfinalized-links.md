# U01 D2a5 — committed-but-unfinalized historical links

## Outcome and scope

Implemented read-only association of actual committed operations whose draft bookkeeping was interrupted. No source draft is finalized, rewritten, reconstructed, or replayed. Pending input retains `disposition: pending`, `accepted: null`, and `review_reason: null`, including after separately approved single-domain imports and exact retries.

Task base: `45936e77e42533044db5a3d8dbc8bfd4fc0dbc01`. The bounded D2a5 slice passed parent verification and sequential independent SPEC then QUALITY review. Parent-owned plan/ledger and pre-existing AGENTS edits were outside the worker implementation. No core engine, extensions, hooks, normal writer, or backend files were changed. Frozen prior reports and benchmark/baseline revisions were not changed or timed.

## Protocol

- Plan schema is **6**; old plans, including schema 5, require regeneration and review.
- Completed local/project/current links retain schemas **2/3/4**, their tags, and their established semantics.
- New links use schema **5**, `acceptance_state: "committed-unfinalized"`, `input_revision: {protocol: "producer-json-record-v1", sha256: <producer revision>}`, and one closed family:
  - `legacy-local-incoming-v1`: schema-2 shape plus `association: "incoming-private-v1"`, actual private-partition `canonical_domain`, `canonical_directories`, and `staging_binding`. Canonical binding is null. Existing partition-qualified receipt/results remain incoming data; held/mapped/remapped/split outcomes need explicit review.
  - `legacy-project-retained-v1`: mapped schema-3 shape plus actual project `canonical_domain`, `canonical_directories`, and `staging_binding`. Canonical binding is null. Requires the explicit verified source checkout and its real normal receipt. Retained-project review only; no publication or unknown-origin pending hold shortcut.
  - `current-retained-v1`: schema-4 shape plus the three new state/input/family fields. Both authorities require source mappings. Current local canonical records remain in the ready shared user store; project records remain in their actual project domain. Retained-only review; no incoming migration/copy/hold/remap/split.
- New handoff tags are exactly `legacy-unfinalized-creation-v1`, `legacy-unfinalized-confirmation-v1`, `current-unfinalized-creation-v1`, and `current-unfinalized-confirmation-v1`.
- Directory identities use existing `{path, device, inode}` shapes; staging bindings use `{root, directory_identities}`. The authority-routing guide documents exact family-specific shapes.

The public existing `engine.canonical_record_sha256(original)` computes the producer revision over the unaltered parsed pending object, preserving key insertion order, indented JSON/default ASCII escaping and the trailing newline. It is deliberately not the planner's compact/sorted `_hash`. Raw SHA pins separately bind observed file bytes. Fresh whitespace-only observations can keep producer identity; a previously reviewed plan still becomes stale. Key-order/content/metadata edits cannot reuse a prior receipt as input proof. No synthetic `draft.accepted`, accepted-body reversal, or accepted preimage exists, including transiently: shared parsers receive separate derived operation inputs.

Exact legacy five-field and current eight-field wrapper checks, current prepared-1 binding and optional guard-1 context identity, legacy optional bare-hash guard, operation recipe, manifest schema/origin, paths/types, supported creation/confirm subset and exact actual-domain normal receipt result sets/fingerprints are required. Reference-only evidence remains independently typed/signal/raw-bound and never expands receipt results. Present legacy pending endpoints add bounded componentwise nofollow reads, directory pins, final rereads and checkout identity checks. The latter rejects checkout replacement even if the original canonical directory is moved into the replacement checkout.

Observed wrapper reasons must be one of the three allowed acceptance reasons and are pinned. Their original authorship is **not** authenticated: reason is outside the manifest fingerprint and operation recipe. Pending review_reason stays null. A changed reviewed wrapper invalidates its existing plan; a fresh different allowed observed reason can be explicitly acknowledged without claiming tamper-evident history.

## Actual producer fixtures and controls

The new test file uses existing full archived-runtime factories from `84ecd483fac30e8204264d4e73fb2f6f404a29f5`, separately imported in a child interpreter, and the actual current runtime. A test-only fault at `review_draft` interrupts the real `accept-draft` CLI entry after canonical commit/normal receipt publication. The process exits 1 with the expected interruption error. Fixtures independently assert:

1. Producer-returned saved revision equals that producer's hash of the present pending record.
2. Both equal the persisted handoff draft SHA and the current public producer-hash calculation.
3. The normal receipt exists in the actual canonical domain, while pending/null bookkeeping remains untouched.

This succeeds for legacy/current × local/project × creation/confirmation/mixed confirmation, including a Unicode observation and independent evidence absent from receipt results. No positive pending fixture is made by reversing accepted metadata.

Coverage includes API and actual plan/validate CLI byte/directory immutability; default unreviewed/incomplete controls; explicit legacy local hold/remap/split; current/project retained-only reviews; missing/wrong-domain/wrong-partition/filename/op/fingerprint/results/schema receipts; malformed wrappers, partial-current envelopes, paths, guards, bindings and recipe operations; valid edited pending content with a recomputed content fingerprint; metadata and key-order edits; ordinary pending with no handoff; handoff without receipt; unknown legacy project pending; symlinks/directory replacement/mixed snapshots; out-of-destination source journals; and old-plan-5 rejection.

Existing current-domain negative and backend controls are reused against real interrupted fixtures. Additional legacy controls cover reference drift at initial validation, under lock, inside transaction validation with rollback, and retries with stale and fresh destination tokens. Positive separately approved different-ID imports and exact retries preserve original pending/wrapper/canonical/reference/normal-receipt bytes for all legacy/current × local/project combinations. New retained source journal checks do not suppress association pins while the existing exact owned-destination transaction validates its outputs. No backend journal waiver changed.

## Executed verification

All runs used `/home/sean/Code/skills`, scratch-isolated matching HOME/USERPROFILE **before imports**, scrubbed `PLUGIN_ROOT`, `CLAUDE_PLUGIN_ROOT`, `PLUGIN_DATA`, `CLAUDE_PLUGIN_DATA`, and:

```sh
PYTHONDONTWRITEBYTECODE=1
UV_OFFLINE=1
UV_CACHE_DIR=/home/sean/.cache/uv
TMPDIR=/home/sean/.hermes/cache/scratch
```

Normal CLI subprocesses use explicit fixture root/home/data, raw unfiltered JSON and 15-second bounds; archived/interruption fixture subprocesses are bounded at 30 seconds. No network, dependency installation, live home-store operation, push, benchmark, or timing experiment was performed. No new tool denial occurred; no previously denied source extraction or ancillary launcher was retried.

Observed RED runs:

- Initial real interruption matrix: one unittest with **12 failing subtests**, all at the expected unresolved-handoff blocker before implementation. All producer revision and actual commit assertions had passed before that failure.
- Legacy directory identity test: **1 failure**, because identical directory replacement initially did not stale the plan.
- Legacy checkout replacement preserving the canonical directory: **1 failure**, because the mixed-root snapshot initially had no blocker.

Intermediate integration runs exposed fixture-only mismatches (the completed-only reason-negative test did not apply to observed pending reason, independent evidence naming differed, and incoming legacy sources have no `path` field). Tests were adapted to the actual closed shapes/trust boundary rather than weakening production validation. An earlier full integration run passed **637 tests** before the final additional controls.

Final focused command:

```sh
rtk uv run --no-sync python -m unittest discover -s tests/session-learning -p 'test_user_store_unfinalized_links.py'
```

Actual result: **Ran 23 tests — OK; exit 0.**

Final standard full command:

```sh
rtk uv run --no-sync python -m unittest discover -s tests/session-learning -p 'test_*.py'
```

Actual result: **Ran 640 tests — OK; exit 0.**

`git diff --check` also passed. These are functional results, not performance evidence.

## Changed files

- `plugins/mullans-productivity/skills/session-learning/scripts/session_learning_user_store_migrate.py`
- `plugins/mullans-productivity/skills/session-learning/references/authority-routing.md`
- New `tests/session-learning/test_user_store_unfinalized_links.py`
- Minimal version assertions in `test_user_store_historical_links.py`, `test_user_store_project_origins.py`, `test_user_store_historical_patches.py`, `test_user_store_migration.py`, and `test_user_store_current_links.py`; the latter's existing real CLI interruption control now asserts the disjoint proven state and pending/null/revision invariants.
- This new report.

## Limits and remaining work

This is current-metadata association, not historical-byte/reason authentication, current acceptance, source recovery/finalization, import authorization, readiness publication, or a new retrieval/history authority. Ordinary pending with no observed handoff stays ordinary; no qualifying link is invented. Unsupported/unproven states and journals remain blocked for designated recovery.

Queued multi-current-domain coordinator handling and its private effective-terminal index remain the later approved plan step; that index must not claim source accepted metadata was rewritten.

## Independent acceptance

The parent independently executed the full isolated standard suite: **640 tests passed in 226.669s**, exit 0, with clean whitespace verification. Independent SPEC review traced the producer input serialization, qualified normal receipt/domain checks, disjoint family review semantics and all-family journal coverage, and independently executed all **23 focused tests**, exit 0. Subsequent independent QUALITY review found no confirmed security concerns, logic errors or regression defects and returned no suggestions. QUALITY relied on its own static/contextual review and the separately attributed parent/SPEC execution evidence; it did not rerun tests. Runtime code did not change after either review.

This accepts only the bounded read-only committed-unfinalized subset. It is not source recovery/finalization, a completed migration coordinator, readiness publication, performance acceptance or release. Parent ledger/commit handling records that limited acceptance; the user-owned `AGENTS.md` remains excluded.
