# Create One Project Lesson

Use this recipe after retrospective preflight and reconciliation identify one new, verified repository-specific rule. Apply the evidence, promotion, and privacy gates from [decision-policy.md](decision-policy.md). Select project authority and dynamic delivery using **Choose one authority** and **Choose delivery** in [authority-routing.md](authority-routing.md).

Use two JSON files in permitted scratch space. Replace every example value with the applicable lesson and evidence. For dynamic project delivery, set `instruction_path` to the repository-relative instruction index, usually `AGENTS.md`. For unverified guidance use candidate status and delivery `{"mode":"none"}`. The CLI derives provenance, usage, timestamps, and other record defaults from the supplied evidence.

`lesson.json`

```json
{
  "id": "lesson.report-header-row",
  "title": "Keep the report header in the first row",
  "statement": "For this repository's report schema, put the header in row one so the internal reader can find it.",
  "kind": "guardrail",
  "status": "active",
  "scope": {"type": "repository", "paths": []},
  "triggers": ["generate monthly report", "report header position"],
  "anti_pattern": ["Put title rows above the header."],
  "safe_path": ["Write the header first and put display titles in report metadata."],
  "exceptions": [],
  "delivery": {"mode": "dynamic", "instruction_path": "AGENTS.md"}
}
```

`evidence.json`

```json
{
  "schema_version": 2,
  "record_type": "evidence",
  "id": "evidence.report-header-row",
  "authority": "project",
  "session_id": "session-report-header-review",
  "signal": "explicit_user_correction",
  "situation": "The internal reader loaded a generated monthly report.",
  "attempted_behavior": "A display title preceded the header.",
  "feedback": "The internal reader expects the header in row one.",
  "corrected_behavior": "Wrote the header first and kept the title in report metadata.",
  "outcome": "The internal reader accepted the corrected report.",
  "created_at": "2026-12-08T12:00:00Z"
}
```

Use the installed helper path and the project root. Run the audit separately after the write succeeds.

```sh
python <helper> create-lesson lesson.json --root <root> --authority project --evidence evidence.json
python <helper> audit --root <root> --authority both --json
```

Use CLI feedback if a payload needs correction. For an update, conflict, special delivery mode, or coordinated change, follow the relevant section of [patch-authoring.md](patch-authoring.md).
