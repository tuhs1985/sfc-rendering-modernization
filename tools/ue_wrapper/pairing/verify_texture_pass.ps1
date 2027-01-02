# Hidden, synthetic geometry only. Reuse the pinned translator and settings.
param([string]$Python=(Join-Path $HOME '.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe'))
$ErrorActionPreference='Stop'
$root=(Resolve-Path "$PSScriptRoot/../../..").Path
$lab="$root\artifacts\engine-pairing\layers"
$tests="$root\tests"
$vc='C:\Program Files\Microsoft Visual Studio\18\Community\VC\Auxiliary\Build\vcvars32.bat'
$sdk="$root\artifacts\remix-runtime\deps\reshade\include"
$run=Join-Path $lab ('texture-'+[DateTime]::UtcNow.ToString('yyyyMMdd-HHmmss-ffffff'))
Push-Location -LiteralPath $root
try {
    & $Python -B -c "from pathlib import Path;import sys;sys.path.insert(0,'tools/remix_runtime');from evidence_budget import require_artifact_space;require_artifact_space(Path('artifacts'),32*1024*1024)"
    if($LASTEXITCODE){throw 'Insufficient space'}
    $base=& $Python -B -c "import sys;sys.path.insert(0,'tools/ue_wrapper/pairing');import layer_receipt as lr;print(lr.verify()['offscreen'])"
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
    $cc='"{0}" >nul && cl /nologo /std:c++20 /W4 /WX /O2 /MT /EHsc /DSFC_TEXTURE_OBSERVER /LD /I"{1}" "{2}\paired_texture_pass.cpp" /Fo:observer.obj /link /OUT:Texture.addon32 /Brepro d3d11.lib d3dcompiler.lib user32.lib && cl /nologo /std:c++20 /W4 /WX /O2 /MT /EHsc "{2}\paired_texture_pass.cpp" /Fe:texture.exe /link /Brepro dxguid.lib user32.lib' -f $vc,$sdk,$tests
    & $env:ComSpec /d /s /c $cc
    if($LASTEXITCODE){throw 'Texture trial build failure'}
    $inputs=@{}
    foreach($f in @('texture.exe','Texture.addon32','dxgi.dll','DDraw.dll','D3DImm.dll','dgVoodoo.conf','ReShade.ini',"$tests/paired_texture_pass.cpp","$tests/paired_sample_readback.h","$PSScriptRoot/layer_survey.h","$PSScriptRoot/review_texture_pass.py",$PSCommandPath)){
        $inputs[(Split-Path -Leaf $f)]=(Get-FileHash -LiteralPath $f).Hash
    }
    $inputs|ConvertTo-Json|Set-Content -LiteralPath inputs.json -Encoding ascii
    & $Python -B -c "import os,subprocess;env={k:v for k,v in os.environ.items() if not k.startswith('SFC_')};r=subprocess.run([os.path.abspath('texture.exe')],env=env,stdout=open('draws.txt','xb'),stderr=open('errors.txt','xb'),timeout=25,creationflags=subprocess.CREATE_NO_WINDOW);print('Device3 exit',r.returncode);raise SystemExit(r.returncode)"
    if($LASTEXITCODE){
        Get-Content -LiteralPath draws.txt -Tail 3
        Get-Content -LiteralPath errors.txt -Tail 5
        throw 'Hidden texture trial failed'
    }
    $validated=& $Python -B "$PSScriptRoot/review_texture_pass.py" $run
    if($LASTEXITCODE){throw 'Texture references failed'}
    $file=Join-Path $run 'textures.bin'
    $digest=(Get-FileHash -LiteralPath $file).Hash
    $dest=[IO.File]::Open($file+'.gz',[IO.FileMode]::CreateNew)
    try {
        $zip=[IO.Compression.GZipStream]::new($dest,[IO.Compression.CompressionLevel]::Optimal)
        try {
            $src=[IO.File]::OpenRead($file)
            try{$src.CopyTo($zip)}finally{$src.Dispose()}
        }finally{$zip.Dispose()}
    }finally{$dest.Dispose()}
    $dest=[IO.File]::OpenRead($file+'.gz')
    try {
        $dec=[IO.Compression.GZipStream]::new($dest,[IO.Compression.CompressionMode]::Decompress)
        try{$got=[Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($dec))}finally{$dec.Dispose()}
    }finally{$dest.Dispose()}
    if($got -ne $digest -or ($validated|ConvertFrom-Json).samples_sha256 -ne $digest -or
       (Get-FileHash -LiteralPath $file).Hash -ne $digest){throw 'Compressed capture mismatch'}
    Remove-Item -LiteralPath $file
    $validated|Set-Content -LiteralPath result.json -Encoding ascii
    Write-Output $validated
}finally{Pop-Location}
