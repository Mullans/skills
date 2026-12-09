# Session Learning 0.8.5 preview compared with dev 0.8.4

The recommended hands-on candidate is **fusion, enabled for one project**. It improved recall on both replay sets and recovered six more critical opportunities across them than the current dev hook. The checkout still defaults to legacy retrieval. Canonical records, the three-lesson default, and the 4,000-character default are unchanged.

| Replay set and metric | dev 0.8.4 | 0.8.5 lexical | 0.8.5 fusion |
| --- | ---: | ---: | ---: |
| Controlled lessons, recalled / expected | 14 / 42 | 31 / 42 | 31 / 42 |
| Controlled lessons, critical missed / expected | 7 / 9 | 4 / 9 | 4 / 9 |
| Controlled lessons, irrelevant emissions | 71 | 19 | 19 |
| Controlled lessons, negative events with irrelevant emissions | 6 | 9 | 9 |
| Controlled lessons, irrelevant lesson-line characters | 21,095 | 5,555 | 5,555 |
| Controlled lessons, total context characters | 25,997 | 15,616 | 15,616 |
| Controlled lessons, handler p50 / p95 (ms) | 6.29 / 7.25 | 6.36 / 6.89 | 6.52 / 9.07 |
| Real-project lessons, recalled / expected | 5 / 30 | 25 / 30 | 26 / 30 |
| Real-project lessons, critical missed / expected | 6 / 7 | 2 / 7 | 1 / 7 |
| Real-project lessons, judged irrelevant emissions | 0 | 1 | 1 |
| Real-project lessons, unjudged emissions | 10 | 37 | 36 |
| Real-project lessons, total context characters | 17,606 | 71,565 | 71,194 |
| Real-project lessons, handler p50 / p95 (ms) | 9.65 / 12.73 | 18.47 / 20.49 | 18.45 / 19.97 |

The controlled set has 58 scored events across two fixture projects. All lesson emissions were judged there. A separate unrelated-topic control set retained all four expected recalls with zero extraneous emissions in every mode. The real-project replay uses 71 older ZA4Mods lessons and 25 events. Only explicitly labeled negatives were scored as irrelevant there. The roughly fourfold rise in real-project context includes both additional relevant lessons and guidance whose relevance was unjudged. It warrants a scoped trial. Five critical opportunities still went unrecalled across the two sets.

All arms used the unpatched Codex hook handler and byte-equivalent seeded catalogs. The baseline was the plugin archived directly from dev commit `d4c56b953d937675d9119e778257dc5fcbff3cb2`. The feature branch with legacy mode reproduced its emissions on every event. Character totals are for one replay. Handler timings pool four replays with independent session IDs on a single machine. They exclude Node/Python startup and do not measure live model use. This is a post-selection comparison on previously used fixtures.

Fusion uses the existing catalog on the synchronous hook path, with field-weighted lexical matching, safe-step overlap, and interleaving of detected tasks. Prior experimental evidence retrieval and exceptional-budget rules were omitted. This release also includes the shorter shared-lesson capture guide. In four matched capture cases, both guides saved valid guidance, and both achieved 17 of 17 scored application checks after verified delivery. The new guide used 30.9% fewer reported capture input tokens across those cases. See the [capture and application evaluation](recovery-capability.md#four-captured-lesson-application-cases).

The local packaged-launcher smoke test confirmed project opt-in, lesson delivery, the fusion algorithm version in diagnostics, and return to legacy output after rollback. The 92 retrieval tests, eight packaged launcher contract tests, version consistency test, and skill validator passed. The final replay program and event-level output are retained in the ignored local fixture directory `temp_linux_live_fixture/dev-preview-final.bxmgOh/`.
