from pathlib import Path
import os,subprocess as sp,time,sys,csv,io,json
root=Path(__file__).resolve().parents[1]
os.chdir(root)
out=root/'ryzen/raw'
b=root/'build/ryzen'
b.mkdir(exist_ok=True,parents=True)
out.mkdir(exist_ok=True)
os.environ['PATH']=str(next(Path('build').glob('llvm*/bin')).resolve())+';'+os.environ['PATH']
inc='reference/psi/include'
def build(name,src,flags=[]):
    sp.run(['clang++','-std=c++20','-O3','-mavx2','-fopenmp','-DNDEBUG','-DNOMINMAX','-include','exception','-Wno-deprecated-builtins','-gline-tables-only',*flags,'-Isrc','-I'+inc,'-I'+inc+'/parlaylib/include','-I'+inc+'/libmorton/include',src,'-o',b/(name+'.exe')],check=True)
def run(name,*args):
    print(time.ctime(),name,args,flush=True)
    with open(out/(name+'_progress.txt'),'w') as f:
        sp.run([b/(name+'.exe'),*args],cwd=out,stdout=f,check=True)
if __name__=='__main__':
    failed=[]
    for name,args in [('long',['330']),('pin16',[]),('tree64',[]),('tree64profile',[]),('brute_benchmark',['310'])]:
        if name in sys.argv: continue
        try:
            flags=[]
            src='paralelizacija/'+name+'.cpp'
            if name=='tree64profile':
                (b/'compat').mkdir(exist_ok=True)
                code=Path('paralelizacija/instrument.py').read_text().replace('../reference','reference').replace('compat/','build/ryzen/compat/')
                exec(code)
                src='paralelizacija/tree64.cpp'
                flags=['-DPROFILE_TREE','-Ibuild/ryzen','-iquote',inc+'/parlaylib/include/parlay']
            build(name,src,flags)
            run(name,*args)
            if args==['310']:
                (out/'brute_benchmark_progress.txt').replace(out/'brute_progress.txt')
                run(name)
        except Exception as e:
            failed.append(name)
            print(e,flush=True)
    if failed:raise RuntimeError(failed)
