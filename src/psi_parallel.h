#pragma once

#include <algorithm>
#include <exception>
#include <thread>
#include <vector>

#include <omp.h>
#ifdef P07_CPU_LOAD
#include "psi_cpu_load.h"
#endif

namespace p07::parallel {

enum class Mode { seq, omp_static, omp_dynamic, omp_guided, threads };

inline int workers_for(Mode mode, int requested, int queries) {
    if (mode == Mode::seq) return 1;
    return std::max(1, std::min(requested, queries));
}

// Svaki radnik ima svoj bafer, a svaki i pripada tacno jednom radniku.
template<class Query>
int for_each_query(Mode mode, int workers, int count, int chunk, const Query& query) {
    if (count == 0) return 0;
    if (mode == Mode::seq) {
        for (int i = 0; i < count; ++i) query(0, i);
        return 1;
    }

    std::vector<std::exception_ptr> errors(workers);
    const auto run_query = [&](int worker, int i) {
        if (errors[worker]) return;
        try {
            query(worker, i);
        } catch (...) {
            // Izuzetak ne smije izaci iz funkcije radnika ni iz OpenMP regije.
            errors[worker] = std::current_exception();
        }
    };

    int actual = workers;
    if (mode == Mode::threads) {
        const auto block = [&](int worker) {
            const int base = count / workers;
            const int extra = count % workers;
            const int first = worker * base + std::min(worker, extra);
            const int end = first + base + (worker < extra);
            for (int i = first; i < end; ++i) run_query(worker, i);
        };
        std::vector<std::jthread> team;
        team.reserve(workers - 1);
        for (int worker = 1; worker < workers; ++worker) team.emplace_back(block, worker);
        block(0);
        // jthread destruktori cekaju zavrsetak svih radnika.
    } else {
        #pragma omp parallel num_threads(workers)
        {
            const int worker = omp_get_thread_num();
#ifdef P07_CPU_LOAD
            if (load::current) load::current->enter(worker);
#endif
            #pragma omp master
            { actual = omp_get_num_threads(); }

            if (mode == Mode::omp_dynamic) {
                #pragma omp for schedule(dynamic, chunk)
                for (int i = 0; i < count; ++i) run_query(worker, i);
            } else if (mode == Mode::omp_guided) {
                #pragma omp for schedule(guided, chunk)
                for (int i = 0; i < count; ++i) run_query(worker, i);
            } else {
                #pragma omp for schedule(static)
                for (int i = 0; i < count; ++i) run_query(worker, i);
            }
#ifdef P07_CPU_LOAD
            if (load::current) load::current->workers[worker].last = load::cpu_ms(false);
#endif
        }
    }

    for (const auto& error : errors) {
        if (error) std::rethrow_exception(error);
    }
    return actual;
}

}  // namespace p07::parallel
