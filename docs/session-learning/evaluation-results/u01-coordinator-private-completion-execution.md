# U01 C5.2 — retained-owner first writing USER private completion

## Outcome and scope

Implemented against accepted HEAD `99ab16bbb911e181d9000f6299283d56cb42bf0f`, left uncommitted for the parent's fresh independent full → SPEC → QUALITY gates. This is **first writing USER publication plus private recording only**, not all of C5, job completion, progress/resume, lost-return adoption or recovery.

The new fixed B `_publish_and_complete_first_user` starts only from pristine C1 with empty original prefix, executes the same one guarded canonical transaction and actual active-validator callback as the old publisher, records USER privately under the same ownership, and returns only after the real contexts close normally. Its six-key observation changes only `status='published-recorded'` and `job_private_state='applying-user-committed'`. The job remains `phase='applying'`, sequence 2, USER committed, every other domain pending; history/readiness/rollback and original immutable metadata remain unchanged.

“Composition” is the reviewed dependency cut landing together. Persistence is deliberately **not** an all-or-nothing multi-file operation: committed.json precedes temporary-summary creation and summary replacement. Unsupported partial states are preserved and refused, not repaired.

## Implementation seams and preserved gates

Only these runtime files changed, under `plugins/mullans-productivity/skills/session-learning/scripts/`:

- `session_learning_user_store_coordinator.py` (C): shared retained-domain acquisition/layout body, fixed P0/A1/U2 `_read_completion_inputs`, fixed `_revalidate_completion_authority`, shared actual `_owned_domain_prearm_body`, and fixed `_owned_first_user_completion`.
- `session_learning_user_store_import.py` (B): one `_publish_first_user_held` canonical body, old/new fixed wrappers, and one `_clean_user_poststate_body` algorithm behind fixed A1/U2 acquisition wrappers.

The owning body retains the old early authority/original-world checks, frozen original C1 job/AUTH/raw/baselines before mkdir, exclusive directory creation and actual memory-owned identities, private-outer ownership and checked-canonical-inner FD, repeated shared prewrite checks, and persisted A1 readback. It shares invocation-local facts internally; the old outward yield is still the exact raw prepared bytes. Shared creation-chain/original-anchor/owned-pin checks run unconditionally inside the canonical scope, including exceptions and unsupported partial completion. The old wrapper retains its A1 authority/exact-prepared finally checks; the new wrapper does not impose A1 closure on U2 or partial IO.

Before completion IO, the new owner reacquires real external/retained forward authority, compares against captured original authority and exact invocation-created A1/prepared bytes, validates full blob closure and actual memory-owned rows/pins, and performs fresh ordinary public C2 `completed=['user']` plus physical/world proof. It does not recapture original baselines, run PREWRITE after canonical publication, or accept the publisher result as permission.

The accepted single pure C5.1 codec produces the unchanged ordered seven-field record: `schema_version`, `job_id`, `destination`, `prepared_sha256`, `import_id`, `domain_revision`, `poststate_sha256`. The 13-field prearm stays immutable, including its descriptive active-journal claim. Raw prepared SHA is distinct from logical hashes. Poststate hashing still uses the independently rederived C3a ordered inventory/context/revision through the existing E serializer, not parsed nested-object insertion order.

Both committed bytes and the exact sequence-2 summary are preflighted from the controller's captured C1. Persistence uses existing exclusive 0600/no-overwrite/nofollow creation, write/flush/file-fsync/directory-fsync, `.job.json.completing`, `os.replace`, and job-directory fsync. Exact invocation expected prepared/committed/summary/retained-authority bytes are compared during readback, before the separate fresh full U2 clean-world proof, and again at the normal-success terminal guard. The shared proof covers ALL persisted original baselines, fresh public C2, physical sources/other domains, whole inventory/context/revision, exact raw and parsed marker, graph and original/owned pins. No new lock acquisition, canonical writer, recovery, producer annotation, readiness write or canonical projection occurs during bookkeeping.

New completion closure is exactly P0, A1, or U2. U2 adds only `domains/user/committed.json` to the A1 tree, with the same exact independently derived blob union plus original-ready blob. Existing C1 layout/inspect/authority/prepare-existing-job, old forward authority/reader, B armed/active/old clean-proof/old publisher, and the default importer remain strict at their previous gates. The unchanged C5.1 U2/orphan refusal controls pass. No old API acquires U2 writer/replay permission.

Publication tracking lives in the outer invocation and is set immediately after the real guarded core returns, before any shared postproof can fail, and remains in scope through owner exit. New postpublication failures explicitly report canonical publication completed, private completion not confirmed, phase possibly A1/partial/U2, maintenance required. They do not assert rollback/no effects or falsely call an existing U2 unrecorded. Old publisher error semantics remain unchanged.

## Actual tests and TDD history

New module: `tests/session-learning/test_user_store_private_completion_execution.py`. One discovered test class, 17 methods with meaningful subtest matrices; fixture imports are module-qualified, not imported/inherited TestCases.

All launches used a fresh synthetic HOME=USERPROFILE under `/home/sean/.hermes/cache/scratch` before imports; all four `PLUGIN_ROOT`, `PLUGIN_DATA`, `CLAUDE_PLUGIN_ROOT`, `CLAUDE_PLUGIN_DATA` unset; `PYTHONDONTWRITEBYTECODE=1`, `UV_OFFLINE=1`, `UV_CACHE_DIR=/home/sean/.cache/uv`, and scratch TMPDIR. Cached `rtk uv run --no-sync python -m unittest discover -s tests/session-learning -p ...` only. No install, network, alternate launcher, ad-hoc import/hash/AST/compile probe, benchmark or live-home migration.

| Actual run | Result | unittest wall duration |
| --- | --- | --- |
| Initial new execution module, before runtime implementation | 3 failures, each explicit missing `_publish_and_complete_first_user` assertion; genuine missing-feature RED | 0.002s |
| Initial implemented execution module | 3 passed | 11.444s |
| Unchanged `test_user_store_private_completion.py` | 15 passed | 24.602s |
| Unchanged `test_user_store_transition_publication.py` | 12 passed | 36.708s |
| Expanded execution matrix, first attempt | 12 methods, 28 failing fault subcases: test instrumentation bypassed the borrowed fixture's transparent fsync observer, so its pre-core fsync-evidence assertion failed before the intended injection. This was a fixture error, NOT production RED or successful fault coverage | 130.079s |
| Corrected observer chaining | 12 passed | 150.955s |
| Expanded normal-exit exception coverage | 16 methods, one intended ERROR: real owner-exit RuntimeError escaped the new postpublication maintenance classification. The error was the injected runtime exception, not fixture/import failure | 166.137s |
| New wrapper catches ordinary Exception after publication; final execution module | 17 passed | 174.496s |
| All `test_user_store*.py` controls | 502 passed | 534.213s |
| FULL `test_*.py` | **874 passed**, exit 0 | **590.196s** |

The full command was requested with a 900s tool allowance and promoted to a tracked background process because the foreground tool cap is 600s. The same process was waited to actual exit; no relaunch, timeout fabrication or disabled tests. Wait-window timeouts were polling windows only, not test-process termination. Its shell emitted two `(eval):1: can't change option: zle` lines; unittest completed OK. These are test durations, not performance measurements. Runtime and tests were not edited after this full run; this report is written afterward.

## Checked execution and negative controls

- Actual new end-to-end publication from formerly absent USER using an **exact 17 MiB raw approved C1 plan** and real AUTHv2, real core transaction ID/store/candidates, actual active callback, real cleanup, both private writes, exact U2 readback, full fresh proof, final guard and context release before result. Shared 64 MiB/256-domain, job/AUTH/evidence bounds remain unchanged; the accepted pure bounds controls pass.
- Transparent observation of the actual private context and canonical checked context/first actual FD, including live fstat identity through private creation/write/flush/file-fsync/dir-fsync/replace/readback/proof/finalizer. No second synthetic FD supplies the ownership assertion.
- Complete protected fixture byte/inode/metadata snapshots beginning after actual core cleanup remain unchanged during successful bookkeeping and private IO fault cases. Original prepared/blobs stay byte/inode-identical. Existing ready bytes remain identical; absent-ready positive paths do not create ready.
- Real controller-created children beneath an unchanged existing canonical root: success control and byte-preserving inner-inode replacement after receipt creation. Shared lifetime pins reject drift even when the root identity is unchanged.
- P0/A1/U2 reader positives; strict typed versions/sequences, domain order/maps/pending states, missing preparation, hash mismatches, inverse/history/readiness/rollback changes, extra fields/files/temp/blob, missing files, permissions, symlink and hardlink refusal. Raw preparation whitespace and nested object-key permutation remain readable with independently recomputed exact raw references; logical poststate derivation remains invariant.
- Exact invocation tests substitute structurally valid, fully repinned A1 authority/original-pin/ready/raw-summary claims and U2 committed raw/summary raw/alternate transaction+preparation+blob union. Independent reader acceptance is checked before the intended invocation comparison rejects, avoiding stale-outer-hash-only negatives. A separate set retains malformed/stale-reference negatives.
- Real source-only protected raw handoff/configuration-owner/reference-only/current-receipt whitespace drift at preentry, actual callback, postcleanup, after committed-file write, and after summary replacement before readback. Origin-checkout root replacement preserves bytes but changes the original physical root identity and refuses at those same boundaries.
- Real foreign guarded-core pending journals for both source-only and declared foreign domains at the same boundaries. Preentry does not enter A core; callback restores only A; later failures preserve A canonical poststate and the complete foreign subtree bytes/inodes. No foreign recovery or deletion.
- Pristine-C1 retained-copy resume succeeds only for missing/changed regular original with explicit retain-true. Apply, retain-false, symlink, FIFO and hardlinked original cases refuse without canonical/private progress. This is not ARMED/U2 resume: retries of every produced A1/partial/U2 refuse before ownership/core and preserve artifacts.
- Unknown owner/view/result/prepared/proof/callback/skip/frame/reader kwargs, nonempty prefix, project and zero-target requests refuse. Zero-target producer control verifies no ownership/scaffold/marker/core effects. Old 15 pure and 12 publication methods stay unchanged and pass, including their old U2 refusal controls.

## Actual private IO fault boundary table

The path/operation-controlled matrix wraps production helpers/streams/descriptors; injections occur only after real A cleanup. It covers before and after actual create/write/flush/file-fsync/directory-fsync for **both** committed.json and `.job.json.completing`, before/after replacement, before/after replacement-directory fsync, before/after readback, a committed partial-write, and the terminal authority guard. Every injection asserts actual held contexts, preserved protected snapshot, known bytes/state, no success and no reentry/adoption.

| Boundary | Checked surviving state / behavior |
| --- | --- |
| Before committed exclusive create | Exact A1, receipt absent, canonical clean poststate; completion reader still returns A1, writer retry refuses |
| After committed create / before write | A1 plus empty orphan receipt, unsupported closure, preserved |
| During committed partial-write | A1 plus exactly the first five planned receipt bytes, unsupported closure, preserved |
| After receipt write or around flush/file-fsync/directory-fsync | A1 plus complete orphan receipt, unsupported closure, preserved; no summary adoption |
| Before temporary create | A1 plus complete receipt, unsupported closure |
| After temporary create / before write | A1 plus receipt and empty temp, unsupported closure |
| After temporary write or around flush/file-fsync/directory-fsync | A1 plus exact planned receipt/temp summary bytes, unsupported closure |
| Before replace | A1 plus complete receipt/temp; no cleanup |
| After replace / around job-directory fsync / readback fault | Structurally valid exact U2 may remain; invocation raises maintenance error and never reports success |
| After full U2 proof at terminal guard | U2 preserved, finalizer failure refuses success |
| Shared helper postcleanup proof raises before helper return | A1 + canonical poststate, no private receipt; outer tracking still classifies postpublication |
| Actual normal checked-owner exit raises OSError or RuntimeError | U2 + canonical poststate preserved, no successful result before context release |

Later source drift at receipt-write/readback boundaries may likewise leave structurally valid U2 but the independent full world proof refuses success. Closed consistency is not world proof, consent, creation provenance or authorization to retry.

## Limits and handoff

These are bounded exception/fault injections with real filesystem IO and actual synthetic producer/core execution, **not** killed-process experiments. No child process was spawned for interruption testing. No power/kernel/storage/host crash, short successful OS write without an exception, hostile concurrent ancestor rename, tamper-evident history or native Windows/macOS guarantee is claimed. Process-interruption ordering assumes the kernel/filesystem remain alive and explicit all-writer quiescence; there is no new global fence.

No readiness/history/inverse generation, next-domain/project publication loop, completed-prefix writer, ARMED/U2 entry, lost-return classification, partial cleanup/adoption/repair, generic recovery, CLI/hook/producer/schema change or later receipt-backed annotation policy was added. Canonical normal receipts remain distinct from private USER completion. Producer source files are untouched by the real migration path; intentional fixture mutations are tests only.

The parent's AGENTS/plan/ledger changes are protected and were not edited or staged here. Accepted tests/reports remain untouched. Nothing was staged or committed. New report plus new execution test and C/B are the only owned deliverables. Parent must independently rerun full, then SPEC and QUALITY, and own any scoped staging/commit excluding protected files. A tracked-only raw `rtk proxy git diff --check` passed before this report; the new-file staging gate remains the parent's responsibility.

## Parent acceptance

Parent independently executed the final isolated full suite: **874 tests passed
in 587.216s**, exit 0, with the tracked raw whitespace gate also passing. The
actual background process `proc_bca672d34379` completed normally; an earlier
180-second observation-window timeout did not terminate or relaunch the suite.
The command emitted the two previously observed zle warnings and a TERM warning;
their provenance remains undiagnosed, and the actual final exit was 0.

Sequential independent static SPEC and QUALITY both passed after inspecting
the actual runtime diff, complete new tests/report and binding contracts.
Neither reviewer ran tests, imports, probes, compilation, timing, network or
live-state operations, and their verdicts do not substitute for or claim the
parent/worker executions. Test durations are not performance measurements.

QUALITY found no security or logic defects. Its nonblocking docstring suggestion
is explicitly assigned in the owning plan to the next progression slice:
clarify `no resume` as `no progressed-job resume/adoption/progress loop`, retaining
pristine-C1 explicit retained-copy resume positives and A1/partial/U2 reentry
refusals. No runtime or test code changed during/after the parent's final run.

Acceptance is bounded first-writing-USER publication plus private recording,
not job completion, multi-domain/project progression, readiness/history,
recovery/lost-return adoption or final paired performance acceptance. No live
invocation is authorized. Scoped staging included both new files; the raw
staged whitespace gate passed with exit 0 before commit. `AGENTS.md` remains excluded.
