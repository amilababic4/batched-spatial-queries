"""Iz VTune izvještaja preuzima samo metrike aplikacije, bez putanja i imena računara."""
import csv
import re
import sys
from pathlib import Path

root = Path(sys.argv[1])
profiles = Path("build") / ("vtune-"+root.name)
records = []
functions = []
for marker in sorted(profiles.glob("*.done")):
    analysis, suffix = marker.stem.split("-omp-")
    mode, p = suffix.split("-")
    if analysis not in ("hotspots","threading"):
        continue
    log = marker.with_suffix(".log").read_text(encoding="utf-8",errors="replace")
    row = dict(profile=marker.stem, mode="omp-"+mode, threads=int(p), passes=int(marker.read_text()))
    for label,col in [("Elapsed Time","elapsed_s"), ("CPU Time","cpu_s"), ("Effective Time","effective_s"),
                      ("Spin Time","spin_s"), ("Overhead Time","overhead_s"), ("Scheduling","scheduling_s"),
                      ("Serial Time (outside parallel regions)","serial_s"),
                      ("Parallel Region Time","parallel_s"), ("OpenMP Potential Gain","potential_s"),
                      ("Spin and Overhead Time","spin_overhead_s"),
                      ("Wait Time with poor CPU Utilization","poor_util_wait_s"), ("Effective CPU Utilization","util_pct")]:
        match = re.search(r"^\s*"+re.escape(label)+r":\s*([0-9.]+)"+("%" if col=="util_pct" else "s"),log,re.M)
        row[col] = match.group(1) if match else ""
    if not row["elapsed_s"]:
        raise ValueError(marker)
    barrier = re.search(r"^\s*_+kmpc_barrier\s+libomp.dll\s+([0-9.]+)s", log, re.M)
    row["barrier_s"] = barrier.group(1) if barrier else ""
    records.append(row)
    if analysis == "hotspots":
        with marker.with_suffix(".csv").open(encoding="utf-8-sig") as f:
            for r in csv.DictReader(f):
                functions.append(dict(profile=marker.stem, function=r["Function"],
                                      module=r["Module"], file=Path(r["Source File"]).name,
                                      cpu_s=r["CPU Time"]))
for name, rows in [("vtune.csv",records),("functions.csv",functions)]:
    if rows:
        with (root/name).open("w", newline="",encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=rows[0])
            writer.writeheader()
            writer.writerows(rows)
