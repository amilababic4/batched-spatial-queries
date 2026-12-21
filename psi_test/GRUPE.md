# PSI • clustered • tri grupe upita

Izdvojiti cijelu arhivu i otvoriti psi_test/rezultati.csv. Redovi stream-5 su konačna varijanta. Pokretanje ponovi.cmd u kopiji ponovo mjeri stream i prepisuje stream.csv i rezultate. Potreban je Windows x64, AVX2, Python 3 i Visual Studio 2022 Community s C++ alatima. Za druge instalacije prilagoditi vcvars64.bat. Ovaj modul je zaseban test u projektu. Izvorni program i web stranica nisu izmijenjeni.

## Uslovi

Intel i5-1145G7, MSVC /O2 /arch:AVX2, originalno PSI stablo, 200.000 tačaka, clustered, w=0,1, seed 42, 7 grupa po 2.000 upita. OpenMP dynamic, blok 16. Jedno zagrijavanje (rep=-1) nije u statistici. Izvorni Ryzen test koristi drugi računar i ima različit kontrolni zbir. Poređenja koristiti samo unutar ove serije. Za svaki prolaz je provjerena potpuna jednakost ID-jeva u svim redovima s lokalnim izvornim BulkIdIndex.

## Šta radi stream

density.h gradi mrežu 256 × 256 i dvodimenzionalne prefiksne sume. Svi pogoci upita moraju pripadati ćelijama koje upit dodiruje. Njihova ukupna populacija daje sigurnu gornju granicu. Od 14.000 upita, 2.572 imaju granicu od najmanje 4.096, 2.245 od 256 do 4.095, a 9.183 manje od 256. Prvo se obrađuju najteži upiti svake grupe. Sigurno prazni se preskaču.

stream.h koristi gornju granicu da odredi disjunktne izlazne raspone poravnate na 64 bajta. psi_stream.h pretražuje PSI stablo uz AVX2. Rezultati se pišu direktno, uključujući netemporalne upise, uz ogradu prije barijere. Svaki rezultat result[i] je pogled na ID-jeve važeći tokom života BatchOutput i do naredne obrade. Plan se smije koristiti samo za iste tačke i upite, konačne koordinate iz [0,1], ispravne pravougaonike i pozitivan broj niti i veličinu grupe. Rezervisani prostor može biti veći od broja pogodaka. Ne pamte se odgovori na upite.

## Mjerenja

- cold mjeri prvu pretragu u novom izlaznom prostoru. Najbliže je koloni query_ms sa slike.
- total obuhvata planiranje, rezervaciju izlaza i cold. Generisanje, gradnja i pakovanje već postojećeg PSI indeksa, provjera i oslobađanje izlaza nisu uključeni.
- warm je kompletna ponovljena pretraga istih pravougaonika sa istim planom i izlaznim prostorom. Ne uključuje pripremu. Nije mjerodavna za jednokratne upite.
- S=T1/Tp, E=100*S/p u istoj fazi i varijanti. Medijani se računaju zasebno, Q1 i Q3 inkluzivnom metodom. Konačna serija ima 11 mjerenja po broju niti, istraživačke serije po 7.

Za ranije probe pokrenuti density.cmd pa density.exe > density.csv i locality.cmd pa locality.exe > locality.csv u cmd.exe, potom python summarize.py. Oznaka 0 predstavlja Mortonov redoslijed bez rezervisanja, 1 tri grupe bez rezervisanja, 2 tri grupe sa zasebnom rezervacijom za svaki vektor, 3 dodatno Mortonovo sortiranje unutar grupa, 4 isto uz blok 4. Konačna varijanta 5 mijenja i raspored memorije i način pisanja. Njen ukupni dobitak ne treba pripisati samo grupisanju.

Biblioteke su iz projekta amilababic4/batched-spatial-queries, commit 91541f3, PSI 098365b. compat.py generiše izdvojene MSVC prilagodbe deklaracija. Licence su uz izvorne datoteke. Hilbert Curve implementation copyright 1998, Rice University.
