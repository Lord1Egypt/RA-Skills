#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""cad_elevation.py — 高程通道体检：这份图的 Z 能不能当地形用，单位与坐标系是哪一套。

为什么单独一个入口
------------------
土方（方格网/断面/挖填平衡）与测绘（等高线/控制点/坐标网格）看起来是两个专业，
实际卡在同一个前置：**图上有没有带 Z 的几何 + 图纸用的是哪套单位与坐标系**。
这两件事判错，后面所有量都是错的：
- 把「块内绘制偏移 0.331」当成地面高程，会把整个场地抬 0.331 m；
- 把毫米图纸坐标当米，一条 450 的道路会算成 0.45 m；
- 把 3 度带带号当成坐标前缀，中央子午线会差 3 个带。

判定口径（拿不到就明说，不猜）
------------------------------
Z 分四档，按「Z 能不能当地形用」从高到低：
  terrain     有序高程、成线、覆盖面大 → 可做地形分析（仍须复核基准）
  scattered   有非零 Z，但零散、短、不成线 → 多为块内偏移/符号抬高，不是地形
  flat        非零占比极低 → 纯平面图，图上没有地形
  non-planar  存在 |z| 超过阈值 → 坐标系/单位混入（套图残留常见），必须先剔

单位与坐标系分开判，因为二者不耦合：一个 mm 图纸可以是本地坐标，一个 m 图纸可以是
高斯投影坐标。每条结论都带证据与置信度，低置信度标 review 而不是给个数糊过去。

红线
----
- 只读详情 JSON，不碰原图；不出量、不判合规、不给土方数值。
- 高程基准（1985 黄海 / 吴淞 / 假定）只从文字线索给候选，绝不替设计确认。
"""
from __future__ import annotations

import argparse
import collections
import csv
import json
import math
import re
import sys
from pathlib import Path

from cad_common import common_pattern
from cad_common import elevation_point_cloud as common_elevation_point_cloud

SKILL_DIR = Path(__file__).resolve().parent.parent
RULES_PATH = SKILL_DIR / "rules" / "elevation.json"

DEFAULT_RULES = {
    "z_epsilon": 0.001,
    "z_outlier_abs": 100000.0,
    # 低于这个量级的 Z 一律视为绘制偏移（线宽抬升、块内微移），不是地形高程
    "symbol_offset_max": 1.0,
    "terrain": {
        "min_segments": 20,
        "min_distinct": 5,
        "z_min": 0.5,
        "z_max": 10000.0,
        "min_bbox_coverage": 0.2,
    },
    "units": {
        "scale_patterns": ["1\\s*[:：]\\s*(\\d{1,4})"],
        "mm_words": ["毫米", "mm", "MM", "Mm"],
        "m_words": ["米", "高程(m)", "(m)"],
        "paper_mm_bbox_max": 200000.0,
        "survey_m_bbox_min": 100000.0,
    },
    "crs": {
        "easting_offset": 500000.0,
        "half_width": 350000.0,
        "gk3_zone_range": [25, 45],
        "gk6_zone_range": [13, 23],
        "local_abs_max": 100000.0,
    },
    "datum_clues": ["±0.00", "±0.000", "绝对标高", "1985", "黄海", "吴淞", "珠江", "大地高程",
                    "相对标高", "假定标高"],
}


def load_rules() -> dict:
    rules = json.loads(json.dumps(DEFAULT_RULES))
    if RULES_PATH.is_file():
        try:
            override = json.loads(RULES_PATH.read_text(encoding="utf-8"))
            for k, v in (override or {}).items():
                if isinstance(v, dict) and isinstance(rules.get(k), dict):
                    rules[k].update(v)
                else:
                    rules[k] = v
        except Exception as exc:
            sys.stderr.write(f"[cad_elevation] 规则文件读取失败，用内置默认：{exc}\n")
    return rules


# ------------------------------------------------------------------ Z 通道
def collect_z(data: dict, rules: dict):
    """把 geometry_segments_z 按文件摊平成段表，顺带剔除越界值。

    返回 (files, notes)。files 每项：{index, segments:[(x1,y1,z1,x2,y2,z2)], bbox}
    """
    notes: list[str] = []
    zfiles = data.get("geometry_segments_z") or []
    flat = data.get("geometry_segments") or []
    eps = float(rules.get("z_epsilon", 0.001))
    limit = float(rules.get("z_outlier_abs", 1e5))
    out = []
    if not zfiles:
        notes.append("详情 JSON 里没有 geometry_segments_z：请用 `cad_scan --with-geom --with-z` 重扫")
        return out, notes
    names = [Path(p).name for p in (data.get("source_paths") or [])]
    for i, rows in enumerate(zfiles):
        segs = []
        bad = 0
        raw_layers = (data.get("geometry_layers") or [])
        f_layers = raw_layers[i] if i < len(raw_layers) else []
        for j, r in enumerate(rows or []):
            if not isinstance(r, (list, tuple)) or len(r) < 6:
                continue
            try:
                x1, y1, z1, x2, y2, z2 = (float(r[0]), float(r[1]), r[2], float(r[3]), float(r[4]), r[5])
            except Exception:
                continue
            if z1 is None and z2 is None:
                continue
            z1f = 0.0 if z1 is None else float(z1)
            z2f = 0.0 if z2 is None else float(z2)
            if abs(z1f) > limit or abs(z2f) > limit:
                bad += 1
                continue
            # 浮点噪声（1e-7 级 elevation 残留）按 0 处理，否则会虚增"不同高程值"个数
            if abs(z1f) < eps:
                z1f = 0.0
            if abs(z2f) < eps:
                z2f = 0.0
            layer = ""
            if j < len(f_layers):
                layer = str(f_layers[j] or "")
            segs.append((x1, y1, z1f, x2, y2, z2f, layer))
        xs = [s[0] for s in segs] + [s[3] for s in segs]
        ys = [s[1] for s in segs] + [s[4] for s in segs]
        bbox = (min(xs), min(ys), max(xs), max(ys)) if xs else None
        out.append({
            "index": i,
            "name": names[i] if i < len(names) else f"file#{i + 1}",
            "segments": segs,
            "bbox": bbox,
            "raw_rows": len(rows or []),
            "outlier_dropped": bad,
            "plain_bbox": _bbox_of(flat[i]) if i < len(flat) else None,
        })
        if bad:
            notes.append(f"{out[-1]['name']}: {bad} 段 Z 超出 ±{limit:g}，判为坐标系/单位混入，已排除")
    return out, notes


def _bbox_of(rows) -> tuple | None:
    xs, ys = [], []
    for r in rows or []:
        if isinstance(r, (list, tuple)) and len(r) >= 4:
            try:
                xs += [float(r[0]), float(r[2])]
                ys += [float(r[1]), float(r[3])]
            except Exception:
                continue
    return (min(xs), min(ys), max(xs), max(ys)) if xs else None


def _grid_cover(segs: list, bbox: tuple, n: int = 8) -> set:
    """把线段端点落到 n×n 网格，返回占用的格子集合。"""
    if not segs or not bbox:
        return set()
    w = max(bbox[2] - bbox[0], 1e-9)
    h = max(bbox[3] - bbox[1], 1e-9)
    out = set()
    for s in segs:
        for (x, y) in ((s[0], s[1]), (s[3], s[4])):
            gx = min(n - 1, max(0, int((x - bbox[0]) / w * n)))
            gy = min(n - 1, max(0, int((y - bbox[1]) / h * n)))
            out.add((gx, gy))
    return out


def profile_z(f: dict, rules: dict) -> dict:
    """给单文件的 Z 定性：terrain / scattered / flat / non-planar。"""
    segs = f["segments"]
    eps = float(rules.get("z_epsilon", 0.001))
    sym_max = float(rules.get("symbol_offset_max", 1.0))
    t = rules.get("terrain") or {}
    total = len(segs)
    zvals = []
    for s in segs:
        zvals.append(s[2])
        zvals.append(s[5])
    hist = collections.Counter(round(z, 3) for z in zvals)
    nonzero_vals = [z for z in zvals if abs(z) >= eps]
    distinct = sorted(set(round(z, 3) for z in nonzero_vals))
    nonzero_segs = sum(1 for s in segs if abs(s[2]) >= eps or abs(s[5]) >= eps)
    res = {
        "segments": total,
        "nonzero_segments": nonzero_segs,
        "nonzero_ratio": round(nonzero_segs / total, 4) if total else 0.0,
        "distinct_values": len(distinct),
        "z_min": min(distinct) if distinct else 0.0,
        "z_max": max(distinct) if distinct else 0.0,
        "top_values": [[k, v] for k, v in hist.most_common(12)],
        "outlier_dropped": f["outlier_dropped"],
    }
    if not total:
        res["kind"] = "empty"
        res["reason"] = "没有可用几何段"
        return res
    if nonzero_segs == 0:
        res["kind"] = "flat"
        res["reason"] = "全部线段 Z=0（含 elevation 省略），是纯平面图"
        return res
    # 地形候选：条数、不同高程数、量级、覆盖范围四项都要过
    cand = [s for s in segs
            if abs(s[2]) >= float(t.get("z_min", 0.5)) or abs(s[5]) >= float(t.get("z_min", 0.5))]
    cand = [s for s in cand
            if abs(s[2]) <= float(t.get("z_max", 10000)) and abs(s[5]) <= float(t.get("z_max", 10000))]
    zset = set()
    for s in cand:
        zset.add(round(s[2], 3))
        zset.add(round(s[5], 3))
    # 覆盖率用「网格占用」而不是「面积比」：等高线、道路中心线是线状的，
    # 用外接矩形面积比会把铺满场地的等高线算成 2%，反过来把一小块实体墙算成 100%。
    coverage = 0.0
    if cand and f["bbox"]:
        occ = _grid_cover(segs, f["bbox"])
        cov = _grid_cover(cand, f["bbox"])
        coverage = round(len(cov & occ) / max(len(occ), 1), 4)
    # 决定性判据：同一高程上的线要够长。等高线/方格线必须横跨场地，一条几十米长；
    # 而「块内绘制偏移」虽然高程值分布得开、也铺在各个角落，但每一段只有几个单位长
    # （实测某总图 22.839 这个高程只有 2 段、合计 7 单位，而场地跨度 12780 单位）。
    by_z_len: dict[float, float] = collections.defaultdict(float)
    for s in cand:
        zk = s[2] if abs(s[2]) >= abs(s[5]) else s[5]
        by_z_len[round(zk, 3)] += math.hypot(s[3] - s[0], s[4] - s[1])
    span = 0.0
    if f["bbox"]:
        span = max(f["bbox"][2] - f["bbox"][0], f["bbox"][3] - f["bbox"][1])
    longest = max(by_z_len.values(), default=0.0)
    longest_ratio = round(longest / span, 4) if span else 0.0
    res["longest_line_by_z"] = round(longest, 1)
    res["longest_line_ratio"] = longest_ratio
    res["top_z_by_length"] = [[z, round(v, 1)]
                              for z, v in sorted(by_z_len.items(), key=lambda kv: -kv[1])[:6]]
    res["terrain_candidates"] = {
        "segments": len(cand),
        "distinct": len(zset),
        "bbox_coverage": coverage,
    }
    res["z_range"] = [min([s[2] for s in cand] + [s[5] for s in cand], default=0.0),
                      max([s[2] for s in cand] + [s[5] for s in cand], default=0.0)]
    # 图层交叉：带 Z 的线落在哪些图层上，往往比 Z 值本身更能说明它是什么。
    # 实测某基础图 1560 段非零 elevation 全在「剖面钢筋 / WCOL_DE_REIND / CSX / PUB_DIM」
    # 上，elevation 取 50/35/70/100 这类整数——那是配筋详图用 elevation 把不同层位的
    # 钢筋错开绘制，避免线叠在一起，跟地形毫无关系。只看 Z 值会把它判成地形。
    sym_pat = "|".join(rules.get("symbol_layers") or [])
    ter_pat = "|".join(rules.get("terrain_layers") or [])
    sym_n = ter_n = 0
    layer_hits: collections.Counter = collections.Counter()
    for s in cand:
        ln = s[6] if len(s) > 6 else ""
        if sym_pat and re.search(sym_pat, ln, re.I):
            sym_n += 1
            layer_hits[ln] += 1
        elif ter_pat and re.search(ter_pat, ln, re.I):
            ter_n += 1
            layer_hits[ln] += 1
    sym_ratio = round(sym_n / len(cand), 4) if cand else 0.0
    res["symbol_layer_ratio"] = sym_ratio
    res["symbol_layers"] = [[k, v] for k, v in layer_hits.most_common(6)]
    min_len = float(t.get("min_longest_line_ratio", 0.1))
    ok = (len(cand) >= int(t.get("min_segments", 20))
          and len(zset) >= int(t.get("min_distinct", 5))
          and coverage >= float(t.get("min_bbox_coverage", 0.2))
          and longest_ratio >= min_len
          and sym_ratio < float(rules.get("symbol_layer_ratio_max", 0.5)))
    if ok:
        res["kind"] = "terrain"
        res["reason"] = (f"{len(cand)} 段落在 0.5~{t.get('z_max', 10000):g} m 量级、"
                         f"{len(zset)} 个不同高程、覆盖场内 {coverage:.0%} 范围，"
                         f"最高程线长 {longest:.0f}（占场地跨度 {longest_ratio:.0%}）")
        return res
    if sym_ratio >= float(rules.get("symbol_layer_ratio_max", 0.5)):
        res["kind"] = "symbol-layered"
        top = "、".join(f"{k}×{v}" for k, v in layer_hits.most_common(4))
        res["reason"] = (f"{sym_n}/{len(cand)} 段带 Z 的线落在符号类图层（{top}）："
                         f"elevation 是绘图时把不同层位错开的手段，不是地形高程")
        return res
    # 不成地形：再看是不是"小量偏移"（线宽抬升、块内绘制错位）
    small = [z for z in nonzero_vals if abs(z) <= sym_max]
    if nonzero_vals and len(small) / len(nonzero_vals) >= 0.9:
        res["kind"] = "scattered"
        res["reason"] = (f"非零 Z 共 {len(nonzero_vals)} 个值，其中 {len(small)} 个 ≤{sym_max:g}，"
                         f"且成线不足（{len(cand)} 段/需 {t.get('min_segments', 20)}），"
                         f"判为绘制偏移或符号抬高，不是地形")
        return res
    res["kind"] = "scattered"
    res["reason"] = (f"有 {nonzero_segs} 段非零 Z（{len(distinct)} 个不同高程），但"
                     + ("成线不足" if len(cand) < int(t.get("min_segments", 20)) else "")
                     + (f"最长同高程线只有 {longest:.0f} 单位（占场地 {longest_ratio:.1%}，"
                        f"需 ≥{min_len:.0%}），不是等高线而是零散图元"
                        if longest_ratio < min_len else "")
                     + (f"覆盖不足（{coverage:.0%}）" if coverage < float(t.get("min_bbox_coverage", 0.2)) else "")
                     + "，不足支撑地形分析")
    return res


# ------------------------------------------------------------- 高程点云（POINT）
def point_terrain(points: list[dict], rules: dict, texts: list[dict] | None = None) -> dict:
    """判图上的高程点是不是真地面高程——直接调公共实现，三个脚本同一口径。

    为什么必须单独判这一档：测绘地形图和土方图把地面高程存在点的 z 里，等高线一条都不画。
    只看 LINE/LWPOLYLINE 的 Z 会把一份完好的地形测量图判成"无地形"。

    实测三份真图把三条通道各占了一条，缺哪条都误判：
    - 华山土方：LINE 892 / LWPOLYLINE 2906 全 Z=0，但 POINT 2977 个带非零 z（21.62~32.79）→ 通道①
    - 舜华路方格网：POINT 一个没有，635 个 GC200 符号块的**插入点 z** 是 101.46~109.87 → 通道②
    - B5 土石分界：180 个 POINT 挂在 `ZDH`（占地户）图层，图上只有 4 个「49.40/49.65」——
      那是**图廓坐标的公里写法**（角点 61750/49400 写成 61.75/49.40），不是标高。旧版拿它
      当注记把这 180 个点一票否决，可它的 1588 个符号块插入点 z（82.91~98.97）才是高程 → 通道②+护栏
    """
    cloud = common_elevation_point_cloud(texts or [], rules)
    res = {
        "points": cloud.get("count", 0),
        "nonzero": cloud.get("count", 0),
        "nonzero_ratio": 1.0 if cloud.get("count") else 0.0,
        "points_used": cloud.get("count", 0),
        "distinct_z": cloud.get("distinct_z", 0),
        "z_range": cloud.get("z_range"),
        "bbox": cloud.get("bbox"),
        "extent": cloud.get("extent"),
        "dropped_isolated": cloud.get("dropped_isolated", 0),
        "kind": cloud.get("kind", "none"),
        "reason": cloud.get("reason", ""),
        "channels": cloud.get("channels") or {},
        "sources": cloud.get("sources") or [],
        "surface": cloud.get("surface"),
        "labels": cloud.get("labels", 0),
        "labels_excluded_frame": cloud.get("labels_excluded_frame", 0),
    }
    if cloud.get("verify"):
        v = cloud["verify"]
        res["verify"] = {"reason": v.get("reason", ""), "trusted": v.get("trusted"),
                         "basis": v.get("basis"), "count": v.get("count"),
                         "median_point_z": v.get("median_z"),
                         "median_label": v.get("median_label")}
    return res


# ------------------------------------------------------------- 单位与坐标系
def guess_unit(f: dict, texts: list[dict], rules: dict, primary_bbox=None) -> dict:
    """单位判定：先看图上写没写，再看坐标量级，最后看图元尺寸。

    primary_bbox 传主簇范围：整份图的 bbox 是多套坐标系并集（可达 6.8e6），
    拿并集判"跨度 >200000 所以是 m 制"是把混入的残留当成本工程。
    """
    u = rules.get("units") or {}
    evidence = []
    votes = collections.Counter()
    for pat in (u.get("scale_patterns") or [common_pattern("scale_pattern")]):
        for t in texts:
            txt = str(t.get("text") or "")
            if re.search(pat, txt):
                evidence.append(f"图面标注比例尺「{txt.strip()[:28]}」")
                votes["has_scale"] += 1
                break
    all_text = " ".join(str(t.get("text") or "") for t in texts)
    # 只认**全局单位声明**（"尺寸除注明外均以m计"），不认"100mm厚碎石"这种构造做法里的单位。
    # 后者与坐标单位无关，早期按裸关键词命中会把一份 m 制总图判成 mm 制。
    for decl in u.get("unit_declarations") or []:
        unit = str(decl.get("unit") or "")
        m = re.search(str(decl.get("pattern") or ""), all_text)
        if unit and m:
            votes[unit] += 2
            idx = m.start()
            evidence.append(f"单位声明「…{all_text[max(0, idx - 16):idx + 18]}…」→ {unit}")
    bb = primary_bbox or f.get("bbox")
    span = max((bb[2] - bb[0]) if bb else 0, (bb[3] - bb[1]) if bb else 0)
    # 跨度判据只在大跨度时表态：mm 制图纸的整幅也就 200000 mm，但 m 制总图跨度
    # 可以到一万多米。早期用"≤200000 就算 mm"，把一份跨度 12780 m 的总图判成 mm 制。
    if bb:
        if span >= 5000:
            votes["m"] += 2
            evidence.append(f"主簇跨度 {span:.0f} 单位，按 5 m 起步的场地尺度看是 m 制")
        elif span <= 2000:
            votes["mm"] += 1
            evidence.append(f"主簇跨度 {span:.0f} 单位，也可能是 mm 制图纸坐标")
    # 圆半径：mm 图纸上的圆半径中位数通常几十到几百，m 图纸 0.1~10
    ents = f.get("circle_radius_median")
    if ents is not None:
        if ents >= 20:
            votes["mm"] += 1
            evidence.append(f"圆半径中位数 {ents:.1f}（≥20 更符合 mm 制）")
        elif ents <= 5:
            votes["m"] += 1
            evidence.append(f"圆半径中位数 {ents:.1f}（≤5 更符合 m 制）")
    likely = votes.most_common(1)[0][0] if votes else "unknown"
    if likely == "has_scale":
        likely = "unknown"
    total = sum(v for k, v in votes.items() if k in ("mm", "m"))
    conf = "high" if total >= 4 and abs(votes["mm"] - votes["m"]) >= 2 else (
        "medium" if total >= 2 and votes["mm"] != votes["m"] else "low")
    return {"likely": likely, "confidence": conf, "votes": dict(votes), "evidence": evidence[:6]}


def cluster_by_grid(segs: list, cell: float, texts: list[dict] | None = None) -> list[dict]:
    """按网格把线段中点分簇（8 邻域连通），返回排序后的簇。

    为什么必须分簇再判坐标系：套改图里常混着两三套坐标——本工程一套、被套用的
    原项目一套、贴着原点画的大样一套。整体 bbox 是它们的并集，拿并集去反算带号
    会得到"带号 33、中央子午线 99°"这种既不对应本工程、也不对应任何一套的数。

    排序先看**文字数**再看段数：实测某总图 87% 的线段挤在原点附近（图框、
    块定义里的示意线、残留图签），却是文字最少的地方；真正的主体图纸只占 13%
    的线但承载 456 条标注。按段数选主簇会把坐标系判成"本地坐标"。
    """
    if not segs:
        return []
    cells: dict[tuple[int, int], list[int]] = collections.defaultdict(list)
    for i, s in enumerate(segs):
        cx = int(math.floor(((s[0] + s[3]) / 2.0) / cell))
        cy = int(math.floor(((s[1] + s[4]) / 2.0) / cell))
        cells[(cx, cy)].append(i)
    seen = set()
    groups = []
    for key in list(cells):
        if key in seen:
            continue
        stack = [key]
        seen.add(key)
        comp = []
        while stack:
            ck = stack.pop()
            comp.append(ck)
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    nk = (ck[0] + dx, ck[1] + dy)
                    if nk in cells and nk not in seen:
                        seen.add(nk)
                        stack.append(nk)
        idxs = [i for ck in comp for i in cells[ck]]
        xs = [segs[i][0] for i in idxs] + [segs[i][3] for i in idxs]
        ys = [segs[i][1] for i in idxs] + [segs[i][4] for i in idxs]
        groups.append({"segments": len(idxs),
                       "bbox": (min(xs), min(ys), max(xs), max(ys)),
                       "cells": len(comp), "texts": 0, "idx": idxs})
    for t in texts or []:
        try:
            tx, ty = float(t.get("x")), float(t.get("y"))
        except Exception:
            continue
        for g in groups:
            b = g["bbox"]
            if b[0] <= tx <= b[2] and b[1] <= ty <= b[3]:
                g["texts"] += 1
                break
    groups.sort(key=lambda g: (-g["texts"], -g["segments"]))
    return groups


def guess_crs(f: dict, texts: list[dict], rules: dict) -> dict:
    """坐标系判定：高斯-克吕格投影（3/6 度带）还是本地/图纸坐标。

    判定基准是**实体最密集的那个空间簇**，不是整份图的 bbox——套改图里混多个
    坐标系是常态，用并集反算带号必错。
    """
    c = rules.get("crs") or {}
    segs = f.get("segments") or []
    if not segs:
        return {"kind": "unknown", "reason": "没有几何范围", "confidence": "low"}
    # 格子必须固定量级（默认 20 km）。曾按「整体跨度/12」自适应，结果 6.8e6 的跨度
    # 被切成 570 km 的巨格，把相距几百万单位的几套坐标系并成一簇，主簇中心落在
    # (483758, 32356) 这种两套坐标的中间，反算出的带号既不是本工程也不是残留项目。
    cell = float(c.get("cluster_cell", 20000.0))
    groups = cluster_by_grid(segs, cell, texts)
    main = groups[0]
    bb = main["bbox"]
    cx = (bb[0] + bb[2]) / 2.0
    cy = (bb[1] + bb[3]) / 2.0
    res = {"center": [round(cx, 2), round(cy, 2)],
           "bbox": [round(bb[0], 2), round(bb[1], 2), round(bb[2], 2), round(bb[3], 2)],
           "extent": [round(bb[2] - bb[0], 2), round(bb[3] - bb[1], 2)],
           "cluster_segments": main["segments"],
           "clusters": [{"segments": g["segments"],
                         "center": [round((g["bbox"][0] + g["bbox"][2]) / 2, 1),
                                    round((g["bbox"][1] + g["bbox"][3]) / 2, 1)],
                         "extent": [round(g["bbox"][2] - g["bbox"][0], 1),
                                    round(g["bbox"][3] - g["bbox"][1], 1)]}
                        for g in groups[:6]]}
    res["_groups"] = groups   # 供主流程取主簇下标做「主簇内 Z」统计，输出前会弹掉
    local_max = float(c.get("local_abs_max", 1e5))
    off = float(c.get("easting_offset", 500000.0))
    half = float(c.get("half_width", 350000.0))

    if abs(cx) <= local_max and abs(cy) <= local_max:
        res.update({"kind": "local", "confidence": "medium",
                    "reason": f"主簇中心 ({cx:.0f}, {cy:.0f}) 不在国家高斯-克吕格投影的数量级上，"
                              f"判为本地/施工坐标，不能直接反算经纬度"})
        if bb[2] - bb[0] <= 2000 and bb[3] - bb[1] <= 2000:
            res["note"] = "主簇范围很小，更像图纸坐标（mm 图纸的 mm 值）而不是实地坐标"
        return res

    # 国家高斯-克吕格投影的两种常见写法：
    # ① 含带号：东坐标 8 位，前 2 位是带号（如 39 500 000）
    # ② 不含带号：东坐标 6 位，500000 ± 350000
    lat_est = cy / 111320.0 if abs(cy) < 1e7 else None
    dlon = None
    if lat_est is not None and -90 <= lat_est <= 90:
        cosl = max(math.cos(math.radians(lat_est)), 0.2)
        dlon = round((cx - off) / (111320.0 * cosl), 3)
    cands = []
    for label, rng, cm_fn in (("3度带", c.get("gk3_zone_range"), lambda n: 3 * n),
                              ("6度带", c.get("gk6_zone_range"), lambda n: 6 * n - 3)):
        lo, hi = (rng or [0, 0])[0], (rng or [0, 0])[1]
        digits = len(str(int(abs(cx))))
        for take in (2, 1):
            if digits - take < 5:
                continue
            zone = int(abs(cx) // (10 ** (digits - take)))
            if not (lo <= zone <= hi):
                continue
            natural = abs(cx) - zone * 10 ** (digits - take)
            if abs(natural - off) <= half:
                score = 2 if take == 2 else 1
                cands.append({"zone": zone, "central_meridian": cm_fn(zone),
                              "band": label, "with_zone_prefix": take == 2,
                              "easting_offset_from_zone": round(natural, 1),
                              "score": score})
        # 不带带号：东坐标本身就是 500000±350000
        if abs(abs(cx) - off) <= half:
            cands.append({"zone": None, "central_meridian": None, "band": label,
                          "with_zone_prefix": False,
                          "easting_offset_from_zone": round(abs(cx), 1),
                          "score": 1,
                          "note": "东坐标为 6 位、不含带号，带号需按经度另行确定"})
    if cands:
        best = sorted(cands, key=lambda x: -x["score"])[0]
        res.update({"kind": "gauss-kruger", "confidence": "medium",
                    "zone_guess": best["zone"], "band": best["band"],
                    "central_meridian_guess": best["central_meridian"],
                    "with_zone_prefix": best["with_zone_prefix"],
                    "easting_offset_m": round(cx - off, 1),
                    "delta_lon_estimate_deg": dlon,
                    "lat_estimate_deg": round(lat_est, 2) if lat_est is not None else None,
                    "reason": (f"主簇（{main['segments']} 段）中心 ({cx:.1f}, {cy:.1f})，"
                               f"符合 {best['band']}"
                               + (f"第 {best['zone']} 带（中央子午线 {best['central_meridian']}°）"
                                  if best["zone"] else "（东坐标不含带号）")
                               + f"；东坐标偏离 500000 为 {cx - off:+.0f} m"
                               + (f"，约 {dlon:+.2f}° 经度" if dlon is not None else ""))})
        if best["zone"] is None:
            res["note"] = ("东坐标是 6 位、未加带号。带号不能从坐标本身反推（任何中央子午线"
                           "都能配出同一个东坐标），必须向设计确认；用错带号场地绝对位置会偏一整个带宽。")
        res["candidates"] = cands
        res["_groups"] = groups
        if len(groups) > 1 and groups[1]["segments"] >= max(50, main["segments"] * 0.1):
            res["mixed"] = [{"segments": g["segments"],
                             "center": [round((g["bbox"][0] + g["bbox"][2]) / 2, 1),
                                        round((g["bbox"][1] + g["bbox"][3]) / 2, 1)]}
                            for g in groups[1:5]]
        return res
    if abs(cx) > 1e5 or abs(cy) > 1e5:
        res.update({"kind": "survey-unknown", "confidence": "low",
                    "reason": "坐标量级像测量坐标，但不落在常见 3/6 度带号区间，"
                              "需向设计索取坐标系说明或带号"})
        return res
    res.update({"kind": "paper", "confidence": "medium",
                "reason": "坐标量级小，判为图纸坐标（无实地意义）"})
    return res


def datum_clues(texts: list[dict], rules: dict) -> dict:
    """高程基准线索：只给候选句，不判定。"""
    hits = []
    for t in texts:
        txt = str(t.get("text") or "")
        for kw in rules.get("datum_clues") or []:
            if kw in txt:
                hits.append({"keyword": kw, "text": txt.strip()[:80],
                             "x": t.get("x"), "y": t.get("y")})
                break
    # ±0.00 = 1985 高程 xxx 这类换算关系单独抓
    conv = []
    for h in hits:
        m = re.search(r"(?:±)?0\.00[^\d]{0,6}(\d+(?:\.\d+)?)\s*(?:m|米)?", h["text"])
        if m or re.search(r"=.*?(?:1[89]\d\d|20\d\d)\s*高程", h["text"]):
            conv.append(h["text"])
    return {"clues": hits[:12], "clue_count": len(hits),
            "conversions": list(dict.fromkeys(conv))[:6]}


def elevation_text_candidates(texts: list[dict]) -> dict:
    """文字里的高程标注候选：必须是"小数 2~3 位、量级像场地高程、且重复出现"。

    刻意保守：单次出现的 22.82 与尺寸标注无法区分，只报重复 2 次以上的，
    并且要求在数值上聚成一簇（极差 < 20 m），否则不进候选。
    带工程单位的数值（1.25MW / 5.0MWh / 0.4kV …）先排除——它们外形和高程一模一样，
    实测某储能总图的 1.25MW 被当成高程进了候选，把极差从 0.5 m 拉到 22 m。
    """
    unit_tail = re.compile(r"\s*(?:MW|MWh|MWp|kW|kWh|kV|kVA|kvar|V|A|m2|m²|m3|m³|%|台|套|个|根|块|座|面)",
                           re.I)
    vals = collections.defaultdict(list)
    for t in texts:
        txt = str(t.get("text") or "").strip()
        for m in re.finditer(r"(?<![\d.])(\d{1,3}\.\d{2,3})(?![\d])", txt):
            if unit_tail.match(txt[m.end():m.end() + 10]):
                continue
            v = float(m.group(1))
            if 0.5 <= v <= 5000:
                vals[round(v, 3)].append({"text": txt[:40], "x": t.get("x"), "y": t.get("y")})
    rep = {k: v for k, v in vals.items() if len(v) >= 2}
    if not rep:
        return {"count": 0, "values": [], "note": "没有重复出现的小数高程形态标注"}
    lo, hi = min(rep), max(rep)
    clustered = (hi - lo) <= 20.0
    return {
        "count": len(rep),
        "range": [lo, hi],
        "clustered": clustered,
        "values": [[k, len(v)] for k, v in sorted(rep.items())][:20],
        "note": ("数值聚成一簇，像场地设计标高" if clustered
                 else "数值分散，可能是尺寸/坐标而非高程"),
    }


# ------------------------------------------------------------------ 汇总
def verdict(fp: dict, unit: dict, crs: dict, elev_txt: dict,
            draw_extent: list[float] | None = None,
            pc_extent: list[float] | None = None,
            pc_count: int | None = None) -> dict:
    """能不能做地形/土方，一句话说清，并指出缺什么。

    `draw_extent` 是整张图的实体范围。高程点只覆盖场地一小角时必须降档：
    实测经十一路定位坐标图 108 个高程点铺满 555×754，而全图 4905×1152
    （占 7%），说「可做土方计算」就是骗人——那点数据只够画局部。
    """
    kind = fp.get("kind")
    if kind == "terrain-points":
        srcs = fp.get("sources") or []
        src_cn = {"POINT": "POINT 实体 z", "block": "高程点符号块插入点 z"}
        src_txt = "、".join(src_cn.get(x, x) for x in srcs) or "高程点"
        need = ["确认高程基准（1985 黄海/地方独立基准）",
                "确认坐标系（独立坐标系需向测绘单位索取定义，不能反算经纬度）",
                "要设计场平标高才能算挖填（只有自然地形算不出挖填平衡）"]
        ext = pc_extent or fp.get("extent") or [0.0, 0.0]
        cover = None
        if draw_extent and ext[0] > 0 and ext[1] > 0:
            dw = max(draw_extent[2] - draw_extent[0], 1.0)
            dh = max(draw_extent[3] - draw_extent[1], 1.0)
            cover = min((ext[0] / dw) * (ext[1] / dh), 1.0)
        if cover is not None and cover < 0.3:
            return {"can_terrain_analysis": True, "confidence": "medium",
                    "coverage": round(cover, 3),
                    "reason": (f"存在高程点云（来源：{src_txt}，{pc_count or '若干'} 个），"
                               f"但只铺满 {ext[0]:.0f}×{ext[1]:.0f}，约占全图 {cover:.0%}——"
                               f"只够画这一块的地形，不能当全场地形/土方依据"),
                    "need": ["缺的高程点要向测绘补测（或另找该场地地形图）"] + need}
        return {"can_terrain_analysis": True, "confidence": "high",
                "coverage": round(cover, 3) if cover is not None else None,
                "reason": f"存在高程点云（来源：{src_txt}），是原始地形测量成果，可做土方计算与地形分析",
                "need": need}
    if kind == "terrain":
        return {"can_terrain_analysis": True, "confidence": "medium",
                "reason": "图上存在成线的高程几何，可做地形/方格网候选",
                "need": ["确认高程基准（1985 黄海/吴淞/假定）", "确认坐标系带号与中央子午线"]}
    if kind == "flat":
        return {"can_terrain_analysis": False, "confidence": "high",
                "reason": "全部几何 Z=0，图上没有地形信息",
                "need": ["另要场平土方计算图（方格网或断面图）",
                         "另要原始地形测量图（带高程点的 1:500 测绘底图）"]}
    if kind == "empty":
        return {"can_terrain_analysis": False, "confidence": "high",
                "reason": "没有可用几何段", "need": ["先用 --with-geom --with-z 重扫"]}
    # scattered
    need = ["另要场平土方计算图（方格网/断面）或带高程点的地形底图"]
    if fp.get("outlier_dropped"):
        need.insert(0, "先剔除混入的其他坐标系几何（本文件存在超量级 Z）")
    return {"can_terrain_analysis": False, "confidence": "medium",
            "reason": f"有非零 Z 但不成地形（{fp.get('reason', '')}），不能据此算土方",
            "need": need}


def build_md(res: dict) -> str:
    L = []
    L.append("# 高程 / 单位 / 坐标系体检")
    L.append("")
    L.append(f"> 输入：{res['input']}")
    L.append(f"> 结论：**{res['verdict']['reason']}**")
    L.append(f"> 能否做地形分析：**{'可以（候选）' if res['verdict']['can_terrain_analysis'] else '不可以'}**"
             f"（置信度 {res['verdict']['confidence']}）")
    L.append("")
    L.append("## 一、Z 通道")
    L.append("")
    L.append("| 文件 | 段数 | 非零Z段 | 占比 | 不同高程 | Z 范围 | 判定 |")
    L.append("|---|---|---|---|---|---|---|")
    for f in res["files"]:
        p = f["z_profile"]
        rng = f"{p.get('z_min', 0):g} ~ {p.get('z_max', 0):g}" if p.get("distinct_values") else "—"
        L.append(f"| {f['name']} | {p['segments']} | {p['nonzero_segments']} | "
                 f"{p['nonzero_ratio']:.1%} | {p['distinct_values']} | {rng} | **{p['kind']}** |")
    L.append("")
    pc = res.get("point_cloud") or {}
    if pc.get("points"):
        ch = pc.get("channels") or {}
        L.append("### 高程点（三条通道一起判）")
        L.append("")
        L.append(f"- 带高程的点：**{pc['points']} 个**（已按位置去重）")
        pz = ch.get("point_z") or {}
        if pz:
            L.append(f"  - 通道① POINT 实体的 z：{pz['count']} 个，{pz['z_range'][0]:.2f}~{pz['z_range'][1]:.2f}，"
                     f"图层 {'、'.join(pz.get('layers') or []) or '—'}")
        bz = ch.get("insert_z") or {}
        if bz:
            L.append(f"  - 通道② 高程点符号块（{'、'.join(bz.get('block_names') or [])}）的插入点 z："
                     f"{bz['count']}/{bz.get('blocks', 0)} 个块带 z，{bz['z_range'][0]:.2f}~{bz['z_range'][1]:.2f}"
                     f"（{bz['distinct']} 种取值）——{'采信' if bz.get('accepted') else '**不采信**'}")
        bt = ch.get("block_text") or {}
        if bt.get("count"):
            L.append(f"  - 通道③ 符号块 + 邻近注记：{bt['count']} 对，"
                     f"注记到块心中位 {bt.get('offset_median')} 单位")
        elif bt.get("reason"):
            L.append(f"  - 通道③ {bt['reason']}")
        if pc.get("dropped_isolated"):
            L.append(f"- 已剔除块内定义残留点 {pc['dropped_isolated']} 个（(0,0)、(1.5,0.7) 这类，"
                     f"离现场几万单位；留用 {pc.get('points_used')} 个）")
        vv = pc.get("verify") or {}
        if vv.get("reason"):
            L.append(f"- 图层/量级校验：{vv['reason']}")
        if pc.get("z_range"):
            L.append(f"- 高程范围：**{pc['z_range'][0]:.2f} ~ {pc['z_range'][1]:.2f}**"
                     f"（高差 {pc['z_range'][1] - pc['z_range'][0]:.2f} m，{pc['distinct_z']} 种取值）")
        if pc.get("extent"):
            L.append(f"- 平面范围：{pc['extent'][0]:.1f} × {pc['extent'][1]:.1f} 单位"
                     f"，外接 {pc['bbox']}")
        L.append(f"- 判定：**{pc['kind']}** — {pc['reason']}")
        if pc.get("kind") == "terrain-points":
            L.append("")
            L.append("> 测绘地形图/土方图把地面高程存在**点**上，通常一根等高线都不画：有的存 POINT 的 z，"
                     "有的存高程点符号块的插入点 z，有的只写在符号旁的注记里。只看线段 Z 会把这类图"
                     "误判成「无地形」，**必须以高程点为准**。")
        L.append("")
    for f in res["files"]:
        p = f["z_profile"]
        L.append(f"**{f['name']}** — {p.get('reason', '')}")
        if p.get("top_values"):
            top = "，".join(f"{v:g}×{n}" for v, n in p["top_values"][:8])
            L.append(f"- 出现最多的 Z：{top}")
        tc = p.get("terrain_candidates")
        if tc:
            L.append(f"- 地形候选：{tc['segments']} 段 / {tc['distinct']} 个高程 / "
                     f"覆盖场内 {tc['bbox_coverage']:.0%}")
        pp = f.get("z_profile_primary")
        if pp:
            L.append(f"- **只看主簇**（本工程主体）：{pp['segments']} 段 / "
                     f"非零 {pp['nonzero_segments']} 段 / {pp['distinct_values']} 个高程 / "
                     f"判定 **{pp['kind']}**")
            L.append(f"  - {pp.get('reason', '')}")
        L.append("")
    L.append("## 二、单位")
    L.append("")
    for f in res["files"]:
        u = f["unit"]
        L.append(f"- **{f['name']}**：判为 `{u['likely']}`（置信度 {u['confidence']}）")
        for e in u.get("evidence") or []:
            L.append(f"  - {e}")
    L.append("")
    L.append("## 三、坐标系")
    L.append("")
    for f in res["files"]:
        c = f["crs"]
        L.append(f"- **{f['name']}**：`{c['kind']}`（{c.get('confidence', 'low')}）— {c.get('reason', '')}")
        if c.get("central_meridian_guess") is not None:
            L.append(f"  - 带号 {c.get('zone_guess')} / {c.get('band')}，"
                     f"中央子午线 **{c['central_meridian_guess']}°**")
            L.append("  - 带号是推算值，必须向设计确认；用错带号会让整个场地的绝对位置偏移一个带宽")
        for n in [c.get("note")]:
            if n:
                L.append(f"  - {n}")
    L.append("")
    L.append("## 四、高程基准线索")
    L.append("")
    d = res["datum"]
    if d["clue_count"]:
        for h in d["clues"]:
            L.append(f"- 「{h['text']}」")
        for cv in d.get("conversions") or []:
            L.append(f"- **换算关系**：「{cv}」")
    else:
        L.append("- 图上没找到高程基准相关文字（±0.00 / 绝对标高 / 1985 / 黄海 等）")
    L.append("")
    L.append("## 五、文字高程候选")
    L.append("")
    et = res["elevation_text"]
    if et["count"]:
        L.append(f"- {et['count']} 个重复出现的高程形态数值，范围 {et['range'][0]:g} ~ {et['range'][1]:g}")
        L.append(f"- {et['note']}")
        L.append(f"- 前几个：{'、'.join(f'{v:g}({n})' for v, n in et['values'][:8])}")
    else:
        L.append(f"- {et['note']}")
    L.append("")
    L.append("## 六、要补齐的东西")
    L.append("")
    for n in res["verdict"]["need"]:
        L.append(f"- {n}")
    if res["notes"]:
        L.append("")
        L.append("## 附：过程提示")
        L.append("")
        for n in res["notes"]:
            L.append(f"- {n}")
    L.append("")
    L.append(f"*本报告为通道体检与判定候选，`final_quantity=false`；"
             f"高程基准、坐标系、土方量均须设计确认。*")
    return "\n".join(L)


def main() -> int:
    ap = argparse.ArgumentParser(description="高程 / 单位 / 坐标系体检（土方与测绘的前置判定）")
    ap.add_argument("detail_json", help="cad_scan --with-geom --with-z --with-points --detail-json 产出的详情 JSON")
    ap.add_argument("--out-dir", default=".", help="输出目录")
    ap.add_argument("--prefix", default="", help="输出文件名前缀")
    args = ap.parse_args()

    path = Path(args.detail_json)
    if not path.is_file():
        raise SystemExit(f"[cad_elevation] 找不到详情 JSON：{path}")
    data = json.loads(path.read_text(encoding="utf-8"))
    rules = load_rules()
    texts = data.get("text_records") or []

    files, notes = collect_z(data, rules)
    # 圆半径中位数（单位判定的旁证）
    ents = data.get("geometry_entities") or []
    radii = []
    for e in ents:
        if isinstance(e, (list, tuple)) and len(e) >= 3:
            try:
                radii.append(float(e[2]))
            except Exception:
                continue
    radius_median = None
    if radii:
        radii.sort()
        radius_median = radii[len(radii) // 2]

    out_files = []
    for f in files:
        f["z_profile"] = profile_z(f, rules)
        f["circle_radius_median"] = radius_median
        f["crs"] = guess_crs(f, texts, rules)
        # 单位用主簇范围判，不用整份图并集（并集里混着别的坐标系，跨度会大到失真）
        f["unit"] = guess_unit(f, texts, rules, primary_bbox=f["crs"].get("bbox"))
        # 主簇内的 Z 单独算一份：整份图的 Z 混着原点残留与别项目图签，
        # 主簇才是本工程主体，两者差异本身就是「脏数据」的证据。
        groups = f["crs"].pop("_groups", None) or []
        if groups and len(groups[0]["idx"]) < len(f["segments"]):
            sub = [f["segments"][i] for i in groups[0]["idx"]]
            f["z_profile_primary"] = profile_z(
                {"segments": sub, "bbox": groups[0]["bbox"],
                 "outlier_dropped": f["outlier_dropped"]}, rules)
        out_files.append(f)

    # POINT 点云优先：真实测绘地形图把地面高程存在 POINT.z 里，等高线一条不画，
    # 只看线段 Z 会把好图判成 flat/scattered。点云成立时以点云为准，线段侧结论留作旁证。
    point_cloud = point_terrain([r for r in texts if r.get("kind") == "POINT"], rules, texts)

    unit_main = out_files[0]["unit"] if out_files else {"likely": "unknown", "confidence": "low", "evidence": []}
    crs_main = out_files[0]["crs"] if out_files else {"kind": "unknown", "confidence": "low"}
    fp_all = out_files[0]["z_profile"] if out_files else {"kind": "empty", "reason": "无几何"}
    # 结论以主簇为准：整份图里混着原点残留与别项目图签的 Z，那些不该参与「Z 能不能当地形用」的判断
    fp_main = (out_files[0].get("z_profile_primary") if out_files else None) or fp_all
    if point_cloud.get("kind") == "terrain-points":
        fp_main = {
            "kind": "terrain-points",
            "reason": point_cloud["reason"],
            "segments": point_cloud["nonzero"],
            "nonzero_segments": point_cloud["nonzero"],
            "nonzero_ratio": point_cloud["nonzero_ratio"],
            "distinct_values": point_cloud["distinct_z"],
            "z_min": point_cloud["z_range"][0],
            "z_max": point_cloud["z_range"][1],
            "top_values": [],
            "outlier_dropped": 0,
            "source": "高程点云（线段侧判定见 line_z_profile）",
            "sources": point_cloud.get("sources") or [],
            "channels": point_cloud.get("channels") or {},
            "line_z_profile": fp_all.get("kind"),
        }
    et = elevation_text_candidates(texts)
    # 土石分界图给的是「土石分界面」标高，不是自然地面（实测 B5 地块那张图：
    # 图名「土石分界5米方格网工程图」、说明「测绘土石分界面标高」）。不点出来，
    # 用户会拿分界面高程当原始地面，土方量直接错一个量级。
    interface_hits = []
    for t in texts:
        s_ = str(t.get("text") or "")
        if re.search(r"土石分界|土岩分界|岩面|土面|持力层|中风化|强风化", s_):
            interface_hits.append(s_.strip()[:90])
    res = {
        "contract": "cad-file-reader/v0",
        "kind": "elevation_profile",
        "input": str(path),
        "final_quantity": False,
        "files": out_files,
        "unit": unit_main,
        "crs": crs_main,
        "z_profile": fp_main,
        "point_cloud": point_cloud,
        "datum": datum_clues(texts, rules),
        "elevation_text": et,
        "interface_hits": interface_hits[:4],
        "notes": notes,
    }
    # 全图实体范围：高程点铺满多少，要跟它比才知道"够不够全场地"。
    # 用 2%~98% 分位，不用 min/max：图签、块内定义残留（实测 (1.5,0.7)）会把范围拉到几万单位，
    # 一拉就把正常图判成"高程点只占 0%"
    _xs = sorted(float(t["x"]) for t in texts
                 if isinstance(t.get("x"), (int, float)) and isinstance(t.get("y"), (int, float)))
    _ys = sorted(float(t["y"]) for t in texts
                 if isinstance(t.get("x"), (int, float)) and isinstance(t.get("y"), (int, float)))
    draw_extent = None
    if _xs:
        pick = lambda a, q: a[min(len(a) - 1, max(0, int(len(a) * q)))]  # noqa: E731
        draw_extent = [pick(_xs, 0.02), pick(_ys, 0.02), pick(_xs, 0.98), pick(_ys, 0.98)]
    res["verdict"] = verdict(fp_main, unit_main, crs_main, et, draw_extent,
                             (point_cloud or {}).get("extent"),
                             (point_cloud or {}).get("points"))
    if interface_hits and res["verdict"].get("can_terrain_analysis"):
        res["verdict"]["reason"] = (
            "存在高程点云，但这批标高是「土石分界面」高程（图上写明"
            f"「{interface_hits[0]}」），不是自然地面：分界面以上算土方、以下算石方，"
            "要算总挖方还缺自然地面标高")
        res["verdict"]["need"] = [
            "自然地面（原地面）标高——本图给的是土石分界面高程",
            "设计场平标高（竖向设计），才能算挖填",
            "确认坐标系（独立坐标系需向测绘单位索取定义，不能反算经纬度）",
        ]

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    stem = (args.prefix or path.stem.replace("_detail", "").replace(".detail", "")) + ".elevation"
    (out_dir / f"{stem}.json").write_text(
        json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    (out_dir / f"{stem}.md").write_text(build_md(res), encoding="utf-8")
    with open(out_dir / f"{stem}.csv", "w", newline="", encoding="utf-8-sig") as fh:
        w = csv.writer(fh)
        w.writerow(["文件", "段数", "非零Z段", "非零占比", "不同高程", "Z最小", "Z最大",
                    "Z判定", "地形候选段", "地形候选高程数", "覆盖比例", "单位", "单位置信",
                    "坐标系", "带号", "中央子午线"])
        for f in out_files:
            p, u, c = f["z_profile"], f["unit"], f["crs"]
            tc = p.get("terrain_candidates") or {}
            w.writerow([f["name"], p["segments"], p["nonzero_segments"],
                        f"{p['nonzero_ratio']:.4f}", p["distinct_values"],
                        p.get("z_min"), p.get("z_max"), p["kind"],
                        tc.get("segments"), tc.get("distinct"), tc.get("bbox_coverage"),
                        u.get("likely"), u.get("confidence"), c.get("kind"),
                        c.get("zone_guess"), c.get("central_meridian_guess")])

    print(build_md(res))
    print(f"\n已写出 {out_dir}/{stem}.md / .json / .csv", file=sys.stderr)
    if notes:
        print("\n[提示] " + "；".join(notes), file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
