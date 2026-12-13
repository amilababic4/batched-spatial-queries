# Dnevnik optimizacija

Glavni ulaz ima 200.000 tačaka, sedam grupa po 2.000 pravougaonih upita, grupisanu raspodjelu, širinu 0,1 i sjeme 42. Dinamički raspored koristi blok od 16 upita. Windows profili koriste VTune Hotspots i 100 prolaza uz ponovno korištenje indeksa. Linux rezultati su odvojeni od VTune mjerenja.

| Iteracija | Izmjena i razlog | Nalaz |
|---|---|---|
| V0 | Sekvencijalna osnova, KD-stablo i bafer kandidata. | 31,642 s CPU vremena. Dodjela tačaka troši 42,3%. Tačno proteklo vrijeme nije prikazano u dostupnom rezultatu. |
| V1 | Statički OpenMP raspored, četiri niti za nezavisne upite. | 17,940 s proteklog vremena. OpenMP barijera troši 6,248 s CPU vremena. |
| V2 | Dinamički OpenMP raspored u blokovima od 16 upita, radi ravnomjernije raspodjele kandidata. | 15,378 s u prvom VTune mjerenju, 14,3% kraće od V1. Ponovljeno kontrolno mjerenje iz V3 izvršnog fajla traje 15,596 s. |
| V3 | Grupni upis uzastopnih identifikatora iz potpuno obuhvaćenih KD-podstabala smanjuje kopiranje tačaka. | 4,324 s s četiri niti, 3,61× brže od kontrolne V2. Pokretanje s osam niti traje 4,419 s. |
| V4 | AVX2 provjera i ponovna upotreba prostora rezultata ciljaju preostali trošak rubnih provjera i upisa. | Prvi Linux medijan upita pada s 44,599 na 39,836 ms. Serije s ponavljanjima daju mješovite rezultate. |
| V5 | Prostorno sortiranje prema Mortonovom ključu grupiše bliske upite radi bolje lokalnosti. Imenovana funkcija obilaska olakšava analizu. | Najbolje zabilježeno VTune vrijeme 3,870 s. Funkcija `p07_obidji_cvorove` troši 25,1% direktnog CPU vremena. |
| V6 | Uniformna mreža ubrzava gradnju. Unutrašnje ćelije upisuju cijele raspone ID-jeva, a rubne precizno provjeravaju koordinate. | Mreža 256 × 256 ostvaruje najbolji medijan jednog Linux prolaza, 56,398 ms prema 115,767 ms za V5. U kontrolnom Windows poređenju V5 traje 4,140 s, a mreža 512 × 512 5,016 s. |

Vremena 4,140 s i 5,016 s unesena su iz zabilježenih očitanja. Ostala Windows očitanja i izabrani snimci prikazani su u [izvještaju](P07_Izvjestaj_optimizacija_i_VTune.pdf). Svi identifikatori za 14.000 upita glavnog testa podudaraju se s iscrpnom pretragom u V5 i u ispitane tri veličine mreže.

## Odabrani VTune snimci

- [V0 – jedna efektivno aktivna nit](../03_Grafikoni/V0_histogram.png)
- [V1 – trajanje i trošak barijere](../03_Grafikoni/V1_summary.png)
- [V2 – histogram rada s četiri niti](../03_Grafikoni/V2_histogram.png)
- [V3 – rezultat nakon grupnog upisa ID-jeva](../03_Grafikoni/V3_summary.png)
- [V5 – najbrži Windows rezultat](../03_Grafikoni/V5_summary.png) i [trošak obilaska čvorova](../03_Grafikoni/V5_caller_callee.png)
- [V6 – provjera x-koordinate i histogram](../03_Grafikoni/V6_hotspots_histogram.png)

[Sačuvane verzije izvornog koda i poređenja između iteracija](../04_Verzije/README.md).

## Raspored rada na Ryzen 5 2500U · 13.12.2026.

[Nova Windows studija](../../../docs/scaling-2026-12-13-windows/README.md) poredi static, dynamic i guided za V5, uz kontrole na V6. Rezultati za četiri i osam niti mijenjaju redoslijed s drugim sjemenom. Pri 16 niti VTune bilježi veće aktivno čekanje nego pri osam za oba ispitana rasporeda. Mjerenja koriste poseban skup CSV datoteka i 30 prolaza u profileru. Raniji profili sa 100 prolaza ostaju zasebna serija.

## Poređenje aktivnih izvedbi V0–V6 i politika čekanja · 13.12.2026.

[Nova kontrolisana serija](../../../docs/odbrana/README.md) na Ryzen 5 2500U koristi isti program i ulaz za sedam izvedbi. V4 ima najniži medijan upita (108,08 ms), a V6 najniži medijan ukupnog vremena (145,72 ms). Razlika u gradnji je važna za sedam grupa. Dodatno su mjereni ACTIVE, PASSIVE i std::thread te nezavisna propusnost tri vektora. [Izvještaj](../../../docs/odbrana/P07.pdf) razdvaja ove rezultate od arhivskih Intel profila.
