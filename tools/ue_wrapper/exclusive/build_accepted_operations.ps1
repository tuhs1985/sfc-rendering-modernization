$ErrorActionPreference='Stop'
$root=(Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '../../..')).Path
$py=Join-Path $HOME '.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe'
$vc='C:\Program Files\Microsoft Visual Studio\18\Community\VC\Auxiliary\Build\vcvars32.bat'
$lab=Join-Path $root 'artifacts/ue-exclusive/operations/accepted'
$tests=Join-Path $root 'tests'
& $py -B (Join-Path $PSScriptRoot 'accepted_operations.py') stage
if ($LASTEXITCODE){throw 'Source fixture staging failed'}
foreach($side in ('original','swapped')){
    Push-Location -LiteralPath (Join-Path $lab $side)
    try {
        $command='"{0}" >nul && cl /std:c++20 /W4 /WX /nologo /EHsc /MT /O2 /I..\..\ships /I"{1}" /sourceDependencies app.deps.json app.cpp /Fe:translated.exe /link /Brepro dxguid.lib user32.lib' -f $vc,$tests
        & $env:ComSpec /d /s /c $command
        if ($LASTEXITCODE){throw "Source fixture build failed for $side"}
    } finally {Pop-Location}
}
