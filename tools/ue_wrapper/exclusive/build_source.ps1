# Developers only. Keep original receiver, launcher and earlier fixtures intact.
param([ValidateSet('Callback','Maps','Source','Hardware','Surface','Equality','Load','Compact','Texture','Order','Stream','Async','Burst','Gather','Sample','Match','Ink','Recovered')][string]$Target='Maps',[string]$Decomp,[string]$Distribution,[string]$WslUser)
$ErrorActionPreference='Stop'
$root=(Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '../../..')).Path
$py=Join-Path $HOME '.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe'
$vc='C:\Program Files\Microsoft Visual Studio\18\Community\VC\Auxiliary\Build\vcvars32.bat'
$privateInput=$false
$compiled=$false
Push-Location -LiteralPath $root
try {
    $folder=Join-Path $root 'artifacts/ue-exclusive/operations/source'
    if($Target -eq 'Callback'){
        & $py -B "$PSScriptRoot/stage_source_callback.py" prepare
        if($LASTEXITCODE){throw 'Unverified producer inputs'}
        Set-Location -LiteralPath (Join-Path $folder 'callback')
        $command='"{0}" >nul && cl /std:c++17 /EHsc /W4 /WX /O2 /MT /arch:SSE2 /nologo /DSFC_SOURCE_COMPACT /DSFC_NATIVE_LIGHT_DISCOVERY /I. /I"{1}" /I"{2}\tools\m1_component" /I"{2}\tests" /sourceDependencies consumer.deps.json consumer.cpp /Fe:consumer.exe /link /Brepro' -f $vc,$PSScriptRoot,$root
        & $env:ComSpec /d /s /c $command
        if($LASTEXITCODE){throw 'Native callback build failed'}
    }
    if($Target -eq 'Surface'){
        Set-Location -LiteralPath $folder
        $command='"{0}" >nul && cl /std:c++20 /EHsc /W4 /WX /O2 /MT /nologo /I"{1}" /sourceDependencies surface.deps.json "{2}\tests\exclusive_surface.cpp" /Fe:surface.exe /link /Brepro' -f $vc,$PSScriptRoot,$root
        & $env:ComSpec /d /s /c $command
        if($LASTEXITCODE){throw 'Surface fixture build failed'}
        & ".\surface.exe"
        if($LASTEXITCODE){throw 'Surface checks failed'}
    }
    if($Target -eq 'Match'){
        Set-Location -LiteralPath $folder
        $command='"{0}" >nul && cl /std:c++20 /EHsc /W4 /WX /O2 /MT /nologo /I"{1}" /sourceDependencies match.deps.json "{2}\tests\exclusive_source_match.cpp" /Fe:match.exe /link /Brepro' -f $vc,$PSScriptRoot,$root
        & $env:ComSpec /d /s /c $command
        if($LASTEXITCODE){throw 'Match fixture build failed'}
        & ".\match.exe"
        if($LASTEXITCODE){throw 'Match checks failed'}
    }
    if($Target -eq 'Source'){
        & $py -B -c "import sys;sys.path.insert(0,'tools/ue_wrapper');from experiment_storage import preflight;preflight(32*1024**2)"
        if($LASTEXITCODE){throw 'Insufficient fixture space'}
        Set-Location -LiteralPath $folder
        $command='"{0}" >nul && cl /std:c++20 /EHsc /W4 /WX /O2 /MT /nologo /I"{1}" /sourceDependencies ranges.deps.json "{2}\tests\exclusive_source_events.cpp" /Fe:ranges.exe /link /Brepro' -f $vc,$PSScriptRoot,$root
        & $env:ComSpec /d /s /c $command
        if($LASTEXITCODE){throw 'Source range fixture build failed'}
        & ".\ranges.exe"
        if($LASTEXITCODE){throw 'Source range checks failed'}
    }
    if($Target -in 'Hardware','Ink','Equality','Load','Compact','Texture','Order','Stream','Async','Burst','Gather','Sample','Recovered') {
        $name=if($Target -eq 'Hardware'){'hal'}else{$Target.ToLowerInvariant()}
        if($Target -in 'Recovered','Ink'){
            if(!$Decomp){throw 'Specify the read-only OP source repository'}
            $options=@('--repo',$Decomp)
            if($Distribution){$options+=@('--distribution',$Distribution)}
            if($WslUser){$options+=@('--wsl-user',$WslUser)}
            & $py -B "$PSScriptRoot/stage_source_$name.py" prepare @options
            $privateInput=$LASTEXITCODE -eq 0
        }elseif($Target -in 'Gather','Sample'){
            $option=if($Target -eq 'Gather'){'--local'}else{'--sample'}
            & $py -B "$PSScriptRoot/stage_source_burst.py" prepare $option
        }elseif($Target -eq 'Compact'){
            & $py -B "$PSScriptRoot/stage_source_load.py" prepare --compact
        }else{
            & $py -B "$PSScriptRoot/stage_source_$name.py" prepare
        }
        if($LASTEXITCODE){throw 'Hardware fixture staging failed'}
        Set-Location -LiteralPath (Join-Path $folder $name)
        $command='"{0}" >nul && cl /std:c++20 /EHsc /W4 /WX /O2 /MT /nologo /I. /I"{1}\tests" /I"{2}" /sourceDependencies hal.deps.json hardware.cpp /Fe:translated.exe /link /Brepro dxguid.lib user32.lib' -f $vc,$root,$PSScriptRoot
        & $env:ComSpec /d /s /c $command
        if($LASTEXITCODE){throw 'Hardware fixture build failed'}
        if($Target -in 'Order','Stream','Async','Burst','Gather','Sample','Recovered'){
            $command='"{0}" >nul && cl /std:c++20 /W4 /WX /nologo /EHsc /MT /O2 /LD /I"{1}\artifacts\remix-runtime\deps\reshade\include" /I"{2}\observer" /I"{3}\..\pairing" /I. /sourceDependencies order.deps.json /I"{3}" /I"{1}\tests" watch.cpp /link /OUT:Split.addon32 /Brepro d3d11.lib dxgi.lib d3dcompiler.lib user32.lib' -f $vc,$root,$folder,$PSScriptRoot
            & $env:ComSpec /d /s /c $command
            if($LASTEXITCODE){throw 'Order fixture build failed'}
        }
        if($Target -eq 'Texture'){
            $command='"{0}" >nul && cl /std:c++20 /W4 /WX /nologo /EHsc /MT /O2 /LD /I"{1}\artifacts\remix-runtime\deps\reshade\include" /I"{2}\observer" /I"{3}\..\pairing" /sourceDependencies device.deps.json "{1}\tests\exclusive_source_device.cpp" /link /OUT:Lifetime.addon32 /Brepro d3d11.lib dxgi.lib user32.lib' -f $vc,$root,$folder,$PSScriptRoot
            & $env:ComSpec /d /s /c $command
            if($LASTEXITCODE){throw 'Lifetime fixture build failed'}
        }
        if($Target -eq 'Compact'){
            $command='"{0}" >nul && cl /std:c++20 /EHsc /W4 /WX /nologo /O2 /MT /I"{1}" /sourceDependencies delta.deps.json "{2}\tests\exclusive_source_delta.cpp" /Fe:delta.exe /link /Brepro' -f $vc,$PSScriptRoot,$root
            & $env:ComSpec /d /s /c $command
            if($LASTEXITCODE){throw 'Compact source check build failed'}
        }
    }
    if($Target -eq 'Maps') {
        & $py -B "$PSScriptRoot/stage_source.py" stage
        if($LASTEXITCODE){throw 'Unverified paired control'}
        $deps=Join-Path $root 'artifacts/remix-runtime/deps'
        $detours=Join-Path $deps 'detours/Detours-e4bfd6b03e50de46b47abfbd1e46b384f0c5f833'
        $pair=Join-Path $PSScriptRoot '../pairing'
        $runtime=Join-Path $root 'tools/remix_runtime'
        $inc='/I"{0}" /I"{1}" /I"{2}\reshade\include" /I"{3}\src\rendering\ue" /I"{3}\src\transport" /I"{3}\artifacts\ue-interior-build" /I"{4}\include" /I"{5}"' -f $PSScriptRoot,$pair,$deps,$root,$detours,$runtime
        Set-Location -LiteralPath (Join-Path $folder 'observer')
        $command='"{0}" >nul && cl /std:c++20 /EHsc /W4 /WX /nologo /LD /DSFC_INTERIOR_AA {1} /sourceDependencies route.deps.json observed.cpp /Fe:SFCRemixReturn.dll /link /Brepro /DEF:"{2}\return_addon.def" "{3}\lib.X86\detours.lib" "{4}\artifacts\remix-runtime\return-bin\reshade_registration.lib" d3d11.lib d3dcompiler.lib advapi32.lib ole32.lib user32.lib' -f $vc,$inc,$runtime,$detours,$root
        & $env:ComSpec /d /s /c $command
        if($LASTEXITCODE){throw 'Graphics observation build failed'}
        $command='"{0}" >nul && cl /std:c++20 /EHsc /W4 /WX /nologo /O2 {1} /I"{2}\tests" /sourceDependencies mapped.deps.json mapped.cpp /Fe:d3d11_return_fixture.exe /link /Brepro d3d11.lib d3dcompiler.lib dxgi.lib user32.lib' -f $vc,$inc,$root
        & $env:ComSpec /d /s /c $command
        if($LASTEXITCODE){throw 'Startup lifetime fixture build failed'}
    }
    $compiled=$true
} finally {
    Pop-Location
    if($privateInput){
        $action=if($compiled){'finish'}else{'discard'}
        & $py -B "$PSScriptRoot/stage_source_$name.py" $action
        if($LASTEXITCODE){throw 'Reference build receipt failed'}
    }
}
