"""P07, uzastopna Windows mjerenja. Pokrenuti iz korijena projekta."""
import argparse
import csv
import hashlib
import json
import os
from pathlib import Path
import random
import statistics as st
import subprocess as sp
import time


def topology():
    cmd = "Get-CimInstance Win32_Processor | Select-Object NumberOfCores,NumberOfLogicalProcessors | ConvertTo-Json"
    cpu = json.loads(sp.check_output(["powershell", "-NoProfile", "-Command", cmd]))
    return cpu["NumberOfCores"], cpu["NumberOfLogicalProcessors"]


def append(path, row):
    with path.open("a", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=row)
        if not f.tell():
            writer.writeheader()
        writer.writerow(row)


def run(a):
    c, l = (a.cores, a.logical) if a.cores and a.logical else topology()
    threads = sorted({1, 2, 4, 8, c, l, 2*l})
    chunks = [1, 4, 8, 16, 32, 64, 128]
    dynamic, guided = "omp-dynamic", "omp-guided"
    out = a.out
    raw = out / "raw.csv"
    env = dict(os.environ, OMP_DYNAMIC="FALSE", OMP_MAX_ACTIVE_LEVELS="1", PARLAY_NUM_THREADS="1")
    if a.plan:
        print("Niti", threads, "blokovi", chunks, "pilot 2/4/8 zatim ostale niti, potvrda", a.samples)
        return
    out.mkdir(parents=True, exist_ok=True)
    meta = dict(C=c, L=l, m=a.m, samples=a.samples, pilot=a.pilot,
                exe_sha256=hashlib.sha256(a.exe.read_bytes()).hexdigest())
    config = out / "config.json"
    if config.exists() and json.loads(config.read_text()) != meta:
        raise ValueError("Promijenjene postavke ili program. Odaberi novi direktorij.")
    config.write_text(json.dumps(meta, indent=2))
    rows = {}
    if raw.exists():
        with raw.open() as f:
            rows = {r["key"]: r for r in csv.DictReader(f)}

    def series(stage, configs, repeats, variant="bulk-local", dist="clustered", seed=42):
        values = {cfg: [] for cfg in configs}
        rng = random.Random(seed)
        for rep in range(-1, repeats):
            order = list(values)
            rng.shuffle(order)
            for mode, p, k in order:
                key = f"{stage}_{variant}_{dist}_{seed}_{mode}_{p}_{k}_{rep}"
                if key not in rows:
                    cmd = [str(a.exe), "--variant", variant, "--grid-size", "256", "--dist", dist,
                           "--n", "200000", "--m", str(a.m), "--groups", "7", "--w", "0.1",
                           "--seed", str(seed), "--mode", mode, "--threads", str(p),
                           "--chunk", str(k or 16), "--format", "csv", "--tree-life", "reuse"]
                    if stage != "check":
                        cmd.append("--no-check")
                    if stage == "stats":
                        cmd.append("--thread-stats")
                    start = time.perf_counter()
                    res = sp.run(cmd, env=dict(env, OMP_NUM_THREADS=str(p)), capture_output=True, text=True)
                    wall = (time.perf_counter()-start)*1000
                    if res.returncode:
                        raise RuntimeError((cmd, res.stderr, res.stdout))
                    r, = csv.DictReader(res.stdout.splitlines())
                    if int(r["actual_threads"]) != p or int(r["chunk"]) != k:
                        raise ValueError(r)
                    if stage == "check" and r["verified"] != "ok":
                        raise ValueError(r)
                    if stage == "stats":
                        trace = [s for s in res.stderr.splitlines() if s.startswith("worker,")]
                        if len(trace) != 7*p:
                            raise ValueError(res.stderr)
                        (out / (key+".csv")).write_text("tag,group,team,worker,queries,hits,ms\n"+"\n".join(trace)+"\n")
                    rows[key] = dict(key=key, stage=stage, rep=rep, wall_ms=wall, **r)
                    append(raw, rows[key])
                if rep >= 0:
                    values[mode, p, k].append(float(rows[key]["query_ms"]))
        return {cfg: st.median(v) for cfg, v in values.items() if v}

    pilot = series("pilot", [(mode, p, k) for p in [2,4,8] for mode in [dynamic,guided]
                             for k in chunks], a.pilot)
    fixed = min(chunks, key=lambda k: sum(pilot[guided,p,k] for p in [2,4,8]))
    pilot.update(series("pilot", [(guided,p,k) for p in threads if p not in [2,4,8]
                                  for k in chunks], a.pilot))
    tuned = {p: min(chunks, key=lambda k: pilot[guided,p,k]) for p in threads}
    print("Fiksni minimum", fixed, "po nitima", tuned, flush=True)
    (out/"choice.json").write_text(json.dumps(dict(fixed=fixed, tuned=tuned), indent=2))
    configs = [("seq",1,0)]
    for p in threads:
        configs.extend([("omp-static",p,0), (dynamic,p,16), (guided,p,fixed), (guided,p,tuned[p])])
    for seed in [42, 73]:
        series("confirm", configs, a.samples, seed=seed)
    series("stats", configs[1:], 0)
    for variant, dist in [("grid-ids","clustered"), ("bulk-local","uniform"), ("grid-ids","uniform")]:
        series("confirm", [cfg for cfg in configs if cfg[1] in [1,4,8]], a.samples, variant, dist)
    series("check", [(guided,4,fixed)], 0)
    series("check", [(guided,4,fixed)], 0, "grid-ids")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--exe", type=Path, default=Path("build/psi_parallel.exe"))
    parser.add_argument("--out", type=Path, required=True)
    for name, default in [("cores",None), ("logical",None), ("samples",7), ("pilot",3), ("m",2000)]:
        parser.add_argument("--"+name, type=int, default=default)
    parser.add_argument("--plan", action="store_true")
    args = parser.parse_args()
    if (args.cores is None) != (args.logical is None):
        parser.error("Zadaj zajedno --cores i --logical.")
    if any(x is not None and x < 1 for x in (args.cores, args.logical, args.samples, args.pilot, args.m)):
        parser.error("Broj niti, upita i ponavljanja mora biti pozitivan.")
    run(args)
