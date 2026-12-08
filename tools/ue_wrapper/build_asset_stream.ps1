param([Parameter(Mandatory=$true)][string]$Output)
# CPU/IPC qualification only. No SFC, asset conversion or GPU startup.
$ErrorActionPreference='Stop'
$root=(Resolve-Path (Join-Path $PSScriptRoot '../..')).Path
$out=Join-Path $root 'artifacts/ue-foundation/gpu-exchange'
$vc='C:\Program Files\Microsoft Visual Studio\18\Community\VC\Auxiliary\Build'
Push-Location $root
try {
    foreach($arch in @('32','64')) {
        $command='"{0}\vcvars{1}.bat" && cl /nologo /std:c++20 /EHsc /O2 /W4 /WX "{2}\tests\m1_budget_capture_tests.cpp" /Fo:"{3}\budget_capture{1}.obj" /Fe:"{3}\budget_capture{1}.exe" /link /Brepro /STACK:16777216' -f $vc,$arch,$root,$out
        & $env:ComSpec /d /s /c $command
        if($LASTEXITCODE -ne 0){throw 'Budgeted capture test build failed'}
        & (Join-Path $out "budget_capture$arch.exe")
        if($LASTEXITCODE -ne 0){throw 'Budgeted capture test failed'}
    }
    $command='"{0}\vcvars32.bat" && cl /nologo /std:c++20 /EHsc /O2 /W4 /WX "{1}\tests\m1_budget_stream_producer.cpp" /Fo:"{2}\budget_stream32.obj" /Fe:"{2}\budget_stream32.exe" /link /Brepro /STACK:16777216 advapi32.lib ole32.lib' -f $vc,$root,$out
    & $env:ComSpec /d /s /c $command
    if($LASTEXITCODE -ne 0){throw 'Actual native asset stream producer build failed'}
    & 'C:\Users\rober\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe' -B tools/ue_wrapper/qualify_asset_stream.py $Output
    if($LASTEXITCODE -ne 0){throw 'Actual native asset stream qualification failed'}
} finally {Pop-Location}
