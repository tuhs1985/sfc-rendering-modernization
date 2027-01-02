# Isolated follow-up to a completed gatepair 'recorded' proof. No game.
param([Parameter(Mandatory)][string]$Base,[Parameter(Mandatory)][string]$ShipRun,
      [string]$Python=(Join-Path $HOME '.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe'),
      [switch]$Controls)
$ErrorActionPreference='Stop'
$root=(Resolve-Path "$PSScriptRoot/../../..").Path
$lab=Join-Path $root 'artifacts\engine-pairing\layers'
$src=Join-Path $root 'tests\paired_gate_order.cpp'
$reader=Join-Path $PSScriptRoot 'review_gate_order.py'
$Base=(Resolve-Path -LiteralPath $Base).Path
$ShipRun=(Resolve-Path -LiteralPath $ShipRun).Path
$prefix=if($Controls){'range-control-'}else{'gateorder-'}
$proof=Join-Path $lab ($prefix+[DateTime]::UtcNow.ToString('yyyyMMdd-HHmmss-ffffff'))
Push-Location -LiteralPath $root
try{
    & $Python -B -c "import sys;from pathlib import Path;sys.path.insert(0,'tools/remix_runtime');from evidence_budget import require_artifact_space;require_artifact_space(Path('artifacts'),32*1024*1024)"
    if($LASTEXITCODE){throw 'Insufficient experiment space'}
    New-Item -ItemType Directory -Path $proof|Out-Null
    Write-Output $proof
    Set-Location -LiteralPath $proof
    $files=@($reader,$PSCommandPath)
    if(!$Controls){
        $vc='C:\Program Files\Microsoft Visual Studio\18\Community\VC\Auxiliary\Build\vcvars32.bat'
        $sdk=Join-Path $root 'artifacts\remix-runtime\deps\reshade\include'
        $cc='"{0}" >nul && cl /nologo /std:c++20 /EHsc /O2 /W4 /WX /MT /LD /I"{1}" "{2}" /link /Brepro /OUT:Order.addon32 d3d11.lib' -f $vc,$sdk,$src
        & $env:ComSpec /d /s /c $cc
        if($LASTEXITCODE){throw 'Order observer build failed'}
        $files+=@($src,'Order.addon32')
    }
    $pins=@{}
    foreach($file in $files){$pins[(Split-Path -Leaf $file)]=(Get-FileHash -LiteralPath $file).Hash}
    $pins|ConvertTo-Json|Set-Content -LiteralPath 'control-inputs.json' -Encoding ascii
    & $Python -B $reader $proof $Base $ShipRun --run
    if($LASTEXITCODE){throw 'Gate order proof failed'}
}finally{Pop-Location}
