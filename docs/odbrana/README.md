# P07 · Materijal za odbranu

[Izvještaj od osam stranica](P07.pdf) · [Interaktivni pregled](index.html) · [Sažetak](sazetak.csv) · [Sirovi podaci](serija.csv) · [Memorija](triad.csv)

Za interaktivni pregled otvori lokalni index.html u pregledniku. Na GitHubu preuzmi HTML preko Download raw file. Sva mjerenja potrebna za interakciju ugrađena su u datoteku. Za lokalne poveznice na PDF i CSV ostavi datoteke u istoj mapi.

## Demonstracija od tri minute

1. U korijenu projekta pokreni `.\tools\p07_demo.cmd -Analysis check`. Pokaži provjeru 14.000 upita.
2. Dvoklikni `tools\VTune.cmd`. Opcija 7 otvara interaktivni pregled. U kartici Prostorni upit povuci pravougaonik i promijeni indeks. Porede se svi ID-jevi sa iscrpnom pretragom. Primjer koristi 220 tačaka u JavaScriptu, sa pojednostavljenim pravilima podjele, bez mjerenja performansi.
3. Vrati se na Verzije V0–V6. Odaberi V4 i V6, pa promijeni mjeru sa Upiti na Ukupno. Objasni razliku u vremenu gradnje. Zasebna kartica Niti i blokovi koristi [raniju studiju skaliranja](../scaling-2026-12-13-windows/README.md).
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
