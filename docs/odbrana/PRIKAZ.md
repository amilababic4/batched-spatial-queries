# P07 · Vizuelni pregled

**[Otvori aplikaciju](https://raw.githack.com/amilababic4/batched-spatial-queries/2912e1d6e90d831db36ebf4c9ac1c041a568334d/index.html)**　·　[CPU uživo](https://raw.githack.com/amilababic4/batched-spatial-queries/2912e1d6e90d831db36ebf4c9ac1c041a568334d/index.html#uzivo)　·　[Mikroarhitektura](https://raw.githack.com/amilababic4/batched-spatial-queries/2912e1d6e90d831db36ebf4c9ac1c041a568334d/index.html#mikroarhitektura)　·　[CPU po grupama](https://raw.githack.com/amilababic4/batched-spatial-queries/2912e1d6e90d831db36ebf4c9ac1c041a568334d/index.html#cpu)　·　[Prostorni upit](https://raw.githack.com/amilababic4/batched-spatial-queries/2912e1d6e90d831db36ebf4c9ac1c041a568334d/index.html#upit)　·　[Grafikoni](https://raw.githack.com/amilababic4/batched-spatial-queries/2912e1d6e90d831db36ebf4c9ac1c041a568334d/index.html#grafikoni)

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
