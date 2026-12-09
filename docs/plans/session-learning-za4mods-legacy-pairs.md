# ZA4Mods legacy and recaptured lessons

Freeze four active lessons from the pinned ZA4Mods commit and retain every active record as a competing catalog. The selected cases cover repository, subsystem, and path scopes and impact weights 1, 2, and 4. Preserve the original project store as read-only and keep its original prose in disposable local fixtures.

Use the [frozen prompts and labels](../../tests/session-learning/evaluation/za4mods_legacy_pairs.json) in both arms. Each target has three applicable requests and two close negatives, including a pre-tool request. Labels apply to the named target. Background emissions remain unjudged unless independently annotated.

Recapture one lesson per fresh session using the normal installed guide. Give the actor only a sanitized summary of the historical evidence, correction, verified outcome, and the known repository scope. Keep original triggers, wording, and replay labels outside the actor workspace. Audit and check that each recapture preserves critical constraints. If it does not, record a capture failure before running the retrieval comparison.

For each paired comparison, replace only the accepted target in a disposable copy of the catalog. Preserve the rest of the active lessons. Replay the same prompts under the same hook and BM25 settings across arms, and report target recall, target emissions on close negatives, repeated and high-impact misses, and context volume. Treat other catalog emissions as unjudged. Keep project-scope and readiness checks separate from the paired recall counts.

## Pilot results

Read-only snapshot `7fd5af2cf6604d735beee9ff44103a81e0ad06fa` supplied 71 active lessons. The prompts, labels, and sanitized evidence summaries were frozen before four independent sessions used the installed current guide. Three sessions produced semantically faithful active lessons that passed audit and retained their original scopes. Exact-trigger probes found each in the project and abstained in the second repository.

The external-data session saved a candidate with delivery disabled because the enabled and inherited states remained unverified. It passed audit and remained ineligible for the active-lesson comparison. This is a capture outcome. The paired counts cover only the three eligible lessons and their fifteen events.

| Retriever | Original / recaptured correct, of 9 | Original / recaptured impact points, of 27 | Original / recaptured target emissions on 6 close negatives |
| --- | ---: | ---: | ---: |
| Current hook | 2 / 2 | 5 / 5 | 2 / 2 |
| BM25 | 5 / 8 | 14 / 23 | 5 / 4 |
| BM25 with common-word filtering | 4 / 6 | 13 / 18 | 4 / 4 |

Each comparison replaced only its one target and left the other 70 active records in the catalog. Cleaned BM25 emitted 45,514 context characters across the original replays and 42,548 with the recaptured records. It emitted 37 and 35 background lessons respectively. The background lessons are unjudged by these target-specific labels. Cleaned BM25 gained one applicable recall each on the pending-validation and operating-docs cases. The number of misses on sidecar isolation stayed at one. Both legacy and recaptured wording remain useful evaluation inputs.

Reproduce locally from the frozen directory containing `source/`, `freeze.json`, `replays.json`, and the accepted capture receipts. The runner verifies the source and prompt hashes before testing.

```sh
uv run --no-project --python 3.12 python tools/session-learning/za4mods_legacy_pairs.py \
  --trial /path/to/local/za4-legacy-pairs \
  --accept pending-validation --accept sidecar-isolation --accept operating-docs
```

Next, reserve additional untouched legacy topics and capture-current cases for confirmation of candidate expansion and reranking. Score active recall and candidate retention separately. Reuse these three pairs for diagnosis and keep these pilot events outside the next untouched score once they have informed tuning.
