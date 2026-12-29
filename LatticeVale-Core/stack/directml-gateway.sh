#!/usr/bin/env bash
set -Eeuo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")"

state_dir=data/directml
venv="$state_dir/venv"
hf_cache="$state_dir/hf-cache"
requirements=./directml-requirements.txt
requirements_hash="$state_dir/requirements.sha256"
deps_failed="$state_dir/dependencies.failed"
force_fallback_file="$state_dir/force-fallback"
last_backend="$state_dir/last-backend"
pid_file=.directml-gateway.pid
supervisor_pid_file=.directml-gateway-supervisor.pid
disabled_file=.directml-gateway.disabled
log_file=logs/directml-gateway.log
service_name=latticevale-directml-gateway.service

opt_text() { jq -r ".${1} // empty" install-options.json; }
opt_port() { local key="$1" default="$2" v; v="$(jq -r --arg k "$key" --argjson d "$default" '.[$k] // $d' install-options.json)"; [[ "$v" =~ ^[0-9]+$ && "$v" -ge 1 && "$v" -le 65535 ]] || v="$default"; printf '%s' "$v"; }
local_text_backend() { local v; v="$(opt_text localTextBackend)"; [[ "$v" == ollama || "$v" == directml ]] || v=ollama; printf '%s' "$v"; }
gpu_acceleration_enabled() { jq -e '(.useGpuAcceleration == null or .useGpuAcceleration == true)' install-options.json >/dev/null 2>&1; }
directml_fallback_policy() {
  local v b
  v="$(opt_text directmlFallbackPolicy)"
  if [[ "$v" != managed && "$v" != windows-native && "$v" != none ]]; then
    b="$(opt_text ollamaBackend)"; [[ "$b" == windows-native ]] && v=windows-native || v=managed
  fi
  printf '%s' "$v"
}
text_fallback_enabled() { [[ "$(directml_fallback_policy)" != none ]]; }
directml_selected() { gpu_acceleration_enabled && [[ "$(local_text_backend)" == directml ]] && [[ "$(jq -r '(.honcho // false) or (.hermesLocalAI // false)' install-options.json)" == true ]]; }
port() { opt_port directmlPort 11436; }
directml_bearer_token() {
  # This file is created by the installer; missing/invalid tokens fail closed.
  local token file=secrets/directml-gateway.env
  [[ -f "$file" && ! -L "$file" ]] || { echo 'DirectML token missing; run Resume / repair.' >&2; return 1; }
  token="$(sed -n 's/^LATTICEVALE_DIRECTML_BEARER_TOKEN=//p' "$file")" || return 1
  [[ "$token" =~ ^[0-9a-f]{64}$ ]] || { echo 'Invalid DirectML token; run Resume / repair.' >&2; return 1; }
  printf '%s' "$token"
}
directml_curl_auth_config() {
  # Curl reads the secret header from a pipe, never from its process argv.
  local token
  token="$(directml_bearer_token)" || return 1
  printf 'header = "Authorization: Bearer %s"\n' "$token"
}
model() { local v; v="$(opt_text directmlTextModel)"; [[ -n "$v" ]] || v='Qwen/Qwen2.5-1.5B-Instruct'; printf '%s' "$v"; }
fallback_model() { local v; v="$(opt_text localTextModel)"; [[ -n "$v" ]] || v='qwen3.5:4b'; printf '%s' "$v"; }
ollama_backend() { local v; v="$(directml_fallback_policy)"; [[ "$v" == managed || "$v" == windows-native ]] || v=managed; printf '%s' "$v"; }
adapter_name() {
  local v
  v="$(jq -r '.adapterSelection.selected.name // empty' data/latticevale/backend-capabilities.json 2>/dev/null || true)"
  [[ -n "$v" ]] || v="$(opt_text directmlAdapterName)"
  printf '%s' "$v"
}
gpu_vendor() {
  local v
  v="$(jq -r '.adapterSelection.selected.vendor // empty' data/latticevale/backend-capabilities.json 2>/dev/null || true)"
  [[ -n "$v" ]] || v="$(opt_text directmlGpuVendor)"
  [[ "$v" == amd || "$v" == nvidia || "$v" == intel || "$v" == qualcomm || "$v" == other ]] || v=''
  printf '%s' "$v"
}
declared_vram_mib() {
  local v=0
  if [[ -s data/latticevale/backend-capabilities.json && ! -L data/latticevale/backend-capabilities.json ]]; then
    v="$(jq -r '.adapterSelection.selected.directmlAdmission.capacityMiB // 0' data/latticevale/backend-capabilities.json 2>/dev/null || printf 0)"
  fi
  # Migration compatibility only: older 14.5.x stacks stored a selected-adapter
  # value in install-options.json. New 14.6 runtime admission uses derived state.
  if [[ ! "$v" =~ ^[0-9]+$ || "$v" -le 0 ]]; then
    v="$(jq -r '.directmlVramMiB // 0' install-options.json 2>/dev/null || printf 0)"
  fi
  [[ "$v" =~ ^[0-9]+$ && "$v" -ge 0 && "$v" -le 1048576 ]] || v=0
  printf '%s' "$v"
}
declared_vram_source() {
  local v legacy_v
  v="$(jq -r '.adapterSelection.selected.directmlAdmission.source // empty' data/latticevale/backend-capabilities.json 2>/dev/null || true)"
  if [[ -z "$v" ]]; then
    legacy_v="$(jq -r '.directmlVramMiB // 0' install-options.json 2>/dev/null || printf 0)"
    if [[ "$legacy_v" =~ ^[0-9]+$ && "$legacy_v" -ge 256 ]]; then
      v=legacy-install-options
    else
      v=unavailable
    fi
  fi
  printf '%s' "$v"
}
declared_vram_confidence() {
  local v legacy_v
  v="$(jq -r '.adapterSelection.selected.directmlAdmission.confidence // empty' data/latticevale/backend-capabilities.json 2>/dev/null || true)"
  if [[ -z "$v" ]]; then
    legacy_v="$(jq -r '.directmlVramMiB // 0' install-options.json 2>/dev/null || printf 0)"
    if [[ "$legacy_v" =~ ^[0-9]+$ && "$legacy_v" -ge 256 ]]; then
      v=legacy
    else
      v=none
    fi
  fi
  printf '%s' "$v"
}
directml_env_adapter() { adapter_name; }

log_msg() {
  mkdir -p logs
  printf '%s %s\n' "$(date '+%Y-%m-%d %H:%M:%S')" "$*" >>"$log_file"
}

docker_host_gateway_ip() {
  local ip
  ip="$(docker network inspect bridge --format '{{(index .IPAM.Config 0).Gateway}}' 2>/dev/null | head -n1 | tr -d '\r' || true)"
  [[ "$ip" =~ ^[0-9]+\.[0-9]+\.[0-9]+\.[0-9]+$ ]] || return 1
  case "$ip" in 127.*|169.254.*|0.0.0.0) return 1;; esac
  printf '%s' "$ip"
}

native_fallback_url() {
  text_fallback_enabled || return 0
  [[ "$(ollama_backend)" == windows-native ]] || return 0
  [[ -x ./native-ollama-relay.sh ]] || return 1
  local base
  base="$(./native-ollama-relay.sh base-url 2>/dev/null || true)"
  [[ -n "$base" ]] || return 1
  printf '%s/v1' "${base%/}"
}

candidate_selected() { [[ "$(model)" == Qwen/Qwen3.5-0.8B ]]; }
candidate_root="$state_dir/qualification-qwen35-v510"
candidate_transformers=5.10.2
candidate_venv="$candidate_root/venv-$candidate_transformers"
candidate_percent() {
  local value
  value="$(sed -n 's/^DIRECTML_VRAM_LIMIT_PCT=//p' .env 2>/dev/null | head -n1 || true)"
  [[ "$value" =~ ^[0-9]+$ ]] || value=75
  printf '%s' "$value"
}
candidate_receipt_valid() {
  [[ ! -L "$candidate_venv" && -x "$candidate_venv/bin/python" ]] || return 1
  python3 -B - "$(candidate_percent)" <<'PY_RECEIPT'
from pathlib import Path
from directml_context_qualification import read_receipt
import sys
try: read_receipt(Path.cwd(), int(sys.argv[1]))
except (OSError, ValueError, TypeError, KeyError):
    raise SystemExit(1)
PY_RECEIPT
}
candidate_environment_valid() {
  candidate_receipt_valid || return 1
  timeout --kill-after=3s 60s "$candidate_venv/bin/python" -B - <<'PY_CANDIDATE_RUNTIME'
from directml_context_qualification import runtime_imports
import torch, transformers
runtime_imports(torch, transformers)
PY_CANDIDATE_RUNTIME
}
python_bin() {
  if candidate_selected; then
    candidate_receipt_valid || { echo 'DirectML candidate receipt missing or stale; run installer repair.' >&2; return 1; }
    printf '%s' "$candidate_venv/bin/python"
    return 0
  fi
  [[ -x "$venv/bin/python" ]] && { printf '%s' "$venv/bin/python"; return; }
  command -v python3
}

requirements_digest() { sha256sum "$requirements" | awk '{print $1}'; }

# WSL's D3D12 translation layer chooses the exposed adapter before torch-directml
# imports.  Saving an adapter in Python alone is therefore too late on multi-GPU
# systems.  Microsoft documents MESA_D3D12_DEFAULT_ADAPTER_NAME for this purpose.
directml_runtime_fingerprint() {
  local material='' p
  material="kernel=$(uname -r 2>/dev/null || true)|hardware=$(jq -r '.hardwareFingerprint // empty' data/latticevale/hardware-capabilities.json 2>/dev/null || true)|backend=$(jq -r '.backendFingerprint // empty' data/latticevale/backend-capabilities.json 2>/dev/null || true)|adapter=$(adapter_name)|vendor=$(gpu_vendor)|vram=$(declared_vram_mib)|vram_source=$(declared_vram_source)|req=$(requirements_digest 2>/dev/null || true)"
  for p in /dev/dxg /usr/lib/wsl/lib/libd3d12.so /usr/lib/wsl/lib/libd3d12core.so /usr/lib/wsl/lib/libdxcore.so; do
    if [[ -e "$p" ]]; then
      material+="|$p=$(stat -Lc '%t:%T:%s:%Y' "$p" 2>/dev/null || true)"
    else
      material+="|$p=missing"
    fi
  done
  printf '%s' "$material" | sha256sum | awk '{print $1}'
}

write_force_fallback() {
  local reason="$1" fp
  if ! text_fallback_enabled; then
    rm -f "$force_fallback_file"
    log_msg "refusing forced Ollama fallback marker because directmlFallbackPolicy=none: $reason"
    return 1
  fi
  fp="$(directml_runtime_fingerprint 2>/dev/null || true)"
  {
    printf 'VERSION=14.6.5\n'
    printf 'TIME=%s\n' "$(date --iso-8601=seconds)"
    printf 'FINGERPRINT=%s\n' "$fp"
    printf 'REASON=%s\n' "$reason"
  } >"$force_fallback_file"
  chmod 0600 "$force_fallback_file" 2>/dev/null || true
}

reconcile_force_fallback() {
  if ! text_fallback_enabled; then
    [[ -e "$force_fallback_file" ]] && log_msg 'removing legacy force-fallback marker because directmlFallbackPolicy=none'
    rm -f "$force_fallback_file"
    return 0
  fi
  [[ -s "$force_fallback_file" && ! -L "$force_fallback_file" ]] || return 0
  local saved current marker_version
  marker_version="$(sed -n 's/^VERSION=//p' "$force_fallback_file" 2>/dev/null | head -n1)"
  saved="$(sed -n 's/^FINGERPRINT=//p' "$force_fallback_file" 2>/dev/null | head -n1)"
  current="$(directml_runtime_fingerprint 2>/dev/null || true)"
  # v14.5.46 markers carried no fingerprint.  Retry once after upgrading to the
  # corrected adapter-selection/runtime fingerprint implementation.  Thereafter
  # retry automatically only when the relevant WSL GPU/runtime shape changes.
  if [[ "$marker_version" != 14.6.5 || -z "$saved" || ( -n "$current" && "$saved" != "$current" ) ]]; then
    log_msg 'DirectML runtime fingerprint changed (or legacy fallback marker found); clearing fallback marker for one fresh hardware probe'
    rm -f "$force_fallback_file"
  fi
}

install_dependencies() {
  directml_selected || return 0
  if candidate_selected; then
    candidate_environment_valid || { echo 'Qualified DirectML environment invalid; rerun installer qualification.' >&2; return 1; }
    rm -f "$force_fallback_file"
    return 0
  fi
  mkdir -p "$state_dir" "$hf_cache" logs
  [[ -f "$requirements" ]] || { echo 'DirectML requirements file is missing; rerun the Windows installer and choose Resume / repair.' >&2; return 1; }
  if [[ ! -x "$venv/bin/python" ]]; then
    rm -rf "$venv"
    if ! python3 -m venv "$venv"; then
      echo 'WARNING: Could not create the isolated DirectML Python venv; repair will retry.' >&2
      printf '%s\n' 'python3 -m venv failed' >"$deps_failed"
      text_fallback_enabled && return 0 || return 1
    fi
  fi
  local wanted current='' rebuild=false
  wanted="$(requirements_digest)"
  [[ -r "$requirements_hash" ]] && current="$(cat "$requirements_hash" 2>/dev/null || true)"

  # v14.5.3 used the default Linux PyTorch wheel, which can pull CUDA/NVIDIA
  # runtime packages even on AMD/Intel DirectML systems. The DirectML venv is
  # installer-owned, so repair may safely rebuild only this venv when that stale
  # dependency shape is detected.
  if env MESA_D3D12_DEFAULT_ADAPTER_NAME="$(directml_env_adapter)" "$venv/bin/python" - <<'PY_DML_ENV_SHAPE' >/dev/null 2>&1
import importlib.metadata as md
try:
    import torch
except Exception:
    raise SystemExit(1)
version=str(torch.__version__).lower()
if '+cpu' not in version:
    raise SystemExit(1)
if any((d.metadata.get('Name') or '').lower().startswith('nvidia-') for d in md.distributions()):
    raise SystemExit(1)
PY_DML_ENV_SHAPE
  then
    :
  else
    rebuild=true
  fi
  if [[ "$rebuild" == true ]]; then
    echo 'Replacing the old DirectML Python environment with the vendor-neutral CPU PyTorch base (DirectML still performs GPU execution).'
    rm -rf "$venv"
    python3 -m venv "$venv" || { printf '%s\n' 'python3 -m venv failed during DirectML dependency migration' >"$deps_failed"; text_fallback_enabled && return 0 || return 1; }
    current=''
  fi

  if [[ "$current" == "$wanted" ]] && env MESA_D3D12_DEFAULT_ADAPTER_NAME="$(directml_env_adapter)" "$venv/bin/python" - <<'PY_PROBE_DEPS' >/dev/null 2>&1
import importlib.metadata as md
import torch,torch_directml,transformers
assert '+cpu' in str(torch.__version__).lower()
assert not any((d.metadata.get('Name') or '').lower().startswith('nvidia-') for d in md.distributions())
x=(torch.tensor([1.0]).to(torch_directml.device())+2.0).cpu().item()
raise SystemExit(0 if abs(float(x)-3.0)<0.001 else 1)
PY_PROBE_DEPS
  then
    rm -f "$deps_failed"
    echo 'DirectML Python environment already satisfies the pinned vendor-neutral compatibility set.'
    return 0
  fi

  echo 'Installing/updating the isolated PyTorch DirectML compatibility environment...'
  # DirectML is the GPU backend. Install the CPU-only PyTorch base deliberately so
  # pip cannot drag CUDA/NVIDIA wheels into AMD/Intel/Qualcomm DirectML installs.
  if timeout --foreground --kill-after=20s 1800s "$venv/bin/python" -m pip install --disable-pip-version-check --upgrade 'pip<26' >/dev/null 2>&1 && \
     timeout --foreground --kill-after=30s 3600s "$venv/bin/python" -m pip install --disable-pip-version-check --index-url https://download.pytorch.org/whl/cpu 'torch==2.4.1+cpu' 'torchvision==0.19.1+cpu' && \
     timeout --foreground --kill-after=30s 1800s "$venv/bin/python" -m pip install --disable-pip-version-check -r "$requirements" && \
     timeout --foreground --kill-after=30s 1800s "$venv/bin/python" -m pip install --disable-pip-version-check --no-deps 'torch-directml==0.2.5.dev240914'; then
    if env MESA_D3D12_DEFAULT_ADAPTER_NAME="$(directml_env_adapter)" "$venv/bin/python" - <<'PY_VERIFY_DML'
import importlib.metadata as md
import torch,torch_directml,transformers
bad=sorted((d.metadata.get('Name') or '') for d in md.distributions() if (d.metadata.get('Name') or '').lower().startswith('nvidia-'))
if bad:
    raise SystemExit('unexpected NVIDIA packages in DirectML venv: '+','.join(bad))
if '+cpu' not in str(torch.__version__).lower():
    raise SystemExit(f'DirectML venv expected CPU PyTorch base but found torch={torch.__version__}')
x=(torch.tensor([1.0]).to(torch_directml.device())+2.0).cpu().item()
print(f'DirectML tensor probe passed: torch={torch.__version__}; transformers={transformers.__version__}; device={torch_directml.device()}; result={x}')
raise SystemExit(0 if abs(float(x)-3.0)<0.001 else 1)
PY_VERIFY_DML
    then
      printf '%s\n' "$wanted" >"$requirements_hash"
      rm -f "$deps_failed" "$force_fallback_file"
      return 0
    fi
  fi
  rm -f "$requirements_hash"
  printf '%s\n' 'Pinned vendor-neutral DirectML dependency installation or tensor probe failed.' >"$deps_failed"
  if text_fallback_enabled; then
    echo 'WARNING: PyTorch DirectML could not be activated. LatticeVale will use the selected Ollama fallback; Resume / repair will retry DirectML installation.' >&2
    return 0
  fi
  echo 'ERROR: PyTorch DirectML could not be activated and Ollama text fallback is disabled; failing closed.' >&2
  return 1
}

owned_worker_pid() {
  [[ -s "$pid_file" ]] || return 1
  local pid cmdline
  pid="$(cat "$pid_file" 2>/dev/null || true)"
  [[ "$pid" =~ ^[0-9]+$ && -r "/proc/$pid/cmdline" ]] || return 1
  cmdline="$(tr '\0' ' ' <"/proc/$pid/cmdline" 2>/dev/null || true)"
  [[ "$cmdline" == *"$PWD/directml-gateway.py"* ]] || return 1
  kill -0 "$pid" 2>/dev/null || return 1
  printf '%s' "$pid"
}

owned_supervisor_pid() {
  [[ -s "$supervisor_pid_file" ]] || return 1
  local pid cmdline
  pid="$(cat "$supervisor_pid_file" 2>/dev/null || true)"
  [[ "$pid" =~ ^[0-9]+$ && -r "/proc/$pid/cmdline" ]] || return 1
  cmdline="$(tr '\0' ' ' <"/proc/$pid/cmdline" 2>/dev/null || true)"
  [[ "$cmdline" == *"directml-gateway.sh"* && "$cmdline" == *"supervise"* ]] || return 1
  kill -0 "$pid" 2>/dev/null || return 1
  printf '%s' "$pid"
}

stop_worker() {
  local pid=''
  if pid="$(owned_worker_pid 2>/dev/null)"; then
    kill -TERM "$pid" 2>/dev/null || true
    for _ in $(seq 1 40); do kill -0 "$pid" 2>/dev/null || break; sleep 0.1; done
    kill -9 "$pid" 2>/dev/null || true
  fi
  rm -f "$pid_file"
}

health_url() {
  local host
  host="$(docker_host_gateway_ip)" || return 1
  printf 'http://%s:%s/health' "$host" "$(port)"
}

probe_health() {
  local url
  url="$(health_url)" || return 1
  curl -fsS --noproxy '*' --connect-timeout 2 --max-time 8 "$url"
}

directml_cpu_threads() {
  local planned cpus
  planned="$(sed -n 's/^DIRECTML_CPU_THREADS=//p' .latticevale-resource-state 2>/dev/null | head -n1 || true)"
  if [[ "$planned" =~ ^[0-9]+$ && "$planned" -ge 1 ]]; then printf '%s' "$planned"; return 0; fi
  cpus="$(nproc 2>/dev/null || printf 1)"
  [[ "$cpus" =~ ^[0-9]+$ && "$cpus" -ge 1 ]] || cpus=1
  python3 runtime-policy.py directml-cpu "$cpus" 2>/dev/null || printf 1
}

start_worker() {
  local host py native_url='' pid cpu_threads host_reserve max_new_tokens context_length mem_mib vram_mib
  host="$(docker_host_gateway_ip)" || { log_msg 'waiting for Docker default host-gateway'; return 1; }
  py="$(python_bin)" || return 1
  local bearer_token
  bearer_token="$(directml_bearer_token)" || return 1
  if text_fallback_enabled && [[ "$(ollama_backend)" == windows-native ]]; then native_url="$(native_fallback_url 2>/dev/null || true)"; fi
  mkdir -p logs "$state_dir" "$hf_cache"
  reconcile_force_fallback
  stop_worker
  cpu_threads="$(directml_cpu_threads)"
  context_length="$(sed -n 's/^DIRECTML_CONTEXT_LENGTH=//p' .env 2>/dev/null | head -n1 || true)"
  if [[ ! "$context_length" =~ ^[0-9]+$ ]]; then
    mem_mib="$(awk '/^MemTotal:/ {print int($2/1024); exit}' /proc/meminfo 2>/dev/null || printf 0)"
    vram_mib="$(declared_vram_mib)"
    context_length="$(python3 runtime-policy.py directml-context "$mem_mib" "$vram_mib" "$(model)" 2>/dev/null || printf 4096)"
  fi
  host_reserve="$(sed -n 's/^DIRECTML_HOST_RESERVE_MIB=//p' .latticevale-resource-state 2>/dev/null | head -n1 || true)"
  [[ "$host_reserve" =~ ^[0-9]+$ ]] || host_reserve=2048
  max_new_tokens="$(sed -n 's/^DIRECTML_MAX_NEW_TOKENS=//p' .latticevale-resource-state 2>/dev/null | head -n1 || true)"
  if [[ ! "$max_new_tokens" =~ ^[0-9]+$ ]]; then
    local current_context
    current_context="$(sed -n 's/^DIRECTML_CONTEXT_LENGTH=//p' .env 2>/dev/null | head -n1 || printf 4096)"
    max_new_tokens="$(python3 runtime-policy.py directml-generation "$current_context" 2>/dev/null || printf 512)"
  fi
  local runtime_cache="$hf_cache"
  if candidate_selected; then runtime_cache="$candidate_root/hf-cache"; fi
  log_msg "starting DirectML gateway worker listen=${host}:$(port) model=$(model) fallback_policy=$(directml_fallback_policy) cpu_threads=${cpu_threads} host_reserve=${host_reserve}MiB"
  env \
    HF_HOME="$PWD/$runtime_cache" \
    TOKENIZERS_PARALLELISM=false \
    LATTICEVALE_STACK_DIR="$PWD" \
    LATTICEVALE_DIRECTML_MODEL="$(model)" \
    LATTICEVALE_DIRECTML_BEARER_TOKEN="$bearer_token" \
    LATTICEVALE_DIRECTML_CONTEXT="$context_length" \
    LATTICEVALE_DIRECTML_VRAM_LIMIT_PCT="$(candidate_percent)" \
    LATTICEVALE_DIRECTML_ADAPTER_NAME="$(adapter_name)" \
    LATTICEVALE_DIRECTML_GPU_VENDOR="$(gpu_vendor)" \
    LATTICEVALE_DIRECTML_VRAM_MIB="$(declared_vram_mib)" \
    LATTICEVALE_DIRECTML_VRAM_SOURCE="$(declared_vram_source)" \
    LATTICEVALE_DIRECTML_VRAM_CONFIDENCE="$(declared_vram_confidence)" \
    MESA_D3D12_DEFAULT_ADAPTER_NAME="$(directml_env_adapter)" \
    LATTICEVALE_DIRECTML_FORCE_FALLBACK="$(if text_fallback_enabled && [[ -e "$force_fallback_file" ]]; then printf 1; else printf 0; fi)" \
    LATTICEVALE_DIRECTML_FALLBACK_POLICY="$(directml_fallback_policy)" \
    LATTICEVALE_OLLAMA_TEXT_MODEL="$(fallback_model)" \
    LATTICEVALE_OLLAMA_BACKEND="$(ollama_backend)" \
    LATTICEVALE_NATIVE_OLLAMA_URL="$native_url" \
    LATTICEVALE_DIRECTML_MAX_NEW_TOKENS="$max_new_tokens" \
    LATTICEVALE_DIRECTML_IDLE_UNLOAD_SECONDS=300 \
    LATTICEVALE_DIRECTML_HOST_RESERVE_MIB="$host_reserve" \
    LATTICEVALE_DIRECTML_CPU_THREADS="$cpu_threads" \
    OMP_NUM_THREADS="$cpu_threads" \
    MKL_NUM_THREADS="$cpu_threads" \
    "$py" "$PWD/directml-gateway.py" --listen-address "$host" --listen-port "$(port)" >>"$log_file" 2>&1 </dev/null &
  pid=$!
  printf '%s\n' "$pid" >"$pid_file"
  for _ in $(seq 1 60); do
    if probe_health >/dev/null 2>&1; then log_msg "DirectML gateway worker ready pid=$pid"; return 0; fi
    kill -0 "$pid" 2>/dev/null || break
    sleep 0.5
  done
  log_msg 'DirectML gateway worker did not become healthy'
  stop_worker
  return 1
}

supervise_gateway() {
  directml_selected || exit 0
  mkdir -p logs "$state_dir"
  rm -f "$disabled_file"
  if command -v flock >/dev/null 2>&1; then exec 9>.directml-gateway.lock; flock -n 9 || exit 0; fi
  printf '%s\n' "$$" >"$supervisor_pid_file"
  cleanup() { stop_worker; rm -f "$supervisor_pid_file"; log_msg 'DirectML gateway supervisor stopped'; exit 0; }
  trap cleanup TERM INT HUP
  log_msg "DirectML gateway supervisor started pid=$$"
  local failures=0 delay=5 health_misses=0
  while [[ ! -e "$disabled_file" ]]; do
    if ! owned_worker_pid >/dev/null 2>&1; then
      health_misses=0
    elif probe_health >/dev/null 2>&1; then
      health_misses=0
      sleep 15
      continue
    else
      health_misses=$((health_misses+1))
      if (( health_misses < 2 )); then
        log_msg 'DirectML health probe missed once while worker is still alive; rechecking before replacement'
        sleep 2
        continue
      fi
      log_msg 'DirectML health probe missed twice while worker remained alive; replacing worker'
      health_misses=0
    fi
    if start_worker; then
        failures=0; delay=5
      else
        failures=$((failures+1))
        if (( failures >= 2 )) && text_fallback_enabled && [[ ! -e "$force_fallback_file" ]]; then
          log_msg 'DirectML worker failed twice before reaching health; switching to configured Ollama fallback to protect WSL host resources'
          write_force_fallback 'repeated DirectML worker startup failure'
          failures=0; delay=5
        else
          if ! text_fallback_enabled; then rm -f "$force_fallback_file"; log_msg 'DirectML worker failure remains fail-closed because text fallback is disabled'; fi
          (( delay < 60 )) && delay=$((delay*3))
          (( delay > 60 )) && delay=60
          log_msg "DirectML worker restart deferred ${delay}s after startup failure"
          sleep "$delay"
        fi
        continue
      fi
    sleep 15
  done
  cleanup
}

wait_ready() {
  for _ in $(seq 1 80); do probe_health >/dev/null 2>&1 && return 0; sleep 0.25; done
  return 1
}

start_gateway() {
  directml_selected || return 0
  rm -f "$disabled_file"
  if owned_supervisor_pid >/dev/null 2>&1; then wait_ready && return 0; fi
  if [[ -d /run/systemd/system ]] && command -v systemctl >/dev/null 2>&1 && systemctl cat "$service_name" >/dev/null 2>&1; then
    systemctl start "$service_name" >/dev/null 2>&1 || true
    for _ in $(seq 1 20); do
      if owned_supervisor_pid >/dev/null 2>&1 && wait_ready; then return 0; fi
      sleep 0.25
    done
  fi
  mkdir -p logs
  nohup bash "$PWD/directml-gateway.sh" supervise >>"$log_file" 2>&1 </dev/null &
  for _ in $(seq 1 30); do owned_supervisor_pid >/dev/null 2>&1 && break; sleep 0.1; done
  wait_ready && return 0
  echo 'DirectML gateway did not become reachable. Check logs/directml-gateway.log.' >&2
  return 1
}

stop_gateway() {
  local pid=''
  touch "$disabled_file"
  if pid="$(owned_supervisor_pid 2>/dev/null)"; then
    kill -TERM "$pid" 2>/dev/null || true
    for _ in $(seq 1 40); do kill -0 "$pid" 2>/dev/null || break; sleep 0.1; done
  fi
  stop_worker
  rm -f "$supervisor_pid_file"
}

self_test() {
  start_gateway || return 1
  local host payload response backend direct_error
  host="$(docker_host_gateway_ip)" || return 1
  payload="$(python3 - "$(model)" <<'PY_SELF_PAYLOAD'
import json,sys
print(json.dumps({'model':sys.argv[1],'messages':[{'role':'user','content':'Reply with exactly: LatticeVale DirectML test'}],'max_tokens':32,'temperature':0,'stream':False}))
PY_SELF_PAYLOAD
)"
  local curl_error_file="$state_dir/self-test-curl-error.tmp"
  rm -f "$curl_error_file"
  if ! response="$(timeout --foreground --kill-after=20s 3600s curl --config <(directml_curl_auth_config) -fsS --noproxy '*' --connect-timeout 5 --max-time 3500 -H 'Content-Type: application/json' -d "$payload" "http://${host}:$(port)/v1/chat/completions" 2>"$curl_error_file")"; then
    echo 'DirectML self-test HTTP request failed. Gateway diagnostics follow:' >&2
    [[ -s "$curl_error_file" ]] && { echo '--- curl ---' >&2; cat "$curl_error_file" >&2; }
    if [[ -s "$log_file" ]]; then
      echo '--- last 120 lines of logs/directml-gateway.log ---' >&2
      tail -n 120 "$log_file" >&2 || true
    else
      echo 'DirectML gateway log is empty or unavailable.' >&2
    fi
    rm -f "$curl_error_file"
    # Native DirectML/model failures can terminate the Python worker before it has
    # a chance to catch the exception and proxy the same request. Preserve service
    # availability: record a bounded fallback mode, restart the gateway without a
    # DirectML model attempt, and prove Ollama can answer. Resume / repair clears
    # this marker after rebuilding/revalidating the DirectML environment.
    mkdir -p "$state_dir"
    if ! text_fallback_enabled; then
      rm -f "$force_fallback_file"
      python3 latticevale_arch.py record-health directml failed DML_RUNTIME_FAILED --stack . --compat compatibility.conf --hardware data/latticevale/hardware-capabilities.json --detail "DirectML model self-test terminated without an HTTP response; fail-closed fallback policy" >/dev/null 2>&1 || true
      echo 'ERROR: DirectML model self-test terminated without an HTTP response and Ollama text fallback is disabled. Failing closed; Resume / repair will retry DirectML.' >&2
      return 1
    fi
    echo 'WARNING: DirectML model self-test terminated without an HTTP response. Switching this installation to the configured Ollama fallback until the next Resume / repair retries DirectML.' >&2
    write_force_fallback 'hard DirectML/model self-test failure'
    stop_gateway
    rm -f "$disabled_file"
    start_gateway || return 1
    host="$(docker_host_gateway_ip)" || return 1
    response="$(timeout --foreground --kill-after=20s 360s curl --config <(directml_curl_auth_config) -fsS --noproxy '*' --connect-timeout 5 --max-time 340 -H 'Content-Type: application/json' -d "$payload" "http://${host}:$(port)/v1/chat/completions")" || return 1
  fi
  rm -f "$curl_error_file"
  backend="$(jq -r '.x_latticevale_backend // empty' <<<"$response")"
  [[ -n "$backend" ]] || return 1
  if candidate_selected; then
    [[ "$backend" == directml ]] || return 1
    jq -e --arg model "$(model)" '.model == $model and ((.choices[0].message.content // "") | length > 0)' <<<"$response" >/dev/null || return 1
    local qualified_health
    qualified_health="$(curl --config <(directml_curl_auth_config) -fsS --noproxy '*' --connect-timeout 2 --max-time 15 "$(health_url)")" || return 1
    jq -e --arg model "$(model)" '.model == $model and .context_qualified == true and .effective_max_context == 64000 and .directml_ready == true' <<<"$qualified_health" >/dev/null || return 1
    sha256sum "$candidate_root/receipt.json" >"$candidate_root/production-self-test.tmp" || return 1
    chmod 0600 "$candidate_root/production-self-test.tmp"
    mv -f "$candidate_root/production-self-test.tmp" "$candidate_root/production-self-test.sha256" || return 1
  fi
  printf '%s\n' "$backend" >"$last_backend"
  if [[ "$backend" == directml ]]; then
    rm -f "$force_fallback_file"
    python3 latticevale_arch.py record-health directml verified-working DML_RUNTIME_VERIFIED --stack . --compat compatibility.conf --hardware data/latticevale/hardware-capabilities.json --detail "DirectML model self-test passed" >/dev/null 2>&1 || true
    python3 backend-capabilities.py --stack . --compat compatibility.conf --hardware data/latticevale/hardware-capabilities.json --options install-options.json --output data/latticevale/backend-capabilities.json >/dev/null 2>&1 || true
    echo "DirectML inference verification passed with model $(model)."
  else
    if candidate_selected; then
      echo 'Qualified DirectML runtime did not serve the production self-test; fallback is not a DirectML qualification.' >&2
      return 1
    fi
    direct_error="$(jq -r '.x_latticevale_directml_error // empty' <<<"$response")"
    local reason_code=DML_MODEL_EXECUTION_FAILED
    if [[ "$direct_error" == *'no trusted bounded memory-capacity source'* || "$direct_error" == *'VRAM capacity'* ]]; then
      reason_code=DML_VRAM_CAPACITY_UNAVAILABLE
    fi
    python3 latticevale_arch.py record-health directml failed "$reason_code" --stack . --compat compatibility.conf --hardware data/latticevale/hardware-capabilities.json --detail "${direct_error:-DirectML model execution unavailable}" >/dev/null 2>&1 || true
    python3 backend-capabilities.py --stack . --compat compatibility.conf --hardware data/latticevale/hardware-capabilities.json --options install-options.json --output data/latticevale/backend-capabilities.json >/dev/null 2>&1 || true
    echo "WARNING: DirectML gateway is operational but this test used Ollama fallback. ${direct_error:-DirectML model execution was unavailable.}" >&2
  fi
}


# Explicit installer trial. This does not select a model, alter the existing
# venv or .env, change fallback policy, or publish a context to Hermes.
qualify_candidate() (
  set -Eeuo pipefail
  umask 077
  local candidate_root="$state_dir/qualification-qwen35-v510"
  local candidate_venv="$candidate_root/venv-$candidate_transformers"
  local report="$candidate_root/report.txt" dep_log="$candidate_root/dependencies.log"
  local cap percent host_reserve mem_mib host_plan available restore=false initially_disabled=false
  directml_selected && jq -e '.hermesLocalAI == true' install-options.json >/dev/null || return 1
  [[ ! -L "$state_dir" && ! -L "$candidate_root" && ! -L "$candidate_venv" ]] || return 1
  mkdir -p "$candidate_root"
  [[ ! -L "$report" && ! -L "$dep_log" && ! -L "$candidate_root/hf-cache" ]] || return 1
  # Serialize the whole trial, including dependency provisioning and report
  # writes, not only GPU execution. Never touch a second trial's evidence.
  [[ ! -L "$candidate_root/qualification.lock" ]] || return 1
  exec 7>"$candidate_root/qualification.lock"
  if ! flock -n 7; then
    echo 'DIRECTML_QUALIFICATION {"stage":"admission","result":"deferred","reason":"another qualification is active"}'
    return 1
  fi
  : >"$report"
  note() { printf '%s\n' "$*" | tee -a "$report"; }
  note 'DIRECTML_QUALIFICATION {"stage":"begin","result":"isolated-runtime-qualification"}'
  # Canonical selected-adapter dedicated capacity is required for this specific
  # experimental long context path. Do not guess from a UMA/legacy VRAM value.
  if ! jq -e '.adapterSelection.selected.directmlAdmission.memoryKind == "dedicated" and
       (.adapterSelection.selected.directmlAdmission.capacityMiB | type == "number" and . > 0)' \
       data/latticevale/backend-capabilities.json >/dev/null 2>&1; then
    note 'DIRECTML_QUALIFICATION {"stage":"admission","result":"deferred","reason":"no canonical dedicated adapter capacity"}'
    return 1
  fi
  if ! jq -e '.selection.ollamaAcceleration == "cpu"' data/latticevale/backend-capabilities.json >/dev/null 2>&1; then
    note 'DIRECTML_QUALIFICATION {"stage":"admission","result":"deferred","reason":"canonical Ollama acceleration is not CPU-only"}'
    return 1
  fi
  cap="$(declared_vram_mib)"
  percent="$(sed -n 's/^DIRECTML_VRAM_LIMIT_PCT=//p' .env 2>/dev/null | head -n1 || true)"
  [[ "$percent" =~ ^[0-9]+$ ]] || percent=75
  if (( percent < 5 || percent > 85 )); then
    note 'DIRECTML_QUALIFICATION {"stage":"admission","result":"deferred","reason":"invalid saved VRAM percentage"}'
    return 1
  fi
  # Avoid a speculative competing GPU allocation. Existing managed CPU Ollama
  # and Honcho retain their roles; native/accelerated Ollama may share the GPU.
  if [[ "$(ollama_backend)" == windows-native || "$(opt_text ollamaBackend)" == windows-native ]]; then
    note 'DIRECTML_QUALIFICATION {"stage":"admission","result":"deferred","reason":"native Ollama GPU occupancy cannot be bounded"}'
    return 1
  fi
  local accel
  accel="$(sed -n 's/^LATTICEVALE_OLLAMA_ACCELERATION=//p' .env 2>/dev/null | head -n1 || true)"
  if [[ -n "$accel" && "$accel" != cpu ]]; then
    note 'DIRECTML_QUALIFICATION {"stage":"admission","result":"deferred","reason":"concurrent managed Ollama GPU allocation not qualified"}'
    return 1
  fi
  # If a managed Ollama container already exists, the saved acceleration and
  # its real device configuration must agree before the candidate allocates VRAM.
  local device_state
  if device_state="$(timeout --kill-after=2s 10s docker inspect --format '{{json .HostConfig.Devices}}|{{json .HostConfig.DeviceRequests}}' hermes-ollama 2>/dev/null)"; then
    if [[ "$accel" != cpu || ( "$device_state" != 'null|null' && "$device_state" != '[]|[]' &&
      "$device_state" != 'null|[]' && "$device_state" != '[]|null' ) ]]; then
      note 'DIRECTML_QUALIFICATION {"stage":"admission","result":"deferred","reason":"managed Ollama GPU device state not verified CPU-only"}'
      return 1
    fi
  elif ! timeout --kill-after=2s 10s docker info >/dev/null 2>&1; then
    note 'DIRECTML_QUALIFICATION {"stage":"admission","result":"deferred","reason":"Docker ownership unavailable"}'
    return 1
  fi
  mem_mib="$(awk '/^MemTotal:/ {print int($2/1024); exit}' /proc/meminfo)"
  host_plan="$(python3 runtime-policy.py host-budget "$mem_mib" cpu true true)" || return 1
  IFS=: read -r _reserve host_reserve _budget <<<"$host_plan"
  local saved_reserve
  saved_reserve="$(sed -n 's/^DIRECTML_HOST_RESERVE_MIB=//p' .latticevale-resource-state 2>/dev/null | head -n1 || true)"
  if [[ "$saved_reserve" =~ ^[0-9]+$ ]] && (( saved_reserve > host_reserve )); then host_reserve="$saved_reserve"; fi
  local free_mib
  free_mib="$(df -Pm "$candidate_root" | awk 'NR==2 {print $4}')"
  if [[ ! "$free_mib" =~ ^[0-9]+$ ]] || (( free_mib < 6144 )); then
    note 'DIRECTML_QUALIFICATION {"stage":"admission","result":"deferred","reason":"less than 6 GiB free for isolated environment and model"}'
    return 1
  fi
  # Do not kill a live generation to run an experimental candidate. Wait for
  # the managed gateway's own idle-unload, then stop only proven-owned processes.
  # The trial was explicitly approved in the installer. Restore exactly its
  # previous running/stopped choice on exit; no autostart change.
  [[ -e "$disabled_file" ]] && initially_disabled=true
  cleanup_candidate() {
    local code=$?
    trap - EXIT
    # Release the supervisor exclusion before restoring the previous worker.
    if [[ "${candidate_lock:-false}" == true ]]; then flock -u 8 || true; exec 8>&-; fi
    if [[ "$restore" == true ]]; then
      # A new supervisor must not inherit the qualification lock.
      if (exec 7>&-; start_gateway); then
        note 'DIRECTML_QUALIFICATION {"stage":"restore","result":"previous gateway restarted"}'
      else
        note 'DIRECTML_QUALIFICATION {"stage":"restore","result":"failed","reason":"previous gateway could not be restored"}'
        code=1
      fi
    fi
    if [[ "$initially_disabled" == true ]]; then touch "$disabled_file"; fi
    exit "$code"
  }
  trap cleanup_candidate EXIT
  trap 'exit 130' INT TERM HUP
  local candidate_lock=false trial_prepared=false
  prepare_isolated_trial() {
    [[ "$trial_prepared" == false ]] || return 0
    local health previous_supervisor previous_worker
    if previous_supervisor="$(owned_supervisor_pid 2>/dev/null)" >/dev/null 2>&1; then
      local idle=false
      note 'DIRECTML_QUALIFICATION {"stage":"admission","result":"waiting for owned gateway idle unload"}'
      for _ in $(seq 1 66); do
        if health="$(curl --config <(directml_curl_auth_config) -fsS --noproxy '*' --connect-timeout 2 --max-time 8 "$(health_url)" 2>/dev/null)" &&
           jq -e '.model_loaded == false and (.inference_busy == false) and .directml_ready == true' <<<"$health" >/dev/null 2>&1; then
          idle=true
          break
        fi
        sleep 5
      done
      if [[ "$idle" != true ]]; then
        note 'DIRECTML_QUALIFICATION {"stage":"admission","result":"deferred","reason":"existing gateway did not reach verified idle state"}'
        return 1
      fi
      previous_worker="$(owned_worker_pid 2>/dev/null || true)"
      note 'DIRECTML_QUALIFICATION {"stage":"admission","result":"reclaiming owned idle gateway resources"}'
      restore=true
      stop_gateway || return 1
      # The supervisor/worker can spend a short time exiting after TERM.
      # Wait without signaling any newly observed or unowned PID.
      local attempt
      for attempt in $(seq 1 10); do
        if ! kill -0 "$previous_supervisor" 2>/dev/null && { [[ -z "$previous_worker" ]] || ! kill -0 "$previous_worker" 2>/dev/null; }; then
          break
        fi
        [[ "$attempt" == 10 ]] || sleep 1
      done
      if kill -0 "$previous_supervisor" 2>/dev/null || { [[ -n "$previous_worker" ]] && kill -0 "$previous_worker" 2>/dev/null; }; then
        note 'DIRECTML_QUALIFICATION {"stage":"admission","result":"deferred","reason":"previous gateway not stopped"}'
        return 1
      fi
    elif owned_worker_pid >/dev/null 2>&1 || probe_health >/dev/null 2>&1; then
      note 'DIRECTML_QUALIFICATION {"stage":"admission","result":"deferred","reason":"gateway ownership not established"}'
      return 1
    fi
    # Prevent the normal supervisor from allocating a competing model during
    # the trial. A new unmanaged GPU workload remains outside our authority.
    [[ ! -L .directml-gateway.lock ]] || return 1
    exec 8>.directml-gateway.lock
    if ! flock -n 8; then
      note 'DIRECTML_QUALIFICATION {"stage":"admission","result":"deferred","reason":"gateway supervisor lock busy"}'
      return 1
    fi
    candidate_lock=true
    trial_prepared=true
  }
  trial_headroom_ok() {
    available="$(awk '/^MemAvailable:/ {print int($2/1024); exit}' /proc/meminfo)"
    [[ "$available" =~ ^[0-9]+$ ]] && (( available >= host_reserve + 3072 ))
  }
  wait_for_trial_headroom() {
    # Reread live memory after the owned worker exits; do not estimate reclaimed
    # RAM from RSS, drop caches, stop other services, or reduce the reserve.
    local attempt
    for attempt in $(seq 1 10); do
      if trial_headroom_ok; then
        note "DIRECTML_QUALIFICATION {\"stage\":\"admission\",\"result\":\"headroom-ready\",\"available_mib\":$available,\"required_mib\":$((host_reserve+3072))}"
        return 0
      fi
      [[ "$attempt" == 10 ]] || sleep 1
    done
    [[ "$available" =~ ^[0-9]+$ ]] || available=0
    note "DIRECTML_QUALIFICATION {\"stage\":\"admission\",\"result\":\"deferred\",\"reason\":\"insufficient live WSL headroom after owned gateway check\",\"available_mib\":$available,\"required_mib\":$((host_reserve+3072))}"
    return 1
  }
  # Prefer provisioning with the old gateway still serving. If its retained
  # allocation blocks admission, reclaim only a verified idle owned gateway
  # first and then measure again. This is within the explicit trial approval.
  if ! trial_headroom_ok; then
    note 'DIRECTML_QUALIFICATION {"stage":"admission","result":"checking owned gateway before memory admission"}'
    prepare_isolated_trial || return 1
    wait_for_trial_headroom || return 1
  fi
  # Keep the old runtime serving during dependency downloads when headroom
  # permits. Never reuse its venv.
  note 'DIRECTML_QUALIFICATION {"stage":"dependencies","result":"provisioning"}'
  if [[ ! -x "$candidate_venv/bin/python" ]]; then
    if ! python3 -m venv "$candidate_venv" >>"$dep_log" 2>&1; then
      note 'DIRECTML_QUALIFICATION {"stage":"dependencies","result":"failed","reason":"isolated venv creation"}'
      return 1
    fi
  fi
  local py="$candidate_venv/bin/python"
  # Check exact versions on repeat; pip's own resolver and check catch an
  # incompatible dependency set without upgrading the production environment.
  candidate_versions_ok() {
    timeout --kill-after=3s 60s "$py" -B - <<'PY_CANDIDATE_VERSIONS' >>"$dep_log" 2>&1
from directml_context_qualification import runtime_versions
import torch, transformers
runtime_versions(torch, transformers)
PY_CANDIDATE_VERSIONS
  }
  if ! candidate_versions_ok || ! "$py" -m pip check >>"$dep_log" 2>&1; then
    : >"$dep_log"
    if ! (
      export PIP_CONFIG_FILE=/dev/null PIP_DISABLE_PIP_VERSION_CHECK=1
      timeout --kill-after=10s 1800s "$py" -m pip --isolated install --index-url https://download.pytorch.org/whl/cpu 'torch==2.4.1+cpu' 'torchvision==0.19.1+cpu' &&
      timeout --kill-after=10s 1200s "$py" -m pip --isolated install --index-url https://pypi.org/simple 'numpy<2' "transformers==$candidate_transformers" 'accelerate==1.12.0' 'sentencepiece==0.2.0' &&
      timeout --kill-after=10s 600s "$py" -m pip --isolated install --index-url https://pypi.org/simple --no-deps 'torch-directml==0.2.5.dev240914' &&
      "$py" -m pip check && candidate_versions_ok
    ) >>"$dep_log" 2>&1; then
      note 'DIRECTML_QUALIFICATION {"stage":"dependencies","result":"failed","reason":"isolated dependency installation or version check"}'
      echo "Inspect $dep_log locally; it may contain package index paths." >&2
      return 1
    fi
  fi
  # A resolver and top-level version test are not proof of lazy-model import
  # compatibility. Fail without editing the active venv or loading any weights.
  note 'DIRECTML_QUALIFICATION {"stage":"model-import","result":"checking pinned model loader"}'
  if ! timeout --kill-after=3s 90s "$py" -B - <<'PY_CANDIDATE_IMPORT' >>"$dep_log" 2>&1
from directml_context_qualification import runtime_imports
import torch, transformers
runtime_imports(torch, transformers)
PY_CANDIDATE_IMPORT
  then
    note 'DIRECTML_QUALIFICATION {"stage":"model-import","result":"failed","reason":"pinned model-loader import failed; inspect dependencies.log"}'
    echo "Inspect $dep_log locally; it contains the underlying Python traceback." >&2
    return 1
  fi
  note 'DIRECTML_QUALIFICATION {"stage":"model-import","result":"ready"}'
  note 'DIRECTML_QUALIFICATION {"stage":"dependencies","result":"ready"}'

  prepare_isolated_trial || return 1
  wait_for_trial_headroom || return 1
  note 'DIRECTML_QUALIFICATION {"stage":"inference","result":"starting bounded trial"}' 
  # No bearer token is passed to the candidate. Disable all network inference
  # fallback and use only a local synthetic prompt. Package/model downloads use
  # the public pinned artifact, not any user's provider configuration.
  local rc=0 inference_log="$candidate_root/inference.log"
  [[ ! -L "$inference_log" ]] || return 1
  : >"$inference_log"
  if ! env -u LATTICEVALE_DIRECTML_BEARER_TOKEN -u HF_TOKEN -u HUGGING_FACE_HUB_TOKEN \
      HF_HOME="$PWD/$candidate_root/hf-cache" HF_ENDPOINT=https://huggingface.co HF_HUB_DISABLE_IMPLICIT_TOKEN=1 HF_HUB_DISABLE_TELEMETRY=1 TOKENIZERS_PARALLELISM=false \
      MESA_D3D12_DEFAULT_ADAPTER_NAME="$(directml_env_adapter)" \
      LATTICEVALE_STACK_DIR="$PWD" LATTICEVALE_DIRECTML_ADAPTER_NAME="$(adapter_name)" \
      LATTICEVALE_DIRECTML_GPU_VENDOR="$(gpu_vendor)" LATTICEVALE_DIRECTML_VRAM_MIB="$cap" \
      LATTICEVALE_DIRECTML_VRAM_SOURCE="$(declared_vram_source)" \
      LATTICEVALE_DIRECTML_VRAM_CONFIDENCE="$(declared_vram_confidence)" \
      LATTICEVALE_DIRECTML_FALLBACK_POLICY=none LATTICEVALE_DIRECTML_FORCE_FALLBACK=0 \
      LATTICEVALE_DIRECTML_CPU_THREADS="$(directml_cpu_threads)" \
      timeout --kill-after=15s 3600s "$py" -B -u "$PWD/directml_context_qualification.py" \
        --host-reserve-mib "$host_reserve" --vram-limit-percent "$percent" \
        2>"$inference_log" | tee -a "$report"; then
    rc=1
  fi
  if grep -Ei 'fall(ing)?[[:space:]]*back.*CPU|CPU.*fallback|fallback.*CPU' "$inference_log" >/dev/null; then
    note 'DIRECTML_QUALIFICATION {"stage":"operator-fallback","result":"failed","reason":"CPU fallback warning in native runtime output"}'
    rc=1
  fi
  if [[ "$rc" != 0 ]]; then
    note 'DIRECTML_QUALIFICATION {"stage":"finish","result":"failed-or-timed-out","active_model_changed":false}'
  else
    if python3 -B - "$percent" "$(model)" <<'PY_WRITE_RECEIPT'
from pathlib import Path
from directml_context_qualification import write_receipt
import sys
write_receipt(Path.cwd(), int(sys.argv[1]), sys.argv[2])
PY_WRITE_RECEIPT
    then
      rm -f "$candidate_root/production-self-test.sha256"
      note 'DIRECTML_QUALIFICATION {"stage":"finish","result":"qualified","active_model_changed":false}'
    else
      rc=1
      note 'DIRECTML_QUALIFICATION {"stage":"finish","result":"receipt-write-failed","active_model_changed":false}'
    fi
  fi
  echo "Qualification report: $PWD/$report"
  echo "Runtime detail (review before sharing): $PWD/$inference_log"
  return "$rc"
)

case "${1:-status}" in
  install) install_dependencies ;;
  qualify-candidate) qualify_candidate ;;
  candidate-ready) candidate_environment_valid ;;
  start) start_gateway ;;
  stop) stop_gateway ;;
  restart) stop_gateway; rm -f "$disabled_file"; start_gateway ;;
  supervise) supervise_gateway ;;
  self-test) self_test ;;
  health) probe_health ;;
  wait-ready) wait_ready ;;
  host) docker_host_gateway_ip ;;
  base-url)
    host="$(docker_host_gateway_ip)" || exit 1
    printf 'http://%s:%s/v1' "$host" "$(port)"
    ;;
  diagnose)
    echo "selected=$(if directml_selected; then printf true; else printf false; fi)"
    echo "adapter=$(adapter_name)"
    echo "vendor=$(gpu_vendor)"
    echo "declared_vram_mib=$(declared_vram_mib)"
    echo "declared_vram_source=$(declared_vram_source)"
    echo "declared_vram_confidence=$(declared_vram_confidence)"
    echo "mesa_d3d12_adapter=$(directml_env_adapter)"
    echo "runtime_fingerprint=$(directml_runtime_fingerprint 2>/dev/null || true)"
    for p in /dev/dxg /usr/lib/wsl/lib/libd3d12.so /usr/lib/wsl/lib/libd3d12core.so /usr/lib/wsl/lib/libdxcore.so; do [[ -e "$p" ]] && echo "$p=present" || echo "$p=missing"; done
    [[ -e "$force_fallback_file" ]] && { echo 'force_fallback=present'; cat "$force_fallback_file"; } || echo 'force_fallback=absent'
    if [[ -x "$venv/bin/python" ]]; then
      env MESA_D3D12_DEFAULT_ADAPTER_NAME="$(directml_env_adapter)" LATTICEVALE_DIRECTML_VRAM_MIB="$(declared_vram_mib)" LATTICEVALE_DIRECTML_VRAM_SOURCE="$(declared_vram_source)" LATTICEVALE_DIRECTML_VRAM_CONFIDENCE="$(declared_vram_confidence)" "$venv/bin/python" - <<'PY_DIAG_DML'
import torch, torch_directml
print(f'torch={torch.__version__}')
print(f'device_count={torch_directml.device_count()}')
for i in range(int(torch_directml.device_count())):
    try: name=torch_directml.device_name(i)
    except Exception as exc: name=f'<name-error:{exc}>'
    try: mem=torch_directml.gpu_memory(i) if hasattr(torch_directml,'gpu_memory') else 'api-missing'
    except Exception as exc: mem=f'<memory-error:{exc}>'
    print(f'adapter[{i}]={name}; gpu_memory={mem}')
d=torch_directml.device(); value=(torch.tensor([1.0]).to(d)+2.0).cpu().item(); print(f'default_device={d}; tensor_result={value}')
PY_DIAG_DML
    else
      echo 'directml_venv=missing'
    fi
    ;;
  status)
    if ! directml_selected; then echo 'inactive (DirectML text backend not selected)'; exit 0; fi
    if health="$(probe_health 2>/dev/null)"; then
      backend="$(cat "$last_backend" 2>/dev/null || true)"
      ready="$(jq -r '.directml_ready // false' <<<"$health" 2>/dev/null || printf false)"
      loaded="$(jq -r '.model_loaded // false' <<<"$health" 2>/dev/null || printf false)"
      echo "healthy directml_ready=$ready model_loaded=$loaded last_inference_backend=${backend:-not-tested} endpoint=$(health_url)"
    elif pid="$(owned_supervisor_pid 2>/dev/null)"; then
      echo "supervised pid=$pid health=waiting/unhealthy"
      exit 1
    else
      echo 'stopped'
      exit 1
    fi
    ;;
  *) echo 'Usage: ./directml-gateway.sh {install|start|stop|restart|supervise|self-test|qualify-candidate|candidate-ready|health|wait-ready|host|base-url|diagnose|status}' >&2; exit 2 ;;
esac
