"""Relaxed single-event selection (SNR 7-10 regime) for archival repeat search.
Usage: python -I relaxed.py <results_dir> <toi.csv> <tce.csv> [out.csv]
Reuses vet.py cuts (common-mode, centroid, background, edge) but lowers SNR threshold."""
import sys, csv, json, runpy
from pathlib import Path
import numpy as np
res = Path(sys.argv[1]); outp = Path(sys.argv[4]) if len(sys.argv) > 4 else res / "vet" / "relaxed.csv"
# run vet.py module-level code to get its state (ok, toi_tics, tce, in_bad, matches_tce) without re-plotting
src = open(Path(__file__).with_name("vet.py")).read().split("single, multi, periodic = [], [], []")[0]
g = {"__name__": "relaxed_vet"}
sys.argv = [sys.argv[0], str(res), sys.argv[2], sys.argv[3]]
exec(compile(src, "vet_head", "exec"), g)
ok, toi_tics, tce, in_bad, matches_tce = g["ok"], g["toi_tics"], g["tce"], g["in_bad"], g["matches_tce"]
prev = set()
for f in ("single.csv", "multi.csv"):
    p = res / "vet" / f
    if p.exists(): prev |= {int(r["tic"]) for r in csv.DictReader(open(p))}
rows = []
for r in ok:
    if r["tic"] in prev or toi_tics.get(r["tic"]): continue
    if (r.get("crowd") or 0) < 0.7: continue
    if r.get("rad") not in (None, "") and r["rad"] and r["rad"] > 3: continue
    if r.get("tmag") is None or r["tmag"] > 13.5 or r["tmag"] < 6.5: continue
    evs = [e for e in r["events"] if not in_bad(r["cam"], e["t"])]
    clean = [e for e in evs if e.get("edge_d", 0) > 0.25 and abs(e.get("bkg_sig", 99)) < 3
             and max(abs(e.get("c1_sig", 99)), abs(e.get("c2_sig", 99))) < 3 and e.get("frac_low", 0) > 0.6
             and e["dur_h"] >= 1.5 and e["depth"] < 0.03]
    cand = [e for e in clean if e["snr_red"] >= 7 and e["snr_white"] >= 7]
    if len(cand) != 1: continue
    e = cand[0]
    others = sorted([x["snr_red"] for x in r["events"] if abs(x["t"] - e["t"]) > 0.3], reverse=True)
    ratio = e["snr_red"] / max(others[0], 1) if others else 99
    if ratio < 1.5 or matches_tce(r["tic"], e["t"]): continue
    rows.append(dict(tic=r["tic"], tmag=round(r["tmag"], 2), teff=r["teff"], rad=r["rad"], ra=r["ra"], dec=r["dec"],
                     cam=r["cam"], ccd=r["ccd"], crowd=round(r["crowd"], 3), t=round(e["t"], 4), dur_h=e["dur_h"],
                     depth_ppm=round(e["depth"] * 1e6), snr_red=round(e["snr_red"], 1), snr_white=round(e["snr_white"], 1),
                     ratio=round(ratio, 2), n_tce=len(tce.get(r["tic"], []))))
rows.sort(key=lambda d: -d["snr_red"])
with open(outp, "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
print("relaxed candidates:", len(rows), "->", outp)
for d in rows[:60]: print(d["tic"], d["tmag"], d["teff"], d["rad"], d["t"], d["dur_h"], d["depth_ppm"], d["snr_red"], d["snr_white"], d["ratio"])
