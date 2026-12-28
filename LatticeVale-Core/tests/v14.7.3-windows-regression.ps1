#Requires -Version 5.1
# Isolated behavioral fixtures for the actual installer functions. No system
# task, WinGet executable, WSL distro, registry, or installed stack is accessed.
$ErrorActionPreference = 'Stop'
$source = Join-Path (Split-Path -Parent $PSScriptRoot) 'Install-LatticeVale.ps1'
$tokens = $null
$errors = $null
$ast = [System.Management.Automation.Language.Parser]::ParseFile($source, [ref]$tokens, [ref]$errors)
if ($errors.Count -ne 0) { throw 'Installer parser errors.' }
foreach ($name in @('Get-OptionValue','ConvertTo-LatticeValeComparableVersion','Get-LatticeValeRepairOriginInfo','Test-WingetPackageInstalled','Invoke-LatticeValeBridgeRefresh')) {
    $nodes = @($ast.FindAll({ param($node) $node -is [System.Management.Automation.Language.FunctionDefinitionAst] -and $node.Name -eq $name }, $true))
    if ($nodes.Count -ne 1) { throw "Ambiguous or missing fixture function $name" }
    . ([scriptblock]::Create($nodes[0].Extent.Text))
}

function Get-Command { [CmdletBinding()] param([string]$Name) if ($Name -eq 'winget.exe' -and $script:WingetAvailable) { [pscustomobject]@{ Source='fixture-only' } } }
function Invoke-NativeProcessCapture { param($FilePath,$Arguments,$TimeoutSeconds) $script:WingetResult }
function Assert-Equal($Actual,$Expected,[string]$Label) {
    if ($null -eq $Expected) { if ($null -ne $Actual) { throw "Expected null: $Label" }; return }
    if ($null -eq $Actual -or $Actual -cne $Expected) { throw "Unexpected result: $Label" }
}
$script:WingetAvailable = $true
foreach ($case in @(
    @{ Exit=0; Timeout=$false; StdOut='Obsidian Obsidian.Obsidian 1.0'; Expected=$true },
    @{ Exit=0; Timeout=$false; StdOut=''; Expected=$false },
    @{ Exit=-1978335212; Timeout=$false; StdOut=''; Expected=$false },
    @{ Exit=-1; Timeout=$false; StdOut='Obsidian.Obsidian'; Expected=$null },
    @{ Exit=-1978335212; Timeout=$true; StdOut=''; Expected=$null }
)) {
    $script:WingetResult = [pscustomobject]@{ ExitCode=$case.Exit; TimedOut=$case.Timeout; Success=($case.Exit -eq 0); StdOut=$case.StdOut; Text='Diagnostic may mention Obsidian.Obsidian' }
    Assert-Equal (Test-WingetPackageInstalled 'Obsidian.Obsidian') $case.Expected "WinGet exit $($case.Exit), timeout $($case.Timeout)"
}
$script:WingetAvailable = $false
Assert-Equal (Test-WingetPackageInstalled 'Obsidian.Obsidian') $null 'missing WinGet'

function Invoke-WslDirectCapture { param($Name,$User,$Command,$Arguments,$TimeoutSeconds) [pscustomobject]@{ Success=$true; Text=(@{installerVersion=$script:StateVersion} | ConvertTo-Json -Compress) } }
foreach ($case in @(
    @{ Option='14.7.2'; State='14.7.2'; Schema=24; Migration=$false; Supported=$true },
    @{ Option='14.7.2'; State=''; Schema=24; Migration=$false; Supported=$true },
    @{ Option='14.7.2'; State='14.7.1'; Schema=24; Migration=$true; Supported=$true },
    @{ Option='14.7.2'; State='14.7.2'; Schema=23; Migration=$true; Supported=$true },
    @{ Option='14.7.1'; State='14.7.1'; Schema=24; Migration=$true; Supported=$true },
    @{ Option='14.7.4'; State='14.7.4'; Schema=24; Migration=$true; Supported=$false },
    @{ Option='14.7.3'; State='14.7.3'; Schema=24; Migration=$false; Supported=$true }
)) {
    $script:StateVersion = $case.State
    $opts = [pscustomobject]@{ installerVersion=$case.Option; schema=$case.Schema }
    $result = Get-LatticeValeRepairOriginInfo 'fixture' 'fixture' '/home/fixture' $opts '14.7.3' 24 13
    Assert-Equal $result.NeedsMigration $case.Migration "migration $($case.Option)/$($case.State)/$($case.Schema)"
    Assert-Equal $result.Supported $case.Supported 'supported version'
}

# Scoped same-schema 14.7.4 -> 14.7.5 maintenance upgrade.
$script:StateVersion='14.7.4'
$opts=[pscustomobject]@{ installerVersion='14.7.4'; schema=24 }
$result=Get-LatticeValeRepairOriginInfo 'fixture' 'fixture' '/home/fixture' $opts '14.7.5' 24 13
Assert-Equal $result.NeedsMigration $false '14.7.5 scoped maintenance migration'
Assert-Equal $result.Supported $true '14.7.5 supported upgrade'

function Get-ScheduledTask { [CmdletBinding()] param($TaskName) [pscustomobject]@{ State=$script:TaskState } }
function Start-ScheduledTask { [CmdletBinding()] param($TaskName)
    $script:StartCalls++
    if ($script:StartMode -eq 'failure') { throw 'fixture start refused' }
    $script:TaskState = 'Running'
    if ($script:StartMode -eq 'race') { throw 'fixture concurrent start' }
}
function Get-LatticeValeBridgeLastTargetAddress { param($Paths) '172.19.0.2' }
function Test-LocalTcpPort { param($Port) $true }
function Test-HttpEndpointNoProxy { param($Url,$Seconds) $script:HttpChecks++; $true }
function Get-LatticeValeBridgeLogTail { param($Paths,$Count) '' }
function Get-ScheduledTaskInfo { [CmdletBinding()] param($TaskName) [pscustomobject]@{ LastTaskResult=0 } }
function Write-Info { param($Message) }
$tmp = Join-Path ([IO.Path]::GetTempPath()) ('lv-relay-fixture-' + [guid]::NewGuid().ToString('N') + '.json')
try {
    @{ services=@(@{ enabled=$true; bridgePort=19119; probePath='/' },@{ enabled=$true; bridgePort=18008; probePath='/health' }) } | ConvertTo-Json -Depth 4 | Set-Content -LiteralPath $tmp -Encoding ASCII
    $paths = [pscustomobject]@{ TaskName='fixture-no-real-task'; Config=$tmp }
    foreach ($case in @(
        @{ State='Running'; Mode='failure'; Calls=0; Ready=$true },
        @{ State='Ready'; Mode='success'; Calls=1; Ready=$true },
        @{ State='Ready'; Mode='race'; Calls=1; Ready=$true },
        @{ State='Ready'; Mode='failure'; Calls=1; Ready=$false }
    )) {
        $script:TaskState = $case.State; $script:StartMode = $case.Mode; $script:StartCalls = 0; $script:HttpChecks = 0
        Assert-Equal (Invoke-LatticeValeBridgeRefresh $paths 5) $case.Ready "relay $($case.State)/$($case.Mode)"
        Assert-Equal $script:StartCalls $case.Calls 'start count'
        Assert-Equal $script:HttpChecks $(if ($case.Ready) { 2 } else { 0 }) 'endpoint verification count'
    }
} finally { Remove-Item -LiteralPath $tmp -Force -ErrorAction SilentlyContinue }
Write-Host '14.7.3 isolated WinGet, maintenance upgrade and relay behavior: PASS'

# Run both actual normalization functions in isolation under Windows PowerShell and pwsh.
foreach ($relative in @('Install-LatticeVale.ps1','windows/LatticeVale-WslNativeRelay.ps1')) {
    $file = Join-Path (Split-Path -Parent $PSScriptRoot) $relative
    $tokens = $null; $errors = $null
    $tree = [System.Management.Automation.Language.Parser]::ParseFile($file, [ref]$tokens, [ref]$errors)
    if ($errors.Count) { throw "Parser errors in $relative" }
    $nodes = @($tree.FindAll({ param($node) $node -is [System.Management.Automation.Language.FunctionDefinitionAst] -and $node.Name -eq 'ConvertTo-LatticeValeWslNetworkingMode' }, $true))
    if ($nodes.Count -ne 1) { throw "Missing or duplicate mode classifier in $relative" }
    . ([scriptblock]::Create($nodes[0].Extent.Text))
    foreach ($case in @(
        @{ Raw='nat'; Expected='nat' }, @{ Raw=' MIRRORED '; Expected='mirrored' },
        @{ Raw='virtioproxy'; Expected='virtioproxy' }, @{ Raw='Consomme'; Expected='virtioproxy' },
        @{ Raw="warning`nconsomme"; Expected='virtioproxy' }, @{ Raw="nat`nconsomme"; Expected='' },
        @{ Raw='none'; Expected='none' }, @{ Raw='bridged'; Expected='bridged' },
        @{ Raw='future-mode'; Expected='' }, @{ Raw=''; Expected='' }
    )) { Assert-Equal (ConvertTo-LatticeValeWslNetworkingMode $case.Raw) $case.Expected "$relative $($case.Raw)" }
}
Write-Host '14.7.3 WSL networking normalization: PASS'

foreach ($relative in @('Install-LatticeVale.ps1','windows/LatticeVale-WslNativeRelay.ps1')) {
    $file = Join-Path (Split-Path -Parent $PSScriptRoot) $relative
    $tokens = $null; $errors = $null
    $tree = [System.Management.Automation.Language.Parser]::ParseFile($file, [ref]$tokens, [ref]$errors)
    if ($errors.Count) { throw "Parser errors in $relative" }
    $nodes = @($tree.FindAll({ param($node) $node -is [System.Management.Automation.Language.FunctionDefinitionAst] -and $node.Name -eq 'ConvertFrom-LatticeValeWslIpv4Candidates' }, $true))
    if ($nodes.Count -ne 1) { throw "Missing IP classifier in $relative" }
    . ([scriptblock]::Create($nodes[0].Extent.Text))
    $ips = @(ConvertFrom-LatticeValeWslIpv4Candidates '2: eth0 inet 172.19.10.4/20 brd 172.19.15.255 scope global eth0' 'eth0')
    Assert-Equal ($ips -join ',') '172.19.10.4' "$relative inet only"
    $ips = @(ConvertFrom-LatticeValeWslIpv4Candidates '127.0.0.1 0.0.0.0 169.254.2.1 224.0.0.1 255.255.255.255 172.19.10.4 172.19.10.4 172.18.0.1' 'hostname')
    Assert-Equal ($ips -join ',') '172.19.10.4,172.18.0.1' "$relative exact usable addresses"
}
$nodes = @($ast.FindAll({ param($node) $node -is [System.Management.Automation.Language.FunctionDefinitionAst] -and $node.Name -eq 'Test-LatticeValeLocalHttpStatus' }, $true))
if ($nodes.Count -ne 1) { throw 'Missing local HTTP classifier' }
. ([scriptblock]::Create($nodes[0].Extent.Text))
foreach ($case in @(
    @{ Code=200; Service='Hermes API'; Expected=$true }, @{ Code=401; Service='Hermes API'; Expected=$false },
    @{ Code=302; Service='Dashboard'; Expected=$true }, @{ Code=401; Service='Dashboard'; Expected=$true },
    @{ Code=404; Service='Dashboard'; Expected=$false }, @{ Code=200; Service='Matrix'; Expected=$true },
    @{ Code=302; Service='Matrix'; Expected=$false }, @{ Code=503; Service='Honcho'; Expected=$false },
    @{ Code=0; Service='SearXNG'; Expected=$false }
)) { Assert-Equal (Test-LatticeValeLocalHttpStatus $case.Code $case.Service) $case.Expected "HTTP $($case.Service)/$($case.Code)" }
Write-Host '14.7.3 WSL IPv4 and HTTP status classifiers: PASS'


# The selectors use $PSScriptRoot to locate their bundle source. An in-memory
# ScriptBlock.Create loses that file origin. Dot-source only the AST-extracted
# functions from an isolated temporary script, never the full installer.
$selectorFixtureDir = Join-Path ([IO.Path]::GetTempPath()) ('lv-relay-selectors-' + [guid]::NewGuid().ToString('N'))
try {
    New-Item -ItemType Directory -Path $selectorFixtureDir -ErrorAction Stop | Out-Null
    $selectorFixtureFile = Join-Path $selectorFixtureDir 'relay-functions.ps1'
    $definitions = foreach ($name in @('Get-LatticeValeRelaySelfTestStatus','Test-LatticeValeRelaySourceIntegrity','Select-LatticeValeRelayPowerShell','Select-LatticeValeNativeServicePowerShell')) {
        $nodes = @($ast.FindAll({ param($node) $node -is [System.Management.Automation.Language.FunctionDefinitionAst] -and $node.Name -eq $name }, $true))
        if ($nodes.Count -ne 1) { throw "Missing or duplicate $name" }
        $nodes[0].Extent.Text
    }
    Set-Content -LiteralPath $selectorFixtureFile -Value ($definitions -join "`n`n") -Encoding UTF8 -ErrorAction Stop
    . $selectorFixtureFile
    foreach ($case in @(
        @{ Code=0; Text='LV_RELAY_SELFTEST_PASS'; Out='LV_RELAY_SELFTEST_PASS'; Native=$null; Timeout=$false; Expected='PASSED' },
        @{ Code=0; Text=''; Out=''; Native=$null; Timeout=$false; Expected='UNVERIFIED' },
        @{ Code=1; Text='LV_RELAY_POLICY_BLOCKED: test'; Out=''; Native=$null; Timeout=$false; Expected='SECURITY_REFUSED' },
        @{ Code=1; Text='PSSecurityException'; Out=''; Native=$null; Timeout=$false; Expected='SECURITY_REFUSED' },
        @{ Code=-1; Text=''; Out=''; Native=225; Timeout=$false; Expected='SECURITY_REFUSED' },
        @{ Code=-1; Text=''; Out=''; Native=226; Timeout=$false; Expected='SECURITY_REFUSED' },
        @{ Code=-1; Text=''; Out=''; Native=577; Timeout=$false; Expected='SECURITY_REFUSED' },
        @{ Code=-1; Text=''; Out=''; Native=1260; Timeout=$false; Expected='SECURITY_REFUSED' },
        @{ Code=1; Text='LV_RELAY_COMPILATION_FAILED: test'; Out=''; Native=$null; Timeout=$false; Expected='COMPILATION_FAILED' },
        @{ Code=1; Text='ordinary backend failure'; Out=''; Native=$null; Timeout=$false; Expected='FAILED' },
        @{ Code=-1; Text=''; Out=''; Native=$null; Timeout=$true; Expected='TIMED_OUT' },
        @{ Code=0; Text='prefix LV_RELAY_SELFTEST_PASS'; Out='prefix LV_RELAY_SELFTEST_PASS'; Native=$null; Timeout=$false; Expected='UNVERIFIED' },
        @{ Code=1; Text='LV_RELAY_SELFTEST_PASS'; Out='LV_RELAY_SELFTEST_PASS'; Native=$null; Timeout=$false; Expected='FAILED' }
    )) {
        $probe = [pscustomobject]@{ Success=($case.Code -eq 0); ExitCode=$case.Code; Text=$case.Text; StdOut=$case.Out; NativeErrorCode=$case.Native; TimedOut=$case.Timeout }
        Assert-Equal (Get-LatticeValeRelaySelfTestStatus $probe) $case.Expected 'relay self-test evidence classification'
    }
    # Verify actual hash behavior with isolated temporary artifacts, before mocking.
    $fixtureDir = Join-Path ([IO.Path]::GetTempPath()) ('lv-relay-integrity-' + [guid]::NewGuid().ToString('N'))
    try {
        New-Item -ItemType Directory -Path $fixtureDir | Out-Null
        $sourceFile = Join-Path $fixtureDir 'source.ps1'
        $installedFile = Join-Path $fixtureDir 'installed.ps1'
        Set-Content -LiteralPath $sourceFile -Value 'test bytes' -Encoding ASCII
        Copy-Item -LiteralPath $sourceFile -Destination $installedFile
        $fixturePaths = [pscustomobject]@{ Script=$installedFile }
        Assert-Equal (Test-LatticeValeRelaySourceIntegrity $fixturePaths $sourceFile) $true 'matching local source'
        Set-Content -LiteralPath $installedFile -Value 'different bytes' -Encoding ASCII
        Assert-Equal (Test-LatticeValeRelaySourceIntegrity $fixturePaths $sourceFile) $false 'modified local source'
        Remove-Item -LiteralPath $installedFile -Force
        Assert-Equal (Test-LatticeValeRelaySourceIntegrity $fixturePaths $sourceFile) $false 'missing local source'
    } finally { Remove-Item -LiteralPath $fixtureDir -Recurse -Force -ErrorAction SilentlyContinue }
    function Test-LatticeValeRelaySourceIntegrity {
        param($Paths,$Source)
        Assert-Equal $Source $script:ExpectedRelaySource 'selector bundle source path'
        $script:IntegrityChecks++
        return [bool]($script:RelayIntegrity -and ($script:IntegrityFailureAt -eq 0 -or $script:IntegrityChecks -lt $script:IntegrityFailureAt))
    }
    function Get-LatticeValeRelayPowerShellCandidates { 'fixture-engine-1'; 'fixture-engine-2' }
    function Get-LatticeValeRelayArguments { param($Paths,$EnsureStackRunning,[switch]$SelfTest) @('fixture') }
    function Get-LatticeValeNativeServiceRelayArguments { param($Paths,[switch]$SelfTest) @('fixture') }
    function Get-SafeDiagnosticExcerpt { param($Text,$MaxLength) $Text }
    function Invoke-NativeProcessCapture {
        param($FilePath,$Arguments,$TimeoutSeconds)
        $script:EngineCalls++
        if ($script:EngineCalls -eq 1) { return $script:FirstProbe }
        return [pscustomobject]@{ Success=$true; ExitCode=0; Text='LV_RELAY_SELFTEST_PASS'; StdOut='LV_RELAY_SELFTEST_PASS'; TimedOut=$false }
    }
    function Add-Content { [CmdletBinding()] param($LiteralPath,$Value,$Encoding) }
    $paths = [pscustomobject]@{ Directory=$PSScriptRoot; Log='fixture-only'; Script='fixture-only' }
    foreach ($selector in @('Select-LatticeValeRelayPowerShell','Select-LatticeValeNativeServicePowerShell')) {
        $relayRelativePath = if ($selector -eq 'Select-LatticeValeRelayPowerShell') { 'windows\LatticeVale-WslNativeRelay.ps1' } else { 'windows\LatticeVale-WindowsNativeServiceRelay.ps1' }
        $script:ExpectedRelaySource = Join-Path $selectorFixtureDir $relayRelativePath
        foreach ($case in @(
            @{ Integrity=$false; Code=1; Text=''; Native=$null; Calls=0; Expected='' },
            @{ Integrity=$true; Code=1; Text='LV_RELAY_POLICY_BLOCKED: test'; Native=$null; Calls=1; Expected='' },
            @{ Integrity=$true; Code=1; Text='LV_RELAY_COMPILATION_FAILED: test'; Native=$null; Calls=1; Expected='' },
            @{ Integrity=$true; Code=-1; Text=''; Native=225; Calls=1; Expected='' },
            @{ Integrity=$true; Code=0; Text=''; Native=$null; Calls=1; Expected='' },
            @{ Integrity=$true; Code=1; Text='ordinary backend failure'; Native=$null; Calls=2; Expected='fixture-engine-2' },
            @{ Integrity=$true; Code=1; Text='ordinary backend failure'; Native=$null; FailureAt=3; Calls=1; Expected='' },
            @{ Integrity=$true; Code=0; Text='LV_RELAY_SELFTEST_PASS'; Native=$null; FailureAt=3; Calls=1; Expected='' },
            @{ Integrity=$true; Code=0; Text='LV_RELAY_SELFTEST_PASS'; Native=$null; Calls=1; Expected='fixture-engine-1' }
        )) {
            $script:RelayIntegrity = $case.Integrity; $script:EngineCalls = 0
            $script:IntegrityChecks = 0; $script:IntegrityFailureAt = [int]$case.FailureAt
            $script:FirstProbe = [pscustomobject]@{ Success=($case.Code -eq 0); ExitCode=$case.Code; Text=$case.Text; StdOut=$case.Text; NativeErrorCode=$case.Native; TimedOut=$false }
            $actual = if ($selector -eq 'Select-LatticeValeRelayPowerShell') { & $selector $paths $false } else { & $selector $paths }
            Assert-Equal $actual $case.Expected "$selector result"
            Assert-Equal $script:EngineCalls $case.Calls "$selector engine calls"
        }
    }
} finally {
    Remove-Item -LiteralPath $selectorFixtureDir -Recurse -Force -ErrorAction SilentlyContinue
}
Write-Host '14.7.3 relay policy/integrity/self-test selection fixtures: PASS'


# Test actual argument/ownership functions on disposable links, never Desktop links.
foreach ($name in @('Test-LatticeValeShortcutArguments','Test-LatticeValeShortcutOwned','ConvertTo-WindowsProcessArgument','New-LatticeValeDesktopShortcut','Test-LatticeValeMatrixIdentityDiscovery','Test-MatrixTailscaleClientPathViaIpv4')) {
    $nodes = @($ast.FindAll({ param($node) $node -is [System.Management.Automation.Language.FunctionDefinitionAst] -and $node.Name -eq $name }, $true))
    if ($nodes.Count -ne 1) { throw "Missing or duplicate maintenance fixture function $name" }
    . ([scriptblock]::Create($nodes[0].Extent.Text))
}
$shortcutFixtureDir = Join-Path ([IO.Path]::GetTempPath()) ('lv-shortcut-fixture-' + [guid]::NewGuid().ToString('N'))
try {
    New-Item -ItemType Directory -Path $shortcutFixtureDir | Out-Null
    $fixturePaths = [pscustomobject]@{
        Directory=$shortcutFixtureDir; Helper=(Join-Path $shortcutFixtureDir 'helper file.ps1'); Config=(Join-Path $shortcutFixtureDir 'config file.json')
        StartShortcut=(Join-Path $shortcutFixtureDir 'Start.lnk'); ShutdownShortcut=(Join-Path $shortcutFixtureDir 'Shutdown.lnk')
    }
    Assert-Equal (New-LatticeValeDesktopShortcut $fixturePaths.StartShortcut 'Start' $fixturePaths 'fixture') $true 'temporary start shortcut creation'
    Assert-Equal (New-LatticeValeDesktopShortcut $fixturePaths.ShutdownShortcut 'Shutdown' $fixturePaths 'fixture') $true 'temporary shutdown shortcut creation'
    Assert-Equal (Test-LatticeValeShortcutOwned $fixturePaths.StartShortcut $fixturePaths) $true 'exact shortcut owner'
    $link=(New-Object -ComObject WScript.Shell).CreateShortcut($fixturePaths.StartShortcut)
    $originalArgs=[string]$link.Arguments
    Assert-Equal (Test-LatticeValeShortcutArguments $originalArgs $fixturePaths.Helper $fixturePaths.Config 'Start') $true 'complete correct args'
    Assert-Equal (Test-LatticeValeShortcutArguments $originalArgs $fixturePaths.Helper $fixturePaths.Config 'Shutdown') $false 'wrong action'
    Assert-Equal (Test-LatticeValeShortcutArguments ($originalArgs + ' -Action Shutdown') $fixturePaths.Helper $fixturePaths.Config 'Start') $false 'extra args rejected'
    Assert-Equal (Test-LatticeValeShortcutArguments ($originalArgs.Replace($fixturePaths.Helper,$fixturePaths.Helper+'.other')) $fixturePaths.Helper $fixturePaths.Config 'Start') $false 'substring owner rejected'
    $stamp=[DateTime]::UtcNow.AddDays(-1)
    [IO.File]::SetLastWriteTimeUtc($fixturePaths.StartShortcut,$stamp)
    $stamp=[IO.File]::GetLastWriteTimeUtc($fixturePaths.StartShortcut)
    Assert-Equal (New-LatticeValeDesktopShortcut $fixturePaths.StartShortcut 'Start' $fixturePaths 'fixture') $true 'existing shortcut accepted'
    Assert-Equal ([IO.File]::GetLastWriteTimeUtc($fixturePaths.StartShortcut)) $stamp 'no rewrite for valid shortcut'
    $link.Arguments=$originalArgs.Replace('-Action Start','-Action Shutdown'); $link.Save()
    Assert-Equal (Test-LatticeValeShortcutOwned $fixturePaths.StartShortcut $fixturePaths) $false 'misdirected action is not owned'
    Assert-Equal (New-LatticeValeDesktopShortcut $fixturePaths.StartShortcut 'Start' $fixturePaths 'fixture') $false 'conflicting shortcut preserved'
} finally { Remove-Item -LiteralPath $shortcutFixtureDir -Recurse -Force -ErrorAction SilentlyContinue }
Write-Host '14.7.3 shortcut exact ownership and idempotence fixtures: PASS'

function Get-Command { [CmdletBinding()] param([string]$Name) if ($Name -eq 'curl.exe') { [pscustomobject]@{Source='fixture-curl'} } }
function Invoke-NativeProcessCapture {
    param($FilePath,$Arguments,$TimeoutSeconds)
    $script:DiscoveryCalls++
    Assert-Equal $FilePath 'fixture-curl' 'curl fixture source'
    Assert-Equal $TimeoutSeconds 12 'bounded identity probe'
    Assert-Equal ($Arguments -contains '--disable') $true 'ignore ambient curl config'
    Assert-Equal ($Arguments -contains '--insecure') $false 'TLS verification retained'
    Assert-Equal ($Arguments -contains '--location') $false 'no unverified redirect'
    Assert-Equal $Arguments[-1] 'https://old.tail123.ts.net/.well-known/matrix/client' 'identity-domain URL, standard port'
    return $script:DiscoveryProbe
}
$script:DiscoveryCalls=0
foreach ($case in @(
    @{ Name='old.tail123.ts.net'; Status='200'; Url='https://new.tail123.ts.net/'; Expected=$true; Calls=1 },
    @{ Name='old.tail123.ts.net'; Status='200'; Url='https://other.tail123.ts.net/'; Expected=$false; Calls=1 },
    @{ Name='old.tail123.ts.net'; Status='302'; Url='https://new.tail123.ts.net/'; Expected=$false; Calls=1 },
    @{ Name='old.tail999.ts.net'; Status='200'; Url='https://new.tail123.ts.net/'; Expected=$false; Calls=0 },
    @{ Name='old.tail123.ts.net:444'; Status='200'; Url='https://new.tail123.ts.net/'; Expected=$false; Calls=0 },
    @{ Name='hermes.local'; Status='200'; Url='https://new.tail123.ts.net/'; Expected=$false; Calls=0 }
)) {
    $script:DiscoveryCalls=0
    $body=@{'m.homeserver'=@{base_url=$case.Url}} | ConvertTo-Json -Compress
    $script:DiscoveryProbe=[pscustomobject]@{Success=$true; StdOut=($body + "`n__LATTICEVALE_MXID_STATUS__:" + $case.Status)}
    Assert-Equal (Test-LatticeValeMatrixIdentityDiscovery $case.Name 'new.tail123.ts.net' 'https://new.tail123.ts.net/') $case.Expected 'delegated identity discovery'
    Assert-Equal $script:DiscoveryCalls $case.Calls 'identity probe boundary'
}
Write-Host '14.7.3 Matrix identity delegation fixtures: PASS'


# The direct service probe must use the same curl configuration boundary as the
# identity probe. Simulate IPv4 failure followed by IPv6 success; no network IO.
foreach ($name in @('Invoke-TailscaleHttpsProbeViaIpv4','Get-TailscaleHttpsUrl')) {
    $nodes = @($ast.FindAll({ param($node) $node -is [System.Management.Automation.Language.FunctionDefinitionAst] -and $node.Name -eq $name }, $true))
    if ($nodes.Count -ne 1) { throw "Missing or duplicate HTTPS fixture function $name" }
    . ([scriptblock]::Create($nodes[0].Extent.Text))
}
function Write-RemoteAccessLog { param($Message) }
function Get-SafeDiagnosticExcerpt { param($Text,$MaxLength) $Text }
function Invoke-NativeProcessCapture {
    param($FilePath,$Arguments,$TimeoutSeconds)
    $script:HttpsCalls++
    Assert-Equal $Arguments[0] '--disable' 'curl default config disabled as first argument'
    Assert-Equal ($Arguments -contains '--proto') $true 'protocol constrained'
    Assert-Equal ($Arguments -contains '=https') $true 'HTTPS only'
    Assert-Equal ($Arguments -contains '--insecure') $false 'TLS verification retained'
    Assert-Equal ($Arguments -contains '--location') $false 'no unverified redirects'
    Assert-Equal $TimeoutSeconds 20 'bounded HTTPS probe'
    if ($script:HttpsCalls -eq 1) { return [pscustomobject]@{Success=$false;StdOut='';Text='fixture IPv4 failed'} }
    Assert-Equal ($Arguments -contains 'test.tail123.ts.net:9443:[fd7a:115c:a1e0::1]') $true 'IPv6 resolve mapping'
    return [pscustomobject]@{Success=$true;StdOut="{} `n__LATTICEVALE_HTTP_STATUS__:200";Text=''}
}
$script:HttpsCalls=0
$result=Invoke-TailscaleHttpsProbeViaIpv4 'test.tail123.ts.net' '100.64.0.1' 9443 '/' 'fd7a:115c:a1e0::1'
Assert-Equal $result.Success $true 'IPv6 fallback with direct HTTPS'
Assert-Equal $script:HttpsCalls 2 'two family attempts'
Write-Host '14.7.4 direct HTTPS configuration isolation fixtures: PASS'


# Exercise the shipped finalizer against disposable source trees. A malformed
# second path must not delete the valid first file, and a junction must not
# expose external contents to cleanup.
$cleanupTool = Join-Path (Split-Path -Parent (Split-Path -Parent $PSScriptRoot)) 'tools/Finalize-LatticeVale-OverwritePatch.ps1'
$cleanupRoot = Join-Path ([IO.Path]::GetTempPath()) ('lv-cleanup-' + [guid]::NewGuid().ToString('N'))
$sampleRoot = Join-Path $cleanupRoot 'source tree'
$outsideRoot = Join-Path $cleanupRoot 'outside'
$junction = Join-Path $sampleRoot 'linked'
try {
    New-Item -ItemType Directory -Path (Join-Path $sampleRoot 'installer'),$outsideRoot | Out-Null
    $list = Join-Path $sampleRoot 'installer/PATCH-DELETE.txt'
    $old = Join-Path $sampleRoot 'old.py'
    $sentinel = Join-Path $outsideRoot 'keep.py'
    Set-Content -LiteralPath $old -Value 'old' -Encoding Ascii
    Set-Content -LiteralPath $sentinel -Value 'keep' -Encoding Ascii
    Set-Content -LiteralPath $list -Value @('old.py','../outside/keep.py') -Encoding Ascii
    $refused=$false
    try { & $cleanupTool -Root $sampleRoot } catch { $refused=$true }
    Assert-Equal $refused $true 'escaping path refused'
    Assert-Equal (Test-Path -LiteralPath $old) $true 'full-list preflight preserves first file'
    New-Item -ItemType Junction -Path $junction -Target $outsideRoot | Out-Null
    Set-Content -LiteralPath $list -Value @('old.py','linked/keep.py') -Encoding Ascii
    $refused=$false
    try { & $cleanupTool -Root $sampleRoot } catch { $refused=$true }
    Assert-Equal $refused $true 'junction ancestor refused'
    Assert-Equal (Test-Path -LiteralPath $sentinel) $true 'outside source preserved'
    Assert-Equal (Test-Path -LiteralPath $old) $true 'preflight leaves valid path intact'
    Set-Content -LiteralPath $list -Value @('old.py','installer') -Encoding Ascii
    $refused=$false
    try { & $cleanupTool -Root $sampleRoot } catch { $refused=$true }
    Assert-Equal $refused $true 'directory removal refused'
    Assert-Equal (Test-Path -LiteralPath $old) $true 'directory refusal preserves first file'
    Set-Content -LiteralPath $list -Value @('old.py','absent.py') -Encoding Ascii
    & $cleanupTool -Root $sampleRoot
    Assert-Equal (Test-Path -LiteralPath $old) $false 'ordinary obsolete file removed'
    & $cleanupTool -Root $sampleRoot
    Assert-Equal (Test-Path -LiteralPath $sentinel) $true 'idempotent cleanup preserves outside source'
} finally {
    if (Test-Path -LiteralPath $junction) { [IO.Directory]::Delete($junction) }
    Remove-Item -LiteralPath $cleanupRoot -Recurse -Force -ErrorAction SilentlyContinue
}
Write-Host '14.7.4 overwrite cleanup safety fixtures: PASS'
