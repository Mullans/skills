# Configuration and Activity

## Configure

Run `configure --root <project>` to inspect effective settings, their sources, errors, and hook requirements. Installation scope does not determine configuration scope.

Precedence after built-in defaults:

1. Personal defaults: `~/.agents/session-learning/config.json`.
2. Shared project settings: `<project>/.session-learning/config.json`.
3. Individual overrides: `<project>/.session-learning/config.local.json`.

Use `configure --drafting on|off` for individual project consent; user-wide drafting consent is unsupported. Use `configure --audit on|off` for activity auditing or `configure --diagnostics on|off` for retrieval diagnostics, optionally `--scope user`. These measurements are independent. The helper preserves unrelated settings and excludes individual overrides through Git's local `info/exclude`; remove tracked overrides from tracking before enrollment.

For a one-project trial, run `configure --root <project> --retrieval-ranking fusion` from the installed skill. It uses catalog text and safe-step cues to rank lessons for each part of a compound prompt. Exact triggers, paths, authority, cooldown, and context limits still apply. Use `--retrieval-ranking legacy` to restore the default. The `lexical` mode is available for comparison. Retrieval diagnostics record algorithm versions 1 (legacy), 2 (lexical), and 3 (fusion).

Run `configure` on each machine. Configuration does not initialize canonical local storage; use explicit `init-user-store` after layout review. Shared local guidance remains retrievable with activity auditing off and without a project canonical store. Git directory/file and explicit operational-owner boundaries stop outer configuration/capture inheritance; filesystem aliases resolve to the same operational keys without spawning Git per hook. Copied overrides do not grant capture consent. Keep `configuration_owner` if editing booleans after enrollment; inspection explains disabled capture.

Hooks require installed/enabled host configuration, Node.js 22+, and Python 3.10+. A standalone skill or successful helper call does not establish hook delivery. Inspect host setup when unavailable; enable hooks only when requested. Retrieval is advisory. Use `audit` for engine-recorded errors; inspect host launch errors for failures before the engine starts.

## Catalog setup and health

After clone/setup of an existing lesson store, or when derived catalogs are lost,
invalid, or stale, follow [catalog-lifecycle.md](catalog-lifecycle.md) for explicit
per-authority rebuild and audit. Installation/configuration and session start do
not rebuild catalogs; historical retrieval diagnostics do not establish freshness.

## Inspect activity

Run `activity --root <project>` for emission counts, dispositions, backlog, live sessions, and coverage. Page lesson identities with `--lesson-page`; use `--data-dir <host-data>` to select another host. Otherwise the helper uses active plugin data or personal staging. Aggregates retain 90 calendar days.

Auditing defaults on independently of retrieval/drafting and stores counts and authority-qualified IDs only. Emissions do not prove host receipt, application, or helpfulness; characters are not tokens. Missing hosts/boundaries, interrupted sessions, or write failures mean unknown coverage, not zero activity. Live counts are provisional. Use evidence-backed [reflection.md](reflection.md), not counts alone, to assess guidance.

## Tool-path scoring contract

For prompt/tool scoring, hooks prepare one shared view for both project and local lessons; the host payload is never changed. In structured tool input, the case-insensitive field names `path`, `paths`, `file_path`, `file_paths`, `filepath`, `filename`, `filenames`, `file_name`, and `file_names` identify path strings or lists (including nested lists). Dictionaries anywhere in the input are traversed by their own field names, not by inherited path status. Thus `edits: [{file_path: ...}]` works, but `paths: {body: ...}` does not classify body text as a path. Unknown fields, `file_content`, bodies, source, descriptions, prompts, and shell commands retain their ordinary text semantics; hooks do not parse shell paths or rewrite embedded paths in prose.

Recognized relative paths resolve against the **event cwd**, then resolved targets contained in the project root become project-relative with the existing slash normalization. The same values feed scope matching, trigger text, safe-path token matching, and title/statement overlap. Missing targets are allowed. Symlinks follow resolved targets consistently: aliases into the project normalize; escapes do not enter scope matching. External or unresolvable paths keep their original lexical text and supply no project scope path. They can still match triggers/tokens under existing additive scoring; a lesson's path scope is not a mandatory gate. Containment is component-based, not a string-prefix test.

Relative backslash spellings remain supported. On POSIX, Windows drive/UNC strings stay lexical-only, not fake relative paths. Native Windows drive, UNC, junction, and casing behavior uses native `pathlib` semantics but requires native-host validation; Linux tests do not establish Windows acceptance. Canonical local records use the shared `~/.agents/learning/user` store after explicit `init-user-store` preparation; project-keyed activity, drafts, and consent remain separate.

## Inspect local retrieval decisions

`retrieval-diagnostics --root <project> [--data-dir <host-data>] [--limit 0..100]` is read-only. The default returns the latest 20 observed event details plus counts over bounded retained tails; `--limit 0` returns only the compact summary also included in `activity`. Use the same host data directory as the hooks; the default resolves host environment data, then personal staging. This is historical collection, **not** a rerun of old prompts against today's catalog.

Collection defaults **on** through `retrieval_diagnostics_enabled`, independently of activity auditing. It runs locally after successful retrieval processing for prompt/tool events and compact/resume re-emission. It adds no instructions, model calls, or context to hooks and never changes canonical lessons, evidence, usage, or projections. Disabled retrieval, startup/clear/fork, session end, unsupported events, and failed hook processing have no retrieval decision records. Diagnostic write failures silently lose coverage without suppressing guidance or creating hook-error reports.

Each event contains UTC time, host/event kind, scored vs. compact/resume replay mode, skill/algorithm/schema versions, configuration values/fingerprint, actual loaded catalog fingerprint/count, exact decision counts, and at most 20 bounded authority-qualified lesson IDs with score/reason. It never stores prompts, tool names/inputs, transcripts, paths, lesson content, query hashes, or raw session IDs. The catalog fingerprint identifies the loaded retrieval view, not a canonical revision or full store-health proof. Scoring threshold is currently 25; scores are lexical/path-selection signals, not calibrated relevance probabilities. Static-visible and replay entries have score 0 because they are not scored.

Schema-2 events additionally record `catalog_sources` for exactly `project` and `local`, each with three finite string fields:

| Field | Values |
| --- | --- |
| `source` | `catalog`, `canonical_fallback`, `none`, `unknown` |
| `catalog_status` | `loaded`, `missing`, `invalid`, `transaction_blocked`, `unavailable`, `unknown` |
| `fallback_status` | `loaded`, `not_attempted`, `transaction_blocked`, `failed`, `unknown` |

These describe **historical source selection**, not current health, freshness, or host delivery. `loaded` includes a valid empty view. `missing` means the existing catalog file check did not find a file, not proof a store is absent. An absent store and a store with no canonical lessons can both yield an empty `canonical_fallback`; hooks do not scan to distinguish them. `invalid` groups malformed, unsupported, oversized, noncanonical, and unreadable catalogs; `unavailable` means the local store is unready/inaccessible or the transaction-directory check failed. Unready local selection never reads its records or attempts fallback; it adds no initialization reminder to model context. No exception text, paths, content, or new fingerprints are retained. A well-formatted stale catalog remains `catalog`/`loaded`; use explicit `audit` to investigate freshness, not this history.

The existing transaction behavior is unchanged: catalog loading blocks a **nonempty** `.transactions` directory, whereas fallback blocks **any existing** `.transactions` path, including an empty directory. A blocked catalog with an existing catalog file does not attempt fallback (`not_attempted`); a missing/invalid catalog whose fallback gate is blocked records `transaction_blocked`. `failed` means fallback was attempted and raised. Successful fallback remains read-only; hooks never rebuild or audit. Metadata is captured only from checks/reads already required for selection and is not collected when diagnostics are off.

`catalog_source_counts` in the summary/`activity` counts each authority's selected source over all valid retained-tail events, regardless of detail limit. Schema-1 events retain their original decision counts/fingerprints and are reported with all three source fields `unknown`, never inferred healthy; inspection does not rewrite them. Missing or corrupt schema-2 metadata is rejected as a coverage gap, not echoed. The added fields share the existing record, storage, tail, and detail limits.

Reasons follow existing decision order: `static_visible`, `threshold`, `cooldown`, `equivalence`, then `emitted` or `budget` (lesson-count or character limit). `emitted` means included in the engine's returned lesson context, not host receipt or application. Static-visible suppression is host visibility inference, not proof the model read it. Detail prioritizes emitted guidance, then non-threshold suppressions, then nonmatches. Exact per-reason counts include omitted details; each event's `decisions_omitted` counts candidate details excluded by the 20-entry cap. The top-level `decisions_omitted` sums that field over all valid, unexpired events in the inspected tails, independent of `--limit`, including in `activity` and `--limit 0`. It is distinct from `event_details_omitted`, which counts whole observed events excluded by the requested detail limit. Neither aggregate estimates events outside the read tails or lost writes. Relevant guidance beyond the detail cap remains unknown individually.

Storage is two project-hashed JSONL segments per host data directory: current plus one prior, each at most 1,000,000 bytes; each event is at most 8,192 bytes, with at most 20 identity details. Files use mode 0600 where supported. The writer waits at most 50 ms for its measurement lock. Collection prunes segments whose oldest record or modification time exceeds 30 days (and malformed/oversized segments); whole-segment pruning may discard newer neighbors. Pruning occurs only on the next enabled collection attempt; no background cleanup runs while idle/disabled. Inspection ignores expired events and reads at most 262,144 bytes per segment (524,288 total), with `tail_truncated`, omitted-detail counts, and invalid-record/file counts. No command claims complete session coverage or exposure effectiveness. Read-only inspection does not repair, rotate, or prune files.
