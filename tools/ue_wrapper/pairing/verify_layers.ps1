# Standalone GPU samples only. -Observe loads the SDK in the isolated test process.
param([string]$Python=(Join-Path $HOME '.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe'),
      [switch]$Observe,[switch]$CallbackMirror)
$ErrorActionPreference='Stop'
$root=(Resolve-Path "$PSScriptRoot/../../..").Path
$vc='C:\Program Files\Microsoft Visual Studio\18\Community\VC\Auxiliary\Build\vcvars32.bat'
$source=Join-Path $root 'tests/paired_layers.cpp'
$review=Join-Path $PSScriptRoot 'paired_layers.py'
$base=Join-Path $root 'artifacts/engine-pairing/layers'
$run=Join-Path $base ([DateTime]::UtcNow.ToString('yyyyMMdd-HHmmss-ffffff'))
Push-Location $root
try {
    & $Python -B -c "from pathlib import Path;import sys;sys.path.insert(0,'tools/remix_runtime');from evidence_budget import require_artifact_space;require_artifact_space(Path('artifacts'),24*1024*1024)"
    if ($LASTEXITCODE) {throw 'No space for the isolated fixture'}
    New-Item -ItemType Directory -Path $run | Out-Null
    $image=Join-Path $base 'layers-32.exe'
    $raw=Join-Path $run 'samples.bin'
    $mirror=Join-Path $run 'mirror.bin'
    $options=''
    $evidence=@($raw,$mirror)
    $inputs=@($source,$review,$PSCommandPath,(Join-Path $root 'tests/paired_layer_events.h'))
    if ($Observe -or $CallbackMirror) {
        $sdk=Join-Path $root 'artifacts/remix-runtime/deps/reshade/include'
        $full=Join-Path $root 'artifacts/remix-runtime/deps/reshade-full-6.7.1/extracted/ReShade32.dll'
        $plugin=Join-Path $root 'tests/paired_layer_observer.cpp'
        $module=Join-Path $run 'LayerEvents.addon32'
        $image=Join-Path $run 'native-layers.exe'
        $options='/DSFC_LAYER_OBSERVER'
        if((Get-FileHash -LiteralPath $full).Hash -ne 'a1ba732b5e31e0405cde322cc5ec62cf972b3fbaefbb6cbdc8a24da00d58ae24'){
            throw 'Unexpected graphics runtime'
        }
        Set-Location -LiteralPath $run
        $compile='"{0}" >nul && cl /nologo /LD /std:c++20 /EHsc /O2 /MT /W4 /WX /I"{1}" "{2}" /link /OUT:"{3}" /Brepro user32.lib d3d11.lib' -f $vc,$sdk,$plugin,$module
        & $env:ComSpec /d /s /c $compile
        if ($LASTEXITCODE) {throw 'Layer observer build failed'}
        Copy-Item -LiteralPath $full -Destination 'dxgi.dll'
        Set-Content -LiteralPath 'ReShade.ini' -Encoding ascii -Value "[GENERAL]`nNoDebugInfo=1`nNoReloadOnInit=1`n[ADDON]`nAddonPath=.\"
        $inputs+=@($full,$plugin,$module)
        $evidence+=@((Join-Path $run 'events.bin'),(Join-Path $run 'versions.bin'))
        if ($CallbackMirror) {
            $options+=' /DSFC_LAYER_BRANCH'
            $evidence+='--callback-mirror'
        }
    }
    $cmd='"{0}" >nul && cl /nologo /std:c++20 /EHsc /O2 /MT /W4 /WX {4} "{1}" /Fo:"{2}\layers-32.obj" /Fe:"{3}" /link /Brepro dxgi.lib d3d11.lib d3dcompiler.lib' -f $vc,$source,$base,$image,$options
    & $env:ComSpec /d /s /c $cmd
    if ($LASTEXITCODE) {throw 'Native layer fixture failed to build'}
    & $image $raw $mirror
    if ($LASTEXITCODE) {throw 'D3D11 layer proof failed'}
    $data=& $Python -B $review @evidence
    if ($LASTEXITCODE) {throw 'Sample comparison failed'}
    $hashes=@{}
    foreach ($file in $inputs+@($image)) {
        $hashes[(Split-Path -Leaf $file)]=(Get-FileHash -LiteralPath $file -Algorithm SHA256).Hash
    }
    $result=($data | ConvertFrom-Json)
    $result | Add-Member -NotePropertyName 'inputs' -NotePropertyValue $hashes
    $result | ConvertTo-Json -Depth 5 | Set-Content -LiteralPath (Join-Path $run 'verification.json') -Encoding utf8
    Write-Output $run
    Write-Output $data
} finally {
    Pop-Location
}
