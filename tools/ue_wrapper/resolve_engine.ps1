param([string]$Engine, [string]$Catalog = "$env:ProgramData/Epic/UnrealEngineLauncher/LauncherInstalled.dat")
$ErrorActionPreference='Stop'
if (!$Engine) {
    $records=(Get-Content -LiteralPath $Catalog -Raw -Encoding UTF8 | ConvertFrom-Json).InstallationList
    $roots=@($records | Where-Object { $_.AppName -ceq 'UE_5.8' -and $_.InstallLocation } |
        Select-Object -ExpandProperty InstallLocation -Unique)
    if ($roots.Count -ne 1) { throw "Expected one UE_5.8 installation in $Catalog" }
    $Engine=$roots[0]
}
$version=Get-Content -LiteralPath (Join-Path $Engine 'Engine/Build/Build.version') -Raw | ConvertFrom-Json
if ($version.MajorVersion -ne 5 -or $version.MinorVersion -ne 8 -or $version.PatchVersion -ne 4 -or $version.Changelist -ne 58902052) {
    throw "Expected UE 5.8.4 CL 58902052 at $Engine"
}
$Engine
