param([string]$Engine,[switch]$SkipBuild)
# Development-only CPU/task/file-boundary tests. Never launches SFC or uses a GPU.
$ErrorActionPreference='Stop'
$Engine=& "$PSScriptRoot/resolve_engine.ps1" -Engine $Engine
$root=(Resolve-Path (Join-Path $PSScriptRoot '../..')).Path
$project=Join-Path $root 'src/ue_wrapper/SFCUEWrapper.uproject'
$out=Join-Path $root 'artifacts/ue-foundation/preparation-tests'
$python='C:\Users\rober\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe'
New-Item -ItemType Directory -Force -Path $out | Out-Null
Push-Location $root
try {
    & $python -B -m unittest discover -s tests -p test_ue_background_preparation.py
    if($LASTEXITCODE -ne 0){throw 'Background preparation Python checks failed'}
    if(!$SkipBuild){
        & (Join-Path $Engine 'Engine/Build/BatchFiles/Build.bat') SFCUEWrapperEditor Win64 Development "-Project=$project" -WaitMutex -MaxParallelActions=1 -NoUBA *> (Join-Path $out 'build.log')
        if($LASTEXITCODE -ne 0){throw "UE preparation test build failed; see $out/build.log"}
    }
    $started=[DateTime]::UtcNow
    & (Join-Path $Engine 'Engine/Binaries/Win64/UnrealEditor-Cmd.exe') $project '-ExecCmds=Automation RunTests SFC.Preparation' '-TestExit=Automation Test Queue Empty' "-ReportExportPath=$out/report" "-abslog=$out/engine.log" -unattended -NullRHI -nosplash -nop4 -stdout -FullStdOutLogOutput *> (Join-Path $out 'console.log')
    if($LASTEXITCODE -ne 0){throw "UE preparation automation failed; see $out/console.log"}
    $reportFile=Get-Item (Join-Path $out 'report/index.json')
    if($reportFile.LastWriteTimeUtc -lt $started){throw 'UE preparation report is stale'}
    $report=Get-Content -LiteralPath $reportFile.FullName -Raw | ConvertFrom-Json
    if($report.succeeded -ne 8 -or $report.failed -ne 0 -or $report.notRun -ne 0){throw 'UE preparation tests did not all pass'}
    Write-Output 'Preparation PASS: Python checks and 8 actual UE task/file cases. No SFC or GPU run.'
} finally {Pop-Location}
