# PSI · mjerenja na Intel Core i5-1145G7

[Izvještaj](../docs/odbrana/P07-zavrsni-izvjestaj.pdf) · [Grafikoni](../docs/odbrana/PRIKAZ.md) · [Podaci za objavljene grafikone](../docs/odbrana/psi/)

Programi koriste izvore projekta i PSI iz podmodula. Pokreni `git submodule update --init --recursive` u korijenu projekta. Potrebni su Windows x64, AVX2, Python 3.10+ i Visual Studio 2022 Community s C++ alatima. Ako koristiš drugu instalaciju, prilagodi putanju do vcvars64.bat. Mjerenja pokreći pojedinačno jer zamjenjuju lokalne CSV datoteke.

1. `long.cmd` prvo mjeri jednu nit najmanje 330 s, pa na četiri niti poredi direktnu obradu i bakete. Rezultati su u long.csv i long_threads.csv. Kolona tree_s je dio setup_s, a prep_s dio batch_s. Vrijedi total_s = setup_s + batch_s. Provjera svih ID-jeva i generisanje upita su izvan mjerenja.
2. `tree64.cmd` poredi gradnju na jednoj i četiri niti u tree64.csv. Zasebna instrumentirana verzija zapisuje rad i procijenjeno čekanje u tree64_profile.csv.
3. `pin16.cmd` poredi 1, 2, 4, 8, 12 i 16 niti uz vezivanje i bez njega. Podaci su u affinity16.csv i PSI-16.csv. Detalji su u [NITI-16.md](NITI-16.md).

Ove izvedbe koriste vlastite izvršne programe. Postojeći psi_parallel ostaje dostupan za ponavljanje ranijih mjerenja. [Grupe](GRUPE.md), [serije](SERIJE.md) i [optimizacija](OPTIMIZACIJA.md) opisuju razvoj rješenja.

## Raniji eksperiment na ravnomjernoj raspodjeli

Otvoriti PSI-izvjestaj.html u pregledniku. Sve slike su ugrađene i izvještaj radi bez interneta. Za PDF koristiti opciju štampanja u pregledniku. U priloženom ZIP-u je samostalni eksperiment iz projekta, sa izvornim datotekama potrebnim za pokretanje. Postojeći psi_parallel ostaje dostupan u repozitoriju bez promjene ponašanja.

## Pokretanje

Za Windows x64 koristiti CPU s AVX2, Visual Studio 2022 Community s C++ alatima, Python 3.10+ i PowerShell. Izdvojiti arhivu u kratak direktorij. Direktoriji psi_test, src i reference moraju ostati jedan pored drugog. U drugačijoj instalaciji prilagoditi putanju do vcvars64.bat u build.cmd i extra.cmd.

- Za ponavljanje u kopiji pokrenuti psi_test/run.cmd. Novi rezultati zamjenjuju CSV i slike u toj kopiji. Sam serijski dio cilja 330 sekundi. Cijeli eksperiment sa provjerama, dvije paralelne obrade i dodatnim mjerenjima traje duže.
- Za kraću funkcionalnu provjeru u zasebnoj kopiji otvoriti cmd u psi_test, izvršiti build.cmd pa main.exe 2. Nakon uspjeha izvršiti extra.cmd, pool.cmd, pool.exe i report.cmd.
- Za regenerisanje izvještaja iz već sačuvanih podataka dovoljan je report.cmd. Ako lokalna politika ograničava PowerShell skripte, gotov HTML i PNG datoteke se i dalje mogu pregledati.
- Kod greške pri kompajliranju pregledati build.log, tree.log ili control.log. Za valjano mjerenje program main.exe treba završiti s oznakom OK. Kodovi 2–5 su greške provjere duge obrade, 6–9 greške dodatne kontrole.

## Implementacija

psi_fast.h nudi PsiFast<Tree> nad postojećim PSI stablom. Nakon poziva tree.build napraviti p07::PsiFast<Tree> index(tree) pa pozivati index.query(rect, p07::ispravan(rect), ids). Indeks je za čitanje. Nakon promjene stabla napraviti novi indeks. Svaki upit koristi svoj izlazni vektor. Podržani ulaz u eksperimentu su konačne 2D koordinate sa jedinstvenim položajima, kao kod uniformnog generatora. AVX2 ostavlja koordinate u dvostrukoj preciznosti.

core.h koristi Parlay raspoređivač za originalni PSI build, a OpenMP za disjunktne blokove upita. Test sa bucketima grupiše upite po centrima i čuva originalne pozicije rezultata. Program ne mijenja tačke niti zapamćuje rezultate prethodnih upita.

compat.py za MSVC stvara lokalna zaglavlja u compat. Zamjenjuje dvije uske friend deklaracije deklaracijom friend base_type i usklađuje naziv tipa u ograničenju knn_binary. Izvorna PSI zaglavlja ostaju netaknuta. instrument.py priprema posebnu kopiju zaglavlja Parlay raspoređivača samo za tree_profile.cpp. Njeno mjerenje nikada se ne koristi za izračun ubrzanja.

## Podaci

- times.csv sadrži sekunde izgradnje, pakovanja, pripreme, petlje upita i ukupnog vremena. Zajednička izgradnja se jednom pripisuje svakom paralelnom režimu. U prep_s je obuhvaćena priprema reda upita do ulaska u OpenMP. Oslobađanje privremenog niza redoslijeda na izlasku iz funkcije nije obuhvaćeno. Izlazni vektori se koriste ponovo.
- workers.csv daje rad i čekanje svake niti u sekundama, broj upita i pogodaka. Rad je vrijeme od početka petlje do završne barijere, a čekanje vrijeme prolaska kroz tu barijeru. Podaci ne predstavljaju hardverske brojače.
- tune.csv daje sedam nezavisnih grupa za izbor mreže. side.txt sadrži broj ćelija po osi. Izbor se pravi među mrežama, a odluka o korištenju bucketa na zasebnom dugom testu.
- builds.csv mjeri izgradnju sa jednom i četiri niti. tree_profile.csv daje rad i preostalo vrijeme bez zadatka svake niti tokom zasebnih 11 izgradnji.
- pool.csv sadrži dodatnih 11 poređenja izgradnje po broju niti s isključenim uspavljivanjem neaktivnih radnika.
- paired.csv daje 15 grupa sa po deset konfiguracija. Redoslijed se mijenja deterministički. Nema vremena izgradnje u ovom CSV-u.
- Tačke se generišu jednom sa sjemenom 42, pravougaonici sa sjemenima od 1000, 100000 i 900001 za dugi, izborni i kontrolni test. Svi testovi koriste N=524288, M=32768 po grupi, w=0,02. Broj grupa u dugom testu zavisi od računara. Provjera izlaza i generisanje upita se ne mjere.

## Izvori

- amilababic4/batched-spatial-queries 91541f3a73dc5be4d13cdbe4c16e5de6f6d98b46
- ucrparlay/SpaceTreeLib 098365bf0f4f3d8804f8665e36796b3ae267c464
- cmuparlay/parlaylib 36459f42a84207330eae706c47e6fab712e6a149
- Forceflow/libmorton 7923faa88d7e564020b2d5d408bf8c186ecbe363

Licence i obavijesti o autorstvu nalaze se u direktorijima biblioteka. Hilbert Curve implementation copyright 1998, Rice University.
