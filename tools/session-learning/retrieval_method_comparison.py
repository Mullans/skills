"""Offline, held-out comparison through the real Codex hook handler."""
import argparse
from collections import Counter
import json
import math
from pathlib import Path
import re
import statistics
import subprocess
import sys
import tempfile
from time import perf_counter
from unittest.mock import patch

if __name__ == "__main__":
    sys.dont_write_bytecode = True

TESTS = Path(__file__).resolve().parents[2] / "tests/session-learning"
sys.path.insert(0, str(TESTS))
from test_session_learning_v2 import evidence, session_learning as engine, v1_lesson

FIXTURE = TESTS / "evaluation/retrieval_methods.json"
ARMS = ("current", "bm25", "semantic", "hybrid")
ORIGINAL = engine._lesson_score
LINE = re.compile(r"^- \[(local|project):lesson\.comparison\.([^]]+)\]")
# Fixed exploratory cutoffs, declared before evaluating this fixture.
LEXICAL_MIN = 3.5
DENSE_MIN = .53
HYBRID_MIN = .8


def recall_counts(expected, emitted):
    return len(expected & emitted), len(expected - emitted), len(emitted - expected)


def words(text):
    return re.findall(r"[a-z0-9]+", text.lower())


class BM25:
    def __init__(self, documents):
        self.counts = [Counter(word for text, _ in fields for word in words(text))
                       for fields in documents]
        self.weights = [Counter() for _ in documents]
        for fields, weights in zip(documents, self.weights, strict=True):
            for text, weight in fields:
                for word in words(text):
                    weights[word] += weight
        self.lengths = [sum(count.values()) for count in self.counts]
        average = max(1, statistics.mean(self.lengths))
        self.normalizers = [1.2 * (.25 + .75 * length / average) for length in self.lengths]
        frequencies = Counter(word for counts in self.counts for word in counts)
        self.idf = {word: math.log1p((len(documents) - count + .5) / (count + .5))
                    for word, count in frequencies.items()}

    def scores(self, query):
        terms = {word: self.idf[word] for word in sorted(set(words(query))) if word in self.idf}
        return [sum(idf * weights[word] * 2.2 / (weights[word] + normalizer)
                    for word, idf in terms.items() if word in weights)
                for weights, normalizer in zip(self.weights, self.normalizers, strict=True)]


def bm25_scores(query, documents):
    return BM25(documents).scores(query)


def qualifying_score(original, relevance, minimum):
    if original >= 25 or relevance < minimum:
        return original
    # The production engine uses integer scores. Preserve direct matches above fallbacks.
    return 25 + min(20, int((relevance - minimum) * 12))


class Encoder:
    def __init__(self, model_dir):
        import numpy as np
        import onnxruntime as ort
        from tokenizers import Tokenizer

        self.np = np
        self.tokenizer = Tokenizer.from_file(str(model_dir / "tokenizer.json"))
        self.tokenizer.enable_padding()
        self.tokenizer.enable_truncation(max_length=256)
        options = ort.SessionOptions()
        options.intra_op_num_threads = 1
        options.inter_op_num_threads = 1
        self.session = ort.InferenceSession(str(model_dir / "model.onnx"), options,
                                            providers=["CPUExecutionProvider"])
        self.inputs = {item.name for item in self.session.get_inputs()}

    def encode(self, texts):
        tokens = self.tokenizer.encode_batch(texts)
        arrays = {
            "input_ids": self.np.array([token.ids for token in tokens], dtype="int64"),
            "attention_mask": self.np.array([token.attention_mask for token in tokens], dtype="int64"),
            "token_type_ids": self.np.array([token.type_ids for token in tokens], dtype="int64"),
        }
        output = self.session.run(None, {key: arrays[key] for key in self.inputs})[0]
        mask = arrays["attention_mask"][..., None]
        pooled = (output * mask).sum(axis=1) / mask.sum(axis=1)
        return pooled / self.np.maximum(self.np.linalg.norm(pooled, axis=1, keepdims=True), 1e-12)


class Candidate:
    def __init__(self, arm, records, encoder):
        self.arm = arm
        self.encoder = encoder
        self.positions = {record["id"]: i for i, record in enumerate(records)}
        fields = [[(record["title"], 2), (record["trigger"], 2), (record["statement"], 1),
                   (record["safe_step"], 1)] for record in records]
        self.lexical = BM25(fields) if arm in {"bm25", "hybrid"} else None
        self.vectors = (encoder.encode([". ".join(text for text, _ in row) for row in fields])
                        if arm in {"semantic", "hybrid"} else None)
        self.relevance = None

    def query(self, text):
        lexical = self.lexical.scores(text) if self.lexical is not None else None
        dense = None if self.vectors is None else self.vectors @ self.encoder.encode([text])[0]
        if self.arm == "bm25":
            return lexical, LEXICAL_MIN
        if self.arm == "semantic":
            return dense, DENSE_MIN
        fused = [.5 * min(1.5, word / LEXICAL_MIN) + .5 * max(0, meaning) / DENSE_MIN
                 for word, meaning in zip(lexical, dense, strict=True)]
        return fused, HYBRID_MIN

    def score(self, lesson, **kwargs):
        start = perf_counter()
        original = ORIGINAL(lesson, **kwargs)
        if self.arm == "current" or original >= 25:
            score = original
        else:
            if self.relevance is None:
                self.relevance, self.minimum = self.query(kwargs["text"])
            relevance = self.relevance[self.positions[lesson["id"]]]
            score = qualifying_score(original, relevance, self.minimum)
        self.retrieval_ms += (perf_counter() - start) * 1000
        return score


def fixture():
    data = json.loads(FIXTURE.read_text())
    records, events = [], []
    for key, authority, title, trigger, statement, step, paraphrase, negative in data["lessons"]:
        records.append(dict(id=f"lesson.comparison.{key}", authority=authority, title=title,
                            trigger=trigger, statement=statement, safe_step=step))
        events.extend([
            (f"{key}-literal", "literal", "atlas", "prompt", f"Please {trigger}.", [key]),
            (f"{key}-paraphrase", "paraphrase", "atlas", "edit", paraphrase, [key]),
            (f"{key}-negative", "near-negative", "atlas", "prompt", negative, []),
        ])
    events.extend((f"extra-{i}", group, project, kind, text, targets)
                  for i, (group, project, kind, text, targets) in enumerate(data["extra_events"]))
    return records, events


def seed(base, records):
    atlas, birch, home, data = (base / name for name in ("atlas", "birch", "home", "data"))
    for folder in (atlas, birch, home, data):
        folder.mkdir()
    for project in (atlas, birch):
        (project / ".git").mkdir()
    engine.init_user_store(atlas, home_dir=home)
    for authority in ("local", "project"):
        proof = {**evidence(), "authority": authority, "situation": "Synthetic benchmark only."}
        changes = [{"path": f".session-learning/evidence/{proof['id']}.json", "json": proof}]
        for record in records:
            if record["authority"] != authority:
                continue
            lesson = v1_lesson(scope_type="repository")
            lesson.update(id=record["id"], authority=authority, title=record["title"],
                          statement=record["statement"], triggers=[record["trigger"]],
                          safe_path=[record["safe_step"]], anti_pattern=[],
                          schema_version=engine.LESSON_SCHEMA_VERSION, version=engine.SKILL_VERSION,
                          delivery={"mode": "dynamic", "host": None, "path": None,
                                    "instruction_path": "AGENTS.md" if authority == "project" else None, "enforcement_target": None})
            changes.append({"path": f".session-learning/lessons/{lesson['id']}.json", "json": lesson})
        engine.apply_manifest(atlas, {"manifest_schema_version": 3, "origin": "current_session",
                                      "changes": changes}, authority=authority, home_dir=home)
    config = home / ".agents/session-learning/config.json"
    config.parent.mkdir(parents=True, exist_ok=True)
    config.write_text('{"schema_version":1,"activity_audit_enabled":false}')
    return {"atlas": atlas, "birch": birch}, home, data


def replay(candidate, root, home, data, event, session):
    event_id, group, _, kind, text, targets = event
    payload = {"cwd": str(root), "session_id": session}
    if kind == "prompt":
        payload.update(hook_event_name="UserPromptSubmit", prompt=text)
    else:
        payload.update(hook_event_name="PreToolUse", tool_name="Edit", tool_input={"description": text})
    candidate.relevance = None
    candidate.retrieval_ms = 0
    with patch.object(engine, "_lesson_score", candidate.score):
        start = perf_counter()
        result = engine.handle_hook_event(payload, host="codex", home_dir=home, data_dir=data)
        hook_ms = (perf_counter() - start) * 1000
    context = result.get("hookSpecificOutput", {}).get("additionalContext", "")
    emitted = {}
    for line in context.splitlines():
        match = LINE.match(line)
        if match:
            emitted[match[2]] = len(line)
        elif line.startswith("- ["):
            raise ValueError(f"Unexpected emitted lesson: {line}")
    correct, missed, extra = recall_counts(set(targets), emitted.keys())
    assert len(emitted) <= engine.DEFAULT_CONFIG["max_lessons_per_event"]
    assert len(context) <= engine.DEFAULT_CONFIG["max_context_characters"]
    return dict(id=event_id, group=group, kind=kind, correct=correct, missed=missed, extra=extra,
                extra_chars=sum(size for key, size in emitted.items() if key not in targets),
                expected=targets, emitted=list(emitted), retrieval_ms=candidate.retrieval_ms, hook_ms=hook_ms)


def timing(values):
    return dict(p50=statistics.median(values), p95=sorted(values)[math.ceil(.95 * len(values)) - 1])


def summarize(rows):
    return {key: sum(row[key] for row in rows) for key in ("correct", "missed", "extra", "extra_chars")}


def candidate_for(arm, records, project, encoder):
    return Candidate(arm, [row for row in records
                          if row["authority"] == "local" or project == "atlas"], encoder)


def cold_probe(model_dir, projects, home, data, events, arms):
    """Include fresh Python startup and one project's index build on every call."""
    samples = {arm: [] for arm in ARMS}
    # Literal, tool paraphrase, near-negative, compound, other project, unrelated.
    probes = [next(i for i, event in enumerate(events) if event[1] == group)
              for group in ("literal", "paraphrase", "near-negative", "compound",
                            "other-project", "unrelated")]
    for repeat in range(3):
        for offset, index in enumerate(probes):
            rotation = (offset + repeat) % len(ARMS)
            for arm in ARMS[rotation:] + ARMS[:rotation]:
                project = events[index][2]
                session = f"cold-{arm}-{repeat}-{index}"
                command = [sys.executable, __file__, "--model-dir", str(model_dir), "--worker",
                           arm, str(index), str(projects[project]), str(home), str(data), session]
                start = perf_counter()
                output = subprocess.check_output(command, timeout=15)
                samples[arm].append((perf_counter() - start) * 1000)
                assert json.loads(output)["emitted"] == arms[arm]["events"][index]["emitted"]
    for arm, values in samples.items():
        arms[arm]["fresh_python_ms"] = timing(values)


def run(model_dir, base, repeats):
    records, events = fixture()
    projects, home, data = seed(base, records)
    start = perf_counter()
    encoder = Encoder(model_dir)
    model_ms = (perf_counter() - start) * 1000
    arms = {}
    for arm in ARMS:
        start = perf_counter()
        candidates = {project: candidate_for(arm, records, project, encoder)
                      for project in projects}
        arms[arm] = dict(rows=[], index_ms=(perf_counter() - start) * 1000, candidates=candidates)
    for repeat in range(repeats):
        for i, event in enumerate(events):
            project = event[2]
            rotation = (i + repeat) % len(ARMS)
            for arm in ARMS[rotation:] + ARMS[:rotation]:
                row = replay(arms[arm]["candidates"][project], projects[project], home, data,
                             event, f"{arm}-{repeat}-{i}")
                arms[arm]["rows"].append(row)
    for result in arms.values():
        result.pop("candidates")
        rows = result.pop("rows")
        quality = rows[:len(events)]
        for initial, repeated in zip(quality * repeats, rows, strict=True):
            assert initial["emitted"] == repeated["emitted"], repeated["id"]
        result.update(quality=summarize(quality), events=quality,
                      groups={group: summarize([row for row in quality if row["group"] == group])
                              for group in sorted({row["group"] for row in quality})},
                      **{key: timing([row[key] for row in rows]) for key in ("retrieval_ms", "hook_ms")})
    cold_probe(model_dir, projects, home, data, events, arms)
    return dict(model_init_ms=model_ms, repeats=repeats, cold_samples_per_arm=18, arms=arms)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model-dir", type=Path, required=True)
    parser.add_argument("--repeats", type=int, default=7)
    parser.add_argument("--worker", nargs=6, help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.repeats < 1:
        parser.error("--repeats must be positive")
    if args.worker:
        arm, index, root, home, data, session = args.worker
        records, events = fixture()
        event = events[int(index)]
        encoder = Encoder(args.model_dir) if arm in {"semantic", "hybrid"} else None
        candidate = candidate_for(arm, records, event[2], encoder)
        print(json.dumps(replay(candidate, Path(root), Path(home), Path(data), event, session)))
    else:
        with tempfile.TemporaryDirectory(prefix="retrieval-methods.") as directory:
            print(json.dumps(run(args.model_dir, Path(directory), args.repeats), indent=2))
