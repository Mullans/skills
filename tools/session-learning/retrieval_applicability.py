"""Evaluate BM25 with a local subject-and-action check through the packaged launcher."""
import argparse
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

from retrieval_method_comparison import (
    Candidate, LINE, TESTS, engine, fixture, replay as replay_hook, seed, summarize, timing, words,
)

DATA = TESTS / "evaluation/retrieval_applicability.json"
ARMS = ("bm25", "bm25_plus")
SEGMENTS = re.compile(r";|\n|\b(?:separately|additionally|meanwhile)\b", re.IGNORECASE)


def load():
    records, previous = fixture()
    data = json.loads(DATA.read_text())
    conditions = data["conditions"]
    assert set(conditions) == {record["id"].split(".")[-1] for record in records}
    return records, conditions, {"previous": previous, "fresh": data["events"]}


def probe_prior_intent(candidate, root, home, data):
    probes = json.loads(DATA.read_text())["context_probes"]
    rows = []
    for key, description, intent, targets in probes:
        for variant, text in (("description", description),
                              ("with_prior_intent", f"{description}\n{intent}")):
            event = (key, variant, "atlas", "edit", text, targets)
            rows.append(replay(candidate, root, home, data, event, f"intent-{key}-{variant}"))
    return rows


def applies(text, condition):
    subjects, actions = condition
    for segment in SEGMENTS.split(text):
        normalized = f" {' '.join(words(segment))} "
        matching_subjects = [phrase for phrase in subjects if f" {phrase} " in normalized]
        for action in actions:
            if f" {action} " in normalized and any(subject != action for subject in matching_subjects):
                return True
    return False


def replay(candidate, root, home, data, event, session):
    candidate.event_text = event[4]
    return replay_hook(candidate, root, home, data, event, session)


class ApplicabilityCandidate(Candidate):
    def __init__(self, arm, records, project, conditions):
        self.check_applicability = arm == "bm25_plus"
        super().__init__("bm25", [record for record in records
                                if project == "atlas" or record["authority"] == "local"], None)
        self.conditions = conditions
        self.event_text = ""

    def score(self, lesson, **kwargs):
        score = super().score(lesson, **kwargs)
        if not self.check_applicability or score < 25:
            return score
        start = perf_counter()
        text = kwargs["text"]
        direct = any(engine._normalize_text(trigger) in text for trigger in lesson["triggers"])
        scoped = any(engine._path_matches(pattern, path)
                     for pattern in lesson["scope"]["paths"] for path in kwargs["event_paths"])
        key = lesson["id"].split(".")[-1]
        if not (direct or scoped or applies(self.event_text, self.conditions[key])):
            score = 0
        self.retrieval_ms += (perf_counter() - start) * 1000
        return score


def worker(arm):
    """Enter the real hook CLI from the copied launcher's Python entry point."""
    records, conditions, _ = load()
    candidate = ApplicabilityCandidate(arm, records, os.environ["EVAL_PROJECT"], conditions)
    candidate.retrieval_ms = 0
    original_handler = engine.handle_hook_event

    def report_abstention(payload, **kwargs):
        candidate.event_text = payload.get("prompt", "") or "\n".join(
            engine._string_values(payload.get("tool_input"))
        )
        result = original_handler(payload, **kwargs)
        return result or {"evaluationAbstained": True}

    with (patch.object(engine, "_lesson_score", candidate.score),
          patch.object(engine, "handle_hook_event", report_abstention)):
        return engine.main()


def copy_launcher(base, module="retrieval_applicability"):
    launcher = TESTS.parents[1] / "plugins/mullans-productivity/bin/session-learning-hook.js"
    plugin = base / "plugin"
    (plugin / "bin").mkdir(parents=True)
    shutil.copyfile(launcher, plugin / "bin" / launcher.name)
    shim = plugin / "skills/session-learning/scripts/session_learning.py"
    shim.parent.mkdir(parents=True)
    shim.write_text(
        f"import os, sys\nsys.path.insert(0, {str(Path(__file__).resolve().parent)!r})\n"
        f"from {module} import worker\n"
        "raise SystemExit(worker(os.environ['EVAL_ARM']))\n"
    )
    return plugin / "bin" / launcher.name


def timed_launcher(launcher, node, arm, project, roots, home, data, event, session, *,
                   extra_env=None, lesson_line=LINE):
    _, _, _, kind, text, _ = event
    payload = {"cwd": str(roots[project]), "session_id": session}
    if kind == "prompt":
        payload.update(hook_event_name="UserPromptSubmit", prompt=text)
    else:
        payload.update(hook_event_name="PreToolUse", tool_name="Edit", tool_input={"description": text})
    env = {**os.environ, "HOME": str(home), "USERPROFILE": str(home), "PLUGIN_DATA": str(data),
           "EVAL_ARM": arm, "EVAL_PROJECT": project, "PYTHONDONTWRITEBYTECODE": "1"}
    env.update(extra_env or {})
    start = perf_counter()
    process = subprocess.run(
        [node, str(launcher), "--host", "codex"], input=json.dumps(payload), text=True,
        env=env, capture_output=True, check=True, timeout=4,
    )
    elapsed = (perf_counter() - start) * 1000
    # A silent launcher failure must not masquerade as a successful abstention.
    output = json.loads(process.stdout)
    context = output.get("hookSpecificOutput", {}).get("additionalContext", "")
    emitted = [match[2] for line in context.splitlines() if (match := lesson_line.match(line))]
    return elapsed, emitted


def compare(before, after):
    changes = {key: [] for key in ("lost_correct", "gained_correct", "removed_extra", "added_extra")}
    for baseline, gated in zip(before, after, strict=True):
        assert baseline["id"] == gated["id"]
        targets = set(baseline["expected"])
        removed = set(baseline["emitted"]) - set(gated["emitted"])
        added = set(gated["emitted"]) - set(baseline["emitted"])
        for key, ids in (("lost_correct", removed & targets), ("gained_correct", added & targets),
                         ("removed_extra", removed - targets), ("added_extra", added - targets)):
            changes[key].extend([baseline["id"], lesson] for lesson in sorted(ids))
    return changes


def run(base, repeats):
    records, conditions, suites = load()
    roots, home, data = seed(base, records)
    (home / ".agents/session-learning/config.json").write_text(json.dumps({
        "schema_version": 1, "activity_audit_enabled": False, "python_path": sys.executable,
    }))
    candidates = {arm: {project: ApplicabilityCandidate(arm, records, project, conditions)
                        for project in roots} for arm in ARMS}
    results = {}
    for name, events in suites.items():
        observations = {arm: [] for arm in ARMS}
        for repeat in range(repeats):
            for i, event in enumerate(events):
                project = event[2]
                order = ARMS if (i + repeat) % 2 == 0 else ARMS[::-1]
                for arm in order:
                    row = replay(candidates[arm][project], roots[project], home, data, event,
                                 f"{name}-{repeat}-{i}-{arm}")
                    observations[arm].append(row)
        results[name] = {}
        for arm, rows in observations.items():
            first = rows[:len(events)]
            assert all(row["emitted"] == initial["emitted"]
                       for row, initial in zip(rows, first * repeats, strict=True))
            results[name][arm] = {
                "quality": summarize(first), "events": first,
                **{key: timing([row[key] for row in rows]) for key in ("retrieval_ms", "hook_ms")},
            }
        results[name]["changes"] = compare(*(results[name][arm]["events"] for arm in ARMS))
    launcher = copy_launcher(base)
    node = shutil.which("node")
    if node is None:
        raise RuntimeError("Node is required for packaged launcher timings")
    samples = {arm: [] for arm in ARMS}
    # Entire fresh set includes negative-only calls, prompts, pre-tool events, and other-project calls.
    for repeat in range(3):
        for i, event in enumerate(suites["fresh"]):
            for arm in (ARMS if (repeat + i) % 2 == 0 else ARMS[::-1]):
                elapsed, emitted = timed_launcher(launcher, node, arm, event[2], roots, home, data,
                                                  event, f"launcher-{repeat}-{i}-{arm}")
                assert emitted == results["fresh"][arm]["events"][i]["emitted"], (arm, event[0])
                samples[arm].append(elapsed)
    for arm, values in samples.items():
        results["fresh"][arm]["launcher_ms"] = timing(values)
    results["prior_intent_probes"] = probe_prior_intent(
        candidates["bm25_plus"]["atlas"], roots["atlas"], home, data,
    )
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repeats", type=int, default=7)
    args = parser.parse_args()
    if args.repeats < 1:
        parser.error("--repeats must be positive")
    with tempfile.TemporaryDirectory(prefix="applicability.") as directory:
        print(json.dumps(run(Path(directory), args.repeats), indent=2))
