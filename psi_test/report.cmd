@echo off
cd /d "%~dp0"
powershell.exe -NoProfile -File "%~dp0grafovi.ps1" || exit /b 1
python izvjestaj.py
