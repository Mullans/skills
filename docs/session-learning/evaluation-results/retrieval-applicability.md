# BM25 applicability check

The evaluation compares the previously measured BM25 shortlist with BM25 plus a subject-and-action check. The original 44-event corpus is replayed for a paired latency comparison and to check exact output equivalence with the previous baseline. A fresh 29-event corpus uses the same 12 lesson records with new wording and close negatives, including requests that reuse action words for display or documentation changes. Both runs use the normal hook handler, project and user stores, and delivery limits.

## Method

The offline prototype uses manually authored subject and action phrases for each lesson. A qualifying exact trigger or scoped path match retains its original score. Other matches need two distinct phrases from the current request, one for the subject and one for the action. The check keeps the original rank among qualifying candidates so the engine still handles cooldown, deduplication, and context limits. It also checks weak fallback matches inherited from the existing scorer. The rule is fixed before replay and is designed to abstain when evidence is incomplete.

The benchmark uses seven interleaved in-process passes per corpus. For end-to-end timing, the packaged Node launcher runs against disposable stores and an instrumented Python entry point. The entry point uses the real hook CLI and makes successful abstentions visible, so an empty response caused by a launcher failure cannot silently count as a correct abstention. Each arm runs all 29 fresh events three times in interleaved order with fresh sessions. The launcher results include fresh Python startup and index setup within the prototype. Native host invocation and larger catalog timing are outside this measurement.

```sh
uv run --no-project --python 3.12 python tools/session-learning/retrieval_applicability.py
```

## Findings

| Corpus | Method | Correct | Missed | Extraneous | Extraneous characters | Scoring p95 | Handler p95 | Launcher p95 |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Previous | BM25 | 26 | 3 | 27 | 5,089 | 0.131 ms | 7.29 ms | |
| Previous | BM25 plus check | 25 | 4 | 4 | 722 | 0.174 ms | 6.75 ms | |
| Fresh | BM25 | 15 | 0 | 37 | 7,007 | 0.156 ms | 7.91 ms | 253.1 ms |
| Fresh | BM25 plus check | 14 | 1 | 9 | 1,676 | 0.201 ms | 7.43 ms | 256.8 ms |

The check added about 0.05 ms of scoring at p95. Packaged-launcher p95 varied by about 4 ms in opposite directions across the two runs on this host. The paired runs show no consistent launcher slowdown at this fixture size.

The previous BM25 baseline reproduced every lesson-emission decision from the prior report. The original set lost one correct redaction recall when “request tracing” described the action without a recognized action phrase. The fresh set lost one correct HTML-escaping recall when “renders quotes” fell outside the action vocabulary. Both failures expose the need to recognize ordinary inflections and symptom descriptions.

The original monitoring-grid example lost both extraneous lessons. Some harder negatives still passed, including a UI request that named a queue checkpoint and “restart offset.” The predicate sees matching words in that case and misses that the operation is renaming UI text.

Four diagnostic probes supplied a previous prompt alongside a pre-tool description. This recovered two relevant recalls for underspecified descriptions and added two irrelevant recalls when the current tool action had moved to a display change. These probes simulate carrying intent forward and are excluded from the primary comparison. They show why prior intent needs to be tied to the current action or target before use.

## Proposed continuation

Test whether the useful part of the gate transfers to newly captured, unseen lessons without manual annotation. Include symptom-based positives and display-only negatives with the same action words as relevant requests. Only carry forward prior intent when it matches the current tool target or action. Measure the same four recall and latency outcomes on fresh lessons and at realistic catalog sizes before integrating a candidate.
