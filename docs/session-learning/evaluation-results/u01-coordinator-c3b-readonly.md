# U01 C3b read-only authority / physical / preparation adapter

Status: **ACCEPTED for the bounded read-only C3b slice** after parent execution
and sequential independent static SPEC and QUALITY review.
Base HEAD: `ca22310c8afd984137c39c594ad0818e3c0bb6f4`.
Implementation was left uncommitted for review; parent acceptance is recorded below.

## Delivered boundary

Only these implementation/test/evidence files were changed or created:

- `plugins/mullans-productivity/skills/session-learning/scripts/session_learning_user_store_coordinator.py`
- `plugins/mullans-productivity/skills/session-learning/scripts/session_learning_user_store_import.py`
- `tests/session-learning/test_user_store_transition_import.py` (new)
- this report (new)

The user's AGENTS.md, coordinator plan, ledger, existing C1/import/C3a/C2 tests,
boundary report, frozen baseline and benchmark were not edited or staged by this
slice. No engine/planner/extensions/hooks/CLI/schema edits, dependency changes,
network/install operations, live-home-store access, performance collection,
migration publication or readiness writes were introduced.

### Private immutable authority INPUT reader

`coordinator._revalidate_job_authority(*, home_dir, job_id,
approved_plan_file_sha256, authorization_file, action)` returns an immutable
`_AuthorityInputs` NamedTuple. Its payload is immutable exact retained plan,
authorization and job bytes plus explicit external locator/home/job/action,
independently authorized original-plan locator, and original-file status.
`authorization` is always `not-granted`.

Shared `_read_prepared_inputs`, `_plan_input`, `_binding_claims`, `_authorization`
and `_locations` separate the closed C1 identity/layout claims from original-world
validation. The private input reader does not call public `M.validate_plan`.
It does not accept arbitrary progress phases, extra files or snapshots.
Public `prepare_job`, `inspect_job` and `revalidate_authority` still require the
original prepared-only world, original absent-directory constraints, exact
prepared sequence-zero envelope and private layout. After the real first user
import, public C1 readers refuse while private inputs plus fresh C2 can observe
the valid committed prefix.

External digest, deterministic job/home identity, action and AUTHv2 authorization
are checked before private job lookup. Retained files receive descriptor-level
nofollow/regular/nlink/private-mode checks; retained raw SHA, shared 64 MiB and
256-domain bounds, strict JSON/v6 shape, independent external assertion exact
byte equality and authorization digest remain mandatory. The job's mutable
original-plan path cannot replace the independently asserted path. Apply requires
the exact original bytes. Resume permits missing or changed original only with
true retained-copy consent. Symlink, FIFO, directory and other invalid originals
are refusals, not missing-file consent.

### Read-only backend adapter

`backend._prepare_transition_domain(*, original_raw,
approved_plan_file_sha256, transition, home_dir, destination, job_id,
authorization_file, action)` accepts external locators rather than caller-sampled
authority or bindings. Forward preparation accepts apply/resume, not rollback.
Each call rereads real external/private authority, requires exact original raw
bytes, snapshots the transition input and invokes fresh C2 with **every ORIGINAL
C3a baseline**. A constructed or stale NamedTuple is not a capability.

Only the exact next domain in C2's user-then-ASCII-project order is selectable.
Writing domains reuse `_prepare_domain` with the closed original baseline;
there is no separate derivation, live-baseline fallback or caller postinventory.
Zero-target domains return `verified-no-write`, original as-is inventory/context,
empty changes/preimages and no marker, without calling `_prepare_domain`.

The immutable `_TransitionPreparation` contains:

- exact original bytes/SHA and named destination;
- deterministic sorted `(Path, bytes | None)` changes and actual preimages;
- marker bytes, or None for zero-target domains;
- complete before/after inventory and context as immutable JSON bytes;
- project-root confinement for project outputs (including standard pointers),
  canonical-user-store confinement for local outputs;
- immutable physical expectation bytes: retained initial role bindings, current
  observed bindings, exact prospective target-parent bindings/scaffold paths,
  observed prefix directories explicitly **not owned**, and false locked-FD and
  scaffold-ownership proof fields;
- `authorization='not-granted'`.

Fresh descriptor checks cover the declared legacy inventory, original or exact
C3a-completed canonical inventories and context inputs, including declared
retained canonical history inputs outside destinations. No unrelated home scan
is performed. Input files must be regular, unaliased and readable through
nofollow descriptors; source=canonical=destination is not exempt. Existing C1
root/ancestor/lock-role inode pins are retained. Lexically shared roles remain
allowed; distinct physical aliases, nested/overlapping domains, symlink
components, root replacement, escaped outputs and protected private/source/domain
context overlaps refuse. All path components are freshly checked for symlinks;
this does not manufacture historical inode pins for arbitrary ancestors that C1
did not record.

An originally absent store appearing in a C2-proven completed writing domain may
be observed read-only. Only its exact originally recorded prospective scaffold
can have appeared; every originally existing role and nearest-parent inode stays
pinned. The observed new inode is never labeled job-owned. A pending absent user
root stays absent, with prospective scaffold and nearest-parent identities
returned as observations only.

## Exercised evidence

All test commands ran from `/home/sean/Code/skills` using a fresh scratch HOME and
USERPROFILE established **before imports**, with plugin data/root variables
scrubbed. The command pattern was:

```sh
isolated=$(mktemp -d /home/sean/.hermes/cache/scratch/c3b-<run>.XXXXXX) &&
env -u PLUGIN_DATA -u CLAUDE_PLUGIN_DATA -u PLUGIN_ROOT -u CLAUDE_PLUGIN_ROOT \
  HOME="$isolated" USERPROFILE="$isolated" PYTHONDONTWRITEBYTECODE=1 \
  UV_OFFLINE=1 UV_CACHE_DIR=/home/sean/.cache/uv \
  TMPDIR=/home/sean/.hermes/cache/scratch \
  rtk uv run --no-sync python -m unittest discover \
    -s tests/session-learning -p <pattern>
```

No denied historical launcher, extraction, AST/hash/count/compile probe was
retried or rerouted. No new execution denial occurred. CLI fixture producers are
existing bounded, unfiltered subprocess helpers with explicit isolated home/data
arguments. New fixture reuse imports modules, not TestCase classes into discovery.

### RED then GREEN

- Clean initial RED, `test_user_store_transition_import.py`: **22 tests, 30
  failures**, no errors, 2.257s. Failures were the explicit missing input-reader
  or adapter assertions (subtests explain more failures than test methods).
  An earlier first attempt also exposed test cleanup after a missing-API
  assertion; that fixture issue was fixed before this clean RED.
- Additional physical context/private-overlap RED: **32 tests, 1 failure**,
  6.763s, intended missing protected-context guard. Earlier regex expectations
  were corrected to the actual existing source/topology guard messages.
- Intermediate GREEN: **32 tests passed**, 6.179s.
- Additional prospective-parent and forward-action RED: **34 tests, 2
  failures**, 6.937s, intended missing parent-expectation field and failure to
  distinguish explicitly authorized rollback from forward preparation. An
  initial missing-field KeyError was converted to an explicit assertion before
  the clean RED.
- Canonical-observation encoding RED: **35 tests, 1 failure**, 7.460s. The
  engine's existing pretty-JSON serializer is intentionally not canonical and
  has a dictionary-only annotation; the new immutable inventory/context and
  physical observations now use local canonical JSON serialization without
  changing the engine or actual C3a marker/output bytes.
- Final focused GREEN, `test_user_store_transition_import.py`: **35 tests
  passed**, 7.231s, exit 0.

### Unchanged controls and complete suite

Separate existing control discovery runs all passed:

| Pattern | Result | Operational test elapsed |
| --- | --- | --- |
| `test_user_store_coordinator.py` | 25 passed | 2.651s |
| `test_user_store_import.py` | 34 passed | 1.886s |
| `test_user_store_preparation.py` | 17 passed | 0.265s |
| `test_user_store_transitions.py` | 17 passed | 5.227s |

Final full command after implementation/test edits:

```text
rtk uv run --no-sync python -m unittest discover -s tests/session-learning -p 'test_*.py'
Ran 735 tests in 245.828s
OK
```

Exit 0; full-call timeout allowance was 600 seconds. The existing 17 MiB C2 cap
regression remained unchanged and was included in both the C2 controls and full
suite. `git diff --check` exited 0. Elapsed values are execution evidence only,
not benchmarks or before/after performance comparisons.

### What the new tests actually exercise

- Real C1 prepared jobs, real AUTHv2 files, original baseline capture and real
  existing direct first-user imports; original-world C1 refusal versus private
  input observation and successful deterministic next-project preparation.
- Raw-byte/semantic-copy distinctions; invalid external digest/home/job/action
  before private lookup; private-versus-external locator rejection; job original
  locator substitution; retained/external assertion substitution and private
  mode drift; exact apply and true/false retained-copy resume cases.
- Invalid original symlink/nonregular cases, progressed private envelopes and
  extra private files; source, pending canonical/config, context, authorization
  and baseline drift across calls; fake/cached transition and authority objects;
  caller protocol mutation during C2 cannot redirect subsequent derivation.
- Exact C3a record/index/catalog/marker outputs, absent AGENTS.md and CLAUDE.md
  pointer derivation, actual existing instruction/index preimages, prospective
  target-parent absence/scaffold expectations, deterministic immutable results
  and canonical JSON observations that cannot be changed through decoded copies,
  zero-target as-is/no-marker behavior and no next domain after a complete prefix.
- Real current producer fixtures for both local and same-named project
  source=canonical=destination different-ID additions, with read-only preflight
  before the real direct import; real hardlinked legacy/canonical/context/auth
  inputs, unchanged-byte root replacement and symlink refusals.
- Targeted physical-identity alias spy, direct shared C1 nested/private overlap
  guards, a semantically byte-pinned private-context overlap input, and a
  deliberately escaped derived target. These are explicitly topology-seam
  tests, not claims that malformed authority passed fresh C2.
- Complete relevant fixture byte/directory/mode/device/inode/mtime snapshots
  around successful and refused observations; spies fail canonical/private
  locks, private directory/file writers, transactions and recovery entrypoints.
- Completed absent-root observations are explicitly unowned; replacing an
  originally existing completed root does not inherit its old inode identity;
  every surviving foreign journal refuses and aggregate owned-transaction
  blocker subtraction is not used for prefix proof.

## Independent acceptance

Parent independently executed the final full isolated suite: **735 tests passed
in 245.774s**, exit 0, with clean whitespace verification. Independent SPEC
inspected actual source, tests and evidence and returned PASS without required
gaps. Subsequent independent QUALITY inspected the same boundary and contextual
security/logic invariants and returned PASS with no concerns or suggestions.
Both reviewers were static-only: neither ran tests/probes nor claimed the
parent's or worker's execution as their own. Runtime code was unchanged after
these verdicts. This accepts only read-only authority inputs and deterministic
physical/preparation observations, not publication or transaction ownership.

### Remaining limitations

No domain publication, private progress writes, directory creation, writer-lock
acquisition, guarded core entry, transaction execution, journal subtraction,
recovery, readiness publication, CLI orchestration or committed-result claim.
Actual locked-FD identity, created-inode/scaffold ownership, exact active
journal/backups/normalized-target ownership and inflight validation belong to C4
and subsequent publication work. They are **deferred**, not mocked into a claimed
implementation. All journals currently refuse. No lost-return recovery,
resumability, full ownership, crash/power-loss/native safety or hostile concurrent
rename-proof claim is made. This is a fresh per-call read-only observation, never
later reusable authorization; process-interruption assumptions remain kernel and
filesystem alive.
