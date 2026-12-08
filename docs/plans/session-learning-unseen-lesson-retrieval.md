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
