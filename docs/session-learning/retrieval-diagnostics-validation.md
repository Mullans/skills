# Retrieval Diagnostics Validation

Maintainer-only record of implementation and parent verification.

## Test-first evidence

All commands below ran from the repository root with test temporary directories using the environment's `TMPDIR`.

1. **Before production edits:** `rtk uv run python -m unittest discover -s tests/session-learning -q` → `Ran 283 tests in 30.622s`, `OK`.
2. Added the first seven diagnostic tests, then ran `rtk uv run python -m unittest discover -s tests/session-learning -p test_retrieval_diagnostics.py -v` → `Ran 7 tests in 0.079s`, `FAILED (errors=7)`. Expected missing-feature failures were absent inspection/recording APIs and no diagnostic file (`AttributeError`/`StopIteration`), not syntax/import failures.
3. Implemented collection/inspection and selection instrumentation, then the same command → `Ran 7 tests in 0.128s`, `OK`.
4. Added CLI/configuration, active-file expiry, relevant-detail priority, and malformed-file/write-failure tests. The focused command → `Ran 11 tests in 0.260s`, `FAILED (failures=3)`: CLI unrecognized, expired bytes retained, threshold nonmatches hiding cooldown detail. Implemented those missing behaviors → `Ran 11 tests in 0.379s`, `OK`; concurrent repository suite → `Ran 304 tests in 32.972s`, `OK`.
5. Added failed-hook emission-accounting and tool-input/privacy checks. Focused run → `Ran 13 tests in 0.367s`, `FAILED (failures=1)`: diagnostic emission was recorded before state-save failure caused an empty hook return. Moved diagnostic persistence after successful state save. Focused run → `Ran 13 tests in 0.427s`, `OK`; full session-learning suite → `Ran 306 tests in 30.771s`, `OK`.
6. Strengthened the diagnostic-failure assertion to verify no recursive hook-error calls or error directories. Final focused run → `Ran 13 tests in 0.406s`, `OK`. `git diff --check` passed. Direct CLI smoke check `uv run python plugins/mullans-productivity/skills/session-learning/scripts/session_learning.py retrieval-diagnostics --help` printed the new read-only command with `--root`, `--home-dir`, `--data-dir`, and `--limit`.

The full-suite totals above include concurrently added corpus tests owned by another agent; this change owns 13 diagnostics tests, not the corpus or semantic assessment. No commits, pushes, embeddings, network calls, or new dependencies were added by this implementation.

## Contracts covered

- Prompt and tool-event metadata never includes raw prompt/tool/transcript/path/session data or lesson text; canonical catalog bytes remain unchanged.
- Enabled/disabled diagnostics return identical advisory hook output; activity auditing can be disabled independently.
- Actual returned lesson identities vs. cooldown, static visibility, explicit equivalence, score threshold, and count/character budgets.
- Catalog/configuration fingerprints change with loaded retrieval view/settings; compact re-emission is labeled replay rather than newly scored retrieval.
- Exact all-candidate reason counts survive the 20-detail cap; relevant suppressions precede zero-score nonmatches.
- 8,192-byte event cap; 1,000,000-byte current/prior rotation; 0600 file permissions on POSIX; 30-day stale/active-segment expiry; 524,288-byte inspection bound and tail-truncation disclosure.
- Diagnostic writer permission errors and unexpected collector failures do not suppress guidance or recursively log errors. Hook state-save failures do not leave false emission events.
- Inspection does not write, prune, or create missing directories; malformed records are excluded with coverage counters. Activity uses the summary, not per-event context.
- Real CLI inspection/configuration toggle exercised through subprocesses, not only direct function calls.

## Defaults and limits

- `retrieval_diagnostics_enabled: true`; independent `configure --diagnostics on|off` supports project overrides or personal defaults (`--scope user`).
- Two files per project/data directory, maximum 1,000,000 bytes each (2 MB total); maximum 8,192 bytes/event and 20 candidate identity details/event.
- Writer lock timeout 50 ms; failures silently lose telemetry coverage.
- Thirty-day segment expiry, checked on next enabled collection. Whole-segment deletion may drop newer neighboring records; idle/disabled data is not physically pruned until collection resumes.
- Inspector reads at most 262,144 bytes per segment, 524,288 total. Latest 20 events by default; `--limit 0..100`; zero returns summary only. Counts describe valid retained tails, not complete session history.
- Retrieval algorithm remains unchanged: threshold 25, cooldown 5 user prompts, at most 3 lessons/event and 4,000 context characters by existing defaults. Static visibility and compact/resume entries are not scored (stored score 0).

## Parent verification and diagnostic overhead

The parent independently ran `rtk uv run python -m unittest discover -s tests/session-learning -p 'test_*.py'`: **306 tests passed in 33.084 seconds**. It also exercised the new CLI help, reran the exploratory corpus report (6/6 direct targets, 0/6 deliberately adversarial paraphrases), checked `git diff --check`, and confirmed no tracked or untracked changes in the ZA4Mods source checkout.

A separate alternating on/off microbenchmark used a disposable copy of ZA4Mods with its catalog rebuilt, 71 active lessons, activity disabled, a fresh session identity and unrelated prompt for each event, five warmups and 100 samples per flag. It measured warm in-process hook time, excluding launcher/process startup, model calls, and configuration-file writes:

| Diagnostics | Median ms | p95 ms |
| --- | ---: | ---: |
| Off | 6.129 | 6.404 |
| On | 7.166 | 7.547 |

Median difference: **1.037 ms** on this host/run. This is an observation, not a latency guarantee or a benchmark of contended locks, rotation, cold startup, large stores, or native Windows. The copied source store remained untouched. The local probe and output are `/home/sean/.hermes/cache/scratch/benchmark_retrieval_diagnostics.py` and `.json`; scratch artifacts may be pruned.

## Review limits

Independent review passed with no blocking defects. The reviewer independently ran the 23 retrieval-focused tests, reproduced the ZA4Mods inventory, and exercised eight concurrent writers with reduced rotation limits: retained segments remained bounded and parseable, and inspection under a different project root returned no events. That disposable probe establishes retained integrity/isolation, not lossless collection; committed rotation tests remain sequential. Nonblocking follow-ups are aggregate candidate-detail omission counts in summary-only reports and permanent concurrent-writer/isolation regression coverage.

No claim is made about native Windows permissions, host receipt, lesson application/helpfulness, or semantic recall. The existing performance checks passed; the microbenchmark above is narrower than production end-to-end latency. Bounded segment/tail retention, detail omissions, disabled collection, and fail-open write loss are explicit coverage limits, not zero exposure or ineffectiveness findings. Reference defaults were informed by the parent's primary-source review of Mnemosyne `recall_provenance.py`; unlike that source's optional query-prefix logging, this implementation defaults on but retains metadata only.
