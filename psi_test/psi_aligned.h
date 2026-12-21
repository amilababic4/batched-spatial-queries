#pragma once
#include <immintrin.h>
#include <cstring>
#include <limits>
#include "common/podaci.h"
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
