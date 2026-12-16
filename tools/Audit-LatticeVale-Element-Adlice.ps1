# LatticeVale optional Element / Adlice detection triage; 14.7.3 adds relay-only evidence.
# Strictly read-only. Never disables protection, quarantines, restores,
# downloads software, or creates broad exclusions.
[CmdletBinding()]
param(
    [switch]$RelayOnly,
    [ValidateRange(1, 30)]
    [int]$Days = 7
)
$ErrorActionPreference = 'Continue'
if ($RelayOnly) {
    Write-Host '=== LatticeVale | Windows relay security evidence (read-only) ==='
    Write-Host 'Evidence is local and advisory. Matching bytes do not prove a file is safe or an alert is false.'
    Write-Host ('Current audit PowerShell language mode: ' + $ExecutionContext.SessionState.LanguageMode)
    Write-Host 'The scheduled relay engine may have a different effective policy.'
    $repo = Split-Path -Parent $PSScriptRoot
    $manifestPath = Join-Path $repo 'installer\SOURCE-SHA256SUMS.txt'
    $manifest = @{}
    try {
        foreach ($line in (Get-Content -LiteralPath $manifestPath -ErrorAction Stop)) {
            if ($line -match '^([a-fA-F0-9]{64})  (.+)$') {
                $key = $Matches[2]
                if ($manifest.ContainsKey($key)) { throw 'Duplicate manifest entry.' }
                $manifest[$key] = $Matches[1]
            }
        }
    } catch {
        $manifest = @{}
        Write-Warning 'Local source manifest unavailable or invalid; manifest comparison unverified.'
    }
    $targets = @(
        @{ Role='Tailscale WSL relay'; File='LatticeVale-WslNativeRelay.ps1'; Directory=(Join-Path $env:LOCALAPPDATA 'LatticeVale') },
        @{ Role='Native Windows service relay'; File='LatticeVale-WindowsNativeServiceRelay.ps1'; Directory=(Join-Path ([Environment]::GetFolderPath([Environment+SpecialFolder]::ProgramFiles)) 'LatticeVale-PrivilegedRelay') }
    )
    foreach ($target in $targets) {
        $relative = 'LatticeVale-Core/windows/' + $target.File
        $source = Join-Path $repo $relative
        $installed = Join-Path $target.Directory $target.File
        $sourceHash = ''
        try { $sourceHash = (Get-FileHash -LiteralPath $source -Algorithm SHA256 -ErrorAction Stop).Hash } catch { }
        $sourceMatches = [bool]($sourceHash -and $manifest.ContainsKey($relative) -and $sourceHash -eq $manifest[$relative])
        Write-Host ("`n{0}: bundle SHA256={1}; local manifest match={2}" -f $target.Role,$sourceHash,$sourceMatches)
        try {
            $directory = Get-Item -LiteralPath $target.Directory -ErrorAction Stop
            $file = Get-Item -LiteralPath $installed -ErrorAction Stop
            if (-not $directory.PSIsContainer -or $file.PSIsContainer -or
                ($directory.Attributes -band [IO.FileAttributes]::ReparsePoint) -or
                ($file.Attributes -band [IO.FileAttributes]::ReparsePoint)) {
                Write-Warning 'Unexpected file type or reparse point; installed artifact not verified.'
                continue
            }
            $hash = (Get-FileHash -LiteralPath $installed -Algorithm SHA256 -ErrorAction Stop).Hash
            if ($hash -notmatch '^[a-fA-F0-9]{64}$') { throw 'Hash unavailable.' }
            Write-Host ('Installed SHA256: ' + $hash)
            Write-Host ('Installed matches locally manifested bundle: ' + [bool]($sourceMatches -and $hash -eq $sourceHash))
            try {
                $signature = Get-AuthenticodeSignature -LiteralPath $installed -ErrorAction Stop
                Write-Host ('Authenticode status: ' + $signature.Status)
            } catch { Write-Warning 'Authenticode inspection unavailable.' }
        } catch {
            Write-Warning ('Installed relay absent, inaccessible or inspection incomplete; error category: ' + $_.CategoryInfo.Category)
        }
        # Process observations are candidates, not proof of ownership. Do not print command lines.
        try {
            $procs = @(Get-CimInstance Win32_Process -Filter "Name = 'powershell.exe' OR Name = 'pwsh.exe'" -ErrorAction Stop)
            $matching = @($procs | Where-Object {
                $_.CommandLine -and $_.CommandLine.IndexOf($installed,[StringComparison]::OrdinalIgnoreCase) -ge 0
            })
            Write-Host ('Processes referencing installed relay path: ' + $matching.Count)
            Write-Host ('Process command lines unavailable: ' + @($procs | Where-Object { -not $_.CommandLine }).Count)
        } catch { Write-Warning 'Relay process observation unavailable.' }
    }
    try {
        $tasks = @(Get-ScheduledTask -ErrorAction Stop | Where-Object {
            $_.TaskPath -eq '\' -and ($_.TaskName -like 'LatticeVale Tailscale Relay -*' -or $_.TaskName -like 'LatticeVale Native Windows Bridge -*')
        })
        Write-Host ("`nMatching task-name candidates: " + $tasks.Count)
        foreach ($task in $tasks) {
            $kind = if ($task.TaskName -like 'LatticeVale Tailscale Relay -*') { 'Tailscale' } else { 'Native Windows' }
            try {
                $info = Get-ScheduledTaskInfo -TaskName $task.TaskName -TaskPath $task.TaskPath -ErrorAction Stop
                Write-Host ("{0}: state={1}; runLevel={2}; lastResult={3}; lastRun={4}" -f $kind,$task.State,$task.Principal.RunLevel,$info.LastTaskResult,$info.LastRunTime)
            } catch { Write-Warning "$kind task status incomplete." }
        }
    } catch { Write-Warning 'Scheduled-task inspection unavailable.' }
    # Only output event metadata; never dump event messages/XML, paths, or command lines.
    $since = (Get-Date).AddDays(-$Days)
    foreach ($log in @('Microsoft-Windows-CodeIntegrity/Operational','Microsoft-Windows-AppLocker/MSI and Script','Microsoft-Windows-Windows Defender/Operational')) {
        try {
            $events = @(Get-WinEvent -FilterHashtable @{ LogName=$log; StartTime=$since } -MaxEvents 300 -ErrorAction Stop)
            $matched = @($events | Where-Object { $_.ToXml() -match 'LatticeVale-(WslNativeRelay\.ps1|WindowsNativeServiceRelay\.ps1|HiddenWslRelay-[^<\s]+\.vbs)' })
            Write-Host ("`n{0}: inspected={1}; matching relay-name references={2}" -f $log,$events.Count,$matched.Count)
            foreach ($relayEvent in $matched) { Write-Host ("EventID={0}; RecordID={1}; Time={2}" -f $relayEvent.Id,$relayEvent.RecordId,$relayEvent.TimeCreated) }
        } catch {
            Write-Warning ("{0}: no matching time-window records or log unavailable; not evidence of absence." -f $log)
        }
    }
    Write-Host 'Event coverage is bounded to the latest 300 records per channel; references are not causal attribution.'
    Write-Host 'Separately obtain the exact Adlice scan report (detection name, flagged object/path, hash if available, engine/signatures, action and scan time).'
    Write-Host 'Review any suspected false positive with the vendor; do not disable protection, exclude directories, or restore quarantined artifacts automatically.'
    Write-Host 'No scanner settings, files, tasks, services or WSL settings were modified.'
    return
}

Write-Host '=== LatticeVale | Element / Adlice read-only security triage ==='
Write-Host 'LatticeVale runs Matrix Synapse in Docker; Element Desktop is a separate Windows application.'
Write-Host 'An Adlice detection cannot be called a false positive without its exact detection name, target, and verification.'

$paths = [System.Collections.Generic.HashSet[string]]::new([StringComparer]::OrdinalIgnoreCase)
foreach ($p in @(
    (Join-Path $env:LOCALAPPDATA 'Programs\element-desktop\Element.exe'),
    (Join-Path $env:LOCALAPPDATA 'Programs\Element\Element.exe'),
    (Join-Path $env:LOCALAPPDATA 'Element\Element.exe'),
    (Join-Path $env:ProgramFiles 'Element\Element.exe'),
    $(if (${env:ProgramFiles(x86)}) { Join-Path ${env:ProgramFiles(x86)} 'Element\Element.exe' })
)) {
    if (-not [string]::IsNullOrWhiteSpace($p) -and (Test-Path -LiteralPath $p -PathType Leaf)) {
        [void]$paths.Add($p)
    }
}

# Inspect executable paths for running instances; never trust process names
# as proof of authenticity, because malware can also call itself Element.exe.
try {
    $processes = @(Get-CimInstance Win32_Process -Filter "Name = 'Element.exe'" -ErrorAction Stop)
    foreach ($process in $processes) {
        if ($process.ExecutablePath -and (Test-Path -LiteralPath $process.ExecutablePath -PathType Leaf)) {
            [void]$paths.Add([string]$process.ExecutablePath)
        }
    }
    Write-Host ("Running Element.exe instances: {0}" -f $processes.Count)
} catch {
    Write-Warning ('Could not inspect process paths: ' + $_.Exception.Message)
}

if ($paths.Count -eq 0) {
    Write-Host 'No Element Desktop executable found in common locations or the running process list.'
    Write-Host 'If Adlice flagged a different path, inspect THAT exact path in its scan report.'
}
foreach ($path in $paths) {
    Write-Host "`nExecutable: $path"
    try {
        $file = Get-Item -LiteralPath $path -ErrorAction Stop
        $signature = Get-AuthenticodeSignature -LiteralPath $path -ErrorAction Stop
        $hash = Get-FileHash -LiteralPath $path -Algorithm SHA256 -ErrorAction Stop
        $publisher = if ($signature.SignerCertificate) { $signature.SignerCertificate.Subject } else { '(none)' }
        Write-Host ('File version: ' + $file.VersionInfo.FileVersion)
        Write-Host ('Product name: ' + $file.VersionInfo.ProductName)
        Write-Host ('Signature status: ' + [string]$signature.Status)
        Write-Host ('Signer subject: ' + $publisher)
        Write-Host ('SHA256: ' + $hash.Hash)
        if ($signature.Status -ne 'Valid') {
            Write-Warning 'Signature not verified. Do NOT make antivirus exclusions. Investigate the detected file first.'
        } else {
            Write-Host 'Valid signature is supporting evidence, not proof that Adlice detection is erroneous.'
        }
    } catch {
        Write-Warning ('Element file audit failed: ' + $_.Exception.Message)
    }
}
Write-Host "`n=== Follow-up for an Adlice alert ==="
Write-Host 'In Adlice Protect (RogueKiller): open History > Reporting or the scan Results > Report.'
Write-Host 'Export the detection category/name, EXACT file/registry path, SHA256, and engine/signature version.'
Write-Host 'Check that the flagged file is the verified installed Element executable, not an unrelated file with a similar name.'
Write-Host 'Update Adlice signatures and Element from its official distribution channel; report suspected false positives to Adlice.'
Write-Host 'Never disable Adlice or automatically whitelist a directory; exclusions hide real threats.'
Write-Host 'If Element Desktop cannot be trusted or is quarantined, use https://app.element.io/ temporarily.'
Write-Host 'No scanner settings, files, registries, or services were modified.'
