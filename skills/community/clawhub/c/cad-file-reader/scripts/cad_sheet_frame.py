#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""cad_sheet_frame.py — 按图签定位图幅并切分，输出「每张图一张表」。

为什么不用坐标空隙切
--------------------
`cad_scan --sheets auto` 与 `cad_hygiene` 都按空间空隙分簇，结果是分「簇」而不是
分「图」：T-3 有 11 张图却分出 11 个大小不一的簇，T-2 的变电站残留还被当成一个图框。
图幅的真实边界由**图签**决定——图号每张图出现一次，位置就在该图右下角。

判定顺序（拿不到就明说，不猜）
------------------------------
1. 图号文字锚点（如 T-3-1）：先剔除「图纸目录」里的图号（同一竖列、等距排列）。
2. 图签字段簇锚点（设计/制图/校核/审核/比例/图名）：没有图号时退回。
3. 两种都没有 → 明确报「无法按图签切分」，给出 `--rect` 人工指定方式。

红线
----
- 只读；不写回原图，不产生新的 DWG。
- 图幅范围是「图签锚点推算 + 实际实体收紧」，输出里同时给出两者，便于核对。
- 不出量，不替代人工确认图幅归属。
"""
from __future__ import annotations

import argparse
import collections
import csv
import json
import math
import re
import subprocess
import sys
import tempfile
from pathlib import Path

try:  # 脚本目录不在 sys.path 时（被当独立引导模块导入）退化为直接写 stderr
    from cad_common import swallow  # noqa: F401
except ImportError:  # pragma: no cover
    def swallow(where, exc):  # type: ignore[misc]
        import sys as _sys
        _sys.stderr.write(f"[降级] {where}：{type(exc).__name__}\n")


SKILL_DIR = Path(__file__).resolve().parent.parent
VENDOR = SKILL_DIR / "vendor"
if str(VENDOR) not in sys.path:
    sys.path.insert(0, str(VENDOR))

try:
    import ezdxf
except Exception as exc:  # pragma: no cover
    sys.stderr.write(
        f"[cad_sheet_frame] 缺少 ezdxf：{exc}\n"
        f"  → 运行 scripts/ensure_runtime.sh 或 scripts/install_vendor.sh\n"
    )
    raise SystemExit(3)

RULES_PATH = SKILL_DIR / "rules" / "sheet_frame.json"

DEFAULT_RULES = {
    "sheet_no_pattern": r"^[A-Za-z]{1,4}-\d{1,2}(?:-\d{1,3})?$",
    "index_detect": {"x_tol": 800, "min_count": 4, "y_spacing_cv_max": 0.35},
    "row_group": {"y_tol": 8000},
    "sheet_shape": {"height_over_width": 0.707, "ratio_tolerance": 0.25},
    "sheet_sizes_mm": [[1189, 841], [841, 594], [594, 420], [420, 297], [297, 210]],
    "unit_per_mm_candidates": [1, 10, 100],
    "name_keywords": ["图", "表", "大样", "详图", "布置", "剖面", "平面"],
    "name_max_len": 26,
    "name_search_radius": 60000,
    "title_block_margin": 3000,
    "max_sheet_width": 120000,
    "max_sheet_height": 90000,
    "below_title_block_margin": 12000,
    "signature_keywords": ["设计", "制图", "校核", "审核", "比例", "图名", "图号", "审定", "会签", "日期", "版本"],
}


def load_rules() -> dict:
    rules = json.loads(json.dumps(DEFAULT_RULES))
    if RULES_PATH.is_file():
        try:
            disk = json.loads(RULES_PATH.read_text(encoding="utf-8"))
            for key, val in disk.items():
                if isinstance(val, dict) and isinstance(rules.get(key), dict):
                    rules[key].update(val)
                else:
                    rules[key] = val
        except Exception as exc:
            sys.stderr.write(f"[cad_sheet_frame] 规则文件损坏，使用内置规则：{exc}\n")
    return rules


def entity_text(e) -> str:
    try:
        if e.dxftype() == "TEXT":
            return (e.dxf.text or "").strip()
        if e.dxftype() == "MTEXT":
            return (e.plain_text() or "").strip()
    except Exception:
        return ""
    return ""


def rep_point(e):
    """取实体代表点，用于归属判定。拿不到返回 None。"""
    t = e.dxftype()
    try:
        if t == "LINE":
            return ((e.dxf.start.x + e.dxf.end.x) / 2.0, (e.dxf.start.y + e.dxf.end.y) / 2.0)
        if t in ("ARC", "CIRCLE", "ELLIPSE"):
            return (e.dxf.center.x, e.dxf.center.y)
        if t == "LWPOLYLINE":
            pts = list(e.get_points("xy"))
            return (sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)) if pts else None
        if t == "POLYLINE":
            pts = [(v.dxf.location.x, v.dxf.location.y) for v in e.vertices]
            return (sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)) if pts else None
        if t in ("TEXT", "MTEXT", "INSERT", "ATTRIB", "POINT"):
            loc = e.dxf.insert if t != "POINT" else e.dxf.location
            return (loc.x, loc.y)
        if t == "SPLINE":
            cp = e.control_points
            return (cp[0][0], cp[0][1]) if len(cp) else None
    except Exception:
        return None
    return None


def load_dxf(path: Path) -> Path:
    """DWG 走 convert_dwg.sh 转临时 DXF；DXF 直接用。"""
    if path.suffix.lower() != ".dwg":
        return path
    tmp = Path(tempfile.mkdtemp(prefix="sheet_frame_")) / (path.stem + ".dxf")
    cmd = ["bash", str(SKILL_DIR / "scripts" / "convert_dwg.sh"), str(path),
           "--out", str(tmp), "--overwrite"]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if not tmp.exists():
        sys.stderr.write(f"[cad_sheet_frame] DWG 转 DXF 失败：\n{proc.stdout[-800:]}\n{proc.stderr[-800:]}\n")
        raise SystemExit(4)
    return tmp


def collect(doc):
    msp = doc.modelspace()
    entities = []  # (x, y, type, layer)
    texts = []     # (x, y, text, layer)
    for e in msp:
        p = rep_point(e)
        if p and p[0] is not None:
            entities.append((p[0], p[1], e.dxftype(), e.dxf.layer))
        t = entity_text(e)
        if t:
            try:
                texts.append((e.dxf.insert.x, e.dxf.insert.y, t, e.dxf.layer))
            except Exception as exc:  # noqa: BLE001 - 记录后降级，由 swallow() 记账
                swallow("collect", exc)
    return entities, texts


def find_anchors(texts, rules):
    """图号锚点；同时把「图纸目录」里的图号剔出去。"""
    pattern = re.compile(rules["sheet_no_pattern"])
    cands = [(x, y, t) for x, y, t, _ in texts if pattern.match(t)]
    cfg = rules["index_detect"]

    # 按 x 聚成竖列，再判断列内 y 是否等距 —— 等距竖列就是目录表
    groups = []
    for c in sorted(cands, key=lambda c: c[0]):
        placed = False
        for g in groups:
            if abs(g["x"] - c[0]) <= cfg["x_tol"]:
                g["items"].append(c)
                placed = True
                break
        if not placed:
            groups.append({"x": c[0], "items": [c]})

    index_groups, anchors = [], []
    for g in groups:
        items = sorted(g["items"], key=lambda c: -c[1])
        ys = [i[1] for i in items]
        is_index = False
        spacing_cv = None
        if len(items) >= cfg["min_count"]:
            diffs = [abs(ys[i] - ys[i + 1]) for i in range(len(ys) - 1)]
            mean = sum(diffs) / len(diffs) if diffs else 0
            if mean > 0:
                var = sum((d - mean) ** 2 for d in diffs) / len(diffs)
                spacing_cv = math.sqrt(var) / mean
                if spacing_cv <= cfg["y_spacing_cv_max"]:
                    is_index = True
        if is_index:
            index_groups.append({"x": round(g["x"]), "count": len(items),
                                 "sheet_nos": [i[2] for i in items],
                                 "y_spacing": round(mean), "spacing_cv": round(spacing_cv, 3),
                                 "y_min": min(ys), "y_max": max(ys)})
        else:
            anchors.extend(items)

    # 间距过滤：真实图幅的图签不可能挨得比 8k 还近。T-2 的 5 个图号挤在 400 单位
    # 的横排里（图纸目录），先按间距剔除，否则会切出 300×1174 的假图幅。
    min_gap = float(cfg.get("min_anchor_spacing", 8000))
    kept_by_gap = []
    for a in anchors:
        near = [b for b in anchors if b is not a and abs(b[1] - a[1]) < 2000 and abs(b[0] - a[0]) < min_gap]
        if near:
            continue
        kept_by_gap.append(a)
    crowded = sorted({a[2] for a in anchors if a not in kept_by_gap})
    anchors = kept_by_gap

    # 目录白名单：图号格式（T-3-1、M-1、GZ-1）对材料代号同样成立，单靠正则会把
    # 图例编号当图签。图纸目录里的图号才是权威清单，用它把锚点收敛回来。
    known = {n for g in index_groups for n in g["sheet_nos"]}
    suspects = []
    if known:
        kept = [a for a in anchors if a[2] in known]
        suspects = sorted({a[2] for a in anchors if a[2] not in known})
        anchors = kept
    return anchors, index_groups, suspects, crowded


def group_rows(anchors, tol):
    rows = []
    for a in sorted(anchors, key=lambda a: -a[1]):
        for r in rows:
            if abs(r["y"] - a[1]) <= tol:
                r["items"].append(a)
                r["y"] = sum(i[1] for i in r["items"]) / len(r["items"])
                break
        else:
            rows.append({"y": a[1], "items": [a]})
    for r in rows:
        r["items"].sort(key=lambda a: a[0])
    return rows


def expand_left(points, anchor_x, row_y, margin, max_height, gap_tol=15000.0, bin_size=500):
    """从锚点向左沿内容外扩，遇到大于 gap_tol 的空档停止。

    首幅没有左邻居可参照，只能靠内容找边界。图纸内部也有空档（实测 T-3-1
    内部有 8.5k 的空白），所以阈值取 15k：既能跨过图内空白，又不会伸到
    隔壁的图纸目录或上一张图上。
    """
    bins = sorted({int(x // bin_size) * bin_size for (x, y) in points
                   if row_y - margin - 9000 <= y <= row_y + max_height and x < anchor_x})
    if not bins:
        return anchor_x - margin
    start = anchor_x
    for b in reversed(bins):
        if start - b <= gap_tol:
            start = b
        else:
            break
    return start - bin_size


def build_cells(rows, rules, points=None, index_groups=None):
    """由图签锚点推每个图幅的范围。

    分界取「锚点 + 右侧边距」而不是相邻锚点中点
    ------------------------------------------
    图签在图幅右下角，图号离图框右边缘只有 2~5 mm。所以本幅内容的右边界是
    anchor + margin，下一幅从下一条分界开始。中点法只在各幅等宽时成立；
    T-3 前 3 张 A2、后 7 张 A4，中点法会把 A2 的右侧内容划给下一张、
    又把下一张左侧内容划走，实测把两张图挤成了 2 个实体。

    y 范围给足上限
    --------------
    同排图幅高度差异大（实测有内容在锚点下方 7k），按幅面比例推高度会切掉内容，
    最终范围由实际实体收紧，只保证上下不越到相邻排。
    """
    margin = float(rules.get("title_block_margin", 3000))
    max_height = float(rules.get("max_sheet_height", 90000))
    max_back = float(rules.get("max_sheet_width", 120000))
    below_margin = float(rules.get("below_title_block_margin", 12000))
    points = points or []
    row_ys = sorted({r["y"] for r in rows}, reverse=True)

    cells = []
    for row in rows:
        items = row["items"]
        xs = [a[0] for a in items]
        # 下方不得越过与本排相邻排的中线
        lower = [y for y in row_ys if y < row["y"] - 1]
        bottom = row["y"] - below_margin
        if lower:
            bottom = max(bottom, (row["y"] + max(lower)) / 2.0)
        bounds = []
        for i, a in enumerate(items):
            bound = a[0] + margin
            if i + 1 < len(items):
                bound = min(bound, (a[0] + xs[i + 1]) / 2.0)
            bounds.append(bound)
        for i, a in enumerate(items):
            right = bounds[i]
            if i > 0:
                left = bounds[i - 1]
            else:
                left = max(expand_left(points, a[0], row["y"], margin, max_height), a[0] - max_back)
            width = max(right - left, 1000.0)
            cells.append({
                "anchor": a, "sheet_no": a[2],
                "rect": (left, bottom, right, row["y"] + max_height),
                "row_y": row["y"], "spacing": width,
            })
    return cells


def natural_key(no: str):
    """T-3-2 排在 T-3-10 前面。"""
    return [int(t) if t.isdigit() else t for t in re.split(r"(\d+)", no or "")]


def pick_cell(x, y, cells):
    for c in cells:
        l, b, r, t = c["rect"]
        if l <= x < r and b <= y < t:
            return c, 0.0
    best, best_d = None, float("inf")
    for c in cells:
        l, b, r, t = c["rect"]
        dx = max(l - x, 0, x - r)
        dy = max(b - y, 0, y - t)
        d = math.hypot(dx, dy)
        if d < best_d:
            best, best_d = c, d
    return best, best_d


def guess_sheet_size(bbox, rules):
    w = bbox[2] - bbox[0]
    h = bbox[3] - bbox[1]
    if w <= 0 or h <= 0:
        return None
    best = None
    for upm in rules["unit_per_mm_candidates"]:
        for sw, sh in rules["sheet_sizes_mm"]:
            dw, dh = sw * upm, sh * upm
            ratio = max(w / dw, dw / w)
            ratio_h = max(h / dh, dh / h)
            score = ratio + ratio_h
            if best is None or score < best[0]:
                best = (score, sw, sh, upm)
    score, sw, sh, upm = best
    tol = 0.5
    if score / 2 - 1 <= tol:
        label = {(1189, 841): "A0", (841, 594): "A1", (594, 420): "A2",
                 (420, 297): "A3", (297, 210): "A4"}.get((sw, sh), f"{sw}x{sh}")
        return f"{label}（约 {sw}×{sh} mm，1 单位≈1/{upm} mm）"
    return f"非标准幅面（{w:.0f}×{h:.0f} 图形单位）"


def find_name(anchor, texts, rules):
    x, y = anchor[0], anchor[1]
    kws = rules["name_keywords"]
    radius = rules["name_search_radius"]
    best = None
    for tx, ty, t, _ in texts:
        if t == anchor[2]:
            continue
        if len(t) > rules["name_max_len"] or not any(k in t for k in kws):
            continue
        d = math.hypot(tx - x, ty - y)
        if d > radius:
            continue
        if best is None or d < best[0]:
            best = (d, t)
    return best[1] if best else ""


def main() -> int:
    ap = argparse.ArgumentParser(description="按图签定位图幅并切分")
    ap.add_argument("input", help="DWG 或 DXF")
    ap.add_argument("--out-dir", default=".", help="输出目录")
    ap.add_argument("--prefix", default="", help="输出文件名前缀")
    ap.add_argument("--rect", action="append", default=[], metavar="x0,y0,x1,y1[:图号]",
                    help="人工指定图幅范围，可重复；给出后不再自动定位")
    ap.add_argument("--compare", help="另取一份 DWG/DXF，比对图号集合（找缺图）")
    ap.add_argument("--list", action="store_true", help="只列锚点与目录识别结果")
    args = ap.parse_args()

    rules = load_rules()
    src = Path(args.input).expanduser()
    if not src.is_file():
        sys.stderr.write(f"[cad_sheet_frame] 文件不存在：{src}\n")
        return 2
    dxf = load_dxf(src)
    doc = ezdxf.readfile(str(dxf))
    entities, texts = collect(doc)

    anchors, index_groups, suspects, crowded = find_anchors(texts, rules)
    anchor_source = "图号文字" if anchors else "无"
    # 只认图号锚点。曾用「图签字段簇」兜底，但 T-2 的图签已被打散，兜底抓到的是
    # 图纸目录表头和别项目残留在原点的图签，切出 1540×7252 与 21139×81878 两个假图幅，
    # 反而误导。没有图号就明确报切不了。

    if args.list:
        print(f"实体 {len(entities)} / 文字 {len(texts)}")
        print(f"目录列（已排除）{len(index_groups)} 组：")
        for g in index_groups:
            print(f"  x≈{g['x']}  {g['count']} 条  行距≈{g['y_spacing']}  变异系数={g['spacing_cv']}")
            print(f"     {', '.join(g['sheet_nos'])}")
        print(f"图签锚点 {len(anchors)} 个（来源：{anchor_source}）")
        if suspects:
            print(f"疑似非图号、已排除：{', '.join(suspects)}")
        if crowded:
            print(f"间距过小、疑似目录/清单，已排除：{', '.join(crowded)}")
        for a in sorted(anchors, key=lambda a: (-a[1], a[0])):
            print(f"  x={a[0]:>9.0f} y={a[1]:>9.0f}  {a[2]}")
        return 0

    notes: list[str] = []
    if suspects:
        notes.append(f"按目录白名单排除了 {len(suspects)} 个疑似非图号（材料代号/图例编号）："
                     f"{'、'.join(suspects[:8])}{' 等' if len(suspects) > 8 else ''}")
    cells = []
    if args.rect:
        anchor_source = "人工 --rect"
        for spec in args.rect:
            body, _, no = spec.partition(":")
            nums = [float(v) for v in body.split(",")]
            if len(nums) != 4:
                sys.stderr.write(f"[cad_sheet_frame] --rect 需要 4 个数字：{spec}\n")
                return 2
            cells.append({"anchor": (nums[0], nums[3], no or "(人工)"), "sheet_no": no or "(人工)",
                          "rect": (min(nums[0], nums[2]), min(nums[1], nums[3]),
                                   max(nums[0], nums[2]), max(nums[1], nums[3])),
                          "row_y": min(nums[1], nums[3]), "spacing": abs(nums[2] - nums[0])})
    else:
        if not anchors:
            reasons = []
            if crowded:
                reasons.append(f"{len(crowded)} 个图号间距过小，判为目录/清单（{'、'.join(crowded[:6])}）")
            if suspects:
                reasons.append(f"{len(suspects)} 个不在目录清单内，判为非图号（{'、'.join(suspects[:6])}）")
            if index_groups:
                reasons.append(f"识别到 {len(index_groups)} 处图纸目录")
            detail = "；".join(reasons) if reasons else "整份图里没有匹配图号格式的文字"
            notes.append("**无法按图签切分**：没有可用的图号锚点——" + detail +
                         "。这通常意味着图框被打散或图号被删（套图改图的常见结果）。"
                         "替代做法：① 用 --rect x0,y0,x1,y1:图号 人工指定图幅；"
                         "② 改走 PDF 通道按页切；③ 先向设计院索取图框完整的 DWG。")
        rows = group_rows(anchors, rules["row_group"]["y_tol"])
        cells = build_cells(rows, rules, [(x, y) for (x, y, _t, _l) in entities], index_groups)

    # 归属
    for c in cells:
        c["entities"] = 0
        c["texts"] = 0
        c["bbox"] = None
        c["nos"] = collections.Counter()
    outside = []
    index_boxes = [(g["x"] - 6000, g.get("y_min", 0) - 3000, g["x"] + 6000, g.get("y_max", 0) + 3000)
                   for g in index_groups]

    def in_index(x, y):
        return any(b[0] <= x <= b[2] and b[1] <= y <= b[3] for b in index_boxes)

    index_hits = 0
    for (x, y, t, layer) in entities:
        if in_index(x, y):
            index_hits += 1
            continue
        c, d = pick_cell(x, y, cells) if cells else (None, 0)
        if c is None:
            outside.append((x, y, t))
            continue
        if d > 0:
            outside.append((x, y, t))
            continue
        c["entities"] += 1
        c["bbox"] = (x, y, x, y) if c["bbox"] is None else (
            min(c["bbox"][0], x), min(c["bbox"][1], y), max(c["bbox"][2], x), max(c["bbox"][3], y))
    for (x, y, t, layer) in texts:
        if not cells:
            outside.append((x, y, "TEXT"))
            continue
        c, d = pick_cell(x, y, cells)
        if c is None or d > 0:
            outside.append((x, y, "TEXT"))
            continue
        c["texts"] += 1
        if re.match(rules["sheet_no_pattern"], t) and t not in suspects:
            c["nos"][t] += 1
        c["bbox"] = (x, y, x, y) if c["bbox"] is None else (
            min(c["bbox"][0], x), min(c["bbox"][1], y), max(c["bbox"][2], x), max(c["bbox"][3], y))

    for c in cells:
        c["name"] = find_name(c["anchor"], texts, rules)
        c["size_hint"] = guess_sheet_size(c["bbox"], rules) if c["bbox"] else "无实体"

    # 异常
    for c in cells:
        if c["entities"] == 0:
            notes.append(f"{c['sheet_no']}：图幅内没有实体，锚点可能落在图外，或该图号为目录残留")
        multi = [n for n, cnt in c["nos"].items() if n != c["sheet_no"]]
        if multi:
            notes.append(f"{c['sheet_no']}：同一范围内出现其他图号 {multi}，切分边界可能偏了")
        if not c["name"]:
            notes.append(f"{c['sheet_no']}：图幅内未找到图名（{rules['name_max_len']} 字内的中文短串）")

    # 可信性闸门：切出来的图幅若普遍只有几百单位，说明「锚点」其实在目录表或图例里，
    # 这种结果必须拦住，不能当成 10 张图交出去。
    min_extent = float(rules.get("min_sheet_extent", 15000))
    tiny = [c for c in cells if not c["bbox"] or
            (c["bbox"][2] - c["bbox"][0]) < min_extent or (c["bbox"][3] - c["bbox"][1]) < min_extent * 0.5]
    unreliable = bool(cells) and len(tiny) == len(cells)
    if unreliable:
        notes.insert(0, "切分结果不可信：所有图幅都小于 "
                        f"{min_extent:.0f} 图形单位，锚点很可能落在图纸目录/图例上。"
                        "请改用 --rect x0,y0,x1,y1:图号 人工指定，或改走 PDF 通道。")
    elif tiny:
        notes.append(f"{len(tiny)} 张图幅范围偏小（小于 {min_extent:.0f} 单位）："
                     + "、".join(c["sheet_no"] for c in tiny))

    # 图号集合比对
    diff_lines = []
    if args.compare:
        other = Path(args.compare).expanduser()
        odxf = load_dxf(other)
        odoc = ezdxf.readfile(str(odxf))
        _, otexts = collect(odoc)
        oanchors, oindex, _osuspects, _ocrowded = find_anchors(otexts, rules)
        mine = {c["sheet_no"] for c in cells if c["sheet_no"]}
        theirs = {a[2] for a in oanchors}
        if not theirs and oindex:
            theirs = {n for g in oindex for n in g["sheet_nos"]}
            notes.append(f"比对件只有目录、没有图签锚点，图号取自目录：{len(theirs)} 条")
        if not mine and index_groups:
            mine = {n for g in index_groups for n in g["sheet_nos"]}
        diff_lines = [
            ("仅本文件有", sorted(mine - theirs, key=natural_key)),
            ("仅比对件有", sorted(theirs - mine, key=natural_key)),
            ("两者都有", sorted(mine & theirs, key=natural_key)),
        ]
        if not theirs:
            notes.append("比对件里没有可用的图号锚点，无法比对图号（对方可能图框被打散，"
                         "见它自己的切分报告）。")
        if mine and theirs and not (mine & theirs):
            notes.append("两份文件的图号没有任何交集，很可能不是同一分册（比如拿总图分册比基础分册），"
                         "比对结果无参考价值；请比对同一分册的两版。")

    out_dir = Path(args.out_dir).expanduser()
    out_dir.mkdir(parents=True, exist_ok=True)
    prefix = args.prefix or src.stem
    md_path = out_dir / f"{prefix}.sheets.md"
    json_path = out_dir / f"{prefix}.sheets.json"
    csv_path = out_dir / f"{prefix}.sheets.csv"

    lines = [f"# 图幅切分 · {src.name}", ""]
    lines.append(f"- 来源：`{src}`")
    lines.append(f"- 实体 {len(entities)} 条 / 文字 {len(texts)} 条")
    lines.append(f"- 锚点依据：**{anchor_source}**，图幅 {len(cells)} 张")
    if index_groups:
        total = sum(g["count"] for g in index_groups)
        lines.append(f"- 已排除图纸目录 {len(index_groups)} 处（图号 {total} 条，同列等距排列）")
    lines.append("")
    if unreliable:
        lines.append("> **警告：切分结果不可信**，下表仅用于排查，不能作为图幅清单使用。")
        lines.append("")
    if cells:
        lines += ["| 图号 | 图名 | 实体 | 文字 | 范围 x0,y0 → x1,y1 | 幅面 |",
                  "|---|---|---|---|---|---|"]
        for c in sorted(cells, key=lambda c: (-c["row_y"], c["anchor"][0])):
            b = c["bbox"] or (0, 0, 0, 0)
            lines.append(f"| {c['sheet_no']} | {c['name'] or '—'} | {c['entities']} | {c['texts']} "
                         f"| {b[0]:.0f},{b[1]:.0f} → {b[2]:.0f},{b[3]:.0f} | {c['size_hint']} |")
        lines.append("")
    if outside and cells:
        lines.append(f"- 图幅外的实体/文字：**{len(outside)}** 条"
                     f"（可能是游离详图、残留内容或图幅边界估算偏差）")
        buckets = collections.Counter((int(o[0] // 50000) * 50000, int(o[1] // 50000) * 50000)
                                      for o in outside)
        for (cx, cy), n in buckets.most_common(6):
            lines.append(f"  - 区域 x≈{cx} y≈{cy}：{n} 条")
        samples = [o for o in outside if o[2] == "TEXT"][:5]
        if samples:
            lines.append(f"  - 样本：{', '.join(f'({o[0]:.0f},{o[1]:.0f})' for o in samples)}")
        lines.append("")
    if diff_lines:
        lines += ["## 图号比对", ""]
        for label, vals in diff_lines:
            lines.append(f"- {label}：{len(vals)} 个 {('、'.join(vals)) if vals else ''}")
        lines.append("")
    if notes:
        lines += ["## 需要复核", ""]
        for n in notes:
            lines.append(f"- {n}")
    md_path.write_text("\n".join(lines) + "\n", encoding="utf-8")

    payload = {
        "source": str(src),
        "anchor_source": anchor_source,
        "entity_count": len(entities),
        "text_count": len(texts),
        "index_groups": index_groups,
        "outside_count": len(outside),
        "diff": [{"label": l, "sheet_nos": v} for l, v in diff_lines],
        "notes": notes,
        "sheets": [{
            "sheet_no": c["sheet_no"], "name": c["name"], "entities": c["entities"],
            "texts": c["texts"], "bbox": [round(v, 1) for v in (c["bbox"] or (0, 0, 0, 0))],
            "size_hint": c["size_hint"], "anchor": [round(c["anchor"][0]), round(c["anchor"][1])],
        } for c in cells],
    }
    json_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    with csv_path.open("w", newline="", encoding="utf-8-sig") as fh:
        w = csv.writer(fh)
        w.writerow(["图号", "图名", "实体数", "文字数", "x0", "y0", "x1", "y1", "幅面", "锚点x", "锚点y"])
        for c in cells:
            b = c["bbox"] or (0, 0, 0, 0)
            w.writerow([c["sheet_no"], c["name"], c["entities"], c["texts"],
                        round(b[0]), round(b[1]), round(b[2]), round(b[3]),
                        c["size_hint"], round(c["anchor"][0]), round(c["anchor"][1])])

    if unreliable:
        print("[cad_sheet_frame] 警告：切分结果不可信（图幅过小），请看报告中的复核项")
    print(f"[cad_sheet_frame] {src.name}：{len(cells)} 张图，锚点来源 {anchor_source}，"
          f"图幅外 {len(outside)} 条，复核项 {len(notes)} 条")
    print(f"  → {md_path}")
    print(f"  → {json_path}")
    print(f"  → {csv_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())