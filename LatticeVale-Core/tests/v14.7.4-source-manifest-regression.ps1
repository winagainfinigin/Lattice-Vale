#Requires -Version 5.1
# Synthetic, filesystem-only policy regression. The separate CI source-manifest
# verification step checks the entire tracked release tree and its real hashes.
[CmdletBinding()]
param()
$ErrorActionPreference = 'Stop'
Set-StrictMode -Version 2.0
$repoRoot = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..\..'))
. (Join-Path $repoRoot 'tools\ReleaseManifest.ps1')
$fixture = Join-Path ([IO.Path]::GetTempPath()) ('lv-source-metadata-' + [guid]::NewGuid().ToString('N'))
$manifestFixture = Join-Path $fixture 'installer\SOURCE-SHA256SUMS.txt'
$metadataNames = @('.gitattributes','.gitignore','.github/ISSUE_TEMPLATE/config.yml')
# Explicit no-BOM encoding is required: Windows PowerShell 5.1's
# [Text.Encoding]::UTF8 emits an EF BB BF preamble. Release PowerShell files
# must contain ASCII bytes only, including in this synthetic regression.
$utf8NoBom = [Text.UTF8Encoding]::new($false)

function Assert-Rejected([scriptblock]$Action, [string]$Pattern, [string]$Label) {
    $rejected = $false
    try { & $Action | Out-Null } catch {
        $rejected = $true
        if ($_.Exception.Message -notmatch $Pattern) {
            throw "Wrong rejection reason for ${Label}: $($_.Exception.Message)"
        }
    }
    if (-not $rejected) { throw "Expected rejection: $Label" }
}

function Assert-Verified([string]$Label) {
    $count = Test-LatticeValeSourceManifest -ReleaseRoot $fixture -ManifestPath $manifestFixture
    if ($count -ne $script:listedCount) { throw "Unexpected file count for ${Label}: $count" }
}

try {
    New-Item -ItemType Directory -Path $fixture -ErrorAction Stop | Out-Null
    # Small, known-byte fixture makes the repository-only metadata policy test
    # independent of unrelated tracked test files and Windows checkout state.
    $files = [ordered]@{
        'installer/Install-LatticeVale.ps1' = '# isolated installer source'
        'LatticeVale-Core/VERSION.txt' = '14.7.4'
        'LatticeVale-Core/release/release-content.json' = (Get-Content -LiteralPath (Join-Path $repoRoot 'LatticeVale-Core\release\release-content.json') -Raw)
        'docs/README.md' = '# isolated release documentation'
    }
    $manifestLines = @('# Synthetic SHA-256 manifest used only in the regression fixture')
    $script:listedCount = $files.Count
    foreach ($relative in $files.Keys) {
        $target = Join-Path $fixture ($relative.Replace('/', '\'))
        New-Item -ItemType Directory -Path (Split-Path -Parent $target) -Force | Out-Null
        [IO.File]::WriteAllText($target, [string]$files[$relative], $utf8NoBom)
        # Exercise the production encoding invariant before computing the fixture
        # digest, so a BOM cannot be accidentally accepted by the fixture manifest.
        Assert-LatticeValePowerShellSourceEncoding -Path $target -RelativePath $relative
        $digest = (Get-FileHash -LiteralPath $target -Algorithm SHA256).Hash.ToLowerInvariant()
        $manifestLines += "$digest  $relative"
    }
    [IO.File]::WriteAllLines($manifestFixture, $manifestLines, [Text.Encoding]::ASCII)
    Assert-Verified 'clean isolated release tree'

    foreach ($name in $metadataNames) {
        $path = Join-Path $fixture ($name.Replace('/', '\'))
        New-Item -ItemType Directory -Path (Split-Path -Parent $path) -Force | Out-Null
        [IO.File]::WriteAllText($path, 'modified repository metadata', $utf8NoBom)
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

    try {
        [IO.File]::AppendAllText($manifestFixture, ('{0}  ../escape.ps1' -f ('0' * 64)) + "`n", [Text.Encoding]::ASCII)
        Assert-Rejected { Test-LatticeValeSourceManifest -ReleaseRoot $fixture -ManifestPath $manifestFixture } 'Unsafe/non-portable release path' 'manifest path traversal'
    } finally { [IO.File]::WriteAllBytes($manifestFixture, $originalManifest) }

    $policy = Get-Content -LiteralPath $policyFile -Raw | ConvertFrom-Json
    $policy.repositoryOnlyPaths = @('installer/Install-LatticeVale.ps1')
    try {
        [IO.File]::WriteAllText($policyFile, ($policy | ConvertTo-Json -Depth 6), $utf8NoBom)
        Assert-Rejected { Get-LatticeValeReleaseContentPolicy -ReleaseRoot $fixture } 'Unapproved repository-only metadata path' 'policy tries to exempt executable source'
    } finally { [IO.File]::WriteAllBytes($policyFile, $policyBytes) }
    Assert-Verified 'final clean tree'
    Write-Host "Source metadata policy regressions: PASS ($script:listedCount synthetic source files)" -ForegroundColor Green
} finally {
    if (Test-Path -LiteralPath $fixture) { Remove-Item -LiteralPath $fixture -Recurse -Force }
}
