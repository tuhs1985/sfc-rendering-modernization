@echo off
setlocal
for %%I in ("%~dp0..\..") do set "SFC_APPEARANCE_ROOT=%%~fI"
set "SFC_APPEARANCE_EXE=%SFC_APPEARANCE_ROOT%\artifacts\ue-foundation\appearance-window\SFCUE-Configure.exe"
rem Rebuild from the current source; no stale executable can bypass a frontend fix.
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0build_appearance_window.ps1"
if errorlevel 1 (
  echo Could not build the appearance window. See the error above.
  pause
  exit /b 1
)
start "SFC UE Appearance" "%SFC_APPEARANCE_EXE%" --root "%SFC_APPEARANCE_ROOT%"
endlocal
