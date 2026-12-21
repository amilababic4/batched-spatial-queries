#include <array>
#include <iostream>
#include <chrono>
#include <omp.h>
#include <fstream>
#include "psi_seq_experiments.h"
#include "psi_bulk_ids.h"

using namespace std;
using namespace p07;
using Clock = chrono::steady_clock;
using Tree = seq_experiment::Tree<>;
using Input = parlay::sequence<seq_experiment::Point>;

double now() { return chrono::duration<double>(Clock::now().time_since_epoch()).count(); }
using Rows = vector<vector<int>>;
