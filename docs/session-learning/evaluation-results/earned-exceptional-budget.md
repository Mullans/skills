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
