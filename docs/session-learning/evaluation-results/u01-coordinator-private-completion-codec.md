# C5.1 — pure private-completion codec and shared clean USER proof

## Outcome and scope

Implemented the C5.1 prerequisite only, against starting HEAD
`7b7c414c468b0a438f7ecc234cb2eaf3e3f33d38` (accepted runtime ancestor
`4294fb6166b604c3fff492a5d42234bba703ca92`). Changes were uncommitted at worker handoff; parent acceptance is recorded below.
This is **not private-completion acceptance**, a completion writer, a new phase,
a resume implementation, or a whole-job completion claim. C5.2 remains deferred.

Owned paths:

- `plugins/mullans-productivity/skills/session-learning/scripts/session_learning_user_store_coordinator.py`
- `plugins/mullans-productivity/skills/session-learning/scripts/session_learning_user_store_import.py`
- `tests/session-learning/test_user_store_private_completion.py` (new)
- This report (new)

No plan, ledger, AGENTS, existing test, accepted report, M/core/extension/hook,
CLI, or benchmark edits were made by this worker. The user's pre-existing
`AGENTS.md` change and the parent's ledger change remain outside this task.
No staging, commits, installation, dependency changes, network operations,
manual CLI probes, live-home mutations, or benchmark timing runs were performed.

## Pure representation

`C._derive_private_completion(prepared_raw, plan, original_job, load_blob)`
requires the blob loader explicitly. It reconstructs and compares the exact
original C1 job using existing `_job`, validates original readiness and its raw
blob when present, and invokes the accepted `_decode_prearm` rather than a
parallel prearm serializer or a live-baseline capture.

The returned object has exactly these seven fields, in this insertion order:

1. `schema_version`
2. `job_id`
3. `destination`
4. `prepared_sha256`
5. `import_id`
6. `domain_revision`
7. `poststate_sha256`

The destination is USER only. `prepared_sha256` hashes the actual prepared raw
bytes, including permitted whitespace and object-key permutations.
`poststate_sha256` hashes engine JSON bytes of the ordered clean representation
`{inventory, context_surfaces, domain_revision}`, taken from the independently
rederived C3a afterstate, not the parsed prearm's checked afterstate. The new
completion code passes the validated original baselines returned by
`_decode_prearm` back through the accepted shared `_evidence` deriver with the
original job/plan and validated destination, transaction ID, target identities
and owned rows. The revision is that deriver's existing B four-field revision.
The older decoder's signature, parsed-value return and all old consumers are
unchanged. This extra pure derivation belongs to explicit future completion
representation, not per-hook execution; no performance claim is made.

**Correction:** the original version of this paragraph overstated independent
afterstate hashing. Typed comparison accepted nested object-key permutations,
but the implementation then hashed parsed inventory rows with caller insertion
order. Rebuilding only the revision did not correct that defect. The actual
nested-after regression RED and corrected GREEN evidence appear below.

`C._decode_private_completion` uses bounded, duplicate/nonfinite-rejecting JSON
and the existing typed canonical comparison against the same pure derivation.
Unknown/missing fields, wrong references/digests/values and bool-versus-int
substitutions fail. JSON object-key order and allowed raw whitespace are not
arbitrarily restricted; the returned representation has the specified order.

The existing prepared object remains **13 fields**, with all original-domain
beforebaselines, complete candidate set, effective journal, target identities,
owned claims and blob closure unchanged. Its journal descriptor remains the
immutable PREARM descriptor with `expected_after.journal.state == 'active'`;
it is not rewritten to describe current journal existence.

Neither pure function writes a blob, snapshot, marker, completion file, job
summary or attribute, nor acquires locks or samples a canonical tree. Pure
construction proves neither current clean world nor actual ownership/provenance.
Current metadata retains the existing Option A trust assumption; it is not
claimed tamperproof or independently authenticated by a new receipt.

## Shared fresh observation and existing publication

`B._validate_clean_user_poststate` accepts only the specified locators and exact
expected prepared bytes. Before its proof it reacquires actual armed authority,
external AUTHv2, retained original raw plan, job, complete prearm and blob
closure through the existing reader. The independently read preparation must
match the invocation's expected raw bytes exactly.

The helper constructs completed `['user']` from **all persisted original
beforebaselines**, then executes ordinary public M C2 validation, physical
transition checks, whole-domain inventory/context/revision equality, exact raw
and parsed approved marker checks, the existing full-graph snapshot, and all
owned-directory/original-anchor checks. It returns only B's revision dictionary,
not a capability. It has no writer, owner, callback, tree-reader, lock-status,
view, proof or skip parameter, and takes no locks or write actions.

The existing publisher now calls this helper in place of its old postcleanup
body. Its core, prewrite checker, active callback, transaction arguments and
ownership contexts are unchanged. `published = True` remains immediately after
the real guarded core returns, inside the same outer exception boundary; both
helper failure before return and actual owning-generator `finally` failure
retain committed-but-unrecorded classification. Success still follows normal
canonical/private context exit and lock release.

The result's six keys and values remain the old observation contract:
`status='published-unrecorded'`, destination, import ID, transaction ID,
domain revision, and `job_private_state='applying-prepared'`. Private A1 remains
sequence 1 / applying / prepared. No compensating transaction is added after
journal cleanup.

## Test evidence

Every invocation used a fresh scratch HOME and USERPROFILE **before imports**,
removed all four plugin routing variables (`PLUGIN_ROOT`, `PLUGIN_DATA`,
`CLAUDE_PLUGIN_ROOT`, `CLAUDE_PLUGIN_DATA`), and set:

```text
PYTHONDONTWRITEBYTECODE=1
UV_OFFLINE=1
UV_CACHE_DIR=/home/sean/.cache/uv
TMPDIR=/home/sean/.hermes/cache/scratch
```

The runner was cached `rtk uv run --no-sync python -m unittest discover -s
tests/session-learning -p '<selector>'`, with a 600-second foreground timeout.
No concurrent test runs were used.

### Historical prefix evidence (before the SPEC correction)

The following original worker results are retained as historical prefix evidence,
not acceptance of the missed nested-afterinventory case. The parent's historical
prefix full run also passed 856 tests in 411.621s. Neither full run exercised the
new regression below.

| Stage | Selector | Actual result | Exit |
| --- | --- | --- | --- |
| Initial feature RED, before runtime edits | `test_user_store_private_completion.py` | 12 failures, all explicit missing pure derivation/shared-postproof assertions | 1 |
| First implementation run | `test_user_store_private_completion.py` | 4 subtest failures and 2 fixture errors, classified below | 1 |
| Corrected focused GREEN | `test_user_store_private_completion.py` | 12 tests, OK | 0 |
| Expanded final focused characterization | `test_user_store_private_completion.py` | 14 tests, OK | 0 |
| Unchanged actual publication controls | `test_user_store_transition_publication.py` | 12 tests, OK | 0 |
| All user-store controls | `test_user_store*.py` | 484 tests, OK | 0 |
| Final full suite | `test_*.py` | 856 tests, OK | 0 |

The first implementation-run problems were **test-fixture problems, not an
additional feature RED or evidence of a production semantic defect**: a wrapper
bypassed hydration, a source fixture lacked its observed evidence attribute,
and a refusal spy incorrectly blocked the real owning generator constructor
instead of its underlying ownership/lock/write effects. These were corrected
without weakening runtime rejection. The owner-exit case was subsequently made
stronger: it injects failure in the actual owning generator's existing final
forward-authority check, after the real shared proof and real canonical cleanup.
Additional cases that passed on their first execution are characterization,
not manufactured missing-feature REDs.

The final tests exercise:

- Independent seven-field expectations via original fixture baselines and C3a,
  exact raw SHA versus normalized hashing, complete memory blob closure, and
  positive/refused derive/decode calls under pure/read-only spies and snapshots.
- Strict fields/types, nested revision schema, duplicate/nonfinite JSON,
  completion hash/reference mismatch, candidate/order/journal/identity/owned
  and baseline-manifest changes. Nested cases repin the outer completion raw
  digest, and the changed manifest is itself rehashed, rather than relying on
  stale outer fingerprints.
- The actual 17 MiB raw authorized C1 pipeline, persisted prearm and new codec,
  with the new helper called by the actual old publisher while the real private
  and canonical contexts and actual locked FD remain live. Original raw plan
  bytes are retained in both the input and private retained copy.
- Read-only fresh proof after real publication, unchanged result and private
  evidence, context-release-before-result, whole inventory/context/marker/graph
  and owned-pin refusals, and rejection of untrusted extra capability keywords.
- Positive source-only world followed by meaning-preserving raw whitespace
  drift in producer handoff, configuration owner, reference-only source and
  current receipt, plus a real source-only pending foreign journal.
- Direct shared-helper failure and actual owner-finally failure after the real
  USER guarded transaction has cleaned its journal. A real postcleanup foreign
  transaction failure retains approved USER bytes, private A1 evidence, and
  foreign journal/bytes, with no compensating USER rollback and no ARMED retry.
- Fully hash-consistent future U2 representations, sequence-2 summaries,
  alternative valid transaction/preparation with repinned prepared and committed
  hashes, and a valid new nested owned claim under an unchanged original root.
  The latter reaches the intended armed-job-envelope semantic rejection, not a
  stale digest. Immutable ready/history/rollback/inverse fields are retained.
- A1 plus orphan `committed.json`, and A1 plus a temporary completion file:
  production readers, authorities, preparation/active adapters, clean proof,
  owning controller and old publisher refuse without locks/scaffolds/writes,
  adoption, cleanup or replay. Pure future data does not authorize production.
- Unchanged 64 MiB / 256-domain limits, 1 MiB JOB, 16 KiB AUTH and 32*PLAN
  evidence bounds; padded accepted prepared bytes are not given a new small cap.
  Existing control suites retain over-limit/type/protocol, first-USER,
  nonempty-prefix/project/zero-target and default public API controls.

### Fresh SPEC remediation: nested-afterinventory key order

The remediation worker changed only the new private-completion code in C, the
new private-completion test module, and this new report. B was not edited in
remediation; its previously uncommitted shared-proof/publication work remains.
No older codec behavior/API, old tests, M/core, plans, ledger, AGENTS or accepted
reports were changed. No new writer, phase, U2 admission or C5.2 work was added.

Root cause: `_decode_prearm` / `_derive_closed_prearm` independently derive and
compare the complete closed representation but deliberately return the parsed
value. Typed canonical equality ignores JSON object insertion order. Engine
`_json_bytes` preserves that order, so hashing the returned inventory rows was
not equivalent to hashing actual C3a-derived inventory rows. The fix reuses the
existing `_evidence` algorithm after closed validation, without sorting JSON
keys, normalizing prepared bytes, changing the hash algorithm or adding flags.

Added exactly one test method:
`PrivateCompletionTests.test_nested_prepared_after_key_order_preserves_independent_poststate_hash`.
It uses real armed prepared bytes, all in-memory persisted blobs, the original
C1 job and original fixture baselines. It requires nonempty multi-key inventory
rows, reverses keys inside those rows without changing values/list order, and
simultaneously adds whitespace/indentation. It verifies both prearms through
the production pure decoder before any completion assertion. Its independent
oracle invokes C3a from known original fixture baselines, not the parsed
caller afterinventory or either completion helper. Both derive/decode paths
must retain the independently expected import ID, domain revision and poststate
hash; each completion uses its own changed raw prepared digest. Cross-raw
stale-digest negatives remain separate. All codec calls execute under existing
pure/read-only fail spies and unchanged filesystem snapshots; original input
objects/blob maps are also preserved.

The fixture's nonempty context surfaces are ordered `[name, digest]` pairs
(`AGENTS.md`, `CLAUDE.md`), not dictionary rows. No context list permutation was
introduced. The first regression-launch attempt incorrectly asserted a JSON
key-order change for these list pairs: 1 test, 1 fixture-assertion failure,
exit 1 (0.822s). That assertion was removed **before** the actual production
RED below. This preliminary fixture mistake is not the semantic RED, and does
not reclassify or conceal the independently confirmed production defect.

All fresh launches used the same isolated environment and cached runner
specified above, serially, with a 600-second foreground timeout. The RED used
`-k test_nested_prepared_after_key_order_preserves_independent_poststate_hash`;
all GREEN/control runs used the full indicated discovery selector.

| Fresh stage | Selector | Actual result | Exit |
| --- | --- | --- | --- |
| Actual semantic RED, before fix | `test_user_store_private_completion.py` + regression `-k` | 1 test, 1 failure only at `permuted=True`: expected/actual poststate hashes differ after both prearms validate (0.879s) | 1 |
| First post-fix focused GREEN | `test_user_store_private_completion.py` | 15 tests, OK (24.501s) | 0 |
| Final focused GREEN, after local type annotation | `test_user_store_private_completion.py` | 15 tests, OK (24.059s) | 0 |
| Unchanged actual publication controls | `test_user_store_transition_publication.py` | 12 tests, OK (35.450s) | 0 |
| All user-store controls | `test_user_store*.py` | 485 tests, OK (355.524s) | 0 |
| Full suite | `test_*.py` | 857 tests, OK (411.750s) | 0 |

The added test is on the existing class; fixtures remain module-qualified and
no imported/inherited TestCase test-count inflation was introduced. The fresh
focused run also retains unchanged independent seven-field positives,
candidate-completeness refusals, the real 17 MiB authorized publication,
raw-whitespace support, typed/hash-reference controls and all U2/orphan
production refusals. Bounds remain 64 MiB / 256 domains, 1 MiB JOB, 16 KiB AUTH,
and 32*PLAN evidence, with an explicit blob loader and original readiness/C1
validation. B, production authorities/controllers and all active/publication
admission paths remain unchanged by remediation.

No runtime or test code changed after the fresh final full suite. Runner
execution results above are correctness evidence, not benchmark or performance
claims.

## Remaining gates and limits

Independent full SPEC and then QUALITY review, parent execution/verification,
ledger updates and any eventual scoped staging/commit belong to the parent.
Final `rtk proxy git diff --check` returned exit 0 with no diagnostics. This
covers tracked changes only. Untracked new files are not covered by an unstaged
Git diff check; their staged raw whitespace gate remains the parent's
responsibility. Final status contains only the four owned paths plus the
untouched user AGENTS change and parent-owned ledger change.

Production U2 acceptance, positive provenance/world admission, completion
persistence/readback and the finalizer must land together in later separately
authorized C5.2 work. No bookkeeping recovery or payload replay is added here.
Producer files are preserved. Later separately authorized receipt-backed
bookkeeping without payload reapplication is not implemented by this slice.
The existing limits remain Linux/POSIX process interruption with the kernel
and filesystem alive: no power-loss, kernel/storage failure, hostile-ancestor
rename, or native-platform guarantee is asserted.

## Parent acceptance of corrected C5.1

Parent independently executed the corrected final isolated full suite:
**857 tests passed in 411.253s**, exit 0, with tracked raw whitespace passing.
Fresh independent static SPEC re-review then passed, followed by independent
static QUALITY PASS with no security concerns, logic errors or suggestions.
Both reviewers inspected actual runtime changes, new tests/evidence and the
binding plan; neither ran tests, imports, probes, compilation, timing, network
or live-state operations. Earlier pre-fix passing suites and the original SPEC
failure remain historical evidence, not acceptance of the defective version.

Parent acceptance covers only the corrected pure seven-field codec and shared
fresh postproof extraction with old API/error/context semantics and production
U2/orphan rejection retained. C5.2 persistence/admission, completed-prefix and
project progression, readiness/history/recovery/lost-return handling and final
paired performance remain separate gates. No live invocation is authorized.
Explicit scoped staging included both new files and the raw staged whitespace
gate passed with exit 0 before commit; the protected `AGENTS.md` change remains excluded.
