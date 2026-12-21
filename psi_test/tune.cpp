#include "core.h"
#include "parallel_output.h"
using Small = seq_experiment::Tree<0, 0, 16>;
using Large = seq_experiment::Tree<0, 0, 64>;
struct Candidate {
    int leaf, side, chunk, slices;
};
vector<Rect> queries(int seed) {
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
    Small s;
    Tree t;
    Large l;
    s.build(parlay::make_slice(a));
    t.build(parlay::make_slice(a));
    l.build(parlay::make_slice(a));
    PsiAligned<Small> a16(s);
    PsiAligned<Tree> a32(t);
    PsiAligned<Large> a64(l);
    PsiStream<Tree> old(t);
    BulkIdIndex<Small> r16(s);
    BulkIdIndex<Tree> r32(t);
    BulkIdIndex<Large> r64(l);
    Occupancy grid(pts);
    RollingOutput prev;
    ParallelOutput out;
    Rows ref(cfg.M);
    mt19937 rng(481);
    ofstream tuning("pilot.csv");
    tuning << "rep,leaf,side,chunk,slices,n,ms\n";
    auto run = [&](const vector<Rect> &q, Candidate p, int n, ParallelOutput &result) {
        Layout layout{p.side, p.chunk, p.slices};
        double t0 = now();
        if (p.leaf == 16)
            result.process(a16, grid, q, n, layout);
        else if (p.leaf == 32)
            result.process(a32, grid, q, n, layout);
        else if (p.leaf == 64)
            result.process(a64, grid, q, n, layout);
        else
            result.process(old, grid, q, n, layout);
        return (now() - t0) * 1000;
    };
    vector<Candidate> tests;
    for (int leaf : {16, 32, 64, 0})
        for (int side : {8, 16, 32})
            tests.push_back({leaf, side, 16, 8});
    auto tune = [&](int seed) {
        vector<vector<double>> scores(tests.size());
        vector<int> order;
        for (int i = 0; i < int(tests.size()); ++i)
            order.push_back(i);
        for (int rep = -1; rep < 5; ++rep) {
            auto q = queries(seed + rep);
            shuffle(order.begin(), order.end(), rng);
            for (int i : order) {
                auto p = tests[i];
                double sum = 0;
                for (int n : {4, 8}) {
                    double ms = run(q, p, n, out);
                    sum += ms;
                    tuning << rep << "," << p.leaf << "," << p.side << "," << p.chunk << ","
                           << p.slices << "," << n << "," << ms << "\n";
                    if (rep == -1 && n == 4) {
                        if (p.leaf == 16)
                            reference_rows(r16, q, ref);
                        else if (p.leaf == 64)
                            reference_rows(r64, q, ref);
                        else
                            reference_rows(r32, q, ref);
                        verify(out, ref);
                    }
                }
                if (rep >= 0)
                    scores[i].push_back(sum);
            }
        }
        double best = 1e9;
        Candidate choice{};
        for (int i : order) {
            auto &v = scores[i];
            sort(v.begin(), v.end());
            if (v[2] < best) {
                best = v[2];
                choice = tests[i];
            }
        }
        cout << choice.leaf << " " << choice.side << " " << choice.chunk << " " << choice.slices
             << endl;
        return choice;
    };
    auto first = tune(20000);
    tests.clear();
    for (int chunk : {4, 16, 32, 64})
        for (int slices : {4, 8, 16})
            tests.push_back({first.leaf, first.side, chunk, slices});
    auto best = tune(21000);
    tuning.close();
    ofstream("chosen.txt") << best.leaf << " " << best.side << " " << best.chunk << " "
                           << best.slices << endl;
    ofstream data("final.csv");
    data << "input,rep,mode,n,ms\n";
    Rows prevRef(cfg.M);
    vector<pair<int, int>> order;
    for (int n : {1, 2, 4, 8, 16})
        for (int m : {0, 1, 2})
            order.emplace_back(n, m);
    for (int type : {1, 0})
        for (int rep = -1; rep < 11; ++rep) {
            auto q = type ? queries(31000 + rep) : original;
            if (type || rep == -1) {
                reference_rows(r32, q, prevRef);
                if (best.leaf == 16)
                    reference_rows(r16, q, ref);
                else if (best.leaf == 64)
                    reference_rows(r64, q, ref);
            }
            shuffle(order.begin(), order.end(), rng);
            for (auto [n, m] : order) {
                double ms = 0;
                if (!m) {
                    double t0 = now();
                    prev.plan(grid, q);
                    prev.run(old, q, n);
                    ms = (now() - t0) * 1000;
                    verify(prev, prevRef);
                } else {
                    ParallelOutput fresh;
                    auto &target = m == 1 ? out : fresh;
                    ms = run(q, best, n, target);
                    verify(target, (best.leaf == 16 || best.leaf == 64) ? ref : prevRef);
                }
                data << type << "," << rep << "," << m << "," << n << "," << ms << endl;
            }
        }
    cout << "OK" << endl;
}
