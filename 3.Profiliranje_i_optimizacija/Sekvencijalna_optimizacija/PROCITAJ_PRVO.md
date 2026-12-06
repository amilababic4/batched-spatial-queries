# PRS - sekvencijalno profiliranje i optimizacija

- **Za čitanje i predaju:** [Brute-force V1–V4](Izvjestaj_Brute_Force_V1_V4.pdf) i [PSI KD-stablo](Izvjestaj_PSI_KD_Stablo.pdf). Raniji zbirni izvještaj je `Izvjestaj_sekvencijalna_optimizacija.pdf`.
- **Konačni projektni program:** `../../src/psi_seq_next.cpp` i `../../src/psi_seq_experiments.h` s CMake ciljem `psi_seq_next`. `psi_seq_opt` je referenca najnovije studije, a `psi_seq` referenca ranijeg poređenja. Upute za projekat su u `../../README.md`.
- **Ranije verzije brute-forcea:** `poredjenje_brute_force_verzija.cpp` uključuje `brute_force_verzije.cpp` i sadrži referencu i verzije V1-V4. Eksperimentalna V5 je u `brute_force_v5_maska_x.cpp`.
- **Dokazi i ponavljanje:** `sirova_mjerenja` sadrži sačuvane CSV izvode, logove, provjere i konačne PSI VTune rezultate. `podaci_ranijih_mjerenja` sadrži zbirne podatke ranijih mjerenja; `izradi_izvjestaj.py` ponovo izrađuje izvještaj. Skripte `pokreni_poredjenje_psi.sh`, `pokreni_mjerenja_psi.sh`, `pokreni_mjerenja_memorije_psi.sh` i Windows PDB/VTune skripte služe za ponavljanje navedenih mjerenja.
- **VTune/PDB:** CSV izvozi najnovije analize su u [vtune_windows](rezultati_nove_psi_verzije/vtune_windows). Za interaktivni prikaz na računaru na kojem je mjerenje rađeno, kroz **Open Result** otvori `baseline_default_64_2/baseline_default_64_2.vtune` ili `buffer_spatial_64_2/buffer_spatial_64_2.vtune` iz iste fascikle. Sačuvani V4 Hotspots je u `sirova_mjerenja/verzija4/vtune_final/vtune_final.vtune`. Stariji PSI profili su u `sirova_mjerenja/08_sekvencijalno/vtune_windows_finalni_ponovo`, uz simbole u `windows_build/08_psi_final_pdb`.

Fascikle `../../src`, `../../reference`, `../../1.KD-tree_mjerenja` i `../../2.Testovi_i_velicine` pripadaju projektu i treba ih zadržati. Dokument opisuje sekvencijalnu fazu. [Paralelna optimizacija](../Paralelna_PSI_optimizacija/) obrađena je zasebno.

Sirovi logovi zadržavaju izvorne nazive iz vremena mjerenja; neke interne VTune putanje također imaju stare brojeve kako bi sačuvani profili i PDB simboli ostali povezani. To ne utiče na nove nazive datoteka iznad.

Za **novu demonstraciju sekvencijalnog PSI-ja** u Ubuntu terminalu, iz korijena repozitorija pokreni:

```bash
bash 3.Profiliranje_i_optimizacija/Sekvencijalna_optimizacija/pokreni_psi_demo.sh
```

Skripta kompajlira `psi_seq_next`, pokreće CTest i ponavlja mjerenja za postavke koje je studija odabrala za jedan prolaz i sedam grupa upita. Za svaku postavku provjerava sve ID-jeve prema brute-forceu. Uz terminalski ispis sprema tekst i CSV u novi direktorij u WSL-u i ispisuje njegovu putanju. Ako želiš prvo pogledati sačuvani ispis, otvori `rezultati_nove_psi_verzije/demonstracija.txt`.

Glavna metrika je direktno ukupno vrijeme, koje uključuje pripremu, gradnju i sve upite. Stavka QPS izračunata je iz vremena obrade upita. Sedam grupa sadrži različite upite nad istim skupom tačaka. Kontrolni režim iznova gradi stablo prije svake grupe, a referentni režim ga gradi jednom.

Za ponavljanje cijele studije navedi novi izlazni direktorij, na primjer `bash 3.Profiliranje_i_optimizacija/Sekvencijalna_optimizacija/pokreni_psi_demo.sh study "$HOME/psi-studija-nova"`. Windows skripta `profiliraj_psi_next.ps1` zasebno snima VTune profile s PDB simbolima.

Za provjeru i poređenje brute-force verzija u Ubuntu terminalu, iz korijena repozitorija pokreni:

```bash
mkdir -p "$HOME/prs-psi-next"
g++-14 -std=c++20 -O3 3.Profiliranje_i_optimizacija/Sekvencijalna_optimizacija/poredjenje_brute_force_verzija.cpp -o "$HOME/prs-psi-next/brute_v1_v4"
"$HOME/prs-psi-next/brute_v1_v4" --mode verify --n 200000 --m 2000 --w 0.02 --dist uniform
"$HOME/prs-psi-next/brute_v1_v4" --mode compare --n 200000 --m 2000 --w 0.02 --dist uniform --repeats 7
```

Ispis sadrži izmjerene medijane i provjeru rezultata. Opcija `--format raw` vraća raniji format za automatsku obradu podataka; skripta `pokreni_poredjenje.sh` koristi taj format.
