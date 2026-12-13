#pragma once
// Samo za zasebnu Windows dijagnosticku izgradnju P07_CPU_LOAD.
#ifndef NOMINMAX
#define NOMINMAX
#endif
#include <windows.h>
#include <chrono>
#include <iomanip>
#include <iostream>
#include <stdexcept>
#include <vector>

namespace p07::load {
inline double cpu_ms(bool process) {
    FILETIME create{}, exit{}, kernel{}, user{};
    BOOL ok = process ? GetProcessTimes(GetCurrentProcess(), &create, &exit, &kernel, &user)
                      : GetThreadTimes(GetCurrentThread(), &create, &exit, &kernel, &user);
    if (!ok) return -1;
    auto ticks = [](FILETIME t) { return (static_cast<unsigned long long>(t.dwHighDateTime)<<32) | t.dwLowDateTime; };
    return (ticks(kernel)+ticks(user))/10000.0;
}

struct alignas(64) Worker {
    DWORD id = 0;
    long long queries = 0, hits = 0;
    double first = -1, last = -1;
    bool changed = false;
};
struct Sample {
    std::vector<Worker> workers;
    explicit Sample(int n): workers(n) {}
    void enter(int w) {
        auto& r = workers[w];
        if (!r.id) {
            r.id = GetCurrentThreadId();
            r.first = cpu_ms(false);
        } else if (r.id != GetCurrentThreadId()) r.changed = true;
    }
};
inline Sample* current = nullptr;

// Uzorak pokriva uzastopne prolaze jedne vec zagrijane grupe.
// Ispis i provjera rezultata ostaju izvan mjerenog intervala.
template<class Run>
void measure(int group, int team, int count, int repeats, bool serial, Run run, long long hits) {
    Sample sample(team);
    current = &sample;
    auto start = std::chrono::steady_clock::now();
    const double before = cpu_ms(true);
    if (serial) sample.enter(0);
    for (int k=0; k<repeats; ++k) {
        if (run()!=team) throw std::runtime_error("Promjena velicine tima");
    }
    if (serial) {
        auto& w=sample.workers[0];
        w.last=cpu_ms(false);
        w.queries=1LL*count*repeats;
        w.hits=hits*repeats;
    }
    const double after=cpu_ms(true);
    auto wall=std::chrono::duration<double,std::milli>(std::chrono::steady_clock::now()-start).count();
    current=nullptr;
    if (before<0 || after<=before || wall<=0) throw std::runtime_error("CPU vrijeme nije dostupno");
    long long total=0, found=0;
    for (int i=0;i<team;++i) {
        const auto& r=sample.workers[i];
        if (r.changed || r.first<0 || r.last<r.first) throw std::runtime_error("Promjena OS niti ili greska sata");
        total+=r.queries;
        found+=r.hits;
        std::cerr << std::setprecision(12) << "load," << group+1 << ',' << team << ',' << i << ','
                  << repeats << ',' << wall << ',' << after-before << ',' << r.last-r.first
                  << ',' << r.queries << ',' << r.hits << '\n';
    }
    if (total!=1LL*count*repeats || found!=hits*repeats) throw std::runtime_error("Pogresan broj upita ili pogodaka");
}
}
