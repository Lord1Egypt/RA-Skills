"""Difference-image source localisation for a transit using SPOC 2-min TPFs.

Usage: python -I tpf_diff.py <out_dir> <tic> <P> <T0> <dur_h> <ra1,dec1,label1> <ra2,dec2,label2> [...]
Downloads TPFs for all SPOC sectors of <tic>, builds in-minus-out difference
images per transit, fits a 2-component Gaussian-PRF model at the Gaia positions
of the candidate host stars, and reports which star carries the flux deficit.
"""
import sys
import warnings
from pathlib import Path

warnings.filterwarnings("ignore")
import numpy as np
from astropy.io import fits
from astropy.wcs import WCS
from astroquery.mast import Observations
from scipy.optimize import least_squares
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
tic = int(sys.argv[2]); P, T0, dur = float(sys.argv[3]), float(sys.argv[4]), float(sys.argv[5]) / 24
stars = []
for s in sys.argv[6:]:
    ra, dec, lab = s.split(",")
    stars.append((float(ra), float(dec), lab))

import os
_local = os.environ.get("TPF_FILES")
if _local:
    tpfs = [dict(productFilename=Path(x).name, dataURI=None, _path=x) for x in _local.split(",")]
else:
    obs = Observations.query_criteria(obs_collection="TESS", target_name=str(tic), dataproduct_type="timeseries",
                                      provenance_name="SPOC")
    prods = Observations.get_product_list(obs)
    tpfs = [p for p in prods if str(p["productFilename"]).endswith("_tp.fits") and "fast" not in str(p["productFilename"])]
print(f"TIC {tic}: {len(tpfs)} TPFs")


def model(params, xx, yy, pos):
    sig, bkg = params[0], params[1]
    amps = params[2:]
    m = np.full_like(xx, bkg, dtype=float)
    for a, (px, py) in zip(amps, pos):
        m += a * np.exp(-((xx - px) ** 2 + (yy - py) ** 2) / (2 * sig ** 2))
    return m


results = []
for p in tpfs:
    dest = Path(p["_path"]) if isinstance(p, dict) and p.get("_path") else out / str(p["productFilename"])
    if not dest.exists():
        Observations.download_file(p["dataURI"], local_path=str(dest))
    with fits.open(dest, memmap=False) as h:
        d = h[1].data
        t = np.array(d["TIME"], float); fl = np.array(d["FLUX"], float); q = np.array(d["QUALITY"])
        w = WCS(h[2].header)
        sector = h[0].header["SECTOR"]
    ok = np.isfinite(t) & (q == 0) & np.all(np.isfinite(fl.reshape(len(t), -1)), axis=1)
    cad = float(np.median(np.diff(t[ok])))
    min_in = max(4, int(0.5 * dur * 0.7 / cad)); min_out = max(10, int(0.5 * 1.0 / cad))
    t, fl = t[ok], fl[ok]
    ny, nx = fl.shape[1:]
    yy, xx = np.mgrid[0:ny, 0:nx].astype(float)
    pos = [w.all_world2pix([[ra, dec]], 0)[0] for ra, dec, _ in stars]
    n0 = int(np.floor((t.min() - T0) / P)); n1 = int(np.ceil((t.max() - T0) / P))
    for n in range(n0, n1 + 1):
        tc = T0 + n * P
        inn = np.abs(t - tc) < dur * 0.35
        oot = (np.abs(t - tc) > dur * 0.75) & (np.abs(t - tc) < dur * 0.75 + 0.5)
        if inn.sum() < min_in or oot.sum() < min_out:
            continue
        img_oot = np.median(fl[oot], axis=0)
        diff = img_oot - np.median(fl[inn], axis=0)       # positive where flux was lost
        # empirical noise: same in/out windows at random epochs far from any transit
        rng = np.random.default_rng(sector * 1000 + n)
        fakes = []
        phase = ((t - T0) / P + 0.5) % 1 - 0.5
        far = np.abs(phase * P) > dur + 0.6
        cand = t[far]
        for tf in rng.choice(cand, size=min(300, len(cand)), replace=False):
            fi = np.abs(t - tf) < dur * 0.35
            fo = (np.abs(t - tf) > dur * 0.75) & (np.abs(t - tf) < dur * 0.75 + 0.5)
            if fi.sum() < 0.8 * inn.sum() or fo.sum() < 0.7 * oot.sum():
                continue
            if np.any(np.abs(((t[fi | fo] - T0) / P + 0.5) % 1 - 0.5) * P < dur):
                continue
            fakes.append(np.median(fl[fo], axis=0) - np.median(fl[fi], axis=0))
        fakes = np.array(fakes)
        noise = np.maximum(np.std(fakes, axis=0), 1e-3)
        fake_tot = []
        # PRF width from out-of-transit image
        p0 = [0.8, np.percentile(img_oot, 10)] + [img_oot.max()] * len(pos)
        r_oot = least_squares(lambda x: ((model(x, xx, yy, pos) - img_oot) / np.sqrt(np.abs(img_oot) + 10)).ravel(),
                              p0, bounds=([0.3, -np.inf] + [0] * len(pos), [3, np.inf] + [np.inf] * len(pos)))
        sig = r_oot.x[0]
        # fit difference image with fixed sigma: one-star models and joint
        chi = {}
        for k, (_, _, lab) in enumerate(stars):
            def res1(x, k=k):
                amps = [0.0] * len(pos); amps[k] = x[1]
                return ((model([sig, x[0]] + amps, xx, yy, pos) - diff) / noise).ravel()
            r1 = least_squares(res1, [0.0, diff.max()])
            chi[lab] = (np.sum(r1.fun ** 2), r1.x[1])
        # flux-weighted centroid of difference image vs star positions (within 2 px of target)
        cx, cy = np.mean([pp[0] for pp in pos]), np.mean([pp[1] for pp in pos])
        m = ((xx - cx) ** 2 + (yy - cy) ** 2 < 2.5 ** 2) & (diff > 0)
        dcx = np.sum(diff[m] * xx[m]) / np.sum(diff[m]); dcy = np.sum(diff[m] * yy[m]) / np.sum(diff[m])
        snr = np.sum(diff[m]) / np.sqrt(np.sum(noise[m] ** 2))
        results.append(dict(sector=sector, n=n, chi=chi, centroid=(dcx, dcy), pos=pos, snr=snr,
                            diff=diff, oot=img_oot, noise=noise, sig=sig, xx=xx, yy=yy, nfake=len(fakes), wcs=w))
        labs = [s[2] for s in stars]
        print(f"  S{sector} n={n:3d} diffSNR={snr:5.1f} sigPRF={sig:.2f}px  " +
              "  ".join(f"chi2[{l}]={chi[l][0]:8.1f}" for l in labs) +
              f"   Δchi2({labs[0]}-{labs[1]})={chi[labs[0]][0]-chi[labs[1]][0]:+.1f}")

labs = [s[2] for s in stars]
# stacked joint fit across transits: each star amplitude free, shared across transits (per-transit scaling 1)
def stacked_res(x, which):
    out_r = []
    for r in results:
        amps = [0.0] * len(r["pos"])
        if which is None:
            amps = list(x[1:1 + len(r["pos"])])
        else:
            amps[which] = x[1]
        m = model([r["sig"], x[0]] + amps, r["xx"], r["yy"], r["pos"])
        out_r.append(((m - r["diff"]) / r["noise"]).ravel())
    return np.concatenate(out_r)
st = {}
for k, l in enumerate(labs):
    rr = least_squares(lambda x: stacked_res(x, k), [0.0, 100.0])
    st[l] = (np.sum(rr.fun ** 2), rr.x[1])
rj = least_squares(lambda x: stacked_res(x, None), [0.0] + [50.0] * len(labs))
nullchi = np.sum(stacked_res([0.0, 0.0], 0) ** 2)
npix = sum(r["diff"].size for r in results)
print(f"STACKED ({len(results)} transits, {npix} pix): null chi2={nullchi:.1f}; " +
      "; ".join(f"only {l}: chi2={st[l][0]:.1f} amp={st[l][1]:.1f}" for l in labs) +
      f"; joint amps={np.round(rj.x[1:],1)} chi2={np.sum(rj.fun**2):.1f}")
print(f"  Δchi2 ({labs[0]} only - {labs[1]} only) = {st[labs[0]][0]-st[labs[1]][0]:+.1f}  (negative favours {labs[0]}; |Δ|>9 ≈ 3σ)")
tot = {l: sum(r["chi"][l][0] for r in results) for l in labs}
print("TOTAL chi2:", {l: round(v, 1) for l, v in tot.items()}, " Δchi2 =", round(tot[labs[0]] - tot[labs[1]], 1),
      "(negative favours", labs[0], ")")
# centroid offsets in arcsec relative to each star (21 arcsec/px)
for k, l in enumerate(labs):
    offs = np.array([np.hypot(r["centroid"][0] - r["pos"][k][0], r["centroid"][1] - r["pos"][k][1]) for r in results]) * 21
    print(f"  diff-centroid offset from {l}: mean {offs.mean():.1f}\" (per transit {np.round(offs,1)})")

if results:
    r = max(results, key=lambda r: r["snr"])
    fig, ax = plt.subplots(1, 2, figsize=(9, 4))
    for a, img, ttl in ((ax[0], r["oot"], "out-of-transit"), (ax[1], r["diff"], f"difference S{r['sector']} n={r['n']}")):
        a.imshow(img, origin="lower", cmap="viridis"); a.set_title(ttl, fontsize=9)
        for (px, py), (_, _, lab), c in zip(r["pos"], stars, ["r", "w", "c", "m"]):
            a.plot(px, py, "x", color=c, ms=9, mew=2); a.text(px + 0.3, py + 0.3, lab, color=c, fontsize=8)
        a.plot(*r["centroid"], "+", color="orange", ms=12, mew=2)
    fig.tight_layout(); fig.savefig(out / f"diffimg_{tic}.png", dpi=80)

# free-position single-source fit on all transits jointly, parametrised on the sky
ra0, dec0 = stars[0][0], stars[0][1]
cosd = np.cos(np.radians(dec0))
def sky2pix(r, dra_as, ddec_as):
    return r["wcs"].all_world2pix([[ra0 + dra_as / 3600 / cosd, dec0 + ddec_as / 3600]], 0)[0]
def free_res(x):
    out_r = []
    for r in results:
        px, py = sky2pix(r, x[1], x[2])
        m = x[0] + x[3] * np.exp(-((r["xx"] - px) ** 2 + (r["yy"] - py) ** 2) / (2 * r["sig"] ** 2))
        out_r.append(((m - r["diff"]) / r["noise"]).ravel())
    return np.concatenate(out_r)
best = None
for g in [(0, 0), (10, 10), (-10, 10), (10, -10), (-10, -10)]:
    rf = least_squares(free_res, [0.0, g[0], g[1], 2.0], x_scale=[1, 5, 5, 1])
    if best is None or rf.cost < best.cost:
        best = rf
rf = best
J = rf.jac; covm = np.linalg.inv(J.T @ J) * (np.sum(rf.fun ** 2) / (len(rf.fun) - 4))
ex, ey = np.sqrt(covm[1, 1]), np.sqrt(covm[2, 2])
dra, ddec = rf.x[1], rf.x[2]
print(f"FREE-POSITION source rel. to {labs[0]}: dRA*cosδ={dra:+.1f}±{ex:.1f}\", dDec={ddec:+.1f}±{ey:.1f}\"; chi2={np.sum(rf.fun**2):.1f}")
for ra, dec, l in stars:
    sx = (ra - ra0) * 3600 * cosd; sy = (dec - dec0) * 3600
    print(f"  distance to {l}: {np.hypot(dra - sx, ddec - sy):.1f}\" ({np.hypot((dra - sx) / ex, (ddec - sy) / ey):.1f} sigma)")
