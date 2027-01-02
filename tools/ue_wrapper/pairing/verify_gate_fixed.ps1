# Three simultaneous private copies of the two independent references.
param([Parameter(Mandatory)][string]$Base,[Parameter(Mandatory)][string]$ShipRun,
      [string]$Python=(Join-Path $HOME '.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe'))
$ErrorActionPreference='Stop'
$root=(Resolve-Path "$PSScriptRoot/../../..").Path
$lab=Join-Path $root 'artifacts\engine-pairing\layers'
$src=Join-Path $root 'tests\paired_gate_same_draw.cpp'
$reader=Join-Path $PSScriptRoot 'review_gate_fixed.py'
$Base=(Resolve-Path -LiteralPath $Base).Path
$ShipRun=(Resolve-Path -LiteralPath $ShipRun).Path
$prefix='fixed-draw-'
$proof=Join-Path $lab ($prefix+[DateTime]::UtcNow.ToString('yyyyMMdd-HHmmss-ffffff'))
Push-Location -LiteralPath $root
try{
    & $Python -B -c "import sys;from pathlib import Path;sys.path.insert(0,'tools/remix_runtime');from evidence_budget import require_artifact_space;require_artifact_space(Path('artifacts'),32*1024*1024)"
    if($LASTEXITCODE){throw 'Insufficient experiment space'}
    New-Item -ItemType Directory -Path $proof|Out-Null
    Write-Output $proof
    Set-Location -LiteralPath $proof
    $files=@($reader,$PSCommandPath)
    $vc='C:\Program Files\Microsoft Visual Studio\18\Community\VC\Auxiliary\Build\vcvars32.bat'
    $sdk=Join-Path $root 'artifacts\remix-runtime\deps\reshade\include'
    $cc='"{0}" >nul && cl /nologo /std:c++20 /EHsc /O2 /W4 /WX /MT /LD /I"{1}" "{2}" /link /Brepro /OUT:GatePair.addon32 d3d11.lib d3dcompiler.lib' -f $vc,$sdk,$src
    & $env:ComSpec /d /s /c $cc
    if($LASTEXITCODE){throw 'Same-draw observer build failed'}
    $files+=@($src,'GatePair.addon32',"$root\tests\paired_gate_split.cpp")
    $pins=@{}
    foreach($file in $files){$pins[(Split-Path -Leaf $file)]=(Get-FileHash -LiteralPath $file).Hash}
    $pins|ConvertTo-Json|Set-Content -LiteralPath 'fixed-inputs.json' -Encoding ascii
    & $Python -B $reader $proof $Base $ShipRun --run
    if($LASTEXITCODE){throw 'Same-draw proof failed'}
}finally{Pop-Location}
