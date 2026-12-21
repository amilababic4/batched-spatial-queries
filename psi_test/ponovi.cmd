@echo off
cd /d "%~dp0"
call stream.cmd || exit /b 1
stream.exe > stream.csv || exit /b 1
python summarize.py
