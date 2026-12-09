"""Offline test of an earned exception to the hook's normal context budget."""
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

from derived_applicability import LINE, applies
from retrieval_expansion import evidence_fields, evidence_query
from retrieval_fusion import (
    ARMS as FUSION_ARMS, TASK_BREAK, FusionCandidate, event_payload, load, prepare,
)
from retrieval_method_comparison import BM25, TESTS, engine, timing, words

FIXTURE = TESTS / "evaluation/za4mods_exception_selector_holdout.json"
EXCEPTION_SLOTS = 5
EXCEPTION_CHARACTERS = 8000
MIN_CONFIRMED_TASKS = 3
LEXICAL_THRESHOLD = 7.5
EVIDENCE_THRESHOLD = 5.5
PRESENTATION_VERBS = {"change", "correct", "document", "format", "move", "rename", "revise", "tweak", "update"}
PRESENTATION_TARGETS = {"badge", "badges", "color", "column", "copy", "display", "font", "glossary",
                        "heading", "label", "labels", "punctuation", "tooltip"}
RENDER = engine._hook_context
ARMS = ("normal", "force_five", "earned", "refined")


def emitted_ids(response):
    return {identity.split(":", 1)[1] for identity in response.get("_emitted", ())}


def explicit_intents(text):
    if "glossary phrases" in text.casefold():
        return []
    intents = []
    for part in TASK_BREAK.split(text):
        tokens = words(part)
        if not tokens:
            continue
        if set(tokens[:3]) & PRESENTATION_VERBS and set(tokens) & PRESENTATION_TARGETS:
            continue
        intents.append(part.strip(" ,.:;"))
    return intents


def verified_confirmation_fields(lesson, proofs):
    fields = evidence_fields(lesson, proofs)
    for reference in lesson["provenance"][:3]:
        proof = proofs.get(reference["evidence_id"], {})
        for key in ("corrected_behavior", "outcome"):
            text = evidence_query(proof.get(key, "")[:384])
            if text:
                fields.append((text, 1))
    return fields


def confirmation_order(explicit, lexical, supporting, *, lexical_first):
    return (explicit, lexical, supporting) if lexical_first else (explicit, lexical + supporting)


def confirmed_candidates(candidate, ranked, prompt, *, confirmation_index=None):
    """Choose at most one corroborated record for each independently stated intent."""
    intents = explicit_intents(prompt)
    if len(intents) < MIN_CONFIRMED_TASKS:
        return set()
    confirmed = set()
    for intent in intents:
        lexical = candidate.lexical.scores(intent)
        index_view = candidate.provenance_index if confirmation_index is None else confirmation_index
        evidence = index_view.scores(evidence_query(intent))
        normalized = engine._normalize_text(intent)
        matches = []
        for lesson in ranked:
            key = lesson["id"]
            index = candidate.positions[key]
            explicit = any(engine._normalize_text(trigger) in normalized for trigger in lesson["triggers"])
            lexical_present = lexical[index] >= LEXICAL_THRESHOLD or explicit
            corroborated = evidence[index] >= EVIDENCE_THRESHOLD or applies(intent, candidate.action_cues[key])
            if lexical_present and corroborated:
                matches.append((confirmation_order(explicit, lexical[index], evidence[index],
                                                    lexical_first=confirmation_index is not None), key))
        if matches:
            confirmed.add(max(matches, key=lambda match: match[0])[1])
    return confirmed if len(confirmed) >= MIN_CONFIRMED_TASKS else set()


def budget_choice(event_name, ranked, limit, maximum, confirmed, critical):
    normal = RENDER(event_name, ranked, limit, maximum)
    delivered = emitted_ids(normal)
    extras = (confirmed & critical) - delivered
    if not extras:
        return normal, False
    # Keep normal output intact. Only independently corroborated critical records
    # may use newly opened space, even if other weak candidates ranked higher.
    normal_order = [row for row in ranked if row["id"] in delivered]
    qualified_extras = [row for row in ranked if row["id"] in extras]
    expanded = RENDER(event_name, normal_order + qualified_extras,
                      max(limit, EXCEPTION_CHARACTERS), max(maximum, EXCEPTION_SLOTS))
    if not emitted_ids(expanded) & extras:
        return normal, False
    return expanded, True


def refined_budget_choice(event_name, ranked, limit, maximum, confirmed, critical):
    normal = RENDER(event_name, ranked, limit, maximum)
    delivered = emitted_ids(normal)
    required = confirmed & critical
    if not required - delivered:
        return normal, False
    critical_order = [row for row in ranked if row["id"] in required]
    remaining_normal = [row for row in ranked if row["id"] in delivered - required]
    expanded = RENDER(event_name, critical_order + remaining_normal,
                      max(limit, EXCEPTION_CHARACTERS), max(maximum, EXCEPTION_SLOTS))
    if not (emitted_ids(expanded) & required) - delivered:
        return normal, False
    return expanded, True


def replay_event(candidate, event, fixture, critical, arm, repetition, encode, confirmation_index, *,
                 confirmation_rule=confirmed_candidates):
    root, home, data, _ = fixture
    payload = event_payload((event["id"], "prompt", event["prompt"]), root,
                            f"exception-{arm}-{event['id']}-{repetition}")
    analysis = {}

    def render(event_name, ranked, limit, maximum=None):
        ranked = candidate.order(event["prompt"], ranked)
        if arm == "normal":
            result, raised = RENDER(event_name, ranked, limit, maximum), False
        elif arm == "force_five":
            result, raised = RENDER(event_name, ranked, EXCEPTION_CHARACTERS, EXCEPTION_SLOTS), True
        else:
            if arm == "refined":
                confirmed = confirmation_rule(candidate, ranked, event["prompt"],
                                              confirmation_index=confirmation_index)
                choose = refined_budget_choice
            else:
                confirmed = confirmed_candidates(candidate, ranked, event["prompt"])
                choose = budget_choice
            result, raised = choose(event_name, ranked, limit, maximum, confirmed, critical)
            analysis["confirmed"] = sorted(confirmed)
        analysis.update(expanded=raised, response=result)
        return result

    candidate.path_matches.clear()
    candidate.relevance = None
    candidate.retrieval_ms = 0
    start = perf_counter()
    with (patch.object(engine, "_hook_context", render),
          patch.object(engine, "_lesson_score", candidate.score)):
        engine.handle_hook_event(payload, host="codex", home_dir=home, data_dir=data)
    elapsed = (perf_counter() - start) * 1000
    response = analysis.pop("response")
    context = response.get("hookSpecificOutput", {}).get("additionalContext", "")
    lines = context.splitlines()
    identified = {match[2]: line for line in lines if (match := LINE.match(line))}
    emitted = set(identified)
    expected = set(event["expected"])
    irrelevant = set(event.get("judged_irrelevant", [])) & emitted
    unjudged = emitted - expected - irrelevant

    def marginal_tokens(removed):
        if not removed:
            return 0
        kept = [line for key, line in identified.items() if key not in removed]
        without = "\n".join([lines[0], *kept]) if kept else ""
        return max(0, len(encode(context)) - len(encode(without)))

    return dict(
        id=event["id"], expected=sorted(expected), emitted=list(identified),
        correct=len(expected & emitted), critical_correct=len(expected & emitted & critical),
        critical_possible=len(expected & critical), complete=expected <= emitted,
        warranted=event["exception_warranted"], tokens=len(encode(context)),
        irrelevant_tokens=marginal_tokens(irrelevant), unjudged_tokens=marginal_tokens(unjudged),
        context_chars=len(context), handler_ms=elapsed, **analysis,
    )


def summarize(rows):
    return dict(
        opportunities=sum(len(row["expected"]) for row in rows),
        correct=sum(row["correct"] for row in rows),
        critical_possible=sum(row["critical_possible"] for row in rows),
        critical_correct=sum(row["critical_correct"] for row in rows),
        complete_exception_cases=sum(row["warranted"] and row["complete"] for row in rows),
        expanded_exception_cases=sum(row["warranted"] and row["expanded"] for row in rows),
        expanded_other_cases=sum(not row["warranted"] and row["expanded"] for row in rows),
        exception_tokens=sum(row["tokens"] for row in rows if row["warranted"]),
        other_tokens=sum(row["tokens"] for row in rows if not row["warranted"]),
        judged_irrelevant_tokens=sum(row["irrelevant_tokens"] for row in rows),
        unjudged_tokens=sum(row["unjudged_tokens"] for row in rows),
    )


def run(base, trial, freeze, encode, fixture_path=FIXTURE):
    canonical, proofs, _, _ = load(trial, "test")
    frozen = json.loads(freeze.read_text())
    source = Path(__file__).with_name("retrieval_fusion.py")
    if hashlib.sha256(source.read_bytes()).hexdigest() != frozen["signature"]["retrieval_fusion.py"]:
        raise ValueError("Fusion scorer changed after the training freeze.")
    data = json.loads(fixture_path.read_text())
    revision = json.loads((trial / "freeze.json").read_text())["revision"]
    if data["source_commit"] != revision:
        raise ValueError("ZA4Mods source revision mismatch.")
    critical = {key for key, score in data["priorities"].items() if score == 4}
    events = data["events"]
    if len({event["id"] for event in events}) != len(events) or any(
        not (set(event["expected"]) | set(event.get("judged_irrelevant", []))) <= data["priorities"].keys()
        or set(event["expected"]) & set(event.get("judged_irrelevant", []))
        for event in events
    ):
        raise ValueError("Invalid event labels.")
    fixture = prepare(base, canonical)
    candidates = {arm: FusionCandidate(FUSION_ARMS[-1], fixture[-1], proofs, frozen["settings"]) for arm in ARMS}
    confirmation_index = BM25([verified_confirmation_fields(lesson, proofs) for lesson in fixture[-1]])
    rows = {arm: [] for arm in ARMS}
    repeats = 5
    for repeat in range(repeats):
        for index, event in enumerate(events):
            rotation = (repeat + index) % len(ARMS)
            for arm in ARMS[rotation:] + ARMS[:rotation]:
                rows[arm].append(replay_event(candidates[arm], event, fixture, critical, arm, repeat,
                                              encode, confirmation_index))
    results = {}
    for arm, samples in rows.items():
        first = samples[:len(events)]
        assert all((row["emitted"], row["expanded"]) == (prior["emitted"], prior["expanded"])
                   for row, prior in zip(samples, first * repeats, strict=True))
        results[arm] = dict(summary=summarize(first), events=first,
                            handler_ms=timing([row["handler_ms"] for row in samples]))
    return dict(expected_exception_events=sum(event["exception_warranted"] for event in events),
                events=len(events), fixture_priorities=data["priorities"],
                thresholds=dict(minimum_tasks=MIN_CONFIRMED_TASKS, lexical=LEXICAL_THRESHOLD,
                                evidence=EVIDENCE_THRESHOLD), results=results)


if __name__ == "__main__":
    import tiktoken

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--trial", type=Path, required=True)
    parser.add_argument("--freeze", type=Path, required=True)
    parser.add_argument("--events", type=Path, default=FIXTURE)
    args = parser.parse_args()
    tokenizer = tiktoken.get_encoding("o200k_base")
    with tempfile.TemporaryDirectory(prefix="exception-selector.", dir=args.trial) as directory:
        print(json.dumps(run(Path(directory), args.trial, args.freeze, tokenizer.encode_ordinary,
                             fixture_path=args.events), indent=2))
