#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <array>
#include <iostream>
#include <chrono>
#include <omp.h>
#include <fstream>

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

#include <algorithm>
#include <cstddef>
#include <vector>

#include <algorithm>
#include <cmath>
#include <cstdint>
#include <random>
#include <string>
#include <utility>
#include <vector>

namespace p07 {

struct Point { double x, y; int id; };
struct Rect { double xmin, ymin, xmax, ymax; };

struct Postavke {
    int N = 200000;
    int M = 2000;
    double w = 0.02;
    std::string dist = "uniform";
    unsigned long long seed = 42;
};

inline double clamp01(double v) { return std::min(1.0, std::max(0.0, v)); }

inline bool ispravan(const Rect& r) {
    return std::isfinite(r.xmin) && std::isfinite(r.ymin) &&
           std::isfinite(r.xmax) && std::isfinite(r.ymax) &&
           r.xmin <= r.xmax && r.ymin <= r.ymax;
}

inline bool unutra(double x, double y, const Rect& r) {
    return x >= r.xmin && x <= r.xmax && y >= r.ymin && y <= r.ymax;
}

inline void generisi(const Postavke& s, std::vector<Point>& tacke,
                     std::vector<Rect>& pravougaonici) {
    std::mt19937_64 rng(s.seed);
    std::uniform_real_distribution<double> U(0.0, 1.0);

    tacke.assign(s.N, Point{});
    if (s.dist == "clustered") {
        const int K = 16;
        std::vector<std::pair<double, double>> centri(K);
        for (auto& c : centri) c = { U(rng), U(rng) };
        std::normal_distribution<double> rasipanje(0.0, 0.02);
        std::uniform_int_distribution<int> izaberi(0, K - 1);
        for (int i = 0; i < s.N; ++i) {
            auto& c = centri[izaberi(rng)];
            tacke[i] = { clamp01(c.first + rasipanje(rng)),
                         clamp01(c.second + rasipanje(rng)), i };
        }
    } else {
        for (int i = 0; i < s.N; ++i) tacke[i] = { U(rng), U(rng), i };
    }

    pravougaonici.assign(s.M, Rect{});
    for (auto& r : pravougaonici) {
        double cx = U(rng), cy = U(rng);
        r = { clamp01(cx - s.w / 2), clamp01(cy - s.w / 2),
              clamp01(cx + s.w / 2), clamp01(cy + s.w / 2) };
    }
}

inline uint64_t kontrolni_zbir(const std::vector<std::vector<int>>& rez) {
    uint64_t k = 0;
    for (size_t j = 0; j < rez.size(); ++j)
        for (int id : rez[j]) k += (uint64_t)id * (j + 1);
    return k;
}

}

#include "parlay/sequence.h"

#if defined(P07_PROFILE_MARKERS) && (defined(__GNUC__) || defined(__clang__))
#define P07_BUFFER_FAZA __attribute__((noinline))
#elif defined(P07_PROFILE_MARKERS) && defined(_MSC_VER)
#define P07_BUFFER_FAZA __declspec(noinline)
#else
#define P07_BUFFER_FAZA
#endif

namespace p07::seq_buffer {

template<class Point>
struct Scratch {
    size_t max_points;
    parlay::sequence<Point> buffer;
    explicit Scratch(size_t n, size_t pocetni = 64)
        : max_points(n), buffer(std::min(n, std::max(size_t{1}, pocetni))) {}
};

template<class Point>
P07_BUFFER_FAZA void tacni_filter(const parlay::sequence<Point>& kandidati,
                                  size_t broj, const Rect& r, std::vector<int>& ids) {
    for (size_t i = 0; i < broj; ++i) {
        const auto& p = kandidati[i];
        if (p07::unutra(p[0], p[1], r)) ids.push_back(p.aug.id);
    }
}

template<class Tree, class Point>
P07_BUFFER_FAZA void upit_sa_baferom(const Tree& tree, const typename Tree::box_type& box,
                                     const Rect& r, bool validan, Scratch<Point>& scratch,
                                     std::vector<int>& ids) {
    ids.clear();
    if (!validan || scratch.max_points == 0) return;
    size_t broj;
    for (;;) {
        broj = tree.range_query(box, parlay::make_slice(scratch.buffer)).first;
        const size_t kapacitet = scratch.buffer.size();
        if (broj < kapacitet || kapacitet == scratch.max_points) break;
        const size_t novi = kapacitet > scratch.max_points / 2
                          ? scratch.max_points : kapacitet * 2;
        scratch.buffer = parlay::sequence<Point>(novi);
    }
    ids.reserve(broj);
    tacni_filter(scratch.buffer, broj, r, ids);
}

}

#undef P07_BUFFER_FAZA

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

}

#undef P07_PSI_EXPERIMENT_CAN_AVX2

#include <algorithm>
#include <array>
#include <bit>
#include <cstddef>
#include <vector>

#include "psi/dependence/tree_node.h"

#if (defined(__x86_64__) || defined(__i386__)) && (defined(__GNUC__) || defined(__clang__))
#include <immintrin.h>
#define P07_PACKED_AVX2 1
#endif

#if defined(P07_PROFILE_PHASES) && (defined(__GNUC__) || defined(__clang__))
#define P07_NAMED_PHASE __attribute__((noinline))
#elif defined(P07_PROFILE_PHASES) && defined(_MSC_VER)
#define P07_NAMED_PHASE __declspec(noinline)
#else
#define P07_NAMED_PHASE
#endif

namespace p07 {

struct Koordinate { double x, y; };

extern "C" P07_NAMED_PHASE inline void p07_upisi_blok_id(
    std::vector<int>& out, const int* first, const int* last) {
    out.insert(out.end(), first, last);
}

extern "C" P07_NAMED_PHASE inline void p07_provjeri_tacke_lista(
    const Koordinate* points, const int* ids, std::size_t count,
    const Rect& rect, std::vector<int>& out) {
    for (std::size_t i = 0; i < count; ++i)
        if (unutra(points[i].x, points[i].y, rect)) out.push_back(ids[i]);
}

extern "C" P07_NAMED_PHASE inline void p07_prepisi_blok_id(
    const int* source, std::size_t count, int* destination) {
    std::copy_n(source, count, destination);
}

struct CvorIndeksa {
    std::array<double, 4> bounds{};
    std::size_t first = 0, end = 0;
    std::size_t left = 0, right = 0;
};

extern "C" P07_NAMED_PHASE inline void p07_obidji_cvorove(
    const CvorIndeksa* nodes, const Koordinate* points, const int* ids,
    std::size_t index, const Rect& r, std::vector<int>& out) {
    const auto& node = nodes[index];
    const auto& [xmin, ymin, xmax, ymax] = node.bounds;
    if (xmax < r.xmin || xmin > r.xmax || ymax < r.ymin || ymin > r.ymax) return;
    if (xmin >= r.xmin && xmax <= r.xmax && ymin >= r.ymin && ymax <= r.ymax) {
        p07_upisi_blok_id(out, ids + node.first, ids + node.end);
        return;
    }
    if (node.left || node.right) {
        if (node.left) p07_obidji_cvorove(nodes, points, ids, node.left, r, out);
        if (node.right) p07_obidji_cvorove(nodes, points, ids, node.right, r, out);
    } else {
        p07_provjeri_tacke_lista(points + node.first, ids + node.first, node.end - node.first, r, out);
    }
}

template<class Tree>
class BulkIdIndex {
public:
    explicit BulkIdIndex(const Tree& tree, bool packed = false) : packed_(packed) {
#ifdef P07_PACKED_AVX2
        avx2_ = packed_ && __builtin_cpu_supports("avx2");
#endif
        const auto* root = tree.get_root();
        if (root && root->size != 0) {
            ids_.reserve(root->size);
            if (packed_) {
                x_.reserve(root->size);
                y_.reserve(root->size);
            } else {
                coordinates_.reserve(root->size);
            }
            append_node(root);
#ifdef P07_PACKED_AVX2

            if (avx2_) {
                for (auto& entry : nodes_) {
                    const auto [xmin, ymin, xmax, ymax] = entry.bounds;
                    entry.bounds = {xmax, ymax, -xmin, -ymin};
                }
            }
#endif
        }
    }

    void query(const Rect& r, bool valid, std::vector<int>& out) const {
        if (!valid || nodes_.empty()) {
            out.clear();
            return;
        }
        if (!packed_) {
            out.clear();
            p07_obidji_cvorove(nodes_.data(), coordinates_.data(), ids_.data(), 0, r, out);
            return;
        }

        IdRanges ranges(ids_, out);
#ifdef P07_PACKED_AVX2
        if (avx2_) {
            append_packed_avx2(r, ranges);
            ranges.finish();
            return;
        }
#endif
        append_packed_scalar(0, r, ranges);
        ranges.finish();
    }

private:
    using Leaf = typename Tree::leaf_type;
    using Inner = typename Tree::interior_type;

    using Entry = CvorIndeksa;

    class IdRanges {
    public:
        IdRanges(const std::vector<int>& ids, std::vector<int>& out)
            : ids_(ids.data()), out_(out) {}

        void add(std::size_t begin, std::size_t end) {
            if (begin != end_) {
                flush();
                begin_ = begin;
            }
            end_ = end;
        }

        void finish() {
            flush();
            out_.resize(written_);
        }

    private:
        void flush() {
            const auto count = end_ - begin_;
            if (count == 0) return;
            const auto required = written_ + count;
            if (required > out_.size()) {

                out_.resize(required);
            }
            p07_prepisi_blok_id(ids_ + begin_, count, out_.data() + written_);
            written_ = required;
            begin_ = end_;
        }

        const int* ids_;
        std::vector<int>& out_;
        std::size_t begin_ = 0, end_ = 0, written_ = 0;
    };

    std::size_t append_node(const psi::node* node) {
        const std::size_t index = nodes_.size();
        nodes_.emplace_back();
        Entry entry;
        entry.first = ids_.size();
        if (node->is_leaf) {
            const auto& leaf = *static_cast<const Leaf*>(node);
            const auto& first = leaf.pts[0];
            entry.bounds = {first[0], first[1], first[0], first[1]};
            if (leaf.is_dummy) {
                ids_.insert(ids_.end(), node->size, first.aug.id);
                if (packed_) {
                    x_.insert(x_.end(), node->size, first[0]);
                    y_.insert(y_.end(), node->size, first[1]);
                } else {
                    coordinates_.insert(coordinates_.end(), node->size, {first[0], first[1]});
                }
            } else {
                for (std::size_t i = 0; i < node->size; ++i) {
                    const auto& point = leaf.pts[i];
                    ids_.push_back(point.aug.id);
                    const double x = point[0], y = point[1];
                    if (packed_) {
                        x_.push_back(x);
                        y_.push_back(y);
                    } else {
                        coordinates_.push_back({x, y});
                    }
                    auto& [xmin, ymin, xmax, ymax] = entry.bounds;
                    xmin = std::min(xmin, x);
                    ymin = std::min(ymin, y);
                    xmax = std::max(xmax, x);
                    ymax = std::max(ymax, y);
                }
            }
        } else {
            const auto& inner = *static_cast<const Inner*>(node);
            if (inner.left->size != 0) entry.left = append_node(inner.left);
            if (inner.right->size != 0) entry.right = append_node(inner.right);
            if (entry.left && entry.right) {
                const auto& a = nodes_[entry.left].bounds;
                const auto& b = nodes_[entry.right].bounds;
                entry.bounds = {std::min(a[0], b[0]), std::min(a[1], b[1]),
                                std::max(a[2], b[2]), std::max(a[3], b[3])};
            } else {
                entry.bounds = nodes_[std::max(entry.left, entry.right)].bounds;
            }
        }
        entry.end = ids_.size();
        nodes_[index] = entry;
        return index;
    }

    void append_packed_scalar(std::size_t index, const Rect& r, IdRanges& ranges) const {
        const auto& entry = nodes_[index];
        const auto& [xmin, ymin, xmax, ymax] = entry.bounds;
        if (xmax < r.xmin || xmin > r.xmax || ymax < r.ymin || ymin > r.ymax) return;
        if (xmin >= r.xmin && xmax <= r.xmax && ymin >= r.ymin && ymax <= r.ymax) {
            ranges.add(entry.first, entry.end);
        } else if (entry.left || entry.right) {
            if (entry.left) append_packed_scalar(entry.left, r, ranges);
            if (entry.right) append_packed_scalar(entry.right, r, ranges);
        } else {
            append_boundary(entry.first, entry.end, r, ranges);
        }
    }

    void append_boundary(std::size_t begin, std::size_t end, const Rect& r, IdRanges& ranges) const {
        for (auto i = begin; i < end; ++i)
            if (unutra(x_[i], y_[i], r)) ranges.add(i, i + 1);
    }

#ifdef P07_PACKED_AVX2
    struct SimdRect {
        __m256d disjoint, contained;
        __m256d xmin, ymin, xmax, ymax;
    };

    __attribute__((target("avx2")))
    void append_packed_avx2(const Rect& r, IdRanges& ranges) const {
        const SimdRect q{
            _mm256_setr_pd(r.xmin, r.ymin, -r.xmax, -r.ymax),
            _mm256_setr_pd(r.xmax, r.ymax, -r.xmin, -r.ymin),
            _mm256_set1_pd(r.xmin), _mm256_set1_pd(r.ymin),
            _mm256_set1_pd(r.xmax), _mm256_set1_pd(r.ymax)
        };
        append_packed_node(0, r, q, ranges);
    }

    __attribute__((target("avx2")))
    void append_packed_node(std::size_t index, const Rect& r, const SimdRect& q,
                            IdRanges& ranges) const {
        const auto& node = nodes_[index];
        const auto bounds = _mm256_loadu_pd(node.bounds.data());
        if (_mm256_movemask_pd(_mm256_cmp_pd(bounds, q.disjoint, _CMP_LT_OQ))) return;
        if (_mm256_movemask_pd(_mm256_cmp_pd(bounds, q.contained, _CMP_LE_OQ)) == 15) {
            ranges.add(node.first, node.end);
            return;
        }
        if (node.left || node.right) {
            if (node.left) append_packed_node(node.left, r, q, ranges);
            if (node.right) append_packed_node(node.right, r, q, ranges);
            return;
        }

        provjeri_simd_list(node.first, node.end, r, q, ranges);
    }

    __attribute__((target("avx2")))
    P07_NAMED_PHASE void provjeri_simd_list(std::size_t begin, std::size_t end,
                                           const Rect& r, const SimdRect& q, IdRanges& ranges) const {
        std::size_t i = begin;
        for (; end - i >= 4; i += 4) {
            const auto x = _mm256_loadu_pd(x_.data() + i);
            const auto y = _mm256_loadu_pd(y_.data() + i);
            const auto x_inside = _mm256_and_pd(_mm256_cmp_pd(x, q.xmin, _CMP_GE_OQ),
                                                _mm256_cmp_pd(x, q.xmax, _CMP_LE_OQ));
            const auto y_inside = _mm256_and_pd(_mm256_cmp_pd(y, q.ymin, _CMP_GE_OQ),
                                                _mm256_cmp_pd(y, q.ymax, _CMP_LE_OQ));
            unsigned mask = _mm256_movemask_pd(_mm256_and_pd(x_inside, y_inside));
            if (mask == 15) {
                ranges.add(i, i + 4);
            } else {
                while (mask) {
                    const auto match = i + std::countr_zero(mask);
                    ranges.add(match, match + 1);
                    mask &= mask - 1;
                }
            }
        }
        append_boundary(i, end, r, ranges);
    }
    bool avx2_ = false;
#endif
    bool packed_;
    std::vector<double> x_, y_;
    std::vector<Entry> nodes_;
    std::vector<Koordinate> coordinates_;
    std::vector<int> ids_;
};

}

#undef P07_PACKED_AVX2
#undef P07_NAMED_PHASE

using namespace std;
using namespace p07;
using Clock = chrono::steady_clock;
using Tree = seq_experiment::Tree<>;
using Input = parlay::sequence<seq_experiment::Point>;

double now() { return chrono::duration<double>(Clock::now().time_since_epoch()).count(); }
using Rows = vector<vector<int>>;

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

#include <immintrin.h>
#include <cstring>
#include <limits>

#include "psi/dependence/tree_node.h"

namespace p07 {
template <class Tree> class PsiAligned {
    struct alignas(64) Node {
        double bound[4];
        unsigned first, end, next;
        bool leaf;
    };
    struct alignas(16) Mask {
        unsigned char bytes[16]{};
    };
    Mask shuffles[16]{};
    std::vector<Node> tree;
    std::vector<double> xs, ys;
    std::vector<int> ids;

    void append(const psi::node *p) {
        if (!p || !p->size)
            return;
        size_t pos = tree.size();
        tree.emplace_back();
        Node a{
            {-INFINITY, -INFINITY, -INFINITY, -INFINITY}, unsigned(ids.size()), 0, 0, p->is_leaf};
        if (p->is_leaf) {
            auto &leaf = *static_cast<const typename Tree::leaf_type *>(p);
            for (size_t j = 0; j < p->size; ++j) {
                auto &v = leaf.pts[leaf.is_dummy ? 0 : j];
                xs.push_back(v[0]);
                ys.push_back(v[1]);
                ids.push_back(v.aug.id);
                a.bound[0] = std::max(a.bound[0], v[0]);
                a.bound[1] = std::max(a.bound[1], v[1]);
                a.bound[2] = std::max(a.bound[2], -v[0]);
                a.bound[3] = std::max(a.bound[3], -v[1]);
            }
        } else {
            auto &inner = *static_cast<const typename Tree::interior_type *>(p);
            for (auto child : {inner.left, inner.right}) {
                size_t k = tree.size();
                append(child);
                if (tree.size() > k)
                    for (int j = 0; j < 4; ++j)
                        a.bound[j] = std::max(a.bound[j], tree[k].bound[j]);
            }
        }
        a.end = unsigned(ids.size());
        a.next = unsigned(tree.size());
        tree[pos] = a;
    }

  public:
    explicit PsiAligned(const Tree &t) {
        for (int m = 0; m < 16; ++m) {
            int j = 0;
            for (int i = 0; i < 4; ++i)
                if (m & (1 << i))
                    for (int b = 0; b < 4; ++b)
                        shuffles[m].bytes[j++] = 4 * i + b;
        }
        auto root = t.get_root();
        if (root) {
            if (root->size > std::numeric_limits<unsigned>::max() / 2)
                throw std::length_error("PSI index");
            ids.reserve(root->size);
            xs.reserve(root->size);
            ys.reserve(root->size);
            tree.reserve(root->size / 12 + 1);
            append(root);
        }
    }
    template <class Output> void query(const Rect &r, bool valid, Output &out) const {
        out.clear();
        if (!valid)
            return;
        auto low = _mm256_setr_pd(r.xmin, r.ymin, -r.xmax, -r.ymax);
        auto high = _mm256_setr_pd(r.xmax, r.ymax, -r.xmin, -r.ymin);
        auto x0 = _mm256_set1_pd(r.xmin), x1 = _mm256_set1_pd(r.xmax);
        auto y0 = _mm256_set1_pd(r.ymin), y1 = _mm256_set1_pd(r.ymax);
        alignas(64) int buf[2048];
        unsigned used = 0;
        auto flush = [&]() {
            unsigned full = used & ~15u;
            if (full)
                out.insert(out.end(), buf, buf + full);
            used -= full;
            if (used && full)
                std::memcpy(buf, buf + full, used * sizeof(int));
        };
        for (unsigned i = 0; i < tree.size();) {
            auto &a = tree[i];
            auto b = _mm256_load_pd(a.bound);
            if (_mm256_movemask_pd(_mm256_cmp_pd(b, low, _CMP_LT_OQ))) {
                i = a.next;
                continue;
            }
            if (!_mm256_movemask_pd(_mm256_cmp_pd(b, high, _CMP_GT_OQ))) {
                unsigned len = a.end - a.first;
                const int *src = ids.data() + a.first;
                while (len) {
                    unsigned take = std::min(len, 2048 - used);
                    std::memcpy(buf + used, src, take * sizeof(int));
                    src += take;
                    used += take;
                    len -= take;
                    if (used == 2048)
                        flush();
                }
                i = a.next;
                continue;
            }
            ++i;
            if (!a.leaf)
                continue;
            unsigned j = a.first;
            if (used + a.end - j > 2048)
                flush();
            for (; j + 4 <= a.end; j += 4) {
                if (used > 2044)
                    flush();
                auto x = _mm256_loadu_pd(xs.data() + j), y = _mm256_loadu_pd(ys.data() + j);
                auto u = _mm256_and_pd(_mm256_cmp_pd(x, x0, _CMP_GE_OQ),
                                       _mm256_cmp_pd(x, x1, _CMP_LE_OQ));
                auto v = _mm256_and_pd(_mm256_cmp_pd(y, y0, _CMP_GE_OQ),
                                       _mm256_cmp_pd(y, y1, _CMP_LE_OQ));
                int m = _mm256_movemask_pd(_mm256_and_pd(u, v));
                auto packed = _mm_shuffle_epi8(_mm_loadu_si128((const __m128i *)(ids.data() + j)),
                                               _mm_load_si128((const __m128i *)shuffles[m].bytes));
                _mm_storeu_si128((__m128i *)(buf + used), packed);
                used += std::popcount(unsigned(m));
            }
            for (; j < a.end; ++j)
                if (unutra(xs[j], ys[j], r)) {
                    if (used == 2048)
                        flush();
                    buf[used++] = ids[j];
                }
        }
        if (used)
            out.insert(out.end(), buf, buf + used);
    }
};
}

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

#include <random>
using T64 = seq_experiment::Tree<0, 0, 64>;
inline vector<DWORD_PTR> affinity() {
    DWORD size = 0;
    GetLogicalProcessorInformation(nullptr, &size);
    vector<SYSTEM_LOGICAL_PROCESSOR_INFORMATION> info(size /
                                                      sizeof(SYSTEM_LOGICAL_PROCESSOR_INFORMATION));
    if (!GetLogicalProcessorInformation(info.data(), &size))
        return {};
    DWORD_PTR proc, sys;
    if (!GetProcessAffinityMask(GetCurrentProcess(), &proc, &sys))
        return {};
    vector<DWORD_PTR> first, extra;
    for (auto &r : info)
        if (r.Relationship == RelationProcessorCore) {
            DWORD_PTR m = r.ProcessorMask & proc;
            if (!m)
                continue;
            first.push_back(m & -m);
            m &= m - 1;
            while (m) {
                extra.push_back(m & -m);
                m &= m - 1;
            }
        }
    cerr << "cores " << first.size() << " extra " << extra.size() << endl;
    first.insert(first.end(), extra.begin(), extra.end());
    return first;
}
inline vector<Rect> queries(int seed) {
    mt19937_64 gen(seed);
    uniform_real_distribution<double> u(0, 1);
    vector<Rect> q(14000);
    for (auto &r : q) {
        double x = u(gen), y = u(gen);
        r = {clamp01(x - .05), clamp01(y - .05), clamp01(x + .05), clamp01(y + .05)};
    }
    return q;
}
template <class T> void verify(const T &rows, const Rows &ref) {
    for (int i = 0; i < int(ref.size()); ++i)
        if (!ranges::equal(rows[i], ref[i]))
            throw runtime_error("IDs mismatch");
}
template <class T> void reference_rows(const T &index, const vector<Rect> &q, Rows &rows) {
    for (int i = 0; i < int(q.size()); ++i)
        index.query(q[i], ispravan(q[i]), rows[i]);
}

int main(int argc, char **argv) {
    _putenv_s("PARLAY_NUM_THREADS", "1");
    omp_set_dynamic(0);
    Postavke cfg;
    cfg.N = 200000;
    cfg.M = 14000;
    cfg.dist = "clustered";
    cfg.w = .1;
    cfg.seed = 42;
    vector<Point> pts;
    vector<Rect> original;
    generisi(cfg, pts, original);
    Input a(pts.size());
    for (int i = 0; i < cfg.N; i++) {
        a[i][0] = pts[i].x;
        a[i][1] = pts[i].y;
        a[i].aug.id = pts[i].id;
    }
    auto cores = affinity();
    if (cores.empty())
        return 2;
    double target = argc > 1 ? stod(argv[1]) : 330;
    double t0 = now();
    T64 t;
    t.build(parlay::make_slice(a));
    double t1 = now();
    PsiAligned<T64> idx(t);
    Occupancy grid(pts);
    double setup = now() - t0;
    BulkIdIndex<T64> reference(t);
    constexpr int batchCount = 64;
    vector<vector<Rect>> batches;
    for (int i = 0; i < batchCount; ++i)
        batches.push_back(queries(88000 + i));
    Rows ref(cfg.M);
    ofstream times("V7_long.csv"), threads("V7_long_threads.csv");
    times << "mode,n,groups,tree_s,setup_s,prep_s,batch_s,total_s\n";
    threads << "mode,thread,work_s,wait_s,jobs\n";
    times.precision(12);
    threads.precision(12);
    struct Run {
        const char *label;
        int n;
        bool grouped;
        BucketOutput out;
        WorkerTime w[4]{};
        double prep = 0, wall = 0;
    };
    Run seq{"serial", 1, false}, parallelRun{"direct", 4, false};
    auto processBatch = [&](Run &runData, int j) {
        double start = now();
        runData.out.process(idx, grid, batches[j], runData.n, {8, 64, 4}, cores.data(),
                            cores.size(), runData.grouped, runData.w, &runData.prep);
        runData.wall += now() - start;
    };
    auto save = [&](Run &runData, int groups) {
        times << runData.label << "," << runData.n << "," << groups << "," << t1 - t0 << ","
              << setup << "," << runData.prep << "," << runData.wall << "," << runData.wall + setup
              << endl;
        for (int i = 0; i < runData.n; i++)
            threads << runData.label << "," << i << "," << runData.w[i].work << ","
                    << runData.w[i].wait << "," << runData.w[i].jobs << endl;
    };
    int groups = 0;
    do {
        int j = groups % batchCount;
        processBatch(seq, j);
        if (groups < batchCount) {
            reference_rows(reference, batches[j], ref);
            verify(seq.out, ref);
        }
        ++groups;
        if (groups % 256 == 0)
            cout << "serial " << groups << " " << seq.wall << endl;
    } while (seq.wall < target || groups < batchCount);
    save(seq, groups);
    for (int g = 0; g < groups; g++) {
        int j = g % batchCount;
        processBatch(parallelRun, j);
        if (g < batchCount) {
            reference_rows(reference, batches[j], ref);
            verify(parallelRun.out, ref);
        }
        if (g % 256 == 0)
            cout << "parallel " << g << "/" << groups << " " << parallelRun.wall << endl;
    }
    save(parallelRun, groups);
    cout << "OK" << endl;
}
