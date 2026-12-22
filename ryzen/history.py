from run import *
import ctypes as c
base=next(Path('.').glob('3.Pro*/Par*/04_Verzije'))
def cmd(v,block=16):
    if v>=7:return [str(b/f'V{v}.exe')]
    mode=['seq','omp-static','omp-dynamic'][min(v,2)]
    variant=['buffer']*3+['bulk-ids','bulk-simd','bulk-local','grid-ids']
    return [str(b/f'V{v if v>2 else 0}.exe'),*f'--n 200000 --m 2000 --groups 7 --dist clustered --w 0.1 --seed 42 --variant {variant[v]} --mode {mode} --threads {4 if v else 1} --chunk {block} --format csv'.split(),*(['--grid-size','256'] if v==6 else [])]
def compile_v(v):
    if v<7:
        src=next(base.glob(f'V{v}*/src'))
        build(f'V{v}',src/'psi_seq_next.cpp',['-DPARLAY_SEQUENTIAL','-DP07_PARALLEL_BATCH','-I'+str(src)])
    else:
        # Independent process profiles, excluding verification, over the same queries.
        brute=v==9
        s=Path('paralelizacija/'+('brute_benchmark' if brute else 'long')+'.cpp').read_text()
        s=s.split('    Input input' if brute else '    BulkIdIndex')[0]
        if brute:
            s+='vector<ScanTime> stats(4); for(int i=0;i<7;i++){q=queries(66000+i); scan.process(q,output,4,stats,span<const uintptr_t>(cores));}'
        else:
            s+='BucketOutput out; for(int i=0;i<7;i++){auto q=queries(66000+i); out.process(idx,grid,q,4,{8,64,4},cores.data(),cores.size(),'+('true' if v==8 else 'false')+');}'
        src=b/f'V{v}.cpp'
        src.write_text(s+'return 0;}')
        build(f'V{v}',src,['-Iparalelizacija'])
def profile(v):
    args=cmd(v)+(['--no-check','--profile-repeats','100'] if v<7 else [])
    t=time.perf_counter()
    with sp.Popen(args,stdout=sp.PIPE) as p:
        data=p.communicate()[0]
        wall=time.perf_counter()-t
        assert p.returncode==0
        ts=[c.c_ulonglong() for _ in range(4)]
        if not c.windll.kernel32.GetProcessTimes(c.c_void_p(int(p._handle)),*[c.byref(x) for x in ts]):raise c.WinError()
        cpu=(ts[2].value+ts[3].value)/1e7
    (out/f'V{v}_process.json').write_text(json.dumps(dict(wall=wall,cpu=cpu,util=100*cpu/wall/8)))
    if data:(out/f'V{v}_100.csv').write_bytes(data)
def measure(v):
    for block in ([16,1,4,8,32,64,128] if v==2 else [16]):
        rows=[]
        for i in range(-1,5):
            data=sp.check_output(cmd(v,block)+([] if i==-1 and block==16 else ['--no-check']),text=True)
            row=list(csv.DictReader(io.StringIO(data)))[-1]
            if i==-1 and block==16:assert row['verified']=='ok'
            rows.append(dict(rep=i,**row))
        with (out/f'V{v}_{block}.csv').open('w',newline='') as f:
            w=csv.DictWriter(f,rows[0]);w.writeheader();w.writerows(rows)
if __name__=='__main__':
    if not (out/'tree64_profile.csv').exists():sp.run([sys.executable,'ryzen/run.py','long','pin16','tree64','brute_benchmark'],check=True)
    for v in range(10):
        print(time.ctime(),v,flush=True)
        try:
            if v not in (1,2):compile_v(v)
            if v<7:measure(v)
            profile(v)
        except Exception:
            import traceback
            traceback.print_exc()

    for side in (128,512):
        args=cmd(6)
        args[args.index('--grid-size')+1]=str(side)
        (out/f'grid{side}.csv').write_bytes(sp.check_output(args))
        if side==512:(out/'grid512_100.csv').write_bytes(sp.check_output(args+['--no-check','--profile-repeats','100']))
    sp.run([sys.executable,next(base.parent.glob('02*/mjeri.py')),b/'V6.exe',out/'grid_series.csv'],check=True)

    # Verify seeds that the time-limited V9 run did not reach.
    count=int(next(csv.DictReader((out/'brute_long.csv').open()))['groups'])
    if count<64:
        source=Path('paralelizacija/brute_benchmark.cpp').read_text().replace('88000 + g % 64',f'{88000+count} + g').replace('total < target',f'g < {64-count}')
        src=b/'verify.cpp'
        src.write_text(source)
        build('verify',src,['-Iparalelizacija'])
        folder=b/'verify-extra'
        folder.mkdir(exist_ok=True)
        sp.run([b/'verify.exe','310'],cwd=folder,check=True)
        (out/'verify_extra.txt').write_text(f'BulkIdIndex OK: {88000+count}..88063, n=1,4')
