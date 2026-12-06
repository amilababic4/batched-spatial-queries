#!/usr/bin/env python3
"""Ponovljiva usporedba sekvencijalnih PSI kandidata i demonstracija rezultata."""

import argparse
import csv
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from hashlib import sha256
import io
import json
import math
import os
from pathlib import Path
from statistics import median
import subprocess
import sys


@dataclass(frozen=True)
class Postavke:
    naziv: str
    varijanta: str = "buffer"
    stablo: str = "default"
    kapacitet: int = 64
    rast: str = "2"
    gradnja: str = "reuse"

    def argumenti(self):
        return [
            "--variant", self.varijanta, "--tree", self.stablo,
            "--capacity", str(self.kapacitet), "--growth", self.rast,
            "--tree-life", self.gradnja,
        ]


@dataclass(frozen=True)
class Ulaz:
    naziv: str
    n: int
    m: int
    raspodjela: str
    sirina: str

    def argumenti(self, grupe, seed):
        return [
            "--n", str(self.n), "--m", str(self.m), "--dist", self.raspodjela,
            "--w", self.sirina, "--groups", str(grupe), "--seed", str(seed),
        ]


ULAZI = [
    Ulaz(f"{dist}_{width}", 200_000, 2_000, dist, width)
    for dist in ("uniform", "clustered")
    for width in ("0.005", "0.02", "0.1")
] + [
    Ulaz("malo", 20_000, 200, "uniform", "0.02"),
    Ulaz("veliko", 1_000_000, 2_000, "uniform", "0.02"),
]
GLAVNI = ULAZI[1]
PROBNI = Ulaz("provjera_kandidata", 1091, 33, "clustered", "0.1")
UZORCI_ZA_PROBU = [GLAVNI, ULAZI[2], ULAZI[5]]
REFERENCA = Postavke("psi_seq_opt", varijanta="baseline")
PONOVNA_GRADNJA = Postavke("psi_seq_opt / ponovna gradnja", varijanta="baseline", gradnja="rebuild")
POLJA = (
    "variant,tree,capacity,growth,tree_life,n,m,groups,dist,w,seed,builds,"
    "prep_ms,build_ms,first_ms,remaining_ms,query_ms,total_ms,us_per_query,qps,"
    "hits,checksum,verified,expansions,retries,peak_capacity,candidates,leaf_visits,"
    "interior_visits,traversal_ms,filter_ms,avx2,profile_repeats"
).split(",")
FAZE = ["prep_ms", "build_ms", "first_ms", "remaining_ms", "query_ms", "total_ms"]


def pokreni(binarni, postavke, ulaz, grupe, seed, *, provjera=False, dijagnostika=False, rss=False):
    cmd = [str(binarni), *postavke.argumenti(), *ulaz.argumenti(grupe, seed), "--format", "csv"]
    if not provjera:
        cmd.append("--no-check")
    if dijagnostika:
        cmd.append("--diagnostics")
    if rss:
        cmd = ["/usr/bin/time", "-f", "P07_RSS_KIB=%M", *cmd]
    zavrseno = subprocess.run(
        cmd, text=True, encoding="utf-8", capture_output=True, env={**os.environ, "LC_ALL": "C"},
        timeout=300,
    )
    redovi = csv.DictReader(io.StringIO(zavrseno.stdout))
    red = list(redovi)
    if zavrseno.returncode or redovi.fieldnames != POLJA or len(red) != 1:
        raise RuntimeError(
            f"{postavke.naziv}, {ulaz.naziv}, {grupe} gr.: izlaz {zavrseno.returncode}\n"
            f"{zavrseno.stderr.strip()}\n{zavrseno.stdout.strip()}",
        )
    zapis = red[0]
    for polje in [*FAZE, "us_per_query", "qps", "traversal_ms", "filter_ms"]:
        zapis[polje] = float(zapis[polje]) if zapis[polje] else 0.0
        if not math.isfinite(zapis[polje]) or zapis[polje] < 0:
            raise RuntimeError(f"Neispravno mjerenje {polje}: {zapis[polje]}")
    for polje in (
        "n", "m", "groups", "seed", "builds", "hits", "checksum", "expansions",
        "retries", "peak_capacity", "candidates", "leaf_visits", "interior_visits", "avx2",
    ):
        zapis[polje] = int(zapis[polje])
    if (zapis["n"], zapis["m"], zapis["groups"], zapis["seed"]) != (ulaz.n, ulaz.m, grupe, seed):
        raise RuntimeError(f"Izlaz ne odgovara ulazu {ulaz.naziv}.")
    if (
        zapis["variant"], zapis["tree"], int(zapis["capacity"]), zapis["growth"],
        zapis["tree_life"], zapis["dist"], float(zapis["w"]),
    ) != (
        postavke.varijanta, postavke.stablo, postavke.kapacitet, postavke.rast,
        postavke.gradnja, ulaz.raspodjela, float(ulaz.sirina),
    ):
        raise RuntimeError(f"Izlaz ne odgovara postavkama {postavke.naziv}.")
    gradnje = grupe if postavke.gradnja == "rebuild" else 1
    if zapis["builds"] != gradnje or zapis["verified"] != ("ok" if provjera else "skipped"):
        raise RuntimeError(f"Neočekivana gradnja ili provjera: {zapis}")
    zapis["rss_kib"] = ""
    if rss:
        rss_red = [s for s in zavrseno.stderr.splitlines() if s.startswith("P07_RSS_KIB=")]
        if len(rss_red) != 1:
            raise RuntimeError(f"Nedostaje GNU time RSS: {zavrseno.stderr.strip()}")
        zapis["rss_kib"] = int(rss_red[0].split("=")[1])
        if zapis["rss_kib"] <= 0:
            raise RuntimeError("GNU time nije prijavio važeći vršni RSS.")
    return zapis


def potpis(zapis):
    return zapis["hits"], zapis["checksum"]


class Studija:
    def __init__(self, binarni, izlaz, uzorci, pregled):
        self.binarni = binarni
        self.izlaz = izlaz
        self.uzorci = uzorci
        self.pregled = pregled
        self.provjereni = {}
        self.probe = {}
        self.probne_greske = {}
        self.glavni_uzorci = {}

    def uzorak(self, faza, postavke, ulaz, grupe, seed=42, *, par=0, pozicija=0, **flags):
        zapis = pokreni(self.binarni, postavke, ulaz, grupe, seed, **flags)
        self.uzorci.writerow(dict(
            faza=faza, scenarij=ulaz.naziv, kandidat=postavke.naziv,
            par=par, pozicija=pozicija, **zapis,
        ))
        return zapis

    def provjeri(self, postavke, ulaz, grupe, seed=42):
        kljuc = (postavke, ulaz, grupe, seed)
        if kljuc not in self.provjereni:
            self.provjereni[kljuc] = self.uzorak(
                "ispravnost", postavke, ulaz, grupe, seed, provjera=True,
            )
        return self.provjereni[kljuc]

    def poredi(self, faza, kandidat, ulaz, grupe, *, seed=42, n=5, rss=False):
        lijevi, desni = [], []
        for par in range(1, n + 1):
            poredak = (REFERENCA, kandidat) if par % 2 else (kandidat, REFERENCA)
            redovi = {
                postavke: self.uzorak(faza, postavke, ulaz, grupe, seed, par=par, pozicija=i, rss=rss)
                for i, postavke in enumerate(poredak, 1)
            }
            ref, probni = redovi[REFERENCA], redovi[kandidat]
            if potpis(ref) != potpis(probni):
                raise RuntimeError(f"{kandidat.naziv}: različit broj pogodaka ili kontrolni zbir na {ulaz.naziv}.")
            lijevi.append(ref)
            desni.append(probni)
        ref_ms = median(r["total_ms"] for r in lijevi)
        kandidat_ms = median(r["total_ms"] for r in desni)
        pregled = dict(
            faza=faza, kandidat=kandidat.naziv, scenarij=ulaz.naziv, grupe=grupe, seed=seed,
            referenca_ms=ref_ms, kandidat_ms=kandidat_ms, smanjenje=1 - kandidat_ms / ref_ms,
            pobjede=sum(b["total_ms"] < a["total_ms"] for a, b in zip(lijevi, desni)), parova=n,
            ref_min=min(r["total_ms"] for r in lijevi), ref_max=max(r["total_ms"] for r in lijevi),
            kandidat_min=min(r["total_ms"] for r in desni), kandidat_max=max(r["total_ms"] for r in desni),
            rss_ref_kib=median(r["rss_kib"] for r in lijevi) if rss else "",
            rss_kandidat_kib=median(r["rss_kib"] for r in desni) if rss else "",
        )
        self.pregled.writerow(pregled)
        if ulaz == GLAVNI and seed == 42 and faza in ("finale", "ponovna_upotreba"):
            self.glavni_uzorci[kandidat, grupe] = (lijevi, desni)
        return pregled, lijevi, desni

    def proba(self, p, grupe):
        kljuc = (p, grupe)
        if kljuc not in self.probe:
            print(f"Probna mjerenja: {grupe} gr., {p.naziv}", file=sys.stderr, flush=True)
            self.provjeri(p, PROBNI, grupe)
            if p.varijanta == "buffer" and p.stablo == "default":
                for ulaz in UZORCI_ZA_PROBU:
                    self.uzorak("dijagnostika_bafera", p, ulaz, grupe, dijagnostika=True)
                self.poredi("rss_bafera", p, GLAVNI, grupe, n=3, rss=True)
            self.probe[kljuc] = [
                self.poredi("probno", p, ulaz, grupe, n=3)[0]
                for ulaz in UZORCI_ZA_PROBU
            ]
        return self.probe[kljuc][0]

    def dijagnostika(self):
        udjeli = {}
        avx2 = False
        for ulaz in UZORCI_ZA_PROBU:
            uzorci = [
                self.uzorak("dijagnostika", REFERENCA, ulaz, 1, par=i, dijagnostika=True)
                for i in range(1, 4)
            ]
            udjeli[ulaz.naziv] = median(r["filter_ms"] / r["query_ms"] for r in uzorci)
            avx2 = bool(uzorci[0]["avx2"])
        return udjeli, avx2

    def provjeri_finalistu(self, kandidat, grupe):
        rezultati = [self.poredi("finale", kandidat, ulaz, grupe)[0] for ulaz in ULAZI]
        glavni = rezultati[1]
        if glavni["smanjenje"] < 0.05 or glavni["pobjede"] < 4:
            return "Dobit na glavnom ulazu ispod 5% ili manje od četiri uparene pobjede."
        drugi = self.poredi("seed43", kandidat, GLAVNI, grupe, seed=43)[0]
        if drugi["smanjenje"] <= 0:
            return "Na seedu 43 nije potvrđen smjer ubrzanja."
        for rezultat, ulaz in zip(rezultati, ULAZI):
            if rezultat["smanjenje"] < -0.05:
                ponovljeno = self.poredi("ponovljena_regresija", kandidat, ulaz, grupe, n=11)[0]
                if ponovljeno["smanjenje"] < -0.05:
                    return f"Potvrđeno usporenje veće od 5% za {ulaz.naziv}."
        for ulaz in (GLAVNI, ULAZI[-1]):
            memorija = self.poredi("rss", kandidat, ulaz, grupe, n=3, rss=True)[0]
            if memorija["rss_kandidat_kib"] > 1.10 * memorija["rss_ref_kib"]:
                return f"Vršni RSS je porastao više od 10% za {ulaz.naziv}."
        return None

    def najbolji(self, grupe, ispitaj_filter, avx2):
        def najbolji_iz(skup):
            probni = []
            for p in skup:
                if (p, grupe) in self.probne_greske:
                    continue
                try:
                    r = self.proba(p, grupe)
                except (RuntimeError, subprocess.TimeoutExpired) as greska:
                    self.probne_greske[p, grupe] = str(greska)
                    print(f"Odbačen {p.naziv}: {greska}", file=sys.stderr, flush=True)
                    continue
                probni.append((p, r))
            return sorted(probni, key=lambda pr: -pr[1]["smanjenje"])

        bufferi = najbolji_iz([Postavke(f"bafer-{n}", kapacitet=n) for n in (256, 1024)])
        if bufferi:
            n = bufferi[0][0].kapacitet
            bufferi = najbolji_iz([*(p for p, _ in bufferi), Postavke(f"bafer-{n}-rast-1.5", kapacitet=n, rast="1.5")])
        stabla = najbolji_iz([Postavke(f"stablo-{t}", stablo=t) for t in ("rotate", "spatial", "leaf16", "leaf64")])
        putanje = [Postavke("direktni-ID", varijanta="fused")]
        if ispitaj_filter:
            putanje.append(Postavke("odmotavanje-4", varijanta="unroll"))
            if avx2:
                putanje.append(Postavke("avx2-filter", varijanta="avx2"))
        upiti = najbolji_iz(putanje)

        def korisni(rezultati):
            return [p for p, r in rezultati if r["smanjenje"] > 0 and r["pobjede"] >= 2]

        b, s, u = (korisni(r) for r in (bufferi, stabla, upiti))
        dostupni = najbolji_iz(b + s + u)
        finalisti = [dostupni[0][0]] if dostupni else []
        putanja = u[0].varijanta if u else "buffer"
        koristi_bafer = bool(b) and putanja != "fused"
        if sum((koristi_bafer, bool(s), bool(u))) >= 2:
            stablo = s[0].stablo if s else "default"
            bafer = b[0] if koristi_bafer else REFERENCA
            spoj = Postavke("kombinovano", putanja, stablo, bafer.kapacitet, bafer.rast)
            if (putanja, stablo, bafer.kapacitet, bafer.rast) != (
                finalisti[0].varijanta, finalisti[0].stablo,
                finalisti[0].kapacitet, finalisti[0].rast,
            ):
                if korisni(najbolji_iz([spoj])):
                    finalisti.append(spoj)
        if len(finalisti) == 1 and len(dostupni) > 1:
            finalisti.append(dostupni[1][0])
        ocjene = []
        for kandidat in finalisti:
            print(f"Finale: {grupe} gr., {kandidat.naziv}", file=sys.stderr, flush=True)
            try:
                razlog = self.provjeri_finalistu(kandidat, grupe)
            except (RuntimeError, subprocess.TimeoutExpired) as greska:
                razlog = str(greska)
            ocjene.append(dict(kandidat=asdict(kandidat), odbijen=razlog))
        dozvoljeni = [
            Postavke(**ocjena["kandidat"]) for ocjena in ocjene if ocjena["odbijen"] is None
        ]
        if len(dozvoljeni) > 1:
            rank = {
                p: self.poredi("odabir", p, GLAVNI, grupe)[0]["kandidat_ms"]
                for p in dozvoljeni
            }
            dozvoljeni.sort(key=rank.get)
        for kandidat in [*dozvoljeni, REFERENCA]:
            print(f"Puna provjera: {grupe} gr., {kandidat.naziv}", file=sys.stderr, flush=True)
            try:
                for ulaz in ULAZI:
                    self.provjeri(kandidat, ulaz, grupe)
                self.provjeri(kandidat, GLAVNI, grupe, 43)
            except (RuntimeError, subprocess.TimeoutExpired) as greska:
                if kandidat == REFERENCA:
                    raise
                ocjene.append(dict(kandidat=asdict(kandidat), odbijen=f"Puna provjera: {greska}"))
                continue
            return kandidat, ocjene
        raise RuntimeError("Referentni program nije prošao punu provjeru.")


def format_blok(naslov, p, ulaz, grupe, redovi, provjera, referenca_ms):
    med = {k: median(r[k] for r in redovi) for k in FAZE}
    m = ulaz.m * grupe
    po_upitu = f"{1000 * med['query_ms'] / m:.2f} us" if m else "nije primjenjivo"
    qps = f"{1000 * m / med['query_ms']:.0f}" if m and med["query_ms"] > 0 else "nije primjenjivo"
    ubrzanje = referenca_ms / med["total_ms"]
    postavke = f"{p.varijanta}, stablo={p.stablo}"
    if p.varijanta != "fused":
        postavke += f", početni bafer={p.kapacitet}, rast={p.rast}x"
    faze = [
        f"Priprema podataka:            {med['prep_ms']:.2f} ms",
        f"Izgradnja stabla:             {med['build_ms']:.2f} ms",
        f"Prva grupa upita:             {med['first_ms']:.2f} ms",
    ]
    if grupe > 1:
        faze.append(f"Ostale grupe upita:           {med['remaining_ms']:.2f} ms")
    return "\n".join([
        f"==================== PSI — {naslov} ====================",
        f"Verzija:                     {p.naziv}",
        f"Postavke:                    {postavke}",
        f"Tačaka / upita po grupi:     {ulaz.n} / {ulaz.m}",
        f"Grupa upita / izgradnji:     {grupe} / {redovi[0]['builds']}",
        f"Raspodjela / širina / seed:  {ulaz.raspodjela} / {ulaz.sirina} / {redovi[0]['seed']}",
        "Broj niti:                   1",
        "",
        f"-------------------- VRIJEME (medijan od {len(redovi)}) --------------------",
        *faze,
        f"Svi upiti:                    {med['query_ms']:.2f} ms",
        f"Ukupno (direktno izmjereno): {med['total_ms']:.2f} ms",
        f"Vrijeme po upitu:             {po_upitu}",
        f"QPS (upita u sekundi):        {qps}",
        f"Ubrzanje ukupnog vremena:    {ubrzanje:.2f}x prema psi_seq_opt za isti scenarij",
        "",
        "-------------------- PROVJERA --------------------",
        f"Pronađenih tačaka:            {provjera['hits']}",
        f"Kontrolni zbir:               {provjera['checksum']}",
        f"OK: svih {m} upita daje iste ID-jeve kao brute-force.",
    ])


def demonstracija(studija, pobjednici, *, iz_studije=False):
    blokovi = []
    for grupe, naslov in [(1, "PRVI PROLAZ"), (7, "SEDAM GRUPA")]:
        kandidat = pobjednici[grupe]
        provjera_ref = studija.provjeri(REFERENCA, GLAVNI, grupe)
        if iz_studije and kandidat != REFERENCA:
            lijevi, desni = studija.glavni_uzorci[kandidat, grupe]
            provjera_kandidat = studija.provjeri(kandidat, GLAVNI, grupe)
        elif kandidat == REFERENCA:
            lijevi = [studija.uzorak("demo", REFERENCA, GLAVNI, grupe, par=i) for i in range(1, 6)]
            desni = []
        else:
            provjera_kandidat = studija.provjeri(kandidat, GLAVNI, grupe)
            _, lijevi, desni = studija.poredi("demo", kandidat, GLAVNI, grupe)
        ref_ms = median(r["total_ms"] for r in lijevi)
        blokovi.append(format_blok(f"{naslov} / REFERENCA", REFERENCA, GLAVNI, grupe, lijevi, provjera_ref, ref_ms))
        if desni:
            blokovi.append(format_blok(f"{naslov} / POBJEDNIK STUDIJE", kandidat, GLAVNI, grupe, desni,
                                       provjera_kandidat, ref_ms))
        else:
            blokovi.append(f"Za {naslov.lower()} postojeći psi_seq_opt ostaje pobjednik prema kriterijima studije.")
        if grupe > 1:
            provjera_gradnje = studija.provjeri(PONOVNA_GRADNJA, GLAVNI, grupe)
            if iz_studije:
                ref, kontrola = studija.glavni_uzorci[PONOVNA_GRADNJA, grupe]
            else:
                _, ref, kontrola = studija.poredi("demo_reuse", PONOVNA_GRADNJA, GLAVNI, grupe)
            reuse_ms = median(r["total_ms"] for r in ref)
            rebuild_ms = median(r["total_ms"] for r in kontrola)
            blokovi.append(format_blok("SEDAM GRUPA / KONTROLNA GRADNJA", PONOVNA_GRADNJA, GLAVNI,
                                       grupe, kontrola, provjera_gradnje, reuse_ms))
            blokovi.append(f"Zasebno kontrolno poređenje: jedna gradnja {reuse_ms:.2f} ms, "
                           f"sedam gradnji {rebuild_ms:.2f} ms. Isti upiti uz jednu gradnju završili su "
                           f"{rebuild_ms / reuse_ms:.2f}x brže. Vrijeme jedne gradnje ovdje dolazi iz "
                           "parova s kontrolnom gradnjom, pa se može razlikovati od gornjeg poređenja s pobjednikom.")
    tekst = "\n\n".join(blokovi) + "\n"
    (studija.izlaz / "demonstracija.txt").write_text(tekst, encoding="utf-8")
    print(tekst, end="")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("rezim", choices=("study", "demo"))
    parser.add_argument("--binary", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--study-dir", type=Path)
    args = parser.parse_args()
    if args.rezim == "demo" and not args.study_dir:
        parser.error("demo traži --study-dir s rezultatima prethodne studije.")
    binarni = args.binary.resolve(strict=True)
    args.out.mkdir(parents=True, exist_ok=False)
    hash_binarni = sha256(binarni.read_bytes()).hexdigest()
    meta = dict(
        timestamp=datetime.now(timezone.utc).isoformat(), binary_sha256=hash_binarni,
        uname=" ".join(os.uname()), gxx=subprocess.run(["g++-14", "--version"], text=True,
                                                       capture_output=True, check=True).stdout.splitlines()[0],
    )
    (args.out / "okruzenje.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
    with (args.out / "uzorci.csv").open("w", newline="", encoding="utf-8", buffering=1) as raw, \
         (args.out / "poredjenja.csv").open("w", newline="", encoding="utf-8", buffering=1) as summary:
        pocetak = ["faza", "scenarij", "kandidat", "par", "pozicija"]
        uzorci = csv.DictWriter(raw, [*pocetak, *POLJA, "rss_kib"])
        pregled = csv.DictWriter(summary, [
            "faza", "kandidat", "scenarij", "grupe", "seed", "referenca_ms", "kandidat_ms",
            "smanjenje", "pobjede", "parova", "ref_min", "ref_max",
            "kandidat_min", "kandidat_max", "rss_ref_kib", "rss_kandidat_kib",
        ])
        uzorci.writeheader()
        pregled.writeheader()
        s = Studija(binarni, args.out, uzorci, pregled)
        if args.rezim == "study":
            udjeli, avx2 = s.dijagnostika()
            simd = max(udjeli.values()) >= 0.10
            print(f"Dijagnostika filtera: {udjeli}. SIMD pokusi: {'da' if simd else 'ne'}.",
                  file=sys.stderr, flush=True)
            for ulaz in UZORCI_ZA_PROBU:
                s.uzorak("dijagnostika_bafera", REFERENCA, ulaz, 7, dijagnostika=True)
            s.provjeri(REFERENCA, PROBNI, 7)
            s.provjeri(PONOVNA_GRADNJA, PROBNI, 7)
            for ulaz in UZORCI_ZA_PROBU:
                s.poredi("ponovna_upotreba", PONOVNA_GRADNJA, ulaz, 7)
            pobjednici, odluke = {}, {}
            for grupe in (1, 7):
                print(f"Puna provjera reference: {grupe} gr.", file=sys.stderr, flush=True)
                for ulaz in ULAZI:
                    s.provjeri(REFERENCA, ulaz, grupe)
                s.provjeri(REFERENCA, GLAVNI, grupe, 43)
                pobjednici[grupe], odluke[grupe] = s.najbolji(grupe, simd, avx2)
            zapis = dict(
                schema=1, binary_sha256=hash_binarni, filter_share=udjeli, filter_probe=simd,
                winners={g: asdict(p) for g, p in pobjednici.items()}, finalists=odluke,
                screen_errors=[
                    dict(kandidat=asdict(p), grupe=g, razlog=greska)
                    for (p, g), greska in s.probne_greske.items()
                ],
            )
            demonstracija(s, pobjednici, iz_studije=True)
            (args.out / "odluka.json").write_text(json.dumps(zapis, indent=2) + "\n", encoding="utf-8")
            for grupe, p in pobjednici.items():
                print(f"{grupe} grupa: {p.naziv}", flush=True)
        else:
            studija = json.loads((args.study_dir / "odluka.json").read_text(encoding="utf-8"))
            if studija["schema"] != 1:
                raise RuntimeError("Nepoznat format prethodne studije.")
            if studija["binary_sha256"] != hash_binarni:
                print("Koristi se novi build s postavkama pobjednika iz sačuvane studije.", file=sys.stderr)
            demonstracija(s, {int(g): Postavke(**p) for g, p in studija["winners"].items()})
    print(f"Sačuvano u {args.out}", flush=True)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as greska:
        print(f"Greška: {greska}", file=sys.stderr)
        sys.exit(1)
