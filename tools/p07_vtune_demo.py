"""VTune demonstracija. Biblioteke iz standardnog Pythona 3.10+."""
import argparse
import csv
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
from datetime import datetime

ROOT = Path(__file__).resolve().parents[1]
os.chdir(ROOT)
EXE = Path("build/psi_parallel.exe")
BIN = Path(os.environ["ProgramFiles(x86)"]) / "Intel/oneAPI/vtune/latest/bin64"
OLD = Path("build/vtune-scaling-2026-12-13-windows")
BASE = Path("build/vtune-demo")
ANALYSES = ["uarch-exploration", "memory-access", "threading", "hotspots"]
MODES = {"seq": 0, "omp-static": 0, "omp-dynamic": 16, "omp-guided": 1}
CONFIGS = [("seq", 1)] + [(m,p) for p in (1,2,4,8,16) for m in list(MODES)[1:]]


def profile(folder, analysis, mode, p):
    tag = f"{analysis}-{mode}-{p}"
    return folder / tag / (tag+".vtune")


def previous(analysis, mode, p, digest):
    config = json.loads(Path("docs/scaling-2026-12-13-windows/config.json").read_text())
    folders = sorted(BASE.glob("*"), reverse=True)
    if digest == config["exe_sha256"]:
        folders.append(OLD)
    for d in folders:
        file = profile(d,analysis,mode,p)
        if not file.is_file() or not file.parent.with_suffix(".log").is_file():
            continue
        if d == OLD:
            if not file.parent.with_suffix(".done").exists():
                continue
        else:
            stamp = d/"exe.sha256"
            if not stamp.exists() or stamp.read_text().strip() != digest:
                continue
        if metrics(file)["elapsed_s"]:
            return file
    return None


def collect(folder, analysis, mode, p, repeats=30):
    file = profile(folder, analysis, mode, p)
    log = file.parent.with_suffix(".log")
    cmd = [BIN/"vtune.exe", "-collect", analysis]
    if analysis == "hotspots":
        cmd.extend(["-knob","sampling-mode=sw"])
    cmd.extend(["-result-dir", file.parent, "--", EXE, "--variant","bulk-local",
                "--mode",mode,"--threads",str(p),"--chunk",str(MODES[mode] or 16),
                "--n","200000","--m","2000","--groups","7","--w","0.1",
                "--dist","clustered","--seed","42","--tree-life","reuse",
                "--no-check","--profile-repeats",str(repeats)])
    env = dict(os.environ, OMP_NUM_THREADS=str(p), OMP_DYNAMIC="FALSE",
               OMP_MAX_ACTIVE_LEVELS="1", PARLAY_NUM_THREADS="1")
    llvm = next(Path("build").glob("llvm-mingw-*/bin"), None)
    if llvm:
        env["PATH"] = str(llvm.resolve()) + os.pathsep + env["PATH"]
    print(analysis, mode, p, flush=True)
    with log.open("wb") as f:
        code = subprocess.run(cmd, stdout=f, stderr=subprocess.STDOUT, env=env).returncode
    report = log.read_text(encoding="utf-8",errors="replace")
    if code or not file.exists():
        print(next((s for s in report.splitlines() if "Error:" in s), str(log)))
        if analysis in ANALYSES[:2] and re.search("not applicable to the current machine microarchitecture|cannot recognize the processor",report):
            return "unsupported"
        return "error"
    print(file)
    return "ok"


def metrics(file):
    text = file.parent.with_suffix(".log").read_text(encoding="utf-8",errors="replace")
    def value(pattern):
        found = re.search(pattern,text,re.M)
        return found[1] if found else ""
    return dict(elapsed_s=value(r"Elapsed Time: ([\d.]+)s"),
                utilization_pct=value(r"Effective CPU Utilization: ([\d.]+)%"),
                barrier_s=value(r"^\s*_+kmpc_barrier\s+libomp.dll\s+([\d.]+)s"),
                spin_s=value(r"^\s*Spin Time: ([\d.]+)s"))


def archived_profile(name):
    # VTune pri otvaranju može ažurirati bazu. Original u Git-u ostaje netaknut.
    source, = ROOT.glob("3.Profil*/Sek*/sirova*/08*/vtune_windows_finalni_ponovo/uarch_"+name)
    target = BASE / "intel-archive" / source.name
    if not target.exists():
        shutil.copytree(source, target)
    result = target / (source.name+".vtune")
    if not result.is_file():
        raise FileNotFoundError(result)
    return result


def hardware_check(series=False):
    folder = BASE / datetime.now().strftime("hardware-%Y%m%d-%H%M%S-%f")
    folder.mkdir(parents=True)
    print(folder.resolve(), flush=True)
    import winreg
    with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"HARDWARE\DESCRIPTION\System\CentralProcessor\0") as key:
        lines = [winreg.QueryValueEx(key, "ProcessorNameString")[0].strip()]
    amd = Path(os.environ["ProgramFiles"]) / "AMD/AMDuProf/bin/AMDuProfCLI.exe"
    if not series and amd.is_file():
        try:
            result = subprocess.run([amd, "info", "--system"], capture_output=True,
                                    text=True, errors="replace", timeout=30)
            info = [s.strip() for s in result.stdout.splitlines()
                    if re.search("PMC|IBS|Hypervisor", s)]
            lines.extend(info or ["AMD uProf: nema podataka o brojacima."])
        except (OSError, subprocess.TimeoutExpired) as error:
            lines.append(str(error))
    summary = folder / "status.txt"
    def save():
        summary.write_text("\n".join(lines)+"\n", encoding="utf-8")
    print("\n".join(lines), flush=True)
    for path in (EXE, BIN/"vtune.exe"):
        if not path.is_file():
            lines.append(f"Nedostaje {path}")
            print(lines[-1])
            save()
            return 1
    save()
    for p in ([1, 2, 4, 8] if series else [4]):
        status = collect(folder, "uarch-exploration", "omp-dynamic", p, 300 if series else 100)
        lines.append(f"{p} niti: {status}")
        save()
        if status != "ok":
            print("Analiza nije zavrsena. Pogledaj .log u ispisanom folderu.")
            return 1
    return 0


def menu():
    def select(title, options):
        print(title)
        for i, label in enumerate(options, 1):
            print(f"  {i}. {label}")
        while True:
            answer = input("Izbor: ").strip()
            if answer.isdigit() and 1 <= int(answer) <= len(options):
                return options[int(answer)-1]

    while True:
        action = select("P07 - VTune i odbrana", [
            "Otvori snimljeni profil u VTuneu", "Snimi sve analize jedne konfiguracije",
            "Dopuni sve konfiguracije V5", "Pregled rezultata", "Izlaz",
            "Intel Microarchitecture - sekvencijalni PSI (arhiva)",
            "Interaktivni pregled", "PDF izvjestaj", "CPU po grupama upita (Windows)", "CPU UZIVO",
            "Provjera CPU, AMD uProf i VTune", "Mikroarhitektura za 1, 2, 4 i 8 niti"])
        if action.startswith(("Provjera CPU", "Mikroarhitektura")):
            hardware_check(series=action.startswith("Mikroarhitektura"))
            continue
        if action == "CPU UZIVO":
            subprocess.run([sys.executable, str(ROOT/"tools/p07_live.py")])
            continue
        if action.startswith("CPU po"):
            import webbrowser
            webbrowser.open((ROOT/"docs/odbrana/index.html").as_uri()+"#cpu")
            continue
        if action.startswith("Intel"):
            name = select("Intel Raptor Lake - snimljeni rezultati", ["baseline","optimized"])
            subprocess.run([sys.executable, __file__, "intel", "--profile", name])
            continue
        if action in ("Interaktivni pregled", "PDF izvjestaj"):
            os.startfile(ROOT / "docs/odbrana" / ("index.html" if action.startswith("Inter") else "P07.pdf"))
            continue
        if action == "Izlaz":
            return
        if action == "Pregled rezultata":
            path = Path("docs/scaling-2026-12-13-windows/vtune-all.csv")
            if path.exists():
                with path.open() as f:
                    for r in csv.DictReader(f):
                        if r["analysis"] == "threading":
                            print(f'{r["mode"]:13} {r["threads"]:>2} niti   CPU {r["utilization_pct"]}%')
            continue
        args = ["all"]
        if not action.startswith("Dopuni"):
            mode = select("Raspored", list(MODES))
            t = "1" if mode == "seq" else select("Niti", ["1","2","4","8","16"])
            args = ["demo","--mode",mode,"--threads",t]
            if action.startswith("Otvori"):
                args[0] = "open"
                args.extend(["--analysis",select("Analiza", ["threading","hotspots",*ANALYSES[:2]])])
        subprocess.run([sys.executable, __file__, *args])


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("action",choices=["demo","all","fresh","open","plan","intel","check","uarch"],nargs="?",default="demo")
    parser.add_argument("--profile",choices=["baseline","optimized"],default="baseline")
    parser.add_argument("--mode",choices=MODES,default="omp-dynamic")
    parser.add_argument("--threads",type=int,choices=[1,2,4,8,16],default=4)
    parser.add_argument("--analysis",choices=ANALYSES,default="threading")
    a = parser.parse_args()
    if a.action in ("check", "uarch"):
        return hardware_check(series=a.action == "uarch")
    if a.action == "intel":
        file = archived_profile(a.profile)
        print(file)
        subprocess.Popen([BIN/"vtune-gui.exe",file.resolve()])
        return
    p = 1 if a.mode=="seq" else a.threads
    if a.action=="open":
        files = [profile(d,a.analysis,a.mode,p) for d in [OLD,*BASE.glob("*") ] if d.is_dir()]
        files = [f for f in files if f.is_file() and f.parent.with_suffix(".log").is_file()
                 and metrics(f)["elapsed_s"]]
        if not files:
            sys.exit("Nema zavrsenog profila za odabranu konfiguraciju.")
        file = max(files,key=lambda f:f.stat().st_mtime)
        print(file)
        subprocess.Popen([BIN/"vtune-gui.exe", file.resolve()])
        return
    if a.action=="plan":
        for m,t in CONFIGS:
            print(m,t, *ANALYSES)
        return
    folder = BASE / datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    folder.mkdir(parents=True)
    digest = hashlib.sha256(EXE.read_bytes()).hexdigest()
    (folder/"exe.sha256").write_text(digest)
    configs = [(a.mode,p)] if a.action=="demo" else CONFIGS
    failed = False
    print(folder, flush=True)
    with (folder/"summary.csv").open("w",newline="") as out:
        writer = None
        for analysis in ANALYSES:
            unsupported = False
            for mode,t in configs:
                old = previous(analysis,mode,t,digest) if a.action=="all" and not unsupported else None
                file = profile(folder,analysis,mode,t)
                if unsupported:
                    status = "skipped-unsupported"
                elif old:
                    file,status = old,"previous"
                else:
                    status = collect(folder,analysis,mode,t)
                    unsupported = status=="unsupported"
                    failed |= status=="error"
                row = dict(analysis=analysis,mode=mode,threads=t,chunk=MODES[mode],status=status,
                           elapsed_s="",utilization_pct="",barrier_s="",spin_s="")
                if status in ("ok","previous"):
                    row.update(metrics(file))
                    if row["utilization_pct"]:
                        print("CPU", row["utilization_pct"]+"%",flush=True)
                if writer is None:
                    writer = csv.DictWriter(out,fieldnames=row)
                    writer.writeheader()
                writer.writerow(row)
                out.flush()
    print(folder/"summary.csv")
    return int(failed)


if __name__=="__main__":
    sys.exit(menu() if len(sys.argv)==1 else main())
