"""CPU procesa i radnika po grupi, Windows, P07_CPU_LOAD."""
import csv
import ctypes
import hashlib
import os
from pathlib import Path
import random
import subprocess
import sys

exe = Path("build/psi_cpu_load.exe")
sha = hashlib.sha256(exe.read_bytes()).hexdigest()
kernel = ctypes.windll.kernel32
mask, system = ctypes.c_size_t(), ctypes.c_size_t()
if not kernel.GetProcessAffinityMask(ctypes.c_void_p(-1),ctypes.byref(mask),ctypes.byref(system)):
    raise OSError("GetProcessAffinityMask")
logical = mask.value.bit_count()
configs = [("seq",1)] + [(m,p) for m in ["omp-static","omp-dynamic","omp-guided"] for p in (1,2,4,8,16)]
rng = random.Random(42)
fields="tag group team worker repeats wall_ms process_ms thread_ms queries hits".split()
with Path(sys.argv[1]).open("x",newline="") as out:
    writer = None
    for rep in range(1,4):
        rng.shuffle(configs)
        for mode,p in configs:
            chunk = 1 if mode=="omp-guided" else 16
            env=dict(os.environ,OMP_NUM_THREADS=str(p),OMP_DYNAMIC="FALSE",
                     OMP_MAX_ACTIVE_LEVELS="1",PARLAY_NUM_THREADS="1")
            for k in ("KMP_BLOCKTIME","GOMP_SPINCOUNT","OMP_WAIT_POLICY"):
                env.pop(k,None)
            cmd=[exe,"--variant","bulk-local","--mode",mode,"--threads",str(p),"--chunk",str(chunk),
                 "--n","200000","--m","2000","--groups","7","--seed","42","--w","0.1",
                 "--dist","clustered","--format","csv"]
            if rep!=3 or mode!="omp-dynamic" or p!=4:
                cmd.append("--no-check")
            proc=subprocess.run(cmd,capture_output=True,text=True,env=env)
            if proc.returncode:
                raise RuntimeError(proc.stderr[-500:])
            info,=csv.DictReader(proc.stdout.splitlines())
            assert info["checksum"]=="18989020732333480" and info["hits"]=="27367400"
            assert int(info["actual_threads"])==p
            if "--no-check" not in cmd:
                assert info["verified"]=="ok"
            samples=list(csv.DictReader([s for s in proc.stderr.splitlines() if s.startswith("load,")],fieldnames=fields))
            assert len(samples)==7*p
            for s in samples:
                del s["tag"]
                row=dict(rep=rep,mode=mode,requested=p,chunk=info["chunk"],logical=logical,
                         **s,verified=info["verified"],sha256=sha)
                if writer is None:
                    writer=csv.DictWriter(out,fieldnames=row)
                    writer.writeheader()
                writer.writerow(row)
            out.flush()
            print(rep,mode,p,flush=True)
