#include <chrono>
#include <atomic>
#include <cassert>
#include <cstdio>
namespace profile {
struct alignas(64) Times {
    double sum = 0;
};
inline Times workers[4];
inline std::atomic<bool> enabled{false};
inline thread_local int id = -1;
inline thread_local double start = 0;
double clock_s() {
    return std::chrono::duration<double>(std::chrono::steady_clock::now().time_since_epoch())
        .count();
}
void resume(int i) {
    if (!enabled.load())
        return;
    if (id != -1 || i < 0 || i >= 4)
        std::abort();
    id = i;
    start = clock_s();
}
void pause() {
    if (id < 0)
        return;
    workers[id].sum += clock_s() - start;
    id = -1;
}
}
#include "compat/profile_scheduler.h"
#include "core.h"
int main() {
    _putenv_s("PARLAY_NUM_THREADS", "1");
    vector<Point> pts;
    auto a = input(pts);
    ofstream out("tree_profile.csv");
    out << "rep,thread,tree_work,tree_wait\n";
    out.precision(12);
    for (int rep = 1; rep <= 11; ++rep) {
        Tree t;
        for (auto &w : profile::workers)
            w.sum = 0;
        double wall = 0;
        parlay::execute_with_scheduler(4, [&] {
            if (parlay::num_workers() != 4)
                abort();
            double t0 = now();
            profile::enabled = true;
            profile::resume(0);
            t.build(parlay::make_slice(a));
            profile::pause();
            profile::enabled = false;
            wall = now() - t0;
        });
        for (int i = 0; i < 4; ++i) {
            double work = profile::workers[i].sum;
            if (work < 0 || work > wall)
                abort();
            out << rep << "," << i << "," << work << "," << wall - work << "\n";
        }
    }
}
