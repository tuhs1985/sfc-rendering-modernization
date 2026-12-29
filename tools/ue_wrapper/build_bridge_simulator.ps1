# Compile only the diagnostic front end against the existing receiver and shader build.
$ErrorActionPreference='Stop'
$root=(Resolve-Path (Join-Path $PSScriptRoot '../..')).Path
$out=Join-Path $root 'artifacts/bridge-simulator/bin'
New-Item -ItemType Directory -Force -Path $out | Out-Null
$vc='C:\Program Files\Microsoft Visual Studio\18\Community\VC\Auxiliary\Build'
$detours=Join-Path $root 'artifacts/remix-runtime/deps/detours/Detours-e4bfd6b03e50de46b47abfbd1e46b384f0c5f833'
$command='"{0}\vcvars32.bat" && cl /nologo /std:c++20 /EHsc /O2 /MT /W4 /WX /DSFC_INTERIOR_AA /I"{1}/artifacts/ue-interior-build" /I"{3}\include" "{1}\tests\ue_bridge_simulator.cpp" /Fo:"{2}\simulator.obj" /Fe:"{2}\simulator.exe" /link /Brepro "{3}\lib.X86\detours.lib" d3d11.lib dxgi.lib d3dcompiler.lib advapi32.lib ole32.lib user32.lib' -f $vc,$root,$out,$detours
# Many more edges need exact hardware replay in the large grid. Keep the
# qualification fixture byte-identical and expand only its diagnostic work cap.
$inc=Join-Path $root 'tools/native_insertion'
$source=Get-Content -LiteralPath (Join-Path $inc 'gate_fixture.h') -Raw
if ([regex]::Matches($source,'\+\+quantizationChecks>96\|\|').Count -ne 1) {throw 'Review fixture replay budget'}
Set-Content -LiteralPath (Join-Path $out 'simulator_gate.h') -Value ($source.Replace('++quantizationChecks>96||','++quantizationChecks>512||')) -Encoding utf8
$command=$command.Replace('cl /nologo',('cl /nologo /I"{0}" /I"{1}"' -f $out,$inc))
& $env:ComSpec /d /s /c $command
if($LASTEXITCODE){throw 'Simulator compilation failed'}
