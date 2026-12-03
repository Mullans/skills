# U01 coordinator C2: pure committed-prefix validation

**ACCEPTED — bounded C2 after remediation cycle 1.** The historical 698-test passes below
predate a confirmed SPEC compatibility gap and are not C2 acceptance. The
raw-plan cap correction and its new execution evidence are recorded separately
below; parent independent full verification and sequential SPEC/QUALITY have passed.

## Scope and lineage

Repository implementation over accepted C3a HEAD `ac4b927608c61b25eddc230b49cba0b8297e1979`. This is new C2 evidence; `u01-coordinator-c2-transitions.md` remains an unchanged historical blocker report. Accepted C1/C3a reports and frozen baseline/benchmark artifacts were not edited. Parent-owned ledger acceptance is recorded separately; this report does not claim the later coordinator workflow.

Implemented only the planner's pure transition seam, new transition tests, and the queued preparation-topology characterization. No new backend publication adapter, coordinator loop, transaction ownership/recovery, history, readiness, CLI, live migration, installation or remote operation is implemented or exercised here.

The cap remediation additionally changes only C1's existing `PLAN_BYTES` and
`MAX_DOMAINS` aliases to derive from shared internal constants in the planner
module. C1's accepted effective values remain exactly 64 MiB and 256 domains.
No accepted C1/C3a report or preparation-topology change is rewritten by this fix.

## Exact implemented API and limited proof schema

Internal Python API in `session_learning_user_store_migrate.py`:

```python
_validate_transition(original_raw, approved_plan_file_sha256, transition, *, home_dir)
```

`original_raw` must be immutable `bytes`, at most 64 MiB, inclusive. C1 and C2 both derive this coordinator-only bound from `COORDINATOR_PLAN_MAX_BYTES = 64 * 1024 * 1024` in `session_learning_user_store_migrate.py`; C1 retains its existing patchable `PLAN_BYTES` alias and C2 its `_TRANSITION_MAX_PLAN_BYTES` alias. The supplied lowercase raw-file SHA-256 must match those **actual bytes before parsing**, not a serialization of a caller's parsed dictionary. Strict `_json` parsing rejects duplicate keys/nonfinite constants; canonical JSON checks also refuse nonfinite parsed numbers. Planner schema remains exactly version 6, with its existing fields and supported historical families. The explicit home must match. No new cap is applied to public `build_plan` or `validate_plan`.

The in-memory transition has exactly these fields:

```text
schema_version: exact integer 1 (not bool)
kind: "committed-prefix-v1"
completed: list of destination names, exactly a prefix of domain_order
baselines: mapping of EVERY declared destination name to its ORIGINAL C3a envelope
```

`domain_order` is `user` followed by project names in ascending ASCII order, including zero-target domains. At most 256 domains are accepted, from shared `COORDINATOR_MAX_DOMAINS = 256` through C1's existing `MAX_DOMAINS` alias and C2's `_TRANSITION_MAX_DOMAINS` alias. This replaces C2's unaccepted 1024-domain observation limit with C1's unchanged existing bound; it does not add permission or publication authority. The completion list cannot exceed that exact order; skipping, reordering, repetition or unknown names refuse. There are no caller postinventory, fresh-snapshot override, source exemption, inflight-transaction, inverse-state, history or readiness fields. Unknown fields/versions/kinds refuse. Explicit `None`, empty or partial baseline views refuse rather than selecting live acquisition.

Each C3a baseline envelope remains exactly:

```text
{schema_version:1, destination, store,
 files:[{path:original-store-relative, raw:bytes}],
 context:[{path:original-root-relative, raw:bytes|None}]}
```

The shared baseline verifier checks complete original inventory/root/parent/layout topology, revisions and every original raw-file/context hash or explicit absence. Complete original inventory proves child absence; all pinned context names have explicit preimages. This validator does not accept a sampled current poststate as an original view. Transition input maps are copied; output contains only immutable values.

Success returns `_ValidatedTransition`, an immutable named tuple with exactly:

```text
original_raw: bytes
approved_plan_file_sha256: str
domain_order: tuple[str, ...]
completed: tuple[str, ...]
authorization: "not-granted"
```

This is a validated read-only observation, **not external human authorization and not publication permission**. C1 external authorization-v2 remains separate. No backend consumes this result yet. C3b must independently revalidate under actual ownership before publication; C4/C10 must explicitly extend the limited proof schema for owned inflight/inverse states rather than pretending those states are already supported.

## Guard composition

The existing planner validator is split into closed envelope validation, fresh acquisition, snapshot comparison, and original review validation. Public `validate_plan(plan, *, home_dir)` keeps its signature, return schema, incomplete-review behavior and identity-only destination comparison. It still refuses the unchanged original plan after an actual first-domain import.

The transition path acquires a fresh plan from **real current sources and all domains**. It never calls public validation on a rewritten plan. All original source inventory, operational files, receipt collisions, blockers, records, receipts and historical links stay checked. Raw pending inputs retain the producer's insertion-order `canonical_record_sha256` proof through the existing historical parser; planner `_hash` is not substituted. Result and reference-only endpoint pins survive even when today's lesson no longer mentions the historical reference. Current canonical-domain qualification and original checkout/canonical-directory identities stay in those existing checks. Source-only canonical journals still block. No blocker strings are subtracted; no journal is treated as owned in C2.

Original review, source-versus-retained duplicate decisions, usage preservation, typed graph mappings, historical outcomes and retained-only nonpublication review are checked against the verified **original** retained files. Newly imported IDs cannot become original duplicates. Shared C3a preparation derives full prospective graph/installed-version/projection/serializer/index/catalog/marker/pointer outputs once from original preimages and approved payloads. Each completed writing domain's fresh **complete** inventory and context must equal that exact deterministic state; marker presence alone is insufficient. Pending domains remain the full original baseline. A canonical source may also be a destination only when pinned old endpoints/receipts remain original and additions/derived/context are exact enumerated outputs.

Zero-target domains stay exact baseline, even when listed completed: no marker is derived or written for them. Their original graph and projections are validated with the same closed original byte view, without allowing preparer's derived repairs. This specifically refuses a zero-target orphan index while preserving public identity validation's established separate behavior.

These are read-only checkpoint observations, not filesystem isolation, hostile-rename protection, OS lock ownership or continuous monitoring. No temporary plan, destination restoration, fixture stash or alternate canonical writer is used to make validation succeed.

## Historical synthetic evidence (before cap remediation; not acceptance)

All launchers created scratch HOME/USERPROFILE before imports; scrubbed `PLUGIN_ROOT`, `PLUGIN_DATA`, `CLAUDE_PLUGIN_ROOT`, `CLAUDE_PLUGIN_DATA`; set `PYTHONDONTWRITEBYTECODE=1`, `UV_OFFLINE=1`, `UV_CACHE_DIR=/home/sean/.cache/uv`, and `TMPDIR=/home/sean/.hermes/cache/scratch`; used cached `rtk uv run --no-sync`. Producer subprocess fixtures retain explicit root/home/data directories and bounded timeouts. No dependency/network/install operation was needed.

- Initial RED: discovery of `test_user_store_transitions.py` ran 4 tests and failed at the explicit missing `_validate_transition` assertion (18 assertion failures across subcases). This was the intended missing-feature boundary, not an import/environment failure.
- First GREEN: those 4 tests passed after the split validator and real first-domain transition were implemented.
- Additional semantic RED: the zero-target orphan-index test failed because the initial seam accepted a preparer's repaired empty graph. The closed as-is zero-target graph check fixed that failure. A simultaneous duplicate-fixture setup failure was corrected by marking the actual existing original records as reviewed duplicates before identity validation; it was not claimed as feature RED.
- Regression found and fixed: the first preparation/migration/import control run ran 86 tests, with 35 errors from the new frozen dataclass under the existing `importlib` fixture loader (module intentionally absent from `sys.modules`). Replacing only the result carrier with immutable `NamedTuple` preserved existing import behavior. The unchanged 86 controls then passed.
- Fixture corrections were limited to using actual producer configuration locations, the actual `recover_acceptance(..., home=..., data_dir=...)` signature, and lowercase supported project names. These setup failures are not reported as missing-feature REDs.
- Latest focused discovery: **15 transition tests passed**, using `python -m unittest discover -s tests/session-learning -p test_user_store_transitions.py -v` under a 120-second command bound.
- Preparation/migration/import controls: **86 passed**, using `python -m unittest test_user_store_preparation test_user_store_migration test_user_store_import -q` under a 300-second bound. The new preparation topology test directly repins malformed inventory revisions and asserts invalid root kind, missing parent directory, duplicate entries, and unsupported nesting under no-filesystem-read guards; old raw-digest mismatches cannot mask those boundaries.
- Final combined focused/control gate after explicit-`None`, copied-input/immutable-result, and additional typed graph/JSON cases: **101 passed**, using `python -m unittest test_user_store_transitions test_user_store_preparation test_user_store_migration test_user_store_import -q` under a 300-second bound.
- Full isolated `test_*.py` discovery: **698 passed, exit 0**, both before and after the final test-only refinements, using `python -m unittest discover -s tests/session-learning -p 'test_*.py' -q` under a 900-second command bound. Two nonfatal `zle` option messages appeared in each captured full-suite output; their provenance was not independently diagnosed. Unittest reported no failures/errors.

The new tests include a valid separately C1-authorized raw plan with two real destinations; capture original closed baselines before a **real existing first-domain transaction**; retain original raw bytes and sources; prove public identity validation still refuses while C2 accepts the exact prefix and pending other-domain baseline. Additional actual normal-producer cases cover local and project source=destination different-ID additions, current completed plus real committed-before-bookkeeping links, historical reference-only evidence no longer mentioned by the current lesson, raw/producer pending hashes, receipt/wrapper/configuration/owner drift, checkout and canonical directory replacement, source-only journals, and later explicit receipt-backed bookkeeping that succeeds normally but invalidates the original migration transition.

Negative cases additionally cover changed/missing canonical, index, catalog and marker bytes; arbitrary extra outputs/context/journals; caller postinventory fields/current poststate masquerading as baseline; stale raw approval of equal parsed JSON; original duplicate decisions after commit and a differing original source disguised with retained payload; incomplete review, malformed publication booleans/versions/unknown fields, graph/provenance/relationship/compatibility/usage violations; original inactive projection despite current file removal; explicit missing preimage/context views; fixed-prefix and cap/type refusals; and zero-target false-marker refusal. Transition helpers assert full relevant bytes and directories unchanged around success and refusal.

## Cap remediation: actual RED and GREEN

The confirmed gap was a valid exact raw original accepted by C1's existing
64 MiB gate but rejected by C2's former 16 MiB gate. Calling the latter an
in-memory proof bound did not make the stages compatible. The fix only shares
the existing coordinator limits and leaves all validation logic unchanged.

Two new tests live in `test_user_store_transitions.py`, without importing a
`TestCase` class into discovery:

- `test_c1_authorized_large_exact_raw_plan_accepts_empty_prefix` constructs a
  real reviewed two-destination plan padded with valid JSON trailing whitespace
  to exactly 17 MiB, pins the actual raw SHA-256, and calls real C1 `prepare_job`
  with a separate external authorization-v2 file naming the original plan path,
  explicit apply/resume actions, quiescence and retained-copy consent. It checks
  exact retained plan/authorization bytes, independently revalidates both
  authorized actions, and then requires C2 to accept the same immutable original
  bytes and empty valid prefix. Complete fixture snapshots prove C1 only changes
  its private operational subtree and C2 writes nothing. Original parsed plan,
  original file, retained raw file, absent canonical stores and not-granted
  observation authority remain asserted. No C1 validation or JSON parser is
  mocked, and no domain transaction is needed for this empty-prefix regression.
- `test_coordinator_limits_share_accepted_defaults` asserts the shared defaults
  are exactly 64 MiB/256 and that both stages' existing aliases derive from them.
  Existing cap/type, digest, original-review, baseline and prefix controls remain
  unchanged, including actual over-cap refusal.

All following commands used a new scratch HOME equal to USERPROFILE before
imports, the same four scrubbed plugin variables and offline/cache/bytecode/TMPDIR
settings documented above. No dependency changes, network, live actions,
benchmark or ancillary hash/AST/compile probe was run.

| Gate | Actual result |
| --- | --- |
| RED, transition discovery before production edit | 17 tests, exit 1: the large-plan test reached C2 after successful real C1 preparation/authority checks and errored with `invalid transition original raw bytes or cap`; the shared-default test errored because the new shared constant did not yet exist. All other transition tests passed. |
| GREEN, same transition discovery after minimal constant/alias edit | 17 tests passed, exit 0 |
| C1 `test_user_store_coordinator.py` discovery | 25 tests passed, exit 0 |
| `test_user_store_preparation.py` discovery | 17 tests passed, exit 0 |
| `test_user_store_migration.py` discovery | 35 tests passed, exit 0 |
| `test_user_store_import.py` discovery | 34 tests passed, exit 0 |
| Full isolated `test_*.py` discovery after code/test edits | 700 tests passed, exit 0 |

Transition command: `rtk uv run --no-sync python -m unittest discover -s tests/session-learning -p test_user_store_transitions.py -v`

Each control used the same discovery form with its exact filename and `-q`.
Full command: `rtk uv run --no-sync python -m unittest discover -s tests/session-learning -p 'test_*.py' -q`

The transition command bound was 180 seconds, each control bound 300 seconds,
and the full-suite bound 600 seconds. These are safety timeouts, not performance
evidence. These remediation runs reported no failures, errors or warnings after
the fix, and the captured full-suite output contained no `zle` messages. The
earlier worker-reported nonfatal messages are left historical and undiagnosed.
The parent's separately reported pre-fix 698-test pass likewise does not resolve
the pre-fix SPEC gap. No accepted report, ledger, parent plan, AGENTS file,
backend, core engine or hook is modified by the remediation.

## Remaining integration gates

C3b ownership/publication adapter, C4 exact pre-armed journals/recovery, C5 multi-domain orchestration including the own-A/foreign-B combined in-transaction case, and C6–C11 history/readiness/rollback/CLI are not claimed. Physical topology/lock-inode enforcement remains C3b; native platforms, live-host behavior, system/power-loss durability and performance are unverified. No timing comparison or benchmark conclusion is made from unittest output.

## Independent acceptance

The parent independently executed the final isolated full standard suite: **700 tests passed in 237.528s**, exit 0, with clean whitespace verification. Independent SPEC re-review inspected the shared limits, actual cross-stage 17 MiB regression and original guard composition and returned PASS. Subsequent independent QUALITY static review found no confirmed security concerns or logic defects and returned PASS; its acceptance-recording suggestion is incorporated here. Neither reviewer reran tests or claimed the parent's execution as their own. Runtime code did not change after those reviews.

This accepts only exact-raw-plan-bound read-only committed-prefix validation and the shared limits/topology regression coverage. It grants no external approval or publication permission and establishes neither coordinator execution nor live initialization, migration, readiness, rollback, installation or remote actions.
