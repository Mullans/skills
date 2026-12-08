#!/usr/bin/env python3
"""Development-only C01 paired rebuild measurement (stdlib; no source writes).

Run with uv run python tests/session-learning/benchmark_rebuild_validation.py
  --source /path/to/ZA4Mods --output /path/to/results.json
The baseline is the actual committed module, not a simulated validator toggle.
"""
import argparse
import copy
import hashlib
import json

from pathlib import Path
import platform
import statistics
import subprocess
import sys
import tempfile
import time
import types
from typing import Any

REPO = Path(__file__).resolve().parents[2]
RUNTIME = Path("plugins/mullans-productivity/skills/session-learning/scripts/session_learning.py")
BASELINE = "9925dbbef2ad8e699630564486692d5609d6299f"
sys.dont_write_bytecode = True


def git(root, *args):
    return subprocess.check_output(["git", "-C", str(root), *args])


def sha(content):
    return hashlib.sha256(content).hexdigest()


def load(name, code):
    module = types.ModuleType(name)
    module.__file__ = str(REPO / RUNTIME)
    exec(compile(code, module.__file__, "exec"), module.__dict__)
    return module


def summary(values):
    return {"n": len(values), "mean_ms": statistics.mean(values),
            "median_ms": statistics.median(values), "stdev_ms": statistics.stdev(values),
            "min_ms": min(values), "max_ms": max(values)}


def integrity(source):
    paths = sorted((source / ".session-learning").rglob("*")) + [source / "AGENTS.md"]
    return {"head": git(source, "rev-parse", "HEAD").decode().strip(),
            "status": git(source, "status", "--porcelain=v1").decode(),
            "files": {p.relative_to(source).as_posix(): sha(p.read_bytes()) for p in paths if p.is_file()}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--samples", type=int, default=30)
    args = parser.parse_args()
    if args.samples < 2:
        parser.error("--samples must be at least 2")
    source = args.source.resolve()
    before = integrity(source)
    baseline_code = git(REPO, "show", f"{BASELINE}:{RUNTIME.as_posix()}")
    candidate_code = (REPO / RUNTIME).read_bytes()
    engines = {"baseline": load("c01_baseline", baseline_code), "candidate": load("c01_candidate", candidate_code)}
    source_bytes = {p.name: p.read_bytes() for p in sorted((source / ".session-learning/lessons").glob("*.json"))}
    if len(source_bytes) != 83:
        raise ValueError(f"expected ZA4Mods 83-record pool; got {len(source_bytes)}")
    sys.path.insert(0, str(REPO / "tests/session-learning"))
    from test_session_learning_v2 import v1_lesson
    synthetic = {}
    for i in range(5):
        record = copy.deepcopy(v1_lesson())
        record["id"] = f"lesson.synthetic.{i:03d}"
        synthetic[f"{record['id']}.json"] = json.dumps(record).encode()
    result = {"baseline_commit": BASELINE, "baseline_runtime_sha256": sha(baseline_code),
              "candidate_parent_commit": git(REPO, "rev-parse", "HEAD").decode().strip(),
              "candidate_runtime_sha256": sha(candidate_code),
              "runtime_patch": git(REPO, "diff", BASELINE, "--", RUNTIME.as_posix()).decode(),
              "tool_sha256": sha(Path(__file__).read_bytes()),
              "environment": {"python": sys.version, "platform": platform.platform(),
                              "timer": "perf_counter_ns", "time_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())},
              "method": "30 alternating paired samples per pool by default; warm in-process rebuild; output files absent before each call; setup, imports, source copy, removal and verification untimed; structural-only microcost uses preloaded normalized records; no hooks measured",
              "source_before": before, "pools": {}}
    fixture_platform = "windows" if sys.platform == "win32" else "macos" if sys.platform == "darwin" else "linux"
    fixtures = REPO / f"temp_{fixture_platform}_live_fixture"
    fixtures.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=fixtures) as temp:
        for pool, content in (("za4mods83", source_bytes), ("synthetic5", synthetic)):
            root = Path(temp) / pool
            lessons = root / ".session-learning/lessons"
            lessons.mkdir(parents=True)
            for name, data in content.items():
                (lessons / name).write_bytes(data)
            outputs = [root / ".session-learning" / name for name in ("index.md", "retrieval.json")]
            loaded, errors = engines["candidate"]._load_records(root / ".session-learning", "lessons")
            assert not errors, errors
            normalized = [(engines["candidate"].upgrade_lesson_record(engines["candidate"]._public_record(r), authority="project"), Path(r["_path"])) for r in loaded]
            def validate():
                for record, path in normalized:
                    errors = engines["candidate"]._validate_current_lesson_record(record, path, root, check_projections=False)
                    assert not errors, errors
            validate()
            expected = None
            for engine in engines.values():
                for path in outputs:
                    path.unlink(missing_ok=True)
                engine.rebuild_index(root)
                current = [p.read_bytes() for p in outputs]
                if expected is not None:
                    assert expected == current
                expected = current
            samples = []
            for i in range(args.samples):
                row: dict[str, Any] = {"order": ["baseline", "candidate"] if i % 2 == 0 else ["candidate", "baseline"]}
                for name in row["order"]:
                    for path in outputs:
                        path.unlink(missing_ok=True)
                    start = time.perf_counter_ns()
                    engines[name].rebuild_index(root)
                    row[name + "_ms"] = (time.perf_counter_ns() - start) / 1e6
                    assert [p.read_bytes() for p in outputs] == expected
                    assert {p.name: p.read_bytes() for p in lessons.glob("*.json")} == content
                start = time.perf_counter_ns()
                validate()
                row["validation_only_ms"] = (time.perf_counter_ns() - start) / 1e6
                row["paired_delta_ms"] = row["candidate_ms"] - row["baseline_ms"]
                samples.append(row)
            smoke = subprocess.run([sys.executable, str(REPO / RUNTIME), "rebuild-index", "--root", str(root),
                                    "--home-dir", str(Path(temp) / "home")], capture_output=True, text=True, timeout=30)
            assert smoke.returncode == 0, smoke.stderr
            result["pools"][pool] = {"records": len(content), "lesson_input_sha256": {name: sha(data) for name, data in content.items()},
                                      "samples": samples, "summaries": {key: summary([s[key] for s in samples]) for key in
                                      ("baseline_ms", "candidate_ms", "paired_delta_ms", "validation_only_ms")},
                                      "valid_cli_smoke": {"returncode": smoke.returncode, "stdout": smoke.stdout, "stderr": smoke.stderr}}
    after = integrity(source)
    assert before == after, "read-only source changed during measurement"
    result["source_after_equals_before"] = True
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"output": str(args.output), "source_unchanged": True,
                      "pools": {key: value["summaries"] for key, value in result["pools"].items()}}, indent=2))


if __name__ == "__main__":
    main()
