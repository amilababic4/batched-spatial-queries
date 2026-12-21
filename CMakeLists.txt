cmake_minimum_required(VERSION 3.15)
project(P07 LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 20)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
if(NOT CMAKE_BUILD_TYPE)
  set(CMAKE_BUILD_TYPE Release)
endif()

# PSI biblioteka (git submodule u reference/psi) - bez njenih testova i primjera
set(PSI_BUILD_BENCHMARKS OFF CACHE BOOL "" FORCE)
set(PSI_BUILD_TESTS OFF CACHE BOOL "" FORCE)
set(PSI_BUILD_EXAMPLES OFF CACHE BOOL "" FORCE)
add_subdirectory(reference/psi)

find_package(Threads REQUIRED)
find_package(OpenMP REQUIRED)

option(P07_PROFILE_MARKERS "Oznaci glavne faze benchmarka funkcijama za profiler" OFF)

# Brute force programi (nas postojeci kod)
foreach(name brute_force brute_force_ViseUpita)
  add_executable(${name} src/${name}.cpp)
  target_compile_options(${name} PRIVATE -O3)
endforeach()

# Tri varijante KD-tree programa iz istog izvornog fajla
foreach(name psi_seq psi_parlay psi_omp)
  add_executable(${name} src/psi_benchmark.cpp)
  target_include_directories(${name} PRIVATE src)
  target_link_libraries(${name} PRIVATE PSI::PSI Threads::Threads)
  target_compile_options(${name} PRIVATE -O3)
  if(P07_PROFILE_MARKERS)
    target_compile_definitions(${name} PRIVATE P07_PROFILE_MARKERS)
  endif()
endforeach()

# psi_seq: sve u jednoj niti (i Parlay unutar biblioteke)
target_compile_definitions(psi_seq PRIVATE P07_SERIAL PARLAY_SEQUENTIAL)

# Sekvencijalna varijanta sa ponovnom upotrebom bafera za PSI rezultate.
add_executable(psi_seq_opt src/psi_benchmark.cpp)
target_include_directories(psi_seq_opt PRIVATE src)
target_link_libraries(psi_seq_opt PRIVATE PSI::PSI Threads::Threads)
target_compile_options(psi_seq_opt PRIVATE -O3)
target_compile_definitions(psi_seq_opt PRIVATE P07_SERIAL PARLAY_SEQUENTIAL P07_SEQ_BUFFER)
if(P07_PROFILE_MARKERS)
  target_compile_definitions(psi_seq_opt PRIVATE P07_PROFILE_MARKERS)
endif()

# Sekvencijalni benchmark za prvi prolaz i razlicite grupe nad istim stablom.
add_executable(psi_seq_next src/psi_seq_next.cpp)
target_include_directories(psi_seq_next PRIVATE src)
target_link_libraries(psi_seq_next PRIVATE PSI::PSI Threads::Threads)
target_compile_options(psi_seq_next PRIVATE -O3)
target_compile_definitions(psi_seq_next PRIVATE PARLAY_SEQUENTIAL)
if(P07_PROFILE_MARKERS)
  target_compile_definitions(psi_seq_next PRIVATE P07_PROFILE_MARKERS)
endif()

# Isti optimizovani PSI kod za sekvencijalnu i paralelne varijante grupe upita.
add_executable(psi_parallel src/psi_seq_next.cpp)
target_include_directories(psi_parallel PRIVATE src)
target_link_libraries(psi_parallel PRIVATE PSI::PSI Threads::Threads OpenMP::OpenMP_CXX)
if(MSVC)
  target_compile_options(psi_parallel PRIVATE /O2 /arch:AVX2)
  target_compile_definitions(psi_parallel PRIVATE NOMINMAX)
else()
  target_compile_options(psi_parallel PRIVATE -O3 -mavx2)
endif()
target_compile_definitions(psi_parallel PRIVATE PARLAY_SEQUENTIAL P07_PARALLEL_BATCH)
if(WIN32)
  add_executable(psi_cpu_load EXCLUDE_FROM_ALL src/psi_seq_next.cpp)
  target_include_directories(psi_cpu_load PRIVATE src)
  target_link_libraries(psi_cpu_load PRIVATE PSI::PSI Threads::Threads OpenMP::OpenMP_CXX)
  target_compile_options(psi_cpu_load PRIVATE -O3)
  target_compile_definitions(psi_cpu_load PRIVATE PARLAY_SEQUENTIAL P07_PARALLEL_BATCH P07_CPU_LOAD)
endif()
if(P07_PROFILE_MARKERS)
  target_compile_definitions(psi_parallel PRIVATE P07_PROFILE_MARKERS P07_PROFILE_PHASES)
endif()

# psi_omp: nasa OpenMP petlja; Parlay iskljucen da se dva rasporedjivaca ne mijesaju
target_compile_definitions(psi_omp PRIVATE P07_OPENMP PARLAY_SEQUENTIAL)
target_link_libraries(psi_omp PRIVATE OpenMP::OpenMP_CXX)

# Testovi ispravnosti (docs/plan-testiranja.md): ./build/testovi ili ctest --test-dir build
add_executable(testovi src/testovi.cpp)
target_include_directories(testovi PRIVATE src)
target_link_libraries(testovi PRIVATE PSI::PSI Threads::Threads OpenMP::OpenMP_CXX)
target_compile_options(testovi PRIVATE -O2)
enable_testing()
add_test(NAME testovi COMMAND testovi)

add_executable(testovi_psi_seq_opt src/testovi_psi_seq_opt.cpp)
target_include_directories(testovi_psi_seq_opt PRIVATE src)
target_link_libraries(testovi_psi_seq_opt PRIVATE PSI::PSI Threads::Threads)
target_compile_options(testovi_psi_seq_opt PRIVATE -O2)
target_compile_definitions(testovi_psi_seq_opt PRIVATE PARLAY_SEQUENTIAL)
add_test(NAME psi_seq_opt_helper COMMAND testovi_psi_seq_opt)
add_test(NAME psi_seq_opt_cli COMMAND ${CMAKE_COMMAND}
  -DPROGRAM=$<TARGET_FILE:psi_seq_opt> -DN=1000 -DM=30
  -P ${CMAKE_CURRENT_SOURCE_DIR}/src/test_psi_seq_cli.cmake)
add_test(NAME psi_seq_opt_prazno_cli COMMAND ${CMAKE_COMMAND}
  -DPROGRAM=$<TARGET_FILE:psi_seq_opt> -DN=0 -DM=0
  -P ${CMAKE_CURRENT_SOURCE_DIR}/src/test_psi_seq_cli.cmake)
add_test(NAME psi_seq_next_rubni COMMAND psi_seq_next --self-test)
add_test(NAME psi_seq_next_ponovna_upotreba COMMAND psi_seq_next --n 1500 --m 9 --groups 7)
add_test(NAME psi_seq_next_ponovna_gradnja COMMAND psi_seq_next --n 1500 --m 9 --groups 7 --tree-life rebuild)
add_test(NAME psi_seq_next_prazno COMMAND psi_seq_next --n 0 --m 0 --groups 7)

foreach(variant bulk-local grid-ids)
  foreach(m 0 2 9 32 73)
    add_test(NAME guided_${variant}_${m} COMMAND psi_parallel --variant ${variant}
      --mode omp-guided --threads 4 --chunk 16 --n 12000 --m ${m} --groups 3 --dist clustered --w 0.1)
    set_tests_properties(guided_${variant}_${m} PROPERTIES PASS_REGULAR_EXPRESSION "OK:")
  endforeach()
endforeach()
add_test(NAME guided_zero_chunk COMMAND psi_parallel --mode omp-guided --chunk 0)
set_tests_properties(guided_zero_chunk PROPERTIES WILL_FAIL TRUE)

foreach(mode seq omp-static omp-dynamic omp-guided threads)
  add_test(NAME psi_parallel_${mode} COMMAND psi_parallel --mode ${mode}
    --threads 4 --n 2273 --m 69 --groups 3 --dist clustered --w 0.12)
endforeach()
add_test(NAME psi_parallel_fused COMMAND psi_parallel --mode omp-dynamic
  --threads 4 --n 1500 --m 17 --groups 3 --tree-life rebuild --variant fused)
add_test(NAME psi_parallel_prazno COMMAND psi_parallel --mode threads
  --threads 4 --n 0 --m 0 --groups 3)

add_test(NAME psi_grid_grupisano COMMAND psi_parallel --variant grid-ids --grid-size 128
  --n 12000 --m 73 --groups 3 --w 0.1 --dist clustered --mode omp-dynamic --threads 4)
add_test(NAME psi_grid_prazno COMMAND psi_parallel --variant grid-ids --grid-size 256
  --n 0 --m 73 --groups 3 --w 0)

foreach(n 1 2 4 8 12 16)
  add_test(NAME buckets_${n} COMMAND psi_parallel --variant buckets --threads ${n}
    --n 12000 --m 131 --groups 3 --w 0.1 --dist clustered)
  set_tests_properties(buckets_${n} PROPERTIES PASS_REGULAR_EXPRESSION "OK:")
endforeach()

add_executable(brute_parallel src/brute_parallel.cpp)
target_include_directories(brute_parallel PRIVATE src)
target_link_libraries(brute_parallel PRIVATE OpenMP::OpenMP_CXX)
if(MSVC)
  target_compile_options(brute_parallel PRIVATE /O2 /arch:AVX2)
  target_compile_definitions(brute_parallel PRIVATE NOMINMAX)
else()
  target_compile_options(brute_parallel PRIVATE -O3 -mavx2)
endif()
add_test(NAME brute_edges COMMAND brute_parallel --self-test)
foreach(n 1 2 4 8 12 16)
  foreach(dist uniform clustered)
    add_test(NAME brute_${dist}_${n} COMMAND brute_parallel --threads ${n}
      --n 12003 --m 131 --groups 3 --w 0.1 --dist ${dist})
    set_tests_properties(brute_${dist}_${n} PROPERTIES PASS_REGULAR_EXPRESSION "OK:")
  endforeach()
endforeach()
