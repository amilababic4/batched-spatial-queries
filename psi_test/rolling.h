#pragma once
#include "stream.h"
#include <numeric>
#include <stdexcept>
namespace p07 {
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
class RollingOutput {
    struct alignas(16) Job {
        unsigned id, cap;
        size_t offset;
    };
    std::vector<Job> jobs;
    std::vector<unsigned> keys;
    std::vector<std::span<const int>> rows;
    std::unique_ptr<int[]> storage;
    size_t capacity = 0;
    int *base = nullptr;

  public:
    void plan(const Occupancy &grid, const std::vector<Rect> &q) {
        std::array<int, 3 * 32 * 32 + 1> cursor{};
        jobs.resize(q.size());
        keys.resize(q.size());
        rows.resize(q.size());
        size_t count = 0;
        for (size_t i = 0; i < q.size(); ++i) {
            auto &r = q[i];
            unsigned cap = grid.bound(r);
            if (!cap) {
                rows[i] = {};
                keys[i] = 0;
                continue;
            }
            unsigned x = unsigned(16 * (clamp01(r.xmin) + clamp01(r.xmax)));
            unsigned y = unsigned(16 * (clamp01(r.ymin) + clamp01(r.ymax)));
            unsigned key = (cap >= 4096  ? 0
                            : cap >= 256 ? 1024
                                         : 2048) +
                           32 * std::min(31u, y) + std::min(31u, x);
            keys[i] = key + 1;
            ++cursor[key + 1];
            jobs[count++] = {unsigned(i), cap, 0};
        }
        std::partial_sum(cursor.begin(), cursor.end(), cursor.begin());
        std::vector<Job> tmp(count);
        for (size_t j = 0; j < count; ++j)
            tmp[cursor[keys[jobs[j].id] - 1]++] = jobs[j];
        jobs.swap(tmp);
        size_t need = 0;
        for (auto &job : jobs) {
            job.offset = need;
            need += (size_t(job.cap) + 15) & ~size_t(15);
        }
        if (need > capacity) {
            size_t next = need + need / 16;
            auto mem = std::make_unique_for_overwrite<int[]>(next + 16);
            storage.swap(mem);
            capacity = next;
            base = reinterpret_cast<int *>((uintptr_t(storage.get()) + 63) & ~uintptr_t(63));
        }
    }
    template <class I> void run(const I &idx, const std::vector<Rect> &q, int n) {
        int count = int(jobs.size());
#pragma omp parallel num_threads(n)
        {
            if (omp_get_num_threads() != n)
                std::abort();
#pragma omp for schedule(dynamic, 16) nowait
            for (int j = 0; j < count; ++j) {
                auto job = jobs[j];
                BlockRow out{base + job.offset, 0, job.cap};
                idx.query(q[job.id], true, out);
                rows[job.id] = {out.dst, out.len};
            }
            _mm_sfence();
        }
    }
    std::span<const int> operator[](size_t i) const { return rows[i]; }
};
}
