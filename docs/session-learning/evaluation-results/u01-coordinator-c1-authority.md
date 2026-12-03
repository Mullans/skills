# U01 coordinator C1 — exact authority and private job preparation

## Result and scope

**ACCEPTED — bounded C1 after remediation cycle 2.** Parent independent final
execution and sequential fresh SPEC/QUALITY review passed. The historical 663-test/22-coordinator/
35-migration passes below did not establish original-plan-location authority:
QUALITY confirmed that mutable `job.original_plan_path` could redirect inspection
and action revalidation to an exact copy after deletion of the actual original,
even when retained-copy resume permission was false.

The cycle-2 fix changed only the coordinator, its new test file and this then-
unaccepted report. Earlier readiness changes remained untouched. External
authorization v2 independently asserts the normalized absolute original path;
mutable progress cannot define it. No C2 execution or lifecycle policy was added.

Implemented C1 only, on runtime lineage `86222c1` / reviewed design HEAD
`c667c1be5335e02df40865b02955b3cf1adbe356`. The independent acceptance below
applies only to this private preparation slice, not the complete coordinator.

Owned new files (including the original C1 work):

- `plugins/mullans-productivity/skills/session-learning/scripts/session_learning_user_store_coordinator.py`
- `tests/session-learning/test_user_store_coordinator.py`
- `docs/session-learning/evaluation-results/u01-coordinator-c1-authority.md`

The fresh readiness-gap fix also modifies only these existing files:

- `plugins/mullans-productivity/skills/session-learning/scripts/session_learning.py`
- `plugins/mullans-productivity/skills/session-learning/scripts/session_learning_user_store_migrate.py`
- `tests/session-learning/test_user_store_migration.py`

The engine edit names its existing 1,024-byte readiness limit and substitutes
that constant in the same bounded read and length comparison. The planner edit
checks raw readiness length against that constant before its existing strict
JSON parser. C1 aliases the same constant for initial marker and retained-blob
reads. Engine acceptance, duplicate-key policy, schema checks and read bound
remain unchanged; no parser framework, writer or normalization policy changed.
No backend, hook, guide, plan, ledger, or accepted evaluation artifact was edited.
`AGENTS.md` was already user-dirty;
the parent-owned ledger also became dirty during this task. Neither was touched
or staged here. No installation, live migration, initialization, publication,
push, benchmark, or real-store cleanup was performed.

## Implemented API (Python only)

- `prepare_job(*, plan_file, approved_plan_file_sha256, authorization_file, home_dir)`:
  full request/review/location preflight, stable private-base ownership, exact
  immutable plan and external authorization copies, initial directory bindings,
  optional exact existing-readiness preimage blob, and atomic prepared `job.json`.
  Returns `{job_file, job}` after read-back validation. Exact complete prepared
  retries perform full validation without file/content/inode/mtime changes.
- `inspect_job(*, home_dir, job_id)`: read-only, closed typed-envelope and
  cross-binding validation, full retained-plan validation against current source
  and destination state, directory identity and strict selected-job layout checks.
  Returns `{job_file, job}`. Observation is not authority and does not repair,
  reset, or accept progressed C2+ states.
- `revalidate_authority(*, home_dir, job_id, approved_plan_file_sha256,
  authorization_file, action)`: read-only revalidation of a separately supplied
  external assertion against the exact stored assertion and approved digest.
  Returns `{inspection, original_plan_status}`; status is `exact`, `missing`, or
  `changed`, privately in the return value. This method checks authority for an
  action; it does not execute apply, resume, or rollback. Missing/changed original
  bytes can authorize resume only with the explicit retained-copy permission.
  Apply/rollback authority still requires the exact original. Read errors,
  symlinks, nonregular inputs and cap violations fail closed, not via fallback.

There is no start/apply/resume/rollback execution entry point, future empty API,
CLI, domain preparation adapter, canonical transaction, history lookup/activation,
source bookkeeping, readiness publication, or rollback implementation in C1.

## Authority and private protocol

The approval identifier is exact lowercase 64-hex raw SHA256, validated before
file lookups. JSON-equivalent but byte-different plan input is not approved.
The planner's full `validate_plan` gate is reused, including review, records,
receipts, source identities, destination context and historical links. Backend
`_digest` supplies the shared exact identifier gate. The backend's file request
wrapper is not used to reread or normalize retained bytes: it is not the full
planner validation gate and reads a file without C1's explicit byte cap.

Authorization input is a JSON **file**, with exactly these ten v2 fields:
`schema_version` (integer 2, not boolean),
`kind` (`reviewed-multidomain-migration-v2`), `approved_plan_file_sha256`,
`job_id`, `home`, `original_plan_path`, `actions`, `review_reference`,
`quiescence_acknowledged`, and `retain_exact_copy_for_resume`.
The original path is an independently asserted normalized absolute string,
validated through the existing nofollow path contract; it is never silently
normalized into an assertion. Preparation compares its actual plan input to that
assertion before private mkdir/ownership. Inspection derives the expected original
from retained validated authorization and rejects differing job metadata before
using that metadata as a path. Action revalidation requires the independently
supplied external assertion's exact retained raw bytes and SHA256, and observes
the externally authorized original path. An alternate exact copy cannot redirect
observations with either retention setting or either original-presence state.
Missing/changed originals permit only explicitly retained-copy resume; apply and
rollback still require the exact authorized original. Prototype v1 assertions,
including raw retained old jobs, fail closed with explicit regenerate/review
guidance, as do missing original-path assertions. No upgrade, autofill, runtime
countersignature or original-identity renaming is performed. The job envelope
remains v1, the plan remains v6, and the deterministic job namespace, normal
canonical protocols and prepared marker are unchanged.

Its exact validated bytes are retained, and their independent raw SHA256 is
bound by `job.authorization_sha256`. Actions are a nonempty unique subset of
`apply`, `resume`, `rollback`; preparation requires explicit `apply`. Review
reference must be nonblank; all-writer quiescence must be literal `true`; retained
copy permission must be a literal boolean. Consent is never generated from
validation, plan/job hashes, stored progress, or normal receipts. Revalidation
cannot substitute `jobs/<id>/authorization.json` for the external assertion or
silently widen/change that assertion.

Private location is fixed under the explicit home:

```text
.agents/session-learning/migrations-v1/
  jobs/<deterministic-job-id>/
    approved-plan.json       # exact approved raw bytes
    authorization.json       # exact validated external assertion bytes
    job.json                 # atomic C1 prepared observation
    blobs/<raw-sha256>       # only when an existing ready preimage exists
```

The job ID is exactly the planner's canonical sorted-compact hash recipe over
`['session-learning-coordinator-v1', approved_raw_sha256, normalized_explicit_home]`.
It is a private namespace, not consent, a normal receipt, or a domain import ID.
No future domains/history/controls/rollback files or empty placeholders are made.
All declared destinations, including zero-target domains, are recorded user-first
and then in ascending ASCII order, using actual planner-supported names.

Initial job fields follow the approved closed envelope: phase `prepared`, integer
sequence zero, pending domains with separate forward and inverse null hashes,
absent history, unchanged readiness with explicit preimage/null postimage, and
not-requested rollback with reverse domain order. Existing ready bytes are
validated with the engine-owned 1,024-byte cap and C1's existing strict JSON/schema
checks, then retained in a private blob without rewriting the marker. The original
C1 implementation incorrectly allowed schema-valid padded markers through 4,096
bytes; the initial suite did not cover this compatibility gap. Absent
ready/canonical stores remain absent.

Bindings record absolute paths and device/inode for home, existing operational
parents/base/jobs/job, legacy source root, declared project/source checkouts,
canonical and retained canonical roots, and actual canonical/coordinator lock
roots. Missing targets record explicit null identities plus the nearest existing
parent identity and exact prospective scaffolding list; no canonical scaffolding
is created. Existing preflight identities are compared again after lock acquisition.
Private job/base directory replacement is rejected even when exact files are
copied into a replacement directory. Normalized overlaps/nesting, source/private/
canonical/publication collisions, physical aliases, symlink components, nonregular
inputs and multiply-linked authority/private files are refused. Existing settings,
errors siblings, ancestor permissions and all domain inventories remain untouched.

Ownership uses an OS flock on the **actual stable private base directory inode**,
not the engine's local-authority route to the global canonical user store. Lock
contention fails explicitly. This serializes cooperating coordinators, not old
or normal writers: explicit all-writer quiescence remains a human responsibility.

## Concrete bounds

Byte limits are checked before JSON parsing/read completion; over-limit input is
rejected, never truncated, normalized, implicitly replaced, or accepted via a
fallback. Retained plan format remains the existing planner format.

| Constant | Limit |
| --- | --- |
| `PLAN_BYTES` | 64 MiB, exact original/retained plan bytes |
| `AUTH_BYTES` | 16 KiB, external/stored assertion |
| `JOB_BYTES` | 1 MiB, generated/stored job |
| `READY_BYTES` | Alias of engine `USER_STORE_READY_MAX_BYTES`: 1,024 bytes, existing readiness marker/blob |
| `MAX_DEPTH` | 64, new-envelope traversal depth |
| `MAX_NODES` | 100,000, new-envelope nodes including mapping keys |
| `MAX_STRING` | 4,096 characters, new-envelope strings/path inputs |
| `MAX_ITEMS` | 4,096, per-container items, binding roles and directory entries |
| `MAX_DOMAINS` | 256 declared destinations, including user |

Authorization/job envelopes reject duplicate JSON keys, nonfinite constants and
numeric overflow, missing/unknown fields, wrong container/value types, bool-as-int
versions/identities/sequences, and unsupported versions. A conservative generated
job representation is also capped **before** any private mkdir/lock effects; its
actual post-mkdir representation is checked before file creation. Existing plan
schema compatibility is delegated to the existing planner, not rewritten here.

## Actual test evidence

Every launch used a fresh scratch `HOME=USERPROFILE` before imports; explicitly
cleared `PLUGIN_ROOT`, `PLUGIN_DATA`, `CLAUDE_PLUGIN_ROOT`, `CLAUDE_PLUGIN_DATA`;
and set `PYTHONDONTWRITEBYTECODE=1`, `UV_OFFLINE=1`,
`UV_CACHE_DIR=/home/sean/.cache/uv`, and
`TMPDIR=/home/sean/.hermes/cache/scratch`. All tests used cached project
`rtk uv run --no-sync python -m unittest` from `/home/sean/Code/skills`.
No installs, network fallback, denied historical launcher/probe retries, or new
coordinator CLI claims were used.

Actual RED/GREEN sequence:

1. First `test_exact_authority_and_private_location` RED asserted the intended
   coordinator module/API was absent. That first discovery also picked up 34
   imported fixture-class tests; fixture imports were subsequently made module-
   qualified, so later discovery contains only coordinator-owned tests.
2. Exact authority/private preparation GREEN: one coordinator test passed.
3. `test_retained_copy_resume_authorization` RED asserted the intended authority
   revalidation API was absent; implementing it produced two passing tests.
4. Additional adversarial tests exercised closed schemas, drift/preflight,
   symlinks/FIFOs, overlaps, ordering, no-write inspection, permission/layout and
   payload tampering. An initially invalid uppercase project-name fixture was
   corrected to the actual producer-supported lowercase name (not a runtime fix).
5. Generated-job cap ordering and multiply-linked input REDs were observed, then
   fixed and GREEN. Separate external-assertion and preflight-directory-swap REDs
   were observed, then fixed and GREEN. The first swap fixture accidentally left
   an unknown legacy-layout sibling; moving it outside the inventoried layout
   established the intended missing identity-check RED before implementation.
6. A copied private job-directory replacement produced the intended identity RED;
   adding actual private jobs/job bindings produced GREEN.
7. A source-checkout canonical-root binding RED was then observed separately
   from its checkout-root binding. Explicit source canonical and actual project
   lock-root roles produced GREEN and reject equal-byte canonical directory
   replacement without source/canonical writes.
8. Original C1 focused discovery: **19 tests passed**, before the readiness-size fix.
9. Original C1 complete `tests/session-learning`, selector `test_*.py`: **659 tests
   passed**, before the readiness-size fix. Earlier intermediate full runs passed
   657 and 658 tests before the additional identity cases. These historical passes
   did not establish readiness-size compatibility.

### Fresh SPEC readiness-size repair evidence

Tests were added before production edits. Both RED launches used the reproduction
environment below, with the appropriate module pattern and `-k ready_size`:

- Coordinator RED: **3 tests, 7 failures**. Fresh reviewed 1,025-, 2,048- and
  4,096-byte schema-valid padded markers were accepted by both the direct `_ready`
  helper and public preparation API. The direct helper test isolates its actual
  bound from the planner, so the planner fix cannot mask an unfixed C1 reader.
  The seventh failure showed a retained 1,025-byte blob reached a later byte
  comparison instead of failing at the shared read cap.
- Planner RED: **1 test, 3 failures**. Fresh complete reviewed plans incorrectly
  remained complete with 1,025-, 2,048- and 4,096-byte schema-valid ready markers.
  The 1,024-byte positive and engine false-above-cap controls already passed;
  those are characterization, not claimed engine feature REDs.
- After the minimal shared-constant repair, full focused coordinator discovery:
  **22 tests passed**; full focused migration discovery: **35 tests passed**.
- Complete standard discovery, `test_*.py`: **663 tests passed** (exit 0).
- The valid 1,024-byte case verifies public preparation/inspection, exact raw
  marker and private preimage preservation, and unchanged full source/canonical
  inventories. Oversized API cases verify refusal before private-base creation
  and ownership, plus unchanged node metadata and source/canonical inventories.
  Planner cases independently rebuild/review/validate each fresh marker and
  verify raw marker, fixture bytes and directory inventories remain unchanged.

These are implementer execution results, not acceptance. At this historical
checkpoint parent revalidation, SPEC rereview and QUALITY were pending. No benchmark was run and
no zero-overhead or performance claim is made.

### Fresh QUALITY original-location authority repair evidence (cycle 2)

All launches used the same isolated pre-import environment and standard cached
runner described above. No denied historical probe/launcher was retried.

1. Before any production authorization fix, added the exact-copy substitution
   regression using the then-supported prototype fixture. Standard coordinator
   discovery with `-k original_location_metadata` ran **1 test, 8 failures**
   (exit 1): both inspection and revalidation incorrectly succeeded for all four
   retention/original-presence combinations. External assertion bytes were left
   unchanged; only job path metadata was intentionally changed after copying the
   approved plan. Inventories were captured after tampering and compared after
   each call.
2. Updated the synthetic external assertion factory explicitly to v2 and added
   tests for normalized absolute path/type/nofollow validation, actual input vs
   asserted-path mismatch before mkdir/ownership, every missing field, extra
   fields, obsolete assertions/jobs, and exact/missing/changed observations with
   all three actions and both retention values. Existing cross-home/job/hash/
   actions/schema controls and all readiness-size tests remain present.
3. Minimal independent binding implementation: focused discovery **25 passed**;
   complete standard discovery **666 passed** (both exit 0).
4. Added an explicit missing-original-field regenerate/review diagnostic check.
   Standard discovery with `-k original_location_assertion_preflight` produced
   **1 test, 1 failure** (exit 1): generic `invalid authorization fields` did not
   satisfy the approved regeneration guidance. Extended only that obsolete-input
   rejection to include absent original-path assertions.
5. Final exact runtime/tests: standard coordinator discovery **25 passed**;
   complete standard `test_*.py` discovery **666 passed** (both exit 0).

The regression inventories include private, source and canonical nodes, modes,
device/inode identities, mtimes and regular-file bytes, without following links.
Valid retained resume continues using retained exact approved bytes while reporting
the authorized original as missing/changed accurately. False retention blocks
despite an available alternate exact file. No source, canonical, readiness,
bookkeeping, execution API, CLI or shared limit change is part of cycle 2.
No elapsed-time or performance conclusion is claimed. These are remediation-worker
results, not independent acceptance; the subsequent parent execution and fresh
SPEC then QUALITY results are separately attributed below. No further blocker
was found by those final reviews.

Reproduction command (replace only the pattern with `test_*.py` for full):

```bash
fixture=$(mktemp -d /home/sean/.hermes/cache/scratch/u01-c1-reproduce.XXXXXXXX) &&
env -u PLUGIN_ROOT -u PLUGIN_DATA -u CLAUDE_PLUGIN_ROOT -u CLAUDE_PLUGIN_DATA \
  HOME="$fixture" USERPROFILE="$fixture" PYTHONDONTWRITEBYTECODE=1 \
  UV_OFFLINE=1 UV_CACHE_DIR=/home/sean/.cache/uv \
  TMPDIR=/home/sean/.hermes/cache/scratch \
  rtk uv run --no-sync python -m unittest discover \
  -s tests/session-learning -p 'test_user_store_coordinator.py'
```

## Ordering and failure limits

New private directories use 0700; new files use 0600 (supported POSIX), without
chmod of existing user directories. Immutable payloads use exclusive nofollow
creation. File fsync and parent-directory fsync precede advancement. Prepared
`job.json` is fsynced as an exclusively created temporary file, renamed atomically,
and followed by parent-directory fsync. The live lock directory is never renamed.
Tests observe actual open flags/fsync/rename order and inject exclusive-create,
file/directory fsync, rename, and post-rename-parent-fsync failures. Actual I/O
errors propagate; none is converted to success or ignored.

An I/O failure may leave only private scaffolding, a partial selected job, a
`.job.json.preparing`, or a complete visible prepared job after rename. Partial
job payloads are refused without overwrite, reset, or automatic cleanup. A failure
before any job exists may be retried using existing scaffolding. A complete
visible prepared job after a reported fsync failure can be recognized only by the
same full read-only validation and exact retry checks. Sources, canonical stores
and readiness stay unchanged on every tested fault path.

These are **process-interruption checks with the kernel/filesystem alive**, not
power-loss, kernel-crash, storage-failure or hostile concurrent-rename proofs.
The unchanged canonical core lacks directory-fsync guarantees. No native Windows
or macOS behavior is claimed. C2–C11 behavior, genuine interrupted canonical
transactions, history loss/activation and rollback remain unimplemented, not
implicitly proven by this C1 suite.

## Independent final acceptance

The parent independently executed the complete isolated standard suite on the
final authorization-v2/readiness-corrected code: **666 tests passed in 231.918s**,
exit 0, with clean whitespace verification. Fresh independent SPEC review
inspected the external original-location binding and separately executed all
**25 coordinator tests and 35 migration tests**, both exit 0. Subsequent
independent QUALITY re-review confirmed that the original-path bypass was fixed
at its authority root, found no confirmed security or logic defects or
regressions, and returned no suggestions. QUALITY independently checked the diff;
it relied on the separately attributed parent/SPEC test execution and did not
claim another test run. Runtime code did not change after these approvals.

This accepts only C1 Python preparation/inspection/action-authority validation
and its narrow shared-readiness correction. It does not authorize or implement
canonical migration, readiness publication, history activation, resume/rollback
execution, a coordinator CLI, installation or remote actions. No performance
acceptance, native-platform behavior or power-loss durability is established.
