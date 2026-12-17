param([string]$OutputPath)
$ErrorActionPreference = 'Stop'
$repoRoot = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../..'))
if (!$OutputPath) { $OutputPath = Join-Path $repoRoot 'artifacts/ue-foundation/appearance-window/SFCUE-Configure.exe' }
$OutputPath = [IO.Path]::GetFullPath($OutputPath)
$compiler = Join-Path $env:WINDIR 'Microsoft.NET/Framework64/v4.0.30319/csc.exe'
if (!(Test-Path -LiteralPath $compiler)) { $compiler = Join-Path $env:WINDIR 'Microsoft.NET/Framework/v4.0.30319/csc.exe' }
if (!(Test-Path -LiteralPath $compiler)) { throw 'Windows .NET Framework 4 compiler is required.' }
New-Item -ItemType Directory -Force ([IO.Path]::GetDirectoryName($OutputPath)) | Out-Null
& $compiler /nologo /target:winexe /optimize+ /reference:System.Windows.Forms.dll /reference:System.Drawing.dll /reference:System.Web.Extensions.dll "/out:$OutputPath" (Join-Path $PSScriptRoot 'appearance_window.cs') (Join-Path $PSScriptRoot 'appearance_live.cs') (Join-Path $PSScriptRoot 'appearance_library.cs')
if ($LASTEXITCODE -ne 0) { throw "Appearance window compilation failed ($LASTEXITCODE)." }
Write-Output $OutputPath
