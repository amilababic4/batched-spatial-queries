# P07 · Materijal za odbranu

## PSI na Intel Core i5-1145G7

Serijski prolaz trajao je 330,07 s (5 min 30 s). Na četiri vezane niti isti posao je trajao 106,01 s bez baketa i 93,33 s uz bakete. Baketi su smanjili ukupno vrijeme za 12,68 s (11,96 %). Dodatnih 0,36 s pripreme se isplatilo. Ubrzanje obrade uz bakete prema serijskom prolazu bez baketa iznosi **3,54×** (88,42 %). Kratki test na osam nevezanih niti daje **3,68×**.

Parlay je na jednoj niti gradio stablo za 44,22 ms, a na četiri za 78,69 ms. Ubrzanje je 0,56× uz efikasnost 14,05 %.

[Završni izvještaj](P07-zavrsni-izvjestaj.pdf) · [Izvorni podaci](psi/) · [Program i upute](../../psi_test/)


**[Otvori aplikaciju](https://raw.githack.com/amilababic4/batched-spatial-queries/gh-pages/index.html)**　·　[CPU uživo](https://raw.githack.com/amilababic4/batched-spatial-queries/gh-pages/index.html#uzivo)　·　[Mikroarhitektura](https://raw.githack.com/amilababic4/batched-spatial-queries/gh-pages/index.html#mikroarhitektura)　·　[CPU po grupama](https://raw.githack.com/amilababic4/batched-spatial-queries/gh-pages/index.html#cpu)　·　[Prostorni upit](https://raw.githack.com/amilababic4/batched-spatial-queries/gh-pages/index.html#upit)　·　[Grafikoni](https://raw.githack.com/amilababic4/batched-spatial-queries/gh-pages/index.html#grafikoni)

Interaktivne poveznice prikazuju javni HTML iz GitHub grane gh-pages preko raw.githack.com. Pri prvom otvaranju odaberi **Open the page** ako se pojavi obavijest. Za CPU uživo na Windows računaru pokreni `CPU-UZIVO.cmd` iz lokalne kopije repozitorija uz prethodno izgrađeni program. Na ostalim uređajima možeš pregledati snimljene rezultate.

[Grafikoni na GitHubu](PRIKAZ.md) · [Završni izvještaj](P07-zavrsni-izvjestaj.pdf) · [Uređiva verzija izvještaja](P07-zavrsni-izvjestaj.html) · [Raniji izvještaj](P07.pdf) · [HTML za preuzimanje](index.html) · [Sažetak](sazetak.csv) · [Sirovi podaci](serija.csv) · [Memorija](triad.csv)

Za interaktivni pregled otvori lokalni index.html u pregledniku. Na GitHubu preuzmi HTML preko Download raw file. Sva mjerenja potrebna za interakciju ugrađena su u datoteku. Za lokalne poveznice na PDF i CSV ostavi datoteke u istoj mapi.

## CPU uživo pred asistentom

Dvoklik na **CPU-UZIVO.cmd** u korijenu projekta ili opcija 10 u tools/VTune.cmd. Potreban je Windows, Python s Tk i ranije izgrađeni build/psi_parallel.exe. Klikni 4 niti, sačekaj nekoliko sekundi i klikni 8 niti. Za nezavisni prikaz otvori Upravitelj zadataka, pronađi psi_parallel.exe i uporedi PID. Esc ili Zaustavi prekida samo pokrenuti posao. Zatvaranje prozora takođe zaustavlja posao.

Žuta linija prikazuje cijeli računar. Zelena prikazuje CPU vrijeme procesa psi_parallel kao udio ukupnog vremena svih logičkih procesora. Windows GetSystemTimes i GetProcessTimes se očitavaju približno svakih 500 ms. Aktivno čekanje, početna priprema i gradnja ulaze u prikaz uživo. Svaka promjena broja niti pokreće novi proces nad istim ulazom. Radi vidljivosti se grupe ponavljaju do isteka 60 sekundi ili završetka procesa. Rezultat može odstupati od Upravitelja zadataka zbog različitog uzorkovanja i načina obračuna.

Za sačuvane rezultate koristi cjelinu **Opterećenje** ili opciju 9. [CPU po grupama](cpu.csv) sadrži medijan i raspon tri pokretanja za svaku od 16 konfiguracija. Grupa 0 označava sve grupe zajedno. [Podaci radnika](cpu-raw.csv) sadrže jednu stavku po niti. Procesno i proteklo vrijeme ponavljaju se po radniku pa ih treba uzeti samo jednom po grupi. GetThreadTimes daje vrijeme radnika između prve i zadnje paralelne regije grupe. Kratki intervali imaju ograničenu preciznost. Mjeri se 60 obrada istih 2.000 upita nakon zagrijavanja, uz već izgrađen indeks. To nije mjerenje postotka pojedinačnog pravougaonika. Ovaj dodatni instrumentirani program ne koristi se za izračun ubrzanja.

Za reprodukciju odvojene dijagnostike uz LLVM-MinGW na PATH iz korijena projekta koristi sljedeće komande.

```powershell
clang++ -O3 -std=c++20 -DNDEBUG -DPARLAY_SEQUENTIAL -DP07_PARALLEL_BATCH -DP07_CPU_LOAD -fopenmp -Ireference/psi/include -Ireference/psi/include/parlaylib/include -Ireference/psi/include/libmorton/include src/psi_seq_next.cpp -o build/psi_cpu_load.exe
python tools/p07_cpu_load.py build/novi-cpu.csv
```

Skripta p07_cpu_summary.py obnavlja cpu.csv iz objavljenog cpu-raw.csv. Za live prikaz koristi se obični psi_parallel.

## Demonstracija od tri minute

1. U korijenu projekta pokreni `.\tools\p07_demo.cmd -Analysis check`. Pokaži provjeru 14.000 upita.
2. Dvoklikni `tools\VTune.cmd`. Opcija 7 otvara interaktivni pregled. U cjelini Projekat i upit povuci pravougaonik i promijeni indeks. Porede se svi ID-jevi sa iscrpnom pretragom. Primjer koristi 220 tačaka u JavaScriptu, sa pojednostavljenim pravilima podjele, bez mjerenja performansi.
3. Vrati se na poređenje verzija u cjelini Projekat i upit. Odaberi V4 i V6, pa promijeni mjeru sa Upiti na Ukupno. Objasni razliku u vremenu gradnje. Zasebna kartica Niti i blokovi koristi [raniju studiju skaliranja](../scaling-2026-12-13-windows/README.md).
4. U meniju opcija 1 otvara lokalni profil V5. Za osam niti uporedi static i dynamic u Threading analizi. Opcija 2 pokreće novo mjerenje. [Detalji VTune serije](../scaling-2026-12-13-windows/VTUNE.md).
5. Opcija 6 otvara snimljene Intel profile iz [sekvencijalne studije](../../3.Profiliranje_i_optimizacija/Sekvencijalna_optimizacija/Izvjestaj_sekvencijalna_optimizacija.md). Izaberi baseline ili optimized. Profili se kopiraju u build/vtune-demo/intel-archive kako bi original ostao sačuvan. Ako se prozor ne otvori, u VTuneu izaberi Open → Result i ispisanu .vtune datoteku. Naglasi da nisu snimljeni na Ryzen laptopu. Opcija 8 otvara novi PDF.

## Zavisnosti i vlasništvo podataka

```mermaid
flowchart TD
  A[generisi · tačke i pravougaonici] --> B[Priprema granica i redova rezultata]
  B --> C[Redoslijed unutar svake grupe · Morton za V5 i V6]
  C --> D[Gradnja dijeljenog indeksa · PSI ili mreža]
  D --> E[Jedna grupa od 2000 upita]
  E --> F[for_each_query · dodjela blokova]
  F --> G[Radnik A · privatni podaci]
  F --> H[Radnik B · privatni podaci]
  G --> I[Upis u različite redove prema izvornom indeksu]
  H --> I
  I --> J[Barijera i završetak grupe]
  J -->|reuse| E
  J -->|rebuild| D
  J -->|zadnja grupa| K[Zasebna provjera i kontrolni zbir]
```

Dodjela radnicima je ilustrativna. V0 koristi sekvencijalnu granu. [run i parallel_query_group](../../src/psi_seq_next.cpp) pripremaju vlasništvo izlaza i mapiraju indekse. [for_each_query](../../src/psi_parallel.h) raspodjeljuje nezavisne upite. [BulkIdIndex](../../src/psi_bulk_ids.h) i [GridIdIndex](../../src/psi_grid_ids.h) ostaju zajednički za čitanje.

## Reprodukcija nove studije

Koristi [komandu za Clang sa simbolima](../scaling-2026-12-13-windows/README.md) i Python 3.10+. LLVM-MinGW bin treba biti na PATH. Verzija izvršne datoteke za objavljena mjerenja odgovara SHA-256 iz [config.json](../scaling-2026-12-13-windows/config.json). Sljedeće komande iz korijena stvaraju novu seriju u zasebnoj mapi.

```powershell
New-Item -ItemType Directory results/ponavljanje -ErrorAction Stop
python tools/p07_compare.py results/ponavljanje/serija.csv
clang++ -O3 -std=c++20 -fopenmp tools/p07_triad.cpp -o build/p07_triad.exe
./build/p07_triad.exe | Set-Content results/ponavljanje/triad.csv -Encoding ascii
```

Za ponavljanje preporučene konfiguracije sa potpunom provjerom ID-jeva koristi sljedeću komandu.

```powershell
$env:OMP_DYNAMIC='FALSE'
$env:OMP_MAX_ACTIVE_LEVELS='1'
$env:PARLAY_NUM_THREADS='1'
./build/psi_parallel.exe --variant grid-ids --grid-size 256 --mode omp-dynamic --threads 4 --chunk 16 --n 200000 --m 2000 --groups 7 --dist clustered --seed 42 --w 0.1 --tree-life reuse --format csv
```

Nova serija je rekonstrukcija u aktivnom programu, sa sedam punih kontrola, 22 zagrijavanja i 154 mjerena procesa. Politika default znači da skripta uklanja OMP_WAIT_POLICY i eksplicitne postavke vremena aktivnog čekanja. Za ACTIVE i PASSIVE testira se zahtjev upućen OpenMP biblioteci. Nije snimljen trag stanja svake niti u tim pokretanjima.

Test tri vektora je samostalan mikrobenchmark. Svaka od devet kombinacija ima zagrijavanje i sedam mjerenja. Za svaki uzorak provjerene su stvarna veličina tima i vrijednosti izlaznog niza. Broj korisnih bajtova nije hardverski brojač memorijskog prometa.

## Izrada dokumenata

`python tools/p07_data.py` ponovo stvara index.html i sazetak.csv iz objavljenih CSV-ova. `python tools/p07_pdf.py` generiše PDF uz ReportLab i Windows fontove Arial. Tekst zaključaka i komentari u oba dokumenta odnose se na objavljenu seriju iz decembra 2026. Za novu seriju treba ponovo provjeriti zaključke.

## Završni prikaz i Intel izvori

Aplikacija grupiše sadržaj u pet cjelina: Projekat i upit, Performanse, Opterećenje, VTune i Izvještaji. Stari URL fragmenti ostaju podržani. Interaktivna simulacija je ilustrativna, dok su rezultati i grafikoni povezani sa sačuvanim mjerenjima. Intel mikroarhitekturni rezultati iz decembra 2026. su uspješno prikupljeni i zasebni su od ranijih sekvencijalnih profila. Novi Hotspots koristi drugi build i softversko uzorkovanje.

[Završni izvještaj PDF](P07-zavrsni-izvjestaj.pdf) · [Uređivi HTML izvještaj](P07-zavrsni-izvjestaj.html) · [Mikroarhitektura CSV](intel-paralelno-mikroarhitektura.csv) · [Hotspots CSV](intel-hotspots-funkcije.csv) · [Dodatni Intel podaci](podaci-intel/README.md).

Predložak `tools/p07_dashboard.html` i generator `tools/p07_data.py` koriste objavljene CSV ulaze; pokreni `python tools/p07_data.py` iz korijena i provjeri da ponovljeno generisanje ne mijenja `docs/odbrana/index.html`. Ne izvršavati generisanje izvještaja kao da ponavlja sama hardverska mjerenja.

Provjera Intel sažetaka prema objavljenim izvorima je `python tools/provjeri_intel_podatke.py`. Za provjeru navigacije, filtera, prostornog upita, grafikona, lokalnih linkova i dva ekrana koristi `node tools/test_dashboard.cjs` uz dostupan paket Playwright i njegov Chromium; na ovom računaru može se umjesto toga zadati `P07_CHROME` s putanjom do Chromea. Opcionalno, `P07_WEB_DIR` usmjerava provjeru na pripremljeni direktorij za objavu putem lokalnog HTTP servera. Provjera web-prikaza ne pokreće Windows CPU alat niti ponavlja VTune mjerenja.
