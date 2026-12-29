#Requires -Version 5.1
# Isolated, filesystem-only source verifier regression. No installer or WSL execution.
[CmdletBinding()]
param()
$ErrorActionPreference = 'Stop'
Set-StrictMode -Version 2.0
$repoRoot = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..\..'))
. (Join-Path $repoRoot 'tools\ReleaseManifest.ps1')
$manifestSource = Join-Path $repoRoot 'installer\SOURCE-SHA256SUMS.txt'
$fixture = Join-Path ([IO.Path]::GetTempPath()) ('lv-source-metadata-' + [guid]::NewGuid().ToString('N'))
$manifestFixture = Join-Path $fixture 'installer\SOURCE-SHA256SUMS.txt'
$metadataNames = @('.gitattributes','.gitignore','.github/ISSUE_TEMPLATE/config.yml')

function Assert-Rejected([scriptblock]$Action, [string]$Pattern, [string]$Label) {
    $rejected = $false
    try { & $Action | Out-Null } catch {
        $rejected = $true
        if ($_.Exception.Message -notmatch $Pattern) {
            throw "Wrong rejection reason for $Label : $($_.Exception.Message)"
        }
    }
    if (-not $rejected) { throw "Expected rejection: $Label" }
}

function Assert-Verified([string]$Label) {
    $count = Test-LatticeValeSourceManifest -ReleaseRoot $fixture -ManifestPath $manifestFixture
    if ($count -ne $script:listedCount) { throw "Unexpected file count for $Label : $count" }
}

try {
    New-Item -ItemType Directory -Path $fixture -ErrorAction Stop | Out-Null
    $script:listedCount = 0
    foreach ($line in Get-Content -LiteralPath $manifestSource) {
        if ($line -match '^([0-9a-fA-F]{64})  (.+)$') {
            $relative = $Matches[2]
            $source = Join-Path $repoRoot ($relative.Replace('/', '\'))
            $target = Join-Path $fixture ($relative.Replace('/', '\'))
            New-Item -ItemType Directory -Path (Split-Path -Parent $target) -Force | Out-Null
            Copy-Item -LiteralPath $source -Destination $target
            $script:listedCount++
        }
    }
    Copy-Item -LiteralPath $manifestSource -Destination $manifestFixture
    Assert-Verified 'clean release tree'

    foreach ($name in $metadataNames) {
        $path = Join-Path $fixture ($name.Replace('/', '\'))
        New-Item -ItemType Directory -Path (Split-Path -Parent $path) -Force | Out-Null
        [IO.File]::WriteAllText($path, 'modified repository metadata', [Text.Encoding]::UTF8)
    }
    Assert-Verified 'modified repository metadata'
    foreach ($name in $metadataNames) {
        Remove-Item -LiteralPath (Join-Path $fixture ($name.Replace('/', '\'))) -Force
    }
    Assert-Verified 'missing optional repository metadata'

    $critical = Join-Path $fixture 'installer\Install-LatticeVale.ps1'
    $criticalBytes = [IO.File]::ReadAllBytes($critical)
    try {
        [IO.File]::AppendAllText($critical, '# bad source change', [Text.Encoding]::ASCII)
        Assert-Rejected { Test-LatticeValeSourceManifest -ReleaseRoot $fixture -ManifestPath $manifestFixture } 'Source verification failed.*installer/Install-LatticeVale.ps1' 'modified installer'
    } finally { [IO.File]::WriteAllBytes($critical, $criticalBytes) }
    Assert-Verified 'after restoring modified installer'

    $version = Join-Path $fixture 'LatticeVale-Core\VERSION.txt'
    $versionBytes = [IO.File]::ReadAllBytes($version)
    try {
        Remove-Item -LiteralPath $version -Force
        Assert-Rejected { Test-LatticeValeSourceManifest -ReleaseRoot $fixture -ManifestPath $manifestFixture } 'Release source file is missing.*VERSION.txt' 'missing version file'
    } finally { [IO.File]::WriteAllBytes($version, $versionBytes) }
    Assert-Verified 'after restoring missing file'

    $policyFile = Join-Path $fixture 'LatticeVale-Core\release\release-content.json'
    $policyBytes = [IO.File]::ReadAllBytes($policyFile)
    try {
        [IO.File]::AppendAllText($policyFile, ' ', [Text.Encoding]::ASCII)
        Assert-Rejected { Test-LatticeValeSourceManifest -ReleaseRoot $fixture -ManifestPath $manifestFixture } 'Source verification failed.*release-content.json' 'modified release policy'
    } finally { [IO.File]::WriteAllBytes($policyFile, $policyBytes) }

    $unexpected = Join-Path $fixture 'unexpected-installer.ps1'
    try {
        [IO.File]::WriteAllText($unexpected, '# unrelated file', [Text.Encoding]::ASCII)
        Assert-Rejected { Test-LatticeValeSourceManifest -ReleaseRoot $fixture -ManifestPath $manifestFixture } 'Unexpected release file.*unexpected-installer.ps1' 'unmanifested script'
    } finally { Remove-Item -LiteralPath $unexpected -Force -ErrorAction SilentlyContinue }

    $originalManifest = [IO.File]::ReadAllBytes($manifestFixture)
    try {
        [IO.File]::AppendAllText($manifestFixture, ('{0}  .gitignore' -f ('0' * 64)) + "`n", [Text.Encoding]::ASCII)
        Assert-Rejected { Test-LatticeValeSourceManifest -ReleaseRoot $fixture -ManifestPath $manifestFixture } 'Repository-only metadata must not be listed.*.gitignore' 'manifest lists excluded metadata'
    } finally { [IO.File]::WriteAllBytes($manifestFixture, $originalManifest) }

    $policy = Get-Content -LiteralPath $policyFile -Raw | ConvertFrom-Json
    $policy.repositoryOnlyPaths = @('installer/Install-LatticeVale.ps1')
    try {
        [IO.File]::WriteAllText($policyFile, ($policy | ConvertTo-Json -Depth 6), [Text.Encoding]::UTF8)
        Assert-Rejected { Get-LatticeValeReleaseContentPolicy -ReleaseRoot $fixture } 'Unapproved repository-only metadata path' 'policy tries to exempt executable source'
    } finally { [IO.File]::WriteAllBytes($policyFile, $policyBytes) }
    Assert-Verified 'final clean tree'
    Write-Host "Source metadata policy regressions: PASS ($script:listedCount checked files)" -ForegroundColor Green
} finally {
    if (Test-Path -LiteralPath $fixture) { Remove-Item -LiteralPath $fixture -Recurse -Force }
}
