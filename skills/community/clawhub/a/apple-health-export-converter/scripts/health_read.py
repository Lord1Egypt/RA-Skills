"""Stream an Apple Health export (export.zip or export.xml) without loading it all into memory.

iter_health(path) yields ("record", dict), ("workout", dict) and ("activity", dict) items.
Times keep the offset written in the file (the phone's time zone when the sample was saved)."""
import os
import re
import xml.etree.ElementTree as ET
import zipfile
from datetime import datetime


def parse_time(s):
    """'2024-03-05 09:00:00 -0800' -> aware datetime."""
    return datetime.strptime(s.strip(), "%Y-%m-%d %H:%M:%S %z")


def short_type(t):
    return re.sub(r"^HK(?:Quantity|Category|Correlation|DataType)?TypeIdentifier|^HKWorkoutActivityType", "", t or "")


class Export:
    """export.zip or export.xml (or the unzipped folder). .xml() opens the main XML; .route(path) reads a GPX."""

    def __init__(self, path):
        self.path = path
        self.zip = None
        if os.path.isdir(path):
            cand = os.path.join(path, "export.xml")
            if not os.path.exists(cand):
                cand = os.path.join(path, "apple_health_export", "export.xml")
            if not os.path.exists(cand):
                raise ValueError("no export.xml in that folder")
            self.xml_path, self.base = cand, os.path.dirname(cand)
        elif zipfile.is_zipfile(path):
            self.zip = zipfile.ZipFile(path)
            names = [n for n in self.zip.namelist() if n.endswith("/export.xml") or n == "export.xml"]
            if not names:
                raise ValueError("no export.xml inside the zip (is it Apple Health's export.zip?)")
            self.xml_path = names[0]
            self.base = os.path.dirname(names[0])
        else:
            self.xml_path, self.base = path, os.path.dirname(os.path.abspath(path))

    def xml(self):
        return self.zip.open(self.xml_path) if self.zip else open(self.xml_path, "rb")

    def route(self, ref):
        rel = ref.lstrip("/")
        if self.zip:
            for n in (f"{self.base}/{rel}" if self.base else rel, rel):
                try:
                    return self.zip.read(n)
                except KeyError:
                    continue
            return None
        p = os.path.join(self.base, rel)
        return open(p, "rb").read() if os.path.exists(p) else None


def _num(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def iter_health(export, start=None, end=None):
    """Yield items between start and end (dates, inclusive; None = no limit)."""
    with export.xml() as f:
        ctx = ET.iterparse(f, events=("start", "end"))
        _, root = next(ctx)
        for ev, el in ctx:
            if ev != "end":
                continue
            tag = el.tag
            if tag == "Record":
                a = el.attrib
                try:
                    s, e = parse_time(a["startDate"]), parse_time(a.get("endDate") or a["startDate"])
                except (KeyError, ValueError):
                    root.clear()
                    continue
                if (start and e.date() < start) or (end and s.date() > end):
                    root.clear()
                    continue
                meta = {m.get("key"): m.get("value") for m in el.findall("MetadataEntry")}
                yield "record", {"type": short_type(a.get("type")), "source": a.get("sourceName", ""), "unit": a.get("unit", ""),
                                 "value": a.get("value", ""), "num": _num(a.get("value")), "start": s, "end": e, "meta": meta}
                root.clear()
            elif tag == "Workout":
                a = el.attrib
                try:
                    s, e = parse_time(a["startDate"]), parse_time(a["endDate"])
                except (KeyError, ValueError):
                    root.clear()
                    continue
                if (start and e.date() < start) or (end and s.date() > end):
                    root.clear()
                    continue
                stats = {}
                for st in el.findall("WorkoutStatistics"):
                    stats[short_type(st.get("type"))] = {k: _num(st.get(k)) for k in ("sum", "average", "minimum", "maximum")} | {"unit": st.get("unit", "")}
                routes = [fr.get("path") for wr in el.findall("WorkoutRoute") for fr in wr.findall("FileReference") if fr.get("path")]
                meta = {m.get("key"): m.get("value") for m in el.findall("MetadataEntry")}
                yield "workout", {"type": short_type(a.get("workoutActivityType")), "source": a.get("sourceName", ""), "start": s, "end": e,
                                  "duration": _num(a.get("duration")), "duration_unit": a.get("durationUnit", "min"),
                                  "distance": _num(a.get("totalDistance")), "distance_unit": a.get("totalDistanceUnit", ""),
                                  "energy": _num(a.get("totalEnergyBurned")), "energy_unit": a.get("totalEnergyBurnedUnit", ""),
                                  "stats": stats, "routes": routes, "meta": meta}
                root.clear()
            elif tag == "ActivitySummary":
                a = dict(el.attrib)
                d = a.get("dateComponents")
                if d and not ((start and d < start.isoformat()) or (end and d > end.isoformat())):
                    yield "activity", a
                root.clear()
