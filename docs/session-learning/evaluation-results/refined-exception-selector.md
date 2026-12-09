# Refined exceptional-budget selector

The offline candidate implements the three changes from the [symptom-handoff diagnosis](earned-exceptional-budget.md#diagnosis-of-the-symptom-worded-handoff). It keeps the normal ranker unchanged, adds verified correction and outcome fields to a separate confirmation index, prefers lexical relevance among corroborated matches, and packs confirmed critical lessons before unconfirmed normal output when the exception is earned.

The original replay reproduced every emission of the prior arms. The refined rule recovered both diagnosed misses, reaching 19 of 19 critical opportunities, with the other eleven events returning the same lesson IDs and no expansion on ordinary or negative cases.

The [confirmation fixture](../../../tests/session-learning/evaluation/za4mods_exception_selector_confirmation.json) was frozen with the selector source before replay. It contains 14 new requests against the frozen 71-record ZA4Mods catalog, including newly evaluated legacy topics and fresh phrasing for previously tested topics. Five requests were labeled as requiring exceptional capacity. The selector received reviewed lesson priorities and did not receive per-event applicability or exception labels.

| Method | Correct of 27 | Critical of 25 | Complete exceptional tasks of 5 | Expansions on 5 exception tasks | Expansions on 9 other tasks | Estimated tokens across all events |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Normal | 13 | 12 | 0 | 0 | 0 | 8,309 |
| Forced five / 8,000 | 23 | 21 | 3 | 5 | 9 | 14,793 |
| Original earned selector | 20 | 19 | 3 | 4 | 0 | 9,781 |
| Refined earned selector | 20 | 19 | 3 | 4 | 0 | 9,781 |

Both earned selectors delivered all five critical lessons in the five-action request. They emitted the same sets across the fresh confirmation, with the refined rule moving critical items earlier in three responses. Both preserved ordinary and close-negative context relative to normal budgets. Handler p95 was 22.09 ms for the refined rule and 22.03 ms for the original earned rule in five interleaved offline passes. Token estimates use the previously selected local tokenizer proxy. The measurement excludes the packaged launcher.

## Remaining misses

Six critical misses remained, all on two symptom-worded compound requests. The original two lesson types both missed on one new wording. The inventory lesson had lexical 12.99 and evidence 13.22, yet lost its clause to a competing record. The build guard had evidence 9.34 and an action match, but lexical 6.38 was below the 7.5 confirmation threshold. On the other compound request, the confirmed set did not clear the distinct-task gate. Three of four relevant records were below eighth place even though the current ranker admitted all four.

The observed defect is selecting the right record for a symptom. Increasing the budget did not solve the hardest request. Preserve the known-case packing fix and keep the refined rule experimental. The next comparison should improve symptom and action evidence before considering another budget change. Use a fresh independent holdout before changing the packaged skill.

## Reproduce

```sh
uv run --no-project --python 3.12 --with tiktoken==0.12.0 python tools/session-learning/retrieval_exception_selector.py \
  --trial /path/to/za4-legacy-pairs --freeze /path/to/fusion-freeze.json \
  --events tests/session-learning/evaluation/za4mods_exception_selector_confirmation.json
```
