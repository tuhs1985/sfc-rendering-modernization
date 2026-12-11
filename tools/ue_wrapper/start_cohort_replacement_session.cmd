@echo off
setlocal
if /i "%~1"=="--appearance-profile" set "SFC_UE_APPEARANCE_PROFILE=%~f2"
if /i "%~3"=="--appearance-live-channel" set "SFC_UE_APPEARANCE_LIVE=%~4"
set "SFC_PYTHON=C:\Users\rober\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe"
if not exist "%SFC_PYTHON%" (
  echo Development Python is missing. See the project development setup.
  exit /b 1
)
if /i "%~5"=="--calibration" (
  "%SFC_PYTHON%" -B "%~dp0run_calibration_session.py" --execute
) else (
  "%SFC_PYTHON%" -B "%~dp0run_cohort_replacement_session.py" --execute
)
if errorlevel 1 (
  echo Checkout ended with an error. Exit SFC normally before trying again.
  pause
  exit /b 1
)
endlocal
