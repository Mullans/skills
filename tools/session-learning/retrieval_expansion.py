"""Separate evidence expansion from local cross-encoder reranking on legacy lessons."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import tempfile
from time import perf_counter
from unittest.mock import patch

if __name__ == "__main__":
    sys.dont_write_bytecode = True

from derived_applicability import LINE, STOP, replay, stem
from offline_retrieval_refinement import RefinementCandidate
from retrieval_method_comparison import BM25, Encoder, TESTS, engine, timing, words
from za4mods_legacy_pairs import accepted_capture, replace_target, summary_inputs, summarize

HOLDOUT = TESTS / "evaluation/za4mods_retrieval_holdout.json"
ARMS = ("clean_bm25", "expanded", "reranked")
SHORTLIST_SIZE = 8
EXPANSION_GRID = (3.5, 5.5, 7.5)
RERANK_GRID = (-100, -5, -2, 0, 2)


def evidence_query(text):
    return " ".join(stem(word) for word in words(text) if word not in STOP)


def evidence_fields(lesson, proofs):
    fields = []
    for item in lesson["provenance"][:3]:
        proof = proofs.get(item["evidence_id"], {})
        for key, weight in (("attempted_behavior", 2), ("situation", 1), ("feedback", 1)):
            field = evidence_query(proof.get(key, "")[:384])
            if field:
                fields.append((field, weight))
    return fields


def select_settings(rows):
    return min(rows, key=lambda row: (-row["critical_correct"], -row["correct"],
                                      row["target_extraneous"], row.get("context_chars", 0),
                                      row["setting"]))["setting"]


class ExpandedCandidate(RefinementCandidate):
    def __init__(self, lessons, proofs, minimum):
        super().__init__("clean_bm25", lessons, "alder", {})
        self.expansion = BM25([evidence_fields(lesson, proofs) for lesson in lessons]) if minimum is not None else None
        self.minimum = minimum
        self.expanded_scores = None

    def score(self, lesson, **kwargs):
        score = super().score(lesson, **kwargs)
        if score >= 25 or self.expansion is None:
            return score
        start = perf_counter()
        if self.expanded_scores is None:
            self.expanded_scores = self.expansion.scores(evidence_query(kwargs["text"]))
        if self.expanded_scores[self.positions[lesson["id"]]] >= self.minimum:
            score = 25
        self.retrieval_ms += (perf_counter() - start) * 1000
        return score


class CrossEncoder(Encoder):
    def rank(self, query, lessons):
        pairs = [(query, f"{lesson['title']}. {lesson['statement']} {' '.join(lesson['safe_path'])}")
                 for lesson in lessons]
        batch = self.tokenizer.encode_batch(pairs)
        arrays = {
            "input_ids": [item.ids for item in batch],
            "attention_mask": [item.attention_mask for item in batch],
            "token_type_ids": [item.type_ids for item in batch],
        }
        result = self.session.run(None, {key: self.np.array(arrays[key], dtype="int64")
                                         for key in self.inputs})[0].reshape(-1)
        if len(result) != len(lessons):
            raise ValueError("Expected one relevance score per lesson.")
        return result.tolist()


def meanings(before, after):
    result = summarize(after)
    result.update(critical_correct=sum(row["applicable"] and row["matched"] and row["impact"] == 4 for row in after),
                  critical_possible=sum(row["applicable"] and row["impact"] == 4 for row in after),
                  candidate_correct=sum(row["applicable"] and row["target_in_candidates"] for row in after),
                  shortlist_correct=sum(row["applicable"] and row["target_in_shortlist"] for row in after))
    if before is not None:
        result["gained_correct"] = sum(not old["matched"] and new["matched"] and new["applicable"]
                                       for old, new in zip(before, after, strict=True))
        result["lost_correct"] = sum(old["matched"] and not new["matched"] and new["applicable"]
                                     for old, new in zip(before, after, strict=True))
    return result


def prepare(base, label, lessons, proofs, case, target):
    root, home, data = (base / label / name for name in ("project", "home", "data"))
    (root / ".git").mkdir(parents=True)
    home.mkdir()
    data.mkdir()
    catalog_bytes = engine.render_retrieval_catalog(lessons)
    active = json.loads(catalog_bytes)["lessons"]
    for row in active:
        row["provenance"] = next(original["provenance"] for original in lessons if original["id"] == row["id"])
    store = root / ".session-learning"
    store.mkdir()
    (store / "retrieval.json").write_bytes(catalog_bytes)
    engine.init_user_store(root, home_dir=home)
    config = home / ".agents/session-learning/config.json"
    config.parent.mkdir(parents=True, exist_ok=True)
    config.write_text('{"schema_version":1,"activity_audit_enabled":false}')
    return root, home, data, active, proofs, case, target


def evaluate(workloads, arm, minimum=None, ranker=None, cutoff=None, run_id="score"):
    rows = []
    for root, home, data, active, proofs, case, target in workloads:
        candidate = ExpandedCandidate(active, proofs, minimum if arm != "clean_bm25" else None)
        keys = {lesson["id"]: lesson["id"] for lesson in active}
        for index, (label, kind, text, applicable) in enumerate(case["replays"]):
            event = (f"{case['id']}:{label}", label, "za4mods", kind, text, [target] if applicable else [])
            candidate.expanded_scores = None
            metadata = {}
            original = engine._hook_context

            def capture(event_name, ranked, limit, maximum=None):
                head = ranked[:SHORTLIST_SIZE]
                metadata.update(target_in_candidates=any(item["id"] == target for item in ranked),
                                target_in_shortlist=any(item["id"] == target for item in head),
                                rank_ms=0)
                if arm == "reranked" and head:
                    start = perf_counter()
                    logits = ranker.rank(text, head)
                    ranked = [item for score, item in
                              sorted(zip(logits, head, strict=True), key=lambda pair: -pair[0])
                              if score >= cutoff]
                    metadata["rank_ms"] = (perf_counter() - start) * 1000
                response = original(event_name, ranked, limit, maximum)
                context = response.get("hookSpecificOutput", {}).get("additionalContext", "")
                metadata["context_chars"] = len(context)
                metadata["target_chars"] = sum(len(line) for line in context.splitlines()
                                               if (match := LINE.match(line)) and match[2] == target)
                return response

            with patch.object(engine, "_hook_context", capture):
                row = replay(candidate, event, {"za4mods": root}, home, data,
                             f"{run_id}-{arm}-{index}", keys)
            rows.append({**metadata, "case": case["id"], "id": row["id"], "applicable": applicable,
                         "impact": case["impact"], "matched": target in row["emitted"],
                         "background": [key for key in row["emitted"] if key != target],
                         "handler_ms": row["hook_ms"], "candidate_ms": row["retrieval_ms"]})
    return rows


def load_workloads(base, trial, split):
    development, catalog = summary_inputs(trial)
    proofs = {row["id"]: row for path in (trial / "source/.session-learning/evidence").glob("*.json")
              if (row := json.loads(path.read_text()))}
    if split == "test":
        frozen = json.loads(HOLDOUT.read_text())
        assert not ({case["source_id"] for case in development} &
                    {case["source_id"] for case in frozen["cases"]})
        assert frozen["source_commit"] == json.loads((trial / "freeze.json").read_text())["revision"]
        development = frozen["cases"]
    workloads = []
    for case in development:
        old = next(row for row in catalog if row["id"] == case["source_id"])
        workloads.append(prepare(base, case["id"] + "-legacy", catalog, proofs, case, old["id"]))
        if split == "train" and case["id"] != "external-data":
            new = accepted_capture(trial, case, old)
            receipt = json.loads((trial / "recaptured" / case["id"] / "check.json").read_text())
            proof = receipt["evidence"]
            workloads.append(prepare(base, case["id"] + "-current", replace_target(catalog, old["id"], new),
                                     {**proofs, proof["id"]: proof},
                                     {**case, "id": case["id"] + "-current"}, new["id"]))
    return workloads


def fingerprint(trial, model):
    paths = [Path(__file__), HOLDOUT, Path(__file__).with_name("offline_retrieval_refinement.py"),
             Path(__file__).with_name("derived_applicability.py"), trial / "replays.json",
             model / "model.onnx", model / "tokenizer.json"]
    return {path.name: hashlib.sha256(path.read_bytes()).hexdigest() for path in paths}


def run(base, trial, split, freeze, model):
    workloads = load_workloads(base, trial, split)
    signature = fingerprint(trial, model)
    start = perf_counter()
    ranker = CrossEncoder(model)
    init_ms = (perf_counter() - start) * 1000
    if split == "train":
        expansion_grid = [
            {"setting": minimum, **meanings(None, evaluate(workloads, "expanded", minimum, run_id=f"e{index}"))}
            for index, minimum in enumerate(EXPANSION_GRID)
        ]
        minimum = select_settings(expansion_grid)
        rerank_grid = [
            {"setting": cutoff, **meanings(None, evaluate(workloads, "reranked", minimum, ranker, cutoff,
                                                          run_id=f"r{index}"))}
            for index, cutoff in enumerate(RERANK_GRID)
        ]
        cutoff = select_settings(rerank_grid)
        with freeze.open("x") as stream:
            json.dump(dict(minimum=minimum, cutoff=cutoff, signature=signature,
                           expansion_grid=expansion_grid, rerank_grid=rerank_grid), stream, indent=2)
    else:
        frozen = json.loads(freeze.read_text())
        if frozen["signature"] != signature:
            raise ValueError("Model, scorer or labels changed after the training freeze.")
        minimum, cutoff = frozen["minimum"], frozen["cutoff"]
    rows = {arm: evaluate(workloads, arm, minimum, ranker, cutoff, run_id=split) for arm in ARMS}
    return dict(split=split, minimum=minimum, cutoff=cutoff, model_init_ms=init_ms,
                results={arm: {"summary": meanings(rows["clean_bm25"], events),
                               "handler_ms": timing([event["handler_ms"] for event in events]),
                               "rerank_call_ms": (timing(nonzero) if
                                                  (nonzero := [row["rank_ms"] for row in events if row["rank_ms"]])
                                                  else None),
                               "events": events} for arm, events in rows.items()})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("split", choices=("train", "test"))
    parser.add_argument("--trial", type=Path, required=True)
    parser.add_argument("--model", type=Path, required=True)
    parser.add_argument("--freeze", type=Path, required=True)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix="retrieval-expansion.", dir=args.trial) as directory:
        print(json.dumps(run(Path(directory), args.trial, args.split, args.freeze, args.model), indent=2))
