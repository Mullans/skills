# U01 — P1 pure first-PROJECT prefix codecs

## Scope and attribution

Implementation starts at `42e0a0585b3ac58de1fbdb2cc1734d7c00cabea7`, the documentation-only reviewed-plan commit after accepted runtime `673b3978f1c05bc7a357ff17055935e0bcf6e081`.

The implementation worker modified only:

- `plugins/mullans-productivity/skills/session-learning/scripts/session_learning_user_store_coordinator.py` (C).
- New `tests/session-learning/test_user_store_project_prefix.py`.

Parent owns this report and the evaluation ledger. User `AGENTS.md` remains protected and unstaged. B/M/core, old tests, accepted reports, producer code, hooks/extensions/CLI and frozen benchmark artifacts were not edited by the worker. Work was uncommitted at worker handoff; sequential independent static SPEC and QUALITY passed, and final parent acceptance is recorded below.

This is the reviewed P1 representational cut only. Pure PROJECT prearm/completion derivation and a prospective in-memory P3/P4 file map do not enable production admission, filesystem ownership, PROJECT publication, progress, recovery, readiness/history or zero-target private progress.

## Implementation boundary

Parent inspected repository status, tracked whitespace and the new function names. The worker reports one shared pure evidence/closed-prearm and completion algorithm behind fixed USER and exact-first-PROJECT wrappers. New seams include `_project_prefix_inputs`, `_project_evidence`, `_decode_project_prearm`, `_derive_project_completion`, `_decode_project_completion` and `_validate_project_file_map`; `_original_completion_job` supplies shared bounded original-job validation. Exact signatures and callsites must be independently reviewed, not inferred from this list.

The claimed preserved contracts are ordered USER 13-field prearm and 7-field completion bytes, original USER-only wrappers and parsed-prearm return semantics. PROJECT before/after manifests represent `['user']` and `['user', P]` with the same complete original baselines. Logical completion hashing must use actual independently rederived C3a afterstate, separately from exact raw prepared hashing. No current poststate is an original baseline.

The memory file map maps relative filenames to raw bytes and has implicit parent directories. Its closure is nonphysical and nonauthorizing: it does not establish directory topology, permissions, link counts, inode identity, creator provenance, current-world consistency or held locks. The worker reports no production reader/authority/owner/active adapter/publisher/default importer/CLI calls the new PROJECT codecs. Actual P3/P4 admission remains unsupported.

## Worker-reported actual TDD and verification

The following is the worker's structured execution return, not parent- or reviewer-executed evidence. All test launches used cached `rtk uv run --no-sync python -m unittest discover -s tests/session-learning -p <selector> -v`, a fresh scratch HOME=USERPROFILE before imports, all four plugin-routing variables scrubbed, bytecode disabled, offline cache, specified UV cache/TMPDIR and a 900-second process bound.

| Stage | Selector | Actual worker result | Exit |
| --- | --- | --- | --- |
| Missing fixed seams RED | `test_user_store_project_prefix.py` | 2 tests, 2 assertion failures identifying missing `_project_evidence` and `_validate_project_file_map`, 0.001s; no fixture/import error | 1 |
| Initial GREEN | Same focused module | 6 passed, 18.118s | 0 |
| Expanded fixture error | Same focused module | 10 tests, 1 fixture `StopIteration`, 29.050s: absent-context fixture did not have a nonnull PROJECT context. Corrected the negative to an explicit contradictory hash/reference without preseeding context | 1 |
| Expanded GREEN | Same focused module | 11 passed, 32.193s | 0 |
| Unchanged USER codec control | `test_user_store_private_completion.py` | 15 passed, 25.122s | 0 |
| Unchanged publication control | `test_user_store_transition_publication.py` | 12 passed, 36.121s | 0 |
| Unchanged completion execution | `test_user_store_private_completion_execution.py` | 17 passed, 179.257s | 0 |
| Unchanged completed-prefix control | `test_user_store_completed_prefix.py` | 18 passed, 98.892s | 0 |
| Malformed original-job RED | New focused module | 12 tests, 3 missing-validation errors, 34.274s: `{}`, `[]` and `None` produced KeyError/TypeError rather than ValueError; added closed bounded shape validation before access | 1 |
| Malformed project-roots RED | New focused module | 13 tests, 2 missing-validation errors, 37.540s: `None` and boolean reached iterable expansion; added explicit dict-type guard to shared original-J0 validation | 1 |
| Final focused GREEN | New focused module | 14 passed, 39.217s | 0 |
| Final store regression gate | `test_user_store*.py` | 534 passed, 680.104s; actual final gate exit verified | 0 |
| Final full regression gate | `test_*.py` | 906 passed, 750.720s; actual final gate and enclosing tracked process exits verified | 0 |

The four individual unchanged controls preceded the final malformed-input guards; both final broad suites subsequently exercised them again. The fixture error is not semantic RED. The worker reports no code/test changes after final full-suite launch.

Worker's final tracked whitespace command over C returned 0 without diagnostics. That did not cover the new untracked test or this parent report. Worker verified an empty index and unchanged starting HEAD; owned changes were C/new test, alongside untouched protected AGENTS and known parent ledger edits.

Tracked wait-window timeouts were not process timeouts; the same existing processes were retained until actual exit, never relaunched. No 900-second process timeout or approval denial was reported. Shell startup emitted the previously observed zle warning; completed multi-selector RTK loops also emitted a TERM warning. Their provenance remains undiagnosed, and final test/process exits were verified zero.

## Claimed tests to independently inspect

The 14 owned methods use module-qualified fixture imports and genuine USER publication/private U2 before pure PROJECT data, including exact 17-MiB approval and configured retained PROJECT sources. Expected PROJECT candidates/manifests derive independently from original baselines; USER ordered prearm/completion bytes use an independent recipe. New pure calls are exercised under filesystem/writer/lock fail-on-call spies with unchanged fixture snapshots and input maps.

Coverage reported: original-baseline/reference union, initial-ready exact blob union, original locator, literal unsafe project tokens and ASCII next selection, USER-only/no-next and zero-target refusal, typed/unknown/duplicate/nonfinite malformed metadata, nested raw key/whitespace permutations with independent logical versus raw hashes, alternate valid USER transaction/reference closure and repinned semantic negatives. Prospective fully hash-consistent P3/P4 disk fixtures remain rejected by existing production paths; those fixtures are test-created representations, not production PROJECT publication. Review must verify intended semantic/domain/phase refusal rather than stale outer hashes.

## Remaining gates and limits

Sequential independent static SPEC and QUALITY passed after inspecting actual C/new tests/report and binding source contracts; neither reviewer ran tests, imports, probes, compilation, timing, network or edits. QUALITY found no security/logic defects and requested accurate parent-owned status refresh at finalization. The final parent execution is recorded below, separately from those static verdicts. Task-only staged whitespace coverage remains required before commit. No installation, push, live invocation or migration is authorized. The pure file-map result cannot become permission by its type or self-consistency.

Later positive per-domain ownership plus validated union appearances, prefix prewrite/active whole-world proof, actual PROJECT-root locked descriptor lifetime and guarded publication/private completion remain separate prerequisites. Existing first-domain/empty-prefix production checks must stay strict. Recovery, progressed execution/adoption, zero-target private progress, readiness/history/CLI and final paired performance are not accepted here.

Tests are correctness evidence, not benchmarks. Current-consistency Option A is not authenticated creation history. No power/kernel/storage durability, hostile-ancestor, native-platform, atomic-world or multi-directory atomicity claim is made. Frozen baseline `84ecd483fac30e8204264d4e73fb2f6f404a29f5`, tool `ee3a8275ddeb3e8e4647cceb6a817114188a8252` and final paired performance gates remain unchanged; no timing/noise samples were collected.

## Parent acceptance

Parent independently executed the final isolated full suite: **906 tests passed
in 750.311s**, exit 0, with tracked raw whitespace passing. Background process
`proc_76fcbeefb996` completed normally and was read back as exited; its earlier
observation-window timeout did not terminate or relaunch the suite. Previously
observed zle and TERM warnings remain undiagnosed; actual final exits were 0.

Sequential independent static SPEC and QUALITY passed with no security or logic
defects. Their source-only verdicts do not claim the parent/worker executions.
QUALITY's sole parent-owned status-refresh suggestion is resolved by these
separately attributed results and the staged gate before commit. No runtime or
test code changed during/after the parent's final execution.

Acceptance covers only the shared pure first-PROJECT codecs and prospective
nonphysical P3/P4 closure, with old USER contracts and production rejection
retained. It grants no new phase/owner/world/writer admission, progressed
execution, recovery, readiness/history or final performance acceptance. Scoped
staging included the new test/report and raw staged whitespace passed with exit 0 before commit;
user `AGENTS.md` remains excluded. No live operation is authorized.
