"""Sažetak i grafikoni VTune serije. Opcioni argument je mapa serije."""
import csv
from pathlib import Path
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

dest = Path("build/vtune-demo")
dest.mkdir(exist_ok=True,parents=True)
target = dest/"vtune-all.csv"
if len(sys.argv) > 1:
    from p07_vtune_demo import CONFIGS, ANALYSES, metrics, previous
    folder = Path(sys.argv[1])
    digest = (folder/"exe.sha256").read_text().strip()
    with (folder/"summary.csv").open() as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == len(CONFIGS)*len(ANALYSES)
    for row in rows:
        if row["status"] in ("ok","previous"):
            file = previous(row["analysis"],row["mode"],int(row["threads"]),digest)
            assert file is not None, row
            row.update(metrics(file))
            assert row["elapsed_s"], row
    with target.open("w",newline="") as f:
        w = csv.DictWriter(f,fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)

with target.open() as f:
    rows = list(csv.DictReader(f))
fig,axes = plt.subplots(1,2,figsize=(11,4.8),layout="constrained")
for ax, analysis, key, label in zip(axes,["threading","hotspots"],
        ["utilization_pct","spin_s"],["Efektivna iskorištenost CPU-a (%)","Aktivno čekanje (CPU s)"]):
    for mode,name,color in zip(["seq","omp-static","omp-dynamic","omp-guided"],
            ["Sekvencijalno","Static","Dynamic 16","Guided 1"],
            ["#4b5563","#cb6019","#176c82","#7244a0"]):
        points = sorted((int(r["threads"]),float(r[key])) for r in rows
                        if r["analysis"]==analysis and r["mode"]==mode and r[key])
        if points:
            if mode=="seq":
                ax.axhline(points[0][1],label=name,color=color,linestyle="--")
            else:
                ax.plot(*zip(*points),"o-",label=name,color=color)
    ax.set(xscale="log",xticks=[1,2,4,8,16],xticklabels=[1,2,4,8,16],
           xlabel="Broj niti",title=label)
    ax.set_ylim(bottom=0)
    ax.minorticks_off()
    ax.legend(fontsize=8)
    ax.grid(alpha=.2)
fig.suptitle("VTune · 30 prolaza po profilu")
fig.savefig(dest/"vtune-all.png",dpi=145)
