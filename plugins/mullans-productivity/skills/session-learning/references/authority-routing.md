# Authority and Delivery Routing

Read before selecting/changing authority, equivalence, or delivery. Use [patch-authoring.md](patch-authoring.md) for a complete new-lesson payload.

## Choose one authority

| Authority | Use for | Store |
| --- | --- | --- |
| `project` | Repository facts, conventions, guardrails, workflows | `<project>/.session-learning` |
| `local` | General personal preferences or machine-specific guidance applicable across projects | Shared private user store at `~/.agents/learning/user` |

Keep evidence, provenance, relationships, conflicts, and cases in the same authority. Repository-specific guidance belongs in `project`; do not promote a project fact to shared personal guidance merely because its evidence originated there. Local records are private and must not be projected into project instructions or committed. Use logical `.session-learning/...` paths in both authorities; the helper resolves the physical store. Drafts, consent, acceptance handoffs, and fallback activity remain project-keyed at `~/.agents/learning/projects/<project-key>/staging/`; they are never a third canonical authority.

## Explicit local readiness

Before first local canonical use, review the existing home layout. Run the bundled helper from a user-controlled terminal with permission to create the shared directory:

```sh
python <skill-root>/scripts/session_learning.py init-user-store --root <project>
```

The read-only `user_store_ready(home_dir=...)` API checks the exact bounded `ready.json` marker (schema 1, layout `shared-user-v1`, state `ready`) and canonical directory positions; it never initializes or scans legacy partitions. Explicit local/both audit, validation, search, reflection, canonical reads, and maintenance refuse unready state with `init-user-store` guidance. Project-only commands work without local initialization. Hooks skip unready local state, continue available project guidance, and never initialize, migrate, rebuild, or recover canonical stores.

Initialization is empty-only: known ordinary unaccepted staging is preserved, but any legacy canonical records, receipts, journals, acceptance state, unknown layout, or malformed destination requires reviewed migration/recovery, not copying or cleanup. A complete interrupted empty `.ready.pending.json` can be published only with `init-user-store --recover-empty-initialization` after the same full preflight; partial/malformed pending state is held unchanged. Publication occurs last under the stable user-directory writer lock; repeated ready initialization is idempotent without rescanning old partitions. Stop old writers before cutover: mixed old/new binaries are unsupported, and readiness does not fence an old binary or migrate its receipts/operation IDs.

## Verify installed learning

1. Install the productivity plugin through the host and start a fresh session. In Codex's hook review, verify that the installed plugin's `SessionStart`, `UserPromptSubmit`, `PreToolUse`, and `SessionEnd` hooks are enabled and trusted. Review them again after an update if the host marks their content modified.
2. From the agent session that will write lessons, run `retrospective-context --root <project> <topic>`. If it reports `init-user-store` guidance, follow the empty-store preparation above. If `can_author` is false and the issue says the initialized store lacks write access, have the user grant write access to the absolute `~/.agents/learning/user` directory alone and start a fresh session with that permission. The check is read-only and can report a visible denial. An allowed result does not guarantee that a later transaction will succeed.
3. For a Codex named permission profile, merge the exact store path into the filesystem table of the profile the session already uses. Expand `~` to the user's real home. For example, with a profile named `learning`:

   ```toml
   [permissions.learning.filesystem]
   "/home/alex/.agents/learning/user" = "write"
   ```

   Keep the profile's existing project rules and keep the rest of `.agents` protected. On other hosts, use the equivalent scoped permission. If the host cannot grant access to the store, shared authoring remains unavailable there. Read-only audit and recall remain available when the host permits reads.
4. Rerun the preflight for a topic you want to capture, then explicitly ask the skill to record one verified general lesson. Check `audit --root <project> --authority local --json`. In a fresh session in another project, send a task that matches the lesson's trigger and verify the recalled guidance before the relevant action.

Ready local audit is self-contained: it does not need origin projects or raw history to validate retained evidence. Historical reinterpretation separately trusts a unique current raw session, endpoint identities, its metadata cwd, and fresh causal validation (Option A); it does not authenticate immutable historical bytes. A local guard hashes shared canonical bytes separately from the invoking project review context. Shared storage does not authorize private-to-project projections or unrelated evidence import.

Canonical and derived paths:

- `.session-learning/lessons/<lesson-id>.json`
- `.session-learning/evidence/<evidence-id>.json`
- `.session-learning/cases/<case-id>.json`
- `.session-learning/index.md`
- `.session-learning/retrieval.json`

## Read-only legacy classification plans

For nonempty legacy installations, the separate helper currently supports **plan and validate only**:

```sh
python <skill-root>/scripts/session_learning_user_store_migrate.py --home <private-home> plan --private-json
python <skill-root>/scripts/session_learning_user_store_migrate.py --home <private-home> --project reviewed-name=<project-root> plan --private-json
python <skill-root>/scripts/session_learning_user_store_migrate.py --home <private-home> --source-project <legacy-partition>=<existing-source-checkout> plan --private-json
python <skill-root>/scripts/session_learning_user_store_migrate.py --home <private-home> validate <private-reviewed-plan.json>
```

Plan stdout contains private records; capture it only in a user-selected private location, never in a repository, shared report, or project canonical store. Nothing is written automatically. All classifications default to `UNREVIEWED`; legacy `local` does not establish that guidance is general. Review each disposition, reason, full target payload and partition-qualified graph mapping. Project publication needs a named root and explicit per-target `publish_approved: true`; sanitize private content before approving it. Hold/defer preserves source records without publication. Duplicate targets require both identical normalized original content and explicitly retained identical approved payloads; substituting the retained payload cannot conceal differing source content. Against an existing destination, the normalized source must itself equal the retained destination record. Differing content needs explicit ID/graph remapping or hold/defer; D1 provides no semantic reconciliation API. ID/equivalence collisions never authorize overwrites or usage-count addition. Approved lessons must remain compatible with the installed skill major; validation does not upgrade or rewrite the approved payload.

Plans use `plan_schema_version: 6`; versions 1–5 must be regenerated and reviewed, not upgraded in place. Legacy local `historical_links` use `link_schema_version: 2`. A compatible legacy accepted **local** draft can be linked read-only to its original partition-qualified receipt (partition, operation ID, manifest fingerprint), surviving source IDs and, when present, a strictly recognized completed old creation/confirmation handoff. Every link starts `UNREVIEWED`. Explicit local link `held`, `mapped` or `split` review must reproduce the exact reviewed receipt outcomes; each outcome names the raw-bound source and its reviewed target IDs. This is private provenance/control metadata, not another canonical retrieval authority, current acceptance, historical-byte authentication, or permission to replay an old operation. Existing destination normal receipts cannot substitute for source receipts or import completion.

`--source-project PARTITION=ROOT` (repeatable; API `source_project_roots={partition: root}`) declares private **source** associations, separately from `--project NAME=ROOT` publication destinations. The source root must already exist, have no symlink ancestors, and match the actual legacy/current `project_key` algorithm for that exact partition. Roots are never inferred from destinations or reverse-looked-up from hashes. A relocated or unknown checkout cannot be declared as a verified origin; supported completed legacy project metadata can omit its source mapping and explicitly review a private hold instead. Pending project metadata has no such shortcut. Validation uses only mappings pinned in the plan and refuses mapping flags on `validate`.

Accepted project metadata uses `link_schema_version: 3`, never a local mapped-import link. `association: retained-project-v1` binds the declared checkout/directory identities, its actual project-domain receipt raw SHA, and uniquely resolved surviving result-file raw SHAs. Project canonical records remain in place: they are not incoming local `records` or general user guidance. A present completed creation/confirmation handoff must match the draft, operation recipe, exact IDs and receipt fingerprint; absent handoff means no manifest/operation-recipe attestation. Current surviving payload bytes are pinned separately, not asserted historically accepted. Read-only origin checks open every path component without following symlinks, cap each referenced file at 1 MiB, and pin only referenced directory identities/files, not the whole checkout or unrelated additions.

Without a source mapping the project link is `association: unverified-private-project-v1`, with null origin/receipt bindings and explicit empty `result_sources` and `reference_sources`. It remains incomplete unless that **specific link** receives `held-private` review with a nonblank reason; it does not verify receipt/history/current project state. A retained association requires `retained-project` review instead. Both reviews require exact `outcomes: {association: <link association>, result_sources: <link result_sources>, reference_sources: <link reference_sources>, publication: "none"}`. Only review fields are editable. Source declarations and either association review never grant publication, general classification, runtime retrieval authority or current acceptance. Malformed source layouts, unknown handoff protocols and symlinks remain blockers, not hold-waivable omissions.

Completed legacy handoffs have exactly `{manifest, draft_id, draft_sha256, authority, reason}`. The manifest must be schema 3, `origin: current_session`, with the matching deterministic `accept.<first24sha256(draft_id + draft_sha256)>` operation ID and an optional historical bare 64-lowercase-hex store revision. It may contain compatible canonical JSON creations and/or `lessons/<ID>.json` `lesson_patch` changes. A supported patch has exactly `{expected_sha256, intent, operations}`: the hash is 64 lowercase hex, `intent` is `confirm`, and there is exactly one `{op: "append_provenance", value: {evidence_id, signal}}` operation. The evidence ID must be a valid canonical ID and the signal supported. Full wrapper/filename/recipe/authority/result-ID-set/receipt-fingerprint checks still apply. No duplicate paths or cross-type IDs, traversal, projections, deletions, usage/equivalence updates, other intents, or evidence patches are admitted. Review reasons `useful_new`, `useful_refinement` and `confirmation` never determine patch intent.

The creation-only tag remains `legacy-completed-acceptance-v1`; any supported confirmation change selects the disjoint `legacy-completed-confirmation-v1` tag, including mixed creation/confirmation manifests. Both outer link types now contain immutable `reference_sources`. This list binds the current typed evidence endpoints referenced by confirmations even when they are **not** receipt results; it is empty for creation-only handoffs. Local entries are `{partition, type: "evidence", id, sha256}` from the full legacy inventory. Mapped project entries additionally carry their logical `.session-learning/evidence/<ID>.json` `path`, use descriptor-relative nofollow reads, and share the receipt/result root and store-parent device/inode pins. References must resolve to compatible evidence in the same current authority, with the declared signal. They never expand `result_sources` or receipt `resulting_ids`; an evidence creation that really is also a result appears in both roles. Unmapped project holds recognize the recipe structurally but read no source checkout and leave all reference bindings empty. A supplied bad source mapping cannot fall back to that hold.

These are historical associations, not patch execution: the importer never applies/replays the patch, reconstructs its old preimage, checks the historical hash against today's lesson, manufactures a fresh guard, or authenticates an old postimage. A later compatible lesson may legitimately change or remove old provenance; its historical confirmation still independently requires the referenced current evidence. Historical revision/hash fields are retained as data, not freshness authority. All new pins are regenerated by normal source validation initially, under the importer lock, during transaction validation, and on exact retries. Unproven pending/unfinalized legacy/current handoffs, unknown or malformed protocols, and source/destination journals remain blocking; the narrowly proven committed-unfinalized state has the separate schema-5 protocol below. Completed current wrappers have the separate retained-only protocol below. Recognition does not grant readiness, publication, generalization, or current acceptance.

Project publication destinations narrowly recognize the existing `.session-learning/config.json` (shared settings) and `config.local.json` (individual overrides) as preserved metadata. Only supported schema-1 objects and known configuration fields/types are admitted, with a 64 KiB cap; malformed/unknown metadata, symlinks and nonregular entries remain blockers. Neither filename is admitted in the canonical user store. Their raw file SHA-256 values remain in the complete destination inventory through initial review, under-lock validation, transaction commit validation and exact retry; the importer never rewrites configuration, evaluates enrollment as publication approval, or waives unapproved configuration edits with a fresh retry token. A declared source checkout can also be a separately approved publication destination for new IDs without deleting its ordinary configuration.

Validation rechecks full legacy source inventory, bounded referenced origin bindings, and destination/context snapshots. Exit 0 means structurally complete, **not human approval or migration authorization**; incomplete/invalid plans exit 2. The summary reports a canonical JSON `plan_sha256` and exact input-byte `plan_file_sha256`; any migration authorization must name the exact reviewed file digest separately. Pending journals, unsupported or unresolved handoffs, unknown layouts and unsupported new projection surfaces remain blocked for separate reviewed maintenance. Only the narrowly recognized completed legacy/current confirmation patch described here is supported; all other patch protocols remain blocked. Source draft, handoff, canonical and receipt bytes are never changed or re-signed; old guards are never converted to current guards. Original partition-qualified receipts remain private immutable provenance, never normal replay receipts. The CLI has no apply/resume/rollback command or readiness publication; the separate private single-domain Python import backend is not a multidomain coordinator or a released migration workflow.

## Completed current retained associations

Plan 5 adds disjoint `link_schema_version: 4` associations. Both local and project current wrappers require an explicit verified `source_project_roots[partition]` / `--source-project PARTITION=ROOT`; missing mappings are blockers, not private holds. The wrapper project key must match both the actual checkout and inventoried staging partition. This maintenance-only requirement does not change root-independent ready local audit/retrieval, legacy project unknown-origin holds, or absent-handoff semantics.

The current prepared schema remains **1**, with exactly eight fields: `{prepared_schema_version, project_key, canonical_binding, manifest, draft_id, draft_sha256, authority, reason}`. The binding is SHA-256 of canonical JSON `{authority, canonical: <normalized absolute actual store>}`. Local completion requires the existing valid ready user store, not a legacy partition; project completion binds the existing checkout store. Matching accepted metadata, handoff path, draft ID/hash operation recipe, manifest roles/path IDs, result set and domain-qualified normal receipt/fingerprint are mandatory. No accepted-body hash is substituted for the earlier draft hash.

Current handoff tags are `current-completed-creation-v1` and `current-completed-confirmation-v1`, never the legacy tags. The closed creation/confirmation recipe is the same narrow subset described above, except its optional `expected_store_revision` must be an exact guard-1 object `{version, canonical_sha256, context_sha256, context_id}`. Its context ID must hash the verified normalized source checkout; null, bare hashes, extra fields and unknown versions are refused. Its old canonical/context revisions are not compared with today's revisions. This recognizes completed historical association, not replay or freshness authority.

The exact current link fields are `{link_schema_version, association, canonical_domain, canonical_directories, origin, staging_binding, draft, handoff, receipt_identity, receipt_binding, result_sources, reference_sources, review}`:

- `association` is `retained-user-v1` or `retained-project-v1`.
- `canonical_domain` is `{authority, store, canonical_binding}`, using the absolute actual store; `canonical_directories` is a list of `{path, device, inode}` identities relative to that store (including `.`).
- `origin` is `{partition, root, directory_identities}`; `staging_binding` is `{root, directory_identities}`. Each identity uses the same `{path, device, inode}` shape. These bind the verified checkout, actual private staging root and referenced canonical parent directories without pinning unrelated checkout contents or directory timestamps.
- `draft` is `{partition, id, path, sha256, original}`; `handoff` is `{path, sha256, protocol, original}`. Their paths remain relative to the private projects inventory. All referenced bytes are read descriptor-relative, nofollow, bounded to 1 MiB, with mixed-snapshot directory checks and final rereads.
- `receipt_identity` is `{canonical_domain, operation_id, manifest_fingerprint}`, **not** a legacy partition receipt identity; `receipt_binding` is `{path, sha256}`, relative to the actual canonical store. The original normal receipt remains immutable, not an import marker or a new acceptance.
- Each result/reference endpoint is `{canonical_domain, type, id, path, sha256}` with a store-relative path. References resolve typed evidence and matching signals in that same domain, including independent evidence absent from receipt results. A mixed evidence creation appears in both roles. No reference-only IDs are added to receipt results.
- `review` initially is `{disposition: "UNREVIEWED", reason: "", outcomes: null}`. Only the corresponding `retained-user` or `retained-project` disposition is permitted after review, with nonblank reason and exact `outcomes: {association, result_sources, reference_sources, publication: "none"}` copied from this link. Hold, remap, split and import classifications are not alternatives for these already-canonical endpoints.

Later compatible endpoint edits are allowed when a new plan pins their current bytes; no old preimage/postimage is fabricated. Validation regenerates every link, including reference-only pins, initially, under ownership, at commit and on exact retry. A fresh destination retry token cannot waive source drift. Separately approved different-ID legacy additions into the same canonical destination do not change the retained associations; existing exact owned-transaction output checks remain unchanged. Unproven pending drafts/wrappers, missing/wrong receipts and pending journals remain blockers; proven committed receipts with unchanged pending input use the separate schema-5 protocol below. Nothing here initializes readiness, re-signs metadata, finalizes or recovers acceptance, imports already-canonical records, grants publication, or adds a coordinator/runtime history source.

## Committed-but-unfinalized associations (plan 6)

Plan 6 reserves disjoint link schema **5**, preserving completed link schemas 2/3/4 and their tags. Versions 1–5 of plans must be regenerated and reviewed. A schema-5 link adds `acceptance_state: "committed-unfinalized"`, `input_revision: {protocol: "producer-json-record-v1", sha256: <64 lowercase hex>}`, and a closed `family` discriminator to the applicable existing link shape:

- `legacy-local-incoming-v1`: the schema-2 fields, with `association: "incoming-private-v1"`, `canonical_domain: {authority: "local", store: <absolute private partition>, canonical_binding: null}`, `canonical_directories` and `staging_binding` using the exact schema-4 pin shapes above. Endpoints remain incoming partition-qualified records; explicit held/mapped/split review reproduces qualified receipt outcomes.
- `legacy-project-retained-v1`: the mapped schema-3 fields plus `canonical_domain: {authority: "project", store: <verified root>/.session-learning, canonical_binding: null}`, `canonical_directories` and `staging_binding` using the exact schema-4 pin shapes above. Unknown-root pending drafts cannot use completed unknown-origin holds. Review is retained-project only, publication none.
- `current-retained-v1`: the schema-4 fields unchanged. Both authorities require verified source mappings and retained-only review, never incoming migration/copy/hold/remap/split.

The four closed handoff tags are `legacy-unfinalized-creation-v1`, `legacy-unfinalized-confirmation-v1`, `current-unfinalized-creation-v1`, and `current-unfinalized-confirmation-v1`. The original draft must still be validated pending input, with null accepted metadata and null review reason. Its **unaltered parsed object, preserving insertion order**, must hash to the prepared producer revision using the public producer canonical-record hash (indented JSON, insertion order, default ASCII escaping, trailing newline). Raw SHA pins separately invalidate stale plans, including whitespace-only changes; fresh whitespace-only inventories may retain producer identity. Key-order, metadata, or content edits change that identity. No accepted preimage is reconstructed or synthetic accepted record created.

A qualifying exact five-field legacy or eight-field current wrapper, closed creation/confirmation recipe, deterministic operation, exact result set, and actual-domain normal receipt/fingerprint are all mandatory. Pending without a handoff remains ordinary pending; a handoff without receipt, edited input, deferred/dismissed draft, unknown protocol or journal remains blocked. Source journal checks also cover retained schema-5 stores outside destinations; the backend's exact owned-destination-transaction exception is unchanged. No source finalization, acceptance replay, source rewrite, readiness, import marker, or coordinator bookkeeping is performed by plan/validate.

The observed wrapper reason must be one of the three supported acceptance reasons and is pinned. It is **outside** the normal receipt manifest fingerprint and operation recipe. Pending review_reason is legitimately null; do not compare it with the wrapper or claim receipt authentication of the original author's reason. A fresh different allowed observed reason may be explicitly reviewed under the existing current-metadata trust boundary; changing an already reviewed wrapper invalidates its plan. This is not tamper-evident history.

## Choose delivery

| Mode | Purpose |
| --- | --- |
| `dynamic` | Default for scoped guidance retrieved as needed |
| `static` | Broad, safety-critical, always-visible instructions |
| `workflow` | Exact recurring verified repository-local skill; requires lesson kind `workflow` |
| `automation` | Existing enforcement target verified through decision policy |
| `none` | Inactive/evidence-only guidance |

Local lessons support only `dynamic` or `none`; local dynamic delivery has no instruction path. Candidates, conflicts, superseded and retired lessons require `none`, with every optional delivery field null.

Choose a non-workflow kind for dynamically retrieved rules. Active `workflow`-kind lessons require `workflow` delivery as a repository skill projection.

For project dynamic delivery, use an instruction-index pointer such as `AGENTS.md`. Static/workflow projections require a matching host and its native instruction/skill path; the engine manages their `session-learning:<lesson-id>` blocks. Claude may share `AGENTS.md` only through an applicable, verifiable `@AGENTS.md` import. Planned enforcement is a recommendation, not an automation target.

## Equivalence and retrieval

Leave `equivalence_key` null unless two lessons express substitutable guidance. A non-null lowercase stable key is unique among active lessons in one authority. When both authorities have applicable guidance with the same key, project guidance suppresses local guidance. Null keys do not suppress anything.

Routine search/index views omit retired and superseded lessons. Use `search --include-history` for explicit historical review; `--all` alone does not include them. Hooks retrieve active guidance without transcripts or canonical writes. Diagnose unavailable retrieval through `configure` and `audit` as described in [configuration-and-activity.md](configuration-and-activity.md).
