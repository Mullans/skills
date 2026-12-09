"""Tune retrieval on known topics and replay a frozen, topic-disjoint test split."""
import argparse
import hashlib
import itertools
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile
from time import perf_counter
from unittest.mock import patch

if __name__ == "__main__":
    sys.dont_write_bytecode = True

from derived_applicability import (
    DISTRACTOR_TRIGGERS, FIXTURE, LINE, applies, derive, engine, fixture_distractor,
    replay, seed, synthetic_record,
)
from retrieval_applicability import copy_launcher, timed_launcher
from retrieval_method_comparison import Candidate, LEXICAL_MIN, qualifying_score, summarize, timing

TEST_FIXTURE = FIXTURE.with_name("retrieval_test_topics.json")
ARMS = ("current", "bm25", "clean_bm25", "ranked")
COMMON = frozenset("the and a an of to in with as for by it on or is".split())
TRAIN_TRIGGERS = {
    "route-epoch": "route cache lookup", "fixture-ledger": "regenerate ledger fixtures",
    "bulk-review": "bulk reviewer assignment", "preview-assets": "select approved preview",
    "import-session": "restart catalog import", "archive-order": "generate report archive",
    "subprocess-partial": "import subprocess exit", "clock-fixtures": "test verification link expiry",
    "import-provenance": "diagnose imported row", "table-probes": "verify generated category boundaries",
    "state-notice": "notify background job success", "version-identifiers": "compare installed versions",
}
GRID = tuple(itertools.product((3.5, 4.5, 5.5, 6.5, 7.5), (0.0, 1.0, 2.0)))


def operation_view(view):
    text, words, operations, paths = view
    return text, words, operations - COMMON, paths


def rank_weak_candidate(lexical, applicable, minimum, bonus):
    return qualifying_score(0, lexical + bonus * applicable, minimum)


class RefinementCandidate(Candidate):
    def __init__(self, arm, lessons, project, settings):
        rows = [row for row in lessons if row["authority"] == "local" or project == "alder"]
        documents = [{**row, "trigger": " ".join(row["triggers"]),
                      "safe_step": " ".join(row["safe_path"])} for row in rows]
        super().__init__("current" if arm == "current" else "bm25", documents, None)
        self.variant = arm
        self.settings = settings
        self.cues = {row["id"]: derive(row) for row in rows} if arm == "ranked" else {}
        self.event_text = ""

    def score(self, lesson, **kwargs):
        if self.variant in {"current", "bm25"}:
            return super().score(lesson, **kwargs)
        start = perf_counter()
        kwargs["scoring_view"] = operation_view(kwargs["scoring_view"])
        legacy = engine_score(lesson, **kwargs)
        score = legacy
        if self.variant == "clean_bm25":
            if legacy < 25:
                score = qualifying_score(legacy, self.lexical_score(lesson, kwargs["text"]), LEXICAL_MIN)
        elif not self.explicit_match(lesson, **kwargs):
            lexical = self.lexical_score(lesson, kwargs["text"])
            # Keep the filtered operation match as shortlist evidence, rather than free admission.
            if lexical >= LEXICAL_MIN or legacy >= 25:
                score = rank_weak_candidate(max(lexical, LEXICAL_MIN if legacy >= 25 else 0),
                                            applies(self.event_text, self.cues[lesson["id"]]),
                                            **self.settings)
            else:
                score = 0
        self.retrieval_ms += (perf_counter() - start) * 1000
        return score

    def lexical_score(self, lesson, text):
        if self.relevance is None:
            self.relevance = self.lexical.scores(text)
        return self.relevance[self.positions[lesson["id"]]]

    @staticmethod
    def explicit_match(lesson, *, text, event_paths, **kwargs):
        return (
            any(engine._normalize_text(trigger) in text for trigger in lesson["triggers"])
            or any(engine._path_matches(pattern, path) for pattern in lesson["scope"]["paths"]
                   for path in event_paths)
        )


engine_score = engine._lesson_score


def choose_settings(rows):
    best = min(rows, key=lambda row: (-row["quality"]["correct"], row["quality"]["extra"],
                                      row["quality"]["extra_chars"], row["bonus"], row["minimum"]))
    return {key: best[key] for key in ("minimum", "bonus")}


def corpus(split, receipts):
    training = json.loads(FIXTURE.read_text())
    source = training if split == "train" else json.loads(TEST_FIXTURE.read_text())
    distractors = [case for case in training["cases"] if case["role"] == "unrelated-distractor"]
    targets = [case for case in source["cases"] if case.get("role", "target") == "target"]
    target_keys = {case["id"] for case in targets}
    assert len(target_keys) == len(targets)
    if split == "test":
        assert target_keys.isdisjoint(TRAIN_TRIGGERS)
    records = {case["id"]: fixture_distractor(case) for case in distractors}
    for case in targets:
        key = case["id"]
        records[key] = synthetic_record(case, TRAIN_TRIGGERS[key] if split == "train" else case["trigger"])
    captured = set()
    for path in receipts:
        key = path.name.removesuffix("-check.json")
        if split != "train" or key not in target_keys or key in captured:
            raise ValueError(f"Capture receipt does not belong to this training split: {path.name}")
        receipt = json.loads(path.read_text())
        lesson, proof = receipt["lesson"], receipt["evidence"]
        if (not receipt["structural_pass"] or not receipt.get("native_valid") or
                lesson["authority"] != records[key][0]["authority"]):
            raise ValueError(f"Unsuccessful or mismatched capture: {path.name}")
        records[key] = lesson, proof
        captured.add(key)
    cases = [(f"{case['id']}:{kind}", kind, project, text, expected)
             for case in targets for kind, project, text, expected in case["replays"]]
    cases.extend((f"additional:{index}", kind, project, text, expected)
                 for index, (kind, project, text, expected) in enumerate(source["additional_replays"]))
    controls = [(f"{case['id']}:{kind}", kind, project, text, expected)
                for case in distractors for kind, project, text, expected in case["replays"]]
    assert len({event[0] for event in cases}) == len(cases)
    assert len({event[3] for event in cases}) == len(cases)
    assert all(set(event[-1]) <= target_keys for event in cases)
    assert all(all(records[key][0]["authority"] == "local" for key in event[-1])
               for event in cases if event[2] == "birch")
    return records, [payload(event) for event in cases], [payload(event) for event in controls], captured


def payload(event):
    key, kind, project, text, expected = event
    # Exercise both synchronous entry points and the inherited pre-tool score.
    tool = kind in {"symptom", "paraphrase", "across-project", "near-negative"} or (
        kind == "close-negative" and sum(map(ord, key)) % 2 == 0
    )
    return key, kind, project, "edit" if tool else "prompt", text, expected


def ranking_fingerprint():
    files = [Path(__file__), Path(__file__).with_name("derived_applicability.py"),
             Path(__file__).with_name("retrieval_method_comparison.py"),
             Path(__file__).with_name("retrieval_applicability.py"), Path(engine.__file__),
             FIXTURE, TEST_FIXTURE]
    return {path.name: hashlib.sha256(path.read_bytes()).hexdigest() for path in files}


def quality(rows):
    return {**summarize(rows), "distractor_emissions": sum(len(row["distractors"]) for row in rows)}


def replay_arms(arms, lessons, roots, home, data, keys, events, settings, repeats, prefix):
    candidates = {arm: {project: RefinementCandidate(arm, lessons, project, settings)
                        for project in roots} for arm in arms}
    samples = {arm: [] for arm in arms}
    for attempt in range(repeats):
        for index, event in enumerate(events):
            offset = (attempt + index) % len(arms)
            for arm in arms[offset:] + arms[:offset]:
                row = replay(candidates[arm][event[2]], event, roots, home, data,
                             f"{prefix}-{arm}-{attempt}-{index}", keys)
                samples[arm].append(row)
    results = {}
    for arm, rows in samples.items():
        first = rows[:len(events)]
        assert all(row["emitted"] == initial["emitted"]
                   for row, initial in zip(rows, first * repeats, strict=True))
        results[arm] = dict(quality=quality(first), events=first,
                            **{key: timing([row[key] for row in rows]) for key in ("retrieval_ms", "hook_ms")})
    return results


def worker(arm):
    bundle = json.loads(Path(os.environ["REFINEMENT_BUNDLE"]).read_text())
    candidate = RefinementCandidate(arm, bundle["lessons"], os.environ["EVAL_PROJECT"], bundle["settings"])
    candidate.retrieval_ms = 0
    original = engine.handle_hook_event

    def wrapped(payload, **kwargs):
        candidate.event_text = payload.get("prompt") or "\n".join(engine._string_values(payload.get("tool_input")))
        return original(payload, **kwargs) or {"evaluationAbstained": True}

    with (patch.object(engine, "_lesson_score", candidate.score),
          patch.object(engine, "handle_hook_event", wrapped)):
        return engine.main()


def launcher_timing(base, lessons, settings, roots, home, data, keys, events, results):
    launcher = copy_launcher(base, "offline_retrieval_refinement")
    bundle = base / "refinement-bundle.json"
    bundle.write_text(json.dumps(dict(lessons=lessons, settings=settings)))
    node = shutil.which("node")
    if node is None:
        raise RuntimeError("Node is required for launcher measurements")
    groups = ("direct", "symptom", "paraphrase", "close-negative", "compound", "unrelated-event",
              "outside-project", "across-project")
    # Fixed representative subset selected without looking at emitted lessons.
    probes = [next(i for i, event in enumerate(events) if event[1] == group) for group in groups]
    samples = {arm: [] for arm in ARMS}
    for attempt in range(3):
        for offset, index in enumerate(probes):
            event = events[index]
            start = (attempt + offset) % len(ARMS)
            for arm in ARMS[start:] + ARMS[:start]:
                elapsed, ids = timed_launcher(launcher, node, arm, event[2], roots, home, data, event,
                                              f"launch-{attempt}-{index}-{arm}", lesson_line=LINE,
                                              extra_env={"REFINEMENT_BUNDLE": str(bundle)})
                assert [keys[key] for key in ids] == results[arm]["events"][index]["emitted"]
                samples[arm].append(elapsed)
    for arm, times in samples.items():
        results[arm]["launcher_ms"] = timing(times)


def run(base, split, captures, freeze, repeats, with_launcher):
    fingerprint = ranking_fingerprint()
    if split != "train":
        frozen = json.loads(freeze.read_text())
        if frozen["fingerprint"] != fingerprint:
            raise ValueError("Scoring source or fixture changed after the training freeze.")
        settings = frozen["settings"]
    records, events, controls, captured = corpus(split, captures)
    lessons = [lesson for lesson, _ in records.values()]
    keys = {lesson["id"]: key for key, (lesson, _) in records.items()}
    roots, home, data = seed(base, records)
    arguments = lessons, roots, home, data, keys
    if split == "train":
        training = []
        for minimum, bonus in GRID:
            settings = dict(minimum=minimum, bonus=bonus)
            row = replay_arms(("ranked",), *arguments, events, settings, 1, f"sweep-{minimum}-{bonus}")
            training.append({**settings, "quality": row["ranked"]["quality"]})
        settings = choose_settings(training)
        with freeze.open("x") as stream:
            json.dump(dict(settings=settings, fingerprint=fingerprint, sweep=training), stream, indent=2)
    results = replay_arms(ARMS, *arguments, events, settings, repeats, split)
    control_results = replay_arms(ARMS, *arguments, controls, settings, 1, "controls")
    for arm, result in control_results.items():
        for row in result["events"]:
            if not set(row["expected"]) <= set(row["emitted"]):
                raise ValueError(f"{arm} failed distractor control: {row}")
    if with_launcher:
        launcher_timing(base, lessons, settings, roots, home, data, keys, events, results)
    return dict(split=split, captures=sorted(captured), targets=sorted(records.keys() - DISTRACTOR_TRIGGERS.keys()),
                settings=settings, event_count=len(events), controls=len(controls),
                control_quality={arm: result["quality"] for arm, result in control_results.items()},
                results=results)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("split", choices=("train", "test"))
    parser.add_argument("--freeze", type=Path, required=True)
    parser.add_argument("--capture", action="append", type=Path, default=[])
    parser.add_argument("--repeats", type=int, default=5)
    parser.add_argument("--launcher", action="store_true")
    args = parser.parse_args()
    if args.repeats < 1 or (args.split == "train" and args.launcher):
        parser.error("use positive repeats and reserve launcher measurements for the test split")
    with tempfile.TemporaryDirectory(prefix="offline-refinement.") as directory:
        print(json.dumps(run(Path(directory), args.split, args.capture, args.freeze,
                             args.repeats, args.launcher), indent=2))
