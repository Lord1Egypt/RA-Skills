#!/usr/bin/env python3
"""Render a static WGS84 map from OpenStreetMap tiles and simple JSON overlays.

Requires Pillow and network access to tile.openstreetmap.org.

Input JSON (all coordinates are WGS84 [lat, lon]):
{
  "title": "可行通勤区域",
  "subtitle": "工作日 08:00 | 单程 <= 45 分钟",
  "note": "仅筛选，不代表房源",
  "out": "feasible-area.png",
  "width": 1400,
  "height": 1000,
  "points": [
    {"lat": 31.20, "lon": 121.60, "label": "公司", "kind": "company"},
    {"lat": 31.21, "lon": 121.59, "label": "张江", "kind": "station", "number": 1},
    {"lat": 31.22, "lon": 121.58, "label": "XX小区", "kind": "residence", "number": 1},
    {"lat": 31.23, "lon": 121.57, "label": "XX菜场", "kind": "market"}
  ],
  "polygons": [
    {"points": [[31.20, 121.60], [31.21, 121.60], [31.21, 121.59]],
     "label": "可行区域", "kind": "feasible"}
  ]
}

Point kinds: company, station, alight, hub, interchange, residence, market,
supermarket, mall. "hub" means a transfer hub (major boarding station);
"interchange" means an ordinary transfer station.
Polygon kinds: feasible, hub_fallback, residential, other. Use hub_fallback for
the part that is feasible only by boarding at a major transfer hub.

Usage:
    python render_map.py input.json
    python render_map.py input.json --cache-dir .tile-cache

If OSM tiles are unreachable, the script saves an overlay-only image and exits
with code 4. `--offline` is for layout tests: it intentionally uses a gray
background and exits 0. An overlay-only image is not a finished base map.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import sys
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path

try:
    from PIL import Image, ImageDraw, ImageFont
except ImportError as exc:  # pragma: no cover - depends on the host environment
    raise SystemExit("需要 Pillow：pip install Pillow") from exc

TILE = 256
UA = "dsh-rental-commute-map/1.0 (local research; static maps only)"
TILE_URL = "https://tile.openstreetmap.org/{z}/{x}/{y}.png"

POINT_STYLE = {
    "company": ("#d7263d", "公", 15),
    "station": ("#1f6fb2", "站", 11),
    "alight": ("#78b7e8", "下", 10),
    "hub": ("#f08c00", "换", 12),
    "interchange": ("#858585", "换", 11),
    "residence": ("#6a4c93", "居", 13),
    "market": ("#2a9d8f", "菜", 11),
    "supermarket": ("#1d70b8", "超", 11),
    "mall": ("#e76f51", "购", 11),
}
POINT_LABELS = {
    "company": "公司",
    "station": "上车站",
    "alight": "下车站",
    "hub": "换乘大站（建议前移）",
    "interchange": "普通换乘站",
    "residence": "居民聚集区",
    "market": "菜市场",
    "supermarket": "超市",
    "mall": "购物中心",
}
POLYGON_STYLE = {
    "feasible": ("#2e9d5b", 42, "#17643a"),
    "hub_fallback": ("#f4a261", 46, "#a15c00"),
    "residential": ("#7b5aa6", 28, "#5b3f83"),
    "other": ("#8a8a8a", 20, "#5a5a5a"),
}
POLYGON_LABELS = {
    "feasible": "可行区域",
    "hub_fallback": "仅大站上车备选",
    "residential": "居民聚集区",
    "other": "其他",
}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", help="JSON input file")
    parser.add_argument("--cache-dir", default=None, help="tile cache directory")
    parser.add_argument("--offline", action="store_true", help="do not fetch tiles; use gray basemap")
    return parser.parse_args()


def find_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    names = (
        ["C:/Windows/Fonts/msyhbd.ttc", "C:/Windows/Fonts/simhei.ttf"]
        if bold
        else ["C:/Windows/Fonts/msyh.ttc", "C:/Windows/Fonts/simhei.ttf"]
    )
    names += [
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc" if bold else "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
        "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc",
        "/System/Library/Fonts/PingFang.ttc",
    ]
    for name in names:
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default()


def world_px(lat: float, lon: float, zoom: int) -> tuple[float, float]:
    size = TILE * (2**zoom)
    x = (lon + 180.0) / 360.0 * size
    sin_lat = math.sin(math.radians(lat))
    y = (0.5 - math.log((1.0 + sin_lat) / (1.0 - sin_lat)) / (4.0 * math.pi)) * size
    return x, y


def hex_rgba(value: str, alpha: int | None = None) -> tuple[int, int, int, int]:
    value = value.lstrip("#")
    r, g, b = (int(value[i : i + 2], 16) for i in (0, 2, 4))
    return r, g, b, (255 if alpha is None else alpha)


def read_payload(path: Path) -> dict:
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise SystemExit("输入 JSON 最外层必须是对象")
    return data


def collect_extent(payload: dict) -> tuple[float, float, float, float]:
    lats: list[float] = []
    lons: list[float] = []
    for point in payload.get("points", []):
        lats.append(float(point["lat"]))
        lons.append(float(point["lon"]))
    for polygon in payload.get("polygons", []):
        for lat, lon in polygon.get("points", []):
            lats.append(float(lat))
            lons.append(float(lon))
    if not lats:
        raise SystemExit("至少需要一个点或一个多边形")
    return min(lats), max(lats), min(lons), max(lons)


def project(points: list[list[float]], zoom: int, left: float, top: float) -> list[tuple[float, float]]:
    result = []
    for lat, lon in points:
        x, y = world_px(float(lat), float(lon), zoom)
        result.append((x - left, y - top))
    return result


def fetch_tile(zoom: int, x: int, y: int, cache_dir: Path, offline: bool) -> Image.Image | None:
    if offline:
        return None
    key = hashlib.sha1(f"{zoom}/{x}/{y}".encode("ascii")).hexdigest()
    target = cache_dir / f"{key}.png"
    if target.exists():
        try:
            with Image.open(target) as image:
                return image.convert("RGB")
        except OSError:
            pass
    url = TILE_URL.format(z=zoom, x=x, y=y)
    request = urllib.request.Request(url, headers={"User-Agent": UA})
    for attempt in range(3):
        try:
            with urllib.request.urlopen(request, timeout=20) as response:
                raw = response.read()
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(raw)
            with Image.open(target) as image:
                return image.convert("RGB")
        except (OSError, urllib.error.URLError, TimeoutError):
            if attempt == 2:
                return None
            time.sleep(0.7 * (attempt + 1))
    return None


def build_basemap(
    payload: dict,
    zoom: int,
    left: float,
    top: float,
    width: int,
    height: int,
    cache_dir: Path,
    offline: bool,
) -> tuple[Image.Image, int, int]:
    image = Image.new("RGB", (width, height), "#e9ecef")
    failures = 0
    total = 0
    x0 = math.floor(left / TILE)
    y0 = math.floor(top / TILE)
    x1 = math.floor((left + width - 1) / TILE)
    y1 = math.floor((top + height - 1) / TILE)
    for x in range(x0, x1 + 1):
        for y in range(y0, y1 + 1):
            total += 1
            tile = fetch_tile(zoom, x, y, cache_dir, offline)
            if tile is None:
                failures += 1
                continue
            px = int(round(x * TILE - left))
            py = int(round(y * TILE - top))
            image.paste(tile, (px, py))
    return image, failures, total


def tile_endpoint_reachable(cache_dir: Path) -> bool:
    """Check a tiny tile once so a blocked network does not stall every tile."""
    target = cache_dir / "probe-0-0-0.png"
    if target.exists():
        return True
    request = urllib.request.Request(TILE_URL.format(z=0, x=0, y=0), headers={"User-Agent": UA})
    try:
        with urllib.request.urlopen(request, timeout=8) as response:
            raw = response.read()
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(raw)
        return True
    except (OSError, urllib.error.URLError, TimeoutError):
        return False


def choose_view(payload: dict, width: int, height: int) -> tuple[int, float, float]:
    card_h = 150
    margin_x = 48
    pad_top = card_h + 28
    pad_bottom = 86
    south, north, west, east = collect_extent(payload)

    zoom = int(payload.get("zoom", 0) or 0)
    if not zoom:
        zoom = 16
        while zoom > 6:
            x1, y1 = world_px(north, west, zoom)
            x2, y2 = world_px(south, east, zoom)
            if (x2 - x1) <= (width - 2 * margin_x) and (y2 - y1) <= (height - pad_top - pad_bottom):
                break
            zoom -= 1

    if payload.get("center"):
        center_lat, center_lon = (float(v) for v in payload["center"])
        cx, cy = world_px(center_lat, center_lon, zoom)
    else:
        x1, y1 = world_px(north, west, zoom)
        x2, y2 = world_px(south, east, zoom)
        # Center the data inside the area not covered by the title card.
        target_cx = width / 2.0
        target_cy = pad_top + (height - pad_top - pad_bottom) / 2.0
        cx = width / 2.0 + ((x1 + x2) / 2.0 - target_cx)
        cy = height / 2.0 + ((y1 + y2) / 2.0 - target_cy)
    left = cx - width / 2.0
    top = cy - height / 2.0
    return zoom, left, top


def draw_label_box(
    draw: ImageDraw.ImageDraw,
    xy: tuple[float, float],
    text: str,
    font: ImageFont.ImageFont,
    fill: str,
    text_color: str = "#1c1c1c",
    anchor_box: tuple[int, int, int, int] | None = None,
) -> tuple[int, int, int, int]:
    x, y = xy
    bbox = draw.textbbox((0, 0), text, font=font)
    w = bbox[2] - bbox[0]
    h = bbox[3] - bbox[1]
    box = (int(x) - 4, int(y) - 3, int(x) + w + 4, int(y) + h + 3)
    draw.rounded_rectangle(box, radius=5, fill=(255, 255, 255, 238), outline=hex_rgba(fill), width=2)
    draw.text((x, y), text, font=font, fill=text_color)
    return box


def intersects(a: tuple[int, int, int, int], b: tuple[int, int, int, int]) -> bool:
    return not (a[2] <= b[0] or b[2] <= a[0] or a[3] <= b[1] or b[3] <= a[1])


def draw_header(
    overlay: ImageDraw.ImageDraw,
    payload: dict,
    width: int,
    point_kinds: set[str],
    polygon_kinds: set[str],
    font_small: ImageFont.ImageFont,
    font_title: ImageFont.ImageFont,
    font_subtitle: ImageFont.ImageFont,
) -> int:
    title = str(payload.get("title", "通勤筛选地图"))
    subtitle = str(payload.get("subtitle", "WGS84 | OpenStreetMap"))
    left = 28
    top = 16

    legend: list[tuple[str, str]] = []
    if "feasible" in polygon_kinds:
        legend.append(("area", "优先区域（非大站）" if "hub_fallback" in polygon_kinds else "可行区域"))
    if "hub_fallback" in polygon_kinds:
        legend.append(("area-hub", "仅大站上车备选"))
    if "residential" in polygon_kinds:
        legend.append(("area-res", "居民区范围"))
    for kind in ("company", "station", "alight", "hub", "interchange", "residence", "market", "supermarket", "mall"):
        if kind in point_kinds:
            legend.append((kind, POINT_LABELS[kind]))

    x = left
    y = top + 74
    row_h = 24
    right_limit = width - 28
    placements: list[tuple[float, int, str, str]] = []
    for kind, label in legend:
        text_w = overlay.textlength(label, font=font_small)
        item_w = 30 + text_w + 18
        if x + item_w > right_limit:
            x = left
            y += row_h
        placements.append((x, y, kind, label))
        x += item_w

    header_bottom = (y + row_h + 8) if legend else (top + 70)
    overlay.rectangle((0, 0, width, header_bottom), fill=(255, 255, 255, 244))
    overlay.line((0, header_bottom, width, header_bottom), fill=(190, 190, 190, 255), width=1)
    draw_header_text(overlay, (left, top), title, font_title)
    draw_header_text(overlay, (left, top + 38), subtitle, font_subtitle, "#444444")

    for x, y, kind, label in placements:
        if kind == "area":
            overlay.rectangle((x, y + 5, x + 18, y + 16), fill=hex_rgba("#2e9d5b", 100), outline=hex_rgba("#17643a"))
        elif kind == "area-hub":
            overlay.rectangle((x, y + 5, x + 18, y + 16), fill=hex_rgba("#f4a261", 100), outline=hex_rgba("#a15c00"))
        elif kind == "area-res":
            overlay.rectangle((x, y + 5, x + 18, y + 16), fill=hex_rgba("#7b5aa6", 90), outline=hex_rgba("#5b3f83"))
        else:
            color = POINT_STYLE.get(kind, ("#555555", "", 10))[0]
            overlay.ellipse((x + 4, y + 5, x + 14, y + 15), fill=color, outline="white", width=2)
        overlay.text((x + 24, y), label, font=font_small, fill="#222222")
    return header_bottom


def draw_header_text(
    draw: ImageDraw.ImageDraw,
    xy: tuple[float, float],
    text: str,
    font: ImageFont.ImageFont,
    fill: str = "#111111",
) -> None:
    draw.text(xy, text, font=font, fill=fill)


def draw_scale_bar(
    draw: ImageDraw.ImageDraw,
    zoom: int,
    latitude: float,
    width: int,
    height: int,
    font: ImageFont.ImageFont,
) -> None:
    meters_per_pixel = 156543.03392 * math.cos(math.radians(latitude)) / (2**zoom)
    choices = (20, 50, 100, 200, 500, 1000, 2000, 5000, 10000, 20000, 50000)
    target_px = 130
    meters = choices[0]
    for candidate in choices:
        if candidate / meters_per_pixel <= 160:
            meters = candidate
        if candidate / meters_per_pixel > target_px and meters / meters_per_pixel >= 70:
            break
    pixels = max(20, meters / meters_per_pixel)
    left, bottom = 24, height - 38
    draw.rectangle((left - 8, bottom - 28, left + pixels + 18, bottom + 8), fill=(255, 255, 255, 225))
    draw.line((left, bottom, left + pixels, bottom), fill="#222222", width=3)
    draw.line((left, bottom - 5, left, bottom + 5), fill="#222222", width=2)
    draw.line((left + pixels, bottom - 5, left + pixels, bottom + 5), fill="#222222", width=2)
    label = f"{meters} m" if meters < 1000 else f"{meters // 1000} km"
    draw.text((left, bottom - 25), label, font=font, fill="#222222")


def draw_north_arrow(draw: ImageDraw.ImageDraw, width: int, top: int) -> None:
    x = width - 38
    y = top + 20
    draw.ellipse((x - 18, y - 4, x + 18, y + 32), fill=(255, 255, 255, 225), outline="#555555", width=1)
    draw.polygon([(x, y), (x - 8, y + 20), (x, y + 15), (x + 8, y + 20)], fill="#222222")
    draw.text((x - 4, y + 18), "N", font=find_font(11), fill="#111111")


def main() -> int:
    args = parse_args()
    source = Path(args.input).expanduser().resolve()
    payload = read_payload(source)
    width = int(payload.get("width", 1400))
    height = int(payload.get("height", 1000))
    if not (480 <= width <= 4096 and 360 <= height <= 4096):
        raise SystemExit("width/height 需在合理范围（480–4096）")

    zoom, left, top = choose_view(payload, width, height)
    cache = Path(args.cache_dir).expanduser() if args.cache_dir else Path(tempfile.gettempdir()) / "dsh-rental-map-tiles"
    online = not args.offline
    if online:
        online = tile_endpoint_reachable(cache)
    if not online and not args.offline:
        print("警告：无法连接 OSM 瓦片；只会画出覆盖层。", file=sys.stderr)
    basemap, failures, total = build_basemap(payload, zoom, left, top, width, height, cache, not online)

    image = basemap.convert("RGBA")
    overlay = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    font_small = find_font(14)
    font_label = find_font(15)
    font_badge = find_font(14, bold=True)
    font_title = find_font(27, bold=True)
    font_subtitle = find_font(15)

    polygon_kinds: set[str] = set()
    polygon_label_boxes: list[tuple[int, int, int, int]] = []
    for polygon in payload.get("polygons", []):
        kind = str(polygon.get("kind", "other"))
        polygon_kinds.add(kind)
        style = POLYGON_STYLE.get(kind, POLYGON_STYLE["other"])
        pts = project(polygon.get("points", []), zoom, left, top)
        if len(pts) < 3:
            continue
        draw.polygon(pts, fill=hex_rgba(style[0], style[1]))
        draw.line(pts + [pts[0]], fill=hex_rgba(style[2]), width=4, joint="curve")
        label = polygon.get("label")
        if label:
            cx = sum(p[0] for p in pts) / len(pts)
            cy = sum(p[1] for p in pts) / len(pts)
            bbox = draw.textbbox((0, 0), str(label), font=font_label)
            polygon_label_boxes.append(
                draw_label_box(draw, (cx - (bbox[2] - bbox[0]) / 2, cy - 12), str(label), font_label, style[2])
            )

    point_kinds = {str(p.get("kind", "station")) for p in payload.get("points", [])}
    header_bottom = draw_header(draw, payload, width, point_kinds, polygon_kinds, font_small, font_title, font_subtitle)
    header_rect = (0, 0, width, header_bottom + 6)

    placed: list[tuple[int, int, int, int]] = [header_rect, *polygon_label_boxes]
    foot_font = find_font(12)
    note = str(payload.get("note", ""))
    attribution = "© OpenStreetMap contributors"
    footer = note + (" | " if note and attribution else "") + attribution
    fb = draw.textbbox((0, 0), footer, font=foot_font)
    fw = fb[2] - fb[0]
    draw.rectangle((width - fw - 24, height - 30, width, height), fill=(255, 255, 255, 210))
    draw.text((width - fw - 12, height - 25), footer, font=foot_font, fill="#333333")
    placed.append((width - fw - 24, height - 30, width, height))
    if failures:
        message = "底图不可用（瓦片未取得）" if failures == total else "底图部分缺失（瓦片不可用）"
        draw.text((12, height - 25), message, font=foot_font, fill="#8b0000")

    south, north, _, _ = collect_extent(payload)
    draw_scale_bar(draw, zoom, (south + north) / 2.0, width, height, foot_font)
    draw_north_arrow(draw, width, header_bottom)

    # Draw markers. Company first so its label wins when labels collide.
    order = {"company": 0, "hub": 1, "interchange": 2, "station": 3, "alight": 4, "residence": 5, "market": 6, "supermarket": 7, "mall": 8}
    points = sorted(payload.get("points", []), key=lambda p: order.get(str(p.get("kind", "station")), 99))
    for point in points:
        kind = str(point.get("kind", "station"))
        color, badge, radius = POINT_STYLE.get(kind, ("#555555", "点", 10))
        x, y = world_px(float(point["lat"]), float(point["lon"]), zoom)
        x -= left
        y -= top
        draw.ellipse((x - radius, y - radius, x + radius, y + radius), fill=color, outline="white", width=2)
        symbol = str(point.get("number", badge))
        sb = draw.textbbox((0, 0), symbol, font=font_badge)
        draw.text((x - (sb[2] - sb[0]) / 2, y - (sb[3] - sb[1]) / 2 - 1), symbol, font=font_badge, fill="white")
        text = str(point.get("label", "")).strip()
        if not text:
            continue
        tb = draw.textbbox((0, 0), text, font=font_label)
        tw, th = tb[2] - tb[0], tb[3] - tb[1]
        offset = radius + 8
        candidates = [
            (x + offset, y - th / 2, (x + offset - 4, y - th / 2 - 3, x + offset + tw + 4, y + th / 2 + 3)),
            (x - offset - tw, y - th / 2, (x - offset - tw - 4, y - th / 2 - 3, x - offset + 4, y + th / 2 + 3)),
            (x - tw / 2, y - offset - th, (x - tw / 2 - 4, y - offset - th - 3, x + tw / 2 + 4, y - offset + 3)),
            (x - tw / 2, y + offset, (x - tw / 2 - 4, y + offset - 3, x + tw / 2 + 4, y + offset + th + 3)),
        ]
        chosen = None
        for tx, ty, box in candidates:
            if box[0] < 4 or box[1] < 4 or box[2] > width - 4 or box[3] > height - 4:
                continue
            if not any(intersects(box, other) for other in placed):
                chosen = (tx, ty, box)
                break
        if chosen is None:
            tx, ty, box = candidates[0]
            chosen = (tx, ty, box)
        draw_label_box(draw, (chosen[0], chosen[1]), text, font_label, color)
        placed.append(chosen[2])

    image = Image.alpha_composite(image, overlay).convert("RGB")
    out_value = payload.get("out")
    if not out_value:
        raise SystemExit("输入 JSON 缺少 out 输出路径")
    out = (source.parent / str(out_value)).resolve() if not os.path.isabs(str(out_value)) else Path(str(out_value)).resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    image.save(out, format="PNG", optimize=True)
    print(out)
    if failures and not args.offline:
        print(f"警告：{failures} 个瓦片未取得。", file=sys.stderr)
    if not args.offline and failures == total:
        return 4
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
