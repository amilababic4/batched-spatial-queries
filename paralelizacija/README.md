# Paralelna obrada PSI upita

`build.cmd` gradi psi_parallel za Windows x64. Glavna putanja koristi KD-stablo sa 64 tačke po listu, prefiksne zbirove, 3 razreda procijenjenog broja pogodaka, mrežu 8 × 8, četiri dijela pripreme i OpenMP dynamic s blokovima od 64 upita. Parametar `--threads` bira broj niti. Opcija `--thread-stats` ispisuje rad i čekanje u sekundama po niti. Program dodatno prenosi rezultate u redove radi provjere i kontrolnog zbira.

Za ponavljanje mjerenja koristi skripte pojedinačno na Windowsu s MSVC 2022 Community, AVX2 i Pythonom 3. Skripte pretpostavljaju inicijalizovane podmodule i standardnu putanju Visual Studija.

- `long.cmd` prvo mjeri serijsku obradu najmanje 330 s, zatim isti posao s baketima i bez njih na četiri niti. Provjerava sve različite grupe prema BulkIdIndex.
- `pin16.cmd` poredi 1, 2, 4, 8, 12 i 16 niti s vezivanjem i bez vezivanja na izgrađenom indeksu. Nakon zagrijavanja koristi 21 grupu i provjerava sve ID-jeve.
- `tree64.cmd` mjeri gradnju na jednoj i četiri niti. Posebna verzija mjeri vrijeme sa zadatkom i bez njega u raspoređivaču Parlay.

Mjerenja ostaju lokalna. Ponovljeno pokretanje prepisuje prethodne lokalne izlaze. Grafikoni u aplikaciji su sažeci zabilježenih serija.

