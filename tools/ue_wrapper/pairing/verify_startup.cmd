@echo off
setlocal
title SFC Modernization - UE startup checks
set "PY=%USERPROFILE%\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe"
if not exist "%PY%" exit /b 1
pushd "%~dp0..\..\.." || exit /b 1
echo UE startup verification. SFC will stay closed.
echo Please leave these test windows in front until they close.
"%PY%" -B "tools\ue_wrapper\pairing\presenter_test.py" verify
set "RESULT=%ERRORLEVEL%"
if not "%RESULT%"=="0" echo Verification paused. Completed tests are saved. Reopen from your own desktop to resume.
popd
exit /b %RESULT%
