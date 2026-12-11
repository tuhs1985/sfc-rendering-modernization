param([string]$OutputPath,[switch]$Candidate)
$ErrorActionPreference='Stop'
$root=(Resolve-Path (Join-Path $PSScriptRoot '../..')).Path
if(!$OutputPath){$OutputPath=Join-Path $root $(if($Candidate){'artifacts/ue-foundation/Shipping/glow-candidate-stage/glow_receiver.exe'}else{'artifacts/ue-foundation/Shipping/bloom-check-stage/bloom_receiver.exe'})}
$OutputPath=[IO.Path]::GetFullPath($OutputPath)
New-Item -ItemType Directory -Path (Split-Path $OutputPath -Parent) -Force | Out-Null
$vc='C:\Program Files\Microsoft Visual Studio\18\Community\VC\Auxiliary\Build\vcvars64.bat'
$object=[IO.Path]::ChangeExtension($OutputPath,'.obj')
# Compile-time-only receiver probe; the normal receiver has no diagnostic code.
$extra=if($Candidate){'/DSFC_BLOOM_CANDIDATE_PROBE'}else{''}
$command='"{0}" && cl /nologo /std:c++20 /EHsc /O2 /MT /W4 /WX /DSFC_BLOOM_RETURN_PROBE {4} "{1}\src\rendering\ue\ue_output_receiver.cpp" /Fo:"{2}" /Fe:"{3}" /link /Brepro d3d11.lib dxgi.lib d3dcompiler.lib advapi32.lib ole32.lib user32.lib' -f $vc,$root,$object,$OutputPath,$extra
& $env:ComSpec /d /s /c $command
if($LASTEXITCODE -ne 0){throw 'Bloom diagnostic receiver build failed'}
Write-Output $OutputPath
