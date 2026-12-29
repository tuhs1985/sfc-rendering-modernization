# Run after an experiment is finished. Preview is the default.
param(
    [Parameter(Mandatory)][string[]]$ExperimentProject,
    [switch]$Apply
)
$ErrorActionPreference = 'Stop'
$repo = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '../..')).ProviderPath
$workspace = Split-Path -Parent $repo
$allowed = @((Join-Path $repo 'artifacts'), (Join-Path $workspace 'Testing'), (Join-Path $workspace 'Art'))
$active = Join-Path $repo 'artifacts\inspector'
$comparison = [StringComparison]::OrdinalIgnoreCase

function Assert-RegularPath([string]$Path) {
    $item = Get-Item -LiteralPath $Path -Force
    while ($null -ne $item) {
        if ($item.Attributes -band [IO.FileAttributes]::ReparsePoint) {
            throw "Linked path is outside cleanup scope: $($item.FullName)"
        }
        $item = $item.Parent
    }
}

function Get-CompilerCache([string]$Path) {
    foreach ($item in Get-ChildItem -LiteralPath $Path -Force) {
        if ($item.Attributes -band [IO.FileAttributes]::ReparsePoint) { continue }
        if ($item.PSIsContainer) { Get-CompilerCache $item.FullName }
        elseif ($item.Name -like 'SharedPCH.*.pch') { $item }
    }
}

$plans = foreach ($project in $ExperimentProject) {
    $item = Get-Item -LiteralPath $project
    if ($item.PSIsContainer -or $item.Name -ne 'SFCUEWrapper.uproject') {
        throw "Specify the experiment's SFCUEWrapper.uproject: $project"
    }
    $folder = $item.Directory.FullName
    $inside = $allowed | Where-Object { $folder.StartsWith($_ + '\', $comparison) }
    if (!$inside -or $folder.Equals($active, $comparison) -or $folder.StartsWith($active + '\', $comparison)) {
        throw "Project is outside the experiment folders: $folder"
    }
    Assert-RegularPath $folder
    $build = Join-Path $folder 'Intermediate\Build'
    if (!(Test-Path -LiteralPath $build -PathType Container)) { continue }
    Assert-RegularPath $build
    Get-CompilerCache $build
}
$files = @($plans | Sort-Object FullName -Unique)
if ($Apply -and (Get-Process UnrealEditor, UnrealBuildTool, cl, link, MSBuild -ErrorAction SilentlyContinue)) {
    throw 'Close Unreal Editor and let builds finish before cleaning caches.'
}
$total = 0L
foreach ($file in $files) {
    if ($Apply) { Remove-Item -LiteralPath $file.FullName -ErrorAction Stop }
    $total += $file.Length
    Write-Output $file.FullName
}
$action = if ($Apply) { 'Removed' } else { 'Would remove' }
'{0} {1} files ({2:N2} GiB, {3} bytes).' -f $action, $files.Count, ($total / 1GB), $total
