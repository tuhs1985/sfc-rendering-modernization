@echo off
setlocal
for %%I in ("%~dp0..\..") do set "SFC_APPEARANCE_ROOT=%%~fI"
set "SFC_APPEARANCE_EXE=%SFC_APPEARANCE_ROOT%\artifacts\ue-foundation\appearance-window\SFCUE-Configure.exe"
if not exist "%SFC_APPEARANCE_EXE%" (
  echo The compiled launcher is missing. Run tools\ue_wrapper\publish_appearance_window.ps1 once from the project folder.
  pause
  exit /b 1
)
start "SFC UE Appearance" "%SFC_APPEARANCE_EXE%" --root "%SFC_APPEARANCE_ROOT%"
endlocal
