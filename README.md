# P07 · Prostorni upiti na Intel Core i5-1145G7 i AMD Ryzen 5 2500U

**[Otvori aplikaciju · Intel i AMD Ryzen](https://raw.githack.com/amilababic4/batched-spatial-queries/cde8f8f776dfde036511e34efef09d0bc5726fdb/index.html)** · [Izvorni Intel PDF](docs/odbrana/P07-Intel.pdf) · [Metodologija i sirovi rezultati](ryzen/README.md)

## [Kako je računato?](METODOLOGIJA.md)

Za skaliranje V8 i V9 svaka konfiguracija ima jedno zagrijavanje i **21 mjerenje**. U tabeli je **medijan** (11. sortirana vrijednost), uz Q1 i Q3. Ubrzanje je **T₁ / Tₙ**, a efikasnost **100 × (T₁ / Tₙ) / n**. Svaki algoritam koristi vlastito vrijeme na jednoj niti za isti način vezivanja.

U aplikaciji odaberi **Kako je računato?** za sve formule ili klikni **V0–V9** za izvorni kod. [Arhiva verzija](3.Profiliranje_i_optimizacija/Paralelna_PSI_optimizacija/04_Verzije/README.md)

Na vrhu aplikacije odaberi **Intel Core i5-1145G7**, **AMD Ryzen 5 2500U** ili **Intel vs. AMD Ryzen**.

[Arhiva · izvorna Intel aplikacija](https://raw.githack.com/amilababic4/batched-spatial-queries/cde8f8f776dfde036511e34efef09d0bc5726fdb/intel-original/index.html)

**[Intel i Ryzen · Završni izvještaj (PDF)](docs/odbrana/P07-zavrsni-izvjestaj.pdf)** · [Interaktivni izvještaj](https://raw.githack.com/amilababic4/batched-spatial-queries/cde8f8f776dfde036511e34efef09d0bc5726fdb/index.html#izvjestaj) · [Poređenje algoritama](https://raw.githack.com/amilababic4/batched-spatial-queries/cde8f8f776dfde036511e34efef09d0bc5726fdb/index.html#poredjenje)

Projekat iz predmeta Paralelni računarski sistemi pronalazi identifikatore tačaka unutar grupe pravougaonih upita. Aplikacija prikazuje mjerenja na Intel Core i5-1145G7 i AMD Ryzen 5 2500U i objašnjava kako broj niti, raspored rada i priprema baketa utiču na trajanje obrade.

## Paralelizacija

[Skaliranje KD-stabla](https://raw.githack.com/amilababic4/batched-spatial-queries/cde8f8f776dfde036511e34efef09d0bc5726fdb/index.html#niti) · [Brute force, dugi test i rad po niti](https://raw.githack.com/amilababic4/batched-spatial-queries/cde8f8f776dfde036511e34efef09d0bc5726fdb/index.html#brute) · [Poređenje na istom ulazu](https://raw.githack.com/amilababic4/batched-spatial-queries/cde8f8f776dfde036511e34efef09d0bc5726fdb/index.html#poredjenje)

### Brute force

[brute_parallel](src/brute_parallel.cpp) dijeli pravougaone upite između niti. [AVX2 pretraga](paralelizacija/brute_force.h) ispituje sve tačke, uključuje rubove i vraća ID-jeve u izvornom redoslijedu. Statički raspored daje svakoj niti približno isti broj provjera. Serijski programi ostaju dostupni za provjeru.

Na Windowsu s Visual Studio 2022 Community i AVX2

```powershell
.\paralelizacija\build_brute.cmd
.\paralelizacija\brute_parallel.exe --n 12003 --m 131 --groups 3 --dist clustered --seed 42 --w 0.1 --threads 4 --thread-stats
```

Na Linuxu ili u WSL-u nakon konfiguracije projekta

```sh
cmake --build build --target brute_parallel -j 4
ctest --test-dir build -R '^brute_' --output-on-failure
```

### KD-stablo

Glavni program [psi_parallel](src/psi_seq_next.cpp) podrazumijevano koristi [bakete](paralelizacija/buckets.h) i [AVX2 pretragu](paralelizacija/psi_aligned.h). Za ostale rasporede ostaju dostupne uporedne izvedbe. Za provjeru rezultata koristi se brute-force.

Za pripremu projekta pokreni `git submodule update --init --recursive`. Na Windowsu s Visual Studio 2022 Community, C++ alatima, Pythonom 3 i AVX2 pokreni iz korijena projekta

```powershell
.\paralelizacija\build.cmd
.\paralelizacija\psi_parallel.exe --n 200000 --m 14000 --dist clustered --seed 42 --w 0.1 --threads 4 --thread-stats
```

Na Linuxu ili u WSL-u uz podršku za AVX2

```sh
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release
cmake --build build --target psi_parallel -j 4
./build/psi_parallel --variant buckets --threads 4 --n 12000 --m 131 --groups 3 --dist clustered --w 0.1
ctest --test-dir build -R '^buckets_' --output-on-failure
```

[Upute za mjerenje](paralelizacija/README.md) · [Prikaz za odbranu](docs/odbrana/README.md) · [Sekvencijalni i referentni programi](src/) · [Ranija dokumentacija](docs/)

## Pojmovi i skraćenice

| Pojam | Značenje |
|---|---|
| Batched Spatial Queries | Grupna obrada više prostornih upita nad zajedničkim podacima |
| Range Query | Upit kojim se pronalaze tačke unutar zadane oblasti |
| Bounding Rectangle | Pravougaonik definisan minimalnim i maksimalnim koordinatama |
| Brute-force | Potpuni pregled svih tačaka za svaki upit |
| Spatial Index | Struktura podataka za ubrzavanje prostorne pretrage |
| Uniform Grid | Prostorni indeks zasnovan na ravnomjernoj mreži ćelija |
| BVH | Bounding Volume Hierarchy, hijerarhija obuhvatnih volumena |
| MiSTIC | Multi-Space Tree with Incremental Construction |
| Selectivity | Udio tačaka koje zadovoljavaju uslov upita |
| SoA / AoS | Structure of Arrays / Array of Structures, načini rasporeda podataka u memoriji |
| OpenMP | Tehnologija za paralelizaciju programa pomoću više niti |
| SIMD | Single Instruction, Multiple Data, obrada više podataka jednom instrukcijom |
| AVX2 | Skup 256-bitnih vektorskih instrukcija |
| FMA | Fused Multiply-Add, kombinovana operacija množenja i sabiranja |
| Data Race | Nesinhronizovan pristup zajedničkim podacima iz više niti |
| Static Scheduling | Unaprijed određena raspodjela iteracija između niti |
| Dynamic Scheduling | Dinamička dodjela iteracija nitima tokom izvršavanja |
| QPS | Queries Per Second, broj obrađenih upita u sekundi |
| Speedup | Odnos vremena sekvencijalnog i paralelnog izvršavanja |
| Parallel Efficiency | Odnos ubrzanja i broja korištenih niti |
