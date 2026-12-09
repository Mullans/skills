# Rank fusion and multi-lesson delivery

The offline comparison kept the same 71 active ZA4Mods records, project authority, cleaned BM25 admission, and normal hook budgets. It fused three rankings over already eligible records: cleaned lexical scores, matches against linked evidence, and exact trigger, scoped-path, or weaker action cues. Ties share ranks. A segmented variant interleaves the ranked lists for requests that explicitly separate distinct tasks.

Forty previously labeled requests were used for training. The selected weights were 2 for lexical evidence, 1 for linked evidence, and 1 for scoped or action evidence with rank damping of 10. The primary comparison preserved the existing admission threshold and added no fusion cutoff. A normalized fusion floor of 0.35 tied the full training summary and was frozen as a separate threshold check before viewing held-out results.

The [new holdout](../../../tests/session-learning/evaluation/za4mods_fusion_holdout.json) covers five unseen legacy topics, 25 events, and 30 applicable opportunities. Five requests each require multiple lessons. Only named target positives and negatives are judged. Background emissions have unknown relevance.

| Method | Correct of 30 | Critical in top eight of 7 | Critical delivered of 7 | Complete compound requests of 5 | Target close-negative emissions of 5 | Judged irrelevant tokens | Total tokens |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Cleaned BM25 | 4 | 0 | 0 | 0 | 2 | 427 | 13,695 |
| Fusion | 24 | 7 | 4 | 1 | 4 | 990 | 15,137 |
| Segmented fusion | 25 | 7 | 5 | 2 | 4 | 990 | 15,475 |

Both fused variants put all 30 correct opportunities in the top eight. The floor of 0.35 removed 58 estimated context tokens per fused variant on the holdout with no change in correct recall, critical recall, or target close-negative emissions. It removed unjudged background context. Token counts use an offline `o200k_base` proxy on the rendered hook text.

| Method | Handler p95 | Packaged-launcher p95 |
| --- | ---: | ---: |
| Cleaned BM25 | 11.61 ms | 282.4 ms |
| Fusion | 14.44 ms | 293.4 ms |
| Segmented fusion | 16.26 ms | 295.6 ms |

Handler timing uses five interleaved replays of all holdout events. The packaged launcher probe uses 20 fresh processes per arm over five representative events. The evaluation shim changes ranking inside the production handler. It uses no model inference.

## Slot and context limits

Production defaults allow up to three lessons and 4,000 characters per event. The replay confirms that several applicable lessons can be delivered. The five-slot diagnostic keeps the same character cap. Raising slots to five recovered no additional applicable lessons across the five compound cases. On the five-lesson handoff, segmented fusion ranked all five targets in the top eight and emitted three. Even a target-only packing check needed 6,412 characters for all five complete lessons and fit only three under 4,000.

Prioritize applicable, high-confidence guidance under the regular budgets. To support exceptional tasks with more critical lessons, test compact renderings that preserve each rule's trigger condition, required action, and exceptions. Measure whether stronger negative evidence can suppress close-topic display requests before expanding the normal context allowance.

## Reproduce

Use the frozen ZA4Mods paired trial as the source of local canonical records. This experiment adds separate frozen holdout prompts. The tokenizer is cached after retrieving its public vocabulary.

```sh
uv run --no-project --python 3.12 --with tiktoken==0.12.0 python tools/session-learning/retrieval_fusion.py train \
  --trial /path/to/za4-legacy-pairs --freeze /path/to/local/fusion-freeze.json
uv run --no-project --python 3.12 --with tiktoken==0.12.0 python tools/session-learning/retrieval_fusion.py test \
  --trial /path/to/za4-legacy-pairs --freeze /path/to/local/fusion-freeze.json --launcher
```
