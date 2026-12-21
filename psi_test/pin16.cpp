#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include "core.h"
#include "parallel16.h"
#include "benchmark.h"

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
    auto cores = affinity();
    if (cores.empty())
        return 2;
    T64 t;
    t.build(parlay::make_slice(a));
    PsiAligned<T64> idx(t);
    BulkIdIndex<T64> reference(t);
    Occupancy grid(pts);
    ParallelOutput out;
    Rows ref(cfg.M);
    vector<pair<int, int>> order;
    for (int n : {1, 2, 4, 8, 12, 16})
        for (int pin : {0, 1})
            order.emplace_back(n, pin);
    mt19937 rng(101);
    ofstream f("affinity16.csv");
    f << "rep,pin,n,ms\n";
    for (int rep = -1; rep < 21; ++rep) {
        auto q = queries(66000 + rep);
        reference_rows(reference, q, ref);
        shuffle(order.begin(), order.end(), rng);
        for (auto [n, pin] : order) {
            double start = now();
            out.process(idx, grid, q, n, {8, 64, 4}, pin ? cores.data() : nullptr, cores.size());
            double elapsed = 1000 * (now() - start);
            verify(out, ref);
            f << rep << "," << pin << "," << n << "," << elapsed << endl;
        }
    }
}
