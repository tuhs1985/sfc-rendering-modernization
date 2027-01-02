# Separate hidden targets. No SFC, UE, display or interactive input.
param([string]$Python=(Join-Path $HOME '.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe'),[string]$ShipRun,
      [ValidateSet('twins','depth','recorded')][string]$Arrangement='twins')
$ErrorActionPreference='Stop'
$root=(Resolve-Path "$PSScriptRoot/../../..").Path
$lab="$root\artifacts\engine-pairing\layers"
$tests="$root\tests"
$vc='C:\Program Files\Microsoft Visual Studio\18\Community\VC\Auxiliary\Build\vcvars32.bat'
$sdk="$root\artifacts\remix-runtime\deps\reshade\include"
$prefix='gatepair-'
if(!$ShipRun){throw 'Expected four-view B-ink recording'}
$ShipRun=(Resolve-Path -LiteralPath $ShipRun).Path
$run=Join-Path $lab ($prefix+[DateTime]::UtcNow.ToString('yyyyMMdd-HHmmss-ffffff'))
Push-Location -LiteralPath $root
try {
    & $Python -B -c "from pathlib import Path;import sys;sys.path.insert(0,'tools/remix_runtime');from evidence_budget import require_artifact_space;require_artifact_space(Path('artifacts'),32*1024*1024)"
    if($LASTEXITCODE){throw 'Insufficient space'}
    $base=& $Python -B -c "import sys;sys.path.insert(0,'tools/ue_wrapper/pairing');import layer_receipt as lr,stage_pause;stage_pause.verify();print(lr.verify()['offscreen'])"
    if($LASTEXITCODE -or $base -notmatch '^translated-\d{8}-\d{6}-\d{6}$'){throw 'No matching translated reference'}
    $expected=(Get-Content -LiteralPath "$lab\$base\result.json" -Raw|ConvertFrom-Json).inputs
    New-Item -ItemType Directory -Path $run|Out-Null
    Set-Location -LiteralPath $run
    Write-Output $run
    $files=@('DDraw.dll','D3DImm.dll','dgVoodoo.conf','dxgi.dll')
    foreach($name in $files){
        $source=Join-Path "$lab\$base" $name
        if((Get-FileHash -LiteralPath $source).Hash -ne $expected.$name){throw "Unverified $name"}
        Copy-Item -LiteralPath $source -Destination $run
        if((Get-FileHash -LiteralPath $name).Hash -ne $expected.$name){throw "Invalid $name"}
    }
    Set-Content -LiteralPath 'ReShade.ini' -Encoding ascii -Value "[GENERAL]`nNoDebugInfo=1`nNoReloadOnInit=1`n[ADDON]`nAddonPath=.\"
    # ReShade writes its resolved configuration on shutdown. Preserve both.
    Copy-Item -LiteralPath 'ReShade.ini' -Destination 'ReShade.before.ini'
    $cc='"{0}" >nul && cl /nologo /std:c++20 /W4 /WX /O2 /MT /EHsc "{2}\paired_source_tests.cpp" /Fe:intervals.exe /link /Brepro && intervals.exe && cl /nologo /std:c++20 /W4 /WX /O2 /MT /EHsc /DGATE_OBSERVER /LD /I"{1}" "{2}\paired_gate_split.cpp" /Fo:observer.obj /link /OUT:GatePair.addon32 /Brepro d3d11.lib d3dcompiler.lib && cl /nologo /std:c++20 /W4 /WX /O2 /MT /EHsc "{2}\paired_gate_split.cpp" /Fe:gatepair.exe /link /Brepro dxguid.lib user32.lib' -f $vc,$sdk,$tests
    & $env:ComSpec /d /s /c $cc
    if($LASTEXITCODE){throw 'Gate comparison build failed'}
    $inputs=@{}
    foreach($file in @("$tests/paired_source_intervals.h","$tests/paired_source_tests.cpp",'intervals.exe',
                      "$tests/paired_gate_split.cpp",$PSCommandPath,'GatePair.addon32','gatepair.exe',
                      'ReShade.before.ini',"$root/tools/native_insertion/gate_contract.h",
                      "$PSScriptRoot/review_gate_pair.py","$PSScriptRoot/review_vertex_ships.py")){
        $inputs[(Split-Path -Leaf $file)]=(Get-FileHash -LiteralPath $file).Hash
    }
    $inputs|ConvertTo-Json|Set-Content -LiteralPath inputs.json -Encoding ascii
    & $Python -B "$PSScriptRoot/review_gate_pair.py" $run $ShipRun --run --arrangement $Arrangement
    if($LASTEXITCODE){throw 'Offline gate comparison failed'}
}finally{Pop-Location}
