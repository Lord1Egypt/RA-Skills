"""`compare`: a remake's structure and times set against the original's riffsheet.

Only structure and time are set side by side, measured the same way on both videos: the shot changes (cut,
fade or dissolve) and the shots between them, flashes and dips, the times captions appear and leave,
graphics' on and off times, and which shot changes land on a loudness peak or rise. Nothing here looks at
what a picture shows or how alike two pictures are: the question is whether the remake kept the timing the
riffsheet records.

The original's side is its riffsheet.json (the captions and graphics the analysis names, with their times)
and the scan it was built from (shots, changes and sound, from `index.json`). The remake's side is a scan of
the remake. Which of the remake's `text` states show a caption, and what they say, only the agent can tell
(the tool reads no text): it gives them in a reading file (`--read`), in the readings file's `read` shape: the states
that show each chunk, or the times it read on frames.
The remake's graphics are its `element` runs, or those the reading file lists.

Each kind of item is paired on its own, in time order: as many pairs as lie within the tolerance, and of
those pairings the one whose offsets add up to least. An item left without a partner is missing in the remake
(an original's) or extra in it (a remake's). Every offset is the remake's time minus the original's, counted
in the original's frames.
"""

import math
import os
import statistics

from . import VERSION
from .audio import NEAREST_S, RISES, SOUND_WORDS, onsets
from .constants import ENTER_KEYS
from .picture import FLASHES
from .util import die, fmt_t, private, private_doc, read_json, write_json

# Items further apart than this are not taken as one item moved: the original's is missing and the remake's
# is extra, each with its own time. Half a second is a word or two of speech (natural speech runs 2.5 to 3
# words a second): a cut or caption moved further no longer falls on the same words.
PAIR_WITHIN_S = 0.5
SAME_T = 1e-3  # times are written to the millisecond: two this close are one frame time
TEXT_MAX = 30  # caption words longer than this are shortened in the printed table (compare.json has them all)
SHOT_KINDS = ("cut", "fade", "dissolve")
GROUPS = ("cuts", "shots", "flashes", "captions", "graphics")
ON_IN_WORDS = {
    "both": "both on one",
    "original only": "only the original's on one",
    "remake only": "only the remake's on one",
    "neither": "neither on one",
}


# ----------------------------------------------------------------------------- the two sides
def read_scan(d, what):
    """A scan folder's index and frame times. The video itself is not needed: compare reads measurements."""
    p = os.path.join(d, "index.json")
    if not os.path.isfile(p):
        die(f"{what}: {d} holds no index.json; run `scan` on the video first")
    idx = read_json(p, f"{what}'s scan index")
    fr = read_json(os.path.join(d, "frames.json"), f"{what}'s scan frame list")
    if not (isinstance(idx, dict) and idx.get("shots") and isinstance(fr, dict) and fr.get("pts")):
        die(f"{what}: {d} is not a folder `scan` wrote (its index.json or frames.json is incomplete)")
    return idx, fr["pts"]


def rise_on(change, rises):
    """From one change's record under sound_at_cuts: whether a loudness peak or rise falls on it (the first that
    does). When none does: the other sound events that fall on it (a drop), and the nearest peak or rise within
    NEAREST_S, its onset minus the change's first frame (`rises`: the scan's peaks and rises, by onset)."""
    on = [x for x in change["on"] if x["type"] in RISES]
    if on:
        return {"on": True, "event": on[0]}
    a, b = change["span"]
    gap = [(max(a - e["onset_t"], 0.0, e["onset_t"] - b), e) for e in rises]
    g, e = min(gap, key=lambda x: x[0], default=(math.inf, None))
    near = {"type": e["type"], "t": e["onset_t"], "dt": round(e["onset_t"] - a, 2)} if g <= NEAREST_S else None
    return {"on": False, "event": None, "also_on": change["on"], "nearest": near}


def measured(idx, pts):
    """What a scan measures the same way on any video: its shots and the changes between them (with how each
    comes in), its flashes and dips, and which of them a loudness peak or rise falls on."""
    shots, events = idx["shots"], idx.get("events", [])
    cut_events = [e for e in events if e["kind"] == "cut"]
    if len(cut_events) != len(shots) - 1:
        die("a scan's shots and shot changes differ in number; scan the video again")
    sc = idx.get("sound_at_cuts")
    sound = {c["id"]: c for c in sc["changes"] + (sc.get("flashes") or {}).get("changes", [])} if sc else {}
    rises = [e for e in onsets((idx.get("audio") or {}).get("events", [])) if e["type"] in RISES]

    def change(e, t, frame, kind):
        snd = rise_on(sound[e["id"]], rises) if e["id"] in sound else None
        return {"t": t, "frame": frame, "kind": kind, "sound": snd}

    if len(pts) > 1:
        frame_s = statistics.median(pts[i] - pts[i - 1] for i in range(1, len(pts)))
    else:
        frame_s = 1.0 / (idx["facts"].get("fps_avg") or 30.0)
    return {
        "duration_s": idx["facts"]["duration_video_s"],
        "frame_s": frame_s,
        "sound_tolerance_s": sc["tolerance_s"] if sc else None,
        "shots": [
            {"id": sh["id"], "start": sh["start"], "end": sh["end"], "frames": sh["frames"][1] - sh["frames"][0] + 1}
            for sh in shots
        ],
        "cuts": [
            change(e, sh["start"], sh["frames"][0], sh.get("in_by", "cut")) for e, sh in zip(cut_events, shots[1:])
        ],
        "flashes": [change(e, e["t"], e["frame"], e["kind"]) for e in events if e["kind"] in FLASHES],
    }


def riffsheet_file(path):
    p = os.path.join(path, "riffsheet.json") if os.path.isdir(path) else path
    if not os.path.isfile(p):
        die(f"no riffsheet.json at {path}: give the folder `build` wrote it to (its --out), or the file itself")
    R = read_json(p, "riffsheet")
    loc = R.get("_local") if isinstance(R, dict) else None
    if not isinstance(loc, dict) or "cuts" not in loc or "scene_entities" not in R or "metadata" not in R:
        die(f"{p} is not a riffsheet.json `build` wrote (it lacks _local.cuts, scene_entities or metadata)")
    return os.path.abspath(p), R


def original_scan_dir(rpath, R, given):
    if given:
        return os.path.abspath(given)
    rel = R["_local"].get("scan")
    d = os.path.normpath(os.path.join(os.path.dirname(rpath), rel)) if isinstance(rel, str) and rel else None
    if not d or not os.path.isfile(os.path.join(d, "index.json")):
        where = f" ({d}, where riffsheet.json records it)" if d else ""
        die(f"the scan the riffsheet was built from is not there{where}; give its folder with --original-scan DIR")
    return d


def check_same_scan(R, o, d):
    """The riffsheet and the scan must belong together: a folder scanned again after the build holds another
    analysis (perhaps of another video), whose times are not the ones the riffsheet records."""
    rc = [float(x) for x in R["_local"]["cuts"]]
    sc = [c["t"] for c in o["cuts"]]
    if len(rc) != len(sc) or any(abs(a - b) > SAME_T for a, b in zip(rc, sc)):
        die(
            f"the scan in {d} is not the one the riffsheet was built from: its shot changes are "
            f"{', '.join(map(fmt_t, sc)) or 'none'}, the riffsheet's {', '.join(map(fmt_t, rc)) or 'none'} (a folder "
            "scanned again after the build holds another analysis); give --original-scan with a scan of the video "
            "the riffsheet was built from"
        )
    dur = R["metadata"].get("duration_seconds")
    if isinstance(dur, (int, float)) and abs(dur - o["duration_s"]) > SAME_T:
        die(f"the riffsheet's video lasts {dur:.3f} s and the one scanned in {d} {o['duration_s']:.3f} s")


def original_items(R):
    """The captions and graphics the riffsheet names, each with its time range and where that came from
    (`measured`, or `seen`: given by eye)."""
    caps, grs = [], []
    for e in R["scene_entities"]:
        tr = e.get("time_range") or []
        if e.get("kind") not in ("subtitle", "graphic") or len(tr) != 2:
            continue
        params = e.get("params") or {}
        it = {"id": e["id"], "on": float(tr[0]), "off": float(tr[1])}
        it["times"] = (e.get("_src") or {}).get("time_range") or "seen"
        it["enter"] = entrance(params)
        if e["kind"] == "subtitle":
            it["text"] = params.get("text", "")
            caps.append(it)
        else:
            grs.append(it)
    return sorted(caps, key=lambda x: x["on"]), sorted(grs, key=lambda x: x["on"])


def number(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool)


def entrance(params):
    """The entrance keys of one item (a caption's or graphic's params, or a `track` record's `enter`), when it has
    them all (they are written all six or none): five numbers and the curve, four numbers; with `enter_style`
    when it gives one (a caption's, and every `track` entrance's)."""
    if not isinstance(params, dict) or not all(number(params.get(k)) for k in ENTER_KEYS[:5]):
        return None
    ease = params.get("enter_ease")
    if not (isinstance(ease, list) and len(ease) == 4 and all(number(x) for x in ease)):
        return None
    out = {k: params[k] for k in ENTER_KEYS}
    if isinstance(params.get("enter_style"), str):
        out["enter_style"] = params["enter_style"]
    return out


# ----------------------------------------------------------------------------- the remake's captions and graphics
def region_record(d, name, what, track=False):
    """A `text` or `element` record of the remake by its name (`track`: a `track` record)."""
    runs = "a `track`" if track else "a `text` or `element`"
    if not isinstance(name, str) or not name or os.path.basename(name) != name or name.startswith("."):
        die(f"{what}: give the name of {runs} run on the remake (its look/NAME.json)")
    p = os.path.join(d, "look", name + ".json")
    if not os.path.isfile(p):
        die(f"{what}: '{name}' not found in the remake's scan (expected look/{name}.json)")
    rec = read_json(p, "record of a run")
    if not isinstance(rec, dict):
        die(f"{what}: look/{name}.json is not {runs} record")
    if rec.get("kind") == "track":
        if not isinstance(rec.get("segments"), list):
            die(f"{what}: look/{name}.json is a `track` record without its segments")
        return rec
    if track or not isinstance(rec.get("states"), list):
        die(f"{what}: look/{name}.json is not {runs} record")
    return rec


def track_span(rec, name, what):
    """When a `track` record has its target on screen, from its segments as `track` writes them (each with
    `from` and `to` on frames where the target is seen, absent ones aside): on at the start of its first segment
    that is not `absent`, off at the start of the `absent` segment after its last one. With no `absent` segment
    before (after) it, it is on screen from the window's first frame (to its last), so it may come on earlier (go
    off later): not measured. An edge inside a stretch the track lists as unresolved is not measured either."""
    for x in rec["segments"] + (rec.get("unresolved") or []):
        if not (isinstance(x, dict) and number(x.get("from")) and number(x.get("to"))):
            die(f"{what}: look/{name}.json is not a `track` record (a segment or stretch without from and to)")
    segs = rec["segments"]
    shown = [k for k, x in enumerate(segs) if x.get("kind") != "absent"]
    if not shown:
        die(f"{what}: the `track` run {name} never has its target on screen")
    first, last = shown[0], shown[-1]
    span = {"states": "track", "on": None, "off": None, "unresolved": {}}
    if any(x.get("kind") == "absent" for x in segs[:first]):
        span["on"] = segs[first]["from"]
    else:
        span["unresolved"]["on"] = "on screen from the first frame of the `track` window: it may come on earlier"
    after = [x for x in segs[last + 1 :] if x.get("kind") == "absent"]
    if after:
        span["off"] = after[0]["from"]
    else:
        span["unresolved"]["off"] = "on screen to the last frame of the `track` window: it may go off later"
    # an edge is the target's first (last) frame seen and the frame its time is (the first frame without it)
    edges = {"on": (segs[first]["from"], span["on"]), "off": (segs[last]["to"], span["off"])}
    for edge, ts in edges.items():
        for u in rec.get("unresolved") or []:
            if any(t is not None and u["from"] - SAME_T <= t <= u["to"] + SAME_T for t in ts):
                span[edge], span["unresolved"][edge] = None, f"the track could not measure it there: {u['why']}"
    return span


def track_entrance(d, item, what):
    """The entrance a `track` run named by a reading-file item measured (None: not named), or why there is none. The
    run is named `"motion": "NAME"`, as the readings file names it (or `"track": "NAME"`)."""
    name = item.get("motion", item.get("track"))
    if name is None:
        return None
    rec = region_record(d, name, what, track=True)
    return entrance(rec.get("enter")) or {"why": f"the `track` run {name} measured no entrance"}


def states_of(rec, spec, what):
    """'T3' or 'T3-T7': those states of a region record, in order."""
    ids = [s["id"] for s in rec["states"]]
    if not ids:
        die(f"{what}: the region has no states ({rec.get('why') or 'nothing was measured'})")
    a, _, b = str(spec).partition("-")
    b = b or a
    if a not in ids or b not in ids or ids.index(a) > ids.index(b):
        die(f"{what}: states '{spec}' not in that region (it has {ids[0]}..{ids[-1]})")
    return rec["states"][ids.index(a) : ids.index(b) + 1]


def span_of(sts, what, notes):
    """The time a run of states shows its layer, as `build` takes it: from the first state's arrival to the
    last one's off, with states measured as showing no drawn layer (NO LAYER) left off either end. An edge at
    the edge of the `text` window is no measured time: it is None, with the reason under `unresolved`."""
    gone = [x["id"] for x in sts if x.get("empty")]
    while sts and sts[-1].get("empty"):
        sts = sts[:-1]
    while sts and sts[0].get("empty"):
        sts = sts[1:]
    if not sts:
        die(f"{what}: every state given shows no drawn layer (NO LAYER)")
    if gone:
        notes.append(f"{what}: {', '.join(gone)} shows no drawn layer (measured) and is left out")
    first, last = sts[0], sts[-1]
    span = {
        "states": first["id"] if first is last else f"{first['id']}-{last['id']}",
        "on": first.get("appearing_from", first["on"]),
        "off": last["off"],
        "unresolved": {},
    }
    if first.get("on_clipped"):
        span["on"], span["unresolved"]["on"] = None, f"{first['id']} began before the `text` window"
    if last.get("off_clipped"):
        span["off"], span["unresolved"]["off"] = None, f"{last['id']} runs past the `text` window"
    return span


def seconds(v, dur, what):
    if v == "end":
        return dur
    if isinstance(v, (int, float)) and not isinstance(v, bool) and 0 <= v <= dur + SAME_T:
        return float(v)
    die(f"{what}: a time must be seconds from 0 to {dur:.3f}, or 'end'")


def remake_caption(d, c, k, notes, dur):
    """A caption of the remake as the reading file gives it: each chunk the `text` states that show it (their edges
    measured) or the times read on frames ([on, off, words]: `seen`, as compare calls a time given by eye)."""
    what = f"the remake's caption {c.get('id', k)}"
    read = c.get("read")
    shapes = [len(x) if isinstance(x, list) else 0 for x in read] if isinstance(read, list) else []
    if not (read and all(n in (2, 3) for n in shapes)):
        die(f"{what}: 'read' must list [states, words] or [on, off, words], as in the readings file")
    rec = None
    if 2 in shapes or "region" in c:
        rec = region_record(d, c.get("region"), what)
        if rec.get("kind") == "track":
            die(f"{what}: a caption's 'region' is a `text` run (name a `track` run under 'track' for its entrance)")
    chunks = []
    for x in read:
        if len(x) == 3:
            on, off = seconds(x[0], dur, what), seconds(x[1], dur, what)
            if off <= on:
                die(f"{what}: a chunk read as {x[:2]} ends before it starts")
            chunks.append({"states": "read", "on": on, "off": off, "unresolved": {}, "words": str(x[2])})
        else:
            chunks.append({**span_of(states_of(rec, x[0], what), what, notes), "words": str(x[1])})
    chunks.sort(key=lambda x: x["on"] if x["on"] is not None else -1.0)  # a chunk cut off by the window's start first
    first, last = chunks[0], chunks[-1]
    unresolved = {k_: v for k_, v in first["unresolved"].items() if k_ == "on"}
    unresolved.update({k_: v for k_, v in last["unresolved"].items() if k_ == "off"})
    return {
        "id": str(c.get("id", f"c{k}")),
        "region": c.get("region"),
        "states": ",".join(x["states"] for x in chunks),
        "on": first["on"],
        "off": last["off"],
        "unresolved": unresolved,
        "times": "seen" if "read" in (first["states"], last["states"]) else "measured",
        "text": " ".join(x["words"] for x in chunks if x["words"]),
        "enter": track_entrance(d, c, what),
    }


def remake_graphic(d, g, k, dur, notes):
    what = f"the remake's graphic {g.get('id', g.get('region', k))}"
    if "region" not in g:
        tm = g.get("time")
        if not (isinstance(tm, list) and len(tm) == 2):
            die(f"{what}: give 'region' (an `element`, `text` or `track` run on the remake) or 'time': [on, off]")
        on, off = seconds(tm[0], dur, what), seconds(tm[1], dur, what)
        enter = track_entrance(d, g, what)
        return {
            "id": str(g.get("id", f"g{k}")),
            "on": on,
            "off": off,
            "unresolved": {},
            "times": "seen",
            "enter": enter,
        }
    rec = region_record(d, g["region"], what)
    if rec.get("kind") == "track":
        span = track_span(rec, g["region"], what)
        enter = track_entrance(d, g, what) if "motion" in g or "track" in g else entrance(rec.get("enter"))
        enter = enter or {"why": f"the `track` run {g['region']} measured no entrance"}
    else:
        if not rec["states"]:
            die(f"{what}: `element` measured nothing on {g['region']} ({rec.get('why', '')}); give 'time' read by eye")
        spec = g.get("states", rec["states"][0]["id"] + "-" + rec["states"][-1]["id"])
        span, enter = span_of(states_of(rec, spec, what), what, notes), track_entrance(d, g, what)
    return {"id": str(g.get("id", g["region"])), "region": g["region"], **span, "times": "measured", "enter": enter}


def remake_reading(d, idx, read_path, dur):
    """The remake's captions (None when not read) and graphics, where its graphics came from (None: nowhere),
    and notes on states left out."""
    notes, R = [], {}
    if read_path:
        R = read_json(read_path, "reading file")
        if not isinstance(R, dict) or not R or set(R) - {"captions", "graphics"}:
            die(f"reading file {read_path}: expected a JSON object with 'captions', 'graphics' or both")
        for key, items in R.items():
            if not (isinstance(items, list) and all(isinstance(x, dict) for x in items)):
                die(f"reading file {read_path}: '{key}' must be a list of objects")
    caps = [remake_caption(d, c, k, notes, dur) for k, c in enumerate(R["captions"], 1)] if "captions" in R else None
    if "graphics" in R:
        grs = [remake_graphic(d, g, k, dur, notes) for k, g in enumerate(R["graphics"], 1)]
        source = "as the reading file lists them"
    else:  # each `element` run on the remake is the agent pointing at a graphic
        names = []
        for f in idx.get("followups", []):
            name = os.path.splitext(os.path.basename(f.get("json") or ""))[0]
            if f.get("cmd") == "element" and name and name not in names:
                names.append(name)
        grs = []
        for name in names:
            if not region_record(d, name, f"the `element` run {name}")["states"]:
                notes.append(f"the `element` run {name} measured nothing, so it is not compared")
            else:
                grs.append(remake_graphic(d, {"region": name}, 0, dur, notes))
        source = "the `element` runs on the remake" if names else None

    def key(x):  # in time order: by the on time, or the off time where the on time was not measured
        return x["on"] if x["on"] is not None else x["off"] if x["off"] is not None else -1.0

    return (sorted(caps, key=key) if caps is not None else None), sorted(grs, key=key), source, notes


# ----------------------------------------------------------------------------- pairing
def pair(a, b, within, apart=None):
    """Pairs of two time-ordered lists, in order: as many pairs as lie within `within` seconds of each other,
    and of the pairings with that many, the one whose offsets add up to least. Returns (i, j) for each pair
    and (i, None) or (None, j) for an item left alone, in time order. `apart(i, j)` is how far apart two items
    are (default: their times); None, or a time that is None, pairs nothing."""
    n, m = len(a), len(b)
    if apart is None:

        def apart(i, j):
            return abs(a[i] - b[j]) if a[i] is not None and b[j] is not None else None

    best = [[(math.inf, math.inf)] * (m + 1) for _ in range(n + 1)]
    step = [[None] * (m + 1) for _ in range(n + 1)]
    best[0][0] = (0, 0.0)
    for i in range(n + 1):
        for j in range(m + 1):
            options = []
            gap = apart(i - 1, j - 1) if i and j else None
            if gap is not None and gap <= within + 1e-9:
                u, s = best[i - 1][j - 1]
                options.append(((u, round(s + gap, 9)), "both"))
            if i:
                u, s = best[i - 1][j]
                options.append(((u + 1, s), "original"))
            if j:
                u, s = best[i][j - 1]
                options.append(((u + 1, s), "remake"))
            if options:
                best[i][j], step[i][j] = min(options, key=lambda x: x[0])  # on a tie the pair, listed first
    out, i, j = [], n, m
    while i or j:
        how = step[i][j]
        out.append((i - 1 if how != "remake" else None, j - 1 if how != "original" else None))
        i, j = i - (how != "remake"), j - (how != "original")

    def when(x):  # a pair and an original left alone by the original's time, a remake's left alone by its own
        t = a[x[0]] if x[0] is not None else b[x[1]]
        return (-math.inf if t is None else t, x[0] is None)

    return sorted(out[::-1], key=when)


class Frames:
    """Offsets in the original's frames, the riffsheet's own unit."""

    def __init__(self, frame_s):
        self.s = frame_s

    def shift(self, a, b):
        """The remake's b against the original's a, in frames (rounded) and seconds; later in the remake is
        positive. None when either time was not measured."""
        if a is None or b is None:
            return None
        x = (b - a) / self.s
        return {"frames": int(math.copysign(math.floor(abs(x) + 0.5), x)), "s": round(b - a, 3)}


def status(o, r):
    return "paired" if o is not None and r is not None else ("missing" if o is not None else "extra")


def point_items(orig, rem, within, F):
    """Shot changes, or flashes and dips: one time each."""
    items = []
    for i, j in pair([x["t"] for x in orig], [x["t"] for x in rem], within):
        o, r = (orig[i] if i is not None else None), (rem[j] if j is not None else None)
        it = {"status": status(o, r), "original": o, "remake": r}
        if o and r:
            it["shift"] = F.shift(o["t"], r["t"])
            it["same_kind"] = o["kind"] == r["kind"]
        items.append(it)
    return items


def shot_items(o, r, cut_items, F):
    """Shots: one of the original's and one of the remake's are the same shot when the changes that start and
    end them are paired (the videos' starts are paired, and so are their ends)."""
    oshots, rshots = o["shots"], r["shots"]
    bound = {0: 0, len(oshots): len(rshots)}  # the original's k-th boundary (0 the start) -> the remake's
    for it in cut_items:
        if it["status"] == "paired":
            bound[o["cuts"].index(it["original"]) + 1] = r["cuts"].index(it["remake"]) + 1
    back = {v: k for k, v in bound.items()}

    def why(sh, a, b, side, other):
        w = []
        if a is None:
            w.append(f"the change that starts it ({fmt_t(sh['start'])}) is {side} in the remake")
        if b is None:
            w.append(f"the change that ends it ({fmt_t(sh['end'])}) is {side} in the remake")
        if a is not None and b is not None and b > a + 1:
            w.append(
                f"the {other} changes shot inside it at "
                + ", ".join(fmt_t(x["start"]) for x in sides[other][a + 1 : b])
            )
        return "; ".join(w)

    sides = {"remake": rshots, "original": oshots}
    items = []
    for k, sh in enumerate(oshots):
        a, b = bound.get(k), bound.get(k + 1)
        if a is not None and b == a + 1:
            r = rshots[a]
            items.append(
                {
                    "status": "paired",
                    "original": sh,
                    "remake": r,
                    "length_change": F.shift(sh["end"] - sh["start"], r["end"] - r["start"]),
                }
            )
        else:
            items.append(
                {"status": "missing", "original": sh, "remake": None, "why": why(sh, a, b, "missing", "remake")}
            )
    paired = {it["remake"]["id"] for it in items if it["remake"]}
    for j, r in enumerate(rshots):
        if r["id"] not in paired:
            a, b = back.get(j), back.get(j + 1)
            items.append({"status": "extra", "original": None, "remake": r, "why": why(r, a, b, "extra", "original")})
    items.sort(key=lambda it: (it["original"] or it["remake"])["start"])
    return items


def span_items(orig, rem, within, F, text):
    """Captions or graphics: an on and an off time each, paired by the on time, or by the off time where the
    remake's on time was not measured."""

    def apart(i, j):
        o, r = orig[i], rem[j]
        edge = "on" if r["on"] is not None else "off"
        return abs(o[edge] - r[edge]) if r[edge] is not None else None

    items = []
    rem_t = [x["on"] if x["on"] is not None else x["off"] for x in rem]
    for i, j in pair([x["on"] for x in orig], rem_t, within, apart):
        o, r = (orig[i] if i is not None else None), (rem[j] if j is not None else None)
        it = {"status": status(o, r), "original": o, "remake": r}
        if o and r:
            it["shift"] = {"on": F.shift(o["on"], r["on"]), "off": F.shift(o["off"], r["off"])}
            if text:
                it["same_words"] = " ".join(o["text"].split()) == " ".join(r["text"].split())
            oe, re_ = o.get("enter"), r.get("enter")
            if oe or (re_ and "why" not in re_):
                it["entrance"] = {"original": oe, "remake": re_}
                if oe and re_ and "why" not in re_:
                    it["entrance"]["length_change"] = F.shift(oe["enter_dur"], re_["enter_dur"])
        items.append(it)
    return items


def shifts(key, it):
    """A paired item's offsets in frames (None for an edge not measured)."""
    if key == "shots":
        return [it["length_change"]["frames"]]
    if key in ("captions", "graphics"):
        return [x["frames"] if x else None for x in (it["shift"]["on"], it["shift"]["off"])]
    return [it["shift"]["frames"]]


TOTAL_KEYS = ("original", "remake", "paired", "at_0", "moved", "not_measured", "missing", "extra", "largest_frames")


def totals(key, items):
    """How many of a group's items are paired (at 0 frames, moved, or with an edge not measured), missing and
    extra, and the largest offset in frames among the pairs."""
    t = dict.fromkeys(TOTAL_KEYS, 0)
    for it in items:
        t[it["status"]] += 1
        if it["status"] == "paired":
            got = [abs(x) for x in shifts(key, it) if x is not None]
            t["largest_frames"] = max([t["largest_frames"]] + got)
            if len(got) < len(shifts(key, it)):
                t["not_measured"] += 1
            else:
                t["at_0" if not any(got) else "moved"] += 1
    t["original"], t["remake"] = t["paired"] + t["missing"], t["paired"] + t["extra"]
    return t


def sound_doc(cut_items, flash_items, o, r):
    """For each shot change and each flash or dip: whether a loudness peak or rise falls on it in the original
    and in the remake. Measured times only: what the sound is is not known here."""
    if o["sound_tolerance_s"] is None or r["sound_tolerance_s"] is None:
        side = "original" if o["sound_tolerance_s"] is None else "remake"
        return {"compared": False, "why": f"the {side} has no audio track"}
    items = []
    for it in sorted(cut_items + flash_items, key=lambda x: (x["original"] or x["remake"])["t"]):
        os_ = it["original"]["sound"] if it["original"] else None
        rs = it["remake"]["sound"] if it["remake"] else None
        x = {"status": it["status"], "original": it["original"], "remake": it["remake"]}
        if os_ and rs:
            x["on_in"] = {
                (True, True): "both",
                (True, False): "original only",
                (False, True): "remake only",
                (False, False): "neither",
            }[(os_["on"], rs["on"])]
        items.append(x)
    summary = []
    for kinds, noun in ((SHOT_KINDS, "shot changes"), (FLASHES, "flashes and dips")):
        sel = [x for x in items if (x["original"] or x["remake"])["kind"] in kinds]
        if not sel and kinds is FLASHES:
            continue

        def on(side, sel=sel):
            return sum(1 for x in sel if x[side] and x[side]["sound"] and x[side]["sound"]["on"])

        res = [x["on_in"] for x in sel if "on_in" in x]
        summary.append(
            f"{noun}: {on('original')} of {sum(1 for x in sel if x['original'])} land on a loudness peak or rise "
            f"in the original, {on('remake')} of {sum(1 for x in sel if x['remake'])} in the remake; of "
            f"{len(res)} paired, {res.count('both')} on one in both, {res.count('original only')} in the original "
            f"only, {res.count('remake only')} in the remake only"
        )
    tol = {"original": o["sound_tolerance_s"], "remake": r["sound_tolerance_s"]}
    return {"compared": True, "tolerance_s": tol, "items": items, "summary": summary}


# ----------------------------------------------------------------------------- the printed table
def frames_words(sh):
    if sh is None:
        return "not measured"
    return "0 fr" if not sh["frames"] else f"{sh['frames']:+d} fr ({sh['s']:+.3f} s)"


def quoted(s):
    s = " ".join(s.split())
    return "“" + (s if len(s) <= TEXT_MAX else s[: TEXT_MAX - 1] + "…") + "”"


def change_cell(x):
    return f"{x['kind']} {fmt_t(x['t'])} #{x['frame']}" if x else "-"


def shot_cell(x):
    return f"{x['id']} {fmt_t(x['start'])}–{fmt_t(x['end'])} {x['frames']} fr" if x else "-"


def span_cell(x):
    if not x:
        return "-"
    name = f"{x['region']} {x['states']}" if x.get("region") else x["id"]
    on, off = (fmt_t(x[k]) if x[k] is not None else "?" for k in ("on", "off"))
    s = f"{name} {on}–{off}" + (" (by eye)" if x["times"] == "seen" else "")
    return s + (" " + quoted(x["text"]) if x.get("text") else "")


def sound_cell(x):
    if not x:
        return "-"
    snd = x["sound"]
    s = change_cell(x)
    if snd is None:
        return s + " (no record)"
    if snd["on"]:
        return s + f" on a {SOUND_WORDS[snd['event']['type']]} {snd['event']['dt']:+.2f} s"
    n = snd["nearest"]
    also = "".join(f", a {SOUND_WORDS[x['type']]} on it {x['dt']:+.2f} s" for x in snd["also_on"][:1])
    return s + " on none" + (f" (nearest {SOUND_WORDS[n['type']]} {n['dt']:+.2f} s{also})" if n else also)


def row(a, b, c, w):
    return f"  {a:<{w}} {b:<{w}} {c}".rstrip()


def result_words(it, paired):
    if it["status"] == "missing":
        return "MISSING in the remake" + (f": {it['why']}" if it.get("why") else "")
    if it["status"] == "extra":
        return "EXTRA in the remake" + (f": {it['why']}" if it.get("why") else "")
    return "paired, " + paired(it)


def paired_words(t):
    parts = [f"{t['at_0']} at 0 fr"]
    if t["moved"]:
        parts.append(f"{t['moved']} off by up to {t['largest_frames']} fr")
    if t["not_measured"]:
        parts.append(f"{t['not_measured']} with a time not measured")
    return f"{t['paired']} paired" + (f" ({', '.join(parts)})" if t["paired"] else "")


def totals_line(t, noun):
    if not t["original"] and not t["remake"]:
        return f"  no {noun} in either"
    return (
        f"  {t['original']} in the original, {t['remake']} in the remake: {paired_words(t)}, "
        f"{t['missing']} missing in the remake, {t['extra']} extra in the remake"
    )


def point_words(it):
    return frames_words(it["shift"]) + ("" if it["same_kind"] else " (another kind of change)")


def span_words(key):
    on_word, off_word = ("appears", "leaves") if key == "captions" else ("on", "off")

    def words(it):
        parts = [f"{on_word} {frames_words(it['shift']['on'])}", f"{off_word} {frames_words(it['shift']['off'])}"]
        for edge, why in sorted(it["remake"]["unresolved"].items()):
            parts.append(f"its {edge} time is not measured: {why}")
        if "same_words" in it:
            parts.append("same words" if it["same_words"] else "the words differ")
        return "; ".join(parts)

    return words


def entrance_words(e, frame_s):
    n = Frames(frame_s).shift(0.0, e["enter_dur"])["frames"]
    style = f", {e['enter_style']}" if e.get("enter_style") else ""
    return (
        f"{n} fr ({e['enter_dur']:.3f} s{style}) from dx {e['enter_dx']:+.3f}, dy {e['enter_dy']:+.3f}, "
        f"scale {e['enter_scale']:.2f}, opacity {e['enter_opacity']:.2f}"
    )


def entrance_line(it, frame_s):
    """The entrance of a paired caption or graphic on both sides, when either measured one."""
    en = it["entrance"]
    o, r = en["original"], en["remake"]
    a = f"original {entrance_words(o, frame_s)}" if o else "the riffsheet gives no entrance"
    if r and "why" not in r:
        b = f"remake {entrance_words(r, frame_s)}"
        b += f": the remake's {frames_words(en['length_change'])}" if o else ""
    else:
        b = "the remake's not measured: " + (r["why"] if r else "name a `track` run over it under 'track' in --read")
    return f"      entrance: {a}; {b}"


def table(doc):
    L = [
        f"compare: {doc['remake']['scan']} (the remake's scan) against {doc['original']['riffsheet']}",
        f"  original {doc['original']['duration_s']:.3f} s at {1 / doc['original']['frame_s']:.2f} fps; remake "
        f"{doc['remake']['duration_s']:.3f} s at {1 / doc['remake']['frame_s']:.2f} fps; the remake's length "
        f"{frames_words(doc['length_change'])}",
        f"  paired in time order within {doc['within_s']:.3f} s; an offset is the remake's time minus the original's, "
        f"in the original's frames (1 fr = {doc['frame_s']:.4f} s): + is later in the remake",
        "  structure and times only, measured on both videos; what the pictures show is not compared",
    ]
    if doc["fps_differs"]:
        L.append(
            "  the videos run at different frame rates: a time kept exactly can still be a fraction of a frame off"
        )
    sections = (
        ("cuts", "SHOT CHANGES (cut, fade or dissolve)", "shot changes", change_cell, point_words, 28),
        ("shots", "SHOTS (length)", "shots", shot_cell, lambda it: frames_words(it["length_change"]), 28),
        ("flashes", "FLASHES AND DIPS (they start no shot)", "flashes or dips", change_cell, point_words, 28),
        ("captions", "CAPTIONS (appear – leave)", "captions", span_cell, span_words("captions"), 46),
        ("graphics", "GRAPHICS (on – off)", "graphics", span_cell, span_words("graphics"), 36),
    )
    for key, title, noun, cell, words, w in sections:
        g = doc[key]
        if key == "flashes" and not g["items"]:
            continue
        L += ["", title]
        if not g["compared"]:
            L.append("  not compared: " + g["why"])
            continue
        if g.get("remake_from"):
            L.append(f"  the remake's {noun}: {g['remake_from']}")
        for it in g["items"]:
            L.append(row(cell(it["original"]), cell(it["remake"]), result_words(it, words), w))
            if it.get("entrance"):
                L.append(entrance_line(it, doc["frame_s"]))
        L.append(totals_line(g["totals"], noun))
    s = doc["sound"]
    L += ["", "ON A LOUDNESS PEAK OR RISE (measured times, not what the sound is)"]
    if not s["compared"]:
        L.append("  not compared: " + s["why"])
    else:
        for it in s["items"]:
            c = ON_IN_WORDS.get(it.get("on_in")) or (
                "not measured" if it["status"] == "paired" else f"the change is {it['status']} in the remake"
            )
            L.append(row(sound_cell(it["original"]), sound_cell(it["remake"]), c, 44))
        L += ["  " + x for x in s["summary"]]
    t = doc["totals"]
    L += [
        "",
        f"TOTALS: {t['original']} items in the original, {t['remake']} in the remake: {paired_words(t)}, "
        f"{t['missing']} missing in the remake, {t['extra']} extra in the remake"
        + (f"; not compared: {', '.join(doc['not_compared'])}" if doc["not_compared"] else ""),
    ]
    L += ["  note: " + n for n in doc["notes"]]
    L.append(f"  written: {doc['written']}")
    return "\n".join(L)


# ----------------------------------------------------------------------------- the command
def not_compared(key, original_has):
    if key == "captions":
        if not original_has:
            return "the riffsheet names no captions, and no reading of the remake's captions was given (--read)"
        return (
            "which of the remake's `text` states show a caption, and what they say, is for you to read: give them "
            'with --read R.json, {"captions": [{"region": "NAME", "read": [["T4", "words"], ...]}]}, as in the '
            "readings file"
        )
    if not original_has:
        return "the riffsheet names no graphics, and no graphic was measured on the remake"
    return (
        "no `element` run on the remake and no graphics in a reading file: run `element` on each graphic the "
        "remake shows, or list them under 'graphics' in --read"
    )


def drop_withdrawn(o, R):
    """The original's picture changes as the riffsheet reads them: those the agent withdrew (`_local.withdrawn`) are
    no changes, and the shots either side of a withdrawn shot change are one."""
    gone = [w["t"] for w in R["_local"].get("withdrawn") or []]
    if not gone:
        return
    out = lambda x: not any(abs(x["t"] - t) <= SAME_T for t in gone)  # noqa: E731
    shots = o["shots"][:1]
    for sh, c in zip(o["shots"][1:], o["cuts"]):
        if out(c):
            shots.append(sh)
        else:
            shots[-1] = dict(shots[-1], end=sh["end"], frames=shots[-1]["frames"] + sh["frames"])
    o["shots"], o["cuts"], o["flashes"] = shots, [c for c in o["cuts"] if out(c)], [x for x in o["flashes"] if out(x)]


def compare(rpath, R, od, rd, read_path, within):
    """The comparison document: every pairing, with totals."""
    oidx, opts = read_scan(od, "the original")
    ridx, rpts = read_scan(rd, "the remake")
    o, r = measured(oidx, opts), measured(ridx, rpts)
    check_same_scan(R, o, od)
    drop_withdrawn(o, R)
    F = Frames(o["frame_s"])
    ocaps, ogrs = original_items(R)
    rcaps, rgrs, graphics_from, notes = remake_reading(rd, ridx, read_path, r["duration_s"])
    cut_items = point_items(o["cuts"], r["cuts"], within, F)
    flash_items = point_items(o["flashes"], r["flashes"], within, F)
    doc = {
        "cmd": "compare",
        "version": VERSION,
        "original": {"riffsheet": rpath, "scan": od, "duration_s": o["duration_s"], "frame_s": round(o["frame_s"], 6)},
        "remake": {
            "scan": rd,
            "read": os.path.abspath(read_path) if read_path else None,
            "duration_s": r["duration_s"],
            "frame_s": round(r["frame_s"], 6),
        },
        "frame_s": round(o["frame_s"], 6),
        "fps_differs": abs(o["frame_s"] - r["frame_s"]) > 0.01 * o["frame_s"],
        "within_s": within,
        "length_change": F.shift(o["duration_s"], r["duration_s"]),
        "cuts": {"compared": True, "items": cut_items},
        "shots": {"compared": True, "items": shot_items(o, r, cut_items, F)},
        "flashes": {"compared": True, "items": flash_items},
        "captions": {"compared": False, "why": not_compared("captions", bool(ocaps))},
        "graphics": {"compared": False, "why": not_compared("graphics", bool(ogrs))},
    }
    if rcaps is not None:
        doc["captions"] = {"compared": True, "items": span_items(ocaps, rcaps, within, F, text=True)}
    if graphics_from:
        doc["graphics"] = {
            "compared": True,
            "remake_from": graphics_from,
            "items": span_items(ogrs, rgrs, within, F, False),
        }
    all_t = dict.fromkeys(TOTAL_KEYS, 0)
    doc["not_compared"] = []
    for key in GROUPS:
        g = doc[key]
        if not g["compared"]:
            if ocaps if key == "captions" else ogrs if key == "graphics" else None:
                doc["not_compared"].append(key)
            continue
        g["totals"] = totals(key, g["items"])
        for k, v in g["totals"].items():
            all_t[k] = max(all_t[k], v) if k == "largest_frames" else all_t[k] + v
    doc["totals"] = all_t
    doc["sound"] = sound_doc(cut_items, flash_items, o, r)
    doc["notes"] = notes
    return doc


def cmd_compare(a):
    rpath, R = riffsheet_file(a.result)
    od = original_scan_dir(rpath, R, a.original_scan)
    rd = os.path.abspath(a.remake)
    within = PAIR_WITHIN_S if a.within is None else a.within
    if not within > 0:
        die("--within must be a number of seconds above 0")
    doc = compare(rpath, R, od, rd, a.read, within)
    out = os.path.abspath(a.out or os.path.join(rd, "compare"))
    os.makedirs(out, exist_ok=True)
    path = os.path.join(out, "compare.json")
    doc["written"] = path
    doc = private_doc(doc)  # a shared file names no home folder
    write_json(path, doc, indent=1, ensure_ascii=False)
    print(table(doc))
    return private(path)
