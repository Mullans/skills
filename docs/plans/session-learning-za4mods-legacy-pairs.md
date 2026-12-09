# ZA4Mods legacy and recaptured lessons

Freeze four active lessons from the pinned ZA4Mods commit and retain every active record as a competing catalog. The selected cases cover repository, subsystem, and path scopes and impact weights 1, 2, and 4. Preserve the original project store as read-only and keep its original prose in disposable local fixtures.

Use the [frozen prompts and labels](../../tests/session-learning/evaluation/za4mods_legacy_pairs.json) in both arms. Each target has three applicable requests and two close negatives, including a pre-tool request. Labels apply to the named target. Background emissions remain unjudged unless independently annotated.

Recapture one lesson per fresh session using the normal installed guide. Give the actor only a sanitized summary of the historical evidence, correction, verified outcome, and the known repository scope. Keep original triggers, wording, and replay labels outside the actor workspace. Audit and check that each recapture preserves critical constraints. If it does not, record a capture failure before running the retrieval comparison.

For each paired comparison, replace only the accepted target in a disposable copy of the catalog. Preserve the rest of the active lessons. Replay the same prompts under the same hook and BM25 settings across arms, and report target recall, target emissions on close negatives, repeated and high-impact misses, and context volume. Treat other catalog emissions as unjudged. Keep project-scope and readiness checks separate from the paired recall counts.
