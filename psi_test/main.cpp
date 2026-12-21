#include "core.h"
int main(int argc, char **argv) {
    omp_set_dynamic(0);
    _putenv_s("PARLAY_NUM_THREADS", "1");
    double target = argc > 1 ? stod(argv[1]) : 330;
    vector<Point> pts;
    auto in = input(pts);
    Run seq{"serial", 1}, direct{"direct", P}, bucket{"buckets", P};
    Tree a, b;
    seq.build = build(a, in, 1);
    double t = now();
    Index fast(a);
    seq.pack = now() - t;
    BulkIdIndex<Tree> old(a);
    Rows ref(M), x(M), y(M);
    auto q0 = makeq(0);
    Run test{"test", 1};
    batch(fast, test, q0, ref, 0);
    batch(old, test, q0, x, 0);
    if (x != ref)
        return 2;
    for (int i = 0; i < 64; ++i) {
        vector<int> check;
        for (auto &p : pts)
            if (unutra(p.x, p.y, q0[i]))
                check.push_back(p.id);
        sort(x[i].begin(), x[i].end());
        if (check != x[i])
            return 3;
    }
    vector<Rect> edges = {{0, 0, 1, 1},       {0, 0, 0, 0},
                          {-1, -1, 0.5, 0.5}, {0, 0.5, 1, 0.5},
                          {0.8, 0, 0.2, 1},   {pts[0].x, pts[0].y, pts[0].x, pts[0].y}};
    for (auto r : edges) {
        vector<int> check, got;
        fast.query(r, ispravan(r), got);
        for (auto &p : pts)
            if (unutra(p.x, p.y, r))
                check.push_back(p.id);
        sort(got.begin(), got.end());
        if (check != got)
            return 4;
    }
    puts("Validation OK");
    fflush(stdout);
    ofstream("times.csv") << "mode,threads,groups,build_s,pack_s,prep_s,query_s,total_s,checksum\n";
    ofstream("workers.csv") << "mode,thread,work,wait,queries,hits\n";
    vector<uint64_t> hashes;
    uint64_t sum = 0;
    do {
        auto q = makeq(int(hashes.size()));
        batch(fast, seq, q, ref, 0);
        hashes.push_back(fingerprint(ref));
        sum += hashes.back();
        if (hashes.size() % 50 == 0 || hashes.size() == 1) {
            printf("serial %zu %.3f\n", hashes.size(), seq.query);
            fflush(stdout);
        }
    } while (seq.query < target);
    int groups = int(hashes.size());
    save(seq, groups, sum);
    direct.build = bucket.build = build(b, in, P);
    t = now();
    Index par(b);
    direct.pack = bucket.pack = now() - t;
    ofstream tune("tune.csv");
    tune << "trial,side,prep_s,query_s\n";
    int sides[] = {0, 16, 32, 64, 128, 256};
    double best = 1e30;
    int choice = 64;
    vector<vector<double>> samples(6);
    mt19937 rng(42);
    for (int rep = 0; rep < 7; rep++) {
        auto q = makeq(100000 + rep);
        vector<int> order = {0, 1, 2, 3, 4, 5};
        shuffle(order.begin(), order.end(), rng);
        for (int k : order) {
            Run v{"tune", P};
            batch(par, v, q, x, sides[k]);
            tune << rep << "," << sides[k] << "," << v.prep << "," << v.query << "\n";
            samples[k].push_back(v.prep + v.query);
        }
    }
    for (int k = 1; k < 6; ++k) {
        sort(samples[k].begin(), samples[k].end());
        if (samples[k][3] < best) {
            best = samples[k][3];
            choice = sides[k];
        }
    }
    tune.close();
    ofstream("side.txt") << choice;
    batch(par, test, q0, x, 0);
    batch(par, test, q0, y, choice);
    for (int g = 0; g < groups; g++) {
        auto q = makeq(g);
        for (int j = 0; j < 2; ++j) {
            if ((g + j) % 2)
                batch(par, bucket, q, y, choice);
            else
                batch(par, direct, q, x, 0);
        }
        if (x != y || fingerprint(x) != hashes[g])
            return 5;
        if (g % 25 == 0) {
            printf("parallel %d/%d %.3f %.3f\n", g + 1, groups, direct.query, bucket.query);
            fflush(stdout);
        }
    }
    save(direct, groups, sum);
    save(bucket, groups, sum);
    puts("OK");
}
