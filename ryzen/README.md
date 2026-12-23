# AMD Ryzen 5 2500U · završna MSVC mjerenja

[Aplikacija i poređenje s Intelom](https://raw.githack.com/amilababic4/batched-spatial-queries/efa67359c4050fdb63f0bac80321c00505d1e49f/index.html) · [PDF](../docs/odbrana/P07.pdf)

Izvor za Ryzen je [msvc](msvc/). Korišten je MSVC 19.44.35230 s opcijama /O2 /arch:AVX2 /openmp. Za V8 je osnovna serija A (pin16), a B i C služe za provjeru ponovljivosti. Za svaki broj niti i režim vezivanja koristi se medijan 21 mjerenja nakon zagrijavanja. Ubrzanje je T₁/Tₙ za isti režim, a efikasnost 100 × T₁/(n × Tₙ). Na dvije vezane niti efikasnost iznosi 93,22 % u seriji A, 92,80 % u B i 93,41 % u C.

Za V0–V6 prikazan je medijan pet pokretanja. Dugi testovi imaju zasebna vremena pripreme i obrade. Hardverski brojači za MSVC nisu snimljeni. Raniji Clang ulazi u raw/ ostaju arhiva i ne koriste se u izvještaju.

Iz korijena repozitorija pokreni redom:

    python ryzen/publish.py
    node tools/test_dashboard.cjs
    node ryzen/check.cjs
    python ryzen/pdf.py

Za pregled aplikacije i izradu PDF-a potrebni su Playwright, Edge, pypdf, pypdfium2 i Pillow.
