#pragma once
#include "rolling.h"
#include "psi_aligned.h"
#include <atomic>
namespace p07 {
struct Layout {
    int side = 16, chunk = 16, slices = 8;
};
struct alignas(64) WorkerTime {
    double work = 0, wait = 0;
    long long jobs = 0;
};
class MeasuredOutput {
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
    void process(const Index &idx, const Occupancy &grid, const std::vector<Rect> &q, int n,
                 Layout cfg, const DWORD_PTR *masks, size_t nmasks, bool grouped, WorkerTime *stats,
                 double &prep) {
        double start = omp_get_wtime();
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
#pragma omp parallel num_threads(n)
        {
            if (omp_get_num_threads() != n)
                std::abort();
            DWORD_PTR prev = 0;
            if (masks) {
                prev =
                    SetThreadAffinityMask(GetCurrentThread(), masks[omp_get_thread_num() % nmasks]);
                if (!prev)
                    std::abort();
            }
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
                double a = omp_get_wtime();
                if (omp_get_thread_num() == 0)
                    prep += a - start;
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
                double b = omp_get_wtime();
#pragma omp barrier
                double c = omp_get_wtime();
                auto &w = stats[omp_get_thread_num()];
                w.work += b - a;
                w.wait += c - b;
                w.jobs += done;
            }
            if (masks && !SetThreadAffinityMask(GetCurrentThread(), prev))
                std::abort();
        }
        if (failure)
            std::rethrow_exception(failure);
    }
};
}
