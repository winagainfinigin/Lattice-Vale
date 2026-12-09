#!/usr/bin/env python3
from pathlib import Path
import importlib.util
import re
import tempfile

ROOT = Path(__file__).resolve().parents[1]
assert (ROOT / "VERSION.txt").read_text(encoding="ascii").strip() == '14.7.2'
compat = (ROOT / "compatibility.conf").read_text(encoding="utf-8")
assert "MANAGED_REPAIR_REFRESH_REVISION=5" in compat

compose = (ROOT / "stack/compose.yaml").read_text(encoding="utf-8")
assert "${HERMES_IMAGE:-nousresearch/hermes-agent:latest}" in compose
assert "${SYNAPSE_IMAGE:-matrixdotorg/synapse:latest}" in compose
assert "${SEARXNG_IMAGE:-searxng/searxng:latest}" in compose
assert "${OLLAMA_IMAGE:-ollama/ollama:latest}" in compose
assert "${QMD_VERSION:-latest}" in compose
assert "${POSTGRES_IMAGE:-postgres:16-alpine}" in compose
assert "${PGVECTOR_IMAGE:-pgvector/pgvector:pg15}" in compose
assert "${REDIS_IMAGE:-redis:8-alpine}" in compose
assert "${VALKEY_IMAGE:-valkey/valkey:8-alpine}" in compose
qmd_compose_command = next(line.strip() for line in compose.splitlines() if line.strip().startswith("command:") and "qmd mcp" in line)
assert "--host 0.0.0.0" in qmd_compose_command
assert "QMD_ALLOWED_HOSTS: qmd:8181" in compose

dockerfile = (ROOT / "stack/Dockerfile.qmd").read_text(encoding="utf-8")
assert "ARG QMD_VERSION=latest" in dockerfile
assert 'CMD ["qmd", "mcp", "--http", "--host", "0.0.0.0", "--port", "8181"]' in dockerfile
assert not (ROOT / "stack/patch-qmd-bind.py").exists()

upstream_path = ROOT / "stack/managed-upstreams.py"
spec = importlib.util.spec_from_file_location("managed_upstreams", upstream_path)
mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
assert mod.CHANNELS["HERMES_IMAGE"]["desired"] == "nousresearch/hermes-agent:latest"
assert mod.CHANNELS["SYNAPSE_IMAGE"]["desired"] == "matrixdotorg/synapse:latest"
assert mod.CHANNELS["QMD_VERSION"]["desired"] == "latest"
assert mod.CHANNELS["POSTGRES_IMAGE"]["policy"] == "compatible-major-16"
assert mod.CHANNELS["PGVECTOR_IMAGE"]["policy"] == "compatible-major-15"
assert mod.CHANNELS["REDIS_IMAGE"]["policy"] == "compatible-major-8"
assert mod.CHANNELS["VALKEY_IMAGE"]["policy"] == "compatible-major-8"

# Ownership: installer-owned legacy refs advance; explicit custom refs survive.
legacy = ["HERMES_IMAGE=nousresearch/hermes-agent:v2026.8.16"]
legacy, decision = mod.reconcile_value(legacy, "HERMES_IMAGE", mod.CHANNELS["HERMES_IMAGE"], refresh=True, fresh=False)
assert "HERMES_IMAGE=nousresearch/hermes-agent:latest" in legacy
assert decision["installerOwned"] is True and decision["changed"] is True
custom = ["HERMES_IMAGE=example.invalid/custom-hermes:42"]
custom, decision = mod.reconcile_value(custom, "HERMES_IMAGE", mod.CHANNELS["HERMES_IMAGE"], refresh=True, fresh=False)
assert "HERMES_IMAGE=example.invalid/custom-hermes:42" in custom
assert decision["installerOwned"] is False and decision["changed"] is False

manage = (ROOT / "stack/manage.sh").read_text(encoding="utf-8")
configure = (ROOT / "stack/configure-stack.sh").read_text(encoding="utf-8")
installer = (ROOT / "Install-LatticeVale.ps1").read_text(encoding="utf-8")
assert "Force latest-supported upstream refresh" in manage
assert "managed-upstreams.py reconcile --stack . --refresh" in manage
assert "managed-upstreams.py record" in manage
assert "Latest-supported managed-upstream reconciliation failed before Docker mutation." in configure
assert "Option 6 pre-update safety backups" in installer
assert "force latest supported stable upstream channels/sources now" in installer
assert "stack\\managed-upstreams.py" in installer
stack_copy = re.search(r"foreach\s*\(\$file\s+in\s+@\(([^)]*)\)\)", installer)
assert stack_copy is not None
stack_files = set(re.findall(r"'([^']+)'", stack_copy.group(1)))
assert {
    "compose.yaml",
    "Dockerfile.qmd",
    "configure-stack.sh",
    "manage.sh",
    "managed-upstreams.py",
    "state-audit.py",
    "gateway-multiplex-verify.py",
}.issubset(stack_files)
assert "versions/channels declared by this bundle" not in installer
assert "current managed package/image/source pins" not in installer
assert "managed-upstreams.json" in upstream_path.read_text(encoding="utf-8")

req = (ROOT / "stack/directml-requirements.txt").read_text(encoding="utf-8")
assert "torch-directml==0.2.5.dev240914" in req
assert "torch==2.4.1+cpu" in req
assert "torchvision==0.19.1+cpu" in req

# Actual container observation is distinct from the declared tag; all Docker calls
# are mocked. A replaced/foreign container or unparseable observation fails closed.
import json
import subprocess
from unittest.mock import patch
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    image = 'sha256:' + 'a'*64
    cid = 'b'*64
    rev = 'c'*40
    raw = [cid, image, True, 'hermesstack', str(root), 'hermes']
    metadata = {'Id': image, 'Config': {'Labels': {'org.opencontainers.image.revision': rev, 'secret': 'hidden'}, 'Env': ['TOKEN=hidden']},
                'RepoDigests': ['nousresearch/hermes-agent@sha256:'+'d'*64, 'user:secret@bad.invalid@sha256:'+'e'*64]}
    def container_observation(values):
        cid, image, running, project, workdir, service = values
        return json.dumps([{'Id':cid,'Image':image,'State':{'Running':running},'Config':{'Labels':{
            'com.docker.compose.project':project,'com.docker.compose.project.working_dir':workdir,'com.docker.compose.service':service}}}])
    def observation(cmd, **kwargs):
        if cmd[:3] == ['docker','container','inspect']:
            assert cmd[3] == 'hermes-agent'
            return subprocess.CompletedProcess(cmd,0,container_observation(raw),'')
        assert cmd == ['docker','image','inspect',image], cmd
        return subprocess.CompletedProcess(cmd,0,json.dumps([metadata]),'')
    with patch.object(mod,'run',side_effect=observation):
        actual = mod.inspect_hermes_container(root, {'imageId': image})
        assert actual == {'available': True, 'containerId': cid, 'imageId': image, 'running': True,
                          'matchesDeclaredImage': True, 'repoDigestValues': ['sha256:'+'d'*64], 'revisionLabel': rev}
        assert mod.inspect_hermes_container(root, {'imageId':'sha256:'+'f'*64})['matchesDeclaredImage'] is False
        assert mod.inspect_hermes_container(root, None)['matchesDeclaredImage'] is None
        assert 'hidden' not in json.dumps(actual) and 'secret' not in json.dumps(actual)
        for index, value in [(0,'bad'),(1,'bad'),(2,'true'),(3,'foreign'),(4,str(root/'foreign')),(5,'other')]:
            original = raw[index]; raw[index] = value
            assert mod.inspect_hermes_container(root, None) == {'available': False}
            raw[index] = original
        metadata['Config']['Labels']['org.opencontainers.image.revision'] = 'arbitrary-secret'
        assert mod.inspect_hermes_container(root, None)['revisionLabel'] is None
        metadata['Id'] = 'sha256:'+'f'*64
        assert mod.inspect_hermes_container(root, None) == {'available': False}
        metadata['Id'] = image
    first = subprocess.CompletedProcess([],0,container_observation(raw),'')
    second = subprocess.CompletedProcess([],0,json.dumps([metadata]),'')
    replacement = subprocess.CompletedProcess([],0,container_observation(['f'*64,*raw[1:]]),'')
    with patch.object(mod,'run',side_effect=[first,second,replacement]):
        assert mod.inspect_hermes_container(root, None) == {'available':False}
    with patch.object(mod,'run',side_effect=subprocess.TimeoutExpired('docker',20)):
        assert mod.inspect_hermes_container(root, None) == {'available':False}
    # Optional observations must not turn an old schema-1 record into a failure.
    audit_spec = importlib.util.spec_from_file_location('state_audit_identity',ROOT/'stack/state-audit.py')
    audit_mod = importlib.util.module_from_spec(audit_spec); audit_spec.loader.exec_module(audit_mod)
    inventory = root/'data/latticevale/managed-upstreams.json'
    inventory.parent.mkdir(parents=True)
    inventory.write_text(json.dumps({'schema':1}))
    assert audit_mod.recorded_hermes_image_identity(root) == 'unavailable'
    inventory.write_text(json.dumps({'schema':1,'resolvedAt':'2026-11-30T23:00:00Z','hermesContainer':actual}))
    rendered = audit_mod.recorded_hermes_image_identity(root)
    assert image in rendered and rev in rendered and 'matches-declared-tag=true' in rendered
    actual['revisionLabel'] = 'do-not-print-me'; actual['matchesDeclaredImage'] = 'do-not-print-me'
    inventory.write_text(json.dumps({'schema':1,'resolvedAt':'do-not-print-me','hermesContainer':actual}))
    assert 'do-not-print-me' not in audit_mod.recorded_hermes_image_identity(root)
    actual['imageId'] = 'do-not-print-me'
    inventory.write_text(json.dumps({'schema':1,'hermesContainer':actual}))
    assert audit_mod.recorded_hermes_image_identity(root) == 'unavailable'
assert configure.rindex('managed-upstreams.py record') > configure.rindex('run_stage finalize')
assert configure.rindex('managed-upstreams.py record') > configure.rindex('if ! verify_adaptive_runtime_policy; then')
assert configure.rindex('managed-upstreams.py record') < configure.rindex('state_finish')

# Runtime image reconciliation must never infer source provenance from a mutable tag.
from types import SimpleNamespace
from unittest.mock import Mock
with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp); (root/'data/latticevale').mkdir(parents=True)
    (root/'install-options.json').write_text(json.dumps({'containerResourceLimits':False}))
    target='sha256:'+'a'*64; old='sha256:'+'b'*64
    inputs={'commit':'c'*40,'tag':'v3.8.0','buildModelSha256':'d'*64}
    running={'honcho-api':('e'*64,old,'MISMATCH'),'honcho-deriver':('f'*64,old,'MISMATCH')}
    receipt=mod.honcho_build_receipt_path(root)
    with patch.object(mod,'managed_honcho_build_inputs',return_value=inputs) as source, patch.object(mod,'honcho_tag_image_id',return_value=target), patch.object(mod,'honcho_runtime_images',return_value=running) as live:
        assert mod.honcho_runtime_plan(root)[0]==11
        receipt.write_text(json.dumps({'schema':1,**inputs,'imageId':old}))
        assert mod.honcho_runtime_plan(root)[0]==11
        receipt.write_text(json.dumps({'schema':1,**inputs,'imageId':target}))
        rc,_,plan=mod.honcho_runtime_plan(root)
        assert rc==10 and plan['tag']==target
        with patch.object(mod,'honcho_compose') as compose, patch.object(mod,'honcho_runtime_plan',side_effect=[(10,'ready',plan),(11,'changed',None)]):
            assert mod.cmd_honcho_runtime(SimpleNamespace(stack=str(root),apply=True))==2
            compose.assert_not_called()
        # Reproduce the real Compose retention: the simulated daemon replaces
        # an old image only if --force-recreate is present. A no-op must fail.
        from contextlib import redirect_stdout
        from io import StringIO
        def replace_owned(stack, command, seconds):
            service=command[-1]
            assert service in ('honcho-api','honcho-deriver')
            if '--force-recreate' in command:
                live.return_value={**live.return_value, service: (('1' if service=='honcho-api' else '2')*64,target,'ALIGNED')}
        health=subprocess.CompletedProcess([],0,'healthy','')
        with patch.object(mod,'honcho_compose') as retained, patch.object(mod,'run',return_value=health), redirect_stdout(StringIO()) as report:
            assert mod.cmd_honcho_runtime(SimpleNamespace(stack=str(root),apply=True))==1
            assert 'Compose did not replace the stale container with the intended image' in report.getvalue()
            assert [c.args[1][-1] for c in retained.call_args_list]==['honcho-api']
        with patch.object(mod,'honcho_compose',side_effect=replace_owned) as compose, patch.object(mod,'run',return_value=health):
            assert mod.cmd_honcho_runtime(SimpleNamespace(stack=str(root),apply=True))==10
            assert [c.args[1][-1] for c in compose.call_args_list]==['honcho-api','honcho-deriver']
            assert all(c.args[1][:-1]==['up','-d','--pull','never','--no-build','--no-deps','--force-recreate'] for c in compose.call_args_list)
        # Retry with only the deriver stale: preserve the already-current API.
        live.return_value={'honcho-api':('1'*64,target,'ALIGNED'),'honcho-deriver':('f'*64,old,'MISMATCH')}
        with patch.object(mod,'honcho_compose',side_effect=replace_owned) as compose, patch.object(mod,'run',return_value=health):
            assert mod.cmd_honcho_runtime(SimpleNamespace(stack=str(root),apply=True))==10
            assert [c.args[1][-1] for c in compose.call_args_list]==['honcho-deriver']
        with patch.object(mod,'honcho_compose') as compose:
            assert mod.cmd_honcho_runtime(SimpleNamespace(stack=str(root),apply=True))==0
            compose.assert_not_called()
        assert mod.honcho_runtime_plan(root)[0]==0
        source.return_value=None
        assert mod.honcho_runtime_plan(root)[0]==2
        with patch.object(mod,'honcho_compose') as compose:
            assert mod.cmd_honcho_runtime(SimpleNamespace(stack=str(root),apply=True))==2
            compose.assert_not_called()
    # Preserve receipt invalidation before a failed build and record only when
    # the selected checkout and observed tag remain stable throughout.
    with patch.object(mod.os,'geteuid',return_value=1000), patch.object(mod.Path,'stat',autospec=True) as fake_stat:
        # Path stat is also used by receipt validation; mock only the approved
        # stack/input and receipt observations in this transaction test.
        fake_stat.return_value.st_uid=1000
        with patch.object(mod.Path,'resolve',autospec=True,side_effect=lambda self:self), patch.object(mod,'honcho_build_receipt_path',return_value=receipt), patch.object(mod,'managed_honcho_build_inputs',return_value=inputs), patch.object(mod,'honcho_tag_image_id',return_value=target), patch.object(mod,'atomic_write') as write, patch.object(mod,'honcho_compose',side_effect=subprocess.CalledProcessError(1,'compose')):
            try:
                mod.cmd_build_honcho(SimpleNamespace(stack=str(root),require_owned=True,pull=False))
            except subprocess.CalledProcessError:
                pass
            else:
                raise AssertionError('failed build accepted')
            write.assert_not_called()
    assert not receipt.exists()
print("V14.6.2 LATEST-SUPPORTED UPSTREAM FIXTURES: PASS")

# Valkey-only update: the scoped helper must pull only the affected image, and
# an old owned container must be explicitly recreated, not considered current
# merely because its tag was already pulled. No fake full refresh.
from types import SimpleNamespace
from unittest.mock import patch
import subprocess
with tempfile.TemporaryDirectory() as td:
    root=Path(td); ref='valkey/valkey:8-alpine'; service='searxng-valkey'
    old={'Id':'1'*64,'Image':'sha256:'+'a'*64,'State':{'Running':True}}
    new={'Id':'2'*64,'Image':'sha256:'+'b'*64,'State':{'Running':True}}
    dig='sha256:'+'c'*64; prior='sha256:'+'d'*64
    args=SimpleNamespace(stack=str(root),keys='VALKEY_IMAGE',phase='pull')
    registry=subprocess.CompletedProcess([],0,'Digest: '+dig+'\n','')
    with patch.object(mod,'scoped_search_model',return_value=(service,ref)), patch.object(mod,'scoped_search_container',return_value=old), patch.object(mod,'scoped_search_local_image',side_effect=[(old['Image'],[ref+'@'+prior]),(new['Image'],[ref+'@'+dig])]), patch.object(mod,'run',return_value=registry), patch.object(mod,'honcho_compose') as compose:
        assert mod.cmd_search_images(args)==0
        compose.assert_called_once_with(root,['pull',service],3600)
    with patch.object(mod,'scoped_search_model',return_value=(service,ref)), patch.object(mod,'scoped_search_container',return_value=old), patch.object(mod,'scoped_search_local_image',return_value=(new['Image'],[ref+'@'+dig])), patch.object(mod,'run',return_value=registry), patch.object(mod,'honcho_compose') as compose:
        assert mod.cmd_search_images(args)==0
        compose.assert_not_called()
    args.phase='reconcile'
    with patch.object(mod,'scoped_search_model',return_value=(service,ref)), patch.object(mod,'scoped_search_container',side_effect=[old,old,new]), patch.object(mod,'scoped_search_local_image',return_value=(new['Image'],[ref+'@'+dig])), patch.object(mod,'honcho_compose') as compose:
        assert mod.cmd_search_images(args)==0
        compose.assert_called_once_with(root,['up','-d','--pull','never','--no-build','--no-deps','--force-recreate',service],240)
    with patch.object(mod,'scoped_search_model',return_value=(service,ref)), patch.object(mod,'scoped_search_container',return_value=old), patch.object(mod,'scoped_search_local_image',return_value=(new['Image'],[ref+'@'+dig])), patch.object(mod,'honcho_compose'):
        assert mod.cmd_search_images(args)==1, 'retained stale container must fail identity verification'
    with patch.object(mod,'scoped_search_model',return_value=(service,ref)), patch.object(mod,'scoped_search_container',return_value=new), patch.object(mod,'scoped_search_local_image',return_value=(new['Image'],[ref+'@'+dig])), patch.object(mod,'honcho_compose') as compose:
        assert mod.cmd_search_images(args)==0
        compose.assert_not_called()
    with patch.object(mod,'scoped_search_model',return_value=None), patch.object(mod,'honcho_compose') as compose:
        assert mod.cmd_search_images(args)==0
        compose.assert_not_called()
print('PASS scoped search image pull, restart recovery, stale-only recreation and override preservation')
