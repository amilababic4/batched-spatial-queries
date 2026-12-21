@echo off
cd /d "%~dp0"
call "C:\Program Files\Microsoft Visual Studio\2022\Community\VC\Auxiliary\Build\vcvars64.bat" >nul
set I=..\reference\psi\include
python compat.py || exit /b 1
python instrument.py || exit /b 1
cl /Icompat /nologo /std:c++20 /EHsc /O2 /arch:AVX2 /openmp /DNDEBUG /DNOMINMAX /I..\src /I%I% /I%I%\parlaylib\include /I%I%\libmorton\include tree64.cpp > tree64.log 2>&1 || exit /b 1
tree64.exe || exit /b 1
cl /Icompat /nologo /std:c++20 /EHsc /O2 /arch:AVX2 /openmp /DNDEBUG /DNOMINMAX /I..\src /I%I% /I%I%\parlaylib\include /I%I%\libmorton\include /I%I%\parlaylib\include\parlay /DPROFILE_TREE tree64.cpp /Fetree64profile.exe > tree.log 2>&1 || exit /b 1
tree64profile.exe || exit /b 1
