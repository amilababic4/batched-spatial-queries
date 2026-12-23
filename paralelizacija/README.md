# Paralelna obrada prostornih upita

**[Intel Core i5-1145G7 · Završni izvještaj (PDF)](../docs/odbrana/P07-zavrsni-izvjestaj.pdf)** · [Interaktivni izvještaj](https://raw.githack.com/amilababic4/batched-spatial-queries/aca9847ba7b7b7792ad58781926599ac1ec210ae/index.html#izvjestaj) · [Poređenje algoritama](https://raw.githack.com/amilababic4/batched-spatial-queries/aca9847ba7b7b7792ad58781926599ac1ec210ae/index.html#poredjenje)

## KD-stablo

`build.cmd` gradi psi_parallel za Windows x64. Glavna putanja koristi KD-stablo sa 64 tačke po listu, prefiksne zbirove, 3 razreda procijenjenog broja pogodaka, mrežu 8 × 8, četiri dijela pripreme i OpenMP dynamic s blokovima od 64 upita. Parametar `--threads` bira broj niti. Opcija `--thread-stats` ispisuje rad i čekanje u sekundama po niti. Program dodatno prenosi rezultate u redove radi provjere i kontrolnog zbira.

Za ponavljanje mjerenja koristi skripte pojedinačno na Windowsu s MSVC 2022 Community, AVX2 i Pythonom 3. Skripte pretpostavljaju inicijalizovane podmodule i standardnu putanju Visual Studija.

- `long.cmd` prvo mjeri serijsku obradu najmanje 330 s, zatim isti posao s baketima i bez njih na četiri niti. Provjerava sve različite grupe prema BulkIdIndex.
- `pin16.cmd` poredi 1, 2, 4, 8, 12 i 16 niti s vezivanjem i bez vezivanja na izgrađenom indeksu. Nakon zagrijavanja koristi 21 grupu i provjerava sve ID-jeve.
- `tree64.cmd` mjeri gradnju na jednoj i četiri niti. Posebna verzija mjeri vrijeme sa zadatkom i bez njega u raspoređivaču Parlay.

Mjerenja ostaju lokalna. Ponovljeno pokretanje prepisuje prethodne lokalne izlaze. Grafikoni u aplikaciji su sažeci zabilježenih serija.


## Brute force

`build_brute.cmd` gradi samostalni program i pokreće provjeru rubnih slučajeva. Program koristi OpenMP i AVX2. Za ovaj program nije potrebna PSI biblioteka. Parametri `--n`, `--m`, `--groups`, `--seed`, `--w`, `--dist` i `--threads` odgovaraju parametrima KD programa. Provjera se izvršava poslije mjerenja. Opcija `--no-check` je isključuje.

`brute.cmd` pokreće usporedni eksperiment. Za njega su potrebni i podmoduli jer koristi BulkIdIndex za provjeru ID-jeva. Stablo se koristi isključivo za provjeru, a njegova gradnja i poređenje rezultata izostavljeni su iz vremena pretrage.

1. Dugi test koristi jednu vezanu nit do najmanje 310 sekundi, zatim obrađuje iste grupe na četiri vezane niti. Uključen je jednokratni trošak izdvajanja koordinata. Za svaku od 64 različite grupe provjeravaju se svi ID-jevi.
2. Skaliranje na 1, 2, 4, 8, 12 i 16 niti koristi upite iz pin16.cpp. Konfiguracije sa i bez vezivanja se nasumično izmjenjuju. Zagrijavanje se odbacuje. Preostalih 21 uzorak po konfiguraciji uključuje pretragu i upis uz ponovnu upotrebu memorije. Za svako izvršenje provjeravaju se svi ID-jevi.
3. Medijan i kvartili računaju se inkluzivno. Ubrzanje je omjer medijana jedne i p niti unutar istog režima, a efikasnost je ubrzanje podijeljeno brojem niti. Obje osnovice koriste AVX2.

Izlazne datoteke brute_long.csv, brute_progress.txt i brute_scaling.csv ostaju lokalne.
