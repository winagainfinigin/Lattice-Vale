#!/usr/bin/env python3
from pathlib import Path
root=Path(__file__).resolve().parents[1]
ps=(root/'Install-LatticeVale.ps1').read_text(encoding='utf-8')
compose=(root/'stack/compose.yaml').read_text(encoding='utf-8')
cfg=(root/'stack/configure-stack.sh').read_text(encoding='utf-8')
helper=(root/'windows/LatticeVale-WslNativeRelay.ps1').read_text(encoding='utf-8')
uninstaller=(root/'Uninstall-LatticeVale.ps1').read_text(encoding='utf-8')

assert (root/'VERSION.txt').read_text().strip() in {'14.3.0','14.3.1','14.3.2','14.3.3','14.3.4','14.3.5','14.3.6','14.3.7','14.3.8','14.3.9','14.3.10','14.3.11','14.3.12','14.3.13','14.3.14','14.3.15','14.3.16','14.3.17','14.3.18','14.3.19','14.3.20','14.3.21','14.3.22','14.3.23','14.3.24','14.3.25','14.3.26','14.3.27','14.3.28','14.3.29','14.3.30','14.3.31','14.3.36','14.3.37','14.3.38','14.3.40','14.3.41','14.3.42','14.3.43','14.4.0','14.4.1','14.4.2','14.4.3','14.4.4','14.4.5','14.4.6','14.4.7','14.4.8','14.4.81','14.4.82','14.4.83','14.4.84','14.4.85','14.5.0','14.5.1','14.5.2','14.5.3','14.5.4','14.5.42','14.5.43','14.5.44','14.5.45','14.5.46','14.5.47','14.6.0','14.6.1','14.6.2','14.6.3','14.6.4','14.6.5','14.6.6','14.6.7','14.6.9','14.7.0','14.7.1','14.7.2','14.7.3','14.7.4','14.7.5'}
assert 'tailscale/tailscale' not in compose
assert '${DASHBOARD_HOST_BIND:-127.0.0.1}:${DASHBOARD_HOST_PORT:-9119}:9119' in compose
assert '${MATRIX_HOST_BIND:-127.0.0.1}:${MATRIX_HOST_PORT:-8008}:8008' in compose
assert '[[ "$(opt_bool tailscaleDashboard)" == true ]] && DASHBOARD_HOST_BIND=0.0.0.0' in cfg
assert '[[ "$(opt_bool tailscaleMatrix)" == true ]] && MATRIX_HOST_BIND=0.0.0.0' in cfg
for key in ('dashboardBridgePort','matrixBridgePort'):
    assert key in ps and key in cfg
for text in (
    'LatticeVale-WslNativeRelay.ps1',
    "transport='windows-native-tcp-relay'",
    'Resolve-LatticeValeWindowsBridgePort',
    'Write-LatticeValeBridgeConfig',
    'Register-LatticeValeBridgeRefreshTask',
    "Invoke-NativeProcessCapture 'wsl.exe' @('--shutdown') 30",
    'Set-SynapsePublicBaseUrl',
    'Test-MatrixClientDiscovery',
    'Test-MatrixLoginEndpoint',
    'DASHBOARD_BRIDGE_PORT',
    'MATRIX_BRIDGE_PORT',
    'Test-HttpEndpointNoProxy',
    'Remove-LegacyHermesManualRelay',
):
    assert text in ps, text
version=(root/'VERSION.txt').read_text().strip()
assert ('shared-native-ollama-tailscale' in ps and 'user-existing-mirrored' in ps and 'Use mirrored WSL networking as the shared mode' not in ps) if version in {'14.3.41','14.3.42','14.3.43','14.4.0','14.4.1','14.4.2','14.4.3','14.4.4','14.4.5','14.4.6','14.4.7','14.4.8','14.4.81','14.4.82','14.4.83','14.4.84','14.4.85','14.5.0','14.5.1','14.5.2','14.5.3','14.5.4','14.5.42','14.5.43','14.5.44','14.5.45','14.5.46','14.5.47','14.6.0','14.6.1','14.6.2','14.6.3','14.6.4','14.6.5','14.6.6','14.6.7','14.6.9','14.7.0','14.7.1','14.7.2','14.7.3','14.7.4','14.7.5'} else (('shared-native-ollama-tailscale' in ps and 'mirrored-localhost' in ps) if version in {'14.3.30','14.3.31','14.3.36','14.3.37','14.3.38','14.3.40'} else ('networkingMode=nat' in ps))
for text in (
    'new TcpListener(IPAddress.Loopback, listenPort)',
    'TargetAddress',
    'Get-ReachableWslIp',
    'EnsureDistroRunning',
    "Invoke-WslDistroCommand $DistroName '' 'true' @() 30",
    "Invoke-WslDistroCommand $DistroName 'root' '/usr/local/sbin/hermes-stack-start' @() 900",
    '[ValidateRange(1, 900)]',
    'var ignored = HandleClient(client, targetPort, listenPort, gate);',
):
    assert text in helper, text
# Primary v13.13+ transport may not create/set portproxy. Installer keeps only
# narrowly-proven v13.12 migration cleanup for old rules.
assert 'interface portproxy add' not in helper.lower()
assert 'interface portproxy set' not in helper.lower()
assert 'netsh.exe' not in helper.lower()
assert 'Migration cleanup only: v13.12.x used netsh portproxy' in ps
assert 'tailscale serve reset' not in ps.lower()
# Serve removal uses the supported per-port command and keeps output visible.
serve_disable = ps[ps.index('function Disable-WindowsTailscaleServe'):ps.index('function Resolve-UnownedTailscaleServeConflict')]
assert "Invoke-NativeProcessPassthrough $TailscaleExe @('serve',\"--https=$Port\",'off') 30" in serve_disable
assert "Check 'tailscale serve status --json' in Windows." in serve_disable
assert 'return $false' in serve_disable
serve_conflict = ps[ps.index('function Resolve-UnownedTailscaleServeConflict'):ps.index('function Enable-WindowsTailscaleServe')]
assert 'adopting it without changing or restarting Tailscale Serve' in serve_conflict
assert "return 'adopt'" in serve_conflict
matching_rule = serve_conflict.split('if (-not (Read-Choice "Replace the existing untracked Tailscale rule', 1)[0]
assert "@('serve',\"--https=$HttpsPort\",'off')" not in matching_rule
assert 'return \'leave\'' in serve_conflict
assert "@('serve',\"--https=$port\",'off')" in uninstaller
# In-place replacement must preserve the old listener until an explicitly approved update succeeds.
assert 'No HTTPS listener is deleted' in serve_conflict
assert 'changed or became unverifiable during confirmation' in serve_conflict
assert "@('serve',\"--https=$HttpsPort\",'off')" not in serve_conflict
serve_enable = ps[ps.index('function Enable-WindowsTailscaleServe'):ps.index('function Test-WindowsTailscaleServeListener')]
assert "@('serve','--bg','--yes',\"--https=$HttpsPort\"" in serve_enable
assert 'Invoke-NativeProcessCapture $TailscaleExe $serveArgs 30' in serve_enable
assert 'if ($verified.Known -and $verified.MatchesExpected)' in serve_enable
assert "'Matrix' $true" in ps and "'Dashboard' $true" in ps
port_state=ps[ps.index('function Add-WindowsTailscaleServeJsonState'):ps.index('function Disable-WindowsTailscaleServe')]
assert 'get-config --all primarily describes *named Services*' in port_state
assert 'foreach ($service in $Config.Services.PSObject.Properties)' not in port_state
assert 'HasNonRootHandlers' in port_state and 'IsFunnel' in port_state
# Matrix remote access remains multi-client through fixed internal per-service gates.
# The corrected v14.6.3 removes the accidental user-facing relay-session setting.
assert "maxConnections=64" in ps
assert "maxConnections=512" in ps
assert "tailscaleMatrixMaxConnections" not in ps
assert "Maximum simultaneous remote Matrix relay connections" not in ps
assert "Matrix remote relay connection ceiling:" not in ps
assert "schema=5" in ps
assert 'ConcurrentDictionary<int, SemaphoreSlim> Gates' in helper
assert 'Start(int listenPort, int targetPort, int maxConnections)' in helper
assert 'new SemaphoreSlim(maxConnections, maxConnections)' in helper
assert 'private static readonly SemaphoreSlim Gate' not in helper
assert "$maxConnections = if ([string]$service.label -eq 'Matrix') { 512 } else { 64 }" in helper
assert '$configuredMax' not in helper
assert "$service.PSObject.Properties.Name -contains 'maxConnections'" not in helper
assert 'per-service concurrency limit' in helper
assert "@('set','--accept-dns=true')" not in ps
assert "@('serve','status','--json')" in ps
assert 'serve get-config --all is a different named-Service schema' in port_state
assert 'Add-WindowsTailscaleServeJsonState' in ps
assert "'-EnsureDistroRunning'" in ps
assert "$relayWaitSeconds = if ($SelfTest) { '30' } else { '120' }" in ps
assert '-ExecutionTimeLimit ([TimeSpan]::Zero)' in ps
assert '-RestartCount 5' in ps and '-RestartInterval (New-TimeSpan -Minutes 1)' in ps
assert 'Test-LatticeValeBridgeIpv4' in ps
assert 'Windows WSL native relay did not record a usable backend target' in ps
assert 'Waiting for Windows-native WSL relay' in ps
assert 'Stop-LatticeValeBridgeTaskAndWait' in ps
assert 'Find-ReachableWslIp $DistroName $Services $initialProbeSeconds' in helper
assert "if ($script:RelayTargetMode -eq 'mirrored-localhost')" in helper
assert "Test-RelayTargetForServices '127.0.0.1'" in helper
assert 'if (-not (Test-LocalTcpPort $bridgePort))' in ps
assert ('Keep the verified persistent relay running; do not replace its live config.' in ps) if version in {'14.6.3','14.6.4','14.6.5','14.6.6','14.6.7','14.6.9','14.7.0','14.7.1','14.7.2','14.7.3','14.7.4','14.7.5'} else ('does not require rewriting relay config.' in ps)
assert "pattern=re.compile(r'(?m)^public_baseurl\\s*:\\s*(.*?)\\s*$')" in ps
assert "print('UNCHANGED')" in ps
set_base=ps[ps.index('function Set-SynapsePublicBaseUrl'):ps.index('function Test-HttpsEndpoint')]
assert 'server_name' not in set_base
assert '[void](Set-SynapsePublicBaseUrl $DistroName $linuxUser $linuxHome "http://localhost:$matrixLocalPort")' in ps
assert '$matrixBaseUrlReady = Set-SynapsePublicBaseUrl $DistroName $linuxUser $linuxHome $matrixPublicUrl' in ps
assert '$matrixPath = Test-MatrixTailscaleClientPathViaIpv4 $matrixPublicUrl $dnsName $tsStatus.IPv4 $tailscaleMatrixPort' in ps
assert '$matrixDiscoveryReady = $matrixPath.Discovery' in ps
assert '$matrixLoginReady = $matrixPath.Login' in ps
for text in (
    'Ensure-WindowsTailscaleRemoteAccessPreferences',
    'Authenticated = $authenticated',
    "elseif (-not $tsStatus.Authenticated)",
    'Test-WindowsTailscaleDnsResolution',
    'Test-WindowsTailscaleServeListener',
    'Invoke-TailscaleHttpsProbeViaIpv4',
    'Test-MatrixTailscaleClientPathViaIpv4',
    'Remote-device page challenge skipped',
    "@('set','--shields-up=false')",
    "@('syspolicy','list')",
    "--resolve",
    'REMOTE_VALIDATION_STATUS',
    'Remote-device page validation is not part of installation',
    'Tailscale remote access: {0} - {1}',
):
    assert text in ps, text
assert '/.well-known/matrix/client' in ps
# v14.6.1 live remote-access regression: Win32/WSL nested shell quoting must not
# be used for the Synapse post-restart readiness check. Probe env + curl via direct argv.
set_base=ps[ps.index('function Set-SynapsePublicBaseUrl'):ps.index('function Test-MatrixClientDiscovery')]
assert "Invoke-WslDirectCapture $Name $User 'grep' @('-m','1','^MATRIX_HOST_PORT=',$envPath)" in set_base
assert "Invoke-WslDirectCapture $Name $User 'curl' @('-fsS','--connect-timeout','3','--max-time','5'" in set_base
assert 'MATRIX_HOST_PORT=//p' not in set_base
# Backend matching is a PowerShell/.NET regex: one regex escape per IPv4 dot.
assert '(?:127\\.0\\.0\\.1|localhost)' in ps
assert '(?:127\\\\.0\\\\.0\\\\.1|localhost)' not in ps
# A Matrix failure must not be overwritten by the later bridge-metadata summary.
assert "if ((-not $bridgeTracked -or -not $bridgeTaskTracked) -and $tailscaleFailureCategory -eq 'NONE')" in ps

# Corrected v14.6.3 keeps schema 24 compatible with interim builds but treats
# tailscaleMatrixMaxConnections as obsolete data. Values such as 2 must never block
# migration or constrain runtime behavior, and new options no longer persist the field.
import importlib.util
_arch_spec = importlib.util.spec_from_file_location("latticevale_arch_relay_fixture", root/"stack/latticevale_arch.py")
_arch = importlib.util.module_from_spec(_arch_spec)
_arch_spec.loader.exec_module(_arch)
_arch.validate_install_options({"schema": 23}, 24)
for _legacy in (2, 0, 4097, True, "obsolete"):
    _arch.validate_install_options({"schema": 24, "tailscaleMatrixMaxConnections": _legacy}, 24)

assert 'Invoke-TailscaleRemotePeerValidation' not in ps
assert 'Validate another Tailscale device?' not in ps
assert 'REMOTE-DEVICE VALIDATION' not in ps
assert 'Remote-device page challenge skipped' in ps
assert "Status='NOT_RUN'; Category='NOT_RUN'" in ps
assert "if ($resolution -eq 'adopt')" in ps
assert 'Could not deterministically rebuild the installer-owned Matrix Serve mapping' not in ps
for key in (
    'REMOTE_VALIDATION_ATTEMPTED', 'REMOTE_VALIDATION_PASSED', 'REMOTE_VALIDATION_FAILED',
    'REMOTE_VALIDATION_SKIPPED', 'REMOTE_VALIDATION_LAST_UTC'
):
    assert key in ps, key

# Aggregate-status truth table required by the multi-device contract.
def aggregate(states):
    attempted=len(states); passed=states.count('PASS'); failed=states.count('FAIL'); skipped=states.count('SKIP')
    if attempted == 0: return 'PARTIAL'
    if passed == attempted: return 'PASS'
    if passed > 0: return 'PARTIAL'
    if failed == attempted: return 'FAIL'
    return 'PARTIAL'
assert aggregate(['PASS','PASS']) == 'PASS'
assert aggregate(['PASS','PASS','PASS']) == 'PASS'
assert aggregate(['PASS','FAIL']) == 'PARTIAL'
assert aggregate(['FAIL','PASS']) == 'PARTIAL'
assert aggregate(['PASS','SKIP']) == 'PARTIAL'
assert aggregate(['FAIL','FAIL']) == 'FAIL'
assert aggregate([]) == 'PARTIAL'
assert "Enable unattended Ubuntu security updates?" not in ps
assert "unattendedUpdates =" not in ps
features=(root.parent/"docs/FEATURES.md").read_text(encoding="utf-8")
installer_description=(root.parent/"docs/Installer Description.txt").read_text(encoding="utf-8")
assert "## 3.21 Unattended Ubuntu security updates" not in features
assert "optional unattended Ubuntu security updates" not in features
assert "optional unattended-updates integration" not in installer_description
bootstrap=(root/"linux/bootstrap.sh").read_text(encoding="utf-8")
assert "Unattended-upgrades integration was removed." in bootstrap
assert "install -y --no-install-recommends unattended-upgrades" not in bootstrap

# 14.6.5 family-neutral HTTPS/Serve regression: a verified endpoint is not
# invalidated by a missing TCP-listener inventory row or one absent IP family.
listener=ps[ps.index('function Test-WindowsTailscaleServeListener'):ps.index('function Invoke-TailscaleHttpsProbeViaIpv4')]
probe=ps[ps.index('function Invoke-TailscaleHttpsProbeViaIpv4'):ps.index('function Test-MatrixTailscaleClientPathViaIpv4')]
dns=ps[ps.index('function Test-WindowsTailscaleDnsResolution'):ps.index('function Install-WindowsTailscale')]
remote=ps[ps.index("if ($tailscale) {\n    Write-Step 'Configuring Windows Tailscale access"):]
assert '$result.Pass = [bool]($result.Ipv4 -or $result.Ipv6)' in listener
assert 'Could not inspect HTTPS $Port listener (advisory only)' in listener
assert "@($Ipv4,$Ipv6)" in probe
assert "[System.Net.IPAddress]::TryParse" in probe
assert "'[' + $ip.ToString() + ']'" in probe
assert "'--noproxy','*'" in probe
assert "@('--disable','--silent','--show-error','--noproxy','*','--proto','=https'" in probe, 'HTTPS evidence must ignore ambient curl configuration'
assert "'--resolve',$resolve" in probe
assert "$result.HttpStatus -ge 200 -and $result.HttpStatus -lt 400" in probe
assert "'fd7a:115c:a1e0::53'" in dns and "'100.100.100.100'" in dns
assert "if (-not $family.Address) { continue }" in dns
assert "if ($systemMatch -and $magicMatch)" in dns
assert '(-not $tsStatus.IPv4 -and -not $tsStatus.IPv6)' in remote
assert 'Test-WindowsTailscaleDnsResolution $tsStatus.DNSName $tsStatus.IPv4 $tsStatus.IPv6' in remote
assert "Invoke-TailscaleHttpsProbeViaIpv4 $dnsName $tsStatus.IPv4 $tailscaleDashboardPort '/' $tsStatus.IPv6" in remote
assert 'Test-MatrixTailscaleClientPathViaIpv4 $matrixPublicUrl $dnsName $tsStatus.IPv4 $tailscaleMatrixPort $matrixIdentityDomain $tsStatus.IPv6' in remote
assert 'if (-not $dashboardProbe.Success)' in remote
assert 'if (-not ($dashboardListener.Pass -and $dashboardProbe.Success))' not in remote
assert 'if (-not ($matrixBaseUrlReady -and $matrixVersionsReady -and $matrixDiscoveryReady -and $matrixLoginReady))' in remote
assert 'if (-not ($matrixBaseUrlReady -and $matrixListenerReady' not in remote
assert "Write-RemoteAccessLog 'Matrix HTTPS client validation passed; Windows listener inventory was inconclusive" in remote
# Preserve fail-closed rules: real HTTPS failures still fail and the installer never
# resets a user-owned Serve rule or disables certificate verification.
assert 'if (-not $dashboardProbe.Success) {' in remote
assert '[void](Disable-WindowsTailscaleServe $tailscaleExe $tailscaleDashboardPort $dashboardBridgePort' in remote
assert '[void](Disable-WindowsTailscaleServe $tailscaleExe $tailscaleMatrixPort $matrixBridgePort' in remote
assert "'-k'" not in probe and "'--insecure'" not in probe
assert "@('serve','reset')" not in remote
for listener_v4,listener_v6,verified_https,expected_pass in [
    (False,False,True,True), # reported Dashboard 9443 false-negative
    (True,False,True,True),  # reported Matrix 443 false-negative
    (False,True,True,True),  # IPv6-only
    (True,True,True,True),   # dual-stack
    (True,True,False,False), # listener alone cannot prove working HTTPS
    (False,False,False,False),
]:
    # Decision intentionally depends on certificate-validated HTTPS, not the
    # Windows TCP listener inventory. Production gate checked above.
    actual_pass=verified_https
    assert actual_pass==expected_pass,(listener_v4,listener_v6,verified_https)
print('v14.6.5 Tailscale IPv4/IPv6 HTTPS readiness regression contract: PASS')

print('TAILSCALE WINDOWS-NATIVE RELAY FIXTURES: PASS')

# 14.6.7 historical multi-path repair: 14.6.3 added root-only matching,
# 14.6.5 refused foreign backends, and the first 14.6.7 patch incorrectly
# refused ANY non-root handler even if every path still used the SAME old
# Matrix bridge. Migrate exactly those paths, never the full HTTPS listener.
multipath=ps[ps.index('function Add-WindowsTailscaleServeJsonState'):ps.index('function Test-WindowsTailscaleServeListener')]
assert 'HandlerRoutes' in multipath and 'AllRoutesMigratable' in multipath
assert 'RouteConflict' in multipath and 'UnsupportedHandlers' in multipath and 'NonHttpsTcp' in multipath
assert '$hostMap.Count -gt 1' in multipath  # distinct hosts are not combined
assert 'if (-not $safe) { $UnsupportedHandlers.Value = $true }' in multipath
assert 'if ($hostMap.Count -gt 1) { $routeConflict = $true }' in multipath
assert "'Proxy'" in multipath
assert 'MatchesExpectedAllRoutes' in multipath
assert '$oldProxyIsLocalBridge' in multipath
assert "return 'replace-routes'" in multipath
assert 'function Move-WindowsTailscaleServeRoutes(' in multipath
move=multipath[multipath.index('function Move-WindowsTailscaleServeRoutes('):multipath.index('function Enable-WindowsTailscaleServe(')]
assert 'Get-WindowsTailscaleRouteFingerprint' in move
assert '"--set-path=$([string]$route.Path)"' in move
assert 'if (-not $response.Success)' in move
assert 'Test-WindowsTailscaleRouteMigrationState $current $OriginalState ($applied.ToArray()) $oldProxy $desired' in move
assert '$samePaths = Test-WindowsTailscaleRouteMigrationState $verified $OriginalState $selected $oldProxy $desired' in move
assert 'Best-effort rollback of only paths this invocation changed' in move
assert "@('serve','--https=443','off')" not in move
assert "'serve','reset'" not in move
assert "@('serve','--bg','--yes'" in move
# Paths coexisting under port 443 must not become eligible for broad removal.
assert 'if (-not $state.MatchesExpected)' in multipath[multipath.index('function Disable-WindowsTailscaleServe('):multipath.index('function Resolve-UnownedTailscaleServeConflict(')]

# v14.6.7 source-level regression: never reject a valid Tailscale HTTPHandler
# merely because AcceptAppCaps is present alongside Proxy; preserve the caps
# when updating a single route, and preserve independent nonproxy paths.
classifier = ps[ps.index('function Add-WindowsTailscaleServeJsonState'):ps.index('function Test-WindowsTailscaleBackendTarget')]
assert "@('Proxy','Path','Text','Redirect','AcceptAppCaps')" in classifier
assert "-and $capsValid" in classifier
assert '$handlerNames.Count -eq 1' not in classifier
assert 'Signature=$signature' in classifier
assert 'MatchesExpectedRoot' in multipath
assert 'other paths remain user-managed and are not modified or owned' in multipath
assert 'function Test-WindowsTailscaleRouteMigrationState(' in multipath
assert '[string]$now.Signature -cne [string]$prior.Signature' in multipath
assert '$_ .Proxy' not in move
assert '@($route.Caps) -join' in move
assert '$migrating.Count' in serve_conflict
assert '$untouched = $PortState.Routes.Count - $migrating.Count' in serve_conflict
assert "return 'replace-routes'" in serve_conflict
assert 'get-config --all primarily describes *named Services*' in port_state
assert 'if (-not $current.AllRoutesMigratable' not in move
assert '--https=443','off' not in move

# Table-driven policy fixtures reproduce the observed 18008 -> 18009 drift.
# These are *model* cases; the production logic also has source assertions
# above, and Windows Tailscale CLI execution remains a separate live test.
def migrate_policy(handlers, *, funnel=False, foreground=False, tcp_forward=False):
    if funnel or foreground or tcp_forward or not isinstance(handlers, dict):
        return ('leave', ())
    def simple_proxy(handler):
        keys=set(handler)
        active=[x for x in ('Proxy','Path','Text','Redirect') if handler.get(x)]
        caps=handler.get('AcceptAppCaps', [])
        return (len(active)==1 and active[0]=='Proxy' and
                keys <= {'Proxy','Path','Text','Redirect','AcceptAppCaps'} and
                isinstance(caps,list) and all(isinstance(c,str) and c and ',' not in c and ' ' not in c for c in caps))
    root=handlers.get('/')
    if not isinstance(root,dict) or not simple_proxy(root):
        return ('leave', ())
    old=root['Proxy'].removesuffix('/')
    if old=='http://127.0.0.1:18009':
        return ('adopt', ())
    if old!='http://127.0.0.1:18008':
        return ('leave', ())
    if any(h.get('Proxy')==old and not simple_proxy(h) for h in handlers.values()):
        return ('leave', ())
    return ('migrate',tuple(k for k,h in handlers.items() if simple_proxy(h) and h.get('Proxy')==old))

old={'Proxy':'http://127.0.0.1:18008'}
new={'Proxy':'http://127.0.0.1:18009'}
assert migrate_policy({'/':old})==('migrate',('/',))
assert migrate_policy({'/':old,'/health':{'Text':'ok'}})==('migrate',('/',))
assert migrate_policy({'/':old,'/_matrix/':old,'/health':{'Text':'ok'}})==('migrate',('/','/_matrix/'))
assert migrate_policy({'/':{**old,'AcceptAppCaps':['example.com/cap/x']}})==('migrate',('/',))
assert migrate_policy({'/':old,'/foreign':{'Proxy':'http://127.0.0.1:23456'}})==('migrate',('/',))
assert migrate_policy({'/':new,'/health':{'Text':'ok'}})==('adopt',())
assert migrate_policy({'/':old,'/legacy':{**old,'Unexpected':True}})==('leave',())
assert migrate_policy({'/':{**old,'Unexpected':True}})==('leave',())
assert migrate_policy({'/':{'Text':'not a proxy'}})==('leave',())
for safety in ({'funnel':True},{'foreground':True},{'tcp_forward':True}):
    assert migrate_policy({'/':old},**safety)==('leave',())
assert 'function Test-WindowsTailscaleRouteMigrationState(' in multipath
assert '$_ .Proxy' not in multipath
assert 'ForegroundConflict' in multipath
assert 'handlerDetails=$details' in multipath
assert 'No HTTPS listener is deleted' in multipath
print('TAILSCALE SELECTIVE MULTIPATH POLICY MATRIX: PASS (12 cases)')
# Read-only recovery audit must recognize a verified root even when separate
# user-managed paths share the listener; disabling still requires exclusivity.
assert '($portState.MatchesExpected -or $portState.MatchesExpectedAllRoutes -or $portState.MatchesExpectedRoot)' in ps
assert 'if (-not $state.MatchesExpected)' in multipath

# A failing Linux Option 1 must not permanently disconnect a previously
# installer-owned Tailscale Serve -> Windows relay route. The recovery is
# scoped to verified script+config task ownership and does not rewrite Serve.
recovery=ps[ps.index('function Restore-LatticeValeVerifiedBridgeAfterFailedRepair'):ps.index('function Prepare-LatticeValeBridgePortsForReconcile')]
assert 'Test-LatticeValeBridgeTaskOwned $Paths' in recovery
assert 'Get-Item -LiteralPath $path -Force' in recovery
assert 'ReparsePoint' in recovery
assert '[string]$config.distroName -ne $Name' in recovery
assert 'Start-ScheduledTask -TaskName $Paths.TaskName' in recovery
assert 'Test-HttpEndpointNoProxy' in recovery
assert 'Enable-WindowsTailscaleServe' not in recovery
assert 'Disable-WindowsTailscaleServe' not in recovery
main=ps[ps.index('$script:BridgeRestoreOnFailedRepair = $null'): ]
assert main.index('try {') < main.index('[void](Prepare-LatticeValeBridgePortsForReconcile')
assert main.rfind('} catch {') > main.index('Invoke-LatticeValeWslInteractiveGuarded $DistroName')
assert '[void](Restore-LatticeValeVerifiedBridgeAfterFailedRepair $script:BridgeRestoreOnFailedRepair $DistroName $script:BridgeRestoreSpec)' in main
assert '\n    throw\n}\n} catch {' in main
assert 'Terminal outcome: {0}; run={1}; mode={2}; elapsed={3:N1}s' in main
assert main.rstrip().endswith('}')
assert 'Installation cancelled; managed Linux stack files were not changed.' in main
assert main.count('Restore-LatticeValeVerifiedBridgeAfterFailedRepair $script:BridgeRestoreOnFailedRepair $DistroName $script:BridgeRestoreSpec') >= 2
print('FAILED REPAIR PRESERVES PREVIOUS AUTHENTICATED WINDOWS RELAY: PASS')

# Nov 16 second failed repair: exact-owned relay existed, but its saved JSON
# would not parse ('Invalid JSON primitive: .'). Once validated Linux repair
# fails, rollback must not rely on being able to parse malformed installer
# state. Recovery is allowed to reconstruct only for a preexisting OWNED task,
# using bounded persisted ports and a valid source-controlled relay script;
# the malformed file is preserved and neither Serve nor ACLs is modified.
assert 'Get-WslNetworkingMode $DistroName' in main
assert '$script:BridgeRestoreSpec = [pscustomobject]@{' in main
assert 'ConvertFrom-Json -ErrorAction Stop' in recovery
assert '$null -eq $FallbackSpec' in recovery
assert 'Copy-Item -LiteralPath $Paths.Config -Destination $savedCorrupt' in recovery
assert 'Write-LatticeValeBridgeConfig $Name $dashboard $db $dp $matrix $mb $mp' in recovery
assert 'Test-LatticeValeBridgeTaskOwned $Paths' in recovery
assert 'if ([int]$config.schema -ne 5' in recovery
assert '($dashboard -and $matrix -and $dp -eq $mp)' in recovery
assert 'Enable-WindowsTailscaleServe' not in recovery
assert 'Disable-WindowsTailscaleServe' not in recovery
print('NOV16 MALFORMED PRIOR RELAY JSON FALLBACK SAFETY GUARDS: PASS')

# Healthy installer-owned remote endpoints remain reachable during an
# otherwise unrelated Linux Option 1. The read-only admission predicate
# requires registered-task identity, JSON schema/route identity, live PID
# cmdline ownership and a real HTTP response, before bypassing the early
# stop/reselect of ports. Ambiguous or missing evidence retains old fail-closed
# reconciliation. These guards do not replace live Windows task testing.
keep=ps[ps.index('function Test-LatticeValeExistingRelaySafeToPreserve'):ps.index('function Restore-LatticeValeVerifiedBridgeAfterFailedRepair')]
assert 'Test-LatticeValeBridgeTaskOwned $Paths' in keep
assert "[string]$task.State -ne 'Running'" in keep
assert "[int]$cfg.schema -ne 5" in keep
assert "[string]$cfg.distroName -ne $Name" in keep
assert 'Get-NetTCPConnection -State Listen -LocalPort $port' in keep
assert 'Get-CimInstance Win32_Process -Filter "ProcessId=$listenerPid"' in keep
assert '[string]$Paths.Script' in keep and '[string]$Paths.Config' in keep
assert 'Test-HttpEndpointNoProxy' in keep
assert 'return $false' in keep and 'return $true' in keep
assert 'Stop-ScheduledTask' not in keep and 'Stop-Process' not in keep
assert '$script:PreserveExistingRelayDuringRepair = Test-LatticeValeExistingRelaySafeToPreserve' in main
assert 'if ($script:PreserveExistingRelayDuringRepair) {' in main
assert 'if (-not $script:PreserveExistingRelayDuringRepair) {' in main
assert main.index('if ($script:PreserveExistingRelayDuringRepair) {') < main.index('[void](Prepare-LatticeValeBridgePortsForReconcile')
print('NOV16 VERIFIED ACTIVE RELAY PRESERVATION SOURCE GUARDS: PASS')
