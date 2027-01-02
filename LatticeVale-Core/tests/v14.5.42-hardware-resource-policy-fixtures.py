#!/usr/bin/env python3
"""v14.5.42-origin hardware/resource safety fixtures against the current canonical policy."""
from pathlib import Path
import importlib.util
import os
import re
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
REPO = ROOT.parent
assert (ROOT / "VERSION.txt").read_text(encoding="ascii").strip() in {"14.5.42", "14.5.43","14.5.44",'14.5.45','14.5.46','14.5.47','14.6.0','14.6.1','14.6.2','14.6.3','14.6.4','14.6.5','14.6.6','14.6.7','14.6.9','14.7.0','14.7.1','14.7.2','14.7.3','14.7.4','14.7.5'}
cfg = (ROOT / "stack/configure-stack.sh").read_text(encoding="utf-8")
audit = (ROOT / "stack/state-audit.py").read_text(encoding="utf-8")
compose = (ROOT / "stack/compose.yaml").read_text(encoding="utf-8")
gateway = (ROOT / "stack/directml-gateway.py").read_text(encoding="utf-8")
installer = (ROOT / "Install-LatticeVale.ps1").read_text(encoding="ascii")
runner = (ROOT / "tests/run-regressions.py").read_text(encoding="utf-8")
sys.path.insert(0, str(ROOT / "stack"))
from latticevale_arch import (  # noqa: E402
    gpu_context_recommendation,
    gpu_coordination,
    ram_context_recommendation,
    service_memory_plan,
)

# Canonical policy v13 is frozen once, then consumed by Compose/state/diagnostics.
for marker in (
    "Policy v13 canonicalization", "declare -A resource_policy=(", "[POLICY_VERSION]=13",
    "resource_policy[POLICY_FINGERPRINT]", "resource_policy[HARDWARE_FINGERPRINT]",
    "resource_policy[\"LIMIT_${resource_state_key}_MIB\"]", "resource_policy[\"CPU_${resource_state_key}_MILLI\"]",
    "resource-policy-report.txt", "GPU execution verified:", "Policy fingerprint:", "Hardware fingerprint:",
    "resource_ram_profile() {", "resource_cpu_profile() {", "ollama_gpu_inventory() {", "ollama_gpu_metrics() {",
    "resource_gpu_coordination() {", "runtime-policy.py gpu-coordination", "runtime-policy.py service-plan",
    "GPU_HETEROGENEOUS", "OLLAMA_GPU_OVERHEAD_MIB", "DIRECTML_VRAM_LIMIT_PCT",
):
    assert marker in cfg, marker
for marker in ("canonical architecture", "hardware-capabilities.json", "backend-capabilities.json", "runtime-policy.json", "resource-policy-report.txt", "validate_runtime_policy_document"):
    assert marker in audit, marker

# Downstream generated Compose must consume canonical values rather than re-deriving
# finalized CPU/memory decisions.
emit_start = cfg.index("rm -f compose.latticevale.yaml", cfg.index("Policy v13 canonicalization"))
emit_end = cfg.index("  compose_files='compose.yaml'", emit_start)
emit = cfg[emit_start:emit_end]
assert "resource_policy[CPU_HERMES_MILLI]" in emit and "resource_policy[LIMIT_HERMES_MIB]" in emit
assert "resource_policy[CPU_OLLAMA_MILLI]" in emit and "resource_policy[LIMIT_OLLAMA_MIB]" in emit
assert '"$ollama_cpu" "${mem_limits[ollama]}"' not in emit
assert '"$hermes_cpu" "${mem_limits[hermes]}"' not in emit

# Compact 8 GiB WSL: all optional services plus a 4 GiB Ollama model floor
# cannot fit once both QMD model-backed roles receive adequate memory. Refuse
# this *unsafe selection*, not silently reduce the QMD/Ollama memory ceilings.
try:
    service_memory_plan(7373, matrix=True, searxng=True, qmd=True,
                        ollama=True, honcho=True, hermes_floor=1024, ollama_floor=4096)
except ValueError as exc:
    assert 'cannot safely fit selected services' in str(exc)
else:
    raise AssertionError('compact full-stack plan overcommitted the 8 GiB host')
# The same workload is admitted once its actual conserved container budget can
# fit all role minima; a lighter choice remains available on compact hosts.
alloc = service_memory_plan(
    9000, matrix=True, searxng=True, qmd=True, ollama=True, honcho=True,
    hermes_floor=1024, ollama_floor=4096,
)
assert sum(alloc.values()) <= 9000, alloc
assert alloc['qmd'] >= 1024 and alloc['qmd-indexer'] >= 1024
assert alloc["hermes"] >= 1024 and alloc["ollama"] >= 4096, alloc

# Diverse single/multi-GPU coordination remains per-device, not aggregate VRAM.
for spec in [(1,3071,3071),(1,7169,7169),(2,5921,9713),(2,3587,18721),(3,8011,12289)]:
    got = gpu_coordination("nvidia", spec[0], spec[1], spec[2], "nvidia", True)
    assert got["sharedVendor"] is True, (spec, got)
    assert 256 <= got["ollamaGpuOverheadMiB"] <= int(spec[1] * 0.75) + 256, (spec, got)
    assert 5 <= got["directmlVramLimitPct"] <= 50, (spec, got)
for mismatch in (("cpu",1,4096,4096,"nvidia",True),("nvidia",1,4096,4096,"amd",True),("nvidia",0,0,0,"nvidia",True),("nvidia",1,4096,4096,"nvidia",False)):
    got=gpu_coordination(*mismatch)
    assert got["sharedVendor"] is False and got["ollamaGpuOverheadMiB"] == 0

# Topology is never represented as one fictitious aggregate GPU, and missing VRAM
# telemetry is fail-closed for a selected GPU backend.
assert "count:min:max:aggregate" in cfg
assert "treating aggregate VRAM as one interchangeable pool" in cfg
assert "GPU-backed hard limits must never be based on an invented capacity" in cfg
assert '[[ -n "$inventory" ]] || return 1' in cfg
# Auto intentionally prefers a verified NVIDIA runtime, then AMD/ROCm; simultaneous
# vendors therefore resolve deterministically rather than merging unlike devices.
auto_block = cfg[cfg.index("    auto)"):cfg.index("    *) echo \"Unsupported Ollama acceleration policy", cfg.index("    auto)"))]
assert auto_block.index("nvidia_container_runtime_ready") < auto_block.index("/dev/kfd")

# RAM- and usable-VRAM-aware context sizing is canonical.
allowed={4096,8192,16384,32768,65536}
prev=0
for mem in (2051,4777,8093,12017,19001,33331,70001):
    ctx=ram_context_recommendation(mem)
    assert ctx in allowed and ctx >= prev
    prev=ctx
prev=0
for usable in (0,1537,3581,6143,11003,24011,50021):
    ctx=gpu_context_recommendation(usable)
    assert ctx in allowed and ctx >= prev
    prev=ctx
assert "runtime-policy.py context ram" in cfg and "runtime-policy.py context gpu" in cfg

# DirectML must honor a small coordinated percentage and fail admission rather than
# silently exceeding a sub-1GiB policy envelope.
assert "VRAM_LIMIT_PCT = max(5" in gateway
assert "refusing to exceed the requested percentage" in gateway
spec = importlib.util.spec_from_file_location("lv_dml_14542", ROOT / "stack/directml-gateway.py")
mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
class T:
    def __init__(self, n, e=2): self.n=n; self.e=e
    def numel(self): return self.n
    def element_size(self): return self.e
class C:
    num_hidden_layers=2; hidden_size=256; num_attention_heads=8; num_key_value_heads=2
class M:
    config=C()
    def parameters(self): return [T(100_000_000)]
    def buffers(self): return []
mod.VRAM_LIMIT_PCT=12; mod.VRAM_TOTAL_MIB=24576
_plan=mod._model_vram_plan(M())
assert _plan[3] == 2949, _plan
mod.VRAM_TOTAL_MIB=4096
try:
    mod._model_vram_plan(M())
except RuntimeError as exc:
    assert "below the 1024MiB safe minimum" in str(exc)
else:
    raise AssertionError("DirectML silently exceeded a 12% budget on a 4 GiB adapter")

# Runtime truth is distinct from device eligibility. Auto GPU->CPU rebudgets;
# explicitly forced GPU is fail-closed.
for marker in (
    "managed_ollama_processor_class() {", "ollama ps", "LATTICEVALE_OLLAMA_GPU_OFFLOAD_VERIFIED",
    "if [[ \"$requested\" != auto ]]; then",
    "Re-budgeting this hardware/runtime fingerprint as CPU", "write_latticevale_compose_overlay cpu",
):
    assert marker in cfg, marker

# Check the fail-closed control flow rather than fragile diagnostic wording.
# A forced GPU selection must abort, whereas Auto may rebudget to CPU only
# after the selected model's CPU execution has actually been verified.
offload_verify = cfg.split("verify_or_rebudget_managed_ollama_acceleration() {", 1)[1].split("\nverify_honcho_embedding_model() {", 1)[0]
forced_gpu_branch = offload_verify.split('if [[ "$requested" != auto ]]; then', 1)[1].split('\n      fi', 1)[0]
assert "return 1" in forced_gpu_branch, "explicitly selected GPU must fail closed"
assert "cpu|unknown)" in offload_verify, "Auto must handle unverified GPU execution"
assert 'if [[ "$processor" != cpu ]]; then' in offload_verify, "Auto CPU recovery needs runtime processor proof"
# v14.7.0 same-version Hermes API convergence after resource reconciliation:
# a generic HTTP success (including an unrelated listener) cannot claim that
# Hermes is healthy, and final resource changes require a second bounded barrier.
hermes_health = cfg[cfg.index("hermes_api_health_ok() {"):cfg.index("hermes_api_container_health_ok() {")]
assert "curl -fsS --noproxy '*'" in hermes_health
assert '.status == "ok" and .platform == "hermes-agent"' in hermes_health
wait_api = cfg[cfg.index("wait_hermes_gateway_surfaces() {"):cfg.index("verify_prepare_config() {")]
assert "hermes_api_health_ok" in wait_api
assert 'quiet="${3:-false}"' in wait_api
assert "diagnose_hermes_api_readiness" in wait_api
verify_reconcile_api = cfg[cfg.index("verify_reconcile() {"):cfg.index("verify_kanban_gateway() {")]
verify_kanban_api = cfg[cfg.index("verify_kanban_gateway() {"):cfg.index("verify_finalize() {")]
assert "if ! hermes_api_health_ok; then" in verify_reconcile_api
assert "diagnose_hermes_api_readiness" in verify_reconcile_api
assert "hermes_api_health_ok || { kanban_gateway_check_failed hermes_api; return 1; }" in verify_kanban_api
stage_reconcile_api = cfg[cfg.index("stage_reconcile() {"):cfg.index("stage_kanban_gateway() {")]
assert stage_reconcile_api.index('resource-burst-controller.py --reconcile-static') < stage_reconcile_api.index("wait_hermes_gateway_surfaces 'post-resource reconciliation' 15 true")
assert stage_reconcile_api.index("wait_hermes_gateway_surfaces 'post-resource reconciliation' 15 true") < stage_reconcile_api.index("start_or_restart_default_gateway_exact", stage_reconcile_api.index("resource-burst-controller.py --reconcile-static"))
assert "if hermes_api_container_health_ok; then" in stage_reconcile_api
assert "if hermes_api_health_ok; then" in stage_reconcile_api
assert "not restarting a healthy API process" in stage_reconcile_api
assert "wait_matrix_adapter_runtime_configure default data/hermes/gateway_state.json matrix 30" in stage_reconcile_api
assert "wait_live_multiplex_gateway_configure 30" in stage_reconcile_api
# No untrusted package installation or whole-container restart during API repair.
api_recovery = stage_reconcile_api[stage_reconcile_api.index("wait_hermes_gateway_surfaces 'post-resource reconciliation'"):]
assert 'docker compose restart hermes' not in api_recovery
assert 'docker restart hermes-agent' not in api_recovery
assert 'pnpm install' not in api_recovery

# Execute the actual shell functions under mocked health signals. These cases
# are completely system-independent: no network, Docker or WSL is needed.
api_health_fn = cfg[cfg.index("hermes_api_health_ok() {"):cfg.index("\n}", cfg.index("hermes_api_health_ok() {")) + 2]
for raw, expected in (
    ('{"status":"ok","platform":"hermes-agent"}', 0),
    ('{"status":"ok","platform":"unrelated-service"}', 1),
    ('{"status":"failed","platform":"hermes-agent"}', 1),
    ('Unauthorized', 1),
):
    harness = 'set -Eeuo pipefail\nHERMES_API_HOST_PORT=8642\ncurl() { printf %s "$MOCK_HEALTH_JSON"; }\n' + api_health_fn + '\nhermes_api_health_ok\n'
    env = dict(os.environ, MOCK_HEALTH_JSON=raw)
    observed = subprocess.run(['bash', '-c', harness], env=env, capture_output=True, text=True, timeout=10)
    assert (observed.returncode == 0) == (expected == 0), (raw, observed.returncode, observed.stderr)

post_resource_recovery = stage_reconcile_api[
    stage_reconcile_api.index("# A resource/Compose reconciliation can interrupt gateway responsiveness"):
    stage_reconcile_api.index("\nreturn 0\n}\n", stage_reconcile_api.index("# A resource/Compose reconciliation can interrupt gateway responsiveness"))
]
# Execute the production phase logger as well, rather than bypassing a newly
# introduced dependency. Mock only its persistent state writer in this harness.
operation_start = cfg.index("record_operation() {")
operation_fn = cfg[operation_start:cfg.index("\n}", operation_start) + 2]
# The once-only retry must not occur if the API is healthy but the Dashboard is
# down, or if the container API is healthy but its host publication is broken.
for scenario, expect_success, restart_expected in (
    ('settled', True, False),
    ('dashboard_only', False, False),
    ('host_port_only', False, False),
    ('restart_success', True, True),
    ('restart_fails', False, True),
    ('restart_no_api', False, True),
):
    with tempfile.TemporaryDirectory() as temporary:
        temp = Path(temporary)
        (temp / '.installer-managed-profiles').write_text('assistant\n', encoding='utf-8')
        (temp / '.installer-gateway-multiplex-owned').touch()
        harness = r'''set -Eeuo pipefail
call=0
CURRENT_STAGE=reconcile
CURRENT_OPERATION=resource-reconciliation
OPERATION_STARTED=$SECONDS
api_before_resource=verified
state_mark() {
  [[ "$#" == 3 && "$1" == reconcile && "$2" == running ]] || return 98
  printf '%s\n' "$3" >> operation-trace
}
wait_hermes_gateway_surfaces() {
  call=$((call + 1))
  printf 'wait\n' >> trace
  case "$SCENARIO" in
    settled) return 0 ;;
    restart_success) [[ "$call" -ge 2 ]] ;;
    *) return 1 ;;
  esac
}
hermes_api_health_ok() { [[ "$SCENARIO" == dashboard_only ]]; }
hermes_api_container_health_ok() { [[ "$SCENARIO" == host_port_only ]]; }
start_or_restart_default_gateway_exact() {
  printf 'restart\n' >> trace
  [[ "$SCENARIO" != restart_fails ]]
}
diagnose_hermes_api_readiness() { printf 'diagnose\n' >> trace; }
opt_bool() { printf 'true\n'; }
wait_matrix_adapter_runtime_configure() { printf 'matrix\n' >> trace; }
wait_live_multiplex_gateway_configure() { printf 'multiplex\n' >> trace; }
''' + operation_fn + '\nrun_post_resource_recovery() {\n' + post_resource_recovery + '\nreturn 0\n}\nrun_post_resource_recovery\n'
        env = dict(os.environ, SCENARIO=scenario)
        result = subprocess.run(['bash', '-c', harness], cwd=temp, env=env, capture_output=True, text=True, timeout=10)
        # A missing helper or invalid top-level return must never masquerade as
        # an expected operational failure. The real recovery path returns 1.
        assert result.returncode == (0 if expect_success else 1), (scenario, result.returncode, result.stderr)
        assert 'command not found' not in result.stderr and "can only `return" not in result.stderr, result.stderr
        events = (temp / 'operation-trace').read_text(encoding='utf-8').splitlines()
        assert len(events) == 1 and re.fullmatch(r'operation=final-gateway-readiness; previous=resource-reconciliation; elapsed=\d+s', events[0]), (scenario, events)
        assert 'Installer operation: reconcile / final-gateway-readiness' in result.stdout, (scenario, result.stdout)
        calls = (temp / 'trace').read_text(encoding='utf-8').splitlines()
        assert ('restart' in calls) == restart_expected, (scenario, calls)
        assert calls.count('restart') <= 1, (scenario, calls)
        if restart_expected:
            assert 'diagnose' in calls and calls.index('diagnose') < calls.index('restart'), calls
        if scenario == 'restart_success':
            assert calls[-2:] == ['matrix', 'multiplex'], calls
        if scenario in {'dashboard_only', 'host_port_only'}:
            assert 'diagnose' in calls and 'restart' not in calls, (scenario, calls)

assert 'details.append(f"GPU execution verified at runtime by ollama ps ({resolved_accel})")' in audit

# Native Windows Ollama is advisory/user-owned: LatticeVale documents conservative
# recommendations but does not silently set global Windows GPU/resource variables.
assert 'OLLAMA_NUM_PARALLEL", "1", "User"' in installer
assert "OLLAMA_GPU_OVERHEAD" in installer and "does not silently set a global Windows value" in installer

# Existing-install migration remains preservation-first and policy changes force
# resource reconciliation rather than wiping state.
for marker in (
    "Resume / repair", "repair_runtime_policy", "state_mark infrastructure pending",
    "state_mark reconcile pending", "--refresh-resource-policy",
):
    assert marker in cfg, marker

# Release-tree contamination must be impossible to hide behind the test runner.
for bad in ("__pycache__", ".pyc", ".pyo"):
    assert bad in runner, bad
assert "PYTHONDONTWRITEBYTECODE" in runner

# Active documentation describes 14.6.2/policy v13; historical release notes retain
# the 14.5.42 provenance this fixture protects.
current_docs = [
    REPO / "README.md", ROOT / "README.md", ROOT / "AUDIT.md", REPO / "docs/README.md",
    REPO / "docs/FEATURES.md", REPO / "docs/Instructions.txt", REPO / "docs/RELEASE.md",
    REPO / "docs/SUPPORT.md", REPO / "docs/RESOURCE-POLICY.md", REPO / "docs/GPU-BACKENDS.md",
]
for path in current_docs:
    text = path.read_text(encoding="utf-8")
    assert "14.6.2" in text, path
for path in (REPO / "README.md", ROOT / "README.md", REPO / "docs/README.md", REPO / "docs/FEATURES.md", REPO / "docs/RESOURCE-POLICY.md"):
    text = path.read_text(encoding="utf-8").lower()
    assert "policy v13" in text or "resource policy v13" in text, path
for path in (REPO / "docs/CHANGELOG.md", REPO / "docs/PATCH-NOTES.md"):
    assert "14.5.42" in path.read_text(encoding="utf-8"), path
root_readme=(REPO / "README.md").read_text(encoding="utf-8")
assert "Resume / repair installation" in root_readme
assert "resource-policy-report.txt" in root_readme
for path in (ROOT / "README.md", ROOT / "AUDIT.md", REPO / "docs/README.md", REPO / "docs/FEATURES.md", REPO / "docs/RELEASE.md", REPO / "docs/SUPPORT.md"):
    assert "resource-policy-report.txt" in path.read_text(encoding="utf-8"), path

print("v14.5.42 HARDWARE / CANONICAL RESOURCE / RELEASE CONSISTENCY FIXTURES: PASS")


# The container-local health probe must ignore proxies; otherwise a healthy local
# endpoint could be mislabeled down and trigger an unnecessary gateway restart.
inner = cfg[cfg.index('hermes_api_container_health_ok() {'):cfg.index('diagnose_hermes_api_readiness() {')]
assert 'urllib.request.ProxyHandler({})' in inner
# Exercise the real management waiter: a generic 200 with invalid JSON is not
# Hermes health. The stricter installer identity contract applies to manage too.
manage = (ROOT/'stack/manage.sh').read_text()
waiter = manage[manage.index('wait_hermes_gateway_surfaces_manage() {'):manage.index('matrix_backend_ready_from_hermes_manage() {')]
for raw, expected in (('{"status":"ok","platform":"hermes-agent"}',0),('{"status":"ok","platform":"other"}',1),('Unauthorized',1)):
    harness = r'''set -Eeuo pipefail
HERMES_API_HOST_PORT=8642
DASHBOARD_HOST_PORT=9119
opt_bool() { echo false; }
timeout() { return 0; }
curl() { printf '%s' "$MOCK_HEALTH_JSON"; }
sleep() { :; }
''' + waiter + '\nwait_hermes_gateway_surfaces_manage test\n'
    result=subprocess.run(['bash','-c',harness],env=dict(os.environ,MOCK_HEALTH_JSON=raw),capture_output=True,text=True,timeout=10)
    assert result.returncode == expected,(raw,result.returncode,result.stderr)
# Gateway diagnostic classifier emits only fixed category counts, never raw
# messages or secrets. It is diagnostic evidence, not an inference of causation.
start=cfg.index('import collections,json,re,sys',cfg.index('diagnose_hermes_api_readiness() {'))
end=cfg.index("\n' >&2 || true",start)
classifier=cfg[start:end]
secret='PRIVATE_FIXTURE_TOKEN_never_print'
result=subprocess.run([sys.executable,'-c',classifier],input=f'ERROR API server failed {secret}\nworker_receipt_timeout {secret}\nModuleNotFoundError {secret}\n',capture_output=True,text=True,timeout=10)
assert result.returncode==0 and secret not in result.stdout+result.stderr
assert '"api_start_error": 1' in result.stdout and '"receipt_timeout": 1' in result.stdout and '"dependency_error": 1' in result.stdout,result.stdout
print('PASS pre-recovery evidence, proxy-independent local probe, strict management API and classified diagnostic privacy')

from copy import deepcopy
from latticevale_arch import stable_hardware_material, fingerprint
original={'windows':{'gpus':[{'id':'gpu-a','vram':4096},{'id':'gpu-b','vram':8192}],
                     'nativeOllama':{'installed':True,'apiReady':False,'processRunning':False}},
          'wsl':{'cpuCount':4,'memoryMiB':8192,'nvidiaSmi':{'available':False,'exitCode':1,'error':'first'},
                 'vulkan':{'probeSucceeded':False,'exitCode':1,'error':'first'}},
          'qualification':{'observedCorePrerequisitesSatisfied':True},'directmlPrerequisites':{}}
changed=deepcopy(original); changed['windows']['gpus'].reverse()
changed['windows']['nativeOllama'].update(apiReady=True,processRunning=True,version='new')
changed['wsl']['nvidiaSmi'].update(exitCode=2,error='second'); changed['wsl']['vulkan'].update(exitCode=2,error='second')
assert fingerprint(original)!=fingerprint(changed)
assert fingerprint(stable_hardware_material(original))==fingerprint(stable_hardware_material(changed))
for key,new in [('cpuCount',8),('memoryMiB',16384)]:
    modified=deepcopy(changed);modified['wsl'][key]=new
    assert fingerprint(stable_hardware_material(original))!=fingerprint(stable_hardware_material(modified))
changed['windows']['gpus'][0]['vram']=12288
assert fingerprint(stable_hardware_material(original))!=fingerprint(stable_hardware_material(changed))
print('PASS 14.7.4 hardware identity: order, readiness and probe noise stable; actual resource changes detected')
