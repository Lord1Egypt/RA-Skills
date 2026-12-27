"""Read trips from Google Timeline exports (all three formats), GPX/TCX tracks and CSV logs, and events from .ics
calendars. A trip: {"start": aware dt, "end": aware dt, "km": float, "from": str, "to": str, "mode": str,
"from_type": str, "to_type": str, "source": str, "estimated": bool}. Standard library only."""
import csv
import io
import json
import math
import os
import re
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone

DRIVE = {"IN_PASSENGER_VEHICLE", "IN_VEHICLE", "DRIVING", "IN_CAR", "MOTORCYCLING", "IN_TAXI", "IN_TRUCK"}


def haversine(a, b):
    R = 6371.0088
    la1, lo1, la2, lo2 = map(math.radians, (a[0], a[1], b[0], b[1]))
    h = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
    return 2 * R * math.asin(min(1.0, math.sqrt(h)))


def iso(s):
    s = s.strip().replace("Z", "+00:00")
    if re.search(r"\.\d{7,}", s):
        s = re.sub(r"(\.\d{6})\d+", r"\1", s)
    d = datetime.fromisoformat(s)
    return d if d.tzinfo else d.replace(tzinfo=timezone.utc)


def latlng(v):
    """'51.5°, -0.12°' | 'geo:51.5,-0.12' | {'latitudeE7':..} | {'latLng': '...'} -> (lat, lon) or None."""
    if v is None:
        return None
    if isinstance(v, dict):
        if "latitudeE7" in v:
            return v["latitudeE7"] / 1e7, v["longitudeE7"] / 1e7
        for k in ("latLng", "placeLocation", "point"):
            if k in v:
                return latlng(v[k])
        if "latitude" in v:
            return float(v["latitude"]), float(v["longitude"])
        return None
    m = re.match(r"\s*(?:geo:)?\s*(-?\d+(?:\.\d+)?)°?\s*,\s*(-?\d+(?:\.\d+)?)°?", str(v))
    return (float(m.group(1)), float(m.group(2))) if m else None


def place_label(loc, fallback=""):
    if not loc:
        return fallback
    if isinstance(loc, dict):
        for k in ("name", "address"):
            if loc.get(k):
                return loc[k].replace("\n", ", ")
        p = latlng(loc)
        return f"{p[0]:.5f}, {p[1]:.5f}" if p else fallback
    p = latlng(loc)
    return f"{p[0]:.5f}, {p[1]:.5f}" if p else str(loc)


def _norm_mode(t):
    return (t or "UNKNOWN").upper().replace(" ", "_")


def from_semantic_history(data, src):
    """Takeout 'Semantic Location History' monthly files: timelineObjects with activitySegment / placeVisit."""
    trips, visits = [], []
    for obj in data.get("timelineObjects", []):
        if "placeVisit" in obj:
            pv = obj["placeVisit"]
            loc = pv.get("location", {})
            visits.append((iso(pv["duration"]["startTimestamp"]), iso(pv["duration"]["endTimestamp"]), latlng(loc),
                           place_label(loc), (loc.get("semanticType") or "").replace("TYPE_", "")))
        elif "activitySegment" in obj:
            s = obj["activitySegment"]
            st, en = s.get("startLocation", {}), s.get("endLocation", {})
            km = (s.get("distance") or s.get("waypointPath", {}).get("distanceMeters") or 0) / 1000
            if not km and latlng(st) and latlng(en):
                km = haversine(latlng(st), latlng(en)) * 1.3
            trips.append({"start": iso(s["duration"]["startTimestamp"]), "end": iso(s["duration"]["endTimestamp"]), "km": km,
                          "from_pt": latlng(st), "to_pt": latlng(en), "from": place_label(st), "to": place_label(en),
                          "mode": _norm_mode(s.get("activityType")), "source": src, "estimated": not s.get("distance")})
    return _label_from_visits(trips, visits)


def from_semantic_segments(segs, src):
    """On-device Timeline.json (Android {'semanticSegments': [...]}, iPhone [...])."""
    trips, visits = [], []
    for s in segs:
        if "visit" in s:
            tc = s["visit"].get("topCandidate", {})
            p = latlng(tc.get("placeLocation"))
            visits.append((iso(s["startTime"]), iso(s["endTime"]), p, place_label(tc.get("placeLocation")),
                           (tc.get("semanticType") or "").upper().replace("TYPE_", "")))
        elif "activity" in s:
            act = s["activity"]
            tc = act.get("topCandidate", {})
            a, b = latlng(act.get("start")), latlng(act.get("end"))
            km = float(act.get("distanceMeters") or 0) / 1000
            est = not km
            if not km and a and b:
                km = haversine(a, b) * 1.3
            trips.append({"start": iso(s["startTime"]), "end": iso(s["endTime"]), "km": km, "from_pt": a, "to_pt": b,
                          "from": place_label(act.get("start")), "to": place_label(act.get("end")),
                          "mode": _norm_mode(tc.get("type")), "source": src, "estimated": est})
    return _label_from_visits(trips, visits)


def _label_from_visits(trips, visits):
    """Name each trip's ends after the visit just before / after it (Home, Work, or the place)."""
    for t in trips:
        before = [v for v in visits if abs((v[1] - t["start"]).total_seconds()) <= 900]
        after = [v for v in visits if abs((v[0] - t["end"]).total_seconds()) <= 900]
        t["from_type"] = before[0][4] if before else ""
        t["to_type"] = after[0][4] if after else ""
        if before and before[0][3] and not re.match(r"^-?\d", before[0][3]):
            t["from"] = before[0][3]
        if after and after[0][3] and not re.match(r"^-?\d", after[0][3]):
            t["to"] = after[0][3]
    return trips


def from_records(data, src, stop_min=5, stop_m=150):
    """Raw Records.json: split pings into trips at stops; mode is guessed from speed."""
    pts = []
    for r in data.get("locations", []):
        if "latitudeE7" not in r:
            continue
        ts = r.get("timestamp") or (datetime.fromtimestamp(int(r["timestampMs"]) / 1000, timezone.utc).isoformat() if r.get("timestampMs") else None)
        if ts:
            pts.append((iso(ts), (r["latitudeE7"] / 1e7, r["longitudeE7"] / 1e7)))
    pts.sort()
    trips, cur = [], []

    def close(seg):
        if len(seg) < 2:
            return
        km = sum(haversine(seg[i][1], seg[i + 1][1]) for i in range(len(seg) - 1))
        hrs = (seg[-1][0] - seg[0][0]).total_seconds() / 3600
        if km >= 1 and hrs > 0 and km / hrs >= 15:
            trips.append({"start": seg[0][0], "end": seg[-1][0], "km": km, "from_pt": seg[0][1], "to_pt": seg[-1][1],
                          "from": place_label(seg[0][1]), "to": place_label(seg[-1][1]), "mode": "IN_VEHICLE (guessed from speed)",
                          "source": src, "estimated": True, "from_type": "", "to_type": ""})
    anchor = None
    for t, p in pts:
        if cur and (t - cur[-1][0]) > timedelta(minutes=30):
            close(cur)
            cur, anchor = [], None
        cur.append((t, p))
        if anchor is None or haversine(anchor[1], p) * 1000 > stop_m:
            anchor = (t, p)
        elif (t - anchor[0]) >= timedelta(minutes=stop_min):
            i = next(k for k, x in enumerate(cur) if x[0] >= anchor[0])
            close(cur[:i + 1])
            cur, anchor = [cur[-1]], (t, p)
    close(cur)
    return trips


def from_track(path):
    """GPX or TCX: each track (or the whole file) is one trip."""
    root = ET.parse(path).getroot()
    ns = root.tag.split("}")[0] + "}" if root.tag.startswith("{") else ""
    tracks = []
    if root.tag.endswith("gpx"):
        for trk in root.iter(ns + "trk"):
            pts = []
            for p in trk.iter(ns + "trkpt"):
                t = p.find(ns + "time")
                if t is not None and t.text:
                    pts.append((iso(t.text), (float(p.get("lat")), float(p.get("lon")))))
            name = trk.find(ns + "name")
            tracks.append((pts, name.text if name is not None else ""))
    else:  # TCX
        pts = []
        for tp in root.iter(ns + "Trackpoint"):
            t, pos = tp.find(ns + "Time"), tp.find(ns + "Position")
            if t is not None and pos is not None:
                pts.append((iso(t.text), (float(pos.find(ns + "LatitudeDegrees").text), float(pos.find(ns + "LongitudeDegrees").text))))
        tracks.append((pts, ""))
    out = []
    for pts, name in tracks:
        if len(pts) < 2:
            continue
        pts.sort()
        km = sum(haversine(pts[i][1], pts[i + 1][1]) for i in range(len(pts) - 1))
        out.append({"start": pts[0][0], "end": pts[-1][0], "km": km, "from_pt": pts[0][1], "to_pt": pts[-1][1],
                    "from": place_label(pts[0][1]), "to": place_label(pts[-1][1]), "mode": "TRACK", "note": name or "",
                    "source": os.path.basename(path), "estimated": False, "from_type": "", "to_type": ""})
    return out


def from_csv(path):
    """Columns (any order, case-insensitive): date, [start/time], from, to, miles|km|distance, [purpose], [category]."""
    text = open(path, encoding="utf-8-sig").read()
    rows = list(csv.DictReader(io.StringIO(text)))
    out = []
    for i, r in enumerate(rows, 2):
        r = {(k or "").strip().lower(): (v or "").strip() for k, v in r.items()}
        d = r.get("date")
        if not d:
            continue
        try:
            day = datetime.strptime(d, "%Y-%m-%d")
        except ValueError:
            raise ValueError(f"{os.path.basename(path)} row {i}: dates must be YYYY-MM-DD, got {d!r}")
        tm = r.get("start") or r.get("time") or "09:00"
        start = datetime.strptime(f"{d} {tm[:5]}", "%Y-%m-%d %H:%M").astimezone()
        if r.get("miles"):
            km = float(r["miles"]) * 1.609344
        elif r.get("km"):
            km = float(r["km"])
        elif r.get("distance"):
            km = float(re.sub(r"[^\d.]", "", r["distance"])) * (1.609344 if "mi" in r["distance"].lower() else 1)
        else:
            raise ValueError(f"{os.path.basename(path)} row {i}: needs miles, km or distance")
        out.append({"start": start, "end": start, "km": km, "from": r.get("from", ""), "to": r.get("to", ""),
                    "from_pt": None, "to_pt": None, "mode": "LOGGED", "purpose": r.get("purpose", ""),
                    "category": r.get("category", "").lower(), "source": os.path.basename(path), "estimated": False,
                    "from_type": "", "to_type": "", "day": day.date()})
    return out


def read_ics(path):
    """Minimal VEVENT reader: (start, end, summary, location). Floating times are treated as local."""
    text = open(path, encoding="utf-8-sig").read().replace("\r\n", "\n")
    text = re.sub(r"\n[ \t]", "", text)
    events = []
    for block in re.findall(r"BEGIN:VEVENT\n(.*?)\nEND:VEVENT", text, re.S):
        f = {}
        for line in block.split("\n"):
            if ":" in line:
                k, v = line.split(":", 1)
                f.setdefault(k.split(";")[0].upper(), (k, v))
        def when(key):
            if key not in f:
                return None
            k, v = f[key]
            if re.fullmatch(r"\d{8}", v):
                return None  # all-day: no time to match trips against
            d = datetime.strptime(v[:15], "%Y%m%dT%H%M%S")
            if v.endswith("Z"):
                return d.replace(tzinfo=timezone.utc)
            m = re.search(r"TZID=([^;:]+)", k)
            if m:
                try:
                    from zoneinfo import ZoneInfo
                    return d.replace(tzinfo=ZoneInfo(m.group(1)))
                except Exception:
                    pass
            return d.astimezone()
        s = when("DTSTART")
        if s:
            e = when("DTEND") or s + timedelta(hours=1)
            unesc = lambda v: v.replace("\\,", ",").replace("\\;", ";").replace("\\n", " ").strip()  # noqa: E731
            events.append((s, e, unesc(f.get("SUMMARY", ("", ""))[1]), unesc(f.get("LOCATION", ("", ""))[1])))
    return events


def read_source(path):
    """Return (trips, kind)."""
    low = path.lower()
    if low.endswith((".gpx", ".tcx")):
        return from_track(path), "GPS track"
    if low.endswith(".csv"):
        return from_csv(path), "CSV log"
    data = json.load(open(path, encoding="utf-8-sig"))
    if isinstance(data, list):
        return from_semantic_segments(data, os.path.basename(path)), "Timeline (iPhone on-device export)"
    if "semanticSegments" in data:
        return from_semantic_segments(data["semanticSegments"], os.path.basename(path)), "Timeline (Android on-device export)"
    if "timelineObjects" in data:
        return from_semantic_history(data, os.path.basename(path)), "Semantic Location History (Takeout)"
    if "locations" in data:
        return from_records(data, os.path.basename(path)), "Records.json (raw points; trips estimated)"
    raise ValueError("not a Google Timeline file this skill reads")
