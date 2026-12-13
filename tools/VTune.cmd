@echo off
setlocal
cd /d "%~dp0.."
set "py=%USERPROFILE%\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe"
if not exist "%py%" set "py=python.exe"
"%py%" tools\p07_vtune_demo.py %*
set "rc=%errorlevel%"
if "%~1"=="" pause
exit /b %rc%
