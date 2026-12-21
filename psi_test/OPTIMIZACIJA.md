# PSI • paralelna priprema i raspored niti

Raspakovati cijeli ZIP u kratak direktorij. Otvoriti psi_test/PSI-jezgre.csv i PSI-final.csv. Za ponavljanje pokrenuti test-all.cmd u kopiji jer prepisuje rezultate. Windows x64, MSVC 2022 Community s C++ alatima, AVX2 i Python 3. Skripte pretpostavljaju standardnu instalaciju Visual Studija. Koriste se originalna PSI zaglavlja sa dvije MSVC prilagodbe u lokalnoj kopiji iz compat.py. Nema preuzimanja. Starija uputstva GRUPE.md i SERIJE.md opisuju prethodne eksperimente.

## Izbor postavki

Intel i5-1145G7, četiri fizičke jezgre i osam logičkih procesora. Ulaz clustered, 200.000 tačaka, sjeme 42, 14.000 upita, stranica 0,1. Upiti se obrađuju zajedno. Rezultat svakog upita je raspon svih njegovih ID-jeva, dostupan do idućeg poziva process. Ponovna upotreba izlaznog prostora ne znači čuvanje prethodnih odgovora.

U tune.cpp prvo se ispituju listovi 16, 32 i 64 s novim upisom i list 32 sa starim upisom (oznaka 0) za mreže 8, 16 i 32 po osi. Drugi krug ispituje četiri veličine dinamičkog bloka i tri broja dijelova pripreme. Za svaku kombinaciju se minimizira medijan zbira vremena na 4 i 8 niti iz pet grupa, nakon zagrijavanja. Dva kruga su u pilot.csv redom, po 144 reda. Odabrane postavke su zapisane u chosen.txt. Ovo je pretraga u dva koraka, bez garancije globalnog optimuma.

## Rezultati

PSI-final.csv predstavlja 11 mjerenja nakon zagrijavanja. Ulaz 42 ponavlja iste pravougaonike, a novi mijenja upite sa sjemenima 31000 do 31010. Rolling je prethodna implementacija s ponovnom upotrebom memorije. Parallel je nova varijanta s istim režimom memorije, a fresh koristi novi izlazni prostor pri svakom pozivu. Uključeno je planiranje svake grupe, pretraga i upis. Izgradnja PSI stabla, pakovanje indeksa, izgradnja stalne mreže gustine, generisanje, provjera i oslobađanje izlaza nisu uključeni. Negativna promjena trajanja znači kraće vrijeme.

PSI-jezgre.csv je zasebna provjera od 21 mjerenja sa novim upitima (66000 do 66020), na postavkama 64, 8, 64, 4 iz prvog odabira. pin.cpp zadržava te postavke i kada se na drugom računaru izabere druga kombinacija. Raspored najprije dodjeljuje po jednu nit svakoj fizičkoj jezgri, zatim koristi dodatne logičke procesore. U izmjereno vrijeme uključeni su postavljanje i vraćanje afiniteta na Windowsu. Redoslijed konfiguracija je promiješan. Za svaki režim se ubrzanje računa prema jednoj niti tog režima. Kvartili su inkluzivni. Sirovi podaci su final.csv i affinity.csv, rep -1 je zagrijavanje.

## Upotreba

Primjer u pin.cpp. Koristiti seq_experiment::Tree<0,0,64>, PsiAligned i Occupancy nad istim skupom tačaka iz jediničnog kvadrata. Instancu ParallelOutput zadržati kroz pozive. Pozvati out.process(idx,grid,q,4,{8,64,4}) za četiri niti. Afinitet je opcionalan i implementiran u pin.cpp za MSVC, jedan procesorski skup i do osam niti. Planiranje koristi tri razreda gustine, paralelno brojanje i razvrstavanje po centru upita. Pri promjeni tačaka ponovo izgraditi stablo, indeks i mrežu. Provjere su za uniformno generisane pravougaonike nad clustered tačkama. Svi završni rezultati poređeni su po ID-jevima s odgovarajućim BulkIdIndex za istu veličinu lista.
