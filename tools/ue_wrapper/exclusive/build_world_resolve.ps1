# Reuse the existing player AA shaders and private x86 test target.
$ErrorActionPreference='Stop'
$root=(Resolve-Path (Join-Path $PSScriptRoot '../../..')).Path
$vc=Join-Path $env:ProgramFiles 'Microsoft Visual Studio\18\Community\VC\Auxiliary\Build\vcvars32.bat'
$out=Join-Path $root 'artifacts/ue-exclusive/world/bin'
New-Item -ItemType Directory -Force -Path $out | Out-Null
$command='"{0}" && cl /nologo /std:c++20 /EHsc /O2 /MT /W4 /WX /DSFC_INTERIOR_AA /I"{1}/artifacts/ue-interior-build" /I"{1}/tools/remix_runtime" /I"{1}/tools/d3d9_proof" /I"{1}/tools/native_insertion" /I"{1}/src/rendering/ue" /I"{1}/src/transport" "{1}\tests\ue_exclusive_world.cpp" /Fo:"{2}\resolve.obj" /Fe:"{2}\resolve.exe" /link /Brepro d3d11.lib dxgi.lib d3dcompiler.lib advapi32.lib ole32.lib user32.lib' -f $vc,$root,$out
& $env:ComSpec /d /s /c $command
if($LASTEXITCODE -ne 0){throw "Offline world resolve build failed ($LASTEXITCODE)"}
