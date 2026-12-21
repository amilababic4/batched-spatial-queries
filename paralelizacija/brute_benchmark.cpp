#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include "core.h"
#include "benchmark.h"
#include "brute_force.h"

int main(int argc, char **argv) {
    _putenv_s("PARLAY_NUM_THREADS", "1");
    omp_set_dynamic(0);
    auto cores = affinity();
    if (cores.empty())
        return 2;
    Postavke cfg;
    cfg.N = 200000;
    cfg.M = 14000;
    cfg.dist = "clustered";
    cfg.seed = 42;
    cfg.w = 0.1;
    vector<Point> points;
    vector<Rect> q;
    generisi(cfg, points, q);
    double start = now();
    BruteForce scan(points);
    double setup = now() - start;
    Rows output, reference(cfg.M);
    Input input(points.size());
    for (size_t i = 0; i < points.size(); ++i) {
        input[i][0] = points[i].x;
        input[i][1] = points[i].y;
        input[i].aug.id = points[i].id;
    }
    T64 tree;
    tree.build(parlay::make_slice(input));
    BulkIdIndex<T64> index(tree);
    auto prepare = [&](int seed) {
        q = queries(seed);
        reference_rows(index, q, reference);
        for (auto &row : reference)
            sort(row.begin(), row.end());
    };
    auto run = [&](int threads, bool pin, vector<ScanTime> &stats) {
        double begin = now();
        scan.process(q, output, threads, stats,
                     pin ? span<const uintptr_t>(cores) : span<const uintptr_t>());
        return now() - begin;
    };
    if (argc > 1) {
        double target = stod(argv[1]);
        ofstream log("brute_long.csv");
        log.precision(12);
        log << "n,groups,setup,total,thread,work,wait,queries" << endl;
        int groups = 0;
        for (int n : {1, 4}) {
            vector<ScanTime> stats(n);
            double total = 0;
            int g = 0;
            do {
                q = queries(88000 + g % 64);
                total += run(n, true, stats);
                if (g < 64) {
                    reference_rows(index, q, reference);
                    for (auto &row : reference)
                        sort(row.begin(), row.end());
                    verify(output, reference);
                }
                if (++g % 8 == 0)
                    cout << n << " " << g << " " << total << endl;
            } while (n == 1 ? total < target : g < groups);
            groups = g;
            for (int i = 0; i < n; ++i)
                log << n << ',' << g << ',' << setup << ',' << total + setup << ',' << i << ','
                    << stats[i].work << ',' << stats[i].wait << ',' << stats[i].queries << endl;
        }
        return 0;
    }
    vector<pair<int, int>> order;
    for (int n : {1, 2, 4, 8, 12, 16})
        for (int pin : {0, 1})
            order.emplace_back(n, pin);
    mt19937 rng(101);
    ofstream log("brute_scaling.csv");
    log.precision(12);
    log << "rep,pin,n,ms" << endl;
    for (int rep = -1; rep < 21; ++rep) {
        prepare(66000 + rep);
        shuffle(order.begin(), order.end(), rng);
        for (auto [n, pin] : order) {
            vector<ScanTime> stats(n);
            double elapsed = run(n, pin, stats);
            verify(output, reference);
            log << rep << ',' << pin << ',' << n << ',' << elapsed * 1000 << endl;
        }
    }
}
