from run import *
from statistics import median as med,quantiles
import re,html
docs=Path('docs/odbrana')
index=(docs/'index.html').read_text(encoding='utf8')
ns=[1,2,4,8,12,16]
data={'pages':[{},{}]}
def read(name):
    with (out/(name+'.csv')).open() as f:return list(csv.DictReader(f))
def f(x,d=2):
    return format(x,',.'+str(d)+'f').replace(',',' ').replace('.',',') if isinstance(x,(int,float)) else str(x)
def table(labels,rows):
    return '<div class="scroll"><table><thead><tr>'+''.join('<th>'+v+'</th>' for v in labels.split('|'))+'</tr></thead><tbody>'+''.join('<tr>'+''.join('<td>'+f(v)+'</td>' for v in row)+'</tr>' for row in rows)+'</tbody></table></div>'
def p(s):return '<p>'+s+'</p>'
def card(title,s):return '<article><h2>'+title+'</h2>'+s+'</article>'
def delta(a,i):return f((a/i-1)*100)+' %'
def best(rows,k=1):return min(rows,key=lambda r:r[k])
def bars(labels,a,i=None,unit='ms'):
    top=max(a+(i or [])) or 1
    s='<div class="key">'+('<span>■ Intel</span>　' if i else '')+'■ Ryzen · '+unit+'</div>'
    for j,l in enumerate(labels):
        s+='<div class="axis">'+str(l)+'<div>'
        for arr,cl in [(i,'intel'),(a,'amd')]:
            if arr:s+=f'<i class="{cl}" title="{f(arr[j])} {unit}" style="width:{100*arr[j]/top:.4f}%"></i>'
        s+='</div></div>'
    return s
def stats(t):
    q=quantiles(t,n=4,method='inclusive')
    return [q[1],q[0],q[2]]
def scale(file):
    raw=read(file)
    assert len(raw)==264
    result=[]
    for pin in (0,1):
        rows=[]
        for n in ns:
            sel=[r for r in raw if int(r['pin'])==pin and int(r['n'])==n]
            assert sorted(int(r['rep']) for r in sel)==list(range(-1,21))
            m,q1,q3=stats([float(r['ms']) for r in sel if int(r['rep'])>=0])
            if n==1:base=m
            rows.append([n,m,q1,q3,base/m,100*base/m/n,14e6/m,m/14])
        result.append(rows)
    return result
intel={}
for key,file,var in [('niti','affinity16','measurements'),('brute','brute_scaling','bruteRows')]:
    data[key]=scale(file)
    arr=json.loads(re.search('const '+var+r' = (\[.*?\]);',index)[1])
    intel[key]=[arr[:6],arr[6:12]]
def comparison(a,i):
    def diff(r,t,k):
        value=delta(r[k],t[k])
        winner='AMD' if r[k]>t[k] else 'Intel' if t[k]>r[k] else '='
        return value if k==1 else '<strong>'+winner+'</strong> '+value
    return table('Niti|Intel ms|AMD ms|Δ t (%)|Δ S (%)|Δ E (%)|Δ QPS (%)|Kraće',[[str(r[0]),t[1],r[1],*[diff(r,t,k) for k in [1,4,5,6]],'<strong>'+('Intel' if t[1]<r[1] else 'AMD' if t[1]>r[1] else '=')+'</strong>'] for r,t in zip(a,i)])
def scaling(key,pin,both):
    a=data[key][pin];i=intel[key][pin]
    win=best(a);iw=best(i)
    s=bars(ns,[r[1] for r in a],[r[1] for r in i] if both else None)+'<!--plot-->'
    s+=p(f'Ryzen postiže najkraći medijan na {win[0]} niti ({f(win[1])} ms). Srednjih 50 % mjerenja leži između {f(win[2])} i {f(win[3])} ms. Na 12 i 16 niti vrijeme se u odnosu na osam mijenja za {delta(a[4][1],a[3][1])} i {delta(a[5][1],a[3][1])}. Dodatne niti dijele osam logičkih procesora i mogu produžiti čekanje na barijeri.')
    s+=table('Niti|AMD ms|Q1|Q3|S (×)|E (%)|Upita/s|µs/upit',[[str(r[0]),*r[1:6],f(r[6],0),r[7]] for r in a])
    s+=p(f'Na osam niti ubrzanje iznosi {f(a[3][4])}× uz efikasnost {f(a[3][5])} %. Vezivanje na osam niti mijenja vrijeme za {delta(data[key][1][3][1],data[key][0][3][1])} prema slobodnom rasporedu.')
    if both:
        s+=comparison(a,i)+p(f'Intelov minimum je {f(iw[1])} ms na {iw[0]} niti. Na {win[0]} niti AMD odstupa za {delta(win[1],i[ns.index(win[0])][1])} u vremenu. Δ = 100 × (AMD/Intel − 1). Uz Δ S, E i QPS označen je veći rezultat. Kraće vrijeme je povoljnije. S i E imaju zasebnu osnovicu za svaki procesor.')
    return card(('V8 · KD-stablo' if key=='niti' else 'V9 · Brute force')+(' s vezivanjem' if pin else ' bez vezivanja'),s)

kd=read('long');bf=read('brute_long')
assert len(kd)==3 and len(bf)==5
assert float(kd[0]['batch_s'])>=330 and float(bf[0]['total'])-float(bf[0]['setup'])>=310
assert len(set(r['groups'] for r in kd))==len(set(r['groups'] for r in bf))==1
times=[float(r['total_s']) for r in kd]+[float(r['total']) for r in bf[:2]]
groups=[int(r['groups']) for r in kd+bf[:2]]
per=[1000*t/n for t,n in zip(times,groups)]
ip=[1000*t/n for t,n in zip([330.07,106.01,93.33,310.13,104.93],[17411]*3+[192]*2)]
labels=['KD · 1','V7 · 4','V8 · 4','V9 · 1','V9 · 4']
def buckets(both):
    s=table('AMD · niti|Grupa|Priprema (s)|Ukupno (s)|S (×)|E (%)|Upita/s',[[l,str(g),float((kd+bf[:2])[j]['prep_s' if j<3 else 'setup']),t,times[0 if j<3 else 3]/t,100*times[0 if j<3 else 3]/t/(1 if j in [0,3] else 4),f(14e6/per[j],0)] for j,(l,g,t) in enumerate(zip(labels,groups,times))])
    s+=p(f'KD-stablo je građeno {f(1000*float(kd[0]["tree_s"]))} ms. Indeks s pripremom zauzeo je {f(1000*float(kd[0]["setup_s"]))} ms. Tabela prikazuje kumulativnu pripremu upita za KD i jednokratno izdvajanje koordinata za V9. Osnovice su serijski KD i zasebni serijski AVX2.')
    s+=bars(labels[:3],per[:3],ip[:3] if both else None,'ms po grupi')
    s+=p(f'Grupisanje po procijenjenom broju pogodaka i centru upita u mreži 8 × 8 mijenja pripremu za {f(float(kd[2]["prep_s"])-float(kd[1]["prep_s"]))} s. Uz taj trošak V8 mijenja ukupno vrijeme za {delta(times[2],times[1])} prema V7. Obje verzije preskaču prazne upite. Razlika zato obuhvata redoslijed i raspodjelu posla.')
    if both:
        s+=table('Verzija|Intel ms/grupa|AMD ms/grupa|Δ vremena|Kraće',[[l,t,r,delta(r,t),'Intel' if t<r else 'AMD'] for l,r,t in zip(labels,per,ip)])
        s+=p('Intel je za KD obradio 17 411 grupa, a za V9 ukupno 192. Normalizacija na 14 000 upita ublažava razliku u obimu. Grupe se ciklično ponavljaju pa sastav zadnjeg ciklusa može odstupati. Intelovi baketi skratili su vrijeme za 11,96 %.')
    return card('Dugi testovi · priprema i obrada',s)

def workers(both):
    s=''
    for j,kind in enumerate(['direct','buckets','brute']):
        rows=[r for r in read('long_threads') if r['mode']==kind] if j<2 else bf[1:]
        assert len(rows)==4
        vals=[]
        for r in rows:
            w,z,n=[float(r[k]) for k in (('work_s','wait_s','jobs') if j<2 else ('work','wait','queries'))]
            vals.append([r['thread'],w,z,100*z/(w+z),f(n,0)])
        s+=f'<h3>V{7+j} · četiri vezane niti</h3>'+table('Nit|Rad (s)|Čekanje (s)|Čekanje (%)|Zadaci',vals)
        shares=[r[3] for r in vals]
        s+=p(f'Prosječni udio čekanja je {f(sum(shares)/4)} %, a raspon među nitima {f(max(shares)-min(shares))} procentnih poena. '+(['Za V7 Intel bilježi 1,49–1,67 % čekanja.','Kod V8 Intel bilježi 0,55–0,71 % čekanja.',''][j] if both else ''))
    return card('Raspodjela rada · Ryzen',s+p('Vrijeme rada uključuje prekide i dodjelu blokova. Čekanje se mjeri na barijeri. KD preskače prazne upite pa broj zadataka može biti manji od broja upita.'))
def tree(both):
    raw=read('tree64')
    assert len(raw)==22
    t=[med([float(r['build_s'])*1000 for r in raw if int(r['n'])==n]) for n in [1,4]]
    it=[44.22,78.69]
    s=bars(['1 nit','4 niti'],t,it if both else None)
    s+=table('Niti|AMD ms|S (×)|E (%)'+('|Intel ms|Δ vremena' if both else ''),[[str(n),m,t[0]/m,100*t[0]/m/n]+([i,delta(m,i)] if both else []) for m,i,n in zip(t,it,[1,4])])
    s+=p(f'Medijan 11 parova uz naizmjeničan redoslijed pokazuje da četiri niti mijenjaju vrijeme za {delta(t[1],t[0])}. U mjerenje ulaze stvaranje i gašenje tima. Za 200 000 tačaka povoljnija je gradnja na '+('jednoj niti.' if t[0]<t[1] else 'četiri niti.')+(' Na Intelu se serijska gradnja završila za 44,22 ms, a paralelna za 78,69 ms.' if both else ''))
    raw=read('tree64_profile')
    assert len(raw)==44
    rows=[[str(j),*[med([float(r[k])*1000 for r in raw if int(r['thread'])==j]) for k in ['tree_work','tree_wait']]] for j in range(4)]
    s+=table('Radnik|Sa zadatkom (ms)|Bez zadatka (ms)',rows)+p(f'Parlay je najduže bez zadatka držao radnika {max(rows,key=lambda r:r[2])[0]} prema medijanu. Ovaj instrumentirani prolaz prati raspoređivač unutar gradnje. Ne uključuje cijeli životni vijek tima.')
    if both:s+=p('Intelova gradnja na četiri niti daje 0,56× i 14,05 % efikasnosti. Ryzen postiže '+f(t[0]/t[1])+'× i '+f(25*t[0]/t[1])+' %. Oba sistema imaju veći medijan na četiri niti, za razliku od paralelne obrade upita.')
    return card('Paralelna gradnja · list od 64 tačke',s)
names=['Sekvencijalna obrada','OpenMP static','OpenMP dynamic','Grupni upis ID-jeva','SIMD i baferi','Mortonov redoslijed','Mreža 256 × 256','KD bez baketa','KD s baketima','Brute force AVX2']
def series(v,block=16):
    raw=read(f'V{v}_{block}')
    assert len(raw)==6 and len(set(r['checksum'] for r in raw))==1
    if block==16:assert raw[0]['verified']=='ok'
    return raw[1:]
def medianfield(rows,k):return med(float(r[k]) for r in rows)
hist=[series(v) for v in range(7)]
assert len(set(rows[0]['checksum'] for rows in hist))==1
qt=[medianfield(rows,'query_ms') for rows in hist]
def history():
    rows=[]
    for v,r in enumerate(hist):
        m=qt[v]
        rows.append(['V'+str(v),*[medianfield(r,k) for k in ['prep_ms','build_ms','query_ms','total_ms']],qt[0]/m,f(14e6/m,0),m/14])
    s=bars([r[0] for r in rows],qt)+table('Verzija|Priprema|Indeks|Upiti|Ukupno|V0/V|Upita/s|µs/upit',rows)
    s+=p(f'Medijani u ms za pet procesa nakon provjerenog zagrijavanja. Zbir zasebnih medijana može odstupati od medijana ukupnog vremena. V0 radi na jednoj niti, V1–V6 na četiri. Najkraća obrada je V{qt.index(min(qt))} ({f(min(qt))} ms). Svi prolazi imaju isti kontrolni zbir {hist[0][0]["checksum"]}.')
    s+=p(f'Prelazak sa statičke na dinamičku dodjelu mijenja vrijeme za {delta(qt[2],qt[1])}, grupni upis za {delta(qt[3],qt[2])}, a SIMD s ponovnom upotrebom prostora za {delta(qt[4],qt[3])}. V4 mijenja i upravljanje baferima pa nije moguće izolovati doprinos AVX2.')
    changes=[qt[j]-qt[j+1] for j in range(6)]
    j=changes.index(max(changes))
    s+=p(f'Najveće apsolutno skraćenje između susjednih verzija je {f(changes[j])} ms pri prelasku V{j} → V{j+1}. Za Intel su u završnoj aplikaciji dostupna trajanja profila V0–V6. Različita instrumentacija i obim onemogućavaju izračun pouzdane procentualne razlike prema ovim prolazima.')
    s+=p('Na Ryzenu V5 u jednom prolazu traje '+f(qt[5])+' ms za upite prema '+f(qt[4])+' ms za V4. Međutim, proces sa 100 prolaza traje 4,32 s za V5 i 4,79 s za V4. To pokazuje zašto rezultat jednog hladnijeg prolaza ne treba prenositi na dug rad sa istim indeksom.')
    return card('Historijske verzije · 7 × 2 000 upita',s)
def blocks():
    s=''
    for title,serieslist in [('Verzija',[(f'V{v}',r) for v,r in enumerate(hist)]),('Blok V2',[(str(k),series(2,k)) for k in [1,4,8,16,32,64,128]])]:
        rows=[]
        for label,r in serieslist:
            m,q1,q3=stats([float(x['query_ms']) for x in r])
            rows.append([label,m,q1,q3,q3-q1])
        s+=table(title+'|Medijan (ms)|Q1|Q3|IQR',rows)
        s+=p(f'Najkraći medijan ima {best(rows)[0]} ({f(best(rows)[1])} ms). Najmanji interkvartilni raspon ima {best(rows,4)[0]} ({f(best(rows,4)[4])} ms).')
    return card('Varijabilnost i veličina bloka',s+p('Dodatni test V2 koristi četiri niti i dinamičku dodjelu. Sitniji blokovi povećavaju broj preuzimanja, dok veliki blokovi ostavljaju manje prilika za preraspodjelu. Pet uzoraka po bloku dovoljno je za opis serije, ali bliske rezultate treba provjeriti novim redoslijedom.'))

def compare(both):
    s=''
    for pin in [0,1]:
        a=data['niti'][pin];b=data['brute'][pin]
        rows=[[str(n),x[1],y[1],y[1]/x[1]]+([intel['brute'][pin][j][1]/intel['niti'][pin][j][1]] if both else []) for j,(n,x,y) in enumerate(zip(ns,a,b))]
        s+='<h3>'+('S vezivanjem' if pin else 'Bez vezivanja')+'</h3>'+table('Niti|V8 ms|V9 ms|V9/V8'+('|Intel V9/V8' if both else ''),rows)
        s+=p(f'Na osam niti V9 traje {f(rows[3][3])} puta duže od V8 na Ryzenu. '+('Na Intelu je omjer '+f(rows[3][4])+'×.' if both else ''))
    return card('Isti broj upita · KD i brute force',s+p('V9 za svaku grupu provjerava 2,8 milijardi parova tačke i pravougaonika. V8 koristi granice podstabala i preskače sigurno prazne upite. Tabela mjeri ponovljenu obradu na pripremljenim podacima. Za jednokratnu obradu treba dodati gradnju indeksa.'))
def intro(both):
    s=table('Osobina|Intel Core i5-1145G7|AMD Ryzen 5 2500U',[
        ['Arhitektura','Tiger Lake','Zen'],['Jezgre / logički procesori','4 / 8','4 / 8'],['Sistem','Windows','Windows 10 · 19044'],['V7–V9','MSVC · prema skriptama','Clang 23.1.7 · LLVM OpenMP'],['SIMD','AVX2','AVX2'],['Profiliranje','VTune','Windows · AMD uProf 5.3']]) if both else ''
    s+=p('Oba sistema imaju četiri fizičke jezgre. Na 12 i 16 niti operativni sistem raspoređuje više radnika nego što ima logičkih procesora. Razlike u kompajleru, OpenMP biblioteci i stanju laptopa ograničavaju zaključke o arhitekturi.' if both else 'Mjerenje na AMD Ryzen 5 2500U · Windows 10, četiri jezgre i osam logičkih procesora. Clang 23.1.7, C++20, -O3, AVX2 i LLVM OpenMP.')
    s+=p('Ulaz čini 200 000 grupisanih tačaka, sjeme 42 i širina 0,1. V0–V6 koriste sedam grupa po 2 000 upita. V7–V9 generišu po 14 000 upita s uniformnim centrima i rubnim ograničenjem. Različite serije nemaju zajedničku osnovicu. Standardne biblioteke mogu različito preslikati isti generator u realne koordinate.')
    s+=p('Skaliranje koristi sjeme 65 999 za zagrijavanje i 66 000–66 020 za mjerenje, redoslijed konfiguracija prema sjemenu 101. Q1 i Q3 su inkluzivni kvartili. Ubrzanje S = medijan na jednoj niti / medijan na p niti. Efikasnost E = 100 S/p. Propusnost je 14 000 podijeljeno vremenom u sekundama.')
    s+=p('Dugi testovi počinju sjemenom 88 000. KD ponavlja ciklus od 64 grupe. V9 je dostigao 310 s nakon 50 grupa, a preostalih 14 provjereno je zasebno. KD koristi list od 64 tačke, četiri dijela pripreme, tri razreda pogodaka i blok od 64. Kontrola ID-jeva prema BulkIdIndex izvodi se izvan obrade. Historijske verzije provjerene su iscrpnom pretragom.')
    s+=p('Intelove vrijednosti potiču iz aplikacije i izvještaja na reviziji cf555df, za KD iz kontrolne serije 21.12. Podaci i7-1355U i Linux mjerenja isključeni su iz poređenja. Zaokružene Intelove vrijednosti mogu dati mala odstupanja pri ponovnom računanju.')
    return card('Intel i Ryzen · metodologija' if both else 'Ryzen · metodologija',s)
def conclusion(both):
    s=''
    for key,title in [('niti','V8'),('brute','V9')]:
        a=min(map(best,data[key]),key=lambda r:r[1]);i=min(map(best,intel[key]),key=lambda r:r[1])
        s+=p(f'{title} na Ryzenu u osnovnoj seriji ima najniži medijan bez vezivanja na {a[0]} niti ({f(a[1])} ms, {f(a[4])}×, {f(a[5])} %). '+(f'Intelov minimum je {f(i[1])} ms na {i[0]} niti. Pri osam nevezanih niti Intel postiže {f(intel[key][0][3][4])}×, a Ryzen {f(data[key][0][3][4])}×. Intel obrađuje grupu za {f(100*(1-intel[key][0][3][1]/data[key][0][3][1]))} % manje vremena.' if both else ''))
    s+=p('Na osam nevezanih niti V8 ima veće relativno ubrzanje na Ryzenu (4,40×) nego na Intelu (3,57×), dok je kod V9 odnos obrnut (3,24× i 3,89×). Intelov niži početni medijan kod V8 ostavlja mu prednost u vremenu i kada Ryzen postiže veće relativno ubrzanje.' if both else 'Kod V8 prelazak s jedne na osam nevezanih niti daje 4,40×, a kod V9 daje 3,24×. Veća količina rada po upitu u V9 sama po sebi ne garantuje bolje skaliranje.')
    s+=p('Među V0–V6 najbrža obrada u pojedinačnim prolazima pripada V4, dok V6 ima najkraće ukupno vrijeme zahvaljujući jeftinijoj gradnji mreže. U profilu od 100 prolaza V6 traje 3,59 s prema 4,32 s za V5. Prednost zavisi od toga koliko puta se indeks koristi. Za V7–V9 mjerene su drugačije grupe, pa ih ne rangiramo prema tim vremenima.')
    s+=p('Na Ryzenu je V9 s 12 nevezanih niti kraći samo 1,52 % nego sa osam. Takav minimum ne dokazuje stabilnu prednost dodatnih niti. Kod V8 minimum se pomjerio sa osam nevezanih niti (10,98 ms) na 12 u ponovljenoj seriji (10,95 ms). Kvartili se preklapaju. Osam niti je razuman početni izbor, dok 12 treba provjeriti pod očekivanim opterećenjem. Na osam nevezanih niti KD je na Ryzenu približno 74 puta brži od iscrpnog prolaza kroz tačke.')
    s+=p('U dugom KD testu baketi smanjuju ukupno vrijeme za 17,13 %. Prosječan udio čekanja raste iako obrada traje kraće. Radnici su s baketima utrošili oko 87 s na rad, prema oko 107 s bez njih. Korist je u aktivnom dijelu petlje. Prostorna blizina susjednih upita može poboljšati ponovnu upotrebu podataka, ali bez brojača promašaja to ostaje hipoteza.')
    s+=p('Tiger Lake i Zen mogu različito reagovati na obrasce pristupa podacima, grananje i AVX2. Radni takt, propusnost memorije i iskorištenost SIMD jedinica nisu direktno mjereni. Na Ryzenu je tokom testa bilo slobodno svega oko 273 MiB fizičke memorije u jednom očitanju. V9 je u dugom testu zauzeo više od 3 GB privatne memorije. Uticaj straničenja nije izolovan.')
    s+=p('Za ponovljene upite na ovom skupu preporuka je serijska gradnja i paralelna obrada s baketima. Ubrzanje u odnosu na vlastitu osnovicu treba čitati uz apsolutnu propusnost. Zaključak se odnosi na testirane sisteme i raspodjelu, a za generalizaciju treba ponoviti serije uz isti alatni lanac i kontrolisano memorijsko opterećenje.')
    return card('Zaključak · izbor algoritma i broja niti',s)

def grid():
    raw=read('grid_series')
    assert len(raw)==140 and all(read('grid'+side)[0]['verified']=='ok' for side in ('128','512'))
    s=''
    for dist in ('clustered','uniform'):
        t=[]
        for width in (.1,.02):
            for side in ('0','128','256','512'):
                rows=[r for r in raw if float(r['w'])==width and r['dist']==dist and r['grid_size']==side and r['profile_repeats']=='1']
                assert len(rows)==7
                t.append([f(width),side if side!='0' else 'KD',*[medianfield(rows,k) for k in ['build_ms','query_ms','total_ms']]])
        s+='<h3>'+('Grupisane tačke' if dist=='clustered' else 'Uniformne tačke')+'</h3>'+table('Širina|Indeks|Gradnja ms|Upiti ms|Ukupno ms',t)
        s+=p('Najmanje ukupno vrijeme za širinu 0,1 daje indeks '+best(t[:4],4)[1]+' ('+f(best(t[:4],4)[4])+' ms), a za 0,02 indeks '+best(t[4:],4)[1]+' ('+f(best(t[4:],4)[4])+' ms).')
    return card('V6 · veličina mreže i raspodjela',p('Izvorna skripta mjeri.py koristi četiri niti, prostornu podjelu i sedam mjerenja nakon zagrijavanja. Broj označava ćelije po osi. KD je kontrolna putanja bulk-local iz paketa V6. Prikazan je prvi prolaz. Serija s 20 prolaza čuva se zasebno u istom CSV-u.')+s)
def profiles(both):
    descriptions=[
    'Sekvencijalni prolaz obilazi stablo i kopira kandidate. Jedna potpuno aktivna nit na ovom sistemu može zauzeti približno 12,5 % ukupnog kapaciteta.',
    'Statička podjela smanjuje trošak raspoređivanja, ali ne uzima u obzir koliko pogodaka pojedini pravougaonik vraća.',
    'Dinamička dodjela u blokovima od 16 omogućava preuzimanje dodatnog posla kada radnik ranije završi svoj dio.',
    'Za potpuno pokrivena podstabla program prenosi raspone ID-jeva, čime smanjuje potrebu za pojedinačnom obradom kandidata.',
    'Vektorske provjere na rubu i ponovna upotreba bafera mogu smanjiti rad po kandidatu. Razlika zavisi i od broja rubnih tačaka.',
    'Mortonov redoslijed približava prostorno povezane podatke. Dodatna priprema ima veću relativnu težinu pri jednom prolazu.',
    'Unutrašnje ćelije omogućavaju grupni upis, dok rubne zahtijevaju provjere. Gušća mreža povećava broj ćelija koje pravougaonik pokriva.',
    'V7 procjenjuje kapacitet rezultata i preskače prazne upite. U kratkom profilu gradnja indeksa i pokretanje tima zauzimaju dio trajanja.',
    'Baketi mijenjaju redoslijed obrade. Dugi test izoluje njihovu korist pouzdanije jer obje konfiguracije koriste već izgrađeno stablo.',
    'AVX2 poredi više koordinata po instrukciji. Svaki upit i dalje prolazi kroz niz tačaka, što objašnjava veliki obim rada u odnosu na KD.']
    s=''
    for v,name in enumerate(names):
        r=json.loads((out/f'V{v}_process.json').read_text())
        t=r['wall'];c=r['cpu']
        sub=table('Trajanje (s)|CPU (s)|Prosjek niti|Kapacitet (%)',[[f(t,3),f(c,3),c/t,r['util']]])
        sub+=bars(['Proces','CPU'],[t,c],unit='s')+p(f'Proces je u prosjeku koristio {f(c/t)} logičkih procesora. '+descriptions[v])
        if v in [1,2,3,4,5,6,8]:
            prior=json.loads((out/f'V{v-1}_process.json').read_text())
            sub+=p(f'Prema V{v-1} trajanje procesa se mijenja za {delta(t,prior["wall"])}, a zbir CPU vremena za {delta(c,prior["cpu"])}. To je jedan profil s uključenim pokretanjem procesa.')
        if both:sub+=p('Intelov VTune CPI za ovu verziju iznosi '+['0,522','0,730','0,684','1,381','1,304','1,352','1,696','1,133','1,120','0,474'][v]+'. AMD CPI nije dostupan.')
        if v%2==0:pair=''
        pair+='<h3>V'+str(v)+' · '+name+'</h3>'+sub
        if v%2:s+=card('Ryzen · procesorsko vrijeme V'+str(v-1)+' i V'+str(v),pair)
    return s
def methodology():
    return card('Profiliranje · dostupnost brojača',p('AMD uProf je za V0–V9 dovršio vremensko uzorkovanje, ali se izvoz svakog profila prekinuo tokom prevođenja podataka s greškom 0xC0000005. Pregled funkcija dolazi iz zasebnog Windows uzorkovanja. Dostupna su samo softverska mjerenja.')+p('Windows GetProcessTimes daje zbir korisničkog i sistemskog vremena svih niti. Proteklo vrijeme uključuje pokretanje procesa, pripremu i izlaz. Udio kapaciteta dobija se dijeljenjem CPU vremena sa osam puta proteklo vrijeme. Kratki profili osjetljivi su na rezoluciju sistemskog tajmera.')+p('V0–V6 obrađuju 100 prolaza uz isti indeks. Njihov CSV prikazuje faze prvog prolaza. V7–V9 koriste zasebne procese s četiri vezane niti za sedam grupa po 14 000 upita sa sjemenima 66 000–66 006. Provjera se obavlja u glavnim testovima. Trajanje ovih profila nije vrijeme skaliranja.')+p('AMD uProf na ovom Windows sistemu pod Hyper-V prijavljuje nedostupne Core, L3, DF i UMC brojače te IBS. Zbog toga nema pouzdanih mjerenja broja instrukcija, ciklusa, IPC, CPI, promašaja L1–L3, grananja, memorijske propusnosti, iskorištenja SIMD-a ni udjela zastoja u prednjem i zadnjem dijelu procesora. Za njih treba okruženje s podržanim pristupom brojačima i odgovarajućim upravljačkim programom. Intelove kategorije VTune nisu prenesene na AMD.'))

def hotspots():
    from collections import Counter
    s=''
    for v in range(10):
        counts=Counter()
        for r in read('samples'+str(v)):
            fn=r['function'].split('(')[0] if '<' not in r['function'] else r['function']
            while re.search(r'<[^<>]*>',fn):fn=re.sub(r'<[^<>]*>','',fn)
            fn=fn.split('(')[0].split('::')[-1].strip() or r['function'][:28]
            key=fn+' · '+r['source'].split(':')[0]
            counts[key]+=int(r['count'])
        total=sum(counts.values())
        top=[(k,n) for k,n in counts.most_common() if not k.startswith(('DLL','??'))][:3]
        if v%3==0:page=''
        page+=f'<h3>V{v} · {names[v]} · {total} uzoraka</h3>'
        page+=table('Funkcija i izvor|Uzorci|Udio (%)',[[html.escape(k[:49]),str(n),100*n/total] for k,n in top])
        page+=p('Najčešća prepoznata lokacija je '+html.escape(top[0][0][:60])+f' ({f(top[0][1]*100/total)} % svih uzoraka). Izvan programa je {counts["DLL · "]} uzoraka.' if top else 'Nema pouzdano prepoznate funkcije u ovom profilu.')
        if v==0:page+=p('Dodjela tačke je prva i u Intelovom VTune profilu (28,47 % CPU vremena). Različite metode uzorkovanja dopuštaju poređenje redoslijeda, ali ne i izjednačavanje udjela.')
        if v%3==2 or v==9:
            s+=card('Uzorkovanje funkcija · Ryzen',page+p('Dijagnostički program uzorkuje aktivne niti pokrenutog procesa u nasumičnim intervalima uz pauze 3–9 ms. llvm-addr2line povezuje adresu s kodom. Udio uzoraka nije udio CPU vremena. Kratke serije V7 i V8 objedinjene su iz šest procesa. Bibliotečke funkcije i optimizacija koda mogu sakriti pozivaoca.'))
    return s
links='<article><h2>Izvještaji</h2><p><a href="P07-zavrsni-izvjestaj.pdf">Zajednički PDF</a> · <a href="P07-zavrsni-izvjestaj.html#ryzen">HTML · Ryzen</a> · <a href="P07-Intel.pdf">Izvorni Intel PDF</a> · <a href="P07-Intel.html">Izvorni Intel HTML</a></p><p><a href="#grafikoni">Skaliranje i grafikoni</a> · <a href="#vtune">Historijske verzije i funkcije</a> · <a href="#mikro">Procesorsko vrijeme V0–V9</a></p></article>'
def balance():
    it=[[(101.37,1.53),(101.10,1.63),(101.10,1.63),(101.02,1.71)],[(89.36,.50),(89.13,.60),(89.16,.55),(89.11,.64)],[(104.57,.32),(101.66,3.24),(100.14,4.75),(100.23,4.67)]]
    s=p('Svaka vrijednost predstavlja milisekunde po grupi i niti. Mjerenje obuhvata aktivnu petlju i čekanje na barijeri. Broj niti je četiri. Oznake radnika nisu identifikatori istih fizičkih jezgri na različitim računarima.')
    for j,mode in enumerate(['direct','buckets','brute']):
        r=[x for x in read('long_threads') if x['mode']==mode] if j<2 else bf[1:]
        rows=[]
        for k,(u,z) in enumerate(it[j]):
            am,aw=[float(r[k][key])*1000/groups[j+1] for key in (['work_s','wait_s'] if j<2 else ['work','wait'])]
            im,iw=[1000*x/(17411 if j<2 else 192) for x in (u,z)]
            rows.append([str(k),im,am,delta(am,im),f(iw,3),f(aw,3),delta(aw,iw)])
        s+='<h3>V'+str(j+7)+'</h3>'+table('Nit|Intel rad|AMD rad|Δ rada|Intel čeka|AMD čeka|Δ čekanja',rows)
        s+=p('Prosječno vrijeme rada po niti je '+f(sum(x[1] for x in rows)/4)+' ms na Intelu i '+f(sum(x[2] for x in rows)/4)+' ms na Ryzenu. Velike relativne promjene kratkih čekanja treba posmatrati uz apsolutne vrijednosti.')
    return card('Rad i čekanje · ms po grupi',s)
def repeat():
    other=scale('repeat/affinity16')
    s=p('Drugo pokretanje pin16 koristi isti izvršni fajl, sjemena, zagrijavanje i 21 mjerenje. To je zasebna provjera ponovljivosti. Osnovna serija ostaje nepromijenjena.')
    for pin in (0,1):
        rows=[[str(n),r[1],t[1],t[2],t[3],delta(t[1],r[1])] for n,r,t in zip(ns,data['niti'][pin],other[pin])]
        s+='<h3>'+('S vezivanjem' if pin else 'Bez vezivanja')+'</h3>'+table('Niti|Prvi ms|Drugi ms|Q1 drugi|Q3 drugi|Δ vremena',rows)
        s+=p('Najkraći medijan se u ponovljenoj seriji javlja na '+best(rows,2)[0]+' niti i iznosi '+f(best(rows,2)[2])+' ms. U prvom prolazu minimum je bio na '+best(rows)[0]+' niti.')
    return card('V8 · ponovljeno skaliranje',s)
def schedule():
    raw=read('guided/raw')
    cfg=json.loads((out/'guided/choice.json').read_text())
    rows=[]
    for seed in ['42','73']:
        for n in ['1','2','4','8','16']:
            vals=[]
            for mode,chunk in [('omp-static',0),('omp-dynamic',16),('omp-guided',cfg['fixed']),('omp-guided',cfg['tuned'][n])]:
                sel=[r for r in raw if r['stage']=='confirm' and r['seed']==seed and r['variant']=='bulk-local' and r['dist']=='clustered' and r['actual_threads']==n and r['mode']==mode and int(r['chunk'])==chunk and int(r['rep'])>=0]
                assert len(sel)==7
                vals.append(medianfield(sel,'query_ms'))
            rows.append([seed,n,*vals,str(cfg['tuned'][n])])
    s=p('Zaseban izvor 4233b63 koristi bulk-local bez preusmjeravanja na bakete. Nakon tri probna mjerenja po bloku odabrana je zajednička donja granica '+str(cfg['fixed'])+' za guided i posebna po broju niti. U tabeli su medijani sedam potvrda u ms nakon zagrijavanja. Dynamic koristi blok od 16.')
    s+=table('Sjeme|Niti|Static|Dynamic|Guided|Prilagođeni|Blok',rows)
    for seed in ['42','73']:
        t,n,k=min((row[k],row[1],k) for row in rows if row[0]==seed for k in range(2,6))
        s+=p('Sjeme '+seed+' daje minimum od '+f(t)+' ms na '+n+' niti za '+['static','dynamic','guided','prilagođeni guided'][k-2]+'.')
    pol=read('policies')
    rows=[]
    for n in ['4','8','16']:
        vals=[]
        for mode,policy in [('omp-dynamic','ACTIVE'),('omp-dynamic','PASSIVE'),('omp-guided','ACTIVE'),('omp-guided','PASSIVE'),('threads','default')]:
            sel=[r for r in pol if r['version']=='V5' and r['mode']==mode and r['policy']==policy and r['actual_threads']==n and int(r['rep'])>=0]
            assert len(sel)==8
            vals.append(medianfield(sel,'query_ms'))
        rows.append([n,*vals])
    s+=table('Niti|Dyn. aktivno|Pasivno|Guided aktivno|Pasivno|C++ niti',rows)
    s+=p('Medijani osam prolaza u ms. Na 16 niti pasivno čekanje kod dinamičke dodjele mijenja vrijeme za '+delta(rows[-1][2],rows[-1][1])+'. Aktivno čekanje može zauzeti procesor potreban drugom radniku. Podaci za uniformnu raspodjelu, mrežu i pojedinačne radnike nalaze se u ryzen/raw/guided.')
    return card('OpenMP · raspored i politika čekanja',s)
def lines():
    s=''
    for k in ['niti','brute']:
        a=data[k][0];i=intel[k][0]
        s+='<h3>'+('V8 · KD s baketima' if k=='niti' else 'V9 · Brute force')+'</h3><div class="key"><span>■ Intel</span>　■ Ryzen</div>'
        s+='<svg viewBox="0 0 600 225" aria-label="Ubrzanje prema broju nevezanih niti">'
        for j in range(6):
            y=190-j*33
            s+=f'<path d="M45 {y}H580" stroke="#cbd8de"/><text x="12" y="{y+5}">{j}×</text>'
        for n in ns:s+=f'<text x="{45+32*n}" y="210">{n}</text>'
        s+='<text x="285" y="224">Niti</text>'
        for color,r in [('#1966ab',i),('#be4b23',a)]:
            pts=' '.join(f'{45+32*x[0]},{190-33*x[4]}' for x in r)
            s+=f'<polyline points="{pts}" fill="none" stroke="{color}" stroke-width="3"/>'
        s+='</svg>'+p('Na osam niti Intel postiže '+f(i[3][4])+'× i Ryzen '+f(a[3][4])+'×. U odnosu na osam niti, šesnaest mijenja ubrzanje za '+delta(i[-1][4],i[3][4])+' na Intelu i '+delta(a[-1][4],a[3][4])+' na Ryzenu.')
    return card('Ubrzanje bez vezivanja niti',s)


if __name__=='__main__':
    assert '88050..88063' in (out/'verify_extra.txt').read_text()
    for both,pages in enumerate(data['pages']):
        pages['izvjestaj']=links+conclusion(both)+intro(both)+history()
        pages['poredjenje']=compare(both)+conclusion(both)
        pages['baketi']=buckets(both)+repeat()
        pages['rad']=workers(both)+(balance() if both else '')
        pages['stablo']=tree(both)
        pages['mikro']=methodology()+profiles(both)
        pages['vtune']=history()+blocks()+grid()+schedule()+hotspots()
        for k in ('niti','brute'):
            for j in (0,1):pages[k+str(j)]=scaling(k,j,both)
    pages['poredjenje']+=lines()
    (docs/'ryzen-data.js').write_text('const RYZEN = '+json.dumps(data,ensure_ascii=False,indent=1)+';\n',encoding='utf8')
    content=intro(True)+''.join(pages[k] for k in ['vtune','baketi','rad','stablo','niti0','niti1','brute0','brute1','poredjenje','mikro'])
    content=content.replace(conclusion(True),'')+conclusion(True)
    css=(docs/'ryzen.css').read_text(encoding='utf8')
    body='<div class="zen" id="ryzen">'+content+'</div>'
    original=(docs/'P07-Intel.html').read_bytes()
    (docs/'P07-zavrsni-izvjestaj.html').write_bytes(original.replace(b'</head>',('<style>'+css+'</style></head>').encode()).replace(b'</body>',(body+'</body>').encode()).replace('1145G7</h1>\r\r\n'.encode(),b'1145G7</h1>\n'))
    (b/'appendix.html').write_text('<!doctype html><html lang="bs"><meta charset="utf-8"><style>@page{size:A4;margin:16mm}body{margin:0}*{box-sizing:border-box}'+css+'</style>'+body+'</html>',encoding='utf8')
