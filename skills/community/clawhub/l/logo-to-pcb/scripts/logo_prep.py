"""Turn a logo image into clean, fab-safe art masks.

- loads PNG/JPG/etc (SVG via cairosvg if installed)
- finds the logo (foreground) whatever the polarity: transparent background, dark on light,
  light on dark, or colored on anything
- optionally splits it into two tones (wordmark -> white silkscreen, shapes -> exposed gold)
- scales to the board and removes features the fab cannot build (thin strokes, hairline gaps,
  specks), and reports what it changed so the user is warned."""
from __future__ import annotations

import os
import sys

import cv2
import numpy as np
from PIL import Image
from scipy import ndimage as ndi

PXMM = 25
MAX_SRC = 4000          # longest side used for detection (pixels)


class LogoError(Exception):
    pass


# ----------------------------------------------------------------- loading

def _svg_to_image(path: str) -> Image.Image:
    """SVG -> RGBA image. Order: cairosvg, then rsvg-convert / ImageMagick / Inkscape if installed."""
    import io
    import shutil
    import subprocess
    import tempfile
    err = ""
    if sys.platform == "darwin":      # Homebrew's Cairo is not on dyld's default path
        for d in ("/opt/homebrew/lib", "/usr/local/lib"):
            if os.path.isdir(d) and d not in os.environ.get("DYLD_FALLBACK_LIBRARY_PATH", ""):
                os.environ["DYLD_FALLBACK_LIBRARY_PATH"] = (os.environ.get("DYLD_FALLBACK_LIBRARY_PATH", "") + ":" + d).strip(":")
    try:
        import cairosvg  # type: ignore
        png = cairosvg.svg2png(url=path, output_width=3000, background_color=None)
        return Image.open(io.BytesIO(png))
    except Exception as e:      # ImportError, or OSError when the Cairo C library is missing
        err = str(e).splitlines()[0][:120]
    path = os.path.abspath(path)      # never starts with "-": it cannot be read as an option by the helper tools
    with tempfile.TemporaryDirectory() as td:
        out = os.path.join(td, "logo.png")
        cmds = []
        if shutil.which("rsvg-convert"):
            cmds.append(["rsvg-convert", "-w", "3000", "-o", out, path])
        if shutil.which("magick"):
            cmds.append(["magick", "-background", "none", "-density", "300", path, "-resize", "3000x", out])
        if shutil.which("inkscape"):
            cmds.append(["inkscape", path, "-w", "3000", "-o", out])
        for c in cmds:
            try:
                subprocess.run(c, check=True, capture_output=True, timeout=120)
                if os.path.isfile(out):
                    im = Image.open(out); im.load()
                    return im
            except Exception:
                continue
    raise LogoError("could not read the SVG (cairosvg: " + (err or "not installed") + "). Install it with "
                    "`pip install cairosvg` (on macOS also `brew install cairo`), or export the logo as a PNG "
                    "(transparent background, at least 1500 px wide) and pass that.")

def load_image(path: str):
    """Returns (rgb uint8 HxWx3, alpha float32 HxW in 0..1 or None)."""
    if not os.path.isfile(path):
        raise LogoError(f"file not found: {path}")
    ext = os.path.splitext(path)[1].lower()
    if ext in (".svg", ".svgz"):
        im = _svg_to_image(path)
    else:
        try:
            im = Image.open(path)
            im.load()
        except Exception as e:
            raise LogoError(f"could not open image ({e}). Use PNG, JPG or SVG.")
    if im.mode in ("P", "LA", "PA") or "transparency" in im.info:
        im = im.convert("RGBA")
    if im.mode == "RGBA":
        a = np.asarray(im.getchannel("A"), np.float32) / 255.0
        rgb = np.asarray(im.convert("RGB"), np.uint8)
    else:
        a = None
        rgb = np.asarray(im.convert("RGB"), np.uint8)
    h, w = rgb.shape[:2]
    s = MAX_SRC / max(h, w)
    if s < 1:
        rgb = cv2.resize(rgb, (int(w * s), int(h * s)), interpolation=cv2.INTER_AREA)
        if a is not None:
            a = cv2.resize(a, (int(w * s), int(h * s)), interpolation=cv2.INTER_AREA)
    return rgb, a


# ----------------------------------------------------------------- foreground
def _otsu(values_u8: np.ndarray) -> int:
    t, _ = cv2.threshold(values_u8.reshape(-1, 1), 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    return int(t)


def find_foreground(rgb, alpha, invert=False, threshold=None):
    """Returns (fg bool mask, info dict). Handles transparent, dark-on-light, light-on-dark, color."""
    h, w = rgb.shape[:2]
    gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
    info = {}
    has_alpha = alpha is not None and (alpha < 0.98).mean() > 0.01 and (alpha > 0.5).mean() > 0.003
    if has_alpha:
        fg = alpha > 0.5
        info["polarity"] = "transparent background"
    else:
        b = max(2, int(0.02 * min(h, w)))
        border = np.concatenate([rgb[:b].reshape(-1, 3), rgb[-b:].reshape(-1, 3),
                                 rgb[:, :b].reshape(-1, 3), rgb[:, -b:].reshape(-1, 3)])
        bg = np.median(border, axis=0)
        bg_lum = float(cv2.cvtColor(bg.reshape(1, 1, 3).astype(np.uint8), cv2.COLOR_RGB2GRAY)[0, 0])
        lab = cv2.cvtColor(rgb, cv2.COLOR_RGB2LAB).astype(np.float32)
        bg_lab = cv2.cvtColor(bg.reshape(1, 1, 3).astype(np.uint8), cv2.COLOR_RGB2LAB).astype(np.float32).reshape(3)
        border_lab = cv2.cvtColor(border.reshape(-1, 1, 3).astype(np.uint8), cv2.COLOR_RGB2LAB).astype(np.float32).reshape(-1, 3)
        border_spread = float(np.percentile(np.linalg.norm(border_lab - bg_lab, axis=1), 90))
        if threshold is not None:
            fg = (gray < threshold) if bg_lum >= 128 else (gray > threshold)
            info["polarity"] = f"manual threshold {threshold}"
        elif border_spread > 30:
            # busy border: no single background colour. Fall back to grayscale Otsu, logo = minority class.
            t = _otsu(gray)
            fg = gray > t
            if fg.mean() > 0.5:
                fg = ~fg
            info["polarity"] = "busy background (grayscale split)"
        else:
            d = np.linalg.norm(lab - bg_lab, axis=2)
            du8 = np.clip(d * (255.0 / max(d.max(), 1)), 0, 255).astype(np.uint8)
            t = _otsu(du8) * d.max() / 255.0
            # Otsu sits between the strongest tones; dim parts of a logo (dark green on black) would fall
            # below it. Take 40% of it, but never treat JPEG noise as logo.
            t = max(0.4 * t, 14.0)
            fg = d > t
            info["polarity"] = "dark on light" if bg_lum >= 128 else "light on dark"
            if fg.any() and (np.abs(lab[..., 1:] - bg_lab[1:]).max(axis=2)[fg] > 25).mean() > 0.5:
                info["polarity"] += " (colored logo)"
            info["background_rgb"] = [int(v) for v in bg]
    if invert:
        fg = ~fg
        info["polarity"] = info.get("polarity", "") + ", inverted by --invert"
    frac = float(fg.mean())
    info["foreground_fraction"] = round(frac, 3)
    if frac < 0.004:
        raise LogoError("could not find a logo: almost the whole image looks like background. "
                        "Try --invert, or --threshold 128, or a cleaner PNG with a transparent background.")
    if frac > 0.92:
        raise LogoError("the logo covers almost the whole image, so there is nothing to separate. "
                        "Crop to the logo, use a transparent background, or try --invert.")
    # drop isolated single-pixel noise at source resolution
    fg = cv2.morphologyEx(fg.astype(np.uint8), cv2.MORPH_OPEN, np.ones((2, 2), np.uint8)) > 0 if min(h, w) > 600 else fg
    return fg, info


def crop_to(fg: np.ndarray, *others, pad_frac=0.0):
    ys, xs = np.where(fg)
    y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    out = [fg[y0:y1, x0:x1]]
    for o in others:
        out.append(None if o is None else o[y0:y1, x0:x1])
    return out


# ----------------------------------------------------------------- tones
def split_tones(rgb, fg, alpha, mode="auto"):
    """Split the logo into (gold, word, info). word = silkscreen-on-copper tone (the highest-contrast
    tone against the background, typically the wordmark), gold = exposed metal. Single tone: word empty."""
    info = {"tones": 1}
    empty = np.zeros_like(fg)
    if mode == "1":
        return fg, empty, info
    lab = cv2.cvtColor(rgb, cv2.COLOR_RGB2LAB).astype(np.float32)
    interior = ndi.binary_erosion(fg, iterations=2)
    if interior.sum() < 200:
        return fg, empty, info
    pts = lab[interior]
    if len(pts) > 60000:
        pts = pts[np.random.RandomState(0).choice(len(pts), 60000, replace=False)]
    cv2.setRNGSeed(0)
    crit = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 30, 0.5)
    _, _, cent = cv2.kmeans(pts.astype(np.float32), 2, None, crit, 5, cv2.KMEANS_PP_CENTERS)
    sep = float(np.linalg.norm(cent[0] - cent[1]))
    d0 = np.linalg.norm(lab - cent[0], axis=2); d1 = np.linalg.norm(lab - cent[1], axis=2)
    cls = (d1 < d0)                                   # True -> cluster 1
    cl_int = cls & interior
    f0 = float(((~cls) & interior).sum()) / interior.sum(); f1 = 1 - f0
    info.update(tone_separation=round(sep, 1), tone_fractions=[round(f0, 3), round(f1, 3)])
    if mode == "auto" and (sep < 38 or min(f0, f1) < 0.08):
        return fg, empty, info
    # label edge pixels by nearest interior pixel so anti-aliased fringes don't form fake halos
    iy, ix = ndi.distance_transform_edt(~interior, return_indices=True)[1]
    lab_full = cls[iy, ix]
    t1 = fg & lab_full; t0 = fg & ~lab_full
    # which tone is the "word"? the one with the larger contrast against the background
    L = lab[..., 0]
    if alpha is not None and (alpha < 0.98).mean() > 0.01:
        bgL = 255.0 if L[fg].mean() < 128 else 0.0
    else:
        bgL = float(np.median(L[~fg])) if (~fg).any() else 255.0
    c0 = abs(cent[0][0] - bgL); c1 = abs(cent[1][0] - bgL)
    word, gold = (t1, t0) if c1 >= c0 else (t0, t1)
    info["tones"] = 2
    return gold, word, info


# ----------------------------------------------------------------- scale + clean
def scale_mask(m: np.ndarray, w_px: int, h_px: int) -> np.ndarray:
    """Soft resample then threshold: keeps edges smooth instead of staircased."""
    f = m.astype(np.float32)
    if m.shape[1] < w_px:
        f = cv2.GaussianBlur(f, (0, 0), max(0.5, w_px / m.shape[1] * 0.6))
    out = cv2.resize(f, (w_px, h_px), interpolation=cv2.INTER_AREA if m.shape[1] >= w_px else cv2.INTER_CUBIC)
    return out > 0.5


def _disk(d_px: int):
    d = max(3, int(d_px) | 1)
    return cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (d, d))


def min_stroke_mm(m: np.ndarray, ppm=PXMM):
    """Robust estimate of the thinnest meaningful stroke (3rd percentile of skeleton widths)."""
    if m.sum() < 50:
        return None
    from skimage.morphology import skeletonize
    dist = ndi.distance_transform_edt(m)
    sk = skeletonize(m)
    w = 2 * dist[sk] / ppm
    if len(w) == 0:
        return None
    return float(np.percentile(w, 3))


def clean_mask(m: np.ndarray, label: str, min_feature_mm=0.20, ppm=PXMM):
    """Remove what a fab can't build. Returns (clean mask, report dict, warnings list)."""
    warns, rep = [], {}
    a0 = float(m.sum())
    if a0 == 0:
        return m, dict(label=label, empty=True), warns
    k = _disk(int(round(min_feature_mm * ppm)))
    opened = cv2.morphologyEx(m.astype(np.uint8), cv2.MORPH_OPEN, k) > 0
    thin = a0 - float(opened.sum())
    # close hairline gaps so copper/exposed areas keep >= min spacing
    closed = cv2.morphologyEx(opened.astype(np.uint8), cv2.MORPH_CLOSE, k) > 0
    # drop specks and fill pinholes (< 0.1 mm^2)
    spk = int(0.10 * ppm * ppm)
    lab, n = ndi.label(closed)
    if n:
        sizes = ndi.sum(closed, lab, range(1, n + 1))
        closed = np.isin(lab, 1 + np.where(sizes >= spk)[0])
    holes = ndi.binary_fill_holes(closed) & ~closed
    hl, hn = ndi.label(holes)
    if hn:
        hs = ndi.sum(holes, hl, range(1, hn + 1))
        closed |= np.isin(hl, 1 + np.where(hs < spk)[0])
    removed_frac = thin / a0
    ms = min_stroke_mm(m, ppm)
    rep.update(label=label, thin_removed_fraction=round(removed_frac, 4), min_stroke_mm=None if ms is None else round(ms, 3),
               area_mm2=round(float(closed.sum()) / ppm / ppm, 1))
    if removed_frac > 0.004 or (ms is not None and ms < 0.15):
        warns.append(f"{label}: {removed_frac * 100:.1f}% of the artwork is thinner than {min_feature_mm:.2f} mm and "
                     f"was removed (thinnest stroke is about {0 if ms is None else ms:.2f} mm). "
                     f"Make the board wider, or use a bolder logo, to keep it.")
    return closed, rep, warns


def analyze_source(m: np.ndarray, mm_per_px: float, label: str, min_feature_mm=0.20):
    """Thin-feature check on the ORIGINAL-resolution mask (before scaling can blur hairlines away).
    Returns (min_stroke_mm, thin_fraction, warning or None)."""
    a0 = float(m.sum())
    if a0 < 50:
        return None, 0.0, None
    d = max(3, int(round(min_feature_mm / mm_per_px)) | 1)
    opened = cv2.morphologyEx(m.astype(np.uint8), cv2.MORPH_OPEN, _disk(d)) > 0
    thin = (a0 - float(opened.sum())) / a0
    from skimage.morphology import skeletonize
    dist = ndi.distance_transform_edt(m)
    sk = skeletonize(m)
    ms = float(np.percentile(2 * dist[sk] * mm_per_px, 3)) if sk.any() else None
    warn = None
    if thin > 0.004 or (ms is not None and ms < 0.15):
        warn = (f"{label}: {thin * 100:.1f}% of the artwork is thinner than {min_feature_mm:.2f} mm at this size and "
                f"will be removed (thinnest stroke is about {0 if ms is None else ms:.2f} mm). "
                f"Make the board wider, or use a bolder logo, to keep it.")
    return ms, thin, warn


def recommend_width(width_mm: float, ms: float | None, min_feature_mm=0.20):
    if not ms or ms >= min_feature_mm:
        return None
    return round(width_mm * min_feature_mm / ms / 5) * 5 or None
