#!/usr/bin/env python3
"""Read workout and route files into activities: GPX 1.0/1.1, TCX, KML (gx:Track or LineString), CSV, FIT, the
same compressed with gzip (.gpx.gz, .fit.gz, as in Strava's bulk export), and zip archives of them.

An activity is {"name", "sport", "source", "device", "segments": [[point, ...], ...], "notes": [...]}, and a point
is {"t", "lat", "lon", "ele", "hr", "cad", "power", "temp", "speed", "dist"} (any may be None; t is UTC).
"""
import csv, gzip, io, os, re, zipfile
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
import fitfile

KEYS = ("t", "lat", "lon", "ele", "hr", "cad", "power", "temp", "speed", "dist")


def point(**kw):
    return {k: kw.get(k) for k in KEYS}


SPORT_WORDS = {"biking": "cycling", "bike": "cycling", "ride": "cycling", "virtualride": "cycling", "virtual ride": "cycling",
               "run": "running", "virtualrun": "running", "walk": "walking", "hike": "hiking", "swim": "swimming",
               "ebikeride": "e_biking", "e-bike ride": "e_biking", "other": None}


def activity(name, source, sport=None, segments=None, device=None, notes=None):
    sport = (sport or "").strip().lower() or None
    sport = SPORT_WORDS.get(sport, sport) if sport else None
    return {"name": name, "sport": sport, "source": source, "device": device, "segments": segments or [],
            "notes": notes or []}


def parse_time(text):
    """ISO 8601 (with Z, an offset or neither; naive times are taken as UTC), or a Unix timestamp."""
    if text is None or not str(text).strip():
        return None
    s = str(text).strip()
    if re.fullmatch(r"\d{9,10}(\.\d+)?", s):
        return datetime.fromtimestamp(float(s), timezone.utc)
    s = s.replace("Z", "+00:00").replace(" ", "T", 1)
    s = re.sub(r"(\.\d{6})\d+", r"\1", s)  # Python 3.9 takes at most 6 fraction digits
    s = re.sub(r"([+-]\d{2})(\d{2})$", r"\1:\2", s)
    try:
        t = datetime.fromisoformat(s)
    except ValueError:
        return None
    return t.replace(tzinfo=timezone.utc) if t.tzinfo is None else t.astimezone(timezone.utc)


def _num(text, kind=float):
    try:
        return kind(float(text)) if text not in (None, "") else None
    except ValueError:
        return None


def _local(tag):
    return tag.rsplit("}", 1)[-1]


def _children(el, name):
    return [c for c in el if _local(c.tag) == name]


def _find(el, *path):
    for name in path:
        el = next((c for c in el if _local(c.tag) == name), None) if el is not None else None
    return el


def _text(el, *path):
    el = _find(el, *path)
    return el.text.strip() if el is not None and el.text else None


def _ext_values(el):
    """Heart rate, cadence, power and temperature from any GPX extension (Garmin TPX, Strava, others)."""
    out = {}
    ext = _find(el, "extensions")
    if ext is None:
        return out
    for e in ext.iter():
        n = _local(e.tag).lower()
        if e.text and e.text.strip():
            if n in ("hr", "heartrate", "heart_rate"):
                out["hr"] = _num(e.text, int)
            elif n in ("cad", "cadence"):
                out["cad"] = _num(e.text, int)
            elif n in ("power", "watts", "pwr"):
                out["power"] = _num(e.text, int)
            elif n in ("atemp", "temp", "temperature", "wtemp"):
                out["temp"] = _num(e.text)
            elif n == "speed":
                out["speed"] = _num(e.text)
    return out


def read_gpx(data, src):
    root = ET.fromstring(data)
    acts = []
    for trk in [c for c in root if _local(c.tag) in ("trk", "rte")]:
        segs = []
        groups = _children(trk, "trkseg") if _local(trk.tag) == "trk" else [trk]
        for seg in groups:
            pts = []
            for p in [c for c in seg if _local(c.tag) in ("trkpt", "rtept")]:
                pts.append(point(t=parse_time(_text(p, "time")), lat=_num(p.get("lat")), lon=_num(p.get("lon")),
                                 ele=_num(_text(p, "ele")), **_ext_values(p)))
            if pts:
                segs.append(pts)
        kind = "route" if _local(trk.tag) == "rte" else None
        acts.append(activity(_text(trk, "name") or os.path.splitext(src)[0], src, _text(trk, "type") or kind, segs,
                             device=root.get("creator")))
    wpts = [c for c in root if _local(c.tag) == "wpt"]
    if wpts and not any(a["segments"] for a in acts):
        pts = [point(t=parse_time(_text(p, "time")), lat=_num(p.get("lat")), lon=_num(p.get("lon")),
                     ele=_num(_text(p, "ele"))) for p in wpts]
        acts.append(activity(_text(root, "metadata", "name") or os.path.splitext(src)[0], src, "waypoints", [pts]))
    return [a for a in acts if a["segments"]]


def read_tcx(data, src):
    root = ET.fromstring(data)
    acts = []
    for act in root.iter():
        if _local(act.tag) not in ("Activity", "Course"):
            continue
        segs = []
        holders = [lap for lap in act if _local(lap.tag) == "Lap"] or [act]
        for holder in holders:
            for trk in [c for c in holder if _local(c.tag) == "Track"]:
                pts = []
                for tp in _children(trk, "Trackpoint"):
                    tpx = _find(tp, "Extensions")
                    sp = w = rc = None
                    for e in (tpx.iter() if tpx is not None else []):
                        n = _local(e.tag)
                        if n == "Speed":
                            sp = _num(e.text)
                        elif n == "Watts":
                            w = _num(e.text, int)
                        elif n == "RunCadence":
                            rc = _num(e.text, int)
                    pts.append(point(t=parse_time(_text(tp, "Time")), lat=_num(_text(tp, "Position", "LatitudeDegrees")),
                                     lon=_num(_text(tp, "Position", "LongitudeDegrees")),
                                     ele=_num(_text(tp, "AltitudeMeters")), dist=_num(_text(tp, "DistanceMeters")),
                                     hr=_num(_text(tp, "HeartRateBpm", "Value"), int),
                                     cad=_num(_text(tp, "Cadence"), int) if _text(tp, "Cadence") else rc, speed=sp, power=w))
                if pts:
                    segs.append(pts)
        sport = act.get("Sport")
        name = _text(act, "Notes") or _text(act, "Name") or os.path.splitext(src)[0]  # Id is only a start time
        creator = _text(act, "Creator", "Name")
        acts.append(activity(name, src, sport.lower() if sport else None, segs, device=creator))
    return [a for a in acts if a["segments"]]


def read_kml(data, src):
    root = ET.fromstring(data)
    acts = []
    for pm in root.iter():
        if _local(pm.tag) != "Placemark":
            continue
        segs = []
        for tr in pm.iter():
            if _local(tr.tag) == "Track":  # gx:Track: <when> and <gx:coord> pairs
                whens = [parse_time(w.text) for w in tr if _local(w.tag) == "when"]
                coords = [c.text.split() for c in tr if _local(c.tag) == "coord"]
                segs.append([point(t=t, lon=_num(c[0]), lat=_num(c[1]), ele=_num(c[2]) if len(c) > 2 else None)
                             for t, c in zip(whens + [None] * len(coords), coords)])
            elif _local(tr.tag) == "LineString":
                txt = _text(tr, "coordinates") or ""
                pts = [c.split(",") for c in txt.split()]
                segs.append([point(lon=_num(c[0]), lat=_num(c[1]), ele=_num(c[2]) if len(c) > 2 else None) for c in pts
                             if len(c) >= 2])
        segs = [s for s in segs if s]
        if segs:
            acts.append(activity(_text(pm, "name") or os.path.splitext(src)[0], src, None, segs))
    return acts


CSV_COLS = [("t", r"^(time|timestamp|date ?time|datetime|utc)"), ("lat", r"^lat"), ("lon", r"^(lon|lng)"),
            ("ele", r"^(ele|alt|elevation|altitude)"), ("hr", r"(heart|^hr$|^bpm)"), ("cad", r"^cad"),
            ("power", r"^(power|watts)"), ("temp", r"^(temp|atemp)"), ("speed", r"^speed"), ("dist", r"^dist")]


def read_csv(data, src):
    text = data.decode("utf-8-sig", "replace")
    first = text.splitlines()[0] if text else ""
    rows = list(csv.reader(io.StringIO(text), delimiter=max((",", ";", "\t"), key=first.count)))
    if len(rows) < 2:
        return []
    cols = {}
    for i, h in enumerate(rows[0]):
        key = next((k for k, pat in CSV_COLS if re.search(pat, h.strip().lower())), None)
        if key and key not in cols:
            cols[key] = i
    if ("lat" not in cols or "lon" not in cols) and "t" not in cols:
        raise ValueError("a CSV needs latitude and longitude columns, or a time column")
    pts = []
    for r in rows[1:]:
        g = lambda k: r[cols[k]] if k in cols and cols[k] < len(r) else None
        if not any((g(k) or "").strip() for k in cols if k != "t"):
            continue
        lat, lon = _num(g("lat")), _num(g("lon"))
        pts.append(point(t=parse_time(g("t")), lat=lat if lon is not None else None, lon=lon if lat is not None else None,
                         ele=_num(g("ele")),
                         hr=_num(g("hr"), int), cad=_num(g("cad"), int), power=_num(g("power"), int),
                         temp=_num(g("temp")), speed=_num(g("speed")), dist=_num(g("dist"))))
    return [activity(os.path.splitext(src)[0], src, None, [pts])] if pts else []


def read_fit(data, src):
    f = fitfile.read(data)
    pts = f["points"]
    a = activity(os.path.splitext(src)[0], src, f["sport"], [pts] if pts else [], device=f["device"], notes=f["notes"])
    a["laps"] = f["laps"]
    return [a] if pts else []


READERS = {".gpx": read_gpx, ".tcx": read_tcx, ".kml": read_kml, ".csv": read_csv, ".fit": read_fit}


def read_bytes(data, name):
    """Activities from one file's bytes; name decides the format (gzip and zip are opened first)."""
    low = name.lower()
    if low.endswith(".gz"):
        return read_bytes(gzip.decompress(data), name[:-3])
    if low.endswith(".zip"):
        return read_zip(data, name)
    ext = os.path.splitext(low)[1]
    if ext == ".fit" or data[8:12] == b".FIT":
        return read_fit(data, os.path.basename(name))
    if ext in READERS:
        return READERS[ext](data, os.path.basename(name))
    raise ValueError(f"unknown file type {ext or '(none)'}")


def read_zip(data, name):
    """A zip of workout files, such as Strava's bulk export (activities/*.fit.gz plus activities.csv with names)."""
    z = zipfile.ZipFile(io.BytesIO(data))
    names = {}
    if any(n.endswith("activities.csv") for n in z.namelist()):
        meta = next(n for n in z.namelist() if n.endswith("activities.csv"))
        for row in csv.DictReader(io.StringIO(z.read(meta).decode("utf-8-sig", "replace"))):
            fn = (row.get("Filename") or "").strip()
            if fn:
                names[os.path.basename(fn)] = (row.get("Activity Name"), (row.get("Activity Type") or "").lower() or None)
    acts = []
    for n in sorted(z.namelist()):
        base = os.path.basename(n)
        if not re.search(r"\.(gpx|tcx|fit|kml)(\.gz)?$", base, re.I):
            continue
        try:
            found = read_bytes(z.read(n), base)
        except Exception as e:
            acts.append(activity(base, f"{name}/{base}", notes=[f"couldn't read it ({type(e).__name__}: {e})"]))
            continue
        for a in found:
            a["source"] = f"{os.path.basename(name)}/{base}"
            if base in names:
                a["name"] = names[base][0] or a["name"]
                a["sport"] = a["sport"] or SPORT_WORDS.get(names[base][1], names[base][1])
        acts += found
    return acts
