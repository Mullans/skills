# U01 C3a — shared deterministic baseline preparation

## Status and scope

Implemented the authorized **limited pure C3a prerequisite** on runtime HEAD `9a1bb9d02c3fcf536cb8b710bd5a7344dc8ebe8c`. Parent verification and sequential independent SPEC/QUALITY reviews passed. This is bounded C3a acceptance, not C2 implementation or coordinator publication authority.

Owned changes:

- `plugins/mullans-productivity/skills/session-learning/scripts/session_learning_user_store_import.py`
- `plugins/mullans-productivity/skills/session-learning/scripts/session_learning.py` — only internal snapshot/projection/derived readers and their parameters
- `tests/session-learning/test_user_store_preparation.py` — new, module-qualified fixture reuse; no inherited fixture test duplication
- This new report.

No planner/C1/extensions/hooks, plan/ledger, user `AGENTS.md`, existing test module, frozen benchmark or accepted report was edited. The earlier C2 dependency report remains historical and unchanged. No staging, commit, installation, live store operation, network dependency acquisition, cleanup, coordinator publication adapter, transition token, recovery, progress, history, readiness publication or CLI was added.

## Exact internal API and data contract

Backend entry point:

```python
_prepare_domain(plan, approved, destination, *, baseline=_LIVE_BASELINE) -> dict
```

`approved` is the existing exact raw-plan SHA-256 marker input, with digest syntax validation. **This function does not prove that digest belongs to the supplied plan, authenticate external consent, or revalidate current sources/other domains.** The ordinary direct import continues to establish those bindings through its unchanged request/planner/source guards; C2 must establish them independently for transitioned jobs.

An omitted baseline is identified by a private sentinel. It selects `_capture_baseline(plan, destination)` before the same preparation algorithm. Explicit `None`, `{}`, empty/wrong container types and malformed/partial envelopes refuse; none selects fallback acquisition.

The closed in-memory baseline has exactly these keys:

```text
schema_version = exact integer 1 (not bool)
destination = exact named destination
store = exact original destination store string
files = [{path: original store-relative file path, raw: immutable bytes}, ...]
context = [{path: original root-relative context path, raw: immutable bytes | None}, ...]
```

It is not an output-inventory assertion or a persisted coordinator proof schema. Validation checks the original domain's closed fields, original inventory/context revision hashes, root kind and complete parent-directory topology, normalized confined relative paths, allowed existing layout and protocol fields. Every file entry must correspond to exactly one original pinned file with matching raw SHA; every pinned file must be supplied. Extra, missing, duplicate, wrong-domain, wrong-kind, malformed-path, non-byte and mismatched-hash entries refuse. Every original pinned context name must be supplied exactly once; an original null hash requires explicit `raw=None`, while a file hash requires exact matching bytes. Unknown fields/versions, bool versions and nonfinite plan/JSON data refuse.

**Exact absence rule:** the original inventory is a complete tree, not a caller-selected subset. Its absent root, or absence of a child name under its complete inventoried parent tree, establishes that original store path's absence. A missing *preimage for a pinned file* is always an error. The selected closed reader receives explicit `None` for absent index/catalog names and every absent pinned context name. No missing entry permits sampling the live store.

The function deep-copies the plan and converts verified preimage rows to fresh private dictionaries containing immutable bytes. Core `_ClosedSnapshotFiles` copies its map into a mapping proxy; later caller-map mutation cannot change its reads. The function returns ordinary derivation data, not an opaque validated transition or publication permission:

```text
changes: {absolute Path: production-serialized bytes | None}
marker: existing import marker v1 object
context_surfaces: deterministic complete post-context name/hash list
inventory: exact deterministic post-inventory mapping
```

`_prepare_from_baseline` is the one shared baseline-to-output algorithm. It loads original retained canonical bytes, checks real original target collisions and exact retained duplicates, applies approved payloads once, derives approved standard-pointer append bytes, renders derived data using existing production functions, and invokes the existing complete graph/projection/compatibility validator over the selected closed view. It then reuses `_marker` and `_post_inventory`; marker namespace/recipe/schema are unchanged. No output bytes or post-inventory are accepted from the caller.

The existing direct backend calls this shared preparer both before ownership and under ownership. Its public `import_domain` signature, exact-file request binding, original planner validation, current whole-source/other-domain guards, transaction validator and retry guards remain in place. The retry path still validates today's canonical state; it is not relabeled as original-baseline proof.

## Closed reader versus legacy partial overlays

Core adds internal `_ClosedSnapshotFiles` and an optional `_closed_files` reader argument through snapshot, delivery/projection and derived generation. It is distinct from existing `_surfaces`/`_derived` partial overlays:

- Closed missing key raises `ValueError`; explicit `None` means missing file and yields the existing relevant missing-projection validation outcome. It never means live fallback.
- Inactive standard instructions, active dynamic/static/workflow projections, automation target existence, index/catalog reads and no-lesson existence branches all use that same closed view.
- Closed path checks are lexical over the original pinned view, without resolving today's filesystem. Live acquisition still uses the planner's nofollow path/tree readers. Fresh physical/root identity checks remain C2/C3b responsibilities, not claims of this derivation API.
- The closed snapshot validator requires explicit complete preloaded canonical collections and the internal reader type, not an arbitrary dictionary override.
- Ordinary default live and old partial-overlay behavior is unchanged. In particular, existing import tests at lines 145–171 still assert that an empty/unrelated partial `_surfaces` mapping falls back to actual instruction files. Text-mode live projection reads retain their existing behavior.

The original live no-lesson/orphan-index refusal is explicitly preserved. A closed baseline can derive deletion of its original orphan derived files without touching disk; that lower-level derivation is not authorization to publish it. The direct live entry still refuses before mutation with `index exists without lesson records`. A new regression test caught this identity mismatch during self-review; it was fixed before final verification.

Existing metadata limits remain: readiness **1024 bytes**, project configuration **65536 bytes**, import completion **1048576 bytes**, and retrieval catalog `MAX_RETRIEVAL_BYTES` (**1048576 bytes**). Existing strict configuration/readiness/receipt/marker readers are reused. There is no new global count/file cap or truncating serialization imposed on planner-v6 canonical/context inputs; existing record compatibility, recovery evidence bounds and graph validation remain binding.

The preparer retains the existing direct single-domain import recipe, including its marker derivation for an empty target list. It does not decide coordinator zero-target progress. C2 must keep declared zero-target domains at their original exact state and later orchestration must mark them verified-no-write without publishing a needless import marker.

## Tests and observed execution

All Python/test invocations used a fresh scratch HOME/USERPROFILE **before imports**, cleared `CLAUDE_PLUGIN_ROOT`, `CLAUDE_PLUGIN_DATA`, `PLUGIN_ROOT`, `PLUGIN_DATA`, disabled bytecode, used offline cached uv and the stable scratch TMPDIR. No install or denied-command retry occurred. No benchmark or performance claim is made; unittest's own elapsed-time lines are not benchmark evidence.

Actual command structure (only scratch label, timeout and selector differed between the recorded runs):

```sh
fixture=$(mktemp -d /home/sean/.hermes/cache/scratch/u01-c3a-verified-focus.XXXXXXXX) &&
mkdir -p "$fixture/home" "$fixture/data" &&
env -u CLAUDE_PLUGIN_ROOT -u CLAUDE_PLUGIN_DATA -u PLUGIN_ROOT -u PLUGIN_DATA \
  HOME="$fixture/home" USERPROFILE="$fixture/home" \
  PYTHONDONTWRITEBYTECODE=1 UV_OFFLINE=1 UV_CACHE_DIR=/home/sean/.cache/uv \
  TMPDIR=/home/sean/.hermes/cache/scratch \
  timeout 120s rtk uv run --no-sync python -m unittest discover \
  -s tests/session-learning -p 'test_user_store_preparation.py' -v
```

Observed RED/GREEN history:

| Gate | Actual result |
| --- | --- |
| Initial new preparation selector | **1 test, FAIL**, intended assertion: `C3a closed-baseline deterministic preparation seam missing`. |
| First implemented positive | **1 test, OK**; real synthetic project transaction matched prepared canonical/derived/pointer/marker bytes and post-inventory. |
| Expanded negative run | **8 tests, FAIL**: intended explicit-None fallback defect; also one test regex expected `unsupported` while the real installed-version validator correctly said `outside installed major`. The regex was corrected to that actual intended boundary; no compatibility guard was relaxed. |
| Schema negative | **13 tests, FAIL**, intended bool-as-case-schema accepted by the new lower seam. Added exact-integer canonical schema checks before normalization/serialization. |
| Plan contract negative | **15 tests, FAIL**, intended unsupported plan version accepted by the lower seam. Added existing planner-v6 version/exact-field checks. |
| Additional live identity regression | **16 tests, FAIL**, intended legacy orphan-index refusal was lost when using the closed prospective view. Restored the live refusal without changing closed derivation or partial-overlay semantics. |
| Final preparation selector | **16 tests, OK**, exit 0. |
| Final unchanged `test_user_store_import.py` selector | **34 tests, OK**, exit 0. Includes partial-overlay, complete graph, pointer, rollback, actual transaction, retry and process-interruption controls. |
| Core controls `test_session_learning*.py` | **264 tests, OK**, exit 0, using a 300-second outer timeout. No core edits followed this run; the subsequent change was only the backend live refusal. |
| Final complete `test_*.py` discovery | **682 tests, OK**, exit 0, using a 600-second outer timeout. All code writers were stopped. |

A prior full run also passed **681 tests** before the additional live-identity test exposed the missed legacy no-lesson refusal; it is not substituted for the final 682-test result. Final focused/import/full runs used scratch labels `u01-c3a-verified-focus`, `u01-c3a-verified-import`, and `u01-c3a-verified-full`. The final import selector used the same 120-second environment/setup with `-p 'test_user_store_import.py'`; final full used the same setup with `timeout 600s` and `-p 'test_*.py'`.

New checks cover real first publication with plaintext and absent/other standard pointers; original retained inactive records; exact original duplicates; true baseline target collision despite current target deletion; continued deterministic derivation after actual import/current target presence and later canonical/context/derived edits; empty and orphan-derived zero-record baselines; malformed/empty/unprovided views; hash/path/type/domain/unknown-field/version refusals; explicit absence; installed-major compatibility and missing evidence closure; literal publication approval; nonfinite input; readiness/catalog limits; pinned nofollow live acquisition; and caller mutation after validation.

Closed-branch tests install failing spies on `Path.read_bytes`, `read_text`, `exists`, `is_symlink`, `resolve`, `stat`, `lstat`, `open`, `iterdir`, planner `_read`, and engine `_load_records`. Thus successful closed positives and intended validation negatives cannot silently use those live readers. Relevant fixture byte/directory snapshots verify preparation is read-only. Positive outputs are compared with the actual existing `import_domain` transaction, not a marker-only fabricated completion; original source inventory is checked unchanged.

## Remaining obligations and limits

- **C2 remains unimplemented and is now unblocked by C3a acceptance.** It must authenticate exact original raw bytes/digest via C1 authority, validate all original review/mapping/publication/receipt/producer-input/reference/graph decisions against original baseline records, and compare every fresh source/domain/root against its exact fixed-prefix expected state. A prepared marker/inventory/result is insufficient.
- No aggregate journal blocker subtraction, source-guard waiver, new historical family or planner schema was added. This slice does not establish owned in-flight transaction or inverse/control-state proofs.
- C3b still owns the validated-transition publication adapter and physical ownership topology. C4+ remain untouched. No process-interruption or power-loss guarantee beyond existing controls is newly claimed.
- Linux isolated functional execution is observed; native Windows/macOS behavior and hostile-rename protection are not established.
- Parent owns plan/ledger reconciliation, independent full verification, SPEC then QUALITY, and any eventual explicit-path commit.

## Independent acceptance

The parent independently executed the complete isolated standard suite: **682 tests passed in 234.470s**, exit 0, with clean whitespace verification. Independent SPEC static review traced the complete closed-baseline contract, shared preparation, core reader branches and unchanged partial-overlay controls and returned PASS. Subsequent independent QUALITY static review found no confirmed security concerns or logic defects and returned PASS. Neither reviewer reran tests or claimed the parent's execution as their own; the full parent run contains the new preparation tests and existing controls. Runtime code did not change after those reviews.

QUALITY suggested nonblocking direct repinned topology tests for invalid root kind, missing parent directories, duplicate inventory entries and unsupported directory nesting. The corresponding guards were inspected; those extra branches were not claimed as directly exercised by C3a tests. They are queued for C2's baseline-proof coverage. This acceptance establishes pure deterministic derivation only, not raw-plan authorization, transitioned-state freshness, publication, readiness, performance or full coordinator completion.
