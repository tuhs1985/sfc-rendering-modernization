@echo off
setlocal
set "SFC_RELEASE_ROOT="
set "SFC_PYTHON=%USERPROFILE%\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe"
if not exist "%SFC_PYTHON%" (
  echo Development Python is missing.
  exit /b 1
)
if "%~1"=="" goto menu
"%SFC_PYTHON%" -B "%~dp0prepare_curved_layouts.py" "%~1"
exit /b %errorlevel%

:menu
echo SFC UE - Optional curved damage
echo FCA and FBCH with the saved packing proof profile. Changes apply on the next launch.
"%SFC_PYTHON%" -B "%~dp0prepare_curved_layouts.py" status
echo.
choice /c PDX /m "P - Prepare and enable, D - Disable, X - Exit"
if errorlevel 3 exit /b 0
if errorlevel 2 goto disable
if not errorlevel 1 exit /b 1
"%SFC_PYTHON%" -B "%~dp0prepare_curved_layouts.py" prepare
goto finish
:disable
"%SFC_PYTHON%" -B "%~dp0prepare_curved_layouts.py" disable
:finish
set "result=%errorlevel%"
pause
exit /b %result%
