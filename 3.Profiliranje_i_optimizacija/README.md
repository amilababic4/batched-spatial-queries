# Profiliranje i optimizacija

**[Intel Core i5-1145G7 · Završni izvještaj (PDF)](../docs/odbrana/P07-zavrsni-izvjestaj.pdf)** · [Interaktivni izvještaj](https://raw.githack.com/amilababic4/batched-spatial-queries/efa67359c4050fdb63f0bac80321c00505d1e49f/index.html#izvjestaj) · [Poređenje algoritama](https://raw.githack.com/amilababic4/batched-spatial-queries/efa67359c4050fdb63f0bac80321c00505d1e49f/index.html#poredjenje)

## Paralelna obrada prostornih upita

| Materijal | Sadržaj |
| --- | --- |
| [01 · Izvještaj](Paralelna_PSI_optimizacija/01_Izvjestaj/) | [Završni PDF](Paralelna_PSI_optimizacija/01_Izvjestaj/P07_Izvjestaj_optimizacija_i_VTune.pdf) i [dnevnik V0–V6](Paralelna_PSI_optimizacija/01_Izvjestaj/PERF_LOG.md) |
| [02 · Mjerenja](Paralelna_PSI_optimizacija/02_Mjerenja/) | Windows i Linux CSV rezultati i skripta za ponavljanje mjerenja |
| [03 · Grafikoni](Paralelna_PSI_optimizacija/03_Grafikoni/) | Poređenja vremena, najskuplje funkcije i VTune snimci |
| [04 · Verzije](Paralelna_PSI_optimizacija/04_Verzije/) | Sačuvani izvorni kod i razlike između iteracija |

[V5 · bulk-local](Paralelna_PSI_optimizacija/04_Verzije/V5_najbolja_Windows_bulk-local/) je najbolja izmjerena verzija na testiranom Windows računaru. Najbolje zabilježeno VTune vrijeme je **3,870 s** s četiri niti. [Pregled rezultata i upute za reprodukciju](Paralelna_PSI_optimizacija/).

## [Sekvencijalno profiliranje](Sekvencijalna_optimizacija/)

- [Upute za sekvencijalnu optimizaciju](Sekvencijalna_optimizacija/PROCITAJ_PRVO.md)
- [Izvještaj o brute-force verzijama V1–V4](Sekvencijalna_optimizacija/Izvjestaj_Brute_Force_V1_V4.pdf)
- [Izvještaj o PSI KD-stablu](Sekvencijalna_optimizacija/Izvjestaj_PSI_KD_Stablo.pdf)
- [Zbirni izvještaj o sekvencijalnoj optimizaciji](Sekvencijalna_optimizacija/Izvjestaj_sekvencijalna_optimizacija.pdf)
