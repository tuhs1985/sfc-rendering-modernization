param([ValidateSet('contract','producer','addon','input')][string]$Part='contract')
$ErrorActionPreference='Stop'
$root=(Resolve-Path "$PSScriptRoot/../../..").Path
$out=Join-Path $root 'artifacts/engine-pairing/bin'
New-Item -ItemType Directory -Path $out -Force | Out-Null
$vc='C:\Program Files\Microsoft Visual Studio\18\Community\VC\Auxiliary\Build'
function Build-PairingTool($arch,$name,$source,$options) {
    $bin="$out\$name-$arch"
    $cmd='"{0}\vcvars{1}.bat" >nul && cl /nologo /std:c++20 /EHsc /O2 /MT /W4 /WX /I"{2}\src\rendering\ue" /I"{2}\src\transport" "{3}" /Fo:"{4}.obj" /Fe:"{4}.exe" {5} /link /Brepro advapi32.lib ole32.lib user32.lib d3d11.lib dxgi.lib' -f $vc,$arch,$root,$source,$bin,$options
    # The real client is a GUI application. Do not consume its startup show
    # policy on a console before exercising its first game window.
    if($name -in 'probe','startup-probe'){$cmd+=' /SUBSYSTEM:WINDOWS /ENTRY:wmainCRTStartup'}
    & $env:ComSpec /d /s /c $cmd
    if ($LASTEXITCODE) {throw "$name build failed ($arch)"}
}
if($Part -eq 'contract'){
    foreach($arch in 32,64){
        Build-PairingTool $arch contract "$root\tests\paired_contract.cpp" ''
        & "$out\contract-$arch.exe"
        if($LASTEXITCODE){throw "Contract failed ($arch)"}
    }
} elseif($Part -eq 'producer'){
    Build-PairingTool 32 producer "$root\tests\paired_producer.cpp" ''
} elseif($Part -eq 'input'){
    foreach($arch in 32,64){
        Build-PairingTool $arch input "$root\tests\paired_input.cpp" ''
        & "$out\input-$arch.exe"
        if($LASTEXITCODE){throw "Input check failed ($arch)"}
    }
} elseif($Part -eq 'addon'){
    $python=Join-Path $HOME '.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe'
    & $python -B "$PSScriptRoot/stage_present.py" source
    if($LASTEXITCODE){throw 'Observer staging failed'}
    $deps="$root\artifacts\remix-runtime\deps"
    $detours="$deps\detours\Detours-e4bfd6b03e50de46b47abfbd1e46b384f0c5f833"
    $runtime="$root\tools\remix_runtime"
    $includes='/I"{0}" /I"{1}\reshade\include" /I"{2}\src\rendering\ue" /I"{2}\src\transport" /I"{3}"' -f $PSScriptRoot,$deps,$root,$runtime
    $options='/std:c++20 /EHsc /W4 /WX /LD /nologo'
    Push-Location $out
    try{
        $command='"{0}\vcvars32.bat" >nul && cl {1} {2} /DSFC_INTERIOR_AA /I"{3}\artifacts\ue-interior-build" /I"{4}\include" /sourceDependencies addon.deps.json paired_addon.cpp /Fe:SFCRemixReturn.dll /link /Brepro /DEF:"{5}\return_addon.def" "{4}\lib.X86\detours.lib" "{3}\artifacts\remix-runtime\return-bin\reshade_registration.lib" d3d11.lib d3dcompiler.lib advapi32.lib ole32.lib user32.lib' -f $vc,$options,$includes,$root,$detours,$runtime
        & $env:ComSpec /d /s /c $command
        if($LASTEXITCODE){throw 'Isolated final-image observer build failed'}
        $command='"{0}\vcvars32.bat" >nul && cl /std:c++20 /EHsc /W4 /WX /nologo {1} /I"{2}\include" /sourceDependencies launcher.deps.json paired_launcher.cpp /Fe:paired_launcher.exe /link /Brepro "{2}\lib.X86\detours.lib" bcrypt.lib user32.lib' -f $vc,$includes,$detours
        & $env:ComSpec /d /s /c $command
        if($LASTEXITCODE){throw 'Paired launcher build failed'}
        Build-PairingTool 32 boot "$root\tests\paired_start.cpp" ''
        $command='"{0}\vcvars32.bat" >nul && cl {1} {2} "{3}\tests\paired_effect.cpp" /Fe:PairedFinal.dll /link /Brepro d3d11.lib dxgi.lib user32.lib' -f $vc,$options,$includes,$root
        & $env:ComSpec /d /s /c $command
        if($LASTEXITCODE){throw 'ReShade fixture registration failed'}
        Build-PairingTool 32 probe "$root\tests\paired_runtime.cpp" ''
        Build-PairingTool 32 startup-probe "$root\tests\paired_runtime.cpp" '/DSFC_STARTUP_FIXTURE PairedFinal.lib'
        & $python -B "$PSScriptRoot/stage_present.py" receipt
        if($LASTEXITCODE){throw 'Failed to record observer receipt'}
    }finally{Pop-Location}
} else {throw "Unknown build part"}
