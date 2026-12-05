"""`element`: drawn elements and panes, measured box and on/off times."""

import os
import shutil
import statistics

from .constants import EXACT_T, STILL_LOCKED, STILL_MOVING
from .layers import state_samples
from .media import EXACT, _bbox, _grow, _open, decode_gray_all, decode_rgb, run
from .picture import FLASHES, components
from .scandir import claim_name, load_dir, nearest_frame, parse_box, record_followup, scratch_dir
from .util import _box_px, _overlap, _pc, above, at_most, even, write_json

# ----------------------------------------------------------------------------- drawn elements and panes
EL_W = 360  # analysis width for timing an element (the search area, not the frame)
EL_TOL = 10  # an element pixel "still shows it" when its gray level is within this of the reference
EL_EXACT = 12  # on native pixels a drawn element holds to within this (a still person does not)
EL_NATIVE_MAX = 1280  # box refinement decodes the search area at native pixels up to this width


EL_FAR = 4 * EL_TOL  # a pixel this far from its held value shows something else: the element is not there
EL_MIN_PX = 20  # fewer pixels than this holding together is no element (specks of the picture)
EL_INSIDE_MIN = 0.05  # the pixels that come and go together must cover this share of the rough box
EL_FADE_S = 0.67  # an element that fades, slides or wipes in (out) is far from where it was within this long
EL_TRACE = 0.02  # a frame still shows the element while it keeps this share of its contrast over the picture
# without it: about 2% of its opacity, the least of a mark a viewer sees
EL_FADE_MAX_S = 2.0  # a fade, slide or wipe is followed for at most this long before it settles (after it leaves)
EL_STILL_S = 0.1  # the picture without it: the region holds for this long ...
EL_STILL_STEP = 2.0  # ... changing by at most this many gray levels on average (compression noise)
EL_FADE_NEAR = 0.8  # where the picture behind moves: a frame still shows the element while it lies under this share of
# the typical distance between the picture and the element (most of it left)
EL_SUPPORT = 0.08  # an edge row (column) of the box holds at least this share of the widest row (column)
EL_BOX_INSIDE = 0.7  # what was measured must lie this much inside the box pointed at, else it is another layer
EL_FULL_FRAME = 0.6  # what came and went with it covering this share of the frame is a full-frame card
EL_FILLS_MIN = 0.05  # a box pointed at holds its element with a margin: what fills less of it is not the element
EL_NEW_LOCKED = 0.05  # in a locked shot, `scan` offers an element only when at most this share of it was seen elsewhere
EL_EDGE_TRIES = 4  # the frames where most pixels stop (start) holding, tried as the element's edges in time
EL_EDGE_SHARE = 0.1  # ... each one where its group comes (goes): at least this share of the most that come (go) on any
# frame of its three-frame window. Fewer is the codec settling around an element a frame or two after it came (a block
# drawn on one frame over a moving picture: 4507 of its pixels on that frame, 12 and 42 on the next two), while the
# slices of a wipe come alike (626, 778 and 864 px on its last three frames)


class _Found:
    """Where one run of measure_element found the element: in time (the frames it settles on and starts
    leaving), and in the search area (its mask and box in analysis pixels)."""


def _search_area(rough, grow):
    """The rough box widened by `grow` times its size each side (and 2% of the frame), as fractions."""
    bw, bh = rough[2] - rough[0], rough[3] - rough[1]
    return (
        max(0.0, rough[0] - grow * bw - 0.02),
        max(0.0, rough[1] - grow * bh - 0.02),
        min(1.0, rough[2] + grow * bw + 0.02),
        min(1.0, rough[3] + grow * bh + 0.02),
    )


def _still_masks(D, n):
    """Per frame: pixels that still show the reference (every color plane within EL_TOL of it; gray
    alone would join a red mark to the dark red cloth behind it), and pixels far from it (the element
    is not there at all)."""
    tab = at_most(EL_TOL)
    tabj = above(EL_FAR)
    Mk, Jf = [], []
    for b in D:
        t3 = b.translate(tab)
        Mk.append(
            int.from_bytes(t3[:n], "big") & int.from_bytes(t3[n : 2 * n], "big") & int.from_bytes(t3[2 * n :], "big")
        )
        j3 = b.translate(tabj)
        Jf.append(
            int.from_bytes(j3[:n], "big") | int.from_bytes(j3[n : 2 * n], "big") | int.from_bytes(j3[2 * n :], "big")
        )
    return Mk, Jf


def _rough_inside(rough, area_px, ow, oh, W, H):
    """The rough box inside the search area, as one byte (0/1) per analysis pixel."""
    cx, cy, cw, ch = area_px
    inb = bytearray(ow * oh)
    for y in range(oh):
        fy = (cy + (y + 0.5) * ch / oh) / H
        if rough[1] <= fy <= rough[3]:
            for x in range(ow):
                fx = (cx + (x + 0.5) * cw / ow) / W
                if rough[0] <= fx <= rough[2]:
                    inb[y * ow + x] = 1
    return inb


def _hold_ends(Mk, r, N, ONE):
    """Follow every pixel forward and back from the reference frame r while it holds: dead[f] = pixels
    that stop holding at frame f (dead[N]: hold to the end); born[f] = pixels that hold from frame f."""
    alive, dead = ONE, {}
    for i in range(r + 1, N):
        nxt = alive & Mk[i]
        if nxt != alive:
            dead[i] = alive & ~nxt
        alive = nxt
    dead[N] = alive
    alive, born = ONE, {}
    for i in range(r - 1, -1, -1):
        nxt = alive & Mk[i]
        if nxt != alive:
            born[i + 1] = alive & ~nxt
        alive = nxt
    born[0] = alive
    return dead, born


def _find_once(video, W, H, N, r, rough, grow, tmp, cuts=(), fps=30.0):
    """One search over the area `grow` makes: returns (why, None) when the evidence does not
    settle where the element is, else (None, found)."""
    f = _Found()
    f.area = _search_area(rough, grow)
    cx, cy, cw, ch = f.px = _box_px(list(f.area), W, H)
    ow = f.ow = even(min(EL_W, cw))
    oh = f.oh = max(8, round(ow * ch / cw / 2) * 2)
    n = ow * oh
    D = decode_gray_all(video, (cx, cy, cw, ch), ow, oh, tmp, ref_frame=r)
    if not D or len(D) != N:
        return "decode failed", None
    Mk, Jf = _still_masks(D, n)
    f.Mk = Mk
    ONE = int.from_bytes(b"\x01" * n, "big")
    inb = _rough_inside(rough, f.px, ow, oh, W, H)
    INB = int.from_bytes(bytes(inb), "big")
    dead, born = _hold_ends(Mk, r, N, ONE)

    # the element's edges in time: the frames (+ the next two) where pixels inside the rough box stop
    # holding; pixels that stop within two frames of the reference are the picture moving
    nxt_cut = min([c for c in cuts if c > r] + [N])
    prv_cut = max([c for c in cuts if c <= r] + [0])
    fade_n = max(3, round(EL_FADE_S * fps))

    def gone_by(table, fr, fwd):
        # a drawn element leaves (arrives) on one frame, jumping between its color and the picture's, or
        # fades or wipes over a few frames: count the pixels that stop (start) holding at this frame and lie
        # far from their held color by the end of such a fade (never across a cut). A still part of the
        # picture comes to rest, and starts moving, pixel by pixel over several frames and in small steps
        if fr >= N:
            return table[fr]
        far = 0
        if fwd:
            for k in range(fr, min(fr + fade_n, nxt_cut if fr < nxt_cut else N)):
                far |= Jf[k]
        else:
            for k in range(max(prv_cut if fr > prv_cut else 0, fr - fade_n), fr):
                far |= Jf[k]
            if fr == 0:
                far = -1
        return table[fr] & far

    def edges(table, lo, hi, fwd):
        out = []
        for fr in sorted(table):
            if lo <= fr <= hi:
                out.append((_pc(gone_by(table, fr, fwd) & INB), fr))
        return [fr for c, fr in sorted(out, reverse=True)[:EL_EDGE_TRIES] if c > 0]

    ends = edges(dead, r + 3, N, True)
    if not ends:
        return "nothing holds past the reference frame", None
    # several candidate pairs of edges: the element pointed at is the group that comes and goes together and
    # lies inside the box pointed at; a larger layer it sits on (a screenshot, a card) comes and goes at
    # other frames and reaches beyond the box
    best = None
    for b0 in ends:
        EB = 0
        for k in range(3):
            EB |= gone_by(dead, b0 + k, True) if b0 + k in dead else 0
        starts = []
        for fr in sorted(born):
            if fr > r - 2:
                continue
            c = _pc(gone_by(born, fr, False) & EB & INB)
            if c:
                starts.append((c, fr))
        for _, a0 in sorted(starts, reverse=True)[:EL_EDGE_TRIES]:
            BA = 0
            for k in range(3):
                BA |= gone_by(born, a0 - k, False) if a0 - k in born else 0
            E_ = EB & BA
            inside = _pc(E_ & INB)
            if _pc(E_) < EL_MIN_PX or inside < EL_INSIDE_MIN * _pc(INB):
                continue
            # a window is tried only at a frame where its group comes (goes): one whose own frame holds only the
            # codec settling a frame or two after the element came holds the element's frame inside it, and its
            # larger group would put the element in place on that later frame
            came = [_pc(gone_by(born, a0 - k, False) & E_ & INB) if a0 - k in born else 0 for k in range(3)]
            went = [_pc(gone_by(dead, b0 + k, True) & E_ & INB) if b0 + k in dead else 0 for k in range(3)]
            if came[0] < EL_EDGE_SHARE * max(came) or went[0] < EL_EDGE_SHARE * max(went):
                continue
            score = (inside / _pc(E_) >= EL_BOX_INSIDE, inside)
            if best is None or score > best[0]:
                best = (score, a0, b0, E_)
    if best is None:
        a_ = None
        return (
            "no group of pixels inside the box appears and disappears together",
            None,
        )
    _, a_, b0, E = best
    b_ = (b0, None)
    eb = E.to_bytes(n, "big")
    # the element is the connected group with most pixels inside the rough box (specks of the
    # picture that happened to hold over the same frames lie apart from it)
    comps = components(list(eb), ow, oh)
    # a drawn element appears on one frame (or fades in together); a still part of the picture
    # comes to rest pixel by pixel: prefer the group whose pixels began holding on the same frame
    b1 = born.get(a_, 0).to_bytes(n, "big")
    d1 = dead.get(b_[0], 0).to_bytes(n, "big")

    def score(c):
        sync = sum(1 for q in c if b1[q] or d1[q]) / len(c)
        return sum(inb[q] for q in c) * sync * sync

    group = max(comps, key=score) if comps else []
    keep = bytearray(n)
    for q in group:
        keep[q] = 1
    if len(group) < EL_MIN_PX:
        return "the pixels that hold together are scattered", None
    # an element that wipes in arrives a slice at a time: the pixels that leave with it and began holding on
    # the frames just before, touching it, are the slices before; the element is all of them, and it is first
    # there where its first slice is. A slice is EL_MIN_PX or more pixels that began holding on one frame: fewer
    # are specks of the picture that happened to hold until it left (one pixel of the cells beside the main
    # clip's red block, held from 3 frames before the block came, put its start there)
    f.first = a_
    reach = 0
    for fr in range(max(prv_cut, a_ - fade_n), a_ - 2):
        reach |= gone_by(born, fr, False) if fr in born else 0
    grown = int.from_bytes(bytes(keep), "big") | (reach & EB & INB)
    if grown != int.from_bytes(bytes(keep), "big"):
        comps2 = components(list(grown.to_bytes(n, "big")), ow, oh)
        g2 = max(comps2, key=lambda c: sum(keep[q] for q in c))
        added = set(g2) - set(group)
        alive = {fr: born[fr].to_bytes(n, "big") for fr in born if max(prv_cut, a_ - fade_n) <= fr < a_ - 2}
        slices = {fr: [q for q in added if bb[q]] for fr, bb in alive.items()}
        slices = {fr: qs for fr, qs in slices.items() if len(qs) >= EL_MIN_PX}
        for qs in slices.values():
            for q in qs:
                keep[q] = 1
        if slices:
            f.first = min(slices)
    f.eb = bytes(keep)
    f.E = int.from_bytes(f.eb, "big")
    f.ne = _pc(f.E)
    f.bb = _bbox(f.eb, ow, oh, min_px=1)
    if not f.bb:
        return "the pixels that hold together are scattered", None
    f.a_, f.b_ = a_, b_[0]
    return None, f


def _touches(f):
    """Does the element reach a side of the search area that could still grow?"""
    bb, (sx0, sy0, sx1, sy1) = f.bb, f.area
    return (
        (bb[0] == 0 and sx0 > 0)
        or (bb[1] == 0 and sy0 > 0)
        or (bb[2] == f.ow and sx1 < 1)
        or (bb[3] == f.oh and sy1 < 1)
    )


def _visible_edges(video, f, W, H, N, cuts, tmp, fps):
    """The element holds from frame a_ (in place) until frame b_. A fade, slide or wipe shows as frames before a_
    (after b_) that hold part of it: each such frame's colors lie part of the way from the picture without it to
    the element. The share of the way (its opacity) is measured against the picture without it, which is where
    the region holds again, before the element came and after it left: each frame's colors projected on the step
    from that picture to the element, over the pixels where that step is large. The first frame showing it is
    the first of the frames before a_ that each keep at least EL_TRACE of it; the first frame not showing it is
    the first after b_ that keeps less. Where the region never holds within EL_FADE_MAX_S (a moving picture
    behind it), the picture without it is not measured: the edge is the first frame nearer the picture than
    the element, and it is reported as such. Returns (first frame showing it, first frame not showing it,
    {side: why} for an edge measured only to the nearer side)."""
    a_, b_ = f.a_, f.b_
    cx, cy, cw, ch = f.px
    eb_ = _bbox(f.eb, f.ow, f.oh, min_px=1)
    first = getattr(f, "first", a_)
    ex = (cx + eb_[0] * cw / f.ow, cy + eb_[1] * ch / f.oh, cx + eb_[2] * cw / f.ow, cy + eb_[3] * ch / f.oh)
    a0, b0, rough = a_, b_, {}
    ew = max(2, even(min(120, int(ex[2] - ex[0]))))
    eh_ = max(2, round(ew * (ex[3] - ex[1]) / max(1, ex[2] - ex[0]) / 2) * 2)
    epx = _box_px([ex[0] / W, ex[1] / H, ex[2] / W, ex[3] / H], W, H)
    cset = set(cuts)
    prev_cut = max([c for c in cuts if c <= a_] or [0])
    next_cut = min([c for c in cuts if c >= b_] or [N])
    span = max(3, round(EL_FADE_MAX_S * fps))
    still_run = max(2, round(EL_STILL_S * fps))
    # a cut is a hard edge: an element that starts (ends) on a cut is not faded across it
    before = [] if a_ in cset else list(range(max(prev_cut, a_ - span), a_))
    after = [] if b_ >= N or b_ in cset else list(range(b_, min(next_cut, b_ + span + 1)))
    R_ = decode_rgb(video, sorted(set(before + [a_] + ([b_ - 1] if after else []) + after)), epx, ew, eh_, tmp)
    if not R_:
        return a0, b0, rough

    def mean_step(p, q):
        # mean over the pixels of the largest step of the three color planes (a red mark on white differs in
        # green and blue only)
        A_, B_ = R_[p], R_[q]
        return sum(
            max(abs(A_[k] - B_[k]), abs(A_[k + 1] - B_[k + 1]), abs(A_[k + 2] - B_[k + 2]))
            for k in range(0, len(A_), 3)
        ) / (len(A_) / 3)

    def without(frames):
        # the picture without the element: the first frame, going away from it, from which the region holds for
        # EL_STILL_S (still_run frames) to within compression noise
        for i, fr in enumerate(frames):
            run_ = frames[i : i + still_run + 1]
            if len(run_) == still_run + 1 and mean_step(run_[0], run_[-1]) <= EL_STILL_STEP:
                return fr
        return None

    def opacity(fr, E, P):
        A_, e, p = R_[fr], R_[E], R_[P]
        num = den = 0
        for k in range(0, len(e), 3):
            d = (e[k] - p[k], e[k + 1] - p[k + 1], e[k + 2] - p[k + 2])
            if max(abs(v) for v in d) < EL_FAR:
                continue
            num += sum((A_[k + c] - p[k + c]) * d[c] for c in range(3))
            den += sum(v * v for v in d)
        return num / den if den else None

    def nearer_edge(frames, ref):
        # a moving picture behind: the typical distance of the frames well away (5 or more) from the element is
        # the picture's; a frame within EL_FADE_NEAR of that distance from the element still shows it
        dv = {fr: mean_step(fr, ref) for fr in frames}
        base = statistics.median([dv[fr] for fr in frames[5:]] or list(dv.values()))
        if base <= 2 * EL_TOL:
            return None
        k = 0
        while k < len(frames) and dv[frames[k]] <= EL_FADE_NEAR * base:
            k += 1
        return k

    if before:
        back = before[::-1]
        # where a cut lies a frame or two before the element settles, the frame at the cut is the picture without it
        P = without(back) if len(back) > still_run else back[-1] if back[-1] == prev_cut else None
        if P is not None and opacity(a_, a_, P) is not None:
            fr = a_
            while fr - 1 > P and (opacity(fr - 1, a_, P) or 0) >= EL_TRACE:
                fr -= 1
            a0 = fr
        elif len(back) >= 3:
            k = nearer_edge(back, a_)
            if k is not None:
                a0, rough["on"] = a_ - k, "the picture behind moves before it comes"
    a0 = min(a0, first)
    if len(after) >= 3:
        P = without(after)
        if P is not None and opacity(b_ - 1, b_ - 1, P) is not None:
            fr = b_
            while fr < P and (opacity(fr, b_ - 1, P) or 0) >= EL_TRACE:
                fr += 1
            b0 = fr
        else:
            k = nearer_edge(after, b_ - 1)
            if k is not None:
                b0, rough["off"] = min(b_ + k, next_cut), "the picture behind moves after it leaves"
    return a0, b0, rough


def _native_mask(F, life, pre, post, sw, sh):
    """Pixels that hold through the element's life and differ from the frame before it appeared and
    the frame after it left."""
    m = bytearray(sw * sh)
    L0 = F[life[0]]
    for k in range(sw * sh):
        g = [sum(F[i][3 * k : 3 * k + 3]) / 3 for i in life]
        if max(g) - min(g) > EL_EXACT:
            continue
        v = g[0]
        if (
            pre is not None
            and abs(sum(F[pre][3 * k : 3 * k + 3]) / 3 - v) <= 2 * EL_TOL
            and max(abs(F[pre][3 * k + c] - L0[3 * k + c]) for c in range(3)) <= 2 * EL_TOL
        ):
            continue
        if post is not None and max(abs(F[post][3 * k + c] - F[life[-1]][3 * k + c]) for c in range(3)) <= 2 * EL_TOL:
            continue
        m[k] = 1
    return m


def _refine_box(video, W, H, coarse, f, life, pre, post, tmp):
    """The element's box on native pixels: what holds through its life, changed from before it appeared
    and after it left. The measurement at the analysis size can miss parts of the element: refine over the coarse box
    widened by half its size each side (more on a side the element reaches), keeping the part connected
    to the coarse core. Returns (box, measured fields) or (None, {})."""
    cw, ch = f.px[2], f.px[3]
    gw, gh = (coarse[2] - coarse[0]) * W, (coarse[3] - coarse[1]) * H
    pads = [max(4 * cw / f.ow, 0.5 * gw), max(4 * ch / f.oh, 0.5 * gh)] * 2  # left, top, right, bottom
    box, fields = None, {}
    for _ in range(4):
        rx0, ry0 = max(0, int(coarse[0] * W - pads[0])), max(0, int(coarse[1] * H - pads[1]))
        rx1, ry1 = min(W, int(coarse[2] * W + pads[2]) + 1), min(H, int(coarse[3] * H + pads[3]) + 1)
        nx, ny, nw, nh = _box_px([rx0 / W, ry0 / H, rx1 / W, ry1 / H], W, H)
        sw = even(min(nw, EL_NATIVE_MAX))
        sh = max(2, round(sw * nh / nw / 2) * 2)
        F = decode_rgb(video, life + [x for x in (pre, post) if x is not None], (nx, ny, nw, nh), sw, sh, tmp)
        if not F:
            break
        # an opening (erode, then grow back) cuts thin threads of the picture that happened to hold and
        # touch the element; parts of the element a pixel or two apart (thin strokes the opening broke)
        # are joined by taking connectivity on the mask grown by two pixels, the box on the mask itself
        m = _open(_native_mask(F, life, pre, post, sw, sh), sw, sh)
        comps = components(list(_grow(_grow(m, sw, sh), sw, sh)), sw, sh)
        core = (
            int((coarse[0] * W - nx) * sw / nw),
            int((coarse[1] * H - ny) * sh / nh),
            int((coarse[2] * W - nx) * sw / nw) + 1,
            int((coarse[3] * H - ny) * sh / nh) + 1,
        )
        if not comps:
            break

        def in_core(c, m=m, sw=sw, core=core):
            return sum(1 for q in c if m[q] and core[0] <= q % sw < core[2] and core[1] <= q // sw < core[3])

        best = [q for q in max(comps, key=in_core) if m[q]]
        if len(best) < EL_MIN_PX:
            break
        # edges where the element has real support: rows and columns holding at least 8% of its widest
        # row (column), so a speck the growth joined on does not stretch the box
        rc, cc = {}, {}
        for q in best:
            rc[q // sw] = rc.get(q // sw, 0) + 1
            cc[q % sw] = cc.get(q % sw, 0) + 1
        ys = [y for y, v in rc.items() if v >= max(2, EL_SUPPORT * max(rc.values()))]
        xs = [x for x, v in cc.items() if v >= max(2, EL_SUPPORT * max(cc.values()))]
        box = [
            (nx + min(xs) * nw / sw) / W,
            (ny + min(ys) * nh / sh) / H,
            (nx + (max(xs) + 1) * nw / sw) / W,
            (ny + (max(ys) + 1) * nh / sh) / H,
        ]
        fields = {
            "box_px": [round(box[0] * W, 1), round(box[1] * H, 1), round(box[2] * W, 1), round(box[3] * H, 1)],
            "precision_px": round(max(nw / sw, 1.0), 1),
            "fill": round(len(best) / max(1, (max(xs) - min(xs) + 1) * (max(ys) - min(ys) + 1)), 2),
        }
        # it reaches the edge of the window on a side that can still grow: widen that side, again
        reach = [
            min(xs) <= 1 and rx0 > 0,
            min(ys) <= 1 and ry0 > 0,
            max(xs) >= sw - 2 and rx1 < W,
            max(ys) >= sh - 2 and ry1 < H,
        ]
        if not any(reach):
            break
        pads = [p_ + (gw if k % 2 == 0 else gh) if reach[k] else p_ for k, p_ in enumerate(pads)]
    return box, fields


def measure_element(video, info, pts, rough, t, tmp, cuts=()):
    """Measure a drawn element (card, icon, logo, end card, fixed text) the agent pointed at with a
    rough box and a moment. An element is drawn over the picture: its pixels hold their value through
    its life, while the picture around or behind it moves or cuts, and they all start and stop holding
    on the same frames. So: take the frame at t as reference; follow every pixel forward and back while
    it keeps that value; the frames on which most pixels inside the rough box stop holding are the
    element's edges in time, and the pixels that stop on both those frames are the element. Its box is
    then refined on native pixels: what holds through its life and differs from the frame before it
    appeared and the frame after it left. Returns a dict; values that the evidence does not settle are
    left out with the reason."""
    W, H, N = info["width"], info["height"], len(pts)
    fps = (N - 1) / max(1e-9, pts[-1] - pts[0]) if N > 1 else 30.0
    r = nearest_frame(pts, t)
    bw, bh = rough[2] - rough[0], rough[3] - rough[1]
    grow = 0.5
    out = {"rough_box": rough, "at": round(pts[r], 3)}
    for attempt in range(4):
        why, f = _find_once(video, W, H, N, r, rough, grow, tmp, cuts, fps)
        if why:
            out["why"] = why
            return out
        if _touches(f) and attempt < 3:
            grow = grow * 2 + 0.5
            continue
        break
    a_, b_ = f.a_, f.b_
    a0, b0, rough_edge = _visible_edges(video, f, W, H, N, cuts, tmp, fps)
    # a drawn element shows something new; a still part of the picture uncovered by something moving
    # away showed the same pixels before (or again after)
    again = [fr for fr in range(N) if fr < a0 - 2 or fr > b0 + 2]
    out["seen_elsewhere"] = round(max([_pc(f.Mk[fr] & f.E) / f.ne for fr in again] or [0.0]), 2)
    out.update(
        {
            "on": round(pts[a0], 3),
            "settled": round(pts[a_], 3),
            "off": round(pts[b0], 3) if b0 < N else info["duration_video_s"],
            "on_frame": a0,
            "settled_frame": a_,
            "off_frame": b0,
            "leaving_from": round(pts[b_], 3) if b_ < N and b_ != b0 else None,
            "until_end": b0 >= N,
            "from_start": a0 == 0,
            "crosses_cuts": [round(pts[c], 3) for c in cuts if a0 < c < b0],
        }
    )
    if rough_edge:
        # an edge over a moving picture: no still picture to measure its first or last trace against
        out["edges_unresolved"] = {
            k: f"{why}: given at the first frame {EL_FADE_NEAR:.0%} of the way from the element to the picture; read "
            f"the frames for its {'first' if k == 'on' else 'last'} trace"
            for k, why in rough_edge.items()
        }
    # coarse box (analysis pixels) in frame fractions
    cx, cy, cw, ch = f.px
    bb = f.bb
    coarse = [
        (cx + bb[0] * cw / f.ow) / W,
        (cy + bb[1] * ch / f.oh) / H,
        (cx + bb[2] * cw / f.ow) / W,
        (cy + bb[3] * ch / f.oh) / H,
    ]
    coarse_area = (coarse[2] - coarse[0]) * (coarse[3] - coarse[1])
    if coarse_area > 4 * max(1e-6, bw * bh) and coarse_area > 0.25:
        out["box_why"] = (
            "what holds with it covers far more than the box pointed at (the picture around it "
            "holds too), so its edges are not separable here"
        )
        return out
    life = state_samples(a_ + (b_ - a_) // 4, max(a_, b_ - 1), 8)  # after any entrance animation
    pre = a0 - 1 if a0 > 0 else None
    post = b0 if b0 < N else None
    box, fields = _refine_box(video, W, H, coarse, f, life, pre, post, tmp)
    out.update(fields)
    if box is None:
        box = coarse
        out["precision_px"] = round(cw / f.ow, 1)
        out["box_note"] = "native refinement found no pixels; box as measured at the analysis size"
    # the element pointed at lies inside the box pointed at; what was measured must too (else the box
    # caught another layer, a caption beside it, or the picture): absent rather than wrong
    inside = _overlap(box, rough) * min(
        1.0, (rough[2] - rough[0]) * (rough[3] - rough[1]) / max(1e-9, (box[2] - box[0]) * (box[3] - box[1]))
    )
    area = (box[2] - box[0]) * (box[3] - box[1])
    if inside < EL_BOX_INSIDE and rough != [0.0, 0.0, 1.0, 1.0] and area >= EL_FULL_FRAME:
        # what came and went with it fills most of the frame: a full-frame card over a still picture (or a
        # whole new picture). Its times are measured; no box around the element alone can be
        for k in ("box_px", "precision_px", "fill"):
            out.pop(k, None)
        out["box_why"] = (
            f"what appears and leaves with it fills {area:.0%} of the frame: a full-frame card (or a "
            f"new picture, which is no element); nothing separates the element from the card"
        )
        return out
    fills = area / max(1e-9, (rough[2] - rough[0]) * (rough[3] - rough[1]))
    if fills < EL_FILLS_MIN and rough != [0.0, 0.0, 1.0, 1.0]:
        for k in ("on", "settled", "off", "leaving_from", "box_px", "precision_px", "fill"):
            out.pop(k, None)
        out["why"] = (
            f"what appears and leaves together here fills {fills:.1%} of the box pointed at: a part of the picture or "
            f"of another layer, not the element; give a box around the element alone, with a small margin"
        )
        return out
    if inside < EL_BOX_INSIDE and rough != [0.0, 0.0, 1.0, 1.0]:
        for k in ("on", "settled", "off", "leaving_from", "box_px", "precision_px", "fill"):
            out.pop(k, None)
        out["why"] = (
            f"what appears and leaves together here reaches beyond the box pointed at ({inside:.0%} of it "
            f"inside): another layer or the picture was caught; give a box around the element alone"
        )
        return out
    out["box"] = [round(v, 4) for v in box]
    out["evidence"] = (
        "held while the picture around it moved"
        if not out["crosses_cuts"]
        else "held across cut(s) " + ", ".join(f"{c:.3f} s" for c in out["crosses_cuts"])
    )
    return out


def find_panes(video, info, pts, events, shots, tmp):
    """Split layouts. A pane border is a straight line across the whole frame at a fixed place (a seam
    where two pictures meet), and the two sides change independently: at some change inside its life
    one side changes far more than the other. Evidence: in the middle frame of each shot, lines along
    which nearly every pixel steps sharply from its neighbor across the line; such a line kept through
    consecutive shots, with at least one cut or panel change inside that stretch changing one side three
    times as much as the other. The seam is then placed on native pixels in each shot's middle frame."""
    W, H, N = info["width"], info["height"], len(pts)
    aw = even(min(240, W))
    ah = max(8, round(aw * H / W / 2) * 2)
    mids = [(sh["frames"][0] + sh["frames"][1]) // 2 for sh in shots]
    evs = [e for e in events if e["kind"] in ("panel", "cut") and e["onset"] == "abrupt"]
    need = set(mids) | {f for e in evs for f in (e["peak_frame"] - 1, e["peak_frame"]) if f >= 0}
    fr = decode_rgb(video, sorted(need), (0, 0, even(W), even(H)), aw, ah, tmp)
    if not fr:
        return []
    G = {
        k: bytes((v[3 * i] * 299 + v[3 * i + 1] * 587 + v[3 * i + 2] * 114) // 1000 for i in range(aw * ah))
        for k, v in fr.items()
    }

    def lines(g, axis):
        """Positions (line index = first row/column of the second side) of straight full-length steps."""
        if axis == "y":
            prof = [
                sum(1 for x in range(aw) if abs(g[y * aw + x] - g[(y - 1) * aw + x]) > 12) / aw for y in range(1, ah)
            ]
        else:
            prof = [sum(1 for y in range(ah) if abs(g[y * aw + x] - g[y * aw + x - 1]) > 12) / ah for x in range(1, aw)]
        med = statistics.median(prof)
        L = len(prof) + 1
        return {q + 1 for q, v in enumerate(prof) if v >= 0.6 and v >= 4 * med and 0.05 * L <= q + 1 <= 0.95 * L}

    def sides(e, axis, s):
        p = e["peak_frame"]
        a, b = G.get(p - 1), G.get(p)
        if a is None or b is None:
            return None
        ch = [abs(x - y) > 30 for x, y in zip(a, b)]
        if axis == "y":
            A_ = sum(ch[: s * aw]) / (s * aw)
            B_ = sum(ch[s * aw :]) / ((ah - s) * aw)
        else:
            A_ = sum(ch[y * aw + x] for y in range(ah) for x in range(s)) / (s * ah)
            B_ = sum(ch[y * aw + x] for y in range(ah) for x in range(s, aw)) / ((aw - s) * ah)
        return A_, B_

    panes = []
    for axis in ("y", "x"):
        per = [lines(G[m], axis) if m in G else set() for m in mids]
        k = 0
        while k < len(shots):
            for s in sorted(per[k]):
                # keep the line through consecutive shots
                k1 = k
                while k1 + 1 < len(shots) and any(abs(s - q) <= 2 for q in per[k1 + 1]):
                    k1 += 1
                a_f, b_f = shots[k]["frames"][0], shots[k1]["frames"][1] + 1
                ev = [e for e in evs if a_f < e["peak_frame"] < b_f]
                proof = []
                for e in ev:
                    sd = sides(e, axis, s)
                    if sd and max(sd) >= 0.1 and max(sd) >= 3 * min(sd):
                        proof.append(
                            f"{e['id']} {e['kind']} @{e['t']:.3f} changes one side {max(sd):.2f}, "
                            f"the other {min(sd):.2f}"
                        )
                if not proof:
                    continue
                # native position: the line itself in each shot's middle frame (median over shots)
                L = H if axis == "y" else W
                La = ah if axis == "y" else aw
                pos_n = []
                for kk in range(k, k1 + 1):
                    band = max(6, int(3 * L / La))
                    lo_ = even(max(1, int(s * L / La) - band))
                    hi_ = min(L, int(s * L / La) + band)
                    crop = (
                        (0, lo_ - 2, even(W), max(4, even(hi_ - lo_ + 2)))
                        if axis == "y"
                        else (lo_ - 2, 0, max(4, even(hi_ - lo_ + 2)), even(H))
                    )
                    nat = decode_rgb(video, [mids[kk]], crop, crop[2], crop[3], tmp)
                    if not nat:
                        continue
                    A_ = nat[mids[kk]]
                    cw_, ch_ = crop[2], crop[3]
                    if axis == "y":
                        pr = [
                            sum(
                                1
                                for x in range(cw_)
                                if max(
                                    abs(A_[3 * (y * cw_ + x) + c] - A_[3 * ((y - 1) * cw_ + x) + c]) for c in range(3)
                                )
                                > 12
                            )
                            / cw_
                            for y in range(1, ch_)
                        ]
                    else:
                        pr = [
                            sum(
                                1
                                for y in range(ch_)
                                if max(abs(A_[3 * (y * cw_ + x) + c] - A_[3 * (y * cw_ + x - 1) + c]) for c in range(3))
                                > 12
                            )
                            / ch_
                            for x in range(1, cw_)
                        ]
                    q = max(range(len(pr)), key=lambda i: pr[i])
                    if pr[q] >= 0.6:
                        pos_n.append((crop[1] if axis == "y" else crop[0]) + q + 1)
                seam_px = int(statistics.median(pos_n)) if pos_n else round(s * L / La)
                sf = round(seam_px / L, 4)
                boxes = (
                    [[0.0, 0.0, 1.0, sf], [0.0, sf, 1.0, 1.0]]
                    if axis == "y"
                    else [[0.0, 0.0, sf, 1.0], [sf, 0.0, 1.0, 1.0]]
                )
                if any(
                    P["axis"] == ("top/bottom" if axis == "y" else "left/right")
                    and abs(P["seam"] - sf) < 0.02
                    and P["on"] <= pts[a_f] < P["off"]
                    for P in panes
                ):
                    continue
                panes.append(
                    {
                        "axis": "top/bottom" if axis == "y" else "left/right",
                        "seam": sf,
                        "seam_px": seam_px,
                        "on": round(pts[a_f], 3),
                        "off": round(pts[b_f], 3) if b_f < N else info["duration_video_s"],
                        "panes": boxes,
                        "evidence": proof,
                        "seam_found_in": f"{len(pos_n)} of {k1 - k + 1} shot middle frame(s)",
                    }
                )
            k += 1
    # lines inside one pane (rules of a recorded app screen) also qualify for a while; per axis keep the
    # line that lasts longest (then has most evidence) wherever lives overlap
    kept = []
    for P in sorted(panes, key=lambda P: (-(P["off"] - P["on"]), -len(P["evidence"]))):
        if not any(
            Q["axis"] == P["axis"] and min(P["off"], Q["off"]) - max(P["on"], Q["on"]) > 0.5 * (P["off"] - P["on"])
            for Q in kept
        ):
            kept.append(P)
    panes = sorted(kept, key=lambda P: P["on"])
    for k, P in enumerate(panes, 1):
        P["id"] = f"P{k}"
    return panes


def element_candidates(video, info, pts, shots, events, fixed, tmp, regions=(), panes=(), max_n=6):
    """Drawn elements the scan offers without being pointed at, only where the evidence is clear: a
    layer that holds while the picture behind it moves (a fixed layer, or what holds through every
    frame of a shot whose whole picture moves, on each side of a flash or dip in it, which changes every
    pixel as a cut does), and a small area that changes on its own (a `local`
    change: a sticker, icon or card popping on). Each is measured like an `element` request
    and offered only when that measurement succeeds, the shape is solid (a caption's letters are read
    with `text`), it lives at least 8 frames and it shows something new (a part of the picture
    uncovered by something moving away showed the same pixels before)."""
    W, H, N = info["width"], info["height"], len(pts)
    cuts = sorted(sh["frames"][0] for sh in shots[1:])
    cands = []
    for L_ in (fixed or {}).get("layers", []):
        cands.append((None, L_["box"]))
    for e in events:  # (a `band` change is a caption line: read with `text`)
        if e["kind"] == "local" and e.get("box"):
            cands.append((min(N - 1, e["span_frames"][1] + 4), e["box"]))
    aw = even(min(180, W))
    ah = max(8, round(aw * H / W / 2) * 2)
    n = aw * ah
    flashes = sorted(e["span_frames"] for e in events if e["kind"] in FLASHES)
    moving = []  # (first, last frame) of each stretch of a moving shot before, between and after flashes or dips
    for sh in shots:
        if sh.get("still_share") is not None and sh["still_share"] <= STILL_MOVING:
            a, b = sh["frames"]
            cut = [(s, e) for s, e in flashes if a < s <= b]
            ends = [a] + [e for _, e in cut], [s - 1 for s, _ in cut] + [b]
            moving += [(x, y) for x, y in zip(*ends) if y - x >= 15]
    if moving:
        r = run(
            [
                "ffmpeg",
                "-hide_banner",
                "-nostdin",
                "-loglevel",
                "error",
                "-i",
                video,
                "-an",
                "-vf",
                f"scale={aw}:{ah}:flags=area{EXACT},format=gray,tblend=all_mode=difference",
                "-fps_mode",
                "passthrough",
                "-f",
                "rawvideo",
                "-",
            ]
        )
        raw = r.stdout
        difs = [raw[i : i + n] for i in range(0, len(raw) - n + 1, n)]
        if len(difs) == N - 1:
            tabm = above(EXACT_T)
            for a, b in moving:
                acc = 0
                for i in range(a + 2, b + 1):
                    acc |= int.from_bytes(difs[i - 1].translate(tabm), "big")
                held = int.from_bytes(b"\x01" * n, "big") & ~acc
                for comp in components(list(held.to_bytes(n, "big")), aw, ah):
                    if max(20, 0.001 * n) <= len(comp) <= 0.5 * n:
                        ys = [q // aw for q in comp]
                        xs = [q % aw for q in comp]
                        cands.append(
                            ((a + b) // 2, [min(xs) / aw, min(ys) / ah, (max(xs) + 1) / aw, (max(ys) + 1) / ah])
                        )

    def locked(a):
        # over a locked picture, with no cut it holds through, nothing separates a drawn element from a still
        # part of the picture that changed in a jump (a hand moved in an edit) but what it shows: offered only
        # when none of it was seen in the clip before it came or after it left (EL_NEW_LOCKED)
        return any(
            sh.get("still_share") is not None
            and sh["still_share"] >= STILL_LOCKED
            and sh["frames"][0] <= a <= sh["frames"][1]
            for sh in shots
        )

    def texty(box):
        return (box[2] - box[0]) * W >= 3 * (box[3] - box[1]) * H and any(
            _overlap(r_["box"], box) > 0.8 for r_ in regions
        )

    out, tried = [], 0
    for i, box in cands:
        if len(out) >= max_n or tried >= 2 * max_n:
            break
        if i is None:  # a fixed layer: measure it in the middle of the clip
            i = N // 2
        if any(o["on_frame"] <= i < o["off_frame"] and _overlap(o["box"], box) > 0.3 for o in out):
            continue
        if any(P["on"] <= pts[i] < P["off"] for P in panes):
            continue
        tried += 1
        m = measure_element(video, info, pts, box, pts[i], tmp, cuts=cuts)
        if "box" not in m or "on" not in m:
            continue
        if (
            m["off_frame"] - m["on_frame"] < 8
            or texty(m["box"])
            or m.get("fill", 0) < 0.5
            or m.get("seen_elsewhere", 1) >= 0.5
            or (not m["crosses_cuts"] and locked(m["on_frame"]) and m.get("seen_elsewhere", 1) > EL_NEW_LOCKED)
        ):
            continue
        if any(abs(o["on_frame"] - m["on_frame"]) <= 2 and _overlap(o["box"], m["box"]) > 0.5 for o in out):
            continue
        out.append(m)
    out.sort(key=lambda m: (m["on"], m["box"][1]))
    for k, m in enumerate(out, 1):
        m["id"] = f"G{k}"
    return out


def element_record(m, name):
    """An element measurement as a region file `build` reads (`"region": name` on a graphic)."""
    if "on" not in m:
        return {"cmd": "element", "name": name, "measured": m, "states": [], "why": m.get("why", "")}
    st = {
        "id": "T1",
        "on": m["on"],
        "off": m["off"],
        "frames": m["off_frame"] - m["on_frame"],
        "first_frame": m["on_frame"],
    }
    if m.get("box"):
        b = m["box"]
        st["layer"] = {
            "measured": True,
            "box": b,
            "center": [round((b[0] + b[2]) / 2, 4), round((b[1] + b[3]) / 2, 4)],
            "evidence": m.get("evidence", ""),
        }
    else:
        st["layer"] = {"measured": False, "why": m.get("box_why") or m.get("why", "")}
    return {"cmd": "element", "name": name, "measured": m, "states": [st]}


def cmd_element(a):
    d = os.path.abspath(a.dir)
    idx, pts, _ = load_dir(d)
    info = idx["facts"]
    box = parse_box(a.box)
    name = a.name or f"element_{a.at:.2f}_" + "-".join(f"{round(x * 100):02d}" for x in box)
    claim_name(idx, name, "element")
    tmp = scratch_dir(d, "element")
    # a box that mostly covers a measured pane at this moment is that pane
    i = nearest_frame(pts, a.at)
    for P in idx.get("panes") or []:
        if P["on"] - 1e-6 <= pts[i] < P["off"]:
            for pb in P["panes"]:
                if _overlap(pb, box) >= 0.6 and (box[2] - box[0]) * (box[3] - box[1]) >= 0.3 * (pb[2] - pb[0]) * (
                    pb[3] - pb[1]
                ):
                    m = {
                        "rough_box": box,
                        "at": round(pts[i], 3),
                        "on": P["on"],
                        "off": P["off"],
                        "on_frame": nearest_frame(pts, P["on"]),
                        "off_frame": nearest_frame(pts, P["off"]) if P["off"] < info["duration_video_s"] else len(pts),
                        "box": pb,
                        "evidence": f"pane {P['id']} ({P['axis']} seam at {P['seam']}: {', '.join(P['evidence'])})",
                        "until_end": P["off"] >= info["duration_video_s"],
                        "from_start": P["on"] == 0,
                    }
                    rec = element_record(m, name)
                    break
            else:
                continue
            break
    else:
        cuts = [sh["frames"][0] for sh in idx["shots"][1:]]
        m = measure_element(idx["video"], info, pts, box, a.at, tmp, cuts=cuts)
        rec = element_record(m, name)
    shutil.rmtree(tmp, ignore_errors=True)
    write_json(os.path.join(d, "look", name + ".json"), rec, indent=1, ensure_ascii=False)
    record_followup(d, {"cmd": "element", "json": f"look/{name}.json", "box": box, "frames": [i]})
    print(element_line(m, name))
    if "on" in m and m.get("box"):
        print(
            f'  saved as look/{name}.json: give a graphic "region": "{name}" and `build` takes its box and '
            f"times from it"
        )
    elif "on" in m:
        print(
            f'  saved as look/{name}.json with its times only: give the graphic "region": "{name}" (`build` '
            f'takes its times from it) plus "box": [x0, y0, x1, y1] read on the overview or a zoom'
        )
    else:
        print(
            '  nothing measured: give the graphic "box": [x0, y0, x1, y1] and "time": [on, off] read on frames '
            "(or try a tighter box around the element alone)"
        )


def element_line(m, name):
    if "on" not in m:
        return f"element {name}: not measured ({m.get('why', '')})"
    s = f"element {name}: on {m['on']:.3f} s"
    if m.get("settled") is not None and abs(m["settled"] - m["on"]) > 1e-6:
        s += f" (in place from {m['settled']:.3f} s)"
    s += f", off {m['off']:.3f} s" + (" (to the end)" if m.get("until_end") else "")
    if m.get("leaving_from") is not None:
        s += f" (leaving from {m['leaving_from']:.3f} s)"
    for k, why in (m.get("edges_unresolved") or {}).items():
        s += f"; {k} unresolved to the frame ({why})"
    if m.get("box"):
        b = m["box"]
        s += (
            f"; box {b[0]:.3f},{b[1]:.3f},{b[2]:.3f},{b[3]:.3f} (x {b[0]:.3f}, y {b[1]:.3f}, w {b[2] - b[0]:.3f}, "
            f"h {b[3] - b[1]:.3f})"
        )
        if m.get("precision_px"):
            s += f" to about {m['precision_px']} px"
    else:
        s += "; box not measured: " + m.get("box_why", "")
    if m.get("evidence"):
        s += f"; {m['evidence']}"
    return s
