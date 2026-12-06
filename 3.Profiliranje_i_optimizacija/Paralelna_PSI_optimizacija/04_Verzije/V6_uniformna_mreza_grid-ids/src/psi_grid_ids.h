#pragma once

#include "common/podaci.h"

#include <algorithm>
#include <cstddef>
#include <numeric>
#include <vector>

#if defined(P07_PROFILE_PHASES) && (defined(__GNUC__) || defined(__clang__))
#define P07_GRID_PHASE __attribute__((noinline))
#elif defined(P07_PROFILE_PHASES) && defined(_MSC_VER)
#define P07_GRID_PHASE __declspec(noinline)
#else
#define P07_GRID_PHASE
#endif

namespace p07 {

extern "C" P07_GRID_PHASE inline void p07_grid_provjeri_rub(
    const Point* points, std::size_t count, const Rect& r, std::vector<int>& out) {
    for (std::size_t i = 0; i < count; ++i)
        if (unutra(points[i].x, points[i].y, r)) out.push_back(points[i].id);
}

extern "C" P07_GRID_PHASE inline void p07_grid_provjeri_x(
    const Point* points, std::size_t count, const Rect& r, std::vector<int>& out) {
    for (std::size_t i = 0; i < count; ++i)
        if (points[i].x >= r.xmin && points[i].x <= r.xmax) out.push_back(points[i].id);
}

extern "C" P07_GRID_PHASE inline void p07_grid_provjeri_y(
    const Point* points, std::size_t count, const Rect& r, std::vector<int>& out) {
    for (std::size_t i = 0; i < count; ++i)
        if (points[i].y >= r.ymin && points[i].y <= r.ymax) out.push_back(points[i].id);
}

extern "C" P07_GRID_PHASE inline void p07_grid_upisi_raspon(
    const int* first, const int* last, std::vector<int>& out) {
    if (first != last) out.insert(out.end(), first, last);
}

inline int grid_bin(double value, int side) {
    return std::min(side - 1, static_cast<int>(std::clamp(value, 0.0, 1.0) * side));
}

struct GridView {
    int side;
    const std::size_t* offsets;
    const Point* points;
    const int* ids;
    bool empty;
};

template<auto Filter>
inline void provjeri_raspon_celija(const GridView& grid, int first, int end,
                                   const Rect& r, std::vector<int>& out) {
    const auto begin = grid.offsets[first], count = grid.offsets[end] - begin;
    if (count != 0) Filter(grid.points + begin, count, r, out);
}

extern "C" P07_GRID_PHASE inline void p07_grid_obradi_upit(
    const GridView& grid, const Rect& r, bool valid, std::vector<int>& out) {
    out.clear();
    if (!valid || grid.empty || r.xmax < 0 || r.xmin > 1 || r.ymax < 0 || r.ymin > 1)
        return;

    const int x0 = grid_bin(r.xmin, grid.side), x1 = grid_bin(r.xmax, grid.side);
    const int y0 = grid_bin(r.ymin, grid.side), y1 = grid_bin(r.ymax, grid.side);
    for (int y = y0; y <= y1; ++y) {
        const int row = y * grid.side;
        if (y == y0 || y == y1) {
            provjeri_raspon_celija<p07_grid_provjeri_rub>(grid, row + x0, row + x0 + 1, r, out);
            if (x0 != x1) {
                provjeri_raspon_celija<p07_grid_provjeri_y>(grid, row + x0 + 1, row + x1, r, out);
                provjeri_raspon_celija<p07_grid_provjeri_rub>(grid, row + x1, row + x1 + 1, r, out);
            }
        } else {
            provjeri_raspon_celija<p07_grid_provjeri_x>(grid, row + x0, row + x0 + 1, r, out);
            if (x0 != x1) {
                p07_grid_upisi_raspon(grid.ids + grid.offsets[row + x0 + 1],
                                      grid.ids + grid.offsets[row + x1], out);
                provjeri_raspon_celija<p07_grid_provjeri_x>(grid, row + x1, row + x1 + 1, r, out);
            }
        }
    }
}

class GridIdIndex {
public:
    // The P07 generator produces points in [0, 1]. Power-of-two grid sizes
    // represent cell boundaries exactly. Only boundary cells need filtering.
    GridIdIndex(const std::vector<Point>& points, int side)
        : side_(side), offsets_(side * side + 1), points_(points.size()), ids_(points.size()) {
        for (const auto& point : points) ++offsets_[cell(point.x, point.y) + 1];
        std::partial_sum(offsets_.begin(), offsets_.end(), offsets_.begin());
        auto cursors = offsets_;
        for (const auto& point : points) {
            const auto pos = cursors[cell(point.x, point.y)]++;
            points_[pos] = point;
            ids_[pos] = point.id;
        }
    }

    void query(const Rect& r, bool valid, std::vector<int>& out) const {
        p07_grid_obradi_upit({side_, offsets_.data(), points_.data(), ids_.data(), points_.empty()},
                             r, valid, out);
    }

private:
    int cell(double x, double y) const {
        return grid_bin(y, side_) * side_ + grid_bin(x, side_);
    }

    int side_;
    std::vector<std::size_t> offsets_;
    std::vector<Point> points_;
    std::vector<int> ids_;
};

}  // namespace p07

#undef P07_GRID_PHASE
