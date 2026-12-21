#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include "core.h"
#include "measured.h"
#include "benchmark.h"

int main(int argc, char **argv) {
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
    double target = argc > 1 ? stod(argv[1]) : 330;
    double t0 = now();
    T64 t;
    t.build(parlay::make_slice(a));
    double t1 = now();
    PsiAligned<T64> idx(t);
    Occupancy grid(pts);
    double setup = now() - t0;
    BulkIdIndex<T64> reference(t);
    constexpr int batchCount = 64;
    vector<vector<Rect>> batches;
    for (int i = 0; i < batchCount; ++i)
        batches.push_back(queries(88000 + i));
    Rows ref(cfg.M);
    ofstream times("long.csv"), threads("long_threads.csv");
    times << "mode,n,groups,tree_s,setup_s,prep_s,batch_s,total_s\n";
    threads << "mode,thread,work_s,wait_s,jobs\n";
    times.precision(12);
    threads.precision(12);
    struct Run {
        const char *label;
        int n;
        bool grouped;
        MeasuredOutput out;
        WorkerTime w[4]{};
        double prep = 0, wall = 0;
    };
    Run seq{"serial", 1, false}, direct{"direct", 4, false}, bins{"buckets", 4, true};
    auto processBatch = [&](Run &runData, int j) {
        double start = now();
        runData.out.process(idx, grid, batches[j], runData.n, {8, 64, 4}, cores.data(),
                            cores.size(), runData.grouped, runData.w, runData.prep);
        runData.wall += now() - start;
    };
    auto save = [&](Run &runData, int groups) {
        times << runData.label << "," << runData.n << "," << groups << "," << t1 - t0 << ","
              << setup << "," << runData.prep << "," << runData.wall << "," << runData.wall + setup
              << endl;
        for (int i = 0; i < runData.n; i++)
            threads << runData.label << "," << i << "," << runData.w[i].work << ","
                    << runData.w[i].wait << "," << runData.w[i].jobs << endl;
    };
    int groups = 0;
    do {
        int j = groups % batchCount;
        processBatch(seq, j);
        if (groups < batchCount) {
            reference_rows(reference, batches[j], ref);
            verify(seq.out, ref);
        }
        ++groups;
        if (groups % 256 == 0)
            cout << "serial " << groups << " " << seq.wall << endl;
    } while (seq.wall < target || groups < batchCount);
    save(seq, groups);
    for (int g = 0; g < groups; g++) {
        int j = g % batchCount;
        if (g % 2) {
            processBatch(bins, j);
            processBatch(direct, j);
        } else {
            processBatch(direct, j);
            processBatch(bins, j);
        }
        if (g < batchCount) {
            reference_rows(reference, batches[j], ref);
            verify(direct.out, ref);
            verify(bins.out, ref);
        }
        if (g % 256 == 0)
            cout << "parallel " << g << "/" << groups << " " << direct.wall << " " << bins.wall
                 << endl;
    }
    save(direct, groups);
    save(bins, groups);
    cout << "OK" << endl;
}
