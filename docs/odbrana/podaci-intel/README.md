**[Glavni izvještaj · Intel Core i5-1145G7](../P07-zavrsni-izvjestaj.pdf)**

# Intel mjerenja za završnu analizu

Ovaj folder sadrži dostupne izvorne izvoze. Nisu svi podaci prikupljeni istim buildom ili protokolom.

- `mjerenja.csv`: GCC 16.1, V5, dynamic 16; po jedno zagrijavanje i pet mjerenih procesa, 1, 2, 4, 8 i 12 niti. Polje `query_ms` mjeri sedam grupa bez gradnje.
- `radnici-4.csv` i `radnici-8.csv`: odvojeni dijagnostički prolazi; redovi `worker,grupa,niti,radnik,upiti,pogoci,aktivno_ms`, mjerenje vremena svakog upita dodaje trošak.
- `provjera-puna.txt`: GCC kontrola svih 14.000 upita; `provjera-clang.txt`: zasebna kontrola Clang/LLVM OpenMP builda za Hotspots.
- `hotspots-summary.tsv` i `hotspots-funkcije.tsv`: VTune 2026.7 softverski Hotspots, Clang 22.1.7, LLVM OpenMP 22.1.7, četiri niti, 100 prolaza. Direktna vremena funkcija su CPU vrijeme, ne proteklo vrijeme.
- Datoteke `../intel-vtune-summary-{1,2,4,8}.tsv` su zasebni hardverski Microarchitecture Exploration profili GCC/libgomp builda. Putanja korisnika i ime računara uklonjeni su iz objavljenih kopija; originali ostaju lokalno. Mjerne vrijednosti nisu izmijenjene.
- `../intel-paralelno-opterecenje.csv`: GCC, jedno pokretanje po konfiguraciji, 100 prolaza; decimalne vrijednosti koriste zarez unutar citiranih CSV polja.

Podaci se odnose na Intel i7-1355U. Sažeci nisu kompletni VTune profili i ne mogu se otvoriti kao `.vtune` rezultat. Potpuni profili, PDB, izvršna datoteka, pokušaji profiliranja i skripte ostaju na izvornom računaru u `STELEKS/prs_analiza`.
