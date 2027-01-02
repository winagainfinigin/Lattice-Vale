#!/usr/bin/env python3
from pathlib import Path
from urllib.parse import unquote
import re

CORE = Path(__file__).resolve().parents[1]
ROOT = CORE.parent
version=(CORE / "VERSION.txt").read_text(encoding="ascii").strip()
display_version = f"{version} Patch" if version == "14.6.2" else version
assert version in {"14.5.2","14.5.3","14.5.4","14.5.42","14.5.43","14.5.44",'14.5.45','14.5.46','14.5.47','14.6.0','14.6.1','14.6.2','14.6.3','14.6.4','14.6.5','14.6.6','14.6.7','14.6.9','14.7.0','14.7.1','14.7.2','14.7.3','14.7.4','14.7.5'}

headers = {
    ROOT / "README.md": f"# LatticeVale v{display_version}",
    CORE / "README.md": f"# LatticeVale v{display_version} — Technical README",
    ROOT / "docs/README.md": f"# LatticeVale v{display_version} — Stable",
    ROOT / "docs/FEATURES.md": f"# LatticeVale v{display_version} — Complete Features and Install Options Reference",
    ROOT / "docs/Instructions.txt": f"LATTICEVALE v{display_version} — INSTRUCTIONS",
    ROOT / "docs/Installer Description.txt": f"LATTICEVALE v{display_version} — INSTALLER DESCRIPTION",
}
for path, prefix in headers.items():
    assert path.read_text(encoding="utf-8").startswith(prefix), path

# Current-release documentation must not send users to historical release ZIPs
# or portray superseded Tailscale checks and version identities as current.
if version in {"14.7.0", "14.7.1","14.7.2","14.7.3","14.7.4","14.7.5"}:
    current_readme = (ROOT / "README.md").read_text(encoding="utf-8")
    for marker in (
        "Ollama GPU-verification",
        "## Historical v14.6.x release context",
        f"not a v{version} installation requirement",
        "without an elapsed-day gate",
        "## Release history",
        "What’s new in " + version,
        "current PowerShell session",
    ):
        assert marker in current_readme, marker
    if version in {"14.7.4", "14.7.5"}:
        intro = current_readme.split("## Release history", 1)[0]
        assert re.findall(r"^## What’s new in ([0-9.]+)", intro, re.M) == [version]
        assert "Recent major addition:" not in intro
        history = current_readme.split("## Release history", 1)[1].split("\n## ", 1)[0]
        assert "| v14.7.2 |" in history and "| v14.7.1 |" in history
    for stale in (
        "GitHub main now contains v14.6.7 source",
        "current 14.6.7 source",
        "CURRENT INSTALL RELEASE",
    ):
        assert stale not in current_readme, stale
    assert current_readme.rstrip().endswith("See [LICENSE](LICENSE).")
    assert (ROOT / "docs/PATCH-14.7.0-OLLAMA-OFFLOAD.md").is_file()

required = {
    ROOT / "README.md": ["v14.5.2 — cleanup / reclaim disk space maintenance release", "Option 7", "v14.5.1", "resource policy **v9**", "Changed-files source candidate" if version == "14.6.9" else ("manifest-built release archives" if version in {"14.7.0", "14.7.1","14.7.2","14.7.3","14.7.4","14.7.5"} else "Current install release")],
    CORE / "README.md": ["v14.5.2 adds the install-preserving Option 7", "v14.5.1 adds resource policy v9"],
    CORE / "AUDIT.md": ["v14.5.2 Option 7 cleanup safety audit", "v14.5.1 adaptive resource-policy / OOM audit"],
    ROOT / "docs/FEATURES.md": ["Cleanup / reclaim disk space", f"Current managed software/source policy (v{version})", "docker builder prune -f", "fstrim -v /"],
    ROOT / "docs/CHANGELOG.md": ["## 14.5.2 - 2026-08-29", "Option 7", "## 14.5.1 - 2026-08-29"],
    ROOT / "docs/PATCH-NOTES.md": [(f"## v{version}" if version in {"14.7.0", "14.7.1","14.7.2","14.7.3","14.7.4","14.7.5"} else f"# Current v{display_version} patch notes"), "## v14.5.2 — cleanup / reclaim disk space maintenance release", "## v14.5.1 — adaptive resource policy v9 / model-aware Ollama + adaptive Honcho timeout"],
    ROOT / "docs/RELEASE.md": [f"v{display_version} current release", "v14.5.4-vram-lowmem-fixtures.py", "v14.5.2-option7-cleanup-fixtures.py"],
    ROOT / "docs/SUPPORT.md": ["v14.5.2 cleanup / low-space recovery support note"],
    ROOT / "docs/SOURCES.md": ["v14.5.2 source-policy note"],
    ROOT / "docs/WINDOWS-INTEGRATION-TEST-MATRIX.md": ["v14.5.2 cleanup/low-space case"],
}
for path, needles in required.items():
    text = path.read_text(encoding="utf-8")
    for needle in needles:
        assert needle in text, f"{path}: {needle}"

workflow = (ROOT / ".github/workflows/validate.yml").read_text(encoding="utf-8")
assert f"grep -q '^{version}$' LatticeVale-Core/VERSION.txt" in workflow
assert f"grep -q '^## {version} ' docs/CHANGELOG.md" in workflow
issue = (ROOT / ".github/ISSUE_TEMPLATE/bug_report.yml").read_text(encoding="utf-8")
assert f"placeholder: {version}" in issue

# Validate local Markdown targets.
current_docs = [ROOT / "README.md", CORE / "README.md", CORE / "AUDIT.md"] + list((ROOT / "docs").glob("*.md")) + [ROOT / ".github/PULL_REQUEST_TEMPLATE.md"]
link_re = re.compile(r"(?<!!)\[[^\]]*\]\(([^)]+)\)")
for path in current_docs:
    text = path.read_text(encoding="utf-8")
    for target in link_re.findall(text):
        target = target.strip().split()[0].strip("<>")
        if not target or target.startswith(("#", "http://", "https://", "mailto:")):
            continue
        relative = unquote(target.split("#", 1)[0])
        if relative:
            assert (path.parent / relative).resolve().exists(), f"{path}: broken link {target}"

print("v14.5.2 DOCUMENTATION AUDIT FIXTURES: PASS")
