@echo off
setlocal
"C:\Users\rober\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe" -B "%~dp0development_mcp.py" --launch %*
if errorlevel 1 (
  echo Development editor could not start. Read the message above.
  pause
  exit /b 1
)
endlocal
