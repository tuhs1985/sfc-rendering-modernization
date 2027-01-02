# Hidden synthetic primitives or a reconstruction from one local B-ink recording. Reuse the pinned translator and settings.
param([string]$Python=(Join-Path $HOME '.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe'),[string]$ShipRun)
$ErrorActionPreference='Stop'
$root=(Resolve-Path "$PSScriptRoot/../../..").Path
$lab="$root\artifacts\engine-pairing\layers"
$tests="$root\tests"
$vc='C:\Program Files\Microsoft Visual Studio\18\Community\VC\Auxiliary\Build\vcvars32.bat'
$sdk="$root\artifacts\remix-runtime\deps\reshade\include"
$prefix=if($ShipRun){'mesh-'}else{'vertex-'}
if($ShipRun){$ShipRun=(Resolve-Path -LiteralPath $ShipRun).Path}
$run=Join-Path $lab ($prefix+[DateTime]::UtcNow.ToString('yyyyMMdd-HHmmss-ffffff'))
Push-Location -LiteralPath $root
try {
    & $Python -B -c "from pathlib import Path;import sys;sys.path.insert(0,'tools/remix_runtime');from evidence_budget import require_artifact_space;require_artifact_space(Path('artifacts'),256*1024*1024)"
    if($LASTEXITCODE){throw 'Insufficient space'}
    $base=& $Python -B -c "import sys;sys.path.insert(0,'tools/ue_wrapper/pairing');import layer_receipt as lr,stage_pause;stage_pause.verify();print(lr.verify()['offscreen'])"
    if($LASTEXITCODE -or $base -notmatch '^translated-\d{8}-\d{6}-\d{6}$'){throw 'No matching translated reference'}
    $expected=(Get-Content -LiteralPath "$lab\$base\result.json" -Raw|ConvertFrom-Json).inputs
    New-Item -ItemType Directory -Path $run|Out-Null
    Set-Location -LiteralPath $run
    Write-Output $run
    $files=@('DDraw.dll','D3DImm.dll','dgVoodoo.conf','dxgi.dll')
    if(!$ShipRun){$files+=@('translated.exe','Split.addon32')}
    foreach($name in $files){
        $source=Join-Path "$lab\$base" $name
        if((Get-FileHash -LiteralPath $source).Hash -ne $expected.$name){throw "Unverified $name"}
        Copy-Item -LiteralPath $source -Destination $run
        if((Get-FileHash -LiteralPath $name).Hash -ne $expected.$name){throw "Invalid $name"}
    }
    Set-Content -LiteralPath 'ReShade.ini' -Encoding ascii -Value "[GENERAL]`nNoDebugInfo=1`nNoReloadOnInit=1`n[ADDON]`nAddonPath=.\"
    # ReShade writes its resolved configuration on shutdown. Preserve both.
    Copy-Item -LiteralPath 'ReShade.ini' -Destination 'ReShade.before.ini'
    $cc='"{0}" >nul && cl /nologo /std:c++20 /W4 /WX /O2 /MT /EHsc /LD /I"{1}" "{2}\paired_vertex_probe.cpp" /link /OUT:Vertices.addon32 /Brepro d3d11.lib' -f $vc,$sdk,$tests
    $pins=@("$tests/paired_vertex_probe.cpp",$PSCommandPath,'Vertices.addon32','ReShade.before.ini')
    if($ShipRun){
        $cc=$cc.Replace('/LD ','/LD /DSFC_SHIP_VERTEX_LAB ')+(' && cl /nologo /std:c++20 /W4 /WX /O2 /MT /EHsc "{0}\paired_ship_submit.cpp" /Fe:ships.exe /link /Brepro dxguid.lib user32.lib' -f $tests)
        $pins+=@("$tests/paired_ship_submit.cpp",'ships.exe')
    }
    & $env:ComSpec /d /s /c $cc
    if($LASTEXITCODE){throw 'Vertex proof build failed'}
    $inputs=@{}
    foreach($file in $pins){
        $inputs[(Split-Path -Leaf $file)]=(Get-FileHash -LiteralPath $file).Hash
    }
    $inputs|ConvertTo-Json|Set-Content -LiteralPath inputs.json -Encoding ascii
    if($ShipRun){
        & $Python -B "$PSScriptRoot/review_vertex_ships.py" $run $ShipRun --run
    }else{
        & $Python -B "$PSScriptRoot/review_vertices.py" $run --run
    }
    if($LASTEXITCODE){throw 'Offline vertex check failed'}
}finally{Pop-Location}
