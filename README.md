# Batched Spatial Queries

**P07 · Parallel Computing Systems** · C++20 · OpenMP · AVX2

[Open the interactive dashboard](https://raw.githack.com/amilababic4/batched-spatial-queries/cde8f8f776dfde036511e34efef09d0bc5726fdb/index.html) · [Read the final report (PDF)](docs/odbrana/P07-zavrsni-izvjestaj.pdf)

Given a set of two-dimensional points and thousands of rectangular queries, how quickly can we find every point inside each rectangle? This project compares two ways to answer that question on a multicore CPU. One uses a KD-tree to skip regions that cannot contain a match. The other scans every point using vector instructions.

The central experiment explores how the choice of algorithm affects parallel performance. We follow ten implementations, from a sequential baseline to parallel searches on an **Intel Core i5-1145G7** and an **AMD Ryzen 5 2500U**.

## What a query returns

Imagine a map with a unique ID for every location. Each rectangle represents a region of interest. A query returns the IDs of all locations inside that region, including points on its boundary. Rectangles can overlap, so the same ID can appear in several result lists.

For example, consider three points, A at (1, 2), B at (3, 4) and C at (6, 1).

| Query | Horizontal range | Vertical range | Matching IDs |
|:---|:---:|:---:|:---|
| West | 0 to 3 | 1 to 4 | A, B |
| East | 3 to 7 | 0 to 4 | B, C |
| North | 0 to 7 | 5 to 8 | None |

Point B lies on the shared boundary and appears in both results. The third query returns an empty list. The benchmark checks the actual IDs against a reference implementation, so two equally sized lists with different points would fail validation.

## Two approaches to parallel search

### KD-tree

The tree divides the point set into smaller spatial regions. If a rectangle misses a region, the search skips that part of the tree. If it contains an entire region, the search can copy matching IDs together. Only partially covered regions require more detailed checks.

The amount of work varies from one rectangle to another. A query over a sparse area may finish quickly, while another may return thousands of points. The final implementation uses an 8 × 8 grid to estimate the number of matches and groups queries into three buckets. OpenMP assigns blocks of 64 queries to workers as they become available.

Grouping has a cost. The project compares the same search with and without buckets to see whether the time saved during traversal justifies the preparation step.

### Brute force

For each rectangle, the program scans the full point set. It stores horizontal and vertical coordinates in separate arrays so AVX2 instructions can compare several points at once. OpenMP divides the queries among workers using a static schedule.

Every query examines the same number of points, but the number of matching IDs written to memory can vary. This makes brute force a useful baseline for studying how memory access, output size and thread scheduling affect performance.

## Implementation history

| Version | Main change | Question explored |
|:---:|:---|:---|
| V0 | Sequential search | How much work does one thread perform? |
| V1 | Static OpenMP scheduling | What happens when each worker receives a fixed share of queries? |
| V2 | Dynamic OpenMP scheduling | Can workers finish sooner by taking more work as they become available? |
| V3 | Bulk ID output | Can a fully covered region be copied in one operation? |
| V4 | SIMD comparisons | How much search work can be done in parallel within a CPU core? |
| V5 | Local data layout | Does keeping frequently accessed data together improve traversal? |
| V6 | Uniform grid | How does a regular spatial partition compare with a tree? |
| V7 | Direct KD-tree search | How does the parallel tree search perform without query grouping? |
| V8 | Bucketed KD-tree search | Does grouping queries by estimated result size pay off? |
| V9 | Parallel brute force | How does a vectorized full scan compare with indexed search? |

V7 and V8 isolate the effect of grouping queries. V9 uses a different algorithm and provides an independent comparison. The dashboard opens the relevant C++ source when you select a version label.

## Experiments and results

The main scaling experiment processes **14,000 rectangular queries over 200,000 clustered points**. Both laptops have four physical cores and eight logical processors. The tests cover 1, 2, 4, 8, 12 and 16 software threads, with and without thread affinity.

| Experiment | What to look for in the dashboard |
|:---|:---|
| Thread scaling | Where additional threads stop reducing elapsed time |
| Thread affinity | How binding workers to logical processors affects each algorithm |
| Work and waiting | Which workers finish early and how long they wait at the barrier |
| Query bucketing | Time spent preparing buckets compared with time saved during search |
| Index construction | The cost of building the tree before processing queries |
| Intel and AMD comparison | How the two systems handle the same type of workload |

On the Ryzen system, the lowest median time without affinity occurred at **8 threads for the KD-tree** and **16 threads for brute force**. For brute force, the difference was small. The median batch time was 945.81 ms with 8 threads and 938.05 ms with 16. The timing ranges overlap, so this result gives little reason to expect 16 threads to win consistently on another run.

The dashboard and final report are in Bosnian. Use the processor selector to switch between individual systems and the side-by-side comparison. To explore the spatial example, open *Prostorni upit* and drag a rectangle over the points.

## Build and run

To view the recorded results offline, open `docs/odbrana/index.html` in a browser with the rest of the directory intact. Building the C++ programs is only necessary to run new experiments.

### Prerequisites

Use a processor with AVX2 support and a C++20 compiler with OpenMP. From the repository root, initialize the reference library and its dependencies.

```sh
git submodule update --init --recursive
```

### Windows

The build scripts expect Visual Studio 2022 Community in its default installation directory, the C++ development tools and Python 3. Run these commands in PowerShell.

```powershell
.\paralelizacija\build.cmd
.\paralelizacija\build_brute.cmd
```

Run both searches with the same point count, query count, distribution, seed and thread count. The `--thread-stats` option prints work and waiting times for each worker.

```powershell
.\paralelizacija\psi_parallel.exe --n 12000 --m 131 --groups 3 --dist clustered --seed 42 --w 0.1 --threads 4 --thread-stats
.\paralelizacija\brute_parallel.exe --n 12000 --m 131 --groups 3 --dist clustered --seed 42 --w 0.1 --threads 4 --thread-stats
```

### Linux or WSL

Use CMake 3.15 or later to build the two parallel executables and run their focused tests.

```sh
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release
cmake --build build --target psi_parallel brute_parallel -j 4
(cd build && ctest -R '^(buckets_|brute_)' --output-on-failure)
```

Run a small batch before moving to larger inputs.

```sh
./build/psi_parallel --variant buckets --n 12000 --m 131 --groups 3 --dist clustered --seed 42 --w 0.1 --threads 4
./build/brute_parallel --n 12000 --m 131 --groups 3 --dist clustered --seed 42 --w 0.1 --threads 4
```

## Repository map

| Directory | Contents |
|:---|:---|
| `src/` | Command-line programs, sequential baselines and correctness tests |
| `paralelizacija/` | Parallel search kernels, benchmark drivers and Windows build scripts |
| `reference/` | External spatial indexing library and dependencies |
| `1.KD-tree_mjerenja/` | Initial KD-tree measurements |
| `2.Testovi_i_velicine/` | Test workloads and input sizes |
| `3.Profiliranje_i_optimizacija/` | Profiling records, optimization notes and archived versions |
| `ryzen/msvc/` | Ryzen measurement files used by the published dashboard |
| `docs/odbrana/` | Offline dashboard, charts and final reports |
| `tools/` | Utilities for preparing and checking the dashboard |

The dashboard displays saved measurements. Running a local benchmark leaves the published charts unchanged. Keep a copy of any local CSV files you want to preserve before repeating a benchmark in the same directory.

## Key Terms and Abbreviations

| Term | Meaning |
|:---|:---|
| Batched Spatial Queries | Processing multiple spatial queries together against the same dataset. |
| Range Query | A search for all points inside a specified region. |
| Bounding Rectangle | A rectangle defined by the minimum and maximum coordinates along each axis. |
| Brute-force | A search that checks every point for each query. |
| Spatial Index | A data structure that organizes points by location to speed up searches. |
| Uniform Grid | A spatial index that divides a region into equally sized cells. |
| BVH | Bounding Volume Hierarchy, a tree of nested regions that enclose groups of objects. |
| MiSTIC | Multi-Space Tree with Incremental Construction. |
| Selectivity | The fraction of points that satisfy a query. |
| SoA / AoS | Structure of Arrays stores each field separately. Array of Structures stores the fields of each point together. |
| OpenMP | A programming interface for parallel work across threads that share memory. |
| SIMD | Single Instruction, Multiple Data. One instruction operates on several values at once. |
| AVX2 | Advanced Vector Extensions 2, an x86 instruction set that supports 256-bit vector operations. |
| FMA | Fused Multiply-Add, a multiplication and addition performed with a single rounding step. |
| Data Race | Concurrent access to the same memory location without adequate synchronization, where at least one access is a write. |
| Static Scheduling | Loop iterations are assigned to threads in advance. |
| Dynamic Scheduling | Threads receive new blocks of iterations as they finish earlier blocks. |
| QPS | Queries Per Second, the number of queries processed in one second. |
| Speedup | How many times faster the parallel run is than the single-thread baseline. |
| Parallel Efficiency | The fraction of ideal linear speedup achieved with a given number of threads. |
