# U01-c — final slice acceptance

Status: **U01-c accepted after specification, quality and parent verification**. This is repository implementation acceptance for the shared-store/readiness/origin slice, not U01-d migration, final performance/integration acceptance, release, installation or live initialization.

## Delivered contract

- Local canonical lessons/evidence/cases, indexes, transaction journals and receipts route to the stable private `~/.agents/learning/user/`; project canonical state remains in its repository. Project-keyed staging, configuration owner, consent, drafts, acceptance handoffs and fallback activity remain operationally isolated.
- Real `init-user-store` explicitly prepares only a known-empty installation, preserving ordinary staging. Exact bounded `ready.json` gates local canonical access. Malformed/nonempty/unknown legacy state is refused unchanged; complete interrupted readiness publication has a separately explicit recovery flag. Ready repeats are idempotent without a legacy scan. Old writers must be stopped; readiness cannot fence an old binary.
- Canonical readers/writers/rebuild/schema upgrade and acceptance use the shared canonical lock domain when appropriate, while hooks stay read-only/nonblocking. Local/both public health/read interfaces cannot report unreadied state as healthy/empty. Both schema migration preflights local readiness before project writes.
- Versioned prepared handoffs bind the exact destination and operational project, equal their persisted form and carry the existing deterministic operation identity. Cancellation/recovery verify requested/scanned filename identity before receipt lookup or accepted-state shortcuts. Original ID recipes, receipt fingerprints, canonical schemas and valid replay/recovery semantics are preserved.
- General local guidance is available across unrelated/relocated projects, including activity-off/no-project-store cases. Python/Node agree on project/Git-worktree/operational ownership and resolved aliases without treating global storage as a project marker or spawning Git on the hook path.
- User-approved Option A is implemented: explicit reinterpretation identifies a unique current source session, verifies endpoint/source identity and source-project metadata cwd, and revalidates current causality. `--source-root` can assert that cwd. Project-scoped evidence remains project-restricted. Prior interpretation hash changes remain valid. No immutable raw-history authentication, schema expansion or source-availability requirement for self-contained audit/retrieval was introduced.

## Review sequence and corrections

1. First combined candidate passed 447 tests, but specification review independently showed envelope-only draft preflight could publish readiness for malformed payload/fingerprint/timestamp/observation state.
2. Shared complete `validate_draft_record` now serves both reader and preflight; preflight is context-free, while readers retain known-root path/privacy and receipt checks. RED had 64 failed subcases; final correction suite passed 449. Specification re-review passed, independently running 31 layout tests in 10.775s.
3. Quality review independently ran the 449-test suite but found a malformed persisted operation ID could publish before the later draft-receipt mismatch rejected it.
4. Pure prepared validation now checks the unchanged deterministic ID before publication/recovery; cancellation/recovery check filename identity early. Eight new production regressions had seven expected RED failures, then passed with real interrupted transactions, byte-preservation and valid replay controls.
5. Quality re-review returned **passed: true**, empty security/logic/suggestion arrays. It independently ran 85 focused user-store tests and the full 457-test suite successfully under strict isolation. No remaining required findings.

Parent independently ran the final full suite: **457 passed in 73.548s**, exit 0. Worker final full suite: **457 passed in 74.098s**. `git diff --check` and exact runtime hashes passed. These suite elapsed times are not hook performance measurements. The fixed-baseline benchmark and final integration gate remain outstanding.

All test/application processes used fixture homes/projects, HOME/USERPROFILE isolation before imports, scrubbed plugin overrides, offline cached uv, disabled bytecode and scratch TMPDIR. Only Linux was exercised. No actual-home lesson store or original ZA4Mods store was initialized/migrated/cleaned; no dependency, network, remote publication or live installation occurred. The user's AGENTS modification remains excluded.

## Final reviewed production SHA-256

Paths below are relative to the session-learning skill except the launcher:

```text
30c3ac181fab841ce972b04bc95365123a2c6e90ffe4b7591099e3005d5ca947  scripts/session_learning.py
e5d45b56db5b04f64e8680f0c29777e68278cfa26b48a421d12d8e04fe91d726  scripts/session_learning_extensions.py
374da6bca2e2af115a1cad0a76046cbb96fa8bd68cf26e18a63ba9aa52f52106  scripts/session_learning_history.py
2059139115c83a15a3b08d8bb91d8205d4b086c007a25b34150e668f85dbaa75  scripts/session_learning_migrate.py
c89f61846cdac545b1b4119eaa2c040618b9ce1d5dcc03adba517b6d4c1df03d  plugins/mullans-productivity/bin/session-learning-hook.js
```

## Evidence lineage

Earlier reports retain their historical candidate status and hashes rather than being relabeled as final:

- [First partial layout and provenance discovery](u01-c-user-store-layout.md)
- [Option A origin implementation](u01-c-origin-reinterpretation.md)
- [Combined candidate revision 1, CLI/Node smoke and coverage](u01-c-completion.md)
- [Complete draft-preflight correction and durable CLI probe](u01-c-draft-preflight-fix.md)
- [Early handoff identity/filename correction](u01-c-handoff-identity-fix.md)

An ancillary worker AST/count inspection was approval-blocked and not retried; no claim relies on its execution. The frozen E00 runner and accepted historical reports remain unchanged. Future measured runtime changes require their own versioned code/result provenance, not transfer of this slice's acceptance.
