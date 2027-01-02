#!/usr/bin/env python3
from pathlib import Path
import subprocess

ROOT=Path(__file__).resolve().parents[1]
cfg=(ROOT/'stack/configure-stack.sh').read_text(encoding='utf-8')
manage=(ROOT/'stack/manage.sh').read_text(encoding='utf-8')
version=(ROOT/'VERSION.txt').read_text(encoding='utf-8').strip()
assert version in {'14.4.85','14.5.0','14.5.1','14.5.2','14.5.3','14.5.4','14.5.42','14.5.43','14.5.44','14.5.45','14.5.46','14.5.47','14.6.0','14.6.1','14.6.2','14.6.3','14.6.4','14.6.5','14.6.6','14.6.7','14.6.9','14.7.0','14.7.1','14.7.2','14.7.3','14.7.4','14.7.5'}, version

stage=cfg[cfg.index('stage_reconcile()'):cfg.index('stage_kanban_gateway()')]
restart=stage.index('start_or_restart_default_gateway_exact')
post=stage.rindex("wait_hermes_gateway_surfaces 'reconcile gateway restart' 60")
assert restart < post
# v14.6.1 patch: API/Dashboard are gateway-owned surfaces. A stopped-stack repair
# must not gate on them before the default gateway start/restart that restores them.
pre=stage[:restart]
assert 'wait_http Hermes-API' not in pre
assert 'wait_http Dashboard' not in pre
assert restart < post
assert post > stage.index('wait_http Honcho')

kanban=cfg[cfg.index('stage_kanban_gateway()'):cfg.index('stage_finalize()')]
assert 'start_or_restart_default_gateway_exact' in kanban
assert kanban.index('start_or_restart_default_gateway_exact') < kanban.index("wait_hermes_gateway_surfaces 'Kanban/final gateway reload' 60")
verify=cfg[cfg.index('verify_kanban_gateway()'):cfg.index('verify_finalize()')]
# The canonical API verifier owns host-port lookup and validates Hermes' JSON
# identity; a generic HTTP 200 must not satisfy installation readiness.
api_helper=cfg[cfg.index('hermes_api_health_ok() {'):cfg.index('hermes_api_container_health_ok() {')]
assert 'HERMES_API_HOST_PORT' in api_helper
assert '.status == "ok"' in api_helper and '.platform == "hermes-agent"' in api_helper
assert 'hermes_api_health_ok' in verify
assert 'DASHBOARD_HOST_PORT' in verify
assert 'matrix_backend_ready_from_hermes' in verify

checkpoint=cfg[cfg.index('checkpoint_revision()'):cfg.index('matrix_profile_activation_pending()')]
assert "reconcile) printf '5'" in checkpoint
assert "kanban_gateway) printf '5'" in checkpoint

for marker in (
    "wait_hermes_gateway_surfaces_manage 'stack start/gateway reconciliation'",
    "wait_hermes_gateway_surfaces_manage 'stack restart/gateway reconciliation'",
    "wait_hermes_gateway_surfaces_manage 'stack update/gateway reconciliation'",
):
    assert marker in manage, marker

# Execute only the waiter with mocked runtime state. The API is unavailable for two
# polls after a simulated gateway restart, then returns; the waiter must tolerate it.
start=cfg.index('wait_hermes_gateway_surfaces() {')
end=cfg.index('\nverify_prepare_config() {', start)
func=cfg[start:end]
mock = r'''set -e
countfile=$(mktemp)
echo 0 > "$countfile"
opt_bool() { [ "$1" = dashboard ] && echo true || echo false; }
# Exercise the canonical Hermes-only health gate independently from the
# generic dashboard HTTP health checker. Fail two times then succeed.
hermes_api_health_ok() {
  n=$(cat "$countfile"); n=$((n+1)); echo "$n" > "$countfile"
  [ "$n" -ge 3 ]
}
http_status_ok() { return 0; }
docker() { return 0; }
timeout() {
  while [ $# -gt 0 ]; do
    case "$1" in
      --foreground) shift ;;
      --kill-after=*) shift ;;
      [0-9]*s) shift; break ;;
      *) break ;;
    esac
  done
  "$@"
}
sleep() { :; }
''' + func + r'''
wait_hermes_gateway_surfaces test 5
[ "$(cat "$countfile")" -eq 3 ]
rm -f "$countfile"
'''
r=subprocess.run(['bash','-c',mock],capture_output=True,text=True)
assert r.returncode == 0, r.stderr

for f in ('configure-stack.sh','manage.sh'):
    r=subprocess.run(['bash','-n',str(ROOT/'stack'/f)],capture_output=True,text=True)
    assert r.returncode == 0, r.stderr
print('v14.4.85 POST-GATEWAY READINESS FIXTURES: PASS')

# Run the actual shell verifier with injected failures, including profile-specific
# branches; diagnostics must name the failed check without leaking profile names.
import tempfile
helper=cfg[cfg.index('kanban_gateway_check_failed() {'):cfg.index('\nverify_finalize()')]
harness=r'''
set -u -o pipefail
scenario="$1"; CURRENT_FAILURE_DETAIL='old'; DASHBOARD_HOST_PORT=9119
opt_bool() { echo true; }
docker() {
 case "$*" in
  'compose ps'*) [[ "$scenario" != hermes_container ]] && echo hermes ;;
  *'hermes --version'*) [[ "$scenario" != hermes_cli ]] ;;
  *) return 1 ;;
 esac
}
hermes_api_health_ok() { [[ "$scenario" != hermes_api ]]; }
http_status_ok() { [[ "$scenario" != dashboard ]]; }
matrix_client_api_ready() { [[ "$scenario" != matrix_host_api ]]; }
matrix_backend_ready_from_hermes() { [[ "$scenario" != matrix_container_api ]]; }
verify_matrix_adapter_runtime_configure() {
 if [[ "$1" == default && "$3" == matrix ]]; then [[ "$scenario" != matrix_default_adapter ]];
 elif [[ "$1" == default ]]; then [[ "$scenario" != matrix_shared_profile_adapter ]];
 else [[ "$scenario" != matrix_standalone_adapter ]]; fi
}
verify_live_multiplex_gateway_configure() { [[ "$scenario" != multiplex_roster ]]; }
read_env_file_value_optional() {
 [[ "$scenario" == matrix_profile_provisioning ]] && echo invalid || echo complete
}
profile_gateway_is_explicit_standalone_configure() { [[ "$scenario" == matrix_standalone_adapter ]]; }
jq() { echo sampleprofile; }
timeout() { [[ "$scenario" != kanban_cli ]]; }
'''+helper+r'''
rc=0; verify_kanban_gateway || rc=$?
printf 'RESULT=%s DETAIL=%s\n' "$rc" "$CURRENT_FAILURE_DETAIL"
'''
with tempfile.TemporaryDirectory() as temp:
    root=Path(temp)
    (root/'.installer-managed-profiles').write_text('sampleprofile\n')
    for check in ('hermes_container','hermes_cli','hermes_api','dashboard','matrix_host_api',
                  'matrix_container_api','matrix_default_adapter','multiplex_ownership',
                  'multiplex_roster','matrix_profile_provisioning','matrix_standalone_adapter',
                  'matrix_shared_profile_adapter','kanban_cli','success'):
        marker=root/'.installer-gateway-multiplex-owned'
        if check=='multiplex_ownership': marker.unlink(missing_ok=True)
        else: marker.touch()
        result=subprocess.run(['bash','-c',harness,'fixture',check],cwd=root,text=True,capture_output=True,timeout=10)
        assert result.returncode == 0,(check,result.stderr)
        if check=='success': assert 'RESULT=0 DETAIL=' in result.stdout,(check,result.stdout)
        else:
            assert f'RESULT=1 DETAIL=kanban_gateway_check={check}' in result.stdout,(check,result.stdout,result.stderr)
            assert 'sampleprofile' not in result.stderr,(check,result.stderr)
print('PASS gateway verification diagnostics: all checks fail closed and omit profile names')

# Exercise the real stage wrapper, including its persisted failure detail and
# quiet pre-check, not just the verifier in isolation.
stage_wrapper=cfg[cfg.index('verify_stage_after_action() {'):cfg.index('\nhttp_status_ok() {')]
stage_harness=r'''
set -u
SECONDS=0; CURRENT_FAILURE_DETAIL=''
checkpoint_bypass_requested() { return 0; }
state_stage_revision_stale() { return 1; }
state_mark() { printf '%s|%s|%s\n' "$1" "$2" "${3:-}" >> "$1.log"; }
fake_action() { return 0; }
fake_verify() { CURRENT_FAILURE_DETAIL=kanban_gateway_check=kanban_cli; return 1; }
'''+stage_wrapper+r'''
rc=0
run_stage kanban_gateway test fake_verify fake_action || rc=$?
printf 'rc=%s detail=%s\n' "$rc" "$CURRENT_FAILURE_DETAIL"
'''
with tempfile.TemporaryDirectory() as temp:
    result=subprocess.run(['bash','-c',stage_harness],cwd=temp,text=True,capture_output=True,timeout=10)
    assert result.returncode==0 and 'rc=1 detail=kanban_gateway_check=kanban_cli' in result.stdout
    log=(Path(temp)/'kanban_gateway.log').read_text()
    assert 'broken|post-stage verification failed; kanban_gateway_check=kanban_cli' in log
    assert '|done|' not in log
print('PASS final stage stores failed-check label and never marks failed verification done')

# Simulate transient, persistent, and unrelated failure classes through the actual retry helper.
retry=cfg[cfg.index('verify_stage_after_action() {'):cfg.index('\nrun_stage() {')]
script=r"""
set -u
scenario=$1; file=$2; CURRENT_FAILURE_DETAIL=
sleep() { :; }
verifier() {
 n=0; [[ ! -f $file ]] || read -r n < "$file"; n=$((n+1)); echo "$n" > "$file"
 if [[ $scenario == transient && $n -ge 3 ]]; then CURRENT_FAILURE_DETAIL=; return 0; fi
 if [[ $scenario == unrelated ]]; then CURRENT_FAILURE_DETAIL=kanban_gateway_check=hermes_api; else CURRENT_FAILURE_DETAIL=kanban_gateway_check=matrix_default_adapter; fi
 return 1
}
"""+retry+r"""
rc=0; verify_stage_after_action kanban_gateway verifier || rc=$?
echo rc=$rc detail=$CURRENT_FAILURE_DETAIL
"""
with tempfile.TemporaryDirectory() as temp:
 for scenario,expected_rc,expected_count in [('transient',0,3),('persistent',1,4),('unrelated',1,1)]:
  f=Path(temp)/scenario
  r=subprocess.run(['bash','-c',script,'fixture',scenario,str(f)],capture_output=True,text=True,timeout=10)
  assert r.returncode==0 and f'rc={expected_rc}' in r.stdout and int(f.read_text())==expected_count,(scenario,r.stdout,r.stderr)
print('PASS bounded gateway state retries: eventual convergence, persistent failure, and immediate unrelated failure')
