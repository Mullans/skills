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

For legacy state that blocks initialization, use [legacy user store migration](legacy-user-store-migration.md).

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
