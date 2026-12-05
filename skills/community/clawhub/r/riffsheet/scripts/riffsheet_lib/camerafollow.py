"""`camera`: the camera of each shot and the framing at each shot change, over the whole video or a window of it,
measured on what the agent leaves in as its background.

The camera is the background's motion. Which part of a picture is background, and which is a drawn layer (captions, a
mark, an app's bars) or another pane, is recognition, the agent's: it leaves out what is not background, each box for
the whole run or a stretch of it. The picture left is fitted from each frame to the next as the scan fits the whole
picture (camera.motion, camera.shot_camera), and at each shot change the frame after against the frame before
(framing.framing), with the same boxes left out; a shot or a shot change where no box is active is measured as the
scan measures it. Each shot and each shot change comes back in the scan's words and values, under an id of its own
(camera:NAME:S2, camera:NAME:cut:3). One evidence sheet shows each shot's first and last frames (and its moves'
starts and ends) with the boxes shaded and a mark where the path places each of 25 points of the shot's first frame:
where the path follows the background, the marks stay on the same things in it; and, at each shot change that lines
anything up, the frames either side with a mark on each block in place, or for a crop where the tighter frame's 25
points lie in the wider one.
"""

import math
import os
import re
import shutil
import statistics

from . import camera as C
from .camfit import decode
from .campath import placed
from .framing import _or, framing, framing_words, in_place_shown
from .media import extract_cells
from .scandir import claim_name, frames_between, load_dir, parse_box, record_followup, scratch_dir
from .sheets import cell_dims, compose, page_times, report_images
from .track import CELL_LONG, _even
from .util import die, fmt_t, write_json

SHEET_FRAMES = 10  # a shot's frames on the evidence sheet at most when the run holds one shot ...
SHEET_FRAMES_EACH = 4  # ... and each shot's when it holds several: its first and last, its moves' starts and ends
MARKS = (0.1, 0.3, 0.5, 0.7, 0.9)  # the marked points of a shot's first frame: a 5 x 5 grid at these shares


def leave_out(s):
    """A --leave-out argument: a box x0,y0,x1,y1, with @S-E for the frames from S up to E s (covers())."""
    box, _, when = s.partition("@")
    out = {"box": parse_box(box, "--leave-out"), "from": None, "to": None}
    if when:
        try:
            t0, t1 = (float(x) for x in when.split("-"))
        except ValueError:
            t0 = t1 = -1.0
        if not 0 <= t0 < t1:
            die(f"--leave-out {s}: the time after @ must be S-E in seconds, S earlier than E (e.g. @0.5-2.0)")
        out["from"], out["to"] = t0, t1
    return out


def covers(b, t):
    """Whether a box left out covers the frame at time t: all the run, or the frames whose times, as the scan prints
    them (to the thousandth), lie from S up to E, not at E: a shot's span `A–B s` (in SHOTS, and on a `camera` line,
    from its first frame measured), and a split layout's, hold the frames from A up to the next shot's first frame at
    B, so the span given as @A-B covers those frames exactly."""
    return b["from"] is None or b["from"] <= round(t, 3) < b["to"]


def masks(sizes, boxes, times):
    """What to leave out of each frame: mask(i) is None when no box covers times[i], else the union of the boxes
    that do, as the pixel rectangles covering them at each of `sizes` (bytes by size, 1 = left out). Also which
    boxes are active at each frame."""
    active = [tuple(k for k, b in enumerate(boxes) if covers(b, t)) for t in times]
    made = {}

    def make(act):
        out = []
        for w, h in sizes:
            m = bytearray(w * h)
            for k in act:
                b = boxes[k]["box"]
                x0, y0 = int(math.floor(b[0] * w)), int(math.floor(b[1] * h))
                x1, y1 = min(w, int(math.ceil(b[2] * w))), min(h, int(math.ceil(b[3] * h)))
                for y in range(y0, y1):
                    m[y * w + x0 : y * w + x1] = b"\x01" * (x1 - x0)
            out.append(bytes(m))
        return out

    def mask(i):
        act = active[i]
        if not act:
            return None
        if act not in made:
            made[act] = make(act)
        return made[act]

    return mask, active


def shot_change_ids(events):
    """{frame: id} for each shot change: how it brings its picture in (cut, fade or dissolve) and its number among the
    changes of that kind, in time order (`cut:3`)."""
    out, n = {}, {}
    for e in events:
        if e["kind"] == "cut":
            kind = e.get("transition", "cut")
            n[kind] = n.get(kind, 0) + 1
            out[e["frame"]] = f"{kind}:{n[kind]}"
    return out


def window_of(a, idx, pts):
    """What the run measures: its first and last frame, its shots as (index, first frame, last frame), each after
    any gradual change into it and inside the run, and its shot changes as (id, frame before, frame after),
    both frames inside the run. --shot: that shot alone; --from and --to: the frames between, across shot changes or
    not; neither: the whole video."""
    shots = idx["shots"]
    spans, pairs = C.shot_spans(idx["events"], shots)
    if a.shot is not None:
        if a.start is not None or a.end is not None:
            die("give --shot, or --from and --to, not both", 2)
        k = next((k for k, sh in enumerate(shots) if sh["id"] == a.shot), None)
        if k is None:
            die(f"--shot {a.shot}: the scan's shots are S1 to S{len(shots)}")
        return spans[k][0], spans[k][1], [(k,) + tuple(spans[k])], []
    if (a.start is None) != (a.end is None):
        die("give --from and --to together (or neither, for the whole video)", 2)
    f0, f1 = 0, len(pts) - 1
    if a.start is not None:
        if a.end <= a.start:
            die("--to must be later than --from")
        frames = frames_between(pts, a.start, a.end)
        if not frames:
            die("the window holds no frame")
        f0, f1 = frames[0], frames[-1]
    held = [(k, max(s, f0), min(e, f1)) for k, (s, e) in enumerate(spans) if s <= f1 and e >= f0]
    ids = shot_change_ids(idx["events"])
    cuts = [(ids[s], b, af) for s, (b, af) in sorted(pairs.items()) if s in ids and b >= f0 and af <= f1]
    return f0, f1, held, cuts


def shot_frames(cam, ts, cap):
    """The shot's frames (indices into its times `ts`) the sheet shows, with what each is: the first, each move's
    start and end, the last; at most `cap`, the first and last kept and the rest thinned evenly."""
    n = len(ts)
    role = {0: ["first frame"], n - 1: ["last frame"]}
    for k, mv in enumerate(cam.get("moves") or [], 1):
        for t, what in ((mv["from"], "start"), (mv["to"], "end")):
            role.setdefault(min(range(n), key=lambda i: abs(ts[i] - t)), []).append(f"move {k} {what}")
    shown = _even(sorted(role), cap)
    return [(i, ", ".join(role[i])) for i in shown]


def cut_marks(rec):
    """Where the sheet marks a shot change's evidence on the frame before and on the frame after: each block in
    place on both, where the words show them (framing.in_place_shown()); for a crop, the 25 points of the tighter
    frame and where the fit places them in the other."""
    grid = [(x, y) for y in MARKS for x in MARKS]
    ip = in_place_shown(rec)
    if ip:  # a mark on each block in place
        return ip["at"], ip["at"]
    if not rec.get("same_framing"):
        return [], []
    x0, y0, x1, y1 = rec["crop"]
    inside = [[round(x0 + x * (x1 - x0), 4), round(y0 + y * (y1 - y0), 4)] for x, y in grid]
    if rec["change"] == "pushed in":  # the frame after is the box of the frame before
        return inside, grid
    return grid, inside  # pulled out: the frame before's picture lies in the box of the frame after


def cmd_camera(a):
    d = os.path.abspath(a.dir)
    idx, pts, _ = load_dir(d)
    info = idx["facts"]
    f0, f1, held, cuts = window_of(a, idx, pts)
    if f1 - f0 + 1 < 4:
        die("the run holds fewer than 4 frames")
    boxes = [leave_out(s) for s in a.leave_out or []]
    name = a.name or f"camera_{pts[f0]:.2f}_{pts[f1]:.2f}"
    if not re.fullmatch(r"[A-Za-z0-9_.-]+", name):
        die("--name may hold only letters, digits, '_', '.' and '-'")
    claim_name(idx, name, "camera")
    tmp = scratch_dir(d, "camera")
    whole = f0 == 0 and f1 == len(pts) - 1
    frames = list(range(f0, f1 + 1))
    F = decode(idx["video"], info, len(pts), [f for _, b, af in cuts for f in (b, af)], tmp, None if whole else frames)
    if F.motion is None:
        die(f"decoding the run gave other than its {len(frames)} frames")
    wpts = [pts[f] for f in frames]
    mask, active = masks(F.msizes, boxes, wpts)
    aspect = info["width"] / info["height"]
    what = "camera (picture outside the boxes)"
    shots = []
    for k, s, e in held:
        s, e = s - f0, e - f0
        m = mask if any(active[s : e + 1]) else None  # nothing left out here: the whole picture, as the scan
        rows = C.motion(F, wpts, [(s, e)], m)
        cam, path = C.shot_camera(rows, s, e, wpts, info, F, m)
        sid = idx["shots"][k]["id"]
        cap = SHEET_FRAMES if len(held) == 1 else SHEET_FRAMES_EACH
        shown = shot_frames(cam, wpts[s : e + 1], cap) if path else [(0, "first frame"), (e - s, "last frame")]
        marks = [
            {
                "n": frames[s + i],
                "t": round(wpts[s + i], 3),
                "what": role,
                "points": [[round(v, 4) for v in placed(path[i], x, y, aspect)] for y in MARKS for x in MARKS]
                if path
                else [],
            }
            for i, role in shown
        ]
        # the frames from its first up to the next one (the next shot's first, or the video's end), as SHOTS prints a
        # shot's span and a box's @S-E covers frames: a span taken from this line covers exactly these frames
        nxt = f0 + e + 1
        shots.append(
            {
                "id": sid,
                "window": [round(wpts[s], 3), round(pts[nxt] if nxt < len(pts) else idx["shots"][-1]["end"], 3)],
                "left_out": m is not None,
                "camera": cam,
                "words": C.camera_words(cam, what=what if m else "camera (whole picture)"),
                "marks": marks,
            }
        )
    changes = []
    for iid, b, af in cuts:
        cm, _ = masks(F.csizes, boxes, [pts[b], pts[af]])
        skip = [_or(x, y) for x, y in zip(cm(0) or [None] * len(F.csizes), cm(1) or [None] * len(F.csizes))]
        skip = None if all(x is None for x in skip) else skip
        if b in F.cut and af in F.cut:
            rec = framing(F.cut[b], F.cut[af], F.csizes, skip)
        else:
            rec = {"same_framing": None, "why": "the frames either side were not decoded"}
        mb, ma = cut_marks(rec)
        changes.append(
            {
                "id": iid,
                "frames": [b, af],
                "times": [round(pts[b], 3), round(pts[af], 3)],
                "left_out": skip is not None,
                "framing": rec,
                "words": framing_words(rec),
                "marks": [{"n": b, "points": mb}, {"n": af, "points": ma}],
            }
        )
    imgs, pages = sheet(d, idx, info, boxes, shots, changes, name, tmp)
    shutil.rmtree(tmp, ignore_errors=True)
    window = [round(wpts[0], 3), round(wpts[-1], 3)]
    rec = {
        "kind": "camera",
        "name": name,
        "window": window,
        "fps": round(1 / statistics.median(q - p for p, q in zip(wpts, wpts[1:])), 3),
        "left_out": boxes,
        "shots": shots,
        "changes": changes,
        "images": [
            {"path": os.path.relpath(im["path"], d), "w": im["w"], "h": im["h"], "span": span}
            for im, span in zip(imgs, pages)
        ],
    }
    write_json(os.path.join(d, "look", name + ".json"), rec, indent=1, ensure_ascii=False)
    record_followup(d, {"cmd": "camera", "json": f"look/{name}.json", "window": window, "images": rec["images"]})
    print_camera(rec, len(frames), imgs, d)


def sheet(d, idx, info, boxes, shots, changes, name, tmp):
    """The evidence sheet: each shot's frames with the boxes active there shaded and the path's marks, and each shot
    change's two frames with its marks, in time order. Returns the images and the time each page spans."""
    cells = []
    for sh in shots:
        for mk in sh["marks"]:
            t = mk["t"]
            act = [b["box"] for b in boxes if covers(b, t)]
            cells.append((t, mk["n"], f"{sh['id']} {mk['what']}", act if sh["left_out"] else [], mk["points"]))
    for ch in changes:
        if not any(m["points"] for m in ch["marks"]):
            continue  # nothing lines up: nothing to check on the sheet
        for (what, t), mk in zip((("before", ch["times"][0]), ("after", ch["times"][1])), ch["marks"]):
            act = [b["box"] for b in boxes if covers(b, t)]
            cells.append((t + 1e-6, mk["n"], f"{ch['id']} {what}", act if ch["left_out"] else [], mk["points"]))
    cells.sort(key=lambda c: (c[0], c[2]))
    cw, ch_, _ = cell_dims(info, None, CELL_LONG)
    cellmap = extract_cells(idx["video"], [c[1] for c in cells], None, cw, ch_, tmp, "cam", info)
    out = [
        {
            "path": cellmap[n],
            "lines": [f"{fmt_t(t)} s #{n}", what],
            "shade": shade,
            "marks": [p for p in points if 0 <= p[0] <= 1 and 0 <= p[1] <= 1],
        }
        for t, n, what, shade, points in cells
    ]
    imgs = compose(out, cw, ch_, 2, os.path.join(d, "look", name), tmp)
    pages = [[round(min(ts), 3), round(max(ts), 3)] for ts in page_times(imgs, [c[0] for c in cells])]
    return imgs, pages


def print_camera(rec, n, imgs, d):
    # the frames from the first up to the one after the last, as SHOTS prints a span and @S-E covers frames
    w0, w1 = rec["window"][0], max(sh["window"][1] for sh in rec["shots"])
    left = "; ".join(
        ",".join(f"{v:.2f}" for v in b["box"])
        + (" (all the run)" if b["from"] is None else f" ({fmt_t(b['from'])}-{fmt_t(b['to'])} s)")
        for b in rec["left_out"]
    )
    what = ", ".join(sh["id"] for sh in rec["shots"])
    if rec["changes"]:
        what += f" and {len(rec['changes'])} shot change{'s' * (len(rec['changes']) > 1)}"
    print(
        f"camera {rec['name']}: {what}, {fmt_t(w0)}-{fmt_t(w1)} s ({n} frames at {rec['fps']:g} fps), "
        + (f"left out {left}" if left else "nothing left out (the whole picture, as the scan measures it)")
    )
    items = [(sh["window"][0], "S", sh) for sh in rec["shots"]] + [(ch["times"][0], "C", ch) for ch in rec["changes"]]
    for _, kind, x in sorted(items, key=lambda q: (q[0], q[1])):
        if kind == "C":
            print(f"  camera:{rec['name']}:{x['id']} at {fmt_t(x['times'][1])} s: {x['words']}")
            continue
        print(f"  camera:{rec['name']}:{x['id']} {fmt_t(x['window'][0])}-{fmt_t(x['window'][1])} s: {x['words']}")
        for k, mv in enumerate(x["camera"].get("moves") or [], 1):
            pic = mv.get("picture")
            if pic:
                print(f"    move {k}: " + ", ".join(
                    f"{label} box " + (",".join(f"{v:.2f}" for v in pic["box"][nm]) if pic["box"][nm] else "none")
                    for label, nm in (("with the fit", "with"), ("held", "held"), ("neither", "neither"))
                ))  # fmt: skip
            else:
                print(f"    move {k}: not checked ({mv.get('picture_why')})")
    print(
        f"  saved as look/{rec['name']}.json, each shot and shot change under its id (camera:{rec['name']}:...). On "
        f"the sheet, each shot's frames have the boxes left out shaded and a mark where the path places each of 25 "
        f"points of the shot's first frame: the marks should stay on the same things in the background on every "
        f"frame of the shot; at a shot change that lines anything up, a mark on each block in place, or, for the "
        f"same framing pushed in or pulled out, the 25 points of the tighter frame and where they lie in the other:"
    )
    report_images(imgs, d)
