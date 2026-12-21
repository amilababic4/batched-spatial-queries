@echo off
cd /d "%~dp0"
call build.cmd || exit /b 1
main.exe 330 > progress.txt || exit /b 1
call extra.cmd || exit /b 1
call pool.cmd || exit /b 1
pool.exe || exit /b 1
call report.cmd
