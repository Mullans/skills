"""Score durable impact, repeated misses, and context waste on a frozen replay."""
import argparse
import json
from pathlib import Path
import sys
import tempfile
from unittest.mock import patch

if __name__ == "__main__":
    sys.dont_write_bytecode = True

from offline_retrieval_refinement import (
    ARMS, RefinementCandidate, corpus, engine, ranking_fingerprint, replay, seed, timing,
)
from derived_applicability import LINE
from retrieval_method_comparison import TESTS

LABELS = TESTS / "evaluation/retrieval_test_impact.json"


def summarize_impact(rows, labels):
    by_impact = {weight: {"possible": 0, "correct": 0, "missed": 0} for weight in (1, 2, 4)}
    by_lesson = {}
    seen = set()
    for row in rows:
        if row["id"] in seen:
            raise ValueError(f"Duplicate scored event: {row['id']}")
        seen.add(row["id"])
        for key in set(row["expected"]):
            weight, check = labels[key]
            grade = by_impact[weight]
            lesson = by_lesson.setdefault(
                key, {"weight": weight, "failure_check": check, "possible": 0, "miss_events": []},
            )
            grade["possible"] += 1
            lesson["possible"] += 1
            if key in row["emitted"]:
                grade["correct"] += 1
            else:
                grade["missed"] += 1
                lesson["miss_events"].append(row["id"])
    weighted = {
        name: sum(weight * grade[field] for weight, grade in by_impact.items())
        for name, field in (("possible", "possible"), ("recalled", "correct"), ("missed", "missed"))
    }
    return {"by_impact": by_impact, "weighted": weighted, "by_lesson": by_lesson,
            "repeated": {key: value for key, value in by_lesson.items() if len(value["miss_events"]) > 1}}


def measured_event(candidate, event, roots, home, data, key_map, arm, encode):
    original = engine._hook_context
    expected = set(event[-1])
    observation = {}

    def measure(event_name, ranked, limit, maximum=None):
        actual = original(event_name, ranked, limit, maximum)
        # Keep ranking and both original caps. Remove only relevance-labeled extras.
        applicable = [lesson for lesson in ranked if key_map[lesson["id"]] in expected]
        counterfactual = original(event_name, applicable, limit, maximum)
        context = actual.get("hookSpecificOutput", {}).get("additionalContext", "")
        relevant = counterfactual.get("hookSpecificOutput", {}).get("additionalContext", "")
        emitted_keys = {key_map[match[2]] for line in context.splitlines() if (match := LINE.match(line))}
        relevant_keys = {key_map[match[2]] for line in relevant.splitlines() if (match := LINE.match(line))}
        actual_relevant = [lesson for lesson in applicable if key_map[lesson["id"]] in emitted_keys]
        emitted_relevant = original(event_name, actual_relevant, limit, maximum).get(
            "hookSpecificOutput", {}).get("additionalContext", "")
        total_tokens = len(encode(context))
        observation.update(
            tokens=total_tokens,
            extra_tokens=max(0, total_tokens - len(encode(emitted_relevant))),
            displaced=sorted(relevant_keys - emitted_keys),
            absent_from_candidates=sorted(expected - {key_map[row["id"]] for row in applicable}),
        )
        return actual

    with patch.object(engine, "_hook_context", measure):
        result = replay(candidate, event, roots, home, data, f"impact-{arm}-{event[0]}", key_map)
    if not observation:
        raise ValueError(f"Hook did not produce context telemetry for {event[0]}")
    return {**result, **observation}


def context_metrics(rows):
    values = [row["extra_tokens"] for row in rows]
    return {"tokens": sum(row["tokens"] for row in rows), "extra_tokens": sum(values),
            "extra_tokens_per_event": timing(values),
            "events_with_extra": sum(row["extra"] > 0 for row in rows),
            "negative_events_with_extra": sum(row["extra"] > 0 and not row["expected"] for row in rows),
            "displaced": sum(len(row["displaced"]) for row in rows),
            "events_with_displacement": sum(bool(row["displaced"]) for row in rows)}


def run(base, freeze, previous, encode):
    frozen = json.loads(freeze.read_text())
    if frozen["fingerprint"] != ranking_fingerprint():
        raise ValueError("Scoring source or fixture changed after the training freeze.")
    records, events, _, _ = corpus("test", [])
    rubric = json.loads(LABELS.read_text())
    labels = rubric["lessons"]
    if set(labels) != {key for event in events for key in event[-1]}:
        raise ValueError("Impact labels do not cover exactly the scored topics.")
    roots, home, data = seed(base, records)
    lessons = [lesson for lesson, _ in records.values()]
    keys = {lesson["id"]: key for key, (lesson, _) in records.items()}
    baseline = json.loads(previous.read_text())["results"]
    results = {}
    for arm in ARMS:
        candidates = {project: RefinementCandidate(arm, lessons, project, frozen["settings"])
                      for project in roots}
        rows = [measured_event(candidates[event[2]], event, roots, home, data, keys, arm, encode)
                for event in events]
        for row, prior in zip(rows, baseline[arm]["events"], strict=True):
            if (row["id"], row["emitted"]) != (prior["id"], prior["emitted"]):
                raise ValueError(f"Diagnostic changed retrieval for {arm}/{row['id']}")
        results[arm] = {"impact": summarize_impact(rows, labels), "context": context_metrics(rows), "events": rows}
    return {"tokenizer": "o200k_base proxy for rendered context", "rubric": rubric["rubric"], "results": results}


if __name__ == "__main__":
    import tiktoken

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--freeze", required=True, type=Path)
    parser.add_argument("--previous", required=True, type=Path)
    args = parser.parse_args()
    tokenizer = tiktoken.get_encoding("o200k_base")
    with tempfile.TemporaryDirectory(prefix="retrieval-impact.") as directory:
        print(json.dumps(run(Path(directory), args.freeze, args.previous, tokenizer.encode_ordinary), indent=2))
