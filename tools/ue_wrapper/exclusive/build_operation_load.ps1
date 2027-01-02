# Build only the private synthetic submission client against the verified observer.
param([switch]$Arrival)
$ErrorActionPreference='Stop'
$root=(Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '../../..')).Path
$py=Join-Path $HOME '.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe'
$vc='C:\Program Files\Microsoft Visual Studio\18\Community\VC\Auxiliary\Build\vcvars32.bat'
$source=Join-Path $root 'artifacts/ue-exclusive/operations/ships'
$target=Join-Path $root 'artifacts/ue-exclusive/operations/overhead'
$entry='operation_load.py'
$feature=''
if($Arrival){
    $target=Join-Path $root 'artifacts/ue-exclusive/operations/arrival'
    $entry='operation_gaps.py'
    $feature='/DSFC_INTERVAL_TEST'
}
& $py -B (Join-Path $PSScriptRoot $entry) stage
if($LASTEXITCODE){throw 'Missing graph qualification'}
Push-Location -LiteralPath $target
try {
    $flags='"{0}" >nul && cl {3} /std:c++20 /W4 /WX /nologo /EHsc /MT /O2 /I"{1}" /sourceDependencies load.deps.json "{2}\tests\exclusive_load.cpp" /Fe:translated.exe /link /Brepro dxguid.lib user32.lib' -f $vc,$source,$root,$feature
    & $env:ComSpec /d /s /c $flags
    if($LASTEXITCODE){throw 'Draw-cost trial build failed'}
} finally {Pop-Location}
