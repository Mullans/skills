# U01-d1 — read-only legacy inventory and reviewed plans

## Scope and outcome

Implemented against `04799bee95ec8adcbf257e813a0250e5df90b709`. This is **D1 only**, not nonempty-store activation or release approval. The separate installed runtime helper has real `plan` and `validate` commands and Python APIs. No apply/resume/rollback, initialization, recovery, receipt publication, source cleanup or readiness writer is implemented or advertised. Independent specification and quality gates passed; parent runtime/D1 regression verification passed as scoped below. The combined benchmark/final integration gates remain pending. No acceptance performance measurements were collected.

Task-owned paths:

- `plugins/mullans-productivity/skills/session-learning/scripts/session_learning_user_store_migrate.py` (new)
- `tests/session-learning/test_user_store_migration.py` (new)
- `plugins/mullans-productivity/skills/session-learning/references/authority-routing.md` (small current operational guide)
- this maintainer report (not installed in the skill)

The engine, extensions, history and old schema-only migrator remain byte-for-byte unchanged against HEAD (`git diff --exit-code` verified). No engine validation interface was changed. The existing runtime inventory test requires selected resources rather than enforcing an exact script allowlist, so no packaging test edit was needed. Parent-owned `AGENTS.md`, plan/ledger and accepted reports were not edited. No commit, installation, real-store initialization/migration, network or dependency operation occurred.

## Versioned JSON contract for D2

`build_plan(*, home_dir, project_roots=None)` requires an explicit home. It reads only `<home>/.agents/learning/projects`, the shared destination and explicitly named project destinations. It never derives an original checkout from a partition hash. It returns precisely these top-level fields:

| Field | Contract |
| --- | --- |
| `plan_schema_version` | integer 1; booleans/other versions rejected |
| `home` | explicit absolute private home, checked again during validation |
| `project_roots` | explicit unique opaque name → absolute project root; `user` is reserved |
| `source_inventory` | full sorted legacy-project tree entries, including empty directories, malformed/unknown/non-JSON files, unreadable entries, symlinks and nonregular entries; regular files carry raw-byte SHA-256 |
| `source_revision` | canonical JSON SHA-256 of that full inventory |
| `destinations` | `user` plus named project roots, canonical store paths, full destination inventories/revisions, review-context surfaces and their digest, blockers |
| `records` | complete valid canonical source records, with raw source hashes, normalized in-memory payloads, partition-qualified graph edges and mutable review slots |
| `receipts` | original parsed receipts plus raw-byte hash/path and partition-qualified identity, with mutable historical-outcome review slots |
| `receipt_collisions` | all repeated operation IDs across source partitions and existing destinations, retaining matching or differing original fingerprints |
| `blockers` | deterministic non-prose diagnostic codes/messages; unknown/invalid/unreadable layouts and pending operations cannot be waived by deleting this list |
| `completion_namespace` | `session-learning-import-completion-v1`, separate from normal replay receipts; no completion receipt is written in D1 |

Each `records[]` entry has exactly `source`, `path`, `record`, `references`, `review`:

- `source`: opaque `partition`, canonical `type`, original `id`, raw-file `sha256`.
- `record`: current normalized canonical object; disk bytes are never normalized/replaced. Current lesson/evidence schemas remain 4/2; cases remain their existing schema 1, maintenance manifests remain 3. No schema bump or immutable-history schema was introduced.
- `references[]`: `{field, source: {partition, type, id}}`. Actual traced fields are lesson `provenance[].evidence_id`, `relationships.supersedes`, `relationships.related`, `conflict_targets`, `conflict_history`, and case `lesson_ids`. Recovery source/session/event fingerprints retain their existing self-contained validators; they are not mistaken for canonical record links.
- `review`: exactly `{disposition, reason, targets}`. Default is `UNREVIEWED`, empty reason, no targets. Reviewed dispositions are `general`, `project`, `hold`, `duplicate`, `defer`; every reviewed disposition requires a nonempty reason. Hold/defer cannot publish.
- Each target is exactly `{destination, id, payload, publish_approved}`: complete explicitly approved transformed/sanitized payload, mapped ID and known destination. `general` targets only `user`; `project` targets named projects. Every non-user publication also requires literal boolean `publish_approved: true`. Multiple explicitly approved named-project targets support reviewed splitting. Mixed user/project classification of one source is not inferred.

Source record bodies/graph edges/hash identities and all structural snapshot fields are regenerated and type-strictly compared, not trusted from edited JSON. Unknown canonical/nested graph fields block compatibility rather than hiding potential references. Approved payloads must satisfy the existing record validators and exact supported field shape. Usage history cannot change or be combined in an import plan. Recovery IDs must still derive from validated source fingerprints; ID-only remapping fails.

Whole reference closure is checked under the partition-qualified mapping, per destination. Every original edge needs exactly one mapped target in that destination, and approved payload edges must match that mapping. Resulting graphs include existing destination records; provenance signals, references, active equivalence keys, recovery source fingerprints, conflict/history and supersession lifecycle are validated. Same-ID targets never overwrite: even identical payloads need an explicit `duplicate` disposition selecting an exact retained approved payload. Duplicate validation also compares normalized originals before approved-payload substitution: source-to-source against the retained source, source-to-existing-destination against that retained normalized record. Any difference (including authority or other transformed fields) conservatively requires explicit ID/graph remapping or hold/defer. There is no D1 semantic reconciliation schema/API. Cross-type ID collisions are rejected too.

Destination context snapshots include `AGENTS.md`, `CLAUDE.md`, and projection/enforcement surfaces already named by existing destination lessons. New unpinned nonstandard projection surfaces remain incomplete for separate explicit context review; they are not silently accepted. These are migration-plan v1 snapshots, **not replacements for the runtime review-guard v1 protocol**. D2 must still perform locked runtime guard/projection validation at publication time.

Each source receipt has exactly `identity`, `path`, `sha256`, `original`, `review`:

- Identity is `(partition, operation_id, manifest_fingerprint)`, never operation ID alone.
- `original` preserves the original receipt fields/fingerprint; the source raw bytes remain the authority for a future immutable provenance copy.
- `review` is `{reason, outcomes}`; default `outcomes: null` prevents completion. Every original resulting ID needs a reviewed outcome `{source, disposition, targets: [{destination, id}]}` matching that partition's reviewed record mapping, including held, remapped or split results. Receipt collisions require this explicit per-source reason/outcome review even when fingerprints match.
- D2 must preserve original raw receipts privately under their qualified identities, never copy them into the shared normal `receipts/` replay directory or modify fingerprints. Import completion belongs exclusively to the separate namespace. D1 tests reject another partition's outcome identity; resume/idempotence are not claimed.

`validate_plan(plan, *, home_dir)` returns `{plan_schema_version, complete, plan_sha256, errors, authorization, completion_namespace}`. Malformed plans or source/destination/context drift raise `ValueError`; unfinished review/unsafe graphs return `complete: false`. `authorization` is always `not-granted`. `plan_sha256` hashes canonical sorted compact ASCII JSON. CLI validation additionally returns `plan_file_sha256`, SHA-256 of the **exact input file bytes**. D2 authorization must be separate explicit user authorization naming that exact reviewed file digest, not a self-generated successful validation result.

## Conservative held boundaries

- Pending canonical journals are inventoried and block completion; no auto-recovery or deletion.
- Every legacy acceptance handoff, including unversioned/local-authority payloads, blocks completion. No old operation is redirected, replayed, regenerated or re-signed.
- Ordinary valid unaccepted staging is preserved; accepted drafts block for explicit historical-linkage maintenance. D1 does not claim to resolve accepted/interrupted handoff links merely because a receipt has been classified.
- Unknown/unreadable/invalid layouts, destination readiness markers and unsupported canonical fields remain blockers. Root/ancestor and inventory symlinks are refused/not traversed; regular-file reads use no-follow where the OS supports it.
- Stop concurrent old writers for eventual cutover. This read-only snapshot builder does not fence other processes or claim an atomic multi-directory snapshot.
- D2 still needs its reviewed-import adapter, pure complete prospective-store validation seam, durable migration completion journal, guarded idempotent apply/resume, rollback refusal tests and final readiness publication. No placeholder apply stub exists here.

## Actual verification

TDD first: initial new focused file ran **11 failures**, all explicitly reporting the missing runtime helper, before production code existed. Initial integration exposed the expected import-path/fixture delivery setup issues, fixed without touching the engine. Subsequent feature REDs demonstrated unknown canonical fields and invalid supersession status being accepted; cross-type collisions and malformed destination layout; unpinned projection context; missing exact-file digest; JSON bool/int equality; and existing destination authority mismatch. Each was followed by implementation and GREEN focused runs. Additional passing probes characterize existing schema validation rather than falsely claiming new REDs.

Initial isolated focused result: **25 tests passed**. Actual CLI subprocesses exercised private-output refusal, explicit private JSON planning, reviewed-plan readback/validation and exact file-digest verification. `--help` lists only `{plan,validate}`. No full suite was run while the peer benchmark tests were in flight; parent owns that gate.

### Independent SPEC correction — RED/GREEN

Five new regression methods were written and executed before the runtime fix. The isolated focused RED ran **30 tests in 1.781s**, reporting **10 failures and 7 errors** (including subtests). Both source/source and source/existing-destination substitutions incorrectly returned `complete: true`; approved lesson `version: 999.0.0` also returned complete. Nonempty list/string/bool `project_roots` triggered API `AttributeError` and actual CLI traceback/exit 1; falsy invalid containers were silently treated as empty, and invalid root values raised `TypeError` or accepted an empty path.

Minimal correction retains normalized originals separately from approved writes for duplicate comparisons, invokes the existing lesson upgrader's installed-major check without replacing/mutating the approved payload, and checks named-root mapping/value types before `.items()` or reinventory. No broad exception handler was added. Build API omission/`None` still means no named roots; the serialized plan must contain a mapping. API invalid types raise `ValueError`; actual raw CLI subprocesses return sanitized exit 2 without sentinel, fixture paths or tracebacks. Identical duplicate and existing-destination controls, explicit remapping, hold/defer, unchanged usage, source/destination/context snapshots, partition-qualified graph and historical receipt outcomes remain covered.

First post-fix GREEN: **30 tests passed in 1.727s**. The CLI negative matrix includes nonempty/empty arrays and strings, booleans, and mapping values that are arrays, objects, booleans, null or empty strings. All fixtures are synthetic scratch data; HOME and USERPROFILE were isolated before imports, plugin root/data variables cleared, bytecode disabled, UV offline with the explicit cache. Fresh independent specification re-review and the parent's stable combined gate are still pending. D2 apply/resume/rollback/readiness and accepted-draft/handoff/pending-journal maintenance remain unimplemented and blocking where applicable; this is D1-only acceptance evidence, not full-D approval.

Final focused rerun, including omitted/`None` build defaults and rejection of serialized null roots: **30 tests passed in 1.855s**. Raw isolated `--help` still exposes only `{plan,validate}`. `git diff --check` passed, engine/extensions have no HEAD diff, and the preexisting unstaged `AGENTS.md` diff remains unchanged. No full-suite execution or commit occurred.

### Independent QUALITY correction cycle 1 — RED/GREEN

Only the two reported quality findings and focused CLI timeouts were changed. The source inventory's `.` entry now accepts only `directory` or `absent`; regular files, symlinks and special entries receive `invalid source root layout`. Both reviewed `disposition` and target `destination` must be strings before set/dictionary membership, preserving the documented sanitized `ValueError` contract without adding an exception handler. Normalized-original duplicate comparison, installed-major compatibility checks, unchanged approved payloads and the project-root type guard remain intact.

Four regression methods were added before production changes, retaining all previous 30 tests. After correcting a test-only private-plan cleanup interaction, the actual isolated RED ran **34 tests in 4.283s**, with **4 failures and 8 errors** (including subtests): a regular-file source root had no blocker and actual raw CLI validation exited 0; API root-kind assertions required the new explicit blocker; arrays/objects in either membership field raised `TypeError`. Null/booleans already rejected correctly. The actual malformed-field CLI matrix already returned sanitized exit 2 before this fix because the existing CLI caught `TypeError`; **no CLI privacy leak is claimed**.

After the minimal production correction, the isolated focused GREEN ran **34 tests in 4.168s, OK**. API and actual raw CLI cover absent/empty-directory positive controls and regular-file/symlink/FIFO negative controls, byte and directory preservation, incomplete validation exit 2, and `authorization: not-granted`. Field-type matrices cover empty/nonempty arrays and objects, null and both booleans; API messages are exact sanitized `ValueError` strings and CLI diagnostics exclude fixture paths, sentinels and tracebacks. Every subprocess call in this new migration test file now has explicit `timeout=15`; no global test refactor was made. HOME/USERPROFILE were isolated before imports, TMPDIR pointed to that scratch isolation, plugin root/data variables were cleared, bytecode was disabled and UV was offline with `/home/sean/.cache/uv`.

`git diff --check` passed; engine/extensions/history have no HEAD diff, and the preexisting unstaged `AGENTS.md` diff is unchanged. This cycle edited only the migration helper, its test file and this report. No full suite was run here; parent owns the post-fix quality re-review and stable combined gate. The preceding SPEC review passed per delegation context. D1 remains plan/validate only: D2 apply/resume/rollback/readiness and accepted-draft/handoff/journal maintenance are still pending, and a plan SHA grants no authority. No real stores, install, network, dependency operation or commit was touched.

Isolation/reproduction from the repository root:

```sh
isolation=$(mktemp -d "$TMPDIR/u01-d1-check.XXXXXX")
env -u PLUGIN_DATA -u CLAUDE_PLUGIN_DATA -u PLUGIN_ROOT -u CLAUDE_PLUGIN_ROOT \
  HOME="$isolation" USERPROFILE="$isolation" TMPDIR="$isolation" PYTHONDONTWRITEBYTECODE=1 \
  UV_OFFLINE=1 UV_CACHE_DIR=/home/sean/.cache/uv \
  rtk uv run --no-project python -B -m unittest discover -s tests/session-learning -p test_user_store_migration.py -v
```

Fixture creation is under the isolated scratch temporary directory. The tests manually write synthetic legacy source bytes using the production normalization helper for current schema payloads; explicit root/home arguments are supplied for production draft seeding. Fixtures cover absent canonical stores, general/project/hold/defer, privacy/nonpublication, graph closure and remapping, identical/different/source/destination/cross-type ID collisions, equivalence reconciliation, valid recovery-copy/invalid ID-only remap, matching/differing receipt fingerprints and destination receipt collisions, held/remapped/split receipt outcomes and wrong partition identity, ordinary/accepted drafts and legacy interrupted handoffs, pending journals, malformed/unreadable/unknown/symlink/bad-partition layouts, destination/context drift and strict schema/JSON types.

A separate scratch-only synthetic CLI probe seeded two original files, ran actual plan and validate subprocesses, removed only its own private reviewed-plan fixture, and compared the aggregate `(relative file name, raw-file SHA-256)` list before/after:

```json
{"authorization":"not-granted","cli_plan_exit":0,"cli_validate_exit":0,"complete":true,"preserved":true,"ready_or_destination_created":false,"record_count":2,"source_file_count":2,"source_inventory_sha256_before":"3c0f0222c5c76f1e7cfbee90d30a79306356547f3350f0eae9ce0c5483e78b56","source_inventory_sha256_after":"3c0f0222c5c76f1e7cfbee90d30a79306356547f3350f0eae9ce0c5483e78b56"}
```

The same preservation assertions run in the committed focused tests; no private record prose or real-home paths are retained here. Scratch probe source digest: `de8ec51ce0f6aa6f000cc3eaf7870c8b9a80c4c5028d5e4dad24769612bd7623`.

Verified task source hashes:

| Path (relative to repository) | SHA-256 |
| --- | --- |
| `plugins/mullans-productivity/skills/session-learning/scripts/session_learning_user_store_migrate.py` | `7d3a249a90fb4fe01ea6ac01c6af1970b48cf319237a9d48b00c07a7a3ba8459` |
| `tests/session-learning/test_user_store_migration.py` | `d054eaf11f96cf831654d788ebaf9ab7e6c57387651f9ce5a7d16eb9f78b4b91` |
| `plugins/mullans-productivity/skills/session-learning/references/authority-routing.md` | `6706bedd3cb9080c5cfe811cd29f836a4791381fab7d24a77f74b2ee8b12c23f` |

## Acceptance checklist

D1 read-only slice accepted on December 2, 2026 after sequential independent SPEC and QUALITY approval. Quality re-review returned `passed: true` with empty security, logic and suggestion lists and independently reran all 34 focused tests. Parent separately ran the 34 focused tests in 4.180s, then all session-learning tests except the independent benchmark companion currently under active repair: **491 passed in 77.488s**. This includes the existing runtime, CLI, lifecycle, packaging, retrieval and D1 contracts. It is explicitly not a claim that the still-changing benchmark companion passed the post-fix combined suite; the earlier 505-test combined run preceded these quality fixes. D2 and final combined validation remain required before overall U01 acceptance. No live store, installation, remote action or migration authorization follows from this slice acceptance.

- [x] Separate useful plan/validate-only runtime helper; no engine or schema-only migrator edits.
- [x] Full legacy inventory and raw hashes, conservative default review, explicit private output and named project approval.
- [x] Partition-qualified graph closure, collisions, recovery invariants, immutable receipt provenance/outcomes.
- [x] Unknown/pending/accepted operational states held without recovery or mutation.
- [x] Focused TDD, actual isolated CLI readback, unchanged-source hashes and minimal current operations guide.
- [x] Sequential independent spec/quality and parent scoped runtime/D1 regression gate.
- [ ] Stable combined suite including the independent benchmark companion after its repair/review.
- [ ] D2 application/journal/resume/rollback/readiness implementation and its failure-injection validation.
- [ ] Native Windows/macOS no-follow/locking behavior (not exercised; D1 itself takes no writer locks).
