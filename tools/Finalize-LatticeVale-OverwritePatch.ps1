#Requires -Version 5.1
[CmdletBinding()]
param(
    [Parameter()][string]$Root = ''
)

$ErrorActionPreference = 'Stop'
if ([string]::IsNullOrWhiteSpace($Root)) {
    $Root = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
}
$rootFull = [IO.Path]::GetFullPath((Resolve-Path -LiteralPath $Root).Path)
. (Join-Path $PSScriptRoot 'ReleaseManifest.ps1')
$rootItem = Get-Item -LiteralPath $rootFull -Force
if (-not $rootItem.PSIsContainer -or ($rootItem.Attributes -band [IO.FileAttributes]::ReparsePoint)) {
    throw 'Patch root must be an ordinary directory.'
}
$installerDir = Get-Item -LiteralPath (Join-Path $rootFull 'installer') -Force
if (-not $installerDir.PSIsContainer -or ($installerDir.Attributes -band [IO.FileAttributes]::ReparsePoint)) {
    throw 'Patch installer directory must not be a reparse point.'
}
$deleteList = Join-Path $rootFull 'installer\PATCH-DELETE.txt'
$deleteItem = Get-Item -LiteralPath $deleteList -Force
if ($deleteItem.PSIsContainer -or ($deleteItem.Attributes -band [IO.FileAttributes]::ReparsePoint)) {
    throw 'Patch deletion list must be an ordinary file.'
}

# Validate the complete list before removing anything. Retired paths are files,
# never directory trees, Git metadata or links into other locations.
$plan = @()
$missing = 0
$seen = @{}
foreach ($line in Get-Content -LiteralPath $deleteList) {
    $rel = $line.Trim().Replace('\','/')
    if (-not $rel -or $rel.StartsWith('#')) { continue }
    Assert-LatticeValePortableReleaseRelativePath $rel
    if ($rel -match '(^|/)\.git(/|$)' -or $rel -in @('installer/PATCH-DELETE.txt','installer/SOURCE-SHA256SUMS.txt')) {
        throw "Unsafe PATCH-DELETE path: $rel"
    }
    if ($seen.ContainsKey($rel)) { throw "Duplicate PATCH-DELETE path: $rel" }
    $seen[$rel] = $true
    $candidate = [IO.Path]::GetFullPath((Join-Path $rootFull ($rel -replace '/', [IO.Path]::DirectorySeparatorChar)))
    $prefix = $rootFull.TrimEnd([IO.Path]::DirectorySeparatorChar,[IO.Path]::AltDirectorySeparatorChar) + [IO.Path]::DirectorySeparatorChar
    if (-not $candidate.StartsWith($prefix,[StringComparison]::OrdinalIgnoreCase)) {
        throw "PATCH-DELETE path escapes repository root: $rel"
    }
    $current = $rootFull
    $segments = @($rel -split '/')
    $absent = $false
    for ($i = 0; $i -lt $segments.Count; $i++) {
        $current = Join-Path $current $segments[$i]
        try { $item = Get-Item -LiteralPath $current -Force -ErrorAction Stop }
        catch [System.Management.Automation.ItemNotFoundException] { $absent = $true; break }
        if ($item.Attributes -band [IO.FileAttributes]::ReparsePoint) {
            throw "Refusing PATCH-DELETE reparse point: $rel"
        }
        if (($i -lt ($segments.Count - 1) -and -not $item.PSIsContainer) -or
            ($i -eq ($segments.Count - 1) -and $item.PSIsContainer)) {
            throw "PATCH-DELETE path is not an ordinary source file: $rel"
        }
    }
    if ($absent) { $missing++; continue }
    $plan += [pscustomobject]@{ Relative=$rel; Path=$candidate }
}
$removed = 0
foreach ($entry in $plan) {
    Remove-Item -LiteralPath $entry.Path -Force
    Write-Host "REMOVED obsolete source path: $($entry.Relative)"
    $removed++
}
Write-Host "Overwrite-patch cleanup complete: removed=$removed already-absent=$missing"
