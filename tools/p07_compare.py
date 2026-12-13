"""P07: kontrolisana rekonstrukcija V0-V6 i poređenje politika čekanja."""
import argparse
import csv
import hashlib
import os
from pathlib import Path
import random
import subprocess
import time

VERSIONS = [
    ("buffer", "seq"), ("buffer", "omp-static"), ("buffer", "omp-dynamic"),
    ("bulk-ids", "omp-dynamic"), ("bulk-simd", "omp-dynamic"),
    ("bulk-local", "omp-dynamic"), ("grid-ids", "omp-dynamic"),
]


def measure(exe, version, mode, p, policy, check):
    variant = VERSIONS[version][0]
    env = dict(os.environ, OMP_NUM_THREADS=str(p), OMP_DYNAMIC="FALSE",
               OMP_MAX_ACTIVE_LEVELS="1", PARLAY_NUM_THREADS="1")
    for key in ("KMP_BLOCKTIME", "OMP_WAIT_POLICY", "GOMP_SPINCOUNT"):
        env.pop(key, None)
    if policy != "default":
        env["OMP_WAIT_POLICY"] = policy
    args = [exe, "--variant", variant, "--mode", mode, "--threads", str(p),
            "--tree", "default", "--tree-life", "reuse", "--n", "200000",
            "--m", "2000", "--groups", "7", "--seed", "42", "--w", "0.1",
            "--dist", "clustered", "--chunk", "1" if mode == "omp-guided" else "16",
            "--grid-size", "256", "--format", "csv"]
    if not check:
        args.append("--no-check")
    start = time.perf_counter()
    result = subprocess.run(args, env=env, check=True, capture_output=True, text=True)
    wall = 1000*(time.perf_counter()-start)
    row, = csv.DictReader(result.stdout.splitlines())
    if (int(row["actual_threads"]) != p or row["hits"] != "27367400"
            or row["checksum"] != "18989020732333480"
            or (check and row["verified"] != "ok")):
        raise ValueError(row)
    return dict(version=f"V{version}", policy=policy, wall_ms=wall, **row)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("output", type=Path)
    parser.add_argument("--exe", type=Path, default=Path("build/psi_parallel.exe"))
    a = parser.parse_args()
    sha = hashlib.sha256(a.exe.read_bytes()).hexdigest()
    versions = [(v, mode, 1 if v == 0 else 4, "default") for v, (_,mode) in enumerate(VERSIONS)]
    extra = [(5, mode, p, policy) for p in [4,8,16] for mode in ["omp-dynamic","omp-guided"]
             for policy in ["ACTIVE","PASSIVE"]]
    extra += [(5, "threads", p, "default") for p in [4,8,16]]
    rng = random.Random(42)
    writer = None
    with a.output.open("x", newline="") as f:
        for rep in range(-1, 8):
            cases = list(versions if rep < 0 else versions+extra)
            rng.shuffle(cases)
            for case in cases:
                row = dict(rep=rep, sha256=sha, **measure(a.exe, *case, check=rep<0))
                if writer is None:
                    writer = csv.DictWriter(f, fieldnames=row)
                    writer.writeheader()
                writer.writerow(row)
                f.flush()
            print("Krug",rep,flush=True)


if __name__ == "__main__":
    main()
