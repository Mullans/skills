# D01/D02 diagnostic reliability

## Scope and result

Implemented D01 and characterized D02 with in-tree regressions on Linux / Python 3.14.9, starting from `1aa6e8272b279db42882cc08428f56102aa99f3b`. No commits or pushes were made by the implementation worker.

D01 adds one report field: top-level `decisions_omitted` is the sum of the existing per-event field over **validated, unexpired events in the bounded inspected tails**, before the requested event-detail limit is applied. It appears in detailed inspection, `--limit 0`, and the existing compact `activity.retrieval_diagnostics` report. It is not `event_details_omitted`, which counts whole events excluded by the response detail limit. Neither field measures failed writes or data outside the inspected tails.

D02 required no production change. Real independent spawned processes exercise existing locking, rotation, and fail-open behavior. These are bounded characterization tests, not proof of lossless collection or universal concurrency correctness.

## RED / GREEN evidence

Initial full baseline command:

```text
rtk uv run python -m unittest discover -s tests/session-learning -p 'test_*.py'
Ran 339 tests in 43.644s
OK
```

Wrote `test_summary_aggregates_omitted_decisions_across_valid_retained_events` before changing production code. The test seeds 100 candidates and invokes two hooks: each persisted event retains 20 details and omits 80; the expected aggregate is 160, independently of the event-detail limit.

Actual RED command and output:

```text
rtk uv run python -m unittest discover -s tests/session-learning -p 'test_retrieval_diagnostics.py' -k summary_aggregates
FAIL: test_summary_aggregates_omitted_decisions_across_valid_retained_events
AssertionError: 160 != None
Ran 1 test in 0.026s
FAILED (failures=1)
```

Minimal production change in `retrieval_diagnostics()`:

```python
"decisions_omitted": sum(value["decisions_omitted"] for value in events),
```

Actual GREEN with the same command:

```text
Ran 1 test in 0.031s
OK
```

Subsequent test-only additions also cover the unfiltered CLI `retrieval-diagnostics --limit 0`, compact activity, invalid/expired/future records, expired segments, missing directories, oversized records, two bounded tails, and spawned concurrent writers. D02 tests passed as characterization of existing correct behavior; no artificial RED or writer change was introduced.

## Regression design and meaningful controls

Five new tests in `tests/session-learning/test_retrieval_diagnostics.py`:

- Multi-event omission aggregate: 100 candidates/event, two events, aggregate 160, event omission 80, total decision counts 200. `limit=1`, `limit=0`, compact activity, and CLI summary agree.
- Invalid/expiry handling: valid event retained; expired and future events excluded; inconsistent omission count and malformed JSON counted invalid; expired prior segment ignored. Inspection preserves file bytes, file/directory membership, and mtimes; an absent data directory is not created.
- Bounds: two near-cap segments exceed the inspector tail budget; one oversized event is rejected; aggregate equals five omissions per valid observed event. Tail truncation is reported, total reads remain at most 524,288 bytes, and inspection leaves the tree unchanged.
- Concurrency/rotation/isolation: four independent `spawn` processes, two per project, four hook attempts each (16 total), sharing one host data directory. A four-party barrier synchronizes every attempt, with a 10-second barrier timeout; there are no test sleeps. Both project files are prefilled near the existing rotation threshold with valid fixture records marked `host=claude`; children use `host=codex`. Both projects must actually rotate, and each inspected project must retain at least one child event, so prefill alone cannot pass. Distinct project candidate counts (30 vs. 31) detect cross-project mixing. Every retained JSONL line is parsed and checked against byte/detail caps and its project's count/omission expectations. Each returned hook result must equal the corresponding noncontended baseline, and each child's hook-error recorder must remain unused. No exact retained-event count or lossless retention is asserted.
- Real lock timeout: parent holds the actual diagnostic measurement lock through completion of a separate spawned hook process. The child must still return the baseline context, make no recursive hook-error report, and leave diagnostic JSONL bytes unchanged. Read-only inspection afterward is unchanged as well. One worker / one attempt; no mocked lock or collector.

Worker result polling has a 30-second timeout; joins have 10-second timeouts. Cleanup terminates lingering children and closes process/pipe resources. Spawn targets are module-level/import-safe and use the existing engine/context fixture rather than a separate harness. Error-recorder mocks observe recursion only; hook execution, locks, persistence, rotation, and inspection are real.

Existing regression coverage remains in the focused suite for sanitized metadata (no prompts, paths, tool input, transcript/session values), disabled/enabled output equivalence, pruning on collection only, 0600 permissions where supported, silent real write failures, and actual emission semantics.

## Executed verification

Focused command:

```text
rtk uv run python -m unittest discover -s tests/session-learning -p 'test_retrieval_diagnostics.py'
```

First complete focused run: `Ran 18 tests in 0.928s`, `OK`.

Five subsequent focused repeats before the final CLI assertion: all 18 tests passed, at 0.988s, 1.017s, 0.999s, 0.930s, and 0.922s. The accompanying full run passed: `Ran 344 tests in 45.589s`, `OK`.

After adding the explicit unfiltered CLI summary assertion, five fresh focused repeats returned:

```text
FINAL FOCUSED REPEAT 1: Ran 18 tests in 1.036s — OK
FINAL FOCUSED REPEAT 2: Ran 18 tests in 1.062s — OK
FINAL FOCUSED REPEAT 3: Ran 18 tests in 1.055s — OK
FINAL FOCUSED REPEAT 4: Ran 18 tests in 1.071s — OK
FINAL FOCUSED REPEAT 5: Ran 18 tests in 1.018s — OK
```

Fresh full-suite command and result on the final code/tests:

```text
rtk uv run python -m unittest discover -s tests/session-learning -p 'test_*.py'
Ran 344 tests in 43.682s
OK
```

`git diff --check` passed. No obvious flakiness appeared in these bounded repeat runs; these timings are test durations, not hook latency measurements. Parent review and independent verification remain separate acceptance gates.

## Overhead, privacy, and boundaries

- Only the explicit `retrieval_diagnostics()` reader changes: one sum over the already validated retained event list. Existing bounded reads, validation, retention filtering, sorting, and detail slicing are unchanged. No extra directory/catalog scan or read is added by that line.
- `activity()` already called `retrieval_diagnostics(limit=0)`; the new aggregate therefore appears there without a new callsite or scan.
- The hook path, decision collector, serialization/event schema, persistence, locking, rotation, and hook output are unchanged. No new model calls, hook context, event data, dependencies, or background work are introduced. Spawn tests verify actual hook-output equality under both normal contention and forced measurement-lock timeout.
- All fixtures are temporary synthetic stores under the configured temporary directory. No real project data is inspected or changed; ZA4Mods is untouched. Metadata sanitization remains unchanged.
- Limits remain two project-hashed 1,000,000-byte segments, at most 8,192 bytes per event, 20 candidate details, 262,144 inspector bytes per segment / 524,288 total, 30-day retention, and the existing 50 ms measurement-lock wait setting. No claim is made that wall-clock completion is strictly 50 ms under arbitrary scheduling.
- This run validates Linux only. Spawn is chosen for import/process portability, but native Windows locking, replacement, filesystem, and scheduling behavior remains unvalidated. No native Windows acceptance is claimed.
- The E00 benchmark runner and saved JSON/Markdown are unchanged historical accepted artifacts. D01 changes a runtime source file; this result does **not** claim the E00 runtime hash still identifies the current runtime. No E00 timing rebaseline or semantic/optimization work was performed.

## Files and recommendation

Changed runtime: `plugins/mullans-productivity/skills/session-learning/scripts/session_learning_extensions.py` (one report field only).

Changed operational references: `configuration-and-activity.md` and `reflection.md` under the same skill's `references/` directory (aggregate interpretation only).

Changed maintainer tests: `tests/session-learning/test_retrieval_diagnostics.py`.

Created this maintainer evidence document outside the distributable skill. The preexisting `AGENTS.md` change and parent-owned evaluation-ledger edits were neither edited nor staged by this worker. Engine, benchmark, U01/user-store, semantic behavior, and optimization are out of scope and unchanged.

Acceptance: independent specification review passed (18 focused tests in 1.088s), followed by independent quality approval (18 in 1.033s), with no blocking issues or material nonblocking findings. Parent independently ran the full suite: **344 tests passed in 45.019s**, with `git diff --check` passing. Retain D01/D02 and proceed to the already approved narrow C01 rebuild validation; no user-store, semantic, or optimization changes are implied. No material blocker or new user decision was encountered.
