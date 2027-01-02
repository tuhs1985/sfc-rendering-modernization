# Run the existing x86 mission timer against two completed native timing captures.
[CmdletBinding()]
param([Parameter(Mandatory=$true)][string]$B,
      [Parameter(Mandatory=$true)][string]$C,
      [string]$Python=(Join-Path $HOME '.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe'))
$ErrorActionPreference='Stop'
$captures=@((Resolve-Path -LiteralPath $B).Path,(Resolve-Path -LiteralPath $C).Path)
foreach ($index in 0,1) {
    $doc=Get-Content -LiteralPath (Join-Path $captures[$index] 'result.json') -Raw | ConvertFrom-Json
    if ($doc.presenter_trial -cne @('B','C')[$index]) {throw 'Expected the native B and UE C captures in that order'}
}
Push-Location (Resolve-Path -LiteralPath "$PSScriptRoot/../../..").Path
try {
    & $Python -B -c "from pathlib import Path;import sys;sys.path.insert(0,'tools/remix_runtime');from evidence_budget import require_artifact_space;require_artifact_space(Path('artifacts'),4*1024*1024)"
    if ($LASTEXITCODE) {throw 'No space for the mission timer fixture'}
    [void][IO.Directory]::CreateDirectory((Join-Path (Get-Location).Path 'artifacts/engine-pairing/bin'))
    $vc='C:\Program Files\Microsoft Visual Studio\18\Community\VC\Auxiliary\Build\vcvars32.bat'
    $src=(Resolve-Path 'tests/paired_missions.cpp').Path
    $out=Join-Path (Resolve-Path 'artifacts/engine-pairing/bin').Path 'paired-missions-32'
    $cmd='"{0}" >nul && cl /nologo /std:c++20 /EHsc /O2 /MT /W4 /WX "{1}" /Fe:"{2}.exe" /Fo:"{2}.obj" /link /Brepro advapi32.lib ole32.lib user32.lib' -f $vc,$src,$out
    & $env:ComSpec /d /s /c $cmd | Out-Host
    if($LASTEXITCODE){throw 'Mission replay build failed'}

    & $Python -B "$PSScriptRoot/replay_missions.py" @captures
    if ($LASTEXITCODE) {throw 'Mission timer replay failed'}
} finally {
    Pop-Location
}
