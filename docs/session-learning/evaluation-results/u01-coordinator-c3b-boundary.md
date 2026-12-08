# U01 C3b prerequisite boundary: authority, physical ownership, transaction publication

## Decision first

**Full C3b publication cannot safely be implemented using the accepted APIs unchanged.** Two real dependencies prevent it: C1 action revalidation calls the original-state/prepared-only inspection gate, and core commit validation runs while its journal exists whereas C2 deliberately rejects every in-flight journal. Neither a fabricated `_ValidatedTransition` nor the existing aggregate blocker subtraction resolves these dependencies.

**Recommended next bounded slice:** implement/test a private phase-independent authority reader plus a **read-only** physical-topology/closed-preparation adapter. Preserve all existing public C1 and direct single-domain behavior. Then move only the necessary C4 transaction plumbing ahead of actual C3b publication: exact transaction identity supplied to the active callback, recovery-free guarded entry, and exact owned-journal/scaffolding validation. Full interruption recovery can remain C4, but any surviving journal must refuse until that recovery is implemented. Do not call this limited slice a publication implementation.

This is a technical dependency reorder within the approved design, not a request for new user policy. No canonical anchor, global writer block, permanent terminal state, new receipt family, source rewrite, or readiness change is needed. If the parent retains the original sequence without the narrow reorder, stop C3b at the read-only boundary and leave publication explicitly open.

## Inspection scope and evidence status

Inspected repository: `/home/sean/Code/skills`, branch `feat/session-learning-retrieval-diagnostics`, HEAD `ca22310c8afd984137c39c594ad0818e3c0bb6f4`. Read-only Git discovery reported only the pre-existing modified `AGENTS.md`; it was read, not changed or staged. Source references below are line numbers at that HEAD. `S/` means `plugins/mullans-productivity/skills/session-learning/scripts/`; `T/` means `tests/session-learning/`.

This report is the only task-owned write. No source/test/plan/ledger/accepted-report edit, interpreter import, fixture creation, AST/hash/compile probe, test launcher, timing, live store access, initialization/migration, installation, network request, cleanup, staging, or commit was performed. No new command denial occurred; historical denied commands were not retried. Proposed tests below are **unexecuted**, not RED/GREEN evidence. Existing report acceptance is historical context, not verification performed by this task.

## 1. Current call graph and actual proof dependencies

### C1 external assertion and prepared job

```text
coordinator.prepare_job(:395)
  validate digest/path; read actual original raw + external assertion (:402–409)
  _authorization(AUTH v2, action=apply) (:125–155)
  _ready; _plan(raw, approved, home) (:410–411)
    actual raw SHA/cap -> m.validate_plan(identity) (:225–238)
  _locations -> _bindings -> bounded provisional job (:412–417)
  private mkdir + _ownership(base), repeat original-state checks (:419–429)
  retain exact plan/auth bytes + initial bindings/readiness, inspect_job (:438–452)

coordinator.revalidate_authority(:490)
  external digest/job/home/action assertion checks (:498–509)
  inspect_job (:510)
    closed job/auth identity + independent authorized original location (:455–474)
    _plan(retained raw) -> PUBLIC m.validate_plan(identity) (:475)
    _locations + _check_bindings(initial) (:476–478)
    current readiness + exact C1-only private layout (:479–482)
    regenerate exact PREPARED sequence=0/pending-only job, compare (:483–486)
  match supplied assertion bytes to immutable retained assertion (:515–517)
  read original at AUTHORIZED path; missing/changed allowed only for
    action=resume AND retain_exact_copy_for_resume=true (:518–524)
```

C1 is correctly prepared-only today. It is not a phase-aware gate disguised as an identity reader. After first canonical publication, `_plan` reaches `validate_plan` and refuses destination drift. Even an empty-to-directory user-store scaffold is drift under `_check_bindings`: originally absent paths must remain absent (`:275–279`). Future progress/layout also fails the exact prepared envelope and C1-only layout. Therefore replacing just one call to public plan validation is insufficient.

Authorization v2 has exactly ten fields; the original path is asserted independently of `job.json`. An exact-byte alternate original does not satisfy that locator assertion. Retained-copy permission is only the specified resume exception for changed/missing bytes at that authorized original path. It does not allow an apply action to ignore original drift, bless a replacement path, or turn private metadata into external authority.

### C2 original review plus fresh committed-prefix observation

```text
m._validate_transition(actual original_raw, approved_sha, closed transition,
                       home_dir=explicit_home) (:1356–1424)
  exact bytes/hash, shared 64 MiB/256-domain bounds, original planner-v6 shape
  exact completed prefix: user, then ASCII project names
  verify C3a baselines for EVERY original destination (:1392–1399)
  _fresh_plan -> real build_plan, all sources/domains (:1400)
  _validate_original_review(original, fresh, original closed files/context)
  _prepare_domain(original, sha, name, baseline=original[name]) for targets
  completed writing domains -> deterministic derived full inventory/context
  zero-target domains -> original as-is graph/baseline, no synthetic marker
  _compare_plan_snapshot(original, fresh, expected_all_destinations) (:1421)
  immutable NamedTuple with authorization='not-granted'
```

`_compare_plan_snapshot(:1107–1113)` compares all top-level contract/source fields except the separately validated records/receipts/historical links/destinations; importantly it compares aggregate `blockers`, then the complete expected destination objects. `build_plan(:1041–1044)` records destination journal layout blockers and aggregate pending-journal blockers. Source-only retained-domain journal inspection is separate (`:1017–1024`). Thus journal presence is not merely extra bytes ignored by an inventory comparator: it changes multiple guarded observations. C2 has no owned-transaction or scaffolding input, caller fresh-snapshot override, or inverse phase.

The NamedTuple contains original bytes, approved digest, order and completed names, **not baselines or external authorization** (`:1342–1353`). A backend must receive/recheck the original baseline inputs separately; accepting the tuple's type or fields as a capability is unsound. A caller can construct one, and any real observation can become stale.

### C3a deterministic preparation

`backend._prepare_domain(:308–339)` copies the original plan, validates the closed baseline, and uses `_prepare_from_baseline(:342–406)` for canonical bytes, complete graph, derived bytes, narrow standard project-pointer append, import marker and full expected post-inventory/context. Explicit missing/empty baselines cannot fall back to live data. Omitted baseline intentionally selects live capture for the ordinary API.

`_post_inventory(:425–446)` excludes transaction metadata and allows out-of-store changes only when they are the exact approved project surfaces. Its input is derivation data, not external authority. `_marker(:48–64)` retains the existing v1 namespace/import-ID/digest/target recipe. No caller-sampled after-inventory can substitute for this derivation.

### Existing direct single-domain import

```text
backend.import_domain(:449)
  _request: exact actual file digest/plan/home/destination
  identity validate_plan + shared live preparation (:503–510)
  only then create explicitly tracked absent local-store scaffolding (:514–526)
  writer_lock(project_root OR explicit user_store) (:527)
  original request again
  guarded local COPY for exactly own root scaffold; identity validate_plan
  shared preparation again (:528–542)
  apply_file_transaction(confinement, changes, transaction_store=store,
                         validator=validate_commit) (:551–556)
    callback: request + _source_guards(... expected_inventory/context,
                                      owned_transaction=True)
              + current whole-store graph validation
  return freshly observed domain revision (:557–558)
```

This is not the C3b multi-domain path. Before writing a second domain, `validate_plan` still compares **all** destinations with their originals. Its retry branch (`:464–502`) requires a caller's exact previous domain revision, checks payloads/marker/current graph, but still compares other domains to the original and derives some data from live state. Do not repurpose that branch as original-baseline multi-domain proof or derive retry authority from today's sampled revision.

## 2. Transaction coupling: why C2 cannot simply be the callback

Core `apply_file_transaction`, `S/session_learning.py:1232–1334`, orders operations as follows:

1. Resolve confinement/journal store and call **generic `recover_transactions` first** (`:1244–1246`). This happens before normalization, before no-op detection, and without a coordinator ownership proof.
2. Normalize/filter effective changes, allocate a random UUID directory in `.transactions` (`:1247–1264`). No preselected ID or callback transaction identity exists.
3. Capture old bytes/backups; write journal schema 1 with confinement-relative paths, existence, backup name, original SHA and replacement SHA (`:1270–1294`).
4. Replace/delete every effective target in sorted order (`:1296–1303`).
5. Invoke **zero-argument** `validator()` while the journal/backups remain present (`:1305`). The validator does not run before each replacement.
6. On failure restore the applied in-memory originals; retain journal if restoration fails. Otherwise cleanup occurs in `finally`, **after** the validator (`:1308–1333`).

Generic `recover_transactions(:1337–1387)` iterates journal directories, deletes journal-less directories, reads journal/backup bytes, verifies backup hashes and restores preimages/removes originally absent targets. It does not prove exact coordinator ownership, current targets equal only the expected transaction states, absence of subsequent writers, or all other-domain/source guards. It is not a permitted coordinator resume shortcut.

Calling C2 at step 5 necessarily refuses the current journal even if every replacement is correct. Calling it only after cleanup removes the transaction's guard/rollback boundary. Catching its exception or subtracting journal strings would weaken the proof. Moving cleanup ahead of validation discards rollback evidence. Merely selecting a transaction ID does not repair these issues: the active journal and full fresh state still need exact validation, and entry must not recover foreign state first.

### Existing source-guard exception is insufficient for reuse

`backend._source_guards(:131–162)` keeps original records/receipts/history, compares every other domain with original, checks the selected domain's exact expected non-journal inventory/context, then under `owned_transaction=True` subtracts two **aggregate strings** (`:158–160`). It relies on clean locked preflight and the direct current call. It receives no journal ID/entries/backups and does not authenticate those metadata bytes. This is narrower than a global source waiver, but is **not** the positive per-domain exact-journal proof C3b/C4 need.

The same strings can originate in a different destination (`m.build_plan:1041–1044`). Exact other-domain comparison helps the direct identity path refuse such drift; the exception must not be copied into a new prefix path that weakens that comparison or filters aggregate strings before provenance is known. Required combined case: own current A journal plus foreign pending/completed B journal, and own A plus foreign source-only canonical journal. Both must refuse inside the active transaction and preserve the foreign journal bytes. Independent own-only/foreign-only tests are not a replacement for the combination.

## 3. Minimum private authority split (proposed, not implemented)

Keep `prepare_job`, `inspect_job`, `revalidate_authority`, their prepared-only contracts, layout and original-state checks unchanged. Extract common closed parsing/identity logic where useful, but do not add public `skip_checks`, arbitrary snapshot, `phase_aware=True`, or “trusted tuple” switches.

Proposed private entry:

```text
coordinator._revalidate_job_authority(
    *, home_dir, job_id, approved_plan_file_sha256,
    authorization_file, action
) -> immutable AuthorityInputs
```

Its proof is deliberately **not** current-world validation:

- Validate externally supplied digest/job/home/action before lookup; require a separate external assertion outside the private tree and all protected source/publication locations.
- Bounded nofollow/exclusive regular reads and private mode/layout checks remain mandatory. Retain shared C1/C2 raw-plan limits. Reject malformed/unknown fields before lookup or path conversion.
- Read retained raw plan, require actual exact SHA, strict original shape/home/domain set and deterministic job ID. Do not call public `validate_plan` here. This is syntax/identity only, not completed review.
- Validate retained auth v2 and supplied external auth v2 independently; require byte-for-byte equality plus the retained digest/job binding. The expected original locator comes from the supplied/retained matching assertions, never progress metadata.
- Validate private job identity fields against those immutable inputs. Readiness, physical bindings and progress are claims for their dedicated validators, not implicitly accepted because identity parses. Closed phase/layout parsing must be implemented for each supported phase; C1's prepared-only equality must not become a permissive arbitrary-progress parser. A pre-C5 version can require the existing prepared envelope even though canonical contents now have a validated prefix supplied separately.
- Check original path bytes/status using the existing action rule: apply requires exact original; resume can tolerate missing/changed original only with explicit retained-copy permission. Symlink/nonregular/other invalid input remains refusal, not permission to treat it as missing. No path substitution or normalization of a malformed identifier.
- Return immutable identity inputs (raw original bytes/digest, exact authorization bytes/digest, external assertion locator, explicit home/job/action/original locator/status). The locator is only an input for a fresh read of the independently asserted bytes, never a reusable permission token. Do not label this publication authorization in isolation; human review is asserted by the external controller, not inferred by code.

A phase-independent identity reader is justified because C2 already supplies the separate world-state gate. It does not authorize writes by itself. Every actual publication must bind **both** gates to the same raw SHA/home/job and re-read the external/retained assertions at initial, locked, transaction and retry boundaries. The private physical guard must still compare original canonical root identities; retained source pins do not waive them.

C5 will call this gate, validate its closed progress envelopes, reconstruct the original baselines from hash-verified private preimages, and require a fresh C2 check before selecting the next fixed-order domain. It then calls the private backend; the backend independently repeats authority/physical/transition checks. C5 must not pass a `job.phase`-derived permission, a current sampled revision, or a preconstructed tuple as the only proof. No loop/progress parser is implemented or authorized by this report.

## 4. Physical ownership contract and gaps

C1 `_locations(:162–222)` already rejects many normalized overlaps/nested stores, checks protected private locations and compares existing directory `(device,inode)` aliases. `_bindings/_check_bindings(:241–279)` pin existing role roots or absent paths' nearest existing parent plus scaffolding. It binds home, private operational/lock roots, legacy source root, project/checkouts/canonical/lock roles and retained stores. Preserve these foundations rather than creating a competing topology model.

They are initial prepared-state checks, not ownership of a later transaction. Physical checks to add/retain in the adapter:

- Pin home/source roots, source checkout and canonical roots independently, project roots, every existing canonical root and actual OS lock owner. Same lexical path serving several legitimate roles is allowed; distinct physical aliases, nested domains and a store inside another publication confinement are not.
- Compare existing ancestor identities as well as endpoint identities when detecting physical nesting/aliased confinement. Endpoint equality alone does not establish absence of a nested alias. Refuse symlink components and mixed root replacement; source=canonical=destination is permitted for different-ID additions in that **same named domain**, not as a second independently locked alias.
- Reject hardlinked regular authority/source/canonical/context inputs. C1 private `_read(:95–106)` checks `st_nlink == 1`; planner `_read(:54–64)`/`_tree(:67–113)` do not establish that property for every inventoried input. Do not claim C2 currently closes that gap. Carry checked descriptor metadata through fresh acquisition or a narrow physical scan and recheck at ownership/commit boundaries; do not weaken ordinary public planner semantics incidentally.
- Project publication confinement is the **project root**, since `AGENTS.md`/`CLAUDE.md` can be outside `.session-learning`. User local confinement is the user store. Compare full pinned context, not just changed pointer names. Refuse cross-domain projection collisions/overlap with canonical/private/source surfaces and all unapproved out-of-store targets.
- An initially absent local user-store root is not an error by definition. Read-only preflight records nearest-parent identity and exact prospective scaffold. Only after all external/content/topology preflight may the adapter create the approved directories, capture their actual identities, and lock the stable new canonical root. Do not rename/swap the root to acquire a different lock. Record exactly owned additions; never rewrite the reviewed plan or replace initial bindings with a freshly sampled unrestricted view.
- C2 currently cannot accept that owned scaffold as a committed prefix. Publication therefore needs a narrow private physical/transition extension for exact scaffolding too; copying the direct API's modified `guarded` plan into C2 would invalidate the original-raw contract. Before creation run ordinary C2; after creation compare only explicitly owned directories against their approved absence and all other state unchanged, then use the same constrained view during the active transaction.
- POSIX `writer_lock(:1205–1218)` locks an opened directory descriptor but yields no descriptor/binding and does not compare `fstat(fd)` with expected root identity. Path checks before/after lock acquisition alone do not directly prove which inode the helper locked if replacement happened around open. A private checked-owner context (or narrow optional internal lock-binding verification) must compare the actual locked descriptor to the expected inode before yielding. Do not open a second FD and claim it proves the first FD's identity; avoid nested acquisition.
- Hold private coordinator ownership before canonical ownership; no acquiring operational acceptance/configuration ownership underneath canonical ownership. Recheck binding/path equality before entry, during commit validation and exact-poststate retry. Existing roots remain their original inodes, including canonical roots also used as retained sources.

Quiescence is required external operational acknowledgment, not fencing of old binaries. These checks detect observed replacement/drift under cooperating locks; path-based core IO does not provide hostile concurrent rename-proof isolation. Supported guarantee remains process interruption with kernel/filesystem alive, not power/storage failure or native-host assurance.

## 5. Proposed minimum API/file ownership and dependency cut

### Safe before C4: read-only seam

```text
backend._prepare_transition_domain(
    *, original_raw, approved_plan_file_sha256, transition,
    home_dir, destination, authority_inputs, initial_bindings
) -> immutable prepared observation
```

The private caller supplies separately checked authority inputs; the adapter revalidates the external assertion through its locator rather than trusting a constructible value. It runs fresh C2 using actual raw bytes/all baselines, verifies authority identity equality, checks all physical roles/no hardlinks/projection confinement, chooses only the next domain in fixed order, and invokes shared C3a with that domain's original baseline. Return a defensive immutable description of deterministic changes, marker, full before/after inventory/context, explicit target preimages/absence and confinement/lock expectations. Return zero-target `verified-no-write` with original graph and **no** synthetic marker/transaction/scaffolding.

This API does not acquire canonical ownership, create a missing store, call `apply_file_transaction`, write private progress, recover, or report committed. Validation/preparation alone is not permission. Repeated calls resample sources/all domains; a cached result cannot authorize later work. Parent may split topology-only tests ahead of the authority extraction if that keeps the TDD slice smaller.

Expected limited ownership:

- Modify `S/session_learning_user_store_coordinator.py`: private immutable authority reader/common identity parsing only, public prepared-only controls preserved.
- Modify `S/session_learning_user_store_import.py`: read-only adapter and shared physical checks, no second derivation algorithm.
- Create `T/test_user_store_transition_import.py`: module-qualified existing fixture reuse; new tests discover only their own cases.
- Existing `T/test_user_store_coordinator.py`, `T/test_user_store_import.py`, `T/test_user_store_transitions.py`, `T/test_user_store_preparation.py`: initially unchanged controls; edit only if explicitly assigned later.
- No core transaction edit is necessary for this limited read-only deliverable. No plan/ledger/accepted-report/AGENTS ownership transfers.

### Required before real publication: narrow C4 plumbing

Proposed private backend publication entry should consume **original raw + full closed transition inputs + external assertion locator + physical bindings + exact prepared transaction evidence**, never just `_ValidatedTransition`. Derive the changes again rather than accepting caller-chosen bytes/after-inventory. On entry and under actual checked ownership, require fresh C2 for the clean committed prefix; next-domain only; all prior/other/source-only domains remain guarded.

The minimum enabling transaction work belongs explicitly to C4 (or an approved dependency-only extraction of it):

1. Strict optional internal preselected transaction ID, exclusive creation, unchanged defaults/schema for ordinary callers. Bind ID, confinement, effective normalized write set, before/after hashes and backups to the prepared job evidence; persist before canonical replacements when entering the real coordinator flow.
2. A guarded core entry that refuses **any pre-existing** journal before generic recovery can execute. Ordinary callers keep existing recovery behavior. Coordinator entry must not adopt or delete even a journal-less foreign directory. A check only after `apply_file_transaction` starts is too late. Validate before transaction-store scaffolding too.
3. Pass exact active transaction metadata/identity to a private commit-validation seam, or supply it through an equivalently tightly bound private closure created at exclusive creation. Searching `.transactions` for “the one current journal” is not proof. Keep the legacy zero-argument callback behavior for ordinary callers.
4. Extend private transition acquisition/comparison for one positively verified owned **active** journal plus exact owned scaffolding. Authenticate journal entries/backups/normalized effective targets against original beforestate and deterministic C3a outputs, including unchanged-target filtering. Validate actual complete non-journal inventory/context/marker/target digests/current graph, original review/history/source pins, every other domain and source-only journal state. Exceptions must be per-domain/provenance, not aggregate string subtraction. Keep public C2's committed-prefix-v1 no-journal contract unchanged.
5. On successful cleanup, reacquire fresh ordinary C2 with prefix advanced by exactly the selected domain and exact marker/actual target bytes. A mismatch blocks progress; it cannot be explained by a marker or sampled revision. Existing ready stays byte-identical; absent ready remains absent.

This is more than an ID parameter: ID alone does not establish the commit proof. It is still less than full C4 recovery. Until guarded recovery is implemented, every surviving journal blocks subsequent entry/resume. Do not use core's generic recovery after partial C3b, even with a matching marker. Do not promise lost-return recovery, durable progress, compensating rollback or resumability from the read-only slice or a nonrecovering publication experiment. Core's ordinary exception restoration is not coordinator rollback.

Expected enabling ownership (only after parent scopes it): `S/session_learning.py` for the narrow core/checked-lock seam; `S/session_learning_user_store_migrate.py` for a separate private exact-active/scaffold validator sharing C2's review/acquisition logic; backend/coordinator for proof binding; a dedicated transaction test module plus the new adapter tests. No public arbitrary fresh-state override or broad source/journal waiver is justified. C5 progress/loop and C6+ history/readiness/rollback/CLI remain separate.

## 6. Proposed RED boundaries and acceptance controls (not run)

Use actual isolated synthetic producers/transactions where needed, not fabricated API responses. Build digest-correct raw plans and correctly repinned structural negatives so unrelated hash/schema failures cannot mask the intended guard. Capture exact relevant bytes/directories/inodes before refused calls; assert no writes for read-only cases. Do not import another module's `TestCase` class into discovery.

| Boundary | Test to write first / required failure location |
| --- | --- |
| Authority after first commit | Real C1 preparation/external auth, original baseline capture, real existing direct first user import. Public C1 inspection/action revalidation still refuse; new private identity gate plus fresh C2 accepts only exact authorized raw prefix. No job mutation or fake progress. |
| Assertion independence | Alternate exact-byte plan plus changed job original locator; different external auth/action/home/job/digest; retained assertion substitution; false retained-copy missing/changed original; apply with original drift. Refuse before lock/scaffold/transaction. True retained-copy resume retains original asserted locator and private drift status. |
| Observation is not permission | Construct a NamedTuple or reuse a real stale observation; mutate source, pending other domain, baseline map, authorization file or context afterward. New adapter freshly refuses; no write function is called. |
| All deterministic outputs | Read-only adapter matches actual C3a bytes/marker/index/catalog/standard pointers and full post-context from original preimages even after first domain commit. Includes absent AGENTS and CLAUDE, inactive projection, retained duplicates, same-domain different-ID additions with old receipt/reference pins. No live baseline fallback. |
| Physical topology | Different lexical paths with same physical directory, physical ancestor nesting, nested stores/project confinements, project pointer overlaps, hardlinked source/canonical/context/authority files, symlink components, mixed source/canonical/project/lock root replacement. Refuse at topology boundary, not an incidental missing file. |
| Canonical root pin | Replace existing destination root with a byte-identical copy after preflight/while acquiring lock; no retained-source exemption. Verify actual locked FD matches pinned `(dev,ino)` once checked-lock seam exists. |
| Absent local root | Limited seam remains read-only and records explicit absence/nearest parent. Later enabling test proves only enumerated scaffold appears after all preflight, stable created lock inode, unchanged original raw plan, full pending-domain guards and no readiness publication. |
| Zero target | As-is original graph verified; no marker, transaction invocation, scaffold, ready or source write even when completed prefix includes the domain. |
| Existing core coupling | Instrument real callback: journal exists at invocation, all target writes precede it, cleanup follows it. Plain C2 refuses there. Preserve this characterization so callback-after-cleanup is not mistaken for a fix. |
| Guarded entry | Place valid-looking, malformed and journal-less foreign directories before private core entry. Refuse before generic recovery/normalization/target writes; snapshot foreign state unchanged. Ordinary direct/core behavior unchanged. |
| Exact own journal | Later active validator accepts only exact current transaction ID/confinement/effective file set, backups, preimage and replacement hashes. Extra journal/entry/backup, changed metadata, path escape, malformed schema, foreign ID and unowned output refuse. No arbitrary owned-afterinventory accepted. |
| Combined in-flight guard | Real own A callback plus foreign B journal (pending and completed B variants), and source-only foreign journal, all under otherwise valid prefix. Refuse within transaction; restore A's applied targets using ordinary failure handling; do not recover/clean B. Queue the actual multi-domain loop composition again for C5, not only isolated guard unit tests. |
| Guard freshness | Alter source operational bytes, original receipt/wrapper/producer hash/reference-only endpoint, retained canonical byte, other-domain inventory or whole context at pre-lock, under-lock and callback boundaries. Each refuses at the intended fresh guard; no “source=current destination” exemption. |
| Retry | Exact clean deterministic poststate may be observed read-only. Marker alone, stale/missing target/index/catalog/pointer, extra file/receipt/directory or source drift refuses. Any surviving journal refuses until C4 guarded recovery. No lost-return reconstruction claimed here. |
| Compatibility | Existing direct single-domain identity API, exact expected-revision retry, ordinary partial overlays, original planner CLI/identity checks, metadata caps, preexisting/absent readiness and original source operational bytes retain behavior. |

Execution belongs to the next parent-authorized bounded TDD slice. This report does not authorize repeating historical denied launchers, acquiring dependencies, live validation, installation or timing. Parent owns exact launcher approval, independent SPEC/QUALITY, plan/ledger reconciliation and any commit.

## Outcome

The implementable pre-C4 deliverable is **private identity/authority separation plus read-only physical/prepared adaptation**, not a writer. Actual safe publication requires the identified narrow C4 plumbing and one positively proven active-transaction/scaffold view; recovery remains fail-closed until separately implemented. The accepted C1/C2/C3a behavior need not be relaxed, original source preservation and later separate explicit receipt-backed bookkeeping remain intact, and no new user lifecycle decision is required.
