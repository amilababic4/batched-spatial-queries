
#include <algorithm>
#include <charconv>
#include <chrono>
#include <cmath>
#include <cstdint>
#include <iomanip>
#include <iostream>
#include <limits>
#include <memory>
#include <stdexcept>
#include <string>
#include <string_view>
#include <utility>
#include <vector>

#include "psi_seq_experiments.h"
#include "psi_bulk_ids.h"
#include "psi_grid_ids.h"

#ifdef P07_PARALLEL_BATCH
#include "psi_parallel.h"
#include "../paralelizacija/buckets.h"
namespace parallel = p07::parallel;
#endif

namespace {

namespace experiment = p07::seq_experiment;
using Clock = std::chrono::steady_clock;
using Rows = std::vector<std::vector<int>>;

struct Settings {
    p07::Postavke input;
    experiment::Options options;
    std::string_view variant = "baseline";
    std::string_view tree = "default";
    int groups = 1;
    int profile_repeats = 1;
    bool rebuild = false;
    bool check = true;
    bool csv = false;
    bool diagnostics = false;
#ifdef P07_PARALLEL_BATCH
    parallel::Mode mode = parallel::Mode::seq;
    std::string_view mode_name = "seq";
    int threads = 1;
    int chunk = 16;
    bool thread_stats = false;
#endif
    int grid_side = 128;
};

struct Measurement {
    double prep_ms = 0;
    double build_ms = 0;
    double first_ms = 0;
    double remaining_ms = 0;
    double total_ms = 0;
    int builds = 0;
#ifdef P07_PARALLEL_BATCH
    int actual_threads = 0;
#endif
    std::uint64_t hits = 0;
    std::uint64_t checksum = 0;
    std::string_view verified = "skipped";
    experiment::Stats stats;
};

double milliseconds(Clock::time_point start, Clock::time_point finish = Clock::now()) {
    return std::chrono::duration<double, std::milli>(finish - start).count();
}

template<class Number>
Number number(std::string_view value, std::string_view flag) {
    Number result{};
    const auto parsed = std::from_chars(value.data(), value.data() + value.size(), result);
    if (parsed.ec != std::errc{} || parsed.ptr != value.data() + value.size()) {
        throw std::invalid_argument(std::string(flag) + " ima neispravnu vrijednost");
    }
    return result;
}

bool tree_name(std::string_view value) {
    return value == "default" || value == "rotate" || value == "spatial" ||
           value == "leaf16" || value == "leaf64";
}

Settings parse(int argc, char** argv) {
    Settings settings;
    bool explicit_tree = false;
#ifdef P07_PARALLEL_BATCH
#ifndef P07_CPU_LOAD
    settings.mode = parallel::Mode::omp_dynamic;
    settings.mode_name = "omp-dynamic";
    settings.threads = 4;
    settings.chunk = 64;
#endif
    bool explicit_variant = false;
#endif
    for (int i = 1; i < argc; ++i) {
        const std::string_view flag = argv[i];
#ifdef P07_PARALLEL_BATCH
        if (flag == "--variant") explicit_variant = true;
#endif
#ifdef P07_PARALLEL_BATCH
        if (flag == "--thread-stats") {
            settings.thread_stats = true;
            continue;
        }
#endif
        if (flag == "--no-check") {
            settings.check = false;
            continue;
        }
        if (flag == "--diagnostics") {
            settings.diagnostics = true;
            continue;
        }
        if (i + 1 == argc) throw std::invalid_argument("Nedostaje vrijednost za " + std::string(flag));
        const std::string_view value = argv[++i];
        if (flag == "--n") settings.input.N = number<int>(value, flag);
        else if (flag == "--m") settings.input.M = number<int>(value, flag);
        else if (flag == "--groups") settings.groups = number<int>(value, flag);
        else if (flag == "--w") settings.input.w = number<double>(value, flag);
        else if (flag == "--seed") settings.input.seed = number<unsigned long long>(value, flag);
        else if (flag == "--dist") settings.input.dist = value;
        else if (flag == "--capacity") settings.options.initial_capacity = number<std::size_t>(value, flag);
        else if (flag == "--variant") settings.variant = value;
        else if (flag == "--tree") {
            if (!tree_name(value)) throw std::invalid_argument("Nepoznata postavka stabla");
            settings.tree = value;
            explicit_tree = true;
        } else if (flag == "--growth") {
            if (value != "2" && value != "1.5") throw std::invalid_argument("--growth prihvata 2 ili 1.5");
            settings.options.grow_by_half = value == "1.5";
        } else if (flag == "--tree-life") {
            if (value != "reuse" && value != "rebuild") {
                throw std::invalid_argument("--tree-life prihvata reuse ili rebuild");
            }
            settings.rebuild = value == "rebuild";
        } else if (flag == "--format") {
            if (value != "csv" && value != "text") throw std::invalid_argument("--format prihvata csv ili text");
            settings.csv = value == "csv";
        } else if (flag == "--grid-size") settings.grid_side = number<int>(value, flag);
        else if (flag == "--profile-repeats") settings.profile_repeats = number<int>(value, flag);
#ifdef P07_PARALLEL_BATCH
        else if (flag == "--threads") settings.threads = number<int>(value, flag);
        else if (flag == "--chunk") settings.chunk = number<int>(value, flag);
        else if (flag == "--mode") {
            settings.mode_name = value;
            if (value == "seq") settings.mode = parallel::Mode::seq;
            else if (value == "omp-static") settings.mode = parallel::Mode::omp_static;
            else if (value == "omp-guided") settings.mode = parallel::Mode::omp_guided;
            else if (value == "omp-dynamic") settings.mode = parallel::Mode::omp_dynamic;
            else if (value == "threads") settings.mode = parallel::Mode::threads;
            else throw std::invalid_argument("Nepoznat nacin rasporedjivanja");
        }
#endif
        else throw std::invalid_argument("Nepoznat argument " + std::string(flag));
    }

#ifdef P07_PARALLEL_BATCH
#ifndef P07_CPU_LOAD
    if (settings.mode == parallel::Mode::omp_dynamic &&
        ((!explicit_variant && !explicit_tree) || settings.variant == "bulk-local" ||
         settings.variant == "bulk-local-simd")) settings.variant = "buckets";
#endif
    if (settings.variant == "buckets") {
        if (settings.mode != parallel::Mode::omp_dynamic || settings.threads > 64 ||
            (explicit_tree && settings.tree != "leaf64"))
            throw std::invalid_argument("buckets: omp-dynamic, leaf64, 1-64 threads");
        settings.tree = "leaf64";
    } else
#endif
    if (settings.variant == "unroll") settings.options.filter = experiment::Filter::unrolled;
    else if (settings.variant == "avx2") settings.options.filter = experiment::Filter::avx2;
    else if (settings.variant == "fused") settings.options.filter = experiment::Filter::fused;
    else if (settings.variant != "baseline" && settings.variant != "buffer" &&
             settings.variant != "bulk-ids" && settings.variant != "bulk-simd" && settings.variant != "bulk-local" &&
             settings.variant != "bulk-local-simd" && settings.variant != "grid-ids") {
        if (!tree_name(settings.variant) || settings.variant == "default") {
            throw std::invalid_argument("Nepoznata varijanta");
        }
        if (!explicit_tree) settings.tree = settings.variant;
    }
    if (settings.input.N < 0 || settings.input.M < 0 || settings.groups < 1 ||
        settings.input.M > std::numeric_limits<int>::max() / settings.groups) {
        throw std::invalid_argument("Neispravan broj tacaka, upita ili grupa");
    }
    if (!std::isfinite(settings.input.w) || settings.input.w < 0 || settings.input.w > 1 ||
        (settings.input.dist != "uniform" && settings.input.dist != "clustered") ||
        settings.options.initial_capacity == 0) {
        throw std::invalid_argument("Neispravna sirina, raspodjela ili kapacitet");
    }
    if (settings.grid_side < 32 || settings.grid_side > 512 ||
        (settings.grid_side & (settings.grid_side - 1)) != 0)
        throw std::invalid_argument("--grid-size mora biti 32, 64, 128, 256 ili 512");
    if (settings.profile_repeats < 1 ||
        (settings.profile_repeats > 1 && (settings.check || settings.rebuild))) {
        throw std::invalid_argument("Profilna ponavljanja zahtijevaju --no-check i --tree-life reuse");
    }
#ifdef P07_PARALLEL_BATCH
    if (settings.threads < 1 || settings.chunk < 1)
        throw std::invalid_argument("Broj niti i velicina bloka moraju biti pozitivni");
    if (settings.diagnostics && settings.mode != parallel::Mode::seq)
        throw std::invalid_argument("--diagnostics koristi samo uz --mode seq");
#endif
    if ((settings.variant == "bulk-ids" || settings.variant == "bulk-simd" || settings.variant == "bulk-local" || settings.variant == "bulk-local-simd" || settings.variant == "grid-ids") && settings.diagnostics)
        throw std::invalid_argument("--diagnostics nije dostupan za bulk i grid varijante");
    return settings;
}

parlay::sequence<experiment::Point> psi_points(const std::vector<p07::Point>& points) {
    parlay::sequence<experiment::Point> converted(points.size());
    for (std::size_t i = 0; i < points.size(); ++i) {
        converted[i][0] = points[i].x;
        converted[i][1] = points[i].y;
        converted[i].aug.id = points[i].id;
    }
    return converted;
}

template<class Tree>
typename Tree::box_type box_for(const p07::Rect& rectangle) {
    typename Tree::box_type box;
    box.first[0] = rectangle.xmin;
    box.first[1] = rectangle.ymin;
    box.second[0] = rectangle.xmax;
    box.second[1] = rectangle.ymax;
    return box;
}

bool verify_ids(const std::vector<p07::Point>& points, const std::vector<p07::Rect>& queries,
                Rows& actual) {
    std::vector<int> expected;
    for (std::size_t i = 0; i < queries.size(); ++i) {
        expected.clear();
        const auto& rectangle = queries[i];
        if (p07::ispravan(rectangle)) {
            for (const auto& p : points) {
                if (p07::unutra(p.x, p.y, rectangle)) expected.push_back(p.id);
            }
        }
        std::sort(expected.begin(), expected.end());
        std::sort(actual[i].begin(), actual[i].end());
        if (actual[i] != expected) {
            std::cerr << "Greska pri provjeri ID-jeva upita " << i + 1 << '\n';
            return false;
        }
    }
    return true;
}

#if defined(P07_PROFILE_MARKERS) && (defined(__GNUC__) || defined(__clang__))
#define P07_PHASE __attribute__((noinline))
#elif defined(P07_PROFILE_MARKERS) && defined(_MSC_VER)
#define P07_PHASE __declspec(noinline)
#else
#define P07_PHASE
#endif

template<class Tree>
P07_PHASE void build_tree(Tree& tree, parlay::sequence<experiment::Point>& points) {

    tree.build(parlay::make_slice(points));
}

template<class Tree>
P07_PHASE void query_group(const Tree* tree, const std::vector<typename Tree::box_type>& boxes,
                          const std::vector<p07::Rect>& queries, const std::vector<unsigned char>& valid,
                          Rows& rows, experiment::QueryRunner& runner, experiment::Stats* stats,
                          std::size_t begin, std::size_t count, const p07::BulkIdIndex<Tree>* bulk,
                          const std::size_t* ordered, const p07::GridIdIndex* grid) {
    for (std::size_t offset = begin; offset < begin + count; ++offset) {
        const auto i = ordered ? ordered[offset] : offset;
        if (grid) grid->query(queries[i], valid[i] != 0, rows[i]);
        else if (bulk) bulk->query(queries[i], valid[i] != 0, rows[i]);
        else runner.query(*tree, boxes[i], queries[i], valid[i] != 0, rows[i], stats);
    }
}

#ifdef P07_PARALLEL_BATCH
template<class Tree>
P07_PHASE int parallel_query_group(const Tree* tree, const std::vector<typename Tree::box_type>& boxes,
                                   const std::vector<p07::Rect>& queries,
                                   const std::vector<unsigned char>& valid, Rows& rows,
                                   std::vector<experiment::QueryRunner>& runners,
                                   const Settings& settings, std::size_t begin, int count,
                                   const p07::BulkIdIndex<Tree>* bulk, const std::size_t* ordered, const p07::GridIdIndex* grid) {
    struct alignas(64) Radnik {
        std::size_t upiti = 0, pogoci = 0;
        double ms = 0;
    };
    std::vector<Radnik> podaci(settings.thread_stats ? runners.size() : 0);
    const int actual = parallel::for_each_query(settings.mode, static_cast<int>(runners.size()), count, settings.chunk,
        [&](int worker, int offset) {
            const auto start = settings.thread_stats ? Clock::now() : Clock::time_point{};
            const auto pos = begin + offset;
            const auto i = ordered ? ordered[pos] : pos;
            if (grid) grid->query(queries[i], valid[i] != 0, rows[i]);
            else if (bulk) bulk->query(queries[i], valid[i] != 0, rows[i]);
            else runners[worker].query(*tree, boxes[i], queries[i], valid[i] != 0, rows[i]);
#ifdef P07_CPU_LOAD
            if (p07::load::current) {
                auto& w = p07::load::current->workers[worker];
                ++w.queries;
                w.hits += rows[i].size();
            }
#endif
            if (settings.thread_stats) {
                auto& r = podaci[worker];
                r.ms += milliseconds(start);
                ++r.upiti;
                r.pogoci += rows[i].size();
            }
        });
    if (settings.thread_stats) {
        for (int w = 0; w < actual; ++w) {
            const auto& r = podaci[w];
            std::cerr << "worker," << begin / count << ',' << actual << ',' << w << ','
                      << r.upiti << ',' << r.pogoci << ',' << r.ms << '\n';
        }
    }
    return actual;
}
#endif


std::uint32_t spread_bits(std::uint32_t value) {
    value = (value | value << 8) & 0x00ff00ff;
    value = (value | value << 4) & 0x0f0f0f0f;
    value = (value | value << 2) & 0x33333333;
    return (value | value << 1) & 0x55555555;
}

P07_PHASE std::vector<std::size_t> sortiraj_upite_po_prostoru(const std::vector<p07::Rect>& queries,
                                               std::size_t group_size) {
    std::vector<std::uint32_t> keys;
    keys.reserve(queries.size());
    for (const auto& r : queries) {

        const auto x = static_cast<std::uint32_t>((r.xmin + r.xmax) * 32767.5);
        const auto y = static_cast<std::uint32_t>((r.ymin + r.ymax) * 32767.5);
        keys.push_back(spread_bits(x) | (spread_bits(y) << 1));
    }

    std::vector<std::size_t> order(queries.size());
    for (std::size_t i = 0; i < order.size(); ++i) order[i] = i;
    for (std::size_t i = 0; i < order.size(); i += group_size) {
        std::sort(order.begin() + i, order.begin() + i + group_size,
                  [&](auto a, auto b) { return keys[a] < keys[b]; });
    }
    return order;
}

template<class Tree>
P07_PHASE std::unique_ptr<p07::BulkIdIndex<Tree>> izgradi_indeks_id(const Tree& tree, bool simd) {
    return std::make_unique<p07::BulkIdIndex<Tree>>(tree, simd);
}

P07_PHASE std::unique_ptr<p07::GridIdIndex> izgradi_grid(
    const std::vector<p07::Point>& points, int side) {
    return std::make_unique<p07::GridIdIndex>(points, side);
}

#undef P07_PHASE

template<class Tree>
Measurement run(const Settings& settings) {
    Measurement result;
    const auto start = Clock::now();
    p07::Postavke input = settings.input;
    input.M *= settings.groups;
    const std::size_t group_size = settings.input.M;
    std::vector<p07::Point> points;
    std::vector<p07::Rect> queries;
    p07::generisi(input, points, queries);
#ifdef P07_PARALLEL_BATCH
    const bool use_buckets = settings.variant == "buckets";
    std::unique_ptr<p07::PsiAligned<Tree>> packed;
    std::unique_ptr<p07::Occupancy> density;
    p07::BucketOutput output;
#else
    constexpr bool use_buckets = false;
#endif
    const bool use_grid = settings.variant == "grid-ids";
    auto converted = use_grid ? parlay::sequence<experiment::Point>{} : psi_points(points);
    std::vector<typename Tree::box_type> boxes;
    std::vector<unsigned char> valid;
    if (!use_buckets) {
        boxes.reserve(queries.size());
        valid.reserve(queries.size());
        for (const auto& rectangle : queries) {
            if (!use_grid) boxes.push_back(box_for<Tree>(rectangle));
            valid.push_back(p07::ispravan(rectangle));
        }
    }
    Rows rows(queries.size());
    const bool use_simd = settings.variant == "bulk-simd" || settings.variant == "bulk-local-simd";
    const bool use_local = use_grid || settings.variant == "bulk-local" || settings.variant == "bulk-local-simd";
    const bool use_bulk = !use_grid && (settings.variant == "bulk-ids" || use_simd || use_local);
    const std::size_t scratch_points = (use_buckets || use_bulk || use_grid) ? 0 : points.size();
    experiment::QueryRunner runner(scratch_points, settings.options);
#ifdef P07_PARALLEL_BATCH
    std::vector<experiment::QueryRunner> runners;
    if (!use_buckets && settings.mode != parallel::Mode::seq) {
        const int workers = parallel::workers_for(settings.mode, settings.threads, settings.input.M);
        runners.reserve(workers);
        runners.push_back(std::move(runner));
        for (int worker = 1; worker < workers; ++worker)
            runners.emplace_back(scratch_points, settings.options);
    }
#endif
    const auto order = use_local ? sortiraj_upite_po_prostoru(queries, group_size) : std::vector<std::size_t>{};
    const auto* ordered = order.empty() ? nullptr : order.data();
    result.prep_ms = milliseconds(start);
    auto* stats = settings.diagnostics ? &result.stats : nullptr;

    std::unique_ptr<Tree> tree;
    std::unique_ptr<p07::BulkIdIndex<Tree>> bulk;
    std::unique_ptr<p07::GridIdIndex> grid;
    const auto process_group = [&](int group, experiment::Stats* active_stats) {
        const std::size_t begin = group * group_size;
#ifdef P07_PARALLEL_BATCH
        if (use_buckets) {
            if (!group_size) return 0;
            std::vector<p07::WorkerTime> workers(settings.thread_stats ? settings.threads : 0);
            auto batch = std::span<const p07::Rect>(queries).subspan(begin, group_size);
            int team = output.process(*packed, *density, batch, settings.threads,
                                      {8, settings.chunk, 4}, nullptr, 0, true,
                                      workers.empty() ? nullptr : workers.data());
            for (std::size_t i = 0; i < group_size; ++i) {
                auto ids = output[i];
                if (ids.empty()) rows[begin+i].clear();
                else rows[begin+i].assign(ids.begin(), ids.end());
            }
            if (settings.thread_stats)
                for (int i=0; i<team; ++i)
                    std::cerr << "group=" << group << " thread=" << i << " work_s=" << workers[i].work
                              << " wait_s=" << workers[i].wait << " jobs=" << workers[i].jobs << '\n';
            return team;
        }
        if (settings.mode != parallel::Mode::seq) {
            return parallel_query_group(tree.get(), boxes, queries, valid, rows, runners, settings,
                                        begin, settings.input.M, bulk.get(), ordered, grid.get());
        }
#endif
        query_group(tree.get(), boxes, queries, valid, rows, runner, active_stats, begin, group_size, bulk.get(), ordered, grid.get());
        return group_size ? 1 : 0;
    };
    for (int group = 0; group < settings.groups; ++group) {
        if (group == 0 || settings.rebuild) {
            const auto build_start = Clock::now();
            if (use_grid) {
                grid = izgradi_grid(points, settings.grid_side);
            } else {
                tree.reset();
                tree = std::make_unique<Tree>();
                build_tree(*tree, converted);
#ifdef P07_PARALLEL_BATCH
                if (use_buckets) {
                    packed = std::make_unique<p07::PsiAligned<Tree>>(*tree);
                    density = std::make_unique<p07::Occupancy>(points);
                }
#endif
                if (use_bulk) bulk = izgradi_indeks_id(*tree, use_simd);
            }
            result.build_ms += milliseconds(build_start);
            ++result.builds;
        }
        const auto query_start = Clock::now();
#ifdef P07_PARALLEL_BATCH
        result.actual_threads = std::max(result.actual_threads, process_group(group, stats));
#else
        process_group(group, stats);
#endif
        const double elapsed = milliseconds(query_start);
        if (group == 0) result.first_ms = elapsed;
        else result.remaining_ms += elapsed;
    }
    result.total_ms = milliseconds(start);

#ifdef P07_CPU_LOAD
    if (settings.rebuild || settings.mode == parallel::Mode::threads || settings.thread_stats ||
        settings.profile_repeats != 1 || !group_size)
        throw std::invalid_argument("CPU mjerenje zahtijeva reuse, seq ili OpenMP, M > 0 i jedan prolaz");
    for (int g=0; g<settings.groups; ++g) {
        long long hits=0;
        for (std::size_t i=0;i<group_size;++i) hits+=rows[g*group_size+i].size();
        p07::load::measure(g, result.actual_threads, settings.input.M, 60,
            settings.mode==parallel::Mode::seq, [&]{return process_group(g,nullptr);}, hits);
    }
#endif

    for (int repeat = 1; repeat < settings.profile_repeats; ++repeat) {
        for (int group = 0; group < settings.groups; ++group) {
            process_group(group, nullptr);
        }
    }
    if (settings.check) result.verified = verify_ids(points, queries, rows) ? "ok" : "failed";
    for (const auto& ids : rows) result.hits += ids.size();
    result.checksum = p07::kontrolni_zbir(rows);
    return result;
}

template<class Tree>
bool verify_edge_cases(experiment::Filter filter) {
    const double nan = std::numeric_limits<double>::quiet_NaN();
    const double near_left = std::nextafter(0.25, 0.0);
    const double near_right = std::nextafter(0.25, 1.0);
    const std::vector<p07::Rect> queries{
        {0.25, 0.25, 0.25, 0.25}, {0, 0, 1, 1}, {0, 1, 0, 1},
        {0.8, 0.8, 0.2, 0.2}, {nan, 0, 1, 1}, {2, 2, 3, 3},
    };
    std::vector<p07::Point> points;
    for (int i = 0; i < 64; ++i) points.push_back({0.25, 0.25, i / 2});
    for (int i = 0; i < 64; ++i) points.push_back({0.75, 0.75, i});
    points.insert(points.end(), {{near_left, 0.25, 70}, {near_right, 0.25, 71}, {0, 1, 72}});
    experiment::Options options;
    options.filter = filter;
    experiment::QueryRunner runner(points.size(), options);
    experiment::Stats stats;
    Rows rows(queries.size());

    const auto query_all = [&](const Tree& tree) {
        for (std::size_t i = 0; i < queries.size(); ++i) {
            const auto& rect = queries[i];
            runner.query(tree, box_for<Tree>(rect), rect, p07::ispravan(rect), rows[i], &stats);
        }
    };
    Tree tree;
    const auto verify_bulk_ids = [&](bool packed) {
        const p07::BulkIdIndex<Tree> bulk(tree, packed);
        for (std::size_t i = 0; i < queries.size(); ++i)
            bulk.query(queries[i], p07::ispravan(queries[i]), rows[i]);
        return verify_ids(points, queries, rows);
    };
    auto input = psi_points(points);
    build_tree(tree, input);
    query_all(tree);
    if (!verify_ids(points, queries, rows)) return false;
    if (filter != experiment::Filter::fused && (stats.expansions < 2 || stats.retries != stats.expansions)) {
        std::cerr << "Nisu provjerena visestruka prosirenja bafera\n";
        return false;
    }

    if (!verify_bulk_ids(false) || !verify_bulk_ids(true)) return false;


    for (auto& p : points) p.x += 5;
    input = psi_points(points);
    build_tree(tree, input);
    query_all(tree);
    return verify_ids(points, queries, rows) && verify_bulk_ids(false) && verify_bulk_ids(true);
}

bool self_test() {
    using experiment::Filter;
    return verify_edge_cases<experiment::Tree<>>(Filter::scalar) &&
           verify_edge_cases<experiment::Tree<>>(Filter::unrolled) &&
           verify_edge_cases<experiment::Tree<>>(Filter::avx2) &&
           verify_edge_cases<experiment::Tree<>>(Filter::fused) &&
           verify_edge_cases<experiment::Tree<1, 0, 32>>(Filter::scalar) &&
           verify_edge_cases<experiment::Tree<0, 1, 32>>(Filter::scalar) &&
           verify_edge_cases<experiment::Tree<0, 0, 16>>(Filter::scalar) &&
           verify_edge_cases<experiment::Tree<0, 0, 64>>(Filter::scalar);
}

bool same_first_group() {
    p07::Postavke input;
    input.N = 20;
    input.M = 8;
    input.dist = "clustered";
    std::vector<p07::Point> first_points, all_points;
    std::vector<p07::Rect> first_queries, all_queries;
    p07::generisi(input, first_points, first_queries);
    input.M *= 7;
    p07::generisi(input, all_points, all_queries);
    return std::equal(first_points.begin(), first_points.end(), all_points.begin(), all_points.end(),
                      [](const auto& a, const auto& b) { return a.x == b.x && a.y == b.y && a.id == b.id; }) &&
           std::equal(first_queries.begin(), first_queries.end(), all_queries.begin(), [](const auto& a, const auto& b) {
               return a.xmin == b.xmin && a.ymin == b.ymin && a.xmax == b.xmax && a.ymax == b.ymax;
           });
}

void output(const Settings& settings, const Measurement& result) {
    const auto& s = settings.input;
    const int queries = s.M * settings.groups;
    const double query_ms = result.first_ms + result.remaining_ms;
    const double us = queries ? 1000 * query_ms / queries : 0;
    const double qps = query_ms > 0 ? 1000 * queries / query_ms : 0;
    const bool avx2 = experiment::avx2_available();
    const char* growth = settings.options.grow_by_half ? "1.5" : "2";
    const char* tree_life = settings.rebuild ? "rebuild" : "reuse";
    if (settings.csv) {
        std::cout << "variant,tree,capacity,growth,tree_life,n,m,groups,dist,w,seed,builds,prep_ms,"
                     "build_ms,first_ms,remaining_ms,query_ms,total_ms,us_per_query,qps,hits,checksum,verified,"
                     "expansions,retries,peak_capacity,candidates,leaf_visits,interior_visits,traversal_ms,"
                     "filter_ms,avx2,profile_repeats"
#ifdef P07_PARALLEL_BATCH
                     ",mode,requested_threads,actual_threads,chunk"
#endif
                  << '\n' << std::setprecision(17) << settings.variant << ',' << settings.tree << ','
                  << settings.options.initial_capacity << ',' << growth << ',' << tree_life << ',' << s.N << ','
                  << s.M << ',' << settings.groups << ',' << s.dist << ',' << s.w << ',' << s.seed << ','
                  << result.builds << ',' << result.prep_ms << ',' << result.build_ms << ',' << result.first_ms
                  << ',' << result.remaining_ms << ',' << query_ms << ',' << result.total_ms << ',' << us << ','
                  << qps << ',' << result.hits << ',' << result.checksum << ',' << result.verified << ','
                  << result.stats.expansions << ',' << result.stats.retries << ',' << result.stats.peak_capacity
                  << ',' << result.stats.candidates << ',' << result.stats.leaf_visits << ','
                  << result.stats.interior_visits << ',' << result.stats.traversal_ms << ','
                  << result.stats.filter_ms << ',' << (avx2 ? 1 : 0) << ',' << settings.profile_repeats
#ifdef P07_PARALLEL_BATCH
                  << ',' << settings.mode_name << ',' << settings.threads << ',' << result.actual_threads
                  << ',' << ((settings.mode == parallel::Mode::omp_dynamic || settings.mode == parallel::Mode::omp_guided) ? settings.chunk : 0)
#endif
                  << '\n';
        return;
    }

    std::cout << "==================== PSI " << settings.variant << " ====================\n"
              << "Postavka stabla:              " << settings.tree << " (" << tree_life << ")\n"
              << "Tacaka (N):                   " << s.N << '\n'
              << "Pravougaonika po grupi:       " << s.M << '\n'
              << "Sirina pravougaonika:         " << s.w << '\n'
              << "Raspodjela / seed:            " << s.dist << " / " << s.seed << '\n'
              << "Grupa upita / izgradnji:      " << settings.groups << " / " << result.builds << '\n'
#ifdef P07_PARALLEL_BATCH
              << "Nacin / stvarni broj niti:    " << settings.mode_name << " / " << result.actual_threads << '\n'
#else
              << "Broj niti:                    1\n"
#endif
              << "Pocetni kapacitet / rast:     " << settings.options.initial_capacity << " / " << growth << '\n'
              << "\n-------------------- VRIJEME (jedan prolaz) --------------------\n" << std::fixed
              << std::setprecision(3)
              << "Priprema podataka:            " << result.prep_ms << " ms\n"
              << "Izgradnja stabla:             " << result.build_ms << " ms\n"
              << "Prva grupa upita:             " << result.first_ms << " ms\n";
    if (settings.groups > 1) std::cout << "Preostale grupe upita:        " << result.remaining_ms << " ms\n";
    std::cout << "Svi upiti:                    " << query_ms << " ms\n"
              << "Ukupno (direktno izmjereno):  " << result.total_ms << " ms\n";
    if (queries && query_ms > 0) {
        std::cout << "Vrijeme po upitu:             " << std::setprecision(2) << us << " us\n"
                  << "QPS (upita u sekundi):        " << std::setprecision(0) << qps << '\n';
    } else {
        std::cout << "Vrijeme po upitu:             nije primjenjivo\n"
                  << "QPS (upita u sekundi):        nije primjenjivo\n";
    }
    if (settings.diagnostics) {
        std::cout << "Prosirenja / ponovljeni upiti: " << result.stats.expansions << " / " << result.stats.retries << '\n'
                  << "Najveci kapacitet bafera:     " << result.stats.peak_capacity << '\n';
    }
    if (settings.profile_repeats > 1) {
        std::cout << "Dodatni profilni prolazi:     " << settings.profile_repeats - 1 << '\n';
    }
    std::cout << "\n-------------------- PROVJERA --------------------\n"
              << "Pronadjenih tacaka:           " << result.hits << '\n'
              << "Kontrolni zbir:               " << result.checksum << '\n';
    if (result.verified == "ok") {
        std::cout << "OK: svih " << queries << " upita daje iste ID-jeve kao brute-force.\n";
    } else {
        std::cout << (result.verified == "failed" ? "GRESKA: razliciti ID-jevi.\n" : "Provjera preskocena.\n");
    }
}

}

int main(int argc, char** argv) {
    if (argc == 2 && std::string_view(argv[1]) == "--help") {
        std::cout <<
#ifdef P07_PARALLEL_BATCH
                     "psi_parallel"
#else
                     "psi_seq_next"
#endif
                     " [--n N] [--m M] [--groups B] [--w W] [--dist uniform|clustered] [--seed S]\n"
                     "  [--variant baseline|buffer|unroll|avx2|fused|bulk-ids|bulk-simd|bulk-local|bulk-local-simd|grid-ids] [--tree default|rotate|spatial|leaf16|leaf64]\n"
                     "  [--grid-size 32|64|128|256|512]\n"
                     "  [--capacity C] [--growth 2|1.5] [--tree-life reuse|rebuild] [--format csv|text]\n"
                     "  [--no-check] [--diagnostics] [--profile-repeats R]\n"
#ifdef P07_PARALLEL_BATCH
                     "  [--variant buckets] (omp-dynamic, leaf64)\n"
                     "  [--mode seq|omp-static|omp-dynamic|omp-guided|threads] [--thread-stats] [--threads T] [--chunk C]\n"
#endif
                     ;
        return 0;
    }
    try {
        if (argc == 2 && std::string_view(argv[1]) == "--self-test") {
            if (!same_first_group()) {
                std::cerr << "Prva grupa se razlikuje od samostalno generisanih upita\n";
                return 1;
            }
            return self_test() ? 0 : 1;
        }
        const auto settings = parse(argc, argv);
        Measurement result;
        if (settings.tree == "rotate") result = run<experiment::Tree<1, 0, 32>>(settings);
        else if (settings.tree == "spatial") result = run<experiment::Tree<0, 1, 32>>(settings);
        else if (settings.tree == "leaf16") result = run<experiment::Tree<0, 0, 16>>(settings);
        else if (settings.tree == "leaf64") result = run<experiment::Tree<0, 0, 64>>(settings);
        else result = run<experiment::Tree<0, 0, 32>>(settings);
        output(settings, result);
        return result.verified == "failed" ? 1 : 0;
    } catch (const std::exception& error) {
        std::cerr << error.what() << '\n';
        return 2;
    }
}
