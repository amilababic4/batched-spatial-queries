"""Izvještaj za odbranu, uz ReportLab i Arial iz Windowsa."""
import os
from pathlib import Path
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.pagesizes import A4
from reportlab.lib.colors import HexColor as col
from reportlab.pdfbase import pdfmetrics as fonts
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.utils import simpleSplit
from p07_data import OUT, data

D=data()
V=D["versions"]
for key,fn in [("R","arial.ttf"),("B","arialbd.ttf")]:
    fonts.registerFont(TTFont(key,str(Path(os.environ["WINDIR"])/"Fonts"/fn)))
W,H=A4
c=Canvas(str(OUT/"P07.pdf"),pagesize=A4)
c.setTitle("P07 | Paralelna grupna obrada prostornih upita")
c.setAuthor("P07 | Paralelni računarski sistemi")
navy="#112F43"
teal="#006E67"
muted="#425E70"
pale="#E7F4F1"
gold="#A5561C"
blue="#47738D"
def n(v,places=2):
    return f"{float(v):.{places}f}".replace(".",",")
def box(x,y,w,h,color):
    c.setFillColor(col(color))
    c.rect(x,H-y-h,w,h,fill=1,stroke=0)
def text(x,y,s,size=11,color=navy,bold=False,right=False):
    font="B" if bold else "R"
    if x+(-1 if right else 1)*fonts.stringWidth(s,font,size)>W-15:
        raise ValueError(s)
    c.setFont(font,size)
    c.setFillColor(col(color))
    (c.drawRightString if right else c.drawString)(x,H-y,s)
def body(y,s,x=42,w=510,size=11,color=muted):
    for line in simpleSplit(s,"R",size,w):
        text(x,y,line,size,color)
        y+=size*1.44
    return y
def head(y,s):
    text(42,y,s,15,navy,True)
def page(i,tag,title):
    if i>1:c.showPage()
    c.bookmarkPage(str(i))
    c.addOutlineEntry(title,str(i))
    box(0,0,W,7,teal)
    text(42,40,"ETF SARAJEVO    /    PARALELNI RAČUNARSKI SISTEMI",9,teal,True)
    text(553,40,tag.upper(),9,muted,True,True)
    text(42,90,title,23,navy,True)
    box(42,793,511,1,"#C9D8DC")
    text(42,813,"P07    /    PROSTORNI UPITI                                      13. DECEMBAR 2026.",9,muted)
    text(553,813,f"{i:02}    /    09",9,teal,True,True)
def note(y,title,s,h=79):
    box(42,y,511,h,pale)
    box(42,y,4,h,teal)
    text(56,y+21,title,11,teal,True)
    end=body(y+40,s,56,480,10.4,navy)
    assert end<y+h+10,(title,end)
def table(y,labels,rows,widths,step=25):
    assert sum(widths)==511
    for i,row in enumerate([labels]+rows):
        box(42,y,511,step,navy if not i else ("#EFF4F6" if i%2 else "#F9FBFC"))
        x=42
        for j,(s,w) in enumerate(zip(row,widths)):
            size=9.7
            while fonts.stringWidth(str(s),"B",size)>w-12:size-=.25
            assert size>7,(s,w)
            text(x+7 if not j else x+w-7,y+step*.66,str(s),size,"#FFFFFF" if not i else navy,not i or not j,j>0)
            x+=w
        y+=step
def bars(y,names,values,maximum,unit,accent):
    for i,(label,value) in enumerate(zip(names,values)):
        text(42,y,label,10,navy,True)
        box(157,y-10,315,12,"#E8EEF0")
        box(157,y-10,315*value/maximum,12,teal if i in accent else blue)
        text(553,y,n(value)+" "+unit,10,teal if i in accent else navy,True,True)
        y+=25

page(1,"Sažetak","Paralelna grupna obrada prostornih upita")
body(123,"Koliko vremena treba da se pronađu i ispišu identifikatori svih tačaka koje pripadaju grupi pravougaonika? Ispitali smo sedam izvedbi na istim podacima i razdvojili trošak gradnje indeksa od pretrage.",size=12)
for j,(label,v,sub) in enumerate([("Najkraći upiti","108,08 ms","V4  /  bulk-simd"),("Najkraće ukupno","145,72 ms","V6  /  grid-ids"),("Provjereni izlaz","27.367.400","ID-jeva po verziji")]):
    x=42+j*173
    box(x,200,165,90,navy if j==1 else pale)
    color="#FFFFFF" if j==1 else navy
    text(x+12,221,label,10,color,True)
    text(x+12,251,v,19,color,True)
    text(x+12,275,sub,10,color)
head(329,"Vrijeme od pripreme do završetka upita")
body(351,"Medijan total_ms · sedam mjerenja po verziji · manja vrijednost je bolja.",size=10)
bars(385,["V0   Sekvencijalno","V1   Static","V2   Dynamic","V3   Grupni upis","V4   SIMD","V5   Morton","V6   Mreža"],[v["total"][0] for v in V],450,"ms",[6])
note(568,"Preporuka za ovaj ulaz","Za sedam grupa i jednu gradnju izabrati mrežu 256 × 256. Ukupno vrijeme je 66,5% kraće nego kod V0. Kada je indeks već izgrađen, V4 i V6 imaju slična vremena upita. Njihovi kvartilni rasponi se preklapaju.",94)
body(697,"Platforma · Windows 10, Ryzen 5 2500U, 4 jezgre i 8 logičkih procesora. Ulaz · 200.000 tačaka, 14.000 upita, grupisana raspodjela, širina 0,1 i sjeme 42. Rezultati vrijede za opisanu konfiguraciju. Intelovi arhivski profili prikazani su zasebno na stranici 7.")
body(765,"Izvori   docs/odbrana/serija.csv i sazetak.csv   /   polazna revizija d56ebcd",size=9)

page(2,"Arhitektura","Put od pravougaonika do ID-jeva")
body(124,"Za upit q tačka pripada rezultatu ako vrijedi xmin ≤ x ≤ xmax i ymin ≤ y ≤ ymax. Rubovi i uglovi su uključeni. Dvije tačke na istim koordinatama imaju različite ID-jeve. Svaki pripadajući ID mora se pojaviti tačno jednom.")
head(201,"Zavisnosti u jednoj grupi")
steps=[("01","Priprema","Generator daje originalne ID-jeve. V5 i V6 sortiraju upite unutar grupe po Mortonovom ključu."),
       ("02","Gradnja","PSI stablo ili mreža grade se jednom uz reuse. Uz rebuild gradnja prethodi svakoj grupi."),
       ("03","Podjela rada","OpenMP dodjeljuje blokove. Jedna iteracija je jedan upit. Svaka nit koristi vlastite radne podatke."),
       ("04","Pretraga","Indeks se samo čita. Potpuno obuhvaćeni rasponi dopuštaju grupni upis. Rub zahtijeva tačan test."),
       ("05","Izlaz i barijera","Permutacija vraća izvorni indeks. Jedan pisac popunjava rows[i]. Grupa završava prije sljedeće.")]
for i,(num,title,desc) in enumerate(steps):
    y=219+i*62
    box(42,y,511,54,pale if i in (1,3) else "#EFF4F6")
    text(53,y+31,num,11,teal,True)
    text(80,y+31,title,11,navy,True)
    body(y+20,desc,193,349,10.1)
    if i<4:box(60,y+54,2,8,teal)
head(558,"Šta određuje cijenu?")
body(584,"Za N tačaka, M upita i K izlaznih ID-jeva iscrpna pretraga radi O(NM + K). Stablo preskače nepovezana podstabla, ali u najgorem slučaju može pregledati svih N tačaka po upitu. Sam upis zahtijeva najmanje K operacija.")
body(651,"Za mrežu stranice G priprema brojača i raspoređivanje tačaka koštaju O(N + G²). Upit plaća obilazak raspona, provjeru rubnih kandidata i ispis. Ako su sve tačke u jednoj rubnoj ćeliji, filtriranje može opet biti linearno u N. Sortiranje grupe od m upita košta O(m log m).")
body(758,"Kod   src/common/podaci.h, psi_seq_next.cpp, psi_parallel.h, psi_bulk_ids.h i psi_grid_ids.h",size=9)

page(3,"Metodologija","Kako su nastali rezultati")
head(134,"Kontrolisani uslovi")
table(154,["Postavka","Vrijednost"],[
["Procesor","AMD Ryzen 5 2500U · 4 fizičke jezgre / 8 logičkih procesora"],
["Izgradnja","LLVM-MinGW, Clang 23.1.7, C++20, -O3, PDB, OpenMP"],
["Ulaz","N = 200.000, M = 2.000 po grupi, 7 grupa, seed = 42"],
["Indeks","default, jedna gradnja, mreža 256 × 256 za V6"],
["Niti","V0 sekvencijalno, V1–V6 po četiri niti, Parlay sekvencijalno"],
["Kontrola","OMP_DYNAMIC=FALSE, OMP_MAX_ACTIVE_LEVELS=1"]],[135,376],27)
head(381,"183 procesa u novoj seriji")
body(406,"Za svaku od sedam verzija prvo je izvršena puna provjera. Zatim su 22 konfiguracije prošle jedno zagrijavanje i sedam mjerenih krugova. Svaki krug ima nasumičan redoslijed i izvršava jedan proces u datom trenutku. Izvještaj koristi medijan te uključive kvartile Q1 i Q3. Nijedan spori uzorak nije uklonjen.")
body(498,"Redovi rep = −1 sadrže provjere, rep = 0 zagrijavanje, a rep = 1–7 uzorke za statistiku. Svih sedam grupa jednog procesa čini jedan uzorak. Provjera izlaza i dodatni prolazi profilera nisu uključeni u query_ms.")
note(570,"Kako znamo da je izlaz ispravan?","verify_ids računa iscrpnu pretragu, sortira očekivane i stvarne liste za svaki upit te poredi sve elemente. Test ne uklanja duplikate. Dodatni režimi čekanja i std::thread u ovoj seriji provjereni su brojem pogodaka i kontrolnim zbirom, što je slabiji dokaz.",104)
body(709,"Mjera total_ms uključuje pripremu, gradnju i upite. Mjera wall_ms uključuje pokretanje i završetak procesa. Sve tri mjere čuvamo odvojeno. Zagrijavanje novim procesom ne čuva izlazne bafere za sljedeće mjerenje.")
body(774,"Izvori   tools/p07_compare.py, src/psi_seq_next.cpp i SHA-256 izvršne datoteke u serija.csv",size=9)

page(4,"Rezultati","V0–V6 na istim ulazima")
body(124,"Oznake prate paralelnu studiju. Varijante su ponovljene u aktivnom psi_parallel programu. Arhivske izvršne datoteke nisu korištene za ova vremena. Sva vremena u tabeli su u milisekundama.")
table(185,["Verzija","Priprema","Gradnja","Upiti","Q1–Q3 upita","Ukupno"],
      [[v["v"]+"  "+v["variant"],n(v["prep"][0]),n(v["build"][0]),n(v["query"][0]),
        n(v["query"][1])+"–"+n(v["query"][2]),n(v["total"][0])] for v in V],[112,73,68,65,113,80],26)
head(433,"Šta je donijela svaka promjena?")
for i,(name,s) in enumerate([
("V0 → V1","Četiri niti dijele upite statički. Vrijeme upita pada sa 338,20 na 178,39 ms. Jednaki brojevi upita mogu dati vrlo različite izlaze."),
("V1 → V2","Dinamička dodjela u blokovima po 16 smanjuje medijan na 163,36 ms. Rasponi Q1–Q3 se preklapaju."),
("V2 → V3","Potpuno obuhvaćena podstabla daju raspone ID-jeva. Manje je pojedinačnih provjera i kopiranja tačaka. Medijan je 127,85 ms."),
("V3 → V4","Pakovani čvorovi i SIMD put daju 108,08 ms. Promjene rasporeda podataka i instrukcija ovdje nisu izmjerene zasebno."),
("V4 → V5","Bulk-local uključuje Mortonov redoslijed bez pakovanog SIMD puta V4. Razliku od 5,60 ms ne možemo pripisati samo sortiranju."),
("V5 → V6","Indeks postaje mreža. Gradnja pada sa 78,66 na 8,40 ms. To je promjena algoritma pri istom broju niti.")]):
    y=461+i*49
    text(42,y,name,10,teal,True)
    body(y,s,111,440,10.1)
body(769,"Svaka kolona ima zaseban medijan. Zbog toga zbir kolona ne mora biti jednak koloni Ukupno.",size=9)

page(5,"Raspoređivanje","Kada osam niti pomaže?")
body(122,"U ranijoj seriji V5, dynamic 16, medijan se za sjeme 42 smanjio sa 121,98 na 120,41 ms. Sa sjemenom 73 porastao je sa 118,45 na 121,44 ms. Nema uvjerljivog dokaza da je osam niti dosljedno bolje od četiri.")
head(206,"Politika čekanja u novoj seriji V5")
body(229,"Medijani query_ms. ACTIVE traži aktivno čekanje, a PASSIVE daje prednost uspavljivanju. Konkretno ponašanje određuje OpenMP biblioteka.",size=10)
def waiting(p,m,policy):
    return next(r for r in D["series"] if r["mode"]==m and r["p"]==p and r["policy"]==policy)["query"]
table(274,["Niti","Dynamic A","Dynamic P","Guided A","Guided P","std::thread"],
      [[p]+[n(waiting(p,m,k)[0]) for m in ("omp-dynamic","omp-guided") for k in ("ACTIVE","PASSIVE")]+
       [n(waiting(p,"threads","default")[0])] for p in (4,8,16)],[56,92,92,86,86,99],27)
body(404,"A = ACTIVE, P = PASSIVE. Dynamic koristi blok 16, guided minimum 1. Kontrola std::thread dijeli upite u uzastopne raspone i nema OpenMP politiku čekanja. Cijena stvaranja niti ulazi u vrijeme upita.")
body(480,"Pri osam niti dynamic ACTIVE daje 112,55 ms, a PASSIVE 120,27 ms. Rasponi srednjih 50% uzoraka su 110,25–119,43 i 112,37–125,44 ms. Najsporiji PASSIVE uzorak bio je 267,43 ms i zadržan je. Ovi podaci ne određuju univerzalno bolju politiku.")
head(578,"Kako čitati ubrzanje")
body(604,"S(p) = T(1) / T(p), a E(p) = 100 × S(p) / p za istu izvedbu i ulaz. U ranijoj V5 seriji dynamic 16 pri četiri niti daje 1,46× i 36,45% efikasnosti, a pri osam 1,48× i 18,46%. Mali rast propusnosti može pratiti veliki pad efikasnosti po niti.")
note(681,"Zašto blok od 128 može biti prevelik?","Jedna grupa ima 2.000 upita, pa pri minimalnom bloku 128 postoje najviše 16 dodjela. Guided u početku može dati veće blokove. Broj aktivnih niti treba izmjeriti za svaku grupu.",86)
body(782,"Izvori   serija.csv, raniji summary.csv, ratios.csv i src/psi_parallel.h",size=9)

page(6,"Profiliranje","Gdje niti provode vrijeme?")
body(123,"VTune Threading na Ryzen 5 2500U mjeri cijeli proces sa 30 prolaza. Profili pripadaju ranijoj studiji, bez nove postavke OMP_WAIT_POLICY. Jedan profil po konfiguraciji ne procjenjuje varijabilnost.")
head(206,"Efektivna iskorištenost osam logičkih procesora")
def vt(p,m):
    return next(r for r in D["vt"] if int(r["threads"])==p and r["mode"]=="omp-"+m)
table(229,["Niti","Static","Dynamic 16","Guided 1"],
      [[p]+[n(vt(p,m)["utilization_pct"],1)+"%" for m in ("static","dynamic","guided")] for p in (1,2,4,8,16)],
      [82,143,143,143],26)
head(424,"Osam niti · CPU sekunde u _kmpc_barrier")
for i,m in enumerate(("static","dynamic","guided")):
    v=float(vt(8,m)["barrier_s"])
    y=459+i*27
    text(42,y,m,11,navy,True)
    box(134,y-11,339,13,"#E8EFF1")
    box(134,y-11,339*v/3.3,13,blue if i==0 else teal)
    text(553,y,n(v,3)+" s",11,navy,True,True)
body(551,"Na osam niti static ima najveće vrijeme u barijeri. U posebnom dijagnostičkom prolazu medijan omjera najdužeg i prosječnog aktivnog vremena po grupi bio je 1,80 za static, 1,05 za dynamic i 1,09 za guided. Svih osam niti dobilo je upite.")
body(635,"Kod dynamic 16 prelazak sa 8 na 16 niti povećava vrijeme na barijeri sa 0,347 na 0,788 CPU s. Iskorištenost pada sa 32,8% na 19,7%. Dodatno čekanje je moguće objašnjenje. Promjene frekvencije i promašaji keša nisu izmjereni za ovaj profil.")
body(735,"CPU sekunde sabiraju rad niti. Proteklo vrijeme mjeri trajanje na satu. Ove mjere imaju različite nazivnike.",size=10)
body(775,"Izvori   vtune-all.csv, balance.csv i tools/p07_profiles.py",size=9)

page(7,"Mikroarhitektura","Šta je izmjereno na kojem računaru?")
head(132,"Intel Raptor Lake · arhivski sekvencijalni PSI")
body(156,"Jedna sesija po verziji, P-jezgre, 200.000 tačaka, 20.000 uniformnih upita širine 0,02, 20 ponavljanja. VTune je ponovo pročitao oba profila. Podaci pripadaju drugom procesoru i drugom opterećenju.",size=10.5)
table(218,["Pokazatelj","Referenca","Optimizovana"],
      [[s,n(x,1 if "%" in s else 3),n(y,1 if "%" in s else 3)] for s,x,y in D["intel"]],[245,133,133],22)
colors=[teal,blue,"#B26B2F","#293C59"]
for j in (1,2):
    x=138
    y=435+(j-1)*26
    text(42,y+11,["Referenca","Optimizovana"][j-1],10,navy,True)
    for k,r in enumerate(D["intel"][3:7]):
        w=r[j]*4.14
        box(x,y,w,16,colors[k]);x+=w
for i,s in enumerate(["Retiring","Front-End","Bad Speculation","Back-End"]):
    box(42+i*128,495,9,9,colors[i]);text(56+i*128,504,s,9)
body(533,"CPI raste sa 0,909 na 0,940, ali broj završenih instrukcija pada za oko 29%. Time je moguće skratiti rad uprkos većem broju ciklusa po instrukciji. Memory Bound je dio Back-End Bound pa nije dodan kao peti segment.",size=10.4)
head(613,"Ryzen 5 2500U · dostupna mjerenja")
body(637,"VTune je odbio hardverske analize. AMD uProf je prijavio nedostupne Core PMC i IBS brojače. Šest snimljenih vremenskih sesija ne daje CPI. Alat se srušio pri izvozu podataka po funkcijama. Za paralelni PSI na ovom laptopu nemamo četiri gornje kategorije.",size=10.4)
note(701,"Kako otvoriti izvorni profil","U tools/VTune.cmd odaberi opciju 6, pa baseline ili optimized. Otvara se kopija snimljene Intel sesije. Za novo profiliranje na laptopu koristi Threading i Hotspots.",77)

page(8,"Odbrana","Memorija, ograničenja i zaključak")
head(131,"Kalibracija propusnosti · korisni GB/s")
body(157,"Petlja računa a[i] = b[i] + s × c[i]. Dva čitanja i jedan upis čine 24 korisna bajta po elementu tipa double. Svaki uzorak obrađuje 16.777.216 elemenata kroz više prolaza. Naveden je zbir veličina tri vektora.",size=10.6)
table(220,["Radni skup","1 nit","4 niti","8 niti"],
      [[name]+[n(r[2]) for r in D["memory"][3*i:3*i+3]] for i,name in enumerate(["192 KiB","3 MiB","96 MiB"])],
      [145,122,122,122],26)
body(350,"Na 96 MiB propusnost prelazi sa 7,54 GB/s pri četiri niti na 7,13 GB/s pri osam. Manji skupovi mogu ostati u kešu, a broj barijera varira s brojem prolaza. Ovaj test ne daje stvarni DRAM protok PSI-ja niti dokazuje zasićenje memorije u upitima.")
head(441,"Pitanja za odbranu")
for i,(title,answer) in enumerate([
("Zašto upiti ne ubrzavaju proporcionalno broju niti?","Različit broj pogodaka mijenja trajanje upita. Čekanje na barijeri i dijeljenje četiri fizičke jezgre ograničavaju korist dodatnih niti."),
("Zašto sačuvati tačan rubni test?","Kandidat može proći širu provjeru indeksa. Tačan test zadržava samo tačke u zatvorenom pravougaoniku. Potpuno obuhvaćeni rasponi su izuzetak."),
("Koju verziju izabrati?","Za ukupan posao ovog ulaza V6. Za upite uz već izgrađen indeks V4 ima najniži medijan, uz preklapanje raspona s V6. Novi ulaz traži novo mjerenje.")]):
    y=473+i*75
    text(42,y,title,11,teal,True)
    body(y+18,answer,size=10.2)
note(692,"Provjera i reprodukcija","Prošlo je 28 od 28 CTest testova. Detaljne komande i popis izvora su u docs/odbrana/README.md. Interaktivni prikaz index.html omogućava promjenu mjere, rasporeda i pravougaonika.",84)
page(9,"Dodatak   /   Windows","Koliko procesora koriste samo upiti?")
body(124,"Windows mjeri CPU vrijeme procesa između početka i kraja obrade jedne grupe. Izostavljeni su gradnja, priprema, provjera i ispis. Uzorak obuhvata pretragu, upis ID-jeva, OpenMP raspoređivanje, barijere i aktivno čekanje.")
def load_pct(mode,p,g=0):
    return float(next(r["cpu_pct"] for r in D["usage"] if r["mode"]==mode and int(r["threads"])==p and int(r["group"])==g))
head(202,"Udio kapaciteta osam logičkih procesora")
table(224,["Niti","Static","Dynamic 16","Guided 1"],
      [[p]+[n(load_pct("omp-"+m,p),1)+"%" for m in ("static","dynamic","guided")] for p in (1,2,4,8,16)],
      [82,143,143,143],24)
body(393,"Sekvencijalna kontrola koristi "+n(load_pct("seq",1),1)+"% ukupnog kapaciteta. Za svaki proces računamo 100 × zbir CPU vremena / (8 × zbir proteklog vremena). Tabela prikazuje medijan tri procesa. Niti koje čekaju u aktivnoj petlji takođe troše CPU vrijeme.",size=10.2)
head(470,"Dynamic 16 · osam niti · pojedinačne grupe")
bars(500,["Grupa "+str(g) for g in range(1,8)],[load_pct("omp-dynamic",8,g) for g in range(1,8)],100,"%",range(7))
note(678,"Zašto se razlikuje od VTunea na stranici 6?","Ovdje svaka grupa ima 60 uzastopnih obrada istih 2.000 upita sa zagrijanim izlaznim baferima. VTune Threading prikazuje efektivnu iskorištenost cijelog procesa. Windows CPU sat ima grub korak i uključuje aktivno čekanje. Postoci zato nisu direktno uporedivi.",95)
body(784,"Izvori   docs/odbrana/cpu.csv i cpu-raw.csv · Ryzen 5 2500U · V5 · sjeme 42",size=9)
c.save()
