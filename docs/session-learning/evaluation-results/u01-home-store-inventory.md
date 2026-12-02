# U01 — read-only home-store inventory

Scope: U01 design/inventory only at skills runtime `067ecf72445577f3e833ec2e8c961f1ef815a503`. No migration, reclassification, deletion, runtime modification, hook execution, or store-writing CLI was authorized or performed by this inventory. Project stores and other memory providers are not inventoried here.

## Observed result

Observed at `2026-12-02T04:05:00.956177+00:00` (UTC), during the December 1, 2026 CST session. Two complete structural/hash passes matched. Only aggregate counts and a manifest digest are retained; no private partition keys, origin paths, filenames containing identifiers, record prose, UUIDs, or individual record hashes are published. JSON contents were not interpreted. Symlinks would be skipped and counted; none were present.

Exact privacy-safe aggregate stdout from the initial accepted scan follows (including its nested `counts` object and original `.transactions_files` counter spelling):

```json
{
  "bytes_by_group": {"staging": 58385},
  "counts": {
    ".transactions_files": 0,
    "configuration_owner_files": 0,
    "evidence_files": 0,
    "lessons_files": 0,
    "nonstandard_partition_names": 0,
    "other_files": 0,
    "partition_directories": 625,
    "partitions_with_canonical_records": 0,
    "quarantine_files": 0,
    "receipts_files": 0,
    "skipped_symlinks": 0,
    "staging_files": 625,
    "total_files": 625
  },
  "location": "~/.agents/learning",
  "manifest_sha256": "7a6a3ed83ce95b06486b9595a1a516bd8fe071701850b4e865a32bd94697e042",
  "method": "two matching read-only structural/hash passes; no JSON content interpretation",
  "observed_at_utc": "2026-12-02T04:05:00.956177+00:00",
  "raw_paths_or_record_content_published": false,
  "root_present": true,
  "total_bytes": 58385,
  "two_pass_identical": true
}
```

There are no existing canonical home lessons/evidence to classify or migrate in this observed store. Staging is operational state, not proof of remembered lessons. Its cause, owner, and cleanup eligibility were not inferred; do not delete it or automatically expose it across projects. This reduces the immediate migration workload on this machine, but does not justify dropping legacy migration safeguards for other installations or future snapshots. This inventory is not proof of an empty project store, an empty Hermes memory provider, or absence of files outside the scanned location.

The source inventory includes private operational state, so future scans may legitimately differ as independent activity changes it. The digest proves these two observed read passes agreed; it is not an authenticated store snapshot, an audit of record semantics, or a promise of permanent stability. No source lock/recovery was invoked. All 625 files were regular files below staging; no oversize/content-parser truncation applies because no record content was parsed.

## Reproduce

Save the following development-only probe under `$TMPDIR/u01_inventory.py` and run `uv run --no-project python "$TMPDIR/u01_inventory.py"`. The actual command exited 0. It reads file bytes to hash them under `~/.agents/learning` but does not interpret JSON/prose, import the runtime, run hooks, or invoke configuration. Its emitted output contains no raw private paths/content; filesystem and controlled incomplete-scan failures exit nonzero with a sanitized diagnostic, without exception text or traceback. Both passes must agree. Its private in-memory manifest is discarded. Repeating on another machine may produce different counts; symlink/nonstandard layouts require review before treating the scan as full migration inventory.

```python
"""Read-only structural inventory; emit aggregates, never private paths or prose."""
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import sys

BASE = Path.home() / ".agents" / "learning"
KNOWN_GROUPS = {"lessons", "evidence", "staging", "receipts", "quarantine", ".transactions"}


def scan():
    counts, sizes = Counter(), Counter()
    manifest = []
    partitions = set()
    canonical_partition_counts = Counter()
    try:
        root_stat = BASE.lstat()
    except FileNotFoundError:
        return {"root_present": False, "counts": {}, "bytes_by_group": {}, "manifest_sha256": hashlib.sha256(b"").hexdigest()}
    if not stat.S_ISDIR(root_stat.st_mode):
        raise RuntimeError("inventory root is not a regular directory; explicit review required")
    def fail(_error):
        raise RuntimeError("inventory traversal failed; result incomplete")
    for directory, dirs, files in os.walk(BASE, followlinks=False, onerror=fail):
        current = Path(directory)
        for name in list(dirs):
            child = current / name
            if child.is_symlink():
                counts["skipped_symlinks"] += 1
                dirs.remove(name)
            elif current == BASE / "projects":
                partitions.add(name)
                if not re.fullmatch(r"[a-f0-9]{16}", name):
                    counts["nonstandard_partition_names"] += 1
        for name in sorted(files):
            path = current / name
            if path.is_symlink():
                counts["skipped_symlinks"] += 1
                continue
            before = path.stat()
            if not path.is_file():
                raise RuntimeError("non-regular inventory entry; explicit review required")
            relative = path.relative_to(BASE)
            parts = relative.parts
            partitioned = len(parts) >= 3 and parts[0] == "projects"
            group = parts[2] if partitioned and len(parts) >= 4 else parts[0]
            group = group if group in KNOWN_GROUPS else "other"
            raw = path.read_bytes()
            after = path.stat()
            if (before.st_size, before.st_mtime_ns, before.st_ctime_ns) != (after.st_size, after.st_mtime_ns, after.st_ctime_ns):
                raise RuntimeError("inventory file changed during read; repeat")
            counts[group + "_files"] += 1
            sizes[group] += len(raw)
            if partitioned and len(parts) == 4 and parts[2] in {"lessons", "evidence"} and path.suffix == ".json":
                canonical_partition_counts[parts[1]] += 1
            if group == "staging" and name == "configuration-owner.json":
                counts["configuration_owner_files"] += 1
            manifest.append((str(relative), len(raw), hashlib.sha256(raw).hexdigest()))
    counts["partition_directories"] = len(partitions)
    counts["partitions_with_canonical_records"] = len(canonical_partition_counts)
    counts["total_files"] = len(manifest)
    for key in ("lessons_files", "evidence_files", "staging_files", "receipts_files", "quarantine_files", ".transactions_files", "other_files", "configuration_owner_files", "skipped_symlinks", "nonstandard_partition_names"):
        counts.setdefault(key, 0)
    if sum(counts[group + "_files"] for group in KNOWN_GROUPS | {"other"}) != counts["total_files"]:
        raise RuntimeError("inventory accounting mismatch")
    encoded = json.dumps(sorted(manifest), separators=(",", ":")).encode()
    return {"root_present": True, "counts": dict(sorted(counts.items())), "bytes_by_group": dict(sorted(sizes.items())), "total_bytes": sum(sizes.values()), "manifest_sha256": hashlib.sha256(encoded).hexdigest()}

try:
    first, second = scan(), scan()
    if first != second:
        raise RuntimeError("inventory changed between passes; repeat before accepting")
except (OSError, RuntimeError):
    print("inventory incomplete; filesystem entry unavailable, changed, or unsupported; explicit review required", file=sys.stderr)
    raise SystemExit(1) from None
print(json.dumps({"observed_at_utc": datetime.now(timezone.utc).isoformat(), "location": "~/.agents/learning", "method": "two matching read-only structural/hash passes; no JSON content interpretation", "raw_paths_or_record_content_published": False, "two_pass_identical": True, **second}, indent=2, sort_keys=True))
```
## Verification and review corrections

Initial independent review requested sanitized failure-path output and exact stdout/summary alignment. The retained probe now catches filesystem/incomplete-scan failures at its output boundary and uses `lstat()` to distinguish a genuinely absent root from an inaccessible or symlinked root. The aggregate JSON above preserves the original stdout keys/nesting, not an undocumented normalization.

The final durable probe was extracted from this document and executed successfully at `2026-12-02T04:14:35.734566+00:00`: its entire aggregate payload matched the initial scan except observation timestamp, including counts, bytes, and manifest digest. Separate isolated fixtures passed **three structural cases** (absent root, canonical/staging counts with an uninterpreted private sentinel, file/directory symlinks skipped) and **three failure cases** (read permission error, root-stat permission error, broken root symlink). Failure cases exited 1 with empty stdout and exactly the fixed sanitized stderr, without sentinel disclosure or traceback. These are probe-characterization checks, not runtime acceptance; no new engine behavior or full-suite rerun is claimed.

After saving the probe as `$TMPDIR/u01_inventory.py`, save/run the following development-only validation using `uv run --no-project python <scratch-validation-file>`. It creates and deletes only its own temporary fixture homes; it never imports or calls the lesson engine. Fixtures intentionally include invalid JSON to prove the inventory is structural rather than a semantic validator.

```python
from pathlib import Path
import json, os, subprocess, sys, tempfile
probe = Path(os.environ['TMPDIR']) / 'u01_inventory.py'
with tempfile.TemporaryDirectory(prefix='u01-inventory-check-', dir=os.environ['TMPDIR']) as folder:
    home = Path(folder)
    env = dict(os.environ, HOME=str(home), USERPROFILE=str(home))
    def run():
        result = subprocess.run([sys.executable, str(probe)], env=env, text=True, capture_output=True, timeout=10)
        assert result.returncode == 0, result.stderr
        return json.loads(result.stdout)
    absent = run()
    assert absent['root_present'] is False
    partition = home / '.agents/learning/projects' / ('a' * 16)
    (partition / 'staging').mkdir(parents=True)
    (partition / 'staging/configuration-owner.json').write_text('{"id":"PRIVATE_DO_NOT_PUBLISH"}')
    (partition / 'lessons').mkdir()
    (partition / 'lessons/lesson.synthetic.json').write_text('{not parsed: PRIVATE_DO_NOT_PUBLISH}')
    (partition / 'evidence').mkdir()
    (partition / 'evidence/evidence.synthetic.json').write_text('{}')
    seeded = run()
    counts = seeded['counts']
    assert counts['partition_directories'] == counts['partitions_with_canonical_records'] == 1
    assert counts['lessons_files'] == counts['evidence_files'] == counts['staging_files'] == counts['configuration_owner_files'] == 1
    assert counts['total_files'] == 3 and counts['other_files'] == 0
    assert 'PRIVATE_DO_NOT_PUBLISH' not in json.dumps(seeded)
    (partition / 'staging/link').symlink_to(partition / 'lessons/lesson.synthetic.json')
    (home / '.agents/learning/projects/alias').symlink_to(partition, target_is_directory=True)
    linked = run()
    assert linked['counts']['skipped_symlinks'] == 2 and linked['counts']['total_files'] == 3
    assert linked['manifest_sha256'] == seeded['manifest_sha256']
    print('3 isolated structural cases passed: absent, seeded canonical/staging with private sentinel, skipped file/directory symlinks. No JSON-content interpretation or sentinel disclosure.')
from pathlib import Path
import os, subprocess, sys, tempfile
probe = str(Path(os.environ['TMPDIR']) / 'u01_inventory.py')
with tempfile.TemporaryDirectory(prefix='u01-negative-', dir=os.environ['TMPDIR']) as folder:
    home = Path(folder)
    base = home / '.agents/learning'
    target = base / 'projects' / ('a'*16) / 'staging' / 'PRIVATE_PARTITION_PATH'
    target.parent.mkdir(parents=True)
    target.write_bytes(b'PRIVATE_RECORD_CONTENT')
    env = dict(os.environ, HOME=str(home), USERPROFILE=str(home))
    expected = 'inventory incomplete; filesystem entry unavailable, changed, or unsupported; explicit review required\n'
    for method in ('read_bytes', 'lstat'):
        launcher = "from pathlib import Path; from unittest import mock; import runpy; p=mock.patch.object(Path,"+repr(method)+",side_effect=PermissionError('PRIVATE_FAILURE_PATH')); p.start(); runpy.run_path("+repr(probe)+",run_name='__main__')"
        result = subprocess.run([sys.executable, '-c', launcher], env=env, capture_output=True, text=True, timeout=10)
        assert result.returncode == 1 and result.stdout == '' and result.stderr == expected, (method, result.returncode, result.stdout, result.stderr)
    import shutil
    shutil.rmtree(base)
    base.symlink_to(home/'PRIVATE_MISSING_TARGET', target_is_directory=True)
    result = subprocess.run([sys.executable, probe], env=env, capture_output=True, text=True, timeout=10)
    assert result.returncode == 1 and result.stdout == '' and result.stderr == expected, result
    print('3 failure cases passed: file-read permission error, root-lstat permission error, broken root symlink. Sanitized stderr only, exit 1, no private sentinel or traceback.')
```
