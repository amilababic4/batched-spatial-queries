# PSI • promjenjive grupe upita

U izdvojenoj arhivi pokrenuti psi_test/serije.cmd u kopiji jer rezultati zamjenjuju rolling.csv i PSI-serije.csv. Potrebni su Windows x64, Visual Studio 2022 Community C++, Python 3 i AVX2. Prilagodbe za MSVC su iste kao u GRUPE.md. Nema dodatnih preuzimanja. Ovo je zaseban program u projektu.

## Ulaz i poređenje

200.000 tačaka, clustered, seed 42, w 0,1, 14.000 upita. Prvi ulaz 42 zadržava iste upite. Drugi ulaz novi generiše nove pravougaonike za svako od 11 mjerenja (sjeme 12345 + broj ponavljanja od 0). Svih 15 konfiguracija dobija iste upite u datom ponavljanju. Redoslijed je permutovan. Rep -1 služi za zagrijavanje. Izlazi su provjereni po svim ID-jevima prema PSI BulkIdIndex. Izmjerena vremena su na Intel i5-1145G7 uz MSVC /O2 /arch:AVX2. Q1 i Q3 su inkluzivni kvartili.

- Stara (0) koristi prethodni stream sa sedam grupa po 2.000, tri razreda gustine i svježim izlaznim nizom.
- Nova (1) uključuje trošak mreže, pripremu, novi izlazni prostor i pretragu. Trošak mreže izmjeren je jednom i dodan svakom uzorku. To je procjena prvog poziva. PSI stablo i upakovani indeks već su izgrađeni u svim režimima.
- Ponovna memorija (2) koristi postojeću mrežu za iste tačke i izlazni prostor prethodno dodijeljen na zagrijavanju. Mjeri novu pripremu i pretragu, uključujući eventualni rast prostora. Ne čuva rezultate prethodnih upita. Jednokratna mreža traje 0,5153 ms na ovom pokretanju.
- Medijan ukupnog vremena je izračunat iz pojedinačnih ukupnih vremena. Petlja i priprema imaju zasebne medijane. Ubrzanje i efikasnost koriste medijan jedne niti iste konfiguracije. Generisanje, provjera i oslobađanje izlaza nisu uključeni.

## Korištenje

Obje nove varijante traže da svih 14.000 upita bude dostupno odjednom. Unutar tri razreda gustine upiti se prebrojavanjem raspoređuju u mrežu 32 × 32 po centru pravougaonika. Preskaču se sigurno prazni upiti. Jedna OpenMP petlja dynamic,16 obrađuje sve zadatke i čuva izvorni redoslijed rezultata.

Uz PsiStream<Tree> idx(tree) kreirati p07::Occupancy grid(pts) jednom i p07::RollingOutput out. Za svaku novu grupu q pozvati out.plan(grid,q) pa out.run(idx,q,n). Rezultat out[i] važi do narednog planiranja. Mreža, PSI stablo i indeks moraju pripadati istom skupu tačaka. Nakon izmjene tačaka izgraditi ih ponovo. Između plan i run ne mijenjati upite. Koristiti pozitivan broj niti. Zadržavanje izlaznog prostora povećava upotrebu memorije između poziva.

Za izvorne tri grupe i način testiranja prethodnih eksperimenata pogledati GRUPE.md.
