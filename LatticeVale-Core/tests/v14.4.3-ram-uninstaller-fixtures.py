#!/usr/bin/env python3
"""Deterministic v14.4.3 RAM-policy and uninstall-preservation regressions."""
from pathlib import Path
import json
import os
import pwd
import shutil
import subprocess
import tempfile
import yaml

root = Path(__file__).resolve().parents[1]
cs = (root / 'stack/configure-stack.sh').read_text(encoding='utf-8')
boot = (root / 'linux/bootstrap.sh').read_text(encoding='utf-8')
uninstall = (root / 'Uninstall-LatticeVale.ps1').read_text(encoding='utf-8')
version = (root / 'VERSION.txt').read_text(encoding='utf-8').strip()

assert version in {'14.4.3','14.4.4','14.4.5','14.4.6','14.4.7','14.4.8','14.4.81','14.4.82','14.4.83','14.4.84','14.4.85','14.5.0','14.5.1','14.5.2','14.5.3','14.5.4','14.5.42','14.5.43','14.5.44','14.5.45','14.5.46','14.5.47','14.6.0','14.6.1','14.6.2','14.6.3','14.6.4','14.6.5','14.6.6','14.6.7','14.6.9','14.7.0','14.7.1','14.7.2','14.7.3','14.7.4','14.7.5'}, version

# Clean + repair adoption must both converge on the current canonical policy. The startup helper is the
# repair/cold-start migration backstop when a saved adaptive overlay is stale.
assert '[POLICY_VERSION]=13' in cs
assert './configure-stack.sh --refresh-resource-policy' in boot
assert "compose_files='compose.yaml'" in cs
assert "compose_files+=':compose.latticevale.yaml'" in cs
assert "compose_files+=':compose.override.yaml'" in cs
assert 'compose.override.yaml' in cs
assert 'max_connections=200' in cs
assert 'MALLOC_ARENA_MAX:' in cs
assert 'SYNAPSE_CACHE_FACTOR:' in cs
assert 'shared_buffers=%s' in cs

# No global WSL memory/reclaim writer belongs in the RAM-efficiency patch.
for source in (cs, boot):
    assert 'autoMemoryReclaim=' not in source


def run_refresh(mode: str, seed_v2: bool = False, *, mock_ram_mib: int = 16384, expect_failure: bool = False) -> Path:
    td = Path(tempfile.mkdtemp(prefix=f'lv-1443-{mode}-'))
    shutil.copy2(root / 'stack/configure-stack.sh', td / 'configure-stack.sh')
    # All shell-side /proc/meminfo probes are redirected only in this disposable
    # fixture copy, including the production guard's independent live-RAM check.
    meminfo = td / 'test-meminfo'
    meminfo.write_text(f'MemTotal: {mock_ram_mib * 1024} kB\n', encoding='ascii')
    staged_configure = (td / 'configure-stack.sh').read_text(encoding='utf-8')
    assert '/proc/meminfo' in staged_configure
    (td / 'configure-stack.sh').write_text(
        staged_configure.replace('/proc/meminfo', str(meminfo)), encoding='utf-8')
    shutil.copy2(root / 'stack/runtime-policy.py', td / 'runtime-policy.py')
    shutil.copy2(root / 'stack/latticevale_arch.py', td / 'latticevale_arch.py')
    # Test-only memory fixture: patch ONLY the temporary copy. Production code,
    # its /proc/meminfo probe, and the actual resource admission guard are unchanged.
    arch_file = td / 'latticevale_arch.py'
    staged_arch = arch_file.read_text(encoding='utf-8')
    live_probe = '    mem_mib = _mem_total_mib()\n'
    assert staged_arch.count(live_probe) == 1
    arch_file.write_text(staged_arch.replace(live_probe, f'    mem_mib = {mock_ram_mib}\n'), encoding='utf-8')
    shutil.copy2(root / 'stack/hardware-capabilities.py', td / 'hardware-capabilities.py')
    shutil.copy2(root / 'stack/backend-capabilities.py', td / 'backend-capabilities.py')
    shutil.copy2(root / 'compatibility.conf', td / 'compatibility.conf')
    options = {
        'schema': 22,
        'installerVersion': version,
        'installerMode': mode,
        'timezone': 'Etc/UTC',
        'containerResourceLimits': True,
        'matrix': True,
        'searxng': True,
        'qmd': True,
        'honcho': False,
        'hermesLocalAI': False,
        # Keep this integration fixture host-RAM independent under the adaptive policy: Honcho
        # remains selected, but native-Windows Ollama means the WSL container budget
        # does not need to include a managed Ollama floor. The dedicated v14.5.1
        # hardware-matrix fixture covers managed-Ollama viability thresholds.
        'ollamaBackend': 'managed',
        'ollamaAcceleration': 'cpu',
        'localTextModel': 'qwen3.5:4b',
        'localEmbeddingModel': 'qwen3-embedding:4b',
    }
    (td / 'install-options.json').write_text(json.dumps(options), encoding='utf-8')
    (td / 'compose.override.yaml').write_text(
        'services:\n  hermes:\n    environment:\n      USER_OVERRIDE_SENTINEL: "1"\n',
        encoding='utf-8',
    )
    if seed_v2:
        (td / '.latticevale-resource-state').write_text(
            'POLICY_VERSION=2\nCPUS=1\nMEM_MIB=4096\nRESERVE_MIB=1024\nBUDGET_MIB=3072\n',
            encoding='utf-8',
        )
    preexec = None
    if os.geteuid() == 0:
        # configure-stack.sh intentionally refuses root. Drop only the child process
        # to the conventional unprivileged nobody account so this fixture also works
        # in root-run build containers.
        nobody = pwd.getpwnam('nobody')
        td.chmod(0o777)
        (td / 'configure-stack.sh').chmod(0o755)
        for owned in (td / 'configure-stack.sh', td / 'runtime-policy.py', td / 'latticevale_arch.py', td / 'hardware-capabilities.py', td / 'backend-capabilities.py', td / 'compatibility.conf', td / 'install-options.json', td / 'compose.override.yaml', td / '.latticevale-resource-state'):
            if owned.exists():
                os.chown(owned, nobody.pw_uid, nobody.pw_gid)
        def drop_privileges():
            os.setgid(nobody.pw_gid)
            os.setuid(nobody.pw_uid)
        preexec = drop_privileges
    proc = subprocess.run(
        ['bash', str(td / 'configure-stack.sh'), '--refresh-resource-policy'],
        cwd=td,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        timeout=30,
        env={**os.environ, 'HOME': str(td)},
        preexec_fn=preexec,
    )
    if expect_failure:
        assert proc.returncode != 0, 'Low-RAM admission unexpectedly succeeded'
        assert 'cannot safely fit selected services' in proc.stdout, proc.stdout
        return td
    assert proc.returncode == 0, proc.stdout
    assert (td / '.latticevale-resource-state').read_text(encoding='utf-8').startswith('POLICY_VERSION=13\n')
    env_line = next(x for x in (td / '.env').read_text(encoding='utf-8').splitlines() if x.startswith('COMPOSE_FILE='))
    assert env_line == 'COMPOSE_FILE=compose.yaml:compose.latticevale.yaml:compose.override.yaml', env_line
    overlay = yaml.safe_load((td / 'compose.latticevale.yaml').read_text(encoding='utf-8'))
    services = overlay['services']
    assert 2 <= int(services['hermes']['environment']['MALLOC_ARENA_MAX']) <= 8
    assert 0.20 <= float(services['synapse']['environment']['SYNAPSE_CACHE_FACTOR']) <= 0.50
    assert 'shared_buffers=' in ' '.join(map(str, services['synapse-db']['command']))
    return td

clean = repair = low_ram = None
try:
    clean = run_refresh('fresh', False)
    repair = run_refresh('repair', True)
    low_ram = run_refresh('fresh', mock_ram_mib=3990, expect_failure=True)
finally:
    for td in (clean, repair, low_ram):
        if td:
            shutil.rmtree(td, ignore_errors=True)

# Preservation-first uninstaller invariants.
assert 'function Test-AnyScheduledTaskReferencesPath' in uninstall
assert 'function Test-AnyDesktopShortcutReferencesPath' in uninstall
assert 'function Send-LatticeValeEnvironmentChanged' in uninstall
assert 'A desktop shortcut still references this stack-specific LatticeVale shortcut helper/config' in uninstall
assert 'A scheduled task still references' in uninstall
assert 'Refusing a partial uninstall/purge that could leave restartable containers behind' in uninstall
assert 'Start/repair Docker, then rerun the uninstaller.' in uninstall
assert "[string]$rule.Group -eq 'LatticeVale'" in uninstall
assert 'Send-LatticeValeEnvironmentChanged' in uninstall
assert 'getent passwd' in uninstall
assert 'rm -f /var/log/hermes-dockerd.log' in uninstall

# Runtime cleanup must happen before Windows integration removal, so a fail-closed
# Docker cleanup abort cannot leave a half-uninstalled Windows side.
assert uninstall.index('Stop-And-RemoveStack $DistroName $LinuxUser $stack $purge') < uninstall.index("Write-Step 'Removing installer-owned Windows integrations'")

# Normal uninstall must never cross the WSL registration boundary.
assert 'wsl --unregister' not in uninstall.lower()
assert "'--unregister'" not in uninstall.lower()

print('v14.4.3+ RAM/uninstaller fixtures: PASS')
