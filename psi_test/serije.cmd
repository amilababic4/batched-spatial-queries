@echo off
cd /d "%~dp0"
call rolling.cmd || exit /b 1
rolling.exe > rolling.csv || exit /b 1
python serije.py
