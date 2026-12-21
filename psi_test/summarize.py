import csv,statistics as st
from pathlib import Path
root=Path(__file__).resolve().parent
with (root/'rezultati.csv').open('w',encoding='utf-8-sig',newline='') as out:
 w=csv.writer(out,delimiter=';')
 w.writerow(['Test','Faza','Niti','Medijan ms','Q1','Q3','Ubrzanje','Efikasnost %','Upita/s'])
 for file in ['density','locality','stream']:
  data=list(csv.DictReader((root/(file+'.csv')).open()))
  for m in sorted({r['mode'] for r in data}):
   for k in ['cold','total','warm']:
    for n in [1,2,4,8,16]:
     a=[float(r[k]) for r in data if r['mode']==m and r['n']==str(n) and int(r['rep'])>=0]
     assert len(a)==(11 if file=='stream' else 7)
     l,t,h=st.quantiles(a,method='inclusive')
     if n==1:base=t
     row=[file+'-'+m,k,n,*[f'{v:.2f}'.replace('.',',') for v in (t,l,h,base/t,100*base/t/n)],round(14000000/t)]
     w.writerow(row)
     if file=='stream':print(*row)
