"""Photoreal-ish preview, composited from the real fab layers (the same bitmaps the Gerbers
are written from, or read back from the Gerber files for the readback check)."""
from __future__ import annotations

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy import ndimage as ndi

PXMM = 25

MASKS = {
    "green":  dict(base=(16, 70, 38), copper=(46, 122, 62), silk=(242, 244, 238), fr4=(196, 178, 120)),
    "black":  dict(base=(20, 21, 24), copper=(42, 44, 49), silk=(242, 242, 238), fr4=(150, 136, 96)),
    "purple": dict(base=(58, 28, 104), copper=(94, 58, 152), silk=(246, 242, 250), fr4=(170, 150, 110)),
    "blue":   dict(base=(14, 48, 92), copper=(34, 88, 142), silk=(242, 244, 248), fr4=(180, 160, 110)),
    "red":    dict(base=(128, 14, 22), copper=(178, 44, 40), silk=(246, 244, 240), fr4=(196, 150, 120)),
    "white":  dict(base=(222, 224, 220), copper=(238, 238, 234), silk=(26, 26, 30), fr4=(214, 204, 176)),
}
FINISH = {
    "enig": dict(exp=(214, 176, 88), hi=(244, 214, 136)),
    "hasl": dict(exp=(176, 178, 176), hi=(222, 224, 222)),
}


def render_side(cu, mo, silk, holes, w_mm, h_mm, corner_mm, mask="green", finish="enig",
                mirror=False, bg=(236, 236, 232), out_scale=0.4, seed=1):
    """cu/mo/silk/holes: bool arrays in board coordinates. mirror=True shows the back
    (the board flipped left-to-right, the way you'd turn it over in your hand)."""
    p, f = MASKS[mask], FINISH[finish]
    H, W = cu.shape
    if mirror:
        cu, mo, silk, holes = (a[:, ::-1] for a in (cu, mo, silk, holes))
    img = np.zeros((H, W, 3), np.uint8); img[:] = p["base"]
    img[cu] = p["copper"]
    exp_cu = cu & mo; exp_fr4 = mo & ~cu
    img[exp_fr4] = p["fr4"]; img[exp_cu] = f["exp"]
    hi = exp_cu & ~ndi.binary_erosion(exp_cu, iterations=2)
    img[hi] = f["hi"]
    e_hi = (cu & ~mo) & ~ndi.binary_erosion(cu, iterations=2)
    img[e_hi] = np.clip(np.array(p["copper"]) * 1.14, 0, 255).astype(np.uint8)
    img[silk] = p["silk"]
    img[holes] = (12, 12, 14)
    rng = np.random.RandomState(seed)
    noise = cv2.resize(rng.rand(H // 5 + 1, W // 5 + 1) * 6 - 3, (W, H))[..., None]
    yy, xx = np.mgrid[0:H, 0:W]
    sheen = (np.exp(-(((xx / W) - (yy / H) * .5 - .2) ** 2) / .03) * 12)[..., None]
    img = np.clip(img.astype(float) + noise + sheen * (~silk)[..., None], 0, 255).astype(np.uint8)
    im = Image.fromarray(img)
    mk = Image.new("L", (W, H), 0)
    ImageDraw.Draw(mk).rounded_rectangle([0, 0, W - 1, H - 1], corner_mm * PXMM, fill=255)
    pad = 120
    shadow = Image.new("L", (W + 2 * pad, H + 2 * pad), 0)
    ImageDraw.Draw(shadow).rounded_rectangle([pad + 14, pad + 22, W + pad + 14, H + pad + 22], corner_mm * PXMM, fill=120)
    shadow = shadow.filter(ImageFilter.GaussianBlur(22))
    canvas = Image.new("RGB", (W + 2 * pad, H + 2 * pad), bg)
    canvas.paste((150, 150, 146), (0, 0), shadow)
    canvas.paste(im, (pad, pad), mk)
    return canvas


def save_preview(canvas: Image.Image, path: str, max_w: int = 2400):
    if canvas.width > max_w:
        s = max_w / canvas.width
        canvas = canvas.resize((max_w, int(canvas.height * s)), Image.LANCZOS)
    canvas.save(path)
    return path


def layer_agreement(a: np.ndarray, b: np.ndarray) -> float:
    """Intersection-over-union of two bitmaps (1.0 = identical)."""
    u = (a | b).sum()
    return 1.0 if u == 0 else float((a & b).sum()) / float(u)


def gross_mismatch(a: np.ndarray, b: np.ndarray) -> int:
    """Pixels where the two layers differ and that are NOT within 1.5 px of an edge of either.
    Edge jitter (polygon simplification, 0.02 mm) is expected; anything bigger is a real difference."""
    diff = a ^ b
    if not diff.any():
        return 0
    edge = (ndi.binary_dilation(a, iterations=2) & ~ndi.binary_erosion(a, iterations=2)) | \
           (ndi.binary_dilation(b, iterations=2) & ~ndi.binary_erosion(b, iterations=2))
    return int((diff & ~edge).sum())
