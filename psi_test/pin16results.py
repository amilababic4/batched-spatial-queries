import statistics as st,csv
from pathlib import Path
data=list(csv.DictReader(Path('affinity16.csv').open()))
for p in (0,1):
 for n in (1,2,4,8,12,16):
  vals=[float(x['ms']) for x in data if int(x['rep'])>=0 and int(x['pin'])==p and int(x['n'])==n]
  if not vals:continue
  assert len(vals)==21
  t=st.median(vals)
  if n==1:base=t
  print(p,n,round(t,3),round(base/t,3),round(100*base/t/n,2))
with open('PSI-16.csv','w',encoding='utf-8-sig',newline='') as f:
 w=csv.writer(f,delimiter=';')
 w.writerow(['Vezivanje','Niti','Medijan (ms)','Q1','Q3','Ubrzanje','Efikasnost (%)','Upita/s'])
 for p in (0,1):
  for n in (1,2,4,8,12,16):
   vals=[float(x['ms']) for x in data if int(x['rep'])>=0 and int(x['pin'])==p and int(x['n'])==n]
   if not vals:continue
   l,t,h=st.quantiles(vals,method='inclusive')
   if n==1:base=t
   w.writerow([('da' if p else 'ne'),n,*[f'{v:.2f}'.replace('.',',') for v in [t,l,h,base/t,100*base/t/n]],round(14000000/t)])
