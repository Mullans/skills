# U01-b — preparatory canonical ownership and review guards

## Scope and contract

Implemented against accepted U01-a HEAD `8a880a268732e717a7d57a306f74f0ba9e2bb24f`. The immutable final performance baseline remains `84ecd483fac30e8204264d4e73fb2f6f404a29f5`; this work makes no performance claim and does not modify historical E00/C01/C01b/C02 evidence or runners.

Production local canonical storage remains project-hashed, production writer ownership remains the existing project-root target, and operational staging is unchanged. Shared-store tests explicitly provision a synthetic directory and inject canonical routing/ownership. They do not claim existing production A/B stores share storage. No live initialization, migration, store cleanup, installation, dependency addition, network access, or live-home store inspection was performed. The pre-existing `AGENTS.md` user diff is untouched. No worker commit was made.

`store_revision` now produces an exact **revision-guard protocol v1** object:

```json
{
  "version": 1,
  "canonical_sha256": "<64 lowercase hexadecimal characters>",
  "context_sha256": "<64 lowercase hexadecimal characters>",
  "context_id": "<64 lowercase hexadecimal characters>"
}
```

- `canonical_sha256` hashes deterministic canonical lesson/evidence/case relative names and raw record-byte hashes. It excludes invoking project identity, instruction/projection bytes, derived indexes/catalogs, operational state, and receipts.
- `context_id` is SHA-256 of the normalized invoking project root. `context_sha256` binds that identity and existing applicable project instruction/skill surfaces, including missing-surface sentinels. A-only instruction edits invalidate A review, not B review or canonical hashes. Canonical record edits invalidate both A/B guards against the same synthetic shared target.
- `reflection-context.revisions.<authority>`, paging `--expect-revisions`, manifest `expected_store_revision`, typed update/lifecycle producers, and optional acceptance guards use the complete object. `update-lesson --expected-store-revision` parses JSON, not a bare hash.
- Guard validation uses exact field whitelists, integer version 1 (not boolean), and lowercase SHA-256 strings. Legacy strings, null/bool/list/hash containers, missing/extra fields, and unsupported versions fail with explicit re-review/reprepare guidance. No fallback or automatic handoff re-signing exists.
- Guard protocol validation precedes canonical receipt replay; freshness checking follows replay. Valid exact committed replay therefore survives subsequent canonical/context changes, while malformed/legacy guarded payloads do not acquire compatibility through a matching receipt.
- Manifest schema stays 3, lesson/evidence schemas are unchanged, and unguarded current-session schema-2/3 manifests retain their existing behavior. Invalid old pending guarded handoffs remain frozen/deferred until explicit cancellation/re-review/reprepare; committed incompatible operations are not automatically upgraded or cancelled.

The small `canonical_lock_target` selector is consumed by the existing low-level `writer_lock`. Its optional explicit `canonical_target` permits the synthetic tests without changing any production caller target. Concrete U01-c integration points are `_apply_manifest_transaction`, `read_record`, rebuild/migration writers, and canonical acceptance cancellation ownership; operational configuration/root and acceptance-directory locks must not be redirected with them. Missing targets are not created by locking. No new hook-read lock, internal validator lock, or storage framework was added.

Inactive LOCAL marker validation no longer interprets a matching project instruction marker as a local projection. PROJECT inactive-projection validation remains enforced; local static/workflow/private projections remain invalid. Evidence validation/source-availability requirements and origin reinterpretation are unchanged.

## Isolation and commands

Executed from `/home/sean/Code/skills` on December 1, 2026 (local runtime date). Every test/CLI process was launched with `HOME` and `USERPROFILE` set before imports, the four plugin environment overrides removed, scratch `TMPDIR`, and offline cached uv. Fixture APIs received explicit home/data paths where available. Tests used `rtk uv`; direct CLI checks used unfiltered `uv`/Python.

Representative command prefix (each invocation sets its home explicitly):

```sh
env -u PLUGIN_DATA -u CLAUDE_PLUGIN_DATA -u PLUGIN_ROOT -u CLAUDE_PLUGIN_ROOT \
  HOME=/home/sean/.hermes/cache/scratch/u01-b-verified-home \
  USERPROFILE=/home/sean/.hermes/cache/scratch/u01-b-verified-home \
  TMPDIR=/home/sean/.hermes/cache/scratch \
  UV_CACHE_DIR=/home/sean/.cache/uv UV_OFFLINE=1 PYTHONDONTWRITEBYTECODE=1 \
  rtk uv run --no-sync python -m unittest discover -s tests/session-learning -p 'test_*.py'
```

For focused RED/GREEN, the command after the same isolation prefix was:

```sh
rtk uv run --no-sync python -m unittest discover -s tests/session-learning -p test_user_store.py -v
```

## Historical pre-review-fix RED / GREEN results

1. **Initial RED before production changes:** 5 new tests, 0.105s, **1 failure / 4 errors**. The expected missing behaviors were the bare-string revision return shape, absent canonical-target selector/interface, and LOCAL inactive marker misinterpretation. CLI guard output also still had the old string shape.
2. **Second RED after adding null/receipt checks:** 8 tests, 0.588s, **3 failures**: null guard lacked re-review diagnostics, legacy guarded receipt replay bypassed protocol validation, and malformed CLI revision JSON lacked an explicit JSON/re-review diagnostic. These failures were corrected without weaker legacy compatibility.
3. **Intermediate GREEN:** 8 focused tests passed in 0.603s; 235 existing `test_session_learning_*.py` tests passed in 24.685s. Expanded ownership/acceptance characterization then passed 10 focused tests in 0.744s.
4. **Expanded full GREEN:** 383 tests passed in 54.187s.
5. **Verification artifact issue:** a standalone import smoke check (not a production write) generated `scripts/__pycache__/session_learning.cpython-314.pyc`. A later full run correctly caught the distributable-resource violation: 383 tests, 52.999s, one failure. Removed exactly that generated bytecode file and its empty directory; no store cleanup was performed. Subsequent smoke/CLI commands set `PYTHONDONTWRITEBYTECODE=1`.
6. **Final focused GREEN:** all **12** new tests passed in **0.677s**. **Final fresh-home full GREEN:** all **383** tests passed in **54.159s**, with bytecode disabled and a separately provisioned isolated home.

## Ownership and serialization coverage

New `test_user_store.py` covers:

- A/B explicit canonical target equality, separate project targets and unrelated-home synthetic targets, bounded competing-writer timeout, release/reacquisition, and no missing-directory creation.
- Two real manifest transactions with synthetic shared routing/ownership preserve both evidence records and serialize full commits.
- Interrupted transaction journal recovery runs while the shared canonical lock is owned; a competing B lock cannot enter; the journal rollback removes only its synthetic orphan and journal.
- Acceptance completion acquires operational acceptance-directory ownership before canonical project ownership. Bounded activity state locking remains inside manifest completion. No reverse canonical acquisition under telemetry is introduced.
- Interruption after canonical commit but before draft disposition, refusal to cancel a committed operation, and exact receipt replay during recovery.
- Old pending guarded acceptance remains deferred, is not rewritten/re-signed, and can be explicitly cancelled before commit.
- Root-independent shared canonical hashes, project-bound guards, A-only instruction invalidation, shared canonical edit invalidation, nested instruction/skill surface binding, exact protocol shape rejection, and actual CLI JSON consumption.

Existing focused tests were updated only for JSON guard serialization and for the intentional canonical/context split in `test_local_snapshot_includes_relevant_project_instructions`. Existing lifecycle, schema-2/3, acceptance, hook, migration, and command regressions passed in the full suite.

## Direct CLI / syntax verification

- Direct `session_learning.py --help`: exit 0.
- Compiled engine, extensions, and unchanged migrator into scratch-target bytecode files: passed. Engine and extension import smoke: passed. The bytecode artifact issue above is disclosed rather than omitted.
- Direct real-CLI synthetic fixture: first project reflection produced protocol v1, page 2 consumed the exact serialized `revisions` object, and `apply-manifest -` consumed a guarded maintenance no-op. All exited 0; output included `page2: 2`, `changed: false`, `validation: passed`. Empty canonical hash was `37517e5f3dc66819f61f5a7bb8ace1921282415f10551d2defa5c3eb0985b570`; context hashes are fixture-identity-specific.
- Real valid guarded `update-lesson` JSON is exercised by the updated existing command test; malformed JSON is exercised by the new CLI test.
- `git diff --check`: passed.

## Historical pre-review-fix implementation/test hashes

SHA-256, computed from the working files after the final test edits:

```text
ca085df2c8eb3152475ebf7f539209125bd5e42e441d637a1e727e4f07e87bca  scripts/session_learning.py
3ba9e677a6cf86b9e19040b05d71df9d69a8f56ae91569d0dfe60debef2d5a6e  scripts/session_learning_extensions.py
231750bc15bcb86e85392be40ea2cd477af0da0fc013ef048eff3eb862b5a52e  tests/session-learning/test_user_store.py
1921041a56db3142a6b384822a90ade3aa650b5430f017a62d742c38011a1e22  tests/session-learning/test_session_learning_commands.py
493e5925a22a274fe0ee885a2e0eaa40569a47fdb1f0c6b8062e9dfcebd27adf  tests/session-learning/test_session_learning_extensions.py
```

`script` paths above are relative to `plugins/mullans-productivity/skills/session-learning/`; test paths are repository-relative.

## Limits / remaining work

This is preparatory U01-b, not global routing. U01-c must actually route canonical local state and ownership, retain operational-before-canonical ordering, and address its separately scoped origin/discovery/readiness behavior. No live state was migrated or initialized. Serialization and recovery were exercised on this Linux runtime; Windows mutex execution was not performed. Tests preserve current optimistic read/check behavior, not a new atomic multi-file read snapshot guarantee. Full-suite wall times are validation observations, **not performance evidence**; the final paired benchmark against the immutable baseline remains required before overall acceptance.

## Required review-gap correction — December 1, 2026

The earlier results/hashes above are retained as **historical pre-fix observations**, not proof of the stronger malformed-request read-only requirement. Review exposed an actual ordering defect: at the pre-fix engine lines 2254–2271, `_apply_manifest_transaction` recovered pending transactions, called `prepare`, and only then validated the explicit revision-guard protocol. A malformed request raised its intended error but could already have restored canonical/instruction/output bytes and deleted an orphan and its journal. The public typed API could instead reach patch preparation errors before the guard diagnostic; its old `None` default also conflated omitted guards with explicitly supplied null.

### Entrypoint trace and chosen boundary

- `apply-manifest` CLI reads JSON and calls public `apply_manifest`; lifecycle `deactivate_lesson`, `set_delivery`, and `reactivate_lesson` also call that public boundary with generated maintenance guards. Acceptance completion (`_complete_acceptance`, including recovery) passes its prepared manifest to the same boundary. Known manifest guard metadata is now preflighted there, before ownership/recovery.
- The only direct callable-prepare transaction callers are `update_lesson`, `submit_evidence`, `create_lesson`, and `apply_manifest`'s constant-manifest lambda. Typed update knows schema/origin/guard without any record read, so it preflights only that metadata before entering the transaction. Its record resolution, pure-confirm hash fill, and patch preparation remain inside the existing callback, **after recovery under canonical ownership**. Create/submit cannot receive an explicit store guard and restrict origins to current-session/historical-mining; their read-dependent callbacks are unchanged.
- A small shared `_validate_manifest_guard_protocol` validates explicit guards and rejects missing schema-3 maintenance guards. The transaction engine repeats this narrow check under the existing owner before receipt lookup. No blanket movement of manifest/record validation, early callback invocation, new hook lock, nested core-validator lock, or new framework was introduced.
- `_OMITTED_STORE_REVISION` distinguishes an omitted typed argument from explicit null. The CLI only supplies that argument when its flag was actually present; its existing JSON/protocol rejection remains in place. Explicit null now rejects even for a current-session public typed call, rather than silently becoming an unguarded request.
- Recovery remains first for **protocol-valid** transaction requests. Exact valid receipt replay remains after protocol validation and recovery but before freshness; freshness still compares against recovered canonical/context bytes. Schema-2 unguarded maintenance/current-session and schema-3 unguarded current-session no-ops still recover. C01 rebuild's intentional recovery-first path, low-level file transaction recovery, production canonical routing, and lock targets are unchanged.

### Real interrupted-journal regression and RED/GREEN

`test_user_store.py` now creates pending state by running the real `apply_file_transaction` in an isolated subprocess and calling `os._exit(23)` from its validator after replacement writes. This leaves actual engine-created journals and backups, replaced canonical evidence, a new orphan, replaced `AGENTS.md` source bytes, and replaced derived `index.md` output bytes. Each invalid-guard/entrypoint subcase receives a freshly interrupted transaction. Complete fixture path/type/byte snapshots cover canonical and operational fixture state, journals/backups, source, output, and orphan. Public-call spies additionally require zero recovery, record-target preparation, or file-transaction calls.

- **Initial review-gap RED:** 17 focused tests, **10 failures**, 2.367s (scratch log `u01b-gap-red.log`). This established real recovery-before-rejection mutation and typed preparation-before-protocol errors.
- **Final expanded RED before production repair:** 18 focused tests, **16 failures**, 4.518s (scratch log `u01b-gap-red2.log`). Null, boolean, legacy string, and unsupported-version guards failed through public apply, public typed update, and actual apply-manifest CLI with fresh pending journals; the already-validated typed CLI was a passing control. Missing maintenance guards, explicit current-session typed null, and malformed matching-receipt requests also failed their read-only assertions. Compatibility/freshness/deferred-prepare characterizations passed.
- **Post-fix focused GREEN:** **18 tests passed**, 4.875s. The matrix covers all four malformed guard forms across public apply, public typed update, actual apply-manifest CLI, and actual update-lesson CLI. Further checks cover missing maintenance guards, omitted-vs-null typed behavior, compatible unguarded recovery, stale-before-recovery guard rejection after recovery, recovered-state guard success, deferred pure-confirm preparation, and exact valid receipt replay despite changed canonical/context state. A legacy matching receipt with a pending journal must reject without modifying any fixture bytes.
- **Fresh-home full GREEN:** **389 tests passed**, 57.272s. Fresh isolated home: `/home/sean/.hermes/cache/scratch/u01b-gap-full-home.cOikiF`. The six added tests account for the change from the historical 383-test suite. `git diff --check` passed.

All runs used the isolation prefix documented above before imports (both HOME/USERPROFILE isolated, all four plugin root/data overrides removed, scratch TMPDIR, `UV_OFFLINE=1`, cached uv, `PYTHONDONTWRITEBYTECODE=1`, `rtk uv run --no-sync`). CLI subprocesses inherited that environment and received fixture root/home explicitly. No dependency install, network call, live-home store access, initialization, migration, push, or commit was performed. Only the engine, this unaccepted evidence report, and `test_user_store.py` were changed for this correction; accepted historical artifacts, parent ledger/plan, and the user `AGENTS.md` diff were not edited.

### Post-fix implementation/test hashes

```text
28835e5644632c168b4b634261b8b36fde1f9834a2e297a8c6921067498bdeb2  scripts/session_learning.py
3ba9e677a6cf86b9e19040b05d71df9d69a8f56ae91569d0dfe60debef2d5a6e  scripts/session_learning_extensions.py
fb2efbbb05a3b05b8ea4422ac8cc557a82c38936f22f7b746cb6d9c3a4ee698a  tests/session-learning/test_user_store.py
1921041a56db3142a6b384822a90ade3aa650b5430f017a62d742c38011a1e22  tests/session-learning/test_session_learning_commands.py
493e5925a22a274fe0ee885a2e0eaa40569a47fdb1f0c6b8062e9dfcebd27adf  tests/session-learning/test_session_learning_extensions.py
```

Engine/extension paths are relative to the skill as above. This correction is limited to input-known guard protocol rejection, not a promise that every invalid manifest is read-only: unrelated manifest validation and read-dependent preparation still intentionally occur after recovery. Windows execution, global canonical routing/migration, atomic multi-file read snapshots, and the final paired performance gate remain outside this correction; suite timings are not performance acceptance evidence.

## Final slice acceptance

Specification re-review passed, independently running all 18 focused tests in 4.602s and verifying corrected engine/test hashes. Subsequent independent quality review passed with no security/logic concerns, running 18 focused tests in 4.735s. Its one optional suggestion was incorporated: the interrupted-transaction fixture and CLI helper subprocesses now have `timeout=30`. No production code or assertions changed for that hardening. Parent's final isolated full suite passed **389 tests in 57.348s**; `git diff --check` passed. Quality re-review accepted the two timeout additions with no remaining suggestions, confirmed unchanged production hashes and the final test hash `26f94ec3e0dfd43ff0a7a4a0d223a4ada7fc3989881d540dffddfc52bac73967`. An extra prior-content comparison was approval-blocked and not retried; it is not claimed as executed. The earlier post-fix test hash above remains historical before timeout hardening. This accepts only U01-b; U01-c–e and final paired performance acceptance remain pending.
