#include "core.h"
#include "psi_parallel.h"
#include "density.h"
#include <numeric>
uint32_t spread(uint32_t v) {
    v = (v | v << 8) & 0x00ff00ff;
    v = (v | v << 4) & 0x0f0f0f0f;
    v = (v | v << 2) & 0x33333333;
    return (v | v << 1) & 0x55555555;
}
template <class I>
void measure(const I &index, const vector<Point> &pts, const vector<Rect> &q, int n, int mode,
             int rep, const Rows &ref) {
    double start = now();
    Rows rows(q.size());
    vector<int> order(q.size()), limit;
    if (mode) {
        DensityPlan plan(pts, q, 2000);
        order.swap(plan.order);
        limit.swap(plan.limit);
        if (rep == -1 && n == 1 && mode == 2)
            cerr << plan.counts[0] << " " << plan.counts[1] << " " << plan.counts[2] << endl;
        if (mode >= 3) {
            vector<uint32_t> key(q.size());
            for (int i = 0; i < int(q.size()); ++i) {
                auto &r = q[i];
                auto loc = spread(uint32_t((r.xmin + r.xmax) * 32767.5)) |
                           (spread(uint32_t((r.ymin + r.ymax) * 32767.5)) << 1);
                key[i] = ((limit[i] >= 4096 ? 0u : limit[i] >= 256 ? 1u : 2u) << 30) | (loc >> 2);
            }
            for (int i = 0; i < int(q.size()); i += 2000)
                sort(order.begin() + i, order.begin() + i + 2000,
                     [&](int l, int r) { return key[l] < key[r]; });
        }
    } else {
        iota(order.begin(), order.end(), 0);
        vector<uint32_t> keys;
        for (auto &r : q)
            keys.push_back(spread(uint32_t((r.xmin + r.xmax) * 32767.5)) |
                           (spread(uint32_t((r.ymin + r.ymax) * 32767.5)) << 1));
        for (int i = 0; i < 14000; i += 2000)
            sort(order.begin() + i, order.begin() + i + 2000,
                 [&](auto l, auto r) { return keys[l] < keys[r]; });
    }
    double prep = now() - start;
    auto run = [&](bool first) {
        double t = now();
        for (int g = 0; g < 7; ++g) {
            int actual = p07::parallel::for_each_query(p07::parallel::Mode::omp_dynamic, n, 2000,
                                                       mode == 4 ? 4 : 16, [&](int, int j) {
                                                           int i = order[g * 2000 + j];
                                                           if (first && mode >= 2)
                                                               rows[i].reserve(limit[i]);
                                                           if (!mode || limit[i])
                                                               index.query(q[i], true, rows[i]);
                                                       });
            if (actual != n)
                abort();
        }
        return now() - t;
    };
    double cold = run(true);
    if (rows != ref)
        abort();
    double warm = run(false);
    if (rows != ref)
        abort();
    printf("%d,%d,%d,%.6f,%.6f,%.6f,%.6f\n", rep, mode, n, prep * 1000, cold * 1000,
           (prep + cold) * 1000, warm * 1000);
    fflush(stdout);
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
    vector<Point> p;
    vector<Rect> q;
    generisi(cfg, p, q);
    Input a(p.size());
    for (int i = 0; i < cfg.N; i++) {
        a[i][0] = p[i].x;
        a[i][1] = p[i].y;
        a[i].aug.id = p[i].id;
    }
    Tree tree;
    build(tree, a, 1);
    Index idx(tree);
    BulkIdIndex<Tree> baseline(tree);
    Rows ref(q.size());
    for (int i = 0; i < cfg.M; ++i)
        baseline.query(q[i], true, ref[i]);
    cerr << kontrolni_zbir(ref) << endl;
    vector<pair<int, int>> configs;
    for (int n : {1, 2, 4, 8, 16})
        for (int mode : {0, 2, 3, 4})
            configs.emplace_back(n, mode);
    mt19937 rng(42);
    puts("rep,mode,n,prep,cold,total,warm");
    for (int rep = -1; rep < 7; rep++) {
        shuffle(configs.begin(), configs.end(), rng);
        for (auto [n, m] : configs)
            measure(idx, p, q, n, m, rep, ref);
    }
}
