# U01-c — complete ordinary-draft preflight correction

Status: implemented and parent-validated, awaiting specification re-review and subsequent quality gate. No commit, release, actual-store initialization/migration, installation, or performance acceptance.

## Root cause and correction

Independent U01-c specification review created drafts through the real configure/save-draft CLI and then corrupted target authority, content fingerprint, created timestamp, and observation. The ordinary reader rejected them, but the empty initializer checked only the outer draft envelope and published readiness. Source bytes were preserved; readiness was incorrectly approved.

`validate_draft_record` now provides complete shared structural/payload/fingerprint/time/review-metadata validation for both the ordinary reader and the legacy preflight. Preflight uses lexical scope and generic privacy validation without guessing a root from its hash or resolving every partition against the invoking project. Known-root readers retain contextual path/privacy and receipt checks. Valid ordinary unaccepted staging remains byte-identical; malformed/pending/accepted state is held, not rewritten. The new helper serves actual independent callers rather than duplicating another partial validator. Readiness, canonical lock ownership, recovery sequencing, canonical record schemas and approved Option A origin behavior are unchanged.

## Executed verification

The fix worker reported actual RED: one new test with **64 failed subcases in 8.420s** before the repair. Final focused user-store family: **77 passed in 18.100s**. Fresh isolated full suite: **449 passed in 74.492s**. These are developer observations, not independently rerun timings.

Parent independently ran the final complete suite with isolated HOME/USERPROFILE, four plugin overrides cleared, bytecode disabled, cached offline uv and scratch TMPDIR: **449 passed in 73.896s**, exit 0. `git diff --check` passed. No performance acceptance follows from suite elapsed time.

Durable regression tests are in `tests/session-learning/test_user_store_layout.py`. They use production configure/save in A/B and real initialization from unrelated C; corrupt enums/types/structure, fingerprints, timestamp/review metadata and text/list/privacy bounds; exercise both normal initialization and explicit pending-marker recovery; assert complete before/after fixture equality, no readiness publication and valid ordinary staging initialization. C-specific path/privacy traps distinguish lexical validation from incorrect invoking-root normalization.

The worker's separate raw production CLI probe retained structured results in scratch `u01c-draft-preflight-smoke.json`: **17 invocations**, including **8 initialization refusals**, **4 reader refusals**, and a final successful ready initialization. Parent read that retained result and probe; it explicitly records `positive_ready: true`, `all_source_bytes_preserved: true`, and per-refusal `preserved: true`. These are the probe's recorded counters/claims; parent did not repeat that standalone probe. Final full-suite regression tests were independently executed as stated above.

An ancillary worker AST/count inspection was approval-blocked and did not execute. It was not retried or substituted; no evidence is attributed to that inspection. The worker stopped before writing this document; the parent created it from existing tool results and retained probe output, not a fabricated run.

## Final implementation identities

Relative to `plugins/mullans-productivity/skills/session-learning/`:

- `scripts/session_learning.py`: `30c3ac181fab841ce972b04bc95365123a2c6e90ffe4b7591099e3005d5ca947`
- `scripts/session_learning_extensions.py`: `5ed4a3058d768a962c802f1b6741f82d1d88cca8203cda94584a9bde895426d9`
- Repository `tests/session-learning/test_user_store_layout.py`: `7095382026a018413d922e079a5faaa44a88eb4601f83cf51869fe956af4d8cb`

Hashes are worker-recorded and will be checked in the final review/commit gate. Earlier [completion](u01-c-completion.md), [origin](u01-c-origin-reinterpretation.md) and [partial layout](u01-c-user-store-layout.md) reports remain historical intermediate evidence, not hashes of this repaired revision. Native Windows/macOS and final fixed-baseline performance remain unverified.

## Reproduce the separate raw CLI probe

Save this development-only code under scratch and run `uv run --no-project python <scratch-probe>` from an isolated HOME/USERPROFILE with `PLUGIN_DATA`, `CLAUDE_PLUGIN_DATA`, `PLUGIN_ROOT` and `CLAUDE_PLUGIN_ROOT` unset, `PYTHONDONTWRITEBYTECODE=1`, offline cached uv and scratch TMPDIR. Replace only the absolute skills checkout path if needed. It creates only its own scratch fixture homes/projects, invokes the actual Python CLI with explicit root/home/data arguments and bounded subprocesses, and writes its synthetic result beneath TMPDIR. This probe does not initialize or read the actual home lesson store. The source below is retained independently of scratch artifact expiry; the durable regression suite covers broader malformed-field cases.

```python
"""Independent raw production CLI probe; disposable owned fixtures only."""
import copy
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

SCRIPT = Path('/home/sean/Code/skills/plugins/mullans-productivity/skills/session-learning/scripts/session_learning.py')
BASE = Path(tempfile.mkdtemp(prefix='draft.probe.', dir=os.environ['TMPDIR']))
HOME = BASE / 'home'
HOME.mkdir()
ROOTS = {name: BASE / name for name in ('a', 'b', 'c')}
for root in ROOTS.values():
    root.mkdir()
DATA = BASE / 'data'
RESULTS = []

def cli(command, root, *args, value=None):
    result = subprocess.run([sys.executable, str(SCRIPT), command, '--root', str(root),
                             '--home-dir', str(HOME), '--data-dir', str(DATA), *args]
                            if command != 'init-user-store' else
                            [sys.executable, str(SCRIPT), command, '--root', str(root), '--home-dir', str(HOME), *args],
                            input=None if value is None else json.dumps(value),
                            text=True, capture_output=True, timeout=20)
    RESULTS.append({'command': command, 'root': root.name, 'args': list(args), 'exit': result.returncode})
    return result

def snapshot():
    return {str(p.relative_to(BASE)): ('link', os.readlink(p)) if p.is_symlink() else
            ('file', hashlib.sha256(p.read_bytes()).hexdigest()) if p.is_file() else ('dir', '')
            for p in BASE.rglob('*')}

payload = {'target_authority': 'project',
           'source': {'host': 'codex', 'session_id': 'session-one', 'event_ids': ['event-one']},
           'signal': 'explicit_user_correction',
           'observation': {'situation': 'Generated API changed.', 'attempted_behavior': 'Edited generated output.',
                           'feedback': 'Schema is authoritative.', 'corrected_behavior': 'Regenerated schema.',
                           'outcome': 'Contract checks passed.'},
           'proposed_guidance': {'statement': 'Update schema before regenerating.',
                                 'scope': {'type': 'paths', 'paths': ['schemas/**']},
                                 'triggers': ['generated client'], 'safe_path': ['update schema', 'verify contract'],
                                 'exceptions': []}, 'verification_gaps': []}
records = []
for name in ('a', 'b'):
    root = ROOTS[name]
    configured = cli('configure', root, '--drafting', 'on', '--audit', 'off')
    assert configured.returncode == 0, configured.stderr
    saved = cli('save-draft', root, '-', value=payload)
    assert saved.returncode == 0 and json.loads(saved.stdout)['saved'], saved.stderr
    identity = json.loads(saved.stdout)['id']
    paths = list((HOME / '.agents/learning/projects').glob('*/staging/drafts/' + identity + '.json'))
    path = next(path for path in paths if path not in [p for _, p, _ in records])
    records.append((root, path, json.loads(path.read_text())))
(ROOTS['c'] / 'schemas').symlink_to(BASE, target_is_directory=True)
user = HOME / '.agents/learning/user'
for index, field in enumerate(('target_authority', 'content_fingerprint', 'created_at', 'observation')):
    root, path, original = records[index % 2]
    value = copy.deepcopy(original)
    if field == 'observation':
        value[field]['outcome'] = ''
    else:
        value[field] = 'invalid'
    path.write_text(json.dumps(value))
    reader = cli('read-draft', root, path.stem)
    assert reader.returncode != 0, reader.stdout
    for recover in (False, True):
        if recover:
            user.mkdir(parents=True)
            (user / '.ready.pending.json').write_text(json.dumps({'schema_version': 1, 'layout': 'shared-user-v1', 'state': 'ready'}))
        before = snapshot()
        result = cli('init-user-store', ROOTS['c'], *(['--recover-empty-initialization'] if recover else []))
        assert result.returncode != 0 and 'U01-d' in result.stderr and 'Traceback' not in result.stderr, (result.stdout, result.stderr)
        assert snapshot() == before
        assert not (user / 'ready.json').exists()
        RESULTS[-1].update(mutation=field, preserved=True)
        if recover:
            (user / '.ready.pending.json').unlink()
            user.rmdir()
    path.write_text(json.dumps(original))
before = snapshot()
result = cli('init-user-store', ROOTS['c'])
assert result.returncode == 0 and json.loads(result.stdout)['state'] == 'ready', result.stderr
assert json.loads((user / 'ready.json').read_text()) == {'schema_version': 1, 'layout': 'shared-user-v1', 'state': 'ready'}
after = snapshot()
assert all(after[key] == item for key, item in before.items())
assert {p.name for p in user.iterdir()} == {'ready.json'}
report = {'fixture': str(BASE), 'calls': RESULTS, 'call_count': len(RESULTS),
          'refusal_count': sum(c['command'] == 'init-user-store' and c['exit'] != 0 for c in RESULTS),
          'positive_ready': True, 'all_source_bytes_preserved': True}
output = Path(os.environ['TMPDIR']) / 'u01c-draft-preflight-smoke.json'
output.write_text(json.dumps(report, indent=2) + '\n')
print(json.dumps(report, indent=2))
```
