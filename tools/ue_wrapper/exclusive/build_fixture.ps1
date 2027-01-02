# Developer-only x86 source and read-only reference clients. No installation.
$ErrorActionPreference='Stop'
$root=(Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '../../..')).Path
$py=Join-Path $HOME '.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe'
$vc='C:\Program Files\Microsoft Visual Studio\18\Community\VC\Auxiliary\Build'
Push-Location -LiteralPath $root
try {
    & $py -B -c "import sys;sys.path.insert(0,'tools/ue_wrapper');from experiment_storage import preflight;preflight(650*1024**2)"
    if ($LASTEXITCODE) {throw 'Insufficient trial space'}
    $folder=Join-Path $root 'artifacts/ue-exclusive/bin'
    [void](New-Item -Path $folder -Force -ItemType Directory)
    foreach ($name in 'exclusive_scene_legacy','exclusive_scene','exclusive_instances','source_scene_channel_tests','source_scene_view_tests') {
        $arch=if ($name -like 'exclusive*') {'32'} else {'64'}
        $source=Join-Path $root "tests/$name.cpp"
        $bin=Join-Path $folder "$name-$arch"
        $command='"{0}\vcvars{1}.bat" >nul && cl /nologo /std:c++20 /EHsc /O2 /MT /W4 /WX /I"{2}\src\rendering\ue" /I"{2}\src\transport" "{3}" /Fo:"{4}.obj" /Fe:"{4}.exe" /link /Brepro' -f $vc,$arch,$root,$source,$bin
        & $env:ComSpec /d /s /c $command
        if ($LASTEXITCODE) {throw "$name compilation failed"}
        if ($name -eq 'exclusive_instances') {
            & "$bin.exe" --test
            if ($LASTEXITCODE) {throw 'Instance controls failed'}
        }
        if ($arch -eq '64') {
            & "$bin.exe"
            if ($LASTEXITCODE) {throw "$name failed"}
        }
    }
    & $py -B (Join-Path $PSScriptRoot 'verify_replay.py')
    if ($LASTEXITCODE) {throw 'Replay failed'}
} finally {
    Pop-Location
}
