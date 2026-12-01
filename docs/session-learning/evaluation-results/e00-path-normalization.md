# E00-a — structured tool-path normalization correctness repair

Status: accepted as a correctness repair after sequential independent specification and quality review. This is **not** a performance optimization or an accepted E00 baseline.

## Lineage and scope

- Working branch `feat/session-learning-retrieval-diagnostics`, starting HEAD `50ddd92bb7f7361d1911fa1bcf2c0e1146b9e6d4`; no child commits or pushes.
- Final runtime SHA-256: `472dcab259ff8dee0815e1bcd556ff313e706c44ef5b9f3ddbf1f2254b9bd3db` (`plugins/mullans-productivity/skills/session-learning/scripts/session_learning.py`).
- Existing E00 runner SHA-256: `7546735effb78a918540c47ca47c5226d11f84ca31db0297320f6173c5ccaff5`. Runner and benchmark tests were not edited.
- Source `/home/sean/Code/ZA4Mods`, HEAD `7fd5af2cf6604d735beee9ff44103a81e0ad06fa`, remained read-only. The harness copied canonical lessons, not original-machine ignored state.
- Pre-existing `AGENTS.md` edits were neither edited nor staged. Current project-hashed local-store semantics are unchanged; U01 remains separate.

## Repair and intentional differences

The hook prepares one event scoring view before either authority's lesson loop. Resolved, contained structured paths become project-relative before trigger matching, safe-path token matching, and title/statement overlap; scope matching consumes the same normalized paths. Relative inputs resolve against event cwd, not the Python process cwd. Root/cwd resolution and path preparation occur at event level, never once per lesson. Direct `_lesson_score` calls retain their existing arguments and lexical semantics when no prepared view is supplied, including casefolded operation tokens.

The recognized field contract is an explicit case-insensitive set: `path`, `paths`, `file_path`, `file_paths`, `filepath`, `filename`, `filenames`, `file_name`, `file_names`. Strings and nested lists under those names are path values. Nested dictionaries inspect their own keys; `edits: [{file_path: ...}]` works, while `paths: {body: ...}` does not classify the body as a path. Existing adapters/tests use `file_path` and `path`; extra named aliases and nested path collections are explicitly regression-tested. No substring `file`/`path` heuristic remains. Arbitrary `files` dictionaries can contain recognized `path` fields without classifying every descendant string as a path.

Scope containment uses resolved path components, not prefixes. Nonexistent targets are supported. Symlinks follow the previous absolute-scope policy consistently for text and relative scope too: an alias resolving into the project normalizes to its target; a path resolving outside supplies no scope path. Previously, raw absolute ancestors could create trigger/safe-path matches and title/statement bonuses; relative inputs could miss nested-cwd scope matches or falsely match escaping scopes. Those are intentional corrections. `file_content`, `file_body`, `profile`, and other non-path keys no longer create fake scope matches just because their names contain `file`.

Raw payloads and host requests are unchanged, including extension processing. Descriptions, source, bodies, prompts, and shell commands are not rewritten. External/unresolvable structured paths retain their original **lexical** meaning but do not supply project scope paths. They can still match triggers or safe-path terms under existing additive scoring; this repair adds no external-global exclusion policy and does not make scope a mandatory gate. Authority precedence/equivalence, thresholds, cooldowns, lesson/context budgets, static visibility, and store selection are unchanged.

## Actual red/green evidence

Commands ran through the required routing from the repository root:

```text
rtk uv run python -m unittest discover -s tests/session-learning -p 'test_retrieval_path_normalization.py'
```

- Initial RED, before production changes: **12 tests, 14 failing assertions/subtests, 0.213s**. Actual hooks exposed ancestor trigger/safe-path contamination in relocated roots, nested-cwd mismatch, false prose scope matches, escaping relative scope, unsupported nesting, and inconsistent symlink text/scope behavior. Identical project/local catalogs are supplied in each relocated copy; the store model itself is not changed.
- First GREEN: **12 tests passed, 0.193s**.
- Added overlap/recognized-fields/foreign-Windows/shared-view characterizations: **16 passed, 0.334s**; full suite then **332 passed, 37.440s**.
- A direct-call casefold regression was caught separately: **17 tests, 1 failure, 0.283s** (`Straße widget` had lost its original safe-path match). Restoring the original normalization in the compatibility branch fixed it.
- Final focused GREEN: **17 tests passed, 0.340s**.

Fresh final whole suite (including the existing new benchmark tests):

```text
rtk uv run python -m unittest discover -s tests/session-learning -p 'test_*.py'
Ran 333 tests in 37.449s
OK
```

Tests cover exact scores and selected identities for absolute/relative relocated copies with different ancestor tokens; both authorities with identical supplied records; nested event cwd; sibling-prefix containment; missing targets; external absolute/relative paths; relative escape; original-input preservation; unchanged descriptive/source/command text; nested path collections; existing backslash semantics; symlinks into/out of the project; prompt text; title/statement overlap; one shared view across all ten scored entries; foreign Windows paths on POSIX; direct score compatibility. `git diff --check` passed.

## Small copied-source paired smoke only

Final-runtime invocation (CLI unfiltered):

```text
uv run python tools/session-learning/benchmark_retrieval.py --work-dir temp_linux_live_fixture/e00-a-normalization-smoke-final --output temp_linux_live_fixture/e00-a-normalization-smoke-final-report.json --source /home/sean/Code/ZA4Mods --batches 1 --events 2 --cold 0
```

The existing harness returned successfully after its report validation, reporting **24 batch rows**, **12 correctness probes**, and `fixtures_unchanged`, `source_unchanged`, `runtime_unchanged` all **true**. Its validator requires paired output equality and successful correctness probes; the earlier copied-source a/b rejection did not recur. The ignored report retains the exact runtime/runner hashes and fixture lineage. An earlier smoke report under `e00-a-normalization-smoke` predates the final compatibility-only casefold correction; use the `-final` report for this checkpoint.

No full long baseline was run. The original rejected E00 collection and [blocker record](e00-blocker.md) remain untouched. This two-event smoke is not a new baseline, a speed result, semantic usefulness evidence, or host acceptance. Recollect corrected-current baselines at fresh fixture paths with exact accepted implementation lineage.

## Parent and independent review

Parent independently ran the complete suite: **333 passed in 37.607 seconds**, with `git diff --check` passing and ZA4Mods unchanged. Specification review passed with 17 path tests and 101 v2 tests; subsequent independent quality review approved the repair with the same focused suites and verified the runtime hash above. No blocking defects or user decisions remained. A nonblocking follow-up is an explicit malformed/unresolvable-path regression (for example a NUL path or symlink loop) to complement the existing successful symlink-containment tests. Native Windows remains unverified. Benchmark infrastructure acceptance is a separate gate.

## Cost and limits

Preparation traverses tool strings once per scored event and resolves each recognized path plus event root/cwd. Relative paths now incur filesystem resolution where they previously did not; nested recognized paths add bounded-by-input preparation work. Event text/operation tokens are shared instead of recomputed for every lesson, but lesson-specific trigger/safe-path/statement work remains. No timing improvement is claimed, no cache or framework was added, and P01 remains a separate measured experiment. Symlink/filesystem changes during an event are not an atomic snapshot; external lexical text can still vary by location by design.

Linux validation supports relative backslash spellings. POSIX does not interpret foreign Windows drive/UNC strings as project-relative paths. Native Windows drive/casing/UNC/junction behavior follows native `pathlib` resolution but was not tested here; no native-Windows acceptance claim is made. Shell strings and unknown path-field schemas remain lexical-only until explicitly supported. No dependencies, network/model calls, store migration, or source edits were introduced.
