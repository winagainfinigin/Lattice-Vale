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
    def observation(cmd, **kwargs):
        if cmd[:3] == ['docker','container','inspect']:
            assert cmd[3] == 'hermes-agent'
            return subprocess.CompletedProcess(cmd,0,json.dumps(raw),'')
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
    first = subprocess.CompletedProcess([],0,json.dumps(raw),'')
    second = subprocess.CompletedProcess([],0,json.dumps([metadata]),'')
    replacement = subprocess.CompletedProcess([],0,json.dumps(['f'*64,*raw[1:]]),'')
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

print("V14.6.2 LATEST-SUPPORTED UPSTREAM FIXTURES: PASS")
