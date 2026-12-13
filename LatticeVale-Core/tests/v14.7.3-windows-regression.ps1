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
