#define P07_CONTROL
#include "core.h"
int main() {
    _putenv_s("PARLAY_NUM_THREADS", "1");
    omp_set_dynamic(0);
    vector<Point> pts;
    auto a = input(pts);
    ofstream out("builds.csv");
    out << "rep,serial_s,parallel_s\n";
    out.precision(12);
    auto q = makeq(900000);
    Rows x(M), y(M);
    for (int rep = 1; rep <= 11; ++rep) {
        Tree t, u;
        double s, p;
        if (rep % 2) {
            s = build(t, a, 1);
            p = build(u, a, 4);
        } else {
            p = build(u, a, 4);
            s = build(t, a, 1);
        }
        if (t.get_root()->size != N || u.get_root()->size != N)
            return 6;
        Index i(t), j(u);
        for (int k = 0; k < 128; k++) {
            i.query(q[k], true, x[k]);
            j.query(q[k], true, y[k]);
            sort(x[k].begin(), x[k].end());
            sort(y[k].begin(), y[k].end());
            if (x[k] != y[k])
                return 7;
        }
        out << rep << "," << s << "," << p << "\n";
    }
    out.close();
    Tree t;
    build(t, a, 1);
    Index opt(t);
    BulkIdIndex<Tree> base(t);
    int side = 0;
    if (!(ifstream("side.txt") >> side) || side < 1)
        return 8;
    ofstream result("paired.csv");
    result << "rep,variant,threads,side,prep_s,query_s,total_s\n";
    mt19937 rng(134);
    Run first{"warm", 1};
    batch(opt, first, q, x, 0);
    batch(base, first, q, y, 0);
    vector<int> order = {0, 1, 2, 3, 4, 5, 6, 7, 8, 9};
    for (int rep = 1; rep <= 15; ++rep) {
        q = makeq(900000 + rep);
        shuffle(order.begin(), order.end(), rng);
        batch(base, first, q, y, 0);
        for (int k : order) {
            int threads[] = {1, 1, 4, 4, 2, 2, 8, 8, 4, 1};
            int n = threads[k];

            int b = (k == 3 || k == 5 || k == 7 || k == 9) ? side : 0;

            Run r{"paired", n};
            if (k == 0 || k == 8)
                batch(base, r, q, x, b);
            else
                batch(opt, r, q, x, b);
            if (x != y)
                return 9;
            result << rep << "," << ((k == 0 || k == 8) ? "bulk-ids" : "psi-fast") << "," << n
                   << "," << b << "," << r.prep << "," << r.query << "," << r.query + r.prep
                   << "\n";
        }
    }
}
