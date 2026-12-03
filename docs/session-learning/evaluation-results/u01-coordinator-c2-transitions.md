# U01 coordinator C2 — dependency escalation (not implemented)

## Outcome

C2 is blocked at its prerequisite-discovery boundary. No transition API, proof schema, validated-result type, planner change, test change, canonical write, or private job mutation was made. Public planner-v6 and the accepted C1 implementation remain unchanged. This report is not RED/GREEN or acceptance evidence.

Inspected working-tree HEAD: `9a1bb9d02c3fcf536cb8b710bd5a7344dc8ebe8c`. Initial status contained only the pre-existing user `AGENTS.md` modification; it was not edited or staged.

## Concrete deterministic-preparation dependency

The proposed positive case must validate a completed domain from the original approved payloads **and original retained-record preimages**, not from today's canonical contents. The existing backend does not yet expose preparation over that baseline:

- `session_learning_user_store_import.py:163–195`, `_snapshot(plan, destination, importing=...)`, always loads retained records from the live store with `e._load_records`; importing also tests live target existence. After a first real import this cannot reconstruct the original prospective state: the imported IDs are already present and trigger `import refuses existing canonical target`. Calling the non-importing branch instead would validate today's records, not derive their approved bytes from the original baseline.
- `:73–126`, `_project_surfaces`, reads live instruction bytes. Its retry suffix check can verify a completed pointer prefix, but it is not a baseline-preimage preparation API. It does not consume the pinned original raw context bytes supplied by C2.
- `:203–224`, `_post_inventory`, is useful after deterministic changes have been established, but accepts `changes` as input and does not prove their derivation. `_marker` (`:47–63`) supplies the existing exact marker recipe, not the canonical/derived/context preparation proof.
- The current retry path (`:263–266`) renders derived outputs from live loaded lessons. Reusing it for C2 would let changed retained records become preparation inputs, contrary to the original-baseline contract.

Consequently, merely lazy-importing the backend (which would avoid the module-level import cycle) does not provide the missing baseline preparation input. Implementing a separate baseline-to-output preparer in the planner would duplicate the backend's preparation rules instead of reusing a single preparation seam. Accepting a caller's prepared inventory, current retained records, or marker alone would weaken the requested proof. No such workaround was implemented.

## Related strict-read-view limits to cover at the seam

The engine's existing partial overlay inputs must not be mistaken for a closed baseline read view:

- `session_learning.py:3781–3786,3799–3805`: an omitted instruction entry, including an explicitly empty `_surfaces` mapping, falls back to live instruction reads. Existing import characterization tests explicitly assert that behavior (`test_user_store_import.py:145–171`). C2 must reject incomplete views or adapt an exhaustive validated baseline view without changing ordinary public semantics; passing `{}` is not sufficient.
- `:4400–4406,4414–4419`: absent derived-overlay keys fall back to the live index/catalog.
- `:4430–4431`: the no-lessons branch tests live index existence even when a derived overlay is supplied.
- `:4126–4131`: `_derived_changes` also tests live derived-file existence for an empty lesson set.

These are observations from source inspection, not newly executed failing tests. They identify explicit-absence/zero-record cases that a preparation seam must handle rather than silently sampling today's state. The report does not authorize a core change; any necessary core seam requires separate parent scope approval.

## Smallest proposed dependency reorder

Parent should authorize a **limited pure C3 prerequisite**, not the C3 publication adapter or any C4+ work:

1. Extract/adapt the backend's existing preparation into one shared read-only function accepting a verified original canonical/context read view with explicit absence. Retain live acquisition as the direct single-domain caller's default; never accept unvalidated caller output inventories as proof.
2. Derive canonical target bytes, retained-plus-approved prospective records, derived bytes, approved standard-pointer bytes, exact marker, and post-inventory from that view. Preserve complete graph/projection/installed-compatibility checks, including inactive and no-lesson cases. Ordinary public identity behavior must remain unchanged.
3. Return to C2: authenticate every provided raw preimage against the original inventory/context, bind the exact externally supplied original raw-plan digest, validate all original review/source/receipt/reference guards, compare every fresh domain against its fixed-prefix expected state, and only then construct the internal validated result.

No permission is inferred from that result; C1 external authority remains separate. In-flight transactions, inverse/control transitions, publication adaptation, progress, recovery, history and readiness remain outside C2.

## Execution and remaining work

- Read-only repository discovery and source inspection completed; HEAD/status were obtained with `git status --short; git rev-parse HEAD`.
- No interpreter imports, feature RED, GREEN, focused controls, full suite, CLI, benchmark, installation, network request, migration, publication, cleanup, staging, or commit was run.
- The stop follows the delegated instruction to escalate an essential C3 deterministic-preparation seam before expansion. No prior denied command was retried and no new command denial occurred.
- All C2 acceptance criteria remain open. Parent owns the dependency decision, plan/ledger updates, independent SPEC/QUALITY and any eventual commit.
