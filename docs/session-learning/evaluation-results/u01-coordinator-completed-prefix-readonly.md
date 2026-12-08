# U01 C5.3 — recorded USER prefix, read-only next-PROJECT preparation

## Result and scope

Implemented in `plugins/mullans-productivity/skills/session-learning/scripts/session_learning_user_store_import.py` (B), with new `tests/session-learning/test_user_store_completed_prefix.py`. This report is the third owned path. Changes were uncommitted and unstaged at worker handoff; parent acceptance follows below.

Starting HEAD was `3765098e20912760956e26cc3160e26c60d788c4` (reviewed documentation; accepted pre-change runtime `bd079136e1aa42355acdd73347e0613bbf42cca7`). The first implementation edit clarified `_publish_and_complete_first_user` to say **no progressed-job resume/adoption/progress loop**. Its behavior/error classifications were not changed.

No coordinator (C), migrator (M), engine, extensions, hooks, CLI, default importer, producer, schema, old test, accepted report, plan or ledger edit was made by this implementation. No install, network, dependency, live-home/store, ZA4Mods or benchmark operation was performed. Existing `AGENTS.md` was untouched. An additional unowned change to `docs/session-learning/evaluation-ledger.md` appeared during the work; it was inspected, not edited/staged/reverted.

## Runtime behavior

- Fixed `_observe_committed_user_prefix` accepts only original raw approval plus authority locators and a forward action. Malformed/excluded actions and bad/over-limit raw approval refuse before the private reader. No caller proof, transition, reader, baseline, owner, receipt or expected writer bytes is accepted.
- Reuses C's independent external AUTHv2 acquisition and strict five-raw-field P0/A1/U2 reader. Nonnull preparation **and** commitment are mandatory; the closed reader independently reconstructs the full typed summary, original job, all original persisted baselines, preparation, seven-field receipt, readiness, permissions and exact blob union. P0, A1 and partial/orphan layouts are not adopted.
- Uses the exact retained raw plan and fixed hash-checking blob reads. Original/auth locators come from independent authority, not a mutable job-selected path.
- Reuses the **whole** `_clean_user_poststate_body`: ordinary C2 `['user']`, physical sources/all other destinations/source-only inputs, USER whole inventory/context/revision, exact raw and parsed original-derived marker, graph and positive original/owned child-parent pins. A closing repeat of that whole proof catches late source drift that raw private equality and directory pins alone cannot catch. Fresh authority/private closure, original status/locators and actual pins must remain stable within the query.
- Fixed `_prepare_after_committed_user` internally constructs only the USER prefix with **all persisted original** baselines, obtains public C2 order, and accepts exactly its next pending PROJECT. USER, later/unknown destinations and USER-only no-next jobs refuse explicitly.
- A narrow common candidate/preimage/encoding helper is used by old C1 preparation and the new adapter. Original closed PROJECT baselines drive existing `_prepare_domain`, marker, graph/projection, standard pointer and confinement algorithms. No live baseline fallback or second preparation/serialization algorithm was added. Zero-target PROJECTs retain ordinary as-is C2 validation and return empty changes/preimages, null marker and identical before/after facts without selected-domain derivation/repair.
- The adapter repeats the fixed fresh observer after candidate acquisition and compares same-query closure/authority/pins plus independently reacquired selected preimages, target identities and physical observations before return. It does not accept or reuse a prior query result.
- `_TransitionPreparation` fields and immutable bytes/sorted Path-pair representation remain unchanged; authorization remains `not-granted`. New physical JSON has exactly the original six keys plus `verified_user_owned_directories`. Both proof booleans are false. Old preparation's physical JSON has no added key or changed authorization ordering.

## Real fixture and adversarial evidence

The new module has **18 tests**, importing fixture modules by qualification rather than importing/inheriting their TestCases into discovery.

- Actual pristine C1 → real C5.2 guarded USER publication/private U2 → returned/closed producer contexts → new query. No forged committed prefix or marker-only completion. The actual 17 MiB approved raw artifact is carried through the chain and preserved exactly.
- Independent **pre-USER** PROJECT C3a derivation is compared with returned candidates, original preimages, marker, context, inventory and confinement. Missing standard instruction/PROJECT output paths remain absent.
- A configured retained PROJECT uses the existing bounded real current-link CLI producer, retains legitimate configuration/current receipts/reference-only/origin metadata, and adds a distinct incoming PROJECT graph **before** plan approval/C1. Its existing PROJECT candidate bytes/preimages are compared against original closed baselines; complete source/canonical node snapshots are preserved by querying.
- Reverse-insertion two-PROJECT order; exact ASCII-first no-write PROJECT; USER-only no-next refusal without readiness/progress. Closed-baseline missing/empty claims reach their real semantic guards with rehashed enclosing preparation/receipt/summary fields, never live capture.
- Fail-on-call spies for private ownership/mkdir/exclusive/fsync/prearm owners/writers, engine checked/POSIX/default locks, atomic writes, ordinary/shared/guarded transactions, recovery, initialization, `Path.mkdir`, and OS rename/replace/unlink. Successes and ordinary refusal helpers compare fixture-root plus complete fixture node snapshots. FIFO controls compare safe private snapshots rather than opening a FIFO with the inherited full-node helper. Intentional test injections are fixture mutations, not query writes.
- Real P0, real published-unrecorded A1 and A1 orphan/temp refusal; U2 typed summary/history/readiness/inverse/pending/order/job/home/hash mutations; missing/linked/mispermissioned private preparation/receipt/blob and extra files. Old publishers/default importer/C1 preparation still refuse progressed U2 before actual ownership/core effects.
- Independent external assertion, exact-byte alternate original locator refusal, changed external raw assertion, retained-private assertion rejection, changed/missing regular original accepted only for explicit retained-copy resume, retain-false refusal, and symlink/FIFO/hardlink original refusal. Rollback is explicitly authorized in its early-action fixture but refused before reader acquisition.
- Protected raw handoff/configuration-owner/reference-only/current-receipt drift after a prior positive and inside repeated proof; USER inventory/projection/graph/marker/readiness and pending PROJECT instruction/configuration drift.
- Actual foreign guarded-core retained journal/backups, with original config restored and original pins checked, for declared and source-only roots. Pre-call and mid-query insertion refuse; complete foreign byte/inode snapshots survive, with no recovery or own-journal waiver. This does **not** claim completed-USER + active-PROJECT writer composition.
- Original source-origin/selected PROJECT/source-canonical/USER-root/nearest-parent replacements; actual owned USER child replacement while USER root identity remains unchanged; selected candidate same-byte inode replacement within a query.
- Fully repinned invalid owned path/parent/context claims reach derivation/physical guards, not stale hashes. Fully repinned valid alternate USER transaction first passes the independent reader but fails same-call stability when substituted during query. Pre-call valid whitespace/nested-key-reencoded preparation remains inspectable after exact raw SHA references are updated. No historical authentication is inferred.
- A separate original graph without current-link descendant pins permits a pre-call same-byte PROJECT descendant replacement. Existing current-link endpoint-parent pins remain enforced; observations taken today do not invent unrecorded historical pins.

## Actual execution

Every unittest launch used a fresh scratch `HOME=USERPROFILE` **before imports**, scrubbed all four plugin routing variables, and set `PYTHONDONTWRITEBYTECODE=1`, `UV_OFFLINE=1`, `UV_CACHE_DIR=/home/sean/.cache/uv`, and scratch `TMPDIR`. All launches were cached `rtk uv run --no-sync python -m unittest discover -s tests/session-learning`, with a 900-second process bound. No alternative launcher/probe was used. Durations below are verification output, **not performance samples**.

| Gate / pattern | Actual result |
| --- | --- |
| Initial new module RED | 2 tests, 0.001s, exit 1: genuinely missing fixed APIs; no import/fixture error |
| Initial new module GREEN | 2 tests, 8.797s, exit 0 |
| Selected-target identity behavioral RED | 3 tests, 12.818s, exit 1: same-byte target inode substitution was not refused |
| Expanded intermediate run | 10 tests, 36.716s, exit 1: old-writer control incorrectly spied on the context entry rather than actual ownership; fixture instrumentation corrected, not production refusal semantics |
| Late-source behavioral RED | 16 tests, 76.776s, exit 1: direct observer did not refuse source drift after initial physical acquisition |
| Expanded intermediate run | 17 tests, 83.513s, exit 1: fixture expectation incorrectly treated a current-link-recorded descendant pin as unrecorded; separate genuinely unrecorded graph fixture substituted, no admission weakened |
| Final new module GREEN | 18 tests, 96.976s, exit 0 |
| `test_user_store_private_completion.py` | 15 tests, 24.380s, exit 0 |
| `test_user_store_transition_publication.py` | 12 tests, 37.221s, exit 0 |
| `test_user_store_private_completion_execution.py` | 17 tests, 173.661s, exit 0 |
| `test_user_store*.py` | 520 tests, 630.514s, exit 0 |
| `test_*.py` final worker full | **892 tests, 686.040s, exit 0** |

The three named unchanged controls were launched independently with fresh isolated homes. The store gate was tracked as `proc_05e523311e1f`; final full as `proc_137f4f3bf0e9`. Both were waited to actual process exit. Wait-window timeouts were not process failures and neither gate was relaunched while running. Existing exit-0 `can't change option: zle` warnings appeared in store/full; no warning investigation was performed.

No code/test edits followed the final full run. This report was written after its actual exit. Parent independent fresh full execution, sequential SPEC then QUALITY review and scoped staging/new-file staged whitespace validation remain separate acceptance steps; no such parent result is claimed here.

## Assurance limits and deferred gates

This is **Option-A current metadata/endpoints consistency**, not cryptographic creation provenance or reconstruction of historical writer-invocation memory. Existing writer-lifetime exact prepared/committed/summary comparisons remain unchanged. A retained-copy `resume` query does not authorize progressed execution. Query observations, verified current claimed USER rows and candidate tuples do not grant ownership, PROJECT scaffold provenance, a held FD, a lease, an atomic snapshot, recovery/adoption or writer permission; another call must reacquire everything.

No new private phase/file, progress count, publication, readiness/history, loop, inverse/rollback, finalization, generation/activation marker or global history-loss fence was added. Future prefix-aware private prearm/progress representation, positive PROJECT owner/prewrite/active combined-world proof and guarded PROJECT publication/private completion remain separate gates. C's first-domain evidence restriction and M's empty-prefix active admission were not touched. Producer/source files remain preserved during migration; separately explicit later receipt-backed bookkeeping without payload reapplication is not implemented or called here.

Assumes explicit all-writer quiescence and process interruption with kernel/filesystem alive. No power/kernel/storage durability, hostile ancestor rename, native Windows/macOS or multi-directory atomicity assurance. Frozen performance baseline `84ecd483fac30e8204264d4e73fb2f6f404a29f5` and tool `ee3a8275ddeb3e8e4647cceb6a817114188a8252` were untouched; no sample/noise collection or performance acceptance is claimed.

## Parent acceptance

Parent independently executed the final isolated full suite: **892 tests passed
in 687.800s**, exit 0, with tracked raw whitespace passing. Actual background
process `proc_7b950c7e1f73` completed normally and was read back as exited; its
earlier 180-second observation window did not terminate/relaunch the suite.
The two previously observed zle warnings and TERM warning remain undiagnosed;
the actual test/command exit was 0.

Sequential independent static SPEC and QUALITY both passed, with no security
concerns, logic errors or suggestions. They inspected the actual B diff,
complete new tests/report and binding contracts; neither ran tests, imports,
probes, compilation, timing, network, edits or staging. Execution figures remain
parent/worker-attributed and are not performance samples.

Acceptance covers bounded B-only current-U2 proof and exact-next-PROJECT
read-only preparation, not historical invocation authentication, a lease,
PROJECT ownership or publication/progression/recovery/readiness/history support.
The deferred docstring clarification is completed. No live invocation or final
paired performance acceptance is implied. Scoped staging included both new
files, and raw staged whitespace passed with exit 0 before commit;
`AGENTS.md` stays excluded.
