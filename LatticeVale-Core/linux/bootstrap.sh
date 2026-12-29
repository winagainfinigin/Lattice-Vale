#!/usr/bin/env bash
set -Eeuo pipefail
trap 'echo "Bootstrap failed on line $LINENO" >&2' ERR

if [[ $EUID -ne 0 ]]; then echo 'Run this bootstrap as root.' >&2; exit 1; fi
# The bundle installs and manages the rootful Engine in this WSL distro. Force all
# installer Docker operations to its local socket rather than inherited CLI context.
unset DOCKER_CONTEXT DOCKER_TLS DOCKER_TLS_VERIFY DOCKER_CERT_PATH DOCKER_API_VERSION
export DOCKER_HOST=unix:///var/run/docker.sock
linux_user="${1:-}"
options_b64="${2:-}"
installer_version="${3:-v13}"
force_managed_update="${4:-false}"
windows_hardware_b64="${5:-}"
skip_ubuntu_apt_refresh="${6:-false}"
refresh_prerequisites_only="${7:-false}"
scoped_search_images="${8:-none}"
installer_run_id="${9:-}"
[[ -z "$installer_run_id" || "$installer_run_id" =~ ^[0-9a-f]{32}$ ]] || { echo 'Invalid installer run identity.' >&2; exit 2; }
case "$scoped_search_images" in
  none|VALKEY_IMAGE|SEARXNG_IMAGE|SEARXNG_IMAGE,VALKEY_IMAGE|VALKEY_IMAGE,SEARXNG_IMAGE) ;;
  *) echo 'Invalid scoped search image selection.' >&2; exit 2 ;;
esac
if [[ "$scoped_search_images" != none && ( "$force_managed_update" == true || "$refresh_prerequisites_only" == true ) ]]; then
  echo 'Conflicting scoped and full managed update controls.' >&2; exit 2
fi
[[ "$refresh_prerequisites_only" == true || "$refresh_prerequisites_only" == false ]] || { echo 'Invalid prerequisite-only update flag.' >&2; exit 2; }
[[ "$refresh_prerequisites_only" != true || "$force_managed_update" != true ]] || { echo 'Conflicting managed update flags.' >&2; exit 2; }
[[ "$force_managed_update" == true || "$force_managed_update" == false ]] || { echo 'Invalid force-managed-update control flag.' >&2; exit 2; }
[[ "$skip_ubuntu_apt_refresh" == true || "$skip_ubuntu_apt_refresh" == false ]] || { echo 'Invalid skip-Ubuntu-APT-refresh control flag.' >&2; exit 2; }
if [[ -z "$linux_user" ]] || ! id "$linux_user" >/dev/null 2>&1; then
  echo 'Usage: bootstrap.sh EXISTING_LINUX_USER OPTIONS_BASE64' >&2; exit 2
fi
if [[ -z "$options_b64" ]]; then echo 'Installer options were not supplied.' >&2; exit 2; fi
[[ "$installer_version" =~ ^[A-Za-z0-9._-]{1,64}$ ]] || { echo 'Installer version identifier is invalid.' >&2; exit 2; }

apt_indexes_refreshed=false
run_apt_update_with_progress() {
  local label="$1"; shift
  if [[ "$skip_ubuntu_apt_refresh" == true ]]; then
    echo "APT package-index refresh skipped for this run: $label"
    return 0
  fi
  # The callers may add a repository between calls; only reuse the index
  # for an unchanged source inventory. Never skip a failed refresh.
  local sources_fingerprint
  sources_fingerprint="$(find /etc/apt/sources.list /etc/apt/sources.list.d -maxdepth 1 -type f -exec sha256sum {} + 2>/dev/null | sort | sha256sum || true)"
  if [[ "$apt_indexes_refreshed" == true && -n "$sources_fingerprint" && "$sources_fingerprint" == "${apt_sources_fingerprint:-}" ]]; then
    echo "APT package indexes already refreshed for unchanged sources: $label"
    return 0
  fi
  echo "Refreshing Ubuntu package indexes: $label"
  local started=$SECONDS pid rc=0 elapsed filled bar log
  log="$(mktemp /tmp/latticevale-apt-update.XXXXXX)"
  apt-get "$@" update >"$log" 2>&1 &
  pid=$!
  while kill -0 "$pid" 2>/dev/null; do
    elapsed=$((SECONDS - started))
    filled=$((elapsed % 11))
    printf -v bar '%*s' "$filled" ''
    bar="${bar// /#}"
    printf '\rAPT index refresh [%-10s] %ss elapsed (%s; activity indicator)' "$bar" "$elapsed" "$label"
    sleep 1
  done
  wait "$pid" || rc=$?
  # Pad the completion line so carriage-return rendering fully overwrites the longer\n  # activity-indicator text in terminals/log captures instead of leaving a stale suffix.\n  printf '\rAPT index refresh [==========] complete (%s; %ss elapsed)%*s\n' "$label" "$((SECONDS - started))" 32 ''
  cat "$log"
  if (( rc == 0 )) && ! grep -Eqi 'Failed to fetch|Some index files failed' "$log"; then
    apt_indexes_refreshed=true
    apt_sources_fingerprint="$sources_fingerprint"
  else
    apt_indexes_refreshed=false
  fi
  rm -f -- "$log"
  if (( rc != 0 )); then return "$rc"; fi
}

lv_apt_install() {
  local rc=0
  apt-get --show-progress "$@" || rc=$?
  if (( rc != 0 )); then
    if [[ "$skip_ubuntu_apt_refresh" == true ]]; then
      echo 'A targeted package install failed with the per-run APT refresh skip enabled. Rerun the installer and allow APT package-index refresh.' >&2
    fi
    return "$rc"
  fi
}

bundle_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
user_home="$(getent passwd "$linux_user" | cut -d: -f6)"
if [[ -z "$user_home" || "$user_home" != /* || ! -d "$user_home" ]]; then
  echo "The selected Linux user '$linux_user' has no usable absolute home directory." >&2
  exit 2
fi
stack_dir="$user_home/hermes-stack"
linux_uid="$(id -u "$linux_user")"
linux_gid="$(id -g "$linux_user")"

# Decode the Windows-selected options before package/recovery work so a managed repair can
# distinguish missing prerequisites from already-satisfied prerequisites without upgrading
# unrelated packages. Full JSON validation happens after python3 is guaranteed available.
tmp_options="$(mktemp)"
tmp_windows_hardware="$(mktemp)"
burst_timer_was_active=false
burst_timer_suspended=false
resource_timer_unit_matches() {
  local actual_user actual_dir service_fragment timer_fragment service_dropins timer_dropins trigger_unit
  actual_user="$(systemctl show -p User --value latticevale-resource-burst.service 2>/dev/null)" || return 1
  actual_dir="$(systemctl show -p WorkingDirectory --value latticevale-resource-burst.service 2>/dev/null)" || return 1
  service_fragment="$(systemctl show -p FragmentPath --value latticevale-resource-burst.service 2>/dev/null)" || return 1
  timer_fragment="$(systemctl show -p FragmentPath --value latticevale-resource-burst.timer 2>/dev/null)" || return 1
  service_dropins="$(systemctl show -p DropInPaths --value latticevale-resource-burst.service 2>/dev/null)" || return 1
  timer_dropins="$(systemctl show -p DropInPaths --value latticevale-resource-burst.timer 2>/dev/null)" || return 1
  trigger_unit="$(systemctl show -p Unit --value latticevale-resource-burst.timer 2>/dev/null)" || return 1
  [[ "$actual_user" == "$linux_user" && "$actual_dir" == "$stack_dir" &&
     "$service_fragment" == /etc/systemd/system/latticevale-resource-burst.service &&
     "$timer_fragment" == /etc/systemd/system/latticevale-resource-burst.timer &&
     "$trigger_unit" == latticevale-resource-burst.service &&
     -z "$service_dropins" && -z "$timer_dropins" ]] || return 1
  grep -Fxq -- "ExecStart=/usr/bin/python3 $stack_dir/resource-burst-controller.py --stack $stack_dir" "$service_fragment"
}
bootstrap_cleanup() {
  local rc="$1"
  rm -f -- "$tmp_options" "$tmp_windows_hardware" || true
  if [[ "$rc" -ne 0 && "$burst_timer_was_active" == true && "$burst_timer_suspended" == true ]]; then
    # Do not resume scheduling over an incomplete, stale or unverified allocation.
    # The exact owned systemd unit must still match the selected stack identity;
    # verification executes as the normal Linux user, never as root.
    if resource_timer_unit_matches &&
       [[ -d "$stack_dir" && ! -L "$stack_dir" && -f "$stack_dir/resource-burst-controller.py" && ! -L "$stack_dir/resource-burst-controller.py" &&
          -f "$stack_dir/runtime-policy.py" && ! -L "$stack_dir/runtime-policy.py" ]] &&
       timeout --kill-after=2s 35s runuser -u "$linux_user" -- env HOME="$user_home" USER="$linux_user" DOCKER_HOST=unix:///var/run/docker.sock \
         python3 "$stack_dir/runtime-policy.py" verify --stack "$stack_dir" >/dev/null 2>&1 &&
       timeout --kill-after=2s 35s runuser -u "$linux_user" -- env HOME="$user_home" USER="$linux_user" DOCKER_HOST=unix:///var/run/docker.sock \
         python3 "$stack_dir/resource-burst-controller.py" --verify --stack "$stack_dir" >/dev/null 2>&1 &&
       systemctl start latticevale-resource-burst.timer >/dev/null 2>&1 &&
       systemctl is-active --quiet latticevale-resource-burst.timer; then
      echo 'Repair failed; previously active resource timer restored after verified live allocation.' >&2
    else
      echo 'Repair failed; resource timer remains suspended because safe live allocation or unit ownership could not be verified. Resume / repair must reconcile before scheduling resumes.' >&2
    fi
  fi
  trap - EXIT
  exit "$rc"
}
trap 'bootstrap_cleanup "$?"' EXIT
printf '%s' "$options_b64" | base64 -d > "$tmp_options"
if [[ -n "$windows_hardware_b64" ]]; then
  printf '%s' "$windows_hardware_b64" | base64 -d > "$tmp_windows_hardware"
else
  printf '{}\n' > "$tmp_windows_hardware"
fi
repair_run=false
obsidian_selected=false
local_ai_requested=false
ollama_acceleration=cpu
# Before Python is guaranteed available, determine only the package-maintenance mode
# from installer-owned filesystem state. Do not regex-parse JSON control flags: valid
# JSON strings can contain text that looks like another key/value pair.
if [[ -f "$stack_dir/install-options.json" || -f "$stack_dir/.installer-state.json" || -s "$stack_dir/.install-info" || -f "$stack_dir/.configured" ]]; then repair_run=true; fi
# Suspend only LatticeVale's own controller during repair; restore canonical
# limits before generating or verifying Compose, leaving data and identities intact.
if [[ "$repair_run" == true && -d /run/systemd/system ]] && command -v systemctl >/dev/null 2>&1; then
  if systemctl is-active --quiet latticevale-resource-burst.timer; then burst_timer_was_active=true; fi
  burst_timer_suspended=true
  systemctl stop latticevale-resource-burst.timer >/dev/null 2>&1 || true
  systemctl stop latticevale-resource-burst.service >/dev/null 2>&1 || true
  for burst_unit in latticevale-resource-burst.timer latticevale-resource-burst.service; do
    burst_unit_state="$(systemctl show -p ActiveState --value "$burst_unit" 2>/dev/null)" || burst_unit_state=unknown
    case "$burst_unit_state" in
      inactive|failed) ;;
      *) echo "Cannot safely suspend the LatticeVale resource scheduler for repair ($burst_unit: $burst_unit_state)." >&2; exit 1 ;;
    esac
  done
fi
if [[ ( "$force_managed_update" == true || "$refresh_prerequisites_only" == true ) && "$repair_run" != true ]]; then
  echo 'Update / repair is valid only for an existing installer-managed LatticeVale stack.' >&2
  exit 2
fi

# A managed stack root must be a real directory. Never let root-level recovery operations
# follow a replacement symlink outside the selected user's dedicated Hermes tree.
if [[ -L "$stack_dir" ]]; then
  echo "Unsafe LatticeVale stack path: '$stack_dir' is a symbolic link. Replace it with a real directory before continuing." >&2
  exit 2
fi

# An existing managed stack can reach this bootstrap with very little logical WSL free
# space. Reclaim disposable package/staging residue only when the WSL root is below the
# repair safety floor or its free space cannot be measured. On healthy filesystems, avoid
# running apt-get clean and walking/removing stale trees on every ordinary repair.
if [[ -f "$stack_dir/install-options.json" || -f "$stack_dir/.installer-state.json" || -s "$stack_dir/.install-info" || -f "$stack_dir/.configured" ]]; then
  root_free_kib="$(df -Pk / 2>/dev/null | awk 'NR==2 {print $4; exit}' || true)"
  if [[ "$root_free_kib" =~ ^[0-9]+$ ]] && (( root_free_kib >= 2097152 )); then
    printf 'Repair pre-maintenance: WSL root has %.1f GiB free; skipped disposable-cache purge and stale staging scan.\n' "$(awk -v kib="$root_free_kib" 'BEGIN {printf "%.1f", kib/1048576}')"
  else
    echo 'Repair pre-maintenance: WSL root is below 2 GiB free or its free space is unknown; clearing disposable APT cache and stale LatticeVale staging directories.'
    maintenance_started=$SECONDS
    if timeout --foreground --kill-after=2s 45s apt-get clean; then
      echo "Repair pre-maintenance: APT cache cleanup finished in $((SECONDS - maintenance_started))s."
    else
      echo 'Repair pre-maintenance: APT cache cleanup did not finish within 45s; continuing because it is best-effort and application data is untouched.' >&2
    fi
    stale_staging_dirs=()
    while IFS= read -r -d '' staging_dir; do stale_staging_dirs+=("$staging_dir"); done < <(find /tmp -mindepth 1 -maxdepth 1 -type d \( -name 'latticevale-installer-*' -o -name 'latticevale-audit-*' -o -name 'hermes-installer-*' -o -name 'hermes-audit-*' \) -mmin +60 -print0 2>/dev/null || true)
    if ((${#stale_staging_dirs[@]})); then
      for staging_dir in "${stale_staging_dirs[@]}"; do
        echo "Repair pre-maintenance: removing stale temporary staging directory $staging_dir."
        rm -rf -- "$staging_dir" || echo "Repair pre-maintenance warning: could not remove $staging_dir." >&2
      done
    else
      echo 'Repair pre-maintenance: no stale temporary staging directories found.'
    fi
    echo "Repair pre-maintenance finished in $((SECONDS - maintenance_started))s."
  fi
fi

# Preserve installer-owned configuration before a rerun upgrades/replaces scripts. This is
# deliberately configuration-focused; database bind mounts are never deleted by the installer.
if [[ -d "$stack_dir" ]]; then
  if [[ -L "$stack_dir/backups" ]]; then
    echo "Unsafe LatticeVale backup path: '$stack_dir/backups' is a symbolic link. Repair it manually before continuing." >&2
    exit 2
  fi
  if [[ -e "$stack_dir/backups" ]] && mountpoint -q -- "$stack_dir/backups" 2>/dev/null; then
    echo "Unsafe LatticeVale backup path: '$stack_dir/backups' is an external mountpoint. LatticeVale will not write repair snapshots across it." >&2
    exit 2
  fi
  stamp="$(date -u +%Y%m%dT%H%M%SZ)"
  backup_dir="$stack_dir/backups/pre-$installer_version-$stamp"
  install -d -m 0700 -o "$linux_uid" -g "$linux_gid" "$backup_dir"
  backup_items=()
  for item in compose.yaml compose.latticevale.yaml compose.override.yaml Dockerfile.qmd Dockerfile.qmd.dockerignore compatibility.conf configure-stack.sh gateway-multiplex-verify.py gateway-park-policy.py manage.sh managed-upstreams.py latticevale_image_identity.py managed-plugins.py state-audit.py latticevale_readonly.py latticevale_arch.py hardware-capabilities.py backend-capabilities.py runtime-policy.py diagnostics.py repair-plan.py audit-free.py checkpoint-metadata.json directml-gateway.py directml-gateway.sh directml-requirements.txt directml_context_qualification.py install-options.json data/latticevale .installer-state.json .install-info .configured .repair-package-refresh .repair-package-refresh-pending .matrix-info .matrix-configured .tailscale-info .windows-native-info .env secrets data/hermes/config.yaml data/hermes/.env .installer-gateway-multiplex-owned .installer-managed-profiles .installer-owned-gateway-parks.json; do
    [[ -e "$stack_dir/$item" ]] && backup_items+=("$item")
  done
  # Logs are diagnostic, not application state. Preserve them in the configuration
  # snapshot when reasonably small, but do not duplicate a pathological log tree and
  # consume the remaining repair space before cleanup can run.
  if [[ -d "$stack_dir/logs" ]]; then
    # Log sizing is advisory. Keep it on the WSL root filesystem and hard-bound the
    # scan so a pathological/log-mounted tree cannot stall repair before staging.
    logs_kib="$(timeout --foreground --kill-after=2s 10s du -skx -- "$stack_dir/logs" 2>/dev/null | awk '{print $1}' || true)"
    if [[ "$logs_kib" =~ ^[0-9]+$ && "$logs_kib" -le 102400 ]]; then
      backup_items+=(logs)
    elif [[ "$logs_kib" =~ ^[0-9]+$ ]]; then
      echo 'Skipping oversized installer-log directory in the pre-repair configuration snapshot; application data is unaffected.' >&2
    else
      echo 'Skipping installer logs because their size could not be determined within the bounded repair diagnostic window; application data is unaffected.' >&2
    fi
  fi
  if ((${#backup_items[@]})); then
    (umask 077; cd "$stack_dir" && tar -czf "$backup_dir/installer-config.tar.gz" "${backup_items[@]}")
    chown "$linux_uid:$linux_gid" "$backup_dir/installer-config.tar.gz"
    chmod 0600 "$backup_dir/installer-config.tar.gz"
  fi
fi

compat_file="$bundle_root/compatibility.conf"
[[ -r "$compat_file" ]] || { echo 'Installer bundle is incomplete: compatibility.conf is missing.' >&2; exit 3; }
# shellcheck disable=SC1090
. "$compat_file"
[[ -n "${SUPPORTED_UBUNTU_VERSIONS:-}" ]] || { echo 'compatibility.conf has no supported Ubuntu release list.' >&2; exit 3; }

repair_refresh_days="${MANAGED_REPAIR_REFRESH_DAYS:-30}"
[[ "$repair_refresh_days" =~ ^[0-9]+$ && "$repair_refresh_days" -ge 1 && "$repair_refresh_days" -le 365 ]] || { echo 'Invalid MANAGED_REPAIR_REFRESH_DAYS in compatibility.conf.' >&2; exit 3; }
repair_refresh_revision="${MANAGED_REPAIR_REFRESH_REVISION:-1}"
[[ "$repair_refresh_revision" =~ ^[0-9]+$ && "$repair_refresh_revision" -ge 1 ]] || { echo 'Invalid MANAGED_REPAIR_REFRESH_REVISION in compatibility.conf.' >&2; exit 3; }
repair_refresh_state="$stack_dir/.repair-package-refresh"
repair_refresh_pending_file="$stack_dir/.repair-package-refresh-pending"
repair_refresh_pending=false
repair_root_refresh_needed=false
if [[ "$repair_run" == true ]]; then
  for marker in "$repair_refresh_state" "$repair_refresh_pending_file"; do
    [[ ! -L "$marker" ]] || { echo "Unsafe installer repair-refresh marker: '$marker' is a symbolic link." >&2; exit 3; }
  done
  if [[ -f "$repair_refresh_pending_file" ]]; then
    repair_refresh_pending=true
    pending_refresh_revision="$(sed -n 's/^POLICY_REVISION=//p' "$repair_refresh_pending_file" 2>/dev/null | head -n1 || true)"
    pending_refresh_installer_version="$(sed -n 's/^INSTALLER_VERSION=//p' "$repair_refresh_pending_file" 2>/dev/null | head -n1 || true)"
    if [[ "$pending_refresh_revision" == "$repair_refresh_revision" ]]; then
      echo "Managed package/image/source refresh was already started under compatible refresh policy revision $repair_refresh_revision; resuming the pending user-level refresh without repeating completed root package work (origin bundle: ${pending_refresh_installer_version:-legacy/unknown}; current bundle: $installer_version)."
    else
      repair_root_refresh_needed=true
      echo "Managed refresh was interrupted under a different/legacy refresh policy (saved revision: ${pending_refresh_revision:-none}; required: $repair_refresh_revision; origin bundle: ${pending_refresh_installer_version:-legacy/unknown}). Re-running the bounded root package phase before resuming so the current refresh policy cannot be skipped."
    fi
    unset pending_refresh_revision pending_refresh_installer_version
  else
    # v14.6.6: the periodic date/age gate is retired. Option 1 has already
    # checked live package, image, QMD and Honcho availability in Windows before
    # bootstrap and passes force_managed_update=true only for detected drift.
    # Options 2/4/5 remain local-first. Explicit Option 6, a proven cumulative
    # migration and interrupted refreshes still use the existing safe handoff.
    if [[ "$force_managed_update" == true ]]; then
      repair_refresh_pending=true
      repair_root_refresh_needed=true
      echo "A supported managed update was explicitly requested or confirmed by the v${installer_version} Option 1 availability check; performing compatibility-bounded refresh."
    else
      if [[ "$refresh_prerequisites_only" == true ]]; then
        echo 'Confirmed prerequisite-only update; preserving installed application images/sources without forcing a full refresh.'
      else
        echo 'No managed software refresh was requested or confirmed; preserving installed application images/sources without a time-gated pull or rebuild.'
      fi
    fi
  fi
  unset marker
fi

. /etc/os-release 2>/dev/null || { echo 'Could not identify the Linux distribution.' >&2; exit 3; }
if [[ "${ID:-}" != ubuntu ]]; then echo "This bundle supports Ubuntu WSL distributions only; detected ${ID:-unknown}." >&2; exit 3; fi
case " ${SUPPORTED_UBUNTU_VERSIONS} " in
  *" ${VERSION_ID:-unknown} "*) ;;
  *) echo "Unsupported Ubuntu release ${VERSION_ID:-unknown}. Supported releases for this installer build: ${SUPPORTED_UBUNTU_VERSIONS}." >&2; exit 3;;
esac
export DEBIAN_FRONTEND=noninteractive
prereq_packages=(ca-certificates curl git gnupg jq openssl procps python3 python3-yaml sudo tzdata uidmap)
missing_prereqs=()
for pkg in "${prereq_packages[@]}"; do
  dpkg-query -W -f='${Status}' "$pkg" 2>/dev/null | grep -qx 'install ok installed' || missing_prereqs+=("$pkg")
done
if [[ "$repair_root_refresh_needed" == true || "$refresh_prerequisites_only" == true ]]; then
  if [[ "$force_managed_update" == true ]]; then
    echo 'Update / repair: refreshing APT metadata and upgrading/installing only LatticeVale prerequisite packages plus the managed Docker package set; unrelated Ubuntu packages are not broadly upgraded.'
  else
    echo 'Managed repair refresh: refreshing APT metadata and upgrading/installing only LatticeVale prerequisite packages; unrelated Ubuntu packages are not broadly upgraded.'
  fi
  run_apt_update_with_progress 'LatticeVale prerequisites' -o DPkg::Lock::Timeout=60 -o Acquire::Retries=3 -o Acquire::http::Timeout=30 -o Acquire::https::Timeout=30
  lv_apt_install -o DPkg::Lock::Timeout=60 -o Acquire::Retries=3 -o Acquire::http::Timeout=30 -o Acquire::https::Timeout=30 install -y --no-install-recommends "${prereq_packages[@]}"
elif [[ "$repair_run" == true && ${#missing_prereqs[@]} -eq 0 ]]; then
  echo 'Repair prerequisite check: required Ubuntu packages are installed; no confirmed managed-software refresh requested.'
else
  run_apt_update_with_progress 'LatticeVale prerequisites' -o DPkg::Lock::Timeout=60 -o Acquire::Retries=3 -o Acquire::http::Timeout=30 -o Acquire::https::Timeout=30
  if [[ "$repair_run" == true ]]; then
    lv_apt_install -o DPkg::Lock::Timeout=60 -o Acquire::Retries=3 -o Acquire::http::Timeout=30 -o Acquire::https::Timeout=30 install -y --no-install-recommends "${missing_prereqs[@]}"
  else
    lv_apt_install -o DPkg::Lock::Timeout=60 -o Acquire::Retries=3 -o Acquire::http::Timeout=30 -o Acquire::https::Timeout=30 install -y --no-install-recommends "${prereq_packages[@]}"
  fi
fi
python3 -m json.tool "$tmp_options" >/dev/null
python3 -m json.tool "$tmp_windows_hardware" >/dev/null
python3 "$bundle_root/stack/latticevale_arch.py" validate-options "$tmp_options" --compat "$compat_file" >/dev/null || { echo "Installer options failed canonical v14.6 validation before stack mutation." >&2; exit 3; }

# Parse every root-affecting option structurally before GPU/runtime or permission
# behavior consumes it. This is deliberately narrower than configure-stack's full
# schema validation, which still runs before stack-level mutations.
parsed_bootstrap_options="$(python3 - "$tmp_options" <<'PY_BOOTSTRAP_OPTIONS'
import json,sys
p=sys.argv[1]
d=json.load(open(p,encoding='utf-8'))
if not isinstance(d,dict):
    raise SystemExit('Invalid install options: top level must be an object.')
def flag(name):
    v=d.get(name,False)
    if not isinstance(v,bool):
        raise SystemExit(f'Invalid install options: {name} must be true or false.')
    return 'true' if v else 'false'
accel=d.get('ollamaAcceleration','cpu')
if accel not in ('auto','cpu','nvidia','amd','vulkan'):
    raise SystemExit('Invalid install options: ollamaAcceleration must be auto, cpu, nvidia, amd, or vulkan.')
text_backend=d.get('localTextBackend','ollama')
if text_backend not in ('ollama','directml'):
    raise SystemExit('Invalid install options: localTextBackend must be ollama or directml.')
backend=d.get('ollamaBackend','managed')
if backend not in ('managed','windows-native'):
    raise SystemExit('Invalid install options: ollamaBackend must be managed or windows-native.')
transport=d.get('windowsOllamaTransport','windows-gateway-relay') or 'windows-gateway-relay'
if backend == 'windows-native' and transport not in ('windows-gateway-relay','wsl-localhost-relay','wsl-host-relay'):
    raise SystemExit('Invalid install options: windowsOllamaTransport must be windows-gateway-relay, wsl-localhost-relay, or wsl-host-relay when native Windows Ollama is selected.')
if backend != 'windows-native':
    transport='windows-gateway-relay'
local_ai = d.get('honcho',False) or d.get('hermesLocalAI',False)
for key in ('honcho','hermesLocalAI','searxng'):
    if key in d and not isinstance(d[key],bool):
        raise SystemExit(f'Invalid install options: {key} must be true or false.')
redis_like = d.get('searxng',False) is True or d.get('honcho',False) is True
print('\t'.join((flag('repairMaintenance'),flag('obsidian'),'true' if local_ai else 'false','true' if redis_like else 'false',accel,backend,transport,text_backend,flag('autoStart'))))
PY_BOOTSTRAP_OPTIONS
)"
IFS=$'\t' read -r requested_repair obsidian_selected local_ai_requested redis_like_required ollama_acceleration ollama_backend ollama_transport local_text_backend auto_start_requested <<< "$parsed_bootstrap_options"
# Existing installer-owned state remains sufficient to select repair-safe package
# behavior even if a reconfigure run intentionally records repairMaintenance=false.
[[ "$requested_repair" == true ]] && repair_run=true
unset parsed_bootstrap_options requested_repair

# PyTorch DirectML is isolated in its own user-owned venv, but its WSL runtime needs
# a small set of Ubuntu libraries. Install them only when the user explicitly selected
# DirectML; ordinary Ollama repairs do not acquire extra Python/BLAS packages.
if [[ "$local_ai_requested" == true && "$local_text_backend" == directml ]]; then
  directml_packages=(python3-venv libblas3 libomp5 liblapack3)
  missing_directml_packages=()
  for pkg in "${directml_packages[@]}"; do
    dpkg-query -W -f='${Status}' "$pkg" 2>/dev/null | grep -q 'ok installed' || missing_directml_packages+=("$pkg")
  done
  if ((${#missing_directml_packages[@]})); then
    echo "Installing missing DirectML WSL prerequisites: ${missing_directml_packages[*]}"
    DEBIAN_FRONTEND=noninteractive lv_apt_install -o DPkg::Lock::Timeout=60 -o Acquire::Retries=3 -o Acquire::http::Timeout=30 -o Acquire::https::Timeout=30 install -y --no-install-recommends "${missing_directml_packages[@]}"
  else
    echo 'DirectML WSL prerequisite packages are already installed; reusing them.'
  fi
  unset directml_packages missing_directml_packages
fi

# LatticeVale-managed Redis/Valkey services require Linux memory overcommit for
# reliable fork/background-save behavior. This is a narrow, idempotent kernel sysctl
# prerequisite, not a WSL memory-size/reclaim policy. Manage one root-owned drop-in
# on both clean install and Resume / repair when those workloads are selected. If they
# are later disabled, preserve any existing drop-in/effective value rather than
# destructively guessing whether another application also relies on overcommit.
if [[ "$redis_like_required" == true ]]; then
  overcommit_file=/etc/sysctl.d/99-latticevale-redis-valkey.conf
  cat > "$overcommit_file" <<'EOF_LATTICEVALE_OVERCOMMIT'
# Managed by LatticeVale for local Redis/Valkey workloads.
vm.overcommit_memory = 1
EOF_LATTICEVALE_OVERCOMMIT
  chmod 0644 "$overcommit_file"
  sysctl -w vm.overcommit_memory=1 >/dev/null
  [[ "$(sysctl -n vm.overcommit_memory 2>/dev/null || true)" == 1 ]] || { echo 'Could not apply required vm.overcommit_memory=1 for LatticeVale Redis/Valkey workloads.' >&2; exit 4; }
fi
unset redis_like_required

# Avoid redoing Docker package surgery on every recovery run only when ALL
# packages required by Docker's official Ubuntu installation are installed.
docker_packages_ready=true
docker_required_packages=(docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin)
missing_docker_packages=()
for pkg in "${docker_required_packages[@]}"; do
  if ! dpkg-query -W -f='${Status}' "$pkg" 2>/dev/null | grep -qx 'install ok installed'; then
    docker_packages_ready=false
    missing_docker_packages+=("$pkg")
  fi
done
if [[ "$docker_packages_ready" != true || "$repair_root_refresh_needed" == true ]]; then
  # Docker's official Ubuntu packages conflict with distro-provided Docker/containerd packages.
  # Remove package conflicts only; never delete /var/lib/docker or /var/lib/containerd data.
  for pkg in docker.io docker-compose docker-compose-v2 docker-doc docker-buildx podman-docker containerd runc; do
    apt-get remove -y "$pkg" >/dev/null 2>&1 || true
  done

  # Preserve any pre-existing Docker repository configuration before normalizing
  # it to Docker's current official Ubuntu instructions. Backup suffixes are ignored
  # by APT, so recovery remains possible without creating duplicate active sources.
  repo_stamp="$(date -u +%Y%m%dT%H%M%SZ)"
  for existing in /etc/apt/sources.list.d/docker.sources /etc/apt/sources.list.d/docker.list                   /etc/apt/keyrings/docker.asc /etc/apt/keyrings/docker.gpg; do
    if [[ -e "$existing" ]]; then
      cp -a -- "$existing" "$existing.latticevale-pre-$repo_stamp.bak"
    fi
  done
  unset existing repo_stamp

  install -m 0755 -d /etc/apt/keyrings
  curl -fsSL --connect-timeout 15 --max-time 120 --retry 3 --retry-delay 2 https://download.docker.com/linux/ubuntu/gpg -o /etc/apt/keyrings/docker.asc
  chmod a+r /etc/apt/keyrings/docker.asc
  arch="$(dpkg --print-architecture)"
  ubuntu_codename="${UBUNTU_CODENAME:-${VERSION_CODENAME:-}}"
  [[ -n "$ubuntu_codename" ]] || { echo 'Ubuntu codename is missing from /etc/os-release.' >&2; exit 4; }
  cat > /etc/apt/sources.list.d/docker.sources <<EOF
Types: deb
URIs: https://download.docker.com/linux/ubuntu
Suites: $ubuntu_codename
Components: stable
Architectures: $arch
Signed-By: /etc/apt/keyrings/docker.asc
EOF
  rm -f /etc/apt/sources.list.d/docker.list /etc/apt/keyrings/docker.gpg
  run_apt_update_with_progress 'Docker Engine packages' -o DPkg::Lock::Timeout=60 -o Acquire::Retries=3 -o Acquire::http::Timeout=30 -o Acquire::https::Timeout=30
  if [[ "$repair_root_refresh_needed" == true ]]; then
    echo "Aged managed repair: upgrading/installing the complete official Docker Engine/CLI/containerd/Buildx/Compose package set from Docker's configured stable Ubuntu repository."
    lv_apt_install -o DPkg::Lock::Timeout=60 -o Acquire::Retries=3 -o Acquire::http::Timeout=30 -o Acquire::https::Timeout=30 install -y "${docker_required_packages[@]}"
  elif [[ "$repair_run" == true ]]; then
    echo "Repair Docker package check: installing only missing official Docker packages: ${missing_docker_packages[*]}"
    lv_apt_install -o DPkg::Lock::Timeout=60 -o Acquire::Retries=3 -o Acquire::http::Timeout=30 -o Acquire::https::Timeout=30 install -y "${missing_docker_packages[@]}"
  else
    lv_apt_install -o DPkg::Lock::Timeout=60 -o Acquire::Retries=3 -o Acquire::http::Timeout=30 -o Acquire::https::Timeout=30 install -y "${docker_required_packages[@]}"
  fi
fi
usermod -aG docker "$linux_user"

docker_info_ready() {
  timeout --foreground --kill-after=1s 2s docker info >/dev/null 2>&1
}

wait_for_docker() {
  local wait_seconds="$1" started=$SECONDS elapsed last_notice=0
  while (( SECONDS - started < wait_seconds )); do
    if docker_info_ready; then return 0; fi
    elapsed=$((SECONDS - started))
    if (( elapsed >= last_notice + 5 )); then
      echo "Waiting for Docker daemon readiness (${elapsed}/${wait_seconds}s)..."
      last_notice="$elapsed"
    fi
    sleep 0.25
  done
  return 1
}

start_docker_daemon() {
  if docker_info_ready; then return 0; fi
  if [[ -d /run/systemd/system ]] && command -v systemctl >/dev/null 2>&1; then
    systemctl enable docker.service containerd.service >/dev/null 2>&1 || true
    timeout --foreground --kill-after=10s 90s systemctl start docker.service || true
  elif command -v service >/dev/null 2>&1; then
    timeout --foreground --kill-after=10s 90s service docker start >/dev/null 2>&1 || true
  fi
  if wait_for_docker 30; then return 0; fi
  # Last-resort compatibility path for older inbox WSL2 builds without systemd/init startup.
  nohup dockerd >/var/log/hermes-dockerd.log 2>&1 </dev/null &
  if wait_for_docker 30; then return 0; fi
  echo 'Docker daemon did not start. See /var/log/hermes-dockerd.log if present.' >&2
  return 1
}

start_docker_daemon

nvidia_smi_path() {
  if command -v nvidia-smi >/dev/null 2>&1; then command -v nvidia-smi; return 0; fi
  [[ -x /usr/lib/wsl/lib/nvidia-smi ]] && { printf '%s' /usr/lib/wsl/lib/nvidia-smi; return 0; }
  return 1
}

nvidia_runtime_ready() {
  local smi
  smi="$(nvidia_smi_path 2>/dev/null || true)"
  [[ -n "$smi" ]] || return 1
  timeout --foreground --kill-after=3s 10s "$smi" -L >/dev/null 2>&1 || return 1
  timeout --foreground --kill-after=3s 10s docker info --format '{{json .Runtimes}}' 2>/dev/null | grep -q '"nvidia"'
}

install_nvidia_container_toolkit_if_needed() {
  if nvidia_runtime_ready && [[ "$repair_root_refresh_needed" != true ]]; then
    echo 'NVIDIA Container Toolkit and Docker GPU runtime are already verified; reusing them.'
    return 0
  fi
  local smi repo_stamp daemon_backup='' daemon_existed=false configured=false
  smi="$(nvidia_smi_path 2>/dev/null || true)"
  [[ -n "$smi" ]] || return 1
  timeout --foreground --kill-after=3s 10s "$smi" -L >/dev/null 2>&1 || return 1
  [[ "$(dpkg --print-architecture)" == amd64 ]] || return 1
  echo 'NVIDIA GPU support detected in WSL; configuring the official NVIDIA Container Toolkit for Docker.'
  repo_stamp="$(date -u +%Y%m%dT%H%M%SZ)"
  if [[ -e /etc/docker/daemon.json ]]; then
    daemon_existed=true
    daemon_backup="/etc/docker/daemon.json.latticevale-pre-$repo_stamp.bak"
    cp -a /etc/docker/daemon.json "$daemon_backup"
  fi
  local -a nvidia_toolkit_packages=(
    nvidia-container-toolkit
    nvidia-container-toolkit-base
    libnvidia-container-tools
    libnvidia-container1
  )
  # On an explicit/due managed refresh, consult NVIDIA's stable APT channel and
  # upgrade the complete toolkit set to the newest candidate. Outside a refresh,
  # an already-installed toolkit is reused and only repaired when incomplete.
  local toolkit_install_needed="$repair_root_refresh_needed" pkg installed_version
  for pkg in "${nvidia_toolkit_packages[@]}"; do
    installed_version="$(dpkg-query -W -f='${Version}' "$pkg" 2>/dev/null || true)"
    if [[ -z "$installed_version" ]]; then
      toolkit_install_needed=true
    fi
  done

  if [[ "$toolkit_install_needed" == true ]] || ! command -v nvidia-ctk >/dev/null 2>&1; then
    local source_path=/etc/apt/sources.list.d/nvidia-container-toolkit.list
    local key_path=/usr/share/keyrings/nvidia-container-toolkit-keyring.gpg
    local source_backup='' key_backup='' key_tmp='' list_tmp=''
    if [[ -e "$source_path" ]]; then
      source_backup="${source_path}.latticevale-pre-$repo_stamp.bak"
      cp -a "$source_path" "$source_backup" || return 1
    fi
    if [[ -e "$key_path" ]]; then
      key_backup="${key_path}.latticevale-pre-$repo_stamp.bak"
      cp -a "$key_path" "$key_backup" || return 1
    fi
    install -m 0755 -d /usr/share/keyrings || return 1
    key_tmp="$(mktemp)"; list_tmp="$(mktemp)"
    if ! curl -fsSL --connect-timeout 15 --max-time 120 --retry 3 --retry-delay 2 https://nvidia.github.io/libnvidia-container/gpgkey \
      | gpg --dearmor --yes -o "$key_tmp"; then
      rm -f "$key_tmp" "$list_tmp"
      echo 'NVIDIA Container Toolkit signing-key download/parse failed.' >&2
      return 1
    fi
    if ! curl -fsSL --connect-timeout 15 --max-time 120 --retry 3 --retry-delay 2 https://nvidia.github.io/libnvidia-container/stable/deb/nvidia-container-toolkit.list \
      | sed 's#deb https://#deb [signed-by=/usr/share/keyrings/nvidia-container-toolkit-keyring.gpg] https://#g' > "$list_tmp"; then
      rm -f "$key_tmp" "$list_tmp"
      echo 'NVIDIA Container Toolkit repository metadata download failed.' >&2
      return 1
    fi
    [[ -s "$key_tmp" && -s "$list_tmp" ]] || { rm -f "$key_tmp" "$list_tmp"; echo 'NVIDIA Container Toolkit repository metadata was empty.' >&2; return 1; }
    if grep -Ev '^[[:space:]]*(#|$)' "$list_tmp" | grep -Ev '^deb([[:space:]]+\[[^]]+\])?[[:space:]]+https://nvidia\.github\.io/libnvidia-container/' >/dev/null; then
      rm -f "$key_tmp" "$list_tmp"
      echo 'NVIDIA Container Toolkit repository metadata referenced an unexpected package origin.' >&2
      return 1
    fi
    install -m 0644 "$key_tmp" "$key_path" || { rm -f "$key_tmp" "$list_tmp"; return 1; }
    install -m 0644 "$list_tmp" "$source_path" || { rm -f "$key_tmp" "$list_tmp"; return 1; }
    rm -f "$key_tmp" "$list_tmp"
    if ! run_apt_update_with_progress 'NVIDIA Container Toolkit packages' -o DPkg::Lock::Timeout=60 -o Acquire::Retries=3 -o Acquire::http::Timeout=30 -o Acquire::https::Timeout=30; then
      if [[ -n "$source_backup" && -f "$source_backup" ]]; then cp -a "$source_backup" "$source_path" || true; else rm -f "$source_path"; fi
      if [[ -n "$key_backup" && -f "$key_backup" ]]; then cp -a "$key_backup" "$key_path" || true; else rm -f "$key_path"; fi
      return 1
    fi
    # Follow NVIDIA's official stable repository to the newest available toolkit
    # package set. LatticeVale does not request package downgrades; a locally newer package is
    # never intentionally forced backward by LatticeVale.
    if ! lv_apt_install -o DPkg::Lock::Timeout=60 -o Acquire::Retries=3 -o Acquire::http::Timeout=30 -o Acquire::https::Timeout=30 install -y --no-install-recommends \
      "${nvidia_toolkit_packages[@]}"; then
      if [[ -n "$source_backup" && -f "$source_backup" ]]; then cp -a "$source_backup" "$source_path" || true; else rm -f "$source_path"; fi
      if [[ -n "$key_backup" && -f "$key_backup" ]]; then cp -a "$key_backup" "$key_path" || true; else rm -f "$key_path"; fi
      return 1
    fi
  fi
  command -v nvidia-ctk >/dev/null 2>&1 || return 1
  nvidia-ctk runtime configure --runtime=docker && configured=true
  if [[ "$configured" == true ]]; then
    if [[ -d /run/systemd/system ]] && command -v systemctl >/dev/null 2>&1; then
      timeout --foreground --kill-after=10s 90s systemctl restart docker.service || true
    else
      timeout --foreground --kill-after=10s 90s service docker restart >/dev/null 2>&1 || true
    fi
    for _ in {1..30}; do timeout --foreground --kill-after=5s 15s docker info >/dev/null 2>&1 && break; sleep 1; done
    nvidia_runtime_ready && return 0
  fi
  echo 'WARNING: NVIDIA Docker runtime verification failed; restoring the previous Docker daemon configuration.' >&2
  if [[ "$daemon_existed" == true && -n "$daemon_backup" && -f "$daemon_backup" ]]; then cp -a "$daemon_backup" /etc/docker/daemon.json
  else rm -f /etc/docker/daemon.json
  fi
  if [[ -d /run/systemd/system ]] && command -v systemctl >/dev/null 2>&1; then
    timeout --foreground --kill-after=10s 90s systemctl restart docker.service >/dev/null 2>&1 || true
  else
    timeout --foreground --kill-after=10s 90s service docker restart >/dev/null 2>&1 || true
  fi
  for _ in {1..30}; do timeout --foreground --kill-after=5s 15s docker info >/dev/null 2>&1 && break; sleep 1; done
  return 1
}

if [[ "$local_ai_requested" == true && "$ollama_backend" == managed && "$ollama_acceleration" != cpu ]]; then
  if [[ "$ollama_acceleration" == nvidia ]]; then
    install_nvidia_container_toolkit_if_needed || { echo 'NVIDIA acceleration was explicitly selected but the NVIDIA Container Toolkit could not be configured/verified. No Linux NVIDIA display driver was installed. Fix Windows/WSL GPU support or rerun with Auto/CPU.' >&2; exit 5; }
  elif [[ "$ollama_acceleration" == amd ]]; then
    echo 'AMD/ROCm managed Ollama selected. Reusing the WSL-provided /dev/kfd + /dev/dri device path and the stable Ollama ROCm channel; LatticeVale does not install or replace the Windows/host display driver.'
  elif [[ "$ollama_acceleration" == vulkan ]]; then
    shopt -s nullglob; vulkan_nodes=(/dev/dri/renderD*); shopt -u nullglob
    (( ${#vulkan_nodes[@]} > 0 )) || { echo 'Vulkan acceleration was explicitly selected but WSL exposes no DRM render node under /dev/dri/renderD*.' >&2; exit 5; }
    echo 'Vulkan managed Ollama selected. LatticeVale passes the existing WSL DRM render devices to the standard stable Ollama channel and verifies real model offload before accepting the GPU policy.'
  elif [[ "$ollama_acceleration" == auto ]]; then
    if nvidia_smi_path >/dev/null 2>&1; then
      install_nvidia_container_toolkit_if_needed || echo 'WARNING: NVIDIA GPU was detected, but the Docker NVIDIA runtime could not be configured. Auto mode will fall back to another supported accelerator or CPU.' >&2
    fi
  fi
fi

# The installed controller is inspected BEFORE the new release files are staged.
# A 14.6.7 pre-patch controller knows --verify/--restore but not --prepare-repair.
# Preserve valid dynamic leases without forcing memory reductions on either path.
# In an invalid/uncertain old snapshot, defer to the staged controller's final
# bounded reconciliation rather than calling the old unsafe restoration path.
if [[ "$repair_run" == true && -f "$stack_dir/resource-burst-controller.py" && -f "$stack_dir/data/latticevale/resource-burst-state.json" ]]; then
  if [[ "$(docker inspect -f '{{.State.Running}}' hermes-agent 2>/dev/null || true)" != true ]]; then
    echo 'Pre-repair resource snapshot exists; live validation deferred while Hermes is stopped/unavailable. Saved allocation and recovery records are preserved for final reconciliation.'
  elif runuser -u "$linux_user" -- env HOME="$user_home" USER="$linux_user" DOCKER_HOST=unix:///var/run/docker.sock \
    python3 "$stack_dir/resource-burst-controller.py" --help 2>/dev/null | grep -q -- '--prepare-repair'; then
    runuser -u "$linux_user" -- env HOME="$user_home" USER="$linux_user" DOCKER_HOST=unix:///var/run/docker.sock \
      python3 "$stack_dir/resource-burst-controller.py" --prepare-repair --stack "$stack_dir" || \
      echo 'WARNING: Saved pre-repair resource snapshot exists but live validation/recovery did not converge (see controller reason above). Final reconciliation will verify CPU/RAM; snapshot existence is not in question.' >&2
  elif runuser -u "$linux_user" -- env HOME="$user_home" USER="$linux_user" DOCKER_HOST=unix:///var/run/docker.sock \
    python3 "$stack_dir/resource-burst-controller.py" --verify --stack "$stack_dir" >/dev/null 2>&1; then
    echo 'Existing pre-patch bounded resource leases verified; preserving allocations during upgrade.'
  else
    echo 'WARNING: Pre-patch resource snapshot is not verifiable; deferring changes until the upgraded controller checks owned live allocations.' >&2
  fi
fi

# A single root helper gives Windows auto-start and older non-systemd WSL2 builds the
# same reliable startup path. The user can also run it manually with sudo after wsl --shutdown.
printf -v stack_user_q '%q' "$linux_user"
printf -v stack_home_q '%q' "$user_home"
printf -v stack_dir_q '%q' "$stack_dir"
cat > /usr/local/sbin/hermes-stack-start <<EOF
#!/usr/bin/env bash
set -Eeuo pipefail
unset DOCKER_CONTEXT DOCKER_TLS DOCKER_TLS_VERIFY DOCKER_CERT_PATH DOCKER_API_VERSION
export DOCKER_HOST=unix:///var/run/docker.sock
stack_user=$stack_user_q
stack_home=$stack_home_q
stack_dir=$stack_dir_q
if ! timeout --foreground --kill-after=5s 15s docker info >/dev/null 2>&1; then
  if [[ -d /run/systemd/system ]] && command -v systemctl >/dev/null 2>&1; then
    timeout --foreground --kill-after=10s 90s systemctl start docker.service
  elif command -v service >/dev/null 2>&1; then
    timeout --foreground --kill-after=10s 90s service docker start >/dev/null 2>&1 || true
  fi
fi
for _ in {1..20}; do timeout --foreground --kill-after=5s 15s docker info >/dev/null 2>&1 && break; sleep 1; done
if ! timeout --foreground --kill-after=5s 15s docker info >/dev/null 2>&1; then
  nohup dockerd >/var/log/hermes-dockerd.log 2>&1 </dev/null &
  for _ in {1..30}; do timeout --foreground --kill-after=5s 15s docker info >/dev/null 2>&1 && break; sleep 1; done
fi
timeout --foreground --kill-after=5s 15s docker info >/dev/null 2>&1 || { echo 'Docker daemon could not be started.' >&2; exit 1; }
# Preserve explicit missing/stale-state handling under `set -Eeuo pipefail`: older
# helpers inspected these fields directly, and an absent state file must never abort
# before the authoritative policy-v9 refresh path gets a chance to regenerate it.
saved_version=''
saved_cpus=''
saved_mem=''
if [[ -s "\$stack_dir/.latticevale-resource-state" ]]; then
  saved_version="\$(sed -n 's/^POLICY_VERSION=//p' "\$stack_dir/.latticevale-resource-state" 2>/dev/null | head -n1 || true)"
  saved_cpus="\$(sed -n 's/^CPUS=//p' "\$stack_dir/.latticevale-resource-state" 2>/dev/null | head -n1 || true)"
  saved_mem="\$(sed -n 's/^MEM_MIB=//p' "\$stack_dir/.latticevale-resource-state" 2>/dev/null | head -n1 || true)"
fi
# Ask the stack-owned policy verifier to refresh on every startup path. The refresh
# subcommand is itself a no-op when policy v13 fingerprints already match, but it can
# detect hardware, profile/Kanban topology, installed Ollama artifact/context, and
# policy-revision changes without duplicating allocator logic in this root helper.
resource_limits_enabled="\$(python3 - "\$stack_dir/install-options.json" <<'PY_RESOURCE_ENABLED'
import json,sys
try:
    d=json.load(open(sys.argv[1],encoding='utf-8'))
    print('true' if d.get('containerResourceLimits') is True else 'false')
except Exception:
    print('false')
PY_RESOURCE_ENABLED
)"
if [[ "\$resource_limits_enabled" == true ]]; then
  runuser -u "\$stack_user" -- env HOME="\$stack_home" USER="\$stack_user" DOCKER_HOST=unix:///var/run/docker.sock \
    bash -c 'cd "\$1" && ./configure-stack.sh --refresh-resource-policy' bash "\$stack_dir" || { echo 'Could not refresh LatticeVale adaptive resource policy.' >&2; exit 1; }
fi
if [[ -s "\$stack_dir/.windows-native-info" ]]; then
  native_transport="\$(sed -n 's/^TRANSPORT=//p' "\$stack_dir/.windows-native-info" | head -n1 | tr -d '\r')"
  native_task="\$(sed -n 's/^BRIDGE_TASK_NAME=//p' "\$stack_dir/.windows-native-info" | head -n1 | tr -d '\r')"
  native_port="\$(sed -n 's/^BRIDGE_PORT=//p' "\$stack_dir/.windows-native-info" | head -n1 | tr -d '\r')"
  native_host_address="\$(sed -n 's/^HOST_ADDRESS=//p' "\$stack_dir/.windows-native-info" | head -n1 | tr -d '\r')"
  [[ -n "\$native_transport" ]] || native_transport=windows-gateway-relay
  [[ "\$native_port" =~ ^[0-9]+\$ ]] || { echo 'Native Windows Ollama bridge metadata is invalid; rerun the Windows installer.' >&2; exit 1; }
  case "\$native_transport" in
    wsl-localhost-relay|wsl-host-relay)
      rm -f "\$stack_dir/.native-ollama-relay.disabled"
      if [[ -d /run/systemd/system ]] && command -v systemctl >/dev/null 2>&1 && systemctl cat latticevale-native-ollama-relay.service >/dev/null 2>&1; then
        systemctl restart latticevale-native-ollama-relay.service >/dev/null 2>&1 || true
      fi
      runuser -u "\$stack_user" -- env HOME="\$stack_home" USER="\$stack_user" DOCKER_HOST=unix:///var/run/docker.sock \
        bash -c 'cd "\$1" && ./native-ollama-relay.sh start >/dev/null' bash "\$stack_dir" || { echo 'Could not start the supervised WSL-local native Ollama relay.' >&2; exit 1; }
      native_host="\$(runuser -u "\$stack_user" -- env HOME="\$stack_home" USER="\$stack_user" DOCKER_HOST=unix:///var/run/docker.sock \
        bash -c 'cd "\$1" && ./native-ollama-relay.sh host' bash "\$stack_dir")"
      ;;
    windows-gateway-relay)
      [[ -n "\$native_task" ]] || { echo 'Native Windows Ollama Windows-relay task metadata is invalid; rerun the Windows installer.' >&2; exit 1; }
      if command -v schtasks.exe >/dev/null 2>&1; then
        schtasks.exe /End /TN "\$native_task" >/dev/null 2>&1 || true
        sleep 1
        rm -f "\$stack_dir/.windows-native-host-ip"
        schtasks.exe /Run /TN "\$native_task" >/dev/null 2>&1 || { echo 'Could not start the LatticeVale native Windows Ollama bridge task.' >&2; exit 1; }
        for _ in {1..20}; do [[ -s "\$stack_dir/.windows-native-host-ip" ]] && break; sleep 0.25; done
      else
        echo 'Windows Task Scheduler interop is unavailable; native Windows Ollama cannot be linked from this WSL session.' >&2
        exit 1
      fi
      native_host="\$native_host_address"
      if [[ -s "\$stack_dir/.windows-native-host-ip" ]]; then
        refreshed_host="\$(head -n1 "\$stack_dir/.windows-native-host-ip" | tr -d '\r\n')"
        [[ "\$refreshed_host" =~ ^[0-9]+\.[0-9]+\.[0-9]+\.[0-9]+\$ ]] && native_host="\$refreshed_host"
      fi
      [[ "\$native_host" =~ ^[0-9]+\.[0-9]+\.[0-9]+\.[0-9]+\$ ]] || { echo 'Native Windows Ollama host-address metadata is invalid; rerun the Windows installer.' >&2; exit 1; }
      ;;
    *) echo "Unsupported native Windows Ollama transport '\$native_transport'; rerun the Windows installer." >&2; exit 1 ;;
  esac
  [[ -n "\$native_host" ]] || { echo 'Could not resolve a Docker-reachable host address for native Ollama.' >&2; exit 1; }
  python3 - "\$stack_dir/.env" "\$native_host" <<'PY_NATIVE_ENV'
from pathlib import Path
import sys
p=Path(sys.argv[1]); value=sys.argv[2]
lines=p.read_text(encoding='utf-8').splitlines() if p.exists() else []
out=[]; done=False
for line in lines:
    if line.startswith('WINDOWS_HOST_IP='):
        if not done: out.append('WINDOWS_HOST_IP='+value); done=True
    else: out.append(line)
if not done: out.append('WINDOWS_HOST_IP='+value)
p.write_text('\n'.join(out)+'\n',encoding='utf-8')
PY_NATIVE_ENV
  native_ready=false
  for _ in {1..30}; do
    if curl -fsS --noproxy '*' --connect-timeout 2 --max-time 4 "http://\${native_host}:\${native_port}/api/version" >/dev/null 2>&1; then native_ready=true; break; fi
    sleep 1
  done
  [[ "\$native_ready" == true ]] || { echo 'Native Windows Ollama relay did not become reachable from WSL.' >&2; exit 1; }
fi
started=false
for attempt in 1 2 3; do
  if runuser -u "\$stack_user" -- env -u DOCKER_CONTEXT -u DOCKER_TLS -u DOCKER_TLS_VERIFY -u DOCKER_CERT_PATH -u DOCKER_API_VERSION \
    DOCKER_HOST=unix:///var/run/docker.sock HOME="\$stack_home" USER="\$stack_user" \
    bash -c 'cd "\$1" && timeout --foreground --kill-after=10s 240s docker compose up -d --pull never --no-build' bash "\$stack_dir"; then
    started=true
    break
  fi
  echo "LatticeVale stack auto-start attempt \$attempt failed; retrying." >&2
  sleep 5
done
[[ "\$started" == true ]] || { echo 'LatticeVale stack could not be started after three attempts.' >&2; exit 1; }
directml_selected="\$(python3 - "\$stack_dir/install-options.json" <<'PY_DIRECTML_AUTOSTART'
import json,sys
try:
    d=json.load(open(sys.argv[1],encoding='utf-8'))
    active=(d.get('honcho') is True or d.get('hermesLocalAI') is True) and d.get('localTextBackend','ollama')=='directml'
    print('true' if active else 'false')
except Exception:
    print('false')
PY_DIRECTML_AUTOSTART
)"
if [[ "\$directml_selected" == true && -x "\$stack_dir/directml-gateway.sh" ]]; then
  if [[ -d /run/systemd/system ]] && command -v systemctl >/dev/null 2>&1 && systemctl cat latticevale-directml-gateway.service >/dev/null 2>&1; then
    systemctl restart latticevale-directml-gateway.service >/dev/null 2>&1 || true
  fi
  runuser -u "\$stack_user" -- env HOME="\$stack_home" USER="\$stack_user" DOCKER_HOST=unix:///var/run/docker.sock \
    bash -c 'cd "\$1" && ./directml-gateway.sh start >/dev/null' bash "\$stack_dir" || { echo 'Could not start the LatticeVale DirectML text gateway.' >&2; exit 1; }
fi
EOF
chmod 0755 /usr/local/sbin/hermes-stack-start

# When this WSL distro already runs systemd, let systemd supervise the WSL-local
# native Ollama relay. Do not enable systemd or alter /etc/wsl.conf here: systemd
# support is a distro/WSL policy choice. Non-systemd environments retain the
# relay helper's built-in watchdog fallback.
relay_unit=/etc/systemd/system/latticevale-native-ollama-relay.service
if [[ -d /run/systemd/system ]] && command -v systemctl >/dev/null 2>&1 && [[ "$ollama_backend" == windows-native ]] && [[ "$ollama_transport" == wsl-localhost-relay || "$ollama_transport" == wsl-host-relay ]]; then
  cat > "$relay_unit" <<EOF_RELAY_UNIT
[Unit]
Description=LatticeVale WSL-local native Ollama relay supervisor
After=docker.service network.target
Wants=docker.service
StartLimitIntervalSec=60
StartLimitBurst=10

[Service]
Type=simple
User=$linux_user
WorkingDirectory=$stack_dir
Environment=HOME=$user_home
Environment=DOCKER_HOST=unix:///var/run/docker.sock
ExecStart=/bin/bash $stack_dir/native-ollama-relay.sh supervise
Restart=on-failure
RestartSec=2s

[Install]
WantedBy=multi-user.target
EOF_RELAY_UNIT
  chmod 0644 "$relay_unit"
  systemctl daemon-reload >/dev/null 2>&1 || true
  systemctl enable latticevale-native-ollama-relay.service >/dev/null 2>&1 || true
elif [[ -f "$relay_unit" ]] && grep -Fq "$stack_dir/native-ollama-relay.sh" "$relay_unit" 2>/dev/null; then
  systemctl disable --now latticevale-native-ollama-relay.service >/dev/null 2>&1 || true
  rm -f "$relay_unit"
  systemctl daemon-reload >/dev/null 2>&1 || true
fi

# DirectML is a WSL-host process because DirectML exposes the Windows DX12 device to
# Linux user space rather than to the Docker Ollama path. Install an exact-owned systemd
# unit when systemd exists; enable it only when LatticeVale auto-start was requested.
directml_unit=/etc/systemd/system/latticevale-directml-gateway.service
if [[ -d /run/systemd/system ]] && command -v systemctl >/dev/null 2>&1 && [[ "$local_ai_requested" == true && "$local_text_backend" == directml ]]; then
  cat > "$directml_unit" <<EOF_DIRECTML_UNIT
[Unit]
Description=LatticeVale PyTorch DirectML text gateway supervisor
After=docker.service network.target
Wants=docker.service
StartLimitIntervalSec=60
StartLimitBurst=10

[Service]
Type=simple
User=$linux_user
WorkingDirectory=$stack_dir
Environment=HOME=$user_home
Environment=DOCKER_HOST=unix:///var/run/docker.sock
ExecStart=/bin/bash $stack_dir/directml-gateway.sh supervise
Restart=on-failure
RestartSec=3s

[Install]
WantedBy=multi-user.target
EOF_DIRECTML_UNIT
  chmod 0644 "$directml_unit"
  systemctl daemon-reload >/dev/null 2>&1 || true
  if [[ "$auto_start_requested" == true ]]; then
    systemctl enable latticevale-directml-gateway.service >/dev/null 2>&1 || true
  else
    systemctl disable latticevale-directml-gateway.service >/dev/null 2>&1 || true
  fi
elif [[ -f "$directml_unit" ]] && grep -Fq "$stack_dir/directml-gateway.sh" "$directml_unit" 2>/dev/null; then
  systemctl disable --now latticevale-directml-gateway.service >/dev/null 2>&1 || true
  rm -f "$directml_unit"
  systemctl daemon-reload >/dev/null 2>&1 || true
fi

# Unattended-upgrades integration was removed. Clean up only policy/state that
# older LatticeVale releases can prove they owned; leave Ubuntu/admin policy alone.
legacy_periodic=/etc/apt/apt.conf.d/20auto-upgrades
legacy_latticevale_periodic=/etc/apt/apt.conf.d/52hermes-unattended-upgrades
legacy_unattended_owned=false
legacy_expected="$(mktemp)"
cat > "$legacy_expected" <<'CFG'
APT::Periodic::Update-Package-Lists "1";
APT::Periodic::Unattended-Upgrade "1";
CFG
if [[ -f "$legacy_periodic" ]] && cmp -s "$legacy_periodic" "$legacy_expected"; then
  rm -f "$legacy_periodic"
  legacy_unattended_owned=true
fi
rm -f "$legacy_expected"
if [[ -f "$legacy_latticevale_periodic" ]] && grep -Fq 'Installer-owned policy' "$legacy_latticevale_periodic" 2>/dev/null; then
  rm -f "$legacy_latticevale_periodic"
  legacy_unattended_owned=true
fi
if [[ "$legacy_unattended_owned" == true ]] && [[ -d /run/systemd/system ]] && command -v systemctl >/dev/null 2>&1; then
  # Older LatticeVale releases explicitly enabled this unit. Undo that ownership
  # without uninstalling the distro package or touching unrelated APT configuration.
  systemctl disable --now unattended-upgrades >/dev/null 2>&1 || true
fi

if [[ "$repair_root_refresh_needed" == true ]]; then
  # Root package work is complete. Persist a tiny owner-writable handoff so the user-level
  # configure stage refreshes the selected current Compose images/builds before this
  # periodic maintenance cycle is considered complete. If a later stage is interrupted,
  # Resume / repair continues the image half without repeating completed root package work.
  printf 'POLICY_REVISION=%s\nINSTALLER_VERSION=%s\n' "$repair_refresh_revision" "$installer_version" > "$repair_refresh_pending_file"
  chown "$linux_uid:$linux_gid" "$repair_refresh_pending_file"
  chmod 0600 "$repair_refresh_pending_file"
  repair_refresh_pending=true
fi

# Repair only trees that are intentionally owned/written by the selected Ubuntu UID/GID.
# Never recursively chown database/model trees: Postgres and Ollama legitimately maintain
# container-owned files under data/synapse-db, data/honcho-db, and data/ollama.
repair_user_tree() {
  local rel="$1" path="$stack_dir/$1" item list_file metadata_error
  [[ -e "$path" || -L "$path" ]] || return 0
  if [[ -L "$path" ]]; then
    echo "Unsafe installer-owned path: '$path' is a symbolic link. Repair it manually before continuing." >&2
    return 1
  fi
  if mountpoint -q -- "$path" 2>/dev/null; then
    echo "Unsafe installer-owned path: '$path' is a mountpoint. LatticeVale will not recursively change ownership across an external mount." >&2
    return 1
  fi

  # Repair runs can execute while Hermes/QMD/log writers are still active. SQLite WAL/SHM
  # sidecars and rotated log files can legitimately disappear between directory enumeration
  # and metadata repair. A single recursive chown/chmod treats that harmless race as fatal
  # under `set -e`, which can abort an otherwise healthy Resume / repair. Snapshot the
  # current tree without crossing nested mounts, then tolerate a metadata-operation failure
  # only when the exact entry has actually vanished. Real permission/ownership failures on
  # entries that still exist remain fatal.
  list_file="$(mktemp)"
  if ! find -P "$path" -xdev -ignore_readdir_race -print0 > "$list_file"; then
    rm -f "$list_file"
    echo "Failed to enumerate installer-owned path '$path' for ownership repair." >&2
    return 1
  fi

  while IFS= read -r -d '' item; do
    metadata_error=""
    if ! metadata_error="$(chown -h "$linux_uid:$linux_gid" -- "$item" 2>&1)"; then
      if [[ ! -e "$item" && ! -L "$item" ]]; then
        continue
      fi
      rm -f "$list_file"
      echo "Failed to repair ownership for '$item': ${metadata_error:-unknown chown error}" >&2
      return 1
    fi

    # Do not chmod symlinks. With find -P they are never traversed, and skipping them avoids
    # changing a symlink target outside the managed tree.
    if [[ ! -L "$item" ]]; then
      metadata_error=""
      if ! metadata_error="$(chmod u+rwX -- "$item" 2>&1)"; then
        if [[ ! -e "$item" ]]; then
          continue
        fi
        rm -f "$list_file"
        echo "Failed to repair permissions for '$item': ${metadata_error:-unknown chmod error}" >&2
        return 1
      fi
    fi
  done < "$list_file"
  rm -f "$list_file"
}

install -d -m 0700 -o "$linux_uid" -g "$linux_gid" "$stack_dir"
for managed_parent in config data; do
  managed_path="$stack_dir/$managed_parent"
  if [[ -e "$managed_path" && -L "$managed_path" ]]; then
    echo "Unsafe installer $managed_parent path: '$managed_path' is a symbolic link." >&2
    exit 2
  fi
  if [[ -e "$managed_path" ]] && mountpoint -q -- "$managed_path" 2>/dev/null; then
    echo "Unsafe installer $managed_parent path: '$managed_path' is an external mountpoint. LatticeVale expects managed service state on the distro's Linux filesystem." >&2
    exit 2
  fi
done
unset managed_parent managed_path
install -d -m 0750 -o "$linux_uid" -g "$linux_gid" "$stack_dir/data"

for rel in backups secrets logs vendor data/hermes data/qmd data/directml data/synapse data/searxng-valkey data/honcho-redis; do
  repair_user_tree "$rel"
done
# User content is part of the selected stack and Hermes writes it as STACK_UID/GID.
# When native Windows Obsidian integration is selected, Docker mounts the Windows vault
# directly. Never recursively chown/chmod a host vault even if a stale external mount has
# somehow survived an interrupted older repair.
repair_user_tree workspace
if [[ "$obsidian_selected" != true ]]; then
  repair_user_tree vault
fi
# Honcho config is installer-authored and read-only in its container. SearXNG may create
# additional container-owned helper files, so normalize only the directory and settings.yml.
repair_user_tree config/honcho
install -d -m 0755 -o "$linux_uid" -g "$linux_gid" "$stack_dir/config" "$stack_dir/config/searxng"
install -d -m 0750 -o "$linux_uid" -g "$linux_gid" "$stack_dir/data/directml"
if [[ -f "$stack_dir/config/searxng/settings.yml" && ! -L "$stack_dir/config/searxng/settings.yml" ]]; then
  chown "$linux_uid:$linux_gid" "$stack_dir/config/searxng/settings.yml"
  chmod u+rw "$stack_dir/config/searxng/settings.yml"
fi

# Restore private modes without taking write access away from the selected owner.
if [[ -d "$stack_dir/secrets" ]]; then
  find -P "$stack_dir/secrets" -type d -exec chmod 0700 {} +
  find -P "$stack_dir/secrets" -type f -exec chmod 0600 {} +
fi
if [[ -d "$stack_dir/logs" ]]; then
  find -P "$stack_dir/logs" -type d -exec chmod 0700 {} +
  find -P "$stack_dir/logs" -type f -exec chmod 0600 {} +
fi
if [[ -d "$stack_dir/backups" ]]; then
  chmod -R u+rwX,go-rwx "$stack_dir/backups"
fi
[[ -d "$stack_dir/data/hermes" ]] && chmod 0700 "$stack_dir/data/hermes"
[[ -d "$stack_dir/data/synapse" ]] && chmod 0700 "$stack_dir/data/synapse"
[[ -d "$stack_dir/data/qmd" ]] && chmod 0750 "$stack_dir/data/qmd"

# Root-assisted recovery also normalizes installer metadata that a failed older build may
# have left root-owned. These files are intended to remain writable by the selected user.
for rel in .env .installer-state.json .install-info .configured .repair-package-refresh .repair-package-refresh-pending .matrix-info .matrix-configured .tailscale-info .windows-native-info .installer-managed-profiles install-options.json; do
  path="$stack_dir/$rel"
  if [[ -f "$path" && ! -L "$path" ]]; then
    chown "$linux_uid:$linux_gid" "$path"
    chmod u+rw "$path"
  fi
done
unset rel path

# The installer owns only these support files. Never recursively chown the whole stack on a
# rerun: Postgres/Synapse/Honcho database and Ollama model bind mounts stay container-owned.
# Refuse replacement symlinks before root writes installer-controlled files; otherwise a broken
# or hostile prior install could redirect a repair write outside the dedicated stack tree.
installer_owned_files=(
  compose.yaml Dockerfile.qmd Dockerfile.qmd.dockerignore compatibility.conf resource-burst-controller.py configure-stack.sh gateway-multiplex-verify.py gateway-park-policy.py manage.sh managed-upstreams.py latticevale_image_identity.py managed-plugins.py state-audit.py
  latticevale_readonly.py latticevale_arch.py hardware-capabilities.py backend-capabilities.py runtime-policy.py diagnostics.py repair-plan.py audit-free.py checkpoint-metadata.json
  qmd-index-cycle.sh native-ollama-relay.py native-ollama-relay.sh directml-gateway.py directml-gateway.sh directml-requirements.txt directml_context_qualification.py install-options.json
)
for rel in "${installer_owned_files[@]}"; do
  if [[ -L "$stack_dir/$rel" ]]; then
    echo "Unsafe installer-owned file: '$stack_dir/$rel' is a symbolic link. Replace it with a regular file or remove it before continuing." >&2
    exit 2
  fi
done
unset installer_owned_files rel

install -m 0644 -o "$linux_uid" -g "$linux_gid" \
  "$bundle_root/stack/compose.yaml" "$stack_dir/compose.yaml"
install -m 0644 -o "$linux_uid" -g "$linux_gid" \
  "$bundle_root/stack/Dockerfile.qmd" "$stack_dir/Dockerfile.qmd"
# A pre-existing custom ignore policy remains user-owned. A new managed build
# receives the minimal context; provenance checks exclude customized policies.
if [[ ! -e "$stack_dir/Dockerfile.qmd.dockerignore" ]]; then
install -m 0644 -o "$linux_uid" -g "$linux_gid" \
  "$bundle_root/stack/Dockerfile.qmd.dockerignore" "$stack_dir/Dockerfile.qmd.dockerignore"
elif ! cmp -s "$bundle_root/stack/Dockerfile.qmd.dockerignore" "$stack_dir/Dockerfile.qmd.dockerignore"; then
  echo 'Preserving existing custom QMD Dockerfile ignore policy; automatic managed-build provenance is unavailable for that policy.'
fi
install -m 0644 -o "$linux_uid" -g "$linux_gid" \
  "$bundle_root/compatibility.conf" "$stack_dir/compatibility.conf"
install -m 0644 -o "$linux_uid" -g "$linux_gid" \
  "$bundle_root/stack/latticevale_arch.py" "$stack_dir/latticevale_arch.py"
install -m 0755 -o "$linux_uid" -g "$linux_gid" \
  "$bundle_root/stack/hardware-capabilities.py" "$stack_dir/hardware-capabilities.py"
install -m 0755 -o "$linux_uid" -g "$linux_gid" \
  "$bundle_root/stack/backend-capabilities.py" "$stack_dir/backend-capabilities.py"
install -m 0755 -o "$linux_uid" -g "$linux_gid" \
  "$bundle_root/stack/runtime-policy.py" "$stack_dir/runtime-policy.py"
install -m 0755 -o "$linux_uid" -g "$linux_gid" \
  "$bundle_root/stack/resource-burst-controller.py" "$stack_dir/resource-burst-controller.py"
# Same-version policy fixes must reach the live stack even when Option 1's
# canonical resource fingerprint and prior checkpoints are already valid.
cmp -s "$bundle_root/stack/resource-burst-controller.py" "$stack_dir/resource-burst-controller.py" || {
  echo 'Installed resource controller does not match this installer source.' >&2
  exit 1
}
install -m 0755 -o "$linux_uid" -g "$linux_gid" \
  "$bundle_root/stack/diagnostics.py" "$stack_dir/diagnostics.py"
install -m 0755 -o "$linux_uid" -g "$linux_gid" \
  "$bundle_root/stack/configure-stack.sh" "$stack_dir/configure-stack.sh"
install -m 0755 -o "$linux_uid" -g "$linux_gid" \
  "$bundle_root/stack/gateway-multiplex-verify.py" "$stack_dir/gateway-multiplex-verify.py"
install -m 0755 -o "$linux_uid" -g "$linux_gid" \
  "$bundle_root/stack/gateway-park-policy.py" "$stack_dir/gateway-park-policy.py"
install -m 0755 -o "$linux_uid" -g "$linux_gid" \
  "$bundle_root/stack/manage.sh" "$stack_dir/manage.sh"
install -m 0755 -o "$linux_uid" -g "$linux_gid" \
  "$bundle_root/stack/managed-upstreams.py" "$stack_dir/managed-upstreams.py"
install -m 0644 -o "$linux_uid" -g "$linux_gid" \
  "$bundle_root/stack/latticevale_image_identity.py" "$stack_dir/latticevale_image_identity.py"
install -m 0755 -o "$linux_uid" -g "$linux_gid" \
  "$bundle_root/stack/managed-plugins.py" "$stack_dir/managed-plugins.py"
install -m 0755 -o "$linux_uid" -g "$linux_gid" \
  "$bundle_root/stack/state-audit.py" "$stack_dir/state-audit.py"
install -m 0644 -o "$linux_uid" -g "$linux_gid" \
  "$bundle_root/stack/latticevale_readonly.py" "$stack_dir/latticevale_readonly.py"
install -m 0755 -o "$linux_uid" -g "$linux_gid" \
  "$bundle_root/stack/repair-plan.py" "$stack_dir/repair-plan.py"
install -m 0755 -o "$linux_uid" -g "$linux_gid" \
  "$bundle_root/stack/audit-free.py" "$stack_dir/audit-free.py"
install -m 0644 -o "$linux_uid" -g "$linux_gid" \
  "$bundle_root/stack/checkpoint-metadata.json" "$stack_dir/checkpoint-metadata.json"
install -m 0755 -o "$linux_uid" -g "$linux_gid" \
  "$bundle_root/stack/qmd-index-cycle.sh" "$stack_dir/qmd-index-cycle.sh"
install -m 0755 -o "$linux_uid" -g "$linux_gid" \
  "$bundle_root/stack/native-ollama-relay.py" "$stack_dir/native-ollama-relay.py"
install -m 0755 -o "$linux_uid" -g "$linux_gid" \
  "$bundle_root/stack/native-ollama-relay.sh" "$stack_dir/native-ollama-relay.sh"
install -m 0755 -o "$linux_uid" -g "$linux_gid" \
  "$bundle_root/stack/directml-gateway.py" "$stack_dir/directml-gateway.py"
install -m 0755 -o "$linux_uid" -g "$linux_gid" \
  "$bundle_root/stack/directml-gateway.sh" "$stack_dir/directml-gateway.sh"
install -m 0644 -o "$linux_uid" -g "$linux_gid" \
  "$bundle_root/stack/directml-requirements.txt" "$stack_dir/directml-requirements.txt"
install -m 0644 -o "$linux_uid" -g "$linux_gid" \
  "$bundle_root/stack/directml_context_qualification.py" "$stack_dir/directml_context_qualification.py"
install -m 0600 -o "$linux_uid" -g "$linux_gid" "$tmp_options" "$stack_dir/install-options.json"
install -d -m 0750 -o "$linux_uid" -g "$linux_gid" "$stack_dir/data/latticevale"
install -m 0600 -o "$linux_uid" -g "$linux_gid" "$tmp_windows_hardware" "$stack_dir/data/latticevale/windows-hardware.json"
rm -f "$tmp_options" "$tmp_windows_hardware"
# Keep the EXIT handler through configuration and scheduler reconciliation.

# Fail early with a useful path instead of letting a later Python/Docker command surface an
# opaque EACCES. Only paths that the selected user/UID-mapped containers are expected to
# write are tested; database/model paths owned by their containers are intentionally absent.
verify_write_dirs=(
  "$stack_dir" "$stack_dir/data" "$stack_dir/config" "$stack_dir/config/searxng"
  "$stack_dir/backups" "$stack_dir/secrets" "$stack_dir/logs" "$stack_dir/vendor"
  "$stack_dir/workspace" "$stack_dir/data/hermes" "$stack_dir/data/qmd" "$stack_dir/data/directml" "$stack_dir/data/latticevale"
  "$stack_dir/data/qmd/config" "$stack_dir/data/qmd/cache" "$stack_dir/data/synapse"
  "$stack_dir/data/searxng-valkey" "$stack_dir/data/honcho-redis"
)
[[ "$obsidian_selected" == true ]] || verify_write_dirs+=("$stack_dir/vault")
verify_write_files=(
  "$stack_dir/compose.yaml" "$stack_dir/Dockerfile.qmd" "$stack_dir/compatibility.conf"
  "$stack_dir/configure-stack.sh" "$stack_dir/gateway-multiplex-verify.py" "$stack_dir/gateway-park-policy.py" "$stack_dir/manage.sh" "$stack_dir/managed-upstreams.py" "$stack_dir/latticevale_image_identity.py" "$stack_dir/managed-plugins.py" "$stack_dir/state-audit.py"
  "$stack_dir/latticevale_readonly.py" "$stack_dir/latticevale_arch.py" "$stack_dir/resource-burst-controller.py" "$stack_dir/hardware-capabilities.py" "$stack_dir/backend-capabilities.py" "$stack_dir/runtime-policy.py" "$stack_dir/diagnostics.py" "$stack_dir/repair-plan.py" "$stack_dir/audit-free.py" "$stack_dir/checkpoint-metadata.json"
  "$stack_dir/qmd-index-cycle.sh" "$stack_dir/native-ollama-relay.py" "$stack_dir/native-ollama-relay.sh" "$stack_dir/directml-gateway.py" "$stack_dir/directml-gateway.sh" "$stack_dir/directml-requirements.txt" "$stack_dir/directml_context_qualification.py" "$stack_dir/install-options.json" "$stack_dir/.env"
  "$stack_dir/.repair-package-refresh" "$stack_dir/.repair-package-refresh-pending"
  "$stack_dir/.installer-state.json" "$stack_dir/.install-info" "$stack_dir/.configured"
  "$stack_dir/.matrix-info" "$stack_dir/.matrix-configured" "$stack_dir/.tailscale-info" "$stack_dir/.windows-native-info"
  "$stack_dir/.installer-managed-profiles" "$stack_dir/.installer-owned-gateway-parks.json" "$stack_dir/data/latticevale/windows-hardware.json" "$stack_dir/data/latticevale/hardware-capabilities.json" "$stack_dir/data/latticevale/backend-capabilities.json" "$stack_dir/data/latticevale/runtime-policy.json" "$stack_dir/data/latticevale/backend-health.json" "$stack_dir/data/hermes/config.yaml"
  "$stack_dir/data/hermes/.env"
)
verify_selected_user_writable() {
  runuser -u "$linux_user" -- env HOME="$user_home" USER="$linux_user" python3 - \
    "${#verify_write_dirs[@]}" "${verify_write_dirs[@]}" "${verify_write_files[@]}" <<'PY_WRITABLE'
import os,sys
ndir=int(sys.argv[1])
dirs=sys.argv[2:2+ndir]
files=sys.argv[2+ndir:]
bad=[]
for raw in dirs:
    if not os.path.exists(raw):
        continue
    if os.path.islink(raw) or not os.path.isdir(raw) or not os.access(raw, os.W_OK | os.X_OK):
        bad.append(raw)
for raw in files:
    if not os.path.exists(raw):
        continue
    if os.path.islink(raw) or not os.path.isfile(raw) or not os.access(raw, os.W_OK):
        bad.append(raw)
if bad:
    print('Selected Ubuntu user cannot write required installer paths:', file=sys.stderr)
    for path in bad:
        print('  - '+path, file=sys.stderr)
    raise SystemExit(1)
PY_WRITABLE
}

verify_selected_user_writable

# Already-authorized root bootstrap can measure container-owned directories
# without changing permissions. Execute only the private staged bundle source,
# never the user-writable installed copy. Ordinary audits remain unprivileged.
if [[ "$repair_run" == true ]]; then
  python3 -I -B "$bundle_root/stack/state-audit.py" --storage-only --storage-owner-uid "$linux_uid" --stack "$stack_dir" || true
fi

if [[ "$repair_refresh_pending" == true ]]; then
  # An interrupted explicit/full refresh must finish under its original contract.
  scoped_search_images=none
fi
if [[ "$scoped_search_images" == none ]]; then
  runuser --pty -u "$linux_user" -- env HOME="$user_home" USER="$linux_user" LATTICEVALE_INSTALLER_RUN_ID="$installer_run_id" bash "$stack_dir/configure-stack.sh"
else
  runuser --pty -u "$linux_user" -- env HOME="$user_home" USER="$linux_user" LATTICEVALE_INSTALLER_RUN_ID="$installer_run_id" LATTICEVALE_SCOPED_SEARCH_IMAGES="$scoped_search_images" bash "$stack_dir/configure-stack.sh"
fi

# Run the optional controller as the normal WSL user, never as root or inside
# an application container. When unavailable, the static resource plan survives.
if [[ -d /run/systemd/system ]] && command -v systemctl >/dev/null 2>&1 \
   && [[ "$linux_user" =~ ^[a-z_][a-z0-9_-]*$ && "$stack_dir" =~ ^/[a-zA-Z0-9/_-]+$ ]]; then
  # Ask the same stack-owned, read-only resolved-Compose checker that guards
  # runtime borrowing. Image-only Hermes overrides are safe; any other
  # override, Compose failure, or missing controller leaves static limits on.
  if [[ "$(python3 - "$stack_dir/install-options.json" <<'PY_BURST_ENABLED'
import json,sys
try: print('true' if json.load(open(sys.argv[1])).get('containerResourceLimits') is True else 'false')
except Exception: print('false')
PY_BURST_ENABLED
)" == true ]] && runuser -u "$linux_user" -- /usr/bin/python3 \
      "$stack_dir/resource-burst-controller.py" --check-override --stack "$stack_dir" >/dev/null 2>&1; then
    cat > /etc/systemd/system/latticevale-resource-burst.service <<EOF_BURST_SERVICE
[Unit]
Description=LatticeVale bounded resource-burst controller
After=docker.service
Wants=docker.service
[Service]
Type=oneshot
User=$linux_user
WorkingDirectory=$stack_dir
Environment=PYTHONDONTWRITEBYTECODE=1
Environment=DOCKER_HOST=unix:///var/run/docker.sock
ExecStart=/usr/bin/python3 $stack_dir/resource-burst-controller.py --stack $stack_dir
TimeoutStartSec=5min
NoNewPrivileges=true
PrivateTmp=true
EOF_BURST_SERVICE
    cat > /etc/systemd/system/latticevale-resource-burst.timer <<'EOF_BURST_TIMER'
[Unit]
Description=LatticeVale bounded resource-burst scheduling
[Timer]
OnBootSec=1min
OnUnitInactiveSec=25s
AccuracySec=5s
[Install]
WantedBy=timers.target
EOF_BURST_TIMER
    chmod 0644 /etc/systemd/system/latticevale-resource-burst.{service,timer}
    systemctl daemon-reload
    systemctl enable --now latticevale-resource-burst.timer >/dev/null 2>&1 || \
      echo 'Resource burst timer unavailable; static Compose resource safety remains active.' >&2
  else
    systemctl disable --now latticevale-resource-burst.timer >/dev/null 2>&1 || true
  fi
else
  echo 'Resource burst controller scheduling unavailable; static Compose resource safety remains active.'
fi

burst_timer_suspended=false

# A container entrypoint must not be allowed to make a successful fresh install unrepairable.
# Reclaim only the roots/files that LatticeVale deliberately owns after the services have started.
# Database/model trees (synapse-db, honcho-db, ollama) remain container-owned and are excluded.
for path in "${verify_write_dirs[@]}"; do
  [[ -d "$path" && ! -L "$path" ]] || continue
  chown "$linux_uid:$linux_gid" "$path"
  chmod u+rwx "$path"
done
for path in "${verify_write_files[@]}"; do
  [[ -f "$path" && ! -L "$path" ]] || continue
  chown "$linux_uid:$linux_gid" "$path"
  chmod u+rw "$path"
done
# SearXNG historically defaults to taking ownership of /etc/searxng. Compose now disables
# that behavior, and this one-time post-service reconciliation repairs older partial installs.
if [[ -f "$stack_dir/config/searxng/settings.yml" && ! -L "$stack_dir/config/searxng/settings.yml" ]]; then
  chown "$linux_uid:$linux_gid" "$stack_dir/config/searxng/settings.yml"
  chmod u+rw "$stack_dir/config/searxng/settings.yml"
fi
verify_selected_user_writable
unset verify_write_dirs verify_write_files

echo "Docker and the LatticeVale stack are installed at $stack_dir."
