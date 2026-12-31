#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""构件几何落位候选（薄层）：墙双线/柱轮廓落轴网/梁线对/门窗洞口/楼梯栏杆成组。

边界：只输出构件级几何落位候选（位置、尺寸、编号证据），全部 final_quantity=false；
不计算工程量、不算量、不判合规、不出 BIM 模型。
图层名只作证据之一，几何为主：墙/梁按平行线对几何配对，柱按闭合轮廓+轴网交点，
门窗按洞口线沿墙定位，楼梯/栏杆按空间聚类成组。

输入兼容两种来源（同一套读取逻辑）：
- cad-model/v1 块展开件 *.blocks.json（cad_scan --with-block-expand --block-expand-full 产物）
- cad_scan detail JSON（--detail-json，含 geometry_segments/geometry_layers/text_records）
"""
from __future__ import annotations

import argparse
import bisect
import csv
import json
import math
import re
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]

from cad_contract import contractize_payload
from cad_common import compact, start_mem_guard

SCHEMA = "cad-member-geometry/v1"

# ---------------------------------------------------------------- 图层归类
# 构件图层关键词（大小写不敏感子串）。钢筋/箍筋/配筋层一律排除——柱箍筋层上的
# 小闭合矩形是箍筋不是柱轮廓，混进来会把柱数翻倍。
REBAR_LAYER = re.compile(r"箍筋|钢筋|配筋|REBAR", re.I)

MEMBER_LAYER_RULES: list[tuple[str, tuple[str, ...]]] = [
    ("grid", ("GRID", "AXIS", "轴网", "定位轴")),
    ("wall", ("WALL", "外墙", "内墙", "墙")),
    ("beam", ("BEAM", "梁")),
    ("column", ("COLUMN", "COLU", "柱")),
    ("slab", ("SLAB", "板")),
    ("door_window", ("WINDOW", "WIND", "DOOR", "D&W", "门窗", "门", "窗")),
    ("stair", ("STRS", "STAIR", "STAI", "楼梯", "梯段")),
    ("railing", ("RAIL", "栏杆", "扶手")),
]


def classify_member_layer(layer: str) -> str:
    value = compact(layer).upper()
    if not value or REBAR_LAYER.search(value):
        return ""
    for category, tokens in MEMBER_LAYER_RULES:
        for token in tokens:
            if token.upper() in value:
                return category
    return ""


def normalize_layer(layer: str) -> str:
    """剥离 REF_xxx$0$ 引用前缀与 $0$ 中缀，分类前统一口径。"""
    value = compact(layer)
    value = re.sub(r"(?i)REF_[0-9A-F]{4,}\$0\$", "", value)
    return value.replace("$0$", "")


# ---------------------------------------------------------------- 数据读取
def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def mm_scale(data: dict[str, Any]) -> float:
    """图纸单位 → mm 换算系数；读不到时按 mm（1.0）处理并如实标注 unknown。"""
    units = (data.get("recognizer") or {}).get("units") or (data.get("units") or {})
    value = units.get("drawing_mm_per_unit")
    if isinstance(value, (int, float)) and value > 0:
        return float(value)
    for entry in data.get("block_geometry") or []:
        value = ((entry.get("units") or {}).get("drawing_mm_per_unit"))
        if isinstance(value, (int, float)) and value > 0:
            return float(value)
    return 1.0


def iter_segments(data: dict[str, Any]):
    """产出 (x1, y1, x2, y2, layer)。兼容三种来源：

    - cad-model/v1 块展开件：顶层 geometry_segments/geometry_layers 平行数组
    - cad_scan --detail-json：顶层数组为空时回退 block_geometry[].segments
      （dict 形态 {kind, geometry:[x1,y1,x2,y2], layer, source_block}）
    - 其他：list/tuple 直传
    """
    seg_files = data.get("geometry_segments") or []
    layer_files = data.get("geometry_layers") or []
    for fi, segments in enumerate(seg_files):
        layers = layer_files[fi] if fi < len(layer_files) else []
        for si, seg in enumerate(segments or []):
            if not isinstance(seg, (list, tuple)) or len(seg) < 4:
                continue
            try:
                x1, y1, x2, y2 = (float(seg[0]), float(seg[1]), float(seg[2]), float(seg[3]))
            except (TypeError, ValueError):
                continue
            layer = compact(layers[si]) if isinstance(layers, list) and si < len(layers) else ""
            yield x1, y1, x2, y2, layer
    if not any(seg_files):
        for entry in data.get("block_geometry") or []:
            for seg in entry.get("segments") or []:
                if isinstance(seg, dict):
                    g = seg.get("geometry") or []
                    if len(g) < 4:
                        continue
                    try:
                        yield (float(g[0]), float(g[1]), float(g[2]), float(g[3]),
                               compact(str(seg.get("layer") or "")))
                    except (TypeError, ValueError):
                        continue
                elif isinstance(seg, (list, tuple)) and len(seg) >= 4:
                    try:
                        yield (float(seg[0]), float(seg[1]), float(seg[2]), float(seg[3]),
                               compact(str(seg[4])) if len(seg) > 4 else "")
                    except (TypeError, ValueError):
                        continue


def iter_texts(data: dict[str, Any]):
    """产出 (text, x, y, layer)。坐标缺失的文字不参与空间关联。"""
    for rec in data.get("text_records") or []:
        if not isinstance(rec, dict):
            continue
        text = compact(rec.get("text", ""))
        x, y = rec.get("x"), rec.get("y")
        if not text or not isinstance(x, (int, float)) or not isinstance(y, (int, float)):
            continue
        yield text, float(x), float(y), compact(rec.get("layer", ""))


# ---------------------------------------------------------------- 空间文字索引
class TextIndex:
    """文字空间网格索引：半径近邻查询，供编号/图名关联。"""

    def __init__(self, texts: list[tuple[str, float, float, str]], cell: float):
        self.cell = max(1.0, cell)
        self.grid: dict[tuple[int, int], list[tuple[str, float, float, str]]] = defaultdict(list)
        for item in texts:
            cx, cy = int(item[1] // self.cell), int(item[2] // self.cell)
            self.grid[(cx, cy)].append(item)

    def nearby(self, x: float, y: float, radius: float) -> list[tuple[str, float, float, str]]:
        span = int(math.ceil(radius / self.cell))
        cx, cy = int(x // self.cell), int(y // self.cell)
        out: list[tuple[str, float, float, str]] = []
        r2 = radius * radius
        for dx in range(-span, span + 1):
            for dy in range(-span, span + 1):
                for item in self.grid.get((cx + dx, cy + dy), []):
                    ddx, ddy = item[1] - x, item[2] - y
                    if ddx * ddx + ddy * ddy <= r2:
                        out.append(item)
        return out


# ---------------------------------------------------------------- 平行线对（墙/梁）
def _seg_dir_len(x1, y1, x2, y2):
    dx, dy = x2 - x1, y2 - y1
    length = math.hypot(dx, dy)
    if length < 1e-6:
        return None
    return dx / length, dy / length, length


def pair_parallel_segments(
    segs: list[tuple[float, float, float, float, str]],
    d_min: float, d_max: float,
    angle_tol_deg: float = 2.5,
    min_overlap_ratio: float = 0.30,
) -> list[dict[str, Any]]:
    """平行线对：同向、法向间距 [d_min, d_max]、投影重叠达标 → 配成一对。

    返回 [{direction, offset_mid, t0, t1, thickness, layers, seg_count}]，方向用
    单位向量表示，t0/t1 是沿方向的投影区间（合并后），offset_mid 是法向中点。
    """
    angle_tol = math.radians(angle_tol_deg)
    buckets: dict[int, list[int]] = defaultdict(list)
    meta = []
    for idx, (x1, y1, x2, y2, layer) in enumerate(segs):
        d = _seg_dir_len(x1, y1, x2, y2)
        if d is None:
            continue
        ux, uy, length = d
        # 方向归一到 [0, π)：墙线无头尾之分
        if ux < 0 or (abs(ux) < 1e-9 and uy < 0):
            ux, uy = -ux, -uy
        angle = math.atan2(uy, ux)
        normal = (-uy, ux)
        offset = (x1 + x2) / 2 * normal[0] + (y1 + y2) / 2 * normal[1]
        proj = sorted(((x1 * ux + y1 * uy), (x2 * ux + y2 * uy)))
        meta.append({"ux": ux, "uy": uy, "nx": normal[0], "ny": normal[1],
                     "length": length, "offset": offset, "proj": proj, "layer": layer})
        buckets[int(math.degrees(angle) // 5)].append(idx)

    pairs: dict[tuple[Any, ...], dict[str, Any]] = {}
    for b, idx_list in buckets.items():
        rows = sorted(((meta[i]["offset"], i) for i in idx_list))
        offsets = [r[0] for r in rows]
        for ci, i in rows:
            mi = meta[i]
            lo = bisect.bisect_left(offsets, ci + d_min)
            hi = bisect.bisect_right(offsets, ci + d_max)
            for cj, j in rows[lo:hi]:
                mj = meta[j]
                if abs(mi["ux"] * mj["uy"] - mi["uy"] * mj["ux"]) > math.sin(angle_tol):
                    continue  # 方向夹角超差（含反向平行：叉积接近 0 才算平行）
                if abs(mi["ux"] * mj["ux"] + mi["uy"] * mj["uy"]) < math.cos(angle_tol):
                    continue  # 垂直方向防御
                overlap = min(mi["proj"][1], mj["proj"][1]) - max(mi["proj"][0], mj["proj"][0])
                if overlap < min_overlap_ratio * min(mi["length"], mj["length"]):
                    continue
                thickness = abs(ci - cj)
                key = (round(math.degrees(math.atan2(mi["uy"], mi["ux"])), 1),
                       round((ci + cj) / 2, 1))
                mid_offset = (ci + cj) / 2
                t0, t1 = min(mi["proj"][0], mj["proj"][0]), max(mi["proj"][1], mj["proj"][1])
                if key in pairs:
                    item = pairs[key]
                    item["t0"], item["t1"] = min(item["t0"], t0), max(item["t1"], t1)
                    item["layers"].add(mi["layer"]); item["layers"].add(mj["layer"])
                    item["seg_count"] += 2
                else:
                    pairs[key] = {"ux": mi["ux"], "uy": mi["uy"], "nx": mi["nx"], "ny": mi["ny"],
                                  "offset_mid": mid_offset, "t0": t0, "t1": t1,
                                  "thickness": thickness,
                                  "layers": {mi["layer"], mj["layer"]}, "seg_count": 2}
    return list(pairs.values())


def merge_collinear(paired: list[dict[str, Any]], offset_gap: float = 25.0, chain_gap: float = 1200.0):
    """同向同 offset 的线对再合并成一条墙/梁段，减少短段碎片。"""
    grouped: dict[tuple[int, int], list[dict[str, Any]]] = defaultdict(list)
    for item in paired:
        angle_b = int(math.degrees(math.atan2(item["uy"], item["ux"])) // 5)
        grouped[(angle_b, int(item["offset_mid"] // offset_gap))].append(item)
    merged = []
    for rows in grouped.values():
        rows.sort(key=lambda r: r["t0"])
        cur = None
        for row in rows:
            if cur is None or row["t0"] > cur["t1"] + chain_gap or row["offset_mid"] - cur["offset_mid"] > offset_gap:
                if cur is not None:
                    merged.append(cur)
                cur = dict(row)
            else:
                cur["t1"] = max(cur["t1"], row["t1"])
                cur["seg_count"] += row["seg_count"]
                cur["layers"] |= row["layers"]
                cur["thickness"] = (cur["thickness"] + row["thickness"]) / 2
        if cur is not None:
            merged.append(cur)
    return merged


def merge_junctions(items: list[dict[str, Any]], offset_tol: float = 40.0, junction_gap: float = 900.0):
    """墙接头二次合并：T/L/十字交叉处线对被切碎或短错位时，把同向、offset 接近
    （≤offset_tol）、端部重叠或间隙 ≤ junction_gap 的线对接成连续段。"""
    buckets: dict[int, list[dict[str, Any]]] = defaultdict(list)
    for item in items:
        angle_b = int(math.degrees(math.atan2(item["uy"], item["ux"])) // 5)
        buckets[angle_b].append(item)
    merged: list[dict[str, Any]] = []
    for rows in buckets.values():
        used = [False] * len(rows)
        for i, row in enumerate(rows):
            if used[i]:
                continue
            cur = dict(row)
            used[i] = True
            changed = True
            while changed:
                changed = False
                for j, other in enumerate(rows):
                    if used[j]:
                        continue
                    if abs(other["offset_mid"] - cur["offset_mid"]) > offset_tol:
                        continue
                    if other["t0"] > cur["t1"]:
                        gap = other["t0"] - cur["t1"]
                    else:
                        gap = cur["t0"] - other["t1"]
                    overlap = min(cur["t1"], other["t1"]) - max(cur["t0"], other["t0"])
                    if gap <= junction_gap or overlap > 0:
                        cur["t0"] = min(cur["t0"], other["t0"])
                        cur["t1"] = max(cur["t1"], other["t1"])
                        cur["seg_count"] += other["seg_count"]
                        cur["layers"] |= other["layers"]
                        cur["thickness"] = (cur["thickness"] + other["thickness"]) / 2
                        used[j] = True
                        changed = True
            merged.append(cur)
    return merged


def pair_to_geometry(item: dict[str, Any]) -> tuple[list[float], float]:
    """线对 → 中心线端点与厚度（图面单位）。"""
    cx = item["offset_mid"] * item["nx"]
    cy = item["offset_mid"] * item["ny"]
    p1 = (cx + item["t0"] * item["ux"], cy + item["t0"] * item["uy"])
    p2 = (cx + item["t1"] * item["ux"], cy + item["t1"] * item["uy"])
    return [round(p1[0], 3), round(p1[1], 3), round(p2[0], 3), round(p2[1], 3)], item["thickness"]


# ---------------------------------------------------------------- 聚类（柱轮廓/楼梯/栏杆）
class DSU:
    def __init__(self, n: int):
        self.parent = list(range(n))

    def find(self, x: int) -> int:
        while self.parent[x] != x:
            self.parent[x] = self.parent[self.parent[x]]
            x = self.parent[x]
        return x

    def union(self, a: int, b: int) -> None:
        ra, rb = self.find(a), self.find(b)
        if ra != rb:
            self.parent[rb] = ra


def cluster_by_endpoint(segs: list[tuple[float, float, float, float, str]], tol: float = 3.0):
    """端点吸附聚类：端点间距 ≤ tol 视为连通 → 闭合轮廓（柱/板）。"""
    dsu = DSU(len(segs))
    cell = max(1.0, tol)
    grid: dict[tuple[int, int], list[tuple[int, float, float]]] = defaultdict(list)
    endpoints = []
    for idx, (x1, y1, x2, y2, _layer) in enumerate(segs):
        for px, py in ((x1, y1), (x2, y2)):
            endpoints.append((idx, px, py))
            grid[(int(px // cell), int(py // cell))].append((idx, px, py))
    for idx, px, py in endpoints:
        cx, cy = int(px // cell), int(py // cell)
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                for jdx, jx, jy in grid.get((cx + dx, cy + dy), []):
                    if jdx != idx and math.hypot(jx - px, jy - py) <= tol:
                        dsu.union(idx, jdx)
    groups: dict[int, list[int]] = defaultdict(list)
    for idx in range(len(segs)):
        groups[dsu.find(idx)].append(idx)
    return groups.values()


def cluster_by_proximity(midpoints: list[tuple[float, float, int]], gap: float):
    """中点近邻聚类（楼梯/栏杆成组）：间距 ≤ gap 归为一组。"""
    dsu = DSU(len(midpoints))
    cell = max(1.0, gap)
    grid: dict[tuple[int, int], list[int]] = defaultdict(list)
    for i, (x, y, _idx) in enumerate(midpoints):
        grid[(int(x // cell), int(y // cell))].append(i)
    for i, (x, y, _idx) in enumerate(midpoints):
        cx, cy = int(x // cell), int(y // cell)
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                for j in grid.get((cx + dx, cy + dy), []):
                    if j > i:
                        ox, oy, _ = midpoints[j]
                        if math.hypot(ox - x, oy - y) <= gap:
                            dsu.union(i, j)
    groups: dict[int, list[int]] = defaultdict(list)
    for i in range(len(midpoints)):
        groups[dsu.find(i)].append(i)
    return groups.values()


def closed_loop_groups(segs: list[tuple[float, float, float, float, str]], tol: float = 2.0):
    """闭合回路检测：端点两两吸附（每段两端都接上别的段）且连通 → 闭合多边形。

    用于无名图层（如结构图"0"层）上的板边界兜底识别；开链（尺寸线、引出线）被
    matched<2 过滤掉。
    """
    dsu = DSU(len(segs))
    cell = max(1.0, tol)
    grid: dict[tuple[int, int], list[int]] = defaultdict(list)
    pts: list[tuple[int, float, float]] = []
    for i, (x1, y1, x2, y2, _layer) in enumerate(segs):
        for px, py in ((x1, y1), (x2, y2)):
            pts.append((i, px, py))
            grid[(int(px // cell), int(py // cell))].append(len(pts) - 1)
    matched = [0] * len(segs)
    for i, px, py in pts:
        cx, cy = int(px // cell), int(py // cell)
        best = None
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                for k2 in grid.get((cx + dx, cy + dy), []):
                    j, jx, jy = pts[k2]
                    if j == i:
                        continue
                    d = math.hypot(jx - px, jy - py)
                    if d <= tol and (best is None or d < best[0]):
                        best = (d, j)
        if best is not None:
            matched[i] += 1
            dsu.union(i, best[1])
    groups: dict[int, list[int]] = defaultdict(list)
    for i in range(len(segs)):
        groups[dsu.find(i)].append(i)
    return [idxs for idxs in groups.values()
            if len(idxs) >= 4 and all(matched[i] == 2 for i in idxs)]


# ---------------------------------------------------------------- 梁网格单元板格
def grid_cell_slabs(lines: list[tuple[float, float, float, float]], scale: float,
                    existing_bboxes: list[tuple[float, float, float, float]] | None = None,
                    cover_ratio: float = 0.60, edge_tol_mm: float = 150.0,
                    end_ext_mm: float = 400.0, snap_mm: float = 200.0,
                    area_min_m2: float = 3.0, area_max_m2: float = 200.0,
                    min_group_cells: int = 4,
                    max_cells: int = 8000) -> list[tuple[list[float], dict[str, Any]]]:
    """梁网格单元板格检测：PKPM 类结构图不画板轮廓，板区域由梁网隐含划分。

    梁中心线（图面单位）聚类成 x/y 网格坐标，相邻网格线围成的矩形若四边被
    线段覆盖 ≥cover_ratio（梁线在柱处断开、端头伸入柱心均靠端头延伸公差吸收），
    即输出板格候选。相邻（共边）合格格连通成组，组内 <min_group_cells 的孤立
    格丢弃——真实梁网产出大片连通格，梁表/图例区只有零星孤格。只算正交线，
    斜梁格漏收属如实结果。
    """
    if not lines:
        return []
    e_tol = edge_tol_mm / scale
    e_end = end_ext_mm / scale
    e_snap = max(snap_mm / scale, 1.0)
    min_len = 1500.0 / scale

    hs: list[tuple[float, float, float]] = []  # (y, x0, x1)
    vs: list[tuple[float, float, float]] = []  # (x, y0, y1)
    for x1, y1, x2, y2 in lines:
        dx, dy = abs(x2 - x1), abs(y2 - y1)
        if max(dx, dy) < min_len:
            continue
        if dy <= e_snap and dx >= min_len:
            hs.append(((y1 + y2) / 2, min(x1, x2), max(x1, x2)))
        elif dx <= e_snap and dy >= min_len:
            vs.append(((x1 + x2) / 2, min(y1, y2), max(y1, y2)))
    if len(hs) < 2 or len(vs) < 2:
        return []

    def cluster(values: list[float]) -> list[float]:
        values.sort()
        out, run = [], [values[0]]
        for v in values[1:]:
            if v - run[-1] <= e_snap:
                run.append(v)
            else:
                out.append(sum(run) / len(run))
                run = [v]
        out.append(sum(run) / len(run))
        return out

    ys = cluster([h[0] for h in hs])
    xs = cluster([v[0] for v in vs])
    if len(ys) < 2 or len(xs) < 2 or len(xs) > 600 or len(ys) > 600:
        return []  # 网格坐标异常密集（噪声图/图例区），不切分

    cell = 1000.0 / scale
    h_idx: dict[int, list[tuple[float, float, float]]] = defaultdict(list)
    for it in hs:
        h_idx[int(it[0] // cell)].append(it)
    v_idx: dict[int, list[tuple[float, float, float]]] = defaultdict(list)
    for it in vs:
        v_idx[int(it[0] // cell)].append(it)

    def _coverage(bands: dict, key_axis_val: float, other0: float, other1: float) -> float:
        """一条边的覆盖率：key_axis_val=边所在坐标（横边 y/竖边 x），
        other0..other1=边另一轴区间。覆盖长度取线段区间并集 clamp 到边区间。"""
        c = int(key_axis_val // cell)
        segs: list[tuple[float, float, float]] = []
        for cc in (c - 1, c, c + 1):
            segs.extend(bands.get(cc) or [])
        lo, hi = other0, other1
        target = hi - lo
        if target <= 0:
            return 0.0
        ivs = []
        for a, s0, s1 in segs:
            if abs(a - key_axis_val) > e_tol:
                continue
            iv0, iv1 = max(lo, s0 - e_end), min(hi, s1 + e_end)
            if iv1 > iv0:
                ivs.append((iv0, iv1))
        if not ivs:
            return 0.0
        ivs.sort()
        covered, cur = 0.0, None
        for a, b in ivs:
            if cur is None or a > cur[1]:
                if cur is not None:
                    covered += cur[1] - cur[0]
                cur = (a, b)
            else:
                cur = (cur[0], max(cur[1], b))
        if cur is not None:
            covered += cur[1] - cur[0]
        return covered / target

    a_min = area_min_m2 * 1_000_000 / (scale * scale)
    a_max = area_max_m2 * 1_000_000 / (scale * scale)
    hits: list[tuple[int, int, list[float], dict[str, Any]]] = []  # (ix, iy, bbox, ev)
    truncated = False
    for iy in range(len(ys) - 1):
        y0, y1 = ys[iy], ys[iy + 1]
        dy = y1 - y0
        for ix in range(len(xs) - 1):
            x0, x1 = xs[ix], xs[ix + 1]
            dx = x1 - x0
            area = dx * dy
            if area < a_min or area > a_max:
                continue
            cov = [
                _coverage(h_idx, y0, x0, x1),   # 底边
                _coverage(h_idx, y1, x0, x1),   # 顶边
                _coverage(v_idx, x0, y0, y1),   # 左边
                _coverage(v_idx, x1, y0, y1),   # 右边
            ]
            if min(cov) < cover_ratio:
                continue
            bbox = [x0, y0, x1, y1]
            # 与既有板候选（轮廓/回路兜底）尺寸相当且重叠过半则跳过，避免重复计数；
            # 巨大 bbox（连通段簇外接框可能覆盖整层平面）不压制格子
            if existing_bboxes:
                skip = False
                for b0, b1, b2, b3 in existing_bboxes:
                    ea = (b2 - b0) * (b3 - b1)
                    if ea > 4 * area:
                        continue
                    ox = min(x1, b2) - max(x0, b0)
                    oy = min(y1, b3) - max(y0, b1)
                    if ox > 0 and oy > 0 and ox * oy > 0.5 * area:
                        skip = True
                        break
                if skip:
                    continue
            w_mm, h_mm = dx * scale, dy * scale
            ev = {"kind": "grid_cell", "size_mm": [round(w_mm, 1), round(h_mm, 1)],
                  "area_mm2": round(area * scale * scale, 1),
                  "edge_cover": [round(v, 2) for v in cov],
                  "cover_ratio": cover_ratio}
            hits.append((ix, iy, bbox, ev))
            if len(hits) >= max_cells:
                truncated = True
                break
        if truncated:
            break
    # 连通分组闸门：共边相邻格成组，孤组（<min_group_cells）视为表格/图例噪声丢弃
    dsu = DSU(len(hits))
    pos = {(ix, iy): i for i, (ix, iy, _, _) in enumerate(hits)}
    for i, (ix, iy, _, _) in enumerate(hits):
        for nb in ((ix + 1, iy), (ix, iy + 1)):
            j = pos.get(nb)
            if j is not None:
                dsu.union(i, j)
    gsize: dict[int, int] = defaultdict(int)
    for i in range(len(hits)):
        gsize[dsu.find(i)] += 1
    results = [(bbox, {**ev, "group_size": gsize[dsu.find(i)]})
               for i, (ix, iy, bbox, ev) in enumerate(hits)
               if gsize[dsu.find(i)] >= min_group_cells]
    return results


# ---------------------------------------------------------------- 轴网交点
def grid_axes(segs: list[tuple[float, float, float, float, str]], min_len: float = 3000.0, snap: float = 100.0):
    """从轴网图层长直线提取轴线坐标（竖线 x 值、横线 y 值）。"""
    xs, ys = [], []
    for x1, y1, x2, y2, _layer in segs:
        dx, dy = abs(x2 - x1), abs(y2 - y1)
        if max(dx, dy) < min_len:
            continue
        if dy <= snap and dx >= min_len:
            ys.append((y1 + y2) / 2)
        elif dx <= snap and dy >= min_len:
            xs.append((x1 + x2) / 2)

    def cluster(values: list[float]) -> list[float]:
        if not values:
            return []
        values.sort()
        out, run = [], [values[0]]
        for v in values[1:]:
            if v - run[-1] <= snap:
                run.append(v)
            else:
                out.append(sum(run) / len(run))
                run = [v]
        out.append(sum(run) / len(run))
        return out

    return cluster(xs), cluster(ys)


def nearest_grid_intersection(xs: list[float], ys: list[float], x: float, y: float) -> tuple[float | None, float | None]:
    if not xs or not ys:
        return None, None  # 无轴网图层时不解包报错，调用方按 gx is None 处理
    gx = min(xs, key=lambda v: abs(v - x))
    gy = min(ys, key=lambda v: abs(v - y))
    return gx, gy


# ---------------------------------------------------------------- 编号文字
CODE_PATTERNS = {
    "column": re.compile(r"(?<![A-Za-z0-9])(KZ\d{1,3}[A-Za-z]?)", re.I),
    "beam": re.compile(r"(?<![A-Za-z0-9])((?:WKL|KL|XL|L)\d{1,3}[A-Za-z]?)", re.I),
    "door": re.compile(r"(?<![A-Za-z0-9])((?:FM|GM|RM|M)\d{1,4}[A-Za-z]?)", re.I),
    "window": re.compile(r"(?<![A-Za-z0-9])((?:BYC|TC|MC|C)\d{1,4}[A-Za-z]?)", re.I),
}


# 楼层词 + 图纸类型词两层匹配：图名形如「二层平面图」「屋面层梁配筋图」
# 「基顶~二层板面墙柱结构平面图」，先认图纸类型词再在其中取楼层词，避免把
# 说明文字里的「平面图」误当天名。
FLOOR_TYPE_TEXT = re.compile(r"平面图|配筋图|结构平面|墙柱|立面图|剖面图")
FLOOR_HINT = re.compile(
    r"(地下[\d一二三四五六七八九]+层板面|[\d一二三四五六七八九]+层板面|地下[\d一二三四五六七八九]+层"
    r"|[\d一二三四五六七八九]+层|屋顶层|天面层|屋面层|闷顶层|首层|夹层|基顶)"
)


def find_codes(texts: list[tuple[str, float, float, str]], category: str, x: float, y: float, radius: float):
    found = []
    for text, tx, ty, _layer in texts:
        if math.hypot(tx - x, ty - y) > radius:
            continue
        m = CODE_PATTERNS[category].search(text)
        if m:
            found.append((m.group(1).upper(), math.hypot(tx - x, ty - y)))
    found.sort(key=lambda v: v[1])
    return found[0][0] if found else None


# ---------------------------------------------------------------- 楼层归层
def floor_titles(texts: list[tuple[str, float, float, str]]) -> list[dict[str, Any]]:
    out, seen = [], set()
    for text, x, y, _layer in texts:
        if len(text) > 40 or not FLOOR_TYPE_TEXT.search(text):
            continue
        m = FLOOR_HINT.search(text)
        if not m:
            continue
        label = m.group(1)
        key = (label, round(x), round(y))
        if key in seen:
            continue
        seen.add(key)
        out.append({"floor": label, "x": x, "y": y, "text": compact(text)})
    return out


def assign_floor(titles: list[dict[str, Any]], x: float, y: float, radius: float = 200000.0) -> str | None:
    best, best_d = None, radius
    for item in titles:
        d = math.hypot(item["x"] - x, item["y"] - y)
        if d < best_d:
            best, best_d = item["floor"], d
    return best


# ---------------------------------------------------------------- 图幅注册
# 同一张 DXF 里常有同层平面的多份复制图幅、以及立面/剖面/大样图幅。先把轴网段
# 聚成图幅（region），再按图名定楼层与视图类型；同层多图幅只认段数最多的为主图幅，
# 其余标 duplicate_of。候选按落点挂 frame_id，下游可按主图幅口径取数。

def _view_of(text: str) -> str:
    if "平面" in text:
        return "plan"
    if "立面" in text:
        return "elevation"
    if "剖面" in text:
        return "section"
    if re.search(r"大样|详图|示意", text):
        return "detail"
    return "other"


def build_frames(grid_segs: list[tuple[float, float, float, float, str]],
                 titles: list[dict[str, Any]], radius: float) -> list[dict[str, Any]]:
    """以图名实例为中心建图幅：每个图名一个 frame，轴网段按就近图名归属。

    同层平面复制图幅各有独立图名 → 天然一一对应；同 (楼层, 视图) 组合的多份
    图幅只认轴网段最多的为主图幅，其余标 duplicate_of。
    """
    if not titles:
        return []
    assigned: list[list[tuple[float, float, float, float, str]]] = [[] for _ in titles]
    for seg in grid_segs:
        mx, my = (seg[0] + seg[2]) / 2, (seg[1] + seg[3]) / 2
        ti = min(range(len(titles)),
                 key=lambda i: math.hypot(titles[i]["x"] - mx, titles[i]["y"] - my))
        if math.hypot(titles[ti]["x"] - mx, titles[ti]["y"] - my) <= radius:
            assigned[ti].append(seg)
    frames: list[dict[str, Any]] = []
    for t, segs in zip(titles, assigned):
        if not segs:
            continue
        xs = [s[0] for s in segs] + [s[2] for s in segs]
        ys = [s[1] for s in segs] + [s[3] for s in segs]
        ax_n, ay_n = grid_axes(segs)
        frames.append({"bbox": (min(xs), min(ys), max(xs), max(ys)),
                       "floors": [t["floor"]], "view": _view_of(t["text"]),
                       "seg_count": len(segs), "axes": (len(ax_n), len(ay_n)),
                       "title_texts": [t["text"]]})
    for i, fr in enumerate(frames):
        fr["id"] = f"frame:{i + 1}"
        fr["is_main"] = True
    groups: dict[tuple[tuple[str, ...], str], list[dict[str, Any]]] = defaultdict(list)
    for fr in frames:
        groups[(tuple(fr["floors"]), fr["view"])].append(fr)
    for rows in groups.values():
        if len(rows) <= 1:
            continue
        main = max(rows, key=lambda f: f["seg_count"])
        for fr in rows:
            if fr is not main:
                fr["is_main"] = False
                fr["duplicate_of"] = main["id"]
    return frames


def frame_at(frames: list[dict[str, Any]], x: float, y: float, margin: float = 5000.0):
    """落点所在图幅（bbox 外扩 margin）；重叠时取面积最小者。"""
    best = None
    for fr in frames:
        bx0, by0, bx1, by1 = fr["bbox"]
        if bx0 - margin <= x <= bx1 + margin and by0 - margin <= y <= by1 + margin:
            area = (bx1 - bx0) * (by1 - by0)
            if best is None or area < best[0]:
                best = (area, fr)
    return best[1] if best else None


# ---------------------------------------------------------------- 弧墙拟合
def _solve3(a11, a12, a13, b1, a21, a22, a23, b2, a31, a32, a33, b3):
    """3x3 线性方程组高斯消元（Kasa 圆拟合用）。"""
    m = [[a11, a12, a13, b1], [a21, a22, a23, b2], [a31, a32, a33, b3]]
    for col in range(3):
        piv = max(range(col, 3), key=lambda r: abs(m[r][col]))
        if abs(m[piv][col]) < 1e-12:
            return None
        m[col], m[piv] = m[piv], m[col]
        for r in range(3):
            if r == col:
                continue
            f = m[r][col] / m[col][col]
            for c in range(col, 4):
                m[r][c] -= f * m[col][c]
    return [m[i][3] / m[i][i] for i in range(3)]


def fit_circle(pts: list[tuple[float, float]]):
    """Kasa 最小二乘圆拟合 → (cx, cy, r)；退化返回 None。"""
    n = len(pts)
    if n < 3:
        return None
    sx = sy = sxx = syy = sxy = sxz = syz = sz = 0.0
    for x, y in pts:
        z = x * x + y * y
        sx += x; sy += y; sxx += x * x; syy += y * y
        sxy += x * y; sxz += x * z; syz += y * z; sz += z
    sol = _solve3(sxx, sxy, sx, sxz, sxy, syy, sy, syz, sx, sy, n, sz)
    if sol is None:
        return None
    d, e, f = sol
    cx, cy = d / 2, e / 2
    r2 = cx * cx + cy * cy + f
    if r2 <= 0:
        return None
    return cx, cy, math.sqrt(r2)


def detect_arc_chains(segs: list[tuple[float, float, float, float, str]], scale: float,
                      max_chord: float = 2000.0, min_segs: int = 4,
                      max_radius: float = 100000.0):
    """短弦链圆拟合识别弧形墙：全短段（<max_chord）连通链，拟合圆残差小才收。

    返回 [{idxs, center, radius, span_deg, max_residual}]；残差超差（直墙碎片）
    与半径超界（整圆/噪声）不收。
    """
    out = []
    for idxs in cluster_by_endpoint(segs, tol=3.0 / scale):
        members = [segs[i] for i in idxs]
        if len(members) < min_segs:
            continue
        if any(math.hypot(s[2] - s[0], s[3] - s[1]) >= max_chord for s in members):
            continue
        pts = []
        for s in members:
            pts.extend(((s[0], s[1]), (s[2], s[3])))
        fit = fit_circle(pts)
        if fit is None:
            continue
        cx, cy, r = fit
        if r < 1500 or r > max_radius:
            continue
        residuals = [abs(math.hypot(px - cx, py - cy) - r) for px, py in pts]
        if max(residuals) > max(50.0, 0.03 * r):
            continue  # 残差超差：是碎直墙不是弧
        angs = sorted(math.atan2(py - cy, px - cx) for px, py in pts)
        span = math.degrees(angs[-1] - angs[0])
        if span < 30:
            continue  # 弧度太小，当直线处理
        out.append({"idxs": sorted(idxs), "center": [round(cx, 1), round(cy, 1)],
                    "radius": round(r, 1), "span_deg": round(span, 1),
                    "max_residual": round(max(residuals), 1)})
    return out


# ---------------------------------------------------------------- 标高文字
# 两类标高写法：带前缀（标高 x.xxx / H=x.xxx）与裸值整串（3.900 / ±0.000 / -0.450）。
# 裸值只做整串匹配且限 3 位小数，避免把尺寸/坐标数字误抓成标高。
ELEV_TEXT = re.compile(r"(?:标高|H)\s*[=：:]?\s*([+-]?\d{1,2}\.\d{2,3})")
ELEV_BARE = re.compile(r"^\s*([±+-]?\s*\d{1,2}\.\d{3})\s*$")


def _elev_value(text: str) -> float | None:
    m = ELEV_TEXT.search(text)
    raw = None
    if m:
        raw = m.group(1)
    elif len(text) <= 12:
        m2 = ELEV_BARE.match(text)
        if m2:
            raw = m2.group(1)
    if raw is None:
        return None
    value = raw.replace("±", "").replace("−", "-").replace(" ", "")
    try:
        z = float(value)
    except ValueError:
        return None
    return z if abs(z) < 100 else None


def elevation_texts(texts: list[tuple[str, float, float, str]]) -> list[dict[str, Any]]:
    """解析标高文字 → 候选 z 证据（米）；裸值整串匹配（3 位小数）+ 前缀匹配。"""
    out, seen = [], set()
    for text, x, y, _layer in texts:
        if len(text) > 60:
            continue
        z = _elev_value(text)
        if z is None:
            continue
        key = (round(z, 3), round(x), round(y))
        if key in seen:
            continue
        seen.add(key)
        out.append({"z_m": z, "x": x, "y": y, "text": compact(text)})
    return out


def floor_elevations(frames: list[dict[str, Any]],
                     elevs: list[dict[str, Any]], margin: float = 5000.0) -> list[dict[str, Any]]:
    """图幅级标高众数：每个图幅取 bbox 内出现次数最多的标高值作主标高，
    楼层取其主图幅（is_main）的主标高；同为主图幅取计数更高者。"""
    for fr in frames:
        fr.pop("_mode_z", None)
    if not elevs:
        return []
    for fr in frames:
        bx0, by0, bx1, by1 = fr["bbox"]
        vals = sorted(e["z_m"] for e in elevs
                      if bx0 - margin <= e["x"] <= bx1 + margin and by0 - margin <= e["y"] <= by1 + margin)
        if not vals:
            continue
        groups: list[list[float]] = []
        for v in vals:
            if groups and abs(v - groups[-1][-1]) <= 0.005:
                groups[-1].append(v)
            else:
                groups.append([v])
        best = max(groups, key=len)
        fr["_mode_z"] = {"z_m": round(best[len(best) // 2], 3),
                         "count": len(best), "total": len(vals)}
    out: dict[str, dict[str, Any]] = {}
    for fr in frames:
        if "_mode_z" not in fr:
            continue
        for fl in fr["floors"]:
            cand = {"floor": fl, "z_m": fr["_mode_z"]["z_m"], "count": fr["_mode_z"]["count"],
                    "total": fr["_mode_z"]["total"], "frame_id": fr["id"], "is_main": fr["is_main"]}
            cur = out.get(fl)
            if cur is None or (fr["is_main"] and not cur["is_main"]) \
                    or (fr["is_main"] == cur["is_main"] and cand["count"] > cur["count"]):
                out[fl] = cand
    return sorted(out.values(), key=lambda r: r["z_m"])


# ---------------------------------------------------------------- 主分析
def analyze_file(path: Path, args) -> dict[str, Any]:
    data = load_json(path)
    scale = mm_scale(data)
    texts = list(iter_texts(data))
    text_index = TextIndex(texts, cell=max(1000.0, args.link_radius))

    by_cat: dict[str, list[tuple[float, float, float, float, str]]] = defaultdict(list)
    other_segs: list[tuple[float, float, float, float, str]] = []
    for x1, y1, x2, y2, layer in iter_segments(data):
        cat = classify_member_layer(normalize_layer(layer))
        if cat:
            by_cat[cat].append((x1, y1, x2, y2, layer))
        elif not REBAR_LAYER.search(normalize_layer(layer).upper()):
            other_segs.append((x1, y1, x2, y2, layer))

    grid_segs = by_cat.get("grid") or []
    gx_list, gy_list = grid_axes(grid_segs)
    titles = floor_titles(texts)
    frames = build_frames(grid_segs, titles, args.frame_radius / scale)

    candidates: list[dict[str, Any]] = []
    seq = Counter()

    def add(category: str, system: str, geometry: list[float], method: str, confidence: float,
            evidence: list[dict[str, Any]], *, layer: str = "", thickness_mm: float | None = None,
            length_mm: float | None = None, width_mm: float | None = None, code: str | None = None,
            floor: str | None = None, review_reason: str = "") -> None:
        seq[category] += 1
        cx, cy = (geometry[0] + geometry[2]) / 2, (geometry[1] + geometry[3]) / 2
        floor = floor or assign_floor(titles, cx, cy)
        fr = frame_at(frames, cx, cy)
        if fr and fr["view"] in ("elevation", "section", "detail") \
                and category in ("door", "window", "door_window"):
            review_reason = review_reason or f"非平面视图（{fr['view']}）门窗候选"
        status = "review" if confidence < 0.50 or review_reason else "candidate"
        row: dict[str, Any] = {
            "id": f"member:{category}:{seq[category]}",
            "kind": "line",
            "category": category,
            "system": system,
            "text": code or category,
            "layer": layer,
            "geometry": geometry,
            "bbox": [min(geometry[0], geometry[2]), min(geometry[1], geometry[3]),
                     max(geometry[0], geometry[2]), max(geometry[1], geometry[3])],
            "method": method,
            "confidence": round(confidence, 4),
            "status": status,
            "final_quantity": False,
            "evidence": evidence,
        }
        if fr is not None:
            row["frame_id"] = fr["id"]
            row["frame_view"] = fr["view"]
            if not fr["is_main"]:
                row["duplicate_frame"] = True
                row["duplicate_of"] = fr["duplicate_of"]
        if thickness_mm is not None:
            row["thickness_mm"] = round(thickness_mm, 1)
        if length_mm is not None:
            row["length_mm"] = round(length_mm, 1)
        if width_mm is not None:
            row["width_mm"] = round(width_mm, 1)
        if code:
            row["code"] = code
        row["floor"] = floor or "unknown"
        if review_reason:
            row["review_reason"] = review_reason
        candidates.append(row)

    # ---- 墙：弧墙弦段拟合（先剔除弧弦）+ 双线配对（100–400mm）+ 接头二次合并 ----
    wall_min, wall_max = args.wall_min / scale, args.wall_max / scale
    wall_segs_all = by_cat.get("wall") or []
    wall_arc_used: set[int] = set()
    for arc in detect_arc_chains(wall_segs_all, scale):
        wall_arc_used.update(arc["idxs"])
        members = [wall_segs_all[i] for i in arc["idxs"]]
        xs = [s[0] for s in members] + [s[2] for s in members]
        ys = [s[1] for s in members] + [s[3] for s in members]
        add("wall", "architecture",
            [round(min(xs), 3), round(min(ys), 3), round(max(xs), 3), round(max(ys), 3)],
            "arc_chord_fit", 0.62,
            [{"kind": "arc_fit", "seg_count": len(members), "radius": arc["radius"],
              "span_deg": arc["span_deg"], "max_residual": arc["max_residual"]}],
            layer=";".join(sorted({s[4] for s in members}))[:120],
            length_mm=arc["radius"] * math.radians(arc["span_deg"]) * scale,
            review_reason="弧墙弦段拟合（厚度未知）")
    wall_segs = [s for i, s in enumerate(wall_segs_all) if i not in wall_arc_used]
    paired_walls = merge_junctions(merge_collinear(pair_parallel_segments(wall_segs, wall_min, wall_max)))
    for item in paired_walls:
        geometry, thickness = pair_to_geometry(item)
        cx, cy = (geometry[0] + geometry[2]) / 2, (geometry[1] + geometry[3]) / 2
        ev = [{"kind": "wall_pair", "layers": sorted(item["layers"]),
               "seg_count": item["seg_count"], "thickness_drawing_units": round(thickness, 2)}]
        conf = 0.86
        gx, gy = nearest_grid_intersection(gx_list, gy_list, cx, cy)
        if gx is not None and math.hypot(gx - cx, gy - cy) <= 500 / scale:
            ev.append({"kind": "on_grid_intersection", "coord": [round(gx, 1), round(gy, 1)]})
            conf = 0.90
        add("wall", "architecture", geometry, "wall_pair_geometry", conf, ev,
            layer=";".join(sorted(item["layers"]))[:120], thickness_mm=thickness * scale,
            length_mm=(item["t1"] - item["t0"]) * scale)

    # ---- 梁：结构梁线对（200–400mm）配 L/KL 编号 ----
    # 链距用小值（<柱宽）：梁线在柱处断开是逐跨画的，大链距会把多跨连成整层长链
    beam_min, beam_max = args.beam_min / scale, args.beam_max / scale
    paired_beams = merge_collinear(pair_parallel_segments(by_cat.get("beam") or [], beam_min, beam_max),
                                   chain_gap=350.0)
    for item in paired_beams:
        if (item["t1"] - item["t0"]) * scale < 1500:
            continue  # 碎线/标注线噪声：短于 1.5m 不作梁候选
        geometry, thickness = pair_to_geometry(item)
        cx, cy = (geometry[0] + geometry[2]) / 2, (geometry[1] + geometry[3]) / 2
        code = find_codes(texts, "beam", cx, cy, args.link_radius)
        ev = [{"kind": "beam_pair", "layers": sorted(item["layers"]),
               "thickness_drawing_units": round(thickness, 2)}]
        if code:
            ev.append({"kind": "linked_text", "value": code})
            conf = 0.95
        else:
            conf = 0.75
        add("beam", "structure", geometry, "beam_pair_geometry", conf, ev,
            layer=";".join(sorted(item["layers"]))[:120], thickness_mm=thickness * scale,
            length_mm=(item["t1"] - item["t0"]) * scale, code=code)

    # ---- 柱：闭合轮廓 → 轴网交点 + KZ 编号 ----
    col_groups = cluster_by_endpoint(by_cat.get("column") or [], tol=3.0 / scale)
    for idxs in col_groups:
        segs = [by_cat["column"][i] for i in idxs]
        xs = [s[0] for s in segs] + [s[2] for s in segs]
        ys = [s[1] for s in segs] + [s[3] for s in segs]
        x0, x1_ = min(xs), max(xs)
        y0, y1_ = min(ys), max(ys)
        w, h = (x1_ - x0) * scale, (y1_ - y0) * scale
        diag = math.hypot(w, h)
        area = w * h
        if len(segs) < 3 or area < 200 * 200 or diag > 8000:
            continue  # 面积/轮廓尺寸不在柱合理区间，或疑似柱表图例，丢弃
        cx, cy = (x0 + x1_) / 2, (y0 + y1_) / 2
        code = find_codes(texts, "column", cx, cy, args.link_radius)
        ev: list[dict[str, Any]] = [{"kind": "closed_contour", "seg_count": len(segs),
                                     "size_mm": [round(w, 1), round(h, 1)]}]
        conf = 0.80
        gx, gy = nearest_grid_intersection(gx_list, gy_list, cx, cy)
        if gx is not None and math.hypot(gx - cx, gy - cy) <= 500 / scale:
            ev.append({"kind": "on_grid_intersection", "coord": [round(gx, 1), round(gy, 1)]})
            conf = min(conf + 0.05, 0.92)
        if code:
            ev.append({"kind": "linked_text", "value": code})
            conf = 0.95
        add("column", "structure", [round(cx, 3), round(cy, 3), round(cx, 3), round(cy, 3)],
            "column_contour_grid", conf, ev, layer=";".join(sorted({s[4] for s in segs}))[:120],
            length_mm=w, width_mm=h, code=code)

    # ---- 板：SLAB 层闭合大轮廓 ----
    slab_groups = cluster_by_endpoint(by_cat.get("slab") or [], tol=3.0 / scale)
    for idxs in slab_groups:
        segs = [by_cat["slab"][i] for i in idxs]
        xs = [s[0] for s in segs] + [s[2] for s in segs]
        ys = [s[1] for s in segs] + [s[3] for s in segs]
        x0, x1_ = min(xs), max(xs)
        y0, y1_ = min(ys), max(ys)
        area = (x1_ - x0) * (y1_ - y0) * scale * scale
        if len(segs) < 3 or area < 3_000_000:  # <3m² 不算板
            continue
        geometry = [round(x0, 3), round(y0, 3), round(x1_, 3), round(y1_, 3)]
        add("slab", "structure", geometry, "slab_contour", 0.72,
            [{"kind": "closed_contour", "seg_count": len(segs), "area_mm2": round(area, 1)}],
            layer=";".join(sorted({s[4] for s in segs}))[:120])

    # ---- 板兜底：无名/未归类图层的闭合回路（结构图"0"层等），review_required 留证 ----
    # 只在结构图特征（有梁或柱候选）时启用，避免建筑图的房间/家具回路混入
    slab_fallback = 0
    if other_segs and (by_cat.get("beam") or by_cat.get("column")):
        for idxs in closed_loop_groups(other_segs, tol=2.0):
            segs = [other_segs[i] for i in idxs]
            xs = [s[0] for s in segs] + [s[2] for s in segs]
            ys = [s[1] for s in segs] + [s[3] for s in segs]
            x0, x1_ = min(xs), max(xs)
            y0, y1_ = min(ys), max(ys)
            area = (x1_ - x0) * (y1_ - y0) * scale * scale
            if area < 9_000_000 or area > 3_000_000_000:
                continue  # <9m² 或 >3000m² 不在板合理区间
            cx, cy = (x0 + x1_) / 2, (y0 + y1_) / 2
            fr = frame_at(frames, cx, cy)
            if fr is None or not fr["floors"]:
                continue  # 只在带楼层图名的图幅内兜底，避开大样/图例
            slab_fallback += 1
            add("slab", "structure", [round(x0, 3), round(y0, 3), round(x1_, 3), round(y1_, 3)],
                "closed_loop_fallback", 0.50,
                [{"kind": "closed_loop", "seg_count": len(segs), "area_mm2": round(area, 1),
                  "layers": sorted({s[4] for s in segs})[:6]}],
                layer=";".join(sorted({s[4] for s in segs}))[:120],
                review_reason="无名/未归类图层闭合回路兜底")

    # ---- 板兜底二：梁网格单元切分（PKPM 类结构图不画板轮廓，板=梁间格） ----
    # 梁中心线聚类成正交网格，相邻网格线围成的矩形四边覆盖达标 → 板格候选；
    # 噪声防线=连通分组闸门（孤格=表格/图例），图幅只作楼层归属不作硬闸
    #（大总图图名只落局部，硬闸会漏掉 90%+ 真实板格）
    slab_grid_cells = 0
    slab_grid_truncated = False
    if by_cat.get("beam"):
        beam_lines = [tuple(c["geometry"]) for c in candidates if c["category"] == "beam"]
        existing_slabs = [tuple(c["bbox"]) for c in candidates if c["category"] == "slab"]
        cells = grid_cell_slabs(beam_lines, scale, existing_slabs)
        slab_grid_truncated = len(cells) >= 8000
        for bbox, ev in cells:
            slab_grid_cells += 1
            add("slab", "structure", [round(v, 3) for v in bbox],
                "grid_cell_fallback", 0.50, [ev],
                layer="beam_grid", review_reason="梁网格单元兜底（板轮廓未画出）")

    # ---- 门窗：洞口线沿墙定位 + M/C 编号 ----
    doorwin = by_cat.get("door_window") or []
    walls_geo = []
    for row in candidates:
        if row["category"] == "wall":
            walls_geo.append(row)
    unattached = 0
    for x1, y1, x2, y2, layer in doorwin:
        length = math.hypot(x2 - x1, y2 - y1) * scale
        if length < 100 or length > 6000:
            continue  # 洞口宽不在合理区间
        cx, cy = (x1 + x2) / 2, (y1 + y2) / 2
        # 就近墙中心线
        best_wall, best_d = None, None
        for wall in walls_geo:
            g = wall["geometry"]
            wx, wy = (g[0] + g[2]) / 2, (g[1] + g[3]) / 2
            d = math.hypot(wx - cx, wy - cy)
            if best_d is None or d < best_d:
                best_wall, best_d = wall, d
        attach = best_wall is not None and best_d <= (best_wall.get("thickness_mm", 300) / 2 + 800) / scale
        d_codes = find_codes(texts, "door", cx, cy, args.link_radius)
        w_codes = find_codes(texts, "window", cx, cy, args.link_radius)
        if d_codes and w_codes:
            add("door_window", "architecture", [round(x1, 3), round(y1, 3), round(x2, 3), round(y2, 3)],
                "opening_on_wall", 0.42,
                [{"kind": "opening_segment", "layer": layer, "length_mm": round(length, 1)},
                 {"kind": "linked_text", "value": d_codes}, {"kind": "linked_text", "value": w_codes}],
                layer=layer, width_mm=length, review_reason="门窗编号冲突")
            continue
        category, code = ("door", d_codes) if d_codes else (("window", w_codes) if w_codes else ("door_window", None))
        if category == "door_window" and not attach:
            unattached += 1
            # 既无墙依附又无编号：不再静默丢弃，输出 review_required 候选留证
            add("door_window", "architecture", [round(x1, 3), round(y1, 3), round(x2, 3), round(y2, 3)],
                "opening_unattached", 0.45,
                [{"kind": "opening_segment", "layer": layer, "length_mm": round(length, 1)}],
                layer=layer, width_mm=length, review_reason="无墙依附且无编号")
            continue
        conf = 0.42
        if attach and code:
            conf = 0.95
        elif code:
            conf = 0.85
        elif attach:
            conf = 0.70
        ev = [{"kind": "opening_segment", "layer": layer, "length_mm": round(length, 1)}]
        if attach:
            ev.append({"kind": "attached_wall", "id": best_wall["id"], "distance": round(best_d, 1)})
        if code:
            ev.append({"kind": "linked_text", "value": code})
        add(category, "architecture", [round(x1, 3), round(y1, 3), round(x2, 3), round(y2, 3)],
            "opening_on_wall", conf, ev, layer=layer, width_mm=length, code=code,
            review_reason="" if conf >= 0.50 else "无墙依附且无编号")

    # ---- 楼梯 / 栏杆：走向线成组 ----
    for category in ("stair", "railing"):
        segs = by_cat.get(category) or []
        if not segs:
            continue
        mids = [((s[0] + s[2]) / 2, (s[1] + s[3]) / 2, i) for i, s in enumerate(segs)]
        for members in cluster_by_proximity(mids, gap=args.cluster_gap / scale):
            group = [segs[i] for i in members]
            xs = [s[0] for s in group] + [s[2] for s in group]
            ys = [s[1] for s in group] + [s[3] for s in group]
            x0, x1_ = min(xs), max(xs)
            y0, y1_ = min(ys), max(ys)
            if len(group) < 2:
                continue
            cx, cy = (x0 + x1_) / 2, (y0 + y1_) / 2
            near_text = any(math.hypot(tx - cx, ty - cy) <= args.link_radius
                            for text, tx, ty, _l in texts
                            if (category == "stair" and ("楼梯" in text or "STAIR" in text.upper() or "STRS" in text.upper()))
                            or (category == "railing" and ("栏杆" in text or "扶手" in text or "RAIL" in text.upper())))
            conf = 0.90 if near_text else 0.70
            system = "stair" if category == "stair" else "architecture"
            add(category, system,
                [round(x0, 3), round(y0, 3), round(x1_, 3), round(y1_, 3)],
                "proximity_cluster", conf,
                [{"kind": "segment_group", "seg_count": len(group)}],
                layer=";".join(sorted({s[4] for s in group}))[:120])

    # ---- 主图幅重标定：候选生成后按（楼层+视图）组合内候选数重选主图幅 ----
    # 图幅初选按轴网段数，但复制图幅段数接近时选中者未必是构件所在的完整版；
    # 以候选数为准重标，dup 标记随主图幅变化同步重写。
    frame_by_id = {fr["id"]: fr for fr in frames}
    cand_per_frame = Counter(row.get("frame_id") for row in candidates if row.get("frame_id"))
    for fr in frames:
        fr["cand_count"] = cand_per_frame.get(fr["id"], 0)
    combo_groups: dict[tuple[tuple[str, ...], str], list[dict[str, Any]]] = defaultdict(list)
    for fr in frames:
        combo_groups[(tuple(fr["floors"]), fr["view"])].append(fr)
    for rows in combo_groups.values():
        if len(rows) <= 1:
            continue
        main = max(rows, key=lambda f: (f["cand_count"], f["seg_count"]))
        for fr in rows:
            is_main = fr is main
            if fr["is_main"] != is_main:
                fr["is_main"] = is_main
                if is_main:
                    fr.pop("duplicate_of", None)
                else:
                    fr["duplicate_of"] = main["id"]
    for row in candidates:
        fr = frame_by_id.get(row.get("frame_id"))
        if fr is None:
            continue
        if fr["is_main"]:
            row.pop("duplicate_frame", None)
            row.pop("duplicate_of", None)
        else:
            row["duplicate_frame"] = True
            row["duplicate_of"] = fr.get("duplicate_of", "")

    elev_rows = floor_elevations(frames, elevation_texts(texts))
    by_status = Counter(row["status"] for row in candidates)
    by_conf = Counter("confirmed" if row["confidence"] >= 0.90 else
                      "inferred" if row["confidence"] >= 0.50 else "review_required"
                      for row in candidates)
    by_cat_main = Counter(row["category"] for row in candidates if not row.get("duplicate_frame"))
    summary = {
        "source_layers": len(data.get("layers") or []),
        "geometry_segments": sum(len(s or []) for s in (data.get("geometry_segments") or [])),
        "candidates": len(candidates),
        "by_category": dict(Counter(row["category"] for row in candidates)),
        "by_category_main_frames": dict(by_cat_main),
        "by_tier": dict(by_conf),
        "by_status": dict(by_status),
        "door_window_unattached": unattached,
        "slab_fallback_loops": slab_fallback,
        "slab_grid_cells": slab_grid_cells,
        "slab_grid_truncated": slab_grid_truncated,
        "frames": [{"id": fr["id"], "view": fr["view"], "floors": fr["floors"],
                    "seg_count": fr["seg_count"], "is_main": fr["is_main"],
                    "duplicate_of": fr.get("duplicate_of", ""),
                    "bbox": [round(v, 1) for v in fr["bbox"]]}
                   for fr in frames],
        "grid_axes_x": len(gx_list), "grid_axes_y": len(gy_list),
        "floor_titles": [t["floor"] for t in titles],
        "floor_z_m": {r["floor"]: r["z_m"] for r in elev_rows},
        "mm_per_unit": scale,
    }
    payload: dict[str, Any] = {
        "schema": SCHEMA,
        "source_file": path.name,
        "summary": summary,
        "member_geometry": candidates,
        "floor_title_evidence": titles,
        "floor_elevations": elev_rows,
        "boundary": "只输出构件几何落位候选（位置/尺寸/编号证据）；全部 final_quantity=false，"
                    "不计算工程量、不算量、不判合规、不出 BIM 模型。",
    }
    return contractize_payload(payload, source=path.name)


# ---------------------------------------------------------------- 输出
def write_markdown(payload: dict[str, Any], path: Path) -> None:
    s = payload["summary"]
    lines = [
        "# 构件几何落位候选", "",
        f"- 源文件：`{payload['source_file']}`",
        f"- 候选 {s['candidates']}；分类：{s['by_category']}",
        f"- 分档：confirmed {s['by_tier'].get('confirmed', 0)} / inferred {s['by_tier'].get('inferred', 0)} / review_required {s['by_tier'].get('review_required', 0)}",
        f"- 楼层图名：{s['floor_titles'] or '未识别'}",
        "", "> 全部候选 final_quantity=false；不算量、不判合规。", "",
        "| 类别 | 编号 | 楼层 | 厚/宽(mm) | 置信 | 状态 | 方法 |", "|---|---|---|---|---|---|---|",
    ]
    for row in payload["member_geometry"][:400]:
        dim = row.get("thickness_mm") or row.get("width_mm") or ""
        lines.append(f"| {row['category']} | {row.get('code','')} | {row.get('floor','')} | {dim} | "
                     f"{row['confidence']} | {row['status']} | {row['method']} |")
    path.write_text("\n".join(lines), encoding="utf-8")


def write_csv(payload: dict[str, Any], path: Path) -> None:
    with path.open("w", newline="", encoding="utf-8-sig") as fh:
        writer = csv.writer(fh)
        writer.writerow(["id", "category", "system", "code", "floor", "geometry", "thickness_mm",
                         "length_mm", "width_mm", "confidence", "status", "method"])
        for row in payload["member_geometry"]:
            g = row.get("geometry") or []
            writer.writerow([row["id"], row["category"], row.get("system", ""), row.get("code", ""),
                             row.get("floor", ""), ";".join(str(v) for v in g),
                             row.get("thickness_mm", ""), row.get("length_mm", ""), row.get("width_mm", ""),
                             row["confidence"], row["status"], row["method"]])


def main() -> int:
    import pyboot
    pyboot.ensure_utf8_io()
    parser = argparse.ArgumentParser(description="从块展开件/cad_scan 详情 JSON 提取构件几何落位候选。")
    parser.add_argument("inputs", nargs="+", help="*.blocks.json 或 cad_scan --detail-json 文件")
    parser.add_argument("--out-dir", default="构件几何落位")
    parser.add_argument("--wall-min", type=float, default=100.0, help="墙厚下限 mm")
    parser.add_argument("--wall-max", type=float, default=400.0, help="墙厚上限 mm")
    parser.add_argument("--beam-min", type=float, default=200.0, help="梁宽下限 mm")
    parser.add_argument("--beam-max", type=float, default=400.0, help="梁宽上限 mm")
    parser.add_argument("--link-radius", type=float, default=2000.0, help="编号文字关联半径，图面单位")
    parser.add_argument("--cluster-gap", type=float, default=800.0, help="楼梯/栏杆成组间距，图面单位")
    parser.add_argument("--frame-radius", type=float, default=60000.0,
                        help="图幅半径：图名归属轴网段的距离上限，图面单位")
    args = parser.parse_args()
    if min(args.wall_min, args.wall_max, args.beam_min, args.beam_max, args.link_radius,
           args.cluster_gap, args.frame_radius) <= 0:
        parser.error("阈值必须大于 0")
    guard = start_mem_guard(name="cad_member_geometry内存闸")
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    outputs = []
    payload = None
    for value in args.inputs:
        src = Path(value)
        if not src.exists():
            raise FileNotFoundError(src)
        payload = analyze_file(src, args)
        jp = out_dir / f"{src.stem}.member-geometry.json"
        mp = out_dir / f"{src.stem}.member-geometry.md"
        cp = out_dir / f"{src.stem}.member-geometry.csv"
        jp.write_text(json.dumps(payload, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        write_markdown(payload, mp)
        write_csv(payload, cp)
        outputs.append(str(jp))
    print(json.dumps({"inputs": [str(x) for x in args.inputs], "mem_guard": guard,
                      "summary": payload["summary"], "outputs": outputs}, ensure_ascii=False, separators=(",", ":")))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
