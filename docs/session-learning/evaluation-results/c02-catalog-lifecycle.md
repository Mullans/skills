# C02 — explicit catalog lifecycle (workflow-only)

## Decision and traced paths

Accepted after sequential independent specification and quality reviews, parent verification, and combined C01b+C02 integration approval. Parent independently ran **368 tests in 52.360s** with clean `git diff --check`. Specification review ran five focused tests in 2.927s and independently reproduced the archive trial and exact catalog hash. Subsequent quality review approved with five lifecycle tests (2.961s), six source-diagnostic tests (0.419s), 13 rebuild/legacy tests (3.820s), and 13 packaging tests (0.401s). No required or material optional changes were found. Linux fixture acceptance does not imply native-Windows or real-host receipt verification.

The existing CLI is sufficient. Document explicit initialization after clone/setup
of a store with canonical lessons, plus on-demand audit and per-authority repair.
No runtime, installation, hook, schema, ignore-rule, dependency, or automatic
source-scan change is needed. No new setup command or wrapper was introduced.
U01 shared-general-home-store work remains separate: local is still project-path-hashed.

Read the approved plan C02 steps 1–5. Traced `README.md` installation/configuration,
`SKILL.md` retrospective steps 3/7/8, `patch-authoring.md` Finish,
`schema-compatibility.md`, CLI dispatch and `rebuild_index`/`audit_store`.
Existing authoring transactions generate both derived outputs; retrospective
already requires audit. Migration guidance already mentioned missing catalogs,
but the install/configuration path lacked a discoverable post-clone initialization
step. Added that operational reference and pointers, not a redundant authoring rebuild.

Direct, unfiltered `python ... rebuild-index --help`, `audit --help`, and
`hook --help` each exited 0. Rebuild accepts `--root`, `--authority project|local`,
`--home-dir`; audit additionally accepts `both`, `--json`, `--data-dir`.
The concise top-level rebuild description mentions only index.md, but the
operational guide explicitly explains both outputs; no runtime help-only edit.

## Disposable real-source trial

Runtime baseline: skills `da5480103a5aaf53a5ea733223d717e11264f010` (C01b).
Read-only source: `/home/sean/Code/ZA4Mods`, HEAD
`7fd5af2cf6604d735beee9ff44103a81e0ad06fa`; raw Git porcelain empty before/after.
Its `.gitignore:31` explicitly ignores `.session-learning/retrieval.json`.

`git archive HEAD` produced an 83 MB tracked-tree tar; extraction under scratch
copied all tracked evidence and instruction/skill projections, not `.git` or
ignored working state. No missing/untracked evidence supplementation was needed:
full post-rebuild audit actually passed, rather than treating structural rebuild
acceptance as audit success. Initialized a new disposable Git repository tracking
only the archived index baseline so its diff could be inspected without copying
source Git metadata. No source checkout commit or mutation occurred.

Executed twice; final workspace:
`/home/sean/.hermes/cache/scratch/c02-f_092qqe`.
Every CLI subprocess used an explicit clone root and isolated `--home-dir`, with
`HOME` and `USERPROFILE` pointing there, inherited plugin-root/data environment
variables removed, and audit given explicit isolated `--data-dir`.

| Probe | Actual result |
| --- | --- |
| Fresh archived clone | 83 canonical lesson files, 235892 bytes; catalog absent |
| Audit before rebuild, both, JSON parsed | exit 1; only validation error was missing retrieval catalog; local lessons 0 |
| Explicit project rebuild | exit 0; stdout was clone `.session-learning/index.md` |
| Full audit after rebuild, both, JSON parsed | exit 0; load/validation/hook errors empty, orphan evidence empty |
| Project statuses | 71 active, 2 candidate, 10 superseded; 83 total |
| Generated catalog | 71 records, 133806 bytes |
| Catalog SHA-256 | `6c811705d8fde1fa3b44a87a457463df5766329b8690a4897ebf1970d507d5f9` |
| Tracked index inspection | `git diff -- .session-learning/index.md`, exit 0, empty stdout; bytes unchanged |
| Second rebuild | exit 0; both index and catalog byte-identical |
| Delete catalog, audit, rebuild | audit exit 1, rebuild exit 0; exact original derived bytes restored |
| Replace catalog with `{broken`, audit, rebuild | audit exit 1, rebuild exit 0; exact original derived bytes restored |
| Replace one lesson statement with a list | rebuild exit 1, both derived outputs unchanged; original lesson then restored |
| Canonical/source integrity | every clone file other than new retrieval.json byte/hash-identical; includes evidence and projections |
| Original checkout integrity | entire `.session-learning` path/size/SHA-256 inventory identical, same HEAD and empty raw status |
| Actual home learning store | entire `/home/sean/.agents/learning` inventory identical before/after second trial |

Raw subprocess argv/exit/stdout/stderr, per-file before/after hash inventories,
full parsed audits, and equality assertions remain in that workspace's
`results.json` (scratch, not an installed or retained production resource).
The original trial driver is `/home/sean/.hermes/cache/scratch/c02_trial.py`.
These scratch artifacts are disposable; the reproduction below and committed
characterization tests do not depend on their retention. No catalog was rebuilt
in original ZA4Mods or actual home. This proves the copied snapshot, not arbitrary
future branches, untracked evidence, or native Windows behavior.

## Reproduce without retained scratch artifacts

Use a fresh scratch directory; never point the mutating commands at the original.
For example, from the skills checkout, this Python experiment can be saved under
`$TMPDIR` and run using `uv run python <scratch-script>` (CLI children run directly
and without RTK). Replace only the absolute checkout locations if necessary.
The durable focused tests below cover corruption, absence, local authority, stale
source comparison, and recovery through actual CLI subprocesses.

```python
import hashlib, json, os, pathlib, subprocess, sys, tarfile, tempfile
P = pathlib.Path
source = P('/home/sean/Code/ZA4Mods')
script = P('/home/sean/Code/skills/plugins/mullans-productivity/skills/session-learning/scripts/session_learning.py')
base = P(tempfile.mkdtemp(prefix='c02-', dir=os.environ['TMPDIR']))
root, home, data = [base / name for name in ('clone', 'home', 'data')]
for path in (root, home, data): path.mkdir()
def inventory(directory):
    return {str(p.relative_to(directory)): (p.stat().st_size,
            hashlib.sha256(p.read_bytes()).hexdigest())
            for p in sorted(directory.rglob('*')) if p.is_file()
            and '.git' not in p.relative_to(directory).parts}
before = inventory(source / '.session-learning')
home_before = inventory(P('/home/sean/.agents/learning'))
head = subprocess.check_output(['git', '-C', str(source), 'rev-parse', 'HEAD'])
status = subprocess.check_output(['git', '-C', str(source), 'status', '--porcelain=v1', '--untracked-files=all'])
archive = base / 'tracked.tar'
subprocess.run(['git', '-C', str(source), 'archive', '--format=tar', 'HEAD', '-o', str(archive)], check=True)
with tarfile.open(archive) as tar: tar.extractall(root, filter='data')
assert not (root / '.git').exists()
env = {k:v for k,v in os.environ.items() if k not in
       ('PLUGIN_DATA', 'CLAUDE_PLUGIN_DATA', 'PLUGIN_ROOT', 'CLAUDE_PLUGIN_ROOT')}
env.update(HOME=str(home), USERPROFILE=str(home), PYTHONDONTWRITEBYTECODE='1')
raw = []
def cli(command, expected=0):
    args = [sys.executable, str(script), command, '--root', str(root),
            '--home-dir', str(home), '--authority', 'project']
    if command == 'audit': args += ['--json', '--data-dir', str(data)]
    r = subprocess.run(args, env=env, cwd=root, capture_output=True, text=True)
    raw.append(dict(argv=args, exit=r.returncode, stdout=r.stdout, stderr=r.stderr))
    assert r.returncode == expected, r.stderr or r.stdout
    return json.loads(r.stdout) if command == 'audit' else None
store = root / '.session-learning'
clone_before = inventory(root)
index_before = (store / 'index.md').read_bytes()
assert not (store / 'retrieval.json').exists()
cli('audit', 1)
cli('rebuild-index')
assert not cli('audit')['validation_errors']
outputs = {n:(store / n).read_bytes() for n in ('index.md', 'retrieval.json')}
cli('rebuild-index')
assert outputs == {n:(store / n).read_bytes() for n in outputs}
assert outputs['index.md'] == index_before
catalog = store / 'retrieval.json'
print(len(json.loads(catalog.read_bytes())['lessons']), catalog.stat().st_size,
      hashlib.sha256(catalog.read_bytes()).hexdigest())
assert {k:v for k,v in inventory(root).items() if k != '.session-learning/retrieval.json'} == clone_before
assert inventory(source / '.session-learning') == before
assert inventory(P('/home/sean/.agents/learning')) == home_before
assert subprocess.check_output(['git', '-C', str(source), 'rev-parse', 'HEAD']) == head
assert subprocess.check_output(['git', '-C', str(source), 'status', '--porcelain=v1', '--untracked-files=all']) == status
(base / 'raw.json').write_text(json.dumps(raw, indent=2))
print(base)
```

## Durable regression coverage and validation

`tests/session-learning/test_catalog_lifecycle.py` is characterization of accepted
behavior, not a claim of a new feature RED. Real subprocess exit codes and audit
JSON are asserted; no documentation-string tests were added. The tests exercise
missing/invalid catalogs, second byte-idempotent rebuild, stale formatted catalogs,
structural rejection versus missing-evidence audit failure, interrupted-transaction
recovery before malformed-source rejection, absent stores, project/local isolation,
and the current path-hashed local model. Only deliberate interruption preparation
uses write-failure injection; recovery/rejection itself is a real CLI process.

Initial characterization setup exposed two fixture assumptions, not runtime bugs:
project manifest setup may create an empty local directory, and local dynamic
lessons must not carry project `instruction_path`. Corrected fixtures to inspect
absence before authoring and obey existing local routing; no production changes.
The existing exact SKILL-link allowlist needed the newly installed reference added
(one failing packaging assertion observed, then updated).

Validation commands (from skills checkout):

```sh
rtk uv run python -m unittest discover -s tests/session-learning -p test_catalog_lifecycle.py -v
rtk uv run python -m unittest discover -s tests/session-learning -q
git diff --check
```

Final executed results: focused 5 tests passed in 2.908s (exit 0); fresh full
session-learning suite 368 tests passed in 52.958s (exit 0); `git diff --check`
clean (exit 0). Direct unfiltered main/rebuild/audit help smoke checks exited 0.
The full suite includes packaged host-launch contracts and the existing bounded
hook-latency acceptance test. No native Windows/desktop host delivery claim.

No benchmark or speed claim: C02 is explicit infrequent maintenance, not frequent
hook work. Preexisting `AGENTS.md` edits and accepted evidence/ledger are untouched.
