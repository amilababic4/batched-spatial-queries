#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include "core.h"
#include "parallel_output.h"
#include <random>
using T64 = seq_experiment::Tree<0, 0, 64>;
vector<DWORD_PTR> affinity() {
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
    auto cores = affinity();
    T64 t;
    t.build(parlay::make_slice(a));
    PsiAligned<T64> idx(t);
    BulkIdIndex<T64> reference(t);
    Occupancy grid(pts);
    ParallelOutput out;
    Rows ref(cfg.M);
    vector<pair<int, int>> order;
    for (int n : {1, 2, 4, 8})
        for (int pin : {0, 1})
            if (!pin || cores.size() >= n)
                order.emplace_back(n, pin);
    mt19937 rng(101);
    ofstream f("affinity.csv");
    f << "rep,pin,n,ms\n";
    for (int rep = -1; rep < 21; ++rep) {
        auto q = queries(66000 + rep);
        reference_rows(reference, q, ref);
        shuffle(order.begin(), order.end(), rng);
        for (auto [n, pin] : order) {
            DWORD_PTR previous[8]{};
            double start = now();
            if (pin) {
#pragma omp parallel num_threads(n)
                {
                    int i = omp_get_thread_num();
                    previous[i] = SetThreadAffinityMask(GetCurrentThread(), cores[i]);
                    if (!previous[i])
                        abort();
                }
            }
            out.process(idx, grid, q, n, {8, 64, 4});
            if (pin) {
#pragma omp parallel num_threads(n)
                {
                    if (!SetThreadAffinityMask(GetCurrentThread(), previous[omp_get_thread_num()]))
                        abort();
                }
            }
            double elapsed = 1000 * (now() - start);
            verify(out, ref);
            f << rep << "," << pin << "," << n << "," << elapsed << endl;
        }
    }
}
