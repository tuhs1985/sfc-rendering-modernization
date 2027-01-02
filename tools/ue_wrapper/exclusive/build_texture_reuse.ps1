# Developer-only x86 fixture in the ignored, private graphics lab.
$ErrorActionPreference='Stop'
$root=(Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '../../..')).Path
$py=Join-Path $HOME '.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe'
$vc='C:\Program Files\Microsoft Visual Studio\18\Community\VC\Auxiliary\Build\vcvars32.bat'
$sdk=Join-Path $root 'artifacts/remix-runtime/deps/reshade/include'
$source=Join-Path $root 'tests/exclusive_texture_reuse.cpp'
Push-Location -LiteralPath $root
try {
    & $py -B "$PSScriptRoot/texture_lifetime.py" prepare
    if($LASTEXITCODE){throw 'Unverified parent or insufficient space'}
    Set-Location -LiteralPath (Join-Path $root 'artifacts/ue-exclusive/operations/routes/reuse')
    $command='"{0}" >nul && cl /nologo /std:c++20 /EHsc /O2 /MT /W4 /WX /I"{1}" /DSFC_TEXTURE_LIFETIME_OBSERVER /LD "{2}" /Fo:observer.obj /link /OUT:Split.addon32 /Brepro d3d11.lib d3dcompiler.lib dxgi.lib user32.lib && cl /nologo /std:c++20 /EHsc /O2 /MT /W4 /WX /I. "{2}" /Fe:translated.exe /link /Brepro dxguid.lib user32.lib' -f $vc,$sdk,$source
    & $env:ComSpec /d /s /c $command
    if($LASTEXITCODE){throw 'Texture lifetime build failed'}
} finally { Pop-Location }
