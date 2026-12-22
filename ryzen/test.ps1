$ErrorActionPreference='Stop'
Set-Location "$PSScriptRoot/.."
$bin=(Resolve-Path build/llvm*/bin).Path
$cm=(Resolve-Path build/deps/cmake/data/bin).Path
$ninja=(Resolve-Path build/deps/bin).Path
$env:Path="$bin;$cm;$ninja;$env:Path"
cmake -G Ninja -S . -B build/ryzen/tests -DCMAKE_CXX_COMPILER=clang++ -DCMAKE_C_COMPILER=clang '-DCMAKE_CXX_FLAGS=-include exception -Wno-deprecated-builtins -Wno-dynamic-class-memaccess' -DCMAKE_BUILD_TYPE=Release
if($LASTEXITCODE){exit 1}
cmake --build build/ryzen/tests -j 1 --target testovi testovi_psi_seq_opt psi_seq_opt psi_seq_next psi_parallel brute_parallel
if($LASTEXITCODE){exit 1}
ctest --test-dir build/ryzen/tests --output-on-failure
exit $LASTEXITCODE
