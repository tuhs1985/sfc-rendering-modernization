# Native-only, isolated GPU fixture. No SFC process or game-folder writes.
param([string]$Python=(Join-Path $HOME '.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe'))
$ErrorActionPreference='Stop'
$root=(Resolve-Path "$PSScriptRoot/../../..").Path
$client=Join-Path (Split-Path $root -Parent) 'SFC-Remix-Return-Test'
$base=Join-Path $root 'artifacts/engine-pairing'
$pin=(Get-Content -LiteralPath "$base/native-control.json" -Raw|ConvertFrom-Json).test
$deps=Join-Path $root 'artifacts/remix-runtime/deps'
$sdk=Join-Path $deps 'reshade/include'
$full=Join-Path $deps 'reshade-full-6.7.1/extracted/ReShade32.dll'
$run=Join-Path $base ('layers/translated-'+[DateTime]::UtcNow.ToString('yyyyMMdd-HHmmss-ffffff'))
$vc='C:\Program Files\Microsoft Visual Studio\18\Community\VC\Auxiliary\Build\vcvars32.bat'
$inputs=@{}
$src=Join-Path $root 'tests'
Push-Location -LiteralPath $root
try {
    & $Python -B -c "from pathlib import Path;import sys;sys.path.insert(0,'tools/remix_runtime');from evidence_budget import require_artifact_space;require_artifact_space(Path('artifacts'),256*1024*1024)"
    if ($LASTEXITCODE){throw 'Insufficient space'}
    if((Get-FileHash -LiteralPath $full).Hash -ne 'a1ba732b5e31e0405cde322cc5ec62cf972b3fbaefbb6cbdc8a24da00d58ae24'){
        throw 'Unexpected SDK runtime'
    }
    New-Item -ItemType Directory -Path $run|Out-Null
    Set-Location -LiteralPath $run
    Write-Output $run
    foreach($name in @('DDraw.dll','D3DImm.dll','dgVoodoo.conf')){
        $path=Join-Path $client $name
        if((Get-FileHash -LiteralPath $path).Hash -ne $pin.$name){throw "Unverified fixture input $name"}
        Copy-Item -LiteralPath $path -Destination $run
        if((Get-FileHash -LiteralPath $name).Hash -ne $pin.$name){throw "Bad copy $name"}
        $inputs[$name]=$pin.$name
    }
    Copy-Item -LiteralPath $full -Destination dxgi.dll
    Set-Content -LiteralPath 'ReShade.ini' -Encoding ascii -Value "[GENERAL]`nNoDebugInfo=1`nNoReloadOnInit=1`n[ADDON]`nAddonPath=.\"
    $cc='"{0}" >nul && cl /nologo /std:c++20 /W4 /WX /O2 /MT /EHsc /LD /I"{1}" "{2}\paired_translated_observer.cpp" /link /OUT:Split.addon32 /Brepro d3d11.lib d3dcompiler.lib user32.lib && cl /nologo /std:c++20 /W4 /WX /O2 /MT /EHsc "{2}\paired_translated.cpp" /Fe:translated.exe /link /Brepro dxguid.lib user32.lib' -f $vc,$sdk,$src
    & $env:ComSpec /d /s /c $cc
    if($LASTEXITCODE){throw 'Fixture build failed'}
    foreach($f in @('Split.addon32','translated.exe','dxgi.dll',"$src/paired_translated.cpp","$src/paired_translated_observer.cpp","$src/paired_translated.h","$src/paired_sample_readback.h","$src/paired_hud_replay.h","$PSScriptRoot/layer_survey.h","$PSScriptRoot/layer_survey.py","$PSScriptRoot/translated_review.py","$PSScriptRoot/stage_layers.py",$PSCommandPath)){
        $inputs[(Split-Path -Leaf $f)]=(Get-FileHash -LiteralPath $f).Hash
    }
    $inputs|ConvertTo-Json|Set-Content -LiteralPath inputs.json -Encoding ascii
    & $Python -B "$PSScriptRoot/stage_layers.py" fixture
    if($LASTEXITCODE){throw 'Incomplete translated reference evidence'}
    # The compressed trace was re-read and compared sample-for-sample.
    Remove-Item -LiteralPath (Join-Path $run 'scenes.bin') -ErrorAction Stop
}finally{Pop-Location}
