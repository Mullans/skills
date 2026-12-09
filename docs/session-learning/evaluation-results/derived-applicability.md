# Applicability cues derived from captured lessons

The comparison uses the two frozen development captures for route caching and subprocess exit handling. Two fresh native sessions captured the held-out Alder ledger fixture rule and the shared background job notification rule. Both records preserved the correction, passed audit, and recalled in the expected projects on an exact saved trigger. Each session received only its assigned capture observation. The evaluation also seeded four synthetic active distractor records from the frozen corpus. All four passed their separate positive controls in both arms.

## Method

Both arms keep the existing hook scorer and field-weighted BM25 fallback. The derived arm preserves exact trigger and path matches. Weaker matches need at least two subject terms and action or symptom evidence within the same task segment. Subject and action cues come from each saved title, triggers, statement, and safe steps, with a shared vocabulary, inflection handling, and a presentation check. The rule was frozen before the held-out replay. There are no hand-written cues for individual targets. Both arms use the production hook handler, canonical records with their real IDs and evidence, and the same context limits.

The development replay has eight events and five applicable opportunities. The held-out replay has nine events and six applicable opportunities, including a compound event with two lessons. The scope probes and capture audits are independent of these counts. The remaining eight target scenarios from the frozen corpus have yet to undergo independent capture.

| Set | Method | Correct | Missed | Extraneous | Distractor emissions | Extraneous characters |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Development | BM25 | 5 | 0 | 7 | 0 | 3,016 |
| Development | Derived BM25+ | 5 | 0 | 1 | 0 | 476 |
| Held-out | BM25 | 6 | 0 | 4 | 2 | 1,530 |
| Held-out | Derived BM25+ | 4 | 2 | 0 | 0 | 0 |

Across seven interleaved in-process passes on the held-out events, scoring p95 increased from 0.256 to 0.396 ms. Handler p95 moved from 7.57 to 7.66 ms. The packaged Node launcher ran the entire held-out set three times per arm using disposable stores and a Python evaluation shim. Both variants measured 253.0 ms launcher p95. This sample measures prototype loading and handler time on an eight-record catalog.

## Failure analysis

The gate removed two relevant emissions. The direct ledger request shared fixture and identity vocabulary, but its wording about using deterministic identifiers did not match a recognized action cue. The compound request described a notification announcing success before the output was durable. It matched the background-job topic and lacked a cue expressing premature success. Both omissions favor improving the interpretation of actions and conditions before using a hard veto.

The clarinet and bird survey lessons fired on a background-job failure report. Their BM25 relevance scores were below 0.6, under the 3.5 threshold. The current pre-tool scorer qualified both via safe-step overlap on common words. A post-hoc replay that removed common words from that overlap removed both distractor emissions and preserved all six held-out correct recalls. Three extraneous emissions remained, including one related subprocess lesson that moved into the freed context budget. This diagnostic reused the held-out prompts and needs fresh verification.

## Reproduce

Pass the four capture receipts from the independent runs. The evaluation command reads only those records and the frozen fixture.

```sh
uv run --no-project --python 3.12 python tools/session-learning/derived_applicability.py --launcher \
  /path/to/route-epoch-check.json /path/to/subprocess-partial-check.json \
  /path/to/fixture-ledger-check.json /path/to/state-notice-check.json
```

## Proposed continuation

Test the common-word filter on fresh pre-tool requests first. Compare a BM25 shortlist and action-aware ranking that uses weak applicability evidence to lower rank while preserving plausible symptom matches. Keep the four distractor controls active and reserve remaining target lessons for an untouched verification set before considering a production change.
