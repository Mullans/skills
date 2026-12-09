# Earned exceptional delivery budget

This offline replay kept segmented rank fusion and the production handler fixed on the frozen 71-record ZA4Mods catalog. Twelve newly written handoffs and close negatives were labeled before the replay. Four were designated exceptional compound requests, and the other eight included ordinary tasks and close negatives with trigger-like language.

The test supplies a reviewed per-lesson impact map as fixture metadata. This score is independent of per-event applicability labels, and the selector never reads those labels. The production catalog does not yet supply this priority signal. An earned exception requires at least three distinct candidates corroborated across separately expressed intents. Each intent nominates at most one candidate. The candidate needs lexical evidence of 7.5 or an explicit trigger, plus linked evidence of 5.5 or an action match. Presentation-only and glossary language cannot earn an exception on its own.

Keep the original delivery order and context. If a corroborated critical lesson was omitted, allow that lesson into additional capacity up to five lessons and 8,000 characters. The extra capacity has no general backfill. Score whether it actually delivers an omitted critical lesson. Ordinary requests use three lessons and 4,000 characters.

| Method | Recall of 25 | Critical recall of 19 | Complete exceptional requests of 4 | Expansions on the four exceptional requests | Expansions on eight ordinary or negative requests |
| --- | ---: | ---: | ---: | ---: | ---: |
| Normal budget | 17 | 14 | 0 | 0 | 0 |
| Force five slots and 8,000 characters | 23 | 17 | 3 | 4 | 8 |
| Earned budget | 20 | 17 | 1 | 3 | 0 |

For the four exceptional requests, the estimates were 1,938 rendered tokens under normal limits, 3,326 with forced expansion, and 2,385 with earned expansion. For the other eight, normal and earned both used 4,018 tokens. Forced expansion used 7,436. Across all events, the earned policy retained 1,510 judged irrelevant tokens and 1,560 unjudged tokens, the same as the normal arm. It preserved all normal emissions by construction. The forced policy increased those estimates to 2,233 and 4,657 respectively. Token counts use the local `o200k_base` proxy.

On the four-critical handoff, the selector delivered all four. On the five-part preflight, it delivered all four critical rules and left the lower-impact provider reminder out. On the symptom-worded handoff, both larger-budget arms still missed two critical rules. On the mixed-priority handoff, the selector retained the three already delivered critical rules and forewent expansion for the other two. This prototype prioritizes critical coverage over completing every compound handoff.

Handler p95 was 17.36 ms under normal limits, 17.52 ms with forced expansion, and 23.21 ms with the earned rule over five interleaved passes. This is a small, synthetic replay with a reviewed priority fixture. It establishes a candidate policy and specific failure cases. A production choice still needs representative priority data and packaged-hook timing.

```sh
uv run --no-project --python 3.12 --with tiktoken==0.12.0 python tools/session-learning/retrieval_exception_selector.py \
  --trial /path/to/za4-legacy-pairs --freeze /path/to/fusion-freeze.json
```

## Proposed continuation

Revisit the two symptom-worded critical misses in the existing admission and applicability stages. Confirm the earned policy on additional legacy and current captures with reviewed priority metadata, including long single-rule nominations and compound close negatives. Keep composite delivery in the [following version](../../plans/session-learning-next-version.md).

## Diagnosis of the symptom-worded handoff

Both missed critical lessons qualified in the current candidate pool with score 45 and ranked first by lexical relevance for their respective clauses. The failures occurred after candidate admission.

| Expected lesson | Clause-level result | Final fused rank | Confirmation failure |
| --- | --- | ---: | --- |
| Installation inventory | Lexical 18.83, linked evidence 1.27, no action match | 20 | The true lesson failed corroboration. Recovery and retained-installation lessons received stronger secondary signals. |
| Build guard | Lexical 8.62, linked evidence 0, action match | 6 | The true lesson qualified. The console-installer lesson won the same clause because the confirmation sorter adds raw lexical and evidence scores. |

The original evidence index uses situation, attempted behavior, and feedback. The installation-inventory record's observed outcome ties the restored profile to the remaining deployment problem and its correction identifies the missing journal inventory. Including verified correction and outcome fields improved this comparison. The build-guard clause already had enough actionable evidence. Keeping the lexical leader among candidates that passed corroboration fixed that decision in isolation.

| Diagnostic on the same 12 events | Critical recalls of 19 | Symptom-handoff correct of 4 | Ordinary expansions of 8 |
| --- | ---: | ---: | ---: |
| Frozen earned selector | 17 | 2 | 0 |
| Add verified correction and outcome to the existing evidence index | 18 | 3 | 0 |
| Prefer the lexical leader among corroborated candidates | 18 | 3 | 0 |
| Both changes with the existing append policy | 18 | 3 | 0 |
| Separate confirmation evidence, lexical-first confirmation, and critical-first packing | 19 | 4 | 0 |

With both isolated changes, the selector confirmed all four critical lessons. The normal pack occupied three slots and supplying all omitted critical records would require six slots. Its append-only policy left the inventory lesson out. All four intended lessons fit within 3,655 characters when rendered by themselves. The remaining failure was slot ordering. Raising the cap blindly would retain weak normal items.

The preferred diagnostic kept the normal ranker and its evidence index fixed. It added verified correction and outcome fields to a separate confirmation index, used evidence as a corroboration requirement and lexical score to choose among corroborated matches, and packed confirmed critical items ahead of unconfirmed normal output within the earned budgets. It delivered all four intended lessons in 4,280 characters, displaced the console-installer record, and left every other tested event's emitted IDs unchanged. These are exploratory replays of the already measured events. There was no production change or fresh confirmation.

Before confirming, implement these three changes together as the candidate rule. Add a regression for two corroborated critical lessons competing with weak normal items, and near negatives where the user is only reading a recovery status or updating a compatibility label. Then freeze it for a new holdout and measure critical misses and unrelated context again.
