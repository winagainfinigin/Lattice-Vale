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
            return process('\n'.join(map(json.dumps,[current_image_id,'nousresearch/hermes-agent:latest','hermesstack',str(stack),'hermes'])))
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
            return process('\n'.join(map(json.dumps,values)))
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
assert (ROOT/'VERSION.txt').read_text().strip()=='14.7.0'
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
with patch.object(mod,'command',side_effect=current_cmd):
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
