# U01 C4b.2b.ii — directory-only owned context / prearm evidence

Status: **ACCEPTED for directory-only C4b.2b.ii**, after parent full execution and sequential independent static SPEC/QUALITY. Base HEAD observed: `ac1cfc2ffa8a085a3c4bd3e28fb78f084d970dfb`. This is not acceptance of actual owned-root callback composition, payload publication or recovery.

## Exact scope and API

Modified task-owned files:

- `plugins/mullans-productivity/skills/session-learning/scripts/session_learning_user_store_coordinator.py` (C)
- `plugins/mullans-productivity/skills/session-learning/scripts/session_learning_user_store_import.py` (B)
- `plugins/mullans-productivity/skills/session-learning/scripts/session_learning_user_store_migrate.py` (M)
- `tests/session-learning/test_user_store_owned_scaffolds.py`
- This new report, `docs/session-learning/evaluation-results/u01-coordinator-owned-context.md`

No other existing test, core engine, CLI, hook, accepted report, plan, ledger, or AGENTS file was edited by this implementation. `AGENTS.md` was already dirty on entry; a ledger modification appeared in the shared worktree during execution and was left alone. No staging, commit, installation, dependency change, network, push, benchmark or live-home operation was performed. Initializer/migration/recovery/core operations were not invoked by the new controller; unchanged full-suite controls retain their existing synthetic-fixture operations.

New private context manager:

```python
c._owned_domain_prearm(*, original_raw, approved_plan_file_sha256, transition,
    home_dir, destination, job_id, authorization_file, action)
```

It yields exact persisted prepared bytes under actual outer `c._ownership` and inner engine `_checked_writer_lock` contexts. The actual canonical directory FD is acquired by the existing engine helper; no second/nested canonical acquisition or new core lock API is introduced. Its result, owned rows, and read-only B/M observations are not reusable ownership tokens.

New private physical checks: `c._check_owned_bindings(bindings, paths, plan, baselines, destination, owned_directories)` and its common partial-chain checker; B's old `_physical_transition_inputs(plan, approved, transition)` retains its signature and delegates to a private physical-world body. Only the owning controller constructs the empty-scaffold acquisition closure, binding it to its live in-memory creation records and frozen originals. Public M/C2 signatures and real-tree behavior remain unchanged.

## Creation, ownership and freshness

- External action, digest, job/home identity, AUTH v2, supplied raw digest, and real asserted-original descriptor checks precede private lookup. Apply requires the exact original. Resume permits an ordinary missing/changed original only with retained-copy permission; symlink, FIFO, directory and aliased inputs do not become missing/changed-file permission.
- The new entry accepts pristine C1 only. It captures exact original raw bytes, **all** supplied baseline views, original directory claims, source/context guards, all candidate preimages and actual effective-target FD identities before canonical mkdir; it repeats fresh capture under private ownership. No baseline is recaptured after mkdir.
- The shared pure closure derives only missing effective-output parents and the actual lock-root ancestor chain. Zero-target/verified-no-write domains refuse before private ownership, canonical lock, mkdir or prearm write. Every candidate retains confinement checks, including ineffective candidates.
- Canonical creation uses exclusive `Path.mkdir(mode=0o700)`, never C's accepting `_mkdirs`. Original anchors, recorded ancestors, required absences, current parent inode and readable/searchable directory modes are checked before each mkdir. Immediately checked actual child/parent identities form the six-field owned rows. Collision refuses even for an empty directory and never deletes/adopts it. Existing C1 role pins and original closest-parent pins are retained, not replaced with a map sampled today.
- An absent user lock root is created before acquiring its checked FD; target-parent children are created only after that FD is held. Parent-first closure/order and original anchors remain independently rederived. Actual project persistence remains unavailable without preceding job-owned progress; pure project closure/lock-root selection remains a representation test only.
- Prewrite acquisition starts with actual `m._tree` every time. It removes only exact recorded empty directory nodes after proving current inode chains and the exact required records. An originally absent root becomes logical absent only when nothing else remains. Foreign files/directories/journals and acquisition errors are never hidden; existing original nodes and bytes remain real. Shared M/C2 recomputes ordinary revisions from these acquired/projected entries. B uses the same proven canonical prestate while raw source/file/context descriptor reads remain real.
- Fresh authority, whole-world, original byte/context/preimage and binding checks occur under canonical ownership before private writing and after complete readback. Pristine C1 is independently rechecked immediately before the sole shared writer. Final prepared bytes must still be this controller's exact persisted claim, not another closed self-consistent transaction claim.
- One unchanged `_write_prearm_files` body performs full serialization/reference/summary preflight, immutable blobs, exclusive prepared file, fsynced temporary summary, atomic summary replacement and directory fsync, then strict closed readback. No authority reader runs in its intentionally partial middle. The accepted prepared schema remains **13 fields**; both baseline manifests and initial directory-binding maps are unchanged original views. Required poststate output-parent directories are already represented by C3a's existing postinventory derivation; no additional afterinventory protocol was needed.
- The controller writes no canonical payload, marker, configuration, ready file, source bookkeeping, committed envelope or progress. Normal exit and body/validation exceptions release the actual contexts without recursive cleanup. Exit checks identity/authority/evidence lifetime, not an assumed PREWRITE payload world after a future body. Publisher POSTCLEAN/source/C2 composition is not implemented here.

## Atomic stage-ii production gate

Stage i's unconditional production nonempty-owned rejection is intentionally replaced **in the same diff** by the actual directory creator/held controller, strict positive binding checks, proven prewrite acquisition, and B/M active acquisition support. `_decode_prearm` delegates to the same closed derivation for empty and nonempty facts. It does not confer live provenance.

The task-owned stage-contract test was explicitly renamed/updated: complete synthetic owned claims can be decoded/inspected, mismatching physical claims fail before selected-tree projection, public C1 remains prepared-only, and a new controller refuses every already-ARMED job before acquiring ownership/creating anything. Actual-produced matching ARMED evidence also refuses a new controller. No serialized-record/current-inode match reconstructs a former held context. The old existing-root `_persist_domain_prearm` remains no-canonical-effects, retains its signature and exact complete-retry behavior, and still refuses missing canonical roots/parents.

B `_verify_active_journal` invokes positive owned-binding validation before and after its existing exact journal/backups/all-candidate/whole-store/source checks. M repeats B verification before selected metadata exclusion and at its final boundary; the projected ACTIVE world explicitly keeps owned output-parent directories and excludes only exact proven own transaction metadata. Ordinary empty transaction-parent semantics and public real-tree journal refusal remain unchanged.

## Actual executions and TDD record

Every test execution used a fresh scratch HOME/USERPROFILE before imports, cleared all four plugin variables, and retained the offline cached runner. Harness shape:

```sh
fixture=$(mktemp -d /home/sean/.hermes/cache/scratch/u01-owned-RUN.XXXXXXXX) &&
mkdir -p "$fixture/home" "$fixture/data" &&
env -u CLAUDE_PLUGIN_ROOT -u CLAUDE_PLUGIN_DATA -u PLUGIN_ROOT -u PLUGIN_DATA \
  HOME="$fixture/home" USERPROFILE="$fixture/home" \
  PYTHONDONTWRITEBYTECODE=1 UV_OFFLINE=1 UV_CACHE_DIR=/home/sean/.cache/uv \
  TMPDIR=/home/sean/.hermes/cache/scratch PYTHONPATH=tests/session-learning \
  timeout 600s rtk uv run --no-sync python -m unittest SELECTOR
```

Actual stdout/stderr and exits are in the execution tool results, not synthesized observations:

| Execution | Actual result |
| --- | --- |
| Initial owned-module RED, before production implementation | 17 tests; 6 failures; exit 1. Intended missing-controller assertions failed in actual inode/held-context ordering, body-exception, exactly-17-MiB and foreign-prewrite cases. |
| First implementation run | 17 tests; 3 errors; exit 1. A test's nested local `path` was referenced outside its scope; corrected the assertion, not production behavior. |
| Expanded owned-module GREEN | 24 tests; OK; exit 0. Subsequent fault/negative cases here characterized the implemented feature; they are not represented as separately observed initial REDs. |
| Unchanged focused controls | 190 tests; OK; exit 0. Coordinator, transitions, preparation, transition import, prearm, active transition, guarded transactions, import. |
| Early-original/readable-anchor regression RED | 26 tests; 6 failures; exit 1. Actual invalid original/raw inputs reached private lookup; unreadable original parent was rejected only after mkdir. Added early external checks and pre-mkdir readable-anchor validation. |
| Expanded GREEN including hand-built B/M worlds | 28 tests; OK; exit 0. |
| Exact final-prearm regression RED | 29 tests; 1 intended failure; exit 1. A different complete repinned transaction claim was accepted after writer readback. Added pristine-C1-before-write and exact-own-prearm final/lifetime checks. |
| **Final owned-module GREEN** | **30 tests; OK; exit 0** (`discover -s tests/session-learning -p test_user_store_owned_scaffolds.py`). |
| **Final full suite** | **827 tests; OK; exit 0** (`discover -s tests/session-learning -p 'test_*.py'`). |

Fault tests cover before/after each required mkdir, the mkdir-before-memory-record gap, record-before-sync and after-sync boundaries, each referenced private blob, prepared/temporary-summary write and readback. They retain partial artifacts and test retry refusal without payloads, readiness, cleanup or recovery. A fault before the very first mkdir leaves pristine C1 and may retry; this is distinguished from partial-state adoption. Actual FD fstat/closure, private/canonical order, held persist/readback/yield, post-exception reacquisition, foreign collision-byte preservation, complete blob/reference closure, exactly 17 MiB retained raw and unchanged 64 MiB/256-domain bounds are exercised. Additional cases cover original baseline omissions/extras, unsupported prefixes, wrong authority/raw values, late extra directories/foreign journals, source/context/auth/inode mutation before and after readback, repeated actual store acquisition, resume-original rules, existing-ready byte preservation and absent-ready preservation.

No historical denied probe/launcher/AST/hash/count/compile route was retried, and no new tool denial occurred. `rtk proxy git diff --check` was run against the real diff; the final standalone verification is recorded with this handoff.

## B/M unit evidence versus deliberately unexecuted integration

The new B/M representation tests hand-build a synthetic active fixture **after the controller exits**, from persisted fixture blobs plus exact synthetic engine metadata. Fixture payload writes are test setup, not a production publisher. They call only read-only B/M observation paths: no actual guarded-core call/callback, initializer, importer, recovery or progress API. They establish positive current owned-directory facts, exact active journal/store observations, retained required output parents, real public-C2 journal refusal, and rejection of changed owned/source/original-parent inodes, foreign journal children and source hardlinks. The before/after physical-boundary cases exercise both B's initial and final owned-binding checks; M's repeated acquisitions retain actual payload-parent nodes.

**UNEXECUTED / separately gated NEXT:** invoking the accepted guarded core on an owned formerly absent user root while the new controller is still live; actual callback/publisher pre-entry and POSTCLEAN composition; project lifecycle; C5 preceding job-owned progress and completed-B/active-A combinations; publication, rollback/recovery coordination, history, readiness publication, domain loop, automatic continuation or crash-gap recovery. Existing-root active/core suites are controls, not evidence for this missing owned-root callback composition.

## Failure model

Kernel/filesystem alive, cooperating writers and explicit quiescence only. A mkdir can succeed before memory recording, and memory rows are not durable until complete private ARMED closure. Such interruption leaves unexplained directories and/or partial private artifacts; retry preserves them and refuses for maintenance. Even a complete ARMED context does not authorize a new creator. There is no new intent/generation/activation protocol, inode/content adoption, generic recovery, cleanup/reset, recursive foreign deletion, power-loss/native/hostile-ancestor-rename/lost-return guarantee, or automatic resumability claim.

## Independent acceptance

Parent independently executed the final isolated full suite: **827 tests passed in 334.504s**, exit 0, with raw whitespace verification also passing. Independent static SPEC inspected actual C/B/M changes, tests and evidence and returned PASS within the directory-only scope. Subsequent independent static QUALITY returned PASS with no confirmed security or logic defects. Neither reviewer ran tests/probes or claimed parent/worker execution; runtime code was unchanged after these verdicts.

QUALITY's suggestion remains the explicit NEXT prerequisite above: actual guarded-core invocation/callback on a formerly absent USER root while this controller remains live, followed by independently checked POSTCLEAN/source/C2 composition, must be exercised before publication is enabled. Hand-built ACTIVE fixtures do not establish that composition. Project lifecycle and C5 completed-domain combinations remain separate future gates. This accepts no payload publisher or guarded recovery.
