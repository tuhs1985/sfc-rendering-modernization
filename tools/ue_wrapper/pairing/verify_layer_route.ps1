# Isolated, observational B route only. No game or visible test window.
param([string]$Python=(Join-Path $HOME '.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe'),[switch]$BuildOnly,[switch]$PauseTrial,[switch]$InkTrial)
if($PauseTrial -and $InkTrial){throw 'Select one private experiment'}
$ErrorActionPreference='Stop'
$root=(Resolve-Path "$PSScriptRoot/../../..").Path
$deps="$root\artifacts\remix-runtime\deps"
$detours="$deps\detours\Detours-e4bfd6b03e50de46b47abfbd1e46b384f0c5f833"
$runtime="$root\tools\remix_runtime"
$vc='C:\Program Files\Microsoft Visual Studio\18\Community\VC\Auxiliary\Build\vcvars32.bat'
Push-Location -LiteralPath $root
try {
    & $Python -B -c "from pathlib import Path;import sys;sys.path.insert(0,'tools/remix_runtime');from evidence_budget import require_artifact_space;require_artifact_space(Path('artifacts'),32*1024*1024)"
    if($LASTEXITCODE){throw 'Insufficient fixture space'}
    $stage=if($InkTrial){'stage_ink.py'}elseif($PauseTrial){'stage_pause.py'}else{'stage_layers.py'}
    $lab=if($InkTrial){'ink'}elseif($PauseTrial){'pause'}else{'route'}
    & $Python -B "$PSScriptRoot/$stage" source
    if($LASTEXITCODE){throw 'Current native B source required'}
    Set-Location -LiteralPath "$root\artifacts\engine-pairing\layers\$lab"
    $includes='/I"{0}" /I"{1}\reshade\include" /I"{2}\src\rendering\ue" /I"{2}\src\transport" /I"{3}"' -f $PSScriptRoot,$deps,$root,$runtime
    $options='/std:c++20 /EHsc /W4 /WX /nologo'
    $prepare=''
    if($PauseTrial -or $InkTrial){
        $options+=' /DSFC_PAUSE_SAMPLE /I.'
        $prepare='fxc /nologo /WX /T vs_4_1 /E vertex /Vn PAUSE_VS /Fh pause_vertex.inc "{0}\pause_reduce.hlsl" && fxc /nologo /WX /T ps_4_1 /E main /Vn PAUSE_PS /Fh pause_reduce.inc "{0}\pause_reduce.hlsl" && ' -f $PSScriptRoot
    }
    if($InkTrial){
        $options+=' /DSFC_INK_SAMPLE'
        foreach($entry in 'vertex','compare','sum','finish'){
            $target=if($entry -eq 'vertex'){'vs_4_1'}else{'ps_4_1'}
            $stem=if($entry -eq 'vertex'){'vs'}else{$entry}
            $prepare+='fxc /nologo /WX /T {0} /E {1} /Vn INK_{2} /Fh ink_{3}.inc "{4}\ink_reduce.hlsl" && ' -f $target,$entry,$stem.ToUpperInvariant(),$stem,$PSScriptRoot
        }
    }
    $command='"{0}" >nul && {6}cl {1} {2} /LD /DSFC_INTERIOR_AA /I"{3}\artifacts\ue-interior-build" /I"{4}\include" /sourceDependencies route.deps.json observed.cpp /Fe:SFCRemixReturn.dll /link /Brepro /DEF:"{5}\return_addon.def" "{4}\lib.X86\detours.lib" "{3}\artifacts\remix-runtime\return-bin\reshade_registration.lib" d3d11.lib d3dcompiler.lib advapi32.lib ole32.lib user32.lib && cl {1} {2} /O2 /sourceDependencies present.deps.json "{3}\tests\paired_layer_present.cpp" /Fe:d3d11_return_fixture.exe /link /Brepro d3d11.lib d3dcompiler.lib dxgi.lib user32.lib' -f $vc,$options,$includes,$root,$detours,$runtime,$prepare
    & $env:ComSpec /d /s /c $command
    if($LASTEXITCODE){throw 'Layer observation fixture build failed'}
    if($BuildOnly){return}
    if($PauseTrial -or $InkTrial){& $Python -B "$PSScriptRoot/$stage" prove}
    else{& $Python -B "$PSScriptRoot/prove_route.py"}
    if($LASTEXITCODE){throw 'Layer observation fixture failed'}
}finally{Pop-Location}
