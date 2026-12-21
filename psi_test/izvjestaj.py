from pathlib import Path

from statistics import median

import base64,csv

root=Path(__file__).resolve().parent

def read(file):

    with (root/file).open() as f:return list(csv.DictReader(f))

def fmt(x,d=2):

    return f'{float(x):,.{d}f}'.translate(str.maketrans(',.','.,'))

def image(file,alt):

    data=base64.b64encode((root/file).read_bytes()).decode()

    return f'<img src="data:image/png;base64,{data}" alt="{alt}">'

def table(headers,rows):

    return '<table><thead><tr>'+''.join(f'<th>{c}</th>' for c in headers)+'</tr></thead><tbody>'+''.join('<tr>'+''.join(f'<td>{c}</td>' for c in row)+'</tr>' for row in rows)+'</tbody></table>'

s,d,b=read('times.csv')
pool=read('pool.csv')
assert len(pool)==44
pooltimes=[median(float(a['build_s']) for a in pool if int(a['threads'])==n) for n in (1,2,4,8)]
buildnote='Za ovaj skup preporučujem serijsku izgradnju i paralelne upite.' if median(float(r['serial_s']) for r in read('builds.csv'))<median(float(r['parallel_s']) for r in read('builds.csv')) else 'U ovom testu četiri niti skraćuju izgradnju.'

builds=read('builds.csv')

workers=read('workers.csv')

paired=read('paired.csv')

prof=read('tree_profile.csv')

side=int((root/'side.txt').read_text())

assert len(workers)==9 and len(builds)==11 and len(prof)==44 and len(paired)==150

assert len({r['checksum'] for r in (s,d,b)})==1

assert len({r['groups'] for r in (s,d,b)})==1

groups=int(s['groups'])

count=groups*32768

assert all(int(r['queries'])==count//4 for r in workers[1:])

assert sum(int(r['hits']) for r in workers[1:5])==sum(int(r['hits']) for r in workers[5:])==int(workers[0]['hits'])

def total(row):return float(row['total_s'])

def wait(rows):

    w=sum(float(r['wait']) for r in rows)

    t=w+sum(float(r['work']) for r in rows)

    return w*100/t

delta=total(d)-total(b)

prep=float(b['prep_s'])

saved=float(d['query_s'])-float(b['query_s'])

net=saved-prep

res='DA' if delta>0 else 'NE'

change='kraće' if delta>0 else 'duže'

action='uštedu' if saved>0 else 'dodatni trošak'

bs,bp=[median(float(r[k+'_s']) for r in builds) for k in ['serial','parallel']]

def med(variant,n,k):

    a=[total(r) for r in paired if r['variant']==variant and int(r['threads'])==n and int(r['side'])==k]

    assert len(a)==15

    return median(a)

base=med('bulk-ids',1,0)

opt=med('psi-fast',1,0)

base4=med('bulk-ids',4,0)

opt4=med('psi-fast',4,0)

sizes=[(1,0),(1,side),(2,0),(2,side),(4,0),(4,side),(8,0),(8,side)]

tr=[]

for n,k in sizes:

    v=med('psi-fast',n,k)

    one=med('psi-fast',1,k)

    tr.append([n,'bez' if not k else f'{k} × {k}',fmt(v*1000),fmt(one/v)+'×',fmt(100*one/v/n)+'%'])

fastest=min(sizes,key=lambda p:med('psi-fast',*p))

fasttext=f'{fastest[0]} niti '+('s bucketima' if fastest[1] else 'bez bucketa')

times=table(['Režim','PSI (s)','Indeks (s)','Priprema (s)','Upiti (s)','Ukupno (s)'],[

    [label]+[fmt(r[k+'_s'],4) for k in ('build','pack','prep','query','total')]

    for label,r in zip(['Serijski','4 niti bez bucketa','4 niti s bucketima'],[s,d,b])])

w0=wait(workers[1:5]);w1=wait(workers[5:])

html=f'''<!doctype html><html lang="bs"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">

<title>PSI KD-stablo • rad, čekanje i bucketi</title>

<style>

*{{box-sizing:border-box}}body{{max-width:1100px;margin:auto;padding:4vw 3vw;font:18px/1.5 "Segoe UI",sans-serif;color:#142D40}}

h1,h2{{line-height:1.15}}h1{{font-size:clamp(30px,4vw,48px)}}h2{{font-size:30px}}b,strong,small{{color:#06776D}}

section{{margin-bottom:55px}}img{{width:100%;height:auto;display:block;margin:14px auto}}

table{{width:100%;border-collapse:collapse;font-variant-numeric:tabular-nums;font-size:clamp(11px,1.6vw,17px)}}

td,th{{border-bottom:1px solid #bdcbd5;padding:10px 4px;text-align:right}}th:first-child,td:first-child{{text-align:left}}

aside{{border-left:5px solid #06776D;background:#eef8f6;padding:14px 20px}}

@media print{{@page{{size:A4;margin:13mm}}body{{font-size:10.5pt;padding:0}}section{{break-before:page;margin:0}}section:first-child{{break-before:auto}}h1{{font-size:24pt}}h2{{font-size:18pt}}table{{font-size:9pt}}img{{max-height:145mm;object-fit:contain}}}}

</style>

<section><small>P07 &nbsp; / &nbsp; PARALELNI RAČUNARSKI SISTEMI</small>

<h1>Isplati li se grupisati upite u buckete?</h1>

<aside><strong>{res} za izmjereni ulaz.</strong> Na četiri niti, uz uračunatu pripremu, izvršenje s bucketima traje {fmt(abs(delta))} s {change} ({fmt(100*abs(delta)/total(d))}%).</aside>

<p>Serijsko izvršenje trajalo je {int(total(s)//60)} min {fmt(total(s)%60)} s. Test obuhvata {fmt(count,0)} upita u {fmt(groups,0)} grupa po 32.768 nad 524.288 ravnomjerno raspoređenih tačaka. Stranica pravougaonika je 0,02 uz odsijecanje na rubovima jediničnog kvadrata.</p>

{times}

{image('poredjenje.png','Vremena tri konfiguracije')}

<p>Obje paralelne varijante koriste isto izgrađeno stablo. Svakoj je za poređenje pripisana puna cijena jedne izgradnje i pakovanja. Ubrzanje prema istom optimizovanom serijskom algoritmu iznosi <b>{fmt(total(s)/total(d))}× bez bucketa i {fmt(total(s)/total(b))}× s bucketima</b>. Bez bucketa efikasnost iznosi {fmt(25*total(s)/total(d))}%. Drugi omjer uključuje i prostorno grupisanje. Čisti utjecaj broja niti za obje varijante prikazan je u zasebnoj kontroli.</p></section>

<section><h2>Rad i čekanje četiri OpenMP niti</h2>

<p>Svaka nit dobila je {fmt(count//4,0)} upita, po 8.192 u svakoj grupi. Nakon zajedničke početne barijere mjeri se vrijeme petlje, a zatim vrijeme do izlaska sa završne barijere.</p>

{image('niti.png','Rad i čekanje za svaki režim')}

<p>U zbirnom vremenu svih niti čekanje je činilo <b>{fmt(w0)}% bez bucketa</b> i <b>{fmt(w1)}% s bucketima</b>. Ove vrijednosti pokazuju koliko su ravnomjerno niti završavale posao. Zbir vremena niti nije proteklo vrijeme programa jer se intervali preklapaju.</p>

<p>U rad ulaze pretraga, pristupi memoriji, upis ID-jeva i eventualni prekidi raspoređivača. Čekanje uključuje sinhronizaciju. Ovi udjeli ne predstavljaju hardversko mjerenje zauzetosti procesora. Pokretanje tima, početna barijera i izlazak iz paralelne regije ulaze u ukupno vrijeme upita.</p></section>

<section><h2>Trošak grupisanja upita</h2>

<p>Za svaku grupu se prema centrima pravougaonika odrede ćelije, prebroje upiti i izračunaju prefiksne sume. Drugi prolaz upisuje indekse upita u niz. Niti čitaju taj niz, a rezultat upisuju na izvornu poziciju upita.</p>

{image('mreze.png','Poređenje pet mreža sa kontrolom')}

<p>Na sedam zasebnih grupa, uz promjenjiv redoslijed konfiguracija, odabrana je mreža <b>{side} × {side}</b>. Vrijeme izbora mreže je izdvojeno iz dugog testa. U dugom testu priprema se ponavlja za svaku grupu i traje ukupno {fmt(prep,3)} s. Sama pretraga donosi {action} od {fmt(abs(saved),3)} s.</p>

<p>Priprema se isplati kada je njeno vrijeme manje od uštede pri pretrazi. Izmjereni iznos razlike je {fmt(net,3)} s po cijelom testu. Mala razlika u odnosu na ukupnu uštedu potiče od mjerenja prazne pripreme u kontroli. Rezultat je vezan za testiranu raspodjelu i veličinu ulaza.</p></section>

<section><h2>Paralelizacija izgradnje PSI stabla</h2>

<p>PSI poziva svoj algoritam izgradnje unutar Parlay raspoređivača sa jednom ili četiri niti. U 11 dodatnih naizmjeničnih poređenja medijan je bio <b>{fmt(bs*1000)} ms serijski</b> i <b>{fmt(bp*1000)} ms paralelno</b>, uz omjer {fmt(bs/bp)}×. Ta vremena uključuju stvaranje i gašenje raspoređivača. <b>{buildnote}</b></p>

{image('stablo.png','Udio rada pri gradnji PSI stabla')}

<p>Poseban profil mjeri 11 drugih izgradnji. Prati se aktivni zadatak svake Parlay niti tokom poziva build. Pri čekanju na drugi zadatak mjerenje rada se zaustavlja i nastavlja ako nit preuzme posao. Ostatak intervala je vrijeme bez zadatka, uključujući traženje posla i sinhronizaciju.</p>

<p>U dodatnoj provjeri s isključenim uspavljivanjem Parlay niti, za 1, 2, 4 i 8 niti dobiveni su medijani od {", ".join(fmt(x*1000) for x in pooltimes)} ms, redom. Instrumentacija nije bila uključena u dugi test. Pakovanje gotovog stabla za pretragu mjeri se odvojeno od same izgradnje.</p></section>

<section><h2>Šta donosi optimizacija pretrage?</h2>

<p>Nakon izgradnje PSI stablo se pakuje u niz čvorova. Svaki čvor čuva indeks iza podstabla. Iterativna pretraga preskače disjunktna podstabla, kopira potpune raspone ID-jeva i provjerava rubne listove pomoću AVX2. Četiri tačke se obrađuju odjednom. Maska bira ID-jeve za lokalni bafer bez posebnog grananja za svaku tačku.</p>

<p>U 15 zasebnih ponavljanja nad po 32.768 upita medijan postojeće varijante bulk-ids je {fmt(base*1000)} ms serijski i {fmt(base4*1000)} ms na četiri niti. Nova varijanta bez bucketa traje {fmt(opt*1000)} ms i {fmt(opt4*1000)} ms, odnosno omjeri starog i novog vremena su {fmt(base/opt)}× i {fmt(base4/opt4)}×.</p>

{table(['Niti','Bucketi','Medijan (ms)','Ubrzanje','Efikasnost'],tr)}

<p>Najkraći medijan u ovoj kontroli ima konfiguracija <b>{fasttext}</b>. Ubrzanje se računa prema jednoj niti sa istim rasporedom upita, a efikasnost dijeljenjem ubrzanja brojem niti. Uključena je priprema bucketa. Ova kratka mjerenja nad već izgrađenim indeksom ne zamjenjuju dugi test.</p>

</section><section><h2>Skaliranje pretrage</h2>
{image('skaliranje.png','Vrijeme pretrage sa 1, 2, 4 i 8 niti')}
<h2>Uslovi i provjere</h2>

<p>PSI 098365b, MSVC C++20, /O2, AVX2, OpenMP. Sjeme tačaka 42, upita 1000 + redni broj grupe. Serijski test ide prvi. U svakoj sljedećoj grupi mijenja se redoslijed paralelnih varijanti. Promjene opterećenja računara mogu utjecati na poređenje sa serijskim vremenom.</p>

<p>Generisanje, pretvaranje ulaza u PSI tačke, provjere i ispis su izvan mjerenja. Izlazni vektori koriste se ponovo. Prva grupa poređena je s bulk-ids, 64 upita i šest rubnih slučajeva s direktnim pregledom. U dugom testu poređeni su svi ID-jevi između paralelnih režima i kontrolni otisci svake grupe sa serijskom verzijom.</p></section></html>'''

(root/'PSI-izvjestaj.html').write_text(html,encoding='utf8')

print(delta,fasttext,bs/bp,w0,w1,base/opt,base4/opt4,tr)
