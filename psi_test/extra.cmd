@echo off
cd /d "%~dp0"
call "C:\Program Files\Microsoft Visual Studio\2022\Community\VC\Auxiliary\Build\vcvars64.bat" >nul
set I=..\reference\psi\include
python compat.py || exit /b 1
python instrument.py || exit /b 1
cl /Icompat /nologo /std:c++20 /EHsc /O2 /arch:AVX2 /openmp /DNDEBUG /DNOMINMAX /I..\src /I%I% /I%I%\parlaylib\include /I%I%\libmorton\include /I%I%\parlaylib\include\parlay tree_profile.cpp > tree.log 2>&1 || exit /b 1
cl /Icompat /nologo /std:c++20 /EHsc /O2 /arch:AVX2 /openmp /DNDEBUG /DNOMINMAX /I..\src /I%I% /I%I%\parlaylib\include /I%I%\libmorton\include control.cpp > control.log 2>&1 || exit /b 1
tree_profile.exe || exit /b 1
control.exe || exit /b 1
