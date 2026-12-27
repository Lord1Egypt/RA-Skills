#!/usr/bin/env python3
"""What can be done to a track, and its numbers: distance, time, elevation, heart rate, merge, split, trim,
privacy zones, time shift and simplification. Standard library only."""
import math
from datetime import datetime, timedelta, timezone

R = 6371008.8  # mean Earth radius in metres (IUGG)
MOVING = 0.5   # m/s: slower than this counts as stopped (about 1.8 km/h)
CLIMB = 3.0    # m: elevation changes smaller than this are treated as GPS noise


def haversine(a, b):
    p1, p2 = math.radians(a["lat"]), math.radians(b["lat"])
    dp, dl = p2 - p1, math.radians(b["lon"] - a["lon"])
    h = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * R * math.asin(min(1.0, math.sqrt(h)))


def points(act):
    return [p for s in act["segments"] for p in s]


def located(seg):
    return [p for p in seg if p["lat"] is not None and p["lon"] is not None]


def with_distance(act):
    """Adds a running 'cumdist' (metres) to every point, from the positions (or the file's own distance)."""
    total = 0.0
    for seg in act["segments"]:
        prev = None
        for p in seg:
            if p["lat"] is not None and prev is not None:
                total += haversine(prev, p)
            if p["lat"] is not None:
                prev = p
            p["cumdist"] = total if prev is not None else p["dist"]
    return act


def stats(act):
    pts = points(act)
    timed = [p for p in pts if p["t"]]
    dist = moving = gain = loss = 0.0
    maxspeed = 0.0
    for seg in act["segments"]:
        loc = located(seg)
        for a, b in zip(loc, loc[1:]):
            d = haversine(a, b)
            dist += d
            if a["t"] and b["t"]:
                dt = (b["t"] - a["t"]).total_seconds()
                if dt > 0:
                    if d / dt >= MOVING:
                        moving += dt
                    if dt <= 60:
                        maxspeed = max(maxspeed, d / dt)
        eles = [p["ele"] for p in seg if p["ele"] is not None]
        if eles:
            ref = eles[0]
            for e in eles[1:]:  # hysteresis: count a climb or descent once it passes CLIMB metres
                if e - ref >= CLIMB:
                    gain += e - ref
                    ref = e
                elif ref - e >= CLIMB:
                    loss += ref - e
                    ref = e
    fdist0 = max((p["dist"] for p in pts if p["dist"] is not None), default=None)
    if dist == 0 and fdist0:  # no GPS (trainer, treadmill): use the device's distance and speed
        dist = fdist0
        for a, b in zip(timed, timed[1:]):
            dt = (b["t"] - a["t"]).total_seconds()
            if 0 < dt <= 60 and (b["speed"] or 0) >= MOVING:
                moving += dt
    hrs = [p["hr"] for p in pts if p["hr"]]
    pw = [p["power"] for p in pts if p["power"] is not None]
    cads = [p["cad"] for p in pts if p["cad"]]
    fdist = max((p["dist"] for p in pts if p["dist"] is not None), default=None)
    elapsed = (timed[-1]["t"] - timed[0]["t"]).total_seconds() if len(timed) > 1 else 0.0
    eles = [p["ele"] for p in pts if p["ele"] is not None]
    return {"points": len(pts), "located": sum(p["lat"] is not None for p in pts), "start": timed[0]["t"] if timed else None,
            "end": timed[-1]["t"] if timed else None, "elapsed": elapsed, "moving": moving, "distance": dist,
            "file_distance": fdist, "gain": gain, "loss": loss, "ele_min": min(eles, default=None),
            "ele_max": max(eles, default=None), "max_speed": maxspeed,
            "hr_avg": sum(hrs) / len(hrs) if hrs else None, "hr_max": max(hrs) if hrs else None,
            "cad_avg": sum(cads) / len(cads) if cads else None, "power_avg": sum(pw) / len(pw) if pw else None,
            "power_max": max(pw) if pw else None, "with": {k: sum(p[k] is not None for p in pts)
                                                           for k in ("t", "ele", "hr", "cad", "power", "temp")}}


def merge(acts):
    """One activity from several, in time order; each input stays its own segment so gaps aren't drawn over."""
    first = lambda a: min((p["t"] for p in points(a) if p["t"]), default=None)
    acts = sorted(acts, key=lambda a: (first(a) is None, first(a) or datetime.min.replace(tzinfo=timezone.utc)))
    merged = dict(acts[0])
    merged["segments"] = [s for a in acts for s in a["segments"]]
    merged["notes"] = [n for a in acts for n in a["notes"]]
    merged["source"] = ", ".join(a["source"] for a in acts)
    return merged


def overlaps(acts):
    spans = sorted((s["start"], s["end"], a["source"]) for a in acts for s in [stats(a)] if s["start"])
    return [(x[2], y[2]) for x, y in zip(spans, spans[1:]) if y[0] < x[1]]


def split_gaps(act, minutes):
    """New segments wherever the clock jumps by more than `minutes` (a pause, or two rides in one file)."""
    segs = []
    for seg in act["segments"]:
        cur = []
        for p in seg:
            if cur and p["t"] and cur[-1]["t"] and (p["t"] - cur[-1]["t"]).total_seconds() > minutes * 60:
                segs.append(cur)
                cur = []
            cur.append(p)
        if cur:
            segs.append(cur)
    return segs


def trim(act, start=None, end=None):
    keep = lambda p: p["t"] is None or ((start is None or p["t"] >= start) and (end is None or p["t"] <= end))
    act["segments"] = [s for s in ([p for p in seg if keep(p)] for seg in act["segments"]) if s]
    return act


def hide_near(act, lat, lon, radius):
    """Drops every point within `radius` metres of a place (a privacy zone around home or work). Where a track
    passes through the zone, it is cut into separate segments, so no line is drawn across the hidden part.
    Returns (points dropped, separate passes hidden, nearest remaining point in metres)."""
    c = {"lat": lat, "lon": lon}
    inside = lambda p: p["lat"] is not None and haversine(p, c) <= radius
    segs, dropped, passes = [], 0, 0
    for seg in act["segments"]:
        cur, was_in = [], False
        for p in seg:
            if inside(p):
                dropped += 1
                passes += not was_in
                was_in = True
                if cur:
                    segs.append(cur)
                    cur = []
            else:
                was_in = False
                cur.append(p)
        if cur:
            segs.append(cur)
    act["segments"] = segs
    near = min((haversine(p, c) for s in segs for p in s if p["lat"] is not None), default=None)
    return dropped, passes, near


def hide_ends(act, radius):
    """Drops the start and the finish up to `radius` metres away, so the track doesn't show where it began.
    Returns (points dropped, separate passes hidden)."""
    loc = [p for p in points(act) if p["lat"] is not None]
    if not loc:
        return 0, 0
    total = [0, 0]
    for anchor in (loc[0], loc[-1]):
        d, n, _ = hide_near(act, anchor["lat"], anchor["lon"], radius)
        total = [total[0] + d, total[1] + n]
    return tuple(total)


def shift(act, seconds):
    for p in points(act):
        if p["t"]:
            p["t"] = p["t"] + timedelta(seconds=seconds)
    return act


def _perp(p, a, b):
    """Distance in metres from p to the segment a-b, on a local flat projection."""
    k = math.cos(math.radians(a["lat"]))
    ax, ay, bx, by = a["lon"] * k, a["lat"], b["lon"] * k, b["lat"]
    px, py = p["lon"] * k, p["lat"]
    dx, dy = bx - ax, by - ay
    t = 0.0 if dx == dy == 0 else max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy)))
    return math.hypot(px - (ax + t * dx), py - (ay + t * dy)) * math.pi / 180 * R


def simplify(seg, tolerance):
    """Ramer-Douglas-Peucker: keeps the shape within `tolerance` metres with fewer points (routes, sharing)."""
    loc = located(seg)
    if len(loc) < 3:
        return seg
    keep = [False] * len(loc)
    keep[0] = keep[-1] = True
    stack = [(0, len(loc) - 1)]
    while stack:
        i, j = stack.pop()
        best, idx = 0.0, None
        for k in range(i + 1, j):
            d = _perp(loc[k], loc[i], loc[j])
            if d > best:
                best, idx = d, k
        if idx is not None and best > tolerance:
            keep[idx] = True
            stack += [(i, idx), (idx, j)]
    return [p for p, k in zip(loc, keep) if k]
