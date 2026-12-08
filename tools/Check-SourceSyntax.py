#!/usr/bin/env python3
"""CI syntax gate: every tracked .py/.sh file is individually checked."""
from pathlib import Path
import py_compile
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]


def main():
    names = subprocess.check_output(['git', 'ls-files', '-z', '--', '*.py', '*.sh'], cwd=ROOT).split(b'\0')
    paths = [ROOT / name.decode('utf-8') for name in names if name]
    if not paths:
        raise SystemExit('No tracked Python/Bash source found')
    python_count = bash_count = 0
    with tempfile.TemporaryDirectory(prefix='lv-syntax-') as cache:
        for path in paths:
            if not path.is_file():
                raise SystemExit(f'Tracked source is missing: {path.relative_to(ROOT)}')
            if path.suffix == '.py':
                py_compile.compile(str(path), cfile=str(Path(cache) / f'{python_count}.pyc'), doraise=True)
                python_count += 1
            elif path.suffix == '.sh':
                subprocess.run(['bash', '-n', str(path)], check=True)
                bash_count += 1
    if not python_count or not bash_count:
        raise SystemExit('Expected both tracked Python and Bash source')
    print(f'SOURCE SYNTAX: PASS ({python_count} Python, {bash_count} Bash; all tracked source checked)')


if __name__ == '__main__':
    main()
