# Retrieval evaluation with unseen lessons

Use the [frozen capture and replay fixture](../../tests/session-learning/evaluation/unseen_retrieval_lessons.json) on the capture-efficiency branch. The fixture contains 12 target scenarios across six Alder project lessons and six user lessons. Four additional active records cover ceramic glaze filing, bird survey tallies, clarinet transposition, and quilt binding. These distractors span both authorities. They have no expected emissions on any scored event.

## Capture and acceptance

1. Give the capture actor only the task, attempted behavior, correction, and verification for its assigned case. Keep replay prompts, expected IDs, and the other cases out of its context. Capture against a disposable project and home. Use a separate store per capture to prevent unrelated guidance from shaping the next record.
2. Read the real capture receipt, audit the store, and freeze the saved lesson and evidence. Record the mapping from case ID to actual lesson ID. An independent check should confirm that the record preserves the behavior that was verified, uses the intended authority, and is active. Record missing, vague, or incorrect captures as capture failures.
3. Pilot the real write and audit for the Alder route-cache case and the shared subprocess case. Check the project lesson in Alder and its absence in a second repository. Check the shared lesson in both. Preserve outputs as evidence and keep fixture records out of personal memory.
4. Assemble the retrieval catalogs from the accepted canonical records. Use the normal retrieval limits. Each of the four unrelated lessons has a separate positive control to prove that it is active and visible in at least one applicable case. These controls stay outside the primary score. A failed control invalidates the corresponding distractor check until the fixture is diagnosed.

## Scoring

Run BM25 and the applicability variant on the same precommitted events. Report correct recall, missed recall, close extraneous recall, unrelated distractor emissions, irrelevant context characters, and scoring, handler, and launcher latency. Report distractor emissions separately from other extraneous emissions. Each distractor emission on a primary case is a failure. The target scenarios supply direct, symptom-worded, and close-negative cases. Additional cases cover cross-project isolation, cross-project user recall, compound intent, and unrelated requests.

Derive applicability cues from frozen lesson fields. Compare any new derivation rule on separate development data before using this corpus to decide whether it generalizes. An actor that has read the replay labels may validate local write plumbing. Keep its records outside the independent capture assessment.

## Independent pilot results

Two isolated native sessions used the shorter installed guide from revision `c3d3b61`. Native discovery verified the skill and trusted hooks in each fresh installation. The actor received only the assigned synthetic task, initial behavior, correction, and verification. The benchmark corpus and replay labels remained outside both actor namespaces.

| Pilot | Capture | Installed hook scope probe |
| --- | --- | --- |
| Alder route cache | Saved one active dynamic project lesson and one evidence record. Audit passed. The lesson preserved the published generation in the key and applied journey-time filtering after lookup. | An exact saved trigger emitted the lesson in Alder and produced no emission in Birch. |
| Shared subprocess result | The combined input-token cutoff interrupted the session before it wrote a lesson. Audit passed for the empty stores. | A shared recall probe requires a completed capture. |

The project capture used 247,750 reported input tokens, including 216,981 cached input tokens. The shared attempt reported 13,307 more input tokens before the runner interrupted and reaped it. Both were counted toward the combined 250,000-token observed cutoff. There were two launches and zero unknown usage records. The cap is checked on reported usage, which accounts for the measured overshoot.

The packaged current matcher missed both prewritten applicable Alder probes, including the direct wording. It emitted nothing for the close negative or the other-project probe. The exact trigger, scope probe, and saved content establish that capture and delivery worked for the project pilot. The current matcher still missed valid alternative wording.

### Shared retry

One fresh subprocess capture ran with its own 300,000-input-token allowance. It saved one active shared lesson and one evidence record and passed the audit, leaving the project authority empty. The lesson requires a successful child exit before accepting stdout and treats parseable partial stdout from a failed child as diagnostics. The packaged hook recalled the record in Alder and Birch when given an exact saved trigger. The current matcher missed the three natural applicable replays and abstained on the close negative.

The retry used 164,129 reported input tokens, including 142,102 cached, and 13 tool calls. Preserve the original Alder record and this shared record for the retrieval comparison.

### Short project-capture recipe

The [experimental recipe](../../tests/session-learning/evaluation/project-capture-recipe.md) includes complete lesson and evidence examples, the dynamic instruction path, and the two CLI commands. Both example payloads passed the installed CLI create and audit in a disposable store. For the native comparison, only the installed skill's routing line and reference changed. The launcher and hook commands matched the baseline. Offline preflight re-established trust for the changed fixture content before the single model session.

| Alder guide | Reported input tokens | Cached input tokens | Uncached input tokens | Tool calls | Native seconds |
| --- | ---: | ---: | ---: | ---: | ---: |
| Baseline | 247,750 | 216,981 | 30,769 | 18 | 32.42 |
| Short project recipe | 236,046 | 210,671 | 25,375 | 15 | 32.78 |

The variant saved one active project lesson and evidence with the same key and filtering rules as the baseline. Audit and project-only recall on an exact trigger passed. The current matcher again missed both natural applicable replays. The recipe cut reported input by 4.7 percent and uncached input by 17.5 percent in this pair. The actor used the recipe and still inspected the helper implementation and generic authoring reference. Wall time was similar. A result-collection error after the completed session was resolved by auditing and replaying the saved record offline. No additional model episode ran.

Treat this pair as directional evidence. For retrieval, move on to the two frozen, independently captured lessons and collect additional unseen cases in small batches with per-episode allowances. If capture efficiency needs another iteration, clarify the source of the evidence session ID and how the CLI maintains the project instruction index. Verify that those changes actually eliminate implementation lookups before promoting the recipe.
