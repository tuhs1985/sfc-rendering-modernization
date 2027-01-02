# Compile only the diagnostic front end against the existing receiver and shader build.
param([switch]$BreakSequence,[switch]$Duplex)
$ErrorActionPreference='Stop'
$root=(Resolve-Path (Join-Path $PSScriptRoot '../..')).Path
$out=Join-Path $root 'artifacts/bridge-simulator/bin'
if($BreakSequence){$out=Join-Path $root 'artifacts/bridge-simulator/sequence-bin'}
if($Duplex){
    if($BreakSequence){throw 'Use one standalone fixture type'}
    $out=Join-Path $root 'artifacts/engine-pairing/duplex/bin'
}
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
# Place the diagnostic end timestamp before the last lease signal submits
# that owner's commands. A post-signal marker can sit until the next frame.
$runtime=Join-Path $root 'tools/remix_runtime'
# Keep the original draw-count fixture available. Substitute source damage
# only in the simulator copy, before the cohort is sealed and published.
$fixture=Get-Content -LiteralPath (Join-Path $runtime 'source_timing_fixture.h') -Raw
$offer='cohort.offer(row,damage);'
if ([regex]::Matches($fixture,[regex]::Escape($offer)).Count -ne 1) {throw 'Review source damage boundary'}
Set-Content -LiteralPath (Join-Path $out 'simulator_source.h') -Value ($fixture.Replace($offer,'::simulatorDamage(i,damage);'+$offer+'if(::holdSecondOwner && row[7]==5)continue;')) -Encoding utf8
$receiver=Get-Content -LiteralPath (Join-Path $runtime 'd3d9_game_receiver.h') -Raw
$marker='item.lease.signal(fencedContext.Get(),cohortGate);'
if ([regex]::Matches($receiver,[regex]::Escape($marker)).Count -ne 1) {throw 'Review lease timing boundary'}
Set-Content -LiteralPath (Join-Path $out 'simulator_receiver.h') -Value ($receiver.Replace($marker,'::simulatorBeforeSignal();'+$marker)) -Encoding utf8
$command=$command.Replace('cl /nologo',('cl /nologo /I"{0}" /I"{1}" /I"{2}"' -f $out,$inc,$runtime))
if($Duplex){
    # Use exactly the private link header compiled into the D proof.
    $include=Join-Path $root 'artifacts/engine-pairing/stage/src/ue_wrapper/Plugins/SFCBridge/Source/SFCBridgeRuntime/Private'
    if(-not (Select-String -SimpleMatch -Quiet -LiteralPath (Join-Path $include 'paired_link.h') -Pattern 'ctl.flags!=(Proof|Trace|Delivery)')){
        throw 'Build the isolated --duplex-proof host first'
    }
    Copy-Item -LiteralPath (Join-Path $PSScriptRoot 'pairing/paired_producer.h') -Destination $out
    $command=$command.Replace('cl /nologo',('cl /nologo /DSFC_SIM_DUPLEX /I"{0}" /I"{1}/src/rendering/ue" /I"{1}/src/transport"' -f $include,$root))
}
& $env:ComSpec /d /s /c $command
if($LASTEXITCODE){throw 'Simulator compilation failed'}
