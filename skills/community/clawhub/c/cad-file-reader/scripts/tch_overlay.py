#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把 tch_semantic 接收项导出为 GeoJSON 复核覆盖层（纯标准库）。

用法：
    python3 tch_overlay.py <语义输出目录> [out.geojson]
"""

from __future__ import annotations

import datetime
import json
import sys
from pathlib import Path

CHANNELS = ("wall", "opening", "dimension", "multi")
POINT_KEYS = ("position", "insertion", "center", "base_point", "text_position")


def _xy(value):
    if isinstance(value, (list, tuple)) and len(value) >= 2:
        try:
            return [float(value[0]), float(value[1])]
        except (TypeError, ValueError):
            return None
    return None


def _geometry(item):
    start = _xy(item.get("start"))
    end = _xy(item.get("end"))
    if start and end:
        return {"type": "LineString", "coordinates": [start, end]}
    for key in POINT_KEYS:
        point = _xy(item.get(key))
        if point:
            return {"type": "Point", "coordinates": point}
    points = item.get("points")
    if isinstance(points, list) and len(points) >= 2:
        coords = [c for c in (_xy(p) for p in points) if c]
        if len(coords) >= 2:
            return {"type": "LineString", "coordinates": coords}
    return None


def _props(item, channel):
    out = {"channel": channel, "handle": item.get("handle", "")}
    for key, value in item.items():
        if key in ("start", "end", "points", *POINT_KEYS):
            continue
        if isinstance(value, (str, int, float, bool)) or value is None:
            out[key] = value
    return out


def main() -> int:
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    run_dir = Path(sys.argv[1]).expanduser().resolve()
    out = Path(sys.argv[2]).expanduser().resolve() if len(sys.argv) > 2 \
        else run_dir / "review_overlay.geojson"
    features = []
    skipped = 0
    for channel in CHANNELS:
        path = run_dir / (channel + ".json")
        if not path.is_file():
            continue
        data = json.loads(path.read_text(encoding="utf-8"))
        for item in data.get("items") or []:
            geom = _geometry(item)
            if not geom:
                skipped += 1
                continue
            features.append({
                "type": "Feature",
                "geometry": geom,
                "properties": _props(item, channel),
            })
    payload = {
        "type": "FeatureCollection",
        "name": "tch_semantic_review_overlay",
        "metadata": {
            "generated_at": datetime.datetime.now().isoformat(timespec="seconds"),
            "source_dir": str(run_dir),
            "feature_count": len(features),
            "skipped_without_geometry": skipped,
            "note": "只含 tch_semantic 接收项；拒收项请用 tch_review_pack 查看 CSV。",
        },
        "features": features,
    }
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
    print("覆盖层: %s" % out)
    print("要素: %d；无坐标跳过: %d" % (len(features), skipped))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
