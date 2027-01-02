# Repository-local synthetic test components only. Does not build or stage the game or Unreal.
param([ValidateSet('Graphics','Route')][string]$Target='Graphics')
$ErrorActionPreference='Stop'
$root=(Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '../../..')).Path
$py=Join-Path $HOME '.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe'
$vc=Join-Path $env:ProgramFiles 'Microsoft Visual Studio\18\Community\VC\Auxiliary\Build\vcvars64.bat'
Push-Location -LiteralPath $root
try {
    & $py -I -B -c "import sys;sys.path.insert(0,'tools/ue_wrapper');from experiment_storage import preflight;preflight(24*1024**2)"
    if ($LASTEXITCODE) {throw 'Insufficient trial space'}
    $bin=Join-Path $root 'artifacts/ue-gameplay-mcp/bin'
    [void](New-Item -Path $bin -Force -ItemType Directory)
    Set-Location -LiteralPath $bin
    if($Target -eq 'Graphics'){
        $name='gpu'
        $output='gpu.dll'
        $options='/LD'
        $libs='d3d11.lib dxgi.lib'
        $headers=@("$root\tests\paired_marker.h")
    }else{
        $name='route'
        $output='route.exe'
        $options='/I"{0}\src\rendering\ue"' -f $root
        $libs='user32.lib'
        $headers=@("$root\tools\ue_wrapper\pairing\paired_input.h","$root\tools\ue_wrapper\pairing\paired_frame.h","$root\src\rendering\ue\ue_output_contract.h")
    }
    $source=Join-Path $root "tests\gameplay_mcp_$name.cpp"
    $compile='"{0}" >nul && cl /nologo /std:c++20 /EHsc /O2 /MT /W4 /WX {1} /sourceDependencies {2}.deps.json "{3}" /Fo:{2}.obj /Fe:{4} /link /Brepro {5}' -f $vc,$options,$name,$source,$output,$libs
    & $env:ComSpec /d /s /c $compile
    if ($LASTEXITCODE){throw 'Synthetic component did not build'}
    $files=@($source)+$headers+@("$bin\$output")
    $hashes=foreach($file in $files){(Get-FileHash -Algorithm SHA256 -LiteralPath $file).Hash.ToLowerInvariant()}
    ConvertTo-Json -InputObject $hashes | Set-Content -LiteralPath "$bin\$name.json" -Encoding ascii
} finally {Pop-Location}
