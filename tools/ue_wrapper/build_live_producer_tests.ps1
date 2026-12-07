# Actual native capture producer -> unchanged UE admission, without a GPU or game.
$ErrorActionPreference='Stop'
$root=(Resolve-Path (Join-Path $PSScriptRoot '../..')).Path
$out=Join-Path $root 'artifacts/ue-foundation/native-insertion'
$vc='C:\Program Files\Microsoft Visual Studio\18\Community\VC\Auxiliary\Build'
New-Item -ItemType Directory -Force -Path $out | Out-Null
foreach($arch in @('32','64')) {
    $command='"{0}\vcvars{1}.bat" && cl /nologo /std:c++20 /EHsc /O2 /W4 /WX "{2}\tests\m1_cohort_publication_tests.cpp" /Fo:"{3}\live_producer{1}.obj" /Fe:"{3}\live_producer{1}.exe" /link /Brepro /STACK:16777216 advapi32.lib ole32.lib' -f $vc,$arch,$root,$out
    & $env:ComSpec /d /s /c $command
    if($LASTEXITCODE -ne 0){throw 'Actual live producer regression build failed'}
    & (Join-Path $out "live_producer$arch.exe") | Tee-Object -FilePath (Join-Path $out "live_producer$arch.txt")
    if($LASTEXITCODE -ne 0){throw 'Actual live producer admission regression failed'}
}
