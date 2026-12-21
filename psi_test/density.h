#pragma once
#include <array>
#include <algorithm>
#include <numeric>
#include "common/podaci.h"
namespace p07 {
struct DensityPlan {
    static constexpr int side = 256, stride = side + 1;
    std::vector<int> limit, order;
    std::array<int, 3> counts{};
    static int bin(double v) { return std::clamp(int(v * side), 0, side - 1); }
    DensityPlan(const std::vector<Point> &pts, const std::vector<Rect> &q, int group)
        : limit(q.size()), order(q.size()) {
        std::vector<int> prefix(stride * stride);
        for (auto &p : pts)
            ++prefix[(bin(p.y) + 1) * stride + bin(p.x) + 1];
        for (int y = 1; y <= side; ++y) {
            int s = 0;
            for (int x = 1; x <= side; ++x) {
                int i = y * stride + x;
                s += prefix[i];
                prefix[i] = s + prefix[i - stride];
            }
        }
        for (int start = 0; start < int(q.size()); start += group) {
            int end = std::min(start + group, int(q.size()));
            std::array<int, 3> num{};
            auto tier = [](int n) { return n >= 4096 ? 0 : n >= 256 ? 1 : 2; };
            for (int i = start; i < end; ++i) {
                auto r = q[i];
                int a = bin(r.xmin), b = bin(r.xmax) + 1, c = bin(r.ymin) * stride,
                    d = (bin(r.ymax) + 1) * stride;
                limit[i] = prefix[d + b] - prefix[c + b] - prefix[d + a] + prefix[c + a];
                ++num[tier(limit[i])];
            }
            std::array<int, 3> cur{start, start + num[0], start + num[0] + num[1]};
            for (int i = start; i < end; ++i)
                order[cur[tier(limit[i])]++] = i;
            for (int k = 0; k < 3; k++)
                counts[k] += num[k];
        }
    }
};
}
