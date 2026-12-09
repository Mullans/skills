"""Tune a corroborated symptom rescue and evaluate it on untouched requests."""
import argparse
from functools import partial
import hashlib
import itertools
import json
from pathlib import Path
import sys
import tempfile

if __name__ == "__main__":
    sys.dont_write_bytecode = True

from derived_applicability import applies
from retrieval_exception_selector import (
    EVIDENCE_THRESHOLD, EXCEPTION_CHARACTERS, EXCEPTION_SLOTS, FIXTURE as OLD_HOLDOUT,
    LEXICAL_THRESHOLD, MIN_CONFIRMED_TASKS, explicit_intents, replay_event, summarize,
    verified_confirmation_fields,
)
from retrieval_expansion import evidence_query
from retrieval_fusion import FusionCandidate, engine, load, prepare
from retrieval_method_comparison import BM25, TESTS, timing

PRIOR_CONFIRMATION = TESTS / "evaluation/za4mods_exception_selector_confirmation.json"
HOLDOUT = TESTS / "evaluation/za4mods_action_confirmation_holdout.json"
ACTION_GRID = tuple(dict(minimum_lexical=lexical, minimum_evidence=evidence, balance=balance)
                    for lexical, evidence, balance in itertools.product((4.5, 5.5), (7.5, 9.5), (0.0, 2.0)))


def admission(explicit, lexical, evidence, action, settings):
    existing = (explicit or lexical >= LEXICAL_THRESHOLD) and (evidence >= EVIDENCE_THRESHOLD or action)
    rescue = (lexical >= settings["minimum_lexical"] and evidence >= settings["minimum_evidence"]
              and action)
    return existing or rescue


def confirm_by_action(candidate, ranked, prompt, *, confirmation_index, settings):
    intents = explicit_intents(prompt)
    if len(intents) < MIN_CONFIRMED_TASKS:
        return set()
    confirmed = set()
    for intent in intents:
        lexical = candidate.lexical.scores(intent)
        evidence = confirmation_index.scores(evidence_query(intent))
        normalized = engine._normalize_text(intent)
        matches = []
        for lesson in ranked:
            key = lesson["id"]
            index = candidate.positions[key]
            explicit = any(engine._normalize_text(trigger) in normalized for trigger in lesson["triggers"])
            action = applies(intent, candidate.action_cues[key])
            if admission(explicit, lexical[index], evidence[index], action, settings):
                support = settings["balance"] * (action + min(evidence[index], 12) / 12)
                matches.append(((explicit, lexical[index] + support, evidence[index]), key))
        if matches:
            confirmed.add(max(matches, key=lambda match: match[0])[1])
    return confirmed if len(confirmed) >= MIN_CONFIRMED_TASKS else set()


def select_configuration(candidates, baseline):
    eligible = [row for row in candidates
                if row["summary"]["expanded_other_cases"] <= baseline["expanded_other_cases"]
                and row["summary"]["critical_correct"] >= baseline["critical_correct"]]
    if not eligible:
        raise ValueError("No configuration meets the baseline training safeguards.")
    return min(eligible, key=lambda row: (-row["summary"]["critical_correct"], -row["summary"]["correct"],
                                          row["summary"]["judged_irrelevant_tokens"],
                                          row["summary"]["exception_tokens"]))["settings"]


def checked_events(path, revision):
    data = json.loads(path.read_text())
    if data["source_commit"] != revision:
        raise ValueError(f"Source revision mismatch for {path.name}")
    if len({event["id"] for event in data["events"]}) != len(data["events"]) or any(
        not (set(event["expected"]) | set(event.get("judged_irrelevant", []))) <= data["priorities"].keys()
        or set(event["expected"]) & set(event.get("judged_irrelevant", []))
        for event in data["events"]
    ):
        raise ValueError(f"Invalid labels in {path.name}")
    return data


def capture_inputs(trial, fusion_freeze):
    canonical, proofs, _, _ = load(trial, "test")
    frozen = json.loads(fusion_freeze.read_text())
    source = Path(__file__).with_name("retrieval_fusion.py")
    if hashlib.sha256(source.read_bytes()).hexdigest() != frozen["signature"]["retrieval_fusion.py"]:
        raise ValueError("Fusion scorer changed after the training freeze.")
    revision = json.loads((trial / "freeze.json").read_text())["revision"]
    paths = (Path(__file__), source, Path(engine.__file__), fusion_freeze, trial / "freeze.json",
             OLD_HOLDOUT, PRIOR_CONFIRMATION, HOLDOUT,
             Path(__file__).with_name("retrieval_exception_selector.py"),
             Path(__file__).with_name("retrieval_expansion.py"),
             Path(__file__).with_name("offline_retrieval_refinement.py"),
             Path(__file__).with_name("derived_applicability.py"),
             Path(__file__).with_name("retrieval_method_comparison.py"))
    signature = {path.name: hashlib.sha256(path.read_bytes()).hexdigest() for path in paths}
    return canonical, proofs, frozen["settings"], revision, signature


def dataset(base, canonical, proofs, fusion_settings, revision, path):
    fixture = prepare(base, canonical)
    catalog = fixture[-1]
    event_data = checked_events(path, revision)
    critical = {key for key, score in event_data["priorities"].items() if score == 4}
    index = BM25([verified_confirmation_fields(lesson, proofs) for lesson in catalog])
    return fixture, proofs, fusion_settings, critical, index, event_data["events"]


def evaluate(dataset_args, encode, configuration, nonce, repeats):
    fixture, proofs, fusion_settings, critical, index, events = dataset_args
    candidate = FusionCandidate("segmented", fixture[-1], proofs, fusion_settings)
    kwargs = {} if configuration is None else {
        "confirmation_rule": partial(confirm_by_action, settings=configuration),
    }
    rows = [
        replay_event(candidate, event, fixture, critical, "refined", f"{nonce}-{repeat}", encode, index, **kwargs)
        for repeat in range(repeats) for event in events
    ]
    first = rows[:len(events)]
    assert all((row["emitted"], row["expanded"]) == (original["emitted"], original["expanded"])
               for row, original in zip(rows, first * repeats, strict=True))
    return dict(summary=summarize(first), events=first, handler_ms=timing([row["handler_ms"] for row in rows]))


def run(base, trial, fusion_freeze, action_freeze, split, encode):
    canonical, proofs, fusion_settings, revision, signature = capture_inputs(trial, fusion_freeze)
    args = canonical, proofs, fusion_settings, revision
    if split == "train":
        datasets = [
            dataset(base / name, *args, fixture)
            for name, fixture in (("diagnosis", OLD_HOLDOUT), ("previous", PRIOR_CONFIRMATION))
        ]
        before = [row for item in datasets for row in evaluate(item, encode, None, "baseline", 1)["events"]]
        candidates = []
        for index, configuration in enumerate(ACTION_GRID):
            rows = [row for item in datasets for row in evaluate(item, encode, configuration, index, 1)["events"]]
            candidates.append(dict(settings=configuration, summary=summarize(rows)))
        baseline = summarize(before)
        selected = select_configuration(candidates, baseline)
        result = dict(signature=signature, settings=selected, baseline=baseline, sweep=candidates)
        with action_freeze.open("x") as stream:
            json.dump(result, stream, indent=2)
        return result
    frozen = json.loads(action_freeze.read_text())
    if frozen["signature"] != signature:
        raise ValueError("Scorer or fixtures changed after action confirmation was frozen.")
    holdout = dataset(base, *args, HOLDOUT)
    baseline = evaluate(holdout, encode, None, "reference", 5)
    candidate = evaluate(holdout, encode, frozen["settings"], "candidate", 5)
    return dict(settings=frozen["settings"], baseline=baseline, action_aware=candidate)


if __name__ == "__main__":
    import tiktoken

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("split", choices=("train", "test"))
    parser.add_argument("--trial", type=Path, required=True)
    parser.add_argument("--fusion-freeze", type=Path, required=True)
    parser.add_argument("--action-freeze", type=Path, required=True)
    args = parser.parse_args()
    tokenizer = tiktoken.get_encoding("o200k_base")
    with tempfile.TemporaryDirectory(prefix="action-confirmation.", dir=args.trial) as directory:
        print(json.dumps(run(Path(directory), args.trial, args.fusion_freeze, args.action_freeze,
                             args.split, tokenizer.encode_ordinary), indent=2))
