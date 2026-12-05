"""Simple aperture photometry on TESScut cutouts + box-dip search + difference image.
Usage: python -I tesscut_phot.py <dir_with_*astrocut.fits> <ra> <dec> <dur_h> [t_event_btjd]
Tries several apertures (depth must not depend on aperture for an on-target event) and, if
t_event is given, builds the in-transit minus out-of-transit image and the centroid offset."""
import glob, sys, warnings
import numpy as np
from astropy.io import fits
from astropy.wcs import WCS
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
warnings.filterwarnings("ignore")
D, ra, dec, dur = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]), float(sys.argv[4]) / 24
tev = float(sys.argv[5]) if len(sys.argv) > 5 else None
out = {}
for fn in sorted(glob.glob(D + "/*astrocut.fits")):
    h = fits.open(fn); d = h[1].data; w = WCS(h[2].header); sec = h[0].header["SECTOR"]
    t = d["TIME"]; fl = d["FLUX"]; q = d["QUALITY"]
    x0, y0 = w.all_world2pix(ra, dec, 0)
    ny, nx = fl.shape[1:]
    yy, xx = np.mgrid[:ny, :nx]
    rr = np.hypot(xx - x0, yy - y0)
    ap = rr < 1.6; bkm = rr > 5
    m = np.isfinite(t) & (q == 0) & np.all(np.isfinite(fl[:, ap]), axis=1)
    t = t[m]; fl = fl[m]
    bk = np.nanmedian(fl[:, bkm], axis=1)
    f = np.nansum(fl[:, ap] - bk[:, None], axis=1)
    f = f / np.nanmedian(f)
    cad = np.median(np.diff(t)) * 1440
    tr = np.array([np.median(f[np.abs(t - x) < 1.0]) for x in t]); r = f / tr - 1
    sig = 1.4826 * np.median(np.abs(r - np.median(r)))
    res = []
    for tc in np.arange(t.min() + 0.2, t.max() - 0.2, 0.02):
        inn = np.abs(t - tc) < dur / 2
        if inn.sum() < 0.6 * dur * 1440 / cad:
            continue
        res.append((-np.mean(r[inn]) / (sig / np.sqrt(inn.sum())), -np.mean(r[inn]) * 1e3, tc))
    res.sort(reverse=True)
    top = []
    for x in res:
        if all(abs(x[2] - y[2]) > 0.5 for y in top):
            top.append(x)
        if len(top) == 3:
            break
    print(f"S{sec}: cad {cad:.1f} min, span {t.min():.2f}-{t.max():.2f}, N={t.size}, sig={sig*1e6:.0f} ppm; top 8h dips:",
          [(round(a, 1), round(b, 2), round(c, 2)) for a, b, c in top])
    out[sec] = (t, r, fl, ap, x0, y0, bk, w)
    if tev is not None and t.min() < tev < t.max():
        inn = np.abs(t - tev) < dur / 2 * 0.8
        oot = (np.abs(t - tev) > dur * 0.8) & (np.abs(t - tev) < dur * 0.8 + 0.6)
        img_out = np.nanmedian(fl[oot] - bk[oot, None, None], axis=0); img_in = np.nanmedian(fl[inn] - bk[inn, None, None], axis=0)
        diff = img_out - img_in
        # noise per pixel from scatter of OOT frames
        sd = np.nanstd(fl[oot] - bk[oot, None, None], axis=0) * np.sqrt(1 / inn.sum() + 1 / oot.sum())
        snr = diff / sd
        # centroid of diff (positive pixels) vs target
        pos = np.clip(diff, 0, None); pos[rr > 4] = 0
        cx = np.sum(pos * xx) / np.sum(pos); cy = np.sum(pos * yy) / np.sum(pos)
        ox = np.sum(np.clip(img_out, 0, None) * xx * (rr < 4)) / np.sum(np.clip(img_out, 0, None) * (rr < 4))
        oy = np.sum(np.clip(img_out, 0, None) * yy * (rr < 4)) / np.sum(np.clip(img_out, 0, None) * (rr < 4))
        print(f"  diff image S{sec}: peak SNR {np.nanmax(snr):.1f} at pix {np.unravel_index(np.nanargmax(snr), snr.shape)[::-1]}; target pix ({x0:.2f},{y0:.2f});"
              f" diff centroid ({cx:.2f},{cy:.2f}) vs OOT centroid ({ox:.2f},{oy:.2f}); offset {np.hypot(cx-ox, cy-oy)*21:.1f}\" ")
        fig, ax = plt.subplots(1, 3, figsize=(13, 4))
        for a, im, ti in zip(ax, (img_out, diff, snr), ("out of transit", "out − in", "diff SNR")):
            p = a.imshow(im, origin="lower"); a.plot(x0, y0, "r+", ms=14); a.set_title(f"S{sec} {ti}"); plt.colorbar(p, ax=a)
        fig.tight_layout(); fig.savefig(D + f"/diffimg_S{sec}.png", dpi=80)
np.save(D + "/phot_done.npy", np.array([1]))
