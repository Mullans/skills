# U01 coordinator C4 — core-only prerequisite plumbing

Status: **ACCEPTED for core-only prerequisites** after parent full execution and
sequential independent static SPEC and QUALITY review. Not full C4/coordinator acceptance.
Base HEAD: `8042d337173e7122bf009414db9e77eb81c7c8a3`.

## Scope and unchanged boundaries

Owned changes are limited to:

- `plugins/mullans-productivity/skills/session-learning/scripts/session_learning.py`
  (writer-lock and transaction seam only);
- `tests/session-learning/test_user_store_guarded_transactions.py` (new);
- this report (new).

No coordinator, import, planner, extension, hook, CLI, schema, existing test,
readiness, plan, ledger, accepted report or frozen baseline was edited by this
slice. `AGENTS.md` was already dirty and was never edited or staged. A later
read-only status also showed dirty coordinator-plan and evaluation-ledger files;
those are outside this worker's changes and were left untouched. Nothing was
staged or committed. No live initialization/migration, real home-store operation,
installation, dependency sync, network, push or performance work was performed.

## Exact private APIs

### Recovery-free transaction entry

```python
_apply_guarded_file_transaction(
    root, changes, *, transaction_id, active_validator, transaction_store=None
) -> list[Path]
```

- `transaction_id` must be an exact `str` of 32 lowercase ASCII hexadecimal
  characters. No repair, case conversion or UUID parsing. The ID and callable
  validator are checked before filesystem lookup, including malformed null,
  boolean, byte-string, traversal and newline values.
- Root must already exist as a real directory. Existing root/store/transaction
  directory components must be real directories, not links or files. Store is
  confined inside root (including equality for a user-store confinement root).
  Prospective missing store scaffold is observed, not claimed as owned.
- **Every existing entry** under this store's `.transactions` causes refusal
  before change normalization, generic recovery, allocation or writes. This
  includes valid, malformed, journal-less, ordinary-file, symlink and same-ID
  entries. An existing empty `.transactions` is allowed. There is no generic
  recovery call anywhere in this entry's path.
- All requested payloads must be exact bytes or None; targets must be confined,
  have non-symlink directory components, and be regular files when existing.
  Transaction-metadata overlap is refused. These checks precede metadata
  allocation, including for unchanged targets.
- Effective filtering and path sorting use the common engine, retaining ordinary
  unchanged-file and absent-deletion behavior. A no-effective-write operation
  returns `[]` without creating a transaction/marker/ID directory or invoking the
  callback, but still refuses preexisting transaction entries.
- The selected ID directory is created exclusively, before entering the cleanup
  boundary. An existing or late fixture-inserted matching directory cannot be
  adopted, overwritten or removed by that boundary.

The common private `_apply_file_transaction` owns the existing backup, journal,
replacement, validation, rollback and cleanup loop. The public
`apply_file_transaction` signature is unchanged and **still unconditionally calls
`recover_transactions` before normalization or no-op filtering**. No public
skip-recovery/trusted-state mode was added.

### Actual active metadata, not publication authority

The required validator receives one `_ActiveFileTransaction` immutable NamedTuple:

```python
transaction_id: str
root: Path
transaction_store: Path
transaction_dir: Path
journal_raw: bytes
changes: tuple[tuple[Path, bytes | None], ...]
target_identities: tuple[tuple[Path, tuple[int, int] | None], ...]
```

Paths are the actual resolved confinement/store and exclusively created ID
location. `journal_raw` is the exact schema-1 serialization written by the engine.
`changes` is the immutable sorted effective target/payload set, excluding no-ops.
`target_identities` is sorted in the same order and contains actual pre-replacement
`(st_dev, st_ino)` identities, or None for originally absent files. Original byte
hashes and deterministic `0000.bak` naming remain in the unchanged schema-1
journal protocol; backups hold actual preimages.

The callback runs **after every effective output has been applied and while the
actual journal and backups still exist**, inside the same exception/rollback
boundary. Returned validation errors or raised exceptions restore own applied
outputs and remove only the engine's own journal directory. Rollback failure
retains that directory and raises the existing incomplete-recovery error. A
subsequent guarded entry refuses the retained journal rather than recovering it.

Tests insert a real foreign B journal while own A is active, both in A's store and
in a different fixture store. Callback refusal restores A's targets and leaves
B's full directory/byte snapshot identical; cleanup never generically recovers
or removes B. **This targeted engine case is not a combined authority-prefix or
foreign-domain waiver proof.**

The descriptor can be constructed by ordinary code. It is not a capability,
prearm record, caller-supplied postinventory proof, or permission to publish.
A future controller must independently re-read live journal/backups and compare
against independently persisted prepared C3a derivation, not merely trust this
metadata or search for an 'only current journal'. The public legacy validator
still receives zero arguments and is called before journal cleanup.

### Actual locked-FD binding

```python
_checked_writer_lock(
    root, *, expected_identity, timeout_seconds=WRITER_LOCK_TIMEOUT_SECONDS
) -> context manager yielding _LockedRoot(root, identity)
```

`expected_identity` is an exact two-element tuple of exact nonnegative ints;
booleans, lists, floats and malformed shapes refuse before lookup. The checked
path never creates a missing root or lock file. It reuses the extracted ordinary
POSIX `_posix_writer_lock` acquisition loop; there is no nested lock or second FD.
After locking, it compares `fstat` of that **actual locked FD** to the expected
identity and fresh `lstat` of the path before yielding. Missing, symlink,
non-directory, wrong-identity and observed replaced-root cases refuse. The same
actual FD is unlocked/closed on all refusals and body exceptions.

`_LockedRoot` is an immutable NamedTuple with `root: Path` and
`identity: tuple[int, int]`. It is an observation, not canonical ownership from a
caller-sampled identity. Ordinary `writer_lock` signature and yielded None remain
unchanged; its Windows named-mutex branch is unchanged. The private checked seam
raises explicit unsupported `OSError` on Windows rather than fabricating a
mutex-to-directory-FD guarantee. The Windows refusal branch is simulated in a
unit test; **no native Windows validation was performed**.

These primitives require current preflight quiescence and cooperating lock scope.
Path checks and locked-inode observations are not hostile ancestor-rename-proof
IO. A future controller must supply pinned C1/C3b roots and prove actual owned
scaffold before treating the checked lock as part of canonical ownership.

## Actual execution evidence

All Python launches used a fresh scratch HOME and USERPROFILE **before imports**,
unset `PLUGIN_DATA`, `CLAUDE_PLUGIN_DATA`, `PLUGIN_ROOT`, and
`CLAUDE_PLUGIN_ROOT`, and set:

```text
PYTHONDONTWRITEBYTECODE=1
UV_OFFLINE=1
UV_CACHE_DIR=/home/sean/.cache/uv
TMPDIR=/home/sean/.hermes/cache/scratch
```

No peer source writer was active for the final full suite. Commands ran from
`/home/sean/Code/skills` using cached `rtk uv run --no-sync`.

### RED before engine changes

The new tests were written and executed against the missing private APIs first.
The first 19-test run exposed four cascading fixture setup errors after expected
missing-API failures. The test harness was corrected before production changes;
the repeated 19-test run reported 26 missing-API failure records, no errors.
Two additional negative/exclusive-creation cases were then added and run before
production changes:

```text
rtk uv run --no-sync python -m unittest discover -s tests/session-learning \
  -p test_user_store_guarded_transactions.py
Ran 21 tests in 0.046s
FAILED (failures=31)
```

Failure records include subtests, not additional discovered test methods. Failures
were explicit missing guarded-transaction / checked-writer-lock assertions. The
ordinary valid-pending-journal recovery characterization passed on the old core.
No imported TestCase classes inflate discovery.

### GREEN and controls

After the narrow engine implementation, the identical focused command returned:

```text
Ran 21 tests in 0.231s
OK
```

Coverage includes complete fixture directory/byte/link snapshots on early
refusal, ordinary recovery, real active journal/backups/output observations,
immutable descriptor contents, sorted effective writes/deletion/new-file/no-op
filtering, callback refusal/exception rollback, retained rollback-failure journal,
foreign B preservation, selected-ID exclusivity, request validation before
metadata, exact actual-locked-FD inspection, root replacement during that first
real FD's fstat, absent/symlink/wrong identity refusal and release, public yielded
None, and lock-busy timeout/body-exception release with a bounded fixture-owned
subprocess. Only that owned child is terminated during cleanup if necessary.

The final full suite, after source/test writes finished, returned:

```text
rtk uv run --no-sync python -m unittest discover -s tests/session-learning \
  -p 'test_*.py'
Ran 756 tests in 247.260s
OK
```

This includes the unchanged C1/C3b/C2, ordinary core and direct-import controls.
`git diff --check` returned exit 0.

Actual CLI launches were bounded by `timeout 30s`, used separate empty synthetic
project/home/data directories, and did not filter output:

```text
rtk uv run --no-sync python \
  plugins/mullans-productivity/skills/session-learning/scripts/session_learning.py \
  audit --root "$fixture_home/project" --home-dir "$fixture_home" \
  --data-dir "$fixture_home/data" --authority both --json
```

The both-authority empty-home control returned exit 1 with the expected existing
`local user store is unavailable or uninitialized` refusal. Nothing was initialized
to bypass that boundary. A separate empty-project `--authority project` audit
returned exit 0 with actual JSON: zero lessons/violations, empty load and validation
errors, empty hook errors, and `migration_available: false`.

No denied historical ancillary AST/hash/count/compile/extract/focused-launcher
probe was retried. No execution result in this report is a benchmark.

## Required next prerequisites — NOT delivered here

- C4b must independently persist exact prepared/prearmed proof and preselected
  ID before execution, with authority and pinned physical/owned-scaffold checks.
- The actual callback must freshly prove live own journal/backups/effective target
  set, then compose authority-prefix, source and every-domain guards. C2 still
  refuses every journal; this slice adds no active-prefix exemption.
- C3b remains read-only and is not wired to this execution path. No coordinator
  publication or readiness changes were made.
- Guarded recovery/resume after retained journals, broader recovery/orchestration,
  and C5 combined foreign-domain composition remain future work. Ordinary public
  recovery is intentionally unchanged, not coordinator-safe recovery authority.

## Independent acceptance

Parent independently ran the final isolated full suite: **756 tests passed in
246.833s**, exit 0, with clean whitespace verification. Independent SPEC inspected
the actual refactor, tests and report and returned PASS without blocking gaps.
Subsequent independent QUALITY returned PASS with no confirmed security or logic
defects. Neither reviewer executed tests/probes or claimed another actor's runs.
Runtime code was unchanged after those verdicts.

QUALITY's report-status suggestion is incorporated here. Its future-gate
suggestion is retained above: independent persisted prearm derivation, fresh live
journal/backups, pinned roots/owned scaffolds and combined authority/source/foreign
domain checks remain mandatory. Constructible descriptors and the targeted core
foreign-journal test establish none of those future guarantees. This acceptance
grants no coordinator publication, persisted prearm or guarded recovery.
