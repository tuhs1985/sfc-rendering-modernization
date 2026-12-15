@echo off
setlocal
set "SFC_INSPECT_ROOT=%~dp0."
if not defined SFC_INSPECT_PYTHON set "SFC_INSPECT_PYTHON=%USERPROFILE%\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe"
if not exist "%SFC_INSPECT_PYTHON%" (
  echo Set SFC_INSPECT_PYTHON to the project Python executable.
  goto fail
)
set "viewer=%~dp0artifacts\inspector\desktop\bin\Inspector\release\SFCInspector.exe"
if not exist "%viewer%" (
  set "DOTNET_CLI_TELEMETRY_OPTOUT=1"
  set "DOTNET_GENERATE_ASPNET_CERTIFICATE=false"
  set "DOTNET_CLI_HOME=%~dp0artifacts\inspector\cli"
  dotnet build "%~dp0tools\model_inspector\Inspector.csproj" --artifacts-path "%~dp0artifacts\inspector\desktop" -c Release -p:RestoreSources="%~dp0tools\model_inspector" --nologo
  if errorlevel 1 goto fail
)
if /i "%~1"=="--pilot" (
  if not exist "%~dp0..\SFC-Damage-Art-Review\Pilot-02\pack.json" (
    echo Pilot-02 is missing from SFC-Damage-Art-Review.
    exit /b 1
  )
  if not exist "%~dp0..\SFC-Remix-Return-Test\Assets\Models\fca\FCA.MOD" (
    echo The copied FCA model is missing.
    exit /b 1
  )
  start "" "%viewer%" "%~dp0..\SFC-Remix-Return-Test\Assets\Models\fca\FCA.MOD" "%~dp0..\SFC-Damage-Art-Review\Pilot-02\pack.json"
  exit /b 0
)
if /i "%~1"=="--bench-live" (
  "%viewer%" --bench-live "%~2" "%~3"
  if errorlevel 1 exit /b 1
  exit /b 0
)
if /i "%~1"=="--check-live" (
  "%viewer%" --check-live "%~2" "%~3"
  if errorlevel 1 exit /b 1
  exit /b 0
)
if /i "%~1"=="--check-ue" (
  "%viewer%" --check-ue "%~2" "%~3"
  if errorlevel 1 exit /b 1
  exit /b 0
)
if /i "%~1"=="--check" (
  if "%~3"=="" (
    "%viewer%" --check "%~2"
  ) else (
    "%viewer%" --check "%~2" "%~3"
  )
  if errorlevel 1 exit /b 1
  exit /b 0
)
if "%~1"=="" (
  start "" "%viewer%"
) else (
  if "%~2"=="" (
    start "" "%viewer%" "%~f1"
  ) else (
    start "" "%viewer%" "%~f1" "%~f2"
  )
)
exit /b 0
:fail
if /i not "%~1"=="--check" pause
exit /b 1
