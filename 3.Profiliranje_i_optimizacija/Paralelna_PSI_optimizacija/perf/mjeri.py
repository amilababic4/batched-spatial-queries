import argparse
import csv
import io
import random
import statistics
import subprocess
import time
from pathlib import Path


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("exe", type=Path)
    parser.add_argument("csv", type=Path)
    parser.add_argument("--repeats", type=int, default=7)
    args = parser.parse_args()
    if args.repeats < 1:
        parser.error("--repeats mora biti pozitivan")
    exe = str(args.exe.resolve(strict=True))
    cases = [("bulk-local", 128), ("grid-ids", 128), ("grid-ids", 256), ("grid-ids", 512)]
    rng = random.Random(42)
    samples = []
    configurations = [("clustered", ".1", 1), ("clustered", ".1", 20), ("uniform", ".1", 1),
                      ("clustered", ".02", 1), ("uniform", ".02", 1)]
    for distribution, width, passes in configurations:
        common = ["--n", "200000", "--m", "2000", "--groups", "7", "--seed", "42", "--tree", "spatial",
                  "--tree-life", "reuse", "--mode", "omp-dynamic", "--threads", "4", "--chunk", "16",
                  "--dist", distribution, "--w", width, "--profile-repeats", str(passes),
                  "--format", "csv", "--no-check"]
        signature = None
        results = {case: [] for case in cases}
        for repeat in range(args.repeats + 1):
            rng.shuffle(cases)
            for variant, side in cases:
                start = time.perf_counter()
                stdout = subprocess.check_output(
                    [exe, *common, "--variant", variant, "--grid-size", str(side)], text=True)
                wall_ms = (time.perf_counter() - start) * 1000
                row = next(csv.DictReader(io.StringIO(stdout)))
                actual = row["hits"], row["checksum"]
                if signature is None:
                    signature = actual
                if actual != signature or row["actual_threads"] != "4":
                    raise ValueError(f"Različit izlaz ili broj niti za {variant} / {side}")
                if repeat:
                    record = {"sample": repeat, "grid_size": side if variant == "grid-ids" else 0,
                              "process_wall_ms": wall_ms, **row}
                    samples.append(record)
                    results[variant, side].append(record)
        print(distribution, width, passes, "prolaza", flush=True)
        for (variant, side), records in results.items():
            values = [statistics.median(float(record[col]) for record in records)
                      for col in ("build_ms", "query_ms", "total_ms", "process_wall_ms")]
            print(variant, side, *(f"{value:.3f}" for value in values), flush=True)
    with args.csv.open("x", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(samples[0]))
        writer.writeheader()
        writer.writerows(samples)


if __name__ == "__main__":
    main()
