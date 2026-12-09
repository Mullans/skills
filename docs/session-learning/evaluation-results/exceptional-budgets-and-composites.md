# Exceptional hook budgets and composite lessons

The hook defaults allow up to three lessons and 4,000 characters per event, after relevance scoring. The two constraints are independent. An exceptional budget should raise both limits only when additional independently applicable, high-impact lessons would otherwise be omitted. Set the exceptional character allowance from the rendered guidance and retain a hard ceiling. Keep scores and normal budgets for ordinary requests.

## Budget replay

The offline probe held segmented rank fusion and its candidate order fixed, then varied slots and characters on five frozen compound events. Each variant started from fresh event sessions. Token counts use the same local proxy as the [fusion benchmark](za4mods-rank-fusion.md).

| Slots / characters | Correct opportunities of 15 | Critical of 4 | Complete events of 5 | Five-lesson handoff | Tokens across all five events |
| --- | ---: | ---: | ---: | ---: | ---: |
| 3 / 4,000 | 11 | 3 | 2 | 3/5 | 3,333 |
| 5 / 4,000 | 11 | 3 | 2 | 3/5 | 3,333 |
| 3 / 8,000 | 13 | 4 | 4 | 3/5 | 3,480 |
| 5 / 8,000 | 15 | 4 | 5 | 5/5 | 5,763 |

At 5 / 8,000, the five-lesson handoff rendered 1,127 tokens. Across the five events, unjudged background text grew from 818 to 2,251 proxy tokens. These forced-cap comparisons show the benefit and context cost of raising ceilings. The benchmark did not select which events would earn the exception automatically.

```sh
uv run --no-project --python 3.12 --with tiktoken==0.12.0 python tools/session-learning/retrieval_exception_budget.py \
  --trial /path/to/za4-legacy-pairs --freeze /path/to/fusion-freeze.json
```

## Composite review rule

Nominate pairs and triples for review only when all members were independently judged applicable at the same decision point. The initial review thresholds are:

- At least five distinct sessions in a rolling 30-day window.
- At least three distinct task signatures among supporting decisions. A signature identifies the action and target type while ignoring paraphrased wording.
- Support is at least 70% of the sessions in which **each** member was applicable. For example, joint applicability in five sessions qualifies against member totals of six and seven. It fails against a total of eight.

Count a repeated hook in the same session once. Do not infer joint applicability from several different decisions in that session, or from what the retriever happened to emit. These thresholds nominate a candidate. They do not certify that combining the underlying principles is safe. The benchmark contains invented prompts, so it supplies no real usage frequency.

A composite is a reviewed delivery view. Retain canonical source lessons, IDs, scope, and original evidence. A review must cover each member's condition, action, and exceptions. Members must share a storage partition, authority, and effective scope. Store a fingerprint for each member and require current fingerprints at delivery. Every member must independently pass applicability. Render the originals when coverage is partial, a member changes, or review is missing. Require savings in both rendered characters and tokens, including member IDs. Count the underlying lessons when reporting coverage and the actual rendered text when reporting context cost.

A synthetic rollback pair shared the same verified-plan condition. Its compact reviewed text preserved both the restore and release conditions, including the unknown-target and failed-verification exceptions. It reduced rendered text from 598 to 392 characters and from 111 to 69 proxy tokens. Five fabricated sessions over three task signatures exercised the nomination rule. This establishes the mechanics on a controlled example. It supplies no evidence for merging a real cluster.

## Proposed continuation

Replay an exceptional-budget selector against fresh long compound requests and near negatives. Require a clear applicability threshold for each extra critical rule and compare incremental recall with incremental context cost. Separately review co-applicability in independently labeled decision logs, beginning with offline fixtures or explicitly opted-in sessions. Test reviewed composites against the originals on positive, partial-overlap, and exception cases before adding any automatic composite delivery.
