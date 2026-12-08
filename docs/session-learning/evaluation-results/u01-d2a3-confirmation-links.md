# U01-D2a3 — completed legacy confirmation links

Date: 2026-12-02. The bounded D2a3 slice has passed sequential independent SPEC and QUALITY review. This is not full-D, performance, live-migration or readiness approval.

## Outcome and boundary

The private read-only planner recognizes a bounded completed legacy confirmation recipe in addition to the accepted creation-only recipe. It never calls a normal writer, applies/replays a historical patch, reconstructs an old preimage, checks today's lesson against the historical expected hash, manufactures a current guard, or claims immutable historical postimage authentication. Later compatible lesson changes, including removal of historical provenance, do not invalidate the association by themselves.

Only the exact old five-field completed accepted wrapper `{manifest, draft_id, draft_sha256, authority, reason}` is recognized. Manifest schema 3 and `current_session` are required; the historical revision is optional, and when present is a bare 64-lowercase-hex string. The operation recipe remains `accept.` plus the first 24 hex characters of SHA-256 of `draft_id + draft_sha256`. The draft filename, review reason, authority, operation, exact result-ID set and partition-qualified receipt/fingerprint must agree.

Supported changes are the existing compatible canonical JSON creations and lesson-path `lesson_patch` objects with exactly:

```json
{
  "expected_sha256": "<64 lowercase hex characters>",
  "intent": "confirm",
  "operations": [
    {"op": "append_provenance", "value": {"evidence_id": "<canonical ID>", "signal": "<supported signal>"}}
  ]
}
```

Mixed creation/confirmation manifests are supported. Duplicate paths/IDs, traversal, projections, deletion forms, other intents, usage/equivalence options, evidence patches and unknown/malformed protocols remain blocked. Review reasons `useful_new`, `useful_refinement` and `confirmation` are not patch intents. Current prepared-schema-1 completed wrappers and pending/unfinalized handoffs are not upgraded or replayed; source/destination journals retain their existing blocking controls.

## Explicit protocol decision

- Plan schema **4**. Older plans, including schema 3, require regeneration and fresh review; no silent upgrade.
- Local historical link schema **2**; project historical link schema **3**.
- `legacy-completed-acceptance-v1` remains **creation-only**.
- Any supported confirmation change selects the disjoint `legacy-completed-confirmation-v1` tag, including mixed manifests.
- Both link shapes add immutable `reference_sources`, a deterministic first-reference-order list deduplicated by typed current source binding. Creation-only and absent-handoff links have an empty list.
- Local reference entries are `{partition, type: "evidence", id, sha256}` from the complete inventoried source. Project reference entries are `{partition, type: "evidence", id, path, sha256}`, where `path` is the logical `.session-learning/evidence/<ID>.json` path.
- Project review outcomes are exactly `{association, result_sources, reference_sources, publication: "none"}`. Local receipt/link outcome shapes and held/mapped/split classification rules remain unchanged; all canonical records and the immutable reference bindings still require normal explicit plan review.
- `reference_sources` does **not** enlarge `result_sources` or receipt `resulting_ids`. A newly created evidence record that actually is also a result appears in both roles. Referenced existing evidence need not be a result of any accepted draft.
- Unmapped project holds structurally recognize the wrapper/recipe but have null origin/receipt bindings and explicitly empty result/reference bindings. They read no source checkout and make no external source claim. A supplied invalid mapping cannot fall back to an unverified hold.

Canonical schemas 4/2/3, guard 1, current prepared schema 1 and import marker schema 1 are unchanged. No backend gate change was necessary: it already uses the planner's version constant and regenerated historical links.

## Validation implementation

`_completed_handoff` is shared by local and project associations; it replaces the two creation-only parsers rather than adding a parallel framework. Parser reuse preserves the existing project-only 2,000-change cap without introducing a new local creation cap. Before implementing shape recognition, the current pure lesson/provenance contract and append handler were traced: `_apply_operation` requires an object for `append_provenance`, and lesson validation requires string evidence IDs and supported signals. This subset additionally requires exact operation/provenance fields and canonical-ID/typed current evidence closure. No dummy old lesson or postimage comparison is used.

The current result role must match its manifest path. Confirmation references independently resolve to compatible current evidence in the same partition/authority, with matching signal. For local links the full source inventory pins all bytes. `_project_source` is reused for project result and reference endpoint reads, retaining descriptor-relative nofollow access, the existing file cap, and common checkout/store-parent device/inode checks. Project references are independently raw-byte-bound even after later lesson changes remove the edge.

The unchanged private backend regenerates the links during initial validation, under lock, inside transaction validation and on retry. New tests inject reference-only evidence drift at each phase, reject stale and fresh retry tokens after drift, restore the original bytes, and confirm an exact no-op retry. These backend exercises write only synthetic scratch destinations, never real stores or readiness.

## Test evidence

All commands used isolated HOME/USERPROFILE before imports, cleared `PLUGIN_DATA`, `CLAUDE_PLUGIN_DATA`, `PLUGIN_ROOT`, `CLAUDE_PLUGIN_ROOT`, and set `PYTHONDONTWRITEBYTECODE=1`, `UV_OFFLINE=1`, `UV_CACHE_DIR=/home/sean/.cache/uv`, `TMPDIR=/home/sean/.hermes/cache/scratch`. The cached project interpreter was invoked through `rtk uv run --no-sync`.

New fixtures archive the **complete** plugin from `84ecd483fac30e8204264d4e73fb2f6f404a29f5` into scratch and use separate archived interpreter/CLI processes for actual configure, save-draft and normal accept-draft production. Existing non-result evidence is seeded by the archived API before normal confirmation acceptance; completed wrappers are never fabricated for positives. Mixed positives instead create evidence in the actual accepted manifest. The old plugin is not imported beside the current runtime. CLI children have 15-second bounds; the archived orchestration has a 30-second bound. No network/dependency install or real home-data access was needed.

| Gate | Observed result |
| --- | --- |
| Initial fixture setup | A dict/string observation update error was exposed and fixed before feature RED; this was not counted as feature RED. |
| Feature RED, before production edits | 8 tests, 8 failures, 9.110s; actual old producer completed, while the planner blocked confirmations and still admitted plan schema 3. |
| First minimal GREEN | 8 tests, 10.435s, OK. |
| Expanded focused run | 12 tests, 16.390s, OK. |
| First full standard suite | 600 tests, 152.970s, OK. |
| Expanded focused run, including optional revision, actual plan CLI and stronger byte checks | 12 tests, 16.837s, OK. |
| Expanded full standard suite | 600 tests, 151.611s, OK. |
| Final full standard suite, with original project-only size boundary preserved | 600 tests, 151.986s, OK. |
| Final focused run | 12 tests, 17.525s, OK. |

Commands:

```sh
env -u PLUGIN_DATA -u CLAUDE_PLUGIN_DATA -u PLUGIN_ROOT -u CLAUDE_PLUGIN_ROOT \
  HOME=/home/sean/.hermes/cache/scratch/d2a3-test-home \
  USERPROFILE=/home/sean/.hermes/cache/scratch/d2a3-test-home \
  PYTHONDONTWRITEBYTECODE=1 UV_OFFLINE=1 UV_CACHE_DIR=/home/sean/.cache/uv \
  TMPDIR=/home/sean/.hermes/cache/scratch \
  rtk uv run --no-sync python -m unittest discover -s tests/session-learning \
  -p 'test_user_store_historical_patches.py'
# Full standard suite: same environment and runner, with -p 'test_*.py'.
```

New tests cover real local confirmations for all three review reasons; optional absent historical revision; real mixed JSON/confirmation local/project records; mapped project/private hold; independently referenced existing evidence outside all accepted-draft result sets; local hold/remap/split; later compatible lesson changes/removal; reference raw-byte drift, missing/wrong-role/wrong-authority/wrong-signal evidence and symlinks; root/directory replacement; receipt partition/fingerprint/result/operation and draft filename/authority controls; typed malformed patches/provenance, unsupported wrapper/options/protocol states; plan-3 refusal; and importer initial/locked/transaction/retry source guards.

Negative handoff mutations update only synthetic fixture receipt fingerprints to stay internally matching, so a stale fingerprint cannot mask missing structural or patch validation. Actual plan/validate CLI and API tests compare full fixture file bytes and directory inventories, assert no destination/readiness creation for read-only operations, and keep generated plans explicitly unauthorized by default. Existing creation/project/import/journal controls pass in the full suite; their only fixture/assertion changes are new version expectations and the new explicit project review field.

These timings are execution evidence only, not benchmarks or comparisons with earlier accepted/frozen measurements.

## Owned files and remaining work

- `plugins/mullans-productivity/skills/session-learning/scripts/session_learning_user_store_migrate.py`
- `tests/session-learning/test_user_store_historical_patches.py` (new)
- `tests/session-learning/test_user_store_historical_links.py` (version assertions only)
- `tests/session-learning/test_user_store_migration.py` (version assertion only)
- `tests/session-learning/test_user_store_project_origins.py` (version assertions and explicit reference outcome field only)
- `plugins/mullans-productivity/skills/session-learning/references/authority-routing.md`
- This new report.

No core, extensions, hook, normal acceptance writer or import-backend changes. No ledger/plan edits, commits, staging, push, installation, real migration, readiness, publication or deletion. The pre-existing `AGENTS.md` edit and parent-owned ledger edits were not touched. Accepted D2a/D2a2 reports and baseline/frozen benchmark artifacts were not modified. No approval-denied command or alternate historical-source extraction was retried; all new test commands executed successfully apart from the explicitly recorded fixture/RED failures.

## Independent acceptance

The parent independently executed the full isolated standard suite: **600 tests passed in 151.472s**, exit 0, with clean whitespace verification. Subsequent independent SPEC review inspected the implementation, fixtures and existing provenance/backend contracts and independently executed **12 focused tests in 17.513s**, exit 0. Independent QUALITY review followed SPEC and found no confirmed security concerns, logic errors or regression defects. QUALITY relied on the separately attributed parent/SPEC execution evidence and its own static review; it did not claim an additional test run. Both reviewers' report-cleanup suggestions are incorporated here. Runtime code did not change after either review.

This accepts only the read-only completed legacy confirmation subset. Other historical patch protocols, current prepared envelopes, interrupted acceptance handling, the coordinator, resume/rollback/readiness-last integration, final performance acceptance and release remain pending. No live-cutover work is included. Parent-owned ledger/commit handling records this boundary separately.
