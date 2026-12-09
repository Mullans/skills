# Offline retrieval with a topic-disjoint test split

The [training fixture](../../../tests/session-learning/evaluation/unseen_retrieval_lessons.json) and [test fixture](../../../tests/session-learning/evaluation/retrieval_test_topics.json) contain twelve target lessons each, half project and half shared in each split. They share four active unrelated distractors and no target topics. Training used four archived independent captures and eight synthetic canonical records. The test catalog used twelve synthetic canonical records. The train and test replays contained 41 and 58 scored events respectively. Both used the production hook handler with its usual stores, scope, and context limits. Each split also ran four separate distractor-positive controls. All arms recalled the intended distractor in every control.

The experiment ran offline. The training sweep compared fifteen lexical minimum and applicability bonus combinations. Selection prioritized correct recall, then fewer extraneous emissions and fewer extraneous characters. It selected a 7.5 lexical minimum and a 2.0 action-cue bonus. The settings and scorer source fingerprints were written before reading the test results. The test fixture hash was recorded before tuning and verified before replay.

## Recall

| Split | Method | Correct | Missed | Extraneous | Unrelated distractor emissions |
| --- | --- | ---: | ---: | ---: | ---: |
| Training | Current hook | 8 | 19 | 42 | 7 |
| Training | BM25 | 23 | 4 | 72 | 9 |
| Training | BM25 with common words removed from the pre-tool signal | 24 | 3 | 55 | 6 |
| Training | BM25 with applicability ranking | 25 | 2 | 16 | 0 |
| Test | Current hook | 14 | 28 | 71 | 26 |
| Test | BM25 | 35 | 7 | 99 | 26 |
| Test | BM25 with common words removed from the pre-tool signal | 34 | 8 | 68 | 8 |
| Test | BM25 with applicability ranking | 25 | 17 | 13 | 0 |

The common-word change traded three lost recalls for two recovered recalls on the test split. It reduced extraneous characters from 29,055 to 19,762 and distractor emissions from 26 to 8. The loss cases concerned the release-bundle signature and list selection. The gain cases concerned retry guidance and elapsed time.

Applicability ranking reached 25 of 27 training targets but only 25 of 42 test targets. It retained all twelve direct test recalls from BM25, while recovering four of twelve symptom cases, six of twelve paraphrases, and one of four compound lesson opportunities. The cleaned BM25 arm retrieved eight symptoms, eight paraphrases, and all four compound opportunities. The ranking threshold learned from training therefore traded too much useful recall for the reduction in noise on unfamiliar topics.

## Latency

| Test method | Scoring p95 | Hook handler p95 | Packaged launcher p95 |
| --- | ---: | ---: | ---: |
| Current hook | 0.263 ms | 7.03 ms | 259.3 ms |
| BM25 | 0.311 ms | 6.99 ms | 258.1 ms |
| BM25 with common words removed from the pre-tool signal | 0.247 ms | 7.07 ms | 256.5 ms |
| BM25 with applicability ranking | 0.360 ms | 6.97 ms | 258.4 ms |

The handler results use five interleaved passes on all test events. The packaged launcher used 24 observations per arm across eight representative test cases, with fresh Python processes. The launcher points to an offline evaluation shim that uses the real hook CLI. No consistent change in launcher overhead emerged at this catalog size.

## Reproduction

Run the training split first. Pass one `--capture /path/to/<case>-check.json` per archived receipt to reproduce the four native training records. Without the overrides, training uses the synthetic records. The test split always uses its frozen synthetic records. Each command returns per-event expected and emitted lesson IDs.

```sh
uv run --no-project --python 3.12 python tools/session-learning/offline_retrieval_refinement.py train --freeze /tmp/retrieval-settings.json
uv run --no-project --python 3.12 python tools/session-learning/offline_retrieval_refinement.py test --freeze /tmp/retrieval-settings.json --launcher
```

## Proposed continuation

Use cleaned BM25 as the reference for the next iteration. Test action cues for ordering and context budgeting while keeping the baseline admission threshold for plausible symptom and compound matches. Examine the two release-signature misses to preserve genuine pre-tool operation evidence after removing common words. Use a fresh set of topics for confirmation, since this test set has now been used to diagnose errors.
