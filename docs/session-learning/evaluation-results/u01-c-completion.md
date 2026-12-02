# U01-c completion — candidate revision 1

**Status:** remaining U01-c implementation and developer validation completed; **not accepted, committed, released, migrated, or performance-approved**. Parent SPEC then QUALITY review and parent validation remain required. This does not promote the earlier 414/426-test results into full acceptance.

Base: `feat/session-learning-retrieval-diagnostics`, HEAD `960d2bf398115b4319a2cba22abcfd8e67173f5b`. The frozen intermediate [layout report](u01-c-user-store-layout.md) and [Option A origin report](u01-c-origin-reinterpretation.md) retain their historical claims and hashes. This new revision records subsequent readiness, preparation, integration, and documentation changes. No parent plan/ledger or preexisting AGENTS diff was edited by this completion work.

## Current contracts

- Canonical project state is `<project>/.session-learning`; canonical local state is the stable private `<home>/.agents/learning/user`. `store_path`/`user_store_path` resolve paths without initialization. Project-keyed staging, configuration enrollment, drafts, handoffs, consent and fallback activity remain separate operational state.
- Readiness is a bounded, read-only check of exact `ready.json`: `{"schema_version":1,"layout":"shared-user-v1","state":"ready"}`. Version 1 must be an integer, not boolean; reads stop at 1,025 bytes and reject payloads over 1,024 bytes. Missing/malformed/extra/unsupported markers, symlinked canonical ancestry/marker, inaccessible state, and files/symlinks/inaccessible directories at the five canonical folder positions fail closed. Checks use a fixed number of paths, not a canonical or legacy inventory.
- Explicit local/both audit, validate, search and reflection refuse unready local state with a `ValueError` and real `init-user-store` guidance. CLI rejection is nonzero with a concise error, not a traceback. The same readiness requirement covers authority-bearing canonical reads, local lifecycle pre-reads, canonical/store revision guards, receipt health checks, authoring/rebuild and schema migration. Both-authority schema migration checks local readiness **before any project mutation**. Retrospective preflight and history mining's cross-authority canonical classification cannot pretend local state is healthy/empty either. Project-only commands and standalone project history scanning remain usable. Generic path-resolution and caller-owned byte/transaction primitives do not initialize stores or constitute a new filesystem security boundary.
- Unready hooks remain nonblocking: they skip local catalog/fallback reads, continue available project guidance, and record finite `unavailable` metadata without adding a readiness reminder to model context. No hook canonical writes, locks, initialization, migration, rebuild, recovery or global legacy scan was introduced.
- `init_user_store` / real `init-user-store --root ... [--home-dir ...]` remain empty-only preparation, not U01-d. Preflight inspects all legacy partitions and the destination, preserves ordinary unaccepted staging/source bytes, and refuses any canonical records, cases, receipts, pending transactions, acceptance/accepted-draft state, unknown layout and malformed directory positions. The ordinary draft envelope must be complete/current, with no acceptance metadata; malformed full disposition values produce a clear refusal rather than an unhashable-value traceback.
- A complete real `.ready.pending.json` left by interrupted publication requires `--recover-empty-initialization`, followed by the same fresh all-partition preflight. Malformed/partial pending markers and nonempty destination state remain held, not healed. Readiness publishes last under the stable destination-directory lock without replacing its inode; newly created destination mode is 0700 on POSIX. Ready repeats do not inventory legacy partitions. Old/new mixed writers are unsupported: stop old writers first; readiness does not fence an old binary or rewrite its receipts/operation IDs.
- Current prepared handoffs have exactly eight operational fields: `prepared_schema_version` (integer 1), `canonical_binding`, `project_key`, `manifest`, `draft_id`, `draft_sha256`, `authority`, and `reason`. The binding identifies the resolved authority/destination; the existing project key binds originating staging independently of the shared canonical path. Missing/extra/boolean-version/unsupported/unversioned/wrong-binding/wrong-project preparations are rejected before publication. Completion requires the supplied preparation to equal the persisted handoff, not merely find a file with its operation ID. Recovery validates the protocol/binding before following draft identities. Legacy reconciliation remains U01-d; no automatic reprepare or receipt/operation-ID rewriting occurs.
- Local journals and receipts are global; draft/consent/acceptance directories remain project-private. Completion/cancellation/recovery use production routing and locks. Valid postcommit replay recovers a draft once; already-committed cancellation rejects. Guard protocol v1 validation still precedes recovery; valid freshness and deferred typed preparation still use recovered bytes. Shared canonical revision and invoking-project context remain separate; private local guidance cannot project into repository instructions.
- Python/Node discovery agrees on nested Git directories/files, explicitly enrolled operational roots, and resolved filesystem aliases. Global user storage is never a project marker. Ready general local guidance works in A, unrelated B and relocated A, including activity-off/no-project-canonical contexts. No per-hook Git spawn, hash algorithm, retrieval threshold/budget/cooldown or project-equivalence policy change was made in this completion.
- Option A is unchanged: self-contained local validation/audit/retrieval do not require origin checkout/history. Explicit reinterpretation trusts a unique current raw session, its metadata cwd and endpoint identity plus fresh causal validation. It does **not** authenticate immutable old content. Origin implementation/history reference and origin tests retain their origin-worker hashes.
- Canonical lesson/evidence/manifest schemas remain **4/2/3**, with supported legacy normalization unchanged; revision guards remain **v1**. The new project handoff key is operational, not a canonical scope/schema field.

## Executed coverage matrix

All listed tests execute against fixture homes/projects; canonical writes and reads are production calls unless a fault/coordination seam is explicitly noted.

| Required behavior | Executed evidence |
| --- | --- |
| Local and both explicit reads cannot report unreadied healthy/empty state | `ReadinessInterfaces.test_unready_explicit_reads_and_guards_refuse_without_exposing_records`: missing, malformed, oversized, extra fields, boolean and unsupported marker versions; audit/validate/search/reflection plus canonical/store revisions, receipt health, original-record reads, rebuild, no-op manifest, retrospective and mining gates; complete fixture snapshots unchanged. Project-only read interfaces run successfully in the same homes. |
| Canonical ancestry, folder positions and permission failures fail closed | `test_canonical_ancestry_and_marker_symlinks_never_enable_readiness`, `test_ready_marker_does_not_hide_invalid_canonical_folder_positions`, `test_permission_denial_is_finite_fail_closed_not_a_traceback`; deterministic traversal/marker permission mocks plus actual OS marker and canonical-directory mode-bit tests. Both actual OS cases executed on this Linux host, with no skips. |
| Public local lifecycle reads and both schema migration do not load/write first | `test_local_lifecycle_reads_require_readiness_before_record_loading`, `test_both_authority_schema_migration_refuses_before_project_writes`; the latter caught real project record/projection changes before the new top-level migration gate. Existing local schema-migrator/no-write test retained. |
| Clear real CLI refusal, no private content/traceback/auto-init | `test_unready_cli_errors_are_explicit_and_private` runs raw audit/validate/search/reflection CLIs with explicit fixture root/home and 30-second timeout; original local maintenance tests retained. |
| Self-contained root-independent ready health | `test_ready_local_audit_is_self_contained_and_root_independent` deletes A, adds invalid unrelated project canonical bytes at B, then successfully audits/validates/searches local without changing bytes. Origin tests separately delete A/history after authoring and validate/audit/retrieve from B. |
| Unready hook still emits project guidance and finite local unavailable status | Existing `SharedUserStoreRouting.test_unready_hook_never_reads_local_canonical_or_initializes_and_keeps_project_guidance` instruments fallback/no canonical lock and verifies local bytes unchanged plus project context and source metadata. |
| Empty init adversarial inventory | `EmptyUserStoreInitialization` covers every nonempty legacy lessons/evidence/cases/receipts/.transactions location (including invalid bytes); receipts-only and case-only states; pending project-target acceptance; accepted/malformed draft envelopes; unknown root/partition/staging/destination layout; learning/projects/partition/record/staging/user directory-position files/symlinks and nested staging entries. Refusal snapshots include source bytes, links and directories. |
| Ordinary staging allowed and unchanged across partitions | `test_ordinary_staging_is_preserved_byte_exact_across_all_partitions` uses real configure/save-draft in A/B; empty legacy record directories are retained. |
| Interrupted empty initialization has no initialization-before-recovery trap | Real pending file produced by injected publication failure, then real CLI recovery flag; malformed partial marker and fresh legacy case refusal preserve bytes. `test_initializer_lock_owner_is_private_and_stable_and_marker_is_published_last` checks unpublished readiness, pending-only contents, stable inode and private POSIX owner. |
| Ready repeat avoids legacy scan/unsupported old-writer promises | `test_published_ready_state_is_idempotent_even_with_new_canonical_records` includes newly present legacy receipt bytes and a preflight spy that fails if scanned; all bytes retained. Documentation explicitly says old writers are not fenced. |
| Strict versioned handoff before publication | `AcceptanceCompletion.test_prepared_schema_is_exact_and_bound_to_the_operational_project` exercises every missing outer field, unknown extra, boolean/unsupported version, wrong canonical binding, wrong project, unversioned legacy, non-object preparation; snapshots unchanged. Existing legacy-local handoff refusal and malformed guard tests retained. |
| Persisted handoff is authoritative | `test_completion_rejects_payload_different_from_the_persisted_handoff` catches an otherwise valid in-memory reason change that previously published and accepted. |
| Actual production local completion/recovery/cancellation contention | `test_shared_acceptance_contention_never_recovers_another_live_journal`: A pauses inside real transaction validation with a global journal on disk; B recovery reaches the real global lock and waits, while A cancellation waits on its handoff lock. Journal bytes remain intact; release commits A/B records and global receipts, rejects committed cancellation, and leaves independent accepted drafts with no live journal/deadlock. Instrumentation coordinates/observes but does not replace lock/routing/transaction behavior. |
| Cancellation stays project-private and postcommit replay is exactly-once | `test_cancel_uncommitted_local_handoff_does_not_affect_other_project`, `test_shared_local_postcommit_receipt_recovers_once_and_cannot_cancel`; A cancellation leaves B bytes untouched; postcommit draft failure is replayed, repeat recovery has no operations or byte changes; B cannot discover/recover A drafts. |
| B safeguards preserved | Entire `test_user_store.py`, existing typed/manifest suites and new contention cases run: null/omitted malformed guards before recovery; recovery-before-prepare/freshness; exact receipt replay; shared writers; canonical/context independence; project projection restrictions. |
| Nested Git/worktree-file/operational root and alias agreement | `DiscoveryAgreement.test_nested_git_worktree_file_and_owned_alias_stop_outer_capture_and_python` uses actual `git init`, actual `git init --separate-git-dir` producing a `.git` file, and an operational-only enrolled owner; each via real and symlink cwd. Python sees the inner root and no outer consent; actual Node with PATH empty refuses the valid outer configured interpreter. Python hook discovery is instrumented to fail on Git spawn. All subprocesses bounded at 30 seconds. |
| General local retrieval, activity off, no project canonical store | Existing routing tests cover unrelated B and relocated A with no project store and no Git spawn. Production CLI/Node smoke below adds A/B positive controls with activity auditing off. |
| Current docs/help/packaging do not advertise old canonical routing | New `SessionLearningV2PackagingTests.test_current_local_store_guidance_documents_explicit_shared_readiness` checks actual shared path/init guidance. Existing installed-reference link inventory, maintainer-resource exclusion, manifests and real help tests pass unchanged. There is no `test_consistency` artifact in this checkout; the existing packaging/CLI suites plus the new documentation contract test were used, not relaxed. |
| Option A origin behavior preserved | All 12 `test_user_store_origin.py` tests plus existing history/evidence tests run in the final suite; origin history module/reference/tests hashes match the frozen origin report. |

## Actual RED / GREEN observations

All test/application processes started with HOME and USERPROFILE isolated **before imports**, bytecode disabled, four plugin overrides cleared, offline cached uv, scratch TMPDIR. Tests use explicit fixture root/home/data; CLI subprocesses invoke the raw Python script, not an output-filtering wrapper. No dependency install/network/remote operation was used.

Common prefix, cwd `/home/sean/Code/skills`:

```sh
env -u PLUGIN_DATA -u CLAUDE_PLUGIN_DATA -u PLUGIN_ROOT -u CLAUDE_PLUGIN_ROOT \
  HOME=/home/sean/.hermes/cache/scratch/u01c-completion-home \
  USERPROFILE=/home/sean/.hermes/cache/scratch/u01c-completion-home \
  UV_OFFLINE=1 UV_CACHE_DIR=/home/sean/.cache/uv PYTHONDONTWRITEBYTECODE=1 \
  TMPDIR=/home/sean/.hermes/cache/scratch \
  rtk uv run --no-sync python -m unittest discover -s tests/session-learning <selectors>
```

| Selectors / cycle | Actual result and correction |
| --- | --- |
| `-p test_user_store_completion.py`, initial readiness RED | 5 tests: 16 failures/6 errors, 0.142s. Missing explicit gates returned empty success, invalid folder positions were ready, traversal denial escaped. Some extra errors were follow-on fixture cleanup after the intended assertion failures, not independent product defects. |
| Same file after local lifecycle/CLI assertions | 6 tests: 2 failures, 0.176s: lifecycle read returned missing-record instead of readiness; audit printed a traceback. Added the shared pre-read gate and concise CLI readiness rejection. |
| Same file, handoff RED | 9 tests: 4 failures/3 errors, 0.757s. Unknown/project fields were ignored, non-object preparations raised AttributeError, B reached unrelated staging, and a changed in-memory handoff published. |
| Same file, handoff GREEN | 9 tests passed, 0.698s, after exact schema/project binding and persisted equality checks. |
| `-p test_user_store_layout.py`, staging preflight RED | 28 tests: 3 failures, 0.723s. Partial pending/dismissed envelopes and false/empty acceptance metadata were admitted. Added exact current staging envelope and null acceptance requirement. |
| `-p test_user_store_completion.py -k schema_migration` | RED: 1 failure, 0.090s, source snapshot changed because both migration wrote project before local refusal. GREEN in final focused/full runs after top-level local/both preflight. |
| `-p test_user_store_completion.py -k unready_explicit`, receipt health extension | RED: 1 failure, 0.003s; direct local receipt-health API returned empty success. GREEN in final focused/full runs after readiness gate. |
| `-p test_session_learning_v2.py -k current_local_store_guidance` | RED: 1 failure, 0.001s: current routing reference still advertised the old hashed canonical partition. GREEN in final full suite after current references/README/architecture updates. |
| `-p test_user_store_layout.py -k malformed_full` | RED: 1 test/2 failed subcases, 0.471s: full staging envelopes with list/dict dispositions emitted TypeError tracebacks. Minimal tuple-membership validation now returns clear held-state refusal; final suite GREEN. |

Characterization tests for already-working contention, directory/alias boundaries, marker-last publication, actual permissions, recovery, and origin behavior passed without invented production rewrites. A contention test initially expected accepted drafts in the *pending* count; it was corrected to expect zero pending and one retained accepted draft per project. Existing successful combined preflights now explicitly initialize disposable fixture homes; the catalog CLI fixture distinguishes nonzero error-only output from nonzero structural-audit JSON. Production readiness/validation assertions were not bypassed. No routing/lock mocks or runtime readiness monkeypatches were added to the frozen benchmark adapter.

Final commands:

```sh
# Same isolation prefix; final full run used this separate isolated HOME/USERPROFILE:
# /home/sean/.hermes/cache/scratch/u01c-completion-final-home
rtk uv run --no-sync python -m unittest discover -s tests/session-learning -p 'test_*.py'
# Focused user-store command (under the common prefix):
rtk uv run --no-sync python -m unittest discover -s tests/session-learning -p 'test_user_store*.py'
# Actual CLI/Node smoke, same isolation prefix but no rtk output filtering:
uv run --no-sync python /home/sean/.hermes/cache/scratch/u01c_completion_probe.py
git diff --check
git diff --exit-code -- tools/session-learning/benchmark_retrieval.py docs/session-learning/evaluation-results
```

Results:

- Final full suite after final test refinements: **447 tests, 64.938s, OK**, no skips. Immediately preceding full verification: 447 tests, 62.910s, OK. This is 21 more tests than the frozen origin-stage 426, not a performance comparison.
- Focused user-store family: **75 tests, 9.330s, OK**, before the final additional assertions within existing test methods; all those final assertions are included in the 447-test full rerun.
- `git diff --check`: exit 0. Frozen benchmark and tracked accepted report diff check: exit 0. HEAD unchanged. Intermediate layout/origin evidence files not overwritten.

## Production CLI / Node smoke

Scratch script: `/home/sean/.hermes/cache/scratch/u01c_completion_probe.py`; JSON evidence: `/home/sean/.hermes/cache/scratch/u01c-completion-smoke.json`. Final fixture: `/home/sean/.hermes/cache/scratch/u01c-completion-smoke-kqhocmke`.

All **15 real CLI invocations** met expected exit codes: actual initializer help; unready both audit refusal without destination creation; initialization/idempotent repeat; project/local manifests; both audit/validate; original record read; local reflection with **21 real lessons paged 20 + 1** using returned guards; both explicit rebuilds; real user-scope audit-off configuration; final both validation. Audit reported one project and 21 local lessons with no load/validation errors.

Actual packaged Node bootstrap positive controls:

| Invoking root | Actual catalog entries | Returned nonempty guidance | Local source | Project source |
| --- | ---: | ---: | --- | --- |
| A with project canonical store | 22 | 516 characters | catalog / loaded | catalog / loaded |
| Unrelated B with **no** project canonical store | 21 | 515 characters | catalog / loaded | canonical_fallback / missing (empty project view) |

Activity auditing was explicitly off, B drafting disabled, and output contained real local lesson identities and the expected schema guidance. Entire **29-file** project/user canonical+derived+marker SHA-256 map remained identical before/after both hooks and final validation. Host operational data was isolated separately and was allowed to record bounded diagnostics. No successful empty/no-op hook was counted as a positive retrieval result.

## Revision-1 hashes

SHA-256 at final verification. Engine hash below supersedes the intermediate origin report's engine hash; that report is not rewritten. Paths under the skill are relative to `plugins/mullans-productivity/skills/session-learning/` unless otherwise stated.

```text
ccda6a2359672db637882f94780e5c6e5759beeff48048301caf36d7992d5b4a  scripts/session_learning.py
85a76f6e2c522bfba89d28dbd2e81e3cdd246fd013c42baf828d5eeeb3b70eb8  scripts/session_learning_extensions.py
2059139115c83a15a3b08d8bb91d8205d4b086c007a25b34150e668f85dbaa75  scripts/session_learning_migrate.py
374da6bca2e2af115a1cad0a76046cbb96fa8bd68cf26e18a63ba9aa52f52106  scripts/session_learning_history.py (origin implementation unchanged)
c89f61846cdac545b1b4119eaa2c040618b9ce1d5dcc03adba517b6d4c1df03d  plugins/mullans-productivity/bin/session-learning-hook.js (first-pass implementation unchanged)
f116828b3d691bbdc6b3d6a6fdac355ad28e451a9b736b734f22e98034884264  SKILL.md
2616d3f6bd8b9a3e697e35aeacae4599a3a1f0783d7d64aec6f17e652463ad64  references/authority-routing.md
e5affdbb2a007ce663440a1a4d00a14d2dff6182262ffa12a09778b1294965f9  references/catalog-lifecycle.md
fa58537c0f770a303910b74ef5c43cf9d7cfd47732721609be384426a2b536be  references/configuration-and-activity.md
284783d206f6722d8decd9e16b1641a05e85a65e21bb30b102e3c34af3fac399  references/draft-review.md
240a736c6676d023c3f087f265e6f1e907b1607e3686daf030e1df02386dffcf  references/schema-compatibility.md
eae246395d09b6e3c0133c3a71c72a7131f00e1cbd344af3fe5c1af904107da9  references/history-mining.md (origin reference unchanged)
1f8c38fe7298cb3eba0b7b4b61b80741a6e0aa2beb6b62ca5a19a9497bddf7e5  tests/session-learning/test_user_store_completion.py
f39bc6ba72d6b75ada29f0e44afef9ed0e7a87f94ab0cc0a538110ed24cf32ea  tests/session-learning/test_user_store_layout.py
93cb3df20522794c785e8eab1d8bbc9fe1c261df9c19c6cc9b028311bbb5330a  tests/session-learning/test_user_store_origin.py (unchanged)
1e1a9749ef38c91809d11fd246eeecb9b2e8f77a9d352c306dc33315e02e3ed4  tests/session-learning/test_catalog_lifecycle.py
28ff34af16944ab3ac8d5d9534f5058821b3af293ab82b915d77503394ee3c24  tests/session-learning/test_session_learning_extensions.py
6e0a92d4583913d6fffd5e070bf0b8522c64c7e943fe60b04a2d7c2333166466  tests/session-learning/test_session_learning_history.py
554059bb77adc25fa76e516531808964db3ac08dc15df32cc28f937dab5da615  tests/session-learning/test_session_learning_migrate.py
72d092327b971d465507f525b42aea472e3787772fbc760b82a73b1abfbc0c6a  tests/session-learning/test_session_learning_v2.py
7860301c192b4cc34b2ab0b937ef534742ff94abc9a715c3137135fe7453a045  README.md
0b9788c7d440c2cdd7de38971caea8274136cdb6570bfb05a84f49dfbcbb55c9  docs/session-learning/architecture.md
cdc764a40cdfc900f1511ef628f829e4bd571ee2f9d8df1324e302de96e35093  docs/session-learning/evaluation-results/u01-c-user-store-layout.md (frozen intermediate)
8cc51cabd4273c03d732f2208196baaed577f7ffadd85c97f01f859fb625a20f  docs/session-learning/evaluation-results/u01-c-origin-reinterpretation.md (frozen intermediate)
81864f7562443deddedddf22fc870b904bfef3c9edeb4b399fd9f2459910f2b1  tools/session-learning/benchmark_retrieval.py (unchanged)
f88c61a3bc4b7425ae0b78f31881150a3e8f8a6a70aa7b59a218abf07b18b41d  scratch/u01c_completion_probe.py
c3a17480f69ffeaed080953f1dcd3c96c45c1518fc0494ebf4037dac59923033  scratch/u01c-completion-smoke.json
```

## Remaining gates and limits

- **Not performed:** parent independent SPEC/QUALITY review, parent validation, U01-d nonempty migration/legacy receipt mapping, U01-e paired performance/final integration acceptance, retention approval, commit/release/install. Full test success is not those gates.
- Only this Linux host was executed. Actual Linux marker/directory permission cases plus deterministic denial mocks passed; native Windows/macOS permissions, locking, realpath/junction/case folding and host bootstrap remain unclaimed. The `.git` file case uses a valid separate-git-dir working tree, not a claim that every linked-worktree/native-host variation was executed.
- Option A intentionally trusts current raw metadata/content and provides no tamper-evident history. Readiness is a cooperating-runtime layout contract, not protection against a hostile owner replacing files during a check or a fence against unsupported old binaries.
- No live actual-home store inspection, initialization, migration, cleanup, installation, remote/network/dependency operation or commit was performed. Existing staged/uncommitted parent work was preserved. No new dummy CLI, recurring hook scan, dependencies, canonical scope fields or benchmark-source changes were introduced.
