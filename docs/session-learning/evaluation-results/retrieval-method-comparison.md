# Held-out retrieval method comparison

The offline comparison exercises the Codex hook handler with 44 synthetic events, 12 lessons, and 29 applicable lesson opportunities. A disposable Atlas repository contains four project lessons and both repositories can access eight user-level lessons. Events cover exact triggers, paraphrased tool descriptions, nearby inapplicable requests, compound requests, unrelated tasks, and project isolation. These examples are independent of the four capture-guide topics and the cutoffs were fixed before the replay.

Every arm uses the production engine’s scorer for its existing matches and its delivery path for authority, visibility, ordering, cooldown, and the three-lesson and 4,000-character caps. The test runner replaces the score function only in its own process and all events have fresh session IDs. BM25 weights title and trigger twice as heavily as statement and safe step. Semantic retrieval scores normalized MiniLM embeddings. The hybrid averages scaled lexical and semantic scores. Each fallback uses a score threshold to decide whether to emit a lesson.

## Reproduce

Use the model and tokenizer from the same pinned [MiniLM revision](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2/tree/1110a243fdf4706b3f48f1d95db1a4f5529b4d41). Save `onnx/model_quint8_avx2.onnx` as `model.onnx` alongside `tokenizer.json` in a disposable model directory. The SHA-256 hashes are `b941bf19f1f1283680f449fa6a7336bb5600bdcd5f84d10ddc5cd72218a0fd21` and `be50c3628f2bf5bb5e3a7f17b1f74611b2561a3a27eeab05e5aa30f411572037`, respectively.

```sh
uv run --no-project --python 3.12 \
  --with 'numpy==2.2.6' --with 'onnxruntime==1.24.3' --with 'tokenizers==0.22.2' \
  python tools/session-learning/retrieval_method_comparison.py --model-dir /path/to/local/model
```

Inference and the benchmark run locally. The report contains expected and emitted IDs per event. This corpus tests whether useful guidance was delivered at the selected hook event. It does not measure how an agent subsequently uses it, larger stores, or long-session repeat behavior.

## Results

| Method | Correct | Missed | Extraneous | Extraneous lesson characters | Scoring p50 / p95, ms | Handler p50 / p95, ms | Fresh Python p50 / p95, ms |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Current | 14 | 15 | 5 | 922 | 0.062 / 0.084 | 5.32 / 6.03 | 139 / 155 |
| Field-weighted BM25 | 26 | 3 | 27 | 5,089 | 0.093 / 0.114 | 5.35 / 6.11 | 139 / 146 |
| Local MiniLM | 17 | 12 | 9 | 1,716 | 3.11 / 5.08 | 8.58 / 10.65 | 547 / 559 |
| Hybrid | 26 | 3 | 25 | 4,775 | 3.10 / 5.13 | 8.62 / 10.76 | 545 / 569 |

Quality counts each distinct event once. Seven interleaved warm passes yielded 308 timing observations per arm. Scoring includes the current scorer and any additional query scoring and inference. Handler time includes store reads, hook state, and context assembly. The cold probe covers six representative events repeated three times per arm. It includes fresh Python startup and prototype index construction and excludes the external Node launcher and native host. Its p95 is the slowest of 18 observations and is sensitive to contention. The modeled deployment could precompute lesson vectors, so the cold measurements apply to this implementation. Measurements were taken on a Linux i9-9900K with one ONNX inference thread. The larger unit suite was also running, so small timing deltas should be treated as noise.

BM25 and the hybrid retrieved nine of twelve single-lesson paraphrases and all four compound opportunities. BM25 emitted eleven extraneous lessons across ten of the twelve near-negative events. The hybrid also emitted eleven, across eight events. MiniLM had three near-negative emissions and recovered four of twelve single-lesson paraphrases. Every arm honored the two explicit cross-project exclusion probes.

## Proposed continuation

Use BM25 to gather candidates and add an applicability check before injection. Calibrate it on a new development set and reserve another fresh corpus for verification. Compare at equal extraneous context and measure how many misses each method recovers, with separate checks for prompts and pre-tool actions. Validate launcher p95 and frequent no-match traffic at realistic store sizes before shipping. The MiniLM prototype costs about 407 ms more per fresh Python process at the median. Reconsider it if a low-cost applicability check leaves meaningful paraphrase misses and a different model or serving architecture can recover them within budget.
