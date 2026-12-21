@echo off
cd /d "%~dp0"
call "C:\Program Files\Microsoft Visual Studio\2022\Community\VC\Auxiliary\Build\vcvars64.bat" >nul
cl /nologo /std:c++20 /EHsc /O2 /arch:AVX2 /openmp /DNDEBUG /DNOMINMAX /I..\src ..\src\brute_parallel.cpp /Februte_parallel.exe
if errorlevel 1 exit /b 1
brute_parallel.exe --self-test
