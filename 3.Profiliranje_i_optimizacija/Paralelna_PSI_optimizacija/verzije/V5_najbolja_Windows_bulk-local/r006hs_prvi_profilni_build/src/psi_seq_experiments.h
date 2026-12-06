#pragma once

#include <algorithm>
#include <bit>
#include <chrono>
#include <cstddef>
#include <cstdint>
#include <ostream>
#include <string>
#include <type_traits>
#include <vector>

#include "psi/dependence/splitter.h"
#include "psi/kd_tree.h"
#include "psi_seq_buffer.h"

#if !defined(P07_DISABLE_AVX2) && (defined(__x86_64__) || defined(__i386__)) && \
    (defined(__GNUC__) || defined(__clang__))
#include <immintrin.h>
#define P07_PSI_EXPERIMENT_CAN_AVX2 1
#endif

namespace p07::seq_experiment {

struct Id {
    using id_type = int;
    int id = 0;
    bool operator<(const Id& b) const { return id < b.id; }
    bool operator==(const Id& b) const { return id == b.id; }
    friend std::ostream& operator<<(std::ostream& out, const Id& id) { return out << id.id; }
};

using Point = psi::aug_point<double, 2, Id>;

// PSI-jeva prostorna medijana moze ponovo pokusati istu podjelu kod skoro jednakih
// koordinata. Probaj sredinu prostora samo kad zaista odvaja barem jednu tacku
// na svaku stranu, a neuspjeli rez prepusti provjerenom object-median pravilu.
struct SpatialMidpoint : psi::object_median<Point> {
    using Base = psi::object_median<Point>;

    static std::string get_name() { return "SpatialMidpointWithObjectFallback"; }

    iter_hyper_pair_type const split_input(slice_type in, dims_type dim,
                                          const box_type& box) const override {
        auto split = psi::spatial_median<Point>{}.split_input(in, dim, box);
        return split.second ? split : Base::split_input(in, dim, box);
    }

    hyper_plane_type const split_sample(slice_type in, dims_type dim,
                                       const box_type& box) const override {
        return psi::spatial_median<Point>{}.split_sample(in, dim, box);
    }
};

template<int SplitAxis, int SplitPivot>
using Split = psi::orthogonal_split_rule<
    std::conditional_t<SplitAxis == 0, psi::max_stretch_dim<Point>, psi::rotate_dim<Point>>,
    std::conditional_t<SplitPivot == 0, psi::object_median<Point>, SpatialMidpoint>>;

template<class SplitRule, std::uint_fast8_t LeafCapacity>
struct LeafTraits : psi::tree_traits<Point, SplitRule> {
    static constexpr std::uint_fast8_t leaf_capacity = LeafCapacity;
    static constexpr std::uint_fast8_t sparse_leaf_threshold = LeafCapacity * 3 / 4;
};

template<int SplitAxis = 0, int SplitPivot = 0, std::uint_fast8_t LeafCapacity = 32>
using Tree = psi::kd_tree<std::conditional_t<LeafCapacity == 32,
    psi::tree_traits<Point, Split<SplitAxis, SplitPivot>>,
    LeafTraits<Split<SplitAxis, SplitPivot>, LeafCapacity>>>;

enum class Filter { scalar, unrolled, avx2, fused };

struct Options {
    std::size_t initial_capacity = 64;
    bool grow_by_half = false;
    Filter filter = Filter::scalar;
};

struct Stats {
    std::size_t expansions = 0;
    std::size_t retries = 0;
    std::size_t candidates = 0;
    std::size_t peak_capacity = 0;
    std::size_t leaf_visits = 0;
    std::size_t interior_visits = 0;
    double traversal_ms = 0;
    double filter_ms = 0;
};

inline bool avx2_available() {
#ifdef P07_PSI_EXPERIMENT_CAN_AVX2
    return __builtin_cpu_supports("avx2");
#else
    return false;
#endif
}

inline void dodaj_tacni_id(const Point& p, const Rect& r, std::vector<int>& ids) {
    if (p07::unutra(p[0], p[1], r)) ids.push_back(p.aug.id);
}

inline void odmotani_filter(const Point* points, std::size_t count,
                            const Rect& r, std::vector<int>& ids) {
    std::size_t i = 0;
    for (; count - i >= 4; i += 4) {
        dodaj_tacni_id(points[i], r, ids);
        dodaj_tacni_id(points[i + 1], r, ids);
        dodaj_tacni_id(points[i + 2], r, ids);
        dodaj_tacni_id(points[i + 3], r, ids);
    }
    for (; i < count; ++i) dodaj_tacni_id(points[i], r, ids);
}

#ifdef P07_PSI_EXPERIMENT_CAN_AVX2
__attribute__((target("avx2")))
inline void avx2_filter(const Point* points, std::size_t count,
                         const Rect& r, std::vector<int>& ids) {
    const auto xmin = _mm256_set1_pd(r.xmin), xmax = _mm256_set1_pd(r.xmax);
    const auto ymin = _mm256_set1_pd(r.ymin), ymax = _mm256_set1_pd(r.ymax);
    std::size_t i = 0;
    for (; count - i >= 4; i += 4) {
        // PSI tacke cuvaju x, y i ID zajedno, pa koordinatne trake ucitavamo zasebno.
        const auto x = _mm256_setr_pd(points[i][0], points[i + 1][0],
                                       points[i + 2][0], points[i + 3][0]);
        const auto y = _mm256_setr_pd(points[i][1], points[i + 1][1],
                                       points[i + 2][1], points[i + 3][1]);
        const auto mx = _mm256_and_pd(_mm256_cmp_pd(x, xmin, _CMP_GE_OQ),
                                     _mm256_cmp_pd(x, xmax, _CMP_LE_OQ));
        const auto my = _mm256_and_pd(_mm256_cmp_pd(y, ymin, _CMP_GE_OQ),
                                     _mm256_cmp_pd(y, ymax, _CMP_LE_OQ));
        unsigned mask = static_cast<unsigned>(_mm256_movemask_pd(_mm256_and_pd(mx, my)));
        while (mask) {
            ids.push_back(points[i + std::countr_zero(mask)].aug.id);
            mask &= mask - 1;
        }
    }
    for (; i < count; ++i) dodaj_tacni_id(points[i], r, ids);
}
#endif

// Obilazak zakacen za javne tipove cvorova trenutno koristenog PSI podmodula.
// Pokrivenost prema PSI toleranciji samo ukida daljnje provjere presjeka.
// Cak i kod potpuno pokrivenog podstabla svaka tacka prolazi tacni filter.
template<class T, bool Measure>
void direktni_upit(const psi::node* node, const typename T::box_type& box,
                   const Rect& r, std::vector<int>& ids, bool covered, Stats* stats) {
    using Leaf = typename T::leaf_type;
    using Inner = typename T::interior_type;
    if (node->size == 0) return;
    if (node->is_leaf) {
        const auto& leaf = *static_cast<const Leaf*>(node);
        if constexpr (Measure) {
            ++stats->leaf_visits;
            stats->candidates += node->size;
        }
        if (leaf.is_dummy) {
            const auto& point = leaf.pts[0];
            if (p07::unutra(point[0], point[1], r))
                ids.insert(ids.end(), node->size, point.aug.id);
        } else {
            for (std::size_t i = 0; i < node->size; ++i)
                dodaj_tacni_id(leaf.pts[i], r, ids);
        }
        return;
    }
    if constexpr (Measure) ++stats->interior_visits;
    const auto& inner = *static_cast<const Inner*>(node);
    for (const psi::node* child : {inner.left, inner.right}) {
        if (child->size == 0) continue;
        if (covered) {
            direktni_upit<T, Measure>(child, box, r, ids, true, stats);
        } else {
            const auto& child_box = psi::retrieve_box<Leaf, Inner>(child);
            if (T::box_intersect_box(child_box, box))
                direktni_upit<T, Measure>(child, box, r, ids, T::within_box(child_box, box), stats);
        }
    }
}

class QueryRunner {
public:
    explicit QueryRunner(std::size_t n, Options options = {})
        : options_(options),
          scratch_(options.filter == Filter::fused ? 0 : n, options.initial_capacity) {
        if (options_.filter == Filter::avx2 && !avx2_available())
            options_.filter = Filter::scalar;
    }

    template<class T>
    void query(const T& tree, const typename T::box_type& box, const Rect& r,
               bool valid, std::vector<int>& ids, Stats* stats = nullptr) {
        if (stats) {
            query_impl<T, true>(tree, box, r, valid, ids, stats);
        } else if (options_.filter == Filter::scalar && !options_.grow_by_half) {
            // Isti skalarni put koji koristi postojeci psi_seq_opt.
            p07::seq_buffer::upit_sa_baferom(tree, box, r, valid, scratch_, ids);
        } else {
            query_impl<T, false>(tree, box, r, valid, ids, nullptr);
        }
    }

private:
    using Clock = std::chrono::steady_clock;

    static double trajanje_ms(Clock::time_point start) {
        return std::chrono::duration<double, std::milli>(Clock::now() - start).count();
    }

    template<class T, bool Measure>
    void query_impl(const T& tree, const typename T::box_type& box, const Rect& r,
                    bool valid, std::vector<int>& ids, Stats* stats) {
        ids.clear();
        if constexpr (Measure)
            stats->peak_capacity = std::max(stats->peak_capacity, scratch_.buffer.size());
        if (!valid) return;

        Clock::time_point pocetak;
        if constexpr (Measure) pocetak = Clock::now();
        if (options_.filter == Filter::fused) {
            if (const auto* root = tree.get_root())
                direktni_upit<T, Measure>(root, box, r, ids, false, stats);
            // Direktni obilazak i tacni filter rade zajedno i mjere se kao jedna faza.
            if constexpr (Measure) stats->traversal_ms += trajanje_ms(pocetak);
            return;
        }

        if (scratch_.max_points == 0) return;
        std::size_t count;
        for (;;) {
            const auto [written, logger] = tree.range_query(box, parlay::make_slice(scratch_.buffer));
            count = written;
            if constexpr (Measure) {
                stats->leaf_visits += logger.vis_leaf_num;
                stats->interior_visits += logger.vis_interior_num;
            }
            const auto current = scratch_.buffer.size();
            if (count < current || current == scratch_.max_points) break;
            const auto step = options_.grow_by_half ? (current / 2 + current % 2) : current;
            const auto next = current + std::min(step, scratch_.max_points - current);
            scratch_.buffer = parlay::sequence<Point>(next);
            if constexpr (Measure) {
                ++stats->expansions;
                ++stats->retries;
                stats->peak_capacity = std::max(stats->peak_capacity, next);
            }
        }
        if constexpr (Measure) {
            stats->traversal_ms += trajanje_ms(pocetak);
            stats->candidates += count;
        }

        ids.reserve(count);
        if constexpr (Measure) pocetak = Clock::now();
        if (options_.filter == Filter::unrolled) {
            odmotani_filter(scratch_.buffer.begin(), count, r, ids);
#ifdef P07_PSI_EXPERIMENT_CAN_AVX2
        } else if (options_.filter == Filter::avx2) {
            avx2_filter(scratch_.buffer.begin(), count, r, ids);
#endif
        } else {
            p07::seq_buffer::tacni_filter(scratch_.buffer, count, r, ids);
        }
        if constexpr (Measure) stats->filter_ms += trajanje_ms(pocetak);
    }

    Options options_;
    p07::seq_buffer::Scratch<Point> scratch_;
};

}  // namespace p07::seq_experiment

#undef P07_PSI_EXPERIMENT_CAN_AVX2
