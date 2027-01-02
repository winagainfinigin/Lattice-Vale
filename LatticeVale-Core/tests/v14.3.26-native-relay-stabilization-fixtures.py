from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
version=(ROOT/'VERSION.txt').read_text(encoding='ascii').strip()
assert version in {'14.3.26','14.3.27','14.3.28','14.3.29','14.3.30','14.3.31','14.3.36','14.3.37','14.3.38','14.3.40','14.3.41','14.3.42','14.3.43','14.4.0','14.4.1','14.4.2','14.4.3','14.4.4','14.4.5','14.4.6','14.4.7','14.4.8','14.4.81','14.4.82','14.4.83','14.4.84','14.4.85','14.5.0','14.5.1','14.5.2','14.5.3','14.5.4','14.5.42','14.5.43','14.5.44','14.5.45','14.5.46','14.5.47','14.6.0','14.6.1','14.6.2','14.6.3','14.6.4','14.6.5','14.6.6','14.6.7','14.6.9','14.7.0','14.7.1','14.7.2','14.7.3','14.7.4','14.7.5'}, version

py=(ROOT/'stack/native-ollama-relay.py').read_text(encoding='utf-8')
sh=(ROOT/'stack/native-ollama-relay.sh').read_text(encoding='utf-8')
boot=(ROOT/'linux/bootstrap.sh').read_text(encoding='utf-8')
win=(ROOT/'windows/LatticeVale-WindowsNativeServiceRelay.ps1').read_text(encoding='ascii')
tail=(ROOT/'windows/LatticeVale-WslNativeRelay.ps1').read_text(encoding='ascii')
un=(ROOT/'Uninstall-LatticeVale.ps1').read_text(encoding='ascii')
security=(ROOT.parent/'docs/SECURITY.md').read_text(encoding='utf-8')
release=(ROOT.parent/'docs/RELEASE.md').read_text(encoding='utf-8')
doc=(ROOT.parent/'docs/NATIVE-OLLAMA-INTEGRATION.md').read_text(encoding='utf-8')
matrix=(ROOT.parent/'docs/WINDOWS-INTEGRATION-TEST-MATRIX.md').read_text(encoding='utf-8')

# WSL-local relay: useful logs, bounded connections/timeouts, supervisor/topology refresh.
for marker in ('--max-connections', '--connect-timeout', '--idle-timeout', 'asyncio.Semaphore', 'log_limited', 'relay started listen='):
    assert marker in py, marker
for marker in ('supervise_relay', 'relay topology changed; rebuilding worker', 'relay health probe failed', 'owned_supervisor_pid', 'systemctl start "$service_name"'):
    assert marker in sh, marker
assert 'nohup bash "$PWD/native-ollama-relay.sh" supervise' in sh
assert 'nohup python3 "$relay_py"' in sh  # worker is supervised, not the only lifecycle owner

# Use systemd only when already active; never enable it through wsl.conf.
assert 'latticevale-native-ollama-relay.service' in boot
assert 'Restart=on-failure' in boot
assert '[[ -d /run/systemd/system ]]' in boot
assert 'systemd=true' not in boot
assert 'cat > /etc/wsl.conf' not in boot
assert 'tee /etc/wsl.conf' not in boot
assert 'systemctl disable --now latticevale-native-ollama-relay.service' in un

# Windows native relay refreshes topology/firewall without waking a stopped distro.
for marker in ('Test-WslDistroRunning', 'preserving current listeners without waking WSL', 'Relay topology refreshed:', 'Set-RelayFirewall $config $newGateway $newWslIp', 'StopAll()', 'DrainEvents()', 'SemaphoreSlim', 'Task.WhenAll(ab, ba)', 'SessionTimeoutMs = 7200000'):
    assert marker in win, marker
assert "@('--list','--running','--quiet')" in win
assert '-Profile Any' in win  # retained only with exact local/remote address + port scope
assert '-LocalAddress $GatewayIp -RemoteAddress $WslIp -LocalPort' in win

# Existing Tailscale/WSL relay gets the same connection/task hardening.
for marker in ('ConcurrentDictionary<int, SemaphoreSlim> Gates', 'new SemaphoreSlim(maxConnections, maxConnections)', 'DrainEvents()', 'Task.WhenAll(ab, ba)', 'SessionTimeoutMs = 7200000', 'per-service concurrency limit'):
    assert marker in tail, marker
assert 'private static readonly SemaphoreSlim Gate' not in tail
assert "$maxConnections = if ([string]$service.label -eq 'Matrix') { 512 } else { 64 }" in tail

# Security/testing boundary is explicit rather than claiming static fixtures are E2E Windows tests.
assert 'PowerShell `Add-Type` / AV-EDR visibility' in security
assert 'docs/WINDOWS-INTEGRATION-TEST-MATRIX.md' in release
assert 'optional and advanced' in doc
lower_matrix=matrix.lower()
for marker in ('sleep/wake', 'wsl --shutdown', '64 simultaneous relay connections', 'av/edr'):
    assert marker in lower_matrix, marker

print('v14.3.26 native relay stabilization fixtures: PASS')

# The opt-in relay evidence path remains observational; runtime checks are separate.
helper=(ROOT.parent/'tools/Audit-LatticeVale-Element-Adlice.ps1').read_text(encoding='utf-8')
relay_only=helper.split('if ($RelayOnly) {',1)[1].split("Write-Host '=== LatticeVale | Element / Adlice read-only security triage ==='",1)[0]
for marker in ('Get-FileHash', 'Get-AuthenticodeSignature', 'Get-ScheduledTaskInfo', 'Get-CimInstance', 'Get-WinEvent', '-MaxEvents 300', 'ReparsePoint', 'local manifest match', 'not causal attribution'):
    assert marker in relay_only, marker
for marker in ('Start-ScheduledTask', 'Register-ScheduledTask', 'Set-MpPreference', 'Add-MpPreference', 'Start-Process', 'Remove-Item', 'Set-Content', 'Invoke-Expression'):
    assert marker not in relay_only, marker
assert 'Write-Host $event.Message' not in relay_only and 'Write-Host $_.CommandLine' not in relay_only
assert 'return' in relay_only
print('PASS relay security evidence source boundaries')

# Verify the order of startup actions and positive completion contracts.
installer=(ROOT/'Install-LatticeVale.ps1').read_text(encoding='ascii')
for text in (win,tail):
    assert text.index("$ExecutionContext.SessionState.LanguageMode -ne 'FullLanguage'") < text.index('$config = Get-Content -LiteralPath $ConfigPath -Raw')
    assert 'LV_RELAY_POLICY_BLOCKED:' in text and 'LV_RELAY_COMPILATION_FAILED:' in text
    assert "Write-Output 'LV_RELAY_SELFTEST_PASS'" in text
assert win.index('Add-Type -TypeDefinition $source -Language CSharp -ErrorAction Stop') < win.index('Write-WslHostAddressState $distro $stackPath $gateway') < win.index('Set-RelayFirewall $config $gateway $wslIp')
assert "if ($SelfTest) { throw 'Relay self-test could not obtain its instance mutex" in tail
for name in ('Select-LatticeValeRelayPowerShell','Select-LatticeValeNativeServicePowerShell'):
    body=installer.split('function '+name+'(',1)[1].split('\nfunction ',1)[0]
    assert body.index('Test-LatticeValeRelaySourceIntegrity') < body.index('Invoke-NativeProcessCapture')
    assert "@('SECURITY_REFUSED','COMPILATION_FAILED','UNVERIFIED')" in body
    assert "if ($status -eq 'PASSED')" in body
assert installer.count('if (-not (Test-LatticeValeRelaySourceIntegrity $paths $source))') == 2
print('PASS relay startup safety and explicit self-test source contracts')
