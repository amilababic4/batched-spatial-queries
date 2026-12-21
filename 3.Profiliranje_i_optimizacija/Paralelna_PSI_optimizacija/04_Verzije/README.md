# Sačuvane verzije izvornog koda

Verzije nose oznake iz [dnevnika optimizacija](../01_Izvjestaj/PERF_LOG.md). Folderi sadrže izvorni kod projekta. Za izgradnju koriste istu PSI zavisnost iz podmodula repozitorija. Poređenja u `.diff` datotekama slijede redoslijed sačuvanih paketa.

| Iteracija | Sačuvani kod | Poređenje |
|---|---|---|
| [V0–V2, sekvencijalno, OpenMP static i OpenMP dynamic](V0-V2_sekvencijalno_OpenMP_static_dynamic/README.md) | [src/](V0-V2_sekvencijalno_OpenMP_static_dynamic/src/) | Zajednički kod uz tri konfiguracije |
| [V3, grupni upis ID-jeva](V3_grupni_upis_bulk-ids/README.md) | [src/](V3_grupni_upis_bulk-ids/src/) | [Izmjene](V3_grupni_upis_bulk-ids/V2_do_V3.diff) |
| [V4, SIMD](V4_SIMD_bulk-simd/README.md) | [src/](V4_SIMD_bulk-simd/src/) | [Izmjene](V4_SIMD_bulk-simd/V3_do_V4.diff) |
| [**V5, najbolja Windows verzija**, bulk-local](V5_najbolja_Windows_bulk-local/README.md) | [src/](V5_najbolja_Windows_bulk-local/src/) | [Izmjene](V5_najbolja_Windows_bulk-local/V4_do_V5.diff) |
| [V6, uniformna mreža, grid-ids](V6_uniformna_mreza_grid-ids/README.md) | [src/](V6_uniformna_mreza_grid-ids/src/) | [Izmjene](V6_uniformna_mreza_grid-ids/V5_do_V6.diff) |

## Intel Core i5-1145G7 · V7–V9

[Završni izvještaj](../../../docs/odbrana/P07-zavrsni-izvjestaj.pdf) · [Upute za pokretanje](../../../paralelizacija/README.md)

| Verzija | Izvorni kod | Eksperiment |
|---|---|---|
| V7 · KD-stablo bez baketa | [Obrada upita](../../../paralelizacija/core.h) | [long.cmd](../../../paralelizacija/long.cmd) mjeri serijsku obradu i paralelnu obradu na četiri niti. |
| V8 · KD-stablo s baketima | [Grupisanje upita](../../../paralelizacija/buckets.h) | Isti test uključuje trošak pripreme baketa. [pin16.cmd](../../../paralelizacija/pin16.cmd) ispituje vezivanje niti. |
| V9 · Paralelni brute force | [OpenMP i AVX2](../../../paralelizacija/brute_force.h) | [brute.cmd](../../../paralelizacija/brute.cmd) pokreće pretragu i provjeru rezultata. |

V7 i V8 su dvije konfiguracije [istog programa](../../../paralelizacija/long.cpp). Za procjenu koristi od baketa uporedi njihova ukupna vremena na četiri niti. [Paralelna gradnja stabla](../../../paralelizacija/tree64.cmd) mjeri se zasebno.

V9 je nezavisan algoritam. Ubrzanje svakog algoritma računa se prema njegovom vremenu na jednoj niti. Za međusobno poređenje koristi [vremena na istom ulazu](https://raw.githack.com/amilababic4/batched-spatial-queries/gh-pages/index.html#poredjenje).
