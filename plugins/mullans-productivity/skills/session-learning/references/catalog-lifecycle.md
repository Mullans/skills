# Catalog lifecycle

Use the existing explicit CLI after cloning/setting up a project **with canonical
lessons**, or when derived files are lost, invalid, or stale. Installation and
session-start hooks do not initialize catalogs. Do not add a recurring hook job.

Replace `<skill-root>` and `<project>` with absolute paths. Inspect first:

```sh
python <skill-root>/scripts/session_learning.py audit --root <project> --authority both --json
```

For each authority that actually has canonical lesson records, explicitly rebuild:

```sh
python <skill-root>/scripts/session_learning.py rebuild-index --root <project> --authority project
# Separately, only if this project's personal store has lessons:
python <skill-root>/scripts/session_learning.py rebuild-index --root <project> --authority local
python <skill-root>/scripts/session_learning.py audit --root <project> --authority both --json
```

- `project` uses `<project>/.session-learning`. `local` uses the current project's
  path-hashed partition under `~/.agents/learning/projects/`, not a general shared
  home catalog. Moving a clone changes that partition; rebuilding does not import
  or migrate another partition's lessons. Never substitute project for local to
  bypass permissions.
- In disposable validation, isolate **both** `HOME`/`USERPROFILE` and `--home-dir
  <isolated-home>` on every command; give audit `--data-dir <isolated-host-data>`
  to avoid inherited host diagnostics. `rebuild-index` has no `--data-dir` flag.
  In normal use, audit the actual host data directory when investigating hook errors.
- A store with no lesson records needs no initialization: rebuild exits nonzero
  with `cannot rebuild index: no lesson records exist`. An absent local store is
  normal. An all-inactive store can legitimately produce an empty active catalog.
  A successful audit of an absent store does not prove there should be lessons.
- Rebuild derives **both** `index.md` and `retrieval.json` from canonical lesson
  records. The catalog is only a bounded active-lesson projection; it cannot
  reconstruct complete canonical lessons, evidence, history, or protected
  instruction projections. Restore missing canonical sources from their owner or
  backup, not from a catalog. Keep generated retrieval files ignored; a human
  `index.md` may be tracked. Inspect its Git diff after rebuild rather than assume
  no change, and review any intended tracked change normally.
- Rebuild holds the writer lock, recovers interrupted transactions first, then
  validates normalized lesson structure before publishing derived outputs.
  Malformed sources reject publication without replacing the **post-recovery**
  outputs. Recovery may itself restore prior transaction state. Supported older
  source records are not migrated on disk by rebuild. This structural gate is
  **not** a full evidence, relationship, or projection audit: run audit separately
  and resolve its actual errors. Exit 0 from rebuild is not whole-store acceptance.
- Missing/invalid catalogs use bounded read-only canonical fallback when available;
  hooks never repair, rebuild, or run full source checks. A well-formatted stale
  catalog can still be loaded. Only explicit audit/source comparison establishes
  current source agreement; diagnostic source-selection history is not freshness.
- Supported authoring transactions already regenerate derived state. Audit after
  authoring as instructed by the retrospective; do not add an unconditional extra
  rebuild. After branch switches, external record edits, restoration, or missing/
  invalid derived files, inspect and explicitly rebuild the affected authority as
  needed. Fix canonical/evidence/projection errors rather than repeatedly rebuilding.
