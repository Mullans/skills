# Impact, repeated misses, and context cost

This analysis replays the frozen 58-event test split and asserts that all four variants emit the same lesson IDs as the prior benchmark. Scoring and settings are unchanged. The test labels are assigned retrospectively for measurement, after the original recall comparison. The scores below are an impact analysis on that existing set.

## Impact score

Each applicable event and lesson pair earns its weight when recalled. The [rubric](../../../tests/session-learning/evaluation/retrieval_test_impact.json) ties each lesson to an observable failure check. Weight 1 covers display or interaction failures, weight 2 covers incorrect or blocked outcomes recoverable from intact inputs, and weight 4 covers durable state, audit history, or access failures. Treat the weights as an explicit evaluation preference. A recall result does not demonstrate that the agent prevented the failure.

Report weighted recall as recalled weight divided by possible weight. Report critical miss counts separately. Track each lesson's missed and total applicable requests, counting each event once across timing repetitions.

| Method | Weight recalled of 89 | Critical recalled of 9 | Irrelevant tokens | Irrelevant tokens per event p95 | Applicable lessons displaced |
| --- | ---: | ---: | ---: | ---: | ---: |
| Current hook | 26 | 2 | 4,220 | 194 | 4 |
| BM25 | 70 | 6 | 5,743 | 193 | 4 |
| BM25 with common-word filtering | 68 | 6 | 3,868 | 176 | 2 |
| BM25 with tuned applicability ranking | 50 | 5 | 749 | 62 | 0 |

Cleaned BM25 missed three critical opportunities. Partial-snapshot deletion was missed on two of three applicable requests, and audit-safe undo was missed on one of three. Release archive signing missed two of four applicable requests and file-format detection missed two of four. The remaining list-selection miss affected one of three. The latter three topics have weights of 2, 2, and 1 respectively.

## Context measurement

Count tokens on the exact rendered hook context with the public `o200k_base` tokenizer as a local proxy. The irrelevant token count is the difference between actual rendered context and the same context with irrelevant emitted lessons removed. This measurement excludes the host message wrapper.

To measure displacement, render the engine's ranked candidates a second time with irrelevant candidates removed. Keep the original order and both production caps. An applicable lesson that returns in this counterfactual was displaced by irrelevant candidates. Cleaned BM25 recovered audit-safe undo and stable list selection in this check. Its other six misses were absent before the context caps. The eight misses therefore require improvements at both candidate generation and selection.

```sh
uv run --no-project --python 3.12 --with tiktoken==0.12.0 python tools/session-learning/retrieval_impact.py \
  --freeze /path/to/final-freeze.json --previous /path/to/test.json
```

## Proposed continuation

Keep source provenance in the evaluation and report agent-generated and hand-written fixture records separately. The current training split includes four independently captured records. The test split uses synthetic canonical records. For the next holdout, freeze lessons made by the normal capture workflow from diverse corrections, with replay prompts and impact checks withheld. Verify which captures preserve the correction and keep the actual titles, trigger phrases, scopes, and safe steps. Include ordinary vague or narrow trigger wording. Report capture quality separately so a missing record does not appear as a retrieval failure.

First compare cleaned BM25 with a candidate union that can match symptom phrasing, such as indexing symptom and condition phrases derived from verified lesson and evidence fields at catalog build time. A learned sparse expansion model such as SPLADE is a second candidate-generation comparison. For selection, test a small local cross-encoder that scores the current action against the saved rule. Keep authority and context caps in the existing engine. Measure candidate-stage recall, critical misses, repeated misses, irrelevant tokens, and fresh-launch p95 before choosing a method. Use impact weights after applicability is established and calibrate only on the training split. [SPLADE](https://arxiv.org/abs/2107.05720) · [BEIR](https://arxiv.org/abs/2104.08663) · [HYRR](https://aclanthology.org/2024.lrec-main.748/)
