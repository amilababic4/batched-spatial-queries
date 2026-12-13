"""Ponovo nacrtaj grafikone iz javnih CSV-ova. --extract čita lokalne AMD sesije."""
import csv
import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

root = Path("docs/scaling-2026-12-13-windows")
if "--extract" in sys.argv:
    rows = []
    for name in ["tbp", "try", "rel", "hot", "sym", "clean"]:
        path = Path("build") / ("amd-"+name) / "session.uprof"
        session = json.loads(path.read_text(encoding="utf-8-sig"))["collection"]
        args = session["target"]["appArgs"].split()
        assert args[args.index("--threads")+1] == "4"
        rows.append([path.parent.name, "hotspots" if name=="hot" else "tbp",
                     "Release" if name=="rel" else "PDB", 4, 16, 30, session["schedule"]["elapsed"]])
    with (root/"amd.csv").open("w",newline="") as f:
        csv.writer(f).writerows([["session","config","build","threads","chunk","passes","profile_ms"],*rows])


def read(name):
    with (root/name).open() as f:
        return list(csv.DictReader(f))


rows = read("amd.csv")
fig, ax = plt.subplots(figsize=(9,4),layout="constrained")
bars = ax.barh([r["session"]+" / "+r["config"]+" / "+r["build"] for r in rows],
               [int(r["profile_ms"]) for r in rows],color="#166b72")
ax.bar_label(bars,padding=5)
ax.set(xlabel="Trajanje sesije (ms)",xlim=(0,3000),title="AMD uProf 5.3 · V5 · dynamic 16 · 4 niti · 30 prolaza")
ax.invert_yaxis()
fig.savefig(root/"amd.png",dpi=140)

fig,axes=plt.subplots(1,2,figsize=(10,4), layout="constrained")
for ax,field,label in zip(axes,["util_pct","barrier_s"],["Efektivna iskorištenost (%)","CPU vrijeme u _kmpc_barrier (s)"]):
    for mode,chunk in [("omp-dynamic",16),("omp-guided",1)]:
        points=sorted((int(r["threads"]),float(r[field])) for r in read("vtune.csv")
                      if r["mode"]==mode and r["profile"].startswith("threading"))
        ax.plot(*zip(*points),"o-",label=f"{mode} {chunk}")
    ax.set(xticks=[2,4,8,16], xlabel="Broj niti",title=label)
    ax.set_ylim(bottom=0)
    ax.legend()
    ax.grid(alpha=.2)
fig.suptitle("VTune Threading · V5 · 30 prolaza po profilu")
fig.savefig(root/"vtune-threading.png",dpi=140)
