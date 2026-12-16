#Requires -Version 5.1
[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [string]$ConfigPath,
    [ValidateRange(1, 900)]
    [int]$WaitSeconds = 90,
    [ValidateRange(5, 300)]
    [int]$RefreshSeconds = 15,
    [switch]$EnsureDistroRunning,
    [switch]$SelfTest
)

$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'

function Normalize-WslOutput([object[]]$Lines) {
    $text = (($Lines | ForEach-Object { [string]$_ }) -join "`n")
    return $text.Replace([string][char]0, [string]::Empty).Replace([string][char]0xFEFF, [string]::Empty).Trim()
}

function Write-RelayLog([string]$Message) {
    try {
        $dir = Split-Path -Parent $ConfigPath
        if ($dir) { New-Item -ItemType Directory -Path $dir -Force | Out-Null }
        $log = Join-Path $dir 'native-relay.log'
        Add-Content -LiteralPath $log -Value ("{0} {1}" -f (Get-Date -Format 'yyyy-MM-dd HH:mm:ss'), $Message) -Encoding UTF8
    } catch { }
}

# This source-based relay requires full PowerShell language support. Respect
# endpoint/application-control policy before reading configuration or touching WSL.
if ($ExecutionContext.SessionState.LanguageMode -ne 'FullLanguage') {
    $message = 'LV_RELAY_POLICY_BLOCKED: Relay requires FullLanguage; consult the endpoint administrator. No alternate execution path is attempted.'
    Write-RelayLog $message
    Write-Output $message
    exit 77
}

function Invoke-WslBounded([string[]]$Arguments, [int]$TimeoutSeconds = 15) {
    $process = $null
    try {
        $quoted = (($Arguments | ForEach-Object {
            $a=[string]$_
            if ($a -notmatch '[\s"]') { $a } else { '"' + ($a -replace '(\\*)"','$1$1\\"' -replace '(\\+)$','$1$1') + '"' }
        }) -join ' ')

        # Use System.Diagnostics.Process directly instead of Start-Process -PassThru.
        # The latter has had host/version-specific null ExitCode behavior with
        # -NoNewWindow; the relay must work under Windows PowerShell 5.1 as well as pwsh.
        $startInfo = New-Object System.Diagnostics.ProcessStartInfo
        $startInfo.FileName = "$env:SystemRoot\System32\wsl.exe"
        $startInfo.Arguments = $quoted
        $startInfo.UseShellExecute = $false
        $startInfo.CreateNoWindow = $true
        $startInfo.RedirectStandardOutput = $true
        $startInfo.RedirectStandardError = $true
        $process = New-Object System.Diagnostics.Process
        $process.StartInfo = $startInfo
        if (-not $process.Start()) { throw 'Could not start wsl.exe.' }

        $stdoutTask = $process.StandardOutput.ReadToEndAsync()
        $stderrTask = $process.StandardError.ReadToEndAsync()
        if (-not $process.WaitForExit($TimeoutSeconds * 1000)) {
            try { $process.Kill() } catch { }
            try { $process.WaitForExit(2000) | Out-Null } catch { }
            $stdout = if ($stdoutTask.IsCompleted) { Normalize-WslOutput @([string]$stdoutTask.Result) } else { '' }
            $stderr = if ($stderrTask.IsCompleted) { Normalize-WslOutput @([string]$stderrTask.Result) } else { '' }
            $text = Normalize-WslOutput @($stdout,$stderr)
            return [pscustomobject]@{ Success=$false; ExitCode=-1; TimedOut=$true; Text=$text; StdOut=$stdout; StdErr=$stderr }
        }
        $process.WaitForExit()
        $stdout = Normalize-WslOutput @([string]$stdoutTask.Result)
        $stderr = Normalize-WslOutput @([string]$stderrTask.Result)
        $text = Normalize-WslOutput @($stdout,$stderr)
        $exitCode = [int]$process.ExitCode
        return [pscustomobject]@{ Success=($exitCode -eq 0); ExitCode=$exitCode; TimedOut=$false; Text=$text; StdOut=$stdout; StdErr=$stderr }
    } catch {
        return [pscustomobject]@{ Success=$false; ExitCode=-1; TimedOut=$false; Text=$_.Exception.Message; StdOut=''; StdErr=$_.Exception.Message }
    } finally {
        if ($process) { try { $process.Dispose() } catch { } }
    }
}

function Test-WslCliRejectedArgumentSeparator([object]$Attempt) {
    if ($null -eq $Attempt -or $Attempt.TimedOut -or $Attempt.ExitCode -eq -1) { return $false }
    $text = (([string]$Attempt.StdOut) + "`n" + ([string]$Attempt.StdErr)).Trim()
    if ([string]::IsNullOrWhiteSpace($text)) { return $false }
    # Fail closed: an arbitrary Linux command can itself print "invalid option --...".
    # Treat the separator as unsupported only when the diagnostic identifies the WSL
    # CLI/Windows Subsystem for Linux, otherwise retrying could duplicate side effects.
    return [bool]($text -match '(?is)(wsl(?:\.exe)?|windows subsystem for linux).{0,160}(invalid|unknown|unrecognized|unsupported).{0,100}--' -or
                  $text -match '(?is)(invalid|unknown|unrecognized|unsupported).{0,100}--.{0,160}(wsl(?:\.exe)?|windows subsystem for linux)')
}

function Invoke-WslDistroCommand(
    [string]$DistroName,
    [string]$User,
    [string]$Command,
    [string[]]$CommandArguments = @(),
    [int]$TimeoutSeconds = 15
) {
    # Use the explicit separator first. Retry without it only when wsl.exe itself
    # rejects `--`; never execute an ordinary failed Linux command twice.
    $prefix = @('-d',$DistroName)
    if (-not [string]::IsNullOrWhiteSpace($User)) { $prefix += @('-u',$User) }
    $standardArgs = [string[]]($prefix + @('--',$Command) + $CommandArguments)
    $probe = Invoke-WslBounded $standardArgs $TimeoutSeconds
    if ($probe.Success -or $probe.TimedOut -or -not (Test-WslCliRejectedArgumentSeparator $probe)) {
        if ($probe.Success) { $probe.Text = $probe.StdOut }
        return $probe
    }
    $legacyArgs = [string[]]($prefix + @($Command) + $CommandArguments)
    $legacy = Invoke-WslBounded $legacyArgs $TimeoutSeconds
    if ($legacy.Success) { $legacy.Text = $legacy.StdOut }
    return $legacy
}

function Test-WslDistroRunning([string]$DistroName) {
    # `wsl --list --running --quiet` is a host-side status query; unlike a command
    # executed inside the distro, it does not start a stopped distribution. Passive
    # relay mode uses this gate so a Tailscale bridge cannot silently recreate
    # full-stack auto-start semantics.
    $script:WslDistroRunningObservation = 'unknown'
    $probe = Invoke-WslBounded @('--list','--running','--quiet') 10
    if (-not $probe.Success) { return $false }
    foreach ($line in ([string]$probe.StdOut -split "`r?`n")) {
        if ($line.Trim().Equals($DistroName, [System.StringComparison]::OrdinalIgnoreCase)) { $script:WslDistroRunningObservation = 'running'; return $true }
    }
    $script:WslDistroRunningObservation = 'stopped'
    return $false
}

function ConvertTo-LatticeValeWslNetworkingMode([string]$OutputText) {
    # Consomme is the current name for VirtioProxy. Keep the established
    # persisted spelling so existing options, relays and audit records agree.
    $detected = ''
    foreach ($line in @($OutputText -split "`r?`n")) {
        $mode = ([string]$line).Trim().ToLowerInvariant()
        if ($mode -eq 'consomme') { $mode = 'virtioproxy' }
        if ($mode -notin @('nat','mirrored','virtioproxy','bridged','none')) { continue }
        if ($detected -and $detected -ne $mode) { return '' }
        $detected = $mode
    }
    return $detected
}

function Get-ActiveWslNetworkingMode([string]$DistroName) {
    if (-not (Test-WslDistroRunning $DistroName)) { return '' }
    $probe = Invoke-WslDistroCommand $DistroName '' 'wslinfo' @('--networking-mode') 5
    if (-not $probe.Success) { return '' }
    return (ConvertTo-LatticeValeWslNetworkingMode ([string]$probe.Text))
}

function Test-TcpEndpoint([string]$Address, [int]$Port, [int]$TimeoutMilliseconds = 1500) {
    $client = New-Object System.Net.Sockets.TcpClient
    try {
        $async = $client.BeginConnect($Address, $Port, $null, $null)
        if (-not $async.AsyncWaitHandle.WaitOne($TimeoutMilliseconds, $false)) { return $false }
        $client.EndConnect($async)
        return $true
    } catch { return $false } finally { try { $client.Close() } catch { } }
}

function Test-UsableWslIpv4([string]$Value) {
    if ([string]::IsNullOrWhiteSpace($Value)) { return $false }
    $address = $null
    if (-not [System.Net.IPAddress]::TryParse($Value.Trim(), [ref]$address)) { return $false }
    if ($address.AddressFamily -ne [System.Net.Sockets.AddressFamily]::InterNetwork) { return $false }
    if ([System.Net.IPAddress]::IsLoopback($address)) { return $false }
    if ($address.ToString().StartsWith('169.254.')) { return $false }
    return $true
}

function Test-LoopbackPortAvailable([int]$Port) {
    $listener = $null
    try {
        $listener = New-Object System.Net.Sockets.TcpListener([System.Net.IPAddress]::Loopback, $Port)
        $listener.Server.SetSocketOption([System.Net.Sockets.SocketOptionLevel]::Socket, [System.Net.Sockets.SocketOptionName]::ReuseAddress, $false)
        $listener.Start(1)
        return $true
    } catch { return $false } finally { if ($listener) { try { $listener.Stop() } catch { } } }
}

function Start-HermesStack([string]$DistroName) {
    if (-not $EnsureDistroRunning) { return $true }
    $wake = Invoke-WslDistroCommand $DistroName '' 'true' @() 30
    if (-not $wake.Success) {
        Write-RelayLog "WSL wake failed for ${DistroName}: $($wake.Text)"
        return $false
    }
    # The root helper can legitimately use up to three 240-second Compose attempts plus Docker startup.
    # Keep the Windows wrapper outside that bound so it does not kill a healthy recovery in progress.
    $start = Invoke-WslDistroCommand $DistroName 'root' '/usr/local/sbin/hermes-stack-start' @() 900
    if (-not $start.Success) {
        Write-RelayLog "Hermes stack start helper failed for ${DistroName}: $($start.Text)"
        return $false
    }
    return $true
}

function ConvertFrom-LatticeValeWslIpv4Candidates([string]$OutputText, [string]$ProbeKind) {
    $result = [System.Collections.Generic.List[string]]::new()
    foreach ($line in @($OutputText -split "`r?`n")) {
        $tokens = @(($line.Trim()) -split '\s+')
        if ($ProbeKind -eq 'eth0') {
            $inetIndex = [Array]::IndexOf($tokens, 'inet')
            if ($inetIndex -lt 0 -or $inetIndex + 1 -ge $tokens.Count) { continue }
            $tokens = @(([string]$tokens[$inetIndex + 1] -split '/', 2)[0])
        }
        foreach ($token in $tokens) {
            # IPAddress.TryParse also accepts shorthand and integer forms. WSL emits dotted quads.
            if ($token -notmatch '^(?:[0-9]{1,3}\.){3}[0-9]{1,3}$') { continue }
            $address = $null
            if (-not [System.Net.IPAddress]::TryParse($token, [ref]$address)) { continue }
            if ($address.AddressFamily -ne [System.Net.Sockets.AddressFamily]::InterNetwork -or [System.Net.IPAddress]::IsLoopback($address)) { continue }
            $bytes = $address.GetAddressBytes()
            if ($bytes[0] -eq 0 -or $bytes[0] -ge 224 -or ($bytes[0] -eq 169 -and $bytes[1] -eq 254)) { continue }
            $text = $address.ToString()
            if (-not $result.Contains($text)) { $result.Add($text) }
        }
    }
    return $result.ToArray()
}

function Get-WslIpv4Candidates([string]$DistroName, [string]$ProbeKind, [int]$TimeoutSeconds = 15) {
    $probe = if ($ProbeKind -eq 'eth0') {
        Invoke-WslDistroCommand $DistroName '' 'ip' @('-4','-o','addr','show','dev','eth0','scope','global') $TimeoutSeconds
    } else {
        Invoke-WslDistroCommand $DistroName '' 'hostname' @('-I') $TimeoutSeconds
    }
    if (-not $probe.Success) {
        $detail = if ($probe.TimedOut) { 'timed out' } else { "exit=$($probe.ExitCode)" }
        $script:LastWslIpProbeDiagnostic = "$($ProbeKind): $detail"
        return @()
    }
    return (ConvertFrom-LatticeValeWslIpv4Candidates ([string]$probe.Text) $ProbeKind)
}

function Test-WslIpForServices([string]$Ip, [object[]]$Services) {
    if ([string]::IsNullOrWhiteSpace($Ip)) { return $false }
    $address = $null
    if (-not [System.Net.IPAddress]::TryParse($Ip.Trim(), [ref]$address)) { return $false }
    if ($address.AddressFamily -ne [System.Net.Sockets.AddressFamily]::InterNetwork) { return $false }
    if ([System.Net.IPAddress]::IsLoopback($address) -or $address.ToString().StartsWith('169.254.')) { return $false }
    foreach ($service in $Services) {
        if (-not (Test-TcpEndpoint $address.ToString() ([int]$service.backendPort) 1500)) { return $false }
    }
    return $true
}

function Test-RelayTargetForServices([string]$Address, [object[]]$Services) {
    if ([string]::IsNullOrWhiteSpace($Address)) { return $false }
    $candidate = $Address.Trim()
    if ($candidate -eq '127.0.0.1' -or $candidate -eq 'localhost') {
        foreach ($service in $Services) {
            if (-not (Test-TcpEndpoint '127.0.0.1' ([int]$service.backendPort) 1500)) { return $false }
        }
        return $true
    }
    return (Test-WslIpForServices $candidate $Services)
}

function Find-ReachableWslIp([string]$DistroName, [object[]]$Services, [int]$TimeoutSeconds) {
    # In passive/on-demand mode, never use an in-distro probe to discover the IP
    # while the distro is stopped: invoking such a probe would itself wake WSL.
    if (-not $EnsureDistroRunning -and -not (Test-WslDistroRunning $DistroName)) { return '' }
    $deadline = [DateTime]::UtcNow.AddSeconds([Math]::Max(1,$TimeoutSeconds))
    do {
        if (-not $EnsureDistroRunning -and -not (Test-WslDistroRunning $DistroName)) { return '' }
        $seen = @{}
        foreach ($kind in @('eth0','hostname')) {
            $remaining = ($deadline - [DateTime]::UtcNow).TotalSeconds
            if ($remaining -lt 1) { return '' }
            $probeSeconds = [int][Math]::Min(5,[Math]::Floor($remaining))
            foreach ($ip in @(Get-WslIpv4Candidates $DistroName $kind $probeSeconds)) {
                if ($seen.ContainsKey($ip)) { continue }
                $seen[$ip] = $true
                $ok = $true
                foreach ($service in $Services) {
                    if ([DateTime]::UtcNow -ge $deadline) { return '' }
                    if (-not (Test-TcpEndpoint $ip ([int]$service.backendPort) 1500)) { $ok = $false; break }
                }
                if ($ok) { return $ip }
            }
        }
        if ([DateTime]::UtcNow -lt $deadline) { Start-Sleep -Milliseconds 500 }
    } while ([DateTime]::UtcNow -lt $deadline)
    return ''
}

function Get-ReachableWslIp([string]$DistroName, [object[]]$Services, [int]$TimeoutSeconds) {
    # Mirrored mode uses the stable Windows<->WSL localhost path documented by Microsoft,
    # avoiding DHCP-assigned VM addresses. NAT/other modes retain WSL IPv4 discovery.
    if ($script:RelayTargetMode -eq 'mirrored-localhost') {
        if ($script:WslDistroRunningObservation -ne 'stopped' -and (Test-RelayTargetForServices '127.0.0.1' $Services)) { return '127.0.0.1' }
        if (-not $EnsureDistroRunning) { return '' }
        Write-RelayLog 'Mirrored localhost backend is not reachable; invoking installer-owned stack recovery once.'
        if (Start-HermesStack $DistroName) {
            $deadline = [DateTime]::UtcNow.AddSeconds([Math]::Min([Math]::Max($TimeoutSeconds,10),120))
            do {
                if (Test-RelayTargetForServices '127.0.0.1' $Services) { return '127.0.0.1' }
                Start-Sleep -Seconds 2
            } while ([DateTime]::UtcNow -lt $deadline)
        }
        return ''
    }

    $initialProbeSeconds = [Math]::Min([Math]::Max($TimeoutSeconds,1),15)
    $ip = Find-ReachableWslIp $DistroName $Services $initialProbeSeconds
    if ($ip) { return $ip }
    if (-not $EnsureDistroRunning) {
        $remaining = [Math]::Max(1,$TimeoutSeconds - $initialProbeSeconds)
        return (Find-ReachableWslIp $DistroName $Services $remaining)
    }
    Write-RelayLog 'Initial WSL backend probe did not find all requested services; invoking installer-owned stack recovery.'
    if (Start-HermesStack $DistroName) {
        return (Find-ReachableWslIp $DistroName $Services ([Math]::Min([Math]::Max($TimeoutSeconds,30),120)))
    }
    return ''
}

function Write-RelayState([object]$Config, [string]$Address, [string]$LastError = '') {
    try {
        if (Test-UsableWslIpv4 $Address) { $Config.lastWslIp = $Address }
        if ($Config.PSObject.Properties.Name -contains 'lastTargetAddress') { $Config.lastTargetAddress = $Address }
        else { $Config | Add-Member -NotePropertyName lastTargetAddress -NotePropertyValue $Address }
        $Config.lastRefreshUtc = [DateTime]::UtcNow.ToString('o')
        if ($Config.PSObject.Properties.Name -contains 'lastError') { $Config.lastError = $LastError }
        else { $Config | Add-Member -NotePropertyName lastError -NotePropertyValue $LastError }
        $tmp = "$ConfigPath.tmp"
        $json = $Config | ConvertTo-Json -Depth 8
        [System.IO.File]::WriteAllText($tmp, ($json + "`r`n"), [System.Text.UTF8Encoding]::new($false))
        Move-Item -LiteralPath $tmp -Destination $ConfigPath -Force
    } catch { }
}

trap {
    Write-RelayLog ("FATAL: " + $_.Exception.Message)
    throw $_.Exception
}

if (-not (Test-Path -LiteralPath $ConfigPath -PathType Leaf)) {
    throw "Hermes WSL relay configuration is missing: $ConfigPath"
}

$config = Get-Content -LiteralPath $ConfigPath -Raw | ConvertFrom-Json
$distro = [string]$config.distroName
$services = @($config.services | Where-Object { $_.enabled -eq $true })
$script:RelayTargetMode = if ($config.PSObject.Properties.Name -contains 'targetMode' -and [string]$config.targetMode -eq 'mirrored-localhost') { 'mirrored-localhost' } else { 'wsl-ip' }
$liveNetworkingMode = Get-ActiveWslNetworkingMode $distro
if ($liveNetworkingMode -eq 'mirrored') { $script:RelayTargetMode = 'mirrored-localhost' }
elseif ($liveNetworkingMode) { $script:RelayTargetMode = 'wsl-ip' }
if ([string]::IsNullOrWhiteSpace($distro) -or $services.Count -eq 0) {
    if ($SelfTest) { throw 'Relay self-test requires a configured distro and at least one enabled service.' }
    exit 0
}

Write-RelayLog ("Relay process entered under {0} {1}; pid={2}; selfTest={3}." -f [string]$PSVersionTable.PSEdition,[string]$PSVersionTable.PSVersion,$PID,[bool]$SelfTest)

$mutexKey = ([regex]::Replace($ConfigPath.ToLowerInvariant(), '[^a-z0-9]', '_'))
if ($mutexKey.Length -gt 160) { $mutexKey = $mutexKey.Substring($mutexKey.Length - 160) }
$mutex = New-Object System.Threading.Mutex($false, "Local\HermesWslRelay_$mutexKey")
if (-not $mutex.WaitOne(0)) {
    if ($SelfTest) { throw 'Relay self-test could not obtain its instance mutex; readiness was not established.' }
    exit 0
}

# Fail synchronously if another process owns a requested listener. The installer
# resolves ports before launching this task, but this catches races and stale manual
# listeners with an actionable task failure instead of a silent background exception.
foreach ($service in $services) {
    $bridgePort = [int]$service.bridgePort
    $backendPort = [int]$service.backendPort
    if ($bridgePort -lt 1 -or $bridgePort -gt 65535 -or $backendPort -lt 1 -or $backendPort -gt 65535) {
        throw "Invalid relay port configuration for $([string]$service.label)."
    }
    if (-not (Test-LoopbackPortAvailable $bridgePort)) {
        throw "Windows loopback relay port $bridgePort for $([string]$service.label) is already in use."
    }
}

$source = @'
using System;
using System.Collections.Concurrent;
using System.Net;
using System.Net.Sockets;
using System.Threading;
using System.Threading.Tasks;

public static class HermesWslRelay
{
    public static volatile string TargetAddress = "";
    public static readonly ConcurrentDictionary<int, int> PortMap = new ConcurrentDictionary<int, int>();
    private static readonly ConcurrentDictionary<int, TcpListener> Listeners = new ConcurrentDictionary<int, TcpListener>();
    private static readonly ConcurrentDictionary<int, SemaphoreSlim> Gates = new ConcurrentDictionary<int, SemaphoreSlim>();
    private static readonly ConcurrentQueue<string> Events = new ConcurrentQueue<string>();
    private const int ConnectTimeoutMs = 5000;
    private const int SessionTimeoutMs = 7200000;

    private static void Event(string message)
    {
        Events.Enqueue(DateTime.UtcNow.ToString("o") + " " + message);
        while (Events.Count > 256) { string ignored; Events.TryDequeue(out ignored); }
    }

    public static string[] DrainEvents()
    {
        var result = new System.Collections.Generic.List<string>();
        string item;
        while (Events.TryDequeue(out item)) result.Add(item);
        return result.ToArray();
    }

    public static void Start(int listenPort, int targetPort, int maxConnections)
    {
        if (maxConnections < 1 || maxConnections > 4096)
            throw new ArgumentOutOfRangeException("maxConnections");
        if (!PortMap.TryAdd(listenPort, targetPort)) return;

        var gate = new SemaphoreSlim(maxConnections, maxConnections);
        if (!Gates.TryAdd(listenPort, gate))
        {
            int removedTarget;
            gate.Dispose();
            PortMap.TryRemove(listenPort, out removedTarget);
            throw new InvalidOperationException("Duplicate relay gate port " + listenPort);
        }

        var listener = new TcpListener(IPAddress.Loopback, listenPort);
        listener.Server.SetSocketOption(SocketOptionLevel.Socket, SocketOptionName.ReuseAddress, false);
        int backlog = Math.Max(128, Math.Min(maxConnections * 2, 2048));
        try
        {
            listener.Start(backlog); // synchronous bind: port conflicts surface to PowerShell
        }
        catch
        {
            SemaphoreSlim failedGate;
            int removedTarget;
            if (Gates.TryRemove(listenPort, out failedGate) && failedGate != null) failedGate.Dispose();
            PortMap.TryRemove(listenPort, out removedTarget);
            throw;
        }
        if (!Listeners.TryAdd(listenPort, listener))
        {
            SemaphoreSlim failedGate;
            int removedTarget;
            listener.Stop();
            if (Gates.TryRemove(listenPort, out failedGate) && failedGate != null) failedGate.Dispose();
            PortMap.TryRemove(listenPort, out removedTarget);
            throw new InvalidOperationException("Duplicate relay listener port " + listenPort);
        }
        Task.Run(() => AcceptLoop(listener, targetPort, listenPort, maxConnections, gate));
    }

    private static async Task AcceptLoop(TcpListener listener, int targetPort, int listenPort, int maxConnections, SemaphoreSlim gate)
    {
        while (true)
        {
            TcpClient client = null;
            try { client = await listener.AcceptTcpClientAsync().ConfigureAwait(false); }
            catch (ObjectDisposedException) { break; }
            catch (SocketException) { break; }
            catch (Exception ex) { Event("accept failed: " + ex.GetType().Name + ": " + ex.Message); await Task.Delay(250).ConfigureAwait(false); continue; }
            if (!gate.Wait(0))
            {
                Event("connection rejected on relay port " + listenPort + ": per-service concurrency limit " + maxConnections + " reached");
                try { client.Close(); } catch { }
                continue;
            }
            var ignored = HandleClient(client, targetPort, listenPort, gate);
        }
    }

    private static async Task HandleClient(TcpClient client, int targetPort, int listenPort, SemaphoreSlim gate)
    {
        try
        {
            using (client)
            using (var upstream = new TcpClient())
            {
                upstream.NoDelay = true;
                client.NoDelay = true;
                var target = TargetAddress;
                if (String.IsNullOrWhiteSpace(target)) return;
                var connect = upstream.ConnectAsync(target, targetPort);
                if (await Task.WhenAny(connect, Task.Delay(ConnectTimeoutMs)).ConfigureAwait(false) != connect)
                    throw new TimeoutException("upstream connect timeout");
                await connect.ConfigureAwait(false);
                using (var a = client.GetStream())
                using (var b = upstream.GetStream())
                {
                    var ab = a.CopyToAsync(b);
                    var ba = b.CopyToAsync(a);
                    var session = Task.Delay(SessionTimeoutMs);
                    var first = await Task.WhenAny(ab, ba, session).ConfigureAwait(false);
                    if (first == session) Event("connection closed on relay port " + listenPort + ": session timeout reached");
                    try { client.Client.Shutdown(SocketShutdown.Both); } catch { }
                    try { upstream.Client.Shutdown(SocketShutdown.Both); } catch { }
                    try { await Task.WhenAll(ab, ba).ConfigureAwait(false); } catch (Exception ex) { Event("copy completed with " + ex.GetType().Name); }
                }
            }
        }
        catch (Exception ex) { Event("connection failed on relay port " + listenPort + ": " + ex.GetType().Name + ": " + ex.Message); }
        finally { gate.Release(); }
    }
}
'@
try {
    Add-Type -TypeDefinition $source -Language CSharp -ErrorAction Stop
} catch {
    # No alternate compiler, policy change, or execution mechanism is attempted.
    # The precise scanner, if any, cannot be inferred from a compiler failure.
    $message = 'LV_RELAY_COMPILATION_FAILED: Embedded relay compilation did not succeed; review local compiler and security evidence.'
    if ($_.FullyQualifiedErrorId -match '^(CannotDefineNewType|CannotDefineNewTypeConstrainedLanguage)(,|$)') {
        $message = 'LV_RELAY_POLICY_BLOCKED: Runtime type definition was refused; consult the endpoint administrator.'
    }
    Write-RelayLog $message
    Write-Output $message
    throw
}

$chosenIp = ''
$seedTarget = if ($config.PSObject.Properties.Name -contains 'lastTargetAddress') { [string]$config.lastTargetAddress } else { [string]$config.lastWslIp }
if ($script:RelayTargetMode -eq 'mirrored-localhost') { $seedTarget = '127.0.0.1' }
# A mode change invalidates a cached target of the other transport family.
$lastObservedMode = $liveNetworkingMode
if ($script:WslDistroRunningObservation -eq 'stopped' -or $liveNetworkingMode -eq 'none' -or ($liveNetworkingMode -and $liveNetworkingMode -ne 'mirrored' -and $seedTarget -in @('127.0.0.1','localhost'))) { $seedTarget = '' }
if ($liveNetworkingMode -eq 'none') {
    if ($SelfTest) { throw 'WSL reports disconnected networking; relay readiness is not established.' }
    Write-RelayLog 'WSL reports disconnected networking; listeners will wait without forwarding.'
} elseif (Test-RelayTargetForServices $seedTarget $services) {
    $chosenIp = $seedTarget.Trim()
    Write-RelayLog "Using verified relay target $chosenIp; all selected backends are reachable."
} elseif ($SelfTest) {
    if ($script:WslDistroRunningObservation -eq 'stopped' -and -not $EnsureDistroRunning) { throw 'The selected WSL distro is stopped; passive relay self-test cannot verify its backend.' }
    $chosenIp = Get-ReachableWslIp $distro $services $WaitSeconds
    if (-not $chosenIp) {
        $probeDetail = if ($script:LastWslIpProbeDiagnostic) { " WSL probe detail: $script:LastWslIpProbeDiagnostic" } else { '' }
        $modeDetail = if ($script:RelayTargetMode -eq 'mirrored-localhost') { ' Mirrored mode expected Windows localhost to reach the WSL backend.' } else { '' }
        throw "No reachable WSL backend target was found for '$distro' during relay self-test.$modeDetail$probeDetail"
    }
} elseif ($script:RelayTargetMode -eq 'mirrored-localhost') {
    Write-RelayLog "Starting passive mirrored relay listeners without forwarding; waiting for '$distro' services."
} else {
    $chosenIp = Find-ReachableWslIp $distro $services 3
    if (-not $chosenIp) {
        Write-RelayLog "Starting relay listeners without a live WSL target; waiting for '$distro' services."
    }
}
[HermesWslRelay]::TargetAddress = $chosenIp

if ($SelfTest) {
    Write-RelayState $config $chosenIp ''
    Write-RelayLog "SELFTEST PASS under $([string]$PSVersionTable.PSEdition) $([string]$PSVersionTable.PSVersion); WSL target=$chosenIp."
    try { $mutex.ReleaseMutex() } catch { }
    Write-Output 'LV_RELAY_SELFTEST_PASS'
    exit 0
}

foreach ($service in $services) {
    # Service gates are fixed implementation details, not user/device limits. Corrected
    # v14.6.3 deliberately ignores maxConnections values written by interim schema-24
    # builds so a saved value such as 2 can never throttle Matrix after repair/update.
    $maxConnections = if ([string]$service.label -eq 'Matrix') { 512 } else { 64 }
    [HermesWslRelay]::Start([int]$service.bridgePort, [int]$service.backendPort, $maxConnections)
    Write-RelayLog ("Relay listener {0} on 127.0.0.1:{1} -> {2} allows up to {3} concurrent sessions." -f [string]$service.label,[int]$service.bridgePort,[int]$service.backendPort,$maxConnections)
}

$initialStateTarget = $chosenIp
$initialDetail = if (Test-RelayTargetForServices $chosenIp $services) { '' } else { 'Relay listeners are ready; waiting for the WSL backend.' }
Write-RelayState $config $initialStateTarget $initialDetail
Write-RelayLog "Started native relay listeners for $distro; current target=$chosenIp; mode=$script:RelayTargetMode"

$lastRecoveryAttempt = [DateTime]::MinValue
while ($true) {
    Start-Sleep -Seconds $RefreshSeconds
    try {
        foreach ($eventLine in @([HermesWslRelay]::DrainEvents())) {
            if (-not [string]::IsNullOrWhiteSpace([string]$eventLine)) { Write-RelayLog ("TCP: " + [string]$eventLine) }
        }
        $currentIp = [HermesWslRelay]::TargetAddress
        $newIp = ''

        # One effective-mode observation per refresh (previously a second WSL probe
        # was made before saving state). Known topology changes invalidate the seed.
        $liveMode = Get-ActiveWslNetworkingMode $distro
        $modeChanged = ($liveMode -and $lastObservedMode -and $liveMode -ne $lastObservedMode) -or ($liveMode -eq 'mirrored' -and $script:RelayTargetMode -ne 'mirrored-localhost') -or ($liveMode -and $liveMode -ne 'mirrored' -and $script:RelayTargetMode -ne 'wsl-ip')
        if ($liveMode) { $lastObservedMode = $liveMode }
        $stopped = $script:WslDistroRunningObservation -eq 'stopped'
        if ($liveMode -eq 'none' -or $modeChanged -or $stopped) { [HermesWslRelay]::TargetAddress = ''; $currentIp = '' }
        if ($stopped -and -not $EnsureDistroRunning) {
            $config = Get-Content -LiteralPath $ConfigPath -Raw | ConvertFrom-Json
            Write-RelayState $config '' 'Selected WSL distro is stopped; passive relay forwarding suspended.'
            continue
        }
        if ($liveMode -eq 'none') {
            # A Docker restart cannot restore WSL networking. Keep passive listeners
            # but do not route traffic to an old address or replay stack recovery.
            $config = Get-Content -LiteralPath $ConfigPath -Raw | ConvertFrom-Json
            $config.networkingMode = $liveMode
            Write-RelayState $config '' 'WSL reports disconnected networking; forwarding suspended.'
            continue
        }
        if (Test-RelayTargetForServices $currentIp $services) {
            $newIp = $currentIp
        } else {
            [HermesWslRelay]::TargetAddress = ''
            if ($liveMode -eq 'mirrored' -or (-not $liveMode -and $script:RelayTargetMode -eq 'mirrored-localhost')) {
                if ($script:RelayTargetMode -ne 'mirrored-localhost') {
                    Write-RelayLog "Live WSL networking changed to mirrored; switching relay target policy to localhost."
                    $script:RelayTargetMode = 'mirrored-localhost'
                }
                if (-not $stopped -and (Test-RelayTargetForServices '127.0.0.1' $services)) { $newIp = '127.0.0.1' }
            } else {
                if ($liveMode -and $script:RelayTargetMode -ne 'wsl-ip') {
                    Write-RelayLog "Live WSL networking changed to $liveMode; switching relay target policy to WSL IPv4 discovery."
                    $script:RelayTargetMode = 'wsl-ip'
                }
                $newIp = Find-ReachableWslIp $distro $services ([Math]::Min($RefreshSeconds, 8))
            }
        }

        if (-not $newIp -and $EnsureDistroRunning -and ([DateTime]::UtcNow - $lastRecoveryAttempt).TotalSeconds -ge 60) {
            $lastRecoveryAttempt = [DateTime]::UtcNow
            if (Start-HermesStack $distro) {
                if ($script:RelayTargetMode -eq 'mirrored-localhost') {
                    if (Test-RelayTargetForServices '127.0.0.1' $services) { $newIp = '127.0.0.1' }
                } else {
                    $newIp = Find-ReachableWslIp $distro $services 60
                }
            }
        }
        if ($newIp) {
            if ($newIp -ne [HermesWslRelay]::TargetAddress) {
                $oldIp = [HermesWslRelay]::TargetAddress
                [HermesWslRelay]::TargetAddress = $newIp
                Write-RelayLog "WSL target changed $oldIp -> $newIp"
            }
            $config = Get-Content -LiteralPath $ConfigPath -Raw | ConvertFrom-Json
            if ($liveMode) { $config.networkingMode = $liveMode }
            $config.targetMode = $script:RelayTargetMode
            Write-RelayState $config $newIp ''
        } else {
            $config = Get-Content -LiteralPath $ConfigPath -Raw | ConvertFrom-Json
            $unreachableDetail = if ($EnsureDistroRunning) { 'WSL backend temporarily unreachable; recovery will retry.' } else { 'WSL backend temporarily unreachable; passive relay is waiting for the user to start Hermes.' }
            [HermesWslRelay]::TargetAddress = ''
            if ($liveMode) { $config.networkingMode = $liveMode }
            $config.targetMode = $script:RelayTargetMode
            Write-RelayState $config '' $unreachableDetail
        }
    } catch {
        Write-RelayLog ("Refresh warning: " + $_.Exception.Message)
    }
}
