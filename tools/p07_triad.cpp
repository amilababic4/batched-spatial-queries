// STREAM-like calibration, not an official STREAM result.
// clang++ -O3 -std=c++20 -fopenmp tools/p07_triad.cpp -o build/p07_triad.exe
#include <algorithm>
#include <chrono>
#include <iostream>
#include <random>
#include <stdexcept>
#include <vector>
#include <omp.h>

int main() {
    omp_set_dynamic(0);
    std::mt19937 rng(42);
    std::cout << "elements,threads,rep,ms,GB_s,errors\n";
    for (int n : {8192, 131072, 4194304}) {
        std::vector<double> a(n), b(n), c(n);
        for (int i=0;i<n;++i) {
            b[i] = i%101;
            c[i] = i%53;
        }
        const int loops = 16777216/n;
        std::vector<int> order{1,4,8};
        for (int rep=0;rep<=7;++rep) {
            std::shuffle(order.begin(),order.end(),rng);
            for (int p : order) {
                int actual=0;
                const auto start=std::chrono::steady_clock::now();
                #pragma omp parallel num_threads(p)
                {
                    #pragma omp master
                    actual=omp_get_num_threads();
                    for (int k=0;k<loops;++k) {
                        const double s=2+(k&1);
                        #pragma omp for schedule(static)
                        for (int i=0;i<n;++i) a[i]=b[i]+s*c[i];
                    }
                }
                const double ms=std::chrono::duration<double,std::milli>(
                    std::chrono::steady_clock::now()-start).count();
                int errors=0;
                for(int i=0;i<n;++i) errors += a[i]!=b[i]+3*c[i];
                if (errors || p!=actual) throw std::runtime_error("Neispravan tim ili izlaz");
                std::cout<<n<<','<<actual<<','<<rep<<','<<ms<<','
                         <<24.0*n*loops/(ms*1e6)<<','<<errors<<'\n';
            }
        }
    }
}
