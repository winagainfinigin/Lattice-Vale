#!/usr/bin/env python3
"""v14.5.1-derived policy-v11 model-aware Ollama / Honcho timeout / pressure diagnostics."""
from pathlib import Path
import json, re, subprocess, sys, tempfile

ROOT=Path(__file__).resolve().parents[1]
cfg=(ROOT/'stack/configure-stack.sh').read_text(encoding='utf-8')
manage=(ROOT/'stack/manage.sh').read_text(encoding='utf-8')
audit=(ROOT/'stack/state-audit.py').read_text(encoding='utf-8')
boot=(ROOT/'linux/bootstrap.sh').read_text(encoding='utf-8')
version=(ROOT/'VERSION.txt').read_text(encoding='ascii').strip()
assert version in {'14.5.1','14.5.2','14.5.3','14.5.4','14.5.42','14.5.43','14.5.44','14.5.45','14.5.46','14.5.47','14.6.0','14.6.1','14.6.2','14.6.3','14.6.4','14.6.5','14.6.6','14.6.7','14.6.9','14.7.0','14.7.1','14.7.2','14.7.3','14.7.4','14.7.5'}

policy_marker = 'POLICY_VERSION=13' if version in {'14.6.0','14.6.1','14.6.2','14.6.3','14.6.4','14.6.5','14.6.6','14.6.7','14.6.9','14.7.0','14.7.1','14.7.2','14.7.3','14.7.4','14.7.5'} else 'POLICY_VERSION=11'
for marker in (
    policy_marker, 'ollama_model_manifest_mib() {', 'resource_ollama_model_metrics() {',
    '[OLLAMA_TEXT_ARTIFACT_MIB]="$ollama_text_mib"', '[OLLAMA_EMBED_ARTIFACT_MIB]="$ollama_embed_mib"', '[OLLAMA_CONTEXT_LENGTH]="$ollama_context"',
    '[OLLAMA_MODEL_FLOOR_MIB]="$ollama_floor_mib"', 'reconcile_model_aware_ollama_resources() {',
    'Managed Ollama model artifacts are now measurable',
):
    assert marker in cfg, marker
if version in {'14.6.0','14.6.1','14.6.2','14.6.3','14.6.4','14.6.5','14.6.6','14.6.7','14.6.9','14.7.0','14.7.1','14.7.2','14.7.3','14.7.4','14.7.5'}:
    assert 'runtime-policy.py verify' in cfg
    assert 'runtime-policy.py ollama-floor' in cfg
    assert 'model-aware policy v13 ceiling' in cfg
    assert 'RUNTIME_POLICY_SCHEMA' in (ROOT/'compatibility.conf').read_text()
else:
    assert 'statev POLICY_VERSION)" == 11' in cfg
    assert 'values.get("POLICY_VERSION") != "11"' in audit
assert './configure-stack.sh --refresh-resource-policy' in manage
assert './configure-stack.sh --refresh-resource-policy' in boot

# Execute the exact manifest parser against a synthetic Ollama manifest store.
m=re.search(r"ollama_model_manifest_mib\(\) \{.*?<<'PY_OLLAMA_MANIFEST_SIZE'\n(.*?)\nPY_OLLAMA_MANIFEST_SIZE",cfg,re.S)
assert m, 'manifest-size heredoc not found'
parser=m.group(1)
with tempfile.TemporaryDirectory(prefix='lv151-model-manifest-') as td:
    root=Path(td)/'manifests/registry.ollama.ai/library/qwen3.5'
    root.mkdir(parents=True)
    # ~3.40 GiB total artifact, representative of the audited 4B class.
    total=3_650_000_000
    (root/'4b').write_text(json.dumps({
        'config':{'size':1_000_000},
        'layers':[{'size':total-1_000_000}]
    }),encoding='utf-8')
    p=subprocess.run([sys.executable,'-',str(Path(td)/'manifests'),'qwen3.5:4b'],input=parser,text=True,capture_output=True,timeout=10)
    assert p.returncode==0,p.stderr
    mib=int(p.stdout.strip())
    assert 3400 <= mib <= 3600,mib
    # Policy-v11 CPU formula: artifact + >=1GiB transient + context/16, round 256 MiB.
    ctx=8192; transient=max(1024,mib//4); ctx_over=max(256,min(2048,(ctx+15)//16))
    floor=max(4096,((mib+transient+ctx_over+255)//256)*256)
    assert floor >= 5120,(mib,floor)

# The post-download reconciliation must happen before embedding verification can load a model.
pos_reconcile=cfg.index('reconcile_model_aware_ollama_resources || return 1')
pos_verify=cfg.index('verify_honcho_embedding_model "$(opt_text localEmbeddingModel)"')
assert pos_reconcile < pos_verify

# Honcho 1.3.3 resolves transport timeout from profile YAML or HONCHO_TIMEOUT,
# not schema-2 JSON. Test actual embedded policy with isolated profile files.
import shutil,yaml
for marker in ('choose_honcho_timeout() {','apply_honcho_timeout_policy() {','.latticevale-timeout-auto',"h['timeout']", 'Preserving user-set Honcho request timeout'):
    assert marker in cfg,marker
timeout_code=cfg.split("<<'PY_HONCHO_TIMEOUT'",1)[1].split('\n',1)[1].split('\nPY_HONCHO_TIMEOUT',1)[0]
with tempfile.TemporaryDirectory(prefix='lv175-honcho-timeout-') as td:
    td=Path(td); shutil.copy2(ROOT/'stack/managed-plugins.py',td/'managed-plugins.py')
    home=td/'default';home.mkdir(); hp=home/'honcho.json'
    old=home/'honcho.json.latticevale-timeout-auto'; yp=home/'config.yaml'
    marker=home/'config.yaml.latticevale-honcho-timeout-auto'
    schema2={'hosts':{'hermes':{'schemaVersion':2,'enabled':True,'baseUrl':'http://honcho-api:8000','peerName':'preserve'}}}
    hp.write_text(json.dumps(schema2),encoding='utf-8'); before=hp.read_bytes()
    yp.write_text('memory: {provider: honcho}\nmodel: {default: keep}\n')
    def run(home,profile,seconds):
        r=subprocess.run([sys.executable,'-B','-',str(home/'honcho.json'),str(home/'honcho.json.latticevale-timeout-auto'),str(seconds),profile],input=timeout_code,cwd=td,text=True,capture_output=True,timeout=10)
        assert r.returncode==0,r.stderr
    def timeout(path):return yaml.safe_load(path.read_text())['honcho']['timeout']
    run(home,'default',180);assert timeout(yp)==180 and marker.read_text().strip()=='180' and hp.read_bytes()==before
    run(home,'default',150);assert timeout(yp)==150
    data=yaml.safe_load(yp.read_text());data['honcho']['timeout']=240
    yp.write_text(yaml.safe_dump(data));run(home,'default',90)
    assert timeout(yp)==240 and not marker.exists()
    worker=td/'profiles'/'worker';worker.mkdir(parents=True)
    (worker/'honcho.json').write_text(json.dumps({'hosts':{'hermes_worker':{'schemaVersion':2,'enabled':True,'baseUrl':'http://honcho-api:8000'}}}))
    (worker/'config.yaml').write_text('memory: {provider: honcho}\n')
    (worker/'honcho.json.pre-schema-2.bak').write_text(json.dumps({'baseUrl':'http://honcho-api:8000','timeout':210,'hosts':{'hermes_worker':{'enabled':True}}}))
    run(worker,'worker',150);assert timeout(worker/'config.yaml')==210 and timeout(yp)==240
    (worker/'config.yaml').write_text('memory: {provider: honcho}\n')
    (worker/'honcho.json.latticevale-timeout-auto').write_text('210\n')
    run(worker,'worker',120);assert timeout(worker/'config.yaml')==120
    (worker/'.env').write_text('HONCHO_TIMEOUT=250\n')
    run(worker,'worker',90);assert timeout(worker/'config.yaml')==120
    (worker/'.env').unlink()
    (worker/'config.yaml').write_text('memory: {provider: other}\n')
    run(worker,'worker',90);assert 'honcho:' not in (worker/'config.yaml').read_text()
    assert hp.read_bytes()==before
# Existing profile files must be preserved byte-for-byte; absent profiles use
# the upstream canonical host and retain the proven default memory identities.
import shutil
profile_code=cfg.split("<<'PY_HONCHO_PROFILE_CONFIG'",1)[1].split('\n',1)[1].split('\nPY_HONCHO_PROFILE_CONFIG',1)[0]
with tempfile.TemporaryDirectory() as td:
    td=Path(td); base=td/'data/hermes'; base.mkdir(parents=True)
    (base/'honcho.json').write_text(json.dumps({'baseUrl':'http://honcho-api:8000','hosts':{'hermes':{'enabled':True,'peerName':'human','workspace':'shared'}}}))
    for name in ('legacy','new'): (base/'profiles'/name).mkdir(parents=True)
    legacy=base/'profiles/legacy/honcho.json'; original=b'{"hosts":{"hermes.legacy":{"enabled":true,"aiPeer":"old-peer"}},"custom":true}\n'; legacy.write_bytes(original)
    (td/'.installer-managed-profiles').write_text('legacy\nnew\n')
    shutil.copy2(ROOT/'stack/managed-plugins.py',td/'managed-plugins.py')
    for _ in range(2):
        result=subprocess.run([sys.executable,'-B','-','.installer-managed-profiles'],input=profile_code,cwd=td,text=True,capture_output=True,timeout=10)
        assert result.returncode==0,result.stderr
        assert legacy.read_bytes()==original
        new=json.loads((base/'profiles/new/honcho.json').read_text())
        assert new['hosts']['hermes_new']=={'enabled':True,'baseUrl':'http://honcho-api:8000','aiPeer':'new','peerName':'human','workspace':'shared'}

# Pressure reporting must use a short delta and distinguish historical counters.
for marker in ('show_memory_pressure_summary() {','sleep 2','dmax=$((now_max-','HISTORICAL no new max/OOM events in 2s','ACTIVE memory.max +','CRITICAL oom_kill +'):
    assert marker in manage,marker

print('v14.5.1 MODEL-AWARE OLLAMA / HONCHO / PRESSURE FIXTURES: PASS')
