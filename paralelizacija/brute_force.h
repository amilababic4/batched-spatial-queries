#pragma once
#include "common/podaci.h"
#include <bit>
#include <climits>
#include <immintrin.h>
#include <omp.h>
#include <span>
#include <stdexcept>
#ifdef _WIN32
#include <windows.h>
#endif

namespace p07 {
struct alignas(64) ScanTime {
    double work = 0, wait = 0;
    long long queries = 0;
};

class BruteForce {
    std::vector<double> x, y;
    std::vector<int> ids;

    void scan(const Rect &r, std::vector<int> &matches) const {
        matches.clear();
        if (!ispravan(r))
            return;
        const auto left = _mm256_set1_pd(r.xmin), right = _mm256_set1_pd(r.xmax);
        const auto bottom = _mm256_set1_pd(r.ymin), top = _mm256_set1_pd(r.ymax);
        size_t i = 0;
        for (; i + 4 <= ids.size(); i += 4) {
            auto px = _mm256_loadu_pd(x.data() + i);
            auto py = _mm256_loadu_pd(y.data() + i);
            auto horizontal = _mm256_and_pd(_mm256_cmp_pd(px, left, _CMP_GE_OQ),
                                            _mm256_cmp_pd(px, right, _CMP_LE_OQ));
            auto vertical = _mm256_and_pd(_mm256_cmp_pd(py, bottom, _CMP_GE_OQ),
                                          _mm256_cmp_pd(py, top, _CMP_LE_OQ));
            unsigned mask = _mm256_movemask_pd(_mm256_and_pd(horizontal, vertical));
            while (mask) {
                matches.push_back(ids[i + std::countr_zero(mask)]);
                mask &= mask - 1;
            }
        }
        for (; i < ids.size(); ++i)
            if (unutra(x[i], y[i], r))
                matches.push_back(ids[i]);
    }

  public:
    explicit BruteForce(std::span<const Point> points) {
        x.reserve(points.size());
        y.reserve(points.size());
        ids.reserve(points.size());
        for (auto point : points) {
            x.push_back(point.x);
            y.push_back(point.y);
            ids.push_back(point.id);
        }
    }

    void process(std::span<const Rect> queries, std::vector<std::vector<int>> &rows, int threads,
                 std::span<ScanTime> times, std::span<const std::uintptr_t> cores = {}) const {
        if (threads < 1 || times.size() < size_t(threads) || queries.size() > INT_MAX)
            throw std::invalid_argument("Invalid batch size or thread count");
#ifndef _WIN32
        if (!cores.empty())
            throw std::invalid_argument("Affinity requires Windows");
#endif
        rows.resize(queries.size());
        int count = int(queries.size());
        int failed = 0;
#pragma omp parallel num_threads(threads) reduction(| : failed)
        {
            int id = omp_get_thread_num();
            if (omp_get_num_threads() != threads)
                failed = 1;
#ifdef _WIN32
            DWORD_PTR previous = 0;
            if (!cores.empty()) {
                previous = SetThreadAffinityMask(GetCurrentThread(), cores[id % cores.size()]);
                if (!previous)
                    failed = 1;
            }
#endif
#pragma omp barrier
            double start = omp_get_wtime();
            int done = 0;
#pragma omp for schedule(static) nowait
            for (int i = 0; i < count; ++i) {
                try {
                    scan(queries[i], rows[i]);
                    ++done;
                } catch (...) {
                    failed = 1;
                }
            }
            double end = omp_get_wtime();
#pragma omp barrier
            times[id].wait += omp_get_wtime() - end;
            times[id].work += end - start;
            times[id].queries += done;
#ifdef _WIN32
            if (previous && !SetThreadAffinityMask(GetCurrentThread(), previous))
                failed = 1;
#endif
        }
        if (failed)
            throw std::runtime_error("Incomplete scan or unavailable thread configuration");
    }
};
}
