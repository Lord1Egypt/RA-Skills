"""Change measurement over the whole picture: frame index, change grid, events, shots, layers."""

import bisect
import math
import os
import re
import statistics
import struct

from .constants import (
    BASELINE_S,
    CELL_FLOOR,
    CELL_JUMP_X,
    EXACT_T,
    GRID_N,
    HOLD_T,
    SCDET_THRESHOLD,
    SPIKE_FLOOR,
    SPIKE_LOCAL_X,
    SPIKE_NEIGHBOR_X,
    SPIKE_WINDOW_S,
    STEP_X,
    STILL_CELL,
    STILL_LOCKED,
)
from .media import EXACT, decode_rgb, run, select_graph
from .util import _box_px, _pc, above, die, even, fmt_t, write_text


# ----------------------------------------------------------------------------- frame index + change grid
def grid_shape(w, h, n=GRID_N):
    if w <= h:
        return n, max(1, round(n * h / w))
    return max(1, round(n * w / h)), n


def measure_picture(video, info, cache):
    """One decode: every frame's true timestamp, per-cell change maps, the 32x32 global
    change (the spike rule's input) and ffmpeg scdet scores."""
    C, R = grid_shape(info["width"], info["height"])
    os.makedirs(cache, exist_ok=True)
    gpath, spath = os.path.join(cache, "grid.raw"), os.path.join(cache, "g32.raw")
    fc = (
        f"[0:v]showinfo,split=3[a][b][c];"
        f"[a]scale={C * 8}:{R * 8}:flags=area{EXACT},format=gray16le,tblend=all_mode=difference,"
        f"scale={C}:{R}:flags=area{EXACT}[ga];"
        f"[b]scale=32:32:flags=area{EXACT},format=gray16le,tblend=all_mode=difference,"
        f"scale=1:1:flags=area{EXACT}[gb];"
        f"[c]scdet=threshold={SCDET_THRESHOLD},nullsink"
    )
    r = run(
        [
            "ffmpeg",
            "-hide_banner",
            "-nostdin",
            "-y",
            "-i",
            video,
            "-an",
            "-filter_complex",
            fc,
            "-map",
            "[ga]",
            "-fps_mode",
            "passthrough",
            "-f",
            "rawvideo",
            "-pix_fmt",
            "gray16le",
            gpath,
            "-map",
            "[gb]",
            "-fps_mode",
            "passthrough",
            "-f",
            "rawvideo",
            "-pix_fmt",
            "gray16le",
            spath,
        ]
    )
    err = r.stderr.decode("utf-8", "ignore")
    if r.returncode != 0:
        die("ffmpeg decode failed: " + err[-400:])
    pts, means = [], []
    for line in err.splitlines():
        if "Parsed_showinfo_0" in line:
            m = re.search(r"pts_time:\s*(-?[0-9.]+)", line)
            if m:
                pts.append(round(float(m.group(1)) - info["start_time"], 6))
                # the frame's mean per plane; kept for YUV and gray frames (plane 0 = luma)
                q = re.search(r"fmt:(\w+).*?mean:\[([0-9 .]+)\]", line)
                means.append(
                    [float(x) for x in q.group(2).split()]
                    if q and q.group(1).startswith(("yuv", "yuvj", "nv", "gray"))
                    else None
                )
    scd = []
    for m in re.finditer(r"lavfi\.scd\.score:\s*([0-9.]+),\s*lavfi\.scd\.time:\s*([0-9.]+)", err):
        scd.append((round(float(m.group(2)) - info["start_time"], 6), float(m.group(1))))
    n = C * R
    with open(gpath, "rb") as f:
        raw = f.read()
    vals = struct.unpack("<%dH" % (len(raw) // 2), raw)
    grid = [[x / 65535 for x in vals[i * n : (i + 1) * n]] for i in range(len(vals) // n)]
    with open(spath, "rb") as f:
        raw = f.read()
    g = [x / 65535 for x in struct.unpack("<%dH" % (len(raw) // 2), raw)]
    if len(pts) < 2:
        die(f"{video} decodes to {len(pts)} frame(s): a still image or an empty stream, not a video")
    if len(grid) != len(pts) - 1 or len(g) != len(pts) - 1:
        die(f"frame count mismatch (pts {len(pts)}, diffs {len(grid)}/{len(g)}); cannot trust timestamps")
    # index 0 of diff lists = change INTO frame 1; pad so diff[i] = change into frame i
    grid.insert(0, [0.0] * n)
    g.insert(0, 0.0)
    return {"pts": pts, "cols": C, "rows": R, "grid": grid, "g": g, "scdet": scd, "means": means}


def spike_frames(pts, g):
    """Hard cuts: a frame whose whole-picture change is an isolated one-frame spike, well above both
    neighbors and above the usual change around it (motion rises and falls over several frames)."""
    out = []
    for i in range(2, len(g) - 1):
        x = g[i]
        if x < SPIKE_FLOOR or x < SPIKE_NEIGHBOR_X * g[i - 1] or x < SPIKE_NEIGHBOR_X * g[i + 1]:
            continue
        lo = bisect.bisect_left(pts, pts[i] - SPIKE_WINDOW_S)
        hi = bisect.bisect_right(pts, pts[i] + SPIKE_WINDOW_S)
        others = [g[k] for k in range(max(1, lo), hi) if k != i]
        if others and x < SPIKE_LOCAL_X * statistics.median(others):
            continue
        out.append(i)
    return out


class Baseline:
    """Per-cell 'usual change' (median over +-BASELINE_S), computed on 0.25 s blocks."""

    def __init__(self, pts, grid, ncell):
        self.pts, self.grid = pts, grid
        self.blk = 0.25
        nb = int(pts[-1] / self.blk) + 1
        members = [[] for _ in range(nb)]
        for i in range(1, len(pts)):
            members[min(nb - 1, int(pts[i] / self.blk))].append(i)
        reach = int(round(BASELINE_S / self.blk))
        self.med = []
        for b in range(nb):
            idx = [i for bb in range(max(0, b - reach), min(nb, b + reach + 1)) for i in members[bb]]
            self.med.append([statistics.median([grid[i][c] for i in idx]) if idx else 0.0 for c in range(ncell)])

    def at(self, i):
        return self.med[min(len(self.med) - 1, int(self.pts[i] / self.blk))]


def changed_mask(grid, i, base):
    return [d >= CELL_FLOOR and d >= CELL_JUMP_X * b for d, b in zip(grid[i], base)]


def components(mask, C, R):
    seen = [False] * len(mask)
    comps = []
    for s in range(len(mask)):
        if not mask[s] or seen[s]:
            continue
        stack, comp = [s], []
        seen[s] = True
        while stack:
            k = stack.pop()
            comp.append(k)
            r, c = divmod(k, C)
            for dr in (-1, 0, 1):
                for dc in (-1, 0, 1):
                    rr, cc = r + dr, c + dc
                    if 0 <= rr < R and 0 <= cc < C:
                        q = rr * C + cc
                        if mask[q] and not seen[q]:
                            seen[q] = True
                            stack.append(q)
        comps.append(comp)
    comps.sort(key=len, reverse=True)
    return comps


def classify(mask, C, R, W, H):
    """Where in the frame did the picture change? Shape rules, not tuned magnitudes:
    cut    = more than half of the picture changes, or the change spans the whole frame in
             both directions and covers at least a third of it (new take on a held background);
    panel  = a filled rectangle covering >= 1/5 of the frame changes, the rest holds
             (a cut or page change inside one panel of a split screen / inset);
    band   = a rectangle at least twice as wide as tall changes (caption, title, graphic line);
    local  = anything smaller (sticker, small graphic, or something jumping inside a still frame)."""
    total = C * R
    comps = [c for c in components(mask, C, R) if len(c) >= 2]
    count = sum(len(c) for c in comps)
    if count == 0:
        return "none", 0.0, None
    frac = count / total
    main = comps[0]
    rs = [k // C for k in main]
    cs = [k % C for k in main]
    r0, r1, c0, c1 = min(rs), max(rs), min(cs), max(cs)
    allr = [k // C for c in comps for k in c]
    allc = [k % C for c in comps for k in c]
    span_w = (max(allc) - min(allc) + 1) / C
    span_h = (max(allr) - min(allr) + 1) / R
    box = [round(c0 / C, 3), round(r0 / R, 3), round((c1 + 1) / C, 3), round((r1 + 1) / R, 3)]
    if frac >= 0.5 or (span_w >= 0.9 and span_h >= 0.9 and frac >= 1 / 3):
        return "cut", frac, None
    barea = (r1 - r0 + 1) * (c1 - c0 + 1)
    fill = len(main) / barea
    bw_px = (box[2] - box[0]) * W
    bh_px = (box[3] - box[1]) * H
    if fill >= 0.6 and barea / total >= 0.2:
        return "panel", frac, box
    if bw_px >= 2 * bh_px:
        return "band", frac, box
    return "local", frac, box


def baseline_window(pts, p):
    """The frames lo .. hi-1 within +-BASELINE_S of frame p, where a change's usual change is measured."""
    return bisect.bisect_left(pts, pts[p] - BASELINE_S), bisect.bisect_right(pts, pts[p] + BASELINE_S)


def usual_change(M, s, e, p):
    """Each cell's usual change from one frame to the next around a change over frames s..e with its
    peak at p: the median over +-BASELINE_S of the peak, outside the change and the frame either side."""
    pts, grid, n = M["pts"], M["grid"], M["cols"] * M["rows"]
    lo, hi = baseline_window(pts, p)
    idx = [k for k in range(max(1, lo), hi) if k < s - 1 or k > e + 1]
    return [statistics.median([grid[k][c] for k in idx]) if idx else 0.0 for c in range(n)]


# A cut is a change from one frame to the next that the motion around that frame does not make: moving things change a
# part of the picture over several frames running (a place changes as something arrives and again as it leaves), a
# cut changes it once. The spike rule (spike_frames) reads that on the whole frame, so a jump cut inside one framing,
# where only the person changes, is lost when anything else moves (a hand waving after it, a sway, another cut within
# a second). The same rule is read on the region that changes: a cell steps at frame i when its change into i is at
# least CELL_FLOOR, CELL_JUMP_X times its usual change and STEP_X times its change into each of the STEP_SIDE frames
# before and after i; a group of such cells counts when its summed change is SPIKE_NEIGHBOR_X times its summed change
# into each of those frames. Two frames each side, not one: a frame held once (a frame shown twice, an animation at
# half the frame rate, a hand that pauses) leaves the change into one neighbour near nothing, and the change after it
# carries two frames of motion (on a real clip's last frames, each shown twice, and on an effect animated at half the
# rate, every step stood out against one neighbour and none against two).
STEP_SIDE = 2
# A frame's change is a cut's when most of it happened in that frame alone: at least half of all the cells that changed
# at frame i (as every change is measured: changed_mask, in groups of two or more) step. Motion changes a place over
# several frames and steps only where an edge crosses a cell once, so where most of what changed at i is motion (a
# whip pan's first frames, a sheet starting to slide), the cells that stepped are not a cut, wherever in the picture
# the motion is. The region (the changed groups that hold a step) is where the change is. The share that steps,
# measured on real clips: a push-in 0.06, a hand waving with motion blur none, a caption block changing over a running
# shot held in the hand 0.35, a sheet starting to slide away as the screen behind it changes 0.40 (0.53 of its own
# region); the ten jump cuts found in a locked talking head 0.66 to 1.00. Drawn: a step inside a whip pan's blur 0.13
# (0.50 of its own region).
STEP_MOST = 0.5
# What the region finds is a jump cut inside one framing, the cut the whole picture's change dilutes, and nothing else:
# - A local change only (classify). A change of most of the picture, a band or a panel is read as before, on the whole
#   picture by the spike rule and scdet: when neither finds it, the whole picture did not change in that frame alone
#   (it changed a quarter as much in a frame either side, or a sixth as much as it usually does within a second), and
#   the part of it that stepped is not told by this measurement from motion running through it: drawn, a dimmed
#   screen that lights up in one frame as a sheet over it slides away steps over 0.74 of what changed (0.85 of the
#   frame), and is no cut. On the ten real test clips no change of most of the picture stepped in a frame the spike
#   rule and scdet left.
# - Of a jump cut's size (jump_sized: the share as it is written, so a change written as 0.10 of the frame is one).
# - Where the framing holds: at least STILL_LOCKED of the cells outside the region are pixel-still around it
#   (rest_still: their usual change under STILL_CELL, the scan's own measure of a locked picture; a flat wall reads
#   still even when the camera shakes). Over a moving picture a caption block that changes in one frame steps as a
#   person who jumps does (drawn: five lines over a picture shaking in the hand, all of what changed stepping, the rest
#   0.00 still, the colors 0.95 alike), and this measurement does not tell them apart; there the spike rule alone finds
#   jump cuts, as before. Around the ten jump cuts found in a locked talking head the rest measured 0.89 to 1.00 still.


def step_groups(M, base, i):
    """The cells that change at frame i alone (see STEP_SIDE), in connected groups of two or more, each with how many
    times its change into i is its largest change into the frames either side (None when those are all nothing);
    [] when frame i has fewer than STEP_SIDE frames on either side."""
    grid, C, R = M["grid"], M["cols"], M["rows"]
    if i - STEP_SIDE < 1 or i + STEP_SIDE >= len(grid):
        return []
    d, u = grid[i], base.at(i)
    side = [grid[j] for j in range(i - STEP_SIDE, i + STEP_SIDE + 1) if j != i]
    most = [max(col) for col in zip(*side)]
    step = [x >= CELL_FLOOR and x >= CELL_JUMP_X * b and x >= STEP_X * m for x, b, m in zip(d, u, most)]
    if not any(step):
        return []
    out = []
    for comp in components(step, C, R):
        if len(comp) < 2:
            continue
        here = sum(d[k] for k in comp)
        there = max(sum(s[k] for k in comp) for s in side)
        if here >= SPIKE_NEIGHBOR_X * there:
            out.append((comp, round(here / there, 1) if there else None))
    return out


def rest_still(base, i, region, n):
    """The share of the cells outside `region` (a set of cell indexes) whose usual change around frame i is under
    STILL_CELL: whether the rest of the picture holds (a locked framing) while the region changes."""
    u = base.at(i)
    rest = [k for k in range(n) if k not in region]
    return round(sum(1 for k in rest if u[k] < STILL_CELL) / len(rest), 2) if rest else 0.0


def cells_box(cells, C, R):
    """The box (shares of the frame) of a set of cell indexes."""
    rs = [k // C for k in cells]
    cs = [k % C for k in cells]
    return [round(min(cs) / C, 3), round(min(rs) / R, 3), round((max(cs) + 1) / C, 3), round((max(rs) + 1) / R, 3)]


def step_region(M, base, i):
    """At frame i, the step groups (step_groups) and the region they belong to: the cells that changed at i, as every
    change is measured (changed_mask), in the connected groups that hold a step; None when no group steps or less than
    STEP_MOST of all that changed at i does."""
    groups = step_groups(M, base, i)
    if not groups:
        return None
    C, R = M["cols"], M["rows"]
    cells = {k for comp, _ in groups for k in comp}
    comps = [comp for comp in components(changed_mask(M["grid"], i, usual_change(M, i, i, i)), C, R) if len(comp) >= 2]
    region = {k for comp in comps if cells.intersection(comp) for k in comp}
    if not region or len(cells & region) < STEP_MOST * sum(len(comp) for comp in comps):
        return None
    return groups, cells, region


def step_events(M, info, base, covered):
    """The jump cuts the spike rule and scdet do not find, read on the region that changes (see STEP_SIDE, STEP_MOST
    and what follows it): at each frame not in `covered`, the region of its step groups (step_region), when it is a
    local change of a jump cut's size (jump_sized) and the rest of the picture holds (`rest_still` at least
    STILL_LOCKED), as a local change for jump_cuts to test its colors. Each event's `one_frame`: the share of the
    picture that changed in that frame alone, the box of those cells, and the smallest of its groups' ratios
    (step_groups)."""
    pts, g, C, R = M["pts"], M["g"], M["cols"], M["rows"]
    n = C * R
    out = []
    for i in range(1, len(pts)):
        found = None if i in covered else step_region(M, base, i)
        if not found:
            continue
        groups, cells, region = found
        kind, frac, box = classify([k in region for k in range(n)], C, R, info["width"], info["height"])
        ev = {
            "t": round(pts[i], 3),
            "frame": i,
            "kind": kind,
            "onset": "abrupt",
            "span": [round(pts[i], 3), round(pts[i], 3)],
            "span_frames": [i, i],
            "peak_t": round(pts[i], 3),
            "peak_frame": i,
            "changed_fraction": round(frac, 2),
            "box": box,
            "found_by": ["step"],
            "scdet_score": None,
            "global_change": round(g[i], 4),
        }
        if not jump_sized(ev):
            continue
        ev["rest_still"] = rest_still(base, i, region, n)
        if ev["rest_still"] < STILL_LOCKED:
            continue
        xs = [x for _, x in groups if x is not None]
        x = min(xs) if xs else None
        ev["one_frame"] = {"share": round(len(cells) / n, 2), "box": cells_box(cells, C, R), "x": x}
        out.append(ev)
    return out


def find_events(M, info):
    pts, g, grid, C, R = M["pts"], M["g"], M["grid"], M["cols"], M["rows"]
    N = len(pts)
    spikes = set(spike_frames(pts, g))
    cand = {}
    for i in spikes:
        cand.setdefault(i, set()).add("spike")
    scd_score = {}
    for t, s in M["scdet"]:
        i = min(range(N), key=lambda k: abs(pts[k] - t))
        cand.setdefault(i, set()).add("scdet")
        scd_score[i] = max(scd_score.get(i, 0), s)
    base = Baseline(pts, grid, C * R)
    evs = []
    for i in sorted(cand):
        # peak of the global change near the candidate, then the span where it stays high
        lo, hi = max(1, i - 3), min(N - 1, i + 3)
        p = i if "spike" in cand[i] else max(range(lo, hi + 1), key=lambda k: g[k])
        lvl = max(SPIKE_FLOOR, g[p] / 4)
        s = p
        while s - 1 >= 1 and g[s - 1] >= lvl and p - s < 12:
            s -= 1
        e = p
        while e + 1 < N and g[e + 1] >= lvl and e - p < 12:
            e += 1
        evs.append({"s": s, "e": e, "p": p, "by": set(cand[i]), "scd": scd_score.get(i)})
    # merge overlapping spans
    merged = []
    for ev in sorted(evs, key=lambda x: x["s"]):
        if merged and ev["s"] <= merged[-1]["e"] + 1:
            m = merged[-1]
            m["e"] = max(m["e"], ev["e"])
            m["by"] |= ev["by"]
            if g[ev["p"]] > g[m["p"]]:
                m["p"] = ev["p"]
            m["scd"] = max([x for x in (m["scd"], ev["scd"]) if x is not None], default=None)
        else:
            merged.append(ev)
    out = []
    for ev in merged:
        s, e, p = ev["s"], ev["e"], ev["p"]
        mask = [False] * (C * R)
        bl = usual_change(M, s, e, p)
        for k in range(s, e + 1):
            mask = [a or b for a, b in zip(mask, changed_mask(grid, k, bl))]
        kind, frac, box = classify(mask, C, R, info["width"], info["height"])
        if kind == "none":
            kind = "cut" if g[p] >= 0.05 else "local"  # change too diffuse to localize
        abrupt = e == s
        out.append(
            {
                "t": round(pts[s], 3),
                "frame": s,
                "kind": kind,
                "onset": "abrupt" if abrupt else "gradual",
                "span": [round(pts[s], 3), round(pts[e], 3)],
                "span_frames": [s, e],
                "peak_t": round(pts[p], 3),
                "peak_frame": p,
                "changed_fraction": round(frac, 2),
                "box": box,
                "found_by": sorted(ev["by"]),
                "scdet_score": ev["scd"],
                "global_change": round(g[p], 4),
            }
        )
    covered = {k for ev in out for k in range(ev["span_frames"][0] - 1, ev["span_frames"][1] + 2)}
    out = sorted(out + step_events(M, info, base, covered), key=lambda ev: ev["frame"])
    for k, ev in enumerate(out, 1):
        ev["id"] = f"E{k}"
    return out, base


# A jump cut inside one framing: the camera and background hold while the person jumps to a new pose in
# one frame, so the change is local. It is a cut when the change is abrupt, covers at least a tenth of
# the frame (a person, not a sticker or a word), and the colors in its box are nearly the same before and
# after (the same person, clothes and light, rearranged). A graphic, picture or caption that pops on
# brings colors that were not there. On the test videos the jump cuts measured 0.19-0.43 of the frame and
# 0.93-0.96 alike; the graphics that popped on, 0.02-0.06 and 0.62-0.81. (A candidate found by the region that changes
# in one frame alone, step_events, also needs the rest of the picture to hold: see what follows STEP_MOST.)
JUMP_MIN_FRAC = 0.10
JUMP_SAME_COLORS = 0.90  # overlap of 64-bin color histograms (4 levels per channel) across the change


def color_overlap(a, b):
    """How alike the colors of two RGB frames are: the overlap of their 64-bin histograms, 0 to 1."""
    ha, hb = [0] * 64, [0] * 64
    for buf, h in ((a, ha), (b, hb)):
        for i in range(0, len(buf) - 2, 3):
            h[(buf[i] >> 6) * 16 + (buf[i + 1] >> 6) * 4 + (buf[i + 2] >> 6)] += 1
    return sum(min(x, y) for x, y in zip(ha, hb)) / max(1, sum(ha))


def jump_sized(ev):
    """Whether a change is a jump cut's candidate by its shape and size (see JUMP_MIN_FRAC): a local change in one
    frame, with a box, of a tenth of the frame or more (its `changed_fraction`, to two places, as it is written)."""
    shape = ev["kind"] == "local" and ev["onset"] == "abrupt" and bool(ev["box"])
    return shape and ev["changed_fraction"] >= JUMP_MIN_FRAC


def jump_cuts(video, info, events, tmp):
    """Turn each local change that is a jump cut inside one framing (see JUMP_MIN_FRAC) into a cut, with
    `jump_cut` = how alike the colors in its box stayed; it keeps its box."""
    for ev in [ev for ev in events if jump_sized(ev)]:
        p = ev["peak_frame"]
        F = decode_rgb(video, [p - 1, p], _box_px(ev["box"], info["width"], info["height"]), 64, 64, tmp)
        if not F:
            continue
        same = color_overlap(F[p - 1], F[p])
        if same >= JUMP_SAME_COLORS:
            ev["kind"] = "cut"
            ev["jump_cut"] = {"same_colors": round(same, 2)}


BETWEEN_LUMA = 4  # mean luma levels (0-255) that count as darker or lighter
BETWEEN_TINT = 6  # change of mean V-U (0-255 chroma) that counts as warmer or cooler
BETWEEN_MIX = 0.25  # a frame within this share of the change from a mix of its neighbors is a mix


def short_change(ev):
    """A change that takes two or three frames, with a frame before it (between_frames measures it)."""
    return 1 <= ev["span_frames"][1] - ev["span_frames"][0] <= 2 and ev["span_frames"][0] >= 1


def inside_frames(video, info, events, tmp):
    """The frames of each change that between_frames or name_changes measures (one of two or three
    frames, or a gradual whole-picture change), with the frame before and the frame after it, on a 32x32
    color view: one decode for both."""
    fr = {
        k
        for ev in events
        if short_change(ev) or (ev["kind"] == "cut" and ev["onset"] == "gradual")
        for k in range(ev["span_frames"][0] - 1, ev["span_frames"][1] + 1)
    }
    return decode_rgb(video, fr, (0, 0, even(info["width"]), even(info["height"])), 32, 32, tmp) if fr else None


def between_frames(M, events, F):
    """The one or two frames inside a change that takes two or three frames (a flash, a dip, a tinted
    or blended frame between two pictures): each one's mean brightness and tint against the frame
    before the change and the frame after it, measured, and whether it is a mix of those two
    (a dissolve step) or not (F = inside_frames). Written onto each such event as `between`."""
    means = M.get("means") or []
    want = [ev for ev in events if short_change(ev)]
    if not want or len(means) != len(M["pts"]):
        return
    fr = sorted({k for ev in want for k in range(ev["span_frames"][0] - 1, ev["span_frames"][1] + 1)})
    if any(means[k] is None for k in fr):
        return
    for ev in want:
        s, e = ev["span_frames"]
        b, a = s - 1, e
        rows = []
        for k in range(s, e):
            yb, yk, ya = means[b][0], means[k][0], means[a][0]
            row = {
                "t": round(M["pts"][k], 3),
                "frame": k,
                "luma": [round(yb), round(yk), round(ya)],
                "vs_before": "darker" if yk <= yb - BETWEEN_LUMA else "lighter" if yk >= yb + BETWEEN_LUMA else "same",
                "vs_after": "darker" if yk <= ya - BETWEEN_LUMA else "lighter" if yk >= ya + BETWEEN_LUMA else "same",
            }
            if len(means[k]) >= 3:
                tb, tk = means[b][2] - means[b][1], means[k][2] - means[k][1]
                row["tint_vs_before"] = (
                    "warmer" if tk - tb >= BETWEEN_TINT else "cooler" if tb - tk >= BETWEEN_TINT else "same"
                )
            res = mix_residual(F[b], F[k], F[a]) if F and all(x in F for x in (b, k, a)) else None
            if res is not None:
                row["mix_of_neighbors"] = res <= BETWEEN_MIX
                row["mix_residual"] = round(res, 2)
            rows.append(row)
        ev["between"] = rows


def mix_residual(pb, pk, pa):
    """How far frame pk is from the best blend of frames pb and pa (RGB bytes), as a share of the change
    from pb to pa; None when pb and pa are the same."""
    dd = sum((x - y) ** 2 for x, y in zip(pa, pb))
    if not dd:
        return None
    al = min(1.0, max(0.0, sum((z - y) * (x - y) for x, y, z in zip(pa, pb, pk)) / dd))
    res = sum((z - (1 - al) * y - al * x) ** 2 for x, y, z in zip(pa, pb, pk))
    return (res / dd) ** 0.5


def between_line(r):
    """One measured sentence about a frame inside a change, for the summary."""
    yb, yk, ya = r["luma"]

    def than(v):
        return "as bright as" if v == "same" else v + " than"

    shape = (
        "darker than both neighbors (a dip)"
        if r["vs_before"] == r["vs_after"] == "darker"
        else "lighter than both neighbors (a flash)"
        if r["vs_before"] == r["vs_after"] == "lighter"
        else f"{than(r['vs_before'])} the frame before, {than(r['vs_after'])} the frame after"
    )
    out = f"frame {fmt_t(r['t'])} s #{r['frame']} is {shape}: mean luma {yb} -> {yk} -> {ya}"
    if r.get("tint_vs_before") and r["tint_vs_before"] != "same":
        out += f"; {r['tint_vs_before']} than the frame before"
    if "mix_of_neighbors" in r:
        out += (
            "; a mix of the frames either side (a dissolve step)"
            if r["mix_of_neighbors"]
            else "; not a mix of the frames either side"
        )
    return out


# A flash or dip over one framing (a camera flash, a flash effect) turns the whole picture lighter or
# darker for a frame or two and the framing comes back; a fade through a white or black frame leaves for
# another picture. They are told apart by the change from the frame before to the frame after, measured
# cell by cell as scan measures any change (CELL_FLOOR, CELL_JUMP_X against each cell's usual change,
# here over as many frames: in two or three frames a moving camera or subject moves two or three times
# as far as in one) and classified as any change is (classify): a whole-picture change is another
# picture, so a fade; anything less is the same framing, so a flash. On the example videos the two
# flashes over one framing measured 0.00 and 0.01 of the picture changed; on drawn test clips a flash
# over a picture that changes everywhere every frame 0.00, a white frame between two pictures 0.99 and
# 1.00, and a jump inside one framing through a white frame 0.14 (local: a flash).
FLASHES = ("flash", "dip")  # the kinds a whole-picture change over one framing takes (name_changes)
# A part of the picture that changed under a flash keeps its box and is marked POSSIBLE JUMP CUT
# (scan.jump_sheets), since the frames that would show whether it moved or jumped are the flash's own;
# but only when it would have stood out as a change on its own: its cells' change, spread over the
# whole picture, reaches the smallest whole-picture change taken as a one-frame cut (SPIKE_FLOOR). On
# the example videos the one part that changed under a flash (a chandelier's lights, 2 cells) came to
# 0.0006; on the drawn jump through a white frame (a test pattern 50 px across and 40 down) to 0.026.
FLASH_PART_MIN = SPIKE_FLOOR
# A fade takes the picture through one level (white, black or a single color): a frame of the change,
# or the frame just before or after it, whose luma spreads (standard deviation, on the 32x32 view)
# over at most this many of 255 levels. On the example videos the filmed frames outside the fade spread
# over 44 levels and more, the two frames at the fade through white over 7.8 and 11.6; the drawn test
# pictures with the least contrast spread over 14.5 and more.
FADE_FLAT = 12


def flash_shape(rows):
    """'flash' when every frame inside a change (its `between` rows) is lighter than both the frame
    before and the frame after the change, 'dip' when every one is darker than both, else None."""
    for shape, word in (("flash", "lighter"), ("dip", "darker")):
        if rows and all(r["vs_before"] == r["vs_after"] == word for r in rows):
            return shape
    return None


def cell_frames(video, frames, C, R, tmp):
    """Chosen frames as scan's change grid sees them: scaled (area) to C*8 x R*8, gray 0-65535."""
    fr = sorted(set(frames))
    script = os.path.join(tmp, "cells_x.txt")
    write_text(script, select_graph(fr) + f",scale={C * 8}:{R * 8}:flags=area{EXACT},format=gray16le[o]")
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
            "-/filter_complex",
            script,
            "-map",
            "[o]",
            "-fps_mode",
            "passthrough",
            "-f",
            "rawvideo",
            "-pix_fmt",
            "gray16le",
            "-",
        ]
    )
    n = C * 8 * R * 8
    raw = r.stdout[: len(r.stdout) // 2 * 2]
    vals = struct.unpack("<%dH" % (len(raw) // 2), raw)
    got = [vals[i * n : (i + 1) * n] for i in range(len(vals) // n)]
    # the exit status is not needed: a decode that failed or stopped early gives fewer frames than asked
    return dict(zip(fr, got)) if len(got) == len(fr) else None


def cell_change(fa, fb, C):
    """Each cell's mean absolute difference between two cell_frames frames, 0 to 1, as in the grid."""
    out = [0] * (len(fa) // 64)
    w = C * 8
    for k, (x, y) in enumerate(zip(fa, fb)):
        out[(k // w // 8) * C + (k % w) // 8] += abs(x - y)
    return [v / (64 * 65535) for v in out]


def across_window(pts, ev):
    """The frames whose cell_frames usual_change_across needs for a change: its baseline window, and the
    frame before and the frame after the change."""
    s, e = ev["span_frames"]
    lo, hi = baseline_window(pts, ev["peak_frame"])
    return set(range(max(0, lo - 1), hi)) | {s - 1, e}


def usual_change_across(M, G, s, e, p):
    """Each cell's usual change over as many frames as a change over frames s..e takes (from frame s-1
    to frame e), around its peak p: the median over +-BASELINE_S of the peak of the change from a frame
    to the frame as many frames on, outside the change and the frame either side (G = cell_frames). Over
    one frame this is usual_change."""
    pts, C, d = M["pts"], M["cols"], e - s + 1
    lo, hi = baseline_window(pts, p)
    rows = [cell_change(G[a], G[a + d], C) for a in range(max(0, lo - 1), hi - d) if a + d <= s - 2 or a >= e + 1]
    return [statistics.median([r[c] for r in rows]) if rows else 0.0 for c in range(C * M["rows"])]


def name_changes(video, info, M, events, F, tmp):
    """What each whole-picture change is. A gradual one whose frames inside are all lighter than the
    frames either side (or all darker), across which less than the whole picture changed (see FLASHES),
    is a flash (or dip) over one framing: its kind becomes "flash" (or "dip"), it starts no shot, and its
    `box` is the part that changed across it (None when none stands out: FLASH_PART_MIN). For each such change,
    `changed_across` = the share of the picture that changed from the frame before it to the frame after
    it. Every other whole-picture change starts a shot and gets `transition`: "cut" (in one frame, or
    gradually: blur, a whip or a punch-in), "fade" (through a frame of one level, listed as `flat_frames`,
    or through a frame lighter or darker than both pictures) or "dissolve" (each frame inside it a mix of
    the frames either side; `mix_residual_max` = the largest residual). F = inside_frames."""
    C, R = M["cols"], M["rows"]
    means = M.get("means") or []
    shots = [ev for ev in events if ev["kind"] == "cut"]
    for ev in shots:
        ev["transition"] = "cut"
    flashy = [ev for ev in shots if ev["onset"] == "gradual" and flash_shape(ev.get("between"))]
    need = set().union(*[across_window(M["pts"], ev) for ev in flashy])
    G = cell_frames(video, need, C, R, tmp) if need else None
    for ev in flashy if G else []:
        s, e = ev["span_frames"]
        d = cell_change(G[s - 1], G[e], C)
        u = usual_change_across(M, G, s, e, ev["peak_frame"])
        mask = [x >= CELL_FLOOR and x >= CELL_JUMP_X * b for x, b in zip(d, u)]
        kind, frac, box = classify(mask, C, R, info["width"], info["height"])
        ev["changed_across"] = round(frac, 2)
        if kind != "cut":  # the same framing came back
            part = sum(d[k] for comp in components(mask, C, R) if len(comp) >= 2 for k in comp) / len(d)
            ev["kind"] = flash_shape(ev["between"])
            ev["box"] = box if part >= FLASH_PART_MIN else None
            del ev["transition"]
    grad = [ev for ev in shots if ev["kind"] == "cut" and ev["onset"] == "gradual"]
    for ev in grad if F else []:
        s, e = ev["span_frames"]
        flat = []
        for k in range(s - 1, e + 1):
            p = F[k]
            y = [0.299 * p[i] + 0.587 * p[i + 1] + 0.114 * p[i + 2] for i in range(0, len(p), 3)]
            spread = statistics.pstdev(y)
            if spread <= FADE_FLAT:
                row = {"t": round(M["pts"][k], 3), "frame": k, "spread": round(spread, 1)}
                if len(means) == len(M["pts"]) and means[k] is not None:
                    row["luma"] = round(means[k][0])
                flat.append(row)
        res = [mix_residual(F[s - 1], F[k], F[e]) for k in range(s, e)]
        if flat or any(r["vs_before"] == r["vs_after"] != "same" for r in ev.get("between", [])):
            ev["transition"] = "fade"
            if flat:
                ev["flat_frames"] = flat
        elif res and None not in res and max(res) <= BETWEEN_MIX:
            ev["transition"] = "dissolve"
            ev["mix_residual_max"] = round(max(res), 2)
    for ev in grad:
        if ev.get("transition") == "cut":
            switch_frame(M, ev)


def switch_frame(M, ev):
    """Where the picture switches inside a gradual change named a cut (a whip pan's blur, a push or a zoom blur with a
    cut in it): the frame whose whole-picture change (`g`) is at least STEP_X times the change into each of the
    STEP_SIDE frames before and after it, when exactly one frame of the change does so. The change then happens there:
    its `t` and `frame` move to that frame (the frames of the change before it belong to the shot before), and `switch`
    holds the frame, its time and that ratio (`x`). Otherwise `switch` is None and `switch_steps` lists the frames that
    stepped (none, or more than one: the switch is not measured)."""
    pts, g = M["pts"], M["g"]
    s, e = ev["span_frames"]
    hits = []
    for p in range(s, e + 1):
        near = max((g[j] for j in range(max(1, p - STEP_SIDE), min(len(g), p + STEP_SIDE + 1)) if j != p), default=0.0)
        if g[p] >= STEP_X * near:
            hits.append((p, round(g[p] / near, 1) if near else None))
    if len(hits) == 1:
        p, x = hits[0]
        ev["switch"] = {"frame": p, "t": round(pts[p], 3), "x": x}
        ev["frame"], ev["t"] = p, round(pts[p], 3)
    else:
        ev["switch"] = None
        ev["switch_steps"] = [p for p, _ in hits]


def picture_change_frames(events):
    """The first frame of every whole-picture change: each shot change, and each flash or dip, which
    starts no shot but changes the picture behind a caption as a cut does (the `text` command's cuts)."""
    return sorted(ev["frame"] for ev in events if ev["kind"] in ("cut",) + FLASHES)


def flat_line(r):
    """One measured sentence about a frame of one level in a fade, for the summary."""
    luma = f", mean luma {r['luma']}" if "luma" in r else ""
    return (
        f"frame {fmt_t(r['t'])} s #{r['frame']} is nearly one level all over (luma spread {r['spread']} of 255{luma})"
    )


def still_share(grid, frames):
    n = len(grid[0])
    meds = [statistics.median([grid[i][c] for i in frames]) for c in range(n)]
    return round(sum(1 for m in meds if m < STILL_CELL) / n, 2)


def still_of_shot(M, a, b):
    """Share of the picture whose pixels stay still through the shot (whole shot, and per
    1-second block). A locked camera leaves its background holding, so a large share is still; a
    handheld or moving camera changes every part of the picture every frame, so almost none is; what
    held is the agent's to read."""
    pts, grid = M["pts"], M["grid"]
    fr = list(range(max(1, a), b + 1))
    if len(fr) < 4:
        return {"still_share": None, "still_per_s": []}
    blocks, k = [], 0
    while k < len(fr):
        j = k
        while j + 1 < len(fr) and pts[fr[j + 1]] - pts[fr[k]] < 1.0:
            j += 1
        if j - k + 1 >= 4:
            blocks.append(still_share(grid, fr[k : j + 1]))
        k = j + 1
    return {"still_share": still_share(grid, fr), "still_per_s": blocks}


def text_regions(M, events, base, info):
    """Cells that keep changing on their own (not during cuts) -> likely caption / text bands."""
    pts, grid, C, R = M["pts"], M["grid"], M["cols"], M["rows"]
    skip = set()
    for ev in events:
        if ev["kind"] in ("cut", "panel") + FLASHES:
            a, b = ev["span_frames"]
            skip.update(range(a - 1, b + 2))
    counts = [0] * (C * R)
    hits = []
    for i in range(1, len(pts)):
        if i in skip:
            continue
        m = changed_mask(grid, i, base.at(i))
        if sum(m) > 0.5 * C * R:
            continue
        # text swaps are one-frame steps per cell; motion changes a cell over several frames
        prv = grid[i - 1]
        nxt = grid[i + 1] if i + 1 < len(grid) else [0.0] * len(m)
        m = [v and grid[i][c] >= 2 * max(prv[c], nxt[c]) for c, v in enumerate(m)]
        hits.append((i, m))
        for c, v in enumerate(m):
            if v:
                counts[c] += 1
    top = max(counts) if counts else 0
    if top < 3:
        return []
    keep = [x >= max(3, 0.3 * top) for x in counts]
    regs = []
    for comp in components(keep, C, R):
        if len(comp) < 2:
            continue
        rs = [k // C for k in comp]
        cs = [k % C for k in comp]
        r0, r1, c0, c1 = min(rs), max(rs), min(cs), max(cs)
        # the core holds the most frequent changes; text reaches further out (long lines, words
        # at the line ends change less often), so widen along the core's rows to every cell that
        # stepped there repeatedly
        weak = max(2, 0.1 * top)
        while c0 > 0 and any(counts[r * C + c0 - 1] >= weak for r in range(r0, r1 + 1)):
            c0 -= 1
        while c1 < C - 1 and any(counts[r * C + c1 + 1] >= weak for r in range(r0, r1 + 1)):
            c1 += 1
        cells = {r * C + c for r in range(r0, r1 + 1) for c in range(c0, c1 + 1)} & {
            k for k in range(C * R) if counts[k]
        }
        frames = [i for i, m in hits if any(m[c] for c in cells)]
        # count change moments (consecutive frames = one moment)
        moments = sum(1 for k, i in enumerate(frames) if k == 0 or i - frames[k - 1] > 1)
        mx = 0.5 / C
        my = 1.0 / R  # a text row's top or bottom often sits in a cell that rarely steps
        box = [max(0.0, c0 / C - mx), max(0.0, r0 / R - my), min(1.0, (c1 + 1) / C + mx), min(1.0, (r1 + 1) / R + my)]
        w_px = (box[2] - box[0]) * info["width"]
        h_px = (box[3] - box[1]) * info["height"]
        if abs((box[0] + box[2]) / 2 - 0.5) < 0.1:
            # centered text: its longest line can reach far wider than its usual words
            box[0], box[2] = 0.02, 0.98
            w_px = 0.96 * info["width"]
        starts = [i for k, i in enumerate(frames) if k == 0 or i - frames[k - 1] > 1]
        regs.append(
            {
                "box": [round(x, 2) for x in box],
                "change_moments": moments,
                "shape": "band" if w_px >= 2 * h_px else "block",
                "_steps": starts,
            }
        )
    regs.sort(key=lambda r: -r["change_moments"])
    seen_boxes, uniq = set(), []
    for r in regs:
        if tuple(r["box"]) not in seen_boxes:
            seen_boxes.add(tuple(r["box"]))
            uniq.append(r)
    regs = uniq
    for k, r in enumerate(regs[:4], 1):
        r["id"] = f"R{k}"
    return regs[:4]


def region_settles(video, info, regs, N):
    """How text-like a suggested region is: at each of its change moments, the share of the pixels that
    changed which then hold to within compression noise for the next three frames. Drawn text swaps in
    and then sits still; a moving person or object keeps changing. Median over the moments."""
    W, H = info["width"], info["height"]
    for r_ in regs:
        steps = r_.pop("_steps", [])
        cx, cy, cw, ch = _box_px(r_["box"], W, H)
        ow = even(min(160, cw))
        oh = max(4, round(ow * ch / cw / 2) * 2)
        n = ow * oh
        rr = run(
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
                f"crop={cw}:{ch}:{cx}:{cy},scale={ow}:{oh}:flags=area{EXACT},format=gray,tblend=all_mode=difference",
                "-fps_mode",
                "passthrough",
                "-f",
                "rawvideo",
                "-",
            ]
        )
        raw = rr.stdout
        difs = [b""] + [raw[i : i + n] for i in range(0, len(raw) - n + 1, n)]
        # the exit status is not needed: a failed decode gives the wrong frame count, and the region is
        # then left without a "settles" value
        if len(difs) != N or not steps:
            continue
        tc = above(24)
        tm = above(EXACT_T)
        vals = []
        for i in steps:
            if i + 3 >= N:
                continue
            C_ = int.from_bytes(difs[i].translate(tc), "big")
            if not C_:
                continue
            later = 0
            for k in (1, 2, 3):
                later |= int.from_bytes(difs[i + k].translate(tm), "big")
            vals.append(_pc(C_ & ~later) / _pc(C_))
        if vals:
            r_["settles"] = round(statistics.median(vals), 2)
    regs.sort(key=lambda r_: -(r_.get("settles", 0.5)))
    for k, r_ in enumerate(regs, 1):
        r_["id"] = f"R{k}"
    return regs


FIX_W = 360  # analysis width for finding layers that hold while the picture moves
FIX_MOVING = 0.85  # a 1 s block counts when this share of the picture changes in it (camera move or cut)
FIX_HELD = 0.75  # a pixel is part of a fixed layer when it holds in this share of such blocks


def fixed_layers(video, info, pts, tmp):
    """Layers that never change while the picture behind them moves: a caption, title, logo or
    watermark that stays up. Such a layer never steps, so text_regions cannot find it. A drawn layer
    sits on top of the picture, so its stroke pixels hold to within compression noise while the
    camera moves or the shot cuts; filmed things do not. Only 1 s blocks where nearly the whole
    picture changes (camera move, cut) separate the two; a locked shot says nothing."""
    W, H = info["width"], info["height"]
    aw = even(min(FIX_W, W))
    ah = max(8, round(aw * H / W / 2) * 2)
    n_px = aw * ah
    dpath, gpath = os.path.join(tmp, "fix_d.raw"), os.path.join(tmp, "fix_g.raw")
    fc = f"[0:v]scale={aw}:{ah}:flags=area{EXACT},format=gray,split[g][t];[t]tblend=all_mode=difference[d]"
    r = run(
        [
            "ffmpeg",
            "-hide_banner",
            "-nostdin",
            "-y",
            "-loglevel",
            "error",
            "-i",
            video,
            "-an",
            "-filter_complex",
            fc,
            "-map",
            "[d]",
            "-fps_mode",
            "passthrough",
            "-f",
            "rawvideo",
            dpath,
            "-map",
            "[g]",
            "-fps_mode",
            "passthrough",
            "-f",
            "rawvideo",
            gpath,
        ]
    )
    if r.returncode != 0:
        return {"blocks_used": 0, "layers": [], "note": "decode failed"}
    tab = above(HOLD_T)  # moved: a layer does not
    tabm = above(EXACT_T)  # changed at all: the picture moves
    ALL = int.from_bytes(b"\x01" * n_px, "big")
    blocks, cur, curm, t0 = [], 0, 0, 0.0
    with open(dpath, "rb") as f:
        k = 0
        while True:
            buf = f.read(n_px)
            if len(buf) < n_px:
                break
            k += 1  # diff k = change into frame k
            if k >= len(pts):
                break
            cur |= int.from_bytes(buf.translate(tab), "big")
            curm |= int.from_bytes(buf.translate(tabm), "big")
            if pts[k] - t0 >= 1.0 or k == len(pts) - 1:
                blocks.append((t0, pts[k], cur, curm))
                cur, curm, t0 = 0, 0, pts[k]
    moving = [(a_, b_, m) for a_, b_, m, mm in blocks if _pc(mm) >= FIX_MOVING * n_px]
    res = {"blocks_used": len(moving), "blocks": len(blocks), "layers": []}
    # the seconds the test does not cover, joined where they touch: those where too much of the picture
    # held (a caption held there cannot be told from the picture that held with it), or every second when
    # fewer than two blocks moved (the test does not run); the last block ends with the video, not with the
    # start of its last frame. The summary names them
    runs = len(moving) >= 2
    untested = []
    for k, (a_, b_, _, mm) in enumerate(blocks):
        if runs and _pc(mm) >= FIX_MOVING * n_px:
            continue
        if k == len(blocks) - 1:
            b_ = info["duration_video_s"]
        if untested and untested[-1][1] == a_:
            untested[-1][1] = b_
        else:
            untested.append([a_, b_])
    if untested:
        res["untested"] = [[round(a_, 3), round(b_, 3)] for a_, b_ in untested]
    if not runs:
        res["note"] = (
            f"{len(moving)} of {len(blocks)} one-second blocks had a moving picture to test against, and the "
            f"test needs two"
        )
        return res
    counts = bytearray(n_px)
    for _, _, m in moving:
        held = (ALL & ~m).to_bytes(n_px, "big")
        counts = bytearray(a_ + b_ for a_, b_ in zip(counts, held))
    need = math.ceil(FIX_HELD * len(moving))
    cand = [k for k in range(n_px) if counts[k] >= need]
    if not cand:
        return res
    # keep candidates on drawn strokes: 3x3 gray range >= 40 in a frame from the middle
    gsz = os.path.getsize(gpath) // n_px
    with open(gpath, "rb") as f:
        f.seek((gsz // 2) * n_px)
        g = f.read(n_px)
    cell = 8
    gc, gr = math.ceil(aw / cell), math.ceil(ah / cell)
    cnt = [0] * (gc * gr)
    for k in cand:
        y, x = divmod(k, aw)
        if 0 < y < ah - 1 and 0 < x < aw - 1:
            nb = [g[k + dy * aw + dx] for dy in (-1, 0, 1) for dx in (-1, 0, 1)]
            if max(nb) - min(nb) >= 40:
                cnt[(y // cell) * gc + x // cell] += 1
    mask = [c >= 3 for c in cnt]
    parts = []
    for comp in components(mask, gc, gr):
        rs = [q // gc for q in comp]
        cs = [q % gc for q in comp]
        parts.append(
            [
                min(cs) * cell / aw,
                min(rs) * cell / ah,
                min(1.0, (max(cs) + 1) * cell / aw),
                min(1.0, (max(rs) + 1) * cell / ah),
                sum(cnt[q] for q in comp),
            ]
        )
    # pieces of one line of text (words, thin letters) sit on the same rows: join pieces whose
    # rows overlap and that lie within a fifth of the frame width of each other, and stacked lines
    merged = True
    while merged:
        merged = False
        for i in range(len(parts)):
            for j in range(i + 1, len(parts)):
                a_, b_ = parts[i], parts[j]
                ov = min(a_[3], b_[3]) - max(a_[1], b_[1])
                gap = max(a_[0], b_[0]) - min(a_[2], b_[2])
                vgap = max(a_[1], b_[1]) - min(a_[3], b_[3])
                same_line = ov > 0.5 * min(a_[3] - a_[1], b_[3] - b_[1]) and gap < 0.2
                next_line = vgap < max(a_[3] - a_[1], b_[3] - b_[1]) and gap < 0  # stacked lines
                if same_line or next_line:
                    parts[i] = [
                        min(a_[0], b_[0]),
                        min(a_[1], b_[1]),
                        max(a_[2], b_[2]),
                        max(a_[3], b_[3]),
                        a_[4] + b_[4],
                    ]
                    del parts[j]
                    merged = True
                    break
            if merged:
                break
    for x0, y0, x1, y1, px in parts:
        if px < 40:
            continue
        mx, my = 0.02, 0.01
        box = [
            round(max(0.0, x0 - mx), 2),
            round(max(0.0, y0 - my), 2),
            round(min(1.0, x1 + mx), 2),
            round(min(1.0, y1 + my), 2),
        ]
        res["layers"].append({"box": box, "stroke_px": px})
    res["layers"].sort(key=lambda L_: -L_["stroke_px"])
    res["layers"] = res["layers"][:4]
    for k, L_ in enumerate(res["layers"], 1):
        L_["id"] = f"F{k}"
    return res
