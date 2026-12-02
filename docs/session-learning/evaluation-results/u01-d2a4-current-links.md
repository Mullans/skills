# U01-D2a4 — completed current retained associations

Status: the bounded D2a4 slice passed parent verification and sequential independent SPEC/QUALITY review. This is not migration authorization, readiness publication, performance acceptance or a released coordinator.

## Boundary and versions

Base HEAD: `1edc5004cf854af8a0c5083d6d4cac07c3ea4a92` on `feat/session-learning-retrieval-diagnostics`.

- Plan schema **5**; previous plan versions must be regenerated/reviewed.
- New current link schema **4**, disjoint from unchanged legacy-local link **2** and legacy-project link **3**.
- Ordinary canonical/manifest/guard/prepared/receipt/readiness/import-marker protocols are unchanged. No core engine, extension, hook, import backend, ledger, approved plan, frozen baseline/benchmark, or accepted report was edited by this worker.
- Four existing test assertions (migration, historical links, project origins, historical patches) required the plan-version update; no existing behavior expectations were weakened.

## Exact current protocol

A completed current handoff has exactly eight fields:

`{prepared_schema_version, project_key, canonical_binding, manifest, draft_id, draft_sha256, authority, reason}`

The existing prepared-schema-1 binding validator checks exact fields/types, deterministic operation recipe and actual canonical binding. The checkout's actual project key, wrapper key and private staging partition must all match an explicit verified `source_project_roots[partition]`. This mapping is mandatory for this new maintenance subset in both authorities, but does not change root-independent local audit/retrieval or old unknown-origin project holds. A missing handoff retains the old historical semantics; no current binding is fabricated.

Current handoff tags are exclusively `current-completed-creation-v1` and `current-completed-confirmation-v1`. The legacy tags remain exclusive to strict five-field old wrappers. The shared pure recipe recognizer admits only compatible canonical JSON creations and exact lesson confirmations: `{expected_sha256, intent: "confirm", operations: [{op: "append_provenance", value: {evidence_id, signal}}]}`. No projections, deletion, evidence patches, other intents/options/operations, usage updates, duplicate result paths or cross-type IDs are admitted. All three review reasons remain reasons, not patch intents.

An optional current historical revision must be the exact existing guard-1 object `{version, canonical_sha256, context_sha256, context_id}`. The source-context ID must match the verified checkout. Bare hashes, nulls, malformed objects, extra fields and unknown versions are refused. Old canonical/context hashes are deliberately not compared with current freshness.

The exact new link fields are:

`{link_schema_version, association, canonical_domain, canonical_directories, origin, staging_binding, draft, handoff, receipt_identity, receipt_binding, result_sources, reference_sources, review}`

Nested shapes:

- `canonical_domain`: `{authority, store, canonical_binding}`; store is the actual absolute shared-user or project canonical store.
- `canonical_directories`: list of `{path, device, inode}` identities relative to that store, including `.`.
- `origin`: `{partition, root, directory_identities}`; identities use `{path, device, inode}`.
- `staging_binding`: `{root, directory_identities}`, using the same directory identity shape.
- `draft`: `{partition, id, path, sha256, original}`; path is relative to private projects inventory.
- `handoff`: `{path, sha256, protocol, original}`, with the same path base.
- `receipt_identity`: `{canonical_domain, operation_id, manifest_fingerprint}`. This is domain-qualified normal receipt identity, not a legacy partition receipt identity.
- `receipt_binding`: `{path, sha256}`, relative to the canonical store.
- Each result/reference source: `{canonical_domain, type, id, path, sha256}`, also canonical-store-relative.
- Default `review`: `{disposition: "UNREVIEWED", reason: "", outcomes: null}`.

Only the matching `retained-user` / `retained-project` review is admitted for `retained-user-v1` / `retained-project-v1`, with a nonblank reason and exact generated `{association, result_sources, reference_sources, publication: "none"}` outcomes. No held/remapped/split/import review is permitted for already-canonical endpoints. They add no incoming legacy records or receipts. The original normal receipt is unchanged and is neither an import marker nor a new acceptance.

## Reads and backend integration

Referenced draft, wrapper, receipt, readiness and endpoint bytes use the existing descriptor-relative all-component nofollow reader with a 1 MiB bound and correctly confined relative paths. Source checkout, staging and canonical parent directory device/inode identities are pinned separately. Shared local evidence is read from the actual global user store, not through a project-only logical resolver. Per-read identity merging, final raw rereads and checkout identity rereads refuse mixed snapshots. Evidence references remain typed, signal-matched, same-domain bindings, independent of receipt result IDs. A mixed new evidence creation appears in both roles only because it really is a result.

Later compatible lesson/evidence edits can be pinned by a newly generated plan; no old draft body, lesson preimage or historical postimage is reconstructed. Current accepted-body bytes are never substituted for the pre-review draft hash.

The unchanged backend already regenerates all links during initial validation, under lock, transaction validation and retry. No forwarding change was needed. Destination journals use its existing exact owned-transaction output checks; an out-of-destination current source journal adds a separate planner blocker. Immutable current links are not discarded merely because their own already-guarded destination transaction is validating its approved different-ID additions. No new waiver was added.

## TDD and executed verification

All execution used isolated scratch HOME/USERPROFILE before imports, the four plugin routing variables cleared, bytecode disabled, offline cached uv, and stable scratch TMPDIR. Current positive fixtures use actual bundled `configure`, `save-draft`, `accept-draft` subprocesses; local fixtures first use real empty `init-user-store`. Project fixtures do not require a user-ready marker. No fabricated positive prepared envelopes or readiness bytes were used.

RED evidence:

- Initial fixture-only failures exposed unsupported init CLI arguments, invalid fixture delivery metadata, the actual acceptance response shape and draft deduplication. These were corrected before production edits.
- With real CLI creation/confirmation producers succeeding, the original planner refused the new wrappers: seven assertion failures (including both creation authorities and all confirmation variants) plus one review-helper indexing error because no link existed; 5 tests, 5.908 s. The creation failures specifically showed unresolved linkage/handoff blockers.
- Minimal new association support made the initial 5 tests pass in 7.334 s.
- A new source-equals-destination import test then exposed a real transaction-time failure: `ValueError: source history changed`, 12 tests, 18.716 s. The initial implementation discarded links while observing the destination's owned journal. Keeping association pins intact and using the unchanged destination journal/owned-output policy made all 12 pass in 19.790 s; backend code remained untouched.
- An interrupted-bookkeeping fixture initially expected an uncaught exception; the actual CLI sanitizes it to exit 1. The fixture now asserts that real exit/stderr, verifies a committed normal receipt and pending draft, and proves plan/validate remain blocking without finalization.

Final focused command:

```sh
env -u PLUGIN_ROOT -u PLUGIN_DATA -u CLAUDE_PLUGIN_ROOT -u CLAUDE_PLUGIN_DATA \
  HOME=/home/sean/.hermes/cache/scratch/d2a4-test-home \
  USERPROFILE=/home/sean/.hermes/cache/scratch/d2a4-test-home \
  TMPDIR=/home/sean/.hermes/cache/scratch PYTHONDONTWRITEBYTECODE=1 \
  UV_OFFLINE=1 UV_CACHE_DIR=/home/sean/.cache/uv \
  rtk uv run --no-sync python -m unittest discover -s tests/session-learning \
  -p 'test_user_store_current_links.py' -v
```

Result: **17 tests passed, 25.902 s**.

Final full command uses the identical environment and runner with `-p 'test_*.py'` and no `-v`.

Result: **617 tests passed, 178.785 s**. An earlier full run with the then-15-test current module also passed: 615 tests, 176.534 s. These are unittest elapsed times, not performance measurements or benchmark claims.

`git diff --check` passed. The final task changes are left unstaged/uncommitted for parent verification.

## Exercised controls

- Real local/project creation; independent existing-evidence confirmation and mixed new-evidence confirmation; all three reasons; guard present/omitted; deliberately stale historical revisions; later compatible lesson edits/removal of old provenance.
- Missing source mapping; wrong checkout/home/project key/canonical binding/authority/draft/operation; strict wrapper schema/extra fields; unsupported patch subset and canonical paths; domain-colliding operations; normal receipt filename/fingerprint/result/schema failures; immutable link/endpoint/domain/directory pins; old plan 4 refusal.
- Reference-only byte drift, missing/wrong record role/authority/signal, cross-type same-ID collision, final-file symlinks, canonical-parent/store symlinks, source checkout symlink, directory replacement and an inter-read directory swap.
- Pending wrapper without receipt; committed receipt with unfinalized pending draft (including a real CLI parser/producer interruption after canonical commit); accepted metadata with missing/wrong receipt; source/destination journals.
- Actual read-only plan and validate CLI plus API validation, with full fixture file bytes and directory inventory comparisons; no import marker/readiness publication by maintenance.
- Both local and project backend reference-only drift initially, under lock and during transaction commit with rollback; stale and freshly computed retry tokens both refuse drift; restored exact retries succeed. Separately approved different-ID additions into each same canonical source/destination succeed while original endpoint/receipt bytes remain unchanged.

## Limits and untouched surfaces

This does not authenticate immutable historical cwd/record preimages/postimages; it is the approved current-metadata trust model with separate raw pins of today's retained endpoints. It adds no recovery, finalization, cancellation, re-signing, runtime history, readiness coordinator or publication consent. Pending and unsupported states remain maintenance blockers. No live home/store actions, dependency/network/install work, performance runs, pushes or deletion of user data occurred. Previously denied probes/extractions were not retried.

## Independent acceptance

The parent independently executed the full isolated standard suite: **617 tests passed in 177.404s**, exit 0, with clean whitespace verification. Independent SPEC review then traced domain separation, source pins and exact-owned-journal handling and independently executed **17 focused tests in 26.095s**, exit 0. Subsequent independent QUALITY review found no confirmed security concerns, logic errors or regression defects. QUALITY used its own static/contextual review plus the separately attributed parent/SPEC execution evidence; it did not rerun tests. No runtime code changed after either review.

QUALITY suggested a nonblocking combined multi-current-domain regression proving that an unrelated domain's pending journal still blocks while another source-equals-destination domain commits. Existing tests cover each domain separately and the unchanged backend guards support the boundary; the combined case is explicitly queued with multidomain coordinator integration, not claimed as exercised here. This acceptance covers only the mapped-root, completed-only retained-association subset. Remaining interrupted protocols, coordinator, resume/rollback/readiness-last, final performance and release gates are still pending.
