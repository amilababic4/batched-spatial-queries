from run import *
import zipfile
snapshot=b/'guided'
archive=b/'guided.zip'
sp.run(['git','archive','--format=zip','-o',archive,'4233b63','src'],check=True)
with zipfile.ZipFile(archive) as z:z.extractall(snapshot)
src=snapshot/'src'
assert 'buckets' not in (src/'psi_seq_next.cpp').read_text(encoding='utf8')
build('guided',src/'psi_seq_next.cpp',['-DPARLAY_SEQUENTIAL','-DP07_PARALLEL_BATCH','-I'+str(src)])
for name,args in [('p07_compare',[out/'policies.csv']),('p07_scaling',['--out',out/'guided','--cores','4','--logical','8'])]:
    sp.run([sys.executable,'-X','utf8','-u','tools/'+name+'.py',*args,'--exe',b/'guided.exe'],check=True)
folder=out/'repeat'
folder.mkdir(exist_ok=True)
sp.run([b/'pin16.exe'],cwd=folder,check=True)
