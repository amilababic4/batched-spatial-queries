# P07 · Raspoređivanje prostornih upita na Ryzen 5 2500U

## Kako je izveden eksperiment

Windows 10, AMD Ryzen 5 2500U, 4 fizičke jezgre (C), 8 logičkih procesora (L), afinitet procesa 0xff, 3.653.844.992 B dostupnog fizičkog RAM-a prema Win32_ComputerSystem. Laptop je pri provjeri bio priključen, baterija 100%, profil Balanced. Kontinuirani trag temperature i frekvencije nije snimljen. Alati su LLVM-MinGW 20261202 UCRT x64, Clang 23.1.7, OpenMP 5.1 prema CMake-u, Python 3.12.16 i Intel VTune 2026.7.0.

Osnova je revizija 10155e7 sa PSI 098365b. Za mjerenja i VTune koristi se ista optimizovana datoteka s PDB simbolima. [Konfiguracija](config.json) sadrži njen SHA-256. Parlay je isključen pri prevođenju cilja psi_parallel. OMP_DYNAMIC=FALSE i OMP_MAX_ACTIVE_LEVELS=1. V5 koristi bulk-local i podrazumijevano stablo Tree<0,0,32>. Historijski mjeri.py koristi spatial, odnosno Tree<0,1,32>. Rezultati tih studija nisu spojeni. V6 koristi grid-ids 256 × 256.

Za svaki proces generiše se 200.000 tačaka i 7 grupa po 2.000 upita širine 0,1. Jedna gradnja služi svim grupama. Mjera query_ms sabira first_ms i remaining_ms, uključujući ulazak u paralelnu regiju, alokaciju izlaza i čekanje. Priprema Mortonovog redoslijeda i gradnja su izvan te mjere. Posebno su dostupni prep_ms, build_ms, total_ms i wall_ms za cijeli proces. U [sirovim podacima](raw.csv) negativni indeks ponavljanja označava zagrijavanje ili izdvojenu provjeru i dijagnostiku. Sedam grupa daje jedan uzorak.

Pilot ima tri uzorka poslije zagrijavanja. Za 2, 4 i 8 niti ispituje oba rasporeda na blokovima od 1 do 128. Najmanji zbir medijana guided za te tri veličine tima određuje fiksni minimum. [Poseban izbor](choice.json) za svaku veličinu tima minimizira njen probni medijan. Potvrda koristi sedam novih procesa po konfiguraciji, sa slučajnim redoslijedom unutar ponavljanja. Drugo sjeme je 73. U [sažetku](summary.csv) Q1 i Q3 su uključivi kvartili, S(p) = T(1)/T(p), E(p) = 100 S(p)/p. Za S i E traži se isto sjeme, indeks, raspored, raspodjela i blok. Prazno polje označava da nedostaje odgovarajući T(1). QPS = 14.000.000/query_ms.

![Vrijeme, ubrzanje i efikasnost](scaling.png)

![Izbor bloka](blocks.png)

## Zavisnosti i raspodjela

```mermaid
flowchart TD
  A[generisi · tačke i upiti sa izvornim indeksima] --> B[Priprema pravougaonika i redova izlaza]
  B --> C[Mortonov redoslijed unutar svake grupe]
  C --> D[Gradnja zajedničkog KD indeksa ili mreže]
  D --> E[parallel_query_group za jednu grupu]
  E --> F[for_each_query · OpenMP dodjeljuje blokove]
  F --> G[Radnik · privatni podaci i opcionalni bafer kandidata]
  G --> H[Čitanje indeksa i tačno filtriranje rubova]
  H --> I[Upis ID-jeva u rows prema izvornom indeksu upita]
  I --> J[Barijera i završetak regije]
  J -->|reuse · naredna grupa| E
  J -->|rebuild · naredna grupa| D
  J -->|zadnja grupa| K[Provjera i sažetak]
```

Graf prikazuje zavisnosti u [run i parallel_query_group](../../src/psi_seq_next.cpp). Dodjela je ilustrativna. Jedna iteracija obrađuje jedan pravougaonik. Radnik može dobiti više blokova. U [for_each_query](../../src/psi_parallel.h) guided smanjuje veličinu dodjele prema minimumu, a posljednji blok može biti kraći. Uz minimum 128 ima najviše 16 blokova po grupi. Kod 16 niti to ne garantuje posao svakoj niti. Svaki izlazni red ima jednog pisca jer sortiranje permutuje indekse. V5 i V6 upisuju ID-jeve direktno, bez bafera kandidata. Cijena dodatne dijagnostike je O(p) po grupi. Svaka nit ažurira svoj poravnati zapis, a ispis slijedi poslije barijere.

[Balans rada](balance.csv) daje broj niti koje su dobile barem jedan upit i omjer maksimalnog i prosječnog zbira trajanja upita po niti, uključujući neaktivne niti. Zbir trajanja može uključiti prekide operativnog sistema. Uzorci stats su zasebni prolazi, pa ne otkrivaju tačnu dodjelu u vremenskim uzorcima. ID radnika važi unutar tima i ne predstavlja broj fizičke jezgre.

![Raspodjela rada](workers.png)

## Ponavljanje iz korijena repozitorija

Na PATH dodati bin direktorij LLVM-MinGW, CMake i Ninja. Python skripta za grafikone zahtijeva matplotlib. Glavni program koristi C++20. Prvo inicijalizovati podmodule na zabilježenim revizijama.

```powershell
git submodule update --init --recursive
cmake -S . -B build/test -G Ninja -DCMAKE_CXX_COMPILER=clang++ -DCMAKE_BUILD_TYPE=Release -DP07_PROFILE_MARKERS=ON
cmake --build build/test --parallel 2
$env:OMP_NUM_THREADS='4'
$env:PARLAY_NUM_THREADS='1'
$env:OMP_DYNAMIC='FALSE'
ctest --test-dir build/test --output-on-failure
clang++ -std=c++20 -O3 -DNDEBUG -g -gcodeview -fno-omit-frame-pointer -DPARLAY_SEQUENTIAL -DP07_PARALLEL_BATCH -DP07_PROFILE_MARKERS -DP07_PROFILE_PHASES -fopenmp -Isrc -Ireference/psi/include -Ireference/psi/include/parlaylib/include -Ireference/psi/include/libmorton/include '-Wl,--pdb=build/psi_parallel.pdb' src/psi_seq_next.cpp -o build/psi_parallel.exe
python tools/p07_scaling.py --out results/nova --plan
python tools/p07_scaling.py --out results/nova
python tools/p07_report.py results/nova
./tools/p07_vtune.ps1 -Results results/nova
```

Ako CIM nije dostupan, dodati `--cores 4 --logical 8` za ovaj laptop. Ponovljena komanda za istu mapu preskače evidentirane uzorke. Za drugi računar ili novu seriju koristiti novu mapu. Lokalni VTune rezultati ostaju u build direktoriju. Profilisanje uz reuse obrađuje iste grupe 30 puta, s prvom gradnjom i 29 dodatnih prolaza izvan prijavljenog query_ms. Poređenje vremena koristi isključivo pokretanja bez profilera.
## Rezultat za V5 na grupisanim tačkama

**Za ovaj laptop preporučujem četiri niti i dynamic 16 kao početnu postavku.** Osam niti donosi malu dobit za sjeme 42 i gubitak za sjeme 73. Za ponovljiv rad s tim drugim ulazom vrijedi ispitati guided 4. Razlike između najbržih postavki su unutar varijabilnosti uzoraka.

| Niti | static | dynamic 16 | guided 1 | guided podešen | Minimum podešenog |
|---:|---:|---:|---:|---:|---:|
| 1 | 200,66 | 177,84 | 176,71 | 182,86 | 128 |
| 2 | 187,12 | 143,15 | 149,54 | 142,69 | 32 |
| 4 (C) | 171,26 | 121,98 | 131,54 | 125,21 | 4 |
| 8 (L) | 124,00 | 120,41 | 126,16 | 126,33 | 128 |
| 16 (2L) | 135,31 | 129,57 | 132,16 | 132,16 | 1 |

Vrijednosti su medijani query_ms za sjeme 42. Sekvencijalna kontrola je 177,27 ms. Kod dynamic 16 omjer T4/T8 je 1,013, pad vremena 1,29%, a T16/T8 je 1,076. Rasponi su približno 109–144 ms na četiri i 105–173 ms na osam niti. Kod guided 1 odgovarajuće vrijednosti su 1,043, 4,09% i 1,048. Za isto sjeme najniži medijan daje sljedeća komanda.

```powershell
./build/psi_parallel.exe --variant bulk-local --mode omp-dynamic --threads 8 --chunk 16 --n 200000 --m 2000 --groups 7 --w 0.1 --seed 42 --dist clustered --tree-life reuse --format csv --no-check
```

Za sjeme 73 dynamic 16 prelazi sa 118,45 na 121,44 ms (porast 2,52%), a guided 1 sa 110,41 na 114,80 ms (porast 3,98%). Podešeni guided 4 na četiri niti daje 110,14 ms, a guided 128 na osam niti 128,61 ms. Sa 16 niti dynamic 16 i guided 1 traju 129,84 i 119,74 ms. Oba rasporeda usporavaju u odnosu na osam niti za oba sjemena. Za static na drugom sjemenu medijan se spušta sa 128,86 na 122,92 ms, pa prekomjeran broj niti nema isti efekat u svim slučajevima.

U dijagnostičkom prolazu svih osam niti dobilo je posao u svakoj grupi. Medijan omjera najdužeg i prosječnog aktivnog vremena je 1,80 za static, 1,05 za dynamic 16, 1,09 za guided 1 i 1,24 za guided 128. Veći minimum ovdje povećava neravnomjernost. Statička podjela jednakog broja prostorno sortiranih upita ne izjednačava broj pogodaka. Pri prelasku sa četiri na osam niti ne raste broj fizičkih jezgri. Ovi podaci sami ne mjere zasićenje memorije, frekvenciju ni cijenu dijeljenja izvršnih resursa.

## Provjera i ostale raspodjele

CTest je prošao 28/28 slučajeva, uključujući prazne grupe, dva upita uz četiri tražene niti, blok veći od grupe, nepotpuni blok i odbijanje nule. Kod dva upita workers_for ograničava tim na dvije niti. Ručni test grid-ids 128, N=12000, M=73, tri grupe i dynamic 16 potvrdio je ID-jeve za svih 219 upita.

Za V5 i V6 su redovi check u raw.csv potvrdili svih 27.367.400 ID-jeva po varijanti prema brute forceu za seed 42, clustered, četiri niti i guided 1. verify_ids poredi dužine i sortirane liste bez uklanjanja duplikata. Redovi s oznakom skipped imaju iste zbirove i broj pogodaka za iste ulaze, ali ne predstavljaju zasebnu punu provjeru. Skripta je uspješno nastavljena na završenoj seriji bez dupliranja uzoraka.

| Indeks i raspodjela | 4 niti (ms) | 8 niti (ms) |
|---|---:|---:|
| V5 clustered | 121,98 | 120,41 |
| V6 clustered | 113,02 | 123,54 |
| V5 uniform | 198,22 | 209,93 |
| V6 uniform | 245,36 | 254,43 |

Tabela prikazuje medijane za dynamic 16, seed 42. Na uniformnom ulazu oba indeksa imaju sporije upite na osam niti. Izbor indeksa zavisi i od troška gradnje. Za V5 clustered ubrzanje na četiri niti je 1,458× uz efikasnost 36,45% i 114.775 upita/s. Na osam niti ubrzanje je 1,477× uz efikasnost 18,46% i 116.267 upita/s. Veća propusnost ovdje dolazi uz manju efikasnost po niti.
