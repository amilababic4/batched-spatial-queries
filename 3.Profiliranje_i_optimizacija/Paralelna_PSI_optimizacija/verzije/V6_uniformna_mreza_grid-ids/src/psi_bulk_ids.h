#pragma once

#include <algorithm>
#include <array>
#include <bit>
#include <cstddef>
#include <vector>

#include "common/podaci.h"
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

// C linkage gives VTune short, stable names without template demangling.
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

// Flatten the immutable PSI tree and group IDs in depth-first order.
// Each subtree can then append its IDs as one contiguous range.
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
            // Store the bounds in the order and sign used by the SIMD tests.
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

    // Adjacent accepted ranges are emitted with a single vector insertion.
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
                // Grow only when the last materialized result did not leave enough slots.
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

}  // namespace p07

#undef P07_PACKED_AVX2
#undef P07_NAMED_PHASE
