#!/usr/bin/env python3
from pathlib import Path
import json, subprocess, tempfile

ROOT=Path(__file__).resolve().parents[1]
AUDIT=ROOT/'stack/state-audit.py'

def run(stack):
    p=subprocess.run(['python3',str(AUDIT),'--stack',str(stack),'--json','--offline'],text=True,capture_output=True,check=True)
    return json.loads(p.stdout)

def write_model(path, model='test/model'):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(f'model:\n  default: {model}\n',encoding='utf-8')

with tempfile.TemporaryDirectory() as td:
    s=Path(td)
    for f in ('compose.yaml','configure-stack.sh','manage.sh'):
        (s/f).write_text('x\n')
    opts={'dashboard':False,'multiAgent':True,'workers':[{'name':'coder'}],'kanban':False,'matrix':False,'searxng':False,'qmd':False,'honcho':False,'tailscale':False}
    (s/'install-options.json').write_text(json.dumps(opts))
    write_model(s/'data/hermes/config.yaml')
    write_model(s/'data/hermes/profiles/coder/config.yaml')
    # Deliberately lie in the checkpoint file: a missing Docker runtime and missing .env
    # must still produce NEEDS_REPAIR because actual state wins.
    (s/'.installer-state.json').write_text(json.dumps({'schema':1,'installerVersion':'v12','status':'complete','currentStage':None,'stages':{'reconcile':{'status':'done'}}}))
    r=run(s)
    assert r['components']['hermes']['status'] in ('CONFIGURED','RUNNING')
    assert r['profiles'][0]['status']=='CONFIGURED'
    assert r['components']['docker']['status'] in ('NOT_INSTALLED','CONFIGURED','BROKEN')
    assert r['overall']=='NEEDS_REPAIR', r

with tempfile.TemporaryDirectory() as td:
    s=Path(td)
    for f in ('compose.yaml','configure-stack.sh','manage.sh'):
        (s/f).write_text('x\n')
    (s/'install-options.json').write_text(json.dumps({'dashboard':False,'multiAgent':False,'workers':[],'matrix':True,'searxng':False,'qmd':False,'honcho':False,'kanban':False,'tailscale':False}))
    write_model(s/'data/hermes/config.yaml')
    (s/'.installer-state.json').write_text(json.dumps({'schema':1,'installerVersion':'v12','status':'failed','currentStage':'matrix_bootstrap','lastErrorStage':'matrix_bootstrap','stages':{'matrix_bootstrap':{'status':'broken'}}}))
    r=run(s)
    assert r['components']['matrix']['status']=='PARTIAL'
    assert r['resumeFrom']=='matrix_bootstrap'
    assert r['lastRunStatus']=='failed'

# Every resumable stage can be represented as the interruption/resume point. The audit must
# report the recorded in-progress/broken stage rather than inventing a later stage.
stages=['prepare_config','infrastructure','matrix_bootstrap','provider_setup','profiles','matrix_profiles','matrix_cross_signing','matrix_profile_cross_signing','integrations','reconcile','kanban_gateway','finalize']
for stage in stages:
    with tempfile.TemporaryDirectory() as td:
        s=Path(td)
        for f in ('compose.yaml','configure-stack.sh','manage.sh'):
            (s/f).write_text('x\n')
        (s/'install-options.json').write_text(json.dumps({'dashboard':False,'multiAgent':False,'workers':[],'matrix':False,'searxng':False,'qmd':False,'honcho':False,'kanban':False,'tailscale':False}))
        write_model(s/'data/hermes/config.yaml')
        (s/'.installer-state.json').write_text(json.dumps({'schema':1,'installerVersion':'v12','status':'failed','currentStage':stage,'lastErrorStage':stage,'stages':{stage:{'status':'broken'}}}))
        r=run(s)
        assert r['resumeFrom']==stage, (stage,r['resumeFrom'])



# A legacy options schema is explicitly classified OUTDATED so migration/repair is visible.
with tempfile.TemporaryDirectory() as td:
    s=Path(td)
    for f in ('compose.yaml','configure-stack.sh','manage.sh'):
        (s/f).write_text('x\n')
    (s/'install-options.json').write_text(json.dumps({'schema':5,'dashboard':False,'multiAgent':False,'workers':[],'matrix':False,'searxng':False,'qmd':False,'honcho':False,'kanban':False,'tailscale':False}))
    write_model(s/'data/hermes/config.yaml')
    r=run(s)
    assert r['components']['stack']['status']=='OUTDATED', r['components']['stack']
    assert r['overall']=='NEEDS_REPAIR'


# Exact v13.x hotfix versions are current metadata, while an options/state mismatch
# must force repair. This prevents the old literal-"v13" audit bug.
with tempfile.TemporaryDirectory() as td:
    s=Path(td)
    for f in ('compose.yaml','configure-stack.sh','manage.sh'):
        (s/f).write_text('x\n')
    opts={'schema':13,'installerVersion':'13.12.1','dashboard':False,'multiAgent':False,'workers':[],'matrix':False,'searxng':False,'qmd':False,'honcho':False,'kanban':False,'tailscale':False,'hermesApiPort':8642}
    (s/'install-options.json').write_text(json.dumps(opts))
    write_model(s/'data/hermes/config.yaml')
    (s/'secrets').mkdir(parents=True,exist_ok=True)
    (s/'secrets/hermes-runtime.env').write_text('')
    (s/'data/hermes/.env').write_text('API_SERVER_ENABLED=true\nAPI_SERVER_HOST=0.0.0.0\nAPI_SERVER_PORT=8642\nAPI_SERVER_KEY=0123456789abcdef0123456789abcdef\n')
    (s/'.installer-state.json').write_text(json.dumps({'schema':2,'installerVersion':'13.12.1','status':'complete','currentStage':None,'stages':{}}))
    r=run(s)
    assert r['components']['stack']['status']=='CONFIGURED', r['components']['stack']

    (s/'.installer-state.json').write_text(json.dumps({'schema':2,'installerVersion':'13.9-hotfix','status':'complete','currentStage':None,'stages':{}}))
    r=run(s)
    assert r['components']['stack']['status']=='OUTDATED', r['components']['stack']

print('STATE AUDIT FIXTURES: PASS')
print('- actual state overrides a lying complete checkpoint')
print('- interrupted Matrix stage is reported as the resume point')
print('- all twelve resumable stages preserve their recorded interruption point')

# 14.7.2 release qualification: exercise the actual audit functions without
# importing runtime Docker code or performing any application mutation.
import ast, re
from unittest.mock import Mock
_tree = ast.parse(AUDIT.read_text(encoding="utf-8"))
_names = {"dependency_readiness", "recorded_profile_activation"}
_nodes = [n for n in _tree.body if isinstance(n, ast.FunctionDef) and n.name in _names]
assert {n.name for n in _nodes} == _names
_ns = {"re": re}
exec(compile(ast.Module(body=_nodes, type_ignores=[]), str(AUDIT), "exec"), _ns)
_probe = _ns["dependency_readiness"]
for service, argv, reply in [("synapse-db", ["pg_isready", "-U", "synapse", "-d", "synapse"], "accepting connections"), ("honcho-redis", ["redis-cli", "PING"], "PONG"), ("searxng-valkey", ["valkey-cli", "PING"], "PONG")]:
    m = Mock(return_value=(0, reply))
    assert _probe(service, argv, m, "healthy")["status"] == "READY"
    m.assert_called_once_with(["docker", "exec", "hermes-" + service, *argv], timeout=8)
    for rc, out in [(1, "private error"), (124, ""), (127, "")]:
        result = _probe(service, argv, Mock(return_value=(rc, out)), "healthy")
        assert result["status"] == "UNVERIFIED" and result["disagreesWithDockerHealth"]
        assert "private error" not in json.dumps(result)
assert _probe("honcho-redis", ["redis-cli", "PING"], Mock(return_value=(0, "unexpected")), "healthy")["status"] == "UNVERIFIED"
_record = _ns["recorded_profile_activation"]
_observation = {"activation": {"status": "assessed", "profiles": {"default": {"status": "current", "observedAt": 100, "containerId": "a"*64, "pluginRevision": "b"*40, "secret": "never-print"}}}}
_r = _record(_observation, "default", 101)
assert _r["status"] == "current" and "secret" not in _r and "historical" in _r["scope"]
assert _record(_observation, "default", 99) is None
assert _record(_observation, "missing", 101) is None
assert _record({}, "default", 101) is None
assert _record({"activation": {"status":"assessed", "profiles":{"default":{"status":"invalid", "observedAt":100}}}}, "default", 101) is None
print("PASS bounded dependency diagnostics and historical profile activation classification")

# 14.7.3: synthetic inference verification is opt-in, strictly bounded and
# separate from readiness. Exercise the actual command builder and child code.
import importlib.util, io, math, sys, http.client, signal, urllib.request
from unittest.mock import patch
spec = importlib.util.spec_from_file_location('inference_audit', AUDIT)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)
opts = {'honcho': True, 'ollamaBackend': 'managed', 'localEmbeddingModel': 'fixture:4b'}
assert mod.honcho_embedding_route(opts) == ('fixture:4b', 'http://ollama:11434/v1')
native = {**opts, 'ollamaBackend': 'windows-native', 'windowsOllamaBridgePort': 12345}
assert mod.honcho_embedding_route(native) == ('fixture:4b', 'http://windows.host:12345/v1')
for fallback, base in [('managed', 'http://ollama:11434/v1'), ('windows-native', 'http://windows.host:12345/v1'), ('none', 'http://windows.host:12345/v1')]:
    assert mod.honcho_embedding_route({**native, 'localTextBackend': 'directml', 'useGpuAcceleration': True, 'directmlFallbackPolicy': fallback}) == ('fixture:4b', base)
for invalid in ({**opts, 'ollamaBackend': 'external'}, {**native, 'windowsOllamaBridgePort': 65536}, {**opts, 'localEmbeddingModel': ''}, {**opts, 'honcho': False}):
    assert mod.honcho_embedding_route(invalid) is None
probe = Mock(return_value=(0, '{"status":"PASS","httpStatus":200,"dimensions":1536,"secret":"not-for-output"}'))
res = mod.verify_honcho_embedding(ROOT, opts, 12, probe)
assert res['status'] == 'PASS' and 'secret' not in res
probe.assert_called_once()
assert probe.call_args.args[0][:5] == ['docker','compose','exec','-T','honcho-api']
assert probe.call_args.args[0][-3:] == ['fixture:4b','http://ollama:11434/v1','12']
assert probe.call_args.kwargs['timeout'] == 27
for rc, output, expected_status in [
    (124,'','TIMEOUT_UNVERIFIED'), (1,'private upstream error','TRANSPORT_UNVERIFIED'),
    (0,'{"status":"PASS","httpStatus":200,"dimensions":1}','TRANSPORT_UNVERIFIED'),
    (3,'{"status":"RESPONSE_UNVERIFIED","private":"hidden"}','RESPONSE_UNVERIFIED'),
    (0,'[]','TRANSPORT_UNVERIFIED'), (1,'{"status":"PASS","httpStatus":200,"dimensions":1536}','TRANSPORT_UNVERIFIED')]:
    mock = Mock(return_value=(rc, output))
    res = mod.verify_honcho_embedding(ROOT, opts, 1, mock)
    assert res['status'] == expected_status and 'private' not in str(res), res
    mock.assert_called_once()
for invalid, seconds in [({**opts,'honcho':False},1),(opts,0),(opts,901),(opts,True)]:
    mock = Mock()
    assert mod.verify_honcho_embedding(ROOT, invalid, seconds, mock)['status'] != 'PASS'
    mock.assert_not_called()

from contextlib import redirect_stdout
config = b'''[embedding]
VECTOR_DIMENSIONS = 1536
[embedding.model_config]
transport = "openai"
model = "fixture:4b"
[embedding.model_config.overrides]
base_url = "http://ollama:11434/v1"
'''

def child_test(response, expected, *, status=200, configuration=config, raise_error=None):
    connection = Mock()
    reply = Mock(status=status)
    reply.read.return_value = response
    connection.getresponse.return_value = reply
    if raise_error:
        connection.getresponse.side_effect = raise_error
    out = io.StringIO()
    with patch('builtins.open', return_value=io.BytesIO(configuration)), patch.object(http.client, 'HTTPConnection', return_value=connection) as http_mock, patch.object(signal, 'signal'), patch.object(signal,'alarm'), patch.object(sys,'argv',['-c','fixture:4b','http://ollama:11434/v1','1']), redirect_stdout(out):
        try:
            exec(compile(mod._HONCHO_EMBEDDING_PROBE, '<probe>', 'exec'), {})
        except SystemExit as e:
            assert e.code == (0 if expected == 'PASS' else 3), out.getvalue()
        else:
            raise AssertionError('child probe failed to report a result')
    assert json.loads(out.getvalue())['status'] == expected, out.getvalue()
    if expected == 'CONFIG_UNVERIFIED':
        http_mock.assert_not_called()
    else:
        http_mock.assert_called_once_with('ollama',11434,timeout=1)
        connection.request.assert_called_once()
        assert connection.request.call_args.args[1] == '/v1/embeddings'
        assert json.loads(connection.request.call_args.args[2])['dimensions'] == 1536
        connection.close.assert_called_once()

for vector, status in [([0.1]*1536,'PASS'),([0.0]*1535,'RESPONSE_UNVERIFIED'),([True]*1536,'RESPONSE_UNVERIFIED'),([float('nan')]*1536,'RESPONSE_UNVERIFIED'),([float('inf')]*1536,'RESPONSE_UNVERIFIED'),(['private']*1536,'RESPONSE_UNVERIFIED')]:
    child_test(json.dumps({'data':[{'embedding':vector}]}).encode(),status)
child_test(b'private error','HTTP_UNVERIFIED', status=503)
child_test(b'', 'REQUEST_UNVERIFIED')
child_test(b'X'*(1024*1024+1), 'RESPONSE_UNVERIFIED')
child_test(b'', 'TIMEOUT_UNVERIFIED', raise_error=TimeoutError())
child_test(b'', 'CONFIG_UNVERIFIED', configuration=config.replace(b'http://ollama:11434/v1', b'http://external.example/v1'))
print('14.7.3 synthetic embedding fixtures: managed/native/DirectML routes, finite vector, malformed responses, timeout, no external route, no retry and privacy PASS')

# A real POSIX alarm must terminate a slow child even when its HTTP library has
# not yet returned. No socket or actual container is used in this fixture.
slow_script = '''import sys,io,time,http.client
from unittest.mock import Mock,patch
connection=Mock()
connection.getresponse.side_effect=lambda: time.sleep(10)
with patch('builtins.open',return_value=io.BytesIO(%r)), patch.object(http.client,'HTTPConnection',return_value=connection):
    sys.argv=['-c','fixture:4b','http://ollama:11434/v1','1']
    exec(compile(%r,'<child>','exec'),{})
''' % (config, mod._HONCHO_EMBEDDING_PROBE)
slow = subprocess.run([sys.executable,'-B','-c',slow_script],capture_output=True,text=True,timeout=5)
assert slow.returncode==3 and json.loads(slow.stdout)['status']=='TIMEOUT_UNVERIFIED', (slow.returncode,slow.stdout,slow.stderr)
print('14.7.3 child wall-clock deadline fixture PASS')


# The real shared measurement must exclude an in-tree mount even when st_dev
# is unchanged (bind mount). Mock only the mount inventory, not GNU du.
import os, runpy
from unittest.mock import patch
storage_module = runpy.run_path(str(AUDIT))
measure = storage_module['measure_allocated_storage']
mounts = storage_module['storage_mounts']
with tempfile.TemporaryDirectory() as td:
    root=Path(td).resolve()
    mount=root/'data'/'external [*] mount'
    mount.mkdir(parents=True)
    (root/'data'/'local').write_bytes(b'x'*4096)
    (mount/'large').write_bytes(b'x'*(2*1024*1024))
    encoded=str(mount).replace(' ',r'\040')
    inventory=f'1 0 8:1 / / rw - ext4 /dev/test rw\n2 1 8:1 / {encoded} rw - ext4 /dev/test rw\n'
    assert mounts(root, inventory)==(str(mount),)
    baseline=measure(root)
    assert baseline['exit']==0 and baseline['rows']['.']>=2*1024*1024
    with patch.dict(measure.__globals__, {'storage_mounts':lambda *_:(str(mount),)}):
        scoped=measure(root)
        assert scoped['exit']==0 and scoped['excludedMounts']==1
        assert baseline['rows']['.']-scoped['rows']['.']>=2*1024*1024
        per_path=measure(root,('data','backups'),8)
        assert per_path['exit']==0 and per_path['absentPaths']==1 and 'backups' not in per_path['rows']
    with patch.dict(measure.__globals__, {'storage_mounts':__import__('unittest.mock',fromlist=['Mock']).Mock(side_effect=[(),(str(mount),)])}):
        raced=measure(root)
        assert raced['exit']==125 and not raced['rows']
    with patch('subprocess.run',return_value=subprocess.CompletedProcess([],1,'4\t'+str(root)+'\0','Permission denied')):
        partial=measure(root)
        assert partial['exit']==1 and partial['reason']=='permission denied' and partial['rows']['.']==4096
    with patch('subprocess.run',side_effect=subprocess.TimeoutExpired(['du'],1)):
        timed=measure(root)
        assert timed['exit']==124 and not timed['rows']
    # Refuse arbitrary paths and wrong owners before measuring as root.
    assert measure(root,('../',))['exit']!=0
    snapshot=storage_module['authorized_storage_snapshot']
    stack=root/'hermes-stack';stack.mkdir();(stack/'install-options.json').write_text('{}')
    uid=os.getuid() if 1000<=os.getuid()<=65534 else 1001
    if os.geteuid()==0:
        os.chown(stack,uid,-1);os.chown(stack/'install-options.json',uid,-1)
    if stack.stat().st_uid==uid:
        with patch('os.geteuid',return_value=0):
            assert snapshot(str(stack),uid)['exit']==0
            assert snapshot(str(stack),uid+1)['exit']!=0
            assert snapshot(str(root),uid)['exit']!=0
            (stack/'install-options.json').unlink();(stack/'install-options.json').symlink_to(root/'data'/'local')
            assert snapshot(str(stack),uid)['exit']!=0
print('14.7.3 mount exclusions, partial measurements, deadlines, ownership and root-snapshot scope: PASS')
