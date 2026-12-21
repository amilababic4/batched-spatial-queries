#include "../paralelizacija/brute_force.h"
#include <charconv>
#include <iostream>
#include <limits>
#include <string_view>

using namespace p07;
using Rows = std::vector<std::vector<int>>;

template <class T> T number(std::string_view text) {
    T value{};
    auto end = text.data() + text.size();
    auto parsed = std::from_chars(text.data(), end, value);
    if (parsed.ec != std::errc{} || parsed.ptr != end)
        throw std::invalid_argument("Neispravan broj");
    return value;
}

void verify(const std::vector<Point> &points, std::span<const Rect> queries, const Rows &rows) {
    if (queries.size() != rows.size())
        throw std::runtime_error("Broj rezultata");
    std::vector<int> expected;
    for (size_t i = 0; i < queries.size(); ++i) {
        expected.clear();
        if (ispravan(queries[i])) {
            for (auto point : points)
                if (unutra(point.x, point.y, queries[i]))
                    expected.push_back(point.id);
        }
        if (expected != rows[i])
            throw std::runtime_error("Razliciti ID-jevi");
    }
}

void testEdges() {
    double nan = std::numeric_limits<double>::quiet_NaN();
    std::vector<Rect> queries{{0, 0, 1, 1}, {1, 1, 1, 1},   {0, 0, 0, 1}, {.5, .5, .5, .5},
                              {1, 0, 0, 1}, {0, nan, 1, 1}, {2, 2, 3, 3}};
    std::vector<Point> points{{0, 0, 10},  {.5, .5, 5}, {1, 1, 7},    {.5, .5, 5}, {0, 1, 3},
                              {.9, .8, 2}, {1, 0, 4},   {.5, .5, 12}, {0, 0, 13}};
    Rows rows;
    for (int n : {1, 4}) {
        std::vector<ScanTime> times(n);
        auto sample = points;
        do {
            BruteForce scan(sample);
            scan.process(queries, rows, n, times);
            verify(sample, queries, rows);
            if (sample.empty())
                break;
            sample.pop_back();
        } while (true);
        BruteForce(points).process({}, rows, n, times);
        if (!rows.empty())
            throw std::runtime_error("Prazan ulaz");
    }
    std::cout << "OK: rubni slucajevi\n";
}

int main(int argc, char **argv) try {
    Postavke cfg;
    int threads = 4, groups = 1;
    bool check = true, stats = false;
    omp_set_dynamic(0);
    for (int i = 1; i < argc; ++i) {
        std::string_view flag = argv[i];
        if (flag == "--self-test") {
            testEdges();
            return 0;
        }
        if (flag == "--help") {
            std::cout << "brute_parallel [--n N] [--m M] [--groups B] [--threads T] [--w W] "
                         "[--seed S] [--dist uniform|clustered] [--no-check] [--thread-stats] "
                         "[--self-test]\n";
            return 0;
        }
        if (flag == "--no-check") {
            check = false;
            continue;
        }
        if (flag == "--thread-stats") {
            stats = true;
            continue;
        }
        if (++i == argc)
            throw std::invalid_argument("Nedostaje vrijednost");
        std::string_view value = argv[i];
        if (flag == "--threads")
            threads = number<int>(value);
        else if (flag == "--groups")
            groups = number<int>(value);
        else if (flag == "--n")
            cfg.N = number<int>(value);
        else if (flag == "--m")
            cfg.M = number<int>(value);
        else if (flag == "--w")
            cfg.w = number<double>(value);
        else if (flag == "--seed")
            cfg.seed = number<unsigned long long>(value);
        else if (flag == "--dist")
            cfg.dist = value;
        else
            throw std::invalid_argument("Nepoznat argument");
    }
    if (threads < 1 || threads > 64 || groups < 1 || cfg.N < 0 || cfg.M < 0 ||
        cfg.M > INT_MAX / groups || !(cfg.w >= 0 && cfg.w <= 1) ||
        (cfg.dist != "uniform" && cfg.dist != "clustered"))
        throw std::invalid_argument("Neispravne postavke");

    int batchSize = cfg.M;
    cfg.M *= groups;
    std::vector<Point> points;
    std::vector<Rect> queries;
    generisi(cfg, points, queries);
    std::vector<ScanTime> times(threads);
    Rows rows;
    double start = omp_get_wtime();
    BruteForce scan(points);
    double setup = omp_get_wtime() - start;
    double elapsed = 0;
    std::uint64_t hits = 0, checksum = 0;
    for (int group = 0; group < groups; ++group) {
        size_t offset = size_t(group) * batchSize;
        auto batch = std::span<const Rect>(queries).subspan(offset, batchSize);
        start = omp_get_wtime();
        scan.process(batch, rows, threads, times);
        elapsed += omp_get_wtime() - start;
        if (check)
            verify(points, batch, rows);
        for (size_t i = 0; i < rows.size(); ++i) {
            hits += rows[i].size();
            for (int id : rows[i])
                checksum += std::uint64_t(id) * (offset + i + 1);
        }
    }
    std::cout << "threads=" << threads << " checks=" << std::uint64_t(cfg.N) * cfg.M
              << " setup_ms=" << setup * 1000 << " query_ms=" << elapsed * 1000 << " hits=" << hits
              << " checksum=" << checksum << '\n';
    if (stats) {
        for (int i = 0; i < threads; ++i)
            std::cout << "thread=" << i << " queries=" << times[i].queries
                      << " work_s=" << times[i].work << " wait_s=" << times[i].wait << '\n';
    }
    if (check)
        std::cout << "OK: svi ID-jevi odgovaraju serijskoj provjeri\n";
    return 0;
} catch (const std::exception &error) {
    std::cerr << error.what() << '\n';
    return 2;
}
