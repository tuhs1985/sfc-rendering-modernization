# Paired private UE output endpoints and focused tests. No game launch.
$ErrorActionPreference='Stop'
$root=(Resolve-Path (Join-Path $PSScriptRoot '../..')).Path
$aaPython=Join-Path $HOME '.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe'
& $aaPython -B (Join-Path $root 'tools/ue_wrapper/build_interior_aa.py')
if($LASTEXITCODE){throw 'Ship interior AA resource build failed'}
$out=Join-Path $root 'artifacts/ue-foundation/gpu-exchange'
$vc='C:\Program Files\Microsoft Visual Studio\18\Community\VC\Auxiliary\Build'
$detours=Join-Path $root 'artifacts/remix-runtime/deps/detours/Detours-e4bfd6b03e50de46b47abfbd1e46b384f0c5f833'
foreach($arch in @('32','64')){
    foreach($name in @('ue_capture_layout_tests','ue_game_output_tests','ue_export_channel_tests','ue_membership_tests','ue_cohort_output_tests')){
        $command='"{0}\vcvars{1}.bat" && cl /nologo /std:c++20 /EHsc /O2 /MT /W4 /WX "{2}\tests\{3}.cpp" /Fo:"{4}\{3}-{1}.obj" /Fe:"{4}\{3}-{1}.exe" /link /Brepro advapi32.lib ole32.lib user32.lib' -f $vc,$arch,$root,$name,$out
        & $env:ComSpec /d /s /c $command
        if($LASTEXITCODE -ne 0){throw "Output boundary build failed: $name $arch"}
        & (Join-Path $out "$name-$arch.exe")
        if($LASTEXITCODE -ne 0){throw "Output boundary tests failed: $name $arch"}
    }
    $command='"{0}\vcvars{1}.bat" && cl /nologo /std:c++20 /EHsc /O2 /MT /W4 /WX "{2}\tests\ue_game_output_gpu_tests.cpp" /Fo:"{3}\ue_game_output_gpu{1}.obj" /Fe:"{3}\ue_game_output_gpu{1}.exe" /link /Brepro d3d11.lib dxgi.lib d3dcompiler.lib advapi32.lib ole32.lib user32.lib' -f $vc,$arch,$root,$out
    & $env:ComSpec /d /s /c $command
    if($LASTEXITCODE -ne 0){throw 'Game-pool lease fixture build failed'}
}
$command='"{0}\vcvars64.bat" && cl /nologo /std:c++20 /EHsc /O2 /MT /W4 /WX "{1}\src\rendering\ue\ue_output_receiver.cpp" /Fo:"{2}\ue_output_receiver.obj" /Fe:"{2}\ue_output_receiver.exe" /link /Brepro d3d11.lib dxgi.lib d3dcompiler.lib advapi32.lib ole32.lib user32.lib' -f $vc,$root,$out
& $env:ComSpec /d /s /c $command
if($LASTEXITCODE -ne 0){throw 'UE output receiver build failed'}
$command='"{0}\vcvars32.bat" && cl /nologo /std:c++20 /EHsc /O2 /MT /W4 /WX /DSFC_INTERIOR_AA /I"{1}/artifacts/ue-interior-build" /I"{3}\include" "{1}\tests\ue_native_gate_fixture.cpp" /Fo:"{2}\ue_native_gate_fixture.obj" /Fe:"{2}\ue_native_gate_fixture.exe" /link /Brepro "{3}\lib.X86\detours.lib" d3d11.lib dxgi.lib d3dcompiler.lib advapi32.lib ole32.lib user32.lib' -f $vc,$root,$out,$detours
& $env:ComSpec /d /s /c $command
if($LASTEXITCODE -ne 0){throw 'Actual native insertion fixture build failed'}
