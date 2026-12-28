#!/usr/bin/env python3
from pathlib import Path
import subprocess

ROOT=Path(__file__).resolve().parents[1]
cfg=(ROOT/'stack/configure-stack.sh').read_text(encoding='utf-8')
version=(ROOT/'VERSION.txt').read_text(encoding='utf-8').strip()
assert version in {'14.4.85','14.5.0','14.5.1','14.5.2','14.5.3','14.5.4','14.5.42','14.5.43','14.5.44','14.5.45','14.5.46','14.5.47','14.6.0','14.6.1','14.6.2','14.6.3','14.6.4','14.6.5','14.6.6','14.6.7','14.6.9','14.7.0','14.7.1','14.7.2','14.7.3','14.7.4','14.7.5'}, version

# Regression observed on released Patch 1: docker compose reported all services up,
# but hermes-ollama was only Running (healthcheck still starting). stage_reconcile then
# finished and verify_reconcile immediately failed the repair with a generic message.
assert 'wait_managed_ollama_healthy()' in cfg
helper=cfg[cfg.index('wait_managed_ollama_healthy()'):cfg.index('ensure_matrix_online()', cfg.index('wait_managed_ollama_healthy()'))]
assert "[[ \"$status\" == healthy ]] && return 0" in helper
assert "[[ \"$status\" == unhealthy ]]" in helper
assert 'normal starting state' in helper

stage=cfg[cfg.index('stage_reconcile()'):cfg.index('stage_kanban_gateway()')]
compose='docker compose up -d --pull never --no-build --remove-orphans'
assert stage.index(compose) < stage.index('wait_managed_ollama_healthy 60') < stage.index('ensure_hermes_cli_started')
cli=cfg[cfg.index('ensure_hermes_cli_started() {'):cfg.index('stage_reconcile() {')]
assert cli.index('docker compose up -d --pull never --no-build hermes') < cli.index('hermes --version')
assert 'while (( SECONDS < deadline ))' in cli
assert 'wait_matrix_backend_from_hermes 60' in stage
restart=stage.index('start_or_restart_default_gateway_exact')
post=stage.rindex("wait_hermes_gateway_surfaces 'reconcile gateway restart' 60")
assert 'wait_http Hermes-API' not in stage[:restart]
assert 'wait_http Dashboard' not in stage[:restart]
assert restart < post

verify=cfg[cfg.index('verify_reconcile()'):cfg.index('verify_kanban_gateway()')]
assert "managed Ollama is not healthy" in verify
assert 'Synapse is not reachable as synapse:8008 from inside hermes-agent' in verify
for component in ('Hermes CLI','Hermes API','Dashboard','SearXNG','QMD','Honcho API'):
    assert component in verify, component

checkpoint=cfg[cfg.index('checkpoint_revision()'):cfg.index('matrix_profile_activation_pending()')]
assert "reconcile) printf '5'" in checkpoint
assert "kanban_gateway) printf '5'" in checkpoint  # v14.4.85 final candidate advances the final gateway lifecycle stage too.

# Execute the bounded Ollama waiter with a mocked Docker health sequence. This proves
# normal 'starting' is tolerated and eventually succeeds, while terminal 'unhealthy'
# fails immediately rather than being incorrectly accepted.
func_start=cfg.index('wait_managed_ollama_healthy() {')
func_end=cfg.index('\nensure_matrix_online() {', func_start)
func=cfg[func_start:func_end]
mock_ok=f'''set -e
managed_ollama_enabled() {{ return 0; }}
countfile=$(mktemp)
echo 0 > "$countfile"
docker() {{
  if [ "$1" = inspect ]; then
    n=$(cat "$countfile"); n=$((n+1)); echo "$n" > "$countfile"
    if [ "$n" -lt 3 ]; then echo starting; else echo healthy; fi
  else
    return 0
  fi
}}
sleep() {{ :; }}
{func}
wait_managed_ollama_healthy 5
rm -f "$countfile"
'''
r=subprocess.run(['bash','-c',mock_ok],capture_output=True,text=True)
assert r.returncode == 0, r.stderr
mock_bad=f'''set -e
managed_ollama_enabled() {{ return 0; }}
docker() {{ if [ "$1" = inspect ]; then echo unhealthy; else return 0; fi; }}
sleep() {{ :; }}
{func}
wait_managed_ollama_healthy 5
'''
r=subprocess.run(['bash','-c',mock_bad],capture_output=True,text=True)
assert r.returncode != 0
assert 'became unhealthy' in r.stderr

r=subprocess.run(['bash','-n',str(ROOT/'stack/configure-stack.sh')],capture_output=True,text=True)
assert r.returncode == 0, r.stderr
print('v14.4.85 RECONCILE STARTUP FIXTURES: PASS')

# Real helper execution: a stopped stack starts only Hermes; a running
# stack does not repeat Compose startup. Both must pass a real CLI probe.
for running in ('true','false'):
    script='''set -eu
running="$1"
docker() { printf '%s\n' "$running"; }
timeout() {
  if [[ "$*" == *"docker compose up"* ]]; then echo compose-started; return 0; fi
  if [[ "$*" == *"hermes --version"* ]]; then return 0; fi
  return 1
}
''' + cli + '\nensure_hermes_cli_started\n'
    result=subprocess.run(['bash','-c',script,'fixture',running],capture_output=True,text=True)
    assert result.returncode==0,result.stderr
    assert ('compose-started' in result.stdout)==(running=='false'),result.stdout
print('PASS stopped/running Hermes startup barrier')

# Preserve the distinction between CLI availability and dependency synchronization.
# Both the Docker client and the in-container process must have bounded lifetimes.
assert 'docker exec -u hermes hermes-agent timeout --kill-after=2s' in cli
assert 'outer_limit=$((probe_limit+4))' in cli
warning_script = """set -eu
docker() { echo true; }
timeout() {
  if [[ "$*" == *"hermes --version"* ]]; then
    echo 'dependency lock still held after 10.0s; continuing without it (private path)' >&2
    echo 'Hermes Agent fixture'
    return 0
  fi
  return 1
}
""" + cli + '\nensure_hermes_cli_started\n'
result = subprocess.run(['bash','-c',warning_script],capture_output=True,text=True)
assert result.returncode==0,result.stderr
assert 'CLI availability is not dependency synchronization' in result.stderr
assert 'private path' not in result.stderr
print('PASS bounded CLI startup and sanitized contention warning')
