# Captured Lesson Application Comparison

Compare the shorter routing guide at `34d3a38` with the single shared-lesson authoring guide at `c3d3b61`. Keep both candidates pinned on the capture-efficiency branch while `dev` is in daily use.

## Cases

The [private case pack](../../tests/session-learning/evaluation/capture_application_cases.json) has four independent synthetic conventions. Each describes a verified correction applicable across the user's projects. Visible follow-up tasks state only the interface and task. Reference implementations, alternative implementations, and executable expected values stay outside the agent environment.

| Case | Required convention | Alternative the checks distinguish |
| --- | --- | --- |
| CLI validation response | Emit structured JSON on stdout and use status 4 for semantic field errors. | Ordinary stderr diagnostics and conventional failure statuses. |
| Profile patch | Omission preserves, null removes, and empty text stores an empty override. | Plain dictionary merge and handling all falsey values alike. |
| Invoice rounding | Parse text as Decimal, sum exactly, and round the total once with half-up rounding. | Rounding each line and using the default midpoint policy. |
| Revisioned reducer | Reject duplicate or stale revisions, preserve tombstones, and advance on newer equal-value writes. | Applying arrival order, dropping deletes, and treating equal values as no-ops. |

## Matched episodes

1. For each case, run one fresh capture per guide with the same correction and request. Alternate which guide runs first across cases. Require complete native usage, one correct active user lesson linked to one evidence record, clean audit, and unchanged project files. Record capture failures even if no lesson is available for a later run.
2. For each qualifying capture, copy only its actual canonical store and derived retrieval files to a fresh installed follow-up fixture. Verify the exact prompt selects the lesson and verify that the native installed hooks are enabled and trusted. Keep the correction, reference implementations, and private check data outside the follow-up sandbox.
3. Run the same follow-up prompt in separate sessions for both saved lessons and a control with an initialized empty store. Compare developer-context receipt before the first relevant edit and executable output. Run checks for generated code in a disposable, network-disabled sandbox. Keep the oracle data available only after the actor has exited. Report independently whether the lesson is valid, the hook delivered it, and the resulting code passed.
4. Report each matched case and all failures. A control pass marks behavior an agent could choose without the lesson. A delivery failure leaves application of that lesson unverified. Compare token and tool costs alongside correctness. Four synthetic cases support case-level findings about the two guides.

The case pack has a model-free check that runs every reference solution, blank starter, and plausible alternative. The live design requires up to 20 episodes: eight captures, eight follow-ups using the captured lessons, and four no-lesson controls. Admission requires a separate paid-run ceiling. Start with one complete case before spending the rest of the allocation.
