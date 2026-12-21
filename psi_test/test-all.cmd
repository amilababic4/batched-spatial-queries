@echo off
cd /d "%~dp0"
call tune.cmd || exit /b 1
tune.exe || exit /b 1
python results.py || exit /b 1
call pin.cmd || exit /b 1
pin.exe || exit /b 1
python pinresults.py
