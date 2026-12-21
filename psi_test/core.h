#include <array>
#include <iostream>
#include <chrono>
#include <omp.h>
#include <fstream>
#include "psi_seq_experiments.h"
#include "psi_bulk_ids.h"
#include "psi_fast.h"
using namespace std;
using namespace p07;
using Clock = chrono::steady_clock;
using Tree = seq_experiment::Tree<>;
using Input = parlay::sequence<seq_experiment::Point>;
using Index = PsiFast<Tree>;
double now() { return chrono::duration<double>(Clock::now().time_since_epoch()).count(); }
constexpr int N = 524288, M = 32768, P = 4;
struct alignas(64) Stat {
    double work = 0, wait = 0;
    long long queries = 0, hits = 0;
};
struct Run {
    const char *name;
    int n;
    double build = 0, prep = 0, query = 0, pack = 0;
#ifdef P07_CONTROL
    Stat st[8]{};
#else
    Stat st[P]{};
#endif
};
Input input(vector<Point> &pts) {
    Postavke cfg;
    cfg.N = N;
    cfg.M = 0;
    vector<Rect> tmp;
    generisi(cfg, pts, tmp);
    Input a(N);
    for (int i = 0; i < N; i++) {
        a[i][0] = pts[i].x;
        a[i][1] = pts[i].y;
        a[i].aug.id = pts[i].id;
    }
    return a;
}
double build(Tree &t, Input &a, int n) {
    double start = now();
    parlay::execute_with_scheduler(n, [&] {
        if (parlay::num_workers() != n)
            throw runtime_error("Parlay team");
        t.build(parlay::make_slice(a));
    });
    return now() - start;
}
using Rows = vector<vector<int>>;
vector<Rect> makeq(int g) {
    mt19937_64 rng(1000 + g);
    uniform_real_distribution<double> u(0, 1);
    vector<Rect> q(M);
    for (auto &r : q) {
        double x = u(rng), y = u(rng);
        r = {clamp01(x - .01), clamp01(y - .01), clamp01(x + .01), clamp01(y + .01)};
    }
    return q;
}
template <class T> void batch(const T &kd, Run &r, const vector<Rect> &q, Rows &out, int B) {
    bool bucket = B != 0;
    double t = now();
    vector<int> order;
    if (bucket) {
        order.resize(M);
        vector<int> off(B * B + 1);
        auto key = [B](const Rect &a) {
            return min(B - 1, int((a.ymin + a.ymax) * B / 2)) * B +
                   min(B - 1, int((a.xmin + a.xmax) * B / 2));
        };
        for (auto &a : q)
            ++off[key(a) + 1];
        for (int i = 1; i <= B * B; ++i)
            off[i] += off[i - 1];
        for (int i = 0; i < M; ++i)
            order[off[key(q[i])]++] = i;
    }
    double start = now();
    r.prep += start - t;
    int n = r.n;
#pragma omp parallel num_threads(n) if (n > 1)
    {
        int id = omp_get_thread_num();
        if (omp_get_num_threads() != n)
            abort();
        long long hits = 0;
#pragma omp barrier
        double a = now();
        for (int k = id * (M / n); k < (id + 1) * (M / n); ++k) {
            int i = bucket ? order[k] : k;
            out[i].clear();
            kd.query(q[i], true, out[i]);
            hits += out[i].size();
        }
        double b = now();
#pragma omp barrier
        double c = now();
        auto &s = r.st[id];
        s.work += b - a;
        s.wait += c - b;
        s.queries += M / n;
        s.hits += hits;
    }
    r.query += now() - start;
}
void save(const Run &r, int groups, uint64_t sum) {
    ofstream f("times.csv", ios::app);
    f.precision(12);
    f << r.name << "," << r.n << "," << groups << "," << r.build << "," << r.pack << "," << r.prep
      << "," << r.query << "," << r.build + r.pack + r.prep + r.query << "," << sum << "\n";
    ofstream g("workers.csv", ios::app);
    g.precision(12);
    for (int i = 0; i < r.n; ++i) {
        auto &s = r.st[i];
        g << r.name << "," << i << "," << s.work << "," << s.wait << "," << s.queries << ","
          << s.hits << "\n";
    }
}
uint64_t fingerprint(const Rows &out) {
    uint64_t sum = 0;
    for (auto &row : out) {
        uint64_t a = 0;
        for (int id : row)
            a += (uint64_t(id) + 1) * (uint64_t(id) + 1234567);
        sum = sum * 1000003 + a + row.size();
    }
    return sum;
}
