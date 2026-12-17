#!/usr/bin/env python3
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
REPO=ROOT.parent
lst=(REPO/'installer/PATCH-DELETE.txt').read_text(encoding='utf-8')
helper=(REPO/'tools/Finalize-LatticeVale-OverwritePatch.ps1').read_text(encoding='utf-8')
manifest=(REPO/'tools/ReleaseManifest.ps1').read_text(encoding='utf-8')
workflow=(REPO/'.github/workflows/validate.yml').read_text(encoding='utf-8')
expected=[
 'LatticeVale-Core/tests/v14.4.84-hotfix2-reconcile-startup-fixtures.py',
 'LatticeVale-Core/tests/v14.4.84-hotfix2-post-gateway-readiness-fixtures.py',
 'LatticeVale-Core/tests/v14.4.84-hotfix2-update-backup-audit-fixtures.py',
]
for rel in expected:
    assert rel in lst, rel
    assert not (REPO/rel).exists(), rel
assert "Assert-LatticeValePortableReleaseRelativePath $rel" in helper
assert "PATCH-DELETE path escapes repository root" in helper
assert "Remove-Item -LiteralPath $entry.Path -Force" in helper
assert "-Recurse" not in helper
assert "Refusing PATCH-DELETE reparse point" in helper
assert "[Parameter()][string]$Root = ''" in helper
assert "$Root = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path" in helper
assert "Split-Path -Parent $PSScriptRoot" not in helper, 'parameter-default PSScriptRoot evaluation can be empty under powershell.exe -File'
assert "Obsolete source file remains from an older overwrite patch" in manifest
assert "Finalize-LatticeVale-OverwritePatch.ps1" in manifest

# CI checks the committed tree as-is. Exercise the real syntax gate in an
# independent Git index so the regression also works in source-only archives.
assert 'Finalize-LatticeVale-OverwritePatch.ps1' not in workflow
assert workflow.index('python tools/Check-SourceSyntax.py') < workflow.index('Static audit')
import subprocess
import sys
import tempfile
with tempfile.TemporaryDirectory() as tmp:
    sample = Path(tmp)
    (sample / 'tools').mkdir()
    (sample / 'installer').mkdir()
    gate = sample / 'tools/Check-SourceSyntax.py'
    gate.write_bytes((REPO / 'tools/Check-SourceSyntax.py').read_bytes())
    (sample / 'installer/PATCH-DELETE.txt').write_text('# old source\nretired.py\nretired.md\n', encoding='utf-8')
    (sample / 'good.py').write_text('pass\n', encoding='utf-8')
    (sample / 'good.sh').write_text('#!/bin/sh\ntrue\n', encoding='utf-8')
    def git(*args):
        subprocess.run(['git', *args], cwd=sample, check=True, capture_output=True)
    def run():
        return subprocess.run([sys.executable, str(gate)], cwd=sample, capture_output=True, text=True, timeout=30)
    git('init', '-q')
    git('add', '.')
    assert run().returncode == 0
    # The previous CI failure: a tracked retired file deleted from disk only.
    for rel in ('retired.py', 'retired.md'):
        (sample / rel).write_text('old\n', encoding='utf-8')
        git('add', rel)
        (sample / rel).unlink()
    failed = run()
    assert failed.returncode != 0 and 'retired.py' in failed.stderr and 'retired.md' in failed.stderr, failed.stderr
    git('rm', '--cached', '-f', 'retired.py', 'retired.md')
    assert run().returncode == 0
    # A stale untracked overlay is also an error, not silently ignored.
    (sample / 'retired.md').write_text('old\n', encoding='utf-8')
    failed = run()
    assert failed.returncode != 0 and 'retired.md' in failed.stderr
    (sample / 'retired.md').unlink()
    (sample / 'good.py').unlink()
    failed = run()
    assert failed.returncode != 0 and 'Tracked source is missing: good.py' in failed.stderr
    (sample / 'good.py').write_text('if broken\n', encoding='utf-8')
    assert run().returncode != 0
    (sample / 'good.py').write_text('pass\n', encoding='utf-8')
    (sample / 'good.sh').write_text('if\n', encoding='utf-8')
    assert run().returncode != 0
    (sample / 'good.sh').write_text('true\n', encoding='utf-8')
    assert run().returncode == 0
print('v14.4.85 OVERWRITE PATCH CLEANUP FIXTURES: PASS')
