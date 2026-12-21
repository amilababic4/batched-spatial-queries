# P07 · Vizuelni pregled

## PSI na Intel Core i5-1145G7

Serijski prolaz trajao je 330,07 s (5 min 30 s). Na četiri vezane niti isti posao je trajao 106,01 s bez baketa i 93,33 s uz bakete. Baketi su smanjili ukupno vrijeme za 12,68 s (11,96 %). Dodatnih 0,36 s pripreme se isplatilo. Ubrzanje obrade uz bakete prema serijskom prolazu bez baketa iznosi **3,54×** (88,42 %). Kratki test na osam nevezanih niti daje **3,68×**.

Parlay je na jednoj niti gradio stablo za 44,22 ms, a na četiri za 78,69 ms. Ubrzanje je 0,56× uz efikasnost 14,05 %.

[Završni izvještaj](P07-zavrsni-izvjestaj.pdf) · [Izvorni podaci](psi/) · [Program i upute](../../psi_test/)

Zelena označava rad, a narandžasta čekanje. Desno od trake su vrijeme rada, vrijeme čekanja i udio čekanja. Kod gradnje je čekanje procijenjeno iz vremena provedenog bez zadatka.

![PSI trajanje](psi/trajanje.svg)

![PSI direct](psi/direct.svg)

![PSI buckets](psi/buckets.svg)

![PSI niti-ne](psi/niti-ne.svg)

![PSI niti-da](psi/niti-da.svg)

![PSI gradnja](psi/gradnja.svg)

![PSI stablo](psi/stablo.svg)


**[Otvori aplikaciju](https://raw.githack.com/amilababic4/batched-spatial-queries/gh-pages/index.html)**　·　[CPU uživo](https://raw.githack.com/amilababic4/batched-spatial-queries/gh-pages/index.html#uzivo)　·　[Mikroarhitektura](https://raw.githack.com/amilababic4/batched-spatial-queries/gh-pages/index.html#mikroarhitektura)　·　[CPU po grupama](https://raw.githack.com/amilababic4/batched-spatial-queries/gh-pages/index.html#cpu)　·　[Prostorni upit](https://raw.githack.com/amilababic4/batched-spatial-queries/gh-pages/index.html#upit)　·　[Grafikoni](https://raw.githack.com/amilababic4/batched-spatial-queries/gh-pages/index.html#grafikoni)

Interaktivne poveznice prikazuju javni HTML iz GitHub grane gh-pages preko raw.githack.com. Pri prvom otvaranju odaberi **Open the page** ako se pojavi obavijest. Za CPU uživo na Windows računaru pokreni `CPU-UZIVO.cmd` iz lokalne kopije repozitorija uz prethodno izgrađeni program. Na ostalim uređajima možeš pregledati snimljene rezultate.

## Mikroarhitektura

![Intel VTune – snimljeni sekvencijalni profili](mikroarhitektura.png)

## CPU po grupama

![Windows – V5, dynamic 16, četiri niti](cpu.png)

## VTune na laptopu

![VTune – iskorištenost i čekanje](../scaling-2026-12-13-windows/vtune-all.png)

## Skaliranje

![Vrijeme, ubrzanje i efikasnost](../scaling-2026-12-13-windows/scaling.png)

## Veličina bloka

![Blokovi i niti](../scaling-2026-12-13-windows/blocks.png)

## Rad po niti

![Raspodjela rada](../scaling-2026-12-13-windows/workers.png)

[Izvještaj u PDF-u](P07.pdf) · [Podaci i metodologija](README.md)
