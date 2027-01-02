# Hidden, synthetic geometry only. Reuse the pinned translator and settings.
param([string]$Python=(Join-Path $HOME '.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe'),[switch]$InkTrial)
$ErrorActionPreference='Stop'
$root=(Resolve-Path "$PSScriptRoot/../../..").Path
$lab="$root\artifacts\engine-pairing\layers"
$tests="$root\tests"
$vc='C:\Program Files\Microsoft Visual Studio\18\Community\VC\Auxiliary\Build\vcvars32.bat'
$sdk="$root\artifacts\remix-runtime\deps\reshade\include"
$kind=if($InkTrial){'ink'}else{'pause'}
$prefix=if($InkTrial){'inkcheck-'}else{'counter-'}
$review=if($InkTrial){'review_ink_device3.py'}else{'review_counter.py'}
$run=Join-Path $lab ($prefix+[DateTime]::UtcNow.ToString('yyyyMMdd-HHmmss-ffffff'))
Push-Location -LiteralPath $root
try {
    & $Python -B -c "from pathlib import Path;import sys;sys.path.insert(0,'tools/remix_runtime');from evidence_budget import require_artifact_space;require_artifact_space(Path('artifacts'),16*1024*1024)"
    if($LASTEXITCODE){throw 'Insufficient space'}
    $base=& $Python -B -c "import sys;sys.path.insert(0,'tools/ue_wrapper/pairing');import layer_receipt as lr,stage_pause;stage_pause.verify();print(lr.verify()['offscreen'])"
    if($LASTEXITCODE -or $base -notmatch '^translated-\d{8}-\d{6}-\d{6}$'){throw 'No matching translated reference'}
    $expected=(Get-Content -LiteralPath "$lab\$base\result.json" -Raw|ConvertFrom-Json).inputs
    New-Item -ItemType Directory -Path $run|Out-Null
    Set-Location -LiteralPath $run
    Write-Output $run
    foreach($name in 'DDraw.dll','D3DImm.dll','dgVoodoo.conf','dxgi.dll'){
        $source=Join-Path "$lab\$base" $name
        if((Get-FileHash -LiteralPath $source).Hash -ne $expected.$name){throw "Unverified $name"}
        Copy-Item -LiteralPath $source -Destination $run
        if((Get-FileHash -LiteralPath $name).Hash -ne $expected.$name){throw "Invalid $name"}
    }
    Set-Content -LiteralPath 'ReShade.ini' -Encoding ascii -Value "[GENERAL]`nNoDebugInfo=1`nNoReloadOnInit=1`n[ADDON]`nAddonPath=.\"
    # ReShade writes its resolved configuration on shutdown. Preserve both.
    Copy-Item -LiteralPath 'ReShade.ini' -Destination 'ReShade.before.ini'
    $compile=if($InkTrial){'/DSFC_INK_TRIAL'}else{''}
    $cc='"{0}" >nul && cl /nologo /std:c++20 /W4 /WX /O2 /MT /EHsc /DSFC_COUNTER_OBSERVER {4} /I"{3}\{5}" /LD /I"{1}" "{2}\paired_pause_device3.cpp" /Fo:observer.obj /link /OUT:Counter.addon32 /Brepro d3d11.lib d3dcompiler.lib user32.lib && cl /nologo /std:c++20 /W4 /WX /O2 /MT /EHsc {4} "{2}\paired_pause_device3.cpp" /Fe:counter.exe /link /Brepro dxguid.lib user32.lib' -f $vc,$sdk,$tests,$lab,$compile,$kind
    & $env:ComSpec /d /s /c $cc
    if($LASTEXITCODE){throw 'Device3 reduction trial build failure'}
    $inputs=@{}
    foreach($f in @('counter.exe','Counter.addon32','dxgi.dll','DDraw.dll','D3DImm.dll','dgVoodoo.conf','ReShade.before.ini',"$tests/paired_pause_device3.cpp","$lab/$kind/pause_reduce.inc","$lab/$kind/pause_vertex.inc","$PSScriptRoot/pause_reduce.h","$PSScriptRoot/pause_reduce.hlsl","$PSScriptRoot/pause_observer.h","$PSScriptRoot/layer_survey.h","$PSScriptRoot/review_counter.py","$PSScriptRoot/pause_survey.py",$PSCommandPath)){
        $inputs[(Split-Path -Leaf $f)]=(Get-FileHash -LiteralPath $f).Hash
    }
    if($InkTrial){
        foreach($f in @("$tests/paired_ink_device3.inl","$PSScriptRoot/ink_observer.h","$PSScriptRoot/ink_mirror.h","$PSScriptRoot/ink_reduce.hlsl","$lab/ink/ink_vs.inc","$lab/ink/ink_compare.inc","$lab/ink/ink_sum.inc","$lab/ink/ink_finish.inc")){
            $inputs[(Split-Path -Leaf $f)]=(Get-FileHash -LiteralPath $f).Hash
        }
    }
    $inputs|ConvertTo-Json|Set-Content -LiteralPath inputs.json -Encoding ascii
    & $Python -B -c "import os,subprocess;env={k:v for k,v in os.environ.items() if not k.startswith('SFC_')};r=subprocess.run([os.path.abspath('counter.exe')],env=env,stdout=open('draws.txt','xb'),stderr=open('errors.txt','xb'),timeout=25,creationflags=subprocess.CREATE_NO_WINDOW);print('Device3 exit',r.returncode);raise SystemExit(r.returncode)"
    if($LASTEXITCODE){
        Get-Content -LiteralPath draws.txt -Tail 3
        Get-Content -LiteralPath errors.txt -Tail 5
        throw 'Hidden counter trial failed'
    }
    $validated=& $Python -B "$PSScriptRoot/$review" $run --record
    if($LASTEXITCODE){throw 'Counter comparison failed'}
    Write-Output $validated
}finally{Pop-Location}
