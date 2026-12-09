"""Offline reciprocal-rank fusion on existing hook candidates."""
import argparse
import hashlib
import itertools
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
from time import perf_counter
from unittest.mock import patch

if __name__ == "__main__":
    sys.dont_write_bytecode = True

from derived_applicability import LINE, applies, derive
from offline_retrieval_refinement import RefinementCandidate
from retrieval_applicability import copy_launcher
from retrieval_expansion import evidence_fields, evidence_query, summary_inputs
from retrieval_method_comparison import BM25, TESTS, engine, timing

HOLDOUT = TESTS / "evaluation/za4mods_fusion_holdout.json"
PREVIOUS = TESTS / "evaluation/za4mods_retrieval_holdout.json"
TASK_BREAK = re.compile(r";|\n|\b(?:separately|additionally|meanwhile|finally)\b", re.I)
ARMS = ("clean_bm25", "fusion", "segmented")
DEFAULT_MAX = engine.DEFAULT_CONFIG["max_lessons_per_event"]


def dense_ranks(scores):
    positions = {}
    for key, score in sorted(scores.items(), key=lambda item: -item[1]):
        if score <= 0:
            break
        if score not in positions:
            positions[score] = len(positions) + 1
    return {key: positions[score] for key, score in scores.items() if score in positions}


def fusion_scores(legs, weights, damping):
    ranks = [dense_ranks(scores) for scores in legs]
    return {key: sum(weight * (damping + 1) / (damping + rank[key])
                     for weight, rank in zip(weights, ranks, strict=True) if key in rank) / sum(weights)
            for key in set().union(*ranks)}


def fuse(candidates, legs, weights, damping, floor=0):
    scores = fusion_scores(legs, weights, damping)
    return sorted((key for key in candidates if scores.get(key, 0) >= floor),
                  key=lambda key: -scores.get(key, 0))


class FusionCandidate(RefinementCandidate):
    def __init__(self, arm, catalog, evidence, settings):
        super().__init__("clean_bm25", catalog, "alder", {})
        self.arm = arm
        self.settings = settings
        self.provenance_index = (BM25([evidence_fields(record, evidence) for record in catalog])
                                 if arm != "clean_bm25" else None)
        self.action_cues = {record["id"]: derive(record) for record in catalog}
        self.path_matches = set()

    def score(self, lesson, **kwargs):
        score = super().score(lesson, **kwargs)
        if self.arm != "clean_bm25" and score >= 25 and any(
            engine._path_matches(pattern, path)
            for pattern in lesson["scope"]["paths"] for path in kwargs["event_paths"]
        ):
            self.path_matches.add(lesson["id"])
        return score

    def order(self, text, ranked):
        if self.arm == "clean_bm25" or not ranked:
            return ranked
        by_id = {row["id"]: row for row in ranked}
        segments = ([segment.strip() for segment in TASK_BREAK.split(text) if segment.strip()]
                    if self.arm == "segmented" else [text])

        def one_task(segment):
            raw = self.lexical.scores(segment)
            evidence = self.provenance_index.scores(evidence_query(segment))
            lexical = {}
            supporting = {}
            action = {}
            normalized = engine._normalize_text(segment)
            for key, lesson in by_id.items():
                index = self.positions[key]
                lexical[key] = raw[index] if raw[index] >= 3.5 else 0
                supporting[key] = evidence[index] if evidence[index] >= 3.5 else 0
                explicit = any(engine._normalize_text(trigger) in normalized for trigger in lesson["triggers"])
                scoped = key in self.path_matches and len(segments) == 1
                action[key] = 3 if explicit else 2 if scoped else int(applies(segment, self.action_cues[key]))
            return fuse(list(by_id), (lexical, supporting, action), **self.settings)

        if len(segments) <= 1:
            return [by_id[key] for key in one_task(segments[0] if segments else text)]
        ranked_tasks = [one_task(segment) for segment in segments]
        order = dict.fromkeys(key for group in itertools.zip_longest(*ranked_tasks)
                              for key in group if key is not None)
        return [by_id[key] for key in order]


def hook(candidate, original, payload, kwargs, observe=None, maximum=None):
    candidate.path_matches.clear()
    candidate.relevance = None
    candidate.retrieval_ms = 0
    text = payload.get("prompt") or "\n".join(engine._string_values(payload.get("tool_input")))
    render = engine._hook_context

    def on_context(event_name, ranked, limit, max_lessons=None):
        ordered = candidate.order(text, ranked)
        response = render(event_name, ordered, limit, maximum if maximum is not None else max_lessons)
        if observe is not None:
            observe(ordered, response)
        return response

    with (patch.object(engine, "_lesson_score", candidate.score),
          patch.object(engine, "_hook_context", on_context)):
        return original(payload, **kwargs)


def summarize(rows):
    opportunities = sum(len(row["expected"]) for row in rows)
    correct = sum(len(set(row["expected"]) & set(row["emitted"])) for row in rows)
    return dict(
        possible=opportunities, correct=correct, missed=opportunities - correct,
        critical_possible=sum(len(row["critical_expected"]) for row in rows),
        critical_delivered=sum(row["critical_delivered"] for row in rows),
        critical_top8=sum(row["critical_top8"] for row in rows),
        top8=sum(row["top8"] for row in rows),
        compound_events=sum(len(row["expected"]) > 1 for row in rows),
        compound_complete=sum(len(row["expected"]) > 1 and set(row["expected"]) <= set(row["emitted"])
                              for row in rows),
        target_extraneous=sum(row["target_extraneous"] for row in rows),
        irrelevant_tokens=sum(row["irrelevant_tokens"] for row in rows),
        unjudged_tokens=sum(row["unjudged_tokens"] for row in rows),
        total_tokens=sum(row["total_tokens"] for row in rows),
    )


def load(trial, split):
    training, canonical = summary_inputs(trial)
    proofs = {row["id"]: row for path in (trial / "source/.session-learning/evidence").glob("*.json")
              if (row := json.loads(path.read_text()))}
    previous = json.loads(PREVIOUS.read_text())
    seen = {case["source_id"] for case in [*training, *previous["cases"]]}
    holdout = json.loads(HOLDOUT.read_text())
    if seen & holdout["targets"].keys() or holdout["source_commit"] != previous["source_commit"]:
        raise ValueError("Fresh topic split or source mismatch.")
    if split == "train":
        cases = [*training, *previous["cases"]]
        targets = {case["source_id"]: case["impact"] for case in cases}
        events = [(f"{case['id']}:{label}", kind, text, [case["source_id"]] if accepts else [],
                   [] if accepts else [case["source_id"]])
                  for case in cases for label, kind, text, accepts in case["replays"]]
    else:
        events, targets = holdout["events"], holdout["targets"]
    if any(not set(event[3] + event[4]) <= targets.keys() or set(event[3]) & set(event[4])
           for event in events):
        raise ValueError("Event labels must name disjoint applicable and judged irrelevant lessons.")
    return canonical, proofs, targets, events


def prepare(base, canonical):
    root, home, data = (base / name for name in ("project", "home", "data"))
    (root / ".git").mkdir(parents=True)
    store = root / ".session-learning"
    store.mkdir()
    raw = engine.render_retrieval_catalog(canonical)
    active = json.loads(raw)["lessons"]
    provenance = {row["id"]: row["provenance"] for row in canonical}
    for row in active:
        row["provenance"] = provenance[row["id"]]
    (store / "retrieval.json").write_bytes(raw)
    home.mkdir()
    data.mkdir()
    engine.init_user_store(root, home_dir=home)
    config = home / ".agents/session-learning/config.json"
    config.parent.mkdir(parents=True, exist_ok=True)
    config.write_text(json.dumps({"schema_version": 1, "activity_audit_enabled": False,
                                 "python_path": sys.executable}))
    return root, home, data, active


def event_payload(event, root, session):
    payload = {"cwd": str(root), "session_id": session}
    if event[1] == "edit":
        tool_input = {"description": event[2]}
        if len(event) > 5:
            tool_input["file_path"] = event[5]
        payload.update(hook_event_name="PreToolUse", tool_name="Edit", tool_input=tool_input)
    else:
        payload.update(hook_event_name="UserPromptSubmit", prompt=event[2])
    return payload


def inspect_context(candidate, event, root, home, data, targets, encode, session, max_lessons):
    expected, negatives = map(set, event[3:5])
    critical = {key for key in expected if targets[key] == 4}
    observed = {}

    def observe(ordered, response):
        observed.update(ordered=ordered, response=response)

    payload = event_payload(event, root, session)
    start = perf_counter()
    hook(candidate, engine.handle_hook_event, payload, dict(host="codex", home_dir=home, data_dir=data),
         observe=observe, maximum=max_lessons)
    elapsed = (perf_counter() - start) * 1000
    context = observed["response"].get("hookSpecificOutput", {}).get("additionalContext", "")
    lines = context.splitlines()
    lesson_lines = {match[2]: line for line in lines if (match := LINE.match(line))}
    emitted = set(lesson_lines)
    top8 = {row["id"] for row in observed["ordered"][:8]}
    # Charge only judged negatives as irrelevant. Background text has no label.
    unknown = emitted - expected - negatives

    def token_cost(removed):
        if not removed:
            return 0
        retained = [line for key, line in lesson_lines.items() if key not in removed]
        without = "\n".join([lines[0], *retained]) if retained else ""
        return max(0, len(encode(context)) - len(encode(without)))

    return dict(id=event[0], expected=sorted(expected), emitted=list(lesson_lines),
                critical_expected=sorted(critical), critical_delivered=len(emitted & critical),
                critical_top8=len(top8 & critical), top8=len(top8 & expected),
                target_extraneous=len(emitted & negatives), unjudged_emissions=len(unknown),
                unjudged_tokens=token_cost(unknown), irrelevant_tokens=token_cost(emitted & negatives),
                total_tokens=len(encode(context)), handler_ms=elapsed)


def stage(arms, events, fixture, proofs, targets, encode, settings, run_id, repeats, max_lessons=None):
    root, home, data, catalog = fixture
    candidates = {arm: FusionCandidate(arm, catalog, proofs, settings) for arm in arms}
    rows = {arm: [] for arm in arms}
    for repeat in range(repeats):
        for index, event in enumerate(events):
            offset = (repeat + index) % len(arms)
            for arm in arms[offset:] + arms[:offset]:
                rows[arm].append(inspect_context(candidates[arm], event, root, home, data, targets, encode,
                                                 f"{run_id}-{arm}-{repeat}-{index}", max_lessons))
    results = {}
    for arm, values in rows.items():
        first = values[:len(events)]
        assert all(row["emitted"] == prior["emitted"]
                   for row, prior in zip(values, first * repeats, strict=True))
        results[arm] = dict(summary=summarize(first), events=first,
                            handler_ms=timing([row["handler_ms"] for row in values]))
    return results


def worker(arm):
    bundle = json.loads(Path(os.environ["FUSION_BUNDLE"]).read_text())
    candidate = FusionCandidate(arm, bundle["catalog"], bundle["proofs"], bundle["settings"])
    original = engine.handle_hook_event

    def route(payload, **kwargs):
        return hook(candidate, original, payload, kwargs) or {"evaluationAbstained": True}

    with patch.object(engine, "handle_hook_event", route):
        return engine.main()


def launcher_timing(base, fixture, events, proofs, settings, results):
    launcher = copy_launcher(base, "retrieval_fusion")
    node = shutil.which("node")
    if node is None:
        raise RuntimeError("Node is required for packaged-launcher measurement.")
    project, home, data, catalog = fixture
    bundle = base / "fusion-bundle.json"
    bundle.write_text(json.dumps(dict(catalog=catalog, proofs=proofs, settings=settings)))
    # One prompt match, one tool event, one close negative, and two- and three-lesson cases.
    indices = [next(i for i, event in enumerate(events) if condition(event)) for condition in (
        lambda e: "direct" in e[0], lambda e: e[1] == "edit", lambda e: bool(e[4]),
        lambda e: len(e[3]) == 2, lambda e: len(e[3]) == 3,
    )]
    durations = {arm: [] for arm in ARMS}
    for attempt in range(4):
        for offset, index in enumerate(indices):
            rotation = (offset + attempt) % len(ARMS)
            for arm in ARMS[rotation:] + ARMS[:rotation]:
                env = {**os.environ, "HOME": str(home), "USERPROFILE": str(home), "PLUGIN_DATA": str(data),
                       "EVAL_ARM": arm, "PYTHONDONTWRITEBYTECODE": "1", "FUSION_BUNDLE": str(bundle)}
                payload = event_payload(events[index], project, f"launcher-{attempt}-{index}-{arm}")
                start = perf_counter()
                process = subprocess.run([node, str(launcher), "--host", "codex"],
                                         input=json.dumps(payload), text=True, env=env,
                                         capture_output=True, check=True, timeout=4)
                durations[arm].append((perf_counter() - start) * 1000)
                context = json.loads(process.stdout).get("hookSpecificOutput", {}).get("additionalContext", "")
                emitted = [match[2] for line in context.splitlines() if (match := LINE.match(line))]
                assert emitted == results[arm]["events"][index]["emitted"]
    for arm, values in durations.items():
        results[arm]["launcher_ms"] = timing(values)


def run(base, trial, split, freeze, encode, with_launcher):
    canonical, proofs, targets, events = load(trial, split)
    fixture = prepare(base, canonical)
    sources = (Path(__file__), HOLDOUT, PREVIOUS, trial / "replays.json", trial / "freeze.json",
               Path(engine.__file__),
               *(Path(__file__).with_name(name) for name in ("offline_retrieval_refinement.py",
                 "retrieval_method_comparison.py", "derived_applicability.py", "retrieval_expansion.py")))
    signature = {path.name: hashlib.sha256(path.read_bytes()).hexdigest() for path in sources}
    if split == "train":
        grid = []
        for index, (weights, floor) in enumerate(itertools.product(((2, 1, 1), (1, 2, 1), (2, 1, 2)),
                                                                    (0, .35, .55))):
            settings = dict(weights=weights, floor=floor, damping=10)
            result = stage(("fusion",), events, fixture, proofs, targets, encode, settings, f"grid-{index}", 1)
            grid.append(dict(settings=settings, summary=result["fusion"]["summary"]))
        settings = min(grid, key=lambda row: (
            -row["summary"]["critical_delivered"], -row["summary"]["correct"],
            -row["summary"]["compound_complete"], row["summary"]["irrelevant_tokens"],
            row["summary"]["total_tokens"],
        ))["settings"]
        with freeze.open("x") as stream:
            json.dump(dict(settings=settings, signature=signature, grid=grid), stream, indent=2)
    else:
        frozen = json.loads(freeze.read_text())
        if frozen["signature"] != signature:
            raise ValueError("Scoring source or labels changed after training.")
        settings = frozen["settings"]
    results = stage(ARMS, events, fixture, proofs, targets, encode, settings, split, 5)
    budget_probe = None
    if split == "test":
        if with_launcher:
            launcher_timing(base, fixture, events, proofs, settings, results)
        # Diagnostic only. Raise the lesson-count cap and preserve the existing character budget.
        compounds = [event for event in events if len(event[3]) > 1]
        budget_probe = stage(ARMS, compounds, fixture, proofs, targets, encode, settings, "five-slots", 1, 5)
    return dict(split=split, active=len(fixture[-1]), events=len(events), settings=settings,
                results=results, budget_probe=budget_probe)


if __name__ == "__main__":
    import tiktoken

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("split", choices=("train", "test"))
    parser.add_argument("--trial", type=Path, required=True)
    parser.add_argument("--freeze", type=Path, required=True)
    parser.add_argument("--launcher", action="store_true")
    args = parser.parse_args()
    tokenizer = tiktoken.get_encoding("o200k_base")
    with tempfile.TemporaryDirectory(prefix="retrieval-fusion.", dir=args.trial) as directory:
        print(json.dumps(run(Path(directory), args.trial, args.split, args.freeze,
                             tokenizer.encode_ordinary, args.launcher), indent=2))
