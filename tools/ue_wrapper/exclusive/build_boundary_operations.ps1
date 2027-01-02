# Test-only. Both applications are hidden and expect the private HAL fixture.
$ErrorActionPreference='Stop'
$root=(Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '../../..')).Path
$py=Join-Path $HOME '.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe'
$vc='C:\Program Files\Microsoft Visual Studio\18\Community\VC\Auxiliary\Build\vcvars32.bat'
$lab=Join-Path $root 'artifacts/ue-exclusive/operations/boundaries'
& $py -B (Join-Path $PSScriptRoot 'boundary_operations.py') stage
if($LASTEXITCODE){throw 'Boundary stage failed'}
Push-Location -LiteralPath $lab
try {
    $src=Join-Path $root 'tests'
    $sdk=Join-Path $root 'artifacts/remix-runtime/deps/reshade/include'
    $pair=Join-Path $PSScriptRoot '../pairing'
    $cmd='"{0}" >nul && cl /std:c++20 /W4 /WX /nologo /EHsc /MT /O2 /LD /FIalgorithm /DSFC_RECORDED_HAL /I..\ships /I"{1}" /I"{2}" /I"{3}" /I"{4}" /sourceDependencies oracle.deps.json observer.cpp /link /OUT:original\Split.addon32 /Brepro d3d11.lib dxgi.lib d3dcompiler.lib user32.lib && cl /std:c++20 /W4 /WX /nologo /EHsc /MT /O2 /I..\ships /I"{4}" /sourceDependencies app.deps.json twin.cpp /Fe:swapped\translated.exe /link /Brepro dxguid.lib user32.lib' -f $vc,$sdk,$PSScriptRoot,$pair,$src
    & $env:ComSpec /d /s /c $cmd
    if($LASTEXITCODE){throw 'Comparison builds failed'}
    Copy-Item -LiteralPath 'original/Split.addon32' -Destination 'swapped/Split.addon32' -Force
} finally {Pop-Location}
