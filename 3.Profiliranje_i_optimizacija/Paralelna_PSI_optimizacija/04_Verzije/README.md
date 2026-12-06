# Sačuvane verzije izvornog koda

Verzije nose oznake iz [dnevnika optimizacija](../01_Izvjestaj/PERF_LOG.md). Folderi sadrže izvorni kod projekta. Za izgradnju koriste istu PSI zavisnost iz podmodula repozitorija. Poređenja u `.diff` datotekama slijede redoslijed sačuvanih paketa.

| Iteracija | Sačuvani kod | Poređenje |
|---|---|---|
| [V0–V2, sekvencijalno, OpenMP static i OpenMP dynamic](V0-V2_sekvencijalno_OpenMP_static_dynamic/README.md) | [src/](V0-V2_sekvencijalno_OpenMP_static_dynamic/src/) | Zajednički kod uz tri konfiguracije |
| [V3, grupni upis ID-jeva](V3_grupni_upis_bulk-ids/README.md) | [src/](V3_grupni_upis_bulk-ids/src/) | [Izmjene](V3_grupni_upis_bulk-ids/V2_do_V3.diff) |
| [V4, SIMD](V4_SIMD_bulk-simd/README.md) | [src/](V4_SIMD_bulk-simd/src/) | [Izmjene](V4_SIMD_bulk-simd/V3_do_V4.diff) |
| [**V5, najbolja Windows verzija**, bulk-local](V5_najbolja_Windows_bulk-local/README.md) | [src/](V5_najbolja_Windows_bulk-local/src/) | [Izmjene](V5_najbolja_Windows_bulk-local/V4_do_V5.diff) |
| [V6, uniformna mreža, grid-ids](V6_uniformna_mreza_grid-ids/README.md) | [src/](V6_uniformna_mreza_grid-ids/src/) | [Izmjene](V6_uniformna_mreza_grid-ids/V5_do_V6.diff) |
