#!/usr/bin/env python3
"""Read-only comparison of a saved QC source-identity report to this exact source manifest.

Not a live audit: it corrects stale baseline comparisons and does not verify unlisted files.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('report', type=Path)
    args = p.parse_args()
    root = Path(__file__).resolve().parents[1]
    manifest = root / 'installer/SOURCE-SHA256SUMS.txt'
    entries = {}
    for line in manifest.read_text(encoding='ascii').splitlines():
        if not line.strip() or line.startswith('#'):
            continue
        m = re.fullmatch(r'([0-9a-fA-F]{64})  (.+)', line)
        if not m:
            raise SystemExit('Invalid manifest row')
        digest, rel = m.groups()
        if rel.startswith('LatticeVale-Core/stack/') or rel == 'LatticeVale-Core/compatibility.conf':
            name = Path(rel).name
            if name in entries:
                raise SystemExit('Ambiguous manifest basename: ' + name)
            entries[name] = (rel, digest.lower())
    rows = []
    seen = set()
    source = args.report.read_text(encoding='utf-8-sig', errors='replace')
    for m in re.finditer(r'^\[(?:PASS|FINDING)\] Source identity ([\w.-]+): ([0-9a-fA-F]{64})\s*$', source, re.M):
        name, observed = m.groups()
        if name in seen:
            raise SystemExit('Duplicate QC identity: ' + name)
        seen.add(name)
        if name not in entries:
            rows.append({'file': name, 'status': 'UNKNOWN_SOURCE'})
            continue
        rel, expected = entries[name]
        local = root / rel
        if not local.is_file() or local.is_symlink() or hashlib.sha256(local.read_bytes()).hexdigest() != expected:
            status = 'LOCAL_SOURCE_UNVERIFIED'
        else:
            status = 'MATCH' if observed.lower() == expected else 'MISMATCH'
        rows.append({'file': name, 'status': status, 'observed': observed.lower(), 'expected': expected})
    try:
        commit = subprocess.check_output(['git', '-C', str(root), 'rev-parse', 'HEAD'], text=True, stderr=subprocess.DEVNULL).strip()
    except (OSError, subprocess.SubprocessError):
        commit = 'unavailable'
    prior = re.search(r'^Expected source revision:\s*([0-9a-fA-F]{40})\s*$', source, re.M)
    print(json.dumps({'scope': 'saved QC hashes versus current verified local manifest entries only',
                      'reportExpectedRevision': prior.group(1) if prior else 'unavailable',
                      'localGitHead': commit, 'localManifestSha256': hashlib.sha256(manifest.read_bytes()).hexdigest(),
                      'observations': rows}, indent=2))
    return 0 if rows and all(row['status'] == 'MATCH' for row in rows) else 2

if __name__ == '__main__':
    raise SystemExit(main())
