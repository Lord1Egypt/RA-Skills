"""Triage a QLP run (qlp_hunt.py output) into candidate lanes.

Usage: python -I qlp_rank.py <results.jsonl> <out_dir>
Lanes: single (single transit), dipper (>=3 non-periodic dips), asym (asymmetric dip),
long (dip > 0.8 d). Filters: known catalogs (TOI/CTOI/TCE/Prsa+22 EBs, read from
$ASTRO_HUNT_HOME/data/{toi,ctoi,tce_all,prsa22_full}.csv, see fetch_catalogs.py), systematic times per cam/ccd,
background/centroid flags, segment edges, giants.
"""
from __future__ import annotations

import csv
import os
import json
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

ROOT = Path(os.environ.get("ASTRO_HUNT_HOME", ".")).resolve()  # workspace with data/ results/ reports/


def tic_set(path, cols=("TIC ID", "ticid", "TIC", "tic_id")):
    s = set()
    if not Path(path).exists():
        return s
    with open(path, newline="", encoding="utf-8", errors="ignore") as fh:
        rd = csv.DictReader(fh)
        col = next((c for c in rd.fieldnames if c in cols), None)
        for row in rd:
            try:
                s.add(int(float(row[col])))
            except (TypeError, ValueError, KeyError):
                pass
    return s


def ok_aux(e, lim=3.0):
    for k in ("bkg_sig", "c1_sig", "c2_sig"):
        v = e.get(k)
        if v is not None and abs(v) > lim:
            return False
    return True


def periodic(times, tol=0.03):
    ts = np.sort(np.asarray(times))
    if ts.size < 3:
        return False
    d = np.diff(ts)
    p = d.min()
    if p <= 0.05:
        return True
    k = d / p
    return bool(np.all(np.abs(k - np.round(k)) < tol * np.maximum(k, 1)))


def main():
    res, out = Path(sys.argv[1]), Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    d = ROOT / "data"
    known = {"T": tic_set(d / "toi.csv"), "C": tic_set(d / "ctoi.csv"), "E": tic_set(d / "tce_all.csv"),
             "P": tic_set(d / "prsa22_full.csv")}
    rows = []
    for line in open(res):
        try:
            j = json.loads(line)
        except json.JSONDecodeError:
            continue
        if j.get("status") == "ok":
            rows.append(j)
    print("stars ok:", len(rows))

    # event density per cam/ccd on a 0.05 d grid -> systematic times
    dens = defaultdict(lambda: defaultdict(int))
    nstar = defaultdict(int)
    for j in rows:
        key = (j.get("cam"), j.get("ccd"))
        nstar[key] += 1
        ts = {round(e["t"] / 0.05) for e in j.get("events", []) if e.get("snr_red", 0) >= 6}
        ts |= {round(e["t"] / 0.05) for e in j.get("rz_events", [])}
        for b in ts:
            dens[key][b] += 1
    sysbad = {}
    for key, dd in dens.items():
        vals = np.array(list(dd.values()))
        thr = max(5, np.median(vals) * 4, 0.004 * nstar[key])
        sysbad[key] = {b for b, v in dd.items() if v >= thr}
    bad_frac = {k: len(v) for k, v in sysbad.items()}
    print("systematic bins per cam/ccd:", dict(sorted(bad_frac.items(), key=lambda x: str(x[0]))))

    def is_sys(j, t):
        b = round(t / 0.05)
        s = sysbad.get((j.get("cam"), j.get("ccd")), set())
        return any(x in s for x in (b - 1, b, b + 1))

    def flag(tic):
        return "".join(k for k, v in known.items() if tic in v)

    def dwarf(j):
        r = j.get("rad")
        return r is None or r < 2.2

    lanes = defaultdict(list)
    for j in rows:
        sb = j.get("sig_bin") or 1
        tic = j["tic"]
        base = dict(tic=tic, tmag=j.get("tmag"), teff=j.get("teff"), rad=j.get("rad"), cam=j.get("cam"),
                    ccd=j.get("ccd"), sig_ppm=round(sb * 1e6), bls_P=j.get("bls_P"), bls_snr=j.get("bls_snr"),
                    known=flag(tic))
        # --- single transit-like ---
        good = [e for e in j.get("events", []) if e.get("snr_red", 0) >= 8 and 2 <= e.get("dur_h", 0) <= 12
                and e.get("frac_low", 0) >= 0.6 and ok_aux(e) and e.get("edge_d", 0) > 0.5
                and 3 * sb < e.get("depth", 0) < 0.08 and not is_sys(j, e["t"])]
        if good and dwarf(j) and (j.get("bls_snr") or 0) < 15:
            e = max(good, key=lambda e: e["snr_red"])
            lanes["single"].append({**base, "t": e["t"], "dur_h": e["dur_h"], "depth": e["depth"],
                                    "snr": e["snr_red"], "n_ev": len(good)})
        # --- dippers: >=3 clean non-periodic dips with varying depth ---
        rz = [e for e in j.get("rz_events", []) if ok_aux(e) and e.get("edge_d", 0) > 0.3 and not e.get("gap")
              and not is_sys(j, e["t"]) and e.get("snr", 0) >= 8]
        if len(rz) >= 3:
            ts = [e["t"] for e in rz]
            dep = np.array([e["depth"] for e in rz])
            if not periodic(ts) and dep.std() / dep.mean() > 0.3 and dep.max() > 5 * sb:
                lanes["dipper"].append({**base, "n": len(rz), "times": sorted(round(x, 3) for x in ts),
                                        "max_depth": float(dep.max()), "cv": float(dep.std() / dep.mean()),
                                        "score": float(np.sum([e["snr"] for e in rz]))})
        # --- asymmetric deep dips ---
        for e in rz:
            if abs(e.get("asym", 0)) > 1.0 and e["depth"] > 0.005 and e["depth"] > 6 * sb and e.get("dur_d", 0) > 0.1:
                lanes["asym"].append({**base, "t": e["t"], "depth": e["depth"], "dur_d": e["dur_d"],
                                      "asym": e["asym"], "snr": e["snr"]})
        # --- long dips ---
        for e in j.get("rz_long", []):
            if ok_aux(e) and e.get("edge_d", 0) > 0.8 and e["depth"] > 6 * sb and not is_sys(j, e["t"]):
                lanes["long"].append({**base, "t": e["t"], "depth": e["depth"], "dur_d": e["dur_d"]})

    keys = {"single": "snr", "dipper": "score", "asym": "snr", "long": "depth"}
    for lane, lst in lanes.items():
        lst.sort(key=lambda r: -(r.get(keys[lane]) or 0))
        new = [r for r in lst if not r["known"]]
        json.dump(lst, open(out / f"rank_{lane}.json", "w"), indent=0, default=float)
        print(f"\n== {lane}: {len(lst)} (uncatalogued {len(new)})")
        for r in new[:25]:
            print({k: (round(v, 4) if isinstance(v, float) else v) for k, v in r.items()
                   if k not in ("cam", "ccd")})


if __name__ == "__main__":
    main()
