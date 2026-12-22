# Ryzen 5 2500U · Windows 10 · 22. decembar 2026.

[Interaktivna aplikacija](../docs/odbrana/index.html) · [Zajednički izvještaj](../docs/odbrana/P07-zavrsni-izvjestaj.pdf) · [Izvorni Intel PDF](../docs/odbrana/P07-Intel.pdf)

Osnova je cf555df i podmodul PSI 098365b. U projektu je pronađen LLVM-MinGW 20261202 UCRT x86_64. Korišten je Clang 23.1.7, C++20, -O3, -mavx2, -fopenmp, NDEBUG i NOMINMAX. Uključeno je zaglavlje exception koje traži libc++. MSVC iz izvornih .cmd skripti nije pronađen. Standardne biblioteke mogu iz istog sjemena proizvesti različite uzorke. Rezultati opisuju dvije konfiguracije sistema. Nisu kontrolisani temperatura, takt, potrošnja i pozadinska aktivnost.

## Ponavljanje mjerenja

Raditi u svježoj kopiji s inicijalizovanim podmodulima. Postojeće sirove podatke prethodno sačuvati izvan direktorija raw. Postaviti raspakovani LLVM-MinGW u build/llvm-mingw-20261202-ucrt-x86_64. Python 3.14.5 i Git moraju biti na putanji. Iz korijena pokretati redom, nikad istovremeno.

1. `python ryzen/run.py` prevodi originalne programe iz paralelizacija i izvršava long 330, pin16, tree64, tree64profile i brute_benchmark 310 pa skaliranje. Za profil gradnje instrument.py mijenja kopiju zaglavlja, a -iquote ograničava pretragu Parlay zaglavlja. Provjeriti dovršetak svakog programa.
2. `python ryzen/history.py` prevodi snimke iz 04_Verzije. V0–V2 koriste isti izvor s tri različita rasporeda, V3–V6 zasebne direktorije. V0–V6 koriste zadano stablo, osim što V6 gradi mrežu. V7–V9 za vremenski profil koriste odgovarajuće funkcije iz long.cpp i brute_benchmark.cpp. Dodatna provjera obuhvata sjemena koja V9 nije dostigao u 310 s. Ponovljena su i mjerenja mjeri.py iz 02_Mjerenja.
3. `python ryzen/uprof.py` čuva konfiguraciju i pokreće AMD uProf 5.3.521. Svih deset prikupljanja TBP završilo je, ali izvoz se prekinuo tokom prevođenja s kodom 0xC0000005. Izvorne sesije ostaju lokalno u build/ryzen/tbp0 do tbp9 jer mogu sadržati lokalne putanje i podatke o sistemu. Nisu mijenjani Hyper-V, upravljački programi ni sigurnosne postavke.
4. `python ryzen/sample.py` pokreće odvojeno dijagnostičko uzorkovanje. Profilira samo vlastiti novopokrenuti test. Niti s porastom QueryThreadCycleTime iznad 100 000 između opažanja nakratko se zaustavljaju radi čitanja lokacije izvršavanja. To je filter aktivnosti, bez procjene broja instrukcija ili IPC. Pauze 3–9 ms uvećane su za raspoređivanje i trošak uzorkovanja. llvm-addr2line koristi simbole izvršnog fajla s osnovom 0x140000000. Uzorci izvan programa vode se kao DLL. Mali broj uzoraka V7 i V8 posebno ograničava tumačenje. Adrese i funkcije su u samples0–9.csv, s uklonjenom lokalnom putanjom projekta.
5. `python ryzen/extra.py` izdvaja src iz 4233b63 u build bez promjene grane. Izvor ima guided i dijagnostiku bez preusmjeravanja na buckets. Skripte p07_compare.py i p07_scaling.py služe za kontrolnu rekonstrukciju i politike čekanja. Za glavne V0–V6 koriste se samo historijski snimci. Završna kontrola ponavlja pin16 i piše u repeat.
6. `python ryzen/publish.py` provjerava rezultate i izrađuje podatke aplikacije i HTML. Tekst zaključka odnosi se na sačuvanu seriju i treba ga revidirati za nove podatke. Izvorni Intel HTML i PDF ostaju sačuvani zasebno. Za ponovno generisanje PDF-a pokrenuti `node ryzen/check.cjs` uz Playwright i Edge, zatim `python ryzen/pdf.py` uz pypdf, pypdfium2 i Pillow. Skripta zadržava originalne stranice i dodaje prilog.
7. `node tools/test_dashboard.cjs` provjerava podatke i strukturu. Za CTest koristiti ryzen/test.ps1 uz CMake i Ninja iz build/deps.

## Čitanje mjerenja

- U affinity16.csv i brute_scaling.csv red −1 je zagrijavanje. Svaka kombinacija vezivanja i broja niti ima 21 preostali uzorak. Isti postupak vrijedi u repeat. Broj zadataka u long_threads.csv izostavlja sigurno prazne upite.
- U V0_16 do V6_16 prvi red −1 sadrži provjeru ID-jeva. Pet narednih procesa koristi --no-check i poređenje kontrolnog zbira. Sufiks označava zadani blok, koji se primjenjuje samo na dinamički raspored. Ostale veličine blokova u V2 su dodatna kontrola.
- U V0_100 do V6_100 vrijeme faza odnosi se na prvi prolaz. V0_process do V9_process bilježe cijeli proces iz Windows GetProcessTimes i Python perf_counter. Dodatni prolazi V6 s veličinama 128 i 512 imaju odvojene datoteke. Serija grid_series sadrži 140 mjerenja.
- Dugi KD test obradio je 8 167 grupa po varijanti. V9 je obradio 50 po konfiguraciji i naknadno provjerio ostalih 14 bez uključivanja u vremena. Tabele ne koriste i7-1355U iz podaci-intel niti pripisuju rezultate ranijih Linux i sekvencijalnih studija modelu i5-1145G7.
- Za ažuriranje gh-pages nakon odobrenja prenijeti sadržaj iz docs/odbrana u korijen postojećeg stabla objave uz zadržavanje .nojekyll i ostalih datoteka. Posebno su potrebni index.html, ryzen.css, ryzen.js, ryzen-data.js, oba izvještaja P07-zavrsni-izvjestaj, P07.pdf i obje kopije P07-Intel. Grana objave i main nisu izmijenjene.
