from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
kanban = (REPO / 'tools/hermes_kanban_export.py').read_text(encoding='utf-8')
structure = (REPO / 'tools/hermes_structure_audit.py').read_text(encoding='utf-8')

assert "parser.add_argument('--include-comments'" in kanban
assert "parser.add_argument('--include-worker-errors'" in kanban
assert "parser.add_argument('--include-paths'" in kanban
assert "INCLUDE_COMMENTS = os.environ.get('LV_KANBAN_INCLUDE_COMMENTS') == '1'" in kanban
assert "INCLUDE_RUN_ERRORS = os.environ.get('LV_KANBAN_INCLUDE_RUN_ERRORS') == '1'" in kanban
assert "INCLUDE_PATHS = os.environ.get('LV_KANBAN_INCLUDE_PATHS') == '1'" in kanban
assert 'sk-[A-Za-z0-9_-]{16,}' in kanban and 'PRIVATE KEY' in kanban
assert "mode=ro" in kanban and 'PRAGMA query_only=ON' in kanban
assert "parser.add_argument('--include-all-profiles'" in structure
assert "parser.add_argument('--include-paths'" in structure
assert 'if _args.include_all_profiles:' in structure
assert 'if not _args.include_paths:' in structure
assert "LV_AUDIT_INCLUDE_PATHS=" in structure
print('PASS opt-in redaction controls for supplied Hermes audit tools')

import importlib.util
import subprocess
from unittest.mock import patch
spec=importlib.util.spec_from_file_location('kanban_export',REPO/'tools/hermes_kanban_export.py')
export=importlib.util.module_from_spec(spec);spec.loader.exec_module(export)
with patch.dict(export.os.environ,{'HERMES_REPORT_DESKTOP':'/tmp/custom'}):
    assert export.default_output()==Path('/tmp/custom/Hermes-Kanban-All-Cards.txt')
with patch.dict(export.os.environ,{},clear=True), patch.object(export.subprocess,'run',side_effect=[
    subprocess.CompletedProcess([],0,'D:\\Users\\Example\\OneDrive\\Desktop\n',''),
    subprocess.CompletedProcess([],0,'/mnt/d/Users/Example/OneDrive/Desktop\n','')]):
    assert export.default_output()==Path('/mnt/d/Users/Example/OneDrive/Desktop/Hermes-Kanban-All-Cards.txt')
with patch.dict(export.os.environ,{},clear=True), patch.object(export.subprocess,'run',side_effect=FileNotFoundError()):
    try: export.default_output()
    except RuntimeError as exc: assert '--output' in str(exc)
    else: raise AssertionError('guessed a desktop location')
print('PASS portable report destination, explicit override, unavailable interop')

# Exercise the production secret-env functions, not a separate implementation.
import tempfile,stat,sys,json,os
core=REPO/'LatticeVale-Core'
configure=(core/'stack/configure-stack.sh').read_text(encoding='utf-8')
functions=configure[configure.index('rewrite_managed_secret_env() {'):configure.index('remove_legacy_gateway_multiplex_off() {')]
with tempfile.TemporaryDirectory() as td:
    root=Path(td)
    (root/'secrets').mkdir(mode=0o700)
    secret=root/'secrets/hermes-runtime.env'
    secret.write_text('KEEP=value\nDROP=old\nHASH=old\nHASH=duplicate\n',encoding='utf-8')
    secret.chmod(0o644)
    result=subprocess.run(['bash','-c',functions+"\nset -e\nset_env secrets/hermes-runtime.env HASH 'scrypt$fixture$hash'\nquote_env_key_literal secrets/hermes-runtime.env HASH\nremove_env_keys secrets/hermes-runtime.env DROP\n"],cwd=root,capture_output=True,text=True,timeout=20)
    assert result.returncode==0,result.stderr
    assert secret.read_text()=="KEEP=value\nHASH='scrypt$fixture$hash'\n"
    assert stat.S_IMODE(secret.stat().st_mode)==0o600
    assert list((root/'secrets').iterdir())==[secret]
    # Reject redirects through an installer-owned secret symlink, preserving target.
    outside=root/'outside.env'; outside.write_text('SECRET=original\n')
    secret.unlink(); secret.symlink_to(outside)
    result=subprocess.run(['bash','-c',functions+'\nset_env secrets/hermes-runtime.env SECRET changed'],cwd=root,capture_output=True,text=True,timeout=10)
    assert result.returncode!=0 and outside.read_text()=='SECRET=original\n'
    assert secret.is_symlink()
    # Ordinary user config keeps the established set_env behavior.
    result=subprocess.run(['bash','-c',functions+'\nset_env .env KEEP original\nset_env .env OTHER value'],cwd=root,capture_output=True,text=True,timeout=10)
    assert result.returncode==0 and (root/'.env').read_text()=='KEEP=original\nOTHER=value\n'
print('PASS private managed-secret rewrites, exact values, symlink refusal, ordinary env preservation')

# Read-only exposure diagnostics must ignore foreign containers and never expose
# credential values, host source paths, or Docker daemon errors.
sys.path.insert(0,str(core/'stack'))
import diagnostics as diag
from types import SimpleNamespace
with tempfile.TemporaryDirectory() as td:
    root=Path(td).resolve()
    def container(service,working_dir,host=None,ports=None,mounts=None):
        return {'Config':{'Labels':{'com.docker.compose.project':'hermesstack','com.docker.compose.project.working_dir':str(working_dir),'com.docker.compose.service':service},'Env':['API_KEY=fixture-secret']},'HostConfig':host or {},'NetworkSettings':{'Ports':ports or {}},'Mounts':mounts or []}
    rows=[container('hermes',root,{'CapAdd':['SYS_PTRACE']}, {'9119/tcp':[{'HostIp':'0.0.0.0','HostPort':'9119'}],'8642/tcp':[{'HostIp':'127.0.0.1','HostPort':'8642'}]},[{'Source':'/private/path/docker.sock','Destination':'/var/run/docker.sock','RW':True}]),container('matrix',root,{'Privileged':True,'NetworkMode':'host'}),container('foreign',root/'other',{'Privileged':True})]
    def mocked_run(cmd,**kwargs):
        assert kwargs['env']['DOCKER_HOST']=='unix:///var/run/docker.sock'
        assert 'DOCKER_CONTEXT' not in kwargs['env']
        assert cmd[0]=='docker' and cmd[1] in {'ps','inspect'}
        return SimpleNamespace(stdout='a'*12+'\n'+'b'*12+'\n'+'c'*12 if cmd[1]=='ps' else json.dumps(rows))
    with patch.object(diag.subprocess,'run',side_effect=mocked_run),patch.dict(os.environ,{'DOCKER_CONTEXT':'remote'}):
        observed=diag.observe_container_exposure(root)
    assert observed['status']=='OBSERVED' and observed['inspected']==2
    assert {f['code'] for f in observed['findings']}=={'ADDITIONAL_CAPABILITIES','ENGINE_SOCKET_MOUNT','NON_LOOPBACK_PUBLICATION','PRIVILEGED_CONTAINER','HOST_NAMESPACE'}
    assert all(f['service']!='foreign' for f in observed['findings'])
    assert 'fixture-secret' not in json.dumps(observed) and '/private/path' not in json.dumps(observed)
    with patch.object(diag.subprocess,'run',side_effect=OSError('fixture-secret')):
        assert diag.observe_container_exposure(root)['status']=='UNVERIFIED'
    (root/'install-options.json').write_text(json.dumps({'dashboard':True,'hermesApiPort':8642,'dashboardLocalPort':9119}))
    calls=[]
    class FakeOpener:
        def open(self,req,timeout):
            calls.append(req)
            code=401 if req.full_url.endswith('/v1/models') else 302
            raise diag.urllib.error.HTTPError(req.full_url,code,'fixture-secret',{},None)
    with patch.object(diag.urllib.request,'build_opener',return_value=FakeOpener()):
        observed=diag.observe_http_auth(root)
    assert observed['hermesApi']['status']=='REJECTED' and observed['dashboard']['status']=='CONNECTIVITY_ONLY'
    assert len(calls)==3 and calls[0].get_header('Authorization') is None
    assert calls[1].get_header('Authorization').startswith('Bearer latticevale-invalid-')
    assert all(req.full_url.startswith('http://127.0.0.1:') for req in calls)
    assert 'fixture-secret' not in json.dumps(observed)
print('PASS advisory Docker and HTTP auth observations, foreign ownership, no credential/source leakage')
