#pragma once
#include <bit>
#include <climits>
#include <memory>
#include <span>
#include <numeric>
#include <stdexcept>
#include <omp.h>
#ifdef _WIN32
#ifndef NOMINMAX
#define NOMINMAX
#endif
#include <windows.h>
#endif
#include "psi_aligned.h"
#include <atomic>
namespace p07 {

struct BlockRow {
    int *dst;
    size_t len = 0, cap = 0;
    void clear() { len = 0; }
    int *end() { return dst + len; }
    void insert(int *, const int *first, const int *last) {
        size_t n = last - first;
        if (len + n > cap)
            std::abort();
        int *p = dst + len;
        len += n;
        while (n && (uintptr_t(p) & 31)) {
            *p++ = *first++;
            --n;
        }
        for (; n >= 8; n -= 8, p += 8, first += 8)
            _mm256_stream_si256((__m256i *)p, _mm256_loadu_si256((const __m256i *)first));
        if (n)
            std::memcpy(p, first, n * sizeof(int));
    }
};

class Occupancy {
    static constexpr int S = 256, W = S + 1;
    std::vector<unsigned> grid;
    static int cell(double x) { return std::min(S - 1, int(x * S)); }

  public:
    explicit Occupancy(const std::vector<Point> &pts) : grid(W * W) {
        for (auto p : pts) {
            if (!(p.x >= 0 && p.x <= 1 && p.y >= 0 && p.y <= 1))
                throw std::invalid_argument("point");
            ++grid[(cell(p.y) + 1) * W + cell(p.x) + 1];
        }
        for (int y = 1; y <= S; ++y) {
            unsigned sum = 0;
            for (int x = 1; x <= S; ++x) {
                int i = y * W + x;
                sum += grid[i];
                grid[i] = sum + grid[i - W];
            }
        }
    }
    unsigned bound(const Rect &r) const {
        if (!ispravan(r) || r.xmin > 1 || r.ymin > 1 || r.xmax < 0 || r.ymax < 0)
            return 0;
        int a = cell(std::max(0., r.xmin)), b = cell(std::min(1., r.xmax)) + 1;
        int c = cell(std::max(0., r.ymin)) * W, d = (cell(std::min(1., r.ymax)) + 1) * W;
        return grid[d + b] - grid[c + b] - grid[d + a] + grid[c + a];
    }
};
struct Layout {
    int side = 16, chunk = 16, slices = 8;
};
struct alignas(64) WorkerTime {
    double work = 0, wait = 0;
    long long jobs = 0;
};
class BucketOutput {
    struct Job {
        unsigned id, limit;
        size_t offset;
    };
    struct alignas(64) Slice {
        std::vector<Job> jobs;
        std::vector<unsigned> cursor, keys;
        size_t need = 0, base = 0;
        int first = 0;
    };
    std::vector<Slice> parts;
    std::vector<std::span<const int>> rows;
    std::vector<Job> pending;
    std::unique_ptr<int[]> storage;
    int *base = nullptr;
    size_t capacity = 0;
    void allocate(size_t need) {
        if (need <= capacity)
            return;
        size_t next = need + need / 8;
        auto tmp = std::make_unique_for_overwrite<int[]>(next + 16);
        storage.swap(tmp);
        capacity = next;
        base = reinterpret_cast<int *>((uintptr_t(storage.get()) + 63) & ~uintptr_t(63));
    }

  public:
    std::span<const int> operator[](size_t i) const { return rows.at(i); }
    template <class Index>
    int process(const Index &idx, const Occupancy &grid, std::span<const Rect> q, int n, Layout cfg,
                const std::uintptr_t *masks, size_t nmasks, bool grouped = true,
                WorkerTime *stats = nullptr, double *prep = nullptr) {
        if (masks && !nmasks)
            throw std::invalid_argument("affinity");
        double start = prep ? omp_get_wtime() : 0;
        int side = cfg.side, slices = cfg.slices, chunk = cfg.chunk;
        if (n < 1 || n > 64 || side < 1 || side > 128 || slices < 1 || slices > 128 || chunk < 1 ||
            q.size() > INT_MAX)
            throw std::invalid_argument("layout");
        parts.resize(slices);
        rows.resize(q.size());
        pending.resize(q.size());
        int count = 0;
        for (int k = 0; k < slices; k++) {
            auto &s = parts[k];
            size_t len = q.size() * (k + 1) / slices - q.size() * k / slices;
            s.jobs.resize(len);
            s.keys.resize(len);
            s.cursor.resize(3 * side * side + 1);
        }
        std::exception_ptr failure;
        int actual = 1;
#pragma omp parallel num_threads(n)
        {
            if (omp_get_num_threads() != n && masks)
                std::abort();
#pragma omp master
            actual = omp_get_num_threads();
#ifdef _WIN32
            std::uintptr_t prev = 0;
            if (masks) {
                prev =
                    SetThreadAffinityMask(GetCurrentThread(), masks[omp_get_thread_num() % nmasks]);
                if (!prev)
                    std::abort();
            }
#endif
#pragma omp for schedule(static)
            for (int k = 0; k < slices; k++) {
                auto &s = parts[k];
                auto &c = s.cursor;
                std::fill(c.begin(), c.end(), 0);
                size_t first = q.size() * k / slices;
                s.need = 0;
                for (size_t j = 0; j < s.jobs.size(); ++j) {
                    unsigned i = unsigned(first + j);
                    auto r = q[i];
                    unsigned cap = grid.bound(r);
                    if (!cap) {
                        rows[i] = {};
                        s.keys[j] = 0;
                        continue;
                    }
                    if (!grouped) {
                        s.keys[j] = 1;
                        ++c[1];
                        s.jobs[j] = {i, cap, 0};
                        s.need += (size_t(cap) + 15) & ~size_t(15);
                        continue;
                    }
                    int x =
                        std::min(side - 1, int((clamp01(r.xmin) + clamp01(r.xmax)) * (side * .5)));
                    int y =
                        std::min(side - 1, int((clamp01(r.ymin) + clamp01(r.ymax)) * (side * .5)));
                    unsigned key = 1 +
                                   ((cap >= 4096  ? 0
                                     : cap >= 256 ? 1
                                                  : 2) *
                                        side +
                                    y) *
                                       side +
                                   x;
                    ++c[key];
                    s.keys[j] = key;
                    s.jobs[j] = {i, cap, 0};
                    s.need += (size_t(cap) + 15) & ~size_t(15);
                }
                std::partial_sum(c.begin(), c.end(), c.begin());
            }
#pragma omp single
            {
                size_t total = 0;
                for (auto &s : parts) {
                    s.first = count;
                    s.base = total;
                    count += s.cursor.back();
                    total += s.need;
                }
                try {
                    allocate(total);
                } catch (...) {
                    failure = std::current_exception();
                }
            }
            if (!failure) {
#pragma omp for schedule(static)
                for (int k = 0; k < slices; ++k) {
                    auto &s = parts[k];
                    for (size_t j = 0; j < s.jobs.size(); ++j) {
                        auto key = s.keys[j];
                        if (key)
                            pending[s.first + s.cursor[key - 1]++] = s.jobs[j];
                    }
                    size_t off = s.base;
                    for (int j = s.first; j < s.first + s.cursor.back(); ++j) {
                        pending[j].offset = off;
                        off += (size_t(pending[j].limit) + 15) & ~size_t(15);
                    }
                }
                double a = stats || prep ? omp_get_wtime() : 0;
                if (omp_get_thread_num() == 0)
                    if (prep)
                        *prep += a - start;
                long long done = 0;
#pragma omp for schedule(dynamic, chunk) nowait
                for (int j = 0; j < count; ++j) {
                    ++done;
                    auto x = pending[j];
                    BlockRow dst{base + x.offset, 0, x.limit};
                    idx.query(q[x.id], true, dst);
                    rows[x.id] = {dst.dst, dst.len};
                }
                _mm_sfence();
                if (stats) {
                    double b = omp_get_wtime();
#pragma omp barrier
                    double c = omp_get_wtime();
                    auto &w = stats[omp_get_thread_num()];
                    w.work += b - a;
                    w.wait += c - b;
                    w.jobs += done;
                }
            }
#ifdef _WIN32
            if (masks && !SetThreadAffinityMask(GetCurrentThread(), prev))
                std::abort();
#endif
        }
        if (failure)
            std::rethrow_exception(failure);
        return actual;
    }
};
}
