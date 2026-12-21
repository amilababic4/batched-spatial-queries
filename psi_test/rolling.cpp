#include "core.h"
#include "rolling.h"
#include <random>
template <class T> void validate(const T &out, const Rows &ref) {
    for (size_t i = 0; i < ref.size(); ++i)
        if (!ranges::equal(out[i], ref[i]))
            abort();
}
int main() {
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
    Tree tree;
    build(tree, a, 1);
    PsiStream<Tree> idx(tree);
    BulkIdIndex<Tree> baseline(tree);
    double start = now();
    Occupancy grid(pts);
    double setup = now() - start;
    Rows ref(cfg.M);
    RollingOutput pool;
    mt19937 rng(42);
    vector<pair<int, int>> order;
    for (int n : {1, 2, 4, 8, 16})
        for (int m : {0, 1, 2})
            order.emplace_back(n, m);
    puts("input,rep,mode,n,prep,query,total,grid");
    for (int type : {0, 1})
        for (int rep = -1; rep < 11; ++rep) {
            auto q = original;
            if (type) {
                mt19937_64 gen(12345 + rep);
                uniform_real_distribution<double> u(0, 1);
                for (auto &r : q) {
                    double x = u(gen), y = u(gen);
                    r = {clamp01(x - .05), clamp01(y - .05), clamp01(x + .05), clamp01(y + .05)};
                }
            }
            for (int j = 0; j < cfg.M; ++j)
                baseline.query(q[j], true, ref[j]);
            shuffle(order.begin(), order.end(), rng);
            for (auto [n, m] : order) {
                double t = now(), mid, end;
                if (m == 0) {
                    DensityPlan plan(pts, q, 2000);
                    BatchOutput rows(plan);
                    mid = now();
                    rows.process(idx, q, plan, n, 2000);
                    end = now();
                    validate(rows, ref);
                } else {
                    RollingOutput fresh;
                    auto &out = m == 1 ? fresh : pool;
                    out.plan(grid, q);
                    mid = now();
                    out.run(idx, q, n);
                    end = now();
                    validate(out, ref);
                }
                printf("%d,%d,%d,%d,%.6f,%.6f,%.6f,%.6f\n", type, rep, m, n, (mid - t) * 1000,
                       (end - mid) * 1000, 1000 * (end - t + (m == 1 ? setup : 0)), 1000 * setup);
                fflush(stdout);
            }
        }
}
