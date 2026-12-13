# Demonstracija P07 na Windowsu

U terminalu iz korijena projekta pokreni komande jednu po jednu. Na mjernom laptopu već postoji build/psi_parallel.exe sa simbolima i lokalni LLVM-MinGW. Za novi računar prvo slijedi [upute za izgradnju](README.md). CMD pokretač koristi PowerShell 7. Pri novom pokretanju svaka analiza dobiva svoj direktorij u build/demo.

```powershell
.\tools\p07_demo.cmd -Analysis check
.\tools\p07_demo.cmd -Analysis hotspots
.\tools\p07_demo.cmd -Analysis threading -Threads 4
.\tools\p07_demo.cmd -Analysis threading -Threads 8 -Mode omp-guided
.\tools\p07_demo.cmd -Analysis saved
```

Prvo pokaži potvrdu da se svi ID-jevi za 14.000 upita slažu s brute forceom. Zatim otvori odgovarajuću datoteku .vtune iz ispisane mape u VTune Profileru. U Hotspots potraži p07_obidji_cvorove. U Threading pogledaj Effective CPU Utilization, Spin and Overhead Time i _kmpc_barrier. Za poređenje samo broja niti ostavi isti Mode i promijeni Threads. Posljednja komanda čita ranije snimljene CSV datoteke čak i bez pokrenutog profilera.

## Šta se može pokazati uživo

Novi kontrolni prolaz kroz 200.000 tačaka i sedam grupa po 2.000 upita vratio je 27.367.400 ID-jeva, uz provjeru svih upita. V5 default, dynamic 16, četiri niti, seed 42, clustered, w=0,1. Odvojeni Hotspots prolaz sa 30 ponavljanja trajao je 2,407 s, sa 0,935 CPU s u p07_obidji_cvorove. Novi Threading profil trajao je 2,271 s uz 23,9% efektivne iskorištenosti i 0,140 CPU s na _kmpc_barrier. To su pojedinačna mjerenja iz demonstracije. Sljedeći graf prikazuje raniju uparenu seriju iz [vtune.csv](vtune.csv).

![Iskorištenost i CPU vrijeme na barijeri](vtune-threading.png)

Prelazak sa 8 na 16 softverskih niti uz 8 logičkih procesora povećao je vrijeme na barijeri kod oba rasporeda. Kod dynamic 16 efektivna iskorištenost pala je sa 32,8% na 19,7%. Ovaj postotak mjeri iskorištenost procesora tokom profilisanog procesa. Retiring opisuje udio procesorskih resursa iskorištenih za uspješno završene instrukcije i ne može se izračunati iz ovog postotka.

## Provjera hardverske podrške

```powershell
.\tools\p07_demo.cmd -Analysis uarch-exploration
.\tools\p07_demo.cmd -Analysis memory-access
.\tools\p07_demo.cmd -Analysis status
.\tools\p07_demo.cmd -Analysis cpi
.\tools\p07_demo.cmd -Analysis assess
.\tools\p07_demo.cmd -Analysis amd
```

Prve dvije komande na Ryzen 5 2500U vraćaju grešku. VTune 2026.7.0 prijavljuje da analiza nije dostupna za mikroarhitekturu ovog računara. Memory Access dodatno prijavljuje Architectural Performance Monitoring version 0. Uključivanje drugog rasporeda ili drugog broja niti ne mijenja podršku za brojače.

AMD uProf 5.3.521 je pri provjeri info --system prijavio Core PMC, L3 PMC, DF PMC, UMC PMC i IBS kao No. Hypervisor Enabled je Yes, dobavljač Microsoft Hyper-V. Windows prijavljuje VirtualizationBasedSecurityStatus 2, a wpr -pmcsources prikazuje samo Timer. CPI i Assess vraćaju Core PMC counters are not available. IBS javlja da brojači nisu dostupni. Samo prisustvo hipervizora ne dokazuje da je jedini uzrok. Nisu mijenjane postavke Windows zaštite ni virtualizacije.

## AMD uProf

Posljednja komanda traži AMD vremensko uzorkovanje (tbp). [AMD podaci](amd.csv) sadrže collection.schedule.elapsed iz šest završenih session.uprof datoteka. Svaka ima četiri niti i 30 prolaza. Četiri sesije su TBP s PDB simbolima, jedna TBP s CMake Release izvršnom datotekom i jedna Hotspots. Snimljene su pri dijagnostici izvoza. Različite postavke i troškovi profilera ograničavaju poređenje. Osa predstavlja trajanje cijele sesije uključujući dodatne prolaze.

![AMD trajanje snimanja](amd.png)

AMD CLI prijavio je završetak prikupljanja, ali se srušio pri prevođenju sirovih uzoraka (0xC0000005). Ponovni izvoz dao je samo zaglavlje. Kasniji pokušaj serije za više veličina tima zaustavljen je jer CLI više nije odgovarao. Zato nema AMD podataka po funkcijama, CPI, IPC, promašaja keša ni četiri mikroarhitekturne kategorije. Pokretač nakon 30 sekundi čekanja na AMD prikazuje ranije snimljene rezultate i vraća kod 124. Za hardversku demonstraciju treba sistem na kojem konkretni profiler podržava procesor i ima pristup brojačima.

Za ponovno crtanje koristi `python tools/p07_demo_plots.py` uz matplotlib. Opcija `--extract` ponovo čita šest lokalnih sesija. Sirovi profili ostaju lokalni zbog privatnih putanja i metapodataka.

Za novu AMD seriju nakon oporavka CLI-ja koristi PowerShell 7 i .\tools\p07_amd.ps1. Skripta čuva odvojeni CSV u build, sa zagrijavanjem i tri uzorka za svaku konfiguraciju. Ova serija nije završena na mjernom laptopu.
