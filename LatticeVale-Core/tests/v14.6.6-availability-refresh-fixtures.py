#!/usr/bin/env python3
"""Offline regression tests for Option 1's conditional managed-update policy."""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path
import subprocess
import tempfile
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
source = ROOT / 'linux/check-managed-updates.py'
assert source.is_file()
spec = importlib.util.spec_from_file_location('latticevale_check_updates', source)
assert spec is not None and spec.loader is not None
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)


def hermes_observation(image, ref, project, workdir, service, descriptor=None):
    return json.dumps([{'Name':'/hermes-agent','Image':image,'ImageManifestDescriptor':descriptor,
                        'Config':{'Image':ref,'Labels':{'com.docker.compose.project':project,
                        'com.docker.compose.project.working_dir':workdir,'com.docker.compose.service':service}}}])


def process(stdout: str = '', rc: int = 0, stderr: str = ''):
    return subprocess.CompletedProcess([], rc, stdout, stderr)

# No executable installs, Docker pulls or source checkout updates are performed
# by the conditional availability checker.
checker = source.read_text(encoding='utf-8')
assert 'apt-get' in checker and '"update", "-qq"' in checker
assert 'docker", "buildx", "imagetools", "inspect"' in checker
assert 'docker", "image", "inspect"' in checker
for operation in ['"pull"', '"checkout"', '"install", "-y"', '"upgrade", "-y"']:
    assert operation not in checker, operation
assert 'https://registry.npmjs.org/@tobilu%2Fqmd/latest' in checker
# Peeled annotated tags are needed to compare Honcho release commit SHAs.
assert '"ls-remote", "--tags"' in checker
assert '"--tags", "--refs"' not in checker
assert 'name.endswith("^{}")' in checker

with tempfile.TemporaryDirectory() as td:
    stack = Path(td)
    (stack / 'install-options.json').write_text(json.dumps({'matrix': False, 'searxng': False, 'qmd': False, 'honcho': False, 'ollamaBackend': 'windows-native'}))
    (stack / '.env').write_text('HERMES_IMAGE=nousresearch/hermes-agent:latest\nLATTICEVALE_HERMES_IMAGE_AUTO=nousresearch/hermes-agent:latest\n')
    digest = 'sha256:' + 'a' * 64
    changed = 'sha256:' + 'b' * 64
    responses = {
        'apt-get': process(),
        'apt-cache': process('  Installed: 1.0\n  Candidate: 1.0\n'),
        'docker': process(json.dumps(['docker.io/nousresearch/hermes-agent@'+digest])),
    }

    current_image_id = 'sha256:' + 'c' * 64
    def current_cmd(args, timeout=30, *, cwd=None):
        if args[:3] == ['docker','compose','config']:
            assert cwd == stack
            return process(json.dumps({'name':'hermesstack','services':{'hermes':{'image':'nousresearch/hermes-agent:latest'}}}))
        if args[:3] == ['docker','container','inspect']:
            return process(hermes_observation(current_image_id,'nousresearch/hermes-agent:latest','hermesstack',str(stack),'hermes'))
        if args[:3] == ['docker','image','inspect'] and args[3] == 'nousresearch/hermes-agent:latest':
            return process(json.dumps(current_image_id)+'\n'+json.dumps(['docker.io/nousresearch/hermes-agent@'+digest]))
        if args[:3] == ['docker','buildx','imagetools']:
            return process(f'Name: docker.io/nousresearch/hermes-agent:latest\nDigest: {digest}\n')
        if args[0] == 'dpkg':
            return process(rc=1)
        return responses.get(args[0], process())

    with patch.object(mod,'command',side_effect=current_cmd):
        updates, errors = mod.check(stack)
        assert not updates and not errors, (updates, errors)
    with patch.object(mod,'command',side_effect=lambda args, timeout=30, **kw: process(f'Digest: {changed}\n') if args[:3]==['docker','buildx','imagetools'] else current_cmd(args,timeout,**kw)):
        updates, errors = mod.check(stack)
        assert updates == ['Newer managed Docker image digest: HERMES_IMAGE'] and not errors, (updates, errors)

    # An unavailable remote registry is UNKNOWN, not a made-up update.
    with patch.object(mod,'command',side_effect=lambda args, timeout=30, **kw: process(rc=1) if args[:3]==['docker','buildx','imagetools'] else current_cmd(args,timeout,**kw)):
        updates, errors = mod.check(stack)
        assert not updates and errors == ['Cannot verify registry digest: HERMES_IMAGE'], (updates, errors)

    # A pulled tag is not proof that the existing container has adopted it.
    def container_observation(args, timeout=30, *, cwd=None, **changes):
        if args[:3] == ['docker','container','inspect']:
            values = [changes.get('id', 'sha256:'+'d'*64),
                      changes.get('ref','nousresearch/hermes-agent:latest'),
                      changes.get('project','hermesstack'),
                      changes.get('workdir',str(stack)),
                      changes.get('service','hermes')]
            return process(hermes_observation(*values))
        return current_cmd(args,timeout,cwd=cwd)
    with patch.object(mod,'command',side_effect=container_observation):
        assert mod.check(stack)==(['Managed Hermes container image ID differs from the local channel image'],[])
    for changes in ({'project':'foreign'}, {'workdir':str(stack/'foreign')},
                    {'service':'other'}, {'ref':'private.invalid/custom:42'},
                    {'id':'invalid'}):
        with patch.object(mod,'command',side_effect=lambda args,timeout=30,**kw: container_observation(args,timeout,**kw,**changes)):
            assert mod.check(stack)==([],['Cannot verify owned Hermes container image ID'])
    for err, expected in (('Error: No such container: hermes-agent',([],[])),
                          ('Cannot connect to the Docker daemon',([],['Cannot verify owned Hermes container image ID']))):
        with patch.object(mod,'command',side_effect=lambda args,timeout=30,**kw: process(rc=1,stderr=err) if args[:3]==['docker','container','inspect'] else current_cmd(args,timeout,**kw)):
            assert mod.check(stack)==expected
    # A Compose override takes precedence even when .env retains the managed tag.
    def custom_compose(args, timeout=30, *, cwd=None):
        if args[:3] == ['docker','compose','config']:
            return process(json.dumps({'name':'hermesstack','services':{'hermes':{'image':'private.invalid/custom:42'}}}))
        assert args[0] != 'docker', args
        return current_cmd(args,timeout,cwd=cwd)
    with patch.object(mod,'command',side_effect=custom_compose):
        assert mod.check(stack)==([],[])
    with patch.object(mod,'command',side_effect=lambda args,timeout=30,**kw: process(rc=1) if args[:3]==['docker','compose','config'] else current_cmd(args,timeout,**kw)):
        assert mod.check(stack)==([],['Cannot verify effective Hermes Compose image channel'])
    with patch.object(mod,'command',side_effect=lambda args,timeout=30,**kw: process(rc=1,stderr='permission denied') if args[:3]==['docker','image','inspect'] else current_cmd(args,timeout,**kw)):
        assert mod.check(stack)==([],['Cannot inspect locally imported Docker image: HERMES_IMAGE'])
    with patch.object(mod,'command',side_effect=lambda args,timeout=30,**kw: process(rc=1,stderr='Error: No such image: nousresearch/hermes-agent:latest') if args[:3]==['docker','image','inspect'] else current_cmd(args,timeout,**kw)):
        assert mod.check(stack)==(['Managed Docker image not installed: HERMES_IMAGE'],[])

    # Explicit user-owned image overrides are never compared or silently updated.
    (stack / '.env').write_text('HERMES_IMAGE=example.local/private:1.2\nLATTICEVALE_HERMES_IMAGE_AUTO=nousresearch/hermes-agent:latest\n')
    with patch.object(mod,'command',side_effect=lambda args, timeout=30: process('  Installed: 1.0\n  Candidate: 1.0\n') if args[0]=='apt-cache' else process(rc=1) if args[0]=='dpkg' else process()):
        updates, errors=mod.check(stack)
        assert not updates and not errors, (updates, errors)

# APT checks compare candidate against installed; same candidate triggers no update.
with patch.object(mod,'command',side_effect=lambda args, timeout=30: process('  Installed: 1.0\n  Candidate: 2.0\n') if args[0]=='apt-cache' else process()):
    # dpkg returns success for a candidate that is greater.
    updates, errors=mod.latest_apt()
    assert len(updates)==len(mod.PACKAGES) and not errors

# Version-only 14.6.5/14.6.6 -> 14.6.7 remains a same-schema patch, not
# a forced cumulative migration. Older, structurally changed installs still migrate.
ps=(ROOT/'Install-LatticeVale.ps1').read_text(encoding='utf-8')
assert "($BundleVersion -eq '14.6.8' -and $optionVersion -in @('14.6.5','14.6.6','14.6.7')" in ps
assert "($stateVersion -eq '' -or $stateVersion -eq $optionVersion)" in ps
assert '$needsMigration = ($versionMismatch -and -not $maintenanceUpgrade)' in ps
assert "$installMode -eq 'resume' -and -not $forceManagedUpdate" in ps
assert "$options['forceManagedUpdate'] = $true" in ps
assert 'LATTICEVALE_MANAGED_UPDATE_STATUS=(available|none|unknown)' in ps
assert 'linux\\check-managed-updates.py' in ps
assert 'Option 6' in ps
# A fresh Option 1 availability check, not the former elapsed-days marker,
# determines whether the APT preflight offers a package-index refresh.
apt_preflight = ps.split("$aptRefreshProbeScript = @'", 1)[1].split("'@", 1)[0]
assert 'MANAGED_REPAIR_REFRESH_DAYS' not in apt_preflight
assert 'LAST_SUCCESS_EPOCH' not in apt_preflight

boot=(ROOT/'linux/bootstrap.sh').read_text(encoding='utf-8')
assert 'now_epoch - last_refresh_epoch >= repair_refresh_interval_seconds' not in boot
assert 'No managed software refresh was requested or confirmed' in boot
assert 'repair_refresh_pending=true' in boot
assert '.repair-package-refresh-pending' in boot
assert 'force_managed_update' in boot
assert 'MANAGED_REPAIR_REFRESH_DAYS=30' in (ROOT/'compatibility.conf').read_text(encoding='utf-8')
assert (ROOT/'VERSION.txt').read_text().strip()=='14.7.2'
# The existing read-only state audit surfaces recorded (not fetched) latest-tag
# digests and must never print user-owned image refs containing credentials.
import importlib.util
with tempfile.TemporaryDirectory(prefix='lv-image-audit-') as tmp:
    from pathlib import Path
    audit_path=ROOT/'stack/state-audit.py'
    spec=importlib.util.spec_from_file_location('latticevale_state_audit_fixture', audit_path)
    audit_mod=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(audit_mod)
    inventory=Path(tmp)/'data/latticevale/managed-upstreams.json'
    inventory.parent.mkdir(parents=True)
    inventory.write_text(json.dumps({'images': {
        'HERMES_IMAGE': {'declaredRef': 'nousresearch/hermes-agent:latest',
                         'repoDigests': ['nousresearch/hermes-agent@sha256:' + 'a'*64]},
        'OLLAMA_IMAGE': {'declaredRef': 'ollama/ollama:latest', 'repoDigests': []},
        'SYNAPSE_IMAGE': {'declaredRef': 'user:secret@registry.invalid/synapse:latest',
                          'repoDigests': ['synapse@sha256:' + 'b'*64]},
        'POSTGRES_IMAGE': {'declaredRef': 'postgres:16-alpine', 'repoDigests': []},
    }}), encoding='utf-8')
    rows=audit_mod.recorded_floating_image_digests(Path(tmp))
    assert rows == ['HERMES_IMAGE=nousresearch/hermes-agent:latest digest=sha256:'+'a'*64,
                    'OLLAMA_IMAGE=ollama/ollama:latest digest=unavailable'], rows
    assert audit_mod.recorded_floating_image_digests(Path(tmp)/'not-present') == []

print('v14.6.6 conditional managed-update fixtures: PASS')

# Real selected-channel check: a matching ROCm digest is current; explicit
# CPU fallback takes precedence over the requested AMD mode.
# The selected registry-backed services now require effective model and exact
# container evidence in addition to registry digests. Keep all channel tests.
def selected_cmd(args, timeout=30, *, cwd=None):
    refs={'hermes':'nousresearch/hermes-agent:latest','honcho-db':'pgvector/pgvector:pg15',
          'honcho-redis':'redis:8-alpine','ollama':images.get('OLLAMA_IMAGE')}
    if args[:3]==['docker','compose','config']:
        return process(json.dumps({'name':'hermesstack','services':{k:{'image':v} for k,v in refs.items()}}))
    if args[:3]==['docker','container','inspect'] and args[3]!='hermes-agent':
        service=args[3][len('hermes-'):]
        return process(json.dumps([{'Name':'/hermes-'+service,'Image':current_image_id,
            'Config':{'Image':refs[service],'Labels':{'com.docker.compose.project':'hermesstack',
            'com.docker.compose.service':service,'com.docker.compose.project.working_dir':str(stack)}}}]))
    if args[:3]==['docker','image','inspect'] and args[3]!='nousresearch/hermes-agent:latest':
        return process(current_image_id if args[-1]=='{{.Id}}' else json.dumps(['repo@'+digest]))
    return current_cmd(args,timeout,cwd=cwd)
with patch.object(mod,'command',side_effect=selected_cmd):
    options={'honcho':True,'ollamaBackend':'managed','ollamaAcceleration':'amd'}
    images={'OLLAMA_IMAGE':'ollama/ollama:rocm','LATTICEVALE_OLLAMA_IMAGE_AUTO':'ollama/ollama:rocm','LATTICEVALE_OLLAMA_ACCELERATION':'amd'}
    assert mod.image_updates(images,options,stack)==([],[])
    images.update(OLLAMA_IMAGE='ollama/ollama:latest',LATTICEVALE_OLLAMA_IMAGE_AUTO='ollama/ollama:latest',LATTICEVALE_OLLAMA_ACCELERATION='cpu')
    assert mod.image_updates(images,options,stack)==([],[])
    images.update(OLLAMA_IMAGE='private.invalid/custom:1')
    assert mod.image_updates(images,options,stack)==([],[])

import re
for name in ('configure-stack.sh','manage.sh','directml-gateway.sh'):
    text=(ROOT/'stack'/name).read_text()
    expression=re.search(r"jq -e '(\(\.useGpuAcceleration[^']+)'",text)
    assert expression, name
    for value, truth in ((False,False),(True,True),(None,True)):
        opts={} if value is None else {'useGpuAcceleration':value}
        result=subprocess.run(['jq','-e',expression.group(1)],input=json.dumps(opts),capture_output=True,text=True)
        assert (result.returncode==0)==truth,(name,value,result.stdout)
print('PASS effective ROCm channel, CPU fallback and explicit GPU-disablement')

# A DirectML-only text backend without a fallback/embedding role must not
# request a managed Ollama image. CPU opt-out restores the Ollama text role.
opts={'hermesLocalAI':True,'localTextBackend':'directml','directmlFallbackPolicy':'none','ollamaBackend':'managed'}
assert not mod.selected(opts,'ollama')
assert mod.selected({**opts,'useGpuAcceleration':False},'ollama')
assert mod.selected({**opts,'honcho':True},'ollama')
assert mod.selected({**opts,'directmlFallbackPolicy':'managed'},'ollama')
assert not mod.selected({**opts,'honcho':True,'ollamaBackend':'windows-native'},'ollama')


# Confirmed prerequisite-only drift must not request a full application refresh.
# An unrelated unknown source remains unknown; it does not manufacture an update.
assert mod.update_scope([]) == 'none'
assert mod.update_scope(['Ubuntu package update: ca-certificates']) == 'prerequisites'
assert mod.update_scope(['Missing managed Ubuntu package: jq', 'Ubuntu package update: curl']) == 'prerequisites'
for update in ('Ubuntu package update: docker-ce', 'Newer managed Docker image digest: HERMES_IMAGE',
               'Newer or different official Honcho stable source', 'unrecognized update category'):
    assert mod.update_scope([update]) == 'full'
    assert mod.update_scope(['Ubuntu package update: ca-certificates', update]) == 'full'
assert 'LATTICEVALE_MANAGED_UPDATE_SCOPE=' in checker
assert "$updateScope -eq 'prerequisites'" in ps
assert '$refreshPrerequisitesOnly = $true' in ps
assert '$refreshPrerequisitesOnlyArg' in ps
assert 'refresh_prerequisites_only="${7:-false}"' in boot
# Execute the actual bootstrap refresh decision with disposable marker files.
# A prerequisite-only run must never create a new full-refresh handoff, but
# interrupted full refreshes and explicit Option 6 retain their existing semantics.
import os
start = boot.index('repair_refresh_state="$stack_dir/.repair-package-refresh"')
end = boot.index('\n. /etc/os-release', start)
decision = boot[start:end]
for root_only, full, saved, expected in (
    (True, False, None, 'false false'),
    (False, True, None, 'true true'),
    (False, False, None, 'false false'),
    (True, False, 5, 'true false'),
    (True, False, 4, 'true true'),
    (False, True, 5, 'true false'),
):
    with tempfile.TemporaryDirectory() as td:
        target = Path(td)
        if saved is not None:
            (target / '.repair-package-refresh-pending').write_text(f'POLICY_REVISION={saved}\nINSTALLER_VERSION=14.7.0\n')
        script = 'set -Eeuo pipefail\nrepair_run=true\nrepair_refresh_revision=5\ninstaller_version=14.7.0\n' + decision + '\nprintf "RESULT=%s %s\\n" "$repair_refresh_pending" "$repair_root_refresh_needed"\n'
        env = dict(os.environ, stack_dir=td, force_managed_update=str(full).lower(), refresh_prerequisites_only=str(root_only).lower())
        result = subprocess.run(['bash','-c',script], env=env, capture_output=True, text=True, timeout=10)
        assert result.returncode == 0 and f'RESULT={expected}' in result.stdout, (result.stdout,result.stderr)
        assert (target / '.repair-package-refresh-pending').exists() == (saved is not None)
# Root-only actually enters the prerequisite install branch, without changing the
# marker-writing condition or full Docker refresh predicate.
assert 'if [[ "$repair_root_refresh_needed" == true || "$refresh_prerequisites_only" == true ]]; then' in boot
assert 'if [[ "$docker_packages_ready" != true || "$repair_root_refresh_needed" == true ]]; then' in boot
marker_write = boot.index('> "$repair_refresh_pending_file"')
assert boot.rfind('if [[ "$repair_root_refresh_needed" == true ]]; then',0,marker_write) > boot.rfind('fi\n',0,marker_write)
# Exercise the actual prerequisite branch without invoking APT, Docker, or root.
prereq_branch=boot[boot.index('prereq_packages=('):boot.index('python3 -m json.tool "$tmp_options"')]
for scope, expected in (('prerequisites',True),('full',True),('none',False)):
    harness = r"""set -Eeuo pipefail
repair_run=true
force_managed_update=false
repair_root_refresh_needed=false
refresh_prerequisites_only=false
if [[ "$SCOPE" == full ]]; then repair_root_refresh_needed=true; force_managed_update=true; fi
if [[ "$SCOPE" == prerequisites ]]; then refresh_prerequisites_only=true; fi
dpkg-query() { printf 'install ok installed\n'; }
run_apt_update_with_progress() { printf 'MOCK_APT_INDEX\n'; }
lv_apt_install() { printf 'MOCK_APT_INSTALL %s\n' "$*"; }
""" + prereq_branch
    result=subprocess.run(['bash','-c',harness],env=dict(os.environ,SCOPE=scope),capture_output=True,text=True,timeout=10)
    assert result.returncode==0,(scope,result.stderr)
    assert ('MOCK_APT_INSTALL' in result.stdout)==expected,(scope,result.stdout)
    if expected:
        assert 'ca-certificates' in result.stdout and 'docker-ce' not in result.stdout,result.stdout
print('PASS prerequisite scope, full refresh, and interrupted refresh decision matrix')

# Real ownership regression: Git's root invocation refuses a normal user-owned
# checkout. The checker must inspect it as the selected stack owner instead.
# On ordinary non-root CI, exercise the same exact Git reader under the CI user.
import pwd
import shutil
with tempfile.TemporaryDirectory() as td:
    base=Path(td); base.chmod(0o755)
    stack=base/'stack'; repo=stack/'vendor'/'honcho'; repo.mkdir(parents=True)
    for args in (['init','-q'], ['remote','add','origin','https://github.com/plastic-labs/honcho.git'],
                 ['-c','user.name=Fixture','-c','user.email=fixture@example.invalid','commit','--allow-empty','-qm','fixture']):
        subprocess.run(['git','-C',str(repo),*args],check=True,capture_output=True,timeout=10)
    expected=subprocess.run(['git','-C',str(repo),'rev-parse','HEAD'],check=True,capture_output=True,text=True,timeout=10).stdout.strip()
    if os.geteuid()==0:
        eligible=next((a for a in pwd.getpwall() if 1000<=a.pw_uid<=65534 and a.pw_dir.startswith('/') and Path(a.pw_dir).is_dir() and a.pw_name!='nobody'),None)
        if eligible is not None and shutil.which('runuser'):
            for path in (stack,*stack.rglob('*')):
                os.chown(path,eligible.pw_uid,eligible.pw_gid)
            # Isolate Git configuration in the negative control. Do not alter any
            # global safe.directory settings or depend on the host configuration.
            clean_env=dict(os.environ, GIT_CONFIG_GLOBAL='/dev/null', GIT_CONFIG_NOSYSTEM='1')
            clean_env.pop('SUDO_UID',None)
            failed=subprocess.run(['git','-C',str(repo),'rev-parse','HEAD'],env=clean_env,capture_output=True,text=True,timeout=10)
            assert failed.returncode != 0 and 'dubious ownership' in failed.stderr, failed.stderr
            good=mod.honcho_checkout_command(stack,repo,['rev-parse','HEAD'])
            assert good.returncode == 0 and good.stdout.strip()==expected, good.stderr
            origin=mod.honcho_checkout_command(stack,repo,['remote','get-url','origin'])
            assert origin.returncode==0 and origin.stdout.strip()=='https://github.com/plastic-labs/honcho.git'
            print('PASS real root Git dubious-ownership reproduction and owner-context correction')
        else:
            print('Root Git ownership reproduction not run: no eligible local user')
    else:
        good=mod.honcho_checkout_command(stack,repo,['rev-parse','HEAD'])
        assert good.returncode==0 and good.stdout.strip()==expected,good.stderr
        print('PASS owner-context Git inspection as non-root')
    # An unrelated checkout reached through a symlink is not trusted.
    foreign=stack/'vendor'/'foreign'; repo.rename(foreign); repo.symlink_to(foreign,target_is_directory=True)
    try:
        mod.honcho_checkout_command(stack,repo,['rev-parse','HEAD'])
    except OSError:
        pass
    else:
        raise AssertionError('symlinked Honcho checkout was trusted')

# Regression for the actual Option 1 traceback: stable v-prefixed tags used to
# pass the filter but then call .groups() on a failed word-boundary search.
# Execute both real selectors against actual lightweight and annotated Git refs.
import io
from contextlib import redirect_stdout
from http.client import IncompleteRead
import sys
up_spec = importlib.util.spec_from_file_location('honcho_upstream_selector', ROOT/'stack/managed-upstreams.py')
upstream = importlib.util.module_from_spec(up_spec); up_spec.loader.exec_module(upstream)
with tempfile.TemporaryDirectory(prefix='lv-honcho-tags-') as td:
    stack = Path(td)
    repo = stack/'vendor/honcho'
    repo.mkdir(parents=True)
    def git(*args):
        return subprocess.run(['git','-C',str(repo),*args],check=True,capture_output=True,text=True,timeout=10).stdout
    git('init','-q'); git('config','user.name','Fixture'); git('config','user.email','fixture@example.invalid')
    git('config','commit.gpgsign','false'); git('config','tag.gpgsign','false')
    git('commit','--allow-empty','-qm','first'); first = git('rev-parse','HEAD').strip()
    git('tag','v3.7.0'); git('tag','3.10.0')
    git('commit','--allow-empty','-qm','second'); latest = git('rev-parse','HEAD').strip()
    git('tag','-a','v3.10.0','-m','annotated'); git('tag','v9.0.0-rc.1'); git('tag','malformed')
    annotated = git('rev-parse','refs/tags/v3.10.0').strip()
    full = git('ls-remote','--tags',str(repo)); unpeeled = git('ls-remote','--tags','--refs',str(repo))
    assert annotated != latest and f'{latest}\trefs/tags/v3.10.0^{{}}' in full
    official = 'https://github.com/plastic-labs/honcho.git'
    env = {'LATTICEVALE_HONCHO_SOURCE_AUTO':latest, 'HERMES_IMAGE':'private.invalid/user:1'}
    options = {'honcho':True,'qmd':False,'ollamaBackend':'windows-native'}
    (stack/'install-options.json').write_text(json.dumps(options))
    (stack/'.env').write_text('\n'.join(k+'='+v for k,v in env.items())+'\n')
    def checkout(current=latest, origin=official, rc=0):
        return [process(current,rc),process(origin)]
    # Exercise the same optional_sources path as the crash, rather than merely
    # testing a regex. This assertion raises AttributeError on the old source.
    with patch.object(mod,'honcho_checkout_command',side_effect=checkout()), patch.object(mod,'command',return_value=process(full)):
        assert mod.optional_sources(stack,env,options)==([],[])
    for listing in (full, '\n'.join(reversed(full.splitlines())), full+full):
        assert mod.latest_honcho_stable_commit(listing)==latest
    assert mod.latest_honcho_stable_commit(first+'\trefs/tags/3.7.0\n')==first
    for listing in (unpeeled, '\n'.join(reversed(unpeeled.splitlines())),unpeeled+unpeeled):
        with patch.object(upstream,'run',return_value=process(listing)):
            assert upstream.latest_honcho_stable_tag(official)=='v3.10.0'
    for invalid in ('', 'broken response', 'not-a-sha\trefs/tags/v3.10.0',
                    latest+'\trefs/tags/v9.0.0-rc.1', latest+'\trefs/tags/v9.0.0+build',
                    full+first+'\trefs/tags/v3.10.0\n',latest+'\trefs/tags/v3.10.0^{}\n'):
        assert mod.latest_honcho_stable_commit(invalid) is None, invalid
    with patch.object(mod,'honcho_checkout_command',side_effect=checkout(first)),patch.object(mod,'command',return_value=process(full)):
        assert mod.optional_sources(stack,{**env,'LATTICEVALE_HONCHO_SOURCE_AUTO':first},options)==(['Newer or different official Honcho stable source'],[])
    for remote in (process(full,rc=128),process('bad'),process('')):
        with patch.object(mod,'honcho_checkout_command',side_effect=checkout()),patch.object(mod,'command',return_value=remote):
            assert mod.optional_sources(stack,env,options)==([],['Cannot determine latest Honcho stable tag'])
    for checkout_result in (checkout(rc=128),checkout(current=''),checkout(origin='')):
        with patch.object(mod,'honcho_checkout_command',side_effect=checkout_result),patch.object(mod,'command') as remote:
            assert mod.optional_sources(stack,env,options)==([],['Cannot inspect Honcho checkout'])
            remote.assert_not_called()
    for current, origin in ((first,official),(latest,'https://example.invalid/custom.git')):
        with patch.object(mod,'honcho_checkout_command',side_effect=checkout(current,origin)),patch.object(mod,'command') as remote:
            assert mod.optional_sources(stack,env,options)==([],[])
            remote.assert_not_called()
    with patch.object(mod,'honcho_checkout_command',side_effect=OSError('permission denied')):
        assert mod.optional_sources(stack,env,options)==([],['Cannot compare Honcho source'])
    with patch.object(mod,'honcho_checkout_command',side_effect=checkout()),patch.object(mod,'command',side_effect=subprocess.TimeoutExpired('git',30)):
        assert mod.optional_sources(stack,env,options)==([],['Cannot compare Honcho source'])
    # A malformed or failed QMD probe cannot discard a confirmed Honcho update.
    both = {**options,'qmd':True}
    def mixed_cmd(args, timeout=30, **kw):
        if args[:2]==['docker','run']:
            assert args[args.index('--pull')+1]=='never'
            return process('qmd 2.5.3')
        if args[:3]==['docker','compose','config']:
            return process(json.dumps({'name':'hermesstack','services':{name:{'image':'hermes-qmd:local'} for name in ('qmd','qmd-indexer')}}))
        if args[:3]==['docker','image','inspect']:
            return process(current_image_id)
        if args[:3]==['docker','container','inspect']:
            service=args[3][len('hermes-'):]
            return process(json.dumps([{'Name':'/hermes-'+service,'Image':current_image_id,
                'Config':{'Image':'hermes-qmd:local','Labels':{'com.docker.compose.project':'hermesstack',
                'com.docker.compose.service':service,'com.docker.compose.project.working_dir':str(stack)}}}]))
        assert args[:2]==['git','ls-remote'],args
        return process(full)
    for payload in ([],None,{'version':None},{'version':123},{'version':'2.6.0-rc.1'}, {'version':'junk 2.6.0'}):
        with patch.object(mod,'command',side_effect=mixed_cmd),patch.object(mod,'urlopen',return_value=io.BytesIO(json.dumps(payload).encode())),patch.object(mod,'honcho_checkout_command',side_effect=checkout(first)):
            assert mod.optional_sources(stack,{**env,'LATTICEVALE_HONCHO_SOURCE_AUTO':first},both)==(['Newer or different official Honcho stable source'],['Cannot determine current QMD stable release'])
    for exc in (IncompleteRead(b'partial'), OSError('offline'), RecursionError('malformed nested JSON'), UnicodeDecodeError('utf-8',b'\xff',0,1,'invalid')):
        with patch.object(mod,'command',side_effect=mixed_cmd),patch.object(mod,'urlopen',side_effect=exc),patch.object(mod,'honcho_checkout_command',side_effect=checkout(first)):
            assert mod.optional_sources(stack,{**env,'LATTICEVALE_HONCHO_SOURCE_AUTO':first},both)==(['Newer or different official Honcho stable source'],['Cannot compare QMD npm versions'])
    # Captured official GitHub tag objects and peeled commits (verified by
    # read-only GitHub API). This is a fixed sample, not a latest-release pin.
    official_refs = (
        '207a52a6e864de404570a2ad11cc1526d756e557\trefs/tags/v3.7.0\n'
        '2addbf6231ea9cd318a5532b4156c095b6463217\trefs/tags/v3.7.0^{}\n'
        '7e76e89ff8e2d5ed939741e61f382d435d589cdb\trefs/tags/v3.6.2\n'
        'e212feef9bb0e085b2a660a0181d13234dbf858b\trefs/tags/v3.6.2^{}\n'
    )
    assert mod.latest_honcho_stable_commit(official_refs)=='2addbf6231ea9cd318a5532b4156c095b6463217'
    with patch.object(upstream,'run',return_value=process('\n'.join(row for row in official_refs.splitlines() if not row.endswith('^{}')))):
        assert upstream.latest_honcho_stable_tag(official)=='v3.7.0'
    def qmd_then_failed_honcho(args,timeout=30,**kw):
        if args[0]=='docker':
            return mixed_cmd(args,timeout,**kw)
        return process(rc=128)
    with patch.object(mod,'command',side_effect=qmd_then_failed_honcho),patch.object(mod,'urlopen',return_value=io.BytesIO(b'{"version":"2.10.0"}')),patch.object(mod,'honcho_checkout_command',side_effect=checkout()):
        assert mod.optional_sources(stack,env,both)==(['Newer QMD npm release'],['Cannot determine latest Honcho stable tag'])
    with patch.object(mod,'command') as command_mock,patch.object(mod,'honcho_checkout_command') as checkout_mock:
        assert mod.optional_sources(stack,env,{'honcho':False,'qmd':False})==([],[])
        command_mock.assert_not_called(); checkout_mock.assert_not_called()
    with patch.object(mod,'command') as command_mock:
        assert mod.optional_sources(stack,{**env,'QMD_VERSION':'2.5.3-custom'}, {'qmd':True})==([],[])
        command_mock.assert_not_called()
    with tempfile.TemporaryDirectory() as empty:
        assert mod.optional_sources(Path(empty),{}, {'honcho':True})==(['Managed Honcho source missing'],[])
    # The actual CLI protocol must retain verified prerequisite updates when a
    # separate source is unknown; Option 1 then selects the prerequisites path.
    with patch.object(mod,'latest_apt',return_value=(['Ubuntu package update: ca-certificates'],[])),patch.object(mod,'image_updates',return_value=([],[])),patch.object(mod,'honcho_checkout_command',side_effect=checkout()),patch.object(mod,'command',return_value=process('bad',128)),patch.object(mod.os,'geteuid',return_value=0),patch.object(sys,'argv',['checker',str(stack)]),redirect_stdout(io.StringIO()) as out:
        assert mod.main()==0
    assert out.getvalue().splitlines()==['UPDATE: Ubuntu package update: ca-certificates','UNVERIFIED: Cannot determine latest Honcho stable tag','LATTICEVALE_MANAGED_UPDATE_STATUS=available','LATTICEVALE_MANAGED_UPDATE_SCOPE=prerequisites']
    for tags, expected in ((full,'none'),('', 'unknown')):
        with patch.object(mod,'latest_apt',return_value=([],[])),patch.object(mod,'image_updates',return_value=([],[])),patch.object(mod,'honcho_checkout_command',side_effect=checkout()),patch.object(mod,'command',return_value=process(tags)),patch.object(mod.os,'geteuid',return_value=0),patch.object(sys,'argv',['checker',str(stack)]),redirect_stdout(io.StringIO()) as out:
            assert mod.main()==0
        assert out.getvalue().splitlines()[-2:]==['LATTICEVALE_MANAGED_UPDATE_STATUS='+expected,'LATTICEVALE_MANAGED_UPDATE_SCOPE=none']
    # A confirmed application update survives an unavailable prerequisite source.
    with patch.object(mod,'latest_apt',return_value=([],['APT unavailable'])),patch.object(mod,'image_updates',return_value=([],[])),patch.object(mod,'honcho_checkout_command',side_effect=checkout()),patch.object(mod,'command',return_value=process(first+'\trefs/tags/v4.0.0\n')):
        updates, errors=mod.check(stack)
        assert updates==['Newer or different official Honcho stable source'] and errors==['APT unavailable'] and mod.update_scope(updates)=='full'
    with patch.object(mod,'command',return_value=process(rc=125,stderr='permission denied')):
        assert mod.optional_sources(stack,{}, {'qmd':True})==([],['Cannot determine installed QMD version'])
    with patch.object(mod,'command',return_value=process(rc=125,stderr='docker: Error response from daemon: No such image: hermes-qmd:local')):
        assert mod.optional_sources(stack,{}, {'qmd':True})==(['QMD image missing or its installed version is unreadable'],[])
    # Probe errors are not evidence of missing optional Docker images.
    def matrix_probe_error(args, timeout=30, *, cwd=None, missing_digest=False):
        if args[:3]==['docker','compose','config']:
            return process(json.dumps({'name':'hermesstack','services':{'synapse':{'image':'matrixdotorg/synapse:latest'},'synapse-db':{'image':'postgres:16-alpine'}}}))
        return process('[null]') if missing_digest else process(rc=1,stderr='permission denied')
    with patch.object(mod,'command',side_effect=matrix_probe_error):
        assert mod.image_updates({'HERMES_IMAGE':'private.invalid/user:1'}, {'matrix':True,'ollamaBackend':'windows-native'},stack)==([],['Cannot inspect locally imported Docker image: SYNAPSE_IMAGE','Cannot inspect locally imported Docker image: POSTGRES_IMAGE'])
    with patch.object(mod,'command',side_effect=lambda args,timeout=30,**kw:matrix_probe_error(args,timeout,**kw,missing_digest=True)):
        assert mod.image_updates({'HERMES_IMAGE':'private.invalid/user:1'}, {'matrix':True,'ollamaBackend':'windows-native'},stack)==([],['Cannot verify locally imported Docker image digest: SYNAPSE_IMAGE','Cannot verify locally imported Docker image digest: POSTGRES_IMAGE'])
    def apt_cmd(args,timeout=30):
        if args[0]=='apt-cache': return process('Installed: 1.0\nCandidate: 2.0\n')
        if args[0]=='dpkg': return process(rc=2)
        return process()
    with patch.object(mod,'command',side_effect=apt_cmd):
        assert mod.latest_apt()==([],['Cannot compare package versions: '+p for p in mod.PACKAGES])
print('PASS actual Git tag inventory, cross-selector agreement, original traceback, source isolation and update scope')

# Check the real search image drift classifier, including interrupted pull and
# a same-name foreign container. Never accept name-only ownership.
with tempfile.TemporaryDirectory() as td:
    stack=Path(td); service='searxng-valkey'; ref='valkey/valkey:8-alpine'
    local='sha256:'+'a'*64; old='sha256:'+'b'*64
    row={'Name':'/hermes-'+service,'Image':old,'Config':{'Image':ref,'Labels':{'com.docker.compose.project':'hermesstack','com.docker.compose.service':service,'com.docker.compose.project.working_dir':str(stack)}}}
    with patch.object(mod,'command',return_value=process(json.dumps([row]))):
        assert mod.search_image_drift(stack,service,ref,local)=='stale'
        assert mod.search_image_drift(stack,service,ref,old)=='current'
    row['Config']['Labels']['com.docker.compose.project.working_dir']='/other/stack'
    with patch.object(mod,'command',return_value=process(json.dumps([row]))):
        assert mod.search_image_drift(stack,service,ref,local)=='unknown'
assert '$searchKeys.Count -eq $updateRows.Count' in ps
assert '$scopedSearchImages' in ps
print('PASS search image identity and positive scoped preflight selection')

# Docker 29 containerd-store manifest and index IDs must not cause false drift.
with tempfile.TemporaryDirectory() as td:
    stack=Path(td); service='synapse-db'; ref='postgres:16-alpine'
    local='sha256:a0aa83bb6b608d6d3471e79745b6be0fd25f09d1ae6a2ad87bb4b0074816ffbf'
    old='sha256:5f667e716d3899b935aa34bea216fafc64aab6aa26636dae2db76881b526e614'
    manifest='sha256:5d522d0586817f1c679d9ae2c1952fc2989fefe65d48738982b48501c558f6ee'
    desc={'digest':manifest,'mediaType':'application/vnd.oci.image.manifest.v1+json','platform':{'os':'linux','architecture':'amd64'}}
    row={'Name':'/hermes-'+service,'Image':old,'ImageManifestDescriptor':desc,'Config':{'Image':ref,'Labels':{'com.docker.compose.project':'hermesstack','com.docker.compose.service':service,'com.docker.compose.project.working_dir':str(stack)}}}
    def modern(args,timeout=30,**kw):
        if args[:3]==['docker','container','inspect']:
            return process(json.dumps([row]))
        assert args==['docker','image','inspect','--platform','linux/amd64',local],args
        return process(json.dumps([{'Id':manifest,'Descriptor':desc,'Os':'linux','Architecture':'amd64'}]))
    with patch.object(mod,'command',side_effect=modern):
        assert mod.search_image_drift(stack,service,ref,local)=='current'
        row['Name']='/hermes-agent'; row['Config']['Image']='nousresearch/hermes-agent:latest'; row['Config']['Labels']['com.docker.compose.service']='hermes'
        assert mod.hermes_container_drift(stack,local)=='current'
    with patch.object(mod,'command',side_effect=lambda args,timeout=30,**kw: modern(args,timeout,**kw) if args[:3]==['docker','container','inspect'] else process(rc=1)):
        assert mod.hermes_container_drift(stack,local)=='unknown'
print('PASS platform-aware managed registry and Hermes deployment comparisons')
