"""Sažeci i grafikoni iz p07_scaling.py. Zavisnost: matplotlib."""
import csv
import json
import statistics as st
import sys
from collections import defaultdict
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def read(file):
    with file.open() as f:
        return list(csv.DictReader(f))


def save(name, rows):
    with (root/name).open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=rows[0])
        w.writeheader()
        w.writerows(rows)


root = Path(sys.argv[1])
cfg = json.loads((root/"config.json").read_text())
choice = json.loads((root/"choice.json").read_text())
fixed = choice["fixed"]
ps = sorted(map(int, choice["tuned"]))
data = defaultdict(list)
checks = defaultdict(set)
for r in read(root/"raw.csv"):
    key = r["variant"], r["dist"], int(r["seed"])
    checks[key].add((r["hits"], r["checksum"]))
    if int(r["rep"]) >= 0:
        data[key + (r["stage"], r["mode"], int(r["requested_threads"]), int(r["chunk"]))].append(float(r["query_ms"]))
if any(len(v) != 1 for v in checks.values()):
    raise ValueError("Različiti pogoci ili kontrolni zbirovi")
summary = []
for (*head, mode, p, k), v in sorted(data.items()):
    q1, _, q3 = st.quantiles(v, method="inclusive") if len(v)>1 else v*3
    t = st.median(v)
    base = data.get((*head, mode, 1, k))
    speed = st.median(base)/t if base else None
    summary.append(dict(zip(["variant","dist","seed","stage"],head), mode=mode, threads=p,
                        chunk=k, n_samples=len(v), median_ms=t, q1=q1, q3=q3,
                        speedup=speed, efficiency_pct=100*speed/p if speed else None,
                        qps=7000*cfg["m"]/t, us_per_query=1000*t/(7*cfg["m"])))
save("summary.csv",summary)

work = []
for file in sorted(root.glob("stats_*.csv")):
    rows = read(file)
    mode,p,k = file.stem.split("_")[-4:-1]
    for g in range(7):
        group = [r for r in rows if int(r["group"]) == g]
        times = [float(r["ms"]) for r in group]
        active = sum(int(r["queries"])>0 for r in group)
        assert sum(int(r["queries"]) for r in group) == cfg["m"]
        work.append(dict(mode=mode, threads=p, chunk=k, group=g, active=active,
                         imbalance=max(times)/st.mean(times)))
save("balance.csv",work)

main = ("bulk-local","clustered",42)
fig, axes = plt.subplots(3,1,figsize=(9,10),layout="constrained")
labels = [str(p)+(" (C)" if p==cfg["C"] else " (L)" if p==cfg["L"] else " (2L)" if p==2*cfg["L"] else "") for p in ps]
for mode,k in [("omp-static",0),("omp-dynamic",16),("omp-guided",fixed)]:
    vs = [data[main+("confirm",mode,p,k)] for p in ps]
    ts = [st.median(v) for v in vs]
    title = mode[4:] + (f" {k}" if k else "")
    axes[0].errorbar(ps,ts, yerr=[[t-min(v) for t,v in zip(ts,vs)],[max(v)-t for t,v in zip(ts,vs)]],
                     marker="o",capsize=3,label=title)
    axes[1].plot(ps,[ts[0]/t for t in ts],"o-",label=title)
    axes[2].plot(ps,[100*ts[0]/t/p for p,t in zip(ps,ts)],"o-",label=title)
for ax, label in zip(axes,["Upiti (ms)","Ubrzanje","Efikasnost (%)"]):
    ax.set_xticks(ps, labels)
    ax.set_ylabel(label)
    ax.legend(ncol=3, fontsize=8)
    ax.grid(alpha=.2)
axes[-1].set_xlabel("Broj niti")
fig.suptitle(f'V5 · Windows · seed 42 · medijan i raspon ({cfg["samples"]} mjerenja)')
fig.savefig(root/"scaling.png",dpi=140)

fig, axes = plt.subplots(1,2,figsize=(9,5),layout="constrained")
chunks = [1,4,8,16,32,64,128]
for ax,mode in zip(axes,["omp-dynamic","omp-guided"]):
    matrix = [[st.median(data[main+("pilot",mode,p,k)]) for p in (2,4,8)] for k in chunks]
    ax.imshow(matrix, cmap="Blues",aspect="auto",vmin=0,vmax=max(map(max,matrix))*1.5)
    for i,row in enumerate(matrix):
        for j,t in enumerate(row):
            ax.text(j,i,f"{t:.1f}",ha="center",va="center")
    ax.set(xticks=range(3),xticklabels=[2,4,8],yticks=range(7),yticklabels=chunks,
           title=mode,xlabel="Niti",ylabel="Blok")
fig.suptitle(f'V5 · Windows · pilot · medijan upita u ms (n={cfg["pilot"]})')
fig.savefig(root/"blocks.png",dpi=140)

fig, axes = plt.subplots(2,2,figsize=(10,6),layout="constrained")
for j,(mode,k) in enumerate([("omp-dynamic",16),("omp-guided",fixed)]):
    rows = read(root/f"stats_bulk-local_clustered_42_{mode}_8_{k}_-1.csv")
    for i,field in enumerate(["queries","ms"]):
        ax = axes[i,j]
        ax.bar(range(8),[sum(float(r[field]) for r in rows if int(r["worker"])==w) for w in range(8)])
        ax.set(title=f"{mode} {k}", xlabel="OpenMP ID", ylabel=["Upiti","Aktivno vrijeme (ms)"][i])
fig.suptitle("V5 · Windows · 8 niti · dijagnostički prolaz kroz 7 grupa")
fig.savefig(root/"workers.png",dpi=140)

ratios = []
for key in sorted(data):
    variant, dist, seed, stage, mode, p, k = key
    if stage != "confirm" or p != 4:
        continue
    def elapsed(n):
        values = data.get((*key[:-2], n, k))
        return st.median(values) if values else None
    if elapsed(8):
        ratios.append(dict(variant=variant, dist=dist, seed=seed, mode=mode, chunk=k,
                           t4_t8=elapsed(4)/elapsed(8),
                           drop_pct=100*(1-elapsed(8)/elapsed(4)),
                           t2L_tL=elapsed(2*cfg["L"])/elapsed(cfg["L"])
                           if elapsed(2*cfg["L"]) and elapsed(cfg["L"]) else None))
save("ratios.csv", ratios)

if (root/"vtune.csv").exists():
    profiles = read(root/"vtune.csv")
    fig, ax = plt.subplots(figsize=(8,5),layout="constrained")
    for mode,k in [("omp-dynamic",16), ("omp-guided",fixed)]:
        points = sorted((int(r["threads"]),float(r["util_pct"])) for r in profiles
                        if r["mode"]==mode and r["profile"].startswith("threading") and r["util_pct"])
        x = [u for p,u in points]
        y = [st.median(data[main+("confirm",mode,p,k)]) for p,u in points]
        ax.scatter(x,y,label=f"{mode} {k}",s=55)
        for (p,u),t in zip(points,y):
            offset = 7 if mode=="omp-guided" else -13
            ax.annotate(f"{p} niti",(u,t),xytext=(-34 if p == 16 else 3,offset),textcoords="offset points")
    ax.set(xlabel="VTune Threading · efektivna iskorištenost CPU-a (%)",
           ylabel="Medijan upita bez profilera (ms)",
           title="V5 · Windows · seed 42 · isti parametri, odvojena pokretanja")
    ax.margins(x=.18,y=.2)
    ax.grid(alpha=.2)
    ax.legend()
    fig.savefig(root/"utilization.png",dpi=140)
