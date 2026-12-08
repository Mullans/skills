# U01-c — prepared acceptance operation/filename identity correction

Status: implementation-only quality revision 1, locally verified; no commit, installation, actual-store initialization/migration, or performance acceptance. Historical reports and the parent evaluation ledger/plan are unchanged.

## Root cause trace

`accept_draft` derives the operation as `"accept." + sha256((draft_id + draft_sha256).encode()).hexdigest()[:24]`, persists that operation in the prepared manifest and filename, and invokes `complete_acceptance`. `review_draft` independently enforces the same derivation when confirming an accepted receipt.

Before this fix, `validate_prepared_binding` checked the exact current prepared envelope, project, draft identity/hash shape, reason, authority and canonical destination binding, but did not check the operation against the draft identity/hash. `complete_acceptance` then accepted an equally mutated persisted manifest under a matching mutated filename. `_complete_acceptance` called canonical `apply_manifest` (including normal transaction recovery), confirmed its receipt, and only then reached `review_draft`'s deterministic-ID rejection. That rejection was too late: canonical bytes and the wrong-operation receipt could already be committed.

Separately, `cancel_acceptance` trusted the requested filename operation for receipt lookup/unlink without comparing it to the validated manifest operation. Renaming a valid committed handoff bypassed its actual receipt. `recover_acceptance` could skip a misnamed file when accepted metadata matched the manifest operation, before detecting filename mismatch; matching rewritten accepted metadata also concealed a non-derived manifest operation.

## Minimal correction boundary

Only `session_learning_extensions.py` production code changed for this revision:

- Extract the unchanged deterministic recipe into `acceptance_operation_id`, reused by the actual producer, reviewer and prepared validator.
- Add the pure cross-field operation check inside the earliest shared `validate_prepared_binding`, after draft/hash and manifest type checks and before canonical binding lookup. Unsupported/non-derived preparations raise the existing held/reprepare error; no payload repair or rewrite occurs.
- Compare the requested cancellation operation and scanned recovery filename stem to the validated manifest operation before receipt following, canonical ownership/writes, draft mutation or accepted-metadata skipping.

Public completion still validates the persisted exact handoff under its existing acceptance lock before entering `_complete_acceptance`. Normal apply/recovery, shared canonical lock ownership, project staging, guard-v1/prepared protocols, receipt fingerprints, canonical 4/2/3 schemas, scopes, routing and Option A history trust are unchanged. This is identity consistency validation, not new manifest fingerprint authentication.

## Regression evidence (actual execution)

Eight new tests were added to `tests/session-learning/test_user_store_completion.py`:

- Public complete and recover reject a persisted current-version handoff whose manifest operation and matching filename are both changed to `accept.not-derived`, preserving the complete fixture file-byte inventory.
- These two cases include a real interrupted shared-canonical transaction: a bounded subprocess takes production shared ownership, executes `apply_file_transaction`, and terminates with exit 23 after replacement writes. The fixture verifies retained journal, backups and orphan; rejection preserves journal/backups/canonical/derived/staging/receipt bytes rather than merely asserting mocked call counts.
- Recovery reports a deferred invalid handoff rather than silently skipping matching rewritten accepted metadata.
- Cancellation rejects a misnamed valid handoff both before commit and after a real canonical receipt commit (the receipt-bypass reproduction).
- Recovery reports a misnamed already-accepted handoff instead of silently skipping it.
- Raw, unfiltered production CLI `recover-acceptance` and `cancel-acceptance --operation-id` use explicit fixture root/home/data paths, bounded 30-second subprocesses, deferred JSON/error assertions and byte preservation checks.
- A valid exact handoff recovers the owned partial transaction, accepts, and replays without changing fixture bytes.

The existing fresh family also exercises A/B shared-global receipt isolation, valid cancellation, completion, replay, postcommit recovery, legacy guard handling and canonical contention.

### RED / GREEN

All production edits occurred after RED. An initial RED run exposed six failures; inspection corrected a new CLI test's positional argument to the actual required `--operation-id` flag before the definitive RED rerun. Definitive RED: **8 tests, 7 failures, 0.949s**, exit 1. The valid recovery/replay control passed. Failures showed successful invalid cancellation, canonical recovery byte changes, late receipt/revision rejection and silent recovery skips.

After the minimal production correction:

- New identity tests: **8 passed in 0.937s**, exit 0.
- Complete user-store family: **85 passed in 19.371s**, exit 0.
- Fresh isolated complete session-learning suite: **457 passed in 74.098s**, exit 0.
- `git diff --check`: exit 0.

Commands from `/home/sean/Code/skills` used this environment prefix (fixture HOME directories created in scratch before execution):

```sh
env -u PLUGIN_DATA -u CLAUDE_PLUGIN_DATA -u PLUGIN_ROOT -u CLAUDE_PLUGIN_ROOT \
  HOME=/home/sean/.hermes/cache/scratch/u01c-identity-home \
  USERPROFILE=/home/sean/.hermes/cache/scratch/u01c-identity-home \
  PYTHONDONTWRITEBYTECODE=1 UV_OFFLINE=1 UV_CACHE_DIR=/home/sean/.cache/uv \
  TMPDIR=/home/sean/.hermes/cache/scratch \
  rtk uv run --no-project python -m unittest discover \
  -s tests/session-learning -p test_user_store_completion.py -k identity -v
```

Family: same prefix with `-p 'test_user_store*.py'` and without `-k identity -v`. Full: same prefix with a separate fresh `u01c-identity-full-home` for both HOME/USERPROFILE and no `-p`/`-k` selection. CLI subprocesses inside the regression test invoke `sys.executable` directly, without RTK filtering.

## SHA-256 identities

Measured after the successful full suite:

| File | SHA-256 |
| --- | --- |
| `plugins/mullans-productivity/skills/session-learning/scripts/session_learning.py` (unchanged by this revision) | `30c3ac181fab841ce972b04bc95365123a2c6e90ffe4b7591099e3005d5ca947` |
| `plugins/mullans-productivity/skills/session-learning/scripts/session_learning_extensions.py` | `e5d45b56db5b04f64e8680f0c29777e68278cfa26b48a421d12d8e04fe91d726` |
| `tests/session-learning/test_user_store_completion.py` | `3bf512b52d815d904304862f231a053929471ce643372bcd8d87168347423511` |

## Limits and scope

Only disposable owned fixture homes/projects were initialized or changed. The actual home lesson store was not read or initialized; no real project lesson store was initialized or migrated. No remote/network/dependency action, deletion of actual stores, commit, or change to accepted/frozen benchmark artifacts occurred. Preexisting repository modifications remain in place. Prior approval-blocked ancillary inspection was not retried. Native Windows/macOS and independent review remain unverified; suite elapsed times are not performance acceptance.
