from pathlib import Path
import csv,json
out=Path('ryzen/msvc')
b=Path('build/ryzen')
b.mkdir(exist_ok=True,parents=True)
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
for key,file,var in [('niti','affinity16','measurements'),('brute','scale/brute_scaling','bruteRows')]:
    data[key]=scale('pin16/affinity16' if key=='niti' else file)
    arr=json.loads(re.search('const '+var+r' = (\[.*?\]);',index)[1])
    intel[key]=[arr[:6],arr[6:12]]
def comparison(a,i):
    def diff(r,t,k):
        value=delta(r[k],t[k])
        winner='AMD' if r[k]>t[k] else 'Intel' if t[k]>r[k] else '='
        return value if k==1 else '<strong>'+winner+'</strong> '+value
    return table('Niti|Intel ms|AMD ms|Δ t (%)|Δ S (%)|Δ E (%)|Δ QPS (%)|Kraće',[[str(r[0]),t[1],r[1],*[diff(r,t,k) for k in [1,4,5,6]],'<strong>'+('Intel' if t[1]<r[1] else 'AMD' if t[1]>r[1] else '=')+'</strong>'] for r,t in zip(a,i)])
runs=[data['niti'],scale('B/affinity16'),scale('C/affinity16')]
data['runs']=runs
titles=['Serija A','Serija B','Serija C']
def scaling(key,pin,both,run=0):
    series=runs[run] if key=='niti' else data[key]
    a=series[pin];i=intel[key][pin]
    win=best(a);iw=best(i)
    s=bars(ns,[r[1] for r in a],[r[1] for r in i] if both else None)+'<!--plot-->'
    s+=p(f'Ryzen postiže najkraći medijan na {win[0]} niti ({f(win[1])} ms). Srednjih 50 % mjerenja leži između {f(win[2])} i {f(win[3])} ms. Na 12 i 16 niti vrijeme se u odnosu na osam mijenja za {delta(a[4][1],a[3][1])} i {delta(a[5][1],a[3][1])}. Dodatne niti dijele osam logičkih procesora i mogu produžiti čekanje na barijeri.')
    s+=table('Niti|Medijan (ms)|Q1|Q3|Ubrzanje|Efikasnost|Upita/s',[[str(r[0]),*r[1:4],f(r[4])+'×',f(r[5])+' %',f(r[6],0)] for r in a])
    s+=p(f'Na osam niti ubrzanje iznosi {f(a[3][4])}× uz efikasnost {f(a[3][5])} %. Vezivanje na osam niti mijenja vrijeme za {delta(series[1][3][1],series[0][3][1])} prema slobodnom rasporedu.')
    if both:
        s+=comparison(a,i)+p(f'Intelov minimum je {f(iw[1])} ms na {iw[0]} niti. Na {win[0]} niti AMD odstupa za {delta(win[1],i[ns.index(win[0])][1])} u vremenu. Δ = 100 × (AMD/Intel − 1). Uz Δ S, E i QPS označen je veći rezultat. Kraće vrijeme je povoljnije. S i E imaju zasebnu osnovicu za svaki procesor.')
    if key=='niti':
        s+=p(f'{titles[run]} · E na dvije niti = {f(a[0][1],4)} / (2 × {f(a[1][1],4)}) × 100 = {f(a[1][5])} %. To je odnos medijana, a ne zauzetost CPU-a.')
    return card(('V8 · KD-stablo' if key=='niti' else 'V9 · Brute force')+(' s vezivanjem' if pin else ' bez vezivanja'),s)

kd=read('long/long');bf=read('brute/brute_long')
assert len(kd)==3 and len(bf)==5
assert float(kd[0]['batch_s'])>=330 and float(bf[0]['total'])-float(bf[0]['setup'])>=310
assert len(set(r['groups'] for r in kd))==len(set(r['groups'] for r in bf))==1
times=[float(r['total_s']) for r in kd]+[float(r['total']) for r in bf[:2]]
groups=[int(r['groups']) for r in kd+bf[:2]]
per=[1000*t/n for t,n in zip(times,groups)]
ip=[1000*t/n for t,n in zip([330.0679564,106.0059825,93.3262858003,310.1330364,104.929279],[17411]*3+[192]*2)]
labels=['KD · 1','V7 · 4','V8 · 4','V9 · 1','V9 · 4']
def buckets(both):
    s=table('AMD · niti|Grupa|Priprema (s)|Ukupno (s)|S (×)|E (%)|Upita/s',[[l,str(g),float((kd+bf[:2])[j]['prep_s' if j<3 else 'setup']),t,times[0 if j<3 else 3]/t,100*times[0 if j<3 else 3]/t/(1 if j in [0,3] else 4),f(14e6/per[j],0)] for j,(l,g,t) in enumerate(zip(labels,groups,times))])
    s+=p(f'KD-stablo je građeno {f(1000*float(kd[0]["tree_s"]))} ms. Indeks s pripremom zauzeo je {f(1000*float(kd[0]["setup_s"]))} ms. Tabela prikazuje kumulativnu pripremu upita za KD i jednokratno izdvajanje koordinata za V9. Osnovice su serijski KD i zasebni serijski AVX2.')
    s+=bars(labels[:3],per[:3],ip[:3] if both else None,'ms po grupi')
    s+=p(f'Grupisanje po procijenjenom broju pogodaka i centru upita u mreži 8 × 8 mijenja pripremu za {f(float(kd[2]["prep_s"])-float(kd[1]["prep_s"]))} s. Uz taj trošak V8 mijenja ukupno vrijeme za {delta(times[2],times[1])} prema V7. Obje verzije preskaču prazne upite. Razlika zato obuhvata redoslijed i raspodjelu posla.')
    if both:
        s+=table('Verzija|Intel ms/grupa|AMD ms/grupa|Δ vremena|Kraće',[[l,t,r,delta(r,t),'Intel' if t<r else 'AMD'] for l,r,t in zip(labels,per,ip)])
        s+=p('Intel je za KD obradio 17 411 grupa, a za V9 ukupno 192. Normalizacija na 14 000 upita ublažava razliku u obimu. Grupe se ciklično ponavljaju pa sastav zadnjeg ciklusa može odstupati. Intelovi baketi skratili su vrijeme za 11,96 %.')
    s+=p('V7 i V8 obradili su po 119 980 000 upita, a V9 po 756 000. Samo grupisanje na četiri niti štedi 22,66 s. Priprema upita već je u ukupnom vremenu. Za međusobno poređenje algoritama koriste se kratki testovi.')
    return card('Dugi testovi · priprema i obrada',s)

def workers(both,graph=False):
    plots=p('Četiri vezane niti · dugi testovi. Zelena označava rad, narandžasta čekanje na barijeri. Svaki stubac predstavlja 100 % vremena jedne niti. Broj upita se razlikuje između testova.')
    s=''
    for j,kind in enumerate(['direct','buckets','brute']):
        rows=[r for r in read('long/long_threads') if r['mode']==kind] if j<2 else bf[1:]
        assert len(rows)==4
        vals=[]
        for r in rows:
            w,z,n=[float(r[k]) for k in (('work_s','wait_s','jobs') if j<2 else ('work','wait','queries'))]
            vals.append([r['thread'],w,z,100*z/(w+z),f(n,0)])
        s+=f'<h3>V{7+j} · četiri vezane niti</h3>'+table('Nit|Rad (s)|Čekanje (s)|Čekanje (%)|Zadaci',vals)
        name=['V7 · Bez baketa','V8 · S baketima','V9 · Brute force'][j]
        plots+=f'<h3>{name}</h3>'
        for tid,w,z,share,_ in vals:
            label=f'Nit {tid} · rad {f(w)} s · čekanje {f(z)} s ({f(share)} %)'
            plots+=f'<div class="worker-time" style="margin:8px 0;font-size:14px">{label}<div role="img" aria-label="{label}" style="display:flex;height:16px;border-radius:4px;overflow:hidden;print-color-adjust:exact"><span style="flex:{w};background:#168365"></span><span style="flex:{z};background:#ed8525"></span></div></div>'
        shares=[r[3] for r in vals]
        s+=p(f'Prosječni udio čekanja je {f(sum(shares)/4)} %, a raspon među nitima {f(max(shares)-min(shares))} procentnih poena. '+(['Za V7 Intel bilježi 1,49–1,67 % čekanja.','Kod V8 Intel bilježi 0,55–0,71 % čekanja.',''][j] if both else ''))
    if graph:
        return card('Rad i čekanje po niti · AMD Ryzen 5 2500U',plots)
    return card('Raspodjela rada · Ryzen',s+p('Vrijeme rada uključuje prekide i dodjelu blokova. Čekanje se mjeri na barijeri. KD preskače prazne upite pa broj zadataka može biti manji od broja upita.'))
def tree(both):
    raw=read('tree/tree64')
    assert len(raw)==22
    t=[med([float(r['build_s'])*1000 for r in raw if int(r['n'])==n]) for n in [1,4]]
    it=[44.22,78.69]
    s=bars(['1 nit','4 niti'],t,it if both else None)
    s+=table('Niti|AMD ms|S (×)|E (%)'+('|Intel ms|Δ vremena' if both else ''),[[str(n),m,t[0]/m,100*t[0]/m/n]+([i,delta(m,i)] if both else []) for m,i,n in zip(t,it,[1,4])])
    s+=p(f'Medijan 11 parova uz naizmjeničan redoslijed pokazuje da četiri niti mijenjaju vrijeme za {delta(t[1],t[0])}. U mjerenje ulaze stvaranje i gašenje tima. Za 200 000 tačaka povoljnija je gradnja na '+('jednoj niti.' if t[0]<t[1] else 'četiri niti.')+(' Na Intelu se serijska gradnja završila za 44,22 ms, a paralelna za 78,69 ms.' if both else ''))
    if both:s+=p('Intelova gradnja na četiri niti daje 0,56× i 14,05 % efikasnosti. Ryzen postiže '+f(t[0]/t[1])+'× i '+f(25*t[0]/t[1])+' %. Oba sistema imaju veći medijan na četiri niti, za razliku od paralelne obrade upita.')
    return card('Paralelna gradnja · list od 64 tačke',s)
names=['Sekvencijalna obrada','OpenMP static','OpenMP dynamic','Grupni upis ID-jeva','SIMD i baferi','Mortonov redoslijed','Mreža 256 × 256','KD bez baketa','KD s baketima','Brute force AVX2']
def series(v,block=16):
    raw=read(f'V{v}')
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
    return card('Historijske verzije · 7 × 2 000 upita',s)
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
        ['Arhitektura','Tiger Lake','Zen'],['Jezgre / logički procesori','4 / 8','4 / 8'],['Sistem','Windows','Windows 10 · 19044'],['V7–V9','MSVC · prema skriptama','MSVC 19.44 · OpenMP'],['SIMD','AVX2','AVX2'],['Profiliranje','VTune','Bez profilera']]) if both else ''
    s+=p('Oba sistema imaju četiri fizičke jezgre. Na 12 i 16 niti operativni sistem raspoređuje više radnika nego što ima logičkih procesora. Razlike u kompajleru, OpenMP biblioteci i stanju laptopa ograničavaju zaključke o arhitekturi.' if both else 'Mjerenje na AMD Ryzen 5 2500U · Windows 10, četiri jezgre i osam logičkih procesora. MSVC 19.44.35230, C++20, /O2, /arch:AVX2 i /openmp.')
    s+=p('Ulaz čini 200 000 grupisanih tačaka, sjeme 42 i širina 0,1. V0–V6 koriste sedam grupa po 2 000 upita. V7–V9 generišu po 14 000 upita s uniformnim centrima i rubnim ograničenjem. Različite serije nemaju zajedničku osnovicu. Standardne biblioteke mogu različito preslikati isti generator u realne koordinate.')
    s+=p('Skaliranje koristi sjeme 65 999 za zagrijavanje i 66 000–66 020 za mjerenje, redoslijed konfiguracija prema sjemenu 101. Q1 i Q3 su inkluzivni kvartili. Ubrzanje S = medijan na jednoj niti / medijan na p niti. Efikasnost E = 100 S/p. Propusnost je 14 000 podijeljeno vremenom u sekundama.')
    s+=p('Dugi testovi počinju sjemenom 88 000. KD ponavlja ciklus od 64 grupe. V9 je dostigao 310 s nakon 54 grupe, a preostalih 10 provjereno je zasebno. KD koristi list od 64 tačke, četiri dijela pripreme, tri razreda pogodaka i blok od 64. Kontrola ID-jeva prema BulkIdIndex izvodi se izvan obrade. Historijske verzije provjerene su iscrpnom pretragom.')
    s+=p('Intelove vrijednosti potiču iz aplikacije i izvještaja na reviziji cf555df, za KD iz kontrolne serije 21.12. Podaci i7-1355U i Linux mjerenja isključeni su iz poređenja. Zaokružene Intelove vrijednosti mogu dati mala odstupanja pri ponovnom računanju.')
    return card('Intel i Ryzen · metodologija' if both else 'Ryzen · metodologija',s)
def conclusion(both):
    s=''
    for key,title in [('niti','V8'),('brute','V9')]:
        a=min(map(best,data[key]),key=lambda r:r[1]);i=min(map(best,intel[key]),key=lambda r:r[1])
        s+=p(f'{title} na Ryzenu u osnovnoj seriji ima najniži medijan na {a[0]} niti ({"s vezivanjem" if a in data[key][1] else "bez vezivanja"}, {f(a[1])} ms, {f(a[4])}×, {f(a[5])} %). '+(f'Intelov minimum je {f(i[1])} ms na {i[0]} niti. Pri osam nevezanih niti Intel postiže {f(intel[key][0][3][4])}×, a Ryzen {f(data[key][0][3][4])}×. Intel obrađuje grupu za {f(100*(1-intel[key][0][3][1]/data[key][0][3][1]))} % manje vremena.' if both else ''))
    s+=p('Za V8 je osnovna prva od tri završne serije. Za dvije vezane niti efikasnost po serijama iznosi '+', '.join(f(r[1][1][5])+' %' for r in runs[:3])+'. Rezultati su izračunati bez ograničavanja efikasnosti.')
    s+=p('V4 ima najkraću obradu upita među V0–V6 (119,42 ms). Kada se uračuna izgradnja indeksa i priprema, V6 završava za 187,08 ms prema 229,43 ms za V4. Izbor zavisi od broja ponovnih upotreba indeksa.')
    s+=p('Najbrži broj nevezanih niti za V8 u tri serije redom je '+', '.join(str(best(r[0])[0]) for r in runs[:3])+'. Na osam nevezanih niti odnos medijana V9/V8 iznosi '+f(data['brute'][0][3][1]/data['niti'][0][3][1])+'×. Oba testa koriste iste grupe, ali su izvršena u zasebnim procesima.')
    s+=p('U dugom testu V8 se na Ryzenu završava 17,52 % ranije od V7. Prva grupa bez baketa trajala je 3,063 s, a s baketima 0,071 s. Izostavljanjem prve grupe iz obje serije ušteda bi iznosila približno 15,58 %. Glavni rezultat uključuje sve grupe.'+(' Na Intelu je ušteda 11,96 %. Jedan dugi prolaz po algoritmu nije dovoljan za pripisivanje razlike arhitekturi.' if both else ''))
    if both:s+=p('Na četiri vezane niti V8 postiže 70,63 % na Ryzenu prema 84,01 % na Intelu u kratkom testu. U dugom testu Ryzen postiže 77,33 % prema 88,42 % na Intelu. Dugi test uključuje gradnju i koristi serijsku osnovicu bez baketa, dok kratki poredi medijane s baketima u oba slučaja.')
    s+=p('Za ponovljene upite na ovom skupu preporuka je serijska gradnja i paralelna obrada s baketima. Ubrzanje u odnosu na vlastitu osnovicu treba čitati uz apsolutnu propusnost. Zaključak se odnosi na testirane sisteme i raspodjelu, a za generalizaciju treba ponoviti serije uz isti alatni lanac i kontrolisano memorijsko opterećenje.')
    return card('Zaključak · izbor algoritma i broja niti',s)

def methodology():
    return card('Ryzen · granice profiliranja',p('MSVC mjerenja V0–V9 izvršena su bez profilera. AMD uProf na ovom sistemu pod Hyper-V nije prijavio dostupne hardverske brojače za jezgre, L3 i memorijski podsistem. Za ovu seriju nema pouzdanih vrijednosti CPI, IPC, promašaja predmemorije, pogrešnih predviđanja grananja ni udjela zastoja. Podaci o radu i čekanju mjere faze programa. Iz njih se ne može izvesti iskorištenost izvršnih jedinica.')+p('AVX2 je uključen pri prevođenju. V9 i na jednoj i na četiri niti koristi AVX2, pa njihovo poređenje mjeri paralelizaciju. Za mjerenje samostalnog uticaja vektorizacije potreban je kontrolni prolaz bez AVX2.'))
links='<article><h2>Izvještaji</h2><p><a href="P07-zavrsni-izvjestaj.pdf">Zajednički PDF</a> · <a href="P07-zavrsni-izvjestaj.html#ryzen">HTML · Ryzen</a> · <a href="P07-Intel.pdf">Izvorni Intel PDF</a> · <a href="P07-Intel.html">Izvorni Intel HTML</a></p><p><a href="#grafikoni">Skaliranje i grafikoni</a> · <a href="#vtune">Verzije V0–V6</a> · <a href="#mikro">Dostupnost brojača</a></p></article>'
def balance():
    it=[[(101.37,1.53),(101.10,1.63),(101.10,1.63),(101.02,1.71)],[(89.36,.50),(89.13,.60),(89.16,.55),(89.11,.64)],[(104.57,.32),(101.66,3.24),(100.14,4.75),(100.23,4.67)]]
    s=p('Svaka vrijednost predstavlja milisekunde po grupi i niti. Mjerenje obuhvata aktivnu petlju i čekanje na barijeri. Broj niti je četiri. Oznake radnika nisu identifikatori istih fizičkih jezgri na različitim računarima.')
    for j,mode in enumerate(['direct','buckets','brute']):
        r=[x for x in read('long/long_threads') if x['mode']==mode] if j<2 else bf[1:]
        rows=[]
        for k,(u,z) in enumerate(it[j]):
            am,aw=[float(r[k][key])*1000/groups[j+1] for key in (['work_s','wait_s'] if j<2 else ['work','wait'])]
            im,iw=[1000*x/(17411 if j<2 else 192) for x in (u,z)]
            rows.append([str(k),im,am,delta(am,im),f(iw,3),f(aw,3),delta(aw,iw)])
        s+='<h3>V'+str(j+7)+'</h3>'+table('Nit|Intel rad|AMD rad|Δ rada|Intel čeka|AMD čeka|Δ čekanja',rows)
        s+=p('Prosječno vrijeme rada po niti je '+f(sum(x[1] for x in rows)/4)+' ms na Intelu i '+f(sum(x[2] for x in rows)/4)+' ms na Ryzenu. Velike relativne promjene kratkih čekanja treba posmatrati uz apsolutne vrijednosti.')
    return card('Rad i čekanje · ms po grupi',s)
def repeat():
    s=p('A je prva završna serija i osnovica za poređenje. B i C su nezavisna ponavljanja istog programa. Svaki red prikazuje medijane po 21 mjerenja nakon zagrijavanja.')
    s+=table('Dvije vezane niti|1 nit ms|2 niti ms|S (×)|E (%)',[[name,r[1][0][1],r[1][1][1],r[1][1][4],r[1][1][5]] for name,r in zip(titles,runs)])
    s+=p('Efikasnost se računa iz punih medijana prije zaokruživanja. Raspon od 92,80 do 93,41 % obuhvata sve tri završne serije.')
    for pin in [0,1]:
        s+='<h3>'+('S vezivanjem' if pin else 'Bez vezivanja')+' · medijani u ms</h3>'+table('Niti|'+'|'.join(titles),[[str(n)]+[r[pin][j][1] for r in runs] for j,n in enumerate(ns)])
        s+=p('Najbrži broj niti po serijama A, B i C redom je '+', '.join(str(best(r[pin])[0]) for r in runs)+'.')
    return card('V8 · ponovljivost skaliranja',s)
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
    assert '88054-88063' in (out/'verify.txt').read_text()
    for both,pages in enumerate(data['pages']):
        overview=card('Ryzen · dugi testovi',table('Pretraga|Upita|1 nit|4 niti|Ubrzanje|Efikasnost',[[name,f(groups[j]*14000,0),f(times[i])+' s',f(times[j])+' s',f(times[i]/times[j])+'×',f(25*times[i]/times[j])+' %'] for name,i,j in [('KD-stablo s baketima',0,2),('Brute force',3,4)]])+p('Ubrzanja se računaju prema vlastitim osnovicama. Za isti obim posla pogledajte <a href="#poredjenje">poređenje algoritama</a>.'))
        pages['izvjestaj']=overview+links+conclusion(both)+intro(both)+history()
        pages['poredjenje']=compare(both)+conclusion(both)
        pages['baketi']=buckets(both)
        pages['control']=repeat()
        for run in range(1,len(runs)):
            for pin in (0,1):pages[f'niti{pin}_{run}']=scaling('niti',pin,both,run)
        pages['workers']=workers(both,True)
        pages['rad']=pages['workers']+workers(both)+(balance() if both else '')
        pages['stablo']=tree(both)
        pages['mikro']=methodology()
        pages['vtune']=history()+repeat()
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
