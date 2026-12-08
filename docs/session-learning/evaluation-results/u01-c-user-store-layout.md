# U01-c user-store layout — PARTIAL, NOT ACCEPTED

## Provenance decision resolved; completion still pending

The user explicitly approved **Option A**, stating that tamper-evident history is unnecessary. Complete existing-schema session/endpoint identity and source-project checks plus fresh causal validation against the selected current raw history. Current raw metadata/content is trusted; no immutable historical-content/origin authentication is claimed. The discovery/options below are retained as history, not an unresolved decision. Origin implementation and the other acceptance gaps still need completion and independent review.

This work is **not a completed U01-c slice**, is not a release, and has not had the independent SPEC/QUALITY or paired-performance gates. First-pass readiness, routing, recovery ownership, and discovery changes are present. Origin reinterpretation (task D), comprehensive acceptance/readiness coverage, and final integration remain incomplete.

The existing historical-evidence protocol does not contain an immutable raw-source-content commitment:

- `session_learning_history.py::_build_candidate` computes `source_fingerprint` from `[host, session_id, failure_event_id, verification_event_id]` only.
- Its `content_fingerprint` commits `{contrast, causal_roles, behavior_delta}`: the editable interpretation, not raw input content or the original cwd.
- `_stable_event_id` commits session ID and event identity, not event bytes. Normalized events have `input_fingerprint`, but canonical schema-2 evidence does not preserve it.
- Existing `EvidencePatchTests.test_reinterpretation_rescans_source_and_recomputes_content_hash` deliberately permits a changed contrast and computes a new interpretation hash. Consequently comparing a later automatic interpretation with the previous interpretation hash cannot authenticate the original source, and can reject valid prior explicit reinterpretations.

An isolated executable probe changed the original failure event's normalized `input_fingerprint`; both candidate hashes remained unchanged:

```text
source_fingerprint  f8ebfcb8b543e99c7612273127f1db347dd5c6148661b05950fe224c0251d359
content_fingerprint 637f96ead7a545b4a98d2dc41651eeb71fe87824cbdc24dcdc998e47116ed333
changed_normalized_input_fingerprint: true
source_fingerprint_unchanged: true
interpretation_fingerprint_unchanged: true
```

This demonstrates a limitation of the existing commitments, not a claim that raw history is adversarial. The requirement to verify the original raw session/event fingerprint needs its intended verification strength settled before changing origin behavior. No origin-validation code, canonical schema fields, or history module were changed to pretend this limitation is solved.

Options for parent/user review:

1. **Existing-protocol interpretation:** explicitly accept session/endpoint identity plus fresh causal revalidation, not byte/content authentication. Select a unique source session, validate endpoints against its existing identity hash, normalize under its raw metadata cwd, and support an explicit source-root argument matching that cwd. Clearly document the trust in current raw metadata and the absence of historical raw-content authentication. Existing canonical schemas can remain unchanged.
2. **Stronger source commitment:** review a versioned immutable source-content/origin commitment and its legacy-evidence policy before implementation. Do not silently add fields, change existing fingerprints, or retrospectively label old records verified.
3. **Hold old local reinterpretation:** preserve self-contained evidence for audit/retrieval, but fail closed on reinterpretation until a separately reviewed provenance decision. This would need acceptance-criteria approval because it does not deliver the requested successful old-local reinterpretation behavior.

## Implemented first-pass contracts

### Readiness and explicit empty initialization

Stable destination: `<home>/.agents/learning/user`.

Marker filename: `ready.json`; exact JSON object schema:

```json
{"schema_version":1,"layout":"shared-user-v1","state":"ready"}
```

The version must be a real integer, not a boolean. Readiness reads at most 1,025 bytes and rejects markers over 1,024 bytes, malformed JSON, extra/missing fields, unsupported values, and symlinked canonical ancestry/marker. No initializer or legacy scan runs in the readiness check.

Public APIs in the existing engine module:

- `user_store_path(*, home_dir=None)` — resolution only.
- `user_store_ready(*, home_dir=None)` — bounded read-only boolean check.
- `require_user_store_ready(*, home_dir=None)` — explicit-maintenance error.
- `init_user_store(root, *, home_dir=None, recover_empty_initialization=False)` — explicit empty preparation only.

Real CLI:

```text
python session_learning.py init-user-store --root <fixture-project> --home-dir <fixture-home>
python session_learning.py init-user-store --root <fixture-project> --home-dir <fixture-home> --recover-empty-initialization
```

Before creating the private user directory, empty initialization inspects all legacy partitions and the destination. Unknown/nonempty canonical layouts require a reviewed U01-d plan; source state is not altered. Cases, receipts, pending journals, acceptance handoffs, accepted drafts, unexpected partition keys/layouts, folder-position files/symlinks and unreadable traversal are refusal cases. Known ordinary unprepared staging remains in place; empty legacy record/transaction directories are retained. No archives or user data are cleaned.

Publication occurs last under the user-directory OS lock. A newly created directory uses mode 0700 on POSIX; readiness creates no persistent lock file. A ready valid marker makes repeats idempotent without reinitializing canonical data. Malformed ready markers are blocked, not healed.

Interrupted empty creation without any files can be retried after full preflight. Interrupted publication leaves `.ready.pending.json`; only the explicit recovery flag can publish a complete valid pending marker, after a fresh all-partition empty preflight. A malformed/partial pending marker, canonical journal or any other destination data is not auto-recovered or approved; it requires reviewed recovery/U01-d handling. There is no automatic readiness publication merely to enable canonical recovery.

### Shared canonical routing and operational separation

`store_path(..., authority="local")` now selects the stable user destination, independent of project. Project authority still selects `<project>/.session-learning`.

Canonical manifest/typed transactions, guarded record reads, rebuilds, schema migration and acceptance cancellation use the existing explicit `canonical_target` seam for local user-directory ownership. Project canonical root ownership is retained. Configuration, staging and acceptance-directory coordination remain project-bound. Hooks do not acquire canonical writer locks.

The U01-b protocol-before-recovery rule remains covered, including null-versus-omitted guards, pending-byte preservation, recovery-before-prepare/freshness and receipt replay ordering. Existing synthetic shared-writer tests now initialize the real user destination and exercise production routing without routing/lock-target mocks.

New prepared acceptance handoffs carry operational fields `prepared_schema_version: 1` and `canonical_binding`, a hash binding authority and resolved canonical destination. Unversioned/differently bound prepared handoffs defer with re-review/reprepare guidance before canonical application. These are operational handoff fields, not canonical record-schema changes. Historical receipt-link reconciliation remains U01-d work.

### Discovery and hooks

A global user directory is never a project marker. Discovery uses project stores, project-keyed operational ownership and Git directory/file boundaries; it does not spawn Git per hook. Node bootstrap now also stops config inheritance at project-keyed operational ownership and resolves cwd through the filesystem.

Ready general local guidance is retrieved in unrelated and relocated project contexts without a project canonical store, even with activity audit off. Drafting consent remains project-local. Unready local retrieval skips canonical loading/fallback and emits the existing finite `unavailable` source-status metadata without recurring model context, initialization, canonical writes or canonical locks. Project guidance continues working.

## Validation evidence

All Python test/application processes were started with both HOME and USERPROFILE isolated, the four plugin root/data environment overrides cleared, scratch TMPDIR, `UV_OFFLINE=1`, cached `UV_CACHE_DIR=/home/sean/.cache/uv`, and `PYTHONDONTWRITEBYTECODE=1`. CLI subprocesses used explicit fixture root/home. No dependencies or network calls were used.

TDD observations:

- Initializer RED: CLI rejected missing `init-user-store`; readiness/initializer APIs were absent. GREEN: 16 new initialization/readiness tests.
- Routing RED: different A/B paths, missing global lock target, and uninitialized maintenance writes. GREEN: real shared routing/readiness gates.
- Handoff RED: an old local preparation reached canonical application before its later draft/receipt error; new binding validation stops it before publication.
- Discovery RED: the shared directory claimed a nested cwd as a project, and unready local source metadata was `missing` rather than unavailable. GREEN after discovery/readiness changes.
- Activity-off global retrieval exposed the previous no-project/activity-off early return; the new test now passes without Git spawning.
- Node RED: an inner operational-only owner inherited the outer configured interpreter. GREEN after bootstrap ownership-boundary handling.

Fresh full-suite command:

```sh
env -u PLUGIN_DATA -u CLAUDE_PLUGIN_DATA -u PLUGIN_ROOT -u CLAUDE_PLUGIN_ROOT \
  HOME=/home/sean/.hermes/cache/scratch/u01c-home \
  USERPROFILE=/home/sean/.hermes/cache/scratch/u01c-home \
  UV_OFFLINE=1 UV_CACHE_DIR=/home/sean/.cache/uv PYTHONDONTWRITEBYTECODE=1 \
  TMPDIR=/home/sean/.hermes/cache/scratch \
  rtk uv run --no-sync python -m unittest discover -s tests/session-learning -p 'test_*.py'
```

Observed: **414 tests, 59.124 seconds, OK** before final annotation/comment-only cleanup. Fresh post-cleanup full-suite rerun: **414 tests, 60.332 seconds, OK**; `git diff --check` passed and HEAD remained `960d2bf398115b4319a2cba22abcfd8e67173f5b`. This is a regression-suite result, not proof that all U01-c acceptance criteria have been implemented.

Direct Python CLI smoke passed initializer help, first initialization, idempotent initialization, canonical manifests for both authorities, both-authority audit/validate, local reflection paging/read, and local/project rebuild. The Node launcher returned zero and emitted guidance. Complete project and global canonical/derived file hash maps were identical before and after the hook and subsequent validation. Smoke artifact: scratch `u01c-partial-smoke.json`; probe script: scratch `u01c_partial_probe.py`. An initial smoke attempt correctly rejected unsupported `reflection-context --limit`; the corrected documented smoke used supported arguments and passed.

### Frozen benchmark fixture compatibility

`tools/session-learning/benchmark_retrieval.py` is unchanged. Its equivalence correctness probe creates the local directory with `mkdir(parents=True)` and no `exist_ok`; required explicit initialization now creates that directory first. `test_retrieval_benchmark.py` therefore wraps only fixture preparation to call the real initializer, and adapts mkdir only for the exact already-prepared fixture user directories. Runtime routing/readiness, load/fallback assertions, output equivalence and report contracts are not bypassed. The fixture's previous no-`.agents` assertion now asserts only the explicitly created readiness marker. A standalone frozen runner needs an equally explicit setup adapter for later paired trials; none of these unit-suite runs is a new U01 performance claim.

## Incomplete / not claimed

- Task D origin-specific reinterpretation and its raw-source verification decision above.
- A full root-independent audit/validation review and tests, including uniformly refusing unreadied local audit/search/reflection rather than just the guarded maintenance entry points already changed.
- Full shared local acceptance completion/cancellation contention coverage and exhaustive destination-binding/legacy-handoff variants.
- Complete malformed operational-layout/readiness adversarial coverage and explicit reviewed recovery policy for partial pending markers.
- Complete nested Git/worktree Python/Node consent agreement matrix.
- Final references/help integration beyond the initializer and current lock documentation.
- Independent SPEC then QUALITY, paired baseline performance, retention approval, commit or release.

Only Linux was executed. No native Windows/macOS locking, filesystem-permission, realpath/case-folding or Node bootstrap result is claimed. Canonical lesson/evidence/manifest schemas remain 4/2/3. No live home/project initialization, migration, installation, cleanup, remote operation or commit was performed. Parent plan/ledger, accepted reports and benchmark source were not edited. The preexisting unstaged AGENTS.md diff was left alone.

## Candidate file hashes

```text
1b725d2ac414e4eac0d4f4199c422dae44a4592428a79e0a4599b7375c70a328  session_learning.py
527d988635a3bc80a93d03f7850d5fe89edf196d7c1e8e67f73cef7298331d05  session_learning_extensions.py
87f82f38a976a6bb862eeca010909ae690c71bc08ab2c3df798ea534d3b8d64f  session_learning_migrate.py
c89f61846cdac545b1b4119eaa2c040618b9ce1d5dcc03adba517b6d4c1df03d  session-learning-hook.js
9288d16249d57015cb25361d9176fd328b030962d687ac65ff891caba0a9e2a3  test_user_store.py
eaa2f4d97addb9a40cf1e63e009183b967ce8df93ad8f4ac0bcc209dc4eedd72  test_user_store_layout.py
81864f7562443deddedddf22fc870b904bfef3c9edeb4b399fd9f2459910f2b1  benchmark_retrieval.py (unchanged)
153846548c3602542affaca70c4748421b1fcf3c9e025bb623d6bfe1e20fef87  u01c-partial-smoke.json (scratch)
```
