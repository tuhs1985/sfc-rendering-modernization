@echo off
setlocal
set "mode=--execute"
if /i "%~1"=="--preflight" set "mode="
set "SFC_UE_APPEARANCE_LIVE="
set "SFC_UE_APPEARANCE_PROFILE=%~dp0..\..\artifacts\ue-foundation\appearance\profiles\progressive-01-break-flicker-20261216.json"
"%USERPROFILE%\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe" -B "%~dp0run_layout_session.py" %mode%
if errorlevel 1 (
  if not defined mode exit /b 1
  echo Layout checkout ended with an error. Exit SFC normally before trying again.
  pause
  exit /b 1
)
endlocal
