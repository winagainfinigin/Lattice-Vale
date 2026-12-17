#!/usr/bin/env python3
"""v14.6.6 policy-v14 bounded borrowing and failure-path regressions."""
from __future__ import annotations
import importlib.util
import json
import tempfile
import random
import sys
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
STACK = ROOT / 'stack'
sys.path.insert(0, str(STACK))
from latticevale_arch import (host_memory_budget, resource_burst_metadata, service_memory_plan,
                              cpu_quota_plan, cpu_envelope_plan)  # noqa:E402

spec = importlib.util.spec_from_file_location('lv_resource_burst', STACK / 'resource-burst-controller.py')
assert spec and spec.loader
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)

# Conservative +2pp WSL host-headroom relaxation, while preserving floors.
for managed in (False, True):
    for directml in (False, True):
        last = -1
        for mem in range(3072, 25000, 501):
            plan = host_memory_budget(mem, 'cpu', managed, directml)
            assert plan['containerBudgetMiB'] + plan['reserveMiB'] == mem
            assert plan['containerBudgetMiB'] > last
            last = plan['containerBudgetMiB']
            if directml:
                assert plan['reserveMiB'] >= plan['directmlHostReserveMiB'] >= 0

meta = resource_burst_metadata(10123, matrix=True, searxng=True, qmd=True,
                               ollama=True, honcho=True, hermes_floor=1024, ollama_floor=2048)
limits = service_memory_plan(10123, matrix=True, searxng=True, qmd=True,
                             ollama=True, honcho=True, hermes_floor=1024, ollama_floor=2048)
assert set(meta) == set(limits)
assert all(0 < entry['memoryFloorMiB'] <= limits[k] for k, entry in meta.items())
assert all(entry['cpuShares'] > 0 for entry in meta.values())
assert meta['hermes']['cpuShares'] > meta['qmd-indexer']['cpuShares']
assert meta['qmd']['memoryFloorMiB'] == 1024
assert meta['qmd-indexer']['memoryFloorMiB'] == 1024

services = {
    'hermes': {'name': 'hermes-agent', 'cpu': 1600, 'mem': 2048, 'floor': 1024},
    'qmd-indexer': {'name': 'hermes-qmd-indexer', 'cpu': 1300, 'mem': 2048, 'floor': 1024},
    'ollama': {'name': 'hermes-ollama', 'cpu': 1300, 'mem': 1024, 'floor': 768},
}
base = {k: {'cpu': v['cpu'], 'mem': v['mem'], 'oom': False} for k, v in services.items()}
usage = {
    'hermes': {'cpu_pct': 155, 'mem': 1920, 'charged_mem': 1940},
    'qmd-indexer': {'cpu_pct': 3.5, 'mem': 220, 'charged_mem': 320},
    'ollama': {'cpu_pct': 2.5, 'mem': 270, 'charged_mem': 340},
}
record = {'lastUpdate': 0, 'services': {
    'hermes': {'up': 1, 'idle': 0},
    'qmd-indexer': {'up': 0, 'idle': 2},
    'ollama': {'up': 0, 'idle': 2},
}}

def decide(cur=base, work=usage, old=record, *, avail=4096, mpsi=0.05, cpsi=0.2,
           load1=0.3, iopsi=0.0, fresh=False, directml=False, active=True, now=500):
    return module.plan(services, cur, work, old,
                       available_mib=avail, memory_psi=mpsi, cpu_psi=cpsi,
                       cpu_load1=load1, io_psi=iopsi, fresh_oom=fresh, cpus=8,
                       directml_selected=directml, directml_active=active,
                       cpu_envelope=4200, directml_reserve=2000 if directml else 0,
                       budget=5120, now=now)

goal, counters = decide()
assert goal['hermes']['cpu'] > base['hermes']['cpu']
assert goal['hermes']['mem'] > base['hermes']['mem']
assert goal['qmd-indexer']['cpu'] < base['qmd-indexer']['cpu']
assert goal['qmd-indexer']['mem'] < base['qmd-indexer']['mem']
assert sum(x['cpu'] for x in goal.values()) <= 4200
assert sum(x['mem'] for x in goal.values()) <= 5120
assert module.plan(services, base, {**usage, 'hermes': {'cpu_pct': 151, 'mem': 100}}, record, available_mib=4096, memory_psi=0.1, cpu_psi=0.5, cpus=8, cpu_envelope=4200, budget=5120, now=500)[0]['hermes']['cpu'] > 1600
assert counters['hermes']['up'] == 2 and counters['qmd-indexer']['idle'] == 3
assert all(goal[k]['mem'] >= services[k]['floor'] for k in services)

# Memory pressure, I/O pressure, OOM, or missing essential telemetry retains
# canonical caps. CPU PSI alone cannot veto safe within-envelope CPU transfers:
# hard per-container CFS quotas can create CPU PSI >85% at tiny host load.
for kw in ({'mpsi': 5}, {'iopsi': 15}, {'fresh': True},
           {'avail': None}, {'avail': 350}):
    constrained, _ = decide(**kw)
    assert constrained == {k: {'cpu': v['cpu'], 'mem': v['mem']} for k, v in base.items()}, kw
for host_load in (0.31, 8.0):
    high_cpu_psi, _ = decide(cpsi=88, load1=host_load)
    assert high_cpu_psi['hermes']['cpu'] > base['hermes']['cpu']
    assert sum(k['cpu'] for k in high_cpu_psi.values()) <= 4200
# Genuinely busy host CPU prevents additional *DirectML-reserved* loans, but
# still permits redistribution *inside* the canonical Docker envelope.
true_host_pressure, _ = decide(cpsi=88, load1=8.0, directml=True, active=False)
assert sum(k['cpu'] for k in true_host_pressure.values()) <= 4200
false_host_pressure, _ = decide(cpsi=88, load1=0.31, directml=True, active=False)
assert sum(k['cpu'] for k in false_host_pressure.values()) <= 4200 + min(2000//3, 800)

# An idle DirectML host worker can lend only bounded CPU headroom; once active,
# its reserve is immediately reclaimed even during cooldown.
idle, _ = decide(directml=True, active=False)
assert sum(x['cpu'] for x in idle.values()) <= 4200 + min(2000//3, 800)
assert sum(x['cpu'] for x in idle.values()) <= 7200
active_limits = {k: {**base[k], **idle[k]} for k in services}
active_record = {'lastUpdate': 498, 'services': {
    k: {'up': 2, 'idle': 0} for k in services}}
active, _ = decide(cur=active_limits, old=active_record, directml=True, active=True, now=500)
assert sum(v['cpu'] for v in active.values()) <= 4200

# Reset borrowed resources to baseline when contention subsides.
quiet = {k: {'cpu_pct': 5, 'mem': min(250, v['mem']//4),
             'charged_mem': min(300, v['mem']//3)} for k, v in services.items()}
settled_record = {'lastUpdate': 200, 'services': {
    k: {'up': 0, 'idle': 3} for k in services}}
settled, _ = decide(cur={k: {**base[k], **goal[k]} for k in services},
                    work=quiet, old=settled_record)
assert all(settled[k]['cpu'] <= goal[k]['cpu'] or settled[k]['cpu'] <= services[k]['cpu'] for k in services)
assert sum(v['cpu'] for v in settled.values()) <= 4200
assert sum(v['mem'] for v in settled.values()) <= 5120

# Borrowing is preemptible: if an idle donor awakens, recover baseline
# CPU immediately despite the 45s cooldown; return RAM only from safe headroom.
borrowed = {k: {**base[k], **goal[k]} for k in services}
awakened_work = {**usage, 'qmd-indexer': {'cpu_pct': max(50, borrowed['qmd-indexer']['cpu'] / 10),
                                         'mem': int(borrowed['qmd-indexer']['mem'] * 0.84)}}
restored, _ = decide(cur=borrowed, work=awakened_work,
                     old={'lastUpdate': 498, 'services': {k: {'up': 0, 'idle': 0} for k in services}},
                     now=500)
assert restored['qmd-indexer']['cpu'] >= borrowed['qmd-indexer']['cpu']
assert restored['qmd-indexer']['mem'] >= borrowed['qmd-indexer']['mem']
assert sum(v['cpu'] for v in restored.values()) <= 4200
assert sum(v['mem'] for v in restored.values()) <= 5120

# Host DirectML CPU measurement: first sighting is conservative; two idle
# samples permit bounded borrowing, and renewed activity immediately reclaims.
with patch.object(module, 'directml_sample', side_effect=[{'41': 1000}, {'41': 1001}, {'41': 1002}, {'41': 5000}, None, {}]):
    telem = {}
    assert module.directml_workload(telem, 100) is True
    assert module.directml_workload(telem, 145) is True
    assert module.directml_workload(telem, 190) is False
    assert module.directml_workload(telem, 235) is True
    assert module.directml_workload(telem, 280) is True
    assert module.directml_workload(telem, 325) is False

# Parse both decimal and binary Docker memory units and absolute byte sizes.
assert module.mem_from_stats('1.5GiB / 2GiB') == 1536
assert module.mem_from_stats('1GB / 2GB') == 954
assert module.mem_from_stats('512MiB / 1GiB') == 512


# Demand-matched CPU: a saturated receiver already at its legal cap cannot
# cause a background donor to lose CPU quota needlessly.
at_cpu_cap = {k: v.copy() for k, v in base.items()}
at_cpu_cap['hermes']['cpu'] = 3600  # 45% of eight logical CPUs.
at_cpu_cap['qmd-indexer']['cpu'] = 400
at_cpu_cap['ollama']['cpu'] = 200
no_room_work = {
    'hermes': {'cpu_pct': 295, 'mem': 100, 'charged_mem': 120},
    'qmd-indexer': {'cpu_pct': 1, 'mem': 100, 'charged_mem': 120},
    'ollama': {'cpu_pct': 1, 'mem': 100, 'charged_mem': 120},
}
no_cpu_donation, _ = decide(cur=at_cpu_cap, work=no_room_work,
                            old={'lastUpdate': 0, 'services': {
                                k: {'up': 1 if k == 'hermes' else 0,
                                    'idle': 2 if k != 'hermes' else 0}
                                for k in services}}, now=500)
assert all(no_cpu_donation[k]['cpu'] == at_cpu_cap[k]['cpu'] for k in services)

# The same rule applies to memory: a capped receiver must not cause unused
# donor reductions, even when its working set is near the limit.
at_mem_cap = {k: v.copy() for k, v in base.items()}
at_mem_cap['hermes']['mem'] = 3584  # 1.75 x 2048-MiB canonical baseline.
at_mem_cap['qmd-indexer']['mem'] = 1024
at_mem_cap['ollama']['mem'] = 768
no_mem_room = {
    'hermes': {'cpu_pct': 2, 'mem': 3500, 'charged_mem': 3550},
    'qmd-indexer': {'cpu_pct': 1, 'mem': 150, 'charged_mem': 200},
    'ollama': {'cpu_pct': 1, 'mem': 150, 'charged_mem': 200},
}
no_mem_donation, _ = module.plan(
    services, at_mem_cap, no_mem_room,
    {'lastUpdate': 0, 'services': {k: {'up': 1 if k == 'hermes' else 0,
                                    'idle': 2 if k != 'hermes' else 0}
                                  for k in services}},
    available_mib=6000, memory_psi=0.1, cpu_psi=0.1, cpus=8,
    cpu_envelope=6000, budget=6400, now=500)
assert all(no_mem_donation[k]['mem'] == at_mem_cap[k]['mem'] for k in services)

# Only sustained, fresh throttling is an urgent CPU signal. Short-lived
# background wake-ups, missing records, and reset counters stay inconclusive.
assert module.sustained_quota_throttle(152, 152, 0, 0)
assert module.sustained_quota_throttle(120, 16, 0, 0)
assert not module.sustained_quota_throttle(3, 1, 0, 0)
assert not module.sustained_quota_throttle(150, 3, 0, 0)
assert not module.sustained_quota_throttle(150, 150, 200, 200)
assert not module.sustained_quota_throttle(150, 150, None, None)
assert not module.sustained_quota_throttle(150, 151, 0, 0)

# A freshly observed cgroup CPU quota bottleneck must be addressed during the
# ordinary 45-second cooldown, without simultaneously moving RAM ceilings.
throttle_work = {k: v.copy() for k, v in usage.items()}
throttle_work['hermes']['throttled'] = True
throttled, _ = decide(work=throttle_work,
                      old={'lastUpdate': 490, 'services': {
                          k: {'up': 0, 'idle': 2 if k != 'hermes' else 0}
                          for k in services}}, now=500)
assert throttled['hermes']['cpu'] > base['hermes']['cpu']
assert all(throttled[k]['mem'] == base[k]['mem'] for k in services)

# Missing cgroup memory.current disables memory donation, not CPU borrowing.
unknown_charge = {k: {'cpu_pct': v['cpu_pct'], 'mem': v['mem']}
                  for k, v in usage.items()}
missing_memory, _ = decide(work=unknown_charge)
assert missing_memory['hermes']['cpu'] > base['hermes']['cpu']
assert all(missing_memory[k]['mem'] == base[k]['mem'] for k in services)

# Priority-aware floors preserve background borrowing while avoiding the old
# 55% minimum for critical interactive services.
assert module.cpu_donor_floor('qmd-indexer', 300) == 100
assert module.cpu_donor_floor('hermes', 600) == 400
assert module.memory_donor_floor('qmd-indexer', 2048, 1024, 1200) >= 1504
assert module.memory_donor_floor('qmd-indexer', 2048, 1024, None) == 2048

# A user-owned override is allowed to coexist with burst borrowing only when
# the complete effective Compose model differs in Hermes image/pull policy alone.
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    for file in ('compose.yaml', 'compose.latticevale.yaml', 'compose.override.yaml'):
        (root / file).write_text('services: {}\n')
    canonical = {'name': 'hermesstack', 'services': {
        'hermes': {'image': 'original:version', 'cpus': 0.5, 'mem_limit': '800m'},
        'ollama': {'image': 'ollama:version', 'cpus': 1.5, 'mem_limit': '2g'}}}
    customized = json.loads(json.dumps(canonical))
    customized['services']['hermes']['image'] = 'custom:version'
    customized['services']['hermes']['pull_policy'] = 'never'
    def fake_compose(args, cwd, timeout=12):
        assert args[:2] == ['docker', 'compose']
        assert args[-3:] == ['config', '--format', 'json']
        return json.dumps(customized if 'compose.override.yaml' in args else canonical)
    with patch.object(module, 'run', fake_compose):
        assert module.image_only_compose_override(root)
        customized['services']['hermes']['cpus'] = 0.7
        assert not module.image_only_compose_override(root)
        customized['services']['hermes']['cpus'] = 0.5
        customized['services']['ollama']['mem_limit'] = '3g'
        assert not module.image_only_compose_override(root)
        customized['services']['ollama']['mem_limit'] = '2g'
        customized['services']['hermes']['environment'] = ['UNVERIFIED=1']
        assert not module.image_only_compose_override(root)

# CPU baselines follow enabled services, WSL vCPU count, CPU inference vs.
# accelerated Ollama, and DirectML host reservation. These are portable
# constraints rather than a special case for the reporter's 4-core system.
for cores in (1, 2, 4, 8, 16, 32, 64):
    for accelerated in ('cpu', 'vulkan', 'nvidia', 'amd'):
        for directml_mode in (False, True):
            quota = cpu_quota_plan(
                cores, matrix_gateways=1, kanban_concurrency=3,
                accel=accelerated, directml_selected=directml_mode)
            envelope = cpu_envelope_plan(cores, directml_mode)
            assert sum(quota.values()) <= envelope['dockerEnvelopeMilli']
            assert max(quota.values()) < cores * 1000
            assert all(q >= 50 and q % 50 == 0 for q in quota.values())
            assert quota['hermes'] >= quota['qmd-indexer']
            if cores >= 2:
                assert quota['hermes'] > quota['qmd-indexer']
            if accelerated in ('cpu', 'vulkan'):
                assert quota['ollama'] >= quota['qmd-indexer']
            no_local_ollama = cpu_quota_plan(
                cores, 1, 3, accelerated, ollama=False,
                directml_selected=directml_mode)
            assert 'ollama' not in no_local_ollama
            assert sum(no_local_ollama.values()) <= envelope['dockerEnvelopeMilli']
# Performance-oriented reference case, without coding a hardware-specific
# allocation path: reserve 10% of four vCPUs for WSL/system scheduling.
reference = cpu_quota_plan(4, 1, 3, 'cpu')
assert reference['ollama'] >= 1200
assert reference['hermes'] >= 750
assert sum(reference.values()) <= 3600

# Bootstrap must call the same read-only resolved-Compose override check as
# the runtime controller when deciding whether to install a systemd timer.
boot_source = (ROOT / 'linux/bootstrap.sh').read_text()
assert '--check-override --stack "$stack_dir"' in boot_source
assert 'runuser -u "$linux_user" -- /usr/bin/python3' in boot_source
assert 'OnUnitInactiveSec=25s' in boot_source
assert 'OnBootSec=1min' in boot_source

# Portability sweep: derive everything from exposed WSL CPUs/RAM, selected
# services and backend, not machine-specific CPU/RAM tiers. Infeasible tiny
# configurations must reject impossible service floors without overcommitting.
qualified = 0
for ncpu in (1, 2, 4, 8, 16, 32, 64):
    for ram in (2048, 4096, 8192, 12288, 16384, 32768, 65536, 131072):
        for dml in (False, True):
            mem = host_memory_budget(ram, 'cpu', True, dml)
            envelope = cpu_envelope_plan(ncpu, dml)['dockerEnvelopeMilli']
            try:
                quotas = cpu_quota_plan(ncpu, 1, 3, 'cpu',
                    matrix=True, searxng=True, qmd=True, ollama=True, honcho=True,
                    directml_selected=dml)
                caps = service_memory_plan(mem['containerBudgetMiB'],
                    matrix=True, searxng=True, qmd=True, ollama=True, honcho=True,
                    hermes_floor=1024, ollama_floor=2048)
                floors = resource_burst_metadata(mem['containerBudgetMiB'],
                    matrix=True, searxng=True, qmd=True, ollama=True, honcho=True,
                    hermes_floor=1024, ollama_floor=2048)
            except ValueError:
                continue  # Explicit unsupported topology; never invent RAM.
            exp = {name: {'cpu': quotas[name], 'mem': caps[name],
                          'floor': floors[name]['memoryFloorMiB']}
                   for name in quotas}
            cur = {name: {'cpu': item['cpu'], 'mem': item['mem']}
                   for name, item in exp.items()}
            work = {name: {
                'cpu_pct': item['cpu'] * (0.09 if name == 'hermes' else 0.005),
                'mem': int(item['mem'] * (0.89 if name == 'hermes' else 0.10)),
                'charged_mem': int(item['mem'] * (0.91 if name == 'hermes' else 0.20))}
                for name, item in exp.items()}
            rec = {'lastUpdate': 0, 'services': {name: {
                'up': 1 if name == 'hermes' else 0,
                'idle': 2 if name != 'hermes' else 0}
                for name in exp}}
            goal, _ = module.plan(exp, cur, work, rec,
                available_mib=max(1024, mem['reserveMiB'] + 512),
                memory_psi=.01, cpu_psi=.02, io_psi=0.,
                cpus=ncpu, cpu_envelope=envelope,
                directml_selected=dml, directml_active=True,
                budget=mem['containerBudgetMiB'], now=500)
            assert sum(x['cpu'] for x in goal.values()) <= envelope
            assert sum(x['mem'] for x in goal.values()) <= mem['containerBudgetMiB']
            assert all(goal[k]['mem'] >= exp[k]['floor'] and goal[k]['cpu'] >= 50
                       for k in goal)
            qualified += 1
assert qualified >= 55

# Test actual transactional Docker update & rollback with a stateful engine.
from copy import deepcopy

def transaction_fixture(*, fail_at=None, timeout_after_apply=False, swap_mode='finite'):
    before = {k: {**v, 'id': 'id-'+k, 'memory_current_mib': int(usage[k]['charged_mem']),
                  'swap': (v['mem'] * module.MIB * 2 if swap_mode == 'finite' else
                           v['mem'] * module.MIB if swap_mode == 'none' else
                           -1 if swap_mode == 'unlimited' else 0)} for k,v in base.items()}
    live = deepcopy(before)
    updates = []
    def fake_run(args, cwd, timeout=12):
        assert args[:2] == ['docker','update']
        name = next(k for k,v in live.items() if v['id'] == args[-1])
        updates.append(args)
        fail = len(updates) == fail_at
        if fail and not timeout_after_apply:
            raise RuntimeError('simulated Docker failure')
        if args[2] == '--memory':
            memory = int(args[3][:-1]); swap = int(args[5][:-1]) if '--memory-swap' in args else live[name]['swap']
            assert swap <= 0 or swap >= memory * module.MIB
            if swap > 0:
                assert swap - memory * module.MIB == before[name]['swap'] - before[name]['mem'] * module.MIB
            live[name].update(mem=memory, swap=swap)
        else:
            live[name]['cpu'] = round(float(args[3])*1000)
        if fail:
            raise __import__('subprocess').TimeoutExpired(args,timeout)
        return 'ok'
    with patch.object(module,'run',fake_run), patch.object(module,'inspect_containers',side_effect=lambda *a: deepcopy(live)):
        if fail_at:
            try:
                module.perform(Path('/not-used'),services,before,goal)
            except RuntimeError as exc:
                assert 'rollback attempted' in str(exc)
            else:
                raise AssertionError('must propagate transaction failure')
            # Receiver rollback can intentionally fail closed if charge is too
            # high; in this fixture all original caps have sufficient headroom.
            assert module._same_limits(live,before), (live,before)
        else:
            assert module.perform(Path('/not-used'),services,before,goal)
            assert module._same_limits(live,{k:{**before[k],**v} for k,v in module._transaction_target(before,goal).items()})
    assert updates and all(cmd[:2] == ['docker','update'] for cmd in updates)
    return updates

for swap_mode in ('finite','none','unlimited','unset'):
    transaction_fixture(swap_mode=swap_mode)
transaction_fixture(fail_at=2)
transaction_fixture(fail_at=2,timeout_after_apply=True)

# Deterministic property sweeps: arbitrary pressures, uneven memory usage,
# changing DirectML states, and differing live limits cannot manufacture CPU/RAM.
rng = random.Random(1466)
for i in range(600):
    work = {}
    for k, cap in services.items():
        displayed = rng.randint(0, cap['mem'])
        work[k] = {'mem': displayed,
                   'charged_mem': min(cap['mem'], displayed + rng.randint(0, 64)),
                   'cpu_pct': rng.uniform(0, cap['cpu'] / 10)}
    trial, _ = decide(work=work, avail=rng.randint(256, 10000),
                      mpsi=rng.uniform(0, 4), cpsi=rng.uniform(0, 40),
                      iopsi=rng.uniform(0, 20),
                      directml=(i%2 == 0), active=(i%4 != 0))
    assert sum(v['mem'] for v in trial.values()) <= 5120
    assert sum(v['cpu'] for v in trial.values()) <= 4200 + (min(2000//3, 800) if i%4 == 0 else 0)
    assert all(trial[k]['mem'] >= services[k]['floor'] and trial[k]['cpu'] >= 50 for k in services)

cfg = (STACK / 'configure-stack.sh').read_text()
boot = (ROOT / 'linux/bootstrap.sh').read_text()
uninst = (ROOT / 'Uninstall-LatticeVale.ps1').read_text()
audit = (STACK / 'state-audit.py').read_text()
assert 'resource-burst-controller.py --verify' in cfg
assert 'resource_policy["FLOOR_${resource_state_key}_MIB"]' in cfg
assert 'resource_policy["SHARES_${resource_state_key}"]' in cfg
assert 'mem_reservation: "%sm"' in cfg and 'cpu_shares: %s' in cfg
ps1 = (ROOT / 'Install-LatticeVale.ps1').read_text()
assert "'stack\\resource-burst-controller.py'" in ps1
assert "'runtime-policy.py','resource-burst-controller.py','diagnostics.py'" in ps1
assert 'latticevale-resource-burst.timer' in boot
assert 'resource-burst-controller.py" "$stack_dir/resource-burst-controller.py"' in boot
assert 'latticevale-resource-burst.timer' in uninst
assert 'burst_valid = (burst_rc == 0)' in audit
print('v14.6.6 bounded-burst resource controller / orchestration fixtures: PASS')


# V14.6.7: effective Compose/live HostConfig drift after a running-container repair.
assert module._compose_memory_bytes('1124073472') == 1124073472
assert module._compose_memory_bytes('1072MiB') == 1124073472
assert module._compose_cpu_nanos('0.15') == 150000000
for invalid in ('-1', '0', 'invalid', '1.1b'):
    try:
        module._compose_memory_bytes(invalid)
    except RuntimeError:
        pass
    else:
        raise AssertionError(('invalid memory accepted', invalid))


def fixture(running=True, owner='hermesstack', *, dynamic=False, pending=False, initial=1073741824,
            expected=1124073472, second_old=1_200_000_000, second_expected=1_200_000_000,
            break_after=None, low_headroom=False, old_cpu=150000000, target_cpu=150000000, charge_mib=900):
    with tempfile.TemporaryDirectory(prefix='lv-resource-wsl-') as temp:
        root = Path(temp)
        desired = {'hermes': {'name': 'hermes-agent', 'memory': expected, 'cpu': target_cpu},
                   'qmd': {'name': 'hermes-qmd', 'memory': second_expected, 'cpu': 250000000}}
        live = {'hermes': {'id': 'container-id-hermes', 'memory': initial, 'cpu': old_cpu, 'swap': 2_500_000_000},
                'qmd': {'id': 'container-id-qmd', 'memory': second_old, 'cpu': 250000000, 'swap': 3_000_000_000}}
        updates = []
        failures = [0]
        def fake_run(args, cwd, timeout=12):
            assert cwd == root
            if args[:3] == ['docker', 'compose', 'config']:
                return json.dumps({'services': {k: {'mem_limit': e['memory'], 'cpus': e['cpu'] / 1e9} for k,e in desired.items()}})
            if args[:2] == ['docker', 'inspect']:
                return json.dumps([{
                    'Name': '/' + e['name'], 'Id': live[k]['id'],
                    'State': {'Running': running, 'Pid': 400},
                    'Config': {'Labels': {'com.docker.compose.project': owner,
                                          'com.docker.compose.service': k}},
                    'HostConfig': {'Memory': live[k]['memory'], 'NanoCpus': live[k]['cpu'],
                                   'MemorySwap': live[k]['swap']}}
                    for k,e in desired.items()])
            if args[:2] == ['docker', 'update']:
                name = args[-1]
                key = next(k for k,e in desired.items() if e['name'] == name)
                metric = 'memory' if args[2] == '--memory' else 'cpu'
                if break_after is not None and len(updates) == break_after and failures[0] == 0:
                    failures[0] += 1
                    raise RuntimeError('injected docker update failure')
                old = live[key][metric]
                value = int(args[3][:-1]) if metric == 'memory' else int(round(float(args[3])*1e9))
                live[key][metric] = value
                updates.append((key, metric, old, value))
                return name
            raise AssertionError(args)
        canonical = {k: {'name': e['name']} for k,e in desired.items()}
        snapshot = {'policyFingerprint': 'demo', 'pending': {'hermes': {}} if pending else None}
        (root / 'data/latticevale').mkdir(parents=True, exist_ok=True)
        (root / 'data/latticevale/resource-burst-state.json').write_text(json.dumps(snapshot))
        with (patch.object(module, 'load_expected', return_value=(canonical, {'POLICY_FINGERPRINT':'demo'})),
              patch.object(module, 'run', side_effect=fake_run),
              patch.object(module, 'verify_snapshot', side_effect=(None if dynamic else RuntimeError('no lease'))),
              patch.object(module, 'cgroup_event_counters', return_value={'memory_current_mib': charge_mib if not low_headroom else 2000})):
            error = None
            try:
                module.reconcile_static_limits(root)
            except RuntimeError as exc:
                error = str(exc)
        return error, live, updates, desired

error, live, updates, desired = fixture()
assert error is None, error
assert updates == [('hermes', 'memory', 1073741824, 1124073472)]
assert live['hermes']['memory'] == desired['hermes']['memory']
assert fixture(initial=1124073472)[2] == []  # already converged, idempotent
assert fixture(dynamic=True)[2] == []  # controller lease wins
error,live,updates,_ = fixture(initial=1124073472, old_cpu=100000000, target_cpu=150000000)
assert error is None and updates == [('hermes', 'cpu', 100000000, 150000000)]
assert live['hermes']['cpu'] == 150000000
error,_,updates,_ = fixture(owner='unrelated-project')
assert 'unverified Docker ownership' in error and not updates
error,_,updates,_ = fixture(running=False)
assert 'not running' in error and not updates
error,_,updates,_ = fixture(pending=True)
assert 'incomplete burst-controller transaction' in error and not updates
error,_,updates,_ = fixture(initial=1400000000, expected=1073741824, low_headroom=True)
assert 'adequate measured cgroup headroom' in error and not updates
error,live,updates,_ = fixture(initial=1073741824, second_old=1200000000, second_expected=1400000000,
                               break_after=1)
assert 'injected docker update failure' in error
assert live['hermes']['memory'] == 1073741824  # rollback after second change failed
assert updates[-1][3] == 1073741824
# A rollback is itself a hard-limit reduction, not permission to risk an OOM.
error,live,updates,_ = fixture(initial=1073741824, second_old=1200000000, second_expected=1400000000,
                               break_after=1, charge_mib=1000)
assert 'insufficient rollback memory headroom' in error and 'rollback incomplete' in error
assert live['hermes']['memory'] == 1124073472  # leave the increased safe limit in place
assert len(updates) == 1
print('V14.6.7 DOCKER STATIC RESOURCE RECOVERY FIXTURES: PASS')


# V14.6.7: reproduce the 2026-11-08 12-container live audit.  Eleven
# identities and allocations agree with the saved lease, while the recreated
# SearXNG container is at the exact canonical Compose ceiling.  Two loaded
# services cannot safely tolerate a wholesale static memory reduction.
from copy import deepcopy
import time

# value tuple: canonical MiB, live MiB, canonical CPU m, live CPU m
observed = {
    'hermes': (1072, 1024, 850, 850),
    'honcho-api': (400, 416, 150, 150),
    'honcho-db': (208, 192, 150, 150),
    'honcho-deriver': (272, 272, 150, 150),
    'honcho-redis': (80, 80, 100, 100),
    'ollama': (5728, 5808, 1350, 1350),
    'qmd': (1040, 1024, 150, 150),
    'qmd-indexer': (1040, 1024, 150, 100),
    'searxng': (208, 208, 150, 150),
    'searxng-valkey': (80, 80, 100, 100),
    'synapse': (208, 208, 150, 150),
    'synapse-db': (176, 176, 150, 150),
}
assert sum(v[1] for v in observed.values()) == 10512
assert sum(v[3] for v in observed.values()) == 3550


def snapshot_case(*, edits=None, active_override=False, pending=None, bad_fingerprint=False,
                  changing_identity=False, timer=False):
    with tempfile.TemporaryDirectory(prefix='lv-snapshot-rebind-') as tmp:
        root = Path(tmp)
        store = root / 'data/latticevale/resource-burst-state.json'
        store.parent.mkdir(parents=True)
        expected = {k: {'name': module.PAIRS[k], 'mem': x[0], 'cpu': x[2],
                        'floor': min(x[0], x[1])} for k, x in observed.items()}
        state = {'POLICY_FINGERPRINT': 'audited-fingerprint', 'BUDGET_MIB':'10512','CPUS':'4',
                 'CPU_DOCKER_ENVELOPE_MILLI':'3600', 'DIRECTML_SELECTED':'false',
                 'CPU_DIRECTML_RESERVE_MILLI':'0', 'CPUS':'4'}
        live = {k: {'id': f'current-{k}', 'mem': x[1], 'cpu': x[3],
                    'memory_current_mib': 5696 if k=='ollama' else 358 if k=='honcho-api' else 50}
                for k,x in observed.items()}
        saved = deepcopy(live)
        saved['searxng']['id'] = 'previous-searxng'
        saved['searxng']['up'] = 2
        saved['searxng']['idle'] = 1
        saved['ollama']['up'] = 3
        saved['ollama']['idle'] = 0
        snapshot = {'policyFingerprint': 'WRONG' if bad_fingerprint else 'audited-fingerprint',
                    'services': saved, 'pending': pending,
                    'lastUpdate':time.time(), 'lastSample':time.time(),
                    'directmlCpuTelemetry':{'busy':True,'idle':0}}
        if edits:
            edits(live, saved, expected, snapshot, state)
        store.write_text(json.dumps(snapshot))
        before = store.read_bytes()
        updates = []
        inspects = [0]
        def fake_run(args, cwd, timeout=12):
            assert cwd == root
            if args[:3] == ['docker','compose','config']:
                return json.dumps({'services': {k: {
                    'mem_limit':str(e['mem'] * module.MIB), 'cpus':e['cpu']/1000}
                    for k,e in expected.items()}})
            if args[:2] == ['docker','inspect']:
                inspects[0] += 1
                if changing_identity and inspects[0] >= 4:
                    live['searxng']['id'] = 'changed-midflight'
                return json.dumps([{
                    'Name':'/'+expected[k]['name'], 'Id':v['id'],
                    'State':{'Running':True,'Pid':901},
                    'Config':{'Labels':{'com.docker.compose.project':
                                         'badproject' if active_override and k=='searxng' else 'hermesstack',
                                         'com.docker.compose.service': k}},
                    'HostConfig':{'Memory':v['mem']*module.MIB,
                                  'NanoCpus':v['cpu']*10**6,
                                  'MemorySwap':max(1, 2*v['mem']*module.MIB)}
                } for k,v in live.items()])
            if args[:2] == ['docker','update']:
                updates.append(args)
                raise AssertionError('Resource limits MUST NOT change during this test')
            raise AssertionError(args)
        err = None
        simulated_usage = {k:{'mem':100, 'cpu_pct':1.0, 'charged_mem':50} for k in expected}
        with (patch.object(module,'load_expected',return_value=(expected,state)),
              patch.object(module,'run',side_effect=fake_run),
              patch.object(module,'cgroup_event_counters',return_value={'memory_current_mib':5696}),
              patch.object(module,'read_usage',return_value=simulated_usage),
              patch.object(module,'pressure',return_value=0.01),
              patch.object(module,'host_available_mib',return_value=4096),
              patch.object(module,'host_cpu_load1',return_value=0.1)):
            try:
                assert not module.verify_snapshot(root), 'prior snapshot must not validate'
            except RuntimeError:
                pass
            try:
                result=(module.run_once(root,restore=False) if timer else
                        module.reconcile_static_limits(root))
                assert result==0
            except Exception as exc:
                err=str(exc)
            new = json.loads(store.read_text())
            success = err is None
            if success:
                assert module.verify_snapshot(root)
                assert module.reconcile_static_limits(root)==0
            changed = store.read_bytes()!=before
        return success,err,updates,before,new,changed,live,snapshot,inspects[0]

ok,err,updates,before,after,changed,live,prior,count=snapshot_case()
assert ok,err
assert changed and not updates
assert after['services']['searxng']['id']=='current-searxng'
assert after['services']['searxng']['up']==after['services']['searxng']['idle']==0
assert after['services']['ollama']==prior['services']['ollama']
assert after['pending'] is None and after['lastUpdate']==prior['lastUpdate']
assert len(after['services']) == 12
assert count >= 3
# The recurring controller also automatically rebinds under its own lock.
ok,err,updates,before,after,changed,live,prior,count=snapshot_case(timer=True)
assert ok and changed and not updates, err
assert after['services']['searxng']['id']=='current-searxng'
assert after['pending'] is None

# Unchanged container drift cannot be relabeled as an innocent replacement.
# Replacement must be at canonical limit, within budget, and have true ownership.
negative_cases = [
    ('unchanged drift', lambda l,s,e,r,t: l['ollama'].__setitem__('mem',5728),
     'unexplained resource drift'),
    ('noncanonical replacement',lambda l,s,e,r,t:l['searxng'].__setitem__('mem',224),
     'not at verified canonical limits'),
    ('excess aggregate RAM',lambda l,s,e,r,t:
     (l['hermes'].__setitem__('mem',1096),s['hermes'].__setitem__('mem',1096)),
     'memory envelope'),
    ('excess CPU envelope',lambda l,s,e,r,t:
     (l['hermes'].__setitem__('cpu',1000),s['hermes'].__setitem__('cpu',1000)),
     'CPU envelope'),
    ('saved fingerprint stale',lambda l,s,e,r,t:r.__setitem__('policyFingerprint','stale'),
     'adequate measured cgroup headroom'),
    ('malformed snapshot record',lambda l,s,e,r,t:s['ollama'].__setitem__('mem','invalid'),
     'malformed live or saved'),
]
for label,edit,expected_err in negative_cases:
    ok,err,updates,before,after,changed,*_=snapshot_case(edits=edit)
    assert not ok and expected_err in (err or ''), (label,err)
    assert not changed and not updates, (label,changed,updates)

ok,err,updates,before,after,changed,*_=snapshot_case(active_override=True)
assert not ok and 'ownership' in err and not changed and not updates
ok,err,updates,before,after,changed,*_=snapshot_case(pending={'ollama':{'mem':5728}})
assert not ok and 'pending' in err and not changed and not updates
ok,err,updates,before,after,changed,*_=snapshot_case(changing_identity=True)
assert not ok and 'concurrent Docker identity/resource change' in err and not changed and not updates, (ok,err,changed,updates)

# Explicit restores are also protected against shrinking a loaded Ollama model.
try:
    module.assert_safe_memory_reductions(
        {'ollama':{'mem':5808,'memory_current_mib':5696}},
        {'ollama':{'mem':5728}})
except RuntimeError as exc:
    assert 'cgroup headroom' in str(exc)
else:
    raise AssertionError('unsafe Ollama reduction was accepted')
module.assert_safe_memory_reductions(
    {'qmd':{'mem':1024,'memory_current_mib':150}},
    {'qmd':{'mem':992}})
try:
    module.assert_safe_memory_reductions(
        {'ollama':{'mem':5808}}, {'ollama':{'mem':5728}})
except RuntimeError:
    pass
else:
    raise AssertionError('missing cgroup charge incorrectly allowed reduction')

assert '--prepare-repair --stack "$stack_dir"' in (ROOT/'linux/bootstrap.sh').read_text()
print('V14.6.7 VERIFIED REPLACEMENT / 12-SERVICE SNAPSHOT REBIND FIXTURES: PASS')

# A zero-length pending journal is not equivalent to a completed transaction.
ok,err,updates,before,after,changed,*_=snapshot_case(pending={})
assert not ok and 'pending' in err and not changed and not updates

# A failed atomic persistence cannot mutate the original snapshot or Docker.
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    original = {'policyFingerprint':'x', 'services':{'hermes':{'id':'old','mem':1000,'cpu':100}},
                'pending':None, 'lastSample':time.time()}
    target = root/'data/latticevale/resource-burst-state.json'
    target.parent.mkdir(parents=True)
    target.write_text(json.dumps(original))
    expected = {'hermes':{'name':'hermes-agent','mem':1000,'cpu':100,'floor':800}}
    live = {'hermes':{'id':'new','mem':1000,'cpu':100}}
    state = {'POLICY_FINGERPRINT':'x','BUDGET_MIB':'1500',
             'CPU_DOCKER_ENVELOPE_MILLI':'150','DIRECTML_SELECTED':'false'}
    before = target.read_bytes()
    with (patch.object(module,'_static_compose_limits',return_value={'hermes':
               {'name':'hermes-agent','memory':1000*module.MIB,'cpu':100000000}}),
          patch.object(module,'inspect_containers',return_value=live),
          patch.object(module,'write_json',side_effect=PermissionError('injected disk write failure'))):
        try:module.reconcile_verified_replacements(root, expected, state, live)
        except PermissionError as exc:assert 'injected' in str(exc)
        else:raise AssertionError('atomic persistence failure ignored')
    assert target.read_bytes()==before

# Verification-only repair preparations must preserve a healthy lease.
with (patch.object(module,'verify_snapshot',return_value=True) as verify,
      patch.object(module,'run_once',side_effect=AssertionError('restore called on healthy lease'))):
    with patch.object(sys,'argv',['resource-burst-controller.py','--prepare-repair']):
        assert module.main()==0
    assert verify.called

print('V14.6.7 SNAPSHOT SAFETY / ATOMIC WRITE / REPAIR IDEMPOTENCE: PASS')

# Upgrade staging must not pass --prepare-repair to the *old* installed
# controller, which does not support that flag. It must use read-only --verify
# before the source copy and defer uncertain state to the new implementation.
_boot = (ROOT / 'linux/bootstrap.sh').read_text()
assert "--help 2>/dev/null | grep -q -- '--prepare-repair'" in _boot
assert 'resource-burst-controller.py" --verify --stack "$stack_dir"' in _boot
assert _boot.index('--prepare-repair --stack "$stack_dir"') < _boot.index('"$bundle_root/stack/resource-burst-controller.py" "$stack_dir/resource-burst-controller.py"')
print('V14.6.7 PRE-STAGING OLD-CONTROLLER COMPATIBILITY: PASS')


# Nov 13, 2026 12-service replacement-budget regression (added to the
# existing fixture, retaining the established 151-test shard contract).
#!/usr/bin/env python3
"""Regression: Nov 13, 2026 12-service, 3-replacement, +16-MiB budget drift.

Pure mocks: never interact with a running Docker engine or modify user state.
"""
import copy
import importlib.util
import json
from pathlib import Path
import sys
import tempfile
from unittest.mock import patch

STACK = Path(__file__).resolve().parents[1] / 'stack'
sys.path.insert(0, str(STACK))
spec = importlib.util.spec_from_file_location('budget_recovery', STACK / 'resource-burst-controller.py')
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)
MIB = mod.MIB

# (canonical memory, saved memory, live memory, cpu m, floor, charged memory)
OBSERVED = {
    'hermes': (1072, 1072, 1072, 850, 1024, 682),
    'synapse': (208, 208, 208, 150, 192, 204),
    'synapse-db': (176, 176, 176, 150, 160, 126),
    'searxng': (208, 208, 208, 150, 192, 205),
    'searxng-valkey': (80, 80, 80, 100, 64, 35),
    'qmd': (1040, 1024, 1024, 150, 1024, 171),
    'qmd-indexer': (1040, 1040, 1040, 150, 1024, 14),
    'ollama': (5728, 5760, 5760, 1350, 5632, 5648),
    'honcho-api': (400, 400, 400, 150, 384, 352),
    'honcho-db': (208, 192, 208, 150, 192, 114),
    'honcho-redis': (80, 80, 80, 100, 64, 73),
    'honcho-deriver': (272, 272, 272, 150, 256, 272),
}
assert sum(v[0] for v in OBSERVED.values()) == 10512
assert sum(v[1] for v in OBSERVED.values()) == 10512
assert sum(v[2] for v in OBSERVED.values()) == 10528
assert sum(v[3] for v in OBSERVED.values()) == 3600


def simulate(*, missing_charge=False, corrupt_owner=False, extra_drift=False,
             fail_update=False, crash_mid_update=False, fake_changed_id=False):
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        store = root / 'data/latticevale/resource-burst-state.json'
        store.parent.mkdir(parents=True)
        expect = {k: {'name': mod.PAIRS[k], 'mem': v[0], 'cpu': v[3], 'floor': v[4]}
                  for k,v in OBSERVED.items()}
        state = {'POLICY_FINGERPRINT':'audit-2026-11-13', 'BUDGET_MIB':'10512','CPUS':'4',
                 'CPU_DOCKER_ENVELOPE_MILLI':'3600', 'DIRECTML_SELECTED':'false'}
        current = {k:{'id':'current-'+k, 'mem':v[2], 'cpu':v[3], 'swap':0, 'memory_current_mib':v[5]}
                   for k,v in OBSERVED.items()}
        saved = {k:{**v,'id': ('prior-'+k if k in ('synapse-db','searxng','honcho-db') else v['id']),
                    'up':2, 'idle':1} for k,v in current.items()}
        for k,v in OBSERVED.items():
            saved[k]['mem'] = v[1]
        if missing_charge:
            current['hermes'].pop('memory_current_mib')
            current['qmd-indexer'].pop('memory_current_mib')
        if extra_drift:
            current['ollama']['mem'] += 16
        if fake_changed_id:
            saved['qmd']['id'] = 'old-qmd'
        initial = {'policyFingerprint':state['POLICY_FINGERPRINT'], 'services':saved,
                   'pending':None, 'lastSample':32, 'lastUpdate':34}
        store.write_text(json.dumps(initial))
        updates=[]
        failures=[0]
        def inspect(_root, _expected):
            assert _root == root
            assert set(_expected) == set(current)
            if corrupt_owner:
                raise RuntimeError('unverified Docker ownership')
            return copy.deepcopy(current)
        def fake_update(_root, container, metric, size):
            assert _root==root
            assert metric=='memory'
            k=next(x for x in expect if current[x]['id']==container)
            size//=MIB
            old=current[k]['mem']
            updates.append((k,old,size))
            current[k]['mem']=size
            if fail_update and failures[0] == 0:
                failures[0] += 1
                raise RuntimeError('injected Docker update failure')
            if crash_mid_update:
                raise SystemExit('simulated process interruption after Docker update')
        def compose(_root, _expected):
            return {k: {'name':v['name'],'memory':v['mem']*MIB,'cpu':v['cpu']*1000000}
                    for k,v in expect.items()}
        err=None
        with (patch.object(mod,'load_expected',return_value=(expect,state)),
              patch.object(mod,'inspect_containers',side_effect=inspect),
              patch.object(mod,'_static_compose_limits',side_effect=compose),
              patch.object(mod,'_static_update_limit',side_effect=fake_update)):
            try:
                mod.reconcile_static_limits(root)
            except (RuntimeError, SystemExit) as ex:
                err=str(ex)
            if crash_mid_update and not missing_charge:
                assert err and 'simulated process' in err
                assert json.loads(store.read_text())['pending'] is not None
                # A normal next installer run must recover the pending journal.
                with patch.object(mod,'_static_update_limit',side_effect=lambda *a: None):
                    assert mod.reconcile_static_limits(root)==0
                err=None
            if err is None:
                assert mod.verify_snapshot(root)
                assert mod.reconcile_static_limits(root)==0
        return err, updates, copy.deepcopy(current), json.loads(store.read_text()), initial

err,updates,live,final,old=simulate()
assert err is None,err
assert updates==[('hermes',1072,1056)],updates
assert live['hermes']['mem']==1056
assert live['ollama']['mem']==5760  # Never lower a loaded model
assert live['honcho-db']['mem']==208
assert sum(x['mem'] for x in live.values())==10512
assert final['pending'] is None and final.get('rebindBudgetRecovery') is None
assert final['services']['honcho-db']['id']=='current-honcho-db'
assert final['services']['searxng']['id']=='current-searxng'
assert final['services']['synapse-db']['id']=='current-synapse-db'
assert final['services']['hermes']['mem']==1056
assert final['services']['ollama']['up']==old['services']['ollama']['up']
print('BUDGET REPAIR: exact +16MiB observed scenario PASS')

err,updates,live,final,old=simulate(missing_charge=True)
assert err and 'memory envelope' in err and not updates
assert final==old,err
print('BUDGET REPAIR: unavailable cgroup charge safely blocks donor PASS')

err,updates,live,final,old=simulate(corrupt_owner=True)
assert err and 'ownership' in err and not updates and final==old
print('BUDGET REPAIR: ownership gate PASS')

err,updates,live,final,old=simulate(extra_drift=True)
assert err and 'unchanged container has unexplained resource drift' in err and not updates and final==old
print('BUDGET REPAIR: independent drift gate PASS')

err,updates,live,final,old=simulate(fail_update=True)
assert err and 'injected Docker' in err and final['pending'] is None
assert live['hermes']['mem']==1072  # failed update simulated before succeeding, then rollback
print('BUDGET REPAIR: update failure rollback PASS')

err,updates,live,final,old=simulate(crash_mid_update=True)
assert err is None and live['hermes']['mem']==1056
assert final['pending'] is None and final.get('rebindBudgetRecovery') is None
print('BUDGET REPAIR: durable journal / interruption recovery PASS')
print('V14.6.7 REPLACEMENT MEMORY ENVELOPE RECOVERY FIXTURES: PASS')

# Nov 16 live WSL audit: +32 MiB and two newly canonical QMD containers.
# Previously the plan excluded EVERY replacement from donation even when it
# could safely return only its own restored 16-MiB allocation. That stranded
# two genuinely safe 16-MiB donors and made the installer leave the relay down.
AUDIT_32 = {
    'hermes': (1072,1072,1072,960,1024),
    'honcho-api': (400,432,432,386,384),
    'honcho-db': (208,192,192,97,192),
    'honcho-deriver': (272,288,288,255,256),
    'honcho-redis': (80,80,80,57,64),
    'ollama': (5728,5728,5728,4975,5632),
    'qmd': (1040,1024,1040,161,1024),
    'qmd-indexer': (1040,1024,1040,4,1024),
    'searxng': (208,208,208,142,192),
    'searxng-valkey': (80,80,80,28,64),
    'synapse': (208,208,208,191,192),
    'synapse-db': (176,176,176,110,160),
}
assert sum(v[1] for v in AUDIT_32.values()) == 10512
assert sum(v[2] for v in AUDIT_32.values()) == 10544


def recover_audit_32(*, unavailable_indexer=False, fail_second=False, interrupted=False):
    with tempfile.TemporaryDirectory(prefix='lv-nov16-recurrence-') as tmp:
        root = Path(tmp)
        store = root/'data/latticevale/resource-burst-state.json'
        store.parent.mkdir(parents=True)
        expected = {k:{'name':mod.PAIRS[k], 'mem':v[0], 'cpu':150, 'floor':v[4]}
                    for k,v in AUDIT_32.items()}
        state = {'POLICY_FINGERPRINT':'nov16-2026', 'BUDGET_MIB':'10512','CPUS':'4',
                 'CPU_DOCKER_ENVELOPE_MILLI':'3600', 'DIRECTML_SELECTED':'false'}
        live = {k:{'id':'new-'+k, 'mem':v[2], 'cpu':150, 'swap':0,
                   'memory_current_mib':v[3]} for k,v in AUDIT_32.items()}
        original = {k:{**live[k], 'mem':v[1],
                       'id':('old-'+k if k in ('hermes','qmd','qmd-indexer','searxng') else 'new-'+k),
                       'up':3, 'idle':2} for k,v in AUDIT_32.items()}
        if unavailable_indexer:
            live['qmd-indexer'].pop('memory_current_mib')
        record = {'policyFingerprint':state['POLICY_FINGERPRINT'],
                  'services':copy.deepcopy(original), 'pending':None}
        store.write_text(json.dumps(record))
        updates=[]
        failures=[0]
        def inspect(_root,_expected):
            assert _root==root
            return copy.deepcopy(live)
        def desired(_root,_expected):
            return {k:{'name':v['name'],'memory':v['mem']*MIB,
                       'cpu':v['cpu']*1000000} for k,v in expected.items()}
        def update(_root,container,metric,value):
            assert metric=='memory'
            name=next(k for k in expected if live[k]['id']==container)
            updates.append((name,live[name]['mem'],value//MIB))
            live[name]['mem']=value//MIB
            if fail_second and name=='qmd-indexer' and failures[0] == 0:
                failures[0] += 1
                raise RuntimeError('injected update failure')
            if interrupted and name=='qmd':
                raise SystemExit('injected interruption')
        error=None
        with (patch.object(mod,'load_expected',return_value=(expected,state)),
              patch.object(mod,'inspect_containers',side_effect=inspect),
              patch.object(mod,'_static_compose_limits',side_effect=desired),
              patch.object(mod,'_static_update_limit',side_effect=update)):
            try:
                mod.reconcile_static_limits(root)
            except (RuntimeError,SystemExit) as exc:
                error=str(exc)
            if interrupted:
                assert 'interruption' in error
                assert json.loads(store.read_text())['pending'] is not None
                # After interruption a second run completes the durable journal.
                with patch.object(mod,'_static_update_limit',side_effect=lambda _r,c,m,v: live[next(k for k in expected if live[k]['id']==c)].update(mem=v//MIB)):
                    assert mod.reconcile_static_limits(root)==0
                error=None
            if error is None:
                assert mod.verify_snapshot(root)
        return error,updates,live,json.loads(store.read_text()),record

err,updates,live,final,original=recover_audit_32()
assert err is None,err
assert updates==[('qmd',1040,1024),('qmd-indexer',1040,1024)],updates
assert sum(item['mem'] for item in live.values())==10512
assert live['ollama']['mem']==5728
assert final['services']['qmd']['id']=='new-qmd'
assert final['services']['qmd-indexer']['id']=='new-qmd-indexer'
assert final['pending'] is None and final.get('rebindBudgetRecovery') is None
print('NOV16 +32MiB two-replaced-donor non-disruptive recovery: PASS')

err,updates,live,final,original=recover_audit_32(unavailable_indexer=True)
assert err and 'memory envelope' in err and not updates
assert final==original
print('NOV16 missing donor telemetry fails closed: PASS')

err,updates,live,final,original=recover_audit_32(fail_second=True)
assert err and 'injected update failure' in err
assert live['qmd']['mem']==1040 and live['qmd-indexer']['mem']==1040
assert final==original
print('NOV16 replacement-donor rollback restores old IDs/leases: PASS')

err,updates,live,final,original=recover_audit_32(interrupted=True)
assert err is None and live['qmd']['mem']==1024 and live['qmd-indexer']['mem']==1024
assert final['pending'] is None and final.get('rebindBudgetRecovery') is None
print('NOV16 replaced-donor interruption resume: PASS')

# Nov 16 post-memory-patch Option 1 reproduced a SECOND failure. The +32 MiB
# was recoverable, but a QMD Indexer replacement had also reinstated 50m of
# previously donated CPU. Ollama retained its verified 1400m burst (1350m
# canonical). The restored 50m made the live 3650m total exceed the 3600m
# envelope; the former controller rejected it before executing the RAM plan.
# Validate CPU-only, combined CPU+RAM, rollback, crash-resume and no-adoption.
AUDIT_CPU = {
    'hermes': (1072,1072,1024),
    'honcho-api': (400,432,384),
    'honcho-db': (208,192,192),
    'honcho-deriver': (272,288,256),
    'honcho-redis': (80,80,64),
    'ollama': (5728,5728,5632),
    'qmd': (1040,1024,1024),
    'qmd-indexer': (1040,1024,1024),
    'searxng': (208,208,192),
    'searxng-valkey': (80,80,64),
    'synapse': (208,208,192),
    'synapse-db': (176,176,160),
}
AUDIT_CPU_CANONICAL = {
    'hermes':850,'honcho-api':150,'honcho-db':150,'honcho-deriver':150,
    'honcho-redis':100,'ollama':1350,'qmd':150,'qmd-indexer':150,
    'searxng':150,'searxng-valkey':100,'synapse':150,'synapse-db':150,
}
assert sum(AUDIT_CPU_CANONICAL.values())==3600


def cpu_recurrence(*, memory_excess=True, fail_cpu=False, crash_cpu=False,
                   external_cpu_drift=False, corrupt_owner=False):
    with tempfile.TemporaryDirectory(prefix='lv-cpu-nov16-') as tmp:
        root=Path(tmp)
        store=root/'data/latticevale/resource-burst-state.json'
        store.parent.mkdir(parents=True)
        expect={k:{'name':module.PAIRS[k],'mem':v[0],
                   'cpu':AUDIT_CPU_CANONICAL[k], 'floor':v[2]}
                for k,v in AUDIT_CPU.items()}
        st={'POLICY_FINGERPRINT':'live-2026-11-16','BUDGET_MIB':'10512','CPUS':'4',
            'CPU_DOCKER_ENVELOPE_MILLI':'3600','DIRECTML_SELECTED':'false'}
        live={k:{'id':'current-'+k,'mem':v[1],
                 'cpu':AUDIT_CPU_CANONICAL[k], 'swap':0,
                 'memory_current_mib':4 if k=='qmd-indexer' else
                   161 if k=='qmd' else 4975 if k=='ollama' else 100}
              for k,v in AUDIT_CPU.items()}
        # Other unchanged managed services retain the already verified leases.
        live['ollama']['cpu']=1400
        live['qmd-indexer']['cpu']=150
        if memory_excess:
            live['qmd']['mem']=1040
            live['qmd-indexer']['mem']=1040
        else:
            # Two canonical replacements, but a different unchanged lease has
            # already returned the 32 MiB, leaving only a CPU overage.
            live['qmd']['mem']=1040
            live['qmd-indexer']['mem']=1040
            live['honcho-api']['mem']=400
        saved=deepcopy(live)
        saved['qmd']['id']='previous-qmd'
        saved['qmd-indexer']['id']='previous-qmd-indexer'
        saved['qmd-indexer']['cpu']=100
        if memory_excess:
            saved['qmd']['mem']=1024
            saved['qmd-indexer']['mem']=1024
        if external_cpu_drift:
            live['ollama']['cpu']+=50  # Unchanged ID; NOT an innocent replacement.
        if corrupt_owner:
            saved['qmd-indexer']['id']=''  # Not a legitimate previous identity.
        assert sum(x['cpu'] for x in saved.values())==3600
        assert sum(x['cpu'] for x in live.values())==3650+(50 if external_cpu_drift else 0)
        if memory_excess:
            assert sum(x['mem'] for x in live.values())==10544
        record={'policyFingerprint':st['POLICY_FINGERPRINT'],
                'services':deepcopy(saved), 'pending':None,'lastSample':35}
        store.write_text(json.dumps(record))
        current=deepcopy(live)
        changes=[]
        tripped=[False]
        def inspect(_root,_expect):
            assert _root==root
            if corrupt_owner:
                raise RuntimeError('unverified Docker ownership')
            return deepcopy(current)
        def compose(_root,_expect):
            return {k:{'name':v['name'], 'memory':v['mem']*module.MIB,
                       'cpu':v['cpu']*1000000} for k,v in expect.items()}
        def update(_root,container,metric,value):
            k=next(k for k in expect if current[k]['id']==container)
            m='mem' if metric=='memory' else 'cpu'
            val=value//(module.MIB if m=='mem' else 1000000)
            changes.append((k,m,current[k][m],val))
            current[k][m]=val
            if m=='cpu' and fail_cpu and not tripped[0]:
                tripped[0]=True
                raise RuntimeError('simulated CPU Docker update failure after apply')
            if m=='cpu' and crash_cpu and not tripped[0]:
                tripped[0]=True
                raise SystemExit('simulated interruption after CPU update')
        error=None
        with (patch.object(module,'load_expected',return_value=(expect,st)),
              patch.object(module,'inspect_containers',side_effect=inspect),
              patch.object(module,'_static_compose_limits',side_effect=compose),
              patch.object(module,'_static_update_limit',side_effect=update)):
            try:
                module.reconcile_static_limits(root)
            except (RuntimeError,SystemExit) as exc:
                error=str(exc)
            if crash_cpu and not external_cpu_drift:
                assert error and 'interruption' in error
                assert json.loads(store.read_text())['pending'] is not None
                assert module.reconcile_static_limits(root)==0
                error=None
            if error is None:
                assert module.verify_snapshot(root)
                assert module.reconcile_static_limits(root)==0
        return error,changes,current,json.loads(store.read_text()),record

err,ops,cur,final,original=cpu_recurrence()
assert err is None,err
assert ops==[('qmd','mem',1040,1024),('qmd-indexer','mem',1040,1024),
             ('qmd-indexer','cpu',150,100)],ops
assert sum(c['mem'] for c in cur.values())==10512
assert sum(c['cpu'] for c in cur.values())==3600
assert cur['ollama']['cpu']==1400 and cur['ollama']['mem']==5728
assert final['pending'] is None and final.get('rebindBudgetRecovery') is None
print('NOV16 COMBINED +32 MiB/+50m CPU replaced QMD recovery: PASS')

err,ops,cur,final,original=cpu_recurrence(memory_excess=False)
assert err is None and ops==[('qmd-indexer','cpu',150,100)],(err,ops)
print('NOV16 +50m CPU-only replacement recovery: PASS')

err,ops,cur,final,original=cpu_recurrence(fail_cpu=True)
assert err and 'simulated CPU Docker update failure' in err
assert cur['qmd']['mem']==1040 and cur['qmd-indexer']['mem']==1040
assert cur['qmd-indexer']['cpu']==150 and final==original
print('NOV16 CPU failure after apply rolls back both CPU and memory: PASS')

err,ops,cur,final,original=cpu_recurrence(crash_cpu=True)
assert err is None and cur['qmd-indexer']['cpu']==100
assert final['pending'] is None and final.get('rebindBudgetRecovery') is None
print('NOV16 interrupted combined CPU/RAM journal resumes: PASS')

err,ops,cur,final,original=cpu_recurrence(external_cpu_drift=True)
assert err and 'unexplained resource drift' in err and not ops and final==original
print('NOV16 independent unchanged-container CPU drift rejected: PASS')

err,ops,cur,final,original=cpu_recurrence(corrupt_owner=True)
assert err and 'ownership' in err and not ops and final==original
print('NOV16 unverified owner rejected: PASS')

# Preserve the previously permitted DirectML idle CPU loan, but only while
# its independently verified telemetry is fresh; never use a stale reserve.
now=time.time()
directml_state={'CPU_DOCKER_ENVELOPE_MILLI':'2800',
                'DIRECTML_SELECTED':'true','CPU_DIRECTML_RESERVE_MILLI':'900',
                'CPUS':'4'}
assert module._replacement_cpu_envelope(directml_state,
    {'lastSample':now,'directmlCpuTelemetry':{'busy':False}})==3100
assert module._replacement_cpu_envelope(directml_state,
    {'lastSample':now-180,'directmlCpuTelemetry':{'busy':False}})==2800
assert module._replacement_cpu_envelope(directml_state,
    {'lastSample':now,'directmlCpuTelemetry':{'busy':True}})==2800
print('VERIFIED DIRECTML IDLE CPU RESERVE COMPATIBILITY: PASS')

# v14.6.9 consolidation: CPU CFS quota pressure must not be suppressed by
# unrelated memory/IO PSI; actual OOM still blocks new lending.
load_usage = {k: dict(v) for k, v in usage.items()}
load_usage['hermes']['throttled'] = True
under_ram_psi, _ = decide(work=load_usage, mpsi=5, iopsi=15)
assert under_ram_psi['hermes']['cpu'] > base['hermes']['cpu']
assert sum(v['cpu'] for v in under_ram_psi.values()) <= 4200
assert sum(v['mem'] for v in under_ram_psi.values()) <= 5120
no_lending_after_oom, _ = decide(work=load_usage, mpsi=5, fresh=True)
assert no_lending_after_oom['hermes']['cpu'] == base['hermes']['cpu']
# Fresh memory.max is not an idle donor signal even when Docker stats is low.
limit_hit_usage = {k: dict(v) for k, v in usage.items()}
limit_hit_usage['qmd-indexer']['memory_limit_hit'] = True
limit_hit_goal, limit_hit_count = decide(work=limit_hit_usage)
assert limit_hit_count['qmd-indexer']['idle'] == 0
assert limit_hit_goal['qmd-indexer']['mem'] >= base['qmd-indexer']['mem']
print('v14.6.9 memory.max and PSI-independent bounded CPU borrowing: PASS')

# v14.6.9 follow-up: detected-core-scaled independent CPU ceilings.
# Container quota caps CPU time for the entire service, not per-thread affinity.
for visible in (1, 2, 4, 8, 16):
    for service, fraction in (('hermes', .45), ('ollama', .60),
                              ('honcho-api', .30), ('qmd-indexer', .30)):
        baseline = 50
        ceiling = module.cpu_service_ceiling(service, baseline, visible)
        assert ceiling % 50 == 0
        assert 50 <= ceiling <= visible * 900
        assert ceiling <= max(50, int(visible * 1000 * fraction // 50) * 50)
assert module.cpu_service_ceiling('hermes', 900, 2) == 900
assert module.cpu_service_ceiling('ollama', 1350, 4) == 2400
assert module.cpu_service_ceiling('hermes', 900, 4) == 1800

# Legacy v14 leases above the new cap converge before any fresh borrowing.
bounded_roles = {
    'hermes': {'cpu': 900, 'mem': 1800, 'floor': 1024},
    'ollama': {'cpu': 1350, 'mem': 6200, 'floor': 5632},
    'qmd': {'cpu': 150, 'mem': 1040, 'floor': 1024},
}
bounded_live = {
    'hermes': {'cpu': 900, 'mem': 1800},
    'ollama': {'cpu': 2550, 'mem': 6200},
    'qmd': {'cpu': 150, 'mem': 1040},
}
bounded_usage = {k: {'cpu_pct': 0.0, 'mem': 50, 'charged_mem': 50,
                     'throttled': False} for k in bounded_roles}
bounded_record = {'lastUpdate': 500, 'services': {
    k: {'up': 0, 'idle': 0} for k in bounded_roles}}
bounded_goal, _ = module.plan(
    bounded_roles, bounded_live, bounded_usage, bounded_record,
    available_mib=4096, memory_psi=0.1, cpu_psi=0.1,
    cpu_load1=0.3, io_psi=0.1, cpus=4, cpu_envelope=3600,
    budget=10512, now=510)
assert bounded_goal['hermes']['cpu'] == 900
assert bounded_goal['ollama']['cpu'] == 2400
assert bounded_goal['qmd']['cpu'] == 150
assert all(bounded_goal[k]['cpu'] >= bounded_roles[k]['cpu'] for k in bounded_roles)
assert all(bounded_goal[k]['mem'] == bounded_live[k]['mem'] for k in bounded_roles)
print('v14.6.9 detected-core CPU service ceiling + legacy lease convergence: PASS')

# v14.7.0 regression: restore the original v14.6.6 demand-dependent
# memory-burst cap while RETAINING newer cgroup / pressure / ownership guards.
# v14.6.9 imposed Hermes 15%, Ollama 55%, others 12% of WSL RAM as
# independent ceilings. These were often BELOW the legitimate static limit,
# making the permitted extra burst exactly zero for a loaded agent.
for wsl_mem in (4096, 8192, 11680, 12288, 32768):
    budget_mib = int(wsl_mem * .9)
    for role in ('hermes', 'ollama', 'qmd', 'qmd-indexer', 'honcho-api'):
        for baseline in (256, 512, max(512, int(wsl_mem * .20))):
            if baseline > budget_mib:
                continue
            ceiling = module.memory_service_ceiling(role, baseline, wsl_mem, budget_mib)
            assert ceiling == min(budget_mib, max(baseline + 256, int(baseline * 1.75)))
            assert baseline <= ceiling <= budget_mib
assert module.memory_service_ceiling('hermes', 1872, 12288, 11060) == 3276
assert module.memory_service_ceiling('ollama', 5632, 11680, 10512) == 9856
assert module.memory_service_ceiling('ollama', 8000, 11680, 10512) == 10512
for invalid in ((256, 4096, 0), (256, 4096, 4097), (4097, 4096, 4096)):
    try:
        module.memory_service_ceiling('hermes', *invalid)
    except ValueError:
        pass
    else:
        raise AssertionError(f'bad host/memory cap accepted: {invalid}')

ram_roles = {'ollama': {'cpu': 1350, 'mem': 5632, 'floor': 5632},
             'hermes': {'cpu': 900, 'mem': 1040, 'floor': 1024},
             'qmd': {'cpu': 150, 'mem': 1040, 'floor': 1024}}
ram_live = {'ollama': {'cpu': 1350, 'mem': 7000},
            'hermes': {'cpu': 900, 'mem': 2000},
            'qmd': {'cpu': 150, 'mem': 1040}}
ram_usage = {k: {'cpu_pct': 0, 'mem': 100, 'charged_mem': 100,
                 'throttled': False} for k in ram_roles}
ram_record = {'lastUpdate': 500, 'services': {k: {'up': 0, 'idle': 0}
                                            for k in ram_roles}}
ram_goal, _ = module.plan(ram_roles, ram_live, ram_usage, ram_record,
                          available_mib=4000, memory_psi=.1, cpu_psi=.1,
                          cpu_load1=.2, io_psi=.1, cpus=4, cpu_envelope=3600,
                          budget=10512, host_memory_mib=11680, now=510)
assert ram_goal['ollama']['mem'] == 7000  # Valid old loan is not forcibly shrunk.
assert ram_goal['hermes']['mem'] == module.memory_service_ceiling('hermes', 1040, 11680, 10512)
assert ram_goal['qmd']['mem'] == 1040
# Never shrink a cgroup near its working-set limit or after memory.max pressure.
ram_loaded = {k: dict(v) for k, v in ram_usage.items()}
ram_loaded['ollama']['charged_mem'] = 6900
ram_loaded['ollama']['memory_limit_hit'] = True
loaded_goal, _ = module.plan(ram_roles, ram_live, ram_loaded, ram_record,
                             available_mib=4000, memory_psi=.1, cpu_psi=.1,
                             cpu_load1=.2, io_psi=.1, cpus=4, cpu_envelope=3600,
                             budget=10512, host_memory_mib=11680, now=510)
assert loaded_goal['ollama']['mem'] == 7000
print('v14.7.0 consolidated original demand cap / charged-memory lease safety: PASS')

# Reproduce the 12 GiB WSL, 12-service stalled-Hermes case against the actual
# installer policy rather than a made-up per-service RAM quota. In prior code
# the independent Hermes 15% host cap was <= its static quota, preventing even
# one 16-MiB loan. The original v14.6.6 burst limit must permit lending.
from latticevale_arch import hermes_floor_mib
full_options = dict(matrix=True, searxng=True, qmd=True, ollama=True, honcho=True,
                    hermes_floor=1024, ollama_floor=2048)
wsl_mib = 12288
full_budget = host_memory_budget(wsl_mib, 'cpu', True, False)['containerBudgetMiB']
full_limits = service_memory_plan(full_budget, **full_options)
full_cpu = cpu_quota_plan(4, 3, 3, 'cpu', matrix=True, searxng=True, qmd=True,
                          ollama=True, honcho=True)
full_meta = resource_burst_metadata(full_budget, **full_options)
full_expected = {k: {'cpu': full_cpu[k], 'mem': v, 'floor': full_meta[k]['memoryFloorMiB']}
                 for k, v in full_limits.items()}
full_live = {k: {'cpu': v['cpu'], 'mem': v['mem']} for k, v in full_expected.items()}
full_usage = {k: {'cpu_pct': 1, 'mem': max(1, int(v['mem']*.22)),
                  'charged_mem': max(1, int(v['mem']*.25))} for k,v in full_expected.items()}
full_usage['hermes'] = {'cpu_pct': full_cpu['hermes']/10*.95,
                        'mem': int(full_limits['hermes']*.88),
                        'charged_mem': int(full_limits['hermes']*.90)}
full_record = {'lastUpdate': 0, 'services': {
    k: {'up': 1 if k == 'hermes' else 0, 'idle': 0 if k == 'hermes' else 2}
    for k in full_expected}}
full_goal, _ = module.plan(full_expected, full_live, full_usage, full_record,
    available_mib=2700, memory_psi=.1, cpu_psi=.1, cpu_load1=.5, io_psi=.1,
    cpus=4, cpu_envelope=3600, budget=full_budget, host_memory_mib=wsl_mib, now=500)
assert full_goal['hermes']['mem'] > full_live['hermes']['mem'], 'Regression: Hermes can never borrow RAM'
assert any(full_goal[k]['mem'] < full_live[k]['mem'] for k in full_expected if k!='hermes')
assert sum(v['mem'] for v in full_goal.values()) <= full_budget
assert all(v['mem'] >= full_expected[k]['floor'] for k,v in full_goal.items())
for name in full_expected:
    if full_goal[name]['mem'] < full_live[name]['mem']:
        assert full_goal[name]['mem'] >= int(full_usage[name]['charged_mem'] * 1.20) + 64
print('v14.7.0 12 GiB full-stack Hermes lending regression: PASS')

# v14.6.9 same-version GPU admission patch. The original log reproduced a
# dedicated Radeon + DirectML text + managed CPU/Ollama fallback topology:
# WSL 11,680 MiB; 12 selected services; protected minimum 9,440 MiB. The
# unconditional DirectML reserve previously left 8,410 MiB for containers.
from latticevale_arch import service_minimum_budget, ollama_model_floor
reference_floor = ollama_model_floor(11680, 3171, 16384, 'cpu', True)
assert reference_floor == 4864
admission = service_minimum_budget(matrix=True, searxng=True, qmd=True,
    ollama=True, honcho=True, hermes_floor=1024, ollama_floor=reference_floor)
assert admission == 9440
legacy_gpu_plan = host_memory_budget(11680, 'cpu', True, True)
assert legacy_gpu_plan['containerBudgetMiB'] == 8410
verified_dedicated = host_memory_budget(11680, 'cpu', True, True,
    minimum_container_mib=admission, directml_memory_kind='dedicated')
assert verified_dedicated == {'reserveMiB': 2112,
    'directmlHostReserveMiB': 2112, 'containerBudgetMiB': 9568}
assert sum(service_memory_plan(verified_dedicated['containerBudgetMiB'],
    matrix=True, searxng=True, qmd=True, ollama=True, honcho=True,
    hermes_floor=1024, ollama_floor=reference_floor).values()) <= verified_dedicated['containerBudgetMiB']
for kind in ('unknown', 'shared-uma', 'dedicated-lower-bound'):
    try:
        host_memory_budget(11680, 'cpu', True, True,
            minimum_container_mib=admission, directml_memory_kind=kind)
    except ValueError as exc:
        assert 'cannot fit' in str(exc) and kind in str(exc)
    else:
        raise AssertionError(f'GPU memory provenance {kind} must not authorize a smaller host reserve')
try:
    host_memory_budget(11680, 'cpu', True, True,
        minimum_container_mib=admission + 900, directml_memory_kind='dedicated')
except ValueError as exc:
    assert 'cannot fit' in str(exc)
else:
    raise AssertionError('dedicated VRAM must not override WSL physical-RAM limits')
assert host_memory_budget(11680, 'cpu', True, False,
    minimum_container_mib=500, directml_memory_kind='dedicated') == host_memory_budget(11680, 'cpu', True, False)
# Do not accept a stale sysfs or regular-file render node as a Vulkan GPU.
arch_source = (STACK / 'latticevale_arch.py').read_text()
assert 'render.name).is_char_device()' in arch_source
assert 'glob("renderD*") if p.is_char_device()' in arch_source
print('v14.6.9 DirectML dedicated-GPU admission, WSL render-node verification and safe failure: PASS')

# Actual Nov 30 resource-audit vector, with synthetic identities. The recorded
# 198 MiB Redis target exceeded Docker's 160 MiB combined limit. Keep all
# existing swap-only capacity unchanged and verify every mutation.
AUDITED = {
    'hermes': (1232,1024,850,850,1232,850,818),
    'honcho-api': (480,384,150,150,480,150,434),
    'honcho-db': (240,192,150,150,224,150,131),
    'honcho-deriver': (320,256,150,150,320,150,257),
    'honcho-redis': (80,64,100,100,198,100,76),
    'ollama': (5936,5632,1350,1400,5936,1350,5825),
    'qmd': (1072,1024,150,150,1040,150,70),
    'qmd-indexer': (1088,1024,150,100,1024,150,568),
    'searxng': (240,192,150,150,240,150,206),
    'searxng-valkey': (80,64,100,100,80,100,28),
    'synapse': (240,192,150,150,240,150,236),
    'synapse-db': (208,160,150,150,208,150,137),
}

def ordinary_recovery_fixture(case):
    expected={k:{'name':module.PAIRS[k],'mem':v[0],'floor':v[1],'cpu':v[2]} for k,v in AUDITED.items()}
    state={'POLICY_FINGERPRINT':'audit','BUDGET_MIB':'11222','MEM_MIB':'12468','CPUS':'4',
           'CPU_DOCKER_ENVELOPE_MILLI':'3600','CPU_DIRECTML_RESERVE_MILLI':'0','DIRECTML_SELECTED':'false'}
    original={k:{'id':'id-'+k,'mem':v[0],'cpu':v[3],'swap':2*v[0]*module.MIB,
                 'memory_current_mib':v[6],'up':0,'idle':0} for k,v in AUDITED.items()}
    plan={k:{'mem':v[4],'cpu':v[5]} for k,v in AUDITED.items()}
    new_plan=module._transaction_target(original,plan)
    live=deepcopy(original); calls=[]
    assert original['honcho-redis']['swap']==160*module.MIB
    assert new_plan['honcho-redis']['swap']==278*module.MIB
    assert sum(v['mem'] for v in original.values())==11216
    assert sum(v['mem'] for v in plan.values())==11222
    saved=deepcopy(original)
    pending=deepcopy(new_plan)
    record={'policyFingerprint':'audit','services':saved,'pending':pending,'lastSample':0}
    if case in ('legacy','legacy-partial','withdrawn','legacy-too-small'):
        for row in (*saved.values(),*pending.values()): row.pop('swap')
        if case=='legacy-partial': live['qmd']['mem']=plan['qmd']['mem']
        if case=='legacy-too-small':
            live['qmd']['mem']=plan['qmd']['mem']; live['qmd']['swap']=live['qmd']['mem']*module.MIB
        if case=='withdrawn': record['ordinaryRecovery']=True
    if case in ('partial','high-charge','unsafe-both','interrupt'):
        live['qmd'].update(new_plan['qmd'])
    if case=='applied':
        for k in live: live[k].update(new_plan[k])
        # Rollback of the receiver may safely reduce it only when enough charge headroom exists.
        live['honcho-redis']['memory_current_mib']=10
    if case in ('high-charge','unsafe-both'):
        live['honcho-redis'].update(new_plan['honcho-redis']);live['honcho-redis']['memory_current_mib']=76
        if case=='unsafe-both':live['qmd-indexer']['memory_current_mib']=1020
    if case=='replacement':
        live['qmd-indexer']['id']='replacement-indexer';live['qmd-indexer']['cpu']=150
        # Canonical replacement consumes the donor's 50m; Ollama must already
        # be at its canonical cap in the saved vector for bounded recovery.
        saved['ollama']['cpu']=1350;live['ollama']['cpu']=1350
    if case=='drift': live['qmd']['cpu']=999
    if case=='swap-drift': live['qmd']['swap']+=module.MIB
    if case=='stale': record['policyFingerprint']='stale'
    if case=='malformed': record['pending']={}
    def inspect(*args): return deepcopy(live)
    def compose(*args):return {k:{'name':e['name'],'memory':e['mem']*module.MIB,'cpu':e['cpu']*10**6} for k,e in expected.items()}
    def run(args,cwd,timeout=18):
        assert args[:2]==['docker','update']
        k=next(k for k in live if live[k]['id']==args[-1]); calls.append(tuple(args))
        if case=='failed-decision': raise RuntimeError('simulated refusal before mutation')
        if args[2]=='--memory':
            mem=int(args[3][:-1]);swap=int(args[5][:-1]) if '--memory-swap' in args else live[k]['swap']
            assert swap>=mem*module.MIB or swap<=0
            live[k].update(mem=mem,swap=swap)
        else:live[k]['cpu']=round(float(args[3])*1000)
        if case=='interrupt' and len(calls)==1:raise SystemExit('interrupted after Docker applied')
        return ''
    with tempfile.TemporaryDirectory() as td:
        root=Path(td); store=root/'data/latticevale/resource-burst-state.json'
        if case in ('transfer','failed-decision'):
            record['pending']=None
        module.write_json(store,record)
        with (patch.object(module,'load_expected',return_value=(expected,state)),
              patch.object(module,'inspect_containers',side_effect=inspect),
              patch.object(module,'_static_compose_limits',side_effect=compose),
              patch.object(module,'run',side_effect=run),
              patch.object(module,'read_usage',return_value={k:{'mem':v['memory_current_mib'],'cpu_pct':1} for k,v in original.items()}),
              patch.object(module,'pressure',return_value=0),
              patch.object(module,'host_available_mib',return_value=4096),
              patch.object(module,'host_cpu_load1',return_value=0),
              patch.object(module,'plan',return_value=(plan,{k:{'up':0,'idle':0} for k in plan}))):
            if case in ('transfer','failed-decision'):
                try:module.run_once(root)
                except RuntimeError:
                    assert case=='failed-decision'
                final=module.read_json(store)
                if case=='transfer':
                    assert final['pending'] is None and final['decisionHistory'][-1]['status']=='committed'
                    assert live['honcho-redis']['mem']==198 and live['honcho-redis']['swap']==278*module.MIB
                    assert sum(v['swap']-v['mem']*module.MIB for v in live.values())==sum(v['swap']-v['mem']*module.MIB for v in original.values())
                else:
                    assert final['pending'] is not None and not final.get('decisionHistory')
                    assert module._same_limits(live,original)
                    assert module.reconcile_static_limits(root)==0
                return
            before=store.read_bytes()
            try:module.reconcile_static_limits(root)
            except SystemExit:
                assert case=='interrupt' and module.read_json(store)['pending'] is not None
                assert module.reconcile_static_limits(root)==0
            except RuntimeError:
                assert case in ('unsafe-both','legacy-too-small','drift','swap-drift','stale','malformed'),case
                assert store.read_bytes()==before and not calls,case
                return
            final=module.read_json(store)
            assert final['pending'] is None and not final.get('ordinaryRecovery')
            assert module.verify_snapshot(root)
            if case in ('legacy','withdrawn','applied'):assert not calls
            if case in ('applied','high-charge'):assert live['honcho-redis']['mem']==198 and live['honcho-redis']['swap']==278*module.MIB
            if case=='legacy-partial':assert live['qmd']['swap']==original['qmd']['swap']
            if case=='replacement':assert final['services']['qmd-indexer']['id']=='replacement-indexer'

for case in ('transfer','failed-decision','legacy','legacy-partial','withdrawn','legacy-too-small',
             'partial','applied','high-charge','unsafe-both','replacement','drift','swap-drift','malformed','stale','interrupt'):
    ordinary_recovery_fixture(case)
print('PASS exact audited 12-role swap conflict, committed decisions, ordinary pending recovery, replacement and interruption')

# v14.7.0 same-version CPU delegation repair: CPU and RAM idleness are
# independent. Real-world regression: loaded Hermes/QMD memory cannot forbid
# safe CPU lending while the 4-vCPU Docker 3600m envelope is fully assigned.
audit_roles = {
    'hermes': {'cpu': 850, 'mem': 1232, 'floor': 1024},
    'honcho-api': {'cpu': 150, 'mem': 480, 'floor': 384},
    'honcho-db': {'cpu': 150, 'mem': 240, 'floor': 192},
    'honcho-deriver': {'cpu': 150, 'mem': 320, 'floor': 256},
    'honcho-redis': {'cpu': 100, 'mem': 80, 'floor': 64},
    'ollama': {'cpu': 1350, 'mem': 5936, 'floor': 5632},
    'qmd': {'cpu': 150, 'mem': 1072, 'floor': 1024},
    'qmd-indexer': {'cpu': 150, 'mem': 1088, 'floor': 1024},
    'searxng': {'cpu': 150, 'mem': 240, 'floor': 192},
    'searxng-valkey': {'cpu': 100, 'mem': 80, 'floor': 64},
    'synapse': {'cpu': 150, 'mem': 240, 'floor': 192},
    'synapse-db': {'cpu': 150, 'mem': 208, 'floor': 160},
}
assert sum(v['cpu'] for v in audit_roles.values()) == 3600
assert sum(v['mem'] for v in audit_roles.values()) == 11216
audit_current = {name: {'cpu': item['cpu'], 'mem': item['mem']}
                 for name, item in audit_roles.items()}
# Real audit had a QMD Indexer at 100m and SearXNG at 100m, with Ollama at
# 1450m, and smaller RAM allocations for those two idle roles.
audit_current['qmd-indexer']['cpu'] = 100
audit_current['searxng']['cpu'] = 100
audit_current['ollama']['cpu'] = 1450
audit_current['qmd-indexer']['mem'] = 1024
audit_current['searxng']['mem'] = 224
audit_current['hermes']['mem'] = 1318
# 64+16 MiB returned and 86 MiB borrowed by Hermes: live hard-limit sum
# matches the 11222 MiB canonical Docker budget in the December audit.
assert sum(v['cpu'] for v in audit_current.values()) == 3600
assert sum(v['mem'] for v in audit_current.values()) == 11222

def audit_decide(work, snapshot, live=None, *, mpsi=.09, iopsi=1, cooldown=False, directml=False):
    return module.plan(
        audit_roles, live or audit_current, work, snapshot,
        available_mib=4150, memory_psi=mpsi, cpu_psi=98.5,
        cpu_load1=3.7, io_psi=iopsi, cpus=4,
        cpu_envelope=3600, directml_selected=directml,
        directml_reserve=0, budget=11222, host_memory_mib=12468,
        now=500)

def audit_work():
    u = {}
    for k, item in audit_current.items():
        u[k] = {'cpu_pct': 0.05, 'mem': int(item['mem'] * .83),
                'charged_mem': int(item['mem'] * .88), 'throttled': False}
    # Well below 15% of their CPU quota, despite substantial memory use.
    u['hermes']['cpu_pct'] = 1.5
    u['hermes']['mem'] = 1005  # 76% of live memory cap
    u['hermes']['charged_mem'] = 1053
    u['honcho-deriver']['mem'] = 262  # 82% of live memory cap
    u['qmd-indexer']['mem'] = 2
    u['searxng']['mem'] = 99
    u['ollama'].update(cpu_pct=140.0, mem=5607, charged_mem=5767, throttled=True)
    u['qmd'].update(cpu_pct=14.6, mem=765, charged_mem=1033, throttled=True)
    return u

audit_usage = audit_work()
audit_state = {'lastUpdate': 497, 'services': {
    k: {'up': 0, 'idle': 0, 'cpuIdle': 1 if k not in ('ollama', 'qmd') else 0}
    for k in audit_roles}}
# Fresh, sustained cgroup throttling bypasses cooldown for CPU transfers.
audit_goal, audit_counts = audit_decide(audit_usage, audit_state)
assert audit_counts['hermes']['idle'] == 0
assert audit_counts['hermes']['cpuIdle'] == 2
assert audit_counts['honcho-deriver']['idle'] == 0
assert audit_counts['honcho-deriver']['cpuIdle'] == 2
assert audit_goal['hermes']['cpu'] < audit_current['hermes']['cpu']
assert audit_goal['ollama']['cpu'] > audit_current['ollama']['cpu']
assert audit_goal['qmd']['cpu'] > audit_current['qmd']['cpu']
assert audit_goal['ollama']['cpu'] <= module.cpu_service_ceiling('ollama', 1350, 4)
assert audit_goal['qmd']['cpu'] <= module.cpu_service_ceiling('qmd', 150, 4)
assert sum(v['cpu'] for v in audit_goal.values()) <= 3600
assert sum(v['mem'] for v in audit_goal.values()) == 11222
assert all(audit_goal[k]['mem'] == audit_current[k]['mem'] for k in audit_roles)
assert all(audit_goal[k]['cpu'] >= 50 for k in audit_roles)
# An active donated Hermes can promptly reclaim CPU even while Ollama and
# QMD remain busy; no memory hard limit is reduced to make that possible.
woken = {k: dict(v) for k, v in audit_usage.items()}
woken['hermes']['cpu_pct'] = 25.0
restored, restored_counts = audit_decide(woken,
    {'lastUpdate': 499, 'services': {k: {**audit_state['services'][k],
                                         **audit_counts[k]} for k in audit_roles}},
    {k: dict(v) for k, v in audit_goal.items()})
assert restored['hermes']['cpu'] >= audit_roles['hermes']['cpu']
assert restored_counts['hermes']['cpuIdle'] == 0
assert sum(v['cpu'] for v in restored.values()) <= 3600
assert all(restored[k]['mem'] == audit_goal[k]['mem'] for k in audit_roles)

# Resource fairness: two persistently throttled receivers must both gain
# capacity whenever sufficient eligible donor quota exists, not let a higher
# priority receiver absorb the entire conserved envelope.
assert audit_goal['qmd']['cpu'] - audit_current['qmd']['cpu'] >= 50
assert audit_goal['ollama']['cpu'] - audit_current['ollama']['cpu'] >= 50

# Memory pressure does not prevent genuine CPU-only, *within-envelope* loans.
pressure_goal, _ = audit_decide(audit_usage, audit_state, mpsi=5.0, iopsi=15.0)
assert pressure_goal['qmd']['cpu'] > audit_current['qmd']['cpu']
assert pressure_goal['ollama']['cpu'] > audit_current['ollama']['cpu']
assert all(pressure_goal[k]['mem'] == audit_current[k]['mem'] for k in audit_roles)

# Unknown or absent verified CPU donor capacity does not authorize borrowing.
all_busy = {k: {**item, 'cpu_pct': (audit_current[k]['cpu']/10) * .85,
                 'throttled': True} for k, item in audit_usage.items()}
none_goal, none_counters = audit_decide(all_busy, audit_state)
assert sum(v['cpu'] for v in none_goal.values()) <= 3600
assert all(none_counters[k]['cpuIdle'] == 0 for k in audit_roles)

# Historical v14 snapshots (idle but no cpuIdle) remain valid in-place.
legacy = {'lastUpdate': 0, 'services': {
    k: {'up': 0, 'idle': 3 if k == 'hermes' else 0} for k in audit_roles}}
legacy_work = audit_work()
legacy_goal, legacy_counters = audit_decide(legacy_work, legacy)
assert legacy_counters['hermes']['cpuIdle'] == 4
assert legacy_goal['ollama']['cpu'] > audit_current['ollama']['cpu']

# When receiver demand disappears, release borrowed CPU even if the recipient
# holds most of its RAM reservation; never require memory idleness to repay.
quiet_after = {k: {'cpu_pct': .0, 'mem': int(audit_goal[k]['mem'] * .9),
                   'charged_mem': int(audit_goal[k]['mem'] * .92),
                   'throttled': False} for k in audit_roles}
quiet_state = {'lastUpdate': 0, 'services': {k: {'idle': 0, 'cpuIdle': 2, 'up': 0}
                                            for k in audit_roles}}
quiet_goal, quiet_counts = audit_decide(quiet_after, quiet_state, audit_goal)
assert quiet_goal['ollama']['cpu'] < audit_goal['ollama']['cpu']
assert quiet_goal['qmd']['cpu'] < audit_goal['qmd']['cpu']
assert quiet_counts['ollama']['idle'] == 0
assert quiet_counts['ollama']['cpuIdle'] >= 2
assert sum(v['cpu'] for v in quiet_goal.values()) <= 3600

# Portable CPU floors must retain 50m headroom minimum, be ordered by role,
# and never borrow above the same immutable canonical envelope or service cap.
for baseline in (50, 100, 150, 300, 850, 1600, 3200):
    assert 50 <= module.cpu_donor_floor('qmd-indexer', baseline) <= baseline
    assert 50 <= module.cpu_donor_floor('honcho-api', baseline) <= baseline
    assert 50 <= module.cpu_donor_floor('hermes', baseline) <= baseline
    assert module.cpu_donor_floor('qmd-indexer', baseline) <= module.cpu_donor_floor('honcho-api', baseline)
    assert module.cpu_donor_floor('honcho-api', baseline) <= module.cpu_donor_floor('hermes', baseline)

print('PASS December 8 12-role CPU delegation: distinct idle metrics, fair loans, prompt reclaim, high PSI, legacy state')

# 2026-12-08 Option 1 failure: one recreated container may have BORROWED
# memory while DONATING CPU (or vice versa). A legitimate replacement resets
# both metrics to canonical, but the recovery transaction reduces only the
# previously donated metric. An old cross-metric guard compared the untouched
# restored borrower allocation with the old saved borrower lease, falsely
# reporting "replacement recovery would exceed its verified prior donation".
# Replay the user's exact 12-service 3600m/11222MiB plan with synthetic IDs.
def mixed_replacement_recovery_fixture(direction='cpu', *, case='success'):
    from copy import deepcopy
    with tempfile.TemporaryDirectory(prefix='lv-dec8-replacement-') as tmp:
        root = Path(tmp)
        journal = root / 'data/latticevale/resource-burst-state.json'
        journal.parent.mkdir(parents=True)
        expected = {k: {'name': module.PAIRS[k], 'cpu': v['cpu'],
                        'mem': v['mem'], 'floor': v['floor']}
                    for k, v in audit_roles.items()}
        state = {'POLICY_FINGERPRINT': 'dec8-mixed-borrower-donor',
                 'BUDGET_MIB': '11222', 'CPUS':'4', 'CPU_DOCKER_ENVELOPE_MILLI': '3600',
                 'DIRECTML_SELECTED': 'false'}
        charge = {k: min(v['mem'] - 64, v['floor']) for k,v in audit_roles.items()}
        charge.update(qmd=70, **{'qmd-indexer': 568})
        live = {k: {'id': 'current-' + k, 'cpu': v['cpu'], 'mem': v['mem'],
                    'swap': 0, 'memory_current_mib': charge[k]}
                for k, v in audit_roles.items()}
        saved = deepcopy(live)
        if direction == 'cpu':
            # QMD borrowed 16MiB, lent 50m CPU. The restored QMD canonical
            # memory of 1072MiB is below its former 1088MiB borrower lease;
            # that isn't a NEW memory reduction and cannot veto its CPU loan.
            live['qmd-indexer']['mem'] = saved['qmd-indexer']['mem'] = 1072
            live['qmd']['id'] = 'replacement-qmd'
            saved['qmd']['mem'], saved['qmd']['cpu'] = 1088, 100
            live['ollama']['cpu'] = saved['ollama']['cpu'] = 1400
            replaced, changed = 'qmd', 'cpu'
            expected_update = ('qmd', 'cpu', 150, 100)
        else:
            # Indexer donated 16MiB and borrowed 50m CPU. On replacement it
            # restores 1088MiB while CPU reverts from saved 200m to 150m;
            # this is NOT a new CPU reduction performed by the repair.
            saved['qmd']['mem'] = live['qmd']['mem'] = 1088
            saved['qmd']['cpu'] = live['qmd']['cpu'] = 100
            saved['qmd-indexer']['mem'] = 1072
            saved['qmd-indexer']['cpu'] = 200
            live['qmd-indexer']['id'] = 'replacement-indexer'
            replaced, changed = 'qmd-indexer', 'mem'
            expected_update = ('qmd-indexer', 'mem', 1088, 1072)
        assert sum(v['cpu'] for v in saved.values()) == 3600
        assert sum(v['mem'] for v in saved.values()) == 11216
        journal.write_text(json.dumps({'policyFingerprint': state['POLICY_FINGERPRINT'],
                                       'services': saved, 'pending': None}))
        before = journal.read_bytes()
        updates = []
        armed = [True]

        def inspected(*_args):
            if case == 'unowned':
                raise RuntimeError('unverified Docker ownership')
            return deepcopy(live)

        def compose(*_args):
            return {k: {'name': e['name'], 'memory': e['mem'] * module.MIB,
                        'cpu': e['cpu'] * 1000000} for k,e in expected.items()}

        def update(_root, container, metric, value):
            k = next(k for k in expected if live[k]['id'] == container)
            key = 'mem' if metric == 'memory' else 'cpu'
            v = value // (module.MIB if key == 'mem' else 1000000)
            updates.append((k, key, live[k][key], v))
            live[k][key] = v
            if case in ('interrupt', 'failure-after-apply') and armed[0]:
                armed[0] = False
                if case == 'interrupt':
                    raise SystemExit('injected crash after Docker accepted its update')
                raise RuntimeError('injected Docker update failure after apply')

        if case == 'high-charge':
            assert direction == 'mem'
            for item in live.values():
                item['memory_current_mib'] = item['mem'] - 8
        if case == 'unrelated-drift':
            live['ollama']['cpu'] += 50  # Same container ID, unauthorized actor.
        if case == 'saved-overbudget':
            saved['ollama']['mem'] += 32
            live['ollama']['mem'] += 32
            journal.write_text(json.dumps({'policyFingerprint': state['POLICY_FINGERPRINT'],
                                           'services': saved, 'pending': None}))
            before = journal.read_bytes()
        with (patch.object(module, 'load_expected', return_value=(expected, state)),
              patch.object(module, 'inspect_containers', side_effect=inspected),
              patch.object(module, '_static_compose_limits', side_effect=compose),
              patch.object(module, '_static_update_limit', side_effect=update)):
            if case == 'interrupt':
                try:
                    module.reconcile_static_limits(root)
                except SystemExit as exc:
                    assert 'injected crash' in str(exc)
                else:
                    raise AssertionError('crash simulation failed')
                interrupted = json.loads(journal.read_text())
                assert interrupted.get('rebindBudgetRecovery') and interrupted.get('pending')
                assert updates == [expected_update]
                assert module.reconcile_static_limits(root) == 0
            elif case == 'failure-after-apply':
                try:
                    module.reconcile_static_limits(root)
                except RuntimeError as exc:
                    assert 'injected Docker update failure' in str(exc)
                else:
                    raise AssertionError('failure simulation failed')
                # Roll back the one applied update and retain the original
                # saved snapshot; retry only after the simulated fault clears.
                assert live[replaced][changed] == expected_update[2]
                assert json.loads(journal.read_text()) == json.loads(before)
                assert module.reconcile_static_limits(root) == 0
            elif case in ('forged-donation', 'stale-rebind', 'invalid-old-ids', 'preexisting-journal'):
                # Leave a genuine 14.7.0 replacement journal behind before its
                # first Docker mutation, just as an interrupted old Option 1
                # would. The next Option 1 reads this exact pending format.
                with patch.object(module, '_finish_replacement_budget_recovery',
                                  side_effect=RuntimeError('injected before Docker update')):
                    try:
                        module.reconcile_static_limits(root)
                    except RuntimeError as exc:
                        assert 'injected before Docker update' in str(exc)
                    else:
                        raise AssertionError('pending journal was not staged')
                recorded = json.loads(journal.read_text())
                assert recorded.get('rebindBudgetRecovery') and recorded.get('pending')
                assert updates == []
                if case == 'preexisting-journal':
                    assert module.reconcile_static_limits(root) == 0
                else:
                    if case == 'forged-donation':
                        recorded['pending'][replaced][changed] = (
                            saved[replaced][changed] - (module.MEM_QUANTUM_MIB
                                                        if changed == 'mem' else module.CPU_QUANTUM_MILLI))
                    if case == 'stale-rebind':
                        recorded['policyFingerprint'] = 'wrong-policy-fingerprint'
                    if case == 'invalid-old-ids':
                        recorded['rebindBudgetRecovery']['previousIds'][replaced]['id'] = (
                            recorded['services'][replaced]['id'])
                    module.write_json(journal, recorded)
                    unchanged = journal.read_bytes()
                    try:
                        module.reconcile_static_limits(root)
                    except RuntimeError as exc:
                        msg = str(exc)
                        if case == 'forged-donation':
                            assert replaced in msg and changed in msg and 'previous' in msg, msg
                        if case == 'stale-rebind':
                            assert 'fingerprint' in msg, msg
                        if case == 'invalid-old-ids':
                            assert 'identity' in msg, msg
                    else:
                        raise AssertionError(f'unsafe journal accepted: {case}')
                    assert journal.read_bytes() == unchanged and updates == []
                    return
            elif case in ('unowned', 'high-charge', 'unrelated-drift', 'saved-overbudget'):
                try:
                    module.reconcile_static_limits(root)
                except RuntimeError as exc:
                    assert ('ownership' in str(exc) if case == 'unowned'
                            else 'memory envelope' in str(exc) if case == 'saved-overbudget'
                            else 'drift' in str(exc) if case == 'unrelated-drift'
                            else 'memory envelope' in str(exc)), (case, exc)
                else:
                    raise AssertionError(f'unsafe case unexpectedly accepted: {case}')
                assert updates == [] and journal.read_bytes() == before
                return
            else:
                assert module.reconcile_static_limits(root) == 0
            assert module.verify_snapshot(root)
            assert updates[0] == expected_update
            if case == 'success':
                assert updates == [expected_update]
            assert module.reconcile_static_limits(root) == 0
            assert all(live[k]['mem'] >= expected[k]['floor'] for k in expected)
            assert sum(v['cpu'] for v in live.values()) <= 3600
            assert sum(v['mem'] for v in live.values()) <= 11222
            final = json.loads(journal.read_text())
            assert final['pending'] is None and final.get('rebindBudgetRecovery') is None
            assert final['services'][replaced]['id'] == live[replaced]['id']

for direction in ('cpu','mem'):
    for case in ('success','interrupt','failure-after-apply',
                 'unowned','unrelated-drift','saved-overbudget',
                 'preexisting-journal','forged-donation','stale-rebind',
                 'invalid-old-ids'):
        mixed_replacement_recovery_fixture(direction,case=case)
mixed_replacement_recovery_fixture('mem',case='high-charge')
print('PASS December 8 mixed borrower/donor replacement: CPU, RAM, safety, rollback, interrupted journal, idempotent Option 1')

# A subsequent Compose recreation can occur while replacement recovery is
# already pending. Replay the audited vector, using synthetic identities.
def later_replacement_fixture(case='exact', *, compact=False):
    from copy import deepcopy
    with tempfile.TemporaryDirectory(prefix='lv-later-replacement-') as tmp:
        root = Path(tmp)
        store = root / 'data/latticevale/resource-burst-state.json'
        expected = {k: {**v, 'name': module.PAIRS[k]} for k, v in audit_roles.items()}
        if compact:
            # Different service selections and host-derived envelopes; no
            # assumption that Synapse, Ollama or all 12 services are present.
            expected = {k: expected[k] for k in ('hermes', 'qmd', 'qmd-indexer')}
        saved = {k: {'id': 'saved-' + k, 'mem': v['mem'], 'cpu': v['cpu'],
                     'swap': 0, 'memory_current_mib': 40} for k, v in expected.items()}
        if compact:
            saved['qmd'].update(cpu=500, mem=1104)
        else:
            for k, cpu in {'honcho-api': 200, 'honcho-deriver': 50, 'ollama': 1750,
                           'searxng': 50, 'searxng-valkey': 150, 'synapse-db': 200}.items():
                saved[k]['cpu'] = cpu
            saved['ollama']['mem'] = 5984
            saved['searxng']['mem'] = 224
        target = {k: {m: v[m] for m in ('mem', 'cpu')} for k, v in saved.items()}
        target['hermes']['cpu'] = 600
        target['qmd-indexer'].update(mem=1056, cpu=50)
        prior = {k: {**saved[k], 'id': 'original-' + k} for k in ('hermes', 'qmd-indexer')}
        prior['hermes']['cpu'] = 600
        prior['qmd-indexer'].update(mem=1024, cpu=50)
        if not compact:
            prior['hermes']['mem'] = 1318
            prior['qmd'] = {**saved['qmd'], 'id': 'original-qmd', 'mem': 1024}
            prior['honcho-db'] = {**saved['honcho-db'], 'id': 'original-honcho-db'}
        budget = sum(v['mem'] for v in target.values()) + 6
        envelope = sum(v['cpu'] for v in target.values())
        assert sum(v['cpu'] for v in expected.values()) <= envelope
        assert sum(v['mem'] for v in expected.values()) <= budget
        if not compact:
            assert (budget, envelope) == (11222, 3600)
            assert sum(v['mem'] for v in saved.values()) == 11248
            assert sum(v['cpu'] for v in saved.values()) == 3950
        state = {'POLICY_FINGERPRINT': 'later-replacement', 'BUDGET_MIB': str(budget), 'CPUS':'4',
                 'CPU_DOCKER_ENVELOPE_MILLI': str(envelope), 'DIRECTML_SELECTED': 'false'}
        record = {'policyFingerprint': state['POLICY_FINGERPRINT'], 'services': saved,
                  'pending': target, 'rebindBudgetRecovery': {'previousIds': prior, 'startedAt': 1}}
        live = deepcopy(saved)
        later = 'qmd' if compact else 'synapse'
        live[later].update(id='later-' + later, mem=expected[later]['mem'], cpu=expected[later]['cpu'])
        if not compact:
            for k, charge in {'hermes':735, 'synapse':213, 'synapse-db':141, 'searxng':167,
                              'searxng-valkey':29, 'qmd':115, 'qmd-indexer':41, 'ollama':5852,
                              'honcho-db':131, 'honcho-redis':63, 'honcho-api':274, 'honcho-deriver':251}.items():
                live[k]['memory_current_mib'] = charge
        if case == 'repeat-donor':
            live['qmd-indexer']['id'] = 'later-indexer'
        if case == 'partial':
            live['qmd-indexer']['mem'] = target['qmd-indexer']['mem']
        if case == 'noncanonical':
            live[later]['cpu'] += 50
        if case == 'same-id-drift':
            live['hermes']['cpu'] += 50
        if case == 'high-charge':
            live['qmd-indexer']['memory_current_mib'] = 1050
        if case == 'missing-charge':
            del live['qmd-indexer']['memory_current_mib']
        if case == 'forged-target':
            target['hermes']['cpu'] = 550
        if case == 'old-identity':
            live[later]['id'] = prior['hermes']['id']
        if case == 'duplicate':
            live[later]['id'] = live['hermes']['id']
        if case == 'stale':
            record['policyFingerprint'] = 'stale'
        if case == 'borrower-lost':
            assert not compact
            live['ollama'].update(id='later-ollama', mem=expected['ollama']['mem'], cpu=expected['ollama']['cpu'])
        if case == 'all-completed':
            for k in expected:
                live[k].update(target[k])
        if case == 'no-reductions':
            # Pending journal has a single reduction whose new canonical
            # ceiling equals the target: rebind and commit without updates.
            # The source was previously a borrower, not an original rebind.
            target.update({k: {m: v[m] for m in ('mem', 'cpu')} for k, v in saved.items()})
            saved[later]['cpu'] += 50
            state['BUDGET_MIB'] = str(sum(v['mem'] for v in target.values()))
            state['CPU_DOCKER_ENVELOPE_MILLI'] = str(sum(v['cpu'] for v in target.values()))
        module.write_json(store, record)
        original = store.read_bytes()
        changes = []
        inspections = [0]
        armed = [True]
        def inspect(*_args):
            inspections[0] += 1
            if case == 'ownership':
                raise RuntimeError('unverified Docker ownership')
            # First inspect is the static read-only verifier, second the live
            # recovery snapshot, third the confirmation before journaling.
            if case == 'race' and inspections[0] == 3:
                live[later]['id'] = 'raced-' + later
            return deepcopy(live)
        def compose(*_args):
            result = {k: {'name': v['name'], 'memory': v['mem'] * module.MIB,
                          'cpu': v['cpu'] * 1000000} for k, v in expected.items()}
            if case == 'compose-drift':
                result[later]['cpu'] += 50_000_000
            return result
        def update(_root, identity, metric, value):
            k = next(k for k, row in live.items() if row['id'] == identity)
            key = 'mem' if metric == 'memory' else 'cpu'
            goal = value // (module.MIB if key == 'mem' else 1000000)
            changes.append((k, key, goal))
            live[k][key] = goal
            if armed[0] and case in ('interrupt', 'timeout'):
                armed[0] = False
                if case == 'interrupt':
                    raise SystemExit('simulated interruption')
                raise RuntimeError('simulated timeout after update')
        rejects = ('noncanonical', 'same-id-drift', 'high-charge', 'missing-charge',
                   'forged-target', 'old-identity', 'duplicate', 'stale', 'race',
                   'ownership', 'compose-drift', 'override')
        with (patch.object(module, 'load_expected', return_value=(expected, state)),
              patch.object(module, 'inspect_containers', side_effect=inspect),
              patch.object(module, '_static_compose_limits', side_effect=compose),
              patch.object(module, 'override_eligible', return_value=case != 'override'),
              patch.object(module, '_static_update_limit', side_effect=update)):
            if case in rejects:
                try:
                    module.reconcile_static_limits(root)
                except RuntimeError:
                    pass
                else:
                    raise AssertionError('unsafe recovery accepted: ' + case)
                assert store.read_bytes() == original and not changes, case
                return
            if case in ('interrupt', 'timeout'):
                try:
                    module.reconcile_static_limits(root)
                except (SystemExit, RuntimeError):
                    pass
                else:
                    raise AssertionError('failure injection was not reached')
                staged = json.loads(store.read_text())
                assert staged['pending'] and staged['rebindBudgetRecovery']['laterReplacements']
                assert staged['services'][later]['id'] == live[later]['id']
                # Another subsequent replacement before the next invocation.
                live[later]['id'] = 'third-' + later
            if case == 'prepare-repair':
                assert module.run_once(root, restore=True, prepare_repair=True) == 0
            else:
                assert module.reconcile_static_limits(root) == 0
            assert module.verify_snapshot(root)
            final = json.loads(store.read_text())
            assert final['pending'] is None and 'rebindBudgetRecovery' not in final
            assert final['services'][later]['id'] == live[later]['id']
            assert sum(v['mem'] for v in live.values()) <= int(state['BUDGET_MIB'])
            assert sum(v['cpu'] for v in live.values()) <= int(state['CPU_DOCKER_ENVELOPE_MILLI'])
            assert all(live[k][m] <= target[k][m] for k in expected for m in ('mem', 'cpu'))
            if case == 'exact':
                assert set(changes) == {('hermes', 'cpu', 600), ('qmd-indexer', 'cpu', 50), ('qmd-indexer', 'mem', 1056)}
            if case in ('all-completed', 'no-reductions'):
                assert not changes
            count = len(changes)
            assert module.reconcile_static_limits(root) == 0 and len(changes) == count

for case in ('exact', 'repeat-donor', 'partial', 'noncanonical', 'same-id-drift',
             'high-charge', 'missing-charge', 'forged-target', 'old-identity', 'duplicate',
             'stale', 'race', 'ownership', 'compose-drift', 'override', 'borrower-lost',
             'all-completed', 'no-reductions', 'interrupt', 'timeout', 'prepare-repair'):
    later_replacement_fixture(case)
for case in ('exact', 'interrupt', 'timeout', 'noncanonical', 'no-reductions'):
    later_replacement_fixture(case, compact=True)
print('PASS pending later canonical replacement recovery: audit vector, topology variants, repeated recreation, interruption, rollback and fail-closed gates')

# Dec 13: Option 1 replaced four managed containers during an ordinary
# pending transaction. Both reconstructed recovery vectors exceeded RAM by
# 26 MiB; the rollback also exceeded CPU by 400m. Rebind the original lease
# to current IDs durably, without discarding the journal or changing budgets.
def ordinary_recreated_donor_fixture(case='exact', compact=False, *, workload='original', entry='static'):
    from copy import deepcopy
    # canonical RAM, floor, CPU, previous RAM/CPU, pending CPU, charge,
    # previous combined swap ceiling in bytes, observed CPU, recreated
    rows = {
        'hermes': (1232,1024,850,1232,600,850,1028,2583691264,850,True),
        'synapse-db': (208,160,150,224,150,100,183,436207616,150,False),
        'synapse': (240,192,150,240,100,150,196,503316480,100,False),
        'searxng-valkey': (80,64,100,80,100,100,19,167772160,100,False),
        'searxng': (240,192,150,208,50,150,128,469762048,150,True),
        'qmd': (1072,1024,150,1056,100,100,71,2231369728,100,False),
        'qmd-indexer': (1088,1024,150,1024,150,150,531,2214592512,150,False),
        'ollama': (5936,5632,1350,6032,1850,1450,4566,12549357568,1850,False),
        'honcho-db': (240,192,150,240,150,150,144,469762048,150,False),
        'honcho-redis': (80,64,100,80,100,100,44,167772160,100,False),
        'honcho-api': (480,384,150,480,200,150,272,1006632960,150,True),
        'honcho-deriver': (320,256,150,326,50,150,251,677380096,150,True),
    }
    if compact:
        rows = {k:v for k,v in rows.items() if k in ('hermes','searxng','searxng-valkey','ollama','qmd','qmd-indexer')}
        # Compact topology uses its own bounded envelope, not full-stack constants.
    expected={k:{'name':module.PAIRS[k],'mem':v[0],'floor':v[1],'cpu':v[2]} for k,v in rows.items()}
    old={k:{'id':'old-'+k,'mem':v[3],'cpu':v[4],'swap':v[7],
            'memory_current_mib':v[6],'up':0,'idle':0} for k,v in rows.items()}
    pending=module._transaction_target(old,{k:{'mem':v[3],'cpu':v[5]} for k,v in rows.items()})
    live=deepcopy(old)
    for k,v in rows.items():
        live[k]['cpu']=v[8]
        if v[9]:
            live[k].update(id='new-'+k,mem=v[0],cpu=v[2],swap=v[7]+(v[0]-v[3])*module.MIB)
    budget=max(sum(v['mem'] for v in old.values()),sum(v['mem'] for v in expected.values()))
    envelope=max(sum(v['cpu'] for v in old.values()),sum(v['cpu'] for v in pending.values()),sum(v['cpu'] for v in expected.values()))
    if not compact:
        assert budget==11222 and envelope==3600
        assert sum(v['mem'] for v in live.values())==11248
        assert sum(v['cpu'] for v in live.values())==4000
    if case=='cpu-only':
        # Keep only CPU donation recreation; all RAM vectors now agree.
        for k in rows:
            for vector in (old,pending,live):
                vector[k]['mem']=expected[k]['mem']; vector[k]['swap']=2*expected[k]['mem']*module.MIB
    if case=='memory-only':
        for k in rows:
            for vector in (old,pending,live): vector[k]['cpu']=expected[k]['cpu']
    if case=='complete':
        for k,v in rows.items():
            if not v[9]: live[k].update(pending[k])
    if workload=='observed':
        # Dec 13 live trace: the original donor is busy; unchanged QMD is
        # the only role with 32 MiB of safe reclaimable capacity.
        charges = {'hermes':962, 'synapse-db':219, 'synapse':236, 'searxng-valkey':34,
                   'searxng':187, 'qmd':71, 'qmd-indexer':567, 'ollama':5920,
                   'honcho-db':232, 'honcho-redis':74, 'honcho-api':465, 'honcho-deriver':267}
        for k in live: live[k]['memory_current_mib']=charges[k]
    if case=='high-charge': live['searxng']['memory_current_mib']=205
    if case=='no-headroom':
        for v in live.values(): v['memory_current_mib']=v['mem']
    if case=='unknown-headroom':
        for v in live.values(): v.pop('memory_current_mib',None)
    if case=='missing-charge': live['searxng'].pop('memory_current_mib')
    if case in ('swap-zero','swap-unlimited','swap-custom'):
        for vector in (old,pending,live):
            vector['qmd']['swap'] = (0 if case=='swap-zero' else -1 if case=='swap-unlimited'
                                     else vector['qmd']['mem']*module.MIB + 13*module.MIB)
    if case=='foreign-drift': live['ollama']['cpu']=old['ollama']['cpu']+1
    if case=='noncanonical': live['searxng']['mem']+=1
    if case=='swap-drift': live['ollama']['swap']+=module.MIB
    if case=='bad-historical-swap': pending['searxng']['swap']+=module.MIB
    if case=='reused-id': live['searxng']['id']=old['hermes']['id']
    state={'POLICY_FINGERPRINT':'dec13','BUDGET_MIB':str(budget),'MEM_MIB':'12468',
           'CPUS':'4','CPU_DOCKER_ENVELOPE_MILLI':str(envelope),
           'CPU_DIRECTML_RESERVE_MILLI':'0','DIRECTML_SELECTED':'false'}
    record={'policyFingerprint':'dec13','services':old,'pending':pending,'lastSample':0}
    if case=='stale': record['policyFingerprint']='stale'
    if case=='legacy':
        for v in (*old.values(),*pending.values()): v.pop('swap')
    if case=='withdrawn': record['ordinaryRecovery']=True
    calls=[]
    inspections=0
    def inspect(*args):
        nonlocal inspections
        inspections+=1
        if case=='charge-race' and inspections==3:
            live['qmd']['memory_current_mib']=1000
        return deepcopy(live)
    def compose(*args): return {k:{'name':v['name'],'memory':v['mem']*module.MIB,'cpu':v['cpu']*10**6} for k,v in expected.items()}
    def run(args,cwd,timeout=18):
        assert args[:2]==['docker','update']
        k=next(k for k in live if live[k]['id']==args[-1])
        journal=module.read_json(store)
        assert journal['pending'] is not None
        assert journal['services'][k]['id']==live[k]['id']
        assert sum(v['mem'] for v in journal['pending'].values())<=budget
        assert sum(v['cpu'] for v in journal['pending'].values())<=envelope
        calls.append(tuple(args))
        if args[2]=='--memory':
            mem=int(args[3][:-1]); swap=int(args[5][:-1]) if '--memory-swap' in args else live[k]['swap']
            if live[k]['swap']>0:
                assert swap-live[k]['swap']==(mem-live[k]['mem'])*module.MIB
            else:
                assert swap==live[k]['swap']
            assert mem>live[k]['memory_current_mib']+64
            live[k].update(mem=mem,swap=swap)
        else: live[k]['cpu']=round(float(args[3])*1000)
        if len(calls)==1 and case in ('interrupt','later-replacement'):
            raise SystemExit('interrupted after Docker applied')
        if len(calls)==1 and case=='update-failure':
            raise RuntimeError('simulated Docker timeout after applying update')
        return ''
    with tempfile.TemporaryDirectory() as td:
        root=Path(td); store=root/'data/latticevale/resource-burst-state.json'
        module.write_json(store,record); before=store.read_bytes(); before_live=deepcopy(live)
        with (patch.object(module,'load_expected',return_value=(expected,state)),
              patch.object(module,'inspect_containers',side_effect=inspect),
              patch.object(module,'_static_compose_limits',side_effect=compose),
              patch.object(module,'override_eligible',return_value=case!='override'),
              patch.object(module,'run',side_effect=run)):
            def recover():
                if entry=='timer': return module.run_once(root)
                if entry=='prepare': return module.run_once(root,restore=True,prepare_repair=True)
                return module.reconcile_static_limits(root)
            try: recover()
            except SystemExit:
                assert case in ('interrupt','later-replacement')
                assert module.read_json(store)['pending'] is not None
                if case=='later-replacement':
                    # Another canonical Compose recreation before retry.
                    k='qmd'; prev=live[k]['mem']; live[k].update(id='later-qmd',mem=expected[k]['mem'],cpu=expected[k]['cpu'])
                    live[k]['swap']+=(live[k]['mem']-prev)*module.MIB
                assert recover()==0
            except RuntimeError:
                if case=='update-failure':
                    assert module._same_limits(live,before_live)
                    assert module.read_json(store)['pending'] is not None
                    assert recover()==0
                else:
                    assert case in ('no-headroom','unknown-headroom','foreign-drift','noncanonical','swap-drift',
                                    'bad-historical-swap','reused-id','stale','override','legacy','withdrawn','charge-race'),case
                    assert not calls and store.read_bytes()==before
                    return
            assert case in ('exact','complete','interrupt','later-replacement','cpu-only','memory-only','update-failure','high-charge','missing-charge','swap-zero','swap-unlimited','swap-custom'),case
            assert calls
            assert module.verify_snapshot(root)
            final=module.read_json(store)
            assert final['pending'] is None
            assert sum(v['mem'] for v in live.values())<=budget
            assert sum(v['cpu'] for v in live.values())<=envelope
            assert all(final['services'][k]['id']==live[k]['id'] for k in live)
            if case in ('high-charge','missing-charge') or workload=='observed':
                assert live['searxng']['mem']==before_live['searxng']['mem']
            if workload=='observed' and not compact and case=='exact':
                assert live['qmd']['mem']==1024
                assert sum(v['mem'] for v in live.values())==11216
                assert sum(v['cpu'] for v in live.values())==3600
                assert all(live[k]['mem']==before_live[k]['mem'] for k in live if k!='qmd')
            if case!='later-replacement':
                for k in live:
                    if before_live[k]['swap']>0:
                        assert live[k]['swap']-live[k]['mem']*module.MIB==before_live[k]['swap']-before_live[k]['mem']*module.MIB
                    else:
                        assert live[k]['swap']==before_live[k]['swap']
            count=len(calls); assert module.reconcile_static_limits(root)==0 and len(calls)==count

for case in ('exact','complete','interrupt','later-replacement','cpu-only','memory-only','update-failure','high-charge','missing-charge',
             'foreign-drift','noncanonical','swap-drift','bad-historical-swap','reused-id','stale','override','legacy','withdrawn','no-headroom','unknown-headroom'):
    ordinary_recreated_donor_fixture(case)
for case in ('exact','interrupt','later-replacement'):
    ordinary_recreated_donor_fixture(case,compact=True)
print('PASS Dec 13 ordinary pending recreation: exact observed limits, CPU/RAM, reduced topology, interruption and fail-closed recovery')

# Exercise the actual loaded profile, another replacement, partial failure,
# missing telemetry, and both controller entry points. Never require a busy
# donor to shrink just because its original transaction was interrupted.
for case in ('exact','complete','interrupt','later-replacement','update-failure',
             'high-charge','missing-charge','no-headroom','unknown-headroom','charge-race',
             'swap-zero','swap-unlimited','swap-custom'):
    ordinary_recreated_donor_fixture(case,workload='observed')
for entry in ('timer','prepare'):
    ordinary_recreated_donor_fixture('exact',workload='observed',entry=entry)
for case in ('exact','interrupt','later-replacement','high-charge','no-headroom'):
    ordinary_recreated_donor_fixture(case,compact=True,workload='observed')
print('PASS live-charge-aware ordinary pending recovery: alternate verified donor, preserved swap, entry points, interruption and no-headroom refusal')

# Dec 16 live audit: hardware identity changed but all twelve live IDs,
# memory, CPU and swap still match the prior complete controller snapshot.
# The old lease is bounded by the new policy; Ollama cannot shrink to its
# static baseline (5991 MiB charged versus 5936 MiB target).
from contextlib import redirect_stdout
from io import StringIO

def generation_transition_fixture(case='exact', entry='static'):
    rows = {
        # canonical RAM, floor, canonical CPU, live RAM, live CPU, cgroup charge
        'hermes': (1232,1024,850,1232,600,1033),
        'synapse-db': (208,160,150,192,150,188),
        'synapse': (240,192,150,240,150,236),
        'searxng-valkey': (80,64,100,80,100,34),
        'searxng': (240,192,150,224,50,189),
        'qmd': (1072,1024,150,1024,100,71),
        'qmd-indexer': (1088,1024,150,1024,50,11),
        'ollama': (5936,5632,1350,6102,1950,5991),
        'honcho-db': (240,192,150,224,150,219),
        'honcho-redis': (80,64,100,80,100,76),
        'honcho-api': (480,384,150,480,150,466),
        'honcho-deriver': (320,256,150,320,50,271),
    }
    expected = {k:{'name':module.PAIRS[k],'mem':v[0],'floor':v[1],'cpu':v[2]} for k,v in rows.items()}
    live = {k:{'id':'owned-'+k,'mem':v[3],'cpu':v[4],
               'swap':(v[0]+v[3])*module.MIB,'memory_current_mib':v[5],
               'oom':False,'oom_kill':0} for k,v in rows.items()}
    # Exact observed swap totals differ slightly from static quota + live RAM
    # for some roles; adoption must preserve whatever Docker actually reports.
    for k, combined in {'searxng':464,'qmd':2096,'qmd-indexer':2112,
                        'honcho-db':432,'synapse-db':416,'ollama':12038}.items():
        live[k]['swap']=combined*module.MIB
    state = {'POLICY_FINGERPRINT':'5cc28efb960dabb5b0548164cf0891f5a67ac933811ddeddb8807f30aafb2480',
             'BUDGET_MIB':'11222','MEM_MIB':'12468','CPUS':'4',
             'CPU_DOCKER_ENVELOPE_MILLI':'3600','CPU_DIRECTML_RESERVE_MILLI':'0','DIRECTML_SELECTED':'false'}
    old = {'policyFingerprint':'6c221f7caa55f16bebf2863359786715c664194659a1751e373aca8f356ace56',
           'services':{k:{**v,'idle':5,'cpuIdle':5,'up':5} for k,v in live.items()},
           'pending':None,'lastSample':1,'lastUpdate':1,
           'decisionHistory':[{'status':'committed','policyFingerprint':'old'}],
           'directmlCpuTelemetry':{'busy':False}}
    desired = {k:{'name':v['name'],'memory':v['mem']*module.MIB,'cpu':v['cpu']*10**6} for k,v in expected.items()}
    assert sum(v['mem'] for v in live.values()) == 11222
    assert sum(v['mem'] for v in expected.values()) == 11216
    assert sum(v['cpu'] for v in live.values()) == 3600
    assert live['ollama']['memory_current_mib'] > expected['ollama']['mem']
    if case.startswith('combined'):
        live['hermes']['id']='recreated-hermes'
        live['hermes']['cpu']=850
        assert sum(v['cpu'] for v in live.values()) == 3850
        if case in ('combined-memory','combined-memory-interrupt','combined-headroom'):
            live['qmd']['id']='recreated-qmd'
            live['qmd']['mem']=1072
            live['qmd']['cpu']=150
            live['qmd']['swap']=2144*module.MIB
        if case=='combined-foreign':
            live['ollama']['cpu']+=50  # unchanged ID with unproven drift
        if case=='combined-over-cap':
            state['CPU_DOCKER_ENVELOPE_MILLI']='3500'  # prior saved lease no longer fits
    elif case == 'identity': live['ollama']['id']='replacement'
    elif case == 'swap': live['ollama']['swap']+=module.MIB
    elif case == 'drift': live['ollama']['mem']+=1
    elif case == 'legacy': old['services']['ollama'].pop('swap')
    elif case == 'memory-budget': state['BUDGET_MIB']='11221'
    elif case == 'cpu-budget': state['CPU_DOCKER_ENVELOPE_MILLI']='3550'
    elif case == 'floor': expected['ollama']['floor']=6103
    elif case == 'ceiling':
        live['ollama']['cpu']=old['services']['ollama']['cpu']=2450
        live['hermes']['cpu']=old['services']['hermes']['cpu']=100
    elif case == 'compose': desired['ollama']['memory']+=module.MIB
    elif case == 'pending': old['pending']={}
    elif case == 'recovery': old['rebindBudgetRecovery']={}
    elif case == 'duplicate':
        live['hermes']['id']=old['services']['hermes']['id']=live['ollama']['id']
    elif case == 'bad-fingerprint': old['policyFingerprint']='untrusted'
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp); path=root/'data/latticevale/resource-burst-state.json'
        module.write_json(path,old); before=path.read_bytes(); observed=deepcopy(live)
        calls=[0]
        def inspect(*_):
            calls[0]+=1
            result=deepcopy(live)
            if case=='race' and calls[0]>=2: result['ollama']['id']='racing-container'
            return result
        writes=[]
        def fake_run(args, *_args, **_kwargs):
            assert args[:2]==['docker','update'],args
            key=next(k for k,v in live.items() if v['id']==args[-1])
            journal=module.read_json(path)
            assert journal['generationRecovery']['previousFingerprint']==old['policyFingerprint']
            assert journal['pending'] is not None
            if args[2]=='--cpus':
                live[key]['cpu']=round(float(args[3])*1000)
            else:
                assert args[2]=='--memory'
                live[key]['mem']=int(args[3][:-1])
                if '--memory-swap' in args:
                    live[key]['swap']=int(args[args.index('--memory-swap')+1][:-1])
            writes.append((key,args[2]))
            if case in ('combined-interrupt','combined-memory-interrupt','combined-headroom','combined-further-replacement','combined-new-policy','combined-tamper') and len(writes)==1:
                raise module.subprocess.TimeoutExpired('docker update',18)
            return ''
        with (patch.object(module,'load_expected',return_value=(expected,state)),
              patch.object(module,'inspect_containers',side_effect=inspect),
              patch.object(module,'_static_compose_limits',return_value=desired),
              patch.object(module,'override_eligible',return_value=case!='override'),
              patch.object(module,'perform',side_effect=AssertionError('transition must not update Docker')),
              patch.object(module,'_static_update_limit',side_effect=AssertionError('transition must not update Docker')),
              patch.object(module,'run',side_effect=fake_run if case.startswith('combined') else AssertionError('unexpected Docker mutation or request'))):
            if case.startswith('combined'):
                if case=='combined-foreign':
                    assert not module.adopt_compatible_policy_generation(root,expected,state,old)
                    assert not writes and path.read_bytes()==before
                elif case=='combined-over-cap':
                    try: module.adopt_compatible_policy_generation(root,expected,state,old)
                    except RuntimeError as exc: assert 'previous CPU envelope' in str(exc)
                    else: raise AssertionError('over-cap prior vector adopted')
                    assert not writes and path.read_bytes()==before
                else:
                    interrupted=case in ('combined-interrupt','combined-memory-interrupt','combined-headroom','combined-further-replacement','combined-new-policy','combined-tamper')
                    def execute():
                        if entry=='static': return module.reconcile_static_limits(root)
                        if entry=='timer': return module.run_once(root)
                        if entry=='prepare': return module.run_once(root,restore=True,prepare_repair=True)
                        raise AssertionError(entry)
                    if interrupted:
                        try: execute()
                        except module.subprocess.TimeoutExpired: pass
                        else: raise AssertionError('lost response not simulated')
                        assert len(writes)==1
                        journal=module.read_json(path)
                        assert journal['generationRecovery'] and journal['pending']
                        try: module.verify_snapshot(root)
                        except RuntimeError: pass
                        else: raise AssertionError('unfinished combined journal verified')
                        if case=='combined-further-replacement': live['hermes']['id']='another-replacement'
                        elif case=='combined-new-policy': state['POLICY_FINGERPRINT']='f'*64
                        elif case=='combined-tamper':
                            journal['pending']['ollama']['cpu']-=50
                            module.write_json(path,journal)
                        if case=='combined-headroom':
                            retained=path.read_bytes()
                            live['qmd']['memory_current_mib']=1060
                            try: execute()
                            except RuntimeError as exc: assert 'headroom insufficient' in str(exc)
                            else: raise AssertionError('unsafe pending RAM reduction allowed')
                            assert path.read_bytes()==retained
                            assert all(metric!='--memory' for _,metric in writes)
                            live['qmd']['memory_current_mib']=71
                        if case not in ('combined-interrupt','combined-memory-interrupt','combined-headroom'):
                            retained=path.read_bytes()
                            try: execute()
                            except RuntimeError: pass
                            else: raise AssertionError('changed evidence accepted')
                            assert path.read_bytes()==retained and len(writes)==1
                            return
                    assert execute()==0
                    assert module.verify_snapshot(root)
                    record=module.read_json(path)
                    assert record['policyFingerprint']==state['POLICY_FINGERPRINT']
                    assert record['pending'] is None and 'generationRecovery' not in record
                    assert module._same_limits(record['services'],live)
                    assert sum(v['cpu'] for v in live.values())<=3600
                    assert sum(v['mem'] for v in live.values())<=11222
                    assert live['ollama']['mem']==6102 and live['ollama']['swap']==12038*module.MIB
                    if case not in ('combined-memory','combined-memory-interrupt','combined-headroom'):
                        assert writes==[('hermes','--cpus')],writes
                        assert live['hermes']['cpu']==600
                        assert all(live[k]['mem']==observed[k]['mem'] and live[k]['swap']==observed[k]['swap'] for k in live)
                    else:
                        assert ('qmd','--memory') in writes
                        assert live['qmd']['mem']==1024 and live['qmd']['swap']==2096*module.MIB
                    assert record['lastSample']==0 and 'directmlCpuTelemetry' not in record
                    before_repeat=len(writes)
                    assert module.reconcile_static_limits(root)==0
                    assert len(writes)==before_repeat
                return
            if case=='exact':
                if entry=='static': assert module.reconcile_static_limits(root)==0
                elif entry=='timer': assert module.run_once(root)==0
                elif entry=='prepare': assert module.run_once(root,restore=True,prepare_repair=True)==0
                else: raise AssertionError(entry)
                assert module.verify_snapshot(root)
                record=module.read_json(path)
                assert record['policyFingerprint']==state['POLICY_FINGERPRINT']
                assert record['policyTransition']['previousFingerprint']==old['policyFingerprint']
                assert record['pending'] is None and record['lastSample']==0
                assert 'directmlCpuTelemetry' not in record and 'decisionHistory' not in record
                assert all(v['idle']==v['up']==v['cpuIdle']==0 for v in record['services'].values())
                assert module._same_limits(record['services'],observed)
                assert module.reconcile_static_limits(root)==0
                assert module.read_json(path)==record
            elif case in ('pending','recovery','race'):
                try: module.adopt_compatible_policy_generation(root,expected,state,old)
                except RuntimeError: pass
                else: raise AssertionError('unsafe transition accepted: '+case)
                assert path.read_bytes()==before
            elif case=='write-failure':
                with patch.object(module,'write_json',side_effect=PermissionError('atomic write failed')):
                    try: module.adopt_compatible_policy_generation(root,expected,state,old)
                    except PermissionError: pass
                    else: raise AssertionError('write failure ignored')
                assert path.read_bytes()==before
            elif case=='explain':
                stream=StringIO()
                with redirect_stdout(stream): assert module.explain_resources(root,as_json=True)==2
                report=json.loads(stream.getvalue())
                assert report['status']=='unverified-live-limits' and report['reason']=='policy-generation-mismatch'
                assert report['services']['ollama']['canonicalHeadroomMiB']==-55
                assert path.read_bytes()==before
            else:
                assert module.adopt_compatible_policy_generation(root,expected,state,old) is False,case
                assert path.read_bytes()==before
        assert live==observed

for entry in ('static','timer','prepare'):
    generation_transition_fixture(entry=entry)
    generation_transition_fixture('combined',entry=entry)
    generation_transition_fixture('combined-interrupt',entry=entry)
for case in ('combined-memory','combined-memory-interrupt','combined-headroom','combined-foreign','combined-over-cap','combined-further-replacement','combined-new-policy','combined-tamper'):
    generation_transition_fixture(case)
print('PASS combined policy generation and replacement: audited 3850m vector, safe 250m CPU return, RAM/swap preservation, memory recovery, interruption, stale policy, further replacement and target tampering')
for case in ('identity','swap','drift','legacy','memory-budget','cpu-budget','floor','ceiling','compose',
             'pending','recovery','duplicate','bad-fingerprint','override','race','write-failure','explain'):
    generation_transition_fixture(case)

# A stale pending journal is not disposable even when all containers happen
# to be at the current canonical limits; --verify remains strictly read-only.
with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp); p=root/'data/latticevale/resource-burst-state.json'
    cfg={'hermes':{'name':'hermes-agent','mem':1024,'cpu':500,'floor':1024}}
    actual={'hermes':{'id':'owned','mem':1024,'cpu':500,'swap':2048*module.MIB}}
    module.write_json(p,{'policyFingerprint':'a'*64,'services':actual,'pending':{}})
    before=p.read_bytes()
    try: module.safe_state(root,cfg,{'POLICY_FINGERPRINT':'b'*64},actual)
    except RuntimeError as exc: assert 'fingerprint mismatch' in str(exc)
    else: raise AssertionError('stale pending journal accepted as canonical')
    assert p.read_bytes()==before

# Normal, fully stopped owned stack: timer tick stays quiet. Partial or
# explicitly requested audits must still expose the underlying failure.
for flags, rc, quiet in (([],0,True),(['--verify'],2,False),(['--explain-json'],2,False)):
    from contextlib import redirect_stderr
    err=StringIO()
    with patch.object(sys,'argv',['resource-burst-controller.py',*flags]), \
         patch.object(module,'run_once',side_effect=module.SelectedStackStopped('all selected managed containers are not running')), \
         patch.object(module,'verify_snapshot',side_effect=module.SelectedStackStopped('all selected managed containers are not running')), \
         patch.object(module,'explain_resources',side_effect=module.SelectedStackStopped('all selected managed containers are not running')), \
         redirect_stderr(err):
        assert module.main()==rc
    assert (not err.getvalue())==quiet
print('PASS Dec 16 policy generation transition: audited 12-role vector, exact swap and identity proof, budget/floor/ceiling/override gates, journal preservation, read-only diagnostics, race/atomic failure and quiet stopped timer')

# Execute the real bootstrap exit-handler functions in a temporary shell,
# mocking only systemd and the bounded user-context verification commands.
# No actual system unit, root command or application container is changed.
import subprocess
boot = (ROOT/'linux/bootstrap.sh').read_text()
cleanup_code = boot[boot.index('resource_timer_unit_matches() {'):boot.index("trap 'bootstrap_cleanup \"$?\"' EXIT")]
for case in ('restore','bad-policy','bad-lease','wrong-unit','dropin','unknown-unit','inactive','success','start-failure'):
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp)
        for n in ('resource-burst-controller.py','runtime-policy.py','options','hardware'): (root/n).touch()
        script=r'''
set -Eeuo pipefail
stack_dir="$1"; user_home="$1"; linux_user=tester; scenario="$2"
tmp_options="$stack_dir/options"; tmp_windows_hardware="$stack_dir/hardware"
burst_timer_was_active=true; burst_timer_suspended=true
[[ "$scenario" != inactive ]] || burst_timer_was_active=false
systemctl() {
  case "$1" in
    show)
      case "$3" in
        User) echo tester ;;
        WorkingDirectory) echo "$stack_dir" ;;
        FragmentPath) echo "/etc/systemd/system/$5" ;;
        DropInPaths) if [[ "$scenario" == unknown-unit ]]; then return 1; elif [[ "$scenario" == dropin ]]; then echo /custom.conf; fi ;;
        Unit) if [[ "$scenario" == wrong-unit ]]; then echo other.service; else echo latticevale-resource-burst.service; fi ;;
        *) return 1 ;;
      esac ;;
    start) echo started >> "$stack_dir/actions"; [[ "$scenario" != start-failure ]] ;;
    is-active) return 0 ;;
    *) return 1 ;;
  esac
}
grep() { return 0; }
timeout() {
  case "$*" in
    *runtime-policy.py*) echo policy >> "$stack_dir/actions"; [[ "$scenario" != bad-policy ]] ;;
    *resource-burst-controller.py*) echo lease >> "$stack_dir/actions"; [[ "$scenario" != bad-lease ]] ;;
    *) return 1 ;;
  esac
}
'''+cleanup_code+r'''
trap 'bootstrap_cleanup "$?"' EXIT
if [[ "$scenario" == success ]]; then exit 0; fi
exit 17
'''
        result=subprocess.run(['bash','-c',script,'fixture',str(root),case],capture_output=True,text=True,timeout=10)
        assert result.returncode==(0 if case=='success' else 17),(case,result.stderr,result.returncode)
        actions=(root/'actions').read_text().splitlines() if (root/'actions').exists() else []
        if case=='restore':
            assert actions==['policy','lease','started'] and 'timer restored' in result.stderr
        elif case=='bad-policy': assert actions==['policy'] and 'remains suspended' in result.stderr
        elif case=='bad-lease': assert actions==['policy','lease'] and 'remains suspended' in result.stderr
        elif case=='start-failure': assert actions==['policy','lease','started'] and 'remains suspended' in result.stderr
        else: assert actions==[],(case,actions,result.stderr)
        assert not (root/'options').exists() and not (root/'hardware').exists()
print('PASS bootstrap failure recovery: exact unit identity, canonical policy and lease verification, previous activity and original exit code')

# Exercise the actual resource-stage failure detail, ERR trap and Windows probe
# payload rather than asserting only that diagnostic strings exist.
import datetime
import re
import subprocess

config_text=(STACK/'configure-stack.sh').read_text()
log_branch=config_text[config_text.index('if [[ "$(opt_bool containerResourceLimits)" == true ]]; then\n  local resource_output'):config_text.index('verify_live_resource_policy_limits || {',config_text.index('  local resource_output'))]
error_start=config_text.index('on_error() {')
error_fn=config_text[error_start:config_text.index('\n}',error_start)+2]
harness=r'''set -Eeuo pipefail
CURRENT_STAGE=reconcile
CURRENT_OPERATION=resource-reconciliation
CURRENT_FAILURE_DETAIL=
OPERATION_STARTED=$SECONDS
LV_INSTALLER_STATE_ACTIVE=true
opt_bool() { echo true; }
python3() {
    echo 'unrelated interactive message'
    echo 'Resource-policy transition not adopted: hermes: unchanged identity has unexplained resource/swap drift' >&2
    echo 'Static Docker resource reconciliation failed: ollama: insufficient memory headroom' >&2
    return 2
}
state_mark() { printf '%s\n' "$1|$2|$3"; }
''' + error_fn + '\ntrap \'on_error "$?" "$LINENO" "${FUNCNAME[0]:-main}"\' ERR\nresource_stage() {\n' + log_branch + '\n}\nresource_stage\n'
result=subprocess.run(['bash','-c',harness],capture_output=True,text=True,timeout=10)
assert result.returncode==1,(result.returncode,result.stderr)
assert 'reconcile|broken|operation=resource-reconciliation' in result.stdout
assert 'cause=Resource-policy transition not adopted: hermes:' in result.stdout
assert 'Static Docker resource reconciliation failed: ollama:' in result.stdout
assert 'unrelated interactive message' not in result.stdout

installer=(ROOT/'Install-LatticeVale.ps1').read_text()
probe=re.search(r"(?ms)^\s*\$failureProbe = @'\n(.*?)\n'@",installer).group(1)
assert "Get-SafeDiagnosticExcerpt $linuxFailure.Text 650" in installer
assert "Invoke-WslDirectCapture $DistroName $linuxUser 'python3'" in installer
with tempfile.TemporaryDirectory() as tmp:
    failure_path=Path(tmp)/'.installer-state.json'
    instant=datetime.datetime.now(datetime.timezone.utc)
    data={'status':'failed','lastStartedAt':instant.isoformat(),
          'lastErrorStage':'reconcile','lastError':'operation=resource-reconciliation; cause=memory headroom',
          'unrelated':'secret should not appear'}
    failure_path.write_text(json.dumps(data))
    def collect(stamp):
        return subprocess.run([sys.executable,'-I','-B','-c',probe,str(failure_path),str(stamp)],
                              capture_output=True,text=True,timeout=10)
    result=collect(instant.timestamp())
    assert result.returncode==0 and 'cause=memory headroom' in result.stdout
    assert 'secret should not appear' not in result.stdout
    assert collect(instant.timestamp()+60).returncode==2
    data['status']='complete';failure_path.write_text(json.dumps(data))
    assert collect(instant.timestamp()).returncode==2
    failure_path.unlink();failure_path.symlink_to(Path(tmp)/'missing')
    assert collect(instant.timestamp()).returncode==2
print('PASS bounded Linux failure metadata, stale-state refusal, selected fields and interactive transcript exclusion')

# 14.7.4: equal saved/live state is not a proof of policy admission.
with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp); path=root/'data/latticevale/resource-burst-state.json'
    expected={'hermes':{'name':'hermes-agent','mem':1024,'floor':768,'cpu':500},
              'ollama':{'name':'hermes-ollama','mem':2048,'floor':1536,'cpu':1000}}
    state={'POLICY_FINGERPRINT':'a'*64,'BUDGET_MIB':'3072','MEM_MIB':'4096','CPUS':'2',
           'CPU_DOCKER_ENVELOPE_MILLI':'1500','CPU_DIRECTML_RESERVE_MILLI':'0','DIRECTML_SELECTED':'false'}
    valid={k:{'id':'owned-'+k,'mem':v['mem'],'cpu':v['cpu'],'swap':2*v['mem']*module.MIB,'memory_current_mib':128} for k,v in expected.items()}
    for name, changes in [('valid',{}),('memory-budget',{'mem':1152}),('cpu-budget',{'cpu':550}),('floor',{'mem':767}),('swap',{'swap':1}),('ceiling',{'cpu':1500})]:
        actual=deepcopy(valid); actual['hermes'].update(changes)
        module.write_json(path,{'policyFingerprint':state['POLICY_FINGERPRINT'],'services':actual,'pending':None})
        with patch.object(module,'load_expected',return_value=(expected,state)), patch.object(module,'inspect_containers',return_value=actual):
            if name=='valid': assert module.verify_snapshot(root)
            else:
                try: module.verify_snapshot(root)
                except RuntimeError: pass
                else: raise AssertionError('matching invalid vector verified: '+name)
    actual=deepcopy(valid); actual['hermes']['cpu']=650; actual['hermes']['mem']=1152
    desired={k:{'name':v['name'],'memory':v['mem']*module.MIB,'cpu':v['cpu']*10**6} for k,v in expected.items()}
    def observe(*args): return deepcopy(actual)
    def update(args,*unused,**kwargs):
        key=next(k for k,v in actual.items() if v['id']==args[-1]); assert args[:2]==['docker','update']
        if args[2]=='--cpus': actual[key]['cpu']=round(float(args[3])*1000)
        else:
            assert args[2]=='--memory'; actual[key]['mem']=int(args[3][:-1]); actual[key]['swap']=int(args[args.index('--memory-swap')+1][:-1])
        return ''
    old={'policyFingerprint':'b'*64,'services':deepcopy(actual),'pending':None}
    module.write_json(path,old)
    with patch.object(module,'load_expected',return_value=(expected,state)), patch.object(module,'inspect_containers',side_effect=observe), patch.object(module,'_static_compose_limits',return_value=desired), patch.object(module,'override_eligible',return_value=True), patch.object(module,'run',side_effect=update):
        assert module.adopt_compatible_policy_generation(root,expected,state,old)
        assert module.verify_snapshot(root)
        assert actual['hermes']['cpu']==500 and actual['hermes']['mem']==1024
        assert actual['hermes']['swap']==valid['hermes']['swap']-128*module.MIB
        assert module.read_json(path)['pending'] is None
print('PASS 14.7.4 independent resource-vector constraints and journaled unchanged-topology reduction')

# Independent portable admission matrix (synthetic canonical allocations, not GPU execution).
from itertools import product
qualified=refused=recovered=0
variants=[(False,False,False,False,False),(True,False,False,True,False),
          (False,True,True,False,False),(False,False,False,True,True),(True,True,True,True,True)]
for cpus,ram,accel,dml,selection in product((1,2,4,8,16,32),(4096,8192,16384,32768,65536),('cpu','vulkan','nvidia','amd'),(False,True),variants):
    flags=dict(zip(('matrix','searxng','qmd','ollama','honcho'),selection))
    args=dict(flags,hermes_floor=1024,ollama_floor=2048 if flags['ollama'] else 0)
    budget=host_memory_budget(ram,accel,flags['ollama'],dml)['containerBudgetMiB']
    envelope=cpu_envelope_plan(cpus,dml)
    try:
        mem=service_memory_plan(budget,**args)
        meta=resource_burst_metadata(budget,**args)
        cpu=cpu_quota_plan(cpus,1,3,accel,**flags,directml_selected=dml)
    except ValueError:
        refused+=1; continue
    state={'BUDGET_MIB':str(budget),'MEM_MIB':str(ram),'CPUS':str(cpus),'CPU_DOCKER_ENVELOPE_MILLI':str(envelope['dockerEnvelopeMilli']),
           'CPU_DIRECTML_RESERVE_MILLI':str(envelope['directmlReserveMilli']),'DIRECTML_SELECTED':str(dml).lower()}
    expected={k:{'name':module.PAIRS[k],'mem':v,'floor':meta[k]['memoryFloorMiB'],'cpu':cpu[k]} for k,v in mem.items()}
    actual={k:{'id':'owned-'+k,'mem':v,'cpu':cpu[k],'swap':2*v*module.MIB,'memory_current_mib':0} for k,v in mem.items()}
    module.validate_resource_vector(expected,state,actual,{})
    qualified+=1
    # Simulate an authenticated above-baseline CPU allocation, only where a
    # full 50m quantum fits the per-service cap. Existing envelope remains fixed.
    for k in sorted(expected):
        if actual[k]['cpu']+50<=module.cpu_service_ceiling(k,cpu[k],cpus):
            actual[k]['cpu']+=50
            goal=module._generation_reduction_plan(expected,state,actual)
            module.validate_resource_vector(expected,state,{n:{**actual[n],**goal[n]} for n in actual},{})
            assert all(goal[n]['mem']==actual[n]['mem'] and goal[n]['swap']==actual[n]['swap'] for n in actual)
            recovered+=1;break
assert qualified+refused==1200 and recovered>0
print(f'PASS portable 1200-case matrix: admitted={qualified}; rejected by canonical qualification={refused}; verified decrease-only CPU scenarios={recovered}')
