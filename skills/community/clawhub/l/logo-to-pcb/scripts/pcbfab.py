"""Layer-true PCB art engine (from the iStep in-house pipeline, generalized). Everything is drawn into real fab layers
(F.Cu, F.Mask openings, F.Silk, B.Cu, drills, outline); the preview is composited
from those same layers and the Gerbers/Excellon are written from them, so what you
see is what the fab builds. Rules target JLCPCB 2-layer standard:
trace/space >= 0.15/0.15 mm, via 0.6/0.3, silk line >= 0.15, text >= 1.0 mm.
"""
import math, random, os, sys
import numpy as np, cv2
from scipy import ndimage as ndi
from skimage import measure
from shapely.geometry import LineString
from shapely.ops import substring
from PIL import Image, ImageDraw, ImageFilter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fonts

PXMM = 25          # 40 um per px
G = 5              # occupancy cell = 0.2 mm
MASKS = {
    "green":  dict(base=(16, 70, 38), copper=(46, 122, 62), silk=(242, 244, 238), fr4=(196, 178, 120)),
    "black":  dict(base=(20, 21, 24), copper=(42, 44, 49), silk=(242, 242, 238), fr4=(150, 136, 96)),
    "purple": dict(base=(58, 28, 104), copper=(94, 58, 152), silk=(246, 242, 250), fr4=(170, 150, 110)),
    "blue":   dict(base=(14, 48, 92), copper=(34, 88, 142), silk=(242, 244, 248), fr4=(180, 160, 110)),
    "red":    dict(base=(128, 14, 22), copper=(178, 44, 40), silk=(246, 244, 240), fr4=(196, 150, 120)),
    # white mask: fabs print black silkscreen on it
    "white":  dict(base=(222, 224, 220), copper=(238, 238, 234), silk=(26, 26, 30), fr4=(214, 204, 176)),
}
FINISH = {
    "enig": dict(exp=(214, 176, 88), hi=(244, 214, 136)),     # gold
    "hasl": dict(exp=(176, 178, 176), hi=(222, 224, 222)),    # tin/solder
}
def mm(v): return v * PXMM

def octi(pts):
    out = [pts[0]]
    for (xa, ya), (xb, yb) in zip(pts, pts[1:]):
        dx, dy = xb - xa, yb - ya; m = min(abs(dx), abs(dy))
        out += [(xa + math.copysign(m, dx), ya + math.copysign(m, dy)), (xb, yb)]
    return out

class Board:
    def __init__(self, w_mm, h_mm, mask="green", seed=1, corner_mm=3.0, tent_vias=False):
        random.seed(seed); np.random.seed(seed)
        self.tent_vias = bool(tent_vias)   # True: no solder-mask opening over any decorative/stitching via
        self.wmm, self.hmm, self.corner = w_mm, h_mm, corner_mm
        self.W, self.H = int(mm(w_mm)), int(mm(h_mm))
        self.pal = MASKS[mask]
        L = lambda: Image.new("L", (self.W, self.H), 0)
        self.cu, self.gap, self.mo, self.silk, self.bcu, self.bmo = L(), L(), L(), L(), L(), L()
        self.art_cu = L()          # copper added after the pour (art), already has its own gap
        # back side art (bool arrays in BOARD coordinates; the back_* methods take viewer-side
        # coordinates and mirror them, so text and logos read correctly when you flip the board)
        self.b_art = np.zeros((self.H, self.W), bool)
        self.b_gap = np.zeros((self.H, self.W), bool)
        self.b_mo = np.zeros((self.H, self.W), bool)
        self.b_silk = np.zeros((self.H, self.W), bool)
        self.keepout = np.zeros((self.H, self.W), bool)   # art_region(): no pour on either side inside this
        self.via_pts = []          # (x_px, y_px, pad_radius_px) of every via, to prove tenting in finalize()
        D = ImageDraw.Draw
        self.dcu, self.dgap, self.dmo, self.dsilk, self.dbcu, self.dbmo, self.dart = map(D, (self.cu, self.gap, self.mo, self.silk, self.bcu, self.bmo, self.art_cu))
        self.drills = []           # (x_px, y_px, drill_mm, plated)
        self.occ = np.zeros((self.H // G + 1, self.W // G + 1), bool)
        e = int(mm(1.5) / G)
        self.occ[:e] = self.occ[-e:] = True; self.occ[:, :e] = self.occ[:, -e:] = True
        self.n = {}

    def ref(self, k):
        used = getattr(self, "used", set())
        while True:
            self.n[k] = self.n.get(k, 0) + 1
            r = f"{k}{self.n[k]}"
            if r not in used: break
        used.add(r); self.used = used; return r
    def claim(self, r):
        self.used = getattr(self, "used", set()); self.used.add(r); return r

    # ---------------- occupancy ----------------
    def occ_box(self, x0, y0, x1, y1, clear=0.3):
        c = mm(clear)
        a, b_, c_, d = int((x0 - c) / G), int((y0 - c) / G), int((x1 + c) / G) + 1, int((y1 + c) / G) + 1
        self.occ[max(b_, 0):d, max(a, 0):c_] = True
    def box_free(self, x0, y0, x1, y1, clear=0.3):
        c = mm(clear)
        a, b_, c_, d = int((x0 - c) / G), int((y0 - c) / G), int((x1 + c) / G) + 1, int((y1 + c) / G) + 1
        if a < 0 or b_ < 0 or c_ >= self.occ.shape[1] or d >= self.occ.shape[0]: return False
        return not self.occ[b_:d, a:c_].any()
    def lines_mask(self, lines, w):
        tmp = Image.new("L", (self.occ.shape[1], self.occ.shape[0]), 0); d = ImageDraw.Draw(tmp)
        for ln in lines:
            d.line([(x / G, y / G) for x, y in ln], fill=1, width=max(1, int(math.ceil(mm(w) / G))))
            for x, y in (ln[0], ln[-1]):
                r = mm(w) / G / 2; d.ellipse([x / G - r, y / G - r, x / G + r, y / G + r], fill=1)
        return np.array(tmp) > 0
    def mark_mask_px(self, mask_full, clear=0.4):
        small = cv2.resize(mask_full.astype(np.uint8), (self.occ.shape[1], self.occ.shape[0]), interpolation=cv2.INTER_AREA) > 0
        self.occ |= ndi.binary_dilation(small, iterations=max(1, int(mm(clear) / G)))

    # ---------------- copper primitives ----------------
    def trace(self, pts, w=0.25, clear=0.2, layer="F"):
        w = max(w, 0.22)          # diagonal runs stair-step at 40 um/px and the Gerber trace trims ~0.02 mm: keep margin over 0.15
        d = self.dcu if layer == "F" else self.dbcu
        W = mm(w); d.line(pts, fill=255, width=int(round(W)), joint="curve")
        for x, y in pts: d.ellipse([x - W / 2, y - W / 2, x + W / 2, y + W / 2], fill=255)
        if layer == "F":
            g = mm(w + 2 * clear); self.dgap.line(pts, fill=255, width=int(g), joint="curve")
            for x, y in pts: self.dgap.ellipse([x - g / 2, y - g / 2, x + g / 2, y + g / 2], fill=255)

    def via(self, x, y, d=0.6, drill=0.3, tented=False):
        r = mm(d) / 2
        for dr in (self.dcu, self.dbcu): dr.ellipse([x - r, y - r, x + r, y + r], fill=255)
        g = r + mm(0.25); self.dgap.ellipse([x - g, y - g, x + g, y + g], fill=255)
        self.via_pts.append((x, y, r))
        if not (tented or self.tent_vias):
            m = r + mm(0.05)
            self.dmo.ellipse([x - m, y - m, x + m, y + m], fill=255)
        self.drills.append((x, y, drill, True))

    def pad(self, x, y, w, h, shape="rect", clear=0.2, exp=0.05):
        hw, hh = mm(w) / 2, mm(h) / 2
        f = {"rect": self.dcu.rectangle, "round": self.dcu.ellipse}
        if shape == "rrect":
            rr = min(hw, hh) * .5
            self.dcu.rounded_rectangle([x - hw, y - hh, x + hw, y + hh], rr, fill=255)
        else: f[shape]([x - hw, y - hh, x + hw, y + hh], fill=255)
        e = mm(exp); g = mm(clear)
        (self.dmo.ellipse if shape == "round" else self.dmo.rectangle)([x - hw - e, y - hh - e, x + hw + e, y + hh + e], fill=255)
        self.dgap.rectangle([x - hw - g, y - hh - g, x + hw + g, y + hh + g], fill=255)

    def tht(self, x, y, d=1.7, drill=1.0, square=False):
        r = mm(d) / 2
        for dr in (self.dcu, self.dbcu):
            (dr.rectangle if square else dr.ellipse)([x - r, y - r, x + r, y + r], fill=255)
        m = r + mm(.05)
        for dr in (self.dmo, self.dbmo):
            (dr.rectangle if square else dr.ellipse)([x - m, y - m, x + m, y + m], fill=255)
        g = r + mm(.3); self.dgap.ellipse([x - g, y - g, x + g, y + g], fill=255)
        self.drills.append((x, y, drill, True))

    # ---------------- silkscreen ----------------
    def sline(self, pts, w=0.2): self.dsilk.line(pts, fill=255, width=max(2, int(round(mm(w)))), joint="curve")
    def srect(self, x0, y0, x1, y1, w=0.2): self.dsilk.rectangle([x0, y0, x1, y1], outline=255, width=max(2, int(round(mm(w)))))
    def scircle(self, x, y, r_mm, w=0.2):
        r = mm(r_mm); self.dsilk.ellipse([x - r, y - r, x + r, y + r], outline=255, width=max(2, int(round(mm(w)))))
    def sdot(self, x, y, r_mm=0.3):
        r = mm(r_mm); self.dsilk.ellipse([x - r, y - r, x + r, y + r], fill=255)
    def stext(self, x, y, s, h_mm=1.0, anchor="mm", font=None):
        f = fonts.get_font(int(mm(h_mm) * 1.38))
        sw = 1 if (h_mm < 1.6 or not fonts.find_font_path()) else 0   # small/plain text: thicken 0.04 mm so thin glyph parts stay >= 0.15 mm
        self.dsilk.text((x, y), s, font=f, fill=255, anchor=anchor, stroke_width=sw)

    # ---------------- helpers ----------------
    def stub_via(self, x, y, dx, dy, L, w=0.2):
        ex, ey = x + dx * mm(L), y + dy * mm(L)
        self.trace([(x, y), (ex, ey)], w); self.via(ex, ey)
        return ex, ey

    def place(self, w_mm, h_mm, at=None, clear=1.0, tries=80):
        if at and getattr(self, "near", False):
            for rad in np.arange(0, mm(15), mm(.5)):
                for a in np.linspace(0, 2 * math.pi, 16, endpoint=False):
                    cx, cy = at[0] + rad * math.cos(a), at[1] + rad * math.sin(a)
                    x0, y0, x1, y1 = cx - mm(w_mm) / 2, cy - mm(h_mm) / 2, cx + mm(w_mm) / 2, cy + mm(h_mm) / 2
                    if self.box_free(x0, y0, x1, y1, clear):
                        self.occ_box(x0, y0, x1, y1, .3); return cx, cy
                    if rad == 0: break
            return None
        for _ in range(1 if at else tries):
            cx, cy = at if at else (random.uniform(4, self.wmm - 4) * PXMM, random.uniform(4, self.hmm - 4) * PXMM)
            x0, y0, x1, y1 = cx - mm(w_mm) / 2, cy - mm(h_mm) / 2, cx + mm(w_mm) / 2, cy + mm(h_mm) / 2
            if at or self.box_free(x0, y0, x1, y1, clear):
                self.occ_box(x0, y0, x1, y1, .3)
                return cx, cy
        return None

    def bus_from(self, starts, direction, pitch_mm, w=0.2, segs=None, trim_mm=1.2, end_vias=True, tries=25, fan_pitch=0.65, start_vias=False):
        """Parallel traces leaving pads (starts) in a direction, bending together at 45 deg.
        Fine-pitch groups (<0.6 mm) first fan out to fan_pitch so end vias clear their neighbours."""
        dirs = [(1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0), (-1, -1), (0, -1), (1, -1)]
        di0 = dirs.index(direction)
        if pitch_mm < 0.6 and len(starts) > 1:
            ux, uy = direction
            cx = sum(p[0] for p in starts) / len(starts); cy = sum(p[1] for p in starts) / len(starts)
            k = fan_pitch / pitch_mm
            fanned, paths = [], []
            maxd = max(abs((sx - cx) * (k - 1)) + abs((sy - cy) * (k - 1)) for sx, sy in starts)
            L = maxd + mm(.4)
            for sx, sy in starts:
                tx = cx + (sx - cx) * k + ux * L; ty = cy + (sy - cy) * k + uy * L
                a = (sx + ux * mm(.2), sy + uy * mm(.2))
                dlat = math.hypot(tx - ux * L - sx, ty - uy * L - sy)
                lx, ly = (tx - ux * L - sx), (ty - uy * L - sy)
                n_ = math.hypot(lx, ly) or 1
                b_ = (a[0] + lx + ux * dlat, a[1] + ly + uy * dlat)   # 45-degree leg
                paths.append([(sx, sy), a, b_, (tx, ty)]); fanned.append((tx, ty))
            m = self.lines_mask([p[1:] for p in paths], w + .3)
            ok = self.bus_from(fanned, direction, fan_pitch, w, segs, 0.0, end_vias, tries)
            if ok:
                for p in paths: self.trace(p, w, .15)
                self.occ |= m
            return ok
        cx = sum(p[0] for p in starts) / len(starts); cy = sum(p[1] for p in starts) / len(starts)
        for t in range(tries):
            pts = [(cx, cy)]; x, y = cx, cy; di = di0
            plan = segs or [random.uniform(1.5, 3.5)] + [random.uniform(2.5, random.choice([8, 12, 22])) for _ in range(random.randint(1, 4))]
            for k, L in enumerate(plan):
                dx, dy = dirs[di]; n = math.hypot(dx, dy)
                x += dx / n * mm(L); y += dy / n * mm(L); pts.append((x, y))
                di = (di + random.choice([1, -1])) % 8
            spine = LineString(pts)
            # signed offsets of each start relative to the spine's first segment
            ux, uy = dirs[di0][0] / math.hypot(*dirs[di0]), dirs[di0][1] / math.hypot(*dirs[di0])
            nx, ny = -uy, ux
            lines = []
            for (sx, sy) in starts:
                off = (sx - cx) * nx + (sy - cy) * ny
                if abs(off) < 1e-3: ln = spine
                else:
                    ln = spine.offset_curve(off, join_style=2, mitre_limit=4)
                    if ln.is_empty or ln.geom_type != "LineString": break
                    c0 = ln.coords[0]
                    if math.hypot(c0[0] - sx, c0[1] - sy) > 2:
                        ln = spine.offset_curve(-off, join_style=2, mitre_limit=4)
                        if ln.is_empty or ln.geom_type != "LineString": break
                lines.append(ln)
            if len(lines) != len(starts): continue
            def ext_end(c, e_):
                (x1, y1), (x0, y0) = c[-1], c[-2]
                L = math.hypot(x1 - x0, y1 - y0) or 1
                return c[:-1] + [(x1 + (x1 - x0) / L * e_, y1 + (y1 - y0) / L * e_)]
            finals = []
            for i, ln in enumerate(lines):
                c = list(ln.coords)
                st = mm([0, .85, 1.7][i % 3]) if pitch_mm < 1.2 else 0
                if end_vias: c = ext_end(c, st)
                if start_vias: c = ext_end(c[::-1], st)[::-1]
                finals.append(c)
            check = []
            for c in finals:
                ls = LineString(c)
                if ls.length <= mm(trim_mm) + 2: break
                check.append(list(substring(ls, mm(trim_mm), ls.length).coords))
            if len(check) != len(finals): continue
            if not all(mm(2.2) < x < self.W - mm(2.2) and mm(2.2) < y < self.H - mm(2.2) for c in check for x, y in c): continue
            m = self.lines_mask(check, w + 0.5)
            ends = []
            for c in finals:
                if end_vias: ends.append(c[-1])
                if start_vias: ends.append(c[0])
            if ends:
                tmp = Image.new("L", (self.occ.shape[1], self.occ.shape[0]), 0); td = ImageDraw.Draw(tmp)
                r = mm(.3 + .3) / G
                for x, y in ends: td.ellipse([x / G - r, y / G - r, x / G + r, y / G + r], fill=1)
                m |= np.array(tmp) > 0
            if (m & self.occ).any(): continue
            self.occ |= m
            for c in finals:
                self.trace(c, w, .15)
                for e_ in ends:
                    pass
            for x, y in ends: self.via(x, y)
            return True
        return False

    # ---------------- parts ----------------
    def chip_2pad(self, kind="R", size="0603", at=None, vertical=None):
        vert = random.random() < .4 if vertical is None else vertical
        L, pw, ph, gap = {"0402": (1.0, .5, .55, .5), "0603": (1.6, .8, .9, .8), "0805": (2.0, 1.0, 1.3, 1.0)}[size]
        bw, bh = (L + 1.6, ph + 1.2) if not vert else (ph + 1.2, L + 1.6)
        p = self.place(bw + 4.8, bh + 1.4, at) if not vert else self.place(bw + 1.4, bh + 4.8, at)
        if not p: return None
        x, y = p; r = self.ref(kind)
        o = mm(gap / 2 + pw / 2)
        a, b = ((x - o, y), (x + o, y)) if not vert else ((x, y - o), (x, y + o))
        for q in (a, b): self.pad(*q, pw if not vert else ph, ph if not vert else pw, "rrect")
        hx, hy = mm(bw) / 2, mm(bh) / 2
        if not vert:
            self.sline([(x - hx + mm(.6), y - hy), (x + hx - mm(.6), y - hy)]); self.sline([(x - hx + mm(.6), y + hy), (x + hx - mm(.6), y + hy)])
            self.stext(x, y - hy - mm(.85), r, 1.0)
            self.stub_via(*a, -1, 0, random.choice([1.0, 1.6])); self.stub_via(*b, 1, 0, random.choice([1.0, 1.6]))
        else:
            self.sline([(x - hx, y - hy + mm(.6)), (x - hx, y + hy - mm(.6))]); self.sline([(x + hx, y - hy + mm(.6)), (x + hx, y + hy - mm(.6))])
            self.stext(x + hx + mm(.4), y, r, 1.0, "lm")
            self.stub_via(*a, 0, -1, random.choice([1.0, 1.6])); self.stub_via(*b, 0, 1, random.choice([1.0, 1.6]))
        return r

    def sot23(self, at=None):
        p = self.place(4.5, 6.5, at)
        if not p: return
        x, y = p; r = self.ref("Q")
        for (px, py, dy) in ((x - mm(.95), y + mm(1.1), 1), (x + mm(.95), y + mm(1.1), 1), (x, y - mm(1.1), -1)):
            self.pad(px, py, .6, .8); self.stub_via(px, py + dy * mm(.4), 0, dy, 1.0)
        self.srect(x - mm(1.5), y - mm(.6), x + mm(1.5), y + mm(.6)); self.stext(x + mm(2.0), y, r, 1.0, "lm")

    def soic(self, pins=8, at=None, label=None, bus=True):
        npp = pins // 2; pitch = 1.27
        w = (npp - 1) * pitch + 2.0
        p = self.place(w + 1.5, 7.5, at)
        if not p: return None
        x, y = p; r = self.claim(label) if label else self.ref("U")
        tops, bots = [], []
        for i in range(npp):
            px = x - mm((npp - 1) * pitch / 2) + i * mm(pitch)
            self.pad(px, y - mm(2.7), .6, 1.55, "rrect"); self.pad(px, y + mm(2.7), .6, 1.55, "rrect")
            tops.append((px, y - mm(3.4))); bots.append((px, y + mm(3.4)))
        self.srect(x - mm(w / 2), y - mm(1.75), x + mm(w / 2), y + mm(1.75)); self.sdot(x - mm(w / 2) + mm(.7), y + mm(1.0), .3)
        self.stext(x, y, r, 1.0)
        if bus:
            for side, d in ((tops, (0, -1)), (bots, (0, 1))):
                if not self.bus_from(side, d, pitch, .25):
                    for k, (px, py) in enumerate(side): self.stub_via(px, py, *d, [1.0, 1.9][k % 2])
        return r

    def qfn(self, n=32, pitch=0.5, body=5.0, at=None, label=None):
        per = n // 4
        p = self.place(body + 3, body + 3, at)
        if not p: return None
        x, y = p; r = self.claim(label) if label else self.ref("U")
        self.pad(x, y, body * .65, body * .65)
        for i in range(4):  # thermal vias in EP
            for j in range(4): pass
        for gx in (-1, 1):
            for gy in (-1, 1): self.via(x + gx * mm(body * .16), y + gy * mm(body * .16), .5, .25, tented=True) if False else None
        sides = {k: [] for k in "NSEW"}
        for i in range(per):
            o = mm((i - (per - 1) / 2) * pitch); e = mm(body / 2 - .1)
            self.pad(x + o, y - e, .25, .75, "rrect"); sides["N"].append((x + o, y - e - mm(.4)))
            self.pad(x + o, y + e, .25, .75, "rrect"); sides["S"].append((x + o, y + e + mm(.4)))
            self.pad(x - e, y + o, .75, .25, "rrect"); sides["W"].append((x - e - mm(.4), y + o))
            self.pad(x + e, y + o, .75, .25, "rrect"); sides["E"].append((x + e + mm(.4), y + o))
        h = mm(body / 2 + .45); c = mm(.9)
        for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            self.sline([(x + sx * h, y + sy * (h - c)), (x + sx * h, y + sy * h), (x + sx * (h - c), y + sy * h)])
        self.sdot(x - h - mm(.6), y - h - mm(.6), .3)
        self.stext(x, y + h + mm(1.3), r, 1.0)
        for k, d in (("N", (0, -1)), ("S", (0, 1)), ("W", (-1, 0)), ("E", (1, 0))):
            if random.random() < .85: self.bus_from(sides[k], d, pitch, .18)
        return r

    def lqfp(self, n=64, at=None, label=None, pitch=0.5):
        per = n // 4; body = per * pitch + 2.0
        span = body + 2.0
        p = self.place(span + 1, span + 1, at)
        if not p: return None
        x, y = p; r = self.claim(label) if label else self.ref("U")
        sides = {k: [] for k in "NSEW"}
        e = mm(body / 2 + .85)
        for i in range(per):
            o = mm((i - (per - 1) / 2) * pitch)
            self.pad(x + o, y - e, .28, 1.4, "rrect"); sides["N"].append((x + o, y - e - mm(.7)))
            self.pad(x + o, y + e, .28, 1.4, "rrect"); sides["S"].append((x + o, y + e + mm(.7)))
            self.pad(x - e, y + o, 1.4, .28, "rrect"); sides["W"].append((x - e - mm(.7), y + o))
            self.pad(x + e, y + o, 1.4, .28, "rrect"); sides["E"].append((x + e + mm(.7), y + o))
        h = mm(body / 2); c = mm(1.0)
        self.dsilk.polygon([(x - h + c, y - h), (x + h, y - h), (x + h, y + h), (x - h, y + h), (x - h, y - h + c)], outline=255, width=int(mm(.2)))
        self.sdot(x - h + mm(1.6), y - h + mm(1.6), .45)
        self.stext(x, y - mm(.9), r, 1.6)
        if per >= 16: self.stext(x, y + mm(1.4), "CORTEX-M4", 1.0)
        for k, d in (("N", (0, -1)), ("S", (0, 1)), ("W", (-1, 0)), ("E", (1, 0))):
            groups = [sides[k][i:i + per // 2] for i in (0, per // 2)] if random.random() < .6 else [sides[k]]
            for gp in groups:
                self.bus_from(gp, d, pitch, .2)
        # decoupling caps at the corners
        prev = getattr(self, "near", False); self.near = True
        for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            self.chip_2pad("C", "0402", at=(x + sx * (e + mm(3.2)), y + sy * (e + mm(3.2))), vertical=False)
        self.near = prev
        return r

    def bga(self, nx=8, pitch=1.0, at=None, label=None):
        s = (nx - 1) * pitch
        p = self.place(s + 6, s + 6, at)
        if not p: return None
        x, y = p; r = self.claim(label) if label else self.ref("U")
        cells = []
        for i in range(nx):
            for j in range(nx):
                px, py = x + mm((i - (nx - 1) / 2) * pitch), y + mm((j - (nx - 1) / 2) * pitch)
                self.pad(px, py, .45, .45, "round", clear=.15)
                cells.append((i, j, px, py))
        # dogbones for inner balls, straight escape for outer ring
        for i, j, px, py in cells:
            outer = i in (0, nx - 1) or j in (0, nx - 1)
            if outer:
                dx = -1 if i == 0 else 1 if i == nx - 1 else 0
                dy = -1 if j == 0 else 1 if j == nx - 1 else 0
                if dx and dy: dx, dy = dx, dy
                L = 1.6 + ((i + j) % 2) * 1.0
                n = math.hypot(dx, dy)
                ex, ey = px + dx / n * mm(L), py + dy / n * mm(L)
                self.trace([(px, py), (ex, ey)], .2, .15); self.via(ex, ey)
            elif (i + j) % 1 == 0 and not (i in (1, nx - 2) and j in (1, nx - 2) and False):
                qx = -1 if i < nx / 2 else 1; qy = -1 if j < nx / 2 else 1
                vx, vy = px + qx * mm(pitch / 2), py + qy * mm(pitch / 2)
                if i in (1, nx - 2) or j in (1, nx - 2) or (i + j) % 2 == 0:
                    self.trace([(px, py), (vx, vy)], .2, .12); self.via(vx, vy, .55, .3)
        h = mm(s / 2 + 1.0)
        self.srect(x - h, y - h, x + h, y + h)
        self.dsilk.polygon([(x - h, y - h), (x - h + mm(1.4), y - h), (x - h, y - h + mm(1.4))], fill=255)
        self.stext(x, y + h + mm(1.3), r, 1.0)
        self.occ_box(x - h - mm(3.5), y - h - mm(3.5), x + h + mm(3.5), y + h + mm(3.5), 0)
        return r

    def crystal(self, at=None):
        p = self.place(8.0, 5.0, at)
        if not p: return
        x, y = p; r = self.ref("Y")
        for sx in (-1, 1):
            for sy in (-1, 1):
                self.pad(x + sx * mm(1.1), y + sy * mm(.8), 1.4, 1.15, "rrect")
                self.stub_via(x + sx * mm(1.1) + sx * mm(.7), y + sy * mm(.8), sx, 0, 1.0)
        self.srect(x - mm(2.4), y - mm(1.9), x + mm(2.4), y + mm(1.9)); self.sdot(x - mm(2.9), y + mm(1.4), .3)
        self.stext(x, y - mm(3.0), r, 1.0)

    def inductor(self, at=None):
        p = self.place(7, 7, at)
        if not p: return
        x, y = p; r = self.ref("L")
        self.pad(x - mm(1.9), y, 1.5, 3.6, "rrect"); self.pad(x + mm(1.9), y, 1.5, 3.6, "rrect")
        self.trace([(x - mm(2.6), y), (x - mm(4.2), y)], .8); self.trace([(x + mm(2.6), y), (x + mm(4.2), y)], .8)
        for k in (-1, 0, 1):
            self.via(x - mm(4.2), y + k * mm(1.0)); self.via(x + mm(4.2), y + k * mm(1.0))
        self.srect(x - mm(2.9), y - mm(2.9), x + mm(2.9), y + mm(2.9)); self.scircle(x, y, 1.6)
        self.stext(x, y - mm(3.9), r, 1.0)

    def header_tht(self, n=4, at=None, label=None, vertical=False):
        L = (n - 1) * 2.54
        p = self.place(3.4 if vertical else L + 3.4, L + 3.4 if vertical else 3.4, at)
        if not p: return
        x, y = p; r = self.claim(label) if label else self.ref("J")
        for i in range(n):
            o = mm((i - (n - 1) / 2) * 2.54)
            px, py = (x, y + o) if vertical else (x + o, y)
            self.tht(px, py, 1.7, 1.0, square=(i == 0))
        hw, hh = (mm(1.4), mm(L / 2 + 1.4)) if vertical else (mm(L / 2 + 1.4), mm(1.4))
        self.srect(x - hw, y - hh, x + hw, y + hh)
        self.stext(x - hw - mm(.5), y, r, 1.0, "rm") if vertical else self.stext(x, y - hh - mm(1.0), r, 1.0)

    def swd(self, at=None):
        p = self.place(9, 6, at)
        if not p: return
        x, y = p; r = self.ref("J")
        for i in range(5):
            for sy in (-1, 1):
                px, py = x + mm((i - 2) * 1.27), y + sy * mm(1.95)
                self.pad(px, py, .76, 2.4, "rrect")
        self.srect(x - mm(4.0), y - mm(1.0), x + mm(4.0), y + mm(1.0)); self.sdot(x - mm(4.6), y + mm(2.3), .3)
        self.stext(x, y, "SWD", 1.0); self.stext(x + mm(5.2), y, r, 1.0, "lm")

    def usb_c(self, x, edge_y):
        r = self.ref("J")
        y = edge_y - mm(4.5)
        for k in range(12):
            self.pad(x - mm(2.75) + k * mm(.5), y - mm(1.0), .3, 1.15)
        for sx in (-1, 1):
            self.tht(x + sx * mm(4.32), y - mm(.4), 1.2, .65)
            self.tht(x + sx * mm(4.32), y + mm(3.6), 1.2, .65)
        self.occ_box(x - mm(5.5), y - mm(2.5), x + mm(5.5), edge_y, .2)
        self.sline([(x - mm(4.5), y - mm(2.4)), (x + mm(4.5), y - mm(2.4))])
        self.stext(x - mm(6.6), y + mm(1.4), r, 1.0)
        return [(x - mm(2.75) + k * mm(.5), y - mm(1.6)) for k in range(12)]

    def test_point(self, at=None):
        p = self.place(2.4, 3.4, at)
        if not p: return
        x, y = p; r = self.ref("TP")
        self.pad(x, y, 1.0, 1.0, "round"); self.scircle(x, y, .9)
        self.stext(x, y + mm(1.9), r, 1.0)

    def fiducial(self, x, y):
        self.occ_box(x - mm(1.5), y - mm(1.5), x + mm(1.5), y + mm(1.5), .2)
        self.dcu.ellipse([x - mm(.5), y - mm(.5), x + mm(.5), y + mm(.5)], fill=255)
        self.dmo.ellipse([x - mm(1.0), y - mm(1.0), x + mm(1.0), y + mm(1.0)], fill=255)
        self.dgap.ellipse([x - mm(1.3), y - mm(1.3), x + mm(1.3), y + mm(1.3)], fill=255)

    def mount_hole(self, x, y, d=3.2):
        ring = mm(d / 2 + .9)
        for dr in (self.dcu, self.dbcu): dr.ellipse([x - ring, y - ring, x + ring, y + ring], fill=255)
        for dr in (self.dmo, self.dbmo): dr.ellipse([x - ring - mm(.05), y - ring - mm(.05), x + ring + mm(.05), y + ring + mm(.05)], fill=255)
        g = ring + mm(.4); self.dgap.ellipse([x - g, y - g, x + g, y + g], fill=255)
        self.drills.append((x, y, d, True))
        self.occ_box(x - ring - mm(1.5), y - ring - mm(1.5), x + ring + mm(1.5), y + ring + mm(1.5), 0)

    def meanders(self, n=3, at=None):
        amp, per, length = 1.0, 1.0, random.uniform(10, 16)
        h = n * (2 * amp + .9)
        p = self.place(length + 4, h + 1, at)
        if not p: return
        x, y = p
        for k in range(n):
            yc = y - mm(h / 2) + mm(amp + .45) + k * mm(2 * amp + .9)
            x0 = x - mm(length / 2)
            pts = [(x0 - mm(1.5), yc), (x0, yc)]
            cx = x0; up = True
            while cx < x + mm(length / 2) - mm(per):
                yy = yc - mm(amp) if up else yc + mm(amp)
                pts += [(cx, yy), (cx + mm(per / 2), yy), (cx + mm(per / 2), yc)]
                cx += mm(per / 2); up = not up
            pts += [(x + mm(length / 2) + mm(1.5), yc)]
            self.trace(pts, .2, .15)
            self.via(*pts[0]); self.via(*pts[-1])

    # ---------------- art ----------------
    def _grow(self, m, r_mm):
        """Circular dilation by r_mm."""
        return ndi.distance_transform_edt(~m) <= mm(r_mm)

    def art_region(self, mask_full, clear=0.5):
        """Reserve an art region: no auto parts/buses (placement), and no copper pour on either side
        within `clear` mm of it (applied in finalize(): front pour, back pour and stitching vias)."""
        self.mark_mask_px(mask_full, clear + .3)
        self.keepout |= self._grow(mask_full.astype(bool), clear)

    def art_copper(self, mask_full, exposed=True, halo=0.45):
        """Top-side art copper: its own pour clearance (halo, mm) and optional mask opening."""
        self.art_cu.paste(255, (0, 0), Image.fromarray((mask_full * 255).astype(np.uint8)))
        self.gap.paste(255, (0, 0), Image.fromarray((self._grow(mask_full, halo) * 255).astype(np.uint8)))
        if exposed:
            ex = ndi.distance_transform_edt(~mask_full) <= 1.0
            self.mo.paste(255, (0, 0), Image.fromarray((ex * 255).astype(np.uint8)))

    def art_silk(self, mask_full):
        self.silk.paste(255, (0, 0), Image.fromarray((mask_full * 255).astype(np.uint8)))

    def back_art_copper(self, mask_view, exposed=True, halo=0.45):
        m = mask_view[:, ::-1]
        self.b_art |= m
        self.b_gap |= self._grow(m, halo)
        if exposed:
            self.b_mo |= ndi.distance_transform_edt(~m) <= 1.0

    def back_art_silk(self, mask_view):
        self.b_silk |= mask_view[:, ::-1]

    def back_stext(self, x, y, s, h_mm=1.0, anchor="mm"):
        im = Image.new("L", (self.W, self.H), 0)
        ImageDraw.Draw(im).text((x, y), s, font=fonts.get_font(int(mm(h_mm) * 1.38)), fill=255, anchor=anchor,
                                stroke_width=1 if (h_mm < 1.6 or not fonts.find_font_path()) else 0)
        self.b_silk |= (np.array(im) > 127)[:, ::-1]

    # ---------------- populate ----------------
    def random_bus(self, n=None):
        n = n or random.choice([2, 3, 4, 4, 5, 6, 8, 10])
        dirs = [(1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0), (-1, -1), (0, -1), (1, -1)]
        for _ in range(30):
            cx, cy = random.uniform(5, self.wmm - 5) * PXMM, random.uniform(5, self.hmm - 5) * PXMM
            d = random.choice(dirs[::2] * 2 + dirs[1::2])
            ux, uy = d[0] / math.hypot(*d), d[1] / math.hypot(*d); nx, ny = -uy, ux
            pitch = random.choice([.65, .65, .8, 1.0])
            starts = [(cx + nx * mm((i - (n - 1) / 2) * pitch), cy + ny * mm((i - (n - 1) / 2) * pitch)) for i in range(n)]
            if not self.box_free(min(s[0] for s in starts) - mm(1), min(s[1] for s in starts) - mm(1), max(s[0] for s in starts) + mm(1), max(s[1] for s in starts) + mm(1), .3): continue
            if self.bus_from(starts, d, pitch, random.choice([.2, .25]), trim_mm=0, tries=6, start_vias=True):
                return True
        return False

    def populate(self, mcus=2, buses=120, parts=70, small=80):
        """Fill free space with a believable circuit. Counts scale with the board area by the caller."""
        for _ in range(mcus):
            random.choice([lambda: self.lqfp(48), lambda: self.qfn(32), lambda: self.bga(6)])()
        for _ in range(buses): self.random_bus()
        for _ in range(parts):
            r = random.random()
            if r < .40: self.chip_2pad(random.choice("RRCC"), random.choice(["0402", "0603", "0603", "0805"]))
            elif r < .52: self.soic(random.choice([8, 8, 14]))
            elif r < .62: self.qfn(random.choice([16, 20, 24]), .5, random.choice([3.0, 4.0]))
            elif r < .69: self.sot23()
            elif r < .74: self.crystal()
            elif r < .78: self.inductor()
            elif r < .86: self.meanders(random.choice([2, 3, 4]))
            else: self.test_point()
        for _ in range(buses // 2): self.random_bus()
        for _ in range(buses // 2): self.random_bus(random.choice([2, 3]))
        for _ in range(small): self.chip_2pad(random.choice("RC"), "0402")
        for _ in range(buses // 2): self.random_bus(2)

    # ---------------- finalize: pour, composite layers ----------------
    def _drop_islands(self, pr, min_mm=1.2):
        lab, n = ndi.label(pr)
        if not n: return pr
        sizes = ndi.sum(pr, lab, range(1, n + 1))
        return np.isin(lab, 1 + np.where(sizes > mm(min_mm) ** 2)[0])

    def finalize(self, pour=True, stitch_mm=3.0, back_hatch=True):
        W, H = self.W, self.H
        edge = np.array(Image.new("L", (W, H), 255)) > 0
        k = Image.new("L", (W, H), 0)
        ImageDraw.Draw(k).rounded_rectangle([mm(.8), mm(.8), W - mm(.8), H - mm(.8)], mm(self.corner), fill=255)
        edge = np.array(k) == 0                     # True outside the pour area
        gap = (np.array(self.gap) > 127) | self.keepout
        cu = np.array(self.cu) > 127
        bkeep = self._grow(self.b_art, 1.0) if self.b_art.any() else None
        silk_any = (np.array(self.silk) > 127) | self.b_silk
        skeep = self._grow(silk_any, 0.7) if silk_any.any() else None     # no vias through silkscreen
        # tented boards: never put a stitching via inside an art mask opening (it would show through)
        mkeep = self._grow(np.array(self.mo) > 127, 0.4) if (self.tent_vias and (np.array(self.mo) > 127).any()) else None
        if pour:
            pr = ~gap & ~edge
            pr = ndi.binary_opening(pr, iterations=int(mm(.12)))       # no slivers
            pr = self._drop_islands(pr)
            cu |= pr
            # stitching vias on a staggered grid inside the top pour
            ps = ndi.binary_erosion(pr[::G, ::G], iterations=int(mm(.75) / G) + 1)
            st = int(mm(stitch_mm) / G)
            for yy in range(0, ps.shape[0], st):
                for xx in range((yy // st % 2) * st // 2, ps.shape[1], st):
                    if ps[yy, xx] and not (bkeep is not None and bkeep[yy * G, xx * G]) \
                            and not (skeep is not None and skeep[yy * G, xx * G]) \
                            and not (mkeep is not None and mkeep[yy * G, xx * G]):
                        self.via(xx * G, yy * G)
            cu |= np.array(self.cu) > 127
        cu |= np.array(self.art_cu) > 127
        CU = cu
        MO = (np.array(self.mo) > 127)
        SILK = (np.array(self.silk) > 127) & ~MO
        # ---- back: ground pour with the mirrored art as an inlay
        bcu = np.array(self.bcu) > 127
        if pour:
            pb = ~(self.b_gap | self.keepout) & ~edge
            pb = ndi.binary_opening(pb, iterations=int(mm(.12)))
            pb = self._drop_islands(pb)
            if back_hatch:
                # cross-hatched ground pour: lighter, and a nicer back. Keep 0.3 mm off every via/pad.
                p_, w_ = int(mm(1.3)), int(mm(.32))
                xs, ys = np.arange(W)[None, :], np.arange(H)[:, None]
                pat = (((xs + ys) % p_) < w_) | (((xs - ys) % p_) < w_)
                pb = pb & pat & ~self._grow(bcu | self.b_art, 0.3)
                pb = cv2.morphologyEx(pb.astype(np.uint8), cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (int(mm(.2)) | 1,) * 2)) > 0
                pb = self._drop_islands(pb, .8)
                # the hatch is decoration: drop any hatch bit that would break width/space rules
                from drc import narrow, _clusters
                for _ in range(5):
                    tot = bcu | pb | self.b_art
                    lab, ids = _clusters(narrow(tot, .15 + .04))
                    lab2, ids2 = _clusters(narrow(~tot, .15 + .04))
                    if not ids and not ids2: break
                    bad = np.isin(lab, ids) | np.isin(lab2, ids2)
                    pb = pb & ~ndi.binary_dilation(bad, iterations=4)
                    # the cut leaves acute tips: round them off so no sliver is left behind
                    pb = cv2.morphologyEx(pb.astype(np.uint8), cv2.MORPH_OPEN,
                                          cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))) > 0
            bcu = bcu | pb
        BCU = bcu | self.b_art
        BMO = (np.array(self.bmo) > 127) | self.b_mo
        BSILK = self.b_silk & ~BMO
        holes = Image.new("L", (W, H), 0); hd = ImageDraw.Draw(holes)
        for x, y, d, _ in self.drills:
            r = mm(d) / 2; hd.ellipse([x - r, y - r, x + r, y + r], fill=255)
        HOLES = np.array(holes) > 127
        halo = ndi.binary_dilation(HOLES, iterations=int(mm(.2)))
        SILK &= ~halo; BSILK &= ~halo
        # silk clipped by holes/mask can leave hairline slivers the fab would drop anyway: remove them
        ks = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (4, 4))
        SILK = cv2.morphologyEx(SILK.astype(np.uint8), cv2.MORPH_OPEN, ks) > 0
        BSILK = cv2.morphologyEx(BSILK.astype(np.uint8), cv2.MORPH_OPEN, ks) > 0
        # glyph waists (B, 8, S ...) at small sizes can pinch below the stroke rule: thicken just the pinch
        from drc import narrow, _clusters
        def repair(S, keep):
            for _ in range(3):
                lab, ids = _clusters(narrow(S, 0.15 + 0.04))
                if not ids: break
                S = S | (ndi.binary_dilation(np.isin(lab, ids), iterations=2) & keep)
            return S
        SILK = repair(SILK, ~MO & ~halo)
        BSILK = repair(BSILK, ~BMO & ~halo)
        # board-edge clearance: copper/mask 0.5 mm, silk 0.6 mm, holes fully inside
        def inset(v):
            kk = Image.new("L", (W, H), 0)
            ImageDraw.Draw(kk).rounded_rectangle([mm(v), mm(v), W - mm(v), H - mm(v)], max(1, mm(self.corner - v)), fill=255)
            return np.array(kk) > 0
        k5, k6 = inset(.5), inset(.6)
        CU &= k5; BCU &= k5; MO &= k5; BMO &= k5; SILK &= k6; BSILK &= k6
        # art copper can leave hairline necks or hairline gaps where letters/rings nearly touch (small boards):
        # thicken the neck / close the gap, only inside the art's bounding box, then the DRC has the last word
        art_any = np.array(self.art_cu) > 127
        if art_any.any() or self.b_art.any():
            ys, xs = np.nonzero(art_any | self.b_art)
            pad_ = int(mm(4))
            y0, y1 = max(ys.min() - pad_, 0), min(ys.max() + pad_, H)
            x0, x1 = max(xs.min() - pad_, 0), min(xs.max() + pad_, W)
            from drc import narrow, _clusters
            hole_keep = ~ndi.binary_dilation(HOLES, iterations=2)
            zone = (self._grow(art_any | self.b_art, 1.5))[y0:y1, x0:x1]     # only touch the art's own copper
            def fix(L):
                c = L[y0:y1, x0:x1].copy(); keep = hole_keep[y0:y1, x0:x1]
                for _ in range(4):
                    lab, ids = _clusters(narrow(c, 0.15))
                    lab2, ids2 = _clusters(narrow(~c, 0.15))
                    ids = [i for i in ids if zone[lab == i].any()]
                    ids2 = [i for i in ids2 if zone[lab2 == i].any()]
                    if not ids and not ids2: break
                    c = c | (ndi.binary_dilation(np.isin(lab, ids), iterations=2) & keep & zone) \
                          | (ndi.binary_dilation(np.isin(lab2, ids2), iterations=1) & keep & zone)
                L = L.copy(); L[y0:y1, x0:x1] = c
                return L
            CU = fix(CU) & k5; BCU = fix(BCU) & k5
        # the tips of pour clearance channels taper to hairline gaps: close those (art has no nets, so merging is harmless)
        from drc import narrow, _clusters
        def close_tips(L):
            L = L.copy()
            for _ in range(3):
                lab, ids = _clusters(narrow(~L, 0.15 - 0.02))
                if not ids: break
                L |= ndi.binary_dilation(np.isin(lab, ids), iterations=1) & ~HOLES & k5
            return L
        CU = close_tips(CU); BCU = close_tips(BCU)
        def inside(x, y, d):
            m = mm(d / 2 + .6)
            return m < x < W - m and m < y < H - m
        self.drills = [t for t in self.drills if inside(t[0], t[1], t[2])]
        hh = Image.new("L", (W, H), 0); hd = ImageDraw.Draw(hh)
        for x, y, d, _ in self.drills:
            r = mm(d) / 2; hd.ellipse([x - r, y - r, x + r, y + r], fill=255)
        self.HOLES = np.array(hh) > 127
        # tenting proof: with tent_vias, no via centre may sit inside a front mask opening
        vp = [(x, y) for x, y, _ in self.via_pts if inside(x, y, 0.3)]
        self.exposed_vias = sum(1 for x, y in vp if 0 <= int(y) < H and 0 <= int(x) < W and MO[int(y), int(x)])
        self.via_count = len(vp)
        self.CU, self.BCU, self.MO, self.BMO, self.SILK, self.BSILK = CU, BCU, MO, BMO, SILK, BSILK

    def layers(self):
        return {"F_Cu": self.CU, "B_Cu": self.BCU, "F_Mask": self.MO, "B_Mask": self.BMO,
                "F_Silk": self.SILK, "B_Silk": self.BSILK}
