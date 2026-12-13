@echo off
setlocal
cd /d "%~dp0.."
set "shell=%USERPROFILE%\.cache\codex-runtimes\codex-primary-runtime\dependencies\native\powershell\pwsh.exe"
if not exist "%shell%" set "shell=pwsh.exe"
"%shell%" -NoProfile -File tools\p07_demo.ps1 %*
exit /b %errorlevel%
