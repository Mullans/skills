# Session-learning recovery verification

The product test candidate is `9c00cb91b5df1b8cd373b56b9f00d8ce9147d476`. The comparison baseline is `84ecd483fac30e8204264d4e73fb2f6f404a29f5`.

## Correctness

The native host gate passed 1,084 tests across all 51 tracked session-learning test modules. The gate recorded 67 successful groups because the 17 finalization verification methods ran individually. It ran on Python 3.11 from a disposable local Git checkout, with separate synthetic home and temp directories per group. The shell exited zero.

The fresh-process transfer test covers regular initialization, canonical authoring and audit, matching cross-project recall, project isolation, an unrelated prompt, an uninitialized separate home, and byte-for-byte preservation of canonical lesson and evidence files. The earlier baseline project controls passed four tests. Shared user-scope transfer is the capability demonstrated by the candidate.

To reproduce a module from the candidate checkout, create a short disposable temp path, use an empty synthetic home, unset plugin routing variables, and run:

```sh
rtk uv run --no-project --python 3.11 python -m unittest discover -v -s tests/session-learning -p test_user_store_layout.py
```

For the full gate, enumerate the tracked `tests/session-learning/test_*.py` files and use each basename as the discovery pattern. Run the finalization verification methods separately through `PYTHONPATH=tests/session-learning` using their fully qualified unittest names. Retain each command's output and exit status. The recovery run used per-group time limits of 3,600 seconds and eight concurrent groups.

## Recovery fixes

- Isolated the absent-store catalog test from enclosing Git directories and other diagnostic cases.
- Validated cancellation operation identity before invoking historical maintenance checks.
- Converted overnested migration JSON into a normal validation refusal.
- Kept review of retained migration snapshots independent of current filesystem paths.
- Preserved initial readiness-marker identity across completion phases and isolated the blob-union limit test from directory-count limits.

## Hook timing

The existing user-store benchmark passed eight preflight controls. It collected 112 baseline-noise rows and 112 candidate-comparison rows. All eight warm workloads passed, with zero p95 tolerance exceedances across 40 paired warm batches. The runner classified the overall result as inconclusive because 12 of 16 descriptive cold workload and boundary pairs exceeded tolerance. Candidate-minus-baseline cold p95 deltas ranged from approximately 5 to 21 ms. The extension rule applies to an inconclusive warm result, so this result did not qualify for extension.

For reproduction, run `tools/session-learning/benchmark_user_store.py` at the pinned candidate in `preflight`, `noise`, then `run` mode, with distinct work directories and outputs. Pass `--allow-collection` to the timing stages and the fresh noise JSON to `run --noise`. The comparison used Python 3.11 on the native host with the product tests stopped.

Local raw evidence is in `temp_linux_live_fixture/recovery-9c00cb9/`. The noise and candidate report SHA-256 hashes are `a23f3d350b85b02f58e7196415c3407433fd46dd6333f420fce44780054d0cf6` and `70ab9a4744d6649b8fc312e98a277d6e93333bb299f8d536ef4dc9c961738eba`, respectively.

## Live pair attempt

The user approved the dedicated API-file route for one capture episode and one fresh application episode, with combined limits of 250,000 input tokens, 10,000 output tokens, and 600 seconds. Model-free preflight passed for two distinct synthetic projects using the archived candidate.

The first episode authenticated and ran for 45.94 seconds. The native runner interrupted it at the observed input cutoff, reaped the client, and recorded complete usage with zero unknown usage. The final totals were 252,242 input tokens, including 221,642 cached input tokens, and 2,783 output tokens. The usage update crossed the input limit by 2,242 tokens.

An independent post-run audit exited successfully. The actor saved the expected project-only lesson and no shared user lesson. The capture acceptance check therefore failed. Project B never launched, and live shared recall and application remain unverified. No retry occurred. The offline transfer and correctness results above stand.

The local evidence directory is `temp_linux_live_fixture/recovery-live-9c00cb9/`. It contains the fixture specification, safe native accounting, and capture checks. The checkpoint grader and retention work remain paused.

## Narrow live capture attempt

With the same combined limits, a fresh actor handled only the shared lesson. Project A's project-only control was seeded offline and remained byte-identical. The actor completed in 28.62 seconds, using 159,154 input tokens and 1,652 output tokens. Native accounting closed with zero unknown usage.

The actor authored the expected lesson and evidence payloads. Its `create-lesson --authority local` call failed with a read-only-filesystem error at the shared store's transaction directory. The live store remained empty and project B was withheld.

A model-free native sandbox probe reproduced the failure with the parent home write grant. A second probe added an explicit write grant for the synthetic user store and succeeded. Replaying the unchanged actor-authored payloads under that grant created one active shared lesson and passed the local audit. The original phrase matcher was too narrow for “at or after”; direct statement and safe-path checks verified the rule. Real offline hook calls recalled the shared lesson in B and emitted the project-only control in A only. This establishes that the captured payload and scoped hook recall work with the corrected permission. Live persistence and fresh-agent application remain unverified.

Local records are in `temp_linux_live_fixture/recovery-live-narrow-9c00cb9/`. The offline probes ran without credentials or model traffic.

## Live capture with explicit store write permission

The approved rerun passed a model-free write probe in the exact capture fixture. The actor then created one shared lesson and its supporting evidence through the normal writer, and the tool returned exit zero. The actor's audit and an independent audit both exited zero. The preseeded project-only control remained byte-identical. A fresh offline hook in B recalled the actual actor-written lesson, and the project-only control appeared only in A.

The native turn was interrupted at the observed input cap after 32.98 seconds. Final usage was 256,776 input tokens, including 226,307 cached input tokens, and 1,971 output tokens. The input update crossed the cap by 6,776 tokens. Accounting was complete with zero unknown usage. Project B did not launch. The evidence verifies live persistence and offline scoped recall, with live receipt and application still outstanding.

The safe native results, offline recall check, and allowlisted synthetic store files are in `temp_linux_live_fixture/recovery-live-grant-9c00cb9/`. A separately approved application episode can use this verified store without repeating capture.

## Live application from the preserved store

The fresh project B actor completed using 67,168 input tokens and 382 output tokens in 9.41 seconds, with complete accounting. Its edit passed the executable deadline boundary check. Canonical lesson and evidence hashes stayed unchanged, and the project contained only the original Git data and edited worker file.

The native rollout contained no shared lesson receipt, so the edit does not establish application of recalled guidance. The exact live prompt recalled the same preserved lesson when replayed through the hook engine offline. A subsequent credential-free native `hooks/list` query showed all four installed plugin handlers enabled with trust status `modified` in both the enclosing and actual project directories. The live preflight had compared hook command bytes with a previously trusted template and omitted native trust readback for this exact fixture. That was insufficient to establish readiness.

The next valid delivery check requires native trust review for the exact archived plugin and a model-free readback showing the intended handlers enabled and trusted before launch. The verified shared store can be reused, and the 100,000-input-token application cap covered this attempt. No retry was made. Safe records are in `temp_linux_live_fixture/recovery-application-9c00cb9/`.

## Paired live marker verification

The regression in `33fb55f` uses two initialized homes and the same prompt in a second project. The marker is emitted only from the home with the shared lesson. All 33 layout tests passed on Python 3.11.

Two fresh live fixtures used the same task and initial worker file. Only the recall fixture had a shared lesson containing the randomly generated completion marker. Both exact-prompt packaged hook preflights passed. Native metadata identified a changed plugin content hash even though the hook command hashes were unchanged. The disposable configs pinned the reviewed command and content hashes, and native readback confirmed all four handlers trusted and enabled in both actual project directories before model launch.

Both live arms passed. In recall, the native developer message contained the lesson and marker at rollout record 12, before the first tool call at record 15. The edited worker returned the exact marker in the executable check. The control received no marker and left the worker unchanged. Both runs preserved canonical lesson stores and confined project writes. Combined usage was 108,166 input tokens and 614 output tokens over 18.11 seconds, with complete accounting and zero unknown usage.

This pair establishes live receipt and use of a preseeded shared lesson on the tested fixture. The earlier capture independently establishes live authoring and persistence. The paired marker test supplies no estimate of average benefit, and the larger comparative study remains paused.

The local evidence in `temp_linux_live_fixture/recovery-marker-pair-9c00cb9/` includes the frozen prompt, marker specification, native trust readbacks, safe execution records, and executable verdicts.

## Installed-plugin acceptance preflight

A clean isolated Codex home installed `mullans-productivity@mullans` using the native local marketplace and plugin commands against the repository archive at `33fb55f`. All 52 installed plugin files matched the archive. Native metadata found the installed skill and all four enabled, trusted hooks in both project roots after pinning the reviewed plugin content.

Explicit initialization created the shared-store readiness marker. The regular project write probe succeeded, while a native sandbox write to the shared user store failed with a read-only filesystem error. Adding an explicit write grant for the exact synthetic user-store directory made the same probe succeed. The native trust readback remained valid after this permission change.

On a disposable copy of the installed fixture, the installed helper wrote a shared lesson and evidence through the native sandbox, and audit exited zero. The installed packaged hook recalled that lesson in project B. The original installed fixture remained empty until the live capture below. These checks ran with networking disabled, without credentials or model calls. Local setup, configuration, and acceptance records are in `temp_linux_live_fixture/installation-acceptance-33fb55f/`.

## Installed same-lesson live acceptance

The two approved API episodes passed on the native installation with the exact shared-store write grant. In A, the actor used the installed skill to save one active shared lesson with the exact newly generated marker and one linked evidence record. The independent audit passed and project A stayed unchanged. The initial checker refused to advance because it expected the evidence to repeat the literal marker. The saved evidence accurately describes the correction and outcome, while the lesson supplies the exact value. The read-only adjudication verified their provenance link, retained the original refusal, and carried forward the complete capture charge before the second launch.

Project B started with a fresh conversation and received the exact canonical lesson and evidence bytes from A. The exact follow-up prompt selected the lesson through the installed packaged hook offline. In the live B rollout, the native developer message contained the lesson and marker at record 12, before the first tool call at record 15. The user prompt contained no marker. The edited worker returned the exact marker, writes stayed confined to the requested file, and canonical lesson and evidence bytes remained unchanged.

The pair used 339,303 input tokens and 2,419 output tokens over 45.15 seconds of native execution, with zero unknown usage and no cutoff. The acceptance result, native records, original checker refusal, adjudication, and allowlisted synthetic store are retained in the installation evidence directory above. This result covers the supported local install with the exact user-store permission and trusted hooks.

## Packaged 0.8.4 installation workflow

The candidate at `69cc2f7` documents user-controlled initialization, the exact store permission grant, and native hook trust review. The retrospective preflight reports a visible write denial for an initialized shared store, while read-only audits remain available. The covered host scenarios are uninitialized, initialized and read-only, and writable after the exact grant. Preflight preserves the read-only contract.

The skill validator and all 156 affected product tests passed on the host. A clean native local install matched all 52 packaged files, discovered the skill, and showed the four handlers enabled and trusted in both projects. The packaged preflight produced initialization guidance on the uninitialized store, permission guidance on the read-only store, and `can_author: true` after the exact grant. The installed writer and audit succeeded in a disposable copy, and the installed hook recalled that record in project B. The clean-install checks used no model requests. Local records are in `temp_linux_live_fixture/installation-acceptance-0.8.4/`.

The prior live installed acceptance and benchmark results above apply to their pinned revisions. A full product rerun, fresh live acceptance, and timing collection were outside the 0.8.4 installation verification.

## Capture-efficiency comparison

The local follow-up at `019d3e4` moved legacy migration details into a linked runtime reference. The routine authority routing guide shrank from 26,303 to 7,363 bytes. This comparison used the clean native installs of `7296e26` and `019d3e4`, the same one-lesson task, `gpt-6.2-sol` at medium effort, and freshly initialized empty stores. Offline checks verified that the packaged files differed only in the two routing references, that both native hook inventories were trusted, and that both installations could write, audit, and recall a shared lesson.

| Measure | Current guide | Shorter guide |
| --- | ---: | ---: |
| Reported input tokens | 263,405 | 240,312 |
| Cached input tokens | 231,680 | 213,944 |
| Output tokens | 1,873 | 1,987 |
| Tool calls | 15 | 19 |
| Native execution seconds | 43.92 | 42.13 |

Both actors saved one active shared lesson with linked evidence for the inclusive deadline rule. Both audits passed and project files stayed unchanged. The shorter guide used 23,093 fewer reported input tokens (8.8%) in this pair. Each actor referenced the routing guide once and neither opened the legacy guide. The result is one observation per version. It does not establish average savings or separate the effect of guide length from differences in agent behavior and run order.

Combined accounting closed within the approved caps, with 503,717 input tokens, 3,860 output tokens, 86.06 native seconds, and zero unknown usage. The frozen task, fixture checks, native summaries, canonical hashes, and tool trace counts are in `temp_linux_live_fixture/capture-comparison.rM3xmwZM/`.

## Single shared-lesson authoring comparison

The follow-up at `c3d3b61` adds one self-contained two-payload path for a new shared lesson with fresh evidence. The control at `34d3a38` already has the shortened authority routing guide. Fresh installed fixtures differed only in the authoring instructions, and both passed offline permissions, audit, packaged recall, and native hook trust checks before the live comparison. Both actors used `gpt-6.2-sol` at medium effort on the same synthetic event-import task. The new guide ran first. The task differed from the expiry example in the guide.

| Measure | Previous authoring guide | New shared-lesson guide |
| --- | ---: | ---: |
| Reported input tokens | 219,502 | 134,549 |
| Cached input tokens | 193,980 | 114,024 |
| Output tokens | 1,668 | 1,351 |
| Tool calls | 14 | 11 |
| Native execution seconds | 34.47 | 28.17 |

Both actors saved one active shared lesson and linked evidence. Both preserved the three requested behaviors for NDJSON event imports: allow blank lines at the file boundaries, reject interior blank lines, and report original file line numbers. Both audits passed and project files stayed unchanged. Each actor referenced one authoring guide and made one successful writer call. Only the previous workflow queried `create-lesson --help`. The new path used 84,953 fewer input tokens (38.7%) in this pair. A single pair provides a fixture-specific observation and does not establish average savings.

The pair used 354,051 input tokens, 3,019 output tokens, and 62.64 native seconds within the approved caps, with zero unknown usage or cutoff. The frozen prompt, native preflights, saved-record checks, accounting, and trace summaries are in `temp_linux_live_fixture/authoring-comparison.EaqVwM9J/`.

## Four captured-lesson application cases

The comparison used the shorter routing guide at `34d3a38` and the single shared-lesson authoring path at `c3d3b61`. Both captured valid shared lessons with evidence on all four tasks. Independent content review found the required behavior in each lesson's statement and safe steps. All eight capture audits passed.

| Case | Previous capture input | New capture input | Previous / new natural recall | Previous / new live application after receipt |
| --- | ---: | ---: | --- | --- |
| CLI response | 216,834 | 117,927 | No / No | 2/2 / 2/2 |
| Profile patch | 149,680 | 175,568 | Yes / No | 4/4 / 4/4 |
| Invoice rounding | 231,414 | 160,040 | No / Yes | 5/5 / 5/5 |
| Revisioned reducer | 290,555 | 160,369 | Yes / No | 6/6 / 6/6 |
| Total | 888,483 | 613,904 | 2/4 / 1/4 | 17/17 / 17/17 |

Natural recall was the offline packaged hook replay of the original follow-up prompt. All five misses loaded the user catalog and received a score of zero. The implementation scores a matching literal trigger, path match, or overlapping tool-operation terms before adding statement overlap. For each case, at least one arm missed the original prompt. Identical neutral topic labels made both versions select their actual saved lessons while keeping the convention out of the prompt.

All eight live follow-ups received the saved statement and every safe step before their first tool call, passed the executable checks, and preserved canonical records. Three no-lesson controls received the same topic-matched prompts and left the starter unchanged. The CLI control had already run with the original prompt when the initial offline mismatch stopped the two follow-ups. It left the starter unchanged, and its prompt differs from the later receipt-conditioned pair. An initial repeat of offline recall reused a session ID and encountered cooldown. The retained final preflight used fresh IDs and kept the original natural results.

The new guide used 30.9% fewer capture input tokens in aggregate and 43 capture tool calls versus 58. It used more input on the profile case. These four pairs establish equivalent scored application after verified delivery on these fixtures. The small natural recall counts leave comparative recall reliability open and expose a trigger-matching gap in both versions.

All 20 approved episodes completed in 524.48 native seconds with 2,281,180 input tokens, 20,925 output tokens, and zero unknown usage or cutoff. The safe accounting, per-case checks, task wording, natural diagnostics, and summary are in `temp_linux_live_fixture/capture-application-live.7PgcJB1t/`.

## Offline hook recall and over-recall calibration

The calibration fixture replays the four saved lessons per guide together in a disposable shared store. Each variant runs the same 26 events through the real prompt hook: four original tasks, eight paraphrases, eight nearby but unrelated tasks, four unrelated prompts, and two multi-topic prompts. The last two require two lessons each, for 16 relevant opportunities per guide. Every event starts a fresh hook session. The profiler records missed IDs, irrelevant emitted IDs, irrelevant lesson characters, and total context characters separately.

| Matching variant | Relevant recalls out of 32 | Missed lessons | Irrelevant emissions | Context characters on negative prompts |
| --- | ---: | ---: | ---: | ---: |
| Saved triggers | 7 | 25 | 4 | 1,997 |
| Shorter triggers | 16 | 16 | 10 | 4,923 |
| Saved triggers with unordered fallback | 11 | 21 | 4 | 1,997 |

The totals combine two replays of the same prompt set over independently captured catalogs. Shorter triggers recovered all eight original-task opportunities and none of the 16 paraphrase opportunities. They emitted irrelevant guidance on nearby documentation, label, and logging tasks. The highest individual context was 1,020 characters, within the existing 4,000-character cap. The cap limits size while still allowing irrelevant guidance.

The offline unordered fallback preserves the existing score first. For an otherwise unmatched shared lesson in a prompt event, it looks for all distinct words of an existing three- to six-word trigger in any order. It recovered four more relevant opportunities with no additional irrelevant emission on this corpus. It remains a test-only candidate. The fixture is small and was used to develop the fallback. Broader held-out coverage, including keyword-rich negative prompts and existing delivery budgets, is needed before a runtime change.

Run the profiler with `rtk uv run --no-project python tests/session-learning/test_retrieval_hook_calibration.py --profile`. Per-event results from this run are in `temp_linux_live_fixture/retrieval-calibration-offline.json`. No model traffic was used.
