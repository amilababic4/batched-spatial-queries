# Mikroarhitektura paralelne PSI pretrage

Intel Core i7-1355U, Windows 11, VTune 2026.7, GCC 16.1 Release, P07_PROFILE_MARKERS=ON. Program V5 bulk-local; OpenMP dynamic, blok 16; N=200.000, 7 grupa po 2.000 upita, clustered, w=0,1, seed 42, reuse, 100 prolaza. Po jedan profil po konfiguraciji, bez vezivanja niti za jezgre. Ponavljanja koriste izgrađen indeks i postojeće kapacitete izlaza. Mjerni rezultat uključuje i pripremu i gradnju; trajanje pod profilerom nije standardni benchmark.

| Niti | CPI cijeli proces | Retiring P (%) | Front-End P (%) | Bad Speculation P (%) | Back-End P (%) | MUX | Profilirano trajanje (s) |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 0,854 | 21,1 | 15,0 | 41,1 | 22,8 | 0,936 | 3,693 |
| 2 | 0,824 | 20,2 | 16,1 | 41,0 | 22,8 | 0,969 | 1,650 |
| 4 | 0,916 | 22,6 | 18,0 | 27,8 | 31,7 | 0,987 | 1,240 |
| 8 | 1,064 | 22,9 | 18,1 | 26,4 | 32,6 | 0,998 | 0,962 |

CPI je zbirni, a top-down kategorije odnose se samo na P-jezgre. Poređenje jednog uzorka po konfiguraciji je indikativno: udjeli izvršavanja na P i E jezgrama se mijenjaju, kao i mogućnost migracije, frekvencija i iznos multiplexinga. Uz osam niti P-core brojači obuhvataju oko 38% ukupnih ciklusa; uz dvije oko 99,5%, pa se kategorije ne odnose na isti udio rada. MUX je 0,936–0,998 za cijeli profil, nije garancija tačnosti pojedinačne metrike. Nedostaju simboli za pojedine Windows sistemske biblioteke; ne tvrdi se pouzdana atribucija po funkciji.

Profiliranje koristi --no-check. Sva četiri profila su prijavila 27.376.150 pogodaka i kontrolni zbir 18993279572017061. Zasebni prolaz s četiri niti je provjerio svih 14.000 lista ID-jeva prema brute-forceu. Rezultati nisu neposredno uporedivi sa ranijim mjerenjima na drugom računaru i drugom kompajleru.

Izvorni VTune summary izvozi su dostupni u četiri priložene datoteke; kompletni profili ostaju lokalno u prs_analiza/vtune-20261214-120841. SHA-256 programa: 9515D1E9FB0998BB1D6351B59A9416BCB1DF5807B7E15A3CF27F95D2887DAF18.
