# U01-c origin reinterpretation — Option A development evidence

Status: origin reinterpretation implemented and tested; **not** acceptance of the remaining U01-c readiness/layout work or the later SPEC/QUALITY gate.

Base: `feat/session-learning-retrieval-diagnostics`, HEAD `960d2bf398115b4319a2cba22abcfd8e67173f5b`, with pre-existing uncommitted U01-c work preserved. No commits.

## Contract and scope

- Explicit `apply_manifest(..., authority='local', home_dir=..., source_root=...)` / `apply-manifest ... --authority local --source-root ...` can reinterpret general user evidence originating at A while invoked at unrelated B.
- Identify the source by the recorded Codex host, session ID, failure/verification endpoints, source fingerprint and evidence ID relationship. Discover a **unique session ID across current and archived history before filtering any cwd**. Duplicate sessions at different cwd values are ambiguous, not a context-selection mechanism.
- Local evidence normalizes and rescans under the selected **current metadata cwd**, not B. Optional `source_root=` / `--source-root` asserts an exact normalized match to that cwd; it does not override it. Without the assertion, current cwd is trusted. No inferred hash-root lookup, new record fields, or metadata commitments.
- Project-authority evidence retains the invoking-project restriction: source cwd must be that root or a descendant. An unrelated `source_root` cannot override project authority.
- Reject foreign/duplicate event identity, missing referenced events, role/order problems, failures that are no longer observable, invalid repairs/verification, and fresh causal attribution failures. Re-run the existing miner on current normalized events to enforce user boundaries, stronger intervening explanations and proximity limits, rather than checking isolated endpoints alone.
- Existing typed evidence patches, old-record `expected_sha256` checks, immutable IDs/source relationships, explicitly authored prose, and transaction recovery remain intact. No hook-wide history scan, automatic canonical prose rewrite, new signing/audit subsystem or schema additions.

### Trust limitation (intentional Option A)

This **does not authenticate historical raw bytes**. The current raw metadata and content are trusted. `source_fingerprint` identifies host/session/endpoints; it is not a raw-input digest. `content_fingerprint` describes editable contrast/roles/behavior delta, not immutable history. A prior valid reinterpretation may change it; a subsequent reinterpretation still succeeds with the current canonical record hash. Changed raw inputs also may pass when identity and the freshly rescanned causal recovery remain valid.

An optional source-root assertion detects a different current cwd; without one, no historical cwd commitment exists to compare against. A session whose recorded cwd is a nested directory uses that directory as the local normalization origin. Project normalization retains its existing invoking-root/descendant contract. Existing bounded discovery/read budgets still apply; unsupported hosts/history and ambiguous/unreadable sources are not bypassed.

Byte-preservation assertions cover normal rejection with canonical/derived fixture files already present. Existing intentional recovery of interrupted transactions remains before state-dependent preparation; this work does not redefine recovery as a read-only operation. Existing exact operation-receipt replay remains a replay, not a fresh reinterpretation.

Self-contained local validation, audit and lesson retrieval do not require history or the original checkout. Explicit reinterpretation alone requires readable source history.

## Tests first and actual execution

All shell commands started with an isolated HOME and USERPROFILE **before imports**, cleared plugin variables, disabled bytecode, and used cached offline uv. No real user-store initialization/migration, actual-home store inspection, project ZA4 writes, installation, remote or dependency/network access occurred. Fixture initialization used only explicit temporary home directories under the scratch TMPDIR.

RED used this prefix (then the origin test command below), before runtime changes:

```sh
export HOME=/home/sean/.hermes/cache/scratch/u01-origin-agent-home USERPROFILE=/home/sean/.hermes/cache/scratch/u01-origin-agent-home PYTHONDONTWRITEBYTECODE=1 UV_OFFLINE=1 UV_CACHE_DIR=/home/sean/.cache/uv TMPDIR=/home/sean/.hermes/cache/scratch
unset PLUGIN_DATA CLAUDE_PLUGIN_DATA PLUGIN_ROOT CLAUDE_PLUGIN_ROOT
uv run --offline --no-project python -m unittest discover -s tests/session-learning -p test_user_store_origin.py -v
```

Final pre-implementation RED: **11 tests, 4 failures, 5 errors, 0.749s**. Expected missing behavior was observed: A-origin evidence could not be found from B; source-root API/CLI was absent; duplicate session IDs at different cwd could escape ambiguity; direct origin validation accepted a forged source fingerprint and a user-boundary-broken recovery. The latter two were independent failing public history-validator tests, not masked by B's pre-existing source lookup failure.

Initial minimal GREEN: **11 tests passed, 1.046s**. Additional characterization added raw Codex tool-call/output JSONL coverage, complete local validation/audit/retrieval assertions after deleting A/history, and CLI missing/ambiguous rejection checks. A fixture-only error (project `instruction_path` on a local dynamic lesson) was corrected to `None`; production delivery validation was not weakened.

Final verification, cwd `/home/sean/Code/skills`:

```sh
export HOME=/home/sean/.hermes/cache/scratch/u01-origin-final-home USERPROFILE=/home/sean/.hermes/cache/scratch/u01-origin-final-home PYTHONDONTWRITEBYTECODE=1 UV_OFFLINE=1 UV_CACHE_DIR=/home/sean/.cache/uv TMPDIR=/home/sean/.hermes/cache/scratch
unset PLUGIN_DATA CLAUDE_PLUGIN_DATA PLUGIN_ROOT CLAUDE_PLUGIN_ROOT
uv run --offline --no-project python -m unittest discover -s tests/session-learning -p test_user_store_origin.py -v
uv run --offline --no-project python -m unittest discover -s tests/session-learning -p test_session_learning_history.py
uv run --offline --no-project python -m unittest discover -s tests/session-learning -p 'test_*.py'
git diff --check
```

| Execution | Actual result |
| --- | --- |
| New origin API/real CLI tests | 12 passed, 1.463s |
| Existing evidence/history tests | 57 passed, 0.093s |
| Fresh isolated full session-learning suite | 426 passed, 61.660s |
| `git diff --check` | exit 0, no output |
| Real `apply-manifest --help` | exit 0; advertises `--source-root SOURCE_ROOT` |

Real CLI subprocesses invoke the unfiltered Python script with explicit B root, fixture home and local authority; JSON manifests are sent on stdin. Success is checked from JSON `changed`; failures check nonzero exit and clear stderr. API/CLI rejection cases snapshot fixture canonical and derived bytes. Covered: metadata-cwd mismatch, missing/duplicate session, source host/fingerprint/session/endpoint mismatch, foreign or duplicate event ID, failed verification, user boundary, dependency install, project-authority override refusal, prior reinterpretation, changed current raw input, and post-authoring independence from source history/checkout.

## Source hashes at final verification

SHA-256, working files (engine includes preserved parent U01-c changes):

```text
0622195682d6b632732226a801909a0f238a95ab4a33c485a1ceaee306f62124  plugins/mullans-productivity/skills/session-learning/scripts/session_learning.py
374da6bca2e2af115a1cad0a76046cbb96fa8bd68cf26e18a63ba9aa52f52106  plugins/mullans-productivity/skills/session-learning/scripts/session_learning_history.py
eae246395d09b6e3c0133c3a71c72a7131f00e1cbd344af3fe5c1af904107da9  plugins/mullans-productivity/skills/session-learning/references/history-mining.md
93cb3df20522794c785e8eab1d8bbc9fe1c261df9c19c6cc9b028311bbb5330a  tests/session-learning/test_user_store_origin.py
81864f7562443deddedddf22fc870b904bfef3c9edeb4b399fd9f2459910f2b1  tools/session-learning/benchmark_retrieval.py
```

Frozen benchmark: `git diff --exit-code -- tools/session-learning/benchmark_retrieval.py` exited 0. An initial hash command used a nonexistent test-directory benchmark path; discovery located the actual tool path above. No benchmark files were modified or rerun. Parent plan/ledger/main partial report and pre-existing AGENTS diff were not edited by this work.
