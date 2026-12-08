# U01-d2a — read-only historical accepted-draft links

## Delivered boundary

The bounded read-only local historical-link slice is accepted after sequential independent SPEC and QUALITY review. This is not full-D migration or release approval; exact evidence and the blocked quality-test attempt are recorded below.

This slice removes the universal accepted-draft blocker for compatible legacy **local** accepted operations. It implements read-only planning and validation, not migration execution. D1's report remains historical and unchanged. No canonical schema, current acceptance/prepared reader, revision-guard protocol, operation-ID recipe, ordinary maintenance authoring policy or retrieval authority changes.

Supported sources are structurally valid stored drafts with an accepted local result, a valid same-partition original receipt and uniquely resolvable surviving canonical result IDs. An absent old handoff is represented explicitly as absent; this supports a historical draft/receipt association, not proof of a missing manifest. A present handoff must be a recognized completed legacy canonical-JSON creation envelope. Unsupported source origins/protocols remain blockers rather than being replayed or silently generalized.

## Actual archived protocol traced

Fixtures archive the full plugin-relative tree from local Git commit `84ecd483fac30e8204264d4e73fb2f6f404a29f5`, then run its runtime in separate subprocesses. The fixture uses actual old `configure`, `save-draft` and `accept-draft` CLIs, explicit synthetic root/home/data paths and old APIs only in the separate old-runtime process for canonical normalization/revision construction. Current and archived extension modules are never dual-imported in one interpreter.

The archived implementation writes:

- Stored draft schema 1, terminal `disposition: accepted`, a useful review reason, and `accepted: {authority, operation_id, resulting_ids}`.
- Original receipt schema 1: `{schema_version, operation_id, manifest_fingerprint, resulting_ids}`.
- A completed handoff remains on disk after normal success. Its exact envelope is `{manifest, draft_id, draft_sha256, authority, reason}`; there is no current prepared schema/binding in that envelope.
- The actual operation recipe is `accept.` plus the first 24 hexadecimal SHA-256 characters of `draft_id + draft_sha256`.
- The manifest fingerprint hashes canonical JSON of all manifest fields except `operation_id`. The old string `expected_store_revision`, when supplied, remains part of those fingerprinted historical fields.

The planner verifies the envelope, useful reason, draft association, operation recipe/filename, manifest schema 3/current-session origin, canonical creation paths/payloads, nonempty unique resulting IDs and exact receipt fingerprint/results. It does not pass the historical manifest to a current writer, replace the old guard, or assert that a historic revision is fresh. Completed handoffs with patches remain unsupported in this narrow slice.

## Exact plan contract for D2b

`plan_schema_version` is now **2**. The previous exact top-level D1 contract gains one field, `historical_links`. Both API and CLI reject old plan versions with regenerate/review guidance; there is no silent upgrade. Canonical lesson/evidence/maintenance schemas remain unchanged.

Each link has exactly:

- `link_schema_version: 1`.
- `draft`: `{partition, id, path, sha256, original}`. The SHA binds actual source bytes; `original` is parsed source content, not a rewritten draft.
- `receipt_identity`: `{partition, operation_id, manifest_fingerprint}`. A normal receipt under a destination cannot replace this source association.
- `receipt_binding`: `{path, sha256}`, referring to the original receipt inventory entry.
- `result_sources`: ordered original receipt results resolved to `{partition, type, id, sha256}` entries from the canonical source inventory.
- `handoff`: `null`, or `{path, sha256, protocol: legacy-completed-acceptance-v1, original}`.
- `review`: `{disposition, reason, outcomes}`. Generated default is `{disposition: UNREVIEWED, reason: "", outcomes: null}`.

Only `review` is editable. All other link fields are regenerated from the full pinned source snapshot and compared JSON-type-strictly during validation. Every accepted link requires a nonblank specific reason and outcomes identical to the separately reviewed original receipt outcomes and to the canonical source-to-target mapping. Outcomes use the existing D1 structure:

```text
{source: {partition,type,id,sha256}, disposition: <record review disposition>,
 targets: [{destination: <explicit destination name>, id: <reviewed resulting ID>} ...]}
```

Link review dispositions are:

- `held`: every outcome has zero targets (record hold/defer stays private).
- `mapped`: at least one outcome has a target and no outcome has more than one. Explicit ID remaps are permitted only through the existing fully reviewed payload/graph mapping.
- `split`: at least one outcome has more than one explicit target. Existing project approval and graph-closure requirements still apply separately to every target.
- `UNREVIEWED`: always incomplete.

Mixed held/mapped outcomes are represented per source; the aggregate link disposition follows the rules above. Ordinary same-operation-ID receipts from matching or differing partitions are never conflated, even with identical fingerprints. An existing destination normal receipt is inventoried for collision review but never counts as migration completion.

This metadata is a historical identity association, not a claim that today's surviving canonical payload bytes were the payload accepted in the past. A focused test deliberately changes the surviving lesson after old acceptance, preserves the original handoff bytes, and verifies that the descriptor binds each separately. Without a handoff, neither manifest reconstruction nor historical operation-recipe attestation is claimed. None of these fields authenticates tamper-evident historical source bytes or checkout origins.

`completion_namespace` remains `session-learning-import-completion-v1`. Validation still returns `authorization: not-granted`, canonical `plan_sha256`, and CLI input-byte `plan_file_sha256`. D2b must require separate explicit authorization for that exact reviewed plan, preserve the original artifacts/fingerprint bytes, and create a distinct import-completion record rather than installing original receipts as shared normal replay receipts. There is no completion writer/schema implementation in this slice.

## Tests and observed results

TDD was exercised before production implementation:

1. Initial RED: new historical-link tests failed on missing `historical_links`, version 1 instead of 2 and absent regenerate/review rejection. The initial run also loaded the imported D1 class; that test collection duplication was removed by importing its module rather than exporting its class.
2. A malformed matching-outcomes RED reproduced API `TypeError`/`KeyError` when both receipt and link reviews contained malformed identical lists. GREEN derives comparison/counting data from validated canonical mappings, never from unvalidated review structures.
3. An actual CLI old-plan RED showed the generic refusal lacked regenerate/review guidance. GREEN emits a fixed, sanitized version refusal for that contract error.

Final isolated, unfiltered owned modules: **46 tests passed in 10.622s** (`test_user_store_migration` and `test_user_store_historical_links`). Additional unchanged current extension regression module: **43 tests passed in 4.778s**. `git diff --check` passed. No full suite was run.

Owned tests include actual archived configure/save/accept CLI creation; current plan/validate CLI exits 0 and 2; default incomplete review; API and CLI bad-type refusals; exact source draft/receipt/handoff and canonical preservation; full fixture file snapshots and directory inventories before/after successful read-only operations; absent destination/readiness checks; held, remapped and split results; same-operation matching and differing valid fingerprints across partitions; cross-partition wrong receipts; existing destination normal-receipt coincidence; malformed metadata/results/operation/reason; unsupported old/current prepared shapes; changed old revision/operation/fingerprint associations; and historical-versus-surviving-payload separation. Tests use 15-second CLI timeouts.

Execution isolation set HOME and USERPROFILE before test imports, cleared PLUGIN_DATA/CLAUDE_PLUGIN_DATA/PLUGIN_ROOT/CLAUDE_PLUGIN_ROOT, disabled bytecode, used offline UV with `/home/sean/.cache/uv`, and placed temporary directories under the configured scratch tree. Actual old subprocesses additionally bind HOME/USERPROFILE to each synthetic fixture home and receive explicit fixture data paths. No network, dependency installation, live initialization/migration, cleanup, commit or push was performed.

## D2a filename-binding correction — RED/GREEN

Two new API/actual-CLI regression tests create accepted state through the same real archived `84ecd483fac30e8204264d4e73fb2f6f404a29f5` configure/save/accept fixture, then rename **only** the stored draft filename to `<draft.id>.txt`, `<draft.id>.JSON`, or extensionless `<draft.id>`. Draft, handoff, receipt and canonical bytes are not rewritten. Each case snapshots all fixture files and directory paths and requires no destination store/readiness/completion marker creation.

- **Actual RED before the helper change:** 2 tests ran in **1.717s**, with **4 failing subtests**. Both `.txt` and `.JSON` incorrectly produced API `complete: true` and actual validate CLI exit **0**. The extensionless cases already passed the rejection assertions; they are characterization controls, not claimed REDs.
- **Minimal fix:** before staged-draft validation or adding an accepted draft to historical-link resolution, require the exact basename `draft['id'] + '.json'`. A mismatch becomes the existing `invalid staged draft` blocker. No normalization, renaming, unsupported-artifact skip, receipt following, writer or schema change is introduced.
- **Focused GREEN:** the same 2 tests passed in **1.643s**. All three filename variants remain explicitly blocked/incomplete, with no historical link, API `complete: false`, actual validate CLI exit **2**, unchanged fixture bytes/directories and no destination store.
- **Post-fix regression GREEN:** unfiltered `test_user_store_migration`, `test_user_store_historical_links` and unchanged `test_session_learning_extensions` ran together: **91 tests passed in 17.414s**. Existing valid `.json`, held/mapped/split, protocol, raw-hash and qualified-receipt controls passed. `git diff --check` passed. The parent-owned post-fix full-suite gate and independent SPEC re-review remain outstanding.

Commands used `rtk uv run --offline --no-project python -B -m unittest -v` with the named modules/tests. HOME/USERPROFILE were set to a scratch fixture home **before imports**, all four plugin root/data variables were cleared, bytecode was disabled, UV was offline with `/home/sean/.cache/uv`, and TMPDIR was a scratch directory. Archived and new actual CLI calls retain 15-second subprocess timeouts; the new CLI cases additionally set HOME/USERPROFILE to their exact synthetic fixture home. No live store initialization/migration, installation, network, commit, push or unrelated file change was performed for this correction.

## Slice acceptance and remaining full-D conditions

### Accepted slice evidence and review limits

After the exact-filename correction, the independent SPEC reviewer ran all 91 migration/historical/extension tests and returned PASS. Parent independently ran the complete combined session-learning suite: **531 passed in 117.685s**, exit 0, with clean diff whitespace. No task implementation changed between that run and quality review.

The independent quality reviewer found no confirmed security or logic defect. Its own test invocation was approval-blocked before execution; it was not retried and is not counted as a successful run. The same reviewer explicitly accepted the already-executed controller 531-test result and separate SPEC 91-test result alongside its independent static review, returning `passed: true` with empty findings. This accepts only the supported read-only local historical-link path. It does not waive the full-D conditions below, grant execution authority, or establish performance acceptance.

- Accepted project-authority historical origins: all remain explicit blockers. Named destination roots are publication destinations, **not** proof of a legacy source checkout. A separately reviewed source-root mapping/hold contract is still needed; hashes must not be reversed or treated as checkout identity.
- Historical completed handoffs containing lesson/evidence patches, unsupported manifest versions/envelopes, pending/unaccepted old prepared handoffs and canonical journals: preserve and require separate recovery review. Current prepared readers remain strict and unchanged.
- D2b reviewed import adapter, prospective state validation through actual import transactions, exact-hash authorization, multi-destination coordination, separate import completion, apply/resume/idempotence/failure injection, readiness-last publication and guarded rollback.
- Archived end-to-end **actual migration** CLI proof (there is no migration writer yet), sequential SPEC/QUALITY and combined A–D integration/release gates.

There is deliberately no apply/resume/rollback CLI or writer stub. The completed local accepted creation path is now reviewable to `complete: true`; that result is still neither execution nor authorization. Unknown-origin project accepted state and unsupported interrupted protocols are not reported as complete.
