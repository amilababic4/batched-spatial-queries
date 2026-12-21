import csv,statistics as st
from pathlib import Path
root=Path(__file__).resolve().parent
rows=list(csv.DictReader((root/'final.csv').open()))
assert len(rows)==360
with (root/'PSI-final.csv').open('w',newline='',encoding='utf-8-sig') as f:
 w=csv.writer(f,delimiter=';')
 w.writerow(['Ulaz','Varijanta','Niti','Medijan ms','Q1','Q3','Ubrzanje','Efikasnost %','Upita/s','Promjena trajanja %'])
 for typ in (1,0):
  old={}
  for m in range(3):
   for n in [1,2,4,8,16]:
    v=[float(r['ms']) for r in rows if int(r['rep'])>=0 and (int(r['input']),int(r['mode']),int(r['n']))==(typ,m,n)]
    assert len(v)==11
    l,t,h=st.quantiles(v,method='inclusive')
    if m==0:old[n]=t
    if n==1:base=t
    row=[['42','novi'][typ],['rolling','parallel','fresh'][m],n,*[f'{a:.2f}'.replace('.',',') for a in (t,l,h,base/t,100*base/t/n)],round(14000000/t),f'{100*(t/old[n]-1):.2f}'.replace('.',',') if m==1 else '']
    w.writerow(row)
    print(typ,m,n,round(t,2),round(base/t,2),round(100*base/t/n,1))
