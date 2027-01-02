# Offline only. Build in the existing evidence tree. Never stage a game DLL.
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '../../..')).Path
$lab = Join-Path $root 'artifacts/ue-exclusive/operations/source/boundary'
$py = Join-Path $HOME '.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe'
$finder = Join-Path ([Environment]::GetFolderPath('ProgramFilesX86')) 'Microsoft Visual Studio/Installer/vswhere.exe'
$install = & $finder -latest -products '*' -requires Microsoft.VisualStudio.Component.VC.Tools.x86.x64 -property installationPath
if (!$install) { throw 'An x86 Visual C++ installation is required' }
$vc = Join-Path $install 'VC/Auxiliary/Build/vcvars32.bat'
& $py -B -c "from pathlib import Path; import sys; p=Path(sys.argv[1]); sys.exit(int(p.resolve()!=p or any(f.resolve()!=f or (f.exists() and f.stat().st_nlink!=1) for f in (p/'boundary.exe',p/'exclusive_boundary.obj'))))" $lab
if ($LASTEXITCODE) { throw 'Check local build directory and outputs' }
New-Item -ItemType Directory -Force -Path $lab | Out-Null
Push-Location -LiteralPath $lab
try {
    $cmd = 'call "{0}" >nul && cl /nologo /std:c++17 /EHsc /O2 /W4 /WX /I"{1}" "{2}\tests\exclusive_boundary.cpp" /Fe:boundary.exe /link /Brepro' -f $vc,$PSScriptRoot,$root
    & cmd.exe /d /c $cmd
    if ($LASTEXITCODE) { throw 'Boundary build failed' }
    & $py -B (Join-Path $PSScriptRoot 'review_boundary.py')
    if ($LASTEXITCODE) { throw 'Offline boundary replay failed' }
} finally { Pop-Location }
