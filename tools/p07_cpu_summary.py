"""Agregacija Windows vremena. Procesni sat se čita jednom po grupi."""
from collections import defaultdict
import csv
from pathlib import Path
from statistics import median

ROOT = Path(__file__).resolve().parents[1]/"docs/odbrana"


def summarize(path):
    runs = defaultdict(list)
    with path.open() as f:
        for r in csv.DictReader(f):
            runs[r["mode"],int(r["team"]),int(r["rep"]),int(r["group"])].append(r)
    assert len(runs)==16*3*7
    results = defaultdict(list)
    totals = defaultdict(list)
    for (mode,p,rep,g),rows in runs.items():
        first=rows[0]
        assert sorted(int(r["worker"]) for r in rows)==list(range(p))
        assert all(r["requested"]==r["team"] and r["repeats"]=="60" for r in rows)
        assert all(len({r[k] for r in rows})==1 for k in ("process_ms","wall_ms","logical"))
        assert sum(int(r["queries"]) for r in rows)==120000
        logical=int(first["logical"])
        wall=float(first["wall_ms"])
        cpu=float(first["process_ms"])
        results[mode,p,g].append(cpu/wall*100/logical)
        totals[mode,p,rep].append((wall,cpu,sum(int(r["hits"]) for r in rows)))
    for (mode,p,rep),values in totals.items():
        assert len(values)==7 and sum(v[2] for v in values)==27367400*60
        results[mode,p,0].append(100*sum(v[1] for v in values)/sum(v[0] for v in values)/logical)
    summary=[]
    for (mode,p,g),v in sorted(results.items(),key=lambda x:(x[0][1],x[0][0],x[0][2])):
        assert len(v)==3
        summary.append(dict(mode=mode,threads=p,group=g,cpu_pct=round(median(v),3),
                            min_pct=round(min(v),3),max_pct=round(max(v),3)))
    return summary


if __name__=="__main__":
    summary=summarize(ROOT/"cpu-raw.csv")
    with (ROOT/"cpu.csv").open("w",newline="") as f:
        writer=csv.DictWriter(f,fieldnames=summary[0])
        writer.writeheader()
        writer.writerows(summary)
    for r in summary:
        if not r["group"]:
            print(r["mode"],r["threads"],r["cpu_pct"],r["min_pct"],r["max_pct"])
