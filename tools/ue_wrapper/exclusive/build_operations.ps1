# Developers only. Keep original receiver, launcher and earlier fixtures intact.
param([ValidateSet('Recovery','Survey','Span','Hardware','Ships','Pipe')][string]$Target='Recovery')
$ErrorActionPreference='Stop'
$root=(Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '../../..')).Path
$py=Join-Path $HOME '.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe'
$vc='C:\Program Files\Microsoft Visual Studio\18\Community\VC\Auxiliary\Build\vcvars32.bat'
Push-Location -LiteralPath $root
try {
    & $py -B -c "import sys;sys.path.insert(0,'tools/ue_wrapper');from experiment_storage import preflight;preflight(96*1024**2)"
    if ($LASTEXITCODE) {throw 'Insufficient trial space'}
    $folder=Join-Path $root 'artifacts/ue-exclusive/operations'
    [void](New-Item -Path $folder -Force -ItemType Directory)
    function Build-PrivateFixture([string]$Source,[string]$Output,[string]$Libs) {
        $bin=Join-Path $folder $Output
        $command='"{0}" >nul && cl /nologo /std:c++20 /EHsc /O2 /MT /W4 /WX /I"{1}\src\rendering\ue" /I"{1}\src\transport" /I"{1}\artifacts\remix-runtime\deps\reshade\include" /sourceDependencies "{2}.deps.json" "{1}\tests\{3}" /Fo:"{2}.obj" /Fe:"{2}.exe" /link /Brepro {4}' -f $vc,$root,$bin,$Source,$Libs
        & $env:ComSpec /d /s /c $command
        if($LASTEXITCODE){throw "$Output build failed"}
    }
    if($Target -eq 'Pipe') {
        Build-PrivateFixture 'exclusive_pipe.cpp' 'pipe-32' ''
    }
    if($Target -eq 'Recovery') {
        Build-PrivateFixture 'exclusive_recovery.cpp' 'recovery-32' 'd3d12.lib dxgi.lib'
        Build-PrivateFixture 'paired_missions.cpp' 'mission-window-32' 'advapi32.lib ole32.lib user32.lib'
    }
    if($Target -eq 'Span' -or $Target -eq 'Hardware') {
        Build-PrivateFixture 'exclusive_span_test.cpp' 'span-32' ''
        & "$folder/span-32.exe"
        if($LASTEXITCODE){throw 'Span controls failed'}
    }
    if($Target -eq 'Survey') {
        & $py -B "$PSScriptRoot/stage_operations.py" source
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
    }
    if($Target -eq 'Hardware' -or $Target -eq 'Ships'){
        $sdk=Join-Path $root 'artifacts/remix-runtime/deps/reshade/include'
        $src=Join-Path $root 'tests'
        $pair=Join-Path $PSScriptRoot '../pairing'
        $script=if($Target -eq 'Ships'){'recorded_operations.py'}else{'hardware_operations.py'}
        & $py -B (Join-Path $PSScriptRoot $script) source
        if($LASTEXITCODE){throw 'Missing HAL reference'}
        $lab=if($Target -eq 'Ships'){'ships'}else{'hal'}
        Set-Location -LiteralPath (Join-Path $folder $lab)
        $defines=if($lab -eq 'ships'){'/DSFC_RECORDED_HAL /I.'}else{''}
        $app=if($lab -eq 'ships'){'exclusive_recorded.cpp'}else{'exclusive_hal.cpp'}
        $command='"{0}" >nul && cl /std:c++20 /W4 /WX /nologo /EHsc /MT /O2 /LD {5} /I"{1}" /I"{2}" /I"{3}" /sourceDependencies addon.deps.json "{4}\exclusive_hal_observer.cpp" /link /OUT:Split.addon32 /Brepro d3d11.lib dxgi.lib d3dcompiler.lib user32.lib && cl /std:c++20 /W4 /WX /nologo /EHsc /MT /O2 /I. /sourceDependencies hal.deps.json "{4}\{6}" /Fe:translated.exe /link /Brepro dxguid.lib user32.lib' -f $vc,$sdk,$PSScriptRoot,$pair,$src,$defines,$app
        & $env:ComSpec /d /s /c $command
        if($LASTEXITCODE){throw 'HAL suppression fixture build failed'}
    }
} finally { Pop-Location }
