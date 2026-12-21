import csv,statistics as st
from pathlib import Path
root=Path(__file__).resolve().parent
data=list(csv.DictReader((root/'rolling.csv').open()))
assert len(data)==360
with (root/'PSI-serije.csv').open('w',newline='',encoding='utf-8-sig') as out:
 w=csv.writer(out,delimiter=';')
 w.writerow(['Ulaz','Metoda','Niti','Medijan ms','Q1','Q3','Ubrzanje','Efikasnost %','Upita/s','Petlja ms','Priprema ms'])
 for typ in (0,1):
  for mode in (0,1,2):
   for n in (1,2,4,8,16):
    rs=[r for r in data if int(r['rep'])>=0 and (int(r['input']),int(r['mode']),int(r['n']))==(typ,mode,n)]
    assert len(rs)==11
    a=[float(r['total']) for r in rs]
    l,t,h=st.quantiles(a,method='inclusive')
    q=st.median(float(r['query']) for r in rs)
    p=st.median(float(r['prep'])+(float(r['grid']) if mode==1 else 0) for r in rs)
    if n==1:base=t
    row=[['42','novi'][typ],['stara','nova','ponovna memorija'][mode],n,*[f'{v:.2f}'.replace('.',',') for v in (t,l,h,base/t,100*base/t/n)],round(14000000/t),f'{q:.2f}'.replace('.',','),f'{p:.2f}'.replace('.',',')]
    print(typ,mode,n,round(t,2),round(base/t,2),round(q,2))
    w.writerow(row)
