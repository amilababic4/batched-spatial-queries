@echo off
cd /d "%~dp0"
call "C:\Program Files\Microsoft Visual Studio\2022\Community\VC\Auxiliary\Build\vcvars64.bat" >nul
set I=..\reference\psi\include
python compat.py || exit /b 1
cl /Icompat /nologo /std:c++20 /EHsc /O2 /arch:AVX2 /openmp /DNDEBUG /DNOMINMAX /I..\src /I%I% /I%I%\parlaylib\include /I%I%\libmorton\include /DP07_PARALLEL_BATCH /DPARLAY_SEQUENTIAL ..\src\psi_seq_next.cpp /Fepsi_parallel.exe > build.log 2>&1
if errorlevel 1 exit /b 1
