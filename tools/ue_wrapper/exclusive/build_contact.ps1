# Standalone OP probe under the ignored lab. No game installation or launch.
$ErrorActionPreference='Stop'
$root=(Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '../../..')).Path
$py=Join-Path $HOME '.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe'
$vc='C:\Program Files\Microsoft Visual Studio\18\Community\VC\Auxiliary\Build\vcvars32.bat'
$tests=Join-Path $root 'tests'
$m1=Join-Path $root 'tools/m1_component'
$out=Join-Path $root 'artifacts/ue-exclusive/operations/source/contact-004'
& $py -B "$PSScriptRoot/stage_contact.py"
if($LASTEXITCODE){throw 'Passive observer staging failed'}
Push-Location -LiteralPath $out
try {
    $gpu='"{0}" >nul && cl /nologo /std:c++20 /EHsc /O2 /MT /arch:SSE2 /W4 /WX /sourceDependencies gpu.json /I"{1}" /c "{2}\exclusive_contact_gpu.cpp" /Fo:gpu.obj' -f $vc,$out,$tests
    & $env:ComSpec /d /s /c $gpu
    if($LASTEXITCODE){throw 'Private GPU control compilation failed'}
    $jobs=@(
        @('m1','observed.cpp','m1_light_component.dll','/LD',('/DEF:"{0}\native_light_component.def"' -f $m1)),
        @('contact','fixture.cpp','contact.exe','gpu.obj user32.lib','')
    )
    foreach ($job in $jobs) {
        $name,$inputFile,$bin,$flags,$link=$job
        $command='"{0}" >nul && cl /nologo /std:c++17 /EHsc /O2 /MT /arch:SSE2 /W4 /WX /sourceDependencies {1}.json /DSFC_NATIVE_LIGHT_DISCOVERY /I"{2}" /I"{3}" /I"{4}" /I"{5}" {6} "{7}" /Fo:{1}.obj /Fe:{8} /link /Brepro {9}' -f $vc,$name,$PSScriptRoot,$m1,$out,$tests,$flags,$inputFile,$bin,$link
        & $env:ComSpec /d /s /c $command
        if($LASTEXITCODE){throw "$name compilation failed"}
    }
} finally {
    Pop-Location
}
