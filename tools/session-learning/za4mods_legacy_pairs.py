"""Compare one original versus recaptured target in the same legacy catalog."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import tempfile

if __name__ == "__main__":
    sys.dont_write_bytecode = True

from derived_applicability import engine, replay
from offline_retrieval_refinement import RefinementCandidate
from retrieval_method_comparison import TESTS

FIXTURE = TESTS / "evaluation/za4mods_legacy_pairs.json"
METHODS = ("current", "bm25", "clean_bm25")


def replace_target(catalog, old_id, new):
    if sum(lesson["id"] == old_id for lesson in catalog) != 1:
        raise ValueError(f"Expected exactly one target {old_id}")
    if any(lesson["id"] == new["id"] != old_id for lesson in catalog):
        raise ValueError(f"Replacement ID collides with a background lesson: {new['id']}")
    return [new if lesson["id"] == old_id else lesson for lesson in catalog]


def summary_inputs(trial):
    freeze = json.loads((trial / "freeze.json").read_text())
    fixture = (trial / "replays.json").read_bytes()
    cases = json.loads(fixture)
    if (fixture != FIXTURE.read_bytes() or cases["source_commit"] != freeze["revision"]
            or hashlib.sha256(fixture).hexdigest() != freeze["prompt_labels_sha256"]):
        raise ValueError("Frozen prompts or source commit changed.")
    source = trial / "source"
    hashes = {str(path.relative_to(source)): hashlib.sha256(path.read_bytes()).hexdigest()
              for path in sorted(source.rglob("*")) if path.is_file()}
    if hashes != freeze["file_sha256"]:
        raise ValueError("Frozen ZA4Mods source bytes changed.")
    lessons = [engine.upgrade_lesson_record(json.loads(path.read_text()), authority="project")
               for path in sorted((source / ".session-learning/lessons").glob("*.json"))]
    return cases["cases"], lessons


def summarize(rows):
    applicable = [row for row in rows if row["applicable"]]
    correct = [row for row in applicable if row["matched"]]
    return {
        "correct": len(correct), "missed": len(applicable) - len(correct),
        "weighted_correct": sum(row["impact"] for row in correct),
        "weighted_possible": sum(row["impact"] for row in applicable),
        "target_extraneous": sum(row["matched"] and not row["applicable"] for row in rows),
        "unjudged_emissions": sum(len(row["background"]) for row in rows),
        "context_chars": sum(row["context_chars"] for row in rows),
        "missed_by_case": {
            case: sum(not row["matched"] for row in applicable if row.get("case") == case)
            for case in sorted({row["case"] for row in applicable if "case" in row})
        },
    }


def accepted_capture(trial, case, old):
    path = trial / "recaptured" / case["id"] / "check.json"
    receipt = json.loads(path.read_text())
    if not (receipt["native_valid"] and receipt["structural_pass"] and receipt["audit_pass"]):
        raise ValueError(f"Recapture failed validation for {case['id']}")
    lesson = receipt["lesson"]
    if lesson["authority"] != "project" or lesson["status"] != "active":
        raise ValueError(f"Expected an active project lesson for {case['id']}")
    if (lesson["scope"]["type"] != old["scope"]["type"]
            or set(lesson["scope"]["paths"]) != set(old["scope"]["paths"])):
        raise ValueError(f"Recapture changed the project scope for {case['id']}")
    if receipt["scope_probe"] != {"a": [lesson["id"]], "b": []}:
        raise ValueError(f"Recapture failed project isolation for {case['id']}")
    return lesson


def replay_case(base, lessons, target, case, arm):
    project = base / "project"
    (project / ".git").mkdir(parents=True)
    store = project / ".session-learning"
    store.mkdir()
    raw_catalog = engine.render_retrieval_catalog(lessons)
    (store / "retrieval.json").write_bytes(raw_catalog)
    active = json.loads(raw_catalog)["lessons"]
    keys = {row["id"]: row["id"] for row in active}
    candidate = RefinementCandidate(arm, active, "alder", {})
    home, data = base / "home", base / "data"
    home.mkdir()
    data.mkdir()
    engine.init_user_store(project, home_dir=home)
    config = home / ".agents/session-learning/config.json"
    config.parent.mkdir(parents=True, exist_ok=True)
    config.write_text('{"schema_version":1,"activity_audit_enabled":false}')
    lookup = {row["id"]: row for row in active}
    results = []
    for index, (kind, event_kind, text, applicable) in enumerate(case["replays"]):
        event = (f"{case['id']}:{kind}", kind, "za4mods", event_kind, text, [target] if applicable else [])
        row = replay(candidate, event, {"za4mods": project}, home, data, f"pair-{index}", keys)
        emitted = row["emitted"]
        context = engine._hook_context("UserPromptSubmit", [lookup[key] for key in emitted],
                                       engine.DEFAULT_CONFIG["max_context_characters"]).get(
                                           "hookSpecificOutput", {}).get("additionalContext", "")
        results.append({"case": case["id"], "kind": kind, "applicable": applicable,
                        "matched": target in emitted, "impact": case["impact"],
                        "background": [key for key in emitted if key != target],
                        "context_chars": len(context), "handler_ms": row["hook_ms"]})
    return results, len(active)


def run(trial, base, accepted):
    cases, catalog = summary_inputs(trial)
    if not accepted or accepted - {case["id"] for case in cases}:
        raise ValueError("Pass at least one reviewed case, using frozen case IDs.")
    rows = {method: {"original": [], "recaptured": []} for method in METHODS}
    sizes = set()
    for case in cases:
        if case["id"] not in accepted:
            continue
        original = next(lesson for lesson in catalog if lesson["id"] == case["source_id"])
        replacement = accepted_capture(trial, case, original)
        for method in METHODS:
            for variant, target, lessons in (
                ("original", original, catalog),
                ("recaptured", replacement, replace_target(catalog, original["id"], replacement)),
            ):
                replayed, size = replay_case(base / case["id"] / method / variant,
                                             lessons, target["id"], case, method)
                rows[method][variant].extend(replayed)
                sizes.add(size)
    if len(sizes) != 1:
        raise ValueError("Catalog size changed between paired arms.")
    return {"paired_cases": sorted(accepted), "active_catalog_size": sizes.pop(),
            "results": {method: {variant: {"summary": summarize(events), "events": events}
                                 for variant, events in results.items()}
                        for method, results in rows.items()}}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--trial", required=True, type=Path)
    parser.add_argument("--accept", action="append", required=True)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix="paired-replay.", dir=args.trial) as tmp:
        print(json.dumps(run(args.trial, Path(tmp), set(args.accept)), indent=2))
