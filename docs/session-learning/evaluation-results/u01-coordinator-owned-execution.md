# U01 — owned-root guarded-core composition

## Outcome and boundary

PASS in isolated synthetic fixtures against accepted runtime HEAD
`e120ce44098650499c9355eeacda0fc2712e10d8`. No runtime changes or publication
API were added. This is characterization/composition coverage of implemented
behavior, not a claimed missing-feature RED or production publisher acceptance.
Parent full execution and sequential independent static SPEC/QUALITY have passed
for this isolated integration boundary; production publisher acceptance remains separate.

Owned files only:

- `tests/session-learning/test_user_store_owned_execution.py`
- `docs/session-learning/evaluation-results/u01-coordinator-owned-execution.md`

No plan, ledger, accepted report, old test, runtime, or AGENTS edits were made by
this task. The pre-existing unstaged `AGENTS.md` change is protected.

## Actual exercised methods

### `test_exact_17mib_absent_root_live_core_active_and_clean_c2`

The original USER canonical root is genuinely absent before the accepted owning
context runs. The fixture uses real C1 preparation, a separate AUTHv2 file, the
original SHA-bound raw plan and original closed baselines for every declared
domain. It preserves the accepted exact **17 MiB** whitespace-padded artifact
through C1, owned scaffolding, persisted forward readback/decoding, actual core
callback, and clean public C2. Original and retained raw bytes remain identical;
the accepted 64 MiB plan and 256-domain bounds are asserted unchanged.

Inside the actual private-ownership → checked-canonical-lock contexts:

- The context exclusively creates the minimal authorized directory scaffold and
  private ARMED evidence. The test hydrates the real `_decode_prearm` tuple from
  independent persisted job/prepared/blob files and verifies all-domain closure.
- Candidate changes come from persisted before/after blobs and are compared with
  a fresh independent original-baseline `_prepare_domain` derivation. Root/store,
  strict lowercase 32-hex ID and actual lock dev/inode are independently checked.
- The test body directly invokes the real `_apply_guarded_file_transaction`.
  The descriptor is captured from its actual active callback, never constructed.
  Actual payloads, marker, journal bytes, effective changes and metadata child
  set equal the independently persisted evidence. Since USER was absent, its
  preimages are absent and its journal legitimately has no backup files; actual
  existing-preimage backups are exercised by the foreign-B core fixture below.
- The same callback proves public clean C2 refusal at its actual `blockers`
  boundary and observes the real pending-destination-journal blocker. All target
  parents exist. Fresh private B/M validation succeeds with empty completed
  prefix, active USER/transaction ID, exact original raw/SHA, and `not-granted`.
  The callback returns `[]`, not the observation NamedTuple.
- After actual core cleanup, still inside both owning contexts, fresh public C2
  accepts exactly `completed=['user']` with the ORIGINAL all-domain baselines.
  Real post-tree inventory equals persisted expected-after inventory, with no
  transaction metadata or extra outputs. The stale active descriptor refuses.
- The private job remains `applying` / USER `prepared`; prepared SHA, every
  private evidence file byte/inode and blob set remain unchanged. Ready was
  absent and remains absent. No private committed/progress/activation state is
  invented. Source/context/original files retain bytes and identities; only the
  existing parent directory's mtime is allowed to reflect authorized root
  creation, not an inode or file-byte change.

Transparent wrappers delegate to the existing actual `_posix_writer_lock` and
`_checked_writer_lock`; no second A descriptor or nested A lock is created.
The captured actual locked FD is open and matches the real owned root and its
persisted dev/inode at core entry, every payload write, callback and postcleanup.
Private ownership remains live. Core entry/writes follow private persistence,
file/directory fsync and forward readback. Normal context exit validation runs
unchanged. The actual FD subsequently closes, canonical exits before private,
and actual private/canonical contexts can be reacquired without effects.
A new controller refuses the existing ARMED job before acquiring ownership,
even after successful canonical core cleanup.

### `test_foreign_real_pending_declared_and_source_only_preserved_after_own_rollback`

Parameter values: `declared=True`, `declared=False`.

Both use the actual accepted current-project creation/confirmation CLI producer
fixture. B's canonical root already exists before original planning and every
role pin; A's USER root remains absent. There is no newly appearing role-root
substitution. The source-only case explicitly proves B is not any declared
migration destination and retains its actual canonical source association.

Within A's actual active callback, after validating A's own real outputs:

1. A fresh positive B/M observation succeeds before fault insertion.
2. A separate real B checked lock/core writes a config candidate. Its intentional
   rollback-completion failure happens after the actual original bytes have been
   restored, retaining the real schema-1 journal and `0000.bak`. Thus changed
   config bytes do not masquerade as the pending-journal guard. No descriptor,
   journal or backup is hand-built or moved from elsewhere.
3. Original role/owned-directory pins still validate. Real producer-plan
   reinventory reports exactly one copy of the relevant aggregate pending label.
   The declared case refuses at `source inventory or plan contract changed:
   blockers`; source-only B refuses at `invalid retained physical canonical
   inputs`. Both are actual B/M guarded paths with the journal already present.
4. The exception propagates through actual A core rollback. Still inside A's
   contexts, its actual FD remains live, private evidence is unchanged, A's own
   metadata is gone and payload preimages are restored/removed. The exception
   then exits the real owning context with its normal final validation.
5. B's complete directory/file mode/dev/inode/mtime/byte snapshot is unchanged
   after A rollback, context exit, and refused replay. No B cleanup or recovery
   occurs. A's owned directory identities remain; no A marker survives.

B's intentional retained journal is removed only by disposable fixture teardown.
A rollback file-inode preservation is deliberately not asserted: atomic restore
may replace files. The required stable owned directory identities are asserted.

### `test_fresh_protected_current_sources_refuse_inside_actual_callback_and_rollback`

Parameter values: `raw-handoff`, `configuration-owner`, `reference-only`,
`current-receipt`.

Each independently rebuilds the actual current project producer fixture with
B source-only and A USER absent. A real fresh active validation first succeeds;
then the selected real protected source file receives a raw whitespace change
inside A's actual callback. A fresh B/M call raises `ValueError` and the actual
A core rolls back. Mutated source bytes remain, B's canonical subtree remains
exactly as snapshotted after mutation, all original role pins remain, and no A
payload/marker/transaction metadata survives. Private ARMED evidence/scaffold
remain fail-closed. The real A descriptor/context release and replay refusal
checks also run on these exception paths. These are current-source cases, not
claims of additional archived-protocol or fake CURRENT-association coverage.

The B/M validator itself is surrounded by fail-on-call spies for canonical and
private writers, scaffold helpers, writer locks, transactions, initialization and
recovery, and full fixture snapshots around both success and refusal. Core is
allowed outside that read-only boundary. Generic recovery is fail-on-call across
the entire owned/core combination.

## Execution evidence

Every launcher first created a fresh HOME=USERPROFILE under
`/home/sean/.hermes/cache/scratch`, unset all four of `PLUGIN_ROOT`, `PLUGIN_DATA`,
`CLAUDE_PLUGIN_ROOT`, `CLAUDE_PLUGIN_DATA`, and set:

```text
PYTHONDONTWRITEBYTECODE=1
UV_OFFLINE=1
UV_CACHE_DIR=/home/sean/.cache/uv
TMPDIR=/home/sean/.hermes/cache/scratch
```

Actual command body (each subprocess tool timeout: 600 seconds):

```text
rtk uv run --no-sync python -m unittest discover -s tests/session-learning -p PATTERN
```

Final unchanged-code executions:

| PATTERN | Actual result |
| --- | --- |
| `test_user_store_owned_execution.py` | 3 methods, PASS, 17.348 s |
| `test_user_store_guarded_transactions.py` | 21 tests, PASS, 0.241 s |
| `test_user_store_owned_scaffolds.py` | 30 tests, PASS, 51.528 s |
| `test_user_store_active_transition.py` | 14 tests, PASS, 24.907 s |
| `test_*.py` | 830 tests, PASS, 351.731 s |

The focused selector discovers only its three owned methods, not imported old
TestCase classes. Controls ran independently of the focused run; full and final
focused runs ran concurrently in separate fresh homes. There was no live-home
operation, installation, network/dependency operation, benchmark, push or commit.

### Test-authoring corrections, not runtime failures

All intermediate failures remain classified as owned assertion/fixture errors:

- Initial positive run: 1 method, failure, 3.048 s. Public C2 actually refused
  with `source inventory or plan contract changed: blockers`, not a message
  containing `journal`. Corrected to assert its actual boundary plus the real
  pending-journal blocker; no validator assertion was removed.
- Next positive run: 1 method, failure, 8.689 s. The exact protected inventory
  comparison incorrectly required unchanged existing-parent directory mtime
  after legitimate USER-root creation. Narrowed only that parent's mtime;
  identity/mode and all original file bytes remain checked. Next run: 1 method,
  PASS, 5.140 s. Actual core/active/C2 behavior needed no runtime modification.
- Initial combined run: 3 methods, failure, 17.531 s. Source-only B properly
  refused at the earlier real retained-physical-input boundary rather than the
  declared-domain `blockers` message. The test now asserts each actual specific
  boundary while retaining real journal/backup and pending-label checks.
- After added postrollback-inside-context checks: 3 methods, four subtest errors,
  17.316 s. A test-local loop shadowed the source mutation path with an A target
  subsequently removed by rollback. Renamed that local loop variable only.
- Following correction: 3 methods, PASS, 18.076 s. Final observer raw/SHA/ID
  assertions were then included in the final focused and full passes above.

Static task-file scan found no matches for shell execution, eval/exec, pickle or
hardcoded-secret patterns. Actual raw whitespace checks:

- `rtk proxy git diff --check`: exit **0**, no diagnostics.
- `rtk proxy git diff --no-index --check /dev/null tests/session-learning/test_user_store_owned_execution.py`:
  exit **1**, no diagnostics (new-file comparison); not reported as a zero-exit gate.
- `rtk proxy git diff --no-index --check /dev/null docs/session-learning/evaluation-results/u01-coordinator-owned-execution.md`:
  exit **1**, no diagnostics (new-file comparison); not reported as a zero-exit gate.

The first chained whitespace invocation stopped on the new-test comparison's
exit 1; the separate commands above establish each actual result. Final status
also showed a concurrent parent-owned `docs/session-learning/evaluation-ledger.md`
modification, alongside protected `AGENTS.md` and the two new owned files. Neither
tracked modification was touched or staged by this worker; no staged paths were
reported. No security verdict or independent SPEC/QUALITY approval is inferred
from passing tests.

## Explicitly open / unexecuted

No completed-other-domain/project-next-domain job is fabricated; legitimate C5
job-owned committed-prefix evidence and its composition remain future work.
Publication API, production pre-entry controller wiring, postclean private
bookkeeping, guarded recovery, history/readiness activation, rollback CLI,
lost-return resume/adoption and an existing-ready positive remain unexecuted by
this new integration file. Accepted controls are not a claim these combinations
are implemented. No legitimate runtime composition gap was observed in the
required first-USER positive, foreign pending/source-only cases or protected
current-source mutations.

## Independent acceptance

Parent independently executed the final isolated full suite: **830 tests passed
in 352.632s**, exit 0, with tracked raw whitespace verification also passing.
Independent static SPEC verified the actual live owning/core/callback/POSTCLEAN
chain, foreign/source rollback preservation, FD lifetime and deferred scope and
returned PASS. Subsequent independent static QUALITY returned PASS with no
confirmed security or logic defects. Neither reviewer ran tests/probes or claimed
the parent/worker execution. No runtime code changed in this integration slice.

QUALITY's suggestion remains a binding publication gate: a production adapter's
pre-entry, callback and POSTCLEAN wiring and private committed bookkeeping need
separate acceptance. Project/C5 progress, completed-B plus active-A, readiness,
history, recovery and lost-return continuation are outside this verdict. The
parent staged raw whitespace gate, including both formerly untracked files,
passed with exit 0 before commit; the earlier no-index exit-1 history above remains unchanged.
