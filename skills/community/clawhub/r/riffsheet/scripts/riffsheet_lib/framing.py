"""The framing at each shot change: whether the picture after is the picture before shown larger (a crop of it: the
same framing pushed in), shown smaller (pulled out) or at its own size, or another picture. Both ways round are
fitted: the frame after as a crop of the frame before, and the frame before as a crop of the frame after, the record
read from one state whichever won; where the whole picture's fit finds no crop, the parts that stay in place decide,
under no motion or the similarity at its own size the fit found, whichever more of them line up under.
"""

import math

from .camfit import (
    BLOCK_MIN_PX,
    BLOCKS_MIN,
    CUT_EDGE_STEP,
    CUT_SPREAD_STEP,
    Picture,
    _ncc,
    _placed,
    _sample,
    agreement,
    best_crop,
    blocks_across,
    center,
    inverse,
    pyramid,
    spread_points,
)
from .constants import HOLD_T

SCALE_SAME = 0.03  # a scale this close to 1 (log) is no push in or pull out
FIT_FLOOR = 0.7  # agreement under which the two pictures are taken as different without the closer test
LINE_REACH = 3  # the closer test: each block is matched within this many pixels of where the fit places it ...
LINE_MATCH = 0.9  # ... it counts when it matches there this well ...
LINE_SHARP = 0.3  # ... and matches this much worse LINE_REACH pixels away (its detail pins its place) ...
LINE_TOL = 0.35  # ... and lines up when one similarity places it to within this many pixels (of CUT_PX)
LINE_MIN = 5  # the same framing lines up at least this many blocks (any similarity fits two exactly) ...
LINE_MARGIN = 3  # ... and this many more than the same test lines up against the frame turned upside down
PLACE_BLOCKS = (16, 28)  # the parts in place (in_place) are tested on blocks this many along the short side and the
# long side: a person in the middle of a 4 x 6 grid leaves few blocks of the background without part of the person,
# and a strip or a pane left between parts left out still holds blocks of its own (a split screen's lower pane at a
# jump cut: 13 blocks with sharp detail on 8 x 14, 74 on 16 x 28)
PLACE_ROWS = 10  # ... and line up in at least this many rows of blocks (of the 28), or that share of the rows the
# picture left in fills (its pixels as whole rows: with 3/4 of the picture left out, 3 rows), and never in fewer rows
# than LINE_MIN: blocks in a line or two (a caption line, a watermark) make no framing however little is left in. At the
# 84 shot changes of 21 real clips, the same framing at its own size lined up in 13 to 28 rows (10 where only the lower
# pane of a split screen kept its framing), other pictures in 8 at most, those with caption lines or a mark held over
# both included (five caption bands over a fade: 8); a follow-up that leaves out the person but not a caption line and a
# watermark held over two other pictures lines them up in 4 rows. A caption line, a bar or a logo drawn over two other
# pictures lies in place too, each in a few rows; what is drawn over the picture is the agent's to recognize and leave
# out


# ----------------------------------------------------------------------------- crops
def held(a, b):
    """1 where two frames hold within HOLD_T (a caption or logo over both, flat areas). A picture shown at
    another size holds nowhere but by chance, so a crop's fit leaves these pixels out."""
    tab = bytes(1 if d <= HOLD_T else 0 for d in range(256))
    return bytes(tab[abs(x - y)] for x, y in zip(a, b))


def upside_down(img, w, h):
    return b"".join(img[(h - 1 - y) * w : (h - y) * w] for y in range(h))


def lined_up(img, w, h, PH, state, skip=None):
    """The closer test of a fit: each block with sharp detail (it matches the frame at least LINE_MATCH within
    LINE_REACH pixels of where the fit places it, and LINE_SHARP worse that far away) is placed to a tenth of a
    pixel; the largest set of them one similarity places to within LINE_TOL pixels. Returns (that set's blocks, how
    many blocks have sharp detail, and how far that set lies on average from where the fit placed it, in pixels)."""
    blocks = {}
    for X, Y, b, e in _placed(PH, state):
        blocks.setdefault(b, []).append((X, Y, e))
    D = {}
    for b, pts in blocks.items():
        if len(pts) < BLOCK_MIN_PX:
            continue
        grid = {}
        for dy in range(-LINE_REACH, LINE_REACH + 1):
            for dx in range(-LINE_REACH, LINE_REACH + 1):
                n = 0
                se = sv = see = sev = svv = 0.0
                for X, Y, e in pts:
                    v = _sample(img, w, h, X + dx, Y + dy, skip)
                    if v is None:
                        continue
                    n += 1
                    se += e
                    sv += v
                    see += e * e
                    sev += e * v
                    svv += v * v
                if n >= BLOCK_MIN_PX:
                    grid[(dx, dy)] = _ncc(n, se, sv, see, sev, svv)
        if (0, 0) not in grid:
            continue
        best = max(grid, key=grid.get)
        sim = grid[best]
        far = min((v for (dx, dy), v in grid.items() if max(abs(dx), abs(dy)) == LINE_REACH), default=sim)
        if sim < LINE_MATCH or sim - far < LINE_SHARP or LINE_REACH in (abs(best[0]), abs(best[1])):
            continue
        dx = best[0] + _peak(grid.get((best[0] - 1, best[1]), sim), sim, grid.get((best[0] + 1, best[1]), sim))
        dy = best[1] + _peak(grid.get((best[0], best[1] - 1), sim), sim, grid.get((best[0], best[1] + 1), sim))
        mx = sum(p[0] for p in pts) / len(pts)
        my = sum(p[1] for p in pts) / len(pts)
        D[b] = ((mx, my), (dx, dy))
    inl = consensus(D, LINE_TOL)
    off = tuple(sum(D[b][1][c] for b in inl) / len(inl) for c in (0, 1)) if inl else (0.0, 0.0)
    return inl, len(D), off


def _peak(m, z, p):
    """Where a parabola through three values one apart (minus, middle, plus) peaks, from the middle."""
    den = m - 2 * z + p
    return 0.0 if den >= 0 else 0.5 * (m - p) / den


def consensus(D, tol):
    """The largest set of blocks whose displacements D one small similarity (scale, turn, shift) explains to
    within `tol` pixels: each pair of blocks proposes one, and the one most blocks agree with is refitted on them."""
    keys = list(D)
    if len(keys) < 2:
        return keys

    def solve(use):
        n = len(use)
        cx = sum(D[b][0][0] for b in use) / n
        cy = sum(D[b][0][1] for b in use) / n
        ss = sxx = sxy = sdx = sdy = 0.0
        for b in use:
            (x, y), (dx, dy) = D[b]
            u, v = x - cx, y - cy
            ss += u * u + v * v
            sxx += u * dx + v * dy
            sxy += u * dy - v * dx
            sdx += dx
            sdy += dy
        a = sxx / ss if ss > 1e-9 else 0.0
        bb = sxy / ss if ss > 1e-9 else 0.0
        tx, ty = sdx / n, sdy / n

        def res(k):
            (x, y), (dx, dy) = D[k]
            u, v = x - cx, y - cy
            return math.hypot(dx - (a * u - bb * v + tx), dy - (bb * u + a * v + ty))

        return [k for k in keys if res(k) <= tol]

    best = []
    for i in range(len(keys)):
        for j in range(i + 1, len(keys)):
            inl = solve([keys[i], keys[j]])
            if len(inl) > len(best):
                best = inl
    while True:
        inl = solve(best)
        if len(inl) <= len(best):
            return best
        best = inl


def framing(before, after, sizes, skip=None):
    """Whether the frame after a shot change shows the frame before's picture shown larger (the after a crop of
    the before: pushed in), smaller (pulled out) or at its own size, or another picture. `before`, `after`: the
    two frames at the cut sizes (a list by level); `skip`, what the agent leaves out of both (bytes by level, 1 = left
    out: a caption, a mark, another pane), not looked at. A crop the whole picture's fit finds (fitted_framing) stands;
    else the parts in place decide (in_place), under the similarity at its own size the fit found, if it moves the
    frame at all. Returns the record."""
    rec = fitted_framing(before, after, sizes, skip)
    return in_place(before, after, sizes, rec, skip) if rec["same_framing"] is False else rec


def _or(a, b):
    """Two masks (bytes, 1 = left out) as one; either may be None."""
    if a is None or b is None:
        return a or b
    return bytes(x | y for x, y in zip(a, b))


def in_place(before, after, sizes, rec, skip=None):
    """The same framing at its own size, however much of the picture changes (a new outfit on the same person in the
    same place, the light changed, or nothing but the person's pose): the parts that stay in place are tested alone,
    on smaller blocks (PLACE_BLOCKS) so most show either what stays or what changed. The frame after's blocks with
    sharp detail are looked for where they were in the frame before and where the whole picture's similarity at its own
    size (`rec`'s "state", from the frame after's points to the frame before's: a small shift and turn) places them
    (lined_up), each a hypothesis for the background's motion; the one under which more line up is kept (no motion when
    as many line up under both), and the test is made under it against the frame turned upside down. The same framing
    when LINE_MIN or more line up, LINE_MARGIN more than by chance, in PLACE_ROWS rows of blocks or more (that share of
    the rows the picture left in fills, and at least LINE_MIN rows); `rec` (the fitted test's record) then gives way to
    it (framed()), else it gains the reason. Where the blocks in place lie is kept either way (bands())."""
    W0, H0 = sizes[0]
    anchor = center(sizes[0])
    skip0 = skip[0] if skip else None
    PH = spread_points(after[:1], sizes[:1], anchor, CUT_SPREAD_STEP, skip0, PLACE_BLOCKS)
    fit, rec = rec.get("state"), {k: v for k, v in rec.items() if k != "state"}
    # two hypotheses for the background's motion across the cut, no motion and the fit's: the one more blocks line up
    # under is kept (no motion where they line up as well)
    tries = [(1.0, 0.0) + anchor] + ([fit] if fit and fit != (1.0, 0.0) + anchor else [])
    (inl, sharp, (dx, dy)), state = max(((lined_up(before[0], W0, H0, PH, s, skip0), s) for s in tries),
                                        key=lambda x: len(x[0][0]))  # fmt: skip
    n, (across, down) = len(inl), blocks_across(W0, H0, PLACE_BLOCKS)
    test = {"lined_up": n, "sharp_blocks": sharp, "rows": len({b // across for b in inl})}
    test["bands"] = bands(inl, W0, H0, PLACE_BLOCKS)
    test["at"] = [[round((b % across + 0.5) / across, 3), round((b // across + 0.5) / down, 3)] for b in sorted(inl)]
    # the rows needed: PLACE_ROWS, or that share of the rows the picture left in fills (its pixels as whole rows), and
    # at least LINE_MIN
    left = len(PH) / len(spread_points(after[:1], sizes[:1], anchor, CUT_SPREAD_STEP, None, PLACE_BLOCKS))
    need = max(LINE_MIN, math.ceil(PLACE_ROWS * left - 1e-9))
    if n >= LINE_MIN:
        test["chance"] = len(lined_up(upside_down(before[0], W0, H0), W0, H0, PH, state, skip0)[0])
    if n < LINE_MIN or n < test["chance"] + LINE_MARGIN or test["rows"] < need:
        why = f"in place, {n} of its {sharp} blocks with sharp detail line up, in {test['rows']} row(s) of blocks"
        why += f", and {test['chance']} against the frame turned upside down" if "chance" in test else ""
        return dict(rec, in_place=test, why=f"{rec['why']}; {why}")
    # the frame after's blocks lie (dx, dy) from where the similarity placed them in the frame before
    st = (state[0], state[1], state[2] + dx, state[3] + dy)
    return {**{k: rec[k] for k in ("agreement", "blocks")}, **framed(st, anchor, W0, H0, True), "in_place": test}


def framed(st, anchor, W0, H0, same=False):
    """The same framing read from one state, from the frame after's points to the frame before's, whichever way round
    it was fitted: the change, the picture after's size against the picture before's, the tighter frame's box in the
    wider one (the frame after's in the frame before when pushed in, else the frame before's in the frame after; at its
    own size, `same`, where the frame before's picture lies in the frame after), its offset from the middle, and the
    turn from the frame after back to the frame before."""
    s, _, x, y = st if st[0] < 1 and not same else inverse(st, anchor)
    s, cx, cy = 1.0 if same else s, (x + 0.5) / W0, (y + 0.5) / H0
    return {
        "same_framing": True,
        "change": "same size" if same else "pushed in" if st[0] < 1 else "pulled out",
        "scale": 1.0 if same else round(1 / st[0], 3),
        "crop": [round(v, 4) for v in (cx - s / 2, cy - s / 2, cx + s / 2, cy + s / 2)],
        "offset": [round(cx - 0.5, 4), round(cy - 0.5, 4)],
        "turn": round(math.degrees(st[1]), 2),
    }


def bands(blocks, w, h, grid):
    """Where blocks of a grid lie: the rows of blocks that hold any, consecutive rows joined, each as the box
    (shares of the frame) from the leftmost to the rightmost of its blocks."""
    across, down = blocks_across(w, h, grid)
    rows = {}
    for b in blocks:
        rows.setdefault(b // across, []).append(b % across)
    out = []
    for r in sorted(rows):
        x0, x1 = min(rows[r]) / across, (max(rows[r]) + 1) / across
        if out and r == out[-1][4] + 1:
            out[-1] = [min(out[-1][0], x0), out[-1][1], max(out[-1][2], x1), (r + 1) / down, r]
        else:
            out.append([x0, r / down, x1, (r + 1) / down, r])
    return [[round(v, 2) for v in b[:4]] for b in out]


def fitted_framing(before, after, sizes, skip=None):
    """framing() by a fit of the whole picture (what `skip` leaves out not looked at): the frame after as a crop of
    the frame before, the frame before as a crop of the frame after, and the two at the same size. The best fit, when
    it agrees (FIT_FLOOR), has the closer test (lined_up) against the frame turned upside down; at its own size it hands
    its similarity (`state`) to the parts in place (in_place), as another picture until they decide."""
    W0, H0 = sizes[0]
    sk = [_or(held(before[lv], after[lv]), skip and skip[lv]) for lv in range(len(sizes))]
    tries = []
    for way, ref_imgs, oth in (("in", after, before), ("out", before, after)):
        ref = Picture(ref_imgs, sizes, sk, CUT_EDGE_STEP, CUT_SPREAD_STEP, 3)
        a, nb, st = best_crop(ref, oth, sk)
        tries.append((a, nb, st, way, ref, oth, sk))
    # at its own size (a jump cut): only what the agent leaves out is left out, the pixels that hold are the evidence
    ref = Picture(after, sizes, skip, CUT_EDGE_STEP, CUT_SPREAD_STEP, 3)
    st = pyramid(before, sizes, ref.P, (1.0, 0.0) + ref.anchor, len(sizes) - 2, skip)[0]
    if abs(math.log(st[0])) < SCALE_SAME:
        a, nb = agreement(before[0], W0, H0, ref.PH, st, skip and skip[0])
        tries.append((a, nb, st, "same", ref, before, skip))
    a, nb, st, way, ref, oth, skips = max(tries, key=lambda x: x[0])
    rec = {"agreement": round(a, 2), "blocks": nb}
    if nb < BLOCKS_MIN:
        return dict(rec, same_framing=None, why=f"only {nb} block(s) of the picture have detail to compare")
    if a < FIT_FLOOR:
        return dict(rec, same_framing=False, why=f"the best fit's agreement is {a:.2f}, under {FIT_FLOOR}")
    skip0 = skips[0] if skips else None
    inl, sharp, _ = lined_up(oth[0], W0, H0, ref.PH, st, skip0)
    n = len(inl)
    rec.update(lined_up=n, sharp_blocks=sharp)
    if n < LINE_MIN:
        why = f"{n} of its {sharp} blocks with sharp detail line up under one similarity; the same framing lines up "
        return dict(rec, same_framing=False, why=f"{why}{LINE_MIN} or more")
    # the same test against the frame turned upside down: a different picture with the same detail
    flipped = [upside_down(oth[lv], *sizes[lv]) for lv in range(len(sizes))]
    fsk = [upside_down(skips[lv], *sizes[lv]) for lv in range(len(sizes))] if skips else None
    if way == "same":
        st0 = pyramid(flipped, sizes, ref.P, (1.0, 0.0) + ref.anchor, len(sizes) - 2)[0]
    else:
        st0 = best_crop(ref, flipped, fsk)[2]
    rec["chance"] = chance = len(lined_up(flipped[0], W0, H0, ref.PH, st0, fsk and fsk[0])[0])
    if n < chance + LINE_MARGIN:
        why = f"{n} blocks line up, and {chance} line up against the frame turned upside down"
        return dict(rec, same_framing=False, why=why)
    st = st if ref.imgs is after else inverse(st, ref.anchor)  # from the frame after's points to the frame before's
    if abs(math.log(st[0])) < SCALE_SAME:  # at its own size: the parts in place decide, under it (in_place)
        return dict(rec, same_framing=False, why="the whole picture's fit lands at its own size", state=st)
    return dict(rec, **framed(st, ref.anchor, W0, H0))  # a crop


def in_place_words(ip):
    """Where the blocks in place lie: how many, in how many rows of blocks, and each band of rows they lie in."""
    where = "; ".join(",".join(f"{v:.2f}" for v in b) for b in ip["bands"])
    return f"{ip['lined_up']} blocks in place in {ip['rows']} rows of blocks, at {where}"


def in_place_shown(rec):
    """The blocks in place a shot change's words show: those that make it the same framing, or that were too few
    rows or too near chance to, when LINE_MIN or more line up; None otherwise."""
    ip = rec.get("in_place")
    return ip if ip and "bands" in ip and (rec.get("same_framing") or ip["lined_up"] >= LINE_MIN) else None


def framing_words(rec):
    """A shot change's framing, in a few words for the SHOTS line, with the blocks in place and where they lie
    (in_place_shown())."""
    if not rec:
        return ""
    if rec.get("same_framing") is None:
        return "framing not measured: " + rec.get("why", "")
    ip = in_place_shown(rec)
    if not rec["same_framing"]:
        return "another picture" + (f" ({in_place_words(ip)})" if ip else "")
    if ip:
        return f"same framing, same size, {in_place_words(ip)}"
    return f"same framing {rec['change']} {max(rec['scale'], 1 / rec['scale']):.2f}x"
