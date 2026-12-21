@echo off
setlocal
if /i not "%1"=="V7" if /i not "%1"=="V8" if /i not "%1"=="V9" exit /b 2
cd /d "%~dp0"
call "C:\Program Files\Microsoft Visual Studio\2022\Community\VC\Auxiliary\Build\vcvars64.bat" >nul
set I=..\..\..\reference\psi\include
python compat.py || exit /b 1
cl /Icompat /nologo /std:c++20 /EHsc /O2 /arch:AVX2 /openmp /DNDEBUG /DNOMINMAX /I%I% /I%I%\parlaylib\include /I%I%\libmorton\include %1.cpp
if errorlevel 1 exit /b 1
