#include "core.h"
#include "psi_parallel.h"
#include "density.h"
#include <numeric>
#include "stream.h"
template <class I>
void measure(const I &index, const vector<Point> &pts, const vector<Rect> &q, int n, int mode,
             int rep, const Rows &ref) {
    double start = now();
    DensityPlan plan(pts, q, 2000);
    BatchOutput result(plan);
    double a = now();
    result.process(index, q, plan, n, 2000);
    double b = now();
    auto validate = [&] {
        for (size_t i = 0; i < q.size(); ++i)
            if (!std::ranges::equal(result[i], ref[i]))
                abort();
    };
    validate();
    double t = now();
    result.process(index, q, plan, n, 2000);
    double w = now() - t;
    validate();
    printf("%d,%d,%d,%.6f,%.6f,%.6f,%.6f\n", rep, mode, n, 1000 * (a - start), 1000 * (b - a),
           1000 * (b - start), 1000 * w);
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
    PsiStream<Tree> idx(tree);
    BulkIdIndex<Tree> baseline(tree);
    Rows ref(q.size());
    for (int i = 0; i < cfg.M; ++i)
        baseline.query(q[i], true, ref[i]);
    cerr << kontrolni_zbir(ref) << endl;
    vector<pair<int, int>> configs;
    for (int n : {1, 2, 4, 8, 16})
        for (int mode : {5})
            configs.emplace_back(n, mode);
    mt19937 rng(42);
    puts("rep,mode,n,prep,cold,total,warm");
    for (int rep = -1; rep < 11; rep++) {
        shuffle(configs.begin(), configs.end(), rng);
        for (auto [n, m] : configs)
            measure(idx, p, q, n, m, rep, ref);
    }
}
