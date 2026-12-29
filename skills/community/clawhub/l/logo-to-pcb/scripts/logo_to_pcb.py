#!/usr/bin/env python3
"""logo_to_pcb: turn a logo into a real, orderable circuit-board artwork.

Gold (ENIG) copper art, colored solder mask, white silkscreen, believable decorative traces
and vias, a rounded board outline. Writes fab-ready Gerbers + drill (one zip), photoreal
front/back previews rendered from the Gerber files, exact order settings and a JSON summary.
It is ART: the board has no electrical function.

  python3 logo_to_pcb.py logo.png --width-mm 100 --mask purple --text "ACME LABS" --out out/

Exit codes: 0 fab-ready, 1 generated but DRC failed (not fab-ready), 2 bad input/usage,
3 missing Python packages."""
from __future__ import annotations

import argparse
import importlib.util
import json
import os
import re
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
VERSION = "0.1.0"
PIP_LINE = "pip install numpy opencv-python-headless scipy scikit-image shapely Pillow"
_NEED = {"numpy": "numpy", "cv2": "opencv-python-headless", "scipy": "scipy", "skimage": "scikit-image",
         "shapely": "shapely", "PIL": "Pillow"}


def check_deps() -> None:
    if sys.version_info < (3, 9):
        print("logo_to_pcb needs Python 3.9 or newer.", file=sys.stderr)
        sys.exit(3)
    missing = [pip for mod, pip in _NEED.items() if importlib.util.find_spec(mod) is None]
    if missing:
        print("Missing Python packages: " + ", ".join(missing), file=sys.stderr)
        print("Install them with:\n  " + PIP_LINE, file=sys.stderr)
        print("(or: pip install -r " + os.path.join(os.path.dirname(HERE), "requirements.txt") + ")", file=sys.stderr)
        sys.exit(3)


MASK_CHOICES = ["green", "black", "purple", "blue", "red", "white"]


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="logo_to_pcb.py",
        description="Turn a logo (PNG/JPG/SVG) into fab-ready PCB art: Gerbers + drill zip, front/back previews, "
                    "order settings and a JSON summary. Art only, no electrical function.",
        epilog="Example: logo_to_pcb.py logo.png --width-mm 100 --mask purple --text 'ACME' --out out/")
    p.add_argument("image", help="logo file: PNG, JPG or SVG (SVG needs cairosvg). Transparent PNG works best.")
    p.add_argument("--width-mm", type=float, default=100.0, help="board width in mm (height follows the logo's aspect). default 100")
    p.add_argument("--mask", choices=MASK_CHOICES, default="green", help="solder mask color. default green")
    p.add_argument("--finish", choices=["enig", "hasl"], default="enig", help="surface finish: enig = gold, hasl = silver tin. default enig")
    p.add_argument("--text", default=None, help="silkscreen line under the logo, e.g. a name or slogan")
    p.add_argument("--style", choices=["minimal", "circuit", "dense"], default="circuit",
                   help="how much fake circuit surrounds the logo. default circuit")
    p.add_argument("--seed", type=int, default=7, help="random seed: same seed, same board. default 7")
    p.add_argument("--out", default="pcb-art-out", help="output folder. default ./pcb-art-out")
    p.add_argument("--name", default=None, help="design name used in file names (default: the image's file name)")
    p.add_argument("--tones", choices=["auto", "1", "2"], default="auto",
                   help="auto: a two-tone logo puts the wordmark in silkscreen and shapes in gold. 1 forces all gold")
    p.add_argument("--invert", action="store_true", help="treat the opposite of what was detected as the logo")
    p.add_argument("--threshold", type=int, default=None, help="manual 0-255 gray threshold if auto detection picks wrong")
    p.add_argument("--qty", type=int, default=5, help="boards to order (for the order sheet). default 5")
    p.add_argument("--tent-vias", action="store_true", help="cover the decorative vias with mask instead of showing gold dots")
    p.add_argument("--no-holes", action="store_true", help="no corner mounting holes")
    p.add_argument("--quiet", action="store_true", help="less output")
    return p


# ------------------------------------------------------------------ helpers
def _safe_name(s: str) -> str:
    s = re.sub(r"[^A-Za-z0-9_-]+", "-", s).strip("-")
    return s or "pcb-art"


def _fit_text(text, art_w_mm, base_h):
    """Return (lines, height_mm) so each line fits art_w_mm at >= 1.2 mm tall."""
    import fonts
    PX = 25
    def width_mm(s, h):
        f = fonts.get_font(int(h * PX * 1.38))
        return f.getlength(s) / PX if hasattr(f, "getlength") else len(s) * h * 0.65
    h = base_h
    while h >= 1.2 - 1e-6:
        if width_mm(text, h) <= art_w_mm:
            return [text], h
        h -= 0.2
    words = text.split()
    for h in (2.0, 1.6, 1.4, 1.2):
        best = None
        for k in range(1, len(words)):
            a, b = " ".join(words[:k]), " ".join(words[k:])
            w = max(width_mm(a, h), width_mm(b, h))
            if w <= art_w_mm and (best is None or w < best[0]):
                best = (w, [a, b])
        if best:
            return best[1], h
    return None, None


# ------------------------------------------------------------------ main pipeline
def generate(image, out, width_mm=100.0, mask="green", finish="enig", text=None, style="circuit", seed=7,
             name=None, tones="auto", invert=False, threshold=None, qty=5, tent_vias=False,
             holes=True, quiet=False, log=None):
    """Run the whole pipeline. Returns the summary dict (also written to summary.json)."""
    import datetime
    import numpy as np
    import cv2
    from PIL import Image
    from scipy import ndimage as ndi
    sys.path.insert(0, HERE)
    import fonts, gerber_io, logo_prep, drc as drcmod, preview, orderinfo
    from pcbfab import Board, PXMM, mm
    from logo_prep import LogoError

    say = log or (lambda *a: None if quiet else print(*a, flush=True))
    t0 = time.time()
    warnings = []
    if width_mm < 20 or width_mm > 300:
        raise LogoError("--width-mm must be between 20 and 300")
    name = _safe_name(name or os.path.splitext(os.path.basename(image))[0])
    os.makedirs(out, exist_ok=True)

    # ---- 1. logo -> masks
    rgb, alpha = logo_prep.load_image(image)
    fg, finfo = logo_prep.find_foreground(rgb, alpha, invert=invert, threshold=threshold)
    fg, rgb, alpha = logo_prep.crop_to(fg, rgb, alpha)
    if min(fg.shape) < 40 or rgb.shape[1] < 200:
        warnings.append(f"the logo image is small ({rgb.shape[1]}x{rgb.shape[0]} px): edges will look blocky. Use a bigger PNG or an SVG.")
    gold, word, tinfo = logo_prep.split_tones(rgb, fg, alpha, tones)
    say(f"logo: {finfo['polarity']}, {tinfo['tones']} tone(s), foreground {finfo['foreground_fraction'] * 100:.0f}% of the image")

    # ---- 2. layout
    ch, cw = fg.shape
    m = min(max(5.0, 0.09 * width_mm), width_mm * 0.2)
    art_w = width_mm - 2 * m
    art_h = art_w * ch / cw
    top, bottom = 0.9 * m, 0.9 * m
    lines, th = None, None
    if text:
        text = text.strip()
        lines, th = _fit_text(text, art_w, min(max(art_w * 0.045, 1.2), 4.0))
        if lines is None:
            raise LogoError(f"--text is too long for a {width_mm:g} mm wide board at the 1.2 mm minimum silk height. "
                            "Shorten it or make the board wider.")
        bottom += 3.0 + len(lines) * th * 1.5
    H_mm = round(art_h + top + bottom, 1)
    if H_mm > 300:
        raise LogoError(f"this logo is very tall: the board would be {width_mm:g} x {H_mm:g} mm. Use a smaller --width-mm or a wider crop.")
    corner = round(max(1.0, min(3.0, 0.03 * min(width_mm, H_mm))), 1)
    aw, ah = int(mm(art_w)), int(mm(art_h))
    ox, oy = int(mm(m)), int(mm(top))
    say(f"board: {width_mm:g} x {H_mm:g} mm, art {art_w:.1f} x {art_h:.1f} mm")

    # ---- 3. scale + clean for the fab
    def to_board(a):
        full = np.zeros((int(mm(H_mm)), int(mm(width_mm))), bool)
        if a is None or not a.any():
            return full
        s = logo_prep.scale_mask(a, aw, ah)
        full[oy:oy + s.shape[0], ox:ox + s.shape[1]] = s
        return full
    def to_board_f(a):
        full = np.zeros((int(mm(H_mm)), int(mm(width_mm))), np.float32)
        full[oy:oy + ah, ox:ox + aw] = cv2.resize(a, (aw, ah), interpolation=cv2.INTER_AREA)
        return full
    gold_L = cv2.cvtColor(rgb, cv2.COLOR_RGB2LAB)[..., 0].astype(np.float32) * (100.0 / 255.0)
    GOLD, WORD = to_board(gold), to_board(word)
    repo = {}
    # thin-feature check on the source resolution first (scaling would blur hairlines away silently)
    mmpp = art_w / cw
    src_stroke = []
    src_warn = {}
    for key, src, label in (("gold", gold, "gold art"), ("word", word, "silkscreen art")):
        if src.any():
            ms_, thin_, w_ = logo_prep.analyze_source(src, mmpp, label)
            if ms_:
                src_stroke.append(ms_)
            if w_:
                src_warn[key] = w_
    GOLD, repo["gold"], w1 = logo_prep.clean_mask(GOLD, "gold art")
    WORD, repo["word"], w2 = logo_prep.clean_mask(WORD, "silkscreen art")
    warnings += list(src_warn.values()) + [w for w, k in ((w1, "gold"), (w2, "word")) for w in w if k not in src_warn]
    stroke = [r.get("min_stroke_mm") for r in repo.values() if r.get("min_stroke_mm")] + src_stroke
    if stroke and min(stroke) < 0.18 and (src_warn or w1 or w2):
        rec = logo_prep.recommend_width(width_mm, min(stroke))
        if rec and rec > width_mm:
            warnings.append(f"to keep the thinnest strokes, make the board about {rec:g} mm wide (now {width_mm:g}).")
    if WORD.any():       # keep gold away from the silk wordmark and its ring
        GOLD = GOLD & (ndi.distance_transform_edt(~WORD) > mm(0.8))
        GOLD, _, _ = logo_prep.clean_mask(GOLD, "gold art")
    if not (GOLD.any() or WORD.any()):
        raise LogoError("nothing is left of the logo after removing features too thin to manufacture. "
                        "Use a bolder logo or a wider board.")
    ART = GOLD | WORD

    # ---- 4. board + art
    W_px, H_px = int(mm(width_mm)), int(mm(H_mm))
    b = Board(width_mm, H_mm, mask if mask in ("green", "black", "purple", "blue", "red", "white") else "green",
              seed=seed, corner_mm=corner, tent_vias=tent_vias)
    b.art_region(ART | ART[:, ::-1], 0.9)

    def ring_around(src, gap=0.32, width=0.48):
        d = ndi.distance_transform_edt(~src)
        r = (d > mm(gap)) & (d <= mm(gap + width))
        k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (int(mm(.32)) | 1,) * 2)
        op = lambda a: cv2.morphologyEx(a.astype(np.uint8), cv2.MORPH_OPEN, k) > 0
        cl = lambda a: cv2.morphologyEx(a.astype(np.uint8), cv2.MORPH_CLOSE, k) > 0
        return op(cl(op(r)))

    if WORD.any():       # silkscreen-on-copper wordmark ringed by an exposed metal trace
        ring = ring_around(WORD)
        for side in (b.art_copper, b.back_art_copper):
            side(ring, exposed=True, halo=.35)
            side(WORD, exposed=False, halo=0.01)
        b.art_silk(WORD); b.back_art_silk(WORD)
    if GOLD.any():
        lab_, n_ = ndi.label(GOLD)
        comps = [i for i in range(1, n_ + 1) if (lab_ == i).sum() > mm(2.0) ** 2]
        lum = {}
        if len(comps) >= 2 and gold_L is not None:
            Lb = to_board_f(gold_L)
            lum = {i: float(Lb[lab_ == i].mean()) for i in comps}
        spread = (max(lum.values()) - min(lum.values())) if lum else 0
        parts_ = []
        if spread >= 14:       # tonal variation in the logo -> hatch density in copper (darker = sparser)
            yy_, xx_ = np.mgrid[0:H_px, 0:W_px]
            lo_, hi_ = min(lum.values()), max(lum.values())
            for i, Lv in lum.items():
                comp = lab_ == i
                t_ = (Lv - lo_) / (hi_ - lo_)
                if t_ > 0.85:
                    parts_.append(comp); continue
                pitch = 1.6 - 0.95 * t_
                p_, w_ = mm(pitch), mm(.36)
                outline_ = comp & ~ndi.binary_erosion(comp, iterations=int(mm(.55)))
                parts_.append(outline_ | (comp & (((xx_ + yy_) % p_) < w_)))
            rest = GOLD & ~np.isin(lab_, comps)
            GOLDART = np.logical_or.reduce(parts_ + [rest])
            tone_info = "hatch density follows the logo's brightness"
        else:
            GOLDART = GOLD
        for side in (b.art_copper, b.back_art_copper):
            side(GOLDART, exposed=True, halo=.4)
        if not WORD.any():
            ring = ring_around(GOLD)
            for side in (b.art_copper, b.back_art_copper):
                side(ring, exposed=True, halo=.35)

    # ---- 5. text + identification
    stamp = datetime.date.today().strftime("%Y-%m")
    ident = f"{name.upper()[:24]}  ART REV A  {stamp}"
    ty = oy + mm(art_h) + mm(2.6)
    if lines:
        y = ty + mm(th) * 0.9
        for ln in lines:
            b.occ_box(mm(m) - mm(1), y - mm(th), mm(width_mm - m) + mm(1), y + mm(th), .2)
            b.stext(mm(width_mm / 2), y, ln, th, "mm")
            b.back_stext(mm(width_mm / 2), y, ln, th, "mm")
            y += mm(th) * 1.5
    if width_mm >= 60:
        fx, fy = mm(width_mm - m), b.H - mm(3.2)
        b.occ_box(fx - mm(len(ident) * 0.75), fy - mm(1.4), fx + mm(.5), fy + mm(1.0), .3)
        b.stext(fx, fy, ident, 1.1, "rm")
        b.back_stext(fx, fy, ident, 1.1, "rm")
        b.back_stext(mm(m), fy, "PCB ART - NO ELECTRICAL FUNCTION", 1.1, "lm")
        b.occ_box(mm(m) - mm(1), fy - mm(1.4), mm(m) + mm(40), fy + mm(1.0), .3)
    # ---- 6. holes, fiducials, circuit
    dist_art = ndi.distance_transform_edt(~(ART | ART[:, ::-1])) / PXMM

    def clear_of_art(x, y, r_mm):
        xi, yi = int(x), int(y)
        return 0 <= xi < W_px and 0 <= yi < H_px and dist_art[yi, xi] > r_mm
    if holes and width_mm >= 60 and H_mm >= 30:
        d = 3.2 if width_mm >= 100 else 2.2
        ins = 4.0 if d > 3 else 3.4
        for (hx, hy) in ((ins, ins), (width_mm - ins, ins), (ins, H_mm - ins), (width_mm - ins, H_mm - ins)):
            if clear_of_art(mm(hx), mm(hy), d / 2 + 0.9 + 1.6):
                b.mount_hole(mm(hx), mm(hy), d)
    if width_mm >= 60:
        for (fx_, fy_) in ((10, 3.5), (width_mm - 10, 3.5)):
            if clear_of_art(mm(fx_), mm(fy_), 3.0) and fy_ > 2.5:
                b.fiducial(mm(fx_), mm(fy_))

    k = (width_mm * H_mm) / 15500.0
    P = {"minimal": dict(mcus=0, buses=int(40 * k) + 8, parts=int(14 * k) + 4, small=int(24 * k)),
         "circuit": dict(mcus=1 if width_mm >= 70 else 0, buses=int(130 * k) + 10, parts=int(36 * k) + 6, small=int(44 * k)),
         "dense":   dict(mcus=3 if width_mm >= 100 else (1 if width_mm >= 70 else 0), buses=int(320 * k) + 10,
                         parts=int(55 * k) + 8, small=int(80 * k))}[style]
    Wp, Hp = b.W, b.H
    if style != "minimal" and width_mm >= 80:
        b.near = True
        for r_ in ("U1", "U2", "U3", "U4", "J3", "J4"):
            b.claim(r_)
        if P["mcus"] >= 1:
            b.lqfp(64 if style == "dense" else 48, at=(Wp * .17, Hp * .80), label="U1")
        if style == "dense":
            b.bga(8, 1.0, at=(Wp * .84, Hp * .80), label="U2")
            b.qfn(32, .5, 5.0, at=(Wp * .88, Hp * .13), label="U3")
            b.qfn(48, .5, 7.0, at=(Wp * .11, Hp * .13), label="U4")
            b.header_tht(6, at=(Wp - mm(6), Hp * .5), label="J3", vertical=True)
            b.header_tht(6, at=(mm(6), Hp * .5), label="J4", vertical=True)
        ux = Wp * .5 - mm(18)
        if b.box_free(ux - mm(6), Hp - mm(10), ux + mm(6), Hp - mm(1.8), .2):
            b.usb_c(ux, Hp - mm(1.2))
        b.swd(at=(Wp * .5 + mm(6), Hp - mm(6)))
        b.near = False
    b.populate(mcus=P["mcus"], buses=P["buses"], parts=P["parts"], small=P["small"])
    say(f"circuit: {len(b.drills)} holes/vias placed ({time.time() - t0:.0f}s)")
    b.finalize(stitch_mm=3.0)

    # ---- 7. write the fab files, read them back
    gdir = os.path.join(out, "gerbers")
    layers = b.layers()
    files = gerber_io.write_fab_files(gdir, name, layers, b.drills, width_mm, H_mm, corner)
    # read back FROM THE FILES
    rb = {k: gerber_io.raster_from_gerber(p, W_px, H_px) for k, p in files.items() if k not in ("Outline", "Drill")}
    for k in ("B_Silk",):
        rb.setdefault(k, np.zeros((H_px, W_px), bool))
    agree = {k: round(preview.layer_agreement(layers[k], rb[k]), 4) for k in rb if k in layers}
    gross = {k: preview.gross_mismatch(layers[k], rb[k]) for k in agree}
    worst = min(agree.values())
    readback_ok = all(g <= 20 + 0.0005 * int(layers[k].sum()) for k, g in gross.items())
    if not readback_ok:
        warnings.append(f"the Gerber files read back differently from the design (mismatch px {gross}); do not order until checked.")
    ex = gerber_io.parse_excellon(files["Drill"])
    drills_mm = [(x, y, dd) for x, y, dd in ex["holes"]]
    ob = gerber_io.outline_bbox(files["Outline"])
    outline_ok = abs((ob[2] - ob[0]) - width_mm) < 1e-3 and abs((ob[3] - ob[1]) - H_mm) < 1e-3
    fmt_ok = True
    for k, p in files.items():
        if k in ("Drill",):
            fmt_ok &= ex["M48"] and ex["M30"] and ex["metric"]
        else:
            with open(p) as fh:
                g = gerber_io.parse_gerber(fh.read())
            fmt_ok &= g["balanced"] and g["ends_m02"] and g["units"] == "mm" and "FileFunction" in g["attrs"]
    n_drill = len(drills_mm)
    if n_drill != len({(round(x / PXMM, 3), round((H_px - y) / PXMM, 3)) for x, y, *_ in b.drills}):
        warnings.append("drill count in the Excellon file differs from the design")

    # ---- 7b. via covering, proven on the files: does the F_Mask Gerber open (untented) or cover (tented) every via?
    kept = {(round(x, 1), round(y, 1)) for x, y, *_ in b.drills}      # finalize() drops holes too near the edge
    vp = [(int(x), int(y)) for x, y, _ in b.via_pts
          if (round(x, 1), round(y, 1)) in kept and 0 <= int(y) < H_px and 0 <= int(x) < W_px]
    vias_open = sum(1 for x, y in vp if rb["F_Mask"][y, x])
    vias_total = len(vp)
    if tent_vias:
        tenting_ok = vias_open == 0
        if not tenting_ok:
            warnings.append(f"--tent-vias: {vias_open} of {vias_total} vias still have a mask opening in the Gerber; do not order as tented.")
    else:
        tenting_ok = vias_open >= 0.95 * vias_total
        if not tenting_ok:
            warnings.append(f"{vias_total - vias_open} of {vias_total} vias are covered by mask although untented was requested.")

    # ---- 8. DRC on the read-back layers
    say("running design-rule check on the Gerber files ...")
    res = drcmod.run_drc(rb, drills_mm, (width_mm, H_mm, corner))
    report = drcmod.format_report(res)
    fab_ready = bool(res.ok and outline_ok and fmt_ok and readback_ok and tenting_ok)
    say(report)

    # ---- 9. previews from the read-back files
    hole_img = np.zeros((H_px, W_px), np.uint8)
    for x, y, dd in drills_mm:
        cv2.circle(hole_img, (int(round(x * PXMM)), int(round(H_px - y * PXMM))), max(1, int(round(dd * PXMM / 2))), 255, -1)
    HOLES = hole_img > 0
    pf = preview.render_side(rb["F_Cu"], rb["F_Mask"], rb["F_Silk"], HOLES, width_mm, H_mm, corner, mask, finish, False, seed=seed)
    pb = preview.render_side(rb["B_Cu"], rb["B_Mask"], rb["B_Silk"], HOLES, width_mm, H_mm, corner, mask, finish, True, seed=seed + 1)
    prev_f = preview.save_preview(pf, os.path.join(out, "preview-front.png"))
    prev_b = preview.save_preview(pb, os.path.join(out, "preview-back.png"))
    overlay = None
    if not res.ok:
        arr = np.array(pf.convert("RGB"))
        mk = ndi.binary_dilation(res.marks, iterations=6)
        arr[120:120 + H_px, 120:120 + W_px][mk] = (255, 0, 0)
        overlay = os.path.join(out, "drc-overlay.png")
        preview.save_preview(Image.fromarray(arr), overlay)

    # ---- 10. zip, order sheet, summary
    zip_name = f"{name}-gerbers.zip" if fab_ready else f"{name}-gerbers-DRC-FAIL.zip"
    zip_path = gerber_io.zip_files(os.path.join(out, zip_name), files)
    vias_exposed = not tent_vias
    price = orderinfo.estimate_price(width_mm, H_mm, finish, mask, qty)
    md = orderinfo.order_markdown(name, width_mm, H_mm, mask, finish, vias_exposed, qty, zip_name, fab_ready,
                                  report, warnings, price)
    with open(os.path.join(out, "order-settings.md"), "w") as f:
        f.write(md)
    summary = dict(
        tool="logo-to-pcb", version=VERSION, name=name, fab_ready=fab_ready,
        board=dict(width_mm=width_mm, height_mm=H_mm, corner_radius_mm=corner, layers=2, thickness_mm=1.6),
        mask=mask, finish=finish, style=style, seed=seed, text=lines,
        logo=dict(polarity=finfo["polarity"], tones=tinfo["tones"], clean_report=repo),
        counts=dict(drills=n_drill),
        drc=res.summary(), report=report,
        checks=dict(via_covering_matches_gerber=bool(tenting_ok), vias_total=vias_total, vias_with_mask_opening=vias_open,
                    outline_matches_width=outline_ok, file_format_ok=bool(fmt_ok), readback_iou=agree, readback_gross_mismatch_px=gross),
        warnings=warnings,
        files=dict(zip=zip_path, front_preview=prev_f, back_preview=prev_b, order_settings=os.path.join(out, "order-settings.md"),
                   gerber_dir=gdir, drc_overlay=overlay, layers={k: os.path.basename(v) for k, v in files.items()}),
        order=dict(layers=2, thickness_mm=1.6, mask_color=mask, silkscreen="black" if mask == "white" else "white",
                   surface_finish="ENIG" if finish == "enig" else "HASL lead-free",
                   via_covering="untented" if vias_exposed else "tented", remove_order_number="Remove Mark", qty=qty,
                   estimated_price_usd_range=list(price), price_is_estimate=True),
        font=fonts.font_used(), seconds=round(time.time() - t0, 1),
    )
    with open(os.path.join(out, "summary.json"), "w") as f:
        json.dump(summary, f, indent=2, default=lambda o: o.item() if hasattr(o, "item") else str(o))
    return summary


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    check_deps()
    sys.path.insert(0, HERE)
    from logo_prep import LogoError
    try:
        s = generate(args.image, args.out, args.width_mm, args.mask, args.finish, args.text, args.style, args.seed,
                     args.name, args.tones, args.invert, args.threshold, args.qty, args.tent_vias,
                     not args.no_holes, args.quiet)
    except LogoError as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    print()
    print("FAB-READY" if s["fab_ready"] else "NOT FAB-READY (see DRC report above; do not order)")
    print(f"  board   : {s['board']['width_mm']:g} x {s['board']['height_mm']:g} mm, 2 layers, {s['mask']} mask, {s['finish'].upper()}")
    print(f"  zip     : {s['files']['zip']}")
    print(f"  preview : {s['files']['front_preview']}\n            {s['files']['back_preview']}")
    print(f"  order   : {s['files']['order_settings']}  (estimate ${s['order']['estimated_price_usd_range'][0]} to ${s['order']['estimated_price_usd_range'][1]}, not a quote)")
    for w in s["warnings"]:
        print("  warning :", w)
    return 0 if s["fab_ready"] else 1


if __name__ == "__main__":
    sys.exit(main())
