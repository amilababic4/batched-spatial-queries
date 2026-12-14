"""Izgradi podatke za samostalni HTML i PDF iz lokalnih mjerenja."""
import csv
import json
from collections import defaultdict
from pathlib import Path
from statistics import median, quantiles

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT/"docs/odbrana"
OLD = ROOT/"docs/scaling-2026-12-13-windows"


def read(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def groups(rows, keys):
    g = defaultdict(list)
    for r in rows:
        g[tuple(r[k] for k in keys.split())].append(r)
    return g


def stats(rows, field):
    v = [float(r[field]) for r in rows]
    assert len(v) == 7
    low, mid, high = quantiles(v, method="inclusive")
    return [round(x, 3) for x in (mid,low,high,min(v),max(v))]


def data():
    raw = read(OUT/"serija.csv")
    assert len(raw)==183 and len({r["sha256"] for r in raw})==1
    assert all(r["hits"]=="27367400" and r["checksum"]=="18989020732333480"
               and r["actual_threads"]==r["requested_threads"] for r in raw)
    assert {r["version"] for r in raw if r["verified"]=="ok"}==set("V"+str(i) for i in range(7))
    series=[]
    for (v,mode,p,policy),rows in groups([r for r in raw if int(r["rep"])>0],
                                         "version mode actual_threads policy").items():
        assert sorted(int(r["rep"]) for r in rows)==list(range(1,8))
        series.append(dict(v=v,mode=mode,p=int(p),policy=policy,variant=rows[0]["variant"],
                           **{k:stats(rows,k+"_ms") for k in ("query","prep","build","total","wall")}))
    series.sort(key=lambda r:(r["v"],r["p"],r["mode"],r["policy"]))
    versions=[r for r in series if r["policy"]=="default" and r["mode"]!="threads"]
    assert len(versions)==7
    triad = read(OUT/"triad.csv")
    assert all(r["errors"]=="0" for r in triad)
    memory = [[n,p,*stats([r for r in triad if int(r["elements"])==n and
                      int(r["threads"])==p and int(r["rep"])>0],"GB_s")]
              for n in [8192,131072,4194304] for p in [1,4,8]]
    intel=[]
    report=next(ROOT.glob("3.Profil*/Sek*/Izvjestaj_sekvencijalna*.md"))
    for line in report.read_text(encoding="utf-8").split("## 6. VTune i memorija")[1].splitlines():
        if line.startswith(("| P-core","| CPI |","| Proteklo vrijeme (s)","| Završene instrukcije")):
            name,x,y=map(str.strip,line.strip("|").split("|"))
            intel.append([name,float(x),float(y)])
        if len(intel)==8:
            break
    assert len(intel)==8
    workers={}
    for file in sorted(OLD.glob("stats_bulk-local_clustered_42_*.csv")):
        mode,p,k,_=file.stem.split("_")[-4:]
        values=read(file)
        assert sum(int(r["queries"]) for r in values)==14000
        assert sum(int(r["hits"]) for r in values)==27367400
        workers[f"{mode} / {p} niti / blok {k}"]=[
            [int(r["group"]),int(r["worker"]),int(r["queries"]),int(r["hits"]),float(r["ms"])]
            for r in values]
    load={}
    for r in read(OUT/"cpu-raw.csv"):
        key="/".join([r["mode"],r["team"],r["group"],r["rep"]])
        group=load.setdefault(key,[float(r["wall_ms"]),float(r["process_ms"]),int(r["logical"]),[]])
        group[3].append([int(r["worker"]),float(r["thread_ms"]),int(r["queries"]),int(r["hits"])])
    intel_parallel = read(OUT/"intel-paralelno-mikroarhitektura.csv")
    intel_hotspots = read(OUT/"intel-hotspots-funkcije.csv")
    intel_cpu = read(OUT/"intel-paralelno-opterecenje.csv")
    assert [r["n"] for r in intel_parallel] == ["1", "2", "4", "8"]
    assert len(intel_hotspots) == 5 and intel_hotspots[0]["funkcija"] == "p07_obidji_cvorove"
    assert [r["niti"] for r in intel_cpu] == ["1", "2", "4", "8", "12"]
    for row in intel_cpu:
        for field in ("proteklo_s", "cpu_s", "prosjecno_logickih_procesora", "udio_svih_logickih_posto"):
            row[field] = float(row[field].replace(",", "."))
    return dict(load=load,usage=read(OUT/"cpu.csv"),versions=versions,series=series,memory=memory,intel=intel,workers=workers,
                intelParallel=intel_parallel, intelHotspots=intel_hotspots, intelCpu=intel_cpu,
                vt=[r for r in read(OLD/"vtune-all.csv") if r["analysis"]=="threading"],
                scaling=read(OLD/"summary.csv"),balance=read(OLD/"balance.csv"))


if __name__=="__main__":
    payload=data()
    template=(ROOT/"tools/p07_dashboard.html").read_text(encoding="utf-8")
    (OUT/"index.html").write_text(template.replace("/*DATA*/",json.dumps(payload,ensure_ascii=False)),encoding="utf-8")
    with (OUT/"sazetak.csv").open("w",newline="",encoding="utf-8") as f:
        w=csv.writer(f)
        w.writerow(["version","variant","mode","threads","policy","query_ms","q1","q3","min","max","prep_ms","build_ms","total_ms","wall_ms"])
        for r in payload["series"]:
            w.writerow([r["v"],r["variant"],r["mode"],r["p"],r["policy"],*r["query"],
                        *[r[k][0] for k in ("prep","build","total","wall")]])
