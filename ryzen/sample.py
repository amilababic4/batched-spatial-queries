from history import *
from collections import Counter
sp.run(['clang++','-O2','ryzen/sample.cpp','-lpsapi','-o',b/'sample.exe'],check=True)
for v in range(10):
    print(v,flush=True)
    args=cmd(v)+(['--no-check','--profile-repeats','100'] if v<7 else [])
    samples=Counter()
    for _ in range(6 if v in (7,8) else 1):
        r=sp.run([b/'sample.exe',*args],stdout=sp.DEVNULL,stderr=sp.PIPE,check=True)
        samples.update(row[2:] for row in r.stderr.decode().splitlines() if row.startswith('S '))
    addresses=[x for x in samples if x!='0']
    assert addresses
    result=sp.check_output(['llvm-addr2line','-f','-C','-e',args[0]],input='\n'.join(addresses)+'\n',text=True,errors='replace').splitlines()
    assert len(result)==len(addresses)*2
    with (out/f'samples{v}.csv').open('w',newline='',encoding='utf8') as f:
        w=csv.writer(f);w.writerow(['address','count','function','source'])
        for j,a in enumerate(addresses):
            w.writerow([a,samples[a],result[2*j].replace(root.as_posix()+'/',''),Path(result[2*j+1]).name])
        w.writerow(['external',samples['0'],'DLL',''])
    print(sum(samples.values()),len(addresses),flush=True)
