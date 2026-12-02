# Schema Compatibility

Read for an old storage location, migration candidates, or version errors.

## Storage location

Project state belongs in `<project>/.session-learning`. If `<project>/.agents/learning` exists, move its contents to the current location from the normal terminal and update the learning-index pointer in project instructions. If both directories exist, reconcile them before moving; do not overwrite either store. There is no automatic relocation or old-location fallback. Canonical local storage now uses the explicitly initialized shared `~/.agents/learning/user` directory. Legacy project-hashed canonical partitions require reviewed location migration; the schema migrator below does not move them or enable readiness. Project-private operational staging remains project-hashed. See [authority-routing.md](authority-routing.md) before local/both operations.

## Version checks

The runtime currently writes lesson schema 4 and evidence schema 2. Manifest schema 3 is current; schema 2 remains supported without revision/receipt fields. The installed runtime owns supported upgrades.

Revision guards have their own protocol version, independent of manifest/lesson/evidence schemas. `expected_store_revision` and each `reflection-context` revision are now exact version-1 objects: `version` (integer 1, not boolean), `canonical_sha256`, `context_sha256`, and `context_id` (lowercase 64-character hexadecimal strings). Unknown/extra/missing fields, legacy bare hashes, and unsupported versions require re-review/reprepare, not schema migration or automatic compatibility conversion. Manifest schema remains 3; unguarded current-session schema-2/3 manifests remain supported. A valid exact receipt replay bypasses guard freshness, not guard protocol validation. See [reflection.md](reflection.md) and [draft-review.md](draft-review.md).

`schema_version` describes record structure; lesson `version` identifies the skill release that last wrote it. A skill release bump alone requires no migration. Supported schema 1–3 lessons may lack `version`; schema 4 requires a valid writing version within the installed major version. Same-major older/prerelease writing versions remain valid.

Stop on missing, invalid, unsupported, or newer schemas, or an invalid/incompatible writing version. Preserve affected records and report the error; do not guess, downgrade, or treat invalid records as migration candidates.

## Retrieval diagnostic compatibility

Retrieval diagnostics now write schema 2 (algorithm version remains 1). Read-only inspection accepts the exact schema-1 event whitelist and schema 2 with the additional required `catalog_sources` field. Both retain existing configuration/catalog fingerprint semantics. Old records need no migration: counts/events remain visible, with source selection explicitly `unknown` in memory only. Unknown event schemas or malformed/new metadata are counted as coverage gaps and never echoed; historical files are not rewritten. See [configuration-and-activity.md](configuration-and-activity.md) for the finite source/status fields and selection limits. This compatibility is independent of lesson/evidence migration.

## Optional migration

Supported older records normalize in memory and remain usable. `audit` lists them as `migration_candidates`, not validation errors.

1. Complete the requested canonical write and report it saved.
2. Offer migration only when candidates remain. Declined, unanswered, or failed migration leaves that write intact.
3. On acceptance, run:

```text
python <skill-root>/scripts/session_learning_migrate.py --root <project-root> --authority both --host <active-host>
```

The helper upgrades supported records and any required evidence, rebuilds derived state, validates, and commits transactionally. Current or absent stores need no migration command; repeating a completed migration is a no-op. Hooks never migrate records. Use `rebuild-index` for missing derived catalogs, not schema migration.

`rebuild-index` validates every lesson's normalized record structure before rendering or publishing either derived file. Malformed sources leave existing index/catalog bytes unchanged (or absent outputs absent); supported legacy source records are not migrated on disk. This is not a whole-store audit: missing projections, evidence records, and relationship targets do not block structural rebuild. Use `validate` or `audit` for those checks. Interrupted transactions are recovered before rebuilding.
