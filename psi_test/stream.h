#pragma once
#include "psi_stream.h"
#include "density.h"
#include <span>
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
class BatchOutput {
    std::vector<size_t> offsets, length;
    std::unique_ptr<int[]> mem;
    int *base;

  public:
    BatchOutput(const DensityPlan &plan) : offsets(plan.order.size()), length(plan.order.size()) {
        size_t bytes = 0;
        for (int i : plan.order) {
            offsets[i] = bytes;
            bytes += (size_t(plan.limit[i]) + 15) & ~size_t(15);
        }
        mem = std::make_unique_for_overwrite<int[]>(bytes + 16);
        base = reinterpret_cast<int *>((uintptr_t(mem.get()) + 63) & ~uintptr_t(63));
    }
    std::span<const int> operator[](size_t i) const { return {base + offsets[i], length[i]}; }
    template <class Index>
    void process(const Index &idx, const std::vector<Rect> &q, const DensityPlan &plan, int n,
                 int group) {
        int total = int(q.size());
#pragma omp parallel num_threads(n)
        {
            if (omp_get_num_threads() != n)
                std::abort();
            for (int g = 0; g < total; g += group) {
                int end = std::min(g + group, total);
#pragma omp for schedule(dynamic, 16) nowait
                for (int j = g; j < end; ++j) {
                    int i = plan.order[j];
                    if (!plan.limit[i])
                        continue;
                    BlockRow row{base + offsets[i], 0, size_t(plan.limit[i])};
                    idx.query(q[i], true, row);
                    length[i] = row.len;
                }
                _mm_sfence();
#pragma omp barrier
            }
        }
    }
};
}
