#!/usr/bin/env python3
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]; REPO=ROOT.parent
version=(ROOT/'VERSION.txt').read_text(encoding='ascii').strip()
display_version = f'{version} Patch' if version == '14.6.2' else version
assert version in {'14.5.2','14.5.3','14.5.4','14.5.42','14.5.43','14.5.44','14.5.45','14.5.46','14.5.47','14.6.0','14.6.1','14.6.2','14.6.3','14.6.4','14.6.5','14.6.6','14.6.7','14.6.9','14.7.0','14.7.1','14.7.2','14.7.3','14.7.4','14.7.5'}
assert (REPO/'README.md').read_text(encoding='utf-8').startswith(f'# LatticeVale v{display_version}\n')
assert (ROOT/'README.md').read_text(encoding='utf-8').startswith(f'# LatticeVale v{display_version} — Technical README\n')
assert (REPO/'docs/README.md').read_text(encoding='utf-8').startswith(f'# LatticeVale v{display_version} — Stable\n')
assert (REPO/'docs/Instructions.txt').read_text(encoding='utf-8').startswith(f'LATTICEVALE v{display_version} — INSTRUCTIONS\n')
assert (REPO/'docs/Installer Description.txt').read_text(encoding='utf-8').startswith(f'LATTICEVALE v{display_version} — INSTALLER DESCRIPTION\n')
assert (REPO/'docs/FEATURES.md').read_text(encoding='utf-8').startswith(f'# LatticeVale v{display_version} — Complete Features and Install Options Reference\n')
changelog=(REPO/'docs/CHANGELOG.md').read_text(encoding='utf-8'); assert '## 14.5.2 - 2026-08-29' in changelog
assert '## 14.5.1 - 2026-08-29' in changelog
patch=(REPO/'docs/PATCH-NOTES.md').read_text(encoding='utf-8'); assert '## v14.5.2 — cleanup / reclaim disk space maintenance release' in patch
# Verify feature provenance rather than assigning support status to older versions.
root = (REPO/'README.md').read_text(encoding='utf-8')
history = root.split('## Release history — major features and their introduction\n', 1)[1].split('\n## ', 1)[0]
assert '| Introduced or expanded in | Major feature improvement |' in history
rows = [line.strip('|').split('|') for line in history.splitlines() if line.startswith('| ')]
assert all(len(row) == 2 for row in rows), 'Milestones must use two columns, without release-status labels'
milestones = {row[0].strip().strip('*'): row[1].strip() for row in rows[2:]}
assert 'Option 7' in milestones['v14.5.2'] and 'storage reclamation' in milestones['v14.5.2']
assert 'Model-' in milestones['v14.5.1'] and 'CPU/RAM' in milestones['v14.5.1']
assert 'not its current support or availability status' in history
assert (ROOT/'tests/v14.5.2-option7-cleanup-fixtures.py').is_file()
print('v14.5.2 CUMULATIVE RELEASE IDENTITY FIXTURES: PASS')
