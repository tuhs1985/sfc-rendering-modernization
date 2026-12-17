@echo off
setlocal
set "SFC_UE_APPEARANCE_LIVE="
set "SFC_UE_APPEARANCE_PROFILE=%~dp0..\..\artifacts\ue-foundation\appearance\profiles\surface-rim-proof-20261211.json"
"%USERPROFILE%\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe" -B "%~dp0run_performance_session.py" --execute
if errorlevel 1 (
  echo Loading checkout ended with an error. Exit SFC normally before trying again.
  pause
  exit /b 1
)
endlocal
