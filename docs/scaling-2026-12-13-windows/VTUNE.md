# VTune za odbranu · V5 bulk-local

Na mjernom laptopu dvoklikni **tools\VTune.cmd**. Za otvaranje rezultata izaberi opciju 1, raspored, broj niti i Threading. U prozoru VTunea pokaži Effective CPU Utilization i zatim vrijeme na barijeri. Opcija 2 snima novo mjerenje. Po završetku izaberi opciju 1 za isti raspored. Ako se prozor ne otvori automatski, u VTuneu izaberi **Open → Result** i pronađi ispisanu .vtune datoteku.

| Opcija | Šta radi |
|---|---|
| 1 | Otvara najnoviji lokalni završeni profil iz serije u VTune GUI-ju. |
| 2 | Pokreće četiri analize za jednu konfiguraciju. |
| 3 | Dopunjava seriju za 16 konfiguracija. Postojeće rezultate koristi samo za isti SHA-256 izvršne datoteke. |
| 4 | Čita objavljenu tabelu čak i bez instaliranog VTunea. |
| 5 | Izlaz. |

Za provjeru ispravnosti i demonstraciju u terminalu iz korijena projekta koriste se sljedeće komande.

```powershell
.\tools\p07_demo.cmd -Analysis check
.\tools\VTune.cmd open --mode omp-static --threads 8 --analysis threading
.\tools\VTune.cmd open --mode omp-guided --threads 8 --analysis threading
.\tools\VTune.cmd demo --mode omp-dynamic --threads 4
```

`plan` ispisuje kombinacije, `all` dopunjava nedostajuće profile, a `fresh` radi cijelu seriju iznova. Pokretač koristi PowerShell samo za stariju komandu check. Za VTune.cmd potreban je Python 3.10 ili noviji. Na drugom računaru prvo izgradi build/psi_parallel.exe prema [uputama](README.md) i postavi odgovarajuće DLL biblioteke na PATH. Lokalni profili nisu dio Git repozitorija. Nova snimanja idu u build/vtune-demo u zasebnu mapu za svaku seriju.

## Šta pokazuju profili na Ryzen 5 2500U

| Niti | Static | Dynamic 16 | Guided 1 |
|---:|---:|---:|---:|
| 1 | 12,0% | 9,1% | 11,9% |
| 2 | 12,0% | 19,4% | 19,7% |
| 4 | 17,2% | 29,0% | 29,0% |
| 8 | 27,0% | 32,8% | 35,1% |
| 16 | 18,7% | 19,7% | 28,5% |

Sekvencijalna kontrola iznosi 12,0%. Postoci predstavljaju efektivnu iskorištenost svih osam logičkih procesora tokom cijelog Threading profila. Na osam niti vrijeme procesora pripisano funkciji _kmpc_barrier iznosi 3,186 s za static, 0,347 s za dynamic i 0,489 s za guided. Vrijeme procesora se sabira po nitima i može premašiti proteklo vrijeme. Za poređenje brzine obrade koristi [medijane bez profilera](summary.csv).

![Iskorištenost CPU-a i aktivno čekanje](vtune-all.png)

[Podaci za sve kombinacije](vtune-all.csv) sadrže jedan profil po podržanoj analizi i postavci. Svaki ima 30 prolaza nad 7 grupa po 2.000 upita, 200.000 tačaka, clustered, w=0,1, seed 42, reuse. Redovi previous su ranija mjerenja za dynamic i guided na 2, 4, 8 i 16 niti. Redovi ok su nova mjerenja. Ne zaključuj o stabilnosti na osnovu samo jednog profila. Prazno polje znači da metrika nije prikazana.

## Mikroarhitektura

Pokretač pokušava Microarchitecture Exploration i Memory Access. Kad VTune javi da procesor nije podržan, rezultat prve provjere je unsupported, a preostale konfiguracije za istu analizu imaju status skipped-unsupported. Na podržanom procesoru pokretač će pokušati prikupiti obje analize za svaku postavku. Ostale greške bilježi kao error. Na ovom laptopu VTune 2026.7.0 ne omogućava mjerenje Retiring, Bad Speculation, Front-End Bound ni Back-End Bound. Grafikon prikazuje Threading i Hotspots. [AMD provjere i ograničenja](DEMO.md) su odvojene.

Za ponovno crtanje iz objavljenog CSV-a pokreni `python tools/p07_vtune_plot.py` uz matplotlib. Na mjernom laptopu je moguće dodati put do izvorne mape serije kao argument za ponovno čitanje lokalnih izvještaja.
