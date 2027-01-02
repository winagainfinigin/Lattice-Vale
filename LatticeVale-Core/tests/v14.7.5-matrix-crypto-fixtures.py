#!/usr/bin/env python3
"""Exercise the exact Matrix preflight against isolated simulated packages."""
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

root = Path(__file__).resolve().parents[2]
source = (root / "LatticeVale-Core/stack/configure-stack.sh").read_text()
source = source.split("stage_profiles() {", 1)[1]
match = re.search(r"docker exec -u hermes hermes-agent python -B -c '([^']+)'", source)
assert match, "Matrix preflight missing"
probe = match.group(1)
for mode, expected in (("vodo", True), ("legacy", True), ("missing", False), ("broken", False)):
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)

        def write(name, content=""):
            path = base / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content)

        write("mautrix/__init__.py")
        write("mautrix/crypto.py", "import olm\n")
        if mode in ("vodo", "broken"):
            write("vodozemac.py")
            for package in ("plugins", "plugins/platforms", "plugins/platforms/matrix"):
                write(package + "/__init__.py")
            write("plugins/platforms/matrix/olm_vodozemac.py",
                  "import sys, types\ndef install():\n    sys.modules['olm'] = types.ModuleType('olm')\n"
                  if mode == "vodo" else "def install():\n    raise ImportError('broken shim')\n")
        if mode == "legacy":
            write("olm.py")
        env = dict(os.environ, PYTHONPATH=tmp, PYTHONDONTWRITEBYTECODE="1")
        result = subprocess.run([sys.executable, "-S", "-c", probe], env=env,
                                cwd=tmp, capture_output=True)
        assert (result.returncode == 0) == expected, (mode, result.stderr)
print("Matrix crypto preflight cases passed")
