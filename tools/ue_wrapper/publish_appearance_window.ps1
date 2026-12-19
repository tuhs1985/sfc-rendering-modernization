# Developer build. Validate in isolation before replacing the current executable.
param([string]$OutputDirectory)
$ErrorActionPreference='Stop'
$root=[IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../..'))
if (!$OutputDirectory) { $OutputDirectory=Join-Path $root 'artifacts/ue-foundation/appearance-window' }
$dir=[IO.Directory]::CreateDirectory($OutputDirectory).FullName
$exe=Join-Path $dir 'SFCUE-Configure.exe'
$id=[Guid]::NewGuid().ToString('N').Substring(0,12)
$stage=Join-Path $dir "candidate-$id"
$fixture=Join-Path $root "artifacts/ui-$id"
$metadata=Join-Path $fixture 'src/rendering/ue'
New-Item -ItemType Directory -Path $metadata -Force | Out-Null
Copy-Item -LiteralPath (Join-Path $root 'src/rendering/ue/appearance-controls.json') -Destination $metadata
$candidate=Join-Path $stage 'SFCUE-Configure.exe'
& (Join-Path $PSScriptRoot 'build_appearance_window.ps1') -OutputPath $candidate | Out-Null
$check=Start-Process -FilePath $candidate -ArgumentList ('--self-test --root "' + $fixture + '"') -WindowStyle Hidden -Wait -PassThru
$result=Join-Path $fixture 'artifacts/ue-foundation/appearance-window/self-test/result.txt'
if ($check.ExitCode -ne 0 -or !(Test-Path -LiteralPath $result) -or (Get-Content -LiteralPath $result -Raw) -notmatch '^PASS ') {
    throw "Launcher checks failed. See $stage\self-test-failure.txt. Previous launcher unchanged."
}
$hash=(Get-FileHash -LiteralPath $candidate).Hash
if (Test-Path -LiteralPath $exe) {
    if ((Get-FileHash -LiteralPath $exe).Hash -ne $hash) {
        try { [IO.File]::Replace($candidate,$exe,(Join-Path $dir 'SFCUE-Configure.previous.exe')) }
        catch { throw "Cannot update $exe. Close the appearance window and retry. $($_.Exception.Message)" }
    }
} else { [IO.File]::Move($candidate,$exe) }
if ((Get-FileHash -LiteralPath $exe).Hash -ne $hash) { throw 'Launcher verification failed.' }
$report=Get-Content -LiteralPath $result -Raw
[ordered]@{sha256=$hash;controls=(Get-FileHash -LiteralPath (Join-Path $metadata 'appearance-controls.json')).Hash;checks=$report.Trim()} |
    ConvertTo-Json | Set-Content -LiteralPath (Join-Path $dir 'launcher-build.json') -Encoding utf8
Write-Output "$exe $report"
# Only remove this invocation's two private, generated staging directories.
foreach ($item in @($stage,$fixture)) {
    $resolved=(Resolve-Path -LiteralPath $item).Path
    if ($resolved -ne $item -or !(Split-Path -Leaf $resolved).EndsWith($id) -or (Get-Item -LiteralPath $resolved).Attributes.HasFlag([IO.FileAttributes]::ReparsePoint)) {
        throw "Unexpected staging directory $resolved"
    }
    Remove-Item -LiteralPath $resolved -Recurse -Force
}
