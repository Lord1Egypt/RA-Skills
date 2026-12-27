#!/usr/bin/env python3
"""Write activities as GPX 1.1 (heart rate, cadence and temperature in Garmin's TrackPointExtension, power as
<power>, the way Strava and Garmin Connect read them), TCX (with TPX speed and watts), CSV or GeoJSON."""
import csv, io, json
from xml.sax.saxutils import escape, quoteattr

TCX_SPORTS = {"running": "Running", "run": "Running", "walking": "Running", "hiking": "Running", "trail_running": "Running",
              "cycling": "Biking", "ride": "Biking", "biking": "Biking", "e_biking": "Biking", "virtualride": "Biking"}


def iso(t):
    return t.strftime("%Y-%m-%dT%H:%M:%S") + (f".{t.microsecond // 1000:03d}" if t.microsecond else "") + "Z"


def _f(v, nd=7):
    return f"{v:.{nd}f}".rstrip("0").rstrip(".")


def gpx(acts, creator="gpx-fit-tcx-converter"):
    out = ['<?xml version="1.0" encoding="UTF-8"?>',
           f'<gpx version="1.1" creator={quoteattr(creator)} xmlns="http://www.topografix.com/GPX/1/1" '
           'xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" '
           'xmlns:gpxtpx="http://www.garmin.com/xmlschemas/TrackPointExtension/v1" '
           'xsi:schemaLocation="http://www.topografix.com/GPX/1/1 http://www.topografix.com/GPX/1/1/gpx.xsd '
           'http://www.garmin.com/xmlschemas/TrackPointExtension/v1 '
           'http://www.garmin.com/xmlschemas/TrackPointExtensionv1.xsd">']
    first = next((p["t"] for a in acts for s in a["segments"] for p in s if p["t"]), None)
    if first:
        out.append(f"  <metadata><time>{iso(first)}</time></metadata>")
    for a in acts:
        out.append(f"  <trk><name>{escape(a['name'] or '')}</name>" + (f"<type>{escape(a['sport'])}</type>" if a["sport"] else ""))
        for seg in a["segments"]:
            out.append("    <trkseg>")
            for p in seg:
                if p["lat"] is None:
                    continue
                inner = (f"<ele>{_f(p['ele'], 2)}</ele>" if p["ele"] is not None else "") + \
                        (f"<time>{iso(p['t'])}</time>" if p["t"] else "")
                tpx = "".join(f"<gpxtpx:{k}>{v}</gpxtpx:{k}>" for k, v in
                              (("atemp", None if p["temp"] is None else _f(p["temp"], 1)), ("hr", p["hr"]), ("cad", p["cad"]))
                              if v is not None)
                ext = (f"<power>{p['power']}</power>" if p["power"] is not None else "") + \
                      (f"<gpxtpx:TrackPointExtension>{tpx}</gpxtpx:TrackPointExtension>" if tpx else "")
                out.append(f'      <trkpt lat="{_f(p["lat"])}" lon="{_f(p["lon"])}">{inner}'
                           + (f"<extensions>{ext}</extensions>" if ext else "") + "</trkpt>")
            out.append("    </trkseg>")
        out.append("  </trk>")
    out.append("</gpx>")
    return "\n".join(out) + "\n"


def tcx(acts, stats_of):
    out = ['<?xml version="1.0" encoding="UTF-8"?>',
           '<TrainingCenterDatabase xmlns="http://www.garmin.com/xmlschemas/TrainingCenterDatabase/v2" '
           'xmlns:ns3="http://www.garmin.com/xmlschemas/ActivityExtension/v2">', "  <Activities>"]
    for a in acts:
        pts = [p for s in a["segments"] for p in s if p["t"]]
        if not pts:
            continue
        st = stats_of(a)
        sport = TCX_SPORTS.get((a["sport"] or "").lower(), "Other")
        out += [f'    <Activity Sport="{sport}">', f"      <Id>{iso(pts[0]['t'])}</Id>",
                f'      <Lap StartTime="{iso(pts[0]["t"])}">',
                f"        <TotalTimeSeconds>{_f(st['elapsed'], 1)}</TotalTimeSeconds>",
                f"        <DistanceMeters>{_f(st['distance'], 1)}</DistanceMeters>", "        <Calories>0</Calories>"]
        if st["hr_avg"]:
            out += [f"        <AverageHeartRateBpm><Value>{round(st['hr_avg'])}</Value></AverageHeartRateBpm>",
                    f"        <MaximumHeartRateBpm><Value>{st['hr_max']}</Value></MaximumHeartRateBpm>"]
        out += ["        <Intensity>Active</Intensity>", "        <TriggerMethod>Manual</TriggerMethod>"]
        for seg in a["segments"]:
            out.append("        <Track>")
            for p in seg:
                if not p["t"]:
                    continue
                x = [f"<Time>{iso(p['t'])}</Time>"]
                if p["lat"] is not None:
                    x.append(f"<Position><LatitudeDegrees>{_f(p['lat'])}</LatitudeDegrees>"
                             f"<LongitudeDegrees>{_f(p['lon'])}</LongitudeDegrees></Position>")
                if p["ele"] is not None:
                    x.append(f"<AltitudeMeters>{_f(p['ele'], 2)}</AltitudeMeters>")
                if p.get("cumdist") is not None:
                    x.append(f"<DistanceMeters>{_f(p['cumdist'], 2)}</DistanceMeters>")
                if p["hr"] is not None:
                    x.append(f"<HeartRateBpm><Value>{p['hr']}</Value></HeartRateBpm>")
                if p["cad"] is not None and sport != "Running":
                    x.append(f"<Cadence>{min(p['cad'], 254)}</Cadence>")
                tpx = (f"<ns3:Speed>{_f(p['speed'], 3)}</ns3:Speed>" if p["speed"] is not None else "") + \
                      (f"<ns3:RunCadence>{min(p['cad'], 254)}</ns3:RunCadence>" if p["cad"] is not None and sport == "Running" else "") + \
                      (f"<ns3:Watts>{p['power']}</ns3:Watts>" if p["power"] is not None else "")
                if tpx:
                    x.append(f"<Extensions><ns3:TPX>{tpx}</ns3:TPX></Extensions>")
                out.append("          <Trackpoint>" + "".join(x) + "</Trackpoint>")
            out.append("        </Track>")
        out += ["      </Lap>", f"      <Notes>{escape(a['name'] or '')}</Notes>", "    </Activity>"]
    out += ["  </Activities>", "</TrainingCenterDatabase>"]
    return "\n".join(out) + "\n"


CSV_HEAD = ["activity", "segment", "time", "lat", "lon", "ele", "distance_m", "speed_m_s", "hr", "cad", "power", "temp"]


def table(acts):
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(CSV_HEAD)
    for a in acts:
        for i, seg in enumerate(a["segments"], 1):
            for p in seg:
                w.writerow([a["name"], i, iso(p["t"]) if p["t"] else "",
                            "" if p["lat"] is None else _f(p["lat"]), "" if p["lon"] is None else _f(p["lon"]),
                            "" if p["ele"] is None else _f(p["ele"], 2),
                            "" if p.get("cumdist") is None else _f(p["cumdist"], 2),
                            "" if p["speed"] is None else _f(p["speed"], 3)]
                           + ["" if p[k] is None else p[k] for k in ("hr", "cad", "power", "temp")])
    return buf.getvalue()


def geojson(acts):
    feats = []
    for a in acts:
        lines = [[[round(p["lon"], 7), round(p["lat"], 7)] + ([round(p["ele"], 2)] if p["ele"] is not None else [])
                  for p in seg if p["lat"] is not None] for seg in a["segments"]]
        lines = [ln for ln in lines if len(ln) > 1]
        if not lines:
            continue
        times = [[iso(p["t"]) if p["t"] else None for p in seg if p["lat"] is not None] for seg in a["segments"]]
        geom = {"type": "LineString", "coordinates": lines[0]} if len(lines) == 1 else \
            {"type": "MultiLineString", "coordinates": lines}
        feats.append({"type": "Feature", "geometry": geom,
                      "properties": {"name": a["name"], "sport": a["sport"],
                                     "coordTimes": times[0] if len(lines) == 1 else times}})
    return json.dumps({"type": "FeatureCollection", "features": feats}, ensure_ascii=False) + "\n"
