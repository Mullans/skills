# U01-a — project-private operational routing

## Boundary

Only `staging()` in `session_learning_extensions.py` changes production behavior:
construct `home_path(home)/.agents/learning/projects/project_key(root)/staging`
directly, independent of canonical `store_path()`. No new wrapper, canonical
routing, lock, discovery, revision, marker, schema, or migration changes.
Default project/local canonical locations and canonical receipt routing remain
unchanged. No benchmark or performance claim is made for this helper change.

## Tests first

Added three tests to `test_session_learning_extensions.py` and strengthened its
existing interrupted-acceptance test. Characterization covers A/B/moved-clone
and new-home paths; copied private configuration without consent-owner
inheritance; disabled drafting; draft isolation; fallback activity; explicit
home; and acceptance handoff/recovery isolation versus canonical receipts.
Existing configuration-precedence/privacy tests are reused, not duplicated.
The independence test simulates future local canonical routing only in a mock.

Each run first created a fresh scratch directory with `mktemp -d
"$TMPDIR/u01-a-{red,green,full}.XXXXXX"` and its `home` subdirectory. The exact
shared invocation prefix was:

```sh
env -u PLUGIN_DATA -u CLAUDE_PLUGIN_DATA -u PLUGIN_ROOT -u CLAUDE_PLUGIN_ROOT \
  HOME="$isolation/home" USERPROFILE="$isolation/home" \
  UV_CACHE_DIR=/home/sean/.cache/uv \
  rtk uv run --offline --no-project python -m unittest discover -s tests/session-learning
```

- RED: prefix plus `-p test_session_learning_extensions.py -v`, before production
  edit: **43 tests, 4.663s, one expected assertion failure**. Actual staging
  followed mocked `.agents/learning/user/staging` instead of project-private
  staging. All other tests passed (characterization, not feature RED).
- GREEN: prefix plus `-p test_session_learning_extensions.py`: **43 tests,
  4.458s, OK**, after the minimal selector replacement.
- Fresh full suite: prefix unchanged: **371 tests, 52.332s, OK**.

Isolation directories: `u01-a-red.nfdAp0`, `u01-a-green.O7PalT`,
`u01-a-full.KEaTW8`, all under `/home/sean/.hermes/cache/scratch`.
HOME/USERPROFILE were set before runtime imports; no actual-home staging or
canonical store was used. Existing tests retain their repository-local ignored
`temp_linux_live_fixture` convention and explicit fixture homes/data directories.

## Additional verification and source identity

Raw `python3 .../session_learning.py {configure,save-draft,recover-acceptance}
--help --root "$isolation/project" --home-dir "$isolation/home" --data-dir
"$isolation/data"` checks all exited 0, using a separate isolated environment
(`u01-a-cli.fZRuXC`); plugin environment overrides were cleared. All four runtime
Python modules passed `ast.parse`; `git diff --check` passed.

Starting HEAD: `84ecd483fac30e8204264d4e73fb2f6f404a29f5`.
HEAD observed after validation: `162d86f5872dd6948434c65b137e808a8fc4fcc4`
(parent's concurrent documentation commit; this worker made no commits).
Validated working-tree SHA-256:

- Extensions: `48d4133155daac9bbf9583b475b621feeacd9a898a500fefbef70227287999a9`
- Focused tests: `f301fd26f269d45ee2d0b27b6ee494b40fef47c406d2860206328e5e0eaf1890`

No plan, ledger, historical report, or preexisting `AGENTS.md` edit was touched.
No installation, remote/network operation, live initialization, or migration.

## Acceptance

Parent independently ran the complete suite under isolated HOME/USERPROFILE with inherited plugin routing cleared: **371 tests passed in 52.748s**. Specification inspection passed with no required gaps; its attempted extra focused/mutation execution was approval-blocked and did not run. Quality review subsequently passed with empty security, logic, and suggestion lists on read-only inspection; both recorded source hashes matched. Neither reviewer claimed independent runtime execution. `git diff --check` passed. This accepts only the operational-selector slice; shared canonical routing, final validation and the combined performance gate remain pending.
