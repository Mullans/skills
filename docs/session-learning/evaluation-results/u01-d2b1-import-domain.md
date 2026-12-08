# U01-d2b1 — single-domain canonical graph import backend

## Outcome and boundary

The bounded single-domain backend passed sequential independent SPEC and QUALITY re-reviews after the first-publication and inactive-prospective-view corrections. Parent independently executed the final combined suite: **565 tests passed in 119.730s**, exit 0, with clean diff whitespace. The reviewers used static inspection plus that executed controller evidence; neither a previously denied launcher nor any substitute test route was run or counted as executed. Final quality verdict was `passed: true` with empty security, logic and suggestion lists. This accepts D2b1 only, not the coordinator, full migration, readiness publication or performance.

Implemented and exercised a **Python-only per-destination backend**, exposed as
`session_learning_user_store_migrate.import_domain(...)` and implemented in
`session_learning_user_store_import.py`. This is not the multidestination
coordinator, a released migration workflow, or permission for a live migration.
The CLI still advertises only `plan` and `validate`.

No ready marker is written; no legacy file/directory is removed or rewritten;
no legacy acceptance receipt is copied, replayed, or re-signed. Existing normal
maintenance restrictions, canonical record versions, guard-v1, and acceptance
operation recipes are unchanged. Frozen reports/benchmarks and parent-owned
ledger/plan are outside this change.

## Approval, API, and ownership contract

```python
result = import_domain(
    plan_file=private_reviewed_plan_file,
    approved_plan_file_sha256=externally_supplied_exact_raw_file_sha256,
    home_dir=explicit_private_home,
    destination="user",  # or an explicitly reviewed named project destination
)
```

These four arguments are mandatory. Missing/wrong/nonliteral/malformed SHA256,
malformed protocol, incomplete review, unsupported data, or stale complete
source/destination/context snapshots refuse before mutation. The exact file
hash is checked again under canonical ownership and during transaction
validation; validation success and a calculated digest never establish human
consent. The backend receives an explicit caller assertion of approval; it
cannot itself prove a human made that assertion.

The existing full planner/validator rechecks every reviewed destination, all
source bytes/directories (including operational files), historical associations,
and pinned projection context before mutation and under the chosen canonical
lock. Only an actually owned new user-store directory's absent-to-directory
transition is accounted for when acquiring that lock. Other inventory/context
changes are not waived. Failed operations remove only owned new empty parents;
unrelated files, populated directories, and recovery journals are retained.

Local lock owner/confinement/recovery root is the resolved shared user store;
its transaction store is the same store. Project lock owner/confinement/recovery
root remains the project root, with the project canonical transaction store.
There is no widened home/filesystem transaction root, cross-directory
coordinator publication, or global atomicity claim.

The adapter observes source freshness repeatedly but **does not fence old or
uncooperative binaries**. Actual cutover still requires quiescing every source
writer, including capture/activity/diagnostics, not just canonical writers.
Other destinations are observed but not locked as a multidomain unit.

## Complete prospective validation

The existing body of `validate_store` is factored into private
`_validate_store_snapshot`, shared by ordinary public validation and import.
The public validator keeps its readiness and store-existence gates before this
seam, including the `_preloaded` path. Internal validation does not reacquire
writer locks.

Import supplies the complete prospective lessons/evidence/cases snapshot and
prospective derived index/catalog bytes. This reuses full normalization,
canonical structure, evidence privacy/causality identity, provenance closure,
relationships/conflicts/history/supersession, equivalence, recovery fingerprint,
authority, version compatibility, and projection checks rather than cloning a
partial graph validator. Approved payload objects are serialized unchanged;
validation's compatible normalized copies are not substituted for them.
An active project target with literal `publish_approved: true`, an approved
dynamic payload naming exactly `AGENTS.md` or `CLAUDE.md`, and pinned current
context (absent or regular-file bytes) also authorizes the deterministic standard
index pointer needed by that target. The existing `_instruction_pointer_block`
renderer is reused. Absent files are created; pointer-free plaintext receives an
append preserving **every original prefix byte**, including CRLF, trailing
newlines/spaces, non-ASCII text, and missing final newline. A valid existing
pointer is unchanged and omitted from the transaction. Untargeted standards,
arbitrary files, unapproved/unpinned targets, static/workflow projections, and
automation/enforcement authoring gain no new authority.

The complete shared validator receives the proposed instruction-byte surface
view before mutation, with projection checking still enabled; its postwrite
invocation reads actual files. Invalid prospective pointer output and missing
static projections still refuse before any publication.

Normal maintenance still refuses new evidence. Fresh imported local data remains
unready/inaccessible through ordinary readiness-gated operations. The existing
empty initializer, including explicit empty recovery, refuses the populated
unready import rather than interpreting the import marker as readiness.

## Import marker protocol

The controller explicitly approved recognizing only this new destination-local
namespace in the strict migration destination layout:

`<canonical-store>/.import-completions/<import_id>.json`

Schema 1 has exactly:

- `schema_version`: literal integer `1`;
- `namespace`: `session-learning-import-completion-v1`;
- `import_id`: lowercase 64-character SHA256 identity;
- `approved_plan_file_sha256`: exact externally approved raw plan-file SHA256;
- `targets`: sorted unique `(type, id)` entries, each with exactly `type`, `id`,
  and `payload_sha256`.

Import identity is the canonical JSON SHA256 of namespace, approved raw-file
SHA256, and selected destination name. Target payload SHA256 uses the planner's
canonical JSON hash (`sort_keys=True`, compact separators, ASCII escaping,
nonfinite values forbidden), not source file formatting. Marker reads are
bounded to **1 MiB**, with a maximum of **2000 target entries**; writer-generated
markers pass the same protocol/cap before any mutation. Types, exact filename
identity, sorting/uniqueness, namespace, and digest syntax are checked. Unknown,
malformed, oversized, symlink, or nested entries remain blockers. The legacy
source layout does not admit this new metadata.

A project marker contains only these opaque identities and approved target
IDs/digests, never source partition/root/path names, review prose, drafts,
receipts, or original provenance. Full private historical material remains in
unchanged private sources and the private reviewed plan for the future
coordinator. Markers are neither canonical records nor normal acceptance replay
receipts; normal readers/audits do not interpret them as either.

**Historical semantics:** generic destination compatibility checks marker
protocol, not equality with today's surviving record bytes. Later legitimate
record updates or deletions do not invalidate the historical marker itself.
Own-import retry separately requires an exact expected current domain revision,
matching own marker, matching target payloads, source/context guards, exact
authorized post-inventory, and full current graph validation. A freshly supplied
current revision cannot waive unrelated extra marker/inventory changes or
unexpected instruction edits. For pointer creation/append, retry reconstructs
the deterministic append and verifies the recovered prefix against the original
pinned SHA256; an absent original permits only the exact renderer bytes. All
other pinned context remains unchanged. This requires no new marker fields,
approval fields, saved-plan changes, or schema/version changes.

## Transaction, revision, and retry/recovery semantics

Canonical additions, derived index/catalog, approved standard instruction
pointer bytes, and completion marker are one existing `apply_file_transaction`
change set under the normal project-root confinement/recovery root. All
validation happens before writes and again inside its rollback boundary. The commit validator compares
exact prospective raw-byte store inventory, excluding only the active
transaction metadata, plus source/other-destination/context guards. Out-of-store
changes must match the explicitly computed authorized project surface bytes;
those bytes are checked as expected post-context, not misclassified as store
inventory or waived as arbitrary context drift. Its narrow
owned-journal exception cannot waive unrelated destination layout drift.

Successful result:

```text
status: committed
import_id: opaque marker identity
domain_revision:
  schema_version: 1
  inventory_sha256: complete canonical-store inventory revision
  context_sha256: pinned context revision
  domain_id: hash of resolved domain root/store identity
```

The inventory includes directory entries, all canonical/derived/normal-receipt
files and **every import marker**. A later duplicate-only import adds a distinct
completion and changes this revision even when canonical bytes do not change.
Future rollback must use this import-domain revision, not guard-v1 canonical
record hashes alone.

An explicit retry supplies `expected_domain_revision=result['domain_revision']`
in addition to all original mandatory approval arguments. Exact checks return
`already-committed` without writes. Marker existence alone is insufficient;
missing/stale expected state refuses. Later updates, unrelated changes, or
additional import markers prevent the old exact-poststate claim. This is not a
resume/rollback CLI or a coordinator's lost-return discovery algorithm.

A hard exit while the core journal remains leaves a normally recoverable
transaction. The backend refuses that stale/interrupted snapshot without
performing recovery. Explicit normal recovery under the same lock/root rolls
back pointer creation/append, marker, and graph outputs together. Recovery can retain empty directories,
as existing transaction semantics do; a new reviewed inventory is then required.
A hard exit after the core transaction returns but before caller bookkeeping
leaves a discoverable committed marker and complete graph, with no journal.
The marker is not itself an instruction to recover or replay anything.

## Executed validation and RED/GREEN

Every launcher isolated `HOME` **and** `USERPROFILE` before Python imports,
scrubbed `PLUGIN_DATA`, `CLAUDE_PLUGIN_DATA`, `PLUGIN_ROOT`,
`CLAUDE_PLUGIN_ROOT`, and set:

```text
PYTHONDONTWRITEBYTECODE=1
UV_OFFLINE=1
UV_CACHE_DIR=/home/sean/.cache/uv
```

Fixtures and launcher homes were under `$TMPDIR` scratch. No dependency install,
network operation, live-home initialization/migration, commit, or push ran.
Tests used `rtk uv run --no-project python -m unittest ...`; actual CLI help used
unfiltered `uv run --no-project python ... --help`.

Actual checkpoints:

1. **RED:** initial five import tests ran before backend code. Six errors
   identified the missing `import_domain` API. During GREEN, fixture-only scope
   and project-pointer mistakes were corrected; no production policy was relaxed
   to accommodate them.
2. **GREEN:** initial five tests passed in **0.308s**. Coverage then grew through
   ordinary passing focused runs to 17 tests in **1.291s**.
3. First stable full relevant family: **548 tests passed in 118.205s**.
4. Additional adversarial inventory regression: valid JSON at an unrelated
   `lessons/unrelated.txt` path introduced during transaction writes. **RED:**
   `AssertionError: ValueError not raised` for the single targeted test. A first
   non-JSON probe already refused through projection-metadata validation; the
   JSON probe exposed that the owned-journal layout exception was too broad.
5. Exact prospective non-journal inventory checking fixed that defect.
   **GREEN:** **18 focused tests passed in 1.185s**.
6. Final stable full relevant family: **549 tests passed in 119.003s**.
7. Actual migration CLI `--help` exposed only `{plan,validate}`; `git diff
   --check` passed at the earlier stable checkpoint.

New focused tests exercise fresh full-graph/unready import, ready-user and
approved-project audit, unchanged source inventories, exact approved payloads,
partition-qualified remapping, held graphs and receipt outcomes, differing
same-ID source duplicate rejection, duplicate-only revision advancement,
malformed hashes/protocol/marker/layout/caps/symlinks, stale source/destination/
context, own lock-scaffolding drift, postwrite unrelated drift, ordinary
readiness refusal, and no-overwrite/no-usage-sum behavior.

Failure coverage includes a write failure after marker publication with owned
rollback, postwrite validation failure restoring an existing ready marker/store,
real separate-process hard exits (exit statuses **73** during writes and **74**
after core commit), same-root ordinary user/project recovery, stale-plan pure
refusal before recovery, and discoverable committed completion after lost return.
The subprocess calls wait/reap their owned children; no background worker is
launched. The full existing family also exercises ordinary maintenance's new-
evidence refusal, public readiness, graph/version/privacy/conflict/recovery
regressions, historical old-runtime plan/validate cases, and hook read-only
contracts. No claim is made that an independent reviewer ran tests.

The independent SPEC reviewer retracted its initial static PASS after tracing
the missing first-publication pointer support. Its runtime launcher was approval-
blocked and did **not** execute; that launcher was not retried or routed around.
The separately authorized isolated implementation tests below executed without
any new approval denial. One earlier text patch
failed because its context was ambiguous; no files changed, and the edit was
subsequently applied with unique context. Static language-server warnings about
these script imports/dynamic dictionary inference are not a completed static-
type-check result.

## First-publication correction: executed TDD and regression evidence

This correction removes the earlier existing-valid-pointer-only restriction;
that restriction did not satisfy the originally requested approved publication.
No frozen accepted report, benchmark source, test, or method was edited.

1. **RED:** three new complete reviewed-project cases executed before the fix,
   without preseeded pointers: absent `AGENTS.md`, existing non-ASCII/CRLF/plaintext
   `AGENTS.md`, and existing plaintext/no-final-newline `CLAUDE.md`. All three
   reached backend complete prospective validation and refused with the actual
   missing-pointer/missing-marker errors (**3 errors, 0.021s**). Planner
   `complete` was explicitly asserted first in each fixture.
2. **Minimal GREEN:** the same three cases passed (**3 tests, 0.228s**), including
   exact approved raw-plan preservation, unchanged full source inventory,
   actual public project validation, own exact retry, and unexpected instruction
   edit refusal with both original and freshly read current revision tokens.
3. Additional controls exercise empty pinned files, repeated trailing LF bytes,
   exact byte-for-byte append output, untouched untargeted standard surfaces,
   literal approval/pinned/name requirements, valid existing pointer transaction
   no-op, invalid prospective renderer output before writes, stale context/source
   pure refusal, source and unrelated-context drift during publication with full
   owned-output rollback, and normal project-root hard-crash recovery.
4. The crash test actually exits an owned/reaped bounded child with **status 75**
   after writing the pointer. It verifies that pointer, graph records, and marker
   were present with a journal; import refuses without recovering; ordinary
   recovery restores both originally absent and existing-plaintext instructions
   and removes marker/records/index/catalog together. Nonowned prefix bytes and
   complete source inventories remain unchanged.
5. An additional exact-retry adversary exposed a pre-existing insufficient check:
   an unrelated well-formed import marker plus a freshly supplied current token
   was accepted. **RED: 1 failure, 0.062s** (`ValueError not raised`). Retry now
   computes the exact authorized post-inventory from the original approved
   inventory and deterministic owned outputs, while keeping all other markers
   and existing raw-file hashes pinned. It cannot use the commit-only owned-
   journal exception. No marker/approval schema extension was needed.
6. **Final focused GREEN: 31 tests passed in 2.013s** (the prior 18 plus 13 new
   controls/cases). **Final complete relevant family: 562 tests passed in
   119.404s**, using unchanged discovery of `test_*.py` under
   `tests/session-learning`. An earlier full checkpoint also passed 562 tests in
   119.331s before the final explicit out-of-store allowlist tightening.

The former invalid-dynamic-plaintext test is now a missing **static** projection
refusal test: plaintext dynamic instructions are intentionally supported by this
fix, while static projection authoring remains outside authority. The complete
prospective validator control separately corrupts proposed pointer-renderer bytes
and confirms pure refusal before any output.

All correction runs used the same pre-import HOME/USERPROFILE isolation and
four-variable plugin scrub documented above, offline `rtk uv run --no-project`
unittest execution, bytecode disabled, scratch fixture homes, explicit fixture
home/data, and bounded owned subprocesses. No existing denied command was
retried; no network/install/live-store initialization/migration/cleanup, live or
repository instruction edit, commit, or push occurred. This is implementation
verification, not independent SPEC acceptance.

## QUALITY cycle 1 correction — inactive prospective projection scan

**Status: implementation verified; D2b1 remains unaccepted pending fresh SPEC
and QUALITY review.** This closes the confirmed cycle-1 static logic finding,
not the deferred coordinator/release scope below. QUALITY did not execute tests;
its finding was reproduced by these separately authorized implementation tests.
No previously denied reviewer launcher or ancillary inspection was retried.

The inactive/nonactive project branch of `_validate_delivery` previously read
only actual `AGENTS.md` / `CLAUDE.md`, ignoring the supplied prospective byte
view. An existing valid candidate with the permitted literal ID `index` and no
actual instruction file therefore passed prospective validation of a complete,
approved active-project import. Its newly generated standard pointer introduced
`session-learning:index`; actual postwrite validation then rejected too late.

The minimal correction consults the existing `dict[Path, bytes]` surface view
with exactly the dynamic branch's semantics: decode a present key as UTF-8,
including empty bytes, otherwise read disk with the original OSError handling.
No new view types/protocol, ID rename, marker-policy change, check disabling,
write authorization, or backend change was introduced.

Actual RED/GREEN execution:

1. **RED before the core edit:** three new synthetic tests ran in **0.124s**.
   The candidate-`index` import regression failed with
   `Expected 'apply_file_transaction' to not have been called. Called 1 times.`
   The wrapped real transaction reached late validation/rollback. The shared
   validator's proposed-versus-actual standard-file parity test also failed;
   four subtest failures were reported (later subtests encountered the actual
   file retained after an earlier failing assertion). Overall: **3 tests,
   5 failures**. The valid other-ID import control passed.
2. **GREEN after the minimal core edit:** **34 tests passed in 2.149s** in
   `test_user_store_import` (all prior 31 plus the three regressions).
3. **Full stable family:** **565 tests passed in 119.744s** using unchanged
   unittest discovery of `test_*.py` under `tests/session-learning`.

The refusal regression asserts a COMPLETE reviewed plan, error before any call
of `apply_file_transaction`, exact unchanged recursive bytes **and directory
inventory** (including source and approval file), unchanged candidate ID/payload,
absent `AGENTS.md`, and no import-completion directory/marker. The valid control
retains an inactive other-ID candidate and commits a first pointer normally.
Direct delivery and shared snapshot controls cover both `AGENTS.md` and
`CLAUDE.md`, proposed marker/plaintext versus actual files, explicit empty bytes
overriding actual content, and empty/unrelated views falling back to disk.
Ordinary disk validation still rejects an actual inactive projection.

These runs used raw, unfiltered `uv run --no-project python -m unittest ...`
output, distinct scratch launcher homes, HOME and USERPROFILE isolation before
imports, all four plugin variables removed, bytecode disabled, offline uv with
`UV_CACHE_DIR=/home/sean/.cache/uv`, scratch TMPDIR, explicit synthetic fixture
home/data, and bounded owned subprocesses. No command was approval-denied. No
network/install, live-store/instruction operation, frozen-report or parent-doc
edit, commit, or push occurred. The exact executed selectors were the three
`DomainImportTests.test_inactive_*` methods above, then the complete
`test_user_store_import` module, then the full discovery family.

## Still missing / D2b2 integration contract

This backend is implemented/tested; **full D is not complete**.

The next coordinator must retain the exact approved private file and all full
original provenance privately; persist intended domain work before publication;
handle post-commit/lost-return discovery using opaque markers plus exact approved
plan and expected poststate; orchestrate reviewed sequential domain guards;
implement resume, guarded rollback (including later dependencies/references and
all import markers), final readiness publication, and source-writer quiescence.
The backend intentionally continues to bind all other destinations to the
original plan snapshot. After one domain changes, applying another against that
unchanged original snapshot refuses. D2b2 must supply an explicitly designed,
reviewed sequential-state contract, not strip/waive those guards or rewrite the
approved file silently.

Still blocked/deferred: project-authority **source-origin** mapping/hold;
completed patch and current prepared/pending handoffs/journals; broader
historical accepted/interrupted resultID and split fixture matrix through actual
import; real archived old-install end-to-end migration CLI; failpoints around
coordinator domain boundaries/resume/readiness; actual rollback API and later-
reference refusal; sequential independent SPEC/QUALITY acceptance and combined
A–D release review. The existing archived old-runtime tests passing here are
plan/validate evidence, not an end-to-end apply CLI claim.

Publication roots are not source-origin mappings. No opaque legacy partition
hash is interpreted as an origin checkout. Option A's current-source
identity/causality trust remains unchanged; this backend does not add
historically tamper-evident bytes or cwd guarantees.
