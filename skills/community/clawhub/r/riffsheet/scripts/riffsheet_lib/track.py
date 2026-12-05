"""`track`: a region followed frame by frame against a reference frame.

For every frame of a window: whether the region's own pixels are there (`present`, their similarity to the
reference once placed), where they are, how large and how turned (`dx`, `dy`, `scale`, `rot`, a similarity fit
of those pixels against the reference, so the picture behind may move), how visible (`opacity`, how strongly
the frame's pixels follow the reference's contrast), their mean color, and what the fit leaves unexplained
(`residual`). The frames are then cut into absent / enter / hold / move / change / exit; each move gets its
length, start and end, overshoot and, over 4 frames or more, a CSS cubic-bezier ease. The camera is measured by
`camera` (camerafollow.py), on what the agent leaves in as the background.

Everything runs on small pictures: ffmpeg crops and scales the window once (an analysis size, its half and its
quarter), and the fit uses a few hundred of the region's own pixels, chosen where they have edges.
"""

import math
import os
import re
import shutil
import statistics

from .constants import HOLD_T
from .media import EXACT, extract_cells, run, select_graph
from .scandir import (
    claim_name,
    frames_between,
    load_dir,
    nearest_frame,
    parse_box,
    record_followup,
    scratch_dir,
)
from .sheets import cell_dims, compose, label_fs, plan_grid, report_images
from .util import _box_px, _hex, at_most, die, even, fmt_t, write_json, write_text

# ----------------------------------------------------------------------------- sizes
TRACK_PX = 288  # a box's longer side at the analysis size: 0.002 of a 1080 px frame is still half a pixel
# there for a box up to 0.9 of the frame, and the fit places a sharp region to about a tenth of a pixel
MARGIN = 1.0  # the area searched reaches this many box widths (heights) past each side of the box
LEVEL_MIN_PX = 20  # a coarser level is used only while the box's shorter side keeps this many pixels in it
COARSE_BLUR = 1.0  # the coarsest level is blurred this much (its pixels): an edge then steers the fit from
# a pixel or two further, and the search's scores change smoothly between the places it tries
MAX_LEVELS = 3  # the analysis size, its half and its quarter: the coarse levels let one fit reach further
FIT_POINTS = 240  # the region's own pixels the fit uses at the analysis size (fewer at coarser levels)
SEARCH_POINTS = 48  # pixels the wide search scores each candidate with
SPREAD_POINTS = 400  # pixels on an even grid over the region: what it shows, for similarity and opacity
COLOR_POINTS = 120  # pixels the mean color is taken over
SPLIT_CLEAR = 0.77  # share of the variance a split into held and not-held frames must leave between the
# two groups: a region that enters, moves or leaves gives 0.81 to 0.99 on the tests' busy picture, one that
# holds throughout (chance matches of the picture behind varying) 0.47 to 0.72
HOLD_SPAN = 0.1  # shares of held pixels spanning less than this: the region holds (or moves) all along
MAX_FRAMES = 900  # 30 s at 30 fps: one movement at a time, and the decoded window stays in memory
BOX_SUPPORT = 0.08  # a row or column of the region's pixels with less than this share of the fullest one is
# stray pixels of the picture behind, not the region's edge (as `element` refines its box)
GRAD_MIN = 6  # gray levels per pixel: a pixel with less of an edge does not steer the fit

# ----------------------------------------------------------------------------- the fit
FIT_ITERS = 12  # steps of one fit; a held region settles in one or two, a fast one in five to ten
SIGMA_FLOOR = 2.0  # gray levels: compression noise; residuals within it count fully in the fit
GAIN_MIN = 0.08  # below this, too little of the region shows for its pixels to steer the fit
INSIDE_MIN = 0.4  # under this share of the region inside the area searched, it is not told there
RESID_LEVEL = 24  # gray levels: a pixel off by more than this from the fitted picture is unexplained
VISIBLE_NCC = 0.4  # similarity at which the region counts as there at its reference size: the best chance
# match on a busy picture stays near 0.15, and a region at 40% opacity over a picture as busy as itself
# still reaches about 0.55. Shown smaller it covers fewer pixels, and chance matches run higher in
# proportion (0.34 at scale 0.34 on the tests' busy picture): the bar is VISIBLE_NCC / scale up to
VISIBLE_CAP = 0.85
SETTLED_DROP = 0.05  # a fit within this of the frame before's similarity needs no wider look
GOOD_NCC = 0.92  # ... nor one this similar to the reference
SCALE_MIN = 0.3  # the wide search looks for the region from this size of its reference up
SCALE_MAX = 1.8
SCALE_STEP = 1.12  # between sizes the search tries: a fit started at one reaches the next
SEARCH_REACH = 0.6  # the search tries centers this many region sizes around where the region is expected
SEARCH_GRID = 10  # ... on a grid of this many steps per region size
SEARCH_KEEP = 4  # best candidates of the search that are fitted fully
LOST_SEARCH = 2  # frames after the region is lost on which the wide search still runs (an entrance or exit
# is adjacent to frames where the region is found; beyond them only the cheap fits run)

# ----------------------------------------------------------------------------- thresholds for the segments
HOLD_FLOOR = {"scale": 0.004, "rot": 0.2, "xy": 0.35, "opacity": 0.03}  # xy in analysis pixels
HOLD_JITTER_X = 4  # a held region varies frame to frame within this many times its own jitter
HOLD_MIN = 2  # frames: a hold is at least this long
CHANGE_RESID = 0.2  # a held region with this share of its pixels unexplained shows something else
WEAK_FIT = 0.75  # an opaque region fitted below this share of its similarity while it holds: not measured
OPAQUE = 0.85  # opacity from which a weak fit cannot be put down to the region being faint
NONRIGID_RESID = 0.08  # a region whose fit leaves this share of its pixels unexplained changes on its own:
NONRIGID_MOVE = 0.05  # a movement of its edges under this share of its size may then be that change (the
# tests' rigid regions leave 0-1%; a picture of living cells leaves 10-15% and wanders by 1-4%)
EASE_MIN = 4  # frames: shorter moves get no curve (2-3 samples cannot tell one), [0, 0, 1, 1]
LINEAR = [0.0, 0.0, 1.0, 1.0]
EASE_STRAIGHT = 0.02  # a fitted curve within this share of the move of the straight line all along is the line
CELL_LONG = 300  # long side of an evidence cell in pixels
SHEET_MOVE_FRAMES = 16  # frames shown per move on the evidence sheet (a longer move is sampled evenly)


# ----------------------------------------------------------------------------- decoding
class Window:
    """The window's frames at each analysis level (gray, one byte per pixel) and in color at the coarsest
    level (planar G, B, R), with the level sizes and how analysis pixels map to the frame."""


def _area(box, W, H):
    """The area searched, in native pixels (x, y, w, h, even): the box widened by MARGIN of its size each side."""
    bw, bh = (box[2] - box[0]) * W, (box[3] - box[1]) * H
    x0 = even(max(0, int(box[0] * W - MARGIN * bw)))
    y0 = even(max(0, int(box[1] * H - MARGIN * bh)))
    x1 = min(even(W), even(int(math.ceil(box[2] * W + MARGIN * bw)) + 1))
    y1 = min(even(H), even(int(math.ceil(box[3] * H + MARGIN * bh)) + 1))
    return x0, y0, max(2, x1 - x0), max(2, y1 - y0)


def _sizes(box, area, W, H):
    """The analysis size of the area (a multiple of 4, so each coarser level is exactly half) and the number
    of levels."""
    _, _, aw, ah = area
    bw, bh = (box[2] - box[0]) * W, (box[3] - box[1]) * H
    k = min(1.0, TRACK_PX / max(bw, bh))
    short = min(bw, bh) * k
    w0 = max(8, int(round(aw * k / 4)) * 4)
    h0 = max(8, int(round(ah * k / 4)) * 4)
    levels = 1
    while levels < MAX_LEVELS and short / 2**levels >= LEVEL_MIN_PX:
        levels += 1
    return w0, h0, levels


def _decode(video, frames, area, w0, h0, levels, tmp):
    """One ffmpeg run: the window's frames cropped to the area, at each level in gray, the half level's
    frame-to-frame difference (for what holds) and the coarsest level in planar color."""
    x, y, w, h = area
    n = len(frames)
    sizes = [(w0 >> lv, h0 >> lv) for lv in range(levels)]
    hw, hh = sizes[min(1, levels - 1)]
    cw, ch = sizes[-1]
    k = levels + 2
    graph = select_graph(frames) + f",crop={w}:{h}:{x}:{y},split={k}" + "".join(f"[s{i}]" for i in range(k)) + ";"
    graph += ";".join(
        f"[s{lv}]scale={sw}:{sh}:flags=area{EXACT},format=gray"
        + (f",gblur=sigma={COARSE_BLUR}" if lv and lv == levels - 1 else "")
        + f"[o{lv}]"
        for lv, (sw, sh) in enumerate(sizes)
    )
    graph += f";[s{levels}]scale={hw}:{hh}:flags=area{EXACT},format=gray,tblend=all_mode=difference[od]"
    graph += f";[s{levels + 1}]scale={cw}:{ch}:flags=area{EXACT},format=gbrp[oc]"
    script = os.path.join(tmp, "track_x.txt")
    write_text(script, graph)
    paths = [os.path.join(tmp, f"track_{tag}.raw") for tag in [str(lv) for lv in range(levels)] + ["d", "c"]]
    args = ["ffmpeg", "-hide_banner", "-nostdin", "-y", "-loglevel", "error", "-i", video, "-an"]
    args += ["-/filter_complex", script]
    for tag, p, cnt in zip([f"o{lv}" for lv in range(levels)] + ["od", "oc"], paths, [n] * levels + [n - 1, n]):
        args += ["-map", f"[{tag}]", "-fps_mode", "passthrough", "-frames:v", str(cnt), "-f", "rawvideo", p]
    r = run(args)
    if r.returncode != 0:
        die("decoding the window failed: " + r.stderr.decode("utf-8", "ignore")[-400:])
    win = Window()
    win.sizes = sizes
    win.levels = []
    for lv, (sw, sh) in enumerate(sizes):
        win.levels.append(_frames_of(paths[lv], sw * sh, n))
    win.diff = _frames_of(paths[levels], hw * hh, n - 1)
    win.color = _frames_of(paths[levels + 1], cw * ch * 3, n)
    if any(f is None for f in win.levels + [win.diff, win.color]):
        die(f"decoding the window gave fewer frames than its {n}")
    win.half = min(1, levels - 1)
    return win


def _frames_of(path, size, n):
    with open(path, "rb") as f:
        raw = f.read()
    got = [raw[i : i + size] for i in range(0, len(raw) - size + 1, size)]
    return got if len(got) == n else None


# ----------------------------------------------------------------------------- level coordinates
def rnd(v, k):
    """v rounded to k places, never -0.0."""
    return round(v, k) + 0.0


def to_level(v, lv):
    """A level-0 coordinate (pixel centers at integers) at level lv, where a pixel averages 2**lv of level 0's."""
    return (v + 0.5) / 2**lv - 0.5


def from_level(v, lv):
    return (v + 0.5) * 2**lv - 0.5


# ----------------------------------------------------------------------------- the reference and its pixels
def hold_shares(win, rect):
    """Per frame i >= 1: the share of the rectangle's pixels (at the half level) that hold from frame i-1."""
    w = win.sizes[win.half][0]
    x0, y0, x1, y1 = rect
    tab = at_most(HOLD_T)
    n = (x1 - x0) * (y1 - y0)
    out = [1.0]
    for d in win.diff:
        held = b"".join(d[y * w + x0 : y * w + x1] for y in range(y0, y1)).translate(tab).count(1)
        out.append(held / max(1, n))
    return out


def hold_runs(h):
    """Runs of frames over which the region holds: frame i holds with frame i-1 when its share of held pixels
    is in the upper of the two groups the window's shares fall into (a region that moves or fades still
    holds part of its flat fill frame to frame, so the bar is set by the shares, not fixed)."""
    tau = split_bar(h[1:])
    runs, a = [], 0
    for i in range(1, len(h)):
        if h[i] < tau:
            runs.append((a, i - 1))
            a = i
    runs.append((a, len(h) - 1))
    return runs


def split_bar(vals):
    """The bar between the two groups the values fall into (Otsu's split: the largest variance between the
    groups), or below them all when they form one group: they span less than HOLD_SPAN, or the best split
    leaves under SPLIT_CLEAR of their variance between the groups."""
    v = sorted(vals) or [1.0]
    n, total = len(v), sum(v)
    mean = total / n
    var = sum((x - mean) ** 2 for x in v) / n
    if v[-1] - v[0] < HOLD_SPAN or var <= 0:
        return v[0] - 1
    best, bar, acc = -1.0, v[0] - 1, 0.0
    for k in range(1, n):
        acc += v[k - 1]
        m0, m1 = acc / k, (total - acc) / (n - k)
        between = k * (n - k) / (n * n) * (m1 - m0) ** 2
        if between > best and v[k] > v[k - 1]:
            best, bar = between, (v[k - 1] + v[k]) / 2
    return bar if best >= SPLIT_CLEAR * var else v[0] - 1


def pick_reference(win, rect, given):
    """The reference frame (window index): the given one, or the middle of the longest run over which the
    region holds frame to frame."""
    if given is not None:
        return given
    best = max(hold_runs(hold_shares(win, rect)), key=lambda r: (r[1] - r[0], -r[0]))
    return (best[0] + best[1]) // 2


def element_mask(win, rect, ref):
    """The region's own pixels at the half level, as a set of (x, y). Inside the rectangle: they hold with the
    reference (within HOLD_T) through the run of frames around it where most of the rectangle does (so the
    picture behind, moving, drops out), and they differ from it far (4 x HOLD_T) on a frame outside that run
    (so what holds still beside the region drops out; kept only when that leaves enough). Falls back to what
    holds, then to the whole rectangle."""
    img = win.levels[win.half]
    w = win.sizes[win.half][0]
    x0, y0, x1, y1 = rect
    R = img[ref]
    idx = [y * w + x for y in range(y0, y1) for x in range(x0, x1)]
    n = len(img)
    enough = max(40, 0.03 * len(idx))
    near = [
        sum(1 for k in idx if abs(fr[k] - R[k]) <= HOLD_T) / max(1, len(idx)) if i != ref else 1.0
        for i, fr in enumerate(img)
    ]
    tau = split_bar(near[:ref] + near[ref + 1 :])
    a = b = ref
    while a - 1 >= 0 and near[a - 1] >= tau:
        a -= 1
    while b + 1 < n and near[b + 1] >= tau:
        b += 1
    inside = [i for i in range(a, b + 1) if i != ref]
    outside = [i for i in range(n) if not a <= i <= b]

    def sample(fr):
        if len(fr) <= 40:
            return fr
        step = len(fr) / 40
        return [fr[int(k * step)] for k in range(40)]

    held = idx
    if inside:
        fr = sample(inside)
        need = math.ceil(0.9 * len(fr))
        held = [k for k in idx if sum(1 for i in fr if abs(img[i][k] - R[k]) <= HOLD_T) >= need]
    mask = held
    if outside:
        fr = sample(outside)
        far = 4 * HOLD_T
        moved = [k for k in held if any(abs(img[i][k] - R[k]) > far for i in fr)]
        if len(moved) >= enough:
            mask = moved
    if len(mask) < enough:
        mask = held if len(held) >= enough else idx
    return {(k % w, k // w) for k in mask}


def supported_box(mask):
    """The box of the mask's rows and columns that hold at least BOX_SUPPORT of its fullest row (column): a
    few pixels of the picture behind that happened to hold with the region do not widen it."""
    rows, cols = {}, {}
    for x, y in mask:
        rows[y] = rows.get(y, 0) + 1
        cols[x] = cols.get(x, 0) + 1
    ys = [y for y, c in rows.items() if c >= BOX_SUPPORT * max(rows.values())]
    xs = [x for x, c in cols.items() if c >= BOX_SUPPORT * max(cols.values())]
    return min(xs), min(ys), max(xs), max(ys)


def _points(img, w, h, lv, half, mask, anchor, n_target):
    """Up to n_target of the region's pixels at level lv with an edge (at least GRAD_MIN), spread over it: per
    point its offset from the anchor, its gray value and the fit's steepest-descent terms."""
    hx = {x for x, _ in mask}
    hy = {y for _, y in mask}
    f = 2 ** (half - lv)  # level lv pixels per half-level pixel along each side

    def to_lv(v):
        return (v + 0.5) * f - 0.5

    xa = max(1, int(math.floor(to_lv(min(hx) - 0.5))))
    xb = min(w - 2, int(math.ceil(to_lv(max(hx) + 0.5))))
    ya = max(1, int(math.floor(to_lv(min(hy) - 0.5))))
    yb = min(h - 2, int(math.ceil(to_lv(max(hy) + 0.5))))
    if xb < xa or yb < ya:
        return []
    cell = max(1, int(math.sqrt((xb - xa + 1) * (yb - ya + 1) / max(1, n_target))))
    best = {}
    for y in range(ya, yb + 1):
        my = int(round((y + 0.5) / f - 0.5))
        row = y * w
        for x in range(xa, xb + 1):
            if (int(round((x + 0.5) / f - 0.5)), my) not in mask:
                continue
            k = row + x
            gx = (img[k + 1] - img[k - 1]) * 0.5
            gy = (img[k + w] - img[k - w]) * 0.5
            g = abs(gx) + abs(gy)
            if g < GRAD_MIN:
                continue
            c = ((x - xa) // cell, (y - ya) // cell)
            if c not in best or g > best[c][0]:
                best[c] = (g, x, y, gx, gy)
    chosen = sorted(best.values(), reverse=True)[:n_target]
    ax, ay = to_level(anchor[0], lv), to_level(anchor[1], lv)
    pts = []
    for _, x, y, gx, gy in sorted(chosen, key=lambda c: (c[2], c[1])):
        px, py = x - ax, y - ay
        sd = (gx * px + gy * py, gy * px - gx * py, gx, gy)
        outer = tuple(sd[i] * sd[j] for i in range(4) for j in range(i, 4))
        pts.append((px, py, float(img[y * w + x])) + sd + outer)
    return pts


def _spread(win, ref, mask, anchor):
    """About SPREAD_POINTS of the region's pixels on an even grid at level 0 (edges or not: what the region
    shows), each with its offset from the anchor and the reference's value there at every level (bilinear),
    for measure()."""
    w, h = win.sizes[0]
    f = 2**win.half
    step = max(1, int(math.sqrt(len(mask) / SPREAD_POINTS)))
    pts = []
    for x, y in sorted(mask):
        if x % step or y % step:
            continue
        X, Y = (x + 0.5) * f - 0.5, (y + 0.5) * f - 0.5  # the half-level pixel's center at level 0
        if not (0 <= X < w - 1 and 0 <= Y < h - 1):
            continue
        vals = []
        for lv, img in enumerate(win.levels):
            lw, lh = win.sizes[lv]
            qx = min(lw - 1.0001, max(0.0, to_level(X, lv)))
            qy = min(lh - 1.0001, max(0.0, to_level(Y, lv)))
            xi, yi = int(qx), int(qy)
            fx, fy = qx - xi, qy - yi
            R = img[ref]
            k = yi * lw + xi
            top = R[k] + (R[k + 1] - R[k]) * fx
            bot = R[k + lw] + (R[k + lw + 1] - R[k + lw]) * fx
            vals.append(top + (bot - top) * fy)
        pts.append((X - anchor[0], Y - anchor[1]) + tuple(vals))
    return pts


# ----------------------------------------------------------------------------- one fit
class Fit:
    """A fitted state at level 0 (scale, rotation in radians, anchor x, y in level-0 analysis pixels) with
    what the fit measured: similarity, gain and offset, share of the region inside the area, share of its
    pixels unexplained."""

    __slots__ = ("s", "r", "x", "y", "ncc", "gain", "bias", "inside", "resid", "visible", "sd", "fit", "rival")

    def __init__(self, s, r, x, y, ncc=0.0, gain=0.0, bias=0.0, inside=0.0, resid=1.0, sd=0.0):
        self.s, self.r, self.x, self.y = s, r, x, y
        self.ncc, self.gain, self.bias, self.inside, self.resid, self.sd = ncc, gain, bias, inside, resid, sd
        self.visible = False
        self.fit = 0.0  # the edge points' similarity where the fit ended: how well it is placed
        self.rival = None  # a place the wide search found that places the edge points better without showing it

    def state(self):
        return (self.s, self.r, self.x, self.y)


def _solve4(H, g):
    """H x = g for a symmetric 4x4 H given as its upper triangle (10 values, row by row); None if singular."""
    h = [
        [H[0], H[1], H[2], H[3], g[0]],
        [H[1], H[4], H[5], H[6], g[1]],
        [H[2], H[5], H[7], H[8], g[2]],
        [H[3], H[6], H[8], H[9], g[3]],
    ]
    for c in range(4):
        p = max(range(c, 4), key=lambda r: abs(h[r][c]))
        if abs(h[p][c]) < 1e-9:
            return None
        h[c], h[p] = h[p], h[c]
        for r in range(c + 1, 4):
            m = h[r][c] / h[c][c]
            for k in range(c, 5):
                h[r][k] -= m * h[c][k]
    x = [0.0] * 4
    for c in range(3, -1, -1):
        x[c] = (h[c][4] - sum(h[c][k] * x[k] for k in range(c + 1, 4))) / h[c][c]
    return x


def fit(img, w, h, P, lv, state, iters=FIT_ITERS, tlv=None, skip=None):
    """Fit the region's edge points P to one frame (level lv) by inverse compositional Gauss-Newton on a
    similarity, starting from `state` (level 0): each step places the points, takes the frame's gain and
    offset against the reference by least squares, and moves the fit by the robustly weighted residuals.
    The points come from the reference at level `tlv` (default lv): a region shown at half size is fitted
    with the reference's half-size level, which holds the detail the frame still shows. Returns (state at
    level 0, whether it could steer, the edge points' similarity where it ended): a fit started too far off
    finds the points' gain under GAIN_MIN and does not move. `skip` (the frame's size, nonzero where the frame
    shows something else, such as a caption drawn over the picture) leaves out the points that land there."""
    s, r, x0, y0 = state
    per = 2 ** ((lv if tlv is None else tlv) - lv)  # frame pixels per reference-level pixel at scale 1
    c, sn = s * per * math.cos(r), s * per * math.sin(r)
    cx, cy = to_level(x0, lv), to_level(y0, lv)
    xmax, ymax = w - 1.0001, h - 1.0001
    rad = max(1.0, max(abs(p[0]) + abs(p[1]) for p in P)) if P else 1.0
    steered, last = True, False
    for it in range(iters + 1):
        V = []
        for p in P:
            px, py = p[0], p[1]
            qx = c * px - sn * py + cx
            qy = sn * px + c * py + cy
            if 0.0 <= qx < xmax and 0.0 <= qy < ymax:
                xi, yi = int(qx), int(qy)
                fx, fy = qx - xi, qy - yi
                k = yi * w + xi
                if skip is not None and skip[k]:
                    continue
                a = img[k]
                top = a + (img[k + 1] - a) * fx
                b = img[k + w]
                V.append((p, top + (b + (img[k + w + 1] - b) * fx - top) * fy))
        n = len(V)
        if n < max(8, INSIDE_MIN * len(P)):
            return _state0(c / per, sn / per, cx, cy, lv), it > 0, 0.0
        se = sv = see = sev = svv = 0.0
        for p, v in V:
            e = p[2]
            se += e
            sv += v
            see += e * e
            sev += e * v
            svv += v * v
        me, mv = se / n, sv / n
        vee, vev, vvv = see / n - me * me, sev / n - me * mv, svv / n - mv * mv
        gain = vev / vee if vee > 1e-9 else 0.0
        ncc = vev / math.sqrt(vee * vvv) if vee > 1e-9 and vvv > 1e-9 else 0.0
        if gain < GAIN_MIN:
            steered = it > 0
            last = True
        if last or it == iters:
            return _state0(c / per, sn / per, cx, cy, lv), steered, ncc
        bias = mv - gain * me
        inv = 1.0 / gain
        E = [(v - bias) * inv - p[2] for p, v in V]
        mad = sorted(abs(e) for e in E)[n // 2]
        kh = 1.345 * max(SIGMA_FLOOR, 1.4826 * mad)
        h0 = h1 = h2 = h3 = h4 = h5 = h6 = h7 = h8 = h9 = 0.0
        g0 = g1 = g2 = g3 = 0.0
        for (p, _), e in zip(V, E):  # the ten sums written out: a loop over them is most of the fit's time
            ae = abs(e)
            wt = 1.0 if ae <= kh else kh / ae
            we = wt * e
            g0 += p[3] * we
            g1 += p[4] * we
            g2 += p[5] * we
            g3 += p[6] * we
            h0 += wt * p[7]
            h1 += wt * p[8]
            h2 += wt * p[9]
            h3 += wt * p[10]
            h4 += wt * p[11]
            h5 += wt * p[12]
            h6 += wt * p[13]
            h7 += wt * p[14]
            h8 += wt * p[15]
            h9 += wt * p[16]
        d = _solve4([h0, h1, h2, h3, h4, h5, h6, h7, h8, h9], (g0, g1, g2, g3))
        if d is None or (1.0 + d[0]) ** 2 + d[1] ** 2 < 1e-6:
            last = True
            continue
        A, B = 1.0 + d[0], d[1]
        det = A * A + B * B
        ai, bi = A / det, -B / det
        tix, tiy = -(ai * d[2] - bi * d[3]), -(bi * d[2] + ai * d[3])
        c, sn, cx, cy = c * ai - sn * bi, sn * ai + c * bi, c * tix - sn * tiy + cx, sn * tix + c * tiy + cy
        if abs(d[0]) * rad + abs(d[1]) * rad + abs(d[2]) + abs(d[3]) < 0.01:
            last = True
    return _state0(c / per, sn / per, cx, cy, lv), steered, 0.0


def measure(img, w, h, PH, state, levels, skip=None):
    """What one placed region shows, over its evenly spread pixels PH (level 0): similarity to the reference,
    gain and offset (least squares), the share inside the frame, the share unexplained, the spread of the
    frame's values. A region shown smaller is softer than its reference by 1/scale, so it is compared with
    the reference softened as much (the reference's pyramid levels blended at log2(1/scale)): without that,
    a pop from 0.7 reads as 10% fainter than it is. `skip` as in fit(): those pixels are not compared."""
    s, r, x0, y0 = state
    c, sn = s * math.cos(r), s * math.sin(r)
    blur = min(levels - 1.0, max(0.0, math.log2(1.0 / s))) if s > 0 else 0.0
    lo = int(blur)
    hi = min(levels - 1, lo + 1)
    t = blur - lo
    xmax, ymax = w - 1.0001, h - 1.0001
    V = []
    for p in PH:
        qx = c * p[0] - sn * p[1] + x0
        qy = sn * p[0] + c * p[1] + y0
        if 0.0 <= qx < xmax and 0.0 <= qy < ymax:
            xi, yi = int(qx), int(qy)
            fx, fy = qx - xi, qy - yi
            k = yi * w + xi
            if skip is not None and skip[k]:
                continue
            a = img[k]
            top = a + (img[k + 1] - a) * fx
            b = img[k + w]
            e = p[2 + lo] + (p[2 + hi] - p[2 + lo]) * t
            V.append((e, top + (b + (img[k + w + 1] - b) * fx - top) * fy))
    n = len(V)
    f = Fit(s, r, x0, y0, inside=n / len(PH) if PH else 0.0)
    if n < max(8, INSIDE_MIN * len(PH)):
        return f
    se = sv = see = sev = svv = 0.0
    for e, v in V:
        se += e
        sv += v
        see += e * e
        sev += e * v
        svv += v * v
    me, mv = se / n, sv / n
    vee, vev, vvv = see / n - me * me, sev / n - me * mv, svv / n - mv * mv
    f.gain = vev / vee if vee > 1e-9 else 0.0
    f.ncc = vev / math.sqrt(vee * vvv) if vee > 1e-9 and vvv > 1e-9 else 0.0
    f.bias = mv - f.gain * me
    f.resid = sum(1 for e, v in V if abs(v - f.gain * e - f.bias) > RESID_LEVEL) / n
    f.sd = math.sqrt(max(0.0, vvv))
    return f


def _state0(c, sn, cx, cy, lv):
    return math.hypot(c, sn), math.atan2(sn, c), from_level(cx, lv), from_level(cy, lv)


def search(img, w, h, P, lv, center, rot, size0):
    """Score many starts on one level by similarity at the nearest pixel: each size from SCALE_MIN to
    SCALE_MAX, centered on a grid around `center` (level 0) reaching SEARCH_REACH region sizes. The best
    few, as level-0 states to fit from."""
    size = size0 / 2**lv
    step = max(1.0, size / SEARCH_GRID)
    reach = SEARCH_REACH * size
    ccx, ccy = to_level(center[0], lv), to_level(center[1], lv)
    m = int(reach / step)
    offs = [k * step for k in range(-m, m + 1)]
    cr, sr = math.cos(rot), math.sin(rot)
    found = []
    s = SCALE_MIN
    while s <= SCALE_MAX * 1.0001:
        a, b = s * cr, s * sr
        Q = [(a * p[0] - b * p[1] + 0.5, b * p[0] + a * p[1] + 0.5, p[2]) for p in P]
        for oy in offs:
            ty = ccy + oy
            for ox in offs:
                tx = ccx + ox
                n = 0
                se = sv = see = sev = svv = 0.0
                for qx, qy, e in Q:
                    xi, yi = int(qx + tx), int(qy + ty)
                    if 0 <= xi < w and 0 <= yi < h and qx + tx >= 0 and qy + ty >= 0:
                        v = img[yi * w + xi]
                        n += 1
                        se += e
                        sv += v
                        see += e * e
                        sev += e * v
                        svv += v * v
                if n < max(8, INSIDE_MIN * len(P)):
                    continue
                vee, vvv = see / n - (se / n) ** 2, svv / n - (sv / n) ** 2
                if vee > 1e-9 and vvv > 1e-9:
                    found.append(((sev / n - se * sv / n / n) / math.sqrt(vee * vvv), s, tx, ty))
        s *= SCALE_STEP
    found.sort(reverse=True)
    keep = []
    for ncc, s, tx, ty in found:
        if all(abs(s - k[1]) > 0.05 or math.hypot(tx - k[2], ty - k[3]) > 2 * step for k in keep):
            keep.append((ncc, s, tx, ty))
        if len(keep) >= SEARCH_KEEP:
            break
    return [(s, rot, from_level(tx, lv), from_level(ty, lv)) for _, s, tx, ty in keep]


# ----------------------------------------------------------------------------- following the region
def visible_at(scale):
    """The similarity a region shown at this scale needs to count as there."""
    return min(VISIBLE_CAP, VISIBLE_NCC / min(1.0, max(1e-6, scale)))


def shows(f):
    """Whether a placed fit counts as the region there: as similar as its size needs, enough of it inside the area
    searched, and strong enough for its pixels to steer the fit."""
    return f.ncc >= visible_at(f.s) and f.inside >= INSIDE_MIN and f.gain >= GAIN_MIN


class Tracker:
    def __init__(self, win, points, spread, size0, anchor):
        self.win, self.P, self.PH, self.size0, self.anchor = win, points, spread, size0, anchor

    def measure(self, i, state):
        w, h = self.win.sizes[0]
        return measure(self.win.levels[0][i], w, h, self.PH, state, len(self.win.levels))

    def pyramid(self, i, state, top):
        """Fit from level `top` down to level 0, each level starting where the one above ended, and measure. At
        level 0 the reference's level that matches the region's size there supplies the points (a region at
        half size or less is fitted with the half-size reference)."""
        placed = 0.0
        for lv in range(top, -1, -1):
            tlv = lv
            if lv == 0:
                tlv = min(len(self.P) - 1, max(0, int(round(math.log2(1 / max(1e-6, state[0]))))))
                if len(self.P[tlv]) < 8:
                    tlv = 0
            if len(self.P[tlv]) < 8:
                continue
            w, h = self.win.sizes[lv]
            st, steered, placed = fit(
                self.win.levels[lv][i], w, h, self.P[tlv], lv, state, FIT_ITERS if lv == 0 else 8, tlv
            )
            if steered:
                state = st
        f = self.measure(i, state)
        f.fit = placed
        return f

    def best(self, i, starts, settled_at, wide):
        """The best placed fit of frame i from the starts (by its edge points' similarity), widening only while
        none settles: level 0 from each start, then from the coarsest level, then (when `wide`) the search over
        sizes and places. The search looks for a region lost far from where it was: a place it finds is taken over
        the starts' best when it places the edge points better and counts as the region there (shows), or the
        starts' best does not either. Its places at small sizes match the picture behind by chance better than a
        faint region's own place: on a fade's quarter-opacity frame over the tests' busy picture, 0.45 at scale
        0.37, which does not count as there, against 0.41 at its place, which shows it at 0.58. The same happens
        where the region shows only in part: on a video's frame where a card is not yet in, what held beside it
        in the box (a caption, the picture behind, caught because the frames before were of another shot) shows
        at 0.75 while a place at 0.64 of its size matches the edge points better. The two cannot be told apart
        here, so the kept fit carries the best such place as its `rival`, and the frame's reading is not trusted
        where it decides a movement (Cut)."""
        best = None
        enough = min(GOOD_NCC, settled_at)
        top = len(self.P) - 1
        for lvl in (0, top) if top > 0 else (0,):
            for st in starts:
                f = self.pyramid(i, st, lvl)
                if best is None or f.fit > best.fit:
                    best = f
                if best.fit >= enough:
                    return best
        if wide:
            w, h = self.win.sizes[top]
            pts = self.P[top]
            if len(pts) > SEARCH_POINTS:
                step = len(pts) / SEARCH_POINTS
                pts = [pts[int(k * step)] for k in range(SEARCH_POINTS)]
            found = [
                self.pyramid(i, st, top)
                for st in search(self.win.levels[top][i], w, h, pts, top, starts[0][2:], starts[0][1], self.size0)
            ]
            for f in found:
                if f.fit > best.fit and (shows(f) or not shows(best)):
                    best = f
            if shows(best):
                best.rival = max((f for f in found if f.fit > best.fit), key=lambda f: f.fit, default=None)
        return best

    def run(self, ref):
        n = len(self.win.levels[0])
        out = [None] * n
        home = (1.0, 0.0, self.anchor[0], self.anchor[1])
        out[ref] = self.pyramid(ref, home, 0)
        out[ref].visible = True
        for step in (1, -1):
            hist, lost, prev_ncc = [home], 0, out[ref].fit
            i = ref + step
            while 0 <= i < n:
                starts = [hist[-1]]
                if len(hist) >= 2 and lost == 0:
                    a, b = hist[-1], hist[-2]
                    starts.append((a[0] * a[0] / b[0], 2 * a[1] - b[1], 2 * a[2] - b[2], 2 * a[3] - b[3]))
                if hist[-1] != home:
                    starts.append(home)
                f = self.best(i, starts, prev_ncc - SETTLED_DROP, lost < LOST_SEARCH)
                f.visible = shows(f)
                out[i] = f
                if f.visible:
                    hist.append(f.state())
                    lost, prev_ncc = 0, f.fit
                else:
                    lost += 1
                i += step
        return out


# ----------------------------------------------------------------------------- cutting into segments
def _close(a, b, tol):
    return (
        abs(a["scale"] - b["scale"]) <= tol["scale"]
        and abs(a["rot"] - b["rot"]) <= tol["rot"]
        and math.hypot(a["x"] - b["x"], a["y"] - b["y"]) <= tol["xy"]
        and abs(a["opacity"] - b["opacity"]) <= tol["opacity"]
    )


def _median_state(states):
    return {k: statistics.median(s[k] for s in states) for k in ("scale", "rot", "x", "y", "opacity")}


def tolerances(Q, vis):
    """How far a held state may vary: HOLD_JITTER_X times the fit's own jitter, never under HOLD_FLOOR. The
    jitter is read from second differences over three visible frames in a row (the median, as a standard
    deviation): a steady movement or an ease leaves them near zero, so a window that is mostly movement
    still gives the noise, not the speed."""
    trip = [i for i in range(1, len(Q) - 1) if vis[i - 1] and vis[i] and vis[i + 1]]
    tol = dict(HOLD_FLOOR)
    if len(trip) < 3:
        return tol
    for k in ("scale", "rot", "opacity"):
        d2 = statistics.median(abs(Q[i + 1][k] - 2 * Q[i][k] + Q[i - 1][k]) for i in trip)
        tol[k] = max(tol[k], HOLD_JITTER_X * d2 / 1.65)  # |second difference| of noise: median 1.65 sd
    d2 = statistics.median(
        math.hypot(Q[i + 1]["x"] - 2 * Q[i]["x"] + Q[i - 1]["x"], Q[i + 1]["y"] - 2 * Q[i]["y"] + Q[i - 1]["y"])
        for i in trip
    )
    tol["xy"] = max(tol["xy"], HOLD_JITTER_X * d2 / 2.88)  # the same in two dimensions: median 2.88 sd
    return tol


def holds(Q, vis, tol, same):
    """Runs of at least HOLD_MIN visible frames whose states stay within tolerance of the run's median;
    neighboring runs whose states differ by less than `same` (what the record counts as no change), with
    every frame between them visible and that close too, are one."""
    found = _hold_runs(Q, vis, tol)
    out = []
    for a, b in found:
        if out:
            pa, pb = out[-1]
            m = _median_state(Q[pa : b + 1])
            gap = range(pb + 1, a)
            if (
                all(vis[i] for i in gap)
                and _close(_median_state(Q[pa : pb + 1]), _median_state(Q[a : b + 1]), same)
                and all(_close(Q[i], m, same) for i in gap)
            ):
                out[-1] = (pa, b)
                continue
        out.append((a, b))
    return out


def _hold_runs(Q, vis, tol):
    n = len(Q)
    out, i = [], 0
    while i < n:
        if not vis[i]:
            i += 1
            continue
        j = i
        while j + 1 < n and vis[j + 1] and _close(Q[j + 1], Q[i], tol):
            j += 1
        if j - i + 1 < HOLD_MIN:
            i += 1
            continue
        m = _median_state(Q[i : j + 1])
        lo = out[-1][1] + 1 if out else 0
        while i > lo and vis[i - 1] and _close(Q[i - 1], m, tol):
            i -= 1
        while i < j and not _close(Q[i], m, tol):
            i += 1
        while j + 1 < n and vis[j + 1] and _close(Q[j + 1], m, tol):
            j += 1
        while j > i and not _close(Q[j], m, tol):
            j -= 1
        if j - i + 1 >= HOLD_MIN:
            out.append((i, j))
        i = j + 1
    return out


def bezier_y(u, y1, y2):
    return 3 * (1 - u) ** 2 * u * y1 + 3 * (1 - u) * u * u * y2 + u**3


def _bezier_u(t, x1, x2):
    """The curve parameter where x(u) = t (x is monotonic for x1, x2 in [0, 1])."""
    lo, hi = 0.0, 1.0
    for _ in range(30):
        u = (lo + hi) / 2
        if 3 * (1 - u) ** 2 * u * x1 + 3 * (1 - u) * u * u * x2 + u**3 < t:
            lo = u
        else:
            hi = u
    return (lo + hi) / 2


def fit_ease(ts, ps, noise=0.0):
    """The CSS cubic-bezier [x1, y1, x2, y2] (x1, x2 in [0, 1]) closest to the samples (t, progress) by least
    squares: for each x1, x2 on a grid the best y1, y2 are linear, with a small pull toward the straight line
    that settles a curve the samples do not fix; then a finer grid around the best. When the straight line
    fits as well within the samples' noise (`noise`, in progress units), the straight line."""
    lam = 1e-3

    def best_y(x1, x2):
        us = [_bezier_u(t, x1, x2) for t in ts]
        a11 = a12 = a22 = b1 = b2 = 0.0
        for u, p in zip(us, ps):
            A, B, C = 3 * (1 - u) ** 2 * u, 3 * (1 - u) * u * u, u**3
            a11 += A * A
            a12 += A * B
            a22 += B * B
            b1 += A * (p - C)
            b2 += B * (p - C)
        a11 += lam
        a22 += lam
        b1 += lam * x1
        b2 += lam * x2
        det = a11 * a22 - a12 * a12
        y1 = (b1 * a22 - b2 * a12) / det
        y2 = (a11 * b2 - a12 * b1) / det
        err = sum((bezier_y(u, y1, y2) - p) ** 2 for u, p in zip(us, ps)) + lam * ((y1 - x1) ** 2 + (y2 - x2) ** 2)
        return err, y1, y2

    best = None
    for grid in ([k / 20 for k in range(21)], None):
        if grid is None:
            bx1, bx2 = best[1], best[2]
            g1 = [min(1.0, max(0.0, bx1 + k / 100)) for k in range(-5, 6)]
            g2 = [min(1.0, max(0.0, bx2 + k / 100)) for k in range(-5, 6)]
        else:
            g1 = g2 = grid
        for x1 in g1:
            for x2 in g2:
                err, y1, y2 = best_y(x1, x2)
                if best is None or err < best[0] - 1e-12:
                    best = (err, x1, x2, y1, y2)
    _, x1, x2, y1, y2 = best
    if sum((t - p) ** 2 for t, p in zip(ts, ps)) <= best[0] + len(ts) * noise**2:
        return list(LINEAR)  # the frames cannot tell the curve from a straight line
    us = [k / 50 for k in range(51)]
    xs = [3 * (1 - u) ** 2 * u * x1 + 3 * (1 - u) * u * u * x2 + u**3 for u in us]
    if max(abs(bezier_y(u, y1, y2) - x) for u, x in zip(us, xs)) < EASE_STRAIGHT:
        return list(LINEAR)  # a curve that never leaves the straight line by more than that is the line
    return [round(x1, 2), round(y1, 2), round(x2, 2), round(y2, 2)]


# ----------------------------------------------------------------------------- the measurement
class Track:
    """What one window measured: the fits per frame, with the conversions from analysis pixels to the frame."""

    def __init__(self, info, pts, frames, box, area, kx, ky, ref, fits, colors, eb0, sd_ref):
        self.info, self.pts, self.frames, self.box, self.area = info, pts, frames, box, area
        self.kx, self.ky, self.ref, self.fits, self.colors, self.eb0, self.sd_ref = (
            kx,
            ky,
            ref,
            fits,
            colors,
            eb0,
            sd_ref,
        )
        self.W, self.H = info["width"], info["height"]
        self.anchor = ((eb0[0] + eb0[2]) / 2, (eb0[1] + eb0[3]) / 2)
        self.size0 = max(eb0[2] - eb0[0], eb0[3] - eb0[1])
        self.n = len(frames)

    def fx(self, v):
        """A level-0 analysis x as a fraction of the frame's width."""
        return (self.area[0] + (v + 0.5) / self.kx) / self.W

    def fy(self, v):
        return (self.area[1] + (v + 0.5) / self.ky) / self.H

    def t(self, i):
        return round(self.pts[self.frames[i]], 3)

    def rel(self, i):
        """Frame i's state relative to the reference: dx, dy as fractions of the frame (right and down
        positive), scale, rotation in degrees (clockwise positive), opacity."""
        f, r = self.fits[i], self.fits[self.ref]
        return {
            "dx": rnd((f.x - r.x) / self.kx / self.W, 4),
            "dy": rnd((f.y - r.y) / self.ky / self.H, 4),
            "scale": rnd(f.s / r.s, 3),
            "rot": rnd(math.degrees(f.r - r.r), 2),
            "opacity": rnd(f.gain / r.gain, 2),
        }

    def box_at(self, i):
        """The region's box where frame i's fit places it (the reference box carried by the fit; turned, the box
        around the turned one), as fractions of the frame."""
        f = self.fits[i]
        c, sn = f.s * math.cos(f.r), f.s * math.sin(f.r)
        ax, ay = self.anchor
        xs, ys = [], []
        for px in (self.eb0[0] - ax, self.eb0[2] - ax):
            for py in (self.eb0[1] - ay, self.eb0[3] - ay):
                xs.append(c * px - sn * py + f.x)
                ys.append(sn * px + c * py + f.y)
        return [self.fx(min(xs)), self.fy(min(ys)), self.fx(max(xs)), self.fy(max(ys))]


def measure_track(video, info, pts, frames, box, ref_given, tmp):
    """Follow the region (box) over the window `frames` (frame numbers);
    `ref_given` is a window index or None. Returns a Track, or the reason nothing could be followed."""
    W, H = info["width"], info["height"]
    area = _area(box, W, H)
    w0, h0, levels = _sizes(box, area, W, H)
    win = _decode(video, frames, area, w0, h0, levels, tmp)
    kx, ky = w0 / area[2], h0 / area[3]  # analysis pixels per native pixel
    hw, hh = win.sizes[win.half]
    fx, fy = hw / area[2], hh / area[3]
    rect = (
        max(0, int(math.floor((box[0] * W - area[0]) * fx))),
        max(0, int(math.floor((box[1] * H - area[1]) * fy))),
        min(hw, int(math.ceil((box[2] * W - area[0]) * fx))),
        min(hh, int(math.ceil((box[3] * H - area[1]) * fy))),
    )
    ref = pick_reference(win, rect, ref_given)
    got = follow(win, rect, ref)
    if isinstance(got, str):
        return got
    if ref_given is None:
        # the reference is meant to be held: a region that fades or moves slowly changes little from frame to
        # frame and can seem held there. Measured, the longest hold is known; when the reference lies
        # outside it, follow again from its middle
        fits = got[0]
        Q = [{"scale": f.s, "rot": math.degrees(f.r), "x": f.x, "y": f.y, "opacity": f.gain} for f in fits]
        vis = [f.visible for f in fits]
        hl = holds(Q, vis, tolerances(Q, vis), tolerances(Q, vis))
        if hl:
            a, b = max(hl, key=lambda r: (r[1] - r[0], -r[0]))
            if not a <= ref <= b:
                ref = (a + b) // 2
                got = follow(win, rect, ref)
                if isinstance(got, str):
                    return got
    fits, mask, eb0 = got
    colors = _colors(win, mask, fits, ((eb0[0] + eb0[2]) / 2, (eb0[1] + eb0[3]) / 2))
    return Track(info, pts, frames, box, area, kx, ky, ref, fits, colors, eb0, fits[ref].sd)


def follow(win, rect, ref):
    """The region's own pixels against the reference frame, then every frame's fit: (fits, mask, the region's
    box at level 0), or why nothing can be followed."""
    levels = len(win.levels)
    mask = element_mask(win, rect, ref)
    f = 2**win.half
    bx0, by0, bx1, by1 = supported_box(mask)
    # the region's box in level-0 coordinates (pixel centers at integers): a half-level pixel x covers
    # level-0 positions x*f - 0.5 to (x+1)*f - 0.5. Its center is the anchor dx, dy follow, the point a
    # region scaled about its own center keeps in place.
    eb0 = [bx0 * f - 0.5, by0 * f - 0.5, (bx1 + 1) * f - 0.5, (by1 + 1) * f - 0.5]
    anchor = ((eb0[0] + eb0[2]) / 2, (eb0[1] + eb0[3]) / 2)
    size0 = max(eb0[2] - eb0[0], eb0[3] - eb0[1])
    # the edge points may lie on the region's outline: its own pixels and the ring around them. The picture
    # behind the ring changes, and those points then count less in the fit, but the outline is what fixes the
    # region's size: its inner pixels (text on a flat fill) leave a 2% size change unseen
    ring = mask | {(x + dx, y + dy) for x, y in mask for dx in (-1, 0, 1) for dy in (-1, 0, 1)}
    P = []
    for lv in range(levels):
        w, h = win.sizes[lv]
        P.append(_points(win.levels[lv][ref], w, h, lv, win.half, ring, anchor, max(24, FIT_POINTS >> lv)))
    if len(P[0]) < 12:
        return "the region has almost no edges at the reference frame: nothing to follow"
    PH = _spread(win, ref, mask, anchor)
    return Tracker(win, P, PH, size0, anchor).run(ref), mask, eb0


def _colors(win, mask, fits, anchor):
    """Each visible frame's mean color over the region's pixels where the fit places them (coarsest level)."""
    lv = len(win.levels) - 1
    w, h = win.sizes[lv]
    f = 2 ** (win.half - lv)
    pts = sorted({(int((x + 0.5) * f), int((y + 0.5) * f)) for x, y in mask})
    if len(pts) > COLOR_POINTS:
        step = len(pts) / COLOR_POINTS
        pts = [pts[int(k * step)] for k in range(COLOR_POINTS)]
    ax, ay = to_level(anchor[0], lv), to_level(anchor[1], lv)
    offs = [(x - ax, y - ay) for x, y in pts]
    n = w * h
    out = []
    for i, ft in enumerate(fits):
        if not ft.visible:
            out.append(None)
            continue
        c, sn = ft.s * math.cos(ft.r), ft.s * math.sin(ft.r)
        cx, cy = to_level(ft.x, lv), to_level(ft.y, lv)
        img = win.color[i]
        acc = [0, 0, 0]
        k = 0
        for px, py in offs:
            xi, yi = int(round(c * px - sn * py + cx)), int(round(sn * px + c * py + cy))
            if 0 <= xi < w and 0 <= yi < h:
                j = yi * w + xi
                acc[0] += img[2 * n + j]  # the planes are G, B, R
                acc[1] += img[j]
                acc[2] += img[n + j]
                k += 1
        out.append(_hex([v / k for v in acc]) if k else None)
    return out


# ----------------------------------------------------------------------------- the record
def frame_rows(tr):
    rows = []
    for i, f in enumerate(tr.fits):
        row = {"n": tr.frames[i], "t": tr.t(i), "present": round(max(0.0, f.ncc), 2)}
        if f.visible:
            row.update(tr.rel(i))
            row["color"] = tr.colors[i]
        else:
            row.update({k: None for k in ("dx", "dy", "scale", "rot", "opacity", "color")})
        row["residual"] = round(f.resid, 2) if f.inside >= INSIDE_MIN else None
        rows.append(row)
    return rows


STATE_KEYS = ("dx", "dy", "scale", "rot", "opacity")


class Cut:
    """The window cut into segments, with what could not be measured, from a Track and its frame rows."""

    def __init__(self, tr, rows):
        self.tr, self.rows = tr, rows
        fits = tr.fits
        self.vis = [f.visible for f in fits]
        self.Q = [{"scale": f.s, "rot": math.degrees(f.r), "x": f.x, "y": f.y, "opacity": f.gain} for f in fits]
        self.tol = tolerances(self.Q, self.vis)
        same = {
            "scale": max(self.tol["scale"], MOVE_TOL["scale"]),
            "rot": max(self.tol["rot"], MOVE_TOL["rot"]),
            "xy": max(self.tol["xy"], MOVE_TOL["dx"] * min(tr.W * tr.kx, tr.H * tr.ky)),
            "opacity": max(self.tol["opacity"], MOVE_TOL["opacity"]),
        }
        self.holds = holds(self.Q, self.vis, self.tol, same)
        hold_frames = [fits[i].ncc for a, b in self.holds for i in range(a, b + 1)]
        self.hold_ncc = statistics.median(hold_frames) if hold_frames else fits[tr.ref].ncc
        self.segs, self.unresolved, self.spans = [], [], []
        self.edge_unknown = {}
        self.rival_told = set()  # frames whose rival is already why an entrance or exit is unresolved
        self._cut()

    # --- helpers
    def state(self, i):
        return {k: self.rows[i][k] for k in STATE_KEYS}

    def hold_state(self, a, b):
        return {k: rnd(statistics.median(self.rows[i][k] for i in range(a, b + 1)), 4) for k in STATE_KEYS}

    def seg(self, kind, a, b, start=None, end=None, steps=None):
        """A segment from frame a to frame b; a movement (enter, move, exit) counts its frames as steps from
        its start to its end and gets overshoot and ease."""
        s = {
            "kind": kind,
            "from": self.tr.t(a),
            "to": self.tr.t(b),
            "frames": steps if steps is not None else b - a + 1,
            "start": start,
            "end": end,
            "overshoot": None,
            "ease": None,
        }
        if steps is not None:
            s["overshoot"], s["ease"] = self.motion(a, b, start, end)
            self.spans.append((s, a, b))
        self.segs.append(s)
        return s

    def runs_of(self, a, b):
        """Frames a..b (none of them held) as absent runs and runs of a region seen apart from any hold."""
        i = a
        while i <= b:
            j = i
            while j + 1 <= b and self.vis[j + 1] == self.vis[i]:
                j += 1
            if self.vis[i] and j > i:
                self.seg("move", i, j, start=self.state(i), end=self.state(j), steps=j - i)
            elif self.vis[i]:  # shown on one frame: no movement can be told within it
                self.seg("hold", i, i, start=self.state(i), end=self.state(i))
            else:
                self.seg("absent", i, j)
            i = j + 1

    # --- cutting
    def _cut(self):
        n, vis, hl = self.tr.n, self.vis, self.holds
        if not hl:
            self.runs_of(0, n - 1)
            return
        a0 = hl[0][0]
        f0 = a0
        while f0 - 1 >= 0 and vis[f0 - 1]:
            f0 -= 1
        if f0 > 0:
            self.runs_of(0, f0 - 1)
        if f0 < a0:
            self.seg("enter", f0, a0, start=self.state(f0), end=self.hold_state(*hl[0]), steps=a0 - f0)
            self.edge("enter", f0, f0 + 1, -1)
        for k, (a, b) in enumerate(hl):
            hs = self.hold_state(a, b)
            self.hold(a, b, hs)
            if k + 1 == len(hl):
                break
            c, d = hl[k + 1]
            if all(vis[i] for i in range(b + 1, c)):
                self.seg("move", b, c, start=hs, end=self.hold_state(c, d), steps=c - b)
                continue
            x = b
            while x + 1 < c and vis[x + 1]:
                x += 1
            y = c
            while y - 1 > x and vis[y - 1]:
                y -= 1
            if x > b:
                self.seg("exit", b, x, start=hs, end=self.state(x), steps=x - b)
                self.edge("exit", x, x - 1, 1)
            self.runs_of(x + 1, y - 1)
            if y < c:
                self.seg("enter", y, c, start=self.state(y), end=self.hold_state(c, d), steps=c - y)
                self.edge("enter", y, y + 1, -1)
        b0 = hl[-1][1]
        l0 = b0
        while l0 + 1 < n and vis[l0 + 1]:
            l0 += 1
        if l0 > b0:
            self.seg("exit", b0, l0, start=self.hold_state(*hl[-1]), end=self.state(l0), steps=l0 - b0)
            self.edge("exit", l0, l0 - 1, 1)
        if l0 + 1 < n:
            self.runs_of(l0 + 1, n - 1)
        for s, a, b in self.spans:
            bad = [i for i in range(a, b + 1) if self.weak(i)]
            for x, y in _runs(bad):
                self.unresolved.append({"from": self.tr.t(x), "to": self.tr.t(y), "why": self.weak_why(x, y)})
            if not bad and s["start"] and s["end"]:
                why = self.not_rigid(s, a, b)
                if why:
                    self.unresolved.append({"from": s["from"], "to": s["to"], "why": why})
        self.segs.sort(key=lambda s: (s["from"], s["to"]))
        for u in self.unresolved:
            u.pop("edge", None)
            u.pop("window", None)
        self.unresolved.sort(key=lambda u: (u["from"], u["to"]))

    def hold(self, a, b, hs):
        """A hold, split where it shows something else (a share of its pixels unexplained while it stays put)."""
        changed = [i for i in range(a, b + 1) if self.tr.fits[i].resid >= CHANGE_RESID]
        cur = a
        for x, y in _runs(changed):
            if x > cur:
                self.seg("hold", cur, x - 1, start=hs, end=hs)
            self.seg("change", x, y, start=hs, end=hs)
            cur = y + 1
        if cur <= b:
            self.seg("hold", cur, b, start=hs, end=hs)

    def weak(self, i):
        """A frame of a movement where the fit cannot be trusted: the region is not found although it is on both
        sides, a place that does not show it places its edges better than where it shows (its rival; unless that
        is already why its entrance or exit is unresolved), or it shows at full strength and still matches far
        worse than while it holds."""
        f = self.tr.fits[i]
        return (
            not f.visible
            or (f.rival is not None and i not in self.rival_told)
            or (self.rows[i]["opacity"] >= OPAQUE and f.ncc < WEAK_FIT * self.hold_ncc)
        )

    def rival_why(self, f):
        """What a fit with a rival shows and why its reading is not trusted."""
        return (
            f"the region counts as there where it is placed (similarity {f.ncc:.2f}), but a place that does not show "
            f"it matches its edges better ({f.rival.fit:.2f} at {f.rival.s / self.tr.fits[self.tr.ref].s:.2f} of its "
            f"size, against {f.fit:.2f}): it may show only in part, faint, or what holds beside it in the box may be "
            f"what shows"
        )

    def weak_why(self, x, y):
        fs = self.tr.fits[x : y + 1]
        lost = sum(1 for f in fs if not f.visible)
        if lost:
            return (
                f"the region is not found on {lost} of these {len(fs)} frame(s) although it is on both sides: "
                f"something in front of it, motion blur, a see-through region over a busy picture or a shape that "
                f"changes; its values there are not measured"
            )
        rivals = [f for f in fs if f.rival is not None]
        if rivals:
            return (
                f"on {len(rivals)} of these {len(fs)} frame(s) "
                + self.rival_why(min(rivals, key=lambda f: f.fit))
                + "; its values there may not be its own"
            )
        worst = min(fs, key=lambda f: f.ncc)
        return (
            f"the fit matches it only weakly here (similarity {worst.ncc:.2f}, against {self.hold_ncc:.2f} while it "
            f"holds; {round(100 * worst.resid)}% of its pixels unexplained) while it shows at full strength: "
            f"something in front of it, motion blur or a shape that changes"
        )

    def not_rigid(self, s, a, b):
        """Why a small movement may be the region's content changing rather than the region moving, or None:
        over its frames the fit leaves at least NONRIGID_RESID of the region's pixels unexplained, and the
        movement (start to end, or its overshoot) shifts the region's edges by less than NONRIGID_MOVE of
        its size."""
        res = statistics.median(self.tr.fits[i].resid for i in range(a, b + 1))
        if res < NONRIGID_RESID:
            return None
        tr, st, en = self.tr, s["start"], s["end"]
        over = s["overshoot"] or {}
        mag = max(
            abs(math.log(max(1e-6, en["scale"]) / max(1e-6, st["scale"]))) + over.get("scale", 0),
            (abs(en["rot"] - st["rot"]) + over.get("rot", 0)) * math.pi / 180 * 0.5,
            (abs(en["dx"] - st["dx"]) + over.get("dx", 0)) / (tr.size0 / tr.kx / tr.W),
            (abs(en["dy"] - st["dy"]) + over.get("dy", 0)) / (tr.size0 / tr.ky / tr.H),
        )
        if mag >= NONRIGID_MOVE:
            return None
        return (
            f"{round(100 * res)}% of the region's pixels change on their own here (the fit leaves them "
            f"unexplained), and this movement shifts its edges by only {100 * mag:.1f}% of its size: it may be "
            f"what it shows changing, not it moving"
        )

    def edge(self, side, f0, nxt, out):
        """Whether the first visible frame f0 of an entrance (out -1: the frame before it shows nothing) or the
        last visible frame of an exit (out 1) is where it begins (ends). It is when the region, carried one
        frame further out at the rate of its first (last) step, would still have been seen there: no smaller
        than the search looks for, strong enough to be told from the picture behind it, inside the area
        searched. Otherwise the span is unresolved."""
        tr, rows = self.tr, self.rows
        beyond = f0 + out
        word = "begins" if side == "enter" else "ends"
        which = "first" if side == "enter" else "last"
        if beyond < 0 or beyond >= tr.n:
            why = (
                f"it is already moving at the window's {'start' if out < 0 else 'end'}: where it {word} is not "
                f"in the window"
            )
            self._edge_unresolved(side, f0, f0, why, window=True)
            return
        r0, r1 = rows[f0], rows[nxt]
        t0 = f"its {which} visible frame ({fmt_t(r0['t'])} s)"
        s_b = r0["scale"] - (r1["scale"] - r0["scale"])
        o_b = r0["opacity"] - (r1["opacity"] - r0["opacity"])
        lim = self.opacity_limit(f0, beyond)
        q0, q1 = self.Q[f0], self.Q[nxt]
        x_b, y_b = 2 * q0["x"] - q1["x"], 2 * q0["y"] - q1["y"]
        step = math.hypot(q1["x"] - q0["x"], q1["y"] - q0["y"])
        s_r = q0["scale"] / tr.fits[tr.ref].s
        hw, hh = 0.5 * (tr.eb0[2] - tr.eb0[0]) * s_r, 0.5 * (tr.eb0[3] - tr.eb0[1]) * s_r
        w0, h0 = tr.area[2] * tr.kx, tr.area[3] * tr.ky
        ix = max(0.0, min(x_b + hw, w0 - 0.5) - max(x_b - hw, -0.5))
        iy = max(0.0, min(y_b + hh, h0 - 0.5) - max(y_b - hh, -0.5))
        inside_b = ix * iy / max(1e-9, 4 * hw * hh)
        if s_b < SCALE_MIN * tr.fits[tr.ref].s:
            why = (
                f"{t0} shows it at scale {r0['scale']:.2f}, changing by {abs(r1['scale'] - r0['scale']):.2f} a "
                f"frame: one frame further it would be smaller than {SCALE_MIN} of its size, which the search "
                f"does not look for, so it may {'grow from' if out < 0 else 'shrink to'} nothing"
            )
        elif o_b < lim:
            why = (
                f"{t0} shows it at opacity {r0['opacity']:.2f}, changing by {abs(r1['opacity'] - r0['opacity']):.2f} "
                f"a frame: one frame further it would be fainter than {lim:.2f}, which cannot be told from the "
                f"picture behind it here, so it may fade {'in from' if out < 0 else 'out to'} nothing"
            )
        elif inside_b < INSIDE_MIN:
            why = (
                f"one frame beyond {t0}, at the rate it moves, only {round(100 * inside_b)}% of it would lie inside "
                f"the area searched (the frame, or the box widened by its own size each side), so it may "
                f"{'come in from' if out < 0 else 'leave to'} beyond that edge"
            )
        elif step > SEARCH_REACH * tr.size0:
            why = (
                f"it moves {step / tr.kx:.0f} px a frame at {t0}, further than the search reaches from where it was "
                f"last seen, so it may have been there a frame {'earlier' if out < 0 else 'later'} unseen"
            )
        elif tr.fits[f0].rival is not None:
            why = f"on {t0} " + self.rival_why(tr.fits[f0])
            self.rival_told.add(f0)
        else:
            return
        self._edge_unresolved(side, min(f0, beyond), max(f0, beyond), why + f": where it {word} is not measured")

    def _edge_unresolved(self, side, a, b, why, window=False):
        self.edge_unknown[side] = True
        self.unresolved.append({"from": self.tr.t(a), "to": self.tr.t(b), "why": why, "edge": True, "window": window})

    def opacity_limit(self, f0, beyond):
        """The faintest opacity at which the region would count as there in front of the picture at frame
        `beyond` (next to it, showing nothing): where a / sqrt(a^2 + (1-a)^2 r^2), its similarity with r the
        contrast there against the reference's, reaches VISIBLE_NCC; never under 0.1 (a gain that small is
        within the fit's noise)."""
        e_sd = self.tr.sd_ref
        b_sd = self.tr.fits[beyond].sd
        if e_sd <= 0:
            return 0.1
        k = VISIBLE_NCC / math.sqrt(1 - VISIBLE_NCC**2) * b_sd / e_sd
        return max(0.1, k / (1 + k))

    def motion(self, a, b, start, end):
        """Overshoot and ease of a movement from frame a to frame b: for each quantity, how far it goes past
        its end value in its own direction (for one that returns to where it started, how far it goes), and
        the ease of the dominant one over EASE_MIN frames or more, fitted over the frames."""
        over = {}
        for k in STATE_KEYS:
            vals = [self.rows[i][k] for i in range(a, b + 1) if self.rows[i][k] is not None]
            if not vals:
                continue
            d = end[k] - start[k]
            tol = MOVE_TOL[k]
            past = max((v - end[k]) * (1 if d > 0 else -1) for v in vals) if abs(d) > tol else 0.0
            if abs(d) <= tol:
                past = max(abs(v - end[k]) for v in vals)
            if past > tol:
                over[k] = round(past, 4)
        if b - a < EASE_MIN:
            return over or None, list(LINEAR)
        k = self.dominant(start, end)
        if k is None:
            return over or None, list(LINEAR)
        d = end[k] - start[k]
        ts, ps = [], []
        for i in range(a + 1, b):
            if self.rows[i][k] is not None:
                ts.append((i - a) / (b - a))
                ps.append((self.rows[i][k] - start[k]) / d)
        return over or None, fit_ease(ts, ps, self.noise(k) / abs(d)) if ts else list(LINEAR)

    def noise(self, k):
        """How much a held value of this quantity varies, in the record's units (half the hold tolerance)."""
        tr, tol = self.tr, self.tol
        return (
            0.5
            * {
                "dx": tol["xy"] / tr.kx / tr.W,
                "dy": tol["xy"] / tr.ky / tr.H,
                "scale": tol["scale"],
                "rot": tol["rot"],
                "opacity": tol["opacity"],
            }[k]
        )

    def changes(self, held, edge):
        """How much each kind of change alters the region: size as the log of its ratio, opacity as its
        change, place in region sizes."""
        tr = self.tr
        return {
            "scale": abs(math.log(max(1e-6, edge["scale"]) / max(1e-6, held["scale"]))),
            "opacity": abs(edge["opacity"] - held["opacity"]),
            "dx": abs(edge["dx"] - held["dx"]) / (tr.size0 / tr.kx / tr.W),
            "dy": abs(edge["dy"] - held["dy"]) / (tr.size0 / tr.ky / tr.H),
        }

    def dominant(self, start, end):
        ch = self.changes(start, end)
        k = max(ch, key=ch.get)
        return k if ch[k] > 1e-3 else None

    def seconds(self, seg):
        """A movement's length in seconds, from the frames' true times (not the rounded ones)."""
        a, b = next((a, b) for s, a, b in self.spans if s is seg)
        return self.tr.pts[self.tr.frames[b]] - self.tr.pts[self.tr.frames[a]]

    def keys(self, side):
        """The entrance (exit) as a caption or graphic gives it: the start (for the exit, the end) relative to
        the held state, the time from it to the hold, the ease, and the style by the dominant change."""
        seg = next((s for s in self.segs if s["kind"] == side), None)
        if seg is None or self.edge_unknown.get(side):
            return None
        held = seg["end"] if side == "enter" else seg["start"]
        edge = seg["start"] if side == "enter" else seg["end"]
        ch = self.changes(held, edge)
        style = {"scale": "pop", "opacity": "fade", "dx": "rise", "dy": "rise"}[max(ch, key=ch.get)]
        return {
            f"{side}_style": style,
            f"{side}_dx": rnd(edge["dx"] - held["dx"], 4),
            f"{side}_dy": rnd(edge["dy"] - held["dy"], 4),
            f"{side}_scale": rnd(edge["scale"] / held["scale"], 3),
            f"{side}_opacity": rnd(edge["opacity"] / held["opacity"], 2),
            f"{side}_dur": rnd(self.seconds(seg), 3),
            f"{side}_ease": seg["ease"] or list(LINEAR),
        }


MOVE_TOL = {"dx": 0.002, "dy": 0.002, "scale": 0.01, "rot": 0.5, "opacity": 0.03}  # a quantity changes (or
# overshoots) only past these: about the fit's own spread on a held region
SMALL_MOVE = 0.02  # a movement that changes the region by less than this (movement_size: a share of the frame, or
# the log of its scale) is small: the least the camera's own measurement counts as a move (camera.MOVE_MIN) ...
SMALL_RUN = 3  # ... and this many small ones in a row (handheld wobble, a busy picture) are one listed movement
SHEET_MAX_PAGES = 3  # the evidence sheet holds at most this many pages: past what they hold, fewer frames of each
# movement, evenly spread, and the record says what it kept (sheet_note)


def _runs(idx):
    out = []
    for i in idx:
        if out and i == out[-1][1] + 1:
            out[-1][1] = i
        else:
            out.append([i, i])
    return [tuple(r) for r in out]


def changed(s):
    """Whether a movement changes anything past what the record counts as a change (MOVE_TOL), from its start
    to its end or past its end (overshoot): a movement that changes nothing (`no change`) is not listed."""
    a, b = s.get("start"), s.get("end")
    if not (a and b):
        return True
    return bool(s.get("overshoot")) or any(abs(b[k] - a[k]) > MOVE_TOL[k] for k in STATE_KEYS)


def movement_size(s):
    """How much a movement changes the region at most: its place (shares of the frame), its size (the log of its
    scale), its turn (the share of the region's half-width its corners move) and its opacity, each from its start
    to its end with any overshoot past it."""
    a, b, over = s["start"], s["end"], s.get("overshoot") or {}
    sizes = [
        abs(b["dx"] - a["dx"]) + over.get("dx", 0),
        abs(b["dy"] - a["dy"]) + over.get("dy", 0),
        abs(math.log(max(1e-6, b["scale"]) / max(1e-6, a["scale"]))) + over.get("scale", 0),
        (abs(b["rot"] - a["rot"]) + over.get("rot", 0)) * math.pi / 180 * 0.5,
        abs(b["opacity"] - a["opacity"]) + over.get("opacity", 0),
    ]
    return max(sizes)


def item_groups(segs):
    """The segments listed as movements, grouped one list per movement, in time order: each entrance, exit and
    change and each movement that changes something (changed()); a run of
    SMALL_RUN movements or more in a row, each under SMALL_MOVE (handheld wobble, a busy picture), with only holds
    between them, is one."""
    groups, run = [], []

    def flush():
        groups.extend([run[:]] if len(run) >= SMALL_RUN else [[x] for x in run])
        run.clear()

    for s in segs:
        if s["kind"] == "hold" or s["kind"] == "move" and not changed(s):
            continue
        if s["kind"] == "move" and movement_size(s) < SMALL_MOVE:
            run.append(s)
            continue
        flush()
        if s["kind"] in MOVES:
            groups.append([s])
    flush()
    return groups


def track_record(tr, name):
    """The record `look/<name>.json` holds."""
    rows = frame_rows(tr)
    cut = Cut(tr, rows)
    for k, group in enumerate(item_groups(cut.segs), 1):
        for s in group:
            s["id"] = f"move:{name}:{k}"
    fr = [tr.pts[tr.frames[i + 1]] - tr.pts[tr.frames[i]] for i in range(tr.n - 1)]
    rec = {
        "kind": "track",
        "name": name,
        "box": [round(v, 4) for v in tr.box],
        "window": [tr.t(0), tr.t(tr.n - 1)],
        "ref_frame": tr.frames[tr.ref],
        "ref_t": tr.t(tr.ref),
        "fps": round(1 / statistics.median(fr), 3),
        "anchor": [round(tr.fx(tr.anchor[0]), 4), round(tr.fy(tr.anchor[1]), 4)],
        "element_box": [round(v, 4) for v in (tr.fx(tr.eb0[0]), tr.fy(tr.eb0[1]), tr.fx(tr.eb0[2]), tr.fy(tr.eb0[3]))],
        "tolerance": {
            "dx": round(cut.tol["xy"] / tr.kx / tr.W, 4),
            "dy": round(cut.tol["xy"] / tr.ky / tr.H, 4),
            "scale": round(cut.tol["scale"], 4),
            "rot": round(cut.tol["rot"], 2),
            "opacity": round(cut.tol["opacity"], 3),
        },
        "frames": rows,
        "segments": cut.segs,
        "unresolved": cut.unresolved,
    }
    for side in ("enter", "exit"):
        keys = cut.keys(side)
        if keys:
            rec[side] = keys
    return rec, cut


MOVES = ("enter", "move", "exit", "change")


# ----------------------------------------------------------------------------- the evidence sheet
def _even(idx, cap):
    """At most cap of these indices, the first and last among them, the rest evenly between."""
    idx = list(idx)
    if len(idx) <= cap:
        return idx
    return sorted({idx[round(k * (len(idx) - 1) / (cap - 1))] for k in range(cap)})


def sheet_frames(rec, tr, cap=None):
    """Window indices to show, and a note when they are fewer than the frames to show: the reference, then for
    each listed movement its frames from the one before it began (an entrance: the last frame without it) to the one
    after it ended (an exit: the first without it), sampled evenly past SHEET_MOVE_FRAMES (a run of small movements
    is one movement: its frames are sampled over the whole run); for a change its first and last frames; each
    unresolved span's frames. Past `cap` frames in all, each keeps its first and last frames and fewer between,
    then those are thinned evenly to `cap` over the whole window, which can drop some movements' end frames: the note
    says of how many movements the first and last frames are shown.
    With none of these, the window's first and last frames."""
    t_of = {round(r["t"], 3): i for i, r in enumerate(rec["frames"])}
    spans, at = [], {}  # [first, last, only the ends] for each item, change and unresolved stretch
    for s in rec["segments"]:
        a, b = t_of[s["from"]], t_of[s["to"]]
        a, b = a - (s["kind"] == "enter"), b + (s["kind"] == "exit")
        if s.get("id") in at:
            spans[at[s["id"]]][1] = b
        elif s.get("id") or s["kind"] == "change":
            if s.get("id"):
                at[s["id"]] = len(spans)
            spans.append([a, b, s["kind"] == "change"])
    spans += [[t_of[u["from"]], t_of[u["to"]], False] for u in rec["unresolved"]]
    lists = [
        [max(0, a), min(tr.n - 1, b)] if ends else _even(range(max(0, a), min(tr.n - 1, b) + 1), SHEET_MOVE_FRAMES)
        for a, b, ends in spans
    ]
    want = sorted({i for x in lists for i in x} - {tr.ref})
    note = None
    if cap and len(want) > cap - 1:
        every = sorted({i for a, b, _ in spans for i in range(max(0, a), min(tr.n - 1, b) + 1)} - {tr.ref})
        per = max(2, (cap - 1) // len(lists))
        want = _even(sorted({i for x in lists for i in _even(x, per)} - {tr.ref}), cap - 1)
        shown = set(want) | {tr.ref}
        ends = sum(1 for x in lists if x[0] in shown and x[-1] in shown)  # the thinning can drop an item's ends
        kept = (
            "the first and last of each and frames evenly between"
            if ends == len(lists)
            else f"frames evenly over them, with the first and last of {ends} of the {len(lists)}"
        )
        note = (
            f"the sheet shows {len(want)} of the {len(every)} frames its {len(lists)} movements, changes and "
            f"unresolved stretches span (on {SHEET_MAX_PAGES} pages at most, with the reference): {kept}; "
            f"look/{rec['name']}.json holds every frame's values"
        )
    return [tr.ref] + (want or sorted({0, tr.n - 1} - {tr.ref})), note


def draw_sheet(video, info, rec, tr, d, name, tmp):
    """look/<name>.jpg: each frame sheet_frames picks, with the box the fit places the region in drawn on it
    and the measured values under it (pages _01, _02 ... when they do not fit on one)."""
    idx, _ = sheet_frames(rec, tr)
    rows = rec["frames"]
    kind_at = {}
    for s in rec["segments"]:
        for i, r in enumerate(rows):
            if s["from"] <= r["t"] <= s["to"] and (i not in kind_at or s["kind"] != "hold"):
                kind_at[i] = s["kind"]
    boxes = [tr.box_at(i) for i in idx if tr.fits[i].visible] + [list(tr.box)]
    x0, y0 = min(b[0] for b in boxes), min(b[1] for b in boxes)
    x1, y1 = max(b[2] for b in boxes), max(b[3] for b in boxes)
    mx, my = 0.25 * (x1 - x0), 0.25 * (y1 - y0)
    crop = [max(0.0, x0 - mx), max(0.0, y0 - my), min(1.0, x1 + mx), min(1.0, y1 + my)]
    cw, ch, _ = cell_dims(info, crop, CELL_LONG)
    lines = 3  # the labels under each cell, as compose lays them: the cap is SHEET_MAX_PAGES pages of these cells
    cols, rows_ = plan_grid(cw, ch + lines * round(label_fs(cw) * 1.25) + 6, 10**6)
    idx, note = sheet_frames(rec, tr, SHEET_MAX_PAGES * cols * rows_)
    if note:
        rec["sheet_note"] = note
    cellmap = extract_cells(video, [tr.frames[i] for i in idx], crop, cw, ch, tmp, "tk", info)
    W, H = info["width"], info["height"]
    cx, cy, cpw, cph = _box_px(crop, W, H)  # the crop as extracted
    cells = []
    for i in idx:
        r = rows[i]
        top = f"{fmt_t(r['t'])} #{r['n']} " + ("reference" if i == tr.ref else kind_at.get(i, ""))
        if tr.fits[i].visible:
            lines = [top, f"scale {r['scale']:.3f} opacity {r['opacity']:.2f}", f"dx {r['dx']:+.4f} dy {r['dy']:+.4f}"]
            b = tr.box_at(i)
            b = [(b[0] * W - cx) / cpw, (b[1] * H - cy) / cph, (b[2] * W - cx) / cpw, (b[3] * H - cy) / cph]
            b = [min(1.0, max(0.0, v)) for v in b]
        else:
            lines = [top, "not found", f"(similarity {r['present']:.2f})"]
            b = None
        cells.append({"path": cellmap[tr.frames[i]], "lines": lines, "box": b, "hi": i == tr.ref})
    return compose(cells, cw, ch, 3, os.path.join(d, "look", name), tmp)


# ----------------------------------------------------------------------------- the command
def seg_line(s):
    """One segment, in a line of the printout."""
    span = f"{fmt_t(s['from'])}-{fmt_t(s['to'])} s"
    if s["kind"] in ("absent", "hold"):
        extra = ""
        if s["kind"] == "hold" and s["start"]:
            st = s["start"]
            extra = f": scale {st['scale']:.3f}x, dx {st['dx']:+.4f}, dy {st['dy']:+.4f}, opacity {st['opacity']:.2f}"
        return f"{span} {s['kind']}{extra}"
    if s["kind"] == "change":
        return f"{span} change: it stays in place and shows something else"
    a, b = s["start"], s["end"]
    parts = []
    for k, fmt in (
        ("scale", "{:.3f}x"),
        ("dx", "{:+.4f}"),
        ("dy", "{:+.4f}"),
        ("rot", "{:+.1f}°"),
        ("opacity", "{:.2f}"),
    ):
        if abs(b[k] - a[k]) > MOVE_TOL[k]:
            parts.append(f"{k} {fmt.format(a[k])} to {fmt.format(b[k])}")
    line = f"{span} {s['kind']}, {s['frames']} frame{'s' if s['frames'] != 1 else ''}: " + (
        ", ".join(parts) or "no change"
    )
    if s["overshoot"]:
        line += "; overshoot " + ", ".join(f"{k} {v}{'°' if k == 'rot' else ''}" for k, v in s["overshoot"].items())
    ease = ease_told(s)
    if ease:
        line += "; ease linear" if ease == LINEAR else f"; ease {ease}"
    return line


def ease_told(s):
    """A movement's ease as its frames tell it: its fitted curve ([0, 0, 1, 1], the straight line, when the frames
    cannot tell it from one), or None under EASE_MIN frames, too few to tell a curve (the record keeps
    [0, 0, 1, 1] for it, as a caption's params take it)."""
    return s["ease"] if s.get("ease") and s["frames"] >= EASE_MIN else None


def run_line(g):
    """A run of small movements listed as one, in a line of the printout."""
    sizes = [movement_size(s) for s in g]
    return (
        f"{fmt_t(g[0]['from'])}-{fmt_t(g[-1]['to'])} s: {len(g)} small movements in a row, with holds between, the "
        f"largest {max(sizes):.4f} of the frame or of its size; each is in the record"
    )


def item_segments(rec):
    """{movement id: its segments, in order}: one segment, or the run of small movements it stands for."""
    out = {}
    for s in rec["segments"]:
        if s.get("id"):
            out.setdefault(s["id"], []).append(s)
    return out


def cmd_track(a):
    d = os.path.abspath(a.dir)
    idx, pts, _ = load_dir(d)
    info = idx["facts"]
    box = parse_box(a.box)
    if a.end <= a.start:
        die("--to must be later than --from")
    frames = frames_between(pts, a.start, a.end)
    if len(frames) < 3:
        die("the window holds fewer than 3 frames")
    if len(frames) > MAX_FRAMES:
        die(f"the window holds {len(frames)} frames; follow one movement at a time, in windows of at most {MAX_FRAMES}")
    ref = None
    if a.ref is not None:
        r = nearest_frame(pts, a.ref)
        if r not in frames:
            die("--ref must be a moment inside the window")
        ref = frames.index(r)
    name = a.name or (
        f"track_{pts[frames[0]]:.2f}_{pts[frames[-1]]:.2f}_" + "-".join(f"{round(x * 100):02d}" for x in box)
    )
    if not re.fullmatch(r"[A-Za-z0-9_.-]+", name):
        die("--name may hold only letters, digits, '_', '.' and '-'")
    claim_name(idx, name, "track")
    tmp = scratch_dir(d, "track")
    tr = measure_track(idx["video"], info, pts, frames, box, ref, tmp)
    where = "box " + ",".join(f"{x:.3f}" for x in box)
    if isinstance(tr, str):
        shutil.rmtree(tmp, ignore_errors=True)
        die(f"track {name}: {where} not followed: {tr}")
    rec, cut = track_record(tr, name)
    imgs = draw_sheet(idx["video"], info, rec, tr, d, name, tmp)
    rec["images"] = [{"path": os.path.relpath(im["path"], d), "w": im["w"], "h": im["h"]} for im in imgs]
    shutil.rmtree(tmp, ignore_errors=True)
    write_json(os.path.join(d, "look", name + ".json"), rec, indent=1, ensure_ascii=False)
    record_followup(
        d,
        {
            "cmd": "track",
            "json": f"look/{name}.json",
            "window": rec["window"],
            "box": box,
            "frames": [rec["ref_frame"]],
            "images": rec["images"],
        },
    )
    print_track(rec, imgs, d, a.ref is not None)


def print_track(rec, imgs, d, ref_given):
    where = "box " + ",".join(f"{x:.3f}" for x in rec["box"])
    w0, w1 = rec["window"]
    print(
        f"track {rec['name']}: {where}, {fmt_t(w0)}-{fmt_t(w1)} s ({len(rec['frames'])} frames at {rec['fps']:g} fps)"
    )
    how = "given" if ref_given else "the middle of the longest hold"
    eb = ",".join(f"{x:.3f}" for x in rec["element_box"])
    print(
        f"  reference #{rec['ref_frame']} at {fmt_t(rec['ref_t'])} s ({how}): the values of frames and segments are "
        f"relative to it, ENTER and EXIT to the state held after (before) the movement. The region's own pixels: "
        f"box {eb}, center {rec['anchor'][0]:.3f},{rec['anchor'][1]:.3f} (dx and dy follow this point)"
    )
    runs = {i: g for i, g in item_segments(rec).items() if len(g) > 1}
    for s in rec["segments"]:
        if s.get("id") in runs:  # a run of small movements, one item: one line, its holds and movements inside
            if s is runs[s["id"]][0]:
                print(f"  {s['id']} {run_line(runs[s['id']])}")
            continue
        if s["kind"] == "hold" and any(g[0]["from"] <= s["from"] and s["to"] <= g[-1]["to"] for g in runs.values()):
            continue
        print(f"  {s.get('id', '') + ' ' if s.get('id') else ''}{seg_line(s)}")
    for u in rec["unresolved"]:
        print(f"  UNRESOLVED {fmt_t(u['from'])}-{fmt_t(u['to'])} s: {u['why']}")
    for side in ("enter", "exit"):
        if rec.get(side):
            unit = {"scale": "x", "dur": " s"}  # as a measured statement writes them
            print(
                f"  {side.upper()}: "
                + ", ".join(f"{k} {v}{unit.get(k.split('_', 1)[1], '')}" for k, v in rec[side].items())
            )
    print(
        f"  saved as look/{rec['name']}.json (every frame: present, dx, dy, scale, rot, opacity, color, residual); "
        f"the fitted box on each frame of each movement, to check by eye:"
    )
    if rec.get("sheet_note"):
        print(f"  SHEET: {rec['sheet_note']}")
    report_images(imgs, d)
