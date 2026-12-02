# Session Learning Architecture Decisions

This maintainer document stays outside the distributable skill.

## Two canonical authorities

Project records live at `<project>/.session-learning`. General personal canonical records live at the stable private `~/.agents/learning/user` destination, gated by an exact bounded schema-1 `ready.json` marker. Explicit empty-only `init-user-store` publishes readiness last under that directory's OS lock after all legacy partitions pass preflight; it is not a migration. Ready repeats do not scan legacy state. Stop old writers first; mixed old/new binaries are unsupported and old writers are not fenced. Unready local/both explicit reads and maintenance fail closed; hooks remain nonblocking and retrieve available project guidance without local initialization or content exposure.

Project-private configuration ownership, drafts, acceptance handoffs, and fallback activity remain at `~/.agents/learning/projects/<sha256(normalized-project-root)[:16]>/staging`. Git directory/file boundaries and operational ownership stop outer configuration inheritance; global user storage never identifies a project. Local canonical locks, journals, and receipts are shared across invoking projects; local review-context guards remain project-bound. Local records never project into repository instructions. Evidence, provenance, relations, cases, and conflicts cannot cross authorities. Self-contained local audit requires neither original project nor raw history; reinterpretation uses the unique current raw session metadata cwd and endpoint identities plus fresh causal validation, trusting current raw metadata/content rather than claiming immutable historical authentication (Option A).

Existing workspace `.agents` and `.codex` directories are recursively protected by default Codex policy. They hold configuration, not mutable project state. Version 0.7.0 reads and writes only `.session-learning`; users move the earlier learning directory and update its instruction pointer from their normal terminal. File contents and record schemas remain unchanged by the move. There is no fallback, cutover marker, or automatic location migrator. Local authority retains its separate home path and independently requires permission outside ordinary workspace roots. See the [documentation audit](../skills-platform-audit-20261003.md).

Each authority derives a human `index.md` and bounded `retrieval.json`. Hooks normally read those two catalogs and bounded applicable instruction surfaces; a missing or unreadable catalog permits a bounded read-only canonical-lesson fallback. Project guidance deterministically wins ties, while a local lesson is suppressed only by an applicable project lesson with the same explicit non-null equivalence key.

## Explicit canonical authoring, conditional staging

The explicitly invoked retrospective owns fresh-session canonical learning. Explicit reflection owns semantic maintenance of existing canonical guidance. A separately gated drafter may stage compact sanitized observations locally during work; staging is never canonical knowledge. Advisory hooks inspect the current hook payload and derived catalogs, inject relevant active guidance and a consent-gated drafting pointer, and never inspect transcripts or mutate canonical lessons.

This remains a hook architecture rather than an MCP: lifecycle-triggered context injection is the needed behavior, while callable tools alone would not self-trigger retrieval.

## Scanner/analyzer separation

Host scanners own transcript discovery and schema adaptation. The host-neutral analyzer consumes compact normalized events in memory and emits hypotheses plus diagnostics. Neither writes canonical state.

The initial adapter supports bounded Codex JSONL histories. Claude scanning is deferred until its record variants and project-matching behavior have a dedicated fixture corpus. A normalized session `cwd` matches only the requested root or its descendants, preventing parent/monorepo leakage.

Malformed or consequential unknown records are causal barriers. User-authored items are opaque boundaries. The analyzer requires a decisive failure/repair/verification slice, causal correspondence, an observed behavior delta, no stronger intervening explanation, and the normal lesson promotion gates.

## Normalization-first privacy

Transcript values are normalized, allowlisted, bounded, and redacted before correlation or fingerprinting. Raw transcript text, normalized streams, commands, outputs, cursors, and failure-category hints are never persisted. Accepted recovery evidence retains only compact contrast, causal event IDs, behavior delta, fingerprints, and analyzer provenance.

Source identity is independent of interpretation: it hashes host, session, failure endpoint, and verification endpoint. Content identity hashes sanitized contrast, every causal role, and behavior delta. Analyzer version is separate provenance. This permits exact no-ops and explicit reinterpretation without creating duplicate evidence.

## Typed transactional mutation

The current schemas are lesson v4, evidence v2, and manifest v3 (v2 remains supported without new fields). Lesson v4 separates structural `schema_version` from the `version` of the skill that last wrote the lesson. Existing lessons cannot be regenerated wholesale; ordinary changes are typed, intent-limited, hash-guarded patches. Existing recovery evidence can change only through an atomic interpretation patch whose references are revalidated against a bounded source-session rescan. Reflection cannot author new evidence or trigger those rescans.

Migration eligibility follows supported older lesson schemas, independently of writing-release age. A current-schema lesson is unchanged by the explicit migrator after a patch, minor, or prerelease-to-final skill update. Validation still rejects malformed writing versions and cross-major records; registered schema upgrades remain transactional.

Manifest v3 checks a reviewed authority revision under its writer lock. Revisions cover canonical lessons, evidence, cases, and applicable instruction/projection surfaces. Pagination checks the original revisions before and after each read. Maintenance consolidation requires source provenance and exceptions in the active replacement and preserves historical source usage; conflict inheritance remains transactional. An empty guarded manifest counts a no-op review without changing canonical bytes.

Draft acceptance prepares a local operation, applies canonical changes and a minimal receipt atomically, then confirms the receipt before setting the staged disposition. Identical replay returns canonical IDs; changed content fails. Exact schema-1 prepared handoffs bind the canonical destination and operational project key; extra/missing/boolean-version/legacy or differently bound handoffs require re-review, never automatic reprepare or receipt-ID rewriting. Completion also requires the persisted handoff to match. Explicit recovery completes interrupted handoffs. A separate OS-managed staging-operation lock serializes completion/cancellation; uncommitted preparation can be canceled before revising a frozen draft. Hooks never recover transactions or codify drafts.

Configuration precedence is built-in, optional personal defaults, shared project settings, then excluded individual project overrides. Only enrolled individual overrides enable capture. A matching machine-owned enrollment identity prevents copied overrides from consenting other users. Drafting instructions are an on-demand reference in the main skill, without new discoverable automatic metadata. Hook pointers occur only at context boundaries or enable transitions; there are no periodic reminders.

Activity is independent local measurement. Hook counts piggyback transient state and flush at session boundaries; helper counts aggregate separately and explicit reports combine available sources/live counters. Daily hashed-project aggregates retain 90 days, contain bounded counters/authority-qualified lesson IDs, and exclude content and raw roots. Concurrent live reports are provisional; missing hosts/boundaries and failed writes are unknown coverage. Runtime counts cannot establish missed capture, interference, or causal effectiveness; development behavioral evaluation must measure those.

Retrieval decision diagnostics are a separate default-on local measurement, not injected context or a new retrieval backend. The existing selection loop attaches first-applicable suppression reasons to candidates; actual returned `_emitted` identities settle emission vs. budget decisions. Only after state persistence succeeds does the extensions module append one metadata-only event. Collection and its own lock/storage failures are isolated from hook output and from recursive hook-error reporting. No canonical state, model calls, dependencies, query text/hashes, session IDs, paths, or lesson content are added. Hashes identify the actual loaded catalog view and allowlisted retrieval settings; skill/schema/algorithm versions and scored-vs-replay mode distinguish historical decisions from later replay/evaluation.

Reuse the existing host data-directory resolution, project hash, ID allowlist, and state-lock helper. Two 1,000,000-byte project segments cap storage at 2 MB per data directory; each event caps detail at 20 IDs/8,192 bytes while preserving exact per-reason counts and omitted-detail count. Metadata prioritizes emissions and relevant suppressions over zero-score nonmatches. Files use 0600 permissions; the diagnostic lock waits 50 ms. On enabled writes, prune an entire segment when its first event or mtime is older than 30 days, or its size/first record is invalid; whole-segment expiry deliberately trades some newer neighbors for simple bounded retention. Idle/disabled stores await another enabled write for physical cleanup. Inspection reads only two 262,144-byte tails, ignores expired events, validates the bounded schema, and discloses truncation/invalid data. `retrieval-diagnostics` is read-only; `activity` includes only its bounded summary for explicit reflection. Neither counts nor scores establish helpfulness, semantic recall, or exposure-to-outcome attribution. See [diagnostics validation](retrieval-diagnostics-validation.md) for test-first evidence.

An OS-managed per-authority writer lock covers recovery through commit/rollback. Every mutation maps logical paths to one confined physical store, snapshots bytes and hashes, writes atomically, rebuilds derived state, validates the full result, and restores on failure. Exact no-ops create no journal and change no bytes.

`audit` is the complete health view and includes structural validation, migration candidates, store summaries, and hook error reports from one record-loading pass. `validate` remains a narrow pass/fail compatibility view over the same validation logic for scripts and tests.

Conflict activation is evaluated over the final manifest, not a prescribed resolution maneuver. A conflicting lesson may activate after contradictory guidance is retired/superseded or after scopes/exceptions are revised into demonstrable compatibility. Scope proof is deliberately conservative; retained conflict history prevents lifecycle transitions and replacement chains from erasing unresolved obligations.

## Delivery and host adapters

Dynamic delivery remains the default. Broad safety-critical guidance may be static, exact recurring procedures may become workflow skills, enforceable invariants may point to automation, and inactive material uses none. Local guidance supports dynamic/none only.

Codex and Claude use separate generated hook configurations and launchers but share one standard-library Python engine. Claude may share `AGENTS.md` only through a verifiable applicable `@AGENTS.md` import. Automatic retrieval is advisory: launchers return success even when Python or the engine fails. Real errors create no normal telemetry; they create one bounded report per SHA-256 identity with occurrence counts, current skill version, applicable lesson version/schema, and a relevant sanitized file path. Reports exclude prompts, tool arguments, lesson contents, commands, environment variables, credentials, and transcripts. `audit` presents them.

## Schema policy

Skill releases within the same major version must read and write lessons produced by every release in that major version. The installed skill owns the current schema target and ships a sequential migration registry; each step advances exactly one lesson schema version. Validation, audit, and derived catalogs normalize supported legacy lessons in memory, allowing new current lessons to coexist with them. Explicit authoring commits the requested lesson before offering migration. Migrations are optional, transactional, idempotent record transformations and may also update supporting evidence and derived catalogs required for full-store validity. Hooks never migrate because advisory retrieval cannot mutate canonical lessons.

A future lesson schema change must add and test a version-specific step before release. Records with missing, invalid, unsupported, or newer schema versions fail unchanged. Major skill releases may establish a new compatibility boundary, but must document the required upgrade path.

## Deferred work

Deferred work includes Claude history scanning, cross-session comparative learning, explicit retrieval/application/outcome attribution, background mining, graph memory, embeddings, autonomous curation, automatic counterfactual generation, and reviewed migration of nonempty legacy personal partitions. Recovery-miner precision on real Codex histories should be measured before adding architecture.
