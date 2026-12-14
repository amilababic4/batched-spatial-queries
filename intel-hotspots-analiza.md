# VTune Hotspots: paralelni PSI s debug simbolima

## Konfiguracija

Snimanje 14. decembra 2026. na Intel Core i7-1355U, Windows 11, Intel VTune 2026.7, Clang 22.1.7, LLVM OpenMP 22.1.7. Optimizovani build koristi `-O3 -DNDEBUG -g -gcodeview -fno-omit-frame-pointer`, CodeView/PDB i profilne markere. Profil je korisničko softversko uzorkovanje, ne nova hardverska mikroarhitekturna analiza.

V5 `bulk-local`, OpenMP dynamic, četiri niti, blok 16; 200.000 tačaka; sedam grupa po 2.000 upita; clustered, širina 0,1, seed 42; indeks se ponovo koristi. Profil ima 100 prolaza, uključujući prvi. Ponovljeni prolazi koriste indeks i kapacitet izlaza; profil obuhvata pripremu i gradnju. Profilirana provjera isključena je pomoću `--no-check`.

## Nalazi

VTune Summary navodi 1,452 s proteklog vremena i 4,063 CPU sekunde za cijeli profil. CPU sekunde sabiraju vrijeme svih niti; nisu isto što i proteklo vrijeme. Sljedeći udjeli odnose se na **direktno CPU vrijeme funkcije (self)** u ovom profilu, a ne na vrijeme s pozvanim funkcijama.

| Funkcija | CPU s | Udio CPU vremena | Tumačenje |
|---|---:|---:|---|
| `p07_obidji_cvorove` | 1,015 | 25,0% | Obilazak čvorova pomoćnog indeksa. |
| `p07::unutra` | 0,795 | 19,6% | Provjera pripadnosti tačke pravougaoniku. |
| `std::vector<int>::insert` | 0,650 | 16,0% | Umetanje raspona ID-jeva u izlazni vektor. |
| `p07_provjeri_tacke_lista` | 0,404 | 9,9% | Provjera tačaka u listu. |
| `std::vector<int>::push_back` | 0,393 | 9,7% | Dodavanje pojedinačnih ID-jeva u izlaz. |

Preostale funkcije čine 19,9% prema VTune Summary izvještaju. VTune navodi ukupno 0,398 CPU s kao Spin Time, od čega je 0,370 CPU s označeno kao Other; to nije dovoljno da se sav trošak čekanja pripiše određenoj barijeri. Dio lokacija u `libomp.dll` i sistemskim bibliotekama ostaje bez imena, ali ključne funkcije projekta sada su razriješene.

Ovaj jedan profil upućuje na obilazak, granične provjere i rad s izlaznim vektorima kao smjerove daljnjeg ispitivanja. Bez odvojenog eksperimenta nije moguće iz `insert` i `push_back` brojeva odrediti koliko otpada na kopiranje, grananja ili alokaciju, niti je moguće pretpostaviti da bi određena izmjena ubrzala program. `p07::unutra` i `p07_provjeri_tacke_lista` su zasebna direktna vremena u izvještaju; ne treba ih tumačiti kao potpuno nezavisne faze bez pregleda stabla poziva.

## Provjera

Program je u zasebnom pokretanju na istom glavnom ulazu provjerio svih 14.000 lista ID-jeva prema brute-forceu. Rezultat: 27.376.150 pogodaka i kontrolni zbir 18993279572017061. Osim toga, mala kontrola s četiri niti i 219 upita je prošla. Brojevi profila i odvojenog kontrolnog prolaza imaju isti broj pogodaka i zbir. Profilni build koristi Clang i LLVM OpenMP; raniji Intel mikroarhitekturni profili koristili su GCC i libgomp, pa se njihova vremena i udjeli ne smiju tumačiti kao upareno mjerenje istog binarnog fajla.

## Otvaranje i izvori

U Intel VTune Profileru izaberi **Open Result** i otvori `profil_sa_simbolima/hotspots-4/hotspots-4.vtune`. U **Bottom-up** izaberi grupisanje po funkciji i pregledaj **CPU Time: Self**; u prikazu poziva obrati pažnju na razliku između direktnog i ukupnog vremena. Cijeli folder `hotspots-4` mora ostati zajedno. Uz njega sačuvati `psi_parallel.exe` i odgovarajući `psi_parallel.pdb`, jer se simboli odnose na taj build.

Kompletni VTune rezultat i originalne datoteke ostaju na računaru u lokalnom folderu `prs_analiza/profil_sa_simbolima`; u repozitoriju su dostupni sažeti podaci `intel-hotspots-funkcije.csv` i `podaci-intel/hotspots-funkcije.tsv`. Izvorni podaci lokalno: `summary.csv`, `hotspots-funkcije.csv` (oba tabulatorom razdvojena), `provjera-puna.txt`, `sha256.txt` i kompletan VTune folder. Skripta za reprodukciju builda je `../izgradi_simboli.ps1`. Izvršni fajl SHA-256: `2CDCB83B1BE08FAF49050933219963BC7F25AFAAF26EB190444A5A72A3EF8EF6`; PDB SHA-256: `335D0324D4CBA405ECBED6A67233230913FFCA849831998B0CC6C7CF79D032E5`.
