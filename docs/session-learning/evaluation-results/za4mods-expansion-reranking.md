# Evidence expansion and cross-encoder reranking on ZA4Mods

The offline benchmark used a frozen read-only ZA4Mods snapshot with 71 active project lessons. Training used previously reviewed legacy cases and their accepted recaptures. The [fresh holdout](../../../tests/session-learning/evaluation/za4mods_retrieval_holdout.json) used four untouched legacy topics and 20 events, with 12 applicable opportunities and 8 close negatives. Background emissions are unjudged. Replays include prompt and tool-description input. The full catalog and the engine's existing three-lesson and character limits applied to each event.

The candidate expansion indexed stems from each lesson's linked evidence: the situation, attempted behavior, and feedback. It admitted candidates that qualified through the new index and preserved the existing score of already eligible lessons. The cross-encoder scored the request paired with the lesson title, statement, and safe steps for the top eight candidates. It ran locally on one CPU thread. [MiniLM model revision](https://huggingface.co/cross-encoder/ms-marco-MiniLM-L6-v2/tree/233902d25c440f23af6f7d6e94d2946bac0bee0a)

Training froze the evidence threshold at 3.5 and a recall-first cross-encoder threshold of −100. The latter permitted every scored shortlist entry on this fixture. A second threshold of 0 was selected on training to minimize close-negative emissions while retaining at least baseline correct and critical recall. That second choice was frozen before inspecting the test output. There was no tuning on the held-out labels.

| Holdout method | Correct of 12 | Critical correct of 6 | Target emissions on 8 close negatives | Unjudged background emissions | Total context characters |
| --- | ---: | ---: | ---: | ---: | ---: |
| Cleaned BM25 | 2 | 1 | 3 | 55 | 60,027 |
| Evidence expansion | 2 | 1 | 3 | 55 | 60,027 |
| Expansion and recall-first reranking | 6 | 4 | 3 | 51 | 59,765 |
| Expansion and stricter reranking | 3 | 2 | 1 | 1 | 4,056 |

Cleaned BM25 admitted all twelve relevant targets before delivery. Six reached the first eight candidates. Evidence expansion added no target coverage and left the emitted decisions unchanged. The recall-first model placed all six shortlisted targets into context. Its six misses occurred outside that shortlist, including all three install-dependency opportunities. The stricter cutoff reduced close-negative emissions and context substantially while retaining three correct recalls. It still missed four of six critical opportunities.

On the 20 held-out events, handler p95 was 10.53 ms for cleaned BM25, 10.64 ms with expansion, and 457.04 ms with recall-first reranking. The reranking call itself was 445.34 ms at p95 after initialization. One local model initialization took 261.30 ms. These are handler and model measurements. They exclude the outer packaged launcher.

## Reproduce

Use the private frozen paired-trial fixture with its existing captures. The CLI writes a training freeze with the source, weights, tokenizer, and holdout checksums and validates them again before test replay. The strict variant uses the same frozen evidence threshold with `cutoff=0` in `evaluate()`.

```sh
uv run --no-project --python 3.12 --with 'numpy==2.2.6' --with 'onnxruntime==1.24.3' --with 'tokenizers==0.22.2' \
  python tools/session-learning/retrieval_expansion.py train \
  --trial /path/to/za4-pairs --model /path/to/local/model --freeze /path/to/freeze.json
```

Repeat with the `test` subcommand using that freeze. The local model directory contains the pinned `onnx/model_quint8_avx2.onnx` renamed `model.onnx`, SHA-256 `c80a8b34256ea453093d612e3ac48d3d965a0c0a48c7906709af8b8e28461bf9`, and `tokenizer.json`, SHA-256 `d241a60d5e8f04cc1b2b3e9ef7a4921b27bf526d9f6050ab90f9267a1f9e5c66`.

## Proposed continuation

Test whether verified evidence can improve shortlist ranking, using a bounded normalized lexical fusion or a small feature ranker under the existing handler latency budget. Focus on top-eight and top-three coverage of critical lessons. Keep the cross-encoder as an offline comparison for how much correct ordering matters. Reserve fresh legacy and current-capture topics for confirmation before changing the packaged hook.
