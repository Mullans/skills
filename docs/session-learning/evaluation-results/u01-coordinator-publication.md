# U01 — private first-USER publication adapter

## Status and scope

Implemented the private first writing USER publication cut only. This is **not production readiness for the whole coordinator**, not migration completion, and not authorization to invoke publication against a live home. Every runtime operation in this evaluation used disposable synthetic fixtures.

Owned changes:

- `plugins/mullans-productivity/skills/session-learning/scripts/session_learning_user_store_import.py` (B)
- `plugins/mullans-productivity/skills/session-learning/scripts/session_learning_user_store_coordinator.py` (C)
- `tests/session-learning/test_user_store_transition_publication.py`
- This report.

No M/core/hooks/CLI, existing tests, accepted reports, plans, ledger, or AGENTS edits were made by this implementation. Nothing was staged, committed, installed, migrated, pushed, or run against the live home. No network, dependency installation, separate benchmark, or performance claim was involved.

## Private API and observable result

```python
B._publish_transition_domain(
    *, original_raw, approved_plan_file_sha256, transition,
    home_dir, destination, job_id, authorization_file, action,
)
```

Only `destination='user'`, an empty original committed prefix, a pristine C1 job, and a writing domain are supported. `apply` and explicitly authorized AUTHv2 retained-copy `resume` retain the existing owning controller's entry checks. Here `resume` can enter only pristine C1; it never adopts ARMED state or discovers a lost return. Zero-target remains the existing explicit `verified-no-write domain is not armed` refusal before ownership/scaffolding/evidence/core effects.

The result follows B's existing dictionary style, with exactly these fields:

- `status='published-unrecorded'`
- `destination='user'`
- `import_id`: the original approval's derived marker identity
- `transaction_id`: the actual private prearm's preselected core transaction identity
- `domain_revision`: the exact whole-inventory/context revision derived from original baselines and checked against the actual clean destination
- `job_private_state='applying-prepared'`

The result is an observation, not a capability, completion claim, or idempotent replay token. It is returned only after successful normal exit of the actual owned context. Private job phase/domain state remain ARMED (`applying` / `prepared`); no committed record, history, readiness, cleanup intent, or progress is written. C5 bookkeeping, loops, zero-target progress, project publication, recovery, and lost-return completion remain future work.

## Actual production sequence

1. Enter the actual `C._owned_domain_prearm(**request)`, retaining the real private outer ownership and canonical checked-FD inner context. Existing early external assertion/action/original raw SHA/home/job/endpoints checks and pristine-C1 refusal remain in C.
2. Independently reacquire real external forward authority, the closed private input layout, the actual persisted prepared bytes, and all referenced raw blobs. Require persisted prepared bytes to exactly equal the context yield, not merely a self-consistent different claim.
3. Reuse the accepted `_decode_prearm` derivation: unchanged **13-field** prepared format, ALL original baselines, both manifests, complete candidates/effective ordering/identities, marker/import identity, confinement/store, and owned inode claims. Hydrate the actual candidate map from independently persisted raw afterblobs and compare with original-baseline derivation.
4. Immediately before core entry, call the shared `C._fresh_owned_prewrite`. This factors the existing actual-IO positive prewrite algorithm out of the controller: actual tree acquisition, positively checked original anchors/owned inode chains, removal of only exact known-empty owned scaffold nodes, real source/other-domain world validation, physical descriptors, ALL original raw baselines, and target preimage identities. No second postscaffold baseline capture, arbitrary tree-reader API, caller ownership flag, or new phase schema. Recheck exact private prepared bytes before core entry.
5. Call only `E._apply_guarded_file_transaction(confinement, changes, transaction_id=prearmed_id, active_validator=closure, transaction_store=selected_store)`. Its closure invokes real `B._validate_active_domain` with actual locators and active descriptor, then returns `[]`; it does not return the proof as engine errors. No callback lock/recovery acquisition or ordinary importer/transaction fallback.
6. After actual journal cleanup, while both actual contexts remain held, reacquire real forward authority and exact private prepared bytes; run public `M._validate_transition` with original raw SHA, ALL original persisted baselines, and exactly `completed=['user']`; recheck physical inputs, whole actual inventory/context/revision, marker, canonical graph, and original/owned pins.
7. Exit normally through C's unchanged authority/exact-own-prearm/bindings lifetime checks and release both actual contexts before returning.

C retains its original memory-owned creation chain, exact complete own prepared readback, and final same-byte check. `_persist_domain_prearm` remains noncanonical. Existing B importer identity/retry behavior and public C1/C2/preparation/codec/active/core APIs remain controls.

## Three distinct failure outcomes

- **Pre-entry refusal:** shared freshness or exact prepared-byte rejection prevents guarded core entry and canonical payload writes. Intended already-created owned scaffolds and private ARMED evidence remain. This is not an all-filesystem-unchanged claim.
- **Active callback refusal:** real guarded core rollback restores only A's candidate preimages, removes its own transaction metadata, and preserves private ARMED evidence and positively pinned scaffolds. Real foreign B journal bytes/inodes and source drift are retained; no generic recovery occurs.
- **Postcleanup failure:** approved canonical A postpayloads may already exist and the journal is gone. The adapter raises an explicit `canonical publication completed; private state remains unrecorded; maintenance required after postcleanup failure` error. It does not invent rollback/recovery, delete payloads, write private completion, or return success. Later ARMED entry refuses before effects.

## Tests and actual execution

The owned test module borrows helpers through module-qualified fixture modules, not imported TestCase classes or inherited discovered tests. Positive execution calls the new adapter, not a manual core composition.

Covered runtime observations include:

- Exact 17 MiB approved original, AUTHv2, formerly absent USER root; actual owned context/core/callback/clean C2 chain; live actual FD at core entry, callback, and postcleanup C2; released contexts before result; independently derived candidate/marker/revision equality; original raw files, protected sources/context, private prepared evidence, and absent ready remain pinned. Limits remain 64 MiB / 256 domains.
- Existing ready bytes preserved and meaningful shared-checker production calls in both controller prewrite phases and the new adapter pre-entry phase.
- After-yield protected raw handoff, configuration owner, reference-only endpoint, and current receipt whitespace drift rejected **before core**, with original physical pins intact. A real source-only foreign pending core journal is also rejected before A core entry.
- A different self-consistent persisted private prearm after yield is rejected before core despite independently passing the closed reader.
- Actual callback faults involving real pending B core journals in declared B and source-only B, plus protected raw handoff/configuration-owner/reference-only/current-receipt drift. Only A rolls back; B snapshots and inode identities remain intact. Callback lock/recovery fail spies surround the real active validator.
- Postcleanup raw-source, reference-only, and external-authority mutations reject success while preserving approved canonical poststate and ARMED evidence. Later adapter entry refuses, with no compensating transaction/recovery.
- Early invalid action/raw SHA/job identity/destination/assertion/version/home/action permission/changed asserted-original-copy checks; apply refuses changed original before private lookup, while explicitly authorized pristine-C1 retained-copy resume publishes only unrecorded and cannot replay ARMED state.
- Nonempty prefix, unknown transition/baseline fields, unknown caller provenance/evidence/postinventory/tree-reader/lock arguments, zero-target refusal, and generic recovery fail spies.

All test launches used a fresh scratch `HOME=USERPROFILE` set before imports, all four plugin-root/data variables unset, `PYTHONDONTWRITEBYTECODE=1`, `UV_OFFLINE=1`, `UV_CACHE_DIR=/home/sean/.cache/uv`, `TMPDIR=/home/sean/.hermes/cache/scratch`, cached `rtk uv run --no-sync`, and a 600-second timeout. The common launch was:

```sh
fixture_home=$(mktemp -d /home/sean/.hermes/cache/scratch/u01-validation-home.XXXXXX)
env -u PLUGIN_ROOT -u PLUGIN_DATA -u CLAUDE_PLUGIN_ROOT -u CLAUDE_PLUGIN_DATA \
  HOME="$fixture_home" USERPROFILE="$fixture_home" \
  PYTHONDONTWRITEBYTECODE=1 UV_OFFLINE=1 \
  UV_CACHE_DIR=/home/sean/.cache/uv TMPDIR=/home/sean/.hermes/cache/scratch \
  rtk uv run --no-sync python -m unittest discover -s tests/session-learning -p PATTERN
```

| Execution | Actual result |
| --- | --- |
| Initial test-only launch | 8 tests, 20 subtest failures and 1 fixture error, 11.679s. Missing-adapter assertions were present but borrowed lifetime cleanup also asserted no FD had been acquired; zero-target setup incorrectly passed unsupported `zero=True`. Neither fixture issue was counted as semantic evidence. |
| Corrected missing-adapter RED | 8 tests, 21 subtest failures, 11.672s; every failure explicitly identified the missing first-USER adapter, without fixture errors. |
| Adapter sequence before B shared pre-entry check — semantic RED | 8 tests, 4 failures, 29.675s. Each after-yield protected-source mutation reached the fail-on-call core boundary (`preentry reached core`), proving that controller-before-yield freshness/authority-only reads were insufficient. Other sequence cases passed. |
| Shared pre-entry check added — GREEN | 8 tests passed, 31.071s. |
| Expanded characterization controls | 12 tests, 1 expectation failure, 36.403s: source-only pending B was correctly refused earlier by full prewrite C2 (`source inventory or plan contract changed: blockers`), not the later active physical-reader message expected by the test. Corrected only that expectation. |
| Final publication module (`test_user_store_transition_publication.py`) | **12 tests passed, 36.272s**, exit 0. |
| User-store controls (`test_user_store*.py`, including unchanged C1/C2/C3a/C3b/prearm/active/owned/core/owned-execution/default importer controls) | **470 tests passed, 332.279s**, exit 0. |
| Full session-learning suite (`test_*.py`) | **842 tests passed, 388.560s**, exit 0. |

Final raw `rtk proxy git diff --check` returned exit 0 (`raw-diff-check-exit=0`). Working-tree status showed only the two owned scripts and two new owned files in addition to parent's protected AGENTS/plan/ledger changes; those protected files were not edited or staged by this implementation.

No runtime or test code was changed after the final full-suite execution. The final report and working-tree/diff diagnostics are documentation/read-only follow-up. At worker handoff, parent's independent full execution and sequential SPEC then QUALITY review remained required; the worker claimed no staging or publication acceptance.

## Parent acceptance

Parent independently executed the final isolated full suite: **842 tests passed
in 386.572s**, exit 0, with tracked raw whitespace verification also passing.
Subsequent independent static SPEC and then independent static QUALITY both
returned PASS after inspecting the actual changes, tests, binding contract and
relevant ownership/core paths. Neither reviewer ran tests, probes, imports,
benchmarks or timings. Parent/worker executions remain separately attributed;
their elapsed test durations do not establish performance acceptance.

QUALITY found no confirmed security or logic defects. Its commit suggestion is
handled by explicit task-only staging and the raw staged whitespace gate,
including both new files, which passed with exit 0 before commit;
`AGENTS.md` remains excluded. Its
deferred-scope suggestion is retained as a separate acceptance requirement:
C5/private completion, project and completed-prefix composition,
readiness/history, guarded recovery and lost-return adoption remain open.

Acceptance covers only the bounded first-USER adapter and shared fresh prewrite
factoring. It does not authorize live invocation, claim a completed migration,
establish recovery/replay or satisfy the final paired performance gates.
