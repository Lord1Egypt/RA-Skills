"""The camera's fits: a picture fitted to another frame by `track`'s similarity fit (track.fit), how well the fit
explains that frame, and where one picture lies in another as a crop of it.

How well a fit explains the picture is measured block by block: the frame is cut into blocks (BLOCKS across the short
side, BLOCKS_LONG along the long one, or as many as the caller asks for), the similarity of each block with detail is
taken where the fit places it, and the median over the blocks is the fit's agreement. Something that moves on its own
or covers part of the picture (a person, a caption that changes at the cut) lowers a few blocks, not the median. The
frame-to-frame fits take it on blocks half as large each way (HALVES), one grid whatever is left out: a strip of the
picture between parts left out holds blocks of its own, and a block mixing a moving subject with the background is
small enough that the median follows the larger part. A part left out only takes its pixels out of the blocks it
covers.

Everything runs on small gray pictures from one ffmpeg run: every frame at CAM_PX (and half that) for the motion; the
frames either side of each shot change at CUT_PX and three halvings for the shot changes.
"""

import math
import os
import statistics

from . import track as T
from .media import EXACT, run, select_graph
from .util import die, write_text

# ----------------------------------------------------------------------------- sizes and blocks
CAM_PX = 96  # the frame's shorter side for the frame-to-frame motion: one pixel is about 1% of the frame,
# and the fit places the picture to a few hundredths of a pixel
CUT_PX = 192  # ... for the fits across a shot change, with 96, 48 and 24 (blurred) below it
CUT_LEVELS = 4
CUT_EDGE_STEP = 8  # the grid edge points are looked for on at CUT_PX (half that at each level above)
CUT_SPREAD_STEP = 4  # ... and the spread pixels' grid
EDGE_STEP = 6  # edge points are looked for on a grid this many pixels apart (at the larger size)
SPREAD_STEP = 4  # the agreement is measured on pixels this far apart
BLOCKS, BLOCKS_LONG = 4, 6  # blocks across the frame's short side and along its long side
HALVES = (2 * BLOCKS, 2 * BLOCKS_LONG)  # blocks half as large each way (8 by 12): the frame-to-frame fits' grid
BLOCK_MIN_PX = 6  # a block counts with at least this many of its pixels compared ...
BLOCK_FLAT = 3.0  # ... spreading over more than this many gray levels (standard deviation): a flat block (sky,
# a wall, black) matches anything
BLOCKS_MIN = 6  # a fit is measured over at least this many blocks with detail (of the one grid it uses): the median
# is taken over at least this many similarities

# ----------------------------------------------------------------------------- crops
CROP_MIN = 0.4  # crops are looked for from 1x to 2.5x: the tighter picture shown down to 0.4 of its size
CROP_STEP = 1.06  # sizes the search tries, apart
CROP_INSIDE = 0.03  # a crop lies inside the wider picture to within this share of the frame each side
SEARCH_KEEP = 6  # the best places of the search that are fitted fully
SEARCH_POINTS = 64  # edge points (spread over the picture) the search scores each place with
ORIENT_BINS = 8  # edge directions the search tells apart


class Frames:
    """The decoded frames: `motion[lv][i]` at CAM_PX (lv 0) and half that (lv 1) for every frame, `cut[i]` (a
    list by level) at CUT_PX and its halvings for the frames either side of each shot change."""


def _size(W, H, short):
    k = min(1.0, short / min(W, H))
    return max(8, int(round(W * k / 4)) * 4), max(8, int(round(H * k / 4)) * 4)


def decode(video, info, n, cut_frames, tmp, window=None):
    """One ffmpeg run over the video: every frame (or only the frames `window` lists, by decoder frame number) at
    the motion sizes, the chosen frames (`cut_frames`) at the cut sizes. A stream that gives other than the frames
    asked for leaves that part None."""
    W, H = info["width"], info["height"]
    mw, mh = _size(W, H, CAM_PX)
    msizes = [(mw, mh), (mw // 2, mh // 2)]
    cw, ch = _size(W, H, CUT_PX)
    csizes = [(cw >> lv, ch >> lv) for lv in range(CUT_LEVELS)]
    cut_frames = sorted(set(cut_frames))
    count = n if window is None else len(window)
    g = "[0:v]split=2[all][sel];[all]" + ("" if window is None else select_graph(window)[len("[0:v]") :] + ",")
    g += "split=2[m0][m1];"
    g += f"[m0]scale={mw}:{mh}:flags=area{EXACT},format=gray[o0];"
    g += f"[m1]scale={mw // 2}:{mh // 2}:flags=area{EXACT},format=gray[o1]"
    outs = [("o0", mw * mh, count), ("o1", mw * mh // 4, count)]
    if cut_frames:
        sel = select_graph(cut_frames)
        g += ";[sel]" + sel[len("[0:v]") :] + f",split={CUT_LEVELS}" + "".join(f"[c{k}]" for k in range(CUT_LEVELS))
        for lv, (sw, sh) in enumerate(csizes):
            blur = f",gblur=sigma={T.COARSE_BLUR}" if lv == CUT_LEVELS - 1 else ""
            g += f";[c{lv}]scale={sw}:{sh}:flags=area{EXACT},format=gray{blur}[p{lv}]"
            outs.append((f"p{lv}", sw * sh, len(cut_frames)))
    else:
        g += ";[sel]nullsink"
    script = os.path.join(tmp, "camera_x.txt")
    write_text(script, g)
    args = ["ffmpeg", "-hide_banner", "-nostdin", "-y", "-loglevel", "error", "-i", video, "-an"]
    args += ["-/filter_complex", script]
    paths = []
    for tag, _, cnt in outs:
        p = os.path.join(tmp, f"camera_{tag}.raw")
        paths.append(p)
        args += ["-map", f"[{tag}]", "-fps_mode", "passthrough", "-frames:v", str(cnt), "-f", "rawvideo", p]
    r = run(args)
    if r.returncode != 0:
        die("decoding the frames for the camera failed: " + r.stderr.decode("utf-8", "ignore")[-400:])
    got = []
    for (_, size, cnt), p in zip(outs, paths):
        with open(p, "rb") as f:
            raw = f.read()
        fr = [raw[i : i + size] for i in range(0, len(raw) - size + 1, size)]
        got.append(fr if len(fr) == cnt else None)
    F = Frames()
    F.msizes, F.csizes = msizes, csizes
    F.motion = got[:2] if got[0] is not None and got[1] is not None else None
    F.cut = {}
    if cut_frames and all(x is not None for x in got[2:]):
        F.cut = {f: [got[2 + lv][k] for lv in range(CUT_LEVELS)] for k, f in enumerate(cut_frames)}
    return F


# ----------------------------------------------------------------------------- points and agreement
def center(size):
    """The middle of a level-0 picture in its pixel coordinates (pixel centers at integers)."""
    return (size[0] - 1) / 2, (size[1] - 1) / 2


def edge_points(img, w, h, lv, anchor, step, skip=None):
    """The pixels with an edge (track.GRAD_MIN) on a grid `step` apart at level lv, in the form track.fit takes:
    offset from the anchor (a level-0 point, here at level lv), gray value, the fit's steepest-descent terms."""
    ax, ay = T.to_level(anchor[0], lv), T.to_level(anchor[1], lv)
    pts = []
    for y in range(1, h - 1, step):
        row = y * w
        for x in range(1 + (y // step) % 2 * (step // 2), w - 1, step):
            k = row + x
            if skip is not None and skip[k]:
                continue
            gx = (img[k + 1] - img[k - 1]) * 0.5
            gy = (img[k + w] - img[k - w]) * 0.5
            if abs(gx) + abs(gy) < T.GRAD_MIN:
                continue
            px, py = x - ax, y - ay
            a, b = gx * px + gy * py, gy * px - gx * py
            pts.append(
                (px, py, float(img[k]), a, b, gx, gy)
                + (a * a, a * b, a * gx, a * gy, b * b, b * gx, b * gy, gx * gx, gx * gy, gy * gy)
            )
    return pts


def blocks_across(w, h, grid=(BLOCKS, BLOCKS_LONG)):
    """How many blocks the frame has across and down: `grid` gives them along its short side and its long side."""
    return (grid[0], grid[1]) if h >= w else (grid[1], grid[0])


def block_of(x, y, w, h, grid=(BLOCKS, BLOCKS_LONG)):
    bx, by = blocks_across(w, h, grid)
    return min(bx - 1, int(x * bx // w)) + bx * min(by - 1, int(y * by // h))


_GRIDS = {}  # (sizes, anchor, step, blocks) -> the grid spread_points samples: the same for every frame of those sizes


def _grid(sizes, anchor, step, blocks):
    """The grid of spread_points: each point's offset from the anchor, block, index at level 0, and for each level
    above, where it samples (index, row length, the bilinear weights)."""
    key = (tuple(sizes), anchor, step, blocks)
    if key not in _GRIDS:
        w, h = sizes[0]
        grid = []
        for y in range(step // 2, h - 1, step):
            for x in range(step // 2, w - 1, step):
                at = []
                for lv in range(1, len(sizes)):
                    lw, lh = sizes[lv]
                    qx = min(lw - 1.0001, max(0.0, T.to_level(x, lv)))
                    qy = min(lh - 1.0001, max(0.0, T.to_level(y, lv)))
                    xi, yi = int(qx), int(qy)
                    at.append((yi * lw + xi, lw, qx - xi, qy - yi))
                grid.append((x - anchor[0], y - anchor[1], block_of(x, y, w, h, blocks), y * w + x, at))
        _GRIDS[key] = grid
    return _GRIDS[key]


def spread_points(imgs, sizes, anchor, step, skip=None, blocks=(BLOCKS, BLOCKS_LONG)):
    """Pixels of level 0 on a grid `step` apart (edges or not): offset from the anchor, block (of `blocks` along
    the short and the long side), and the picture's value there at each level given (a picture shown smaller is
    compared with its own softer level, as track.measure does)."""
    pts = []
    img0 = imgs[0]
    for px, py, b, k0, at in _grid(sizes[: len(imgs)], anchor, step, blocks):
        if skip is not None and skip[k0]:
            continue
        vals = [img0[k0]]
        for lv, (k, lw, fx, fy) in enumerate(at, 1):
            im = imgs[lv]
            top = im[k] + (im[k + 1] - im[k]) * fx
            bot = im[k + lw] + (im[k + lw + 1] - im[k + lw]) * fx
            vals.append(top + (bot - top) * fy)
        pts.append((px, py, b) + tuple(vals))
    return pts


def _placed(PH, state):
    """Each spread point where a fit places it, with the reference's value at the matching softness."""
    s, r, x0, y0 = state
    c, sn = s * math.cos(r), s * math.sin(r)
    nlev = len(PH[0]) - 3 if PH else 1
    blur = min(nlev - 1.0, max(0.0, math.log2(1.0 / s))) if s > 0 else 0.0
    lo = int(blur)
    hi = min(nlev - 1, lo + 1)
    t = blur - lo
    for p in PH:
        yield (
            c * p[0] - sn * p[1] + x0,
            sn * p[0] + c * p[1] + y0,
            p[2],
            p[3 + lo] + (p[3 + hi] - p[3 + lo]) * t if hi != lo else p[3 + lo],
        )


def _sample(img, w, h, X, Y, skip):
    """The frame's value at (X, Y) (bilinear), or None outside it or where it is left out."""
    if not (0.0 <= X < w - 1.0001 and 0.0 <= Y < h - 1.0001):
        return None
    xi, yi = int(X), int(Y)
    k = yi * w + xi
    if skip is not None and skip[k]:
        return None
    fx, fy = X - xi, Y - yi
    a = img[k]
    top = a + (img[k + 1] - a) * fx
    b = img[k + w]
    return top + (b + (img[k + w + 1] - b) * fx - top) * fy


def _ncc(n, se, sv, see, sev, svv):
    vee, vvv = see / n - (se / n) ** 2, svv / n - (sv / n) ** 2
    return (sev / n - se * sv / n / n) / math.sqrt(vee * vvv) if vee > 1e-9 and vvv > 1e-9 else 0.0


def _block_sums(img, w, h, PH, state, skip):
    """For each block (each reference pixel's p[2]), the sums its similarity is taken from: the reference's pixels PH
    against the frame `img` (level 0) where a fit (state at level 0) places them: [n, se, sv, see, sev, svv]."""
    acc = {}
    s, r, x0, y0 = state
    c, sn = s * math.cos(r), s * math.sin(r)
    nlev = len(PH[0]) - 3 if PH else 1
    blur = min(nlev - 1.0, max(0.0, math.log2(1.0 / s))) if s > 0 else 0.0
    lo = int(blur)
    hi = min(nlev - 1, lo + 1)
    t = blur - lo
    xmax, ymax = w - 1.0001, h - 1.0001
    for p in PH:  # _placed and _sample written out: this loop runs for every point of every frame
        X = c * p[0] - sn * p[1] + x0
        Y = sn * p[0] + c * p[1] + y0
        if not (0.0 <= X < xmax and 0.0 <= Y < ymax):
            continue
        xi, yi = int(X), int(Y)
        k = yi * w + xi
        if skip is not None and skip[k]:
            continue
        fx, fy = X - xi, Y - yi
        a = img[k]
        top = a + (img[k + 1] - a) * fx
        bb = img[k + w]
        v = top + (bb + (img[k + w + 1] - bb) * fx - top) * fy
        b = p[2]
        e = p[3 + lo] + (p[3 + hi] - p[3 + lo]) * t if hi != lo else p[3 + lo]
        q = acc.get(b)
        if q is None:
            q = acc[b] = [0, 0.0, 0.0, 0.0, 0.0, 0.0]
        q[0] += 1
        q[1] += e
        q[2] += v
        q[3] += e * e
        q[4] += e * v
        q[5] += v * v
    return acc


def _sims(acc):
    """The similarity of each block with detail (BLOCK_MIN_PX pixels compared, spreading over more than BLOCK_FLAT)."""
    return {
        b: _ncc(*q) for b, q in acc.items() if q[0] >= BLOCK_MIN_PX and q[3] / q[0] - (q[1] / q[0]) ** 2 > BLOCK_FLAT**2
    }


def block_sims(img, w, h, PH, state, skip=None):
    """The similarity, block by block (the blocks with detail), of the reference's pixels PH to the frame `img`
    (level 0) where a fit (state at level 0) places them."""
    return _sims(_block_sums(img, w, h, PH, state, skip))


def agreement(img, w, h, PH, state, skip=None):
    """How well a fit explains the frame: the median of the similarities of PH's blocks (the grid PH was made on), and
    how many blocks that is."""
    sims = block_sims(img, w, h, PH, state, skip)
    return (statistics.median(sims.values()) if sims else 0.0), len(sims)


def pyramid(imgs, sizes, P, state, top, skips=None, iters=8):
    """track.fit from level `top` down to level 0, each level starting where the one above ended: the state, and
    whether the fit steered at any level (where it cannot, too little of the picture matches the points there, and
    the state stays where it started)."""
    steered = False
    for lv in range(top, -1, -1):
        if len(P[lv]) < 8:
            continue
        w, h = sizes[lv]
        st, moved, _ = T.fit(imgs[lv], w, h, P[lv], lv, state, iters, None, skips[lv] if skips else None)
        if moved:
            state, steered = st, True
    return state, steered


def inverse(st, anchor):
    """The fit the other way round: state (s, r, x, y) maps a reference point p (offset from the anchor) to
    s R p + (x, y); its inverse maps the frame's points back."""
    s, r, x, y = st
    tx, ty = x - anchor[0], y - anchor[1]
    c, sn = math.cos(-r) / s, math.sin(-r) / s
    return 1 / s, -r, anchor[0] - (c * tx - sn * ty), anchor[1] - (sn * tx + c * ty)


# ----------------------------------------------------------------------------- crops
def _bin(gx, gy):
    return int((math.atan2(gy, gx) + math.pi) / (2 * math.pi) * ORIENT_BINS) % ORIENT_BINS


def _orient(img, w, h, skip):
    """Each pixel's edge direction (one of ORIENT_BINS; 255 where it has no edge or is left out)."""
    out = bytearray(b"\xff" * (w * h))
    for y in range(1, h - 1):
        for x in range(1, w - 1):
            k = y * w + x
            if skip is not None and skip[k]:
                continue
            gx, gy = img[k + 1] - img[k - 1], img[k + w] - img[k - w]
            if abs(gx) + abs(gy) >= T.GRAD_MIN:
                out[k] = _bin(gx, gy)
    return out


def search_crops(P, oth, w, h, lv, skip, smin=CROP_MIN, smax=1.0):
    """Where the reference picture lies in the other frame shown at each size from smin to smax and inside it
    (to within CROP_INSIDE): each size and place is scored by the share of the reference's edge points (level lv)
    that land on an edge of the same direction (blind to what covers part of either frame). The best
    SEARCH_KEEP, as level-0 states."""
    om = _orient(oth, w, h, skip)
    ok = [frozenset((b + d) % ORIENT_BINS for d in (-1, 0, 1)) for b in range(ORIENT_BINS)]
    if len(P) > SEARCH_POINTS:
        P = [P[int(k * len(P) / SEARCH_POINTS)] for k in range(SEARCH_POINTS)]
    Q0 = [(p[0], p[1], ok[_bin(p[5], p[6])]) for p in P]
    cx0, cy0 = (w - 1) / 2 + 0.5, (h - 1) / 2 + 0.5
    found = []
    s = smin
    while s <= smax * 1.0001:
        Q = [(s * px, s * py, good) for px, py, good in Q0]
        nx = max(0, int((w - s * w) / 2 + CROP_INSIDE * w))
        ny = max(0, int((h - s * h) / 2 + CROP_INSIDE * h))
        for oy in range(-ny, ny + 1):
            ty = cy0 + oy
            for ox in range(-nx, nx + 1):
                tx = cx0 + ox
                hit = 0
                for qx, qy, good in Q:
                    xi, yi = int(qx + tx), int(qy + ty)
                    if 0 <= xi < w and 0 <= yi < h and om[yi * w + xi] in good:
                        hit += 1
                found.append((hit, s, ox, oy))
        s *= CROP_STEP
    found.sort(key=lambda f: -f[0])
    keep = []
    for f in found:
        if all(abs(f[1] - k[1]) > 0.05 or abs(f[2] - k[2]) + abs(f[3] - k[3]) > 2 for k in keep):
            keep.append(f)
        if len(keep) >= SEARCH_KEEP:
            break
    return [(s, 0.0, T.from_level((w - 1) / 2 + ox, lv), T.from_level((h - 1) / 2 + oy, lv)) for _, s, ox, oy in keep]


class Picture:
    """A frame as the picture fitted: its edge points at every level and its spread pixels (with their values at
    the first `soft` levels, in blocks of BLOCKS by BLOCKS_LONG, or of HALVES with `halves`, the grid its fits'
    agreement is taken on), the pixels of `skip` (by level) left out."""

    def __init__(self, imgs, sizes, skip=None, step=EDGE_STEP, spread=SPREAD_STEP, soft=None, halves=False):
        self.imgs, self.sizes = imgs, sizes
        blocks = HALVES if halves else (BLOCKS, BLOCKS_LONG)
        self.anchor = center(sizes[0])
        sk = skip or [None] * len(sizes)
        self.P = [
            edge_points(imgs[lv], sizes[lv][0], sizes[lv][1], lv, self.anchor, max(1, step >> lv), sk[lv])
            for lv in range(len(sizes))
        ]
        n = soft or len(sizes)
        self.PH = spread_points(imgs[:n], sizes[:n], self.anchor, spread, sk[0], blocks)


def best_crop(ref, oth, skips, smin=CROP_MIN, smax=1.0):
    """The best fit of the reference picture as a crop of the other frame: (agreement, blocks, state). The
    search's best places are fitted down to level 1 and ranked on every third spread pixel; the best two are
    fitted to level 0 and measured fully."""
    top = len(ref.sizes) - 1
    w, h = ref.sizes[top]
    W0, H0 = ref.sizes[0]
    sk0 = skips[0] if skips else None
    ranked = []
    for st in search_crops(ref.P[top], oth[top], w, h, top, skips[top] if skips else None, smin, smax):
        if top >= 2:  # fitted on the levels above level 0 (shifted down one, with the state)
            st = _up(pyramid(oth[1:], ref.sizes[1:], ref.P[1:], _down(st), top - 2, skips[1:] if skips else None)[0])
        ranked.append((agreement(oth[0], W0, H0, ref.PH[::3], st, sk0)[0], st))
    ranked.sort(key=lambda x: -x[0])
    best = (0.0, 0, (1.0, 0.0) + ref.anchor)
    for _, st in ranked[:2]:
        st = pyramid(oth, ref.sizes, ref.P, st, 0, skips)[0]
        a, nb = agreement(oth[0], W0, H0, ref.PH, st, sk0)
        if a > best[0]:
            best = (a, nb, st)
    return best


def _down(st):
    """A level-0 state in level 1's coordinates: the levels above level 0 fitted as if level 1 were level 0."""
    return st[0], st[1], T.to_level(st[2], 1), T.to_level(st[3], 1)


def _up(st):
    return st[0], st[1], T.from_level(st[2], 1), T.from_level(st[3], 1)
