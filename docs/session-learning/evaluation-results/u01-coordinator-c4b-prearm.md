# U01 C4b.1 — private prearm evidence

**ACCEPTED for C4b.1 private evidence only**, after parent post-fix execution and sequential independent static SPEC/QUALITY. Based on reviewed HEAD `0e917e5315063448bd7a39e55af2967854e6bbaf`; historical worker execution and remediation are preserved below.

## Implemented boundary

Only coordinator runtime code and the new prearm test module were changed. No engine, backend/import, migrate, hooks, CLI, existing tests, plan, ledger, or AGENTS changes were made by this worker.

- `_read_forward_inputs` closes original C1 or exactly one armed original-next-domain layout. It rederives closed baseline/candidate/inventory/context/journal evidence and checks the exact union of referenced blobs, including initial readiness. Extra, missing, linked, unreferenced, malformed, or partial artifacts refuse without repair.
- `_revalidate_forward_authority` shares immutable identity/assertion/original-locator checks with the original private authority reader. Their reader functions remain internally fixed. Public C1, the old prepared reader, and the old C3b adapter continue refusing armed jobs. Authority observations remain immutable inputs with `authorization='not-granted'`.
- `_persist_domain_prearm` repeats real authority, C2, initial directory bindings, physical input checks, original baseline capture/validation, closed C3a derivation, and nofollow checked preimage/metadata reads under stable **private** ownership. It does not acquire a canonical lock.
- Evidence uses the unchanged prepared-envelope fields, original C1 lock/binding map, empty owned-directory records, raw SHA-addressed blobs, complete every-domain original baselines, and independently predicted schema-1 engine journal bytes. Effective indices include absent preimages; unchanged and absent-deletion noops are not journal writes.
- Actual ordering is immutable blobs → immutable prepared envelope → fsynced temporary summary → atomic summary replacement → directory fsync → closed readback. Complete exact retries freshly validate and return identical bytes without writes. Partial artifacts are retained and refused.
- The intermediate existing-root/parent limit is enforced before private writes. No canonical directories, transaction metadata, marker, context, source bookkeeping, readiness, recovery, or publication are executed. Zero-target domains explicitly raise `ValueError('verified-no-write domain is not armed')`; this bytes API does not invent an empty journal or advance progress.

Shared parsing rejects duplicate keys and nonfinite values. Small assertion/job/readiness caps remain unchanged. Raw plan/physical reads retain the shared 64 MiB contract and 256-domain limit; evidence metadata does not use small-envelope per-string/container caps or encode raw bytes as arrays/base64. The regression exercises exactly 17 MiB; it is not represented as an exhaustive 64 MiB capacity proof.

## Initial implementation evidence — before action-guard remediation

All test processes used a fresh scratch HOME and USERPROFILE **before imports**, scrubbed the four plugin location variables, and used the offline cached no-sync runner. No install, network, benchmark, live-home job, or raw live CLI command was used. All test invocations were bounded with a 600-second tool timeout.

Common command prefix (fresh `testhome` for every invocation):

```sh
testhome=$(mktemp -d /home/sean/.hermes/cache/scratch/c4b-prearm-test.XXXXXX)
env -u PLUGIN_DATA -u CLAUDE_PLUGIN_DATA -u PLUGIN_ROOT -u CLAUDE_PLUGIN_ROOT \
  HOME="$testhome" USERPROFILE="$testhome" PYTHONDONTWRITEBYTECODE=1 \
  UV_OFFLINE=1 UV_CACHE_DIR=/home/sean/.cache/uv \
  TMPDIR=/home/sean/.hermes/cache/scratch \
  rtk uv run --no-sync python -m unittest discover -s tests/session-learning -p PATTERN
```

| Invocation / pattern | Actual result |
|---|---|
| Initial owned prearm RED, `test_user_store_prearm.py` | 1 test, expected failure: private prearm persistence missing, 0.440 s |
| First owned prearm GREEN | 1 test passed, 2.104 s |
| Zero-target RED | 2 tests, expected failure: forbidden `_prepare_domain` called for zero-target, 2.353 s |
| Initial worker final focused `test_user_store_prearm.py`, before action fix | **27 passed, 9.857 s** |
| `test_user_store_coordinator.py` | 25 passed, 2.688 s |
| `test_user_store_transitions.py` | 17 passed, 5.118 s |
| `test_user_store_preparation.py` | 17 passed, 0.268 s |
| `test_user_store_transition_import.py` | 35 passed, 6.842 s |
| `test_user_store_import.py` | 34 passed, 2.103 s |
| `test_user_store_guarded_transactions.py` | 21 passed, 0.208 s |
| Full `test_*.py`, before final extra fail-on-call/fsync instrumentation | 783 passed, 256.737 s |

Initial worker full discovery before the action fix: **783 passed, 256.860 s**, using the same isolated prefix with `-p 'test_*.py'` and a 600-second timeout. Parent independently ran **783 passed, 258.114 s**, also before the action fix, after removing one extra EOF blank line from the coordinator. The initial worker's clean-diff claim missed that whitespace error; the parent's whitespace correction is preserved. These pre-fix passes do not establish the forward-action entry invariant.

Intermediate fixture failures were corrected in tests, not by weakening runtime validation: relative snapshot filtering, the valid `hold` review disposition, retained local authority, and restoration of a manifest blob already shared with the after manifest.

## Fix cycle 1 — forward-action entry guard (unaccepted)

Confirmed SPEC gap: `_revalidate_forward_authority` delegated to the shared authority reader, which legitimately admits rollback for old C1. An explicitly rollback-authorized external assertion therefore reached private forward lookup and returned rollback inputs; only the later `_fresh_prearm` check refused persistence. This did not meet rejection-before-private-lookup.

The narrow runtime correction adds an action type/tuple-membership guard at `_revalidate_forward_authority` entry, before `_authority_inputs` and its private reader. Only `apply` and `resume` proceed. The shared action allowlist, AUTH v2 schema, old `_revalidate_job_authority`/public `revalidate_authority`, and late `_fresh_prearm` defense are unchanged.

TDD first replaced the existing test's rollback-acceptance assertion, retaining the real external fixture explicitly authorizing `apply`, `resume`, and `rollback`. A fail-on-call `_read_forward_inputs` spy requires both the new authority API and persistence API to reject rollback, unknown strings, null, bool, list, and dict actions with `ValueError`, without lookup. The original prepared fixture also positively checks rollback through both old C1 authority APIs before any arming. The unchanged C1 suite independently exercises its existing exact-original rollback positive control.

All remediation test runs used fresh synthetic HOME/USERPROFILE before imports, the four-variable plugin scrub, bytecode suppression, offline cached no-sync runner, scratch TMPDIR, and 600-second tool timeouts as above. Actual results from this fix worker (not independent acceptance):

| Remediation invocation / pattern | Actual result |
|---|---|
| RED `test_user_store_prearm.py`, test changed before runtime | **27 tests, 1 expected failure, 10.015 s, exit 1**: explicitly authorized rollback reached the fail-on-call reader (`AssertionError: private lookup before forward action validation`) |
| GREEN `test_user_store_prearm.py` | **27 passed, 9.904 s, exit 0** |
| Unchanged C1 controls, `test_user_store_coordinator.py` | **25 passed, 2.991 s, exit 0** |
| Unchanged transition-import controls, `test_user_store_transition_import.py` | **35 passed, 7.264 s, exit 0** |
| Full `test_*.py` after all runtime/test edits | **783 passed, 255.362 s, exit 0** |

Raw whitespace gate: `rtk proxy git diff --check` produced no diagnostics and exited 0 after remediation; the parent's EOF correction remains intact.

No tests or fixtures outside the owned new prearm module were edited. No runtime probes, new smoke commands, installs, network, canonical effects outside synthetic test fixtures, staging, or commits were performed by the remediation worker. Parent verification and independent review outcomes are recorded below.

## Owned coverage and fault limits

The new module imports fixture modules, not their TestCase classes into discovery. Its real AUTH v2/C1 regression retains an exactly 17 MiB whitespace-padded approved original through fresh persistence and closed readback, byte-for-byte. Existing user readiness and required canonical directories are real fixture inputs; the retained-record fixture passes the real local store validator. The positive path has fail-on-call spies for canonical locks, atomic writes, initialization, ordinary/guarded core transactions, and recovery, plus canonical byte/directory/inode/mode snapshots.

Other owned tests cover independently constructed expected candidate rows and engine journal bytes from fixture preimages; import ID, postinventory/context, original baseline manifests, target identities, absent readiness, immutable retry, exact private file modes/nlink, armed-summary closure, outer-digest-repinned semantic corruption, rehashed manifest corruption, duplicate/nonfinite JSON, missing/unreferenced/linked blobs, unexpected layout, original-locator redirection, external authority substitution, authorized rollback refusal, retain-true and retain-false original drift, FIFO/directory/symlink originals, missing/partial baselines without live fallback, initial absent root, original missing target parent, source/pending-context/root/preimage drift, and repeated authority/world checks under private ownership.

Actual file and directory fsync calls and summary replacement are observed without replacing their real implementations. Injected errors after a blob, after prepared evidence, and before summary replacement leave fail-closed partial private state and execute no canonical writer. These are process-interruption ordering tests, not power-loss durability claims or exhaustive syscall-fault enumeration.

The rare deletion/unchanged/absent-deletion index-gap case is explicitly a **codec boundary** with substituted C3a candidate output, not a claim of a real production deletion or active callback acceptance. The ordinary candidate/journal test instead uses real closed C3a derivation. A separate same-byte inode-replacement test demonstrates that reading evidence does not compare a postreplacement target inode to an original one; fresh arming retry does reject changed preimage identity.

## Remaining gates

No C4b.2 exclusive scaffold provenance, held canonical-FD proof, active transaction proof, journal acquisition exception, callback, or composed foreign-domain guard is implemented or claimed. All journals still block ordinary transition validation. No clean logical prefix is adopted as job-owned physical progress.

C3b publication, clean afterstate bookkeeping, guarded interrupted recovery, C5 progress/orchestration, history/control records, readiness publication, compensating rollback, and CLI remain future work. Acceptance of this evidence-only cut accepts none of those gates.

## Independent acceptance

Parent independently executed the post-fix full isolated suite: **783 tests passed in 257.210s**, exit 0, with raw `rtk proxy git diff --check` also clean. Independent static SPEC re-review verified the early forward-action refusal and preserved old C1 rollback controls, then returned PASS. Subsequent independent static QUALITY inspected the actual coordinator changes, tests, report, reviewed plan and surrounding authority/derivation/private-layout paths and returned PASS with no concerns, logic errors or suggestions. Neither reviewer ran tests/probes or claimed parent/worker execution. Runtime code was unchanged after those verdicts.

This accepts closed private prearm evidence, fresh forward authority and private persistence only. It does not grant canonical ownership or permission to execute a transaction, and it does not establish active-journal/scaffold proof, publication or guarded recovery.
