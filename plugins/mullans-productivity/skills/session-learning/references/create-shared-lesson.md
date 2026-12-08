# Create One Shared Lesson

Use this path after the retrospective preflight passes and reconciliation identifies one new rule that applies across the user's projects. Follow the [evidence and promotion gates](decision-policy.md#evidence-and-promotion-gates) and [authority rules](authority-routing.md). Use [other authoring operations](patch-authoring.md) for project lessons, confirmations, existing evidence, drafts, conflicts, or coordinated changes.

Replace the example IDs, session ID, timestamp, and guidance with values for the observed correction. Save both payloads in a permitted private scratch directory. An active shared lesson uses dynamic delivery once the promotion gates are met. When the evidence supports retention and activation is still unverified, use `"status": "candidate"` and `"mode": "none"`, and record the verification gap in the outcome.

Save `lesson.json`:

```json
{
  "id": "lesson.inclusive-worker-expiry",
  "title": "Inclusive worker expiry",
  "statement": "Treat a job as expired at or after its deadline.",
  "kind": "guardrail",
  "status": "active",
  "scope": {"type": "repository", "paths": []},
  "triggers": ["expiry predicate", "job deadline"],
  "anti_pattern": ["Using a strict comparison for job expiry."],
  "safe_path": ["Include equality in the expiry comparison and check the deadline boundary."],
  "exceptions": [],
  "delivery": {"mode": "dynamic"}
}
```

Save `evidence.json`:

```json
{
  "schema_version": 2,
  "record_type": "evidence",
  "id": "evidence.inclusive-worker-expiry",
  "authority": "local",
  "session_id": "session-worker-expiry",
  "signal": "explicit_user_correction",
  "situation": "A worker checked whether a job had expired.",
  "attempted_behavior": "Used a strict comparison and treated the job as active at its deadline.",
  "feedback": "A job is already expired at its deadline.",
  "corrected_behavior": "Included equality in the expiry comparison.",
  "outcome": "The before, at, and after deadline checks passed.",
  "created_at": "2026-12-08T12:00:00Z"
}
```

From the scratch directory, substitute absolute paths for `<helper>` (the installed `scripts/session_learning.py`) and `<root>` (the project). Run the audit separately after creation succeeds.

```text
python <helper> create-lesson lesson.json --root <root> --authority local --evidence evidence.json
python <helper> audit --root <root> --authority both --json
```

Creation writes the lesson and evidence atomically and derives lesson provenance, timestamps, usage, and default fields. Use the returned IDs in the retrospective report. On failure, inspect the specific error before retrying. A stored hook diagnostic can coexist with a structurally clean audit.
