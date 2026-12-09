# Action-aware confirmation of additional critical lessons

The offline candidate adds a narrow alternative to the existing lexical floor. A lower-lexical candidate needs both linked evidence and a rule action or symptom match. The normal ranking, 3 / 4,000 budget, priority fixture, and critical-first exceptional packing are unchanged. Training compared eight combinations of lexical and evidence floors and bounded action/evidence weighting. A candidate could not increase expansion on ordinary requests or reduce critical recall below the baseline in training.

Training used the two previously analyzed sets, totaling 26 requests and 44 critical opportunities. The selected setting was lexical floor 4.5, evidence floor 7.5, and no score bonus. It tied the baseline at 38 critical recalls and zero ordinary expansions. The score-bonus settings each lost one critical recall in training. The settings, source, and labels were fingerprinted before replaying the [fresh holdout](../../../tests/session-learning/evaluation/za4mods_action_confirmation_holdout.json).

| Method | Correct of 25 | Critical of 23 | Complete compound cases of 5 | Expansion on 8 ordinary or negative cases | Estimated context tokens |
| --- | ---: | ---: | ---: | ---: | ---: |
| Refined selector | 21 | 19 | 2 | 0 | 8,843 |
| Action-aware rescue | 21 | 19 | 2 | 0 | 8,843 |

The emitted lesson IDs and their order matched on every holdout event. Handler p95 was 24.47 ms and 24.94 ms respectively over five offline passes. No production code or packaged hook changed.

## Remaining misses

Four critical misses remained, split evenly between the installation-inventory rule and the fixed-build guard. Each was already in the eligible pool before the confirmation pass.

- In one handoff, “the character save is back but our instrument remains deployed” qualified the inventory lesson only through the new rescue path. The profile-restore lesson still won the clause. The request had already established the profile was restored. It needed to identify which installation components remained outside recovery.
- A similar report about a restored profile and a still-present provider fell below both rescue thresholds and lacked an action match.
- Two build-guard requests described the wrong executable being detected after files had already changed. Both shared the lesson's subject. Their evidence scores were too weak to meet even the rescue threshold, and one matched a competing shared-file staging lesson instead.

The confirmed issue is failure discrimination, including which action failed and whether the failure happened before or after mutation. Another generic cutoff sweep is unlikely to distinguish two lessons that share vocabulary. Next, evaluate the per-clause selector directly with paired positive and competing-rule cases. Derive or review structured cues for the affected object, operation, observed versus expected state, and exclusions. Verify that this separates a persistence success with a cleanup failure from a profile recovery failure. Make the same check for late executable rejection versus reporting or staging work. Compare at equal false expansion before deciding whether the hook should change.

```sh
uv run --no-project --python 3.12 --with tiktoken==0.12.0 python tools/session-learning/retrieval_action_confirmation.py train \
  --trial /path/to/za4-legacy-pairs --fusion-freeze /path/to/fusion-freeze.json --action-freeze /path/to/action-freeze.json
uv run --no-project --python 3.12 --with tiktoken==0.12.0 python tools/session-learning/retrieval_action_confirmation.py test \
  --trial /path/to/za4-legacy-pairs --fusion-freeze /path/to/fusion-freeze.json --action-freeze /path/to/action-freeze.json
```
