#!/usr/bin/env python3
"""Regression reproducer: configured provider is not usable at Hermes's floor.

This intentionally fails on the unpatched 14.7.4 source.  It exercises the
actual shell verifier with synthetic provider configuration, no Docker, no
model, and no GPU.  It is not an end-to-end qualification.
"""
from pathlib import Path
import subprocess
import tempfile
import unittest
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "stack"))
SOURCE = ROOT / 'stack/configure-stack.sh'


def actual_verifier() -> str:
    source = SOURCE.read_text(encoding='utf-8')
    start = source.index('verify_provider() {')
    end = source.index('\nprofile_gateway_s6_state() {', start)
    return source[start:end]


def actual_context_preflight() -> str:
    source = SOURCE.read_text(encoding='utf-8')
    start = source.index('verify_managed_directml_context_floor() {')
    end = source.index('\nverify_reconcile() {', start)
    return source[start:end]


class InstallerContextTests(unittest.TestCase):
    def test_unreadable_provider_does_not_leak_configuration(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / 'data/hermes').mkdir(parents=True)
            (root / 'data/hermes/config.yaml').write_text(
                'model: [private-fixture-token\n', encoding='utf-8')
            script = r'''
hermes_model_configured() { return 0; }
opt_bool() { printf true; }
local_text_context_length() { printf 8192; }
local_text_model_name() { printf Qwen/Qwen2.5-1.5B-Instruct; }
local_text_openai_base_url() { printf http://directml.host:11436/v1; }
''' + '\n' + actual_verifier() + '\nif verify_provider; then exit 0; else exit 1; fi\n'
            result = subprocess.run(['bash', '-c', script], cwd=root, capture_output=True, text=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertNotIn('private-fixture-token', result.stdout + result.stderr)

    def test_valid_provider_is_accepted(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / 'data/hermes').mkdir(parents=True)
            (root / 'secrets').mkdir()
            (root / 'data/hermes/config.yaml').write_text(
                'model:\n  default: Qwen/Qwen2.5-1.5B-Instruct\n'
                '  provider: custom\n  base_url: http://directml.host:11436/v1\n'
                '  context_length: 8192\n  api_mode: chat_completions\n  api_key: fixture-token\n', encoding='utf-8')
            (root / 'secrets/directml-gateway.env').write_text('TOKEN=fixture-token\n', encoding='utf-8')
            script = r'''
hermes_model_configured() { return 0; }
opt_bool() { printf true; }
local_text_context_length() { printf 8192; }
local_text_model_name() { printf Qwen/Qwen2.5-1.5B-Instruct; }
local_text_openai_base_url() { printf http://directml.host:11436/v1; }
''' + '\n' + actual_verifier() + '\nif verify_provider; then exit 0; else exit 1; fi\n'
            result = subprocess.run(['bash', '-c', script], cwd=root, capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)

    def test_provider_verification_propagates_token_mismatch(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / 'data/hermes').mkdir(parents=True)
            (root / 'secrets').mkdir()
            (root / 'data/hermes/config.yaml').write_text(
                'model:\n  default: Qwen/Qwen2.5-1.5B-Instruct\n'
                '  provider: custom\n  base_url: http://directml.host:11436/v1\n'
                '  context_length: 8192\n  api_mode: chat_completions\n  api_key: wrong-token\n', encoding='utf-8')
            (root / 'secrets/directml-gateway.env').write_text('TOKEN=fixture-token\n', encoding='utf-8')
            script = r'''
hermes_model_configured() { return 0; }
opt_bool() { printf true; }
local_text_context_length() { printf 8192; }
local_text_model_name() { printf Qwen/Qwen2.5-1.5B-Instruct; }
local_text_openai_base_url() { printf http://directml.host:11436/v1; }
''' + '\n' + actual_verifier() + '\nif verify_provider; then exit 0; else exit 1; fi\n'
            result = subprocess.run(['bash', '-c', script], cwd=root, capture_output=True, text=True)
            self.assertNotEqual(result.returncode, 0, 'installer accepted a mismatched gateway token')
            self.assertNotIn('fixture-token', result.stdout + result.stderr)
            self.assertNotIn('wrong-token', result.stdout + result.stderr)

    def test_provider_verification_refuses_directml_below_hermes_floor(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / 'data/hermes').mkdir(parents=True)
            (root / 'secrets').mkdir()
            (root / 'data/hermes/config.yaml').write_text(
                'model:\n  default: Qwen/Qwen2.5-1.5B-Instruct\n'
                '  provider: custom\n  base_url: http://directml.host:11436/v1\n'
                '  context_length: 8192\n  api_mode: chat_completions\n  api_key: fixture-token\n', encoding='utf-8')
            (root / 'secrets/directml-gateway.env').write_text('TOKEN=fixture-token\n', encoding='utf-8')
            script = r'''
opt_bool() { printf true; }
directml_text_enabled() { return 0; }
adaptive_directml_context_length() { printf 8192; }
timeout() { shift 3; "$@"; }
docker() { printf 64000; }
''' + '\n' + actual_context_preflight() + '\nverify_managed_directml_context_floor\n'
            result = subprocess.run(['bash', '-c', script], cwd=root, capture_output=True, text=True)
            self.assertNotEqual(result.returncode, 0,
                                'installer accepted 8192 despite a known 64000 minimum')
            self.assertIn('context incompatible', result.stderr)
            self.assertNotIn('fixture-token', result.stdout + result.stderr)

    def test_context_preflight_is_not_full_qualification(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / 'data/hermes').mkdir(parents=True)
            (root / 'data/hermes/config.yaml').write_text(
                'model:\n  context_length: 65536\n', encoding='utf-8')
            script = r'''
opt_bool() { printf true; }
directml_text_enabled() { return 0; }
adaptive_directml_context_length() { printf 8192; }
timeout() { shift 3; "$@"; }
docker() { printf 64000; }
''' + '\n' + actual_context_preflight() + '\nverify_managed_directml_context_floor\n'
            result = subprocess.run(['bash', '-c', script], cwd=root, capture_output=True, text=True)
            self.assertNotEqual(result.returncode, 0, result.stderr)
            self.assertIn('exceeds production policy ceiling', result.stderr)

    def test_unavailable_minimum_fails_closed_without_secrets(self):
        script = r'''
opt_bool() { printf true; }
directml_text_enabled() { return 0; }
adaptive_directml_context_length() { printf 8192; }
timeout() { return 1; }
''' + '\n' + actual_context_preflight() + '\nverify_managed_directml_context_floor\n'
        result = subprocess.run(['bash', '-c', script], capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('unverified', result.stderr)

    def test_other_backends_are_not_blocked(self):
        script = r'''
opt_bool() { printf true; }
directml_text_enabled() { return 1; }
timeout() { exit 99; }
''' + '\n' + actual_context_preflight() + '\nverify_managed_directml_context_floor\n'
        result = subprocess.run(['bash', '-c', script], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_context_preflight_warns_without_blocking_other_repair(self):
        source = SOURCE.read_text(encoding='utf-8')
        reconcile = source.rindex("run_stage reconcile 'Reconcile and health-check the complete Docker stack'")
        gateway = source.rindex("run_stage kanban_gateway 'Initialize Kanban and reload the Hermes gateway'")
        segment = source[reconcile:gateway]
        self.assertIn('verify_managed_directml_context_floor', segment)
        self.assertIn('local chat may fail', segment)
        self.assertNotIn('exit 1', segment)

    def test_out_of_range_minimum_fails_closed(self):
        script = r'''
opt_bool() { printf true; }
directml_text_enabled() { return 0; }
adaptive_directml_context_length() { printf 8192; }
timeout() { printf 18446744073709551617; }
''' + '\n' + actual_context_preflight() + '\nverify_managed_directml_context_floor\n'
        result = subprocess.run(['bash', '-c', script], capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('invalid', result.stderr)


class TerminalStatusTests(unittest.TestCase):
    def test_same_run_context_status_controls_windows_completion(self):
        import json, os
        source = SOURCE.read_text()
        start = source.index('state_finish() {')
        end = source.index('\non_error()', start)
        finish = source[start:end]
        ps = (ROOT/'Install-LatticeVale.ps1').read_text()
        probe = ps.split("$directmlContextProbe = @'\n",1)[1].split("\n'@",1)[0]
        self.assertIn("elseif ($directmlContextPending)", ps)
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp); state=root/'.installer-state.json'
            env=dict(os.environ, PYTHONPATH=str(ROOT/'stack'), PYTHONDONTWRITEBYTECODE='1')
            for status,expected in (('PENDING','PENDING'),('NOT_SELECTED','PENDING'),
                                    ('CONFIGURATION_CHECK_PASSED','PASSED')):
                state.write_text(json.dumps({'runId':'fixture-current','status':'running'}))
                result=subprocess.run(['bash','-c',finish+'\nSTATE_FILE=.installer-state.json; directml_context_status="$1"; state_finish','bash',status],
                                      cwd=root,env=env,text=True,capture_output=True)
                self.assertEqual(result.returncode,0,result.stderr)
                self.assertEqual(json.loads(state.read_text())['directmlHermesContext']['status'],status)
                for run,want in (('fixture-current',expected),('fixture-stale','PENDING')):
                    result=subprocess.run(['python3','-B','-c',probe,str(state),run],capture_output=True,text=True)
                    self.assertEqual(result.returncode,0,result.stderr)
                    self.assertEqual(result.stdout.strip(),want)


    def test_audit_reports_pending_context_separately_from_service_health(self):
        import json, os
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp)
            (root/'install-options.json').write_text(json.dumps(
                {'hermesLocalAI':True,'useGpuAcceleration':True,'localTextBackend':'directml'}))
            state=root/'.installer-state.json'
            for record_run,expected in (('current','PENDING'),('old','UNVERIFIED')):
                state.write_text(json.dumps({'runId':'current','status':'complete',
                    'directmlHermesContext':{'status':'PENDING','runId':record_run}}))
                result=subprocess.run(['python3','-B',str(ROOT/'stack/state-audit.py'),
                    '--stack',str(root),'--offline','--json'],capture_output=True,text=True,
                    env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1'))
                self.assertEqual(result.returncode,0,result.stderr)
                report=json.loads(result.stdout)
                self.assertEqual(report['directmlHermesContextObservation']['status'],expected)
                self.assertTrue(report['verificationPending'])
                self.assertEqual(report['inferenceVerification']['directml'],'NOT_TESTED')


class BundledAuditStagingTests(unittest.TestCase):
    def test_staged_architecture_can_import_context_policy_before_bootstrap(self):
        import re, shutil
        source = (ROOT / "Install-LatticeVale.ps1").read_text(encoding="utf-8-sig")
        start = source.index("function Invoke-BundledStackAudit(")
        body = source[start:source.index("\nfunction ", start+1)]
        # Use actual PowerShell staging mappings rather than importing the
        # installed stack (which could hide an omitted bundled dependency).
        with tempfile.TemporaryDirectory() as temp:
            target = Path(temp)
            for variable, relative in re.findall(r"\$(\w+) = Join-Path \$PSScriptRoot 'stack\\([^']+)'", body):
                if f'Copy-LocalFileToWslRoot $Name ${variable} "$stageLinux/{relative}"' in body:
                    shutil.copyfile(ROOT / "stack" / relative, target / relative)
            self.assertTrue((target / "directml_context_qualification.py").is_file())
            result = subprocess.run([sys.executable, "-B", "-c",
                'from latticevale_arch import directml_context_recommendation; '
                'assert directml_context_recommendation(12468,12243,"Qwen/Qwen3.5-0.8B")==64000'],
                cwd=target, text=True, capture_output=True)
            self.assertEqual(result.returncode,0,result.stderr)


class TrialAdmissionTests(unittest.TestCase):
    """Execute the shipped shell trial with fake observations, no process kills/GPU/network."""
    def trial(self, initial=5600, after=9000, health=None, owned=True, reachable=False, locked=False, import_failure=False):
        import json, os
        gateway = ROOT / 'stack/directml-gateway.sh'
        source = gateway.read_text(encoding='utf-8')
        body = source[source.index('qualify_candidate() ('):source.index('\ncase "${1:-status}"', source.index('qualify_candidate() ('))]
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root/'data/latticevale').mkdir(parents=True)
            (root/'data/latticevale/backend-capabilities.json').write_text(json.dumps({
                'adapterSelection': {'selected': {'directmlAdmission': {'memoryKind':'dedicated','capacityMiB':12000}}},
                'selection': {'ollamaAcceleration':'cpu'}}))
            (root/'install-options.json').write_text('{"hermesLocalAI":true}')
            (root/'.env').write_text('LATTICEVALE_OLLAMA_ACCELERATION=cpu\n')
            candidate_root = root/'data/directml/qualification-qwen35-v510'
            from directml_context_qualification import CANDIDATE_VENV
            venv = candidate_root/CANDIDATE_VENV/'bin'
            venv.mkdir(parents=True)
            # Existing withdrawn candidate environment and model cache must not
            # be modified during provisioning or failed lazy import.
            old = candidate_root/'venv/bin'
            old.mkdir(parents=True)
            (old/'python').write_text('old runtime sentinel')
            cache = candidate_root/'hf-cache'
            cache.mkdir()
            (cache/'model-sentinel').write_text('cached model')

            (venv/'python').write_text('#!/bin/bash\necho dependencies >> "$PWD/trace"\nexit 0\n')
            (venv/'python').chmod(0o700)
            binpath=root/'bin'; binpath.mkdir()
            (binpath/'timeout').write_text(r'''#!/bin/bash
if [[ "$*" == *"docker inspect"* ]]; then echo "null|null"; exit 0; fi
if [[ "$*" == *" -B -" ]]; then
    input="$(cat)"
    if [[ "$input" == *runtime_imports* ]]; then
       echo import >> "$PWD/trace"
       if [[ "$IMPORT_FAILURE" == true ]]; then
          echo "NameError: name 'ParallelStyle' is not defined" >&2
          exit 1
       fi
       exit 0
    fi
    echo dependencies >> "$PWD/trace"
    exit 0
fi
echo inference >> "$PWD/trace"
exit 1
''')
            (binpath/'timeout').chmod(0o700)
            if owned: (root/'owned').touch()
            env=dict(os.environ, PATH=str(binpath)+os.pathsep+os.environ['PATH'],
                     INITIAL=str(initial), AFTER=str(after), HEALTH=json.dumps(
                         health if health is not None else {'model_loaded':False,'inference_busy':False,'directml_ready':True}),
                     REACHABLE='true' if reachable else 'false', IMPORT_FAILURE='true' if import_failure else 'false')
            setting=next(line for line in source.splitlines() if line.startswith('candidate_transformers='))
            setup=setting+'\n'+r'''
set -Eeuo pipefail
state_dir=data/directml
disabled_file=.directml-gateway.disabled
directml_selected() { return 0; }
declared_vram_mib() { echo 12000; }
ollama_backend() { echo managed; }
opt_text() { echo managed; }
adapter_name() { echo AMD; }
directml_env_adapter() { echo AMD; }
gpu_vendor() { echo amd; }
declared_vram_source() { echo canonical; }
declared_vram_confidence() { echo high; }
directml_cpu_threads() { echo 1; }
model() { echo Qwen/legacy; }
python3() { if [[ "$*" == *host-budget* ]]; then echo 3000:3072:9000; else return 1; fi; }
awk() {
    if [[ "$*" == *MemTotal* ]]; then echo 12468
    elif [[ "$*" == *MemAvailable* ]]; then
        if [[ -f stopped ]]; then echo "$AFTER"; else echo "$INITIAL"; fi
    else command awk "$@"; fi
}
df() { printf 'header\nfs 10000 0 10000 0%% /\n'; }
sleep() { :; }
owned_supervisor_pid() { [[ -f owned ]] && echo 12345; }
owned_worker_pid() { [[ -f owned ]] && echo 12346; }
probe_health() { [[ "$REACHABLE" == true ]]; }
health_url() { echo http://fixture; }
directml_curl_auth_config() { :; }
curl() { printf '%s\n' "$HEALTH"; }
kill() { [[ -f owned ]]; }
stop_gateway() { echo stop >> trace; rm -f owned; touch stopped "$disabled_file"; }
start_gateway() { echo restore >> trace; touch owned; rm -f "$disabled_file"; }
'''
            import fcntl
            lock_path=venv.parent.parent/'qualification.lock'
            with lock_path.open('w') as lock:
                if locked:
                    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
                    (lock_path.parent/'report.txt').write_text('existing trial evidence')
                result=subprocess.run(['bash','-c', setup+'\n'+body+'\nqualify_candidate\n'],
                                      cwd=root,env=env,text=True,capture_output=True,timeout=15)
                if locked:
                    self.assertEqual((lock_path.parent/'report.txt').read_text(),'existing trial evidence')

            self.assertEqual((old/'python').read_text(), 'old runtime sentinel')
            self.assertEqual((cache/'model-sentinel').read_text(), 'cached model')
            if import_failure:
                self.assertIn('ParallelStyle', (candidate_root/'dependencies.log').read_text())
            trace=(root/'trace').read_text().splitlines() if (root/'trace').exists() else []
            return result, trace

    def test_reclaims_idle_gateway_before_admission_then_restores_after_failed_trial(self):
        result, trace = self.trial()
        self.assertEqual(result.returncode,1,result.stderr)
        self.assertEqual(trace,['stop','dependencies','dependencies','import','inference','restore'])
        self.assertIn('"result":"headroom-ready"',result.stdout)
        self.assertIn('"available_mib":9000',result.stdout)

    def test_insufficient_after_stop_restores_without_provisioning(self):
        result, trace = self.trial(after=5800)
        self.assertEqual(result.returncode,1,result.stderr)
        self.assertEqual(trace,['stop','restore'])
        self.assertIn('insufficient live WSL headroom after owned gateway check',result.stdout)

    def test_busy_or_unknown_idle_never_stops(self):
        for health in ({'model_loaded':False,'inference_busy':True,'directml_ready':True},
                       {'model_loaded':False,'directml_ready':True}):
            with self.subTest(health=health):
                result,trace=self.trial(health=health)
                self.assertEqual(trace,[])
                self.assertIn('did not reach verified idle state',result.stdout)

    def test_unowned_gateway_never_stops(self):
        result, trace=self.trial(owned=False,reachable=True)
        self.assertEqual(trace,[])
        self.assertIn('ownership not established',result.stdout)

    def test_sufficient_initial_headroom_provisions_before_stop(self):
        result, trace=self.trial(initial=9000)
        self.assertEqual(trace,['dependencies','dependencies','import','stop','inference','restore'],result.stdout+result.stderr)

    def test_concurrent_qualification_preserves_active_report(self):
        result,trace=self.trial(locked=True)
        self.assertEqual(trace,[])
        self.assertIn('another qualification is active',result.stdout)

    def test_lazy_model_import_failure_preserves_running_gateway(self):
        result,trace=self.trial(initial=9000,import_failure=True)
        self.assertEqual(result.returncode,1,result.stderr)
        self.assertEqual(trace,['dependencies','dependencies','import'])
        self.assertIn('"stage":"model-import","result":"failed"',result.stdout)
        self.assertNotIn('"result":"ready"}',result.stdout)

    def test_lazy_model_import_failure_restores_reclaimed_gateway(self):
        result,trace=self.trial(import_failure=True)
        self.assertEqual(result.returncode,1,result.stderr)
        self.assertEqual(trace,['stop','dependencies','dependencies','import','restore'])

    def test_previously_stopped_gateway_is_not_started(self):
        result,trace=self.trial(initial=9000,owned=False)
        self.assertEqual(trace,['dependencies','dependencies','import','inference'],result.stdout+result.stderr)


if __name__ == '__main__':
    unittest.main(verbosity=2)
