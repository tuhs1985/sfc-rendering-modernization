# Developer-only diagnostics. Compile and exercise local data with SFC closed.
$ErrorActionPreference='Stop'
$root=(Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '../../..')).Path
$py=Join-Path $HOME '.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe'
$vc='C:\Program Files\Microsoft Visual Studio\18\Community\VC\Auxiliary\Build'
& $py -B (Join-Path $PSScriptRoot 'stage_observation.py')
if ($LASTEXITCODE) {throw 'Observer staging failed'}
$out=Join-Path $root 'artifacts/ue-exclusive/observer-origins'
$m1=Join-Path $root 'tools/m1_component'
Push-Location -LiteralPath $out
try {
    $jobs=@(
        @('samples',(Join-Path $root 'tests/exclusive_observation.cpp'),'',''),
        @('fleet',(Join-Path $root 'tests/exclusive_fleet.cpp'),'',''),
        @('callback',(Join-Path $root 'tests/exclusive_component.cpp'),'/DSFC_NATIVE_LIGHT_DISCOVERY',''),
        @('m1_light_component','observed.cpp','/DSFC_NATIVE_LIGHT_DISCOVERY /LD',('/DEF:"{0}\native_light_component.def"' -f $m1))
    )
    foreach ($job in $jobs) {
        $name,$inputFile,$flags,$link=$job
        $ext=if ($flags.Contains('/LD')) {'dll'} else {'exe'}
        $command='"{0}\vcvars32.bat" >nul && cl /nologo /std:c++17 /EHsc /O2 /MT /arch:SSE2 /W4 /WX /sourceDependencies "{1}.json" /I"{2}" /I"{3}" /I"{4}" {5} "{6}" /Fo:"{1}.obj" /Fe:"{1}.{7}" /link /Brepro {8}' -f $vc,$name,$PSScriptRoot,$m1,$out,$flags,$inputFile,$ext,$link
        & $env:ComSpec /d /s /c $command
        if ($LASTEXITCODE) {throw "$name compilation failed"}
    }
} finally {
    Pop-Location
}
