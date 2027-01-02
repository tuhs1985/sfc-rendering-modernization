@echo off
setlocal
rem Passive scene observation only. No automatic launch or elevation.
set "PY=%USERPROFILE%\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe"
if not exist "%PY%" (
    echo The project Windows Python runtime was not found.
    exit /b 1
)
pushd "%~dp0..\..\.." || exit /b 1
"%PY%" -B "tools\ue_wrapper\exclusive\observe_scene.py" %*
set "RESULT=%ERRORLEVEL%"
popd
exit /b %RESULT%
