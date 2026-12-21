#define PARLAY_ELASTIC_PARALLELISM 0
#include "core.h"
int main() {
    _putenv_s("PARLAY_NUM_THREADS", "1");
    vector<Point> pts;
    auto a = input(pts);
    ofstream file("pool.csv");
    file << "rep,threads,build_s\n";
    auto q = makeq(970000);
    vector<vector<int>> expected(64);
    for (int k = 0; k < 64; ++k)
        for (auto &p : pts)
            if (unutra(p.x, p.y, q[k]))
                expected[k].push_back(p.id);
    vector<int> order = {1, 2, 4, 8};
    mt19937 rng(50);
    for (int rep = 1; rep <= 11; ++rep) {
        shuffle(order.begin(), order.end(), rng);
        for (int n : order) {
            Tree t;
            double elapsed = build(t, a, n);
            Index idx(t);
            vector<int> out;
            for (int k = 0; k < 64; ++k) {
                idx.query(q[k], true, out);
                sort(out.begin(), out.end());
                if (out != expected[k])
                    return 10;
            }
            file << rep << "," << n << "," << elapsed << "\n";
        }
    }
}
