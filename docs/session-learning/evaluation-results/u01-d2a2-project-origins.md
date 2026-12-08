# U01-d2a2 — bounded source-project origins and private holds

## Implemented boundary

Implemented the read-only D2a2 input slice on the accepted D2b1 base. It has **passed independent SPEC and QUALITY review**, including the configured-project correction. This is not a multidomain coordinator or full-D migration/release approval.

The private planner can now associate accepted project-authority creation metadata with an explicitly declared existing source checkout, or retain that specific metadata as an explicitly unverified private hold. Existing project canonical knowledge stays in its actual project store. It does not become an incoming local canonical row, general user guidance, current global acceptance, or a runtime authority. No readiness writer, coordinator, apply/resume/rollback CLI, runtime private-history index, normal hook/core change, or new receipt/operation recipe was added.

Accepted D2a/D2b1 reports, frozen benchmarks, parent ledger/plan, and the preexisting user `AGENTS.md` edit were not edited or staged. No commit was made.

## Source identity protocol actually inspected

The archived full plugin at local Git commit `84ecd483fac30e8204264d4e73fb2f6f404a29f5` and the current runtime implement the same `project_key(root)` protocol:

1. Expand/resolve the supplied root, convert backslashes to forward slashes, and strip trailing slashes.
2. Case-fold only on Windows.
3. SHA-256 the UTF-8 normalized string and take the first 16 lowercase hexadecimal characters.

This is **not** the separate case-folded activity-state `_project_hash` recipe. The implementation invokes the actual current `engine.project_key` after checking the explicit existing directory without following symlinks. Tests compare it with the actual archived runtime's returned key, not a guessed fixture partition. There is no reverse lookup, source-root inference from publication targets, or historical checkout authentication claim. A relocated checkout with a different project key cannot be declared as the verified origin of the old partition.

Fixtures archive the full plugin tree and run archived `configure`, `save-draft`, and `accept-draft` CLIs in separate old-runtime processes. Old APIs used to construct the fixture manifest/revision are confined to that separate process. The archived acceptance CLI really leaves the accepted draft and completed handoff in the home legacy partition, but writes the canonical receipt/results into `<source-project>/.session-learning`, not that home partition or the shared user store.

## Exact plan and link contract for D2b2

### Plan schema 3

`plan_schema_version` is **3**. The only added exact top-level field is:

```text
source_project_roots: {<opaque legacy partition>: <absolute existing source root>, ...}
```

The Python API is `build_plan(home_dir=..., project_roots=..., source_project_roots={partition: root})`. Omitting the new argument means an empty map; explicitly supplying null or another scalar/container instead of a map is malformed. Keys must be exact lowercase 16-hex partitions, already present as legacy source directories. Roots must be nonblank string/path-like values naming existing nofollow directories, and the actual project-key protocol must match each key. Wrong roots, wrong keys, absent roots, symlink roots/ancestors, and malformed values refuse with sanitized `ValueError`/CLI exit 2. The helper never repairs or reverses a partition token.

The real repeatable CLI flag, before the subcommand, is:

```sh
python <skill-root>/scripts/session_learning_user_store_migrate.py --home <private-home> --source-project <partition>=<existing-source-checkout> plan --private-json
```

`--project NAME=ROOT` and `project_roots` remain **publication destinations only**. Either map may be supplied independently; neither grants the other meaning or publication approval. `validate` accepts neither mapping flag; it uses the mappings pinned in the exact private plan. Old schema-1/schema-2 plans refuse with explicit regenerate/review guidance, not normalization or in-place upgrade. The backend version gate also precedes exact current-shape validation so an old file lacking the new field receives that refusal.

Local accepted links retain their unchanged **link schema 1** and prior held/mapped/split review semantics. Project associations use **link schema 2**, a deliberately distinct shape and meaning:

```text
{
  link_schema_version: 2,
  association: retained-project-v1 | unverified-private-project-v1,
  draft: {partition, id, path, sha256, original},
  origin: null | {
    partition, root,
    directory_identities: [{path, device, inode}, ...]
  },
  receipt_identity: null | {partition, operation_id, manifest_fingerprint},
  receipt_binding: null | {path, sha256},
  result_sources: [{partition, type, id, path, sha256}, ...],
  handoff: null | {path, sha256, protocol: legacy-completed-acceptance-v1, original},
  review: {disposition, reason, outcomes}
}
```

`draft.path` and `handoff.path` remain relative to the home legacy projects inventory. **Project** receipt/result paths are relative to the declared source checkout and start with `.session-learning/`. Directory identity paths are relative to that checkout: `.` is its root, followed by the actual store and referenced parent directories. They pin device/inode identity, not mtime/ctime, directory contents, Git state, instructions, or the entire repository.

All fields except `review` are immutable regenerated source bindings. JSON-type-strict canonical hashes compare them during plan validation. The project receipt is deliberately not added to incoming local `receipts`; its identity is partition-qualified inside the tagged project association. Surviving project canonical files are deliberately absent from incoming local `records`.

### Verified retained project association

A supplied valid origin map produces `association: retained-project-v1` only when the accepted draft resolves to that checkout's actual `.session-learning/receipts/<operation>.json` and each resulting ID resolves uniquely to a valid compatible project canonical file. The receipt/result **raw file bytes** are SHA-256 pinned separately. A same-ID/fingerprint receipt only in another partition or a shared user/publication destination never substitutes.

A present completed handoff must have the exact archived envelope, useful reason, draft/authority association, canonical JSON creation changes, schema-3 current-session manifest, valid old string revision if present, and exact resulting IDs. Its operation must equal `accept.` plus the first 24 SHA-256 hex characters of `draft_id + draft_sha256`. Its original manifest fingerprint, including the old revision string and excluding only `operation_id`, must equal the project receipt fingerprint. Canonical creation payloads must match their paths/types/IDs and project authority. Patches, current prepared envelopes, unsupported versions, malformed payloads, and unresolved handoffs remain blockers.

Absent handoff is explicit null. That supports a trusted-current draft/receipt/result-ID association, **not** manifest reconstruction or historical operation-recipe attestation. A changed but compatible surviving result is separately pinned and is **not** claimed to be the originally accepted payload. Neither present nor absent handoff supplies tamper-evident history under Option A.

### Unverified private hold

Without an origin declaration, compatible accepted project metadata yields `association: unverified-private-project-v1`, null origin/receipt bindings, and an empty `result_sources` list. No origin repository is scanned or guessed. A present home handoff must still pass the recognized completed-creation protocol, recipe and ID checks, but there is no receipt fingerprint attestation without a source receipt.

Every project link starts `UNREVIEWED` and validation is incomplete. Resolving review requires a nonblank specific reason and:

- `retained-project` for `retained-project-v1`;
- `held-private` for `unverified-private-project-v1`;
- exact outcomes `{association: <the generated association>, result_sources: <the generated result_sources>, publication: "none"}`.

A hold acknowledges only that specific private inventoried metadata; it does not verify receipt/history/current project state, authorize canonical publication, or create general guidance. It cannot relabel itself retained/mapped/local. Malformed inventoried metadata, unsupported handoffs, symlinks and malformed **supplied** origins stay blocking; choosing a hold is not an exception to their validators. An unknown origin hold makes no assertions about an undeclared external store.

## Bounded reads and repeated backend guards

Origin reading opens **every path component** descriptor-relatively with `O_DIRECTORY | O_NOFOLLOW`, then opens the referenced final file with `O_NOFOLLOW | O_NONBLOCK`. Only readable regular files are accepted; each read is capped at **1 MiB**. The reader uses only the referenced receipt and exact result-ID candidates under the three canonical folders, plus necessary directory identities. Result lists/recognized manifest changes are capped at 2000. It does not inventory unrelated source project records or the whole checkout. A root/store identity replacement between receipt/result reads is explicitly detected instead of combining different checkout snapshots.

The existing full home legacy tree remains inventoried, including operational files. The new bounded source pins are immutable project-link fields. Minimal backend wiring forwards `source_project_roots` through `_fresh`; existing guard paths therefore regenerate and compare the same origin bindings:

1. Complete initial plan validation, before mutation.
2. Complete revalidation under normal canonical ownership.
3. `_source_guards` during the real transaction's commit validation/rollback boundary.
4. `_source_guards` for exact-poststate retry under ownership.

Referenced origin receipt/result changes and root replacement are not waived as owned destination output. If origin equals publication target, approved additions of **different** canonical IDs, derived index/catalog/standard pointer changes and the existing marker do not invalidate unchanged referenced origins. Existing exact destination post-inventory/context guards and the owned-journal exception remain independent and unchanged.

The backend still does not fence old binaries or lock every source writer as a multidomain unit. Cutover must eventually quiesce all relevant writers. Canonical schemas 4/2/3, guard-v1, marker schema 1/namespace, import identity, acceptance identity and public readiness restrictions are unchanged.

## Executed tests and honest limits

### RED/GREEN evidence

- Initial new archived-project test executed before production edits: **1 test, error, 0.547s**. The real archived CLI fixture succeeded; the expected missing public seam was `build_plan() got an unexpected keyword argument 'source_project_roots'`.
- First expanded feature run: **14 tests in 8.540s**, 13 passed and one positive failed because ordinary archived `configure` leaves `config.local.json`, which the strict destination layout blocked. The original workaround deleted that fixture file before plan creation. **SPEC correctly identified that positive as incomplete:** this is supported ordinary configuration, not malformed fixture state. The correction below removes the deletion and supports the exact existing project metadata names without changing configuration/consent behavior.
- Initial combined migration/historical/import/origin family: **96 passed in 22.968s**.
- A later test-first origin replacement race reproduced a real gap: **1 failing test in 0.569s**, with no blocker when the root was replaced between receipt/result reads. The minimal fix compares common directory identities before merging pins. The mixed snapshot now blocks rather than being silently repaired by a later stable read.
- Final new focused module: **19 passed in 12.176s**.

The focused coverage includes actual archived project acceptance; default API/actual-CLI incomplete review; correct map plus retained review; unknown specific private hold; source-versus-publication map separation; wrong root/cross-partition map; absent/wrong-domain/global-only/wrong-fingerprint/result-ID receipts; absent handoff; later surviving payload truth; malformed/unsupported creation envelopes and payloads; receipt/result/container/symlink/parent/root rejection; missing/ambiguous results; malformed API mappings and actual-CLI flags/plan mappings with sanitized errors; immutable-association and review tampering; full fixture bytes and directory preservation for read-only operations; root replacement; unrelated origin additions; backend pre-mutation receipt/result drift; under-lock and transaction receipt drift with rollback; result/receipt drift on retry; and same-origin approved new-ID publication plus exact successful retry. Original local-link, graph, duplicate, first-publication, transaction, retry and marker controls remain in the combined/full suite.

### Full stable suite

The first full run executed **584 tests in 123.972s**, with two failures in unchanged ordinary-draft CLI fixture creation. The worker attributed these to a random hyphen/digit-bearing ancestor in the launcher's nested TMPDIR triggering the existing high-entropy redactor through an embedded fixture path; that diagnosis has not been independently reproduced. No redaction or unrelated tests were modified. With stable `TMPDIR=/home/sean/.hermes/cache/scratch`, the same two tests passed (**2 in 9.011s**), then the entire unchanged discovery command passed: **584 tests in 131.975s**, exit 0. Both the failed run and successful reruns remain part of the evidence.

Full command shape:

```sh
env -u PLUGIN_DATA -u CLAUDE_PLUGIN_DATA -u PLUGIN_ROOT -u CLAUDE_PLUGIN_ROOT \
  HOME=<scratch-launcher-home> USERPROFILE=<same-home> \
  TMPDIR=/home/sean/.hermes/cache/scratch PYTHONDONTWRITEBYTECODE=1 \
  UV_OFFLINE=1 UV_CACHE_DIR=/home/sean/.cache/uv PYTHONPATH=tests/session-learning \
  rtk uv run --offline --no-project python -B -m unittest discover -s tests/session-learning -v
```

All imports occur after HOME/USERPROFILE isolation and four-variable scrubbing. New real old/current CLI children are raw, capture intact output, bind exact synthetic fixture home/data paths, and have 15-second command/30-second old driver timeouts. Full-suite evidence retains its raw launcher output; no network, dependency install, actual user/project-store operation, live initialization/migration/publication, unrelated cleanup, staging, commit, push, or denial evasion occurred. Prior reviewer/ancillary denied commands were not rerun.

## Files and final verification

- `plugins/mullans-productivity/skills/session-learning/scripts/session_learning_user_store_migrate.py`: plan-3 input, bounded project-link-2 association/hold validation, real CLI flag.
- `plugins/mullans-productivity/skills/session-learning/scripts/session_learning_user_store_import.py`: only source-map forwarding and old-version refusal ordering.
- `plugins/mullans-productivity/skills/session-learning/references/authority-routing.md`: actual current CLI/schema/review contract.
- `tests/session-learning/test_user_store_project_origins.py`: new focused archived-project and guard tests.
- `tests/session-learning/test_user_store_migration.py` and `test_user_store_historical_links.py`: only the expected current plan-version assertions changed from 2 to 3; prior positive controls retained.
- This new report: `docs/session-learning/evaluation-results/u01-d2a2-project-origins.md`.

Final `git diff --check` passed. Read-only Git verification showed no changes to accepted D2a/D2b1 reports or the parent evaluation ledger. Task changes remain unstaged/uncommitted; the preexisting `AGENTS.md` modification remains untouched.

## Configured-project compatibility correction (reviewed)

The correction recognizes **only** `config.json` and `config.local.json` at the top of a project `.session-learning` destination. Existing production evidence is `session_learning_extensions.configure` (ordinary individual-config producer) and `configuration` (reader of both project names with a 65536-byte cap), plus `DEFAULT_CONFIG`/`CONFIG_SCHEMA_VERSION` in the engine. There is no existing complete strict pure configuration validator: the ordinary reader merges layers and falls back on invalid values. The planner therefore adds a pure import-compatibility validator using the existing known keys/types, not a call to that mutating writer or a change to ordinary configuration policy. Core, extensions and hooks remain unchanged.

The validator requires an object, strict integer supported schema version 1, only existing default keys plus the existing string `configuration_owner`, boolean toggles, nonnegative integer limits (not booleans), and null or absolute-string `python_path`. It checks every present field independently, without merging overrides or consulting live executable availability. Duplicate keys, nonfinite JSON, malformed/container/type/version/unknown-field errors, oversized files, symlinks, directories and special files refuse. Optional known settings may be absent. Configuration raw bytes are never normalized, overwritten or imported into canonical knowledge. Neither known name becomes allowed at `~/.agents/learning/user`; unknown project filenames and canonical metadata controls remain refused.

Every valid configuration file stays a raw SHA-256 entry in the **entire destination inventory**. Existing initial validation, under-lock revalidation, exact postwrite inventory comparison and exact retry derive from that same inventory. No backend guard waiver or new write recipe was needed. Tests inject an otherwise-valid whitespace edit before lock, under lock and during transaction commit validation; they verify refusal/rollback of all owned outputs while retaining the external edit. Stale and freshly computed revision tokens both refuse an edited configuration; restoring approved bytes permits the exact retry. Source origin mapping and enrollment consent still never authorize project publication.

Executed correction evidence:

- **RED:** after removing the config deletion and strengthening the real archived same-origin positive, **1 test failed in 0.539s**, specifically `['unknown or interrupted destination layout']`. Archived configure/save/accept succeeded. This was before planner changes.
- Expanded pre-fix module: **23 tests in 14.899s**, six reported subtest failures; the primary positives failed on the same unknown-layout blocker. Two later phase subcases reused the fixture after an earlier failed setup and errored on repeated archived acceptance; the test now resets at each phase, independently of prior success. This is not an additional runtime defect or claimed RED proof.
- **GREEN:** after the narrow planner fix, **23 passed in 15.430s**. The real configured same-origin positive completes explicit reviews, commits approved new IDs and verifies an exact retry, unchanged raw configuration, unchanged full effective configuration including capture consent, and byte-identical referenced project receipts/results. Negative controls exercise both known names and canonical-user-store exclusion.
- Stable full family after the correction: **588 passed in 135.479s**, exit 0. Raw tool output: `/home/sean/.hermes/cache/terminal-output/out-1796239446-231550-ac40.log`.
- Final verification after test-only strengthening (all-known-field/shared-config, relative-executable and nonregular-position controls): **23 focused tests passed in 15.860s**, then **588 full-family tests passed in 135.160s**, combined exit 0, with the stable isolated environment above.

The correction edits only the planner, this new origin test module, the current authority-routing guide and this unaccepted report. The preexisting backend source-map wire requires no further modification. No accepted evidence, parent ledger/plan or user `AGENTS.md` was edited by this correction. No commit or external publication occurred.

## Independent acceptance

The parent independently executed the post-correction full suite: **588 tests passed in 134.126s**, exit 0, using isolated HOME/USERPROFILE, cleared plugin-routing variables, offline cached uv and stable scratch TMPDIR. Independent SPEC re-review passed and independently executed all **23 focused tests**. Subsequent independent QUALITY review passed with no confirmed security concerns or logic errors, relying on the parent full-suite and separate SPEC execution evidence rather than claiming another test run. Both reviewers inspected the untouched configured-project positive and source/destination guard boundaries. QUALITY's two documentation suggestions are incorporated here: the TMPDIR explanation is explicitly worker-reported, and pending-review statements are updated. No runtime code changed after these approvals.

These gates accept only the bounded D2a2 slice, not performance, native-platform behavior, a complete coordinator, live migration or release. Historical worker statements above describe their own execution scopes; parent acceptance also updates the current ledger. User-owned `AGENTS.md` remains outside the task.

## Remaining D2b2/full-D work

- Sequential independent SPEC and QUALITY review of this D2a2 slice passed; the remaining full-D work below is not covered by that acceptance.
- Current/prepared/pending acceptance, patches and canonical journal handling are intentionally unsupported here and still require the separate follow-up input contract.
- The multidomain versioned sequential state contract, exact-approved-file coordinator, resume/discovery, fail-before/after-domain-commit matrix, readiness-last publication, guarded rollback after newer writes and actual migration CLI are still missing.
- No runtime bounded private-history index or historical retrieval hook is implemented. Future coordinator bookkeeping must preserve these tagged associations privately, not publish private source roots/drafts/receipt metadata in marker-1 or canonical project records.
- A configured origin can now also be a separately reviewed project publication destination without deleting either supported configuration file. Other destination-layout, per-target approval, source-immutability and exact-retry restrictions remain unchanged; source association alone is still not publication approval.
- Nofollow descriptor opening and device/inode guards were exercised on this Linux host; no new Windows execution evidence is claimed.
