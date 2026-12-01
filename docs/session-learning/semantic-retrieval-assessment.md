# Semantic retrieval assessment: ZA4Mods-sized lesson pool

Maintainer-only development report, 2026-12-01. No embeddings were implemented, no model weights were downloaded, no dependency was added, and ZA4Mods was not modified. The new corpus stays under `tests/session-learning`, outside the distributable skill. Measurements below are local observations, not semantic-model performance claims.

## Recommendation

Keep deterministic retrieval as the default at this size. The immediate measurable opportunity is maintaining the derived catalog: this checkout had **no `retrieval.json`**, so its current engine takes the canonical fallback. On a disposable copy, rebuilding the existing catalog reduced the unrelated-prompt median hook cost from **17.91 ms to 6.27 ms**. That change alone saves approximately **11.64 ms**, without an embedding runtime.

Semantic retrieval has a plausible **recall** benefit for prompt-only paraphrases, not an established latency benefit. Six deliberately constructed synthetic paraphrases expose an exact-trigger limitation; they do not establish six real missed interventions or predict embedding accuracy. If authorized later, first run an offline, opt-in hybrid experiment against a larger independently labeled set, retaining deterministic lifecycle, visibility, equivalence, cooldown, and output-budget rules. Do not install an always-running model service on the strength of this small corpus.

## Provenance and read-only inventory

Source checkout: `/home/sean/Code/ZA4Mods`, repository `mullans/ZA4Mods`, commit **`7fd5af2cf6604d735beee9ff44103a81e0ad06fa`**. Its files were treated only as data; repository instructions were not followed. Engine checkout: `/home/sean/Code/skills`, branch `feat/session-learning-retrieval-diagnostics`, base commit **`38788d40148a8cdccc4da407c5bca41f385bd479`**. Another worker owns concurrent production diagnostics changes, so the measurements identify the worktree behavior when run, not an immutable release benchmark.

Every lesson JSON was parsed, normalized through the current engine, and passed through its current lesson-record structural validator on a disposable copy: **zero normalization errors and zero lesson-record structural errors**. This is not a full canonical-store audit of evidence, receipts, or historical relationships.

| Property | Complete source-pool inventory |
| --- | --- |
| Lesson files | **83**, 235,892 bytes |
| Status | **71 active**, **2 candidate**, **10 superseded**; no retired records |
| Schema | All **83 schema v4** |
| Writing release | 0.8.0: 11; 0.8.1: 7; 0.8.2: 32; 0.8.3: 33 |
| Authority | All **83 project**; no machine-local private store inspected |
| Scope type | **60 subsystem**, **20 repository**, **3 paths** |
| Path entries | **198 total**, **68 distinct** |
| Trigger entries | **337 total**, **307 distinct** |
| Delivery | **71 dynamic**, **12 none**; no static/workflow/automation in this source pool |
| Other canonical files inventoried by count | **114 evidence**, **11 receipts** |
| Derived active catalog in disposable copy | **71 entries**, **133,806 bytes** |

All `.session-learning` file bytes were hashed before/after the measurement procedure and compared unchanged. The aggregate SHA-256 of the sorted relative-path-to-SHA-256 mapping is `31c68b31128cdce7662e482048bb3aafa4bdda39128de7e36b6ee45d71f733e6`. A final Git read also confirmed the source checkout remained clean.

The complete per-record inventory (source IDs, status, schema, scope paths, delivery, relationships), host identity, timings, and integrity result are retained locally at:

- `/home/sean/.hermes/cache/scratch/retrieval_corpus_inventory.json`
- Reproduction/probe script: `/home/sean/.hermes/cache/scratch/retrieval_corpus_inventory.py`

Those scratch files are not distributed fixtures and may be pruned. The aggregate inventory and selected source provenance in this report are durable. Reproduction needs the named source commit and current engine; the committed tests need neither ZA4Mods nor a network.

## Sanitized corpus and source-theme mapping

`tests/session-learning/retrieval_corpus_fixtures.json` contains **10 synthetic lessons**, **6 paired direct/paraphrase queries**, and **14 contract cases**. IDs, paths, titles, statements, safe steps, prompts, and evidence are adapted/invented development material, **not observed user history**. Real project prose is not copied into the fixture. The six positive themes and lifecycle controls originate from these source records at the commit above:

| Synthetic fixture suffix | Source ID | Adaptation boundary |
| --- | --- | --- |
| `recovery` | `za4-restore-verify-loaded-profile` | Visible identity versus byte-exact restoration; generic `profiles/**` scope |
| `dashboard` | `za4-dashboard-observational-scope` | Read-only presentation versus operational controls; generic UI paths |
| `registry` | `za4-check-registered-commands-before-live-tests` | Active registry/capabilities rather than mandatory binary identity |
| `registry-old` | `za4-verify-required-console-commands-before-handoff` | Actual superseded predecessor, synthetic wording and IDs |
| `ambiguous` | `za4-clarify-ambiguous-user-observation` | Actual candidate status retained as an eligibility negative |
| `countdown` | `za4-visible-countdown-over-30-seconds` | Every timed step, not merely long steps; generic experiment paths |
| `coordinates` | `za4-inverted-world-y-axis` | Inverted frame with an explicit transformed-frame exception |
| `resources` | `za4-release-idle-live-resources` | Retain claims through planned phases; cleanup before formal offline release |
| `static`, `retired` | No observed source counterpart | Explicit synthetic delivery/lifecycle controls; the source has neither mode/status |

The resource lesson's current statement is more nuanced than its short ID: it does **not** simply say to release resources whenever the game exits. The adaptation preserves its live-phase/restoration distinction.

### Contract assertions versus exploratory recall

`tests/session-learning/test_retrieval_corpus.py` exercises the real `handle_hook_event` entrypoint, manifests, catalog generation, configuration, projections, and transient state. It does not substitute a toy matcher or mock semantic results.

Contract coverage:

- All six direct queries on both Codex and Claude adapters: **12 exact-target subcases**.
- Fourteen table-driven cases: unrelated silence, overlapping-title vocabulary without a trigger, nearby-topic distractor, wildcard path, wrong path, literal subsystem path, nonrecursive literal scope, trigger across another path, two safe-step terms, superseded/candidate/retired suppression, already-visible static projection, and startup silence.
- Five-prompt cooldown boundary; compact/resume replay of emitted relevance only; event-count and character budgets; budget-suppressed lessons do not consume cooldown; retrieval-disabled silence; missing static-projection fallback; retained exceptions; canonical fixture bytes unchanged by hooks.

Important observed contract: scope paths contribute relevance, **not a mandatory applicability gate**. A trigger can retrieve a lesson outside its listed path. A literal subsystem directory such as `console` does not implicitly match `console/commands.py`; wildcard paths are separate. The tests preserve these existing semantics rather than silently tightening or weakening policy.

Exploration is a separate `--explore` report, **outside unittest**. Measured on the synthetic ten-lesson fixture: direct wording retrieved its target **6/6**, while prompt-only paraphrases retrieved their intended target **0/6**, with no emissions for those six paraphrases. This is an intentionally adversarial vocabulary probe, not a representative accuracy estimate, not an expected-failure contract, and not an assertion that future semantic recall must be perfect. The normal contracts remain valid if a later authorized matcher starts finding those paraphrases.

The contrast follows the present scoring logic: trigger substrings and explicit paths establish scores; title/statement word overlap alone cannot establish a match. Tool safe-step overlap can also establish a match, but plain prompt paraphrases do not use that tool-input route. Current thresholds and policy remain untouched.

## Measured current retrieval cost

Host: Linux `7.3.6-300.fc45.x86_64`, Python **3.14.9**. Standard-library benchmark; no extra dependencies. Source records copied into a `TMPDIR` temporary project, isolated home/data directories, activity auditing explicitly disabled, drafting unconfigured/disabled. Every hook measurement uses a new session identity to avoid cooldown suppression. Five warmups per series; percentiles use sorted sample index `int(n * .95) - 1`.

| Operation | Samples | Median ms | p95 ms |
| --- | ---: | ---: | ---: |
| Full Python hook, absent catalog, unrelated prompt | 60 | **17.911** | **21.133** |
| Full Python hook, rebuilt catalog, unrelated prompt | 60 | **6.272** | **10.797** |
| Full Python hook, rebuilt catalog, direct recovery trigger | 60 | **6.420** | **17.287** |
| Active catalog parse/validation only | 60 | **0.918** | **0.928** |
| `_lesson_score` over all 71 active records | 100 | **1.137** | **1.207** |
| Scoring-only repeated records, 710 entries | 15 | **10.995** | **11.060** |
| Scoring-only repeated records, 7,100 entries | 15 | **108.348** | **110.577** |

These are warm in-process Python measurements, including per-event state/lock/config/catalog work where marked full hook. They exclude process launch, Node adapters, host transport, model loading, and normal default-on audit overhead. OS caches are warm, the host was not reserved, and concurrent worker activity can affect tail latency. The fallback/direct comparison is not a randomized controlled latency experiment. No network latency was measured.

Growth rows repeat the actual catalog in memory to isolate scoring cost; they are **not** independent lesson sets, valid larger stores, or full-hook predictions. Current production limits are **2,000 catalog entries and 1 MiB**, and bounded fallback applies to canonical count/bytes as well. The 7,100-row loop exceeds the actual engine's supported store size. The 710-row synthetic scoring experiment does not establish that a catalog of this prose density would fit the byte limit. Growth must address catalog bounds before claiming operational scaling.

## Semantic costs: sourced properties, calculations, and assumptions

An illustrative small local encoder, `all-MiniLM-L6-v2`, produces 384-dimensional vectors; its default input truncation is 256 word pieces.[1] This is a sizing example, **not a model selection**. Its published safetensors file is 90.9 MB, excluding the inference runtime, tokenizer, caches, and working memory.[3] Sentence Transformers describes embedding both corpus and queries and comparing their vectors, and distinguishes short-query/long-document retrieval from symmetric similarity.[2] Neither source supplies a ZA4Mods-specific accuracy or host-latency result.

Calculated float32 vector payload only: `N * 384 * 4` bytes, excluding lesson metadata, IDs, indexes, allocation overhead, runtime, and model weights:

| Eligible entries | Vector payload bytes | MiB | Dot-product terms per exhaustive query |
| --- | ---: | ---: | ---: |
| 71 | 109,056 | 0.104 | 27,264 |
| 710 | 1,090,560 | 1.040 | 272,640 |
| 1,000 | 1,536,000 | 1.465 | 384,000 |
| 7,100 | 10,905,600 | 10.400 | 2,726,400 |
| 10,000 | 15,360,000 | 14.648 | 3,840,000 |

These arithmetic results were computed with Python, not measured allocations or vector-query latency. For this pool, vector storage is modest relative to even the example model weights; loading and query encoding are the larger unanswered local costs. At this size, the engineering burden of an approximate-nearest-neighbor service is not justified merely by vector count; a future experiment can start with exact vector comparison. This is an architectural judgment, not a benchmark of that implementation.

### Planning sensitivity, explicitly NOT measured latency

Use the following only to decide what to measure in an authorized prototype, not as hardware forecasts:

- Assume a cached-model cold load of **100–2,000 ms** and warm query encoding of **2–20 ms**. These ranges are hypothetical sensitivity inputs, not vendor guarantees or measurements here. Cold cache, a slow host, or a heavy runtime can be outside them. A model loaded anew for each short-lived hook could dominate today's approximately 6 ms catalog path.
- At that assumed 2–20 ms per record, a naive serial full rebuild is **142–1,420 ms for 71 entries**, **1.42–14.2 seconds for 710**, and **20–200 seconds for 10,000**. Actual batching/incremental updates would change those figures; no such rebuild was executed.
- Encoding only an assumed **20%** of events would average **0.4–4.0 ms** of warm encoding per event under those assumptions, excluding routing, vector comparison, IPC, and service management. No real event-routing proportion has been established.
- A persistent local worker could amortize load but adds startup/shutdown, availability, memory, lifecycle, versioning, and failure-recovery work; no persistent service is implemented or recommended without authorization.
- Index validity must cover content hash, normalization, model/tokenizer revision, schema, authority, status, and deletion/replacement. Rebuilds must be explicit or safely asynchronous, with deterministic no-model/stale-index fallback. Never let a vector cache resurrect superseded or candidate guidance.
- Engineering estimate, not a schedule commitment: **3–7 engineer-days** for an offline comparison, labels, and threshold evaluation, plus **5–10** for cross-host optional packaging, cache invalidation, compatibility/privacy, fallback, and regression tests. That is **8–17 engineer-days** under these assumptions, excluding deployment review and subsequent maintenance. A single-machine throwaway experiment is much less scope than a shipped hook feature.

### Expected benefit by pool size

- **Current 83/71 pool:** retrieval is already cheap when its catalog exists. Semantic benefit would primarily be fewer vocabulary misses, especially repository-scoped rules without path hints. The synthetic examples justify investigating recall, not replacing the current pipeline. First compare lower-cost alternatives: better trigger aliases and better explicit path patterns, without pretending that they solve unrestricted paraphrase recall.
- **Hundreds to roughly one thousand:** measured lexical scoring grows approximately with record count. More overlapping topics also create ranking/precision risks. Hybrid candidate generation may become worthwhile, but an independent hard-negative/silence set must show that added recall does not flood context. Fix size bounds and catalog maintenance first.
- **Several thousand and beyond:** this engine currently rejects stores beyond its limits, so retrieval-policy and storage-bound design must precede a performance claim. Vector payload remains manageable in the illustrated calculation; inference lifecycle, metadata filtering, memory footprint, and index consistency are still real costs. Approximate search should follow profiling, not an arbitrary lesson-count threshold.

Any future experiment should measure direct and paraphrase target recall separately, irrelevant/near-topic emission rate, inactive/replacement leakage, path behavior, deterministic tie policy, authority/equivalence suppression, visible static duplication, cooldown and budget violations, catalog/index staleness, cold and warm p50/p95 end-to-end latency, RSS and installed disk footprint, full/incremental rebuild time, and fallback behavior. Similarity must never itself authorize lesson activation, canonical writes, wider instruction scope, or loss of exceptions.

## Validation and reproduction

Commands executed from `/home/sean/Code/skills`:

```sh
rtk uv run python -m unittest discover -s tests/session-learning -p test_retrieval_corpus.py -v
rtk uv run python tests/session-learning/test_retrieval_corpus.py --explore
rtk uv run python -m unittest discover -s tests/session-learning -p 'test_*.py'
rtk uv run python /home/sean/.hermes/cache/scratch/retrieval_corpus_inventory.py
```

Observed: **10 corpus test methods passed** (1.147 s); the complete session-learning suite initially passed **300 methods** (31.141 s), then passed **306 methods** (31.223 s) after the concurrent diagnostics tests appeared. Subcases are not counted as separate unittest methods. The exploratory report is descriptive and does not fail the suite for lexical paraphrase misses. No production changes were needed or made by this worker.

Limitations: source themes are selected, synthetic positives/negatives are small and intentionally lexical-adversarial, no independent annotator or held-out real-query distribution exists, no semantic implementation was evaluated, no accuracy/latency improvement from embeddings is claimed, and source-store structural checks are narrower than a full audit. The full pool was used for timings/inventory, not transformed wholesale into purported user-event history.

## Follow-up investigation: catalog lifecycle and efficiency

Read-only checks confirmed the missing catalog is expected in this fresh clone: ZA4Mods `.gitignore:31` explicitly ignores `.session-learning/retrieval.json`. Git blame attributes the rule to commit `cdaace2f6e885f75104e227aee9fc0b9c83f2153`, October 3, 2026, which relocated the learning store. Available history has no tracked catalog at this path. This establishes why a fresh clone lacks it, not whether the original working machine had a local ignored copy. The earlier missing-catalog observation must not be interpreted as evidence of a broken original installation.

`retrieval.json` is a generated, bounded active-lesson projection, not canonical knowledge or an embedding index. `rebuild-index` derives it together with the human index from canonical lessons. Hooks intentionally use a bounded read-only fallback when it is unavailable and never generate it themselves. Recommended lifecycle work: explicitly initialize/rebuild derived catalogs after clone/install when a store exists, and expose missing/invalid/fallback catalog use in existing bounded diagnostics rather than routine agent context. Preserve the ignored-file policy and read-only hooks; do not assume catalogs absent on all installations.

A follow-up `cProfile` run exercised 100 unrelated-prompt hook events on an isolated copy of the 71-active-lesson catalog with diagnostics on and activity off. Recorded cumulative totals were 0.298 seconds in `fsync`, 0.200 seconds in scoring, 0.159 seconds in diagnostics, and 0.085 seconds in fingerprinting (nested within diagnostics). Per-event conversions are 2.98, 2.00, 1.59, and 0.85 ms respectively. Instrumentation changes timings; these are attribution clues, not comparable unprofiled latency guarantees. Probe: `/home/sean/.hermes/cache/scratch/profile_session_retrieval.py` (may be pruned).

Small no-policy-change candidates for evaluation: normalize event text/tool terms once per event instead of once per lesson; reuse already loaded configuration within that event; avoid serializing the complete loaded catalog again solely for its diagnostic fingerprint when an exact byte-based fingerprint can be carried from catalog loading. Preserve fingerprint meaning/versioning, canonical-format validation, snapshot consistency, and fallback handling. Do not remove state `fsync` merely because it dominates this profile: weakening persistence is a functionality/durability tradeoff. Measure each change against identical outputs, diagnostic reasons, and failure behavior before claiming an improvement.

Next evaluation should label each paraphrase with whether a reminder is warranted, the applicable lessons, forbidden near-topic lessons, and expected delivery point. Some current probe prompts already express the safe action, so a lexical miss is not automatically a harmful behavioral omission. Add held-out wording and realistic tool-path events, compare narrower trigger/path repairs and lexical candidate methods before embeddings, and keep contract behavior separate from desired-policy changes. Summary candidate-detail omission counts and permanent concurrent-writer/project-isolation regressions remain nonblocking diagnostic polish items from review. No production behavior or ZA4Mods files were changed by this follow-up investigation.

## Sources

[1] https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2
[2] https://sbert.net/examples/sentence_transformer/applications/semantic-search/README.html
[3] https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2/tree/main
