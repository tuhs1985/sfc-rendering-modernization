@echo off
setlocal
set "vswhere=%ProgramFiles(x86)%\Microsoft Visual Studio\Installer\vswhere.exe"
for /f "usebackq delims=" %%v in (`"%vswhere%" -latest -products * -requires Microsoft.VisualStudio.Component.VC.Tools.x86.x64 -property installationPath`) do set "vs=%%v"
if not defined vs exit /b 0
call "%vs%\VC\Auxiliary\Build\vcvars64.bat" >nul || exit /b 1
pushd "%~1" || exit /b 1
cl /nologo /std:c++17 /O2 /MT /EHsc /LD /W4 "%~dp0InspectorGpu.cpp" /link d3d9.lib d3d11.lib dxgi.lib
set "rc=%errorlevel%"
popd
exit /b %rc%
