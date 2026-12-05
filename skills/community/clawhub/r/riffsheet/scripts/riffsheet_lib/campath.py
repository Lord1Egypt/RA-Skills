"""A shot's path: where each frame shows the shot's first picture (a path state: scale, turn, and where the first
frame's center lies), how the picture moves from one state to another, the path as the frame's own content moves
(channels(): what moves and shakes are measured on, each step at its point: a zoom's own point, where its scale grows
from, or the frame's center), and the picture's evidence along it: which part of the picture's detail holds still,
which moves with the path, which does neither, and where each lies.
"""

import cmath
import math

from .camfit import block_sims, center

CHANNELS = ("x", "y", "z")  # the frame's content across (a share of the width) and down (of the height), its size
POINT_ITERS = 200  # a median of fixed points (median()) is found to a millionth of the frame in at most these rounds
SMOOTH_S = 0.25  # the path is smoothed over this long to find where it turns back and to tell shake from moves
EDGE = 0.5  # a change of the scale's log by z moves the frame's edges by z / 2 of the frame: the size's step is
# weighed against the place's by it where the two are taken together

# the picture's evidence along the path: which part holds still, which moves with the fit, which does neither
CELL_PX = 8  # cells of a frame this many pixels across (at CAM_PX) are compared, small enough that most cells show
# either the background or what moves in front of it, ...
CELL_STEP = 2  # ... on pixels this far apart
CELL_MATCH = 0.9  # a cell is where it was (or where the path moved it) when it matches there this well ...
CELL_BETTER = 0.1  # ... and this much better than at the other place
SEPARATE_PX = 2.0  # a check runs from a frame to the first frame the path moves the frame's corners this many pixels,
# and each cell is told at the first frame the path moves it this far: where it was and where the path moved it are
# then this far apart
CHECK_EVERY_S = 0.25  # checks start at most this often
CELL_WITHIN_S = 3.0  # a cell the path moves less than SEPARATE_PX is told, within this long of its check's start (and
# no sooner than the check's end), at the frame the path moves it farthest: long enough for a still camera's slow
# drift to set it apart (on 21 real clips the shares are those of no limit to within 0.02; at 1 s, still shots lose
# up to 0.07 of their held share)


# ----------------------------------------------------------------------------- path states
def compose(path, row, aspect):
    """The path one step on: path = (S, turn, X, Y) says how large and turned the shot's first picture is shown
    and where its center lies (shares of the frame from the frame's center); `row` maps the frame before's
    points to the frame after's (aspect = width / height, to turn in true proportions)."""
    S, R, X, Y = path
    s, r = row["s"], row["turn"]
    c, sn = s * math.cos(r), s * math.sin(r)
    xp = X * aspect
    return S * s, R + r, (c * xp - sn * Y) / aspect + row["dx"], sn * xp + c * Y + row["dy"]


def relative(p, q, aspect):
    """The path state q as seen from the path state p: how the picture at p's frame is shown at q's (scale, turn,
    and where its center goes, shares of the frame)."""
    S0, R0, X0, Y0 = p
    S1, R1, X1, Y1 = q
    s, r = S1 / S0, R1 - R0
    c, sn = s * math.cos(r), s * math.sin(r)
    x0 = X0 * aspect
    return s, r, (X1 * aspect - (c * x0 - sn * Y0)) / aspect, Y1 - (sn * x0 + c * Y0)


def _reach(p, aspect):
    """How far (in frame heights) a path state moves the frame's corners at most."""
    S, R, X, Y = p
    c, sn = S * math.cos(R), S * math.sin(R)
    return max(
        math.hypot(c * u - sn * v + X * aspect - u, sn * u + c * v + Y - v)
        for u in (-aspect / 2, aspect / 2)
        for v in (-0.5, 0.5)
    )


def placed(p, x, y, aspect):
    """Where the path state p shows the point x, y of the shot's first picture (shares of the frame)."""
    S, R, X, Y = p
    c, sn = S * math.cos(R), S * math.sin(R)
    u, v = (x - 0.5) * aspect, y - 0.5
    return 0.5 + (c * u - sn * v + X * aspect) / aspect, 0.5 + sn * u + c * v + Y


def steps(path, aspect):
    """Each step of the path as the frame sees it: (a, t), complex numbers in units of the frame's height from its
    center (x times the aspect, y down), the frame before's point z shown at a z + t in the frame after: a the scale
    turned by the turn, t where the content at the center goes."""
    out = []
    for p, q in zip(path, path[1:]):
        s, r, dx, dy = relative(p, q, aspect)
        out.append((cmath.rect(s, r), complex(dx * aspect, dy)))
    return out


def median(st):
    """Where most of a zoom's steps hold the content still: the median, in the plane, of the steps' own fixed points
    (where each step's scale and turn leave the content still, -t / (a - 1); Weiszfeld's iteration), each weighed by
    how much the step changes the scale (|ln |a||): a step that only turns weighs nothing (a fit's turn is often not
    on the frames), while a turn about the zoom's own point keeps it. It holds against up to half of the weight, so it
    finds the steps a pan goes on in; one step's own point is as uncertain as the fit over a few thousandths of scale,
    so the point is then taken over stretches (still()). None when no step changes the scale. In units of the frame's
    height from its center, as steps() gives them."""
    f = [(-t / (a - 1), abs(math.log(abs(a)))) for a, t in st if abs(a) != 1]
    W = sum(w for _, w in f)
    if W <= 0:
        return None
    c = sum(p * w for p, w in f) / W
    for _ in range(POINT_ITERS):
        num = den = 0.0
        for p, w in f:
            e = max(abs(p - c), 1e-9)
            num += w * p / e
            den += w / e
        c, before = num / den, c
        if abs(c - before) < 1e-6:
            break
    return c


def still(st, ms, least, axis=None, c=0j):
    """Where the content holds still over the stretches of consecutive steps `ms` (path indices into st), each taken end
    to end (the content at a point that holds over every step holds over the stretch, whose fixed point is as certain as
    its whole change of scale): their fixed points averaged, each weighed by its change of the scale's log squared.
    Along one `axis` ("x" across, "y" down), the other coordinate kept at c's: where the content holds still along that
    axis (a pan along the other axis moves a stretch's fixed point along that one alone, the turn aside). A stretch
    counts where it holds `least` steps or more (a shorter one is not told from its shake) and its change of scale
    moves the content more than its turn (else its fixed point is where it turns about). None when none counts."""
    num, den, A, T, n0 = 0j, 0.0, 1, 0, 0
    for n, m in enumerate(ms):
        A, T = st[m][0] * A, st[m][0] * T + st[m][1]
        if n + 1 == len(ms) or ms[n + 1] != m + 1:  # the stretch ends
            w, a = math.log(abs(A)) ** 2, A - 1
            if n + 1 - n0 >= least and w > cmath.phase(A) ** 2:  # the content at p moves a p + T over it
                if axis == "x":  # the real part of a p + T is 0, p's y kept at c's
                    p = complex((a.imag * c.imag - T.real) / a.real, c.imag)
                elif axis == "y":  # the imaginary part is 0, p's x kept at c's
                    p = complex(c.real, -(a.imag * c.real + T.imag) / a.real)
                else:  # a p + T is 0
                    p = -T / a
                num, den = num + w * p, den + w
            A, T, n0 = 1, 0, n + 1
    return num / den if den > 0 else None


def moved(st, i, j, c):
    """Where the content at the point c (steps()' units) in frame i sits in frame j, from c (st: steps())."""
    A, T = 1, 0
    for a, t in st[i:j]:
        A, T = a * A, a * T + t
    return (A - 1) * c + T


def channels(path, aspect, at=None):
    """The path as the frame's own content moves, the channels moves, shake and cadence are measured on: across and
    down, each step's motion of the content at its point (`at`, by step, in steps()' units: a zoom's own point within
    it, else the frame's center), added up, as shares of the frame's width and height (a zoom or a turn about that
    point moves nothing there, however far the shot zoomed or turned before; the path state's own place is where the
    shot's first frame's center went, which a later zoom or turn swings like a lever once it lies far from the
    center); the size, the scale's log. {x, y, z}, a value per path index."""
    x, y = [0.0], [0.0]
    for k, (a, t) in enumerate(steps(path, aspect)):
        d = (a - 1) * at[k] + t if at else t
        x.append(x[-1] + d.real / aspect)
        y.append(y[-1] + d.imag)
    return {"x": x, "y": y, "z": [math.log(p[0]) for p in path]}


def runs_of(known, which=bool):
    """The stretches of steps `which` accepts: (r0, r1), path indices, steps r0 .. r1-1."""
    out, s = [], None
    for m in range(len(known) + 1):
        if m < len(known) and which(known[m]):
            s = m if s is None else s
        elif s is not None:
            out.append((s, m))
            s = None
    return out


# ----------------------------------------------------------------------------- the picture's evidence
def cell_points(img, w, h, anchor):
    """The frame's pixels CELL_STEP apart, each with its cell (CELL_PX across), in the form block_sims takes."""
    return [
        (x - anchor[0], y - anchor[1], (y // CELL_PX) * w + x // CELL_PX, float(img[y * w + x]))
        for y in range(CELL_STEP // 2, h - 1, CELL_STEP)
        for x in range(CELL_STEP // 2, w - 1, CELL_STEP)
    ]


_TOUCHED = {}  # a mask's level-0 bytes -> the cells it touches


def _touched(m, w):
    """The cells (cell_points' numbering) a mask ([level 0, level 1] or None) touches."""
    if m is None:
        return set()
    if m[0] not in _TOUCHED:
        _TOUCHED[m[0]] = {(k // w // CELL_PX) * w + (k % w) // CELL_PX for k, v in enumerate(m[0]) if v}
    return _TOUCHED[m[0]]


def picture_checks(F, a, path, known, aspect, dt, mask=None):
    """The picture checked along the path, in each stretch of measured steps (never across one the path holds still
    over): a check starts at frame k and runs to the first frame j at which the path moves the frame's corners
    SEPARATE_PX pixels from where it put them at k, the next check starting at j or CHECK_EVERY_S after k, whichever
    is later. Each cell of frame k (cell_points) with detail and no part left out is compared, at the first frame
    the path has moved that cell itself SEPARATE_PX (a cell near the point the path turns or grows about moves less
    than the corners), or else at the frame the path moves it farthest up to CELL_WITHIN_S after k (and at least to
    j), with that frame where it was (here) and where the path moved it (there): it holds still when it matches as well
    as CELL_MATCH here and CELL_BETTER better than there, moves with the fit the other way round, and does neither when
    it matches as well as CELL_MATCH in neither place. Returns (k, j, cells with detail, held, with the fit, neither)
    per check, path indices and sets of cells."""
    W0, H0 = F.msizes[0]
    anchor = center(F.msizes[0])
    rest = (1.0, 0.0) + anchor
    every = max(1, int(round(CHECK_EVERY_S / dt)))
    within = int(round(CELL_WITHIN_S / dt))
    half = CELL_PX / 2 - 0.5

    def apart(k, m):  # the path moves the frame's corners SEPARATE_PX pixels from frame k to frame m
        return _reach(relative(path[k], path[m], aspect), aspect) * H0 >= SEPARATE_PX

    out = []
    for r0, r1 in runs_of(known):
        k = r0
        while k < r1:
            j = next((m for m in range(k + 1, r1 + 1) if apart(k, m)), None)
            if j is None:
                break
            img_k = F.motion[0][a + k]
            P = cell_points(img_k, W0, H0, anchor)
            cells = set(block_sims(img_k, W0, H0, P, rest)) - _touched(mask and mask(a + k), W0)
            # each cell's middle, from the anchor; then the first frame the path moves it SEPARATE_PX, or the frame
            # it moves it farthest within CELL_WITHIN_S
            mid = {c: ((c % W0) * CELL_PX + half - anchor[0], (c // W0) * CELL_PX + half - anchor[1]) for c in cells}
            far = {c: (0.0, j) for c in cells}
            at = {}
            for m in range(k + 1, min(r1, max(j, k + within)) + 1):
                if not far:
                    break
                s, r, x, y = relative(path[k], path[m], aspect)
                c, sn = s * math.cos(r), s * math.sin(r)
                tx, ty = x * W0, y * H0
                for q in list(far):
                    d = math.hypot((c - 1) * mid[q][0] - sn * mid[q][1] + tx, sn * mid[q][0] + (c - 1) * mid[q][1] + ty)
                    if d >= SEPARATE_PX:
                        at.setdefault(m, set()).add(q)
                        del far[q]
                    elif d > far[q][0]:
                        far[q] = (d, m)
            for q, (_, m) in far.items():
                at.setdefault(m, set()).add(q)
            held, moved, neither = set(), set(), set()
            for m, group in at.items():
                mm = mask and mask(a + m)
                group -= _touched(mm, W0)
                if not group:
                    continue
                Pm = [p for p in P if p[2] in group]
                img_m = F.motion[0][a + m]
                s, r, x, y = relative(path[k], path[m], aspect)
                here = block_sims(img_m, W0, H0, Pm, rest)
                there = block_sims(img_m, W0, H0, Pm, (s, r, anchor[0] + x * W0, anchor[1] + y * H0), mm and mm[0])
                for q in group:
                    h_, t_ = here.get(q, -1.0), there.get(q, -1.0)
                    if h_ >= CELL_MATCH and h_ >= t_ + CELL_BETTER:
                        held.add(q)
                    elif t_ >= CELL_MATCH and t_ >= h_ + CELL_BETTER:
                        moved.add(q)
                    elif h_ < CELL_MATCH and t_ < CELL_MATCH:
                        neither.add(q)
            if cells:
                out.append((k, j, cells, held, moved, neither))
            k = max(j, k + every)
    return out


NO_CHECK = f"no check: the path moves the frame's corners less than {SEPARATE_PX:g} pixels"
SHARES = (("held", 3), ("with", 4), ("neither", 5))  # the picture's shares, and where picture_checks holds each


def _groups(cells, w, h):
    """The 4-connected groups of cells (cell_points' numbering): how many, and the largest one's box (shares of
    the frame)."""
    left = {(c % w, c // w) for c in cells}  # (column in pixels / CELL_PX, row)
    groups = []
    while left:
        stack = [left.pop()]
        g = []
        while stack:
            x, y = stack.pop()
            g.append((x, y))
            for q in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                if q in left:
                    left.remove(q)
                    stack.append(q)
        groups.append(g)
    if not groups:
        return 0, None
    g = max(groups, key=lambda g: (len(g), -min(g)[1], -min(g)[0]))
    xs, ys = [x for x, _ in g], [y for _, y in g]
    box = (
        min(xs) * CELL_PX / w,
        min(ys) * CELL_PX / h,
        min(w, (max(xs) + 1) * CELL_PX) / w,
        min(h, (max(ys) + 1) * CELL_PX) / h,
    )
    return len(groups), [round(v, 2) for v in box]


def picture(checks, m0, m1, w, h):
    """The picture's shares over the stretch of path indices m0 .. m1: the means over the checks inside it (the
    checks it overlaps when none lies inside), of the cells that hold still, move with the fit and do neither, as
    shares of the cells with detail; and where each lies: the cells in that share in at least half of the checks
    where they had detail, as the box of their largest 4-connected group, and how many groups they make. None when
    no check lies there."""
    inside = [c for c in checks if m0 <= c[0] and c[1] <= m1] or [c for c in checks if c[0] < m1 and c[1] > m0]
    if not inside:
        return None
    out = {"checks": len(inside)}
    for name, at in SHARES:
        out[name] = round(sum(len(c[at]) / len(c[2]) for c in inside) / len(inside), 2)
    out["box"], out["groups"] = {}, {}
    seen = {}
    for c in inside:
        for x in c[2]:
            seen[x] = seen.get(x, 0) + 1
    for name, at in SHARES:
        hits = {}
        for c in inside:
            for x in c[at]:
                hits[x] = hits.get(x, 0) + 1
        out["groups"][name], out["box"][name] = _groups({x for x, n in hits.items() if 2 * n >= seen[x]}, w, h)
    return out


def picture_words(pic):
    """The picture's shares, each with the box of its largest part."""
    box = {n: " (" + ",".join(f"{v:.2f}" for v in b) + ")" if b else "" for n, b in pic["box"].items()}
    return ", ".join(
        f"{label} {pic[n]:.2f}{box[n]}"
        for label, n in (("held", "held"), ("with the fit", "with"), ("neither", "neither"))
    )
