@echo off
setlocal
rem Native-only pause observation. No automatic elevation, installation or launch.
set "PY=%USERPROFILE%\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe"
if not exist "%PY%" (
    echo The project Windows Python runtime was not found.
    exit /b 1
)
pushd "%~dp0..\..\.." || exit /b 1
"%PY%" -B "tools\ue_wrapper\pairing\observe_pause.py" %*
set "RESULT=%ERRORLEVEL%"
popd
exit /b %RESULT%
