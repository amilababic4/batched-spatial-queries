# V0–V2 · Sekvencijalno, OpenMP static i OpenMP dynamic

Sačuvani izvorni kod iz `P07.zip` koristi isti program za ova tri mjerenja. U izvornom fajlu [psi_parallel.h](src/psi_parallel.h) vide se sekvencijalna petlja te OpenMP rasporedi static i dynamic. U VTuneu su se mijenjali argumenti pokretanja.

| Iteracija | Profil | Argumenti u glavnom scenariju |
|---|---|---|
| V0 | r000hs | `--variant buffer --mode seq --threads 1` |
| V1 | r001hs | `--variant buffer --mode omp-static --threads 4` |
| V2 | r002hs | `--variant buffer --mode omp-dynamic --threads 4 --chunk 16` |
