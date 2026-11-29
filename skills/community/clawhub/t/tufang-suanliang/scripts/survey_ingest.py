#!/usr/bin/env python3
"""测绘点数据接入：全站仪 dat / RTK csv / txt 点表 → 统一点位契约。

内部坐标约定（全技能唯一标准，写死不容更改）：
    x = 东坐标（Easting，图纸上的 Y）
    y = 北坐标（Northing，图纸上的 X）
    z = 高程

国内测量文件最常见的坑正是 X/Y 命名与图纸相反，以及东坐标带不带带号前缀。
本脚本自动判定列序但默认标记为「未确认」，需用户复核一次，避免猜对了就默默往下跑。

退出码
  0   解析成功
  21  文件不可读或无可识别数据行
  23  只读到高程、无平面坐标（不能建面，只能做高程校核）
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import statistics
import sys
from pathlib import Path

SPEC = "survey-points/v1"
EXIT_OK = 0
EXIT_NO_DATA = 21
EXIT_Z_ONLY = 23

ENCODINGS = ("utf-8-sig", "utf-8", "gbk", "gb18030")
SPLITTERS = (",", "\t", r"\s+")

NORTH_MIN, NORTH_MAX = 1_500_000, 6_500_000
EAST_MIN, EAST_MAX = 100_000, 1_000_000
EAST_ZONE_MIN, EAST_ZONE_MAX = 10_000_000, 99_000_000
Z_MIN, Z_MAX = -500, 9000


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def read_text(path: Path) -> tuple[str, str]:
    raw = path.read_bytes()
    for enc in ENCODINGS:
        try:
            return raw.decode(enc), enc
        except UnicodeDecodeError:
            continue
    return raw.decode("utf-8", errors="replace"), "utf-8(replace)"


def split_line(line: str) -> list[str]:
    import re

    for sep in SPLITTERS:
        if sep == r"\s+":
            parts = re.split(r"\s+", line.strip())
        else:
            parts = line.split(sep)
        if len(parts) > 1:
            return [p.strip() for p in parts if p.strip() != ""]
    return [line.strip()]


def to_float(token: str) -> float | None:
    try:
        return float(token)
    except (TypeError, ValueError):
        return None


def classify_planar(columns: list[list[float]]) -> dict:
    """根据数值值域判定哪一列是东坐标、哪一列是北坐标。

    国内常用投影坐标的量级差异是可靠的判据：
      北坐标   约 1.5e6 ~ 6.5e6（纬度 20°~54°）
      东坐标   去掉带号后约 1e5 ~ 1e6（中央子午线附近 500000）
      东坐标带号时约 3e7 ~ 4e7（38xxxxxx / 39xxxxxx）
    两者区间不重叠，因此不依赖列名即可判定。
    """
    scores = []
    for idx, col in enumerate(columns):
        vals = [v for v in col if v is not None]
        if not vals:
            scores.append((idx, 0.0, "empty"))
            continue
        med = statistics.median(vals)
        if NORTH_MIN <= med <= NORTH_MAX and abs(med) >= 1_000_000:
            hit = sum(1 for v in vals if NORTH_MIN <= v <= NORTH_MAX) / len(vals)
            scores.append((idx, hit, "north"))
        elif EAST_ZONE_MIN <= med <= EAST_ZONE_MAX:
            hit = sum(1 for v in vals if EAST_ZONE_MIN <= v <= EAST_ZONE_MAX) / len(vals)
            scores.append((idx, hit, "east_zone"))
        elif EAST_MIN <= med <= EAST_MAX:
            hit = sum(1 for v in vals if EAST_MIN <= v <= EAST_MAX) / len(vals)
            scores.append((idx, hit, "east"))
        else:
            scores.append((idx, 0.0, "other"))

    north = [s for s in scores if s[2] == "north"]
    east = [s for s in scores if s[2] in ("east", "east_zone")]
    if not north or not east:
        return {"ok": False, "reason": "值域内找不到北坐标与东坐标各一列"}
    n_idx = max(north, key=lambda s: s[1])
    e_idx = max(east, key=lambda s: s[1])
    if n_idx[0] == e_idx[0]:
        return {"ok": False, "reason": "同一列被判定为东、北坐标"}
    return {
        "ok": True,
        "x_index": e_idx[0],
        "y_index": n_idx[0],
        "east_kind": e_idx[2],
        "confidence": round(min(n_idx[1], e_idx[1]), 3),
    }


def pick_z(columns: list[list[float]], used: set[int]) -> int | None:
    """挑高程列。

    不能只看「有小数」：南方测绘/华测的点文件常带编码列（如 1.200 属性码），
    它也是小数且在合理值域内，会把高程列顶掉。因此排除常量列，并取最右候选
    ——国内点文件惯例把高程放在末列。
    """
    candidates: list[int] = []
    for idx, col in enumerate(columns):
        if idx in used:
            continue
        vals = [v for v in col if v is not None]
        if len(vals) < 2:
            continue
        if not all(Z_MIN <= v <= Z_MAX for v in vals):
            continue
        if statistics.pstdev(vals) < 1e-6:
            continue  # 常量列：编码、等级、图幅号
        candidates.append(idx)
    return candidates[-1] if candidates else None


def parse_file(path: Path, force_order: str | None) -> dict:
    text, enc = read_text(path)
    rows: list[list[str]] = []
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith(("#", "//", ";")):
            continue
        parts = split_line(line)
        if len(parts) < 2:
            continue
        if all(to_float(p) is None for p in parts):
            continue  # 表头行
        rows.append(parts)

    if not rows:
        return {"ok": False, "reason": "无可识别的数据行", "encoding": enc}

    width = statistics.mode([len(r) for r in rows]) if rows else 0
    rows = [r for r in rows if len(r) == width]

    columns: list[list[float]] = [[] for _ in range(width)]
    ids: list[str] = []
    for r in rows:
        for i in range(width):
            columns[i].append(to_float(r[i]))
        ids.append(r[0])

    numeric_cols = sum(1 for c in columns if sum(v is not None for v in c) >= len(rows) * 0.9)
    if numeric_cols < 2:
        z_only = False
        for col in columns:
            vals = [v for v in col if v is not None]
            if len(vals) >= len(rows) * 0.9 and all(Z_MIN <= v <= Z_MAX for v in vals):
                z_only = True
                break
        return {
            "ok": False,
            "reason": "只有一列数值，无法构成平面坐标（东、北各需一列）",
            "encoding": enc,
            "z_only": z_only,
            "row_count": len(rows),
        }

    order_note = ""
    if force_order:
        mapping = {"enz": (0, 1), "nez": (1, 0), "pt-enz": (1, 2), "pt-nez": (2, 1)}
        if force_order not in mapping:
            return {"ok": False, "reason": f"未知列序 {force_order}"}
        e_i, n_i = mapping[force_order]
        classified = {"ok": True, "x_index": e_i, "y_index": n_i, "east_kind": "east",
                      "confidence": 1.0}
        order_note = f"用户指定列序 {force_order}"
        # 用户手指定也可能指错，值域兜一道，错了要喊出来
        evals = [v for v in columns[e_i] if v is not None]
        nvals = [v for v in columns[n_i] if v is not None]
        e_med = statistics.median(evals) if evals else None
        n_med = statistics.median(nvals) if nvals else None
        e_ok = e_med is not None and (
            EAST_MIN <= e_med <= EAST_MAX or EAST_ZONE_MIN <= e_med <= EAST_ZONE_MAX
        )
        n_ok = n_med is not None and NORTH_MIN <= n_med <= NORTH_MAX
        if not e_ok or not n_ok:
            order_note += (
                f"（警告：指定列序后值域异常 E中位数={e_med} N中位数={n_med}，"
                "疑似列序给错，请核对首行）"
            )
    else:
        classified = classify_planar(columns)
        if not classified["ok"]:
            z_only = pick_z(columns, set())
            return {
                "ok": False,
                "reason": classified["reason"],
                "encoding": enc,
                "z_only": z_only is not None,
                "row_count": len(rows),
            }
        order_note = "按值域自动识别"

    x_i, y_i = classified["x_index"], classified["y_index"]
    z_i = pick_z(columns, {x_i, y_i})

    zone_prefix_applied = False
    zone = None
    points = []
    for r, row in enumerate(rows):
        x = columns[x_i][r]
        y = columns[y_i][r]
        z = columns[z_i][r] if z_i is not None else None
        if x is None or y is None:
            continue
        if x >= 10_000_000:
            zone = int(x // 1_000_000)
            x = x - zone * 1_000_000
            zone_prefix_applied = True
        points.append(
            {
                "id": ids[r],
                "x": round(x, 4),
                "y": round(y, 4),
                "z": round(z, 4) if z is not None else None,
                "code": row[1] if width >= 5 and to_float(row[1]) is None else None,
            }
        )

    valid = [p for p in points if p["z"] is not None]
    zs = [p["z"] for p in valid]
    stats = {
        "count": len(points),
        "with_z": len(valid),
        "z_min": round(min(zs), 3) if zs else None,
        "z_max": round(max(zs), 3) if zs else None,
        "z_std": round(statistics.pstdev(zs), 3) if len(zs) > 1 else None,
        "bbox": {
            "x": [round(min(p["x"] for p in points), 3), round(max(p["x"] for p in points), 3)]
            if points
            else None,
            "y": [round(min(p["y"] for p in points), 3), round(max(p["y"] for p in points), 3)]
            if points
            else None,
        },
    }

    dup = len(points) - len({(p["x"], p["y"]) for p in points})
    if dup:
        stats["duplicate_xy"] = dup

    return {
        "ok": True,
        "encoding": enc,
        "column_order": (
            f"{'点号,' if width >= 3 else ''}E={x_i},N={y_i},Z={z_i}"
            f"（{classified.get('east_kind')}，{order_note}）"
        ),
        "column_order_confirmed": bool(force_order),
        "zone_prefix_applied": zone_prefix_applied,
        "zone": zone,
        "confidence": classified.get("confidence"),
        "points": points,
        "stats": stats,
    }


def cmd_ingest(args: argparse.Namespace) -> int:
    path = Path(args.input)
    if not path.exists():
        print(f"文件不存在：{path}")
        return EXIT_NO_DATA

    res = parse_file(path, args.order)
    if not res.get("ok"):
        if res.get("z_only"):
            print(f"只读到高程，无平面坐标：{res['reason']}")
            print("用途受限：仅能做高程校核与水准闭合，不能建原地面。")
            print("请补完整点文件（含东坐标、北坐标、高程），或改用 --order 指定列序。")
            return EXIT_Z_ONLY
        print(f"解析失败：{res['reason']}")
        return EXIT_NO_DATA

    stats = res["stats"]
    source_files = [
        {
            "path": str(path),
            "sha256": sha256_file(path),
            "format": path.suffix.lstrip(".").lower(),
            "source_type": args.source_type,
            "points": stats["count"],
            "column_order": res["column_order"],
            "column_order_confirmed": res["column_order_confirmed"],
            "zone_prefix_applied": res["zone_prefix_applied"],
            "parser_note": f"编码 {res['encoding']}；识别置信度 {res.get('confidence')}",
        }
    ]

    payload = {
        "spec": SPEC,
        "source_type": args.source_type,
        "source_files": source_files,
        "point_count": stats["count"],
        "points": res["points"],
        "stats": stats,
    }

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"点位已解析：{out}")
    print(f"点数 {stats['count']}（含高程 {stats['with_z']}），编码 {res['encoding']}")
    print(f"列序判定：{res['column_order']}")
    print(f"高程范围 {stats['z_min']} ~ {stats['z_max']}m，标准差 {stats['z_std']}m")
    if res["zone_prefix_applied"]:
        print(f"已剥离带号前缀 {res['zone']}（东坐标恢复为 6 位），需与图纸坐标核对")
    if not res["column_order_confirmed"]:
        print("列序为自动识别且未确认：请核对首行点位后加 --order 重跑（enz / nez / pt-enz / pt-nez）")
    if stats.get("duplicate_xy"):
        print(f"发现 {stats['duplicate_xy']} 个重复平面点，建面前将按保留最新处理")
    if stats["z_std"] is not None and stats["z_std"] < 0.05:
        print("警告：高程标准差极小，疑似整平后测量或非地形点，须确认为原始地貌")
    return EXIT_OK


def main() -> int:
    p = argparse.ArgumentParser(description="测绘点数据接入")
    p.add_argument("input")
    p.add_argument("--out", required=True)
    p.add_argument("--source-type", default="rtk",
                   choices=["rtk", "total_station", "leveling", "drone", "pointcloud", "unknown"])
    p.add_argument("--order", default=None,
                   choices=["enz", "nez", "pt-enz", "pt-nez"],
                   help="显式指定列序；不给则按值域自动识别并标记未确认")
    args = p.parse_args()
    return cmd_ingest(args)


if __name__ == "__main__":
    sys.exit(main())
