# P07 – Paralelna grupna obrada prostornih upita

Projekat za predmet Paralelni računarski sistemi, Elektrotehnički fakultet Univerziteta u Sarajevu.

Program vraća identifikatore 2D tačaka unutar pravougaonih upita. Tačke na granici ulaze u rezultat. Paralelizacija je po upitima. Niti dijele nepromjenjiv prostorni indeks, a rezultat svakog upita upisuje se na njegov izvorni indeks u izlaznom nizu.

**[Završni izvještaj (PDF)](01_Izvjestaj/P07_Izvjestaj_optimizacija_i_VTune.pdf)** · [Dnevnik](01_Izvjestaj/PERF_LOG.md) · [Mjerenja](02_Mjerenja/) · [Grafikoni](03_Grafikoni/) · [Kod po iteracijama](04_Verzije/)

Za Windows demonstraciju odabrana je [V5 · bulk-local](04_Verzije/V5_najbolja_Windows_bulk-local/) s četiri niti. Najbolje zabilježeno VTune vrijeme je **3,870 s**.

## Iteracije

| Verzija | Promjena |
|---|---|
| V0 | Sekvencijalna PSI pretraga sa radnim baferom, korištena kao referenca. |
| V1 | Statička OpenMP raspodjela upita na četiri niti. |
| V2 | Dinamička OpenMP raspodjela u blokovima od 16 upita. |
| V3 | Grupni upis ID-jeva iz potpuno obuhvaćenih KD-podstabala (`bulk-ids`). |
| V4 | AVX2 provjera i ponovna upotreba prostora rezultata (`bulk-simd`). |
| V5 | Prostorni redoslijed upita prema Mortonovom ključu (`bulk-local`). |
| V6 | Uniformna mreža, grupni upis iz unutrašnjih ćelija i tačna provjera rubnih ćelija (`grid-ids`). |

## Rezultati

Glavni scenarij ima 200.000 tačaka, sedam grupa po 2.000 upita, grupisanu raspodjelu, širinu pravougaonika 0,1 i seed 42. Paralelna mjerenja u tabeli koriste četiri niti. Na tom ulazu provjereni su sortirani ID-jevi svih 14.000 upita prema brute-forceu.

| Poređenje | Rezultat | Uslovi |
|---|---|---|
| V2 → V3 | 15,596 s → 4,324 s, odnosno 3,61× | Windows, VTune Hotspots, isti EXE, 100 prolaza |
| V5 → mreža 256 × 256 | 115,767 ms → 56,398 ms ukupno, odnosno 2,05× | Linux, jedan prolaz, medijan sedam mjerenja |
| Mreža 512 × 512 → V5 | 5,016 s → 4,140 s, odnosno 17,5% kraće | Windows, VTune Hotspots, isti EXE, 100 prolaza |

Za profilirani rad s ponavljanjem na Windows računaru odabrana je V5. Za jedan prolaz koji uključuje gradnju na glavnom Linux ulazu najbolji izmjereni rezultat dala je mreža 256 × 256. Vrijeme ispod profilera i benchmark bez profilera prikazani su odvojeno.

## Izgradnja i provjera

Potreban je C++20 kompajler s OpenMP podrškom. Predviđeni Linux build koristi GCC 14 i CMake. Komande pokreni iz korijena repozitorija. Prva komanda preuzima PSI podmodul.

```bash
git submodule update --init --recursive
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release -DCMAKE_CXX_COMPILER=g++-14
cmake --build build --target psi_parallel -j
ctest --test-dir build -R "^(psi_parallel_|psi_grid_)" --output-on-failure
./build/psi_parallel --variant grid-ids --grid-size 256 --n 12000 --m 73 --groups 3 --dist clustered --w 0.1 --mode omp-dynamic --threads 4 --chunk 16
```

Za profiliranje koristi `-DP07_PROFILE_MARKERS=ON` u odvojenom build direktoriju. U Intel VTuneu izaberi **Hotspots → User-Mode Sampling**. U prikazu **Bottom-up** sortiraj po **CPU Time: Self**. Najveći direktni hotspot u V5 je `p07_obidji_cvorove` (25,1%), a u mrežnom profilu `p07_grid_provjeri_x` (26,2%).

Parametri za kontrolno profiliranje V5:

```text
--n 200000 --m 2000 --groups 7 --dist clustered --w 0.1 --seed 42 --variant bulk-local --grid-size 512 --tree spatial --tree-life reuse --no-check --profile-repeats 100 --mode omp-dynamic --threads 4 --chunk 16
```

Za mrežni profil promijeni samo `--variant bulk-local` u `--variant grid-ids`. Za stvarno vrijeme jednog prolaza koristi build bez profilnih markera i izostavi profilna ponavljanja.


## Izvještaj i podaci

- [Dnevnik optimizacija po iteracijama](01_Izvjestaj/PERF_LOG.md)
- [Izvještaj s VTune snimcima i završnim zaključkom](01_Izvjestaj/P07_Izvjestaj_optimizacija_i_VTune.pdf)
- [Windows VTune mjerenja](02_Mjerenja/vtune_windows.csv)
- [Ranija Linux mjerenja](02_Mjerenja/mjerenja_linux.csv) i [završna Linux mjerenja](02_Mjerenja/mjerenja_zavrsna_linux.csv)
- [Skripta za ponavljanje Linux mjerenja](02_Mjerenja/mjeri.py)

Za ponovno mjerenje bez profilera iz korijena repozitorija:

```bash
python3 3.Profiliranje_i_optimizacija/Paralelna_PSI_optimizacija/02_Mjerenja/mjeri.py ./build/psi_parallel mjerenja_ponovljena.csv
```

![Windows VTune proteklo vrijeme po profilu](03_Grafikoni/windows.png)

![Linux medijani po fazama](03_Grafikoni/linux.png)

![Najskuplje funkcije po direktnom CPU vremenu](03_Grafikoni/hotspots.png)

[Sačuvane verzije izvornog koda i poređenja između iteracija](04_Verzije/README.md).
