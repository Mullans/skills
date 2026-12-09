"""Probe exceptional hook budgets and nominate reviewed lesson composites."""
import argparse
from collections import defaultdict
from datetime import date, timedelta
import hashlib
from itertools import combinations
import json
from pathlib import Path
import sys
import tempfile
from unittest.mock import patch

if __name__ == "__main__":
    sys.dont_write_bytecode = True

from retrieval_fusion import HOLDOUT, PREVIOUS, engine, load, prepare, stage

WINDOW_DAYS = 30
MIN_SESSIONS = 5
MIN_TASK_SIGNATURES = 3
MIN_BIDIRECTIONAL_PERCENT = 70


def composite_candidates(decisions, as_of):
    """Nominate pairs/triples from independently judged same-decision applicability."""
    earliest = as_of - timedelta(days=WINDOW_DAYS - 1)
    member_sessions = defaultdict(set)
    group_sessions = defaultdict(set)
    group_tasks = defaultdict(set)
    for row in decisions:
        if not earliest <= date.fromisoformat(row["date"]) <= as_of:
            continue
        applicable = sorted(set(row["applicable"]))
        session = row["session"]
        for key in applicable:
            member_sessions[key].add(session)
        for size in (2, 3):
            for group in combinations(applicable, size):
                group_sessions[group].add(session)
                group_tasks[group].add(row["task_signature"])
    candidates = []
    for group, sessions in group_sessions.items():
        support = len(sessions)
        tasks = len(group_tasks[group])
        if support < MIN_SESSIONS or tasks < MIN_TASK_SIGNATURES:
            continue
        if any(100 * support < MIN_BIDIRECTIONAL_PERCENT * len(member_sessions[key]) for key in group):
            continue
        candidates.append(dict(members=list(group), support_sessions=support, task_signatures=tasks,
                               member_session_totals={key: len(member_sessions[key]) for key in group}))
    return sorted(candidates, key=lambda row: (-row["support_sessions"], row["members"]))


def composite_signature(lesson):
    fields = ("id", "partition", "authority", "scope", "status", "delivery", "statement", "triggers",
              "safe_path", "exceptions")
    data = {field: lesson[field] for field in fields}
    return hashlib.sha256(json.dumps(data, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def packaging_budget(lessons, max_lessons, max_characters):
    return engine._hook_context("UserPromptSubmit", lessons, max_characters, max_lessons)


def reviewed_composite(members, review, applicable, measure_tokens):
    """Check a reviewed rendition's eligibility. The review attests semantic coverage."""
    if len(members) not in {2, 3}:
        return False
    ids = {lesson["id"] for lesson in members}
    if len(ids) != len(members) or not ids <= applicable:
        return False
    partition, authority, scope = members[0]["partition"], members[0]["authority"], members[0]["scope"]
    if review.get("partition") != partition or any(
        row["partition"] != partition or row["authority"] != authority or row["scope"] != scope
        or row["status"] != "active" or row["delivery"]["mode"] != "dynamic" for row in members
    ):
        return False
    if review["signatures"] != {row["id"]: composite_signature(row) for row in members}:
        return False
    if set(review["checks"]) != ids or any(
        checks != {"condition": True, "action": True, "exceptions": True} for checks in review["checks"].values()
    ):
        return False
    raw = packaging_budget(members, len(members), 100_000)["hookSpecificOutput"]["additionalContext"]
    # Include the shared header and source-ID list when comparing a composite's rendered size.
    text = review["text"].strip()
    if not text:
        return False
    composite = f"Relevant session lessons:\n- Combined ({', '.join(sorted(ids))}): {text}"
    return len(composite) < len(raw) and measure_tokens(composite) < measure_tokens(raw)


def budget_matrix(base, trial, freeze, encode):
    canonical, proofs, targets, events = load(trial, "test")
    fixture = prepare(base, canonical)
    frozen = json.loads(freeze.read_text())
    signature = frozen["signature"]
    sources = [Path(engine.__file__), Path(__file__).with_name("retrieval_fusion.py"),
               Path(__file__).with_name("offline_retrieval_refinement.py"),
               Path(__file__).with_name("retrieval_method_comparison.py"),
               Path(__file__).with_name("derived_applicability.py"),
               Path(__file__).with_name("retrieval_expansion.py"),
               trial / "freeze.json", trial / "replays.json", HOLDOUT, PREVIOUS]
    if {path.name: hashlib.sha256(path.read_bytes()).hexdigest() for path in sources} != signature:
        raise ValueError("The frozen fusion experiment no longer matches this probe.")
    compounds = [event for event in events if len(event[3]) > 1]
    results = {}
    original = engine._hook_context
    for slots, characters in ((3, 4000), (5, 4000), (3, 8000), (5, 8000)):
        label = f"{slots}/{characters}"

        def render(event_name, ranked, _, maximum=None):
            return original(event_name, ranked, characters, maximum)

        with patch.object(engine, "_hook_context", render):
            results[label] = stage(("segmented",), compounds, fixture, proofs, targets, encode,
                                   frozen["settings"], f"budget-{slots}-{characters}", 1, slots)["segmented"]
    five_event = next(event for event in compounds if len(event[3]) == 5)
    by_id = {row["id"]: row for row in canonical}
    ideal = [by_id[key] for key in five_event[3]]
    fit = {f"{slots}/{characters}": len(packaging_budget(ideal, slots, characters)["_emitted"])
           for slots, characters in ((3, 4000), (5, 4000), (3, 8000), (5, 8000))}
    return {"catalog_records": len(fixture[-1]), "compound_events": len(compounds),
            "target_only_packing": fit, "results": results}


if __name__ == "__main__":
    import tiktoken

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--trial", required=True, type=Path)
    parser.add_argument("--freeze", required=True, type=Path)
    args = parser.parse_args()
    tokenizer = tiktoken.get_encoding("o200k_base")
    with tempfile.TemporaryDirectory(prefix="exception-budget.", dir=args.trial) as folder:
        print(json.dumps(budget_matrix(Path(folder), args.trial, args.freeze, tokenizer.encode_ordinary),
                         indent=2))
