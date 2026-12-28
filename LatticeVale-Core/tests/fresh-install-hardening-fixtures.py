from pathlib import Path
import subprocess
root=Path(__file__).resolve().parents[1]
ps=(root/'Install-LatticeVale.ps1').read_text()
boot=(root/'linux/bootstrap.sh').read_text()
cfg=(root/'stack/configure-stack.sh').read_text()
version=(root/'VERSION.txt').read_text().strip()
assert version in {'14.3.0','14.3.1','14.3.2','14.3.3','14.3.4','14.3.5','14.3.6','14.3.7','14.3.8','14.3.9','14.3.10','14.3.11','14.3.12','14.3.13','14.3.14','14.3.15','14.3.16','14.3.17','14.3.18','14.3.19','14.3.20','14.3.21','14.3.22','14.3.23','14.3.24','14.3.25','14.3.26','14.3.27','14.3.28','14.3.29','14.3.30','14.3.31','14.3.36','14.3.37','14.3.38','14.3.40','14.3.41','14.3.42','14.3.43','14.4.0','14.4.1','14.4.2','14.4.3','14.4.4','14.4.5','14.4.6','14.4.7','14.4.8','14.4.81','14.4.82','14.4.83','14.4.84','14.4.85','14.5.0','14.5.1','14.5.2','14.5.3','14.5.4','14.5.42','14.5.43','14.5.44','14.5.45','14.5.46','14.5.47','14.6.0','14.6.1','14.6.2','14.6.3','14.6.4','14.6.5','14.6.6','14.6.7','14.6.9','14.7.0','14.7.1','14.7.2','14.7.3','14.7.4','14.7.5'}
assert "'VERSION.txt'" in ps
assert 'installerVersion = $bundleVersion' in ps
# Preserve the complete ordered Windows-to-WSL bootstrap contract, including the
# scoped search-image argument added by the 14.7.2 corrective overlay.
assert '$linuxUser, $optionsB64, $bundleVersion, $forceManagedUpdateArg, $windowsHardwareB64, $skipUbuntuAptRefreshArg, $refreshPrerequisitesOnlyArg, $scopedSearchImages, $script:InstallerRunId)' in ps
for position, assignment in enumerate((
    'linux_user="${1:-}"', 'options_b64="${2:-}"',
    'installer_version="${3:-v13}"', 'force_managed_update="${4:-false}"',
    'windows_hardware_b64="${5:-}"', 'skip_ubuntu_apt_refresh="${6:-false}"',
    'refresh_prerequisites_only="${7:-false}"', 'scoped_search_images="${8:-none}"',
), 1):
    assert assignment in boot, (position, assignment)
assert 'LATTICEVALE_SCOPED_SEARCH_IMAGES="$scoped_search_images" bash "$stack_dir/configure-stack.sh"' in boot
# Execute only the real argument parsing and validation block: no root access,
# packages, Docker, or stack mutation. Check both backward compatibility and
# fail-closed behavior for conflicting and malformed scoped controls.
controls = boot[boot.index('linux_user="${1:-}"'):boot.index('if [[ -z "$linux_user" ]]')]
for scope, force, prereq, expected in (
    (None, 'false', 'false', 0),
    ('none', 'true', 'false', 0),
    ('none', 'false', 'true', 0),
    ('VALKEY_IMAGE', 'false', 'false', 0),
    ('SEARXNG_IMAGE', 'false', 'false', 0),
    ('SEARXNG_IMAGE,VALKEY_IMAGE', 'false', 'false', 0),
    ('VALKEY_IMAGE,SEARXNG_IMAGE', 'false', 'false', 0),
    ('HERMES_IMAGE', 'false', 'false', 2),
    ('VALKEY_IMAGE,VALKEY_IMAGE', 'false', 'false', 2),
    ('VALKEY_IMAGE', 'true', 'false', 2),
    ('SEARXNG_IMAGE', 'false', 'true', 2),
    ('none', 'true', 'true', 2),
    ('none', 'invalid', 'false', 2),
    ('none', 'false', 'invalid', 2),
):
    args = ['existing-user', 'options', version, force, 'hardware', 'false', prereq]
    if scope is not None:
        args.append(scope)
    probe = subprocess.run(['bash', '-c', 'set -Eeuo pipefail\n' + controls + '\nprintf "%s\\n" "$scoped_search_images"', 'bootstrap-controls', *args], capture_output=True, text=True, timeout=10)
    assert probe.returncode == expected, (scope, force, prereq, probe.returncode, probe.stderr)
    if expected == 0:
        assert probe.stdout.strip() == (scope or 'none'), probe.stdout
assert 'function Copy-LocalFileToWslRoot' in ps
assert 'RedirectStandardInput' in ps
assert "'root' 'install' @('-d', '-m', '0700'" in ps
assert 'chmod -R 0777' not in ps
assert 'linux_uid="$(id -u "$linux_user")"' in boot
assert 'linux_gid="$(id -g "$linux_user")"' in boot
assert ' -o "$linux_user" -g "$linux_user"' not in boot
assert '$linux_user:$linux_user' not in boot
assert 'installer_version="${3:-v13}"' in boot
assert 'INSTALLER_VERSION="$(opt_text installerVersion)"' in cfg
assert "'installerVersion','installerMode'" in cfg
# Fresh external-provider setup and non-cloned profile setup both require a PTY.
assert 'runuser --pty -u "$linux_user"' in boot
assert 'docker run --rm -it' in cfg
assert 'mapfile -t requested_workers' in cfg
assert 'docker exec -it -u hermes hermes-agent hermes -p "$name" model' in cfg

# v13.10 cross-machine hardening.
assert 'export DOCKER_HOST=unix:///var/run/docker.sock' in boot
assert 'cat > /etc/apt/apt.conf.d/20auto-upgrades' not in boot
assert 'cmp -s "$legacy_periodic" "$legacy_expected"' in boot
# Unattended-upgrades is no longer an install option or managed runtime feature.
assert 'unattendedUpdates' not in ps
assert 'Enable unattended Ubuntu security updates?' not in ps
assert 'install -y --no-install-recommends unattended-upgrades' not in boot
assert 'systemctl enable --now unattended-upgrades' not in boot
assert 'com.docker.compose.project.working_dir' in cfg
assert 'Refusing to reuse an ambiguous pre-existing network.' in cfg
print('FRESH INSTALL HARDENING: PASS')
print('- actual primary UID/GID used; no same-named-group assumption')
print('- exact patch version participates in checkpoint identity')
print('- private WSL staging is streamed through stdin; no UNC write/0777 window')
print('- fresh external-provider/profile TTY paths remain interactive')
