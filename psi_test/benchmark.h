#pragma once

#include <random>
using T64 = seq_experiment::Tree<0, 0, 64>;
inline vector<DWORD_PTR> affinity() {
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
inline vector<Rect> queries(int seed) {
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
