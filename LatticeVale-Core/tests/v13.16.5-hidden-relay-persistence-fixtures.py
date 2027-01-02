from pathlib import Path
root=Path(__file__).resolve().parents[1]
ps=(root/'Install-LatticeVale.ps1').read_text(encoding='utf-8')
assert "'-WindowStyle','Hidden'" in ps, 'relay PowerShell must be launched hidden'
bridge = ps[ps.index('function Register-LatticeValeBridgeRefreshTask'):ps.index('function Remove-LatticeValeBridgeSupport')]
assert "'System32\\wscript.exe'" in bridge and 'LatticeVale-HiddenWslRelay-$relayKey.vbs' in bridge, 'persistent relay must start with windowless WSH'
assert 'shell.Run(command, 0, True)' in bridge, 'background task must hide the console and stay running'
assert "[string]$Paths.Script,[string]$Paths.Config" in bridge, 'scheduled task must retain ownership markers'
assert '-RunLevel Limited' in bridge and '-RunLevel Highest' not in bridge, 'security privileges must remain limited'
assert 'New-ScheduledTaskAction -Execute $wscript' in bridge, 'long-running relay must not be a direct pwsh task action'

assert 'The native relay is intentionally long-running' in ps
assert "($tailscaleDashboard -or $tailscaleMatrix) -and -not $keepWslServicesRunning" in ps
ver=(root/'VERSION.txt').read_text().strip()
if ver in {'14.3.4','14.3.5','14.3.6','14.3.7','14.3.8','14.3.9','14.3.10','14.3.11','14.3.12','14.3.13','14.3.14','14.3.15','14.3.16','14.3.17','14.3.18','14.3.19','14.3.20','14.3.21','14.3.22','14.3.23','14.3.24','14.3.25','14.3.26','14.3.27','14.3.28','14.3.29','14.3.30','14.3.31','14.3.36','14.3.37','14.3.38','14.3.40','14.3.41','14.3.42','14.3.43','14.4.0','14.4.1','14.4.2','14.4.3','14.4.4','14.4.5','14.4.6','14.4.7','14.4.8','14.4.81','14.4.82','14.4.83','14.4.84','14.4.85','14.5.0','14.5.1','14.5.2','14.5.3','14.5.4','14.5.42','14.5.43','14.5.44','14.5.45','14.5.46','14.5.47','14.6.0','14.6.1','14.6.2','14.6.3','14.6.4','14.6.5','14.6.6','14.6.7','14.6.9','14.7.0','14.7.1','14.7.2','14.7.3','14.7.4','14.7.5'}:
    assert 'LatticeVale will preserve that choice; remote endpoints may become unavailable when WSL terminates.' in ps
    assert '$keepWslServicesRunning = $true' not in ps[ps.index('# Remote Tailscale endpoints can become unavailable'):ps.index('$applyWslLifetimePolicy')]
else:
    assert "$keepWslServicesRunning = $true" in ps
assert "instanceIdleTimeout=-1" in ps
assert 'sleep infinity' not in ps.lower()
print('v13.16.5 hidden relay + persistence fixtures: PASS')
