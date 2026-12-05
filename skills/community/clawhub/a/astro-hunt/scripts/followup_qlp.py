"""Multi-sector follow-up of a (single-event) candidate.
Usage: python -I followup_qlp.py <lc_dir> <tic> <t1[,t2]> <dur_h> <depth>
Loads every light curve for <tic> found in <lc_dir> (SPOC 2-min > TESS-SPOC > QLP, best product per
sector), detrends with a 1-d sliding median masking the events, box-searches each sector for
dips of the given duration, and tests periods P = (t2 - t1)/n against the coverage."""
import glob, sys, warnings
from pathlib import Path
import numpy as np
from astropy.io import fits
warnings.filterwarnings("ignore")
sys.path.insert(0, str(Path(__file__).resolve().parent))
import hunt as H  # noqa: E402

lc_dir = Path(sys.argv[1])
tic = int(sys.argv[2]); tev = [float(x) for x in sys.argv[3].split(",")]; dur = float(sys.argv[4]) / 24; dep0 = float(sys.argv[5])
files = sorted(str(p) for p in lc_dir.rglob("*.fits") if f"{tic:016d}" in p.name)  # SPOC/TESS-SPOC/QLP names use 16-digit TIC
bysec = {}
for fn in files:
    h = fits.open(fn); hd = h[0].header; d = h[1].data; names = d.columns.names
    sec = hd.get("SECTOR")
    if "PDCSAP_FLUX" in names:
        f = d["PDCSAP_FLUX"]; kind = "spoc2m" if "tess20" in fn else "tess-spoc"
        rank = 0 if kind == "spoc2m" else 1
    else:
        f = d["SYS_RM_FLUX"] if "SYS_RM_FLUX" in names else d["KSPSAP_FLUX"]; kind = "qlp"; rank = 2
    t = np.array(d["TIME"], float); f = np.array(f, float); q = np.array(d["QUALITY"])
    m = np.isfinite(t) & np.isfinite(f) & (q == 0) & (f > 0)
    if m.sum() < 200:
        continue
    if sec not in bysec or rank < bysec[sec][0]:
        bysec[sec] = (rank, kind, t[m], f[m] / np.nanmedian(f[m]))
T, R, S = [], [], []
print(f"TIC {tic}: sectors", {s: v[1] for s, v in sorted(bysec.items())})
for sec, (rank, kind, t, f) in sorted(bysec.items()):
    cad = np.nanmedian(np.diff(t)) * 1440
    if cad < 9:
        (tb, fb), nb = H.bin_series(t, [f], t[0])
    else:
        tb, fb = t, f
    trend, seg = H.detrend(tb, fb)
    r = fb / trend - 1
    sig = 1.4826 * np.nanmedian(np.abs(r - np.nanmedian(r)))
    evs = H.box_search(tb, r, seg, sig)
    top = sorted([e for e in evs if e["dur_h"] >= 2], key=lambda e: -e["snr_red"])[:3]
    print(f" S{sec:>3} {kind:9s} n={tb.size} sig10m={sig*1e6:.0f}ppm span {tb.min():.1f}-{tb.max():.1f} | top dips: " +
          "; ".join(f"t={e['t']:.2f} {e['dur_h']}h d={e['depth']*1e3:.2f}ppt snr={e['snr_red']:.1f}" for e in top))
    T.append(tb); R.append(r); S.append(np.full(tb.size, sig))
t = np.concatenate(T); r = np.concatenate(R); s = np.concatenate(S)
ok = np.isfinite(r); t, r, s = t[ok], r[ok], s[ok]
t0 = tev[0]
cands = []
if len(tev) > 1:
    dT = tev[1] - tev[0]
    for n in range(1, 40):
        P = dT / n
        if P < 0.8:
            break
        cands.append(P)
else:
    cands = list(np.arange(1.0, 400, 0.01))
res = []
for P in cands:
    ph = ((t - t0) / P + 0.5) % 1 - 0.5
    inn = np.abs(ph * P) < dur / 2
    if inn.sum() < 3:
        res.append((P, np.nan, 0, 0)); continue
    w = 1 / s[inn] ** 2
    d = -np.sum(r[inn] * w) / np.sum(w); e = 1 / np.sqrt(np.sum(w))
    ncyc = len(np.unique(np.round((t[inn] - t0) / P)))
    res.append((P, d / e, d, ncyc))
res = np.array(res, float)
if len(tev) > 1:
    print(" period aliases P = Δ/n (depth SNR, depth ppt, # transits covered):")
    for P, z, d, n in res:
        flag = "  <== inconsistente" if np.isfinite(z) and d < 0.5 * dep0 and n > len(tev) else ""
        print(f"   P={P:8.4f} snr={z:6.1f} depth={d*1e3:6.2f} ppt n_tr={int(n)}{flag}")
else:
    # single: list periods excluded (an in-transit window covered with depth < 0.3*dep0)
    good = res[np.isfinite(res[:, 1])]
    allowed = good[(good[:, 2] > 0.5 * dep0) | (good[:, 3] <= 1)]
    print(f" single: periods 1-400 d still allowed (no missed transit in coverage): {len(allowed)}/{len(good)} of grid;"
          f" minimum allowed P {allowed[:,0].min() if len(allowed) else np.nan:.2f} d")
    # coarse summary in ranges
    for lo, hi in ((1, 10), (10, 30), (30, 60), (60, 100), (100, 200), (200, 400)):
        g = good[(good[:, 0] >= lo) & (good[:, 0] < hi)]
        a = allowed[(allowed[:, 0] >= lo) & (allowed[:, 0] < hi)]
        print(f"   {lo:>3}-{hi:<3} d: permitido {100*len(a)/max(len(g),1):5.1f}%")
