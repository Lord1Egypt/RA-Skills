#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""cad_earthwork.py — 土方数据盘点：图上有方格网/等高线/断面/高程点吗，在哪个图层、多少条、可不可信。

边界：本脚本只陈述「图上有什么土方数据、缺哪类数据、这批数字可不可信」。
不判断该用哪种算量算法、不推算量结果、不给「够不够算」的结论——那是算量 skill 的职责。

为什么要做"体检"而不是直接算
----------------------------
土方量算错最常见的原因不是算错公式，而是**拿不该算的图去算**。实测某储能总图：
- 全图 58463 段几何，非零 Z 只有 627 段，最长同高程线 69 单位（占场地 0.5%）——不是等高线；
- 「5-地形」「GCD」「DMTZ」「GXYZ」这些图层名字很唬人，上面一条线段都没有；
- 文字里搜「方格 / 等高 / 断面 / 土方 / 挖方 / 填方」全部 0 命中，只有一句
  「室外设计标高 ±0.00 相当于 1985 高程 22.82 m」。

这张图能算的只有"设计标高是多少"，算不了土方。硬算就会编数。所以本脚本的产出是
**判定与缺项清单**，不是土方量。

方格网怎么认（这是最容易骗人的一步）
------------------------------------
两组近似垂直、各自等距的平行线族，看起来就是方格网——但**建筑轴网长得一模一样**。
区分靠交点：方格网的交点上（或旁边）必须挂着高程形态的文字（2~3 位小数），轴网没有。
判据因此是「交点附近有高程文字的比例 ≥ 30%」，达不到就降级成 `grid-like`，
明确写"更像轴网，不当方格网用"。

红线
----
- 只读；不出土方量、不判挖填平衡、不替代测量成果。
- 缺什么就报什么，凑不齐条件不硬算。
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

from cad_common import (elevation_point_cloud as common_elevation_point_cloud,
                        elev_labels as common_elev_labels)

SKILL_DIR = Path(__file__).resolve().parent.parent
RULES_PATH = SKILL_DIR / "rules" / "earthwork.json"

DEFAULT_RULES = {
    "grid": {
        "angle_tol_deg": 4.0,
        "min_lines_per_family": 3,
        "spacing_cv_max": 0.25,
        "perpendicular_tol_deg": 12.0,
        "min_intersections": 6,
        "elev_label_radius": 4000.0,
        "elev_label_ratio_min": 0.3,
    },
    "contour": {
        "min_lines": 8,
        "min_length_ratio": 0.15,
    },
    "elev_label": r"^\d{1,3}\.\d{2,3}$",
    "station_label": r"^[Kk]?\d{1,2}\s*\+\s*\d{3}(?:\.\d+)?$",
    "section_layers": ["断面", "剖面", "SECTION", "PROFILE"],
    "earthwork_words": ["方格", "等高", "断面", "土方", "挖方", "填方", "挖填", "平整",
                        "土石方", "场平", "竖向"],
    "survey_words": ["控制点", "水准点", "图根", "导线点", "坐标网格", "高程点", "埋石"],
}


def load_rules() -> dict:
    rules = json.loads(json.dumps(DEFAULT_RULES))
    if RULES_PATH.is_file():
        try:
            ov = json.loads(RULES_PATH.read_text(encoding="utf-8"))
            for k, v in (ov or {}).items():
                if isinstance(v, dict) and isinstance(rules.get(k), dict):
                    rules[k].update(v)
                else:
                    rules[k] = v
        except Exception as exc:
            sys.stderr.write(f"[cad_earthwork] 规则读取失败，用默认：{exc}\n")
    return rules


def load_geometry(detail: dict):
    """返回 [(x1,y1,x2,y2,layer)] 与 (x1,y1,z1,x2,y2,z2) 列表。"""
    segs_all = detail.get("geometry_segments") or []
    layers_all = detail.get("geometry_layers") or []
    z_all = detail.get("geometry_segments_z") or []
    segs, zrows = [], []
    for fi, ss in enumerate(segs_all):
        lays = layers_all[fi] if fi < len(layers_all) else []
        for i, s in enumerate(ss):
            if not isinstance(s, (list, tuple)) or len(s) < 4:
                continue
            try:
                x1, y1, x2, y2 = (float(s[0]), float(s[1]), float(s[2]), float(s[3]))
            except Exception:
                continue
            ln = str(lays[i] or "") if i < len(lays) else ""
            segs.append((x1, y1, x2, y2, ln))
    for zz in z_all:
        for r in zz or []:
            if isinstance(r, (list, tuple)) and len(r) >= 6:
                try:
                    zrows.append((float(r[0]), float(r[1]), r[2], float(r[3]), float(r[4]), r[5]))
                except Exception:
                    continue
    return segs, zrows


def line_angle(s) -> float:
    """线段方向，归一到 [0, 180)：水平线无论画成向左还是向右，都必须得到 0°。

    不能只写 `atan2(...) % 180`：浮点会给出 179.9999999999 这种值，
    它和 0° 是同一方向却落在不同桶里，桶内平均角度被拉到 37.9°，
    法向随之歪掉，等距聚类全乱。先把方向向量翻到右半平面再取角。
    """
    dx, dy = s[2] - s[0], s[3] - s[1]
    if dx < 0 or (abs(dx) < 1e-12 and dy < 0):
        dx, dy = -dx, -dy
    a = math.degrees(math.atan2(dy, dx)) % 180.0
    return 0.0 if a >= 180.0 - 1e-9 else a


def seg_len(s) -> float:
    return math.hypot(s[2] - s[0], s[3] - s[1])


def lattice_stats(offs: list[float]) -> dict:
    """线列的"等距"程度：用众数间距占比重，不用变异系数。

    实测舜华路广场方格网：水平 36 条线里 24 个间距正好 5.0（69%），
    其余是 1/4/6 和一条 49144（图框残留）。用 CV 算，那条 49144 会把
    CV 顶到 5 以上，一张规整的 5 m 方格网被判成"不等距"。
    众数占比对这种"主间距 + 少量缺格/离群"的形态稳健得多。
    """
    gaps = [b - a for a, b in zip(offs, offs[1:])]
    pos = [g for g in gaps if g > 0]
    if not pos:
        return {"spacing": 0.0, "cv": 0.0, "mode_ratio": 0.0, "lines": len(offs)}
    keyed = collections.Counter(round(g, 1) for g in pos)
    base, n_mode = keyed.most_common(1)[0]
    mean = sum(pos) / len(pos)
    var = sum((g - mean) ** 2 for g in pos) / len(pos)
    cv = math.sqrt(var) / mean if mean else 0.0
    return {"spacing": float(base),
            "cv": round(cv, 3),
            "mode_ratio": round(n_mode / len(pos), 3),
            "lines": len(offs)}


def parallel_families(segs: list, tol_deg: float, min_lines: int,
                      min_len: float = 0.5) -> list[dict]:
    """把线段按方向聚成平行线族，族内再按"垂距"聚类成等距线列。

    min_len 由调用方按图幅跨度给出，**不能用固定值**：这里原来写死 500（按 mm 制大图
    设的，等于 0.5 m），结果 1:500 测绘图（CAD 单位就是米）里所有真实线段都被当成
    "符号/引线"丢掉——一张画着 28×38、间距 5 m 的方格网图会报"没找到等距平行线族"。
    """
    buckets: dict[int, list] = collections.defaultdict(list)
    step = max(tol_deg, 0.5)
    # 桶数固定为 180/step，key 取模：179.9° 与 0.1° 是同一方向，不能各占一个桶。
    n_buckets = max(int(round(180.0 / step)), 1)
    for s in segs:
        L = seg_len(s)
        if L < min_len:      # 太短的段不参与（符号、标注引线）
            continue
        a = line_angle(s)
        buckets[int(round(a / step)) % n_buckets].append(s)
    fams = []
    for key, items in buckets.items():
        if len(items) < min_lines:
            continue
        # 用桶内的实际平均角度，而不是 key*step：网格线常画成 88.3°、91.7° 这种，
        # 硬取桶边界角度会让法向偏几度，正交判断与垂距聚类跟着错。
        a0 = sum(line_angle(s) for s in items) / len(items)
        rad = math.radians(a0)
        nx, ny = -math.sin(rad), math.cos(rad)   # 法向
        offsets = sorted(((s[0] * nx + s[1] * ny), s) for s in items)
        # 按垂距把段归成"线"：容差取中位段长的 10%（原来是 2%，同一条线上起点略有偏差
        # 就会被拆成两条，间距随即失真）。
        med_len = sorted(seg_len(s) for s in items)[len(items) // 2]
        gap_tol = max(med_len * 0.1, 1.0)
        clusters, cur = [], [offsets[0]]
        for off, s in offsets[1:]:
            if off - cur[-1][0] <= gap_tol:
                cur.append((off, s))
            else:
                clusters.append(cur)
                cur = [(off, s)]
        clusters.append(cur)
        # 等距是「线与线之间」的属性，不是「同一条线的各段之间」。
        # 这里原来算的是簇内各段的垂距差——同一条水平线上的 65 段垂距完全相同，
        # 差恒为 0，mean<=0 直接 continue，于是整族被判"不是等距平行线"，
        # 一张画着 28×38、间距 5 m 的方格网图会报"没找到等距平行线族"。
        lines = []
        for c in clusters:
            offs = [o for o, _ in c]
            lines.append({"offset": sum(offs) / len(offs),
                          "segs": [s for _, s in c]})
        if len(lines) < min_lines:
            continue
        offs = [l["offset"] for l in lines]
        st = lattice_stats(offs)
        if st["spacing"] <= 0:
            continue
        fams.append({
            "angle": round(a0, 2),
            "lines": len(lines),
            "spacing": round(st["spacing"], 2),
            "spacing_cv": st["cv"],
            "mode_ratio": st["mode_ratio"],
            "offsets": [round(o, 1) for o in offs],
            "segments": [s for l in lines for s in l["segs"]],
        })
    return fams


def match_grid(fams: list[dict], rules: dict) -> dict | None:
    """找一对近似垂直、各自等距的平行线族，视为方格网候选。

    等距判据用 mode_ratio（众数间距占比），不用 CV：真实方格网常有缺格和图框残留，
    CV 会被一两条离群线顶爆（实测同一族 CV 0.995，而众数间距占比 69%）。
    """
    g = rules.get("grid") or {}
    mode_min = float(g.get("mode_ratio_min", 0.55))
    perp_tol = float(g.get("perpendicular_tol_deg", 12.0))
    cands = [f for f in fams if f.get("mode_ratio", 0) >= mode_min]
    best = None
    for i, a in enumerate(cands):
        for b in cands[i + 1:]:
            d = abs(a["angle"] - b["angle"]) % 180.0
            d = min(d, 180.0 - d)
            if abs(d - 90.0) > perp_tol:
                continue
            n = a["lines"] + b["lines"]
            score = (n
                     + 20 * (a.get("mode_ratio", 0) + b.get("mode_ratio", 0))
                     - abs(a["spacing"] - b["spacing"]) / max(a["spacing"], 1.0))
            if best is None or score > best["score"]:
                best = {"score": score, "a": a, "b": b,
                        "intersections": a["lines"] * b["lines"],
                        "angle_diff": round(d, 2)}
    return best


def elev_labels(texts: list[dict], rules: dict) -> list[dict]:
    """高程形态的注记：走公共实现，图框/图廓上的坐标数字不算标高。

    坑在真图上踩过：B5 土石分界图图廓角点 61750 / 49400 旁写着「61.75」「49.40」，
    形状与高程注记一模一样，其实是图廓坐标的公里写法。当成标高用，整片地形的判定全歪。
    """
    got = common_elev_labels(texts, rules)
    out = []
    for v, x, y, layer in got["labels"]:
        if 0.5 <= v <= 5000:
            out.append({"value": v, "x": x, "y": y, "text": f"{v:g}", "layer": layer})
    return out


def point_terrain_detail(texts: list[dict], rules: dict) -> dict:
    """高程点：POINT.z / 符号块插入点 z / 块+注记 三条通道，走公共实现，不在这里另立口径。

    实测三份真图各占一条通道，缺一条就误判：
    - 华山土方：892 条 LINE、2906 条 LWPOLYLINE 全 Z=0，等高线一条没有，
      但 2977 个 POINT 带非零 z（21.62~32.79 m、高差 11.17 m）铺满 316×476 m；
    - 舜华路方格网：没有 POINT，635 个 GC200 符号块的插入点 z 是 101.46~109.87；
    - B5 土石分界：180 个 POINT 在占地户图层，1588 个块插入点带 z（82.91~98.97）。
    """
    cloud = common_elevation_point_cloud(texts or [], rules)
    out = {"count": cloud.get("count", 0),
           "sources": cloud.get("sources") or [],
           "z_range": cloud.get("z_range"),
           "distinct_z": cloud.get("distinct_z", 0),
           "channels": cloud.get("channels") or {},
           "surface": cloud.get("surface")}
    v = cloud.get("verify") or {}
    if v:
        out["verify"] = {"trusted": v.get("trusted"), "basis": v.get("basis"),
                         "median_point_z": v.get("median_z"),
                         "median_label": v.get("median_label"), "reason": v.get("reason")}
    if cloud.get("labels_excluded_frame"):
        out["labels_excluded_frame"] = cloud["labels_excluded_frame"]
    if not out["count"]:
        out["note"] = cloud.get("reason") or "没有可用的高程点"
    return out


def station_labels(texts: list[dict], rules: dict) -> list[dict]:
    pat = re.compile(rules.get("station_label") or r"^[Kk]?\d{1,2}\s*\+\s*\d{3}")
    out = []
    for t in texts:
        s = str(t.get("text") or "").strip()
        if pat.match(s):
            out.append({"text": s, "x": t.get("x"), "y": t.get("y")})
    return out


def parse_chainage(s: str) -> float | None:
    """把「0+058.21」「K1+234.5」换成米。桩号：千位 + 米。"""
    m = re.search(r"(?:^|[^0-9A-Za-z])([Kk]?)\s*(\d{1,3})\s*\+\s*(\d{1,3}(?:\.\d+)?)", s)
    if not m:
        return None
    return float(m.group(2)) * 1000.0 + float(m.group(3))


# 断面成果行的字段词。顺序有讲究：长词在前，避免「填方」先吃掉「填方面积」。
SECTION_FIELD_PAT = re.compile(
    r"(平均断面积|断面积|填方面积|挖方面积|挖填面积|填挖面积"
    r"|填挖高度|填挖高|填方高度|挖方高度)"
    r"\s*[=:：]?\s*([-+]?\d+(?:\.\d+)?)"
    r"\s*(平方米|平方|平米|㎡|m2|m²|立方米|米|m)?"
)
SECTION_FIELD_KEY = {
    "平均断面积": "section_area", "断面积": "section_area",
    "填方面积": "fill_area", "填方面积": "fill_area",
    "挖方面积": "cut_area", "挖方面积": "cut_area",
    "挖填面积": "total_area", "填挖面积": "total_area",
    "填挖高度": "cut_fill_height", "填挖高": "cut_fill_height",
    "填方高度": "fill_height", "挖方高度": "cut_height",
}
SECTION_FIELD_LABEL = {
    "section_area": "断面积", "fill_area": "填方面积", "cut_area": "挖方面积",
    "total_area": "挖填面积", "cut_fill_height": "填挖高度",
    "fill_height": "填方高度", "cut_height": "挖方高度",
}
AREA_FIELDS = ("section_area", "fill_area", "cut_area", "total_area")

# 断面图上「图自己说的」几个数：断面总数、填方总量、挖方总量。
# 实测济南 S3：7 条路各一段说明「横断面总数为 N 个，填方总量 X，挖方总量 Y」，
# 每段在横断面图和土石方计算表上各出现一次（所以要去重），合计 9+6+5+6+10+7+5=48，
# 与工具抽到的 48 条成果行对得上——这是纯识图能做的交叉校验。
DECL_SEC_PAT = re.compile(r"横断面总数\s*为?\s*(\d+)\s*个")
DECL_FILL_PAT = re.compile(r"填方总量\s*为?\s*([\d.]+)\s*(?:立方米|m3|m³)")
DECL_CUT_PAT = re.compile(r"挖方总量\s*为?\s*([\d.]+)\s*(?:立方米|m3|m³)")
ROUTE_PAT = re.compile(r"[A-Za-z]{1,2}\d{1,2}\s*[路街]")


def declared_sections(texts: list[dict]) -> dict:
    """图上自述的断面数与填挖总量。**只抄不验算**。

    这些总量是设计方算完写在图上的，不是本工具算的；读它们只为了两件事：
    ① 与实读断面条数对账；② 让人知道图上已经有量，不必自己再算一遍。
    """
    blocks: dict[tuple, dict] = {}
    routes: set[str] = set()
    for t in texts or []:
        s = str(t.get("text") or "")
        n = DECL_SEC_PAT.search(s)
        if n:
            f = DECL_FILL_PAT.search(s)
            c = DECL_CUT_PAT.search(s)
            key = (int(n.group(1)),
                   round(float(f.group(1)), 3) if f else None,
                   round(float(c.group(1)), 3) if c else None)
            blocks.setdefault(key, {"sections": key[0],
                                    "fill_total_m3": key[1],
                                    "cut_total_m3": key[2],
                                    "raw": s.strip()[:100]})
        for m in ROUTE_PAT.finditer(s):
            routes.add(m.group(0).replace(" ", ""))

    if not blocks:
        return {"found": False}
    items = list(blocks.values())
    fill = sum(b["fill_total_m3"] for b in items if b["fill_total_m3"] is not None)
    cut = sum(b["cut_total_m3"] for b in items if b["cut_total_m3"] is not None)
    return {
        "found": True,
        "routes": len(items),
        "route_names": sorted(routes),
        "sections": sum(b["sections"] for b in items),
        "fill_total_m3": round(fill, 3) if fill else None,
        "cut_total_m3": round(cut, 3) if cut else None,
        "blocks": items,
    }


def _norm_unit(field: str, unit: str | None) -> str:
    if field in AREA_FIELDS:
        return "m³" if (unit or "").startswith(("立方",)) else "m²"
    return "m"


def section_ledger(texts: list[dict], rules: dict) -> dict:
    """断面成果表：把图上写着的「桩号 + 填挖高度 + 填方面积 + 挖方面积」抽成表。

    **只读不乘**。断面法的量是 Σ(平均断面积 × 间距)，那是算量；这里只把图上已有的
    数字原样成表，并做四件识图该做的事：
      ① 同一桩号出两遍（双版/卡片重放）→ 标重复；
      ② 同一桩号两遍数值不同 → 标冲突，两个值都留着，不替人挑；
      ③ 桩号间距不匀（某段是相邻间距的 5 倍以上）→ 提示可能缺断面；
      ④ 高度符号与填挖面积打架 → 提示，不判错（符号约定各家不同）。

    实测济南 S3 横断土方图：48 条成果行、35 个不同桩号，一行里四个字段齐全。
    """
    sec_rules = rules.get("section") or {}
    inline: list[dict] = []
    loose: list[dict] = []   # 有数值没桩号 / 有桩号没数值，供就近配对
    for t in texts:
        s = str(t.get("text") or "").strip()
        if not s:
            continue
        ch = parse_chainage(s)
        fields = {}
        for m in SECTION_FIELD_PAT.finditer(s):
            key = SECTION_FIELD_KEY.get(m.group(1))
            if key and key not in fields:
                fields[key] = {"value": float(m.group(2)),
                               "unit": _norm_unit(key, m.group(3))}
        if ch is not None and fields:
            inline.append({"chainage": round(ch, 3), "station": _station_text(s, ch),
                           "fields": fields, "raw": s[:120],
                           "x": t.get("x"), "y": t.get("y"), "how": "inline"})
        elif ch is not None:
            loose.append({"station": _station_text(s, ch), "chainage": round(ch, 3),
                          "fields": {}, "raw": s[:120],
                          "x": t.get("x"), "y": t.get("y"), "how": "station-only"})
        elif fields:
            loose.append({"station": None, "chainage": None, "fields": fields,
                          "raw": s[:120], "x": t.get("x"), "y": t.get("y"),
                          "how": "value-only"})

    # 一行式命中太少时，退回「桩号就近配对数值」——CAD 把一行炸成多条文字时只能这样。
    paired = 0
    if len(inline) < 3 and loose:
        st_only = [r for r in loose if r["how"] == "station-only"]
        v_only = [r for r in loose if r["how"] == "value-only"]
        if st_only and v_only:
            xs = [p["x"] for p in st_only + v_only if isinstance(p.get("x"), (int, float))]
            ys = [p["y"] for p in st_only + v_only if isinstance(p.get("y"), (int, float))]
            span = max((max(xs) - min(xs)) if xs else 1.0,
                       (max(ys) - min(ys)) if ys else 1.0, 1.0)
            rad = span * float(sec_rules.get("ledger_label_radius_ratio", 0.05))
            for st in st_only:
                if not isinstance(st.get("x"), (int, float)):
                    continue
                near = [v for v in v_only
                        if isinstance(v.get("x"), (int, float))
                        and math.hypot(v["x"] - st["x"], v["y"] - st["y"]) <= rad]
                if near:
                    merged = {}
                    for v in near:
                        for k, val in v["fields"].items():
                            merged.setdefault(k, val)
                    inline.append({"chainage": st["chainage"], "station": st["station"],
                                   "fields": merged, "raw": st["raw"], "x": st["x"],
                                   "y": st["y"], "how": "paired"})
                    paired += 1

    if not inline:
        return {"found": False, "rows": [], "count": 0,
                "declared": declared_sections(texts),
                "reason": "图上没有「桩号 + 填挖高度/填挖面积/断面积」的成果行"}

    # 按桩号排序，同桩号内按图面 y 排。**不归并**：实测济南 S3 一列图面里
    # 「0+000.00」出现 7 次而数值各不相同，是若干条断面序列各自从 0+000 起算、
    # 图上没标线路号。硬按桩号合并会把 7 个不同断面压成 1 行，静默丢 6 个。
    by_ch: dict[float, list[dict]] = {}
    for r in inline:
        by_ch.setdefault(r["chainage"], []).append(r)

    rows, dup_stations, conflicts = [], [], []
    for ch in sorted(by_ch):
        group = sorted(by_ch[ch], key=lambda g: (g.get("y") if isinstance(g.get("y"), (int, float)) else 0))
        same = len({tuple(sorted((k, v["value"]) for k, v in g["fields"].items()))
                    for g in group}) == 1
        if len(group) > 1:
            dup_stations.append({"station": group[0]["station"], "times": len(group),
                                 "identical": same})
            if not same:
                diff = {}
                keys = {k for g in group for k in g["fields"]}
                for k in keys:
                    vals = [g["fields"].get(k, {}).get("value") for g in group]
                    if len(set(vals)) > 1:
                        diff[SECTION_FIELD_LABEL.get(k, k)] = vals
                conflicts.append({"station": group[0]["station"],
                                  "times": len(group), "diff": diff})
        for i, g in enumerate(group, 1):
            rows.append({"station": g["station"],
                         "station_label": (g["station"] if len(group) == 1
                                           else f"{g['station']} ({i}/{len(group)})"),
                         "chainage": ch,
                         "fields": g["fields"],
                         "unit": {k: v["unit"] for k, v in g["fields"].items()},
                         "dup": len(group), "how": g["how"],
                         "x": g.get("x"), "y": g.get("y"), "raw": g["raw"]})

    # 间距：只报分布，不判「缺断面」。这张图 5 m 密集段与 30 m 稀疏段并存是画法，
    # 不是漏画；早先按「中位数 5 倍」告警，5 条全是噪音。
    chs = sorted(by_ch)
    gaps = sorted({round(b - a, 3) for a, b in zip(chs, chs[1:]) if b > a})
    longest = None
    for a, b in zip(chs, chs[1:]):
        if longest is None or b - a > longest[0]:
            longest = (round(b - a, 3), by_ch[a][0]["station"], by_ch[b][0]["station"])

    # 图面列：同一张图上几个 x 带 → 可能是几条断面序列并排。只给线索，不认线路。
    xs = sorted({round(r["x"], 0) for r in rows if isinstance(r.get("x"), (int, float))})
    columns = 0
    if xs:
        columns = 1
        for a, b in zip(xs, xs[1:]):
            if b - a > 40:
                columns += 1

    # 高度符号 vs 填挖面积：只提示，不判错
    sign_flags = []
    for r in rows:
        f = {k: v["value"] for k, v in r["fields"].items()}
        h = f.get("cut_fill_height")
        fa, ca = f.get("fill_area"), f.get("cut_area")
        if h is None or fa is None or ca is None:
            continue
        if h > 0 and ca > fa * 1.05:
            sign_flags.append({"station": r["station"],
                               "detail": f"填挖高度 {h:+.3f}（看起来是填）但挖方面积 {ca:g} > 填方面积 {fa:g}"})
        elif h < 0 and fa > ca * 1.05:
            sign_flags.append({"station": r["station"],
                               "detail": f"填挖高度 {h:+.3f}（看起来是挖）但填方面积 {fa:g} > 挖方面积 {ca:g}"})

    fields_seen = {}
    for r in rows:
        for k in r["fields"]:
            fields_seen[k] = fields_seen.get(k, 0) + 1

    zero_all = sum(
        1 for r in rows
        if [v["value"] for k_, v in r["fields"].items() if k_ in AREA_FIELDS]
        and all(v["value"] == 0 for k_, v in r["fields"].items() if k_ in AREA_FIELDS)
    )

    # 与图面自述对账：图说有几个断面，就真抽到几条成果行？
    declared = declared_sections(texts)
    check = None
    if declared.get("found"):
        d = declared["sections"]
        check = {"declared": d, "read": len(rows),
                 "status": ("ok" if d == len(rows)
                            else ("超出" if len(rows) > d else "不足"))}
    return {
        "found": True,
        "count": len(rows),
        "raw_rows": len(inline),
        "paired_rows": paired,
        "unique_stations": len(by_ch),
        "fields_seen": {SECTION_FIELD_LABEL.get(k, k): v for k, v in fields_seen.items()},
        "station_range": [by_ch[chs[0]][0]["station"], by_ch[chs[-1]][0]["station"]],
        "chainage_range": [chs[0], chs[-1]],
        "gap_values": gaps,
        "longest_gap": longest,
        "columns": columns,
        "dup_stations": dup_stations[:12],
        "conflicts": conflicts[:12],
        "sign_flags": sign_flags[:12],
        "zero_area_rows": zero_all,
        "declared": declared,
        "declared_check": check,
        "rows": rows,
        "reason": (f"图上 {len(inline)} 条成果行（{'一行式' if paired == 0 else f'其中 {paired} 条靠就近配对'}），"
                   f"{len(by_ch)} 个不同桩号、{len(rows)} 个断面，桩号 {by_ch[chs[0]][0]['station']}"
                   f" ~ {by_ch[chs[-1]][0]['station']}"),
    }


def _unit_of(ledger: dict, key: str) -> str:
    for r in ledger.get("rows") or []:
        f = r["fields"].get(key)
        if f:
            return f.get("unit") or ""
    return ""


def _station_text(s: str, ch: float) -> str:
    """从原文里取桩号写法（保留 0+058.21 这种格式），取不到就用米数回填。"""
    m = re.search(r"[Kk]?\s*\d{1,3}\s*\+\s*\d{1,3}(?:\.\d+)?", s)
    return m.group(0).strip() if m else f"{ch:.2f}"


def grid_label_ratio(grid: dict, labels: list[dict], rules: dict) -> dict:
    """交点附近有高程文字的比例——这是方格网与轴网的分水岭。"""
    g = rules.get("grid") or {}
    rad = float(g.get("elev_label_radius", 4000.0))
    pts = []
    for sa in grid["a"]["segments"]:
        for sb in grid["b"]["segments"]:
            ix, iy = intersect(sa, sb)
            if ix is None:
                continue
            pts.append((ix, iy))
    if not pts:
        return {"intersections_found": 0, "with_label": 0, "ratio": 0.0}
    hit = 0
    for (ix, iy) in pts:
        if any(math.hypot(ix - l["x"], iy - l["y"]) <= rad for l in labels):
            hit += 1
    return {"intersections_found": len(pts), "with_label": hit,
            "ratio": round(hit / len(pts), 3)}


def intersect(s1, s2):
    x1, y1, x2, y2 = s1[:4]
    x3, y3, x4, y4 = s2[:4]
    den = (x1 - x2) * (y3 - y4) - (y1 - y2) * (x3 - x4)
    if abs(den) < 1e-9:
        return None, None
    t = ((x1 - x3) * (y3 - y4) - (y1 - y3) * (x3 - x4)) / den
    u = ((x1 - x3) * (y1 - y2) - (y1 - y3) * (x1 - x2)) / den
    if not (0 <= t <= 1 and 0 <= u <= 1):
        return None, None
    return x1 + t * (x2 - x1), y1 + t * (y2 - y1)


def _chain_polylines(segs: list, tol: float) -> list[dict]:
    """把首尾相接的线段串成折线，返回 [{"len","n","layer","bbox"}]。

    等高线在 DWG 里常被拆成一两百个小段（圆弧离散化、逐点绘制），单段长度毫无意义。
    要判断「这是不是一条线」，只能按端点做连通分量。端点吸附容差取中位段长的 0.1%
    ——用全图跨度当容差会跨图幅乱连（实测某图跨度 4.4e6，容差 440，把相距百米
    的两条地形线接成一条）。
    """
    if not segs:
        return []
    lens = sorted(math.hypot(s[2] - s[0], s[3] - s[1]) for s in segs)
    med = lens[len(lens) // 2] or 1.0
    tol = max(med * 0.001, 1e-9)

    def key(x, y):
        return (int(round(x / tol)), int(round(y / tol)))

    adj: dict = collections.defaultdict(list)
    for i, s in enumerate(segs):
        adj[key(s[0], s[1])].append(i)
        adj[key(s[2], s[3])].append(i)
    seen = [False] * len(segs)
    out = []
    for i in range(len(segs)):
        if seen[i]:
            continue
        stack, comp = [i], []
        seen[i] = True
        while stack:
            j = stack.pop()
            comp.append(j)
            s = segs[j]
            for k in (key(s[0], s[1]), key(s[2], s[3])):
                for m in adj[k]:
                    if not seen[m]:
                        seen[m] = True
                        stack.append(m)
        L = sum(math.hypot(segs[j][2] - segs[j][0], segs[j][3] - segs[j][1]) for j in comp)
        xs = [v for j in comp for v in (segs[j][0], segs[j][2])]
        ys = [v for j in comp for v in (segs[j][1], segs[j][3])]
        out.append({"len": L, "n": len(comp), "layer": segs[comp[0]][4],
                    "bbox": (min(xs), min(ys), max(xs), max(ys))})
    return out


def contour_check(segs: list, zrows: list, rules: dict, all_text: str = "") -> dict:
    """等高线：先看 Z 高程通道，再看「平面表达」通道。

    某些设计院的竖向图/景观图有大量等高线是**平面线**：Z 全 0，高程靠旁边的数字文字
    表达。旧版只认 Z，这类图一律判「无」——实测济南某景观竖向图，图层名就叫
    「景观-竖向-等高线」，7 条折线共 179 m，判「无」；另一张定位总平面图上明写着
    「1985国家高程基准,等高距为0.5米」，也判「无」。两处都是漏判。
    """
    c = rules.get("contour") or {}
    pc = c.get("plane") or {}
    span = 0.0
    by_z: dict[float, float] = collections.defaultdict(float)
    if zrows:
        bbox = _bbox_all(zrows)
        span = max(bbox[2] - bbox[0], bbox[3] - bbox[1]) if bbox else 0.0
    if zrows and span > 0:
        for (x1, y1, z1, x2, y2, z2) in zrows:
            z = z1 if (z1 is not None and abs(z1) >= abs(z2 or 0)) else z2
            if z is None or abs(z) < 1e-6:
                continue
            by_z[round(float(z), 3)] += math.hypot(x2 - x1, y2 - y1)
    long_lines = {z: L for z, L in by_z.items() if L >= span * float(c.get("min_length_ratio", 0.15))}
    if len(long_lines) >= int(c.get("min_lines", 8)):
        # 相邻高程的间距中位数就是等高距。这不是炫技：图上写「等高距 0.5 米」
        # 而实测 z 间距是 0.52，说明要么图被缩放过、要么 z 不是真高程，得先问清。
        zs = sorted(long_lines)
        gaps = [round(b - a, 3) for a, b in zip(zs, zs[1:]) if b > a]
        interval = collections.Counter(gaps).most_common(1)[0][0] if gaps else None
        return {"found": True, "basis": "z", "z_values_with_long_lines": len(long_lines),
                "z_range": [round(zs[0], 3), round(zs[-1], 3)],
                "contour_interval": interval,
                "span": round(span, 1), "min_lines": int(c.get("min_lines", 8)),
                "reason": (f"{len(long_lines)} 个高程上有长度 ≥场地 "
                           f"{float(c.get('min_length_ratio', 0.15)):.0%} 的线"
                           f"（高程 {zs[0]:g}~{zs[-1]:g}，等高距 {interval:g}）"
                           if interval else
                           f"{len(long_lines)} 个高程上有长度 ≥场地 "
                           f"{float(c.get('min_length_ratio', 0.15)):.0%} 的线")}

    # —— 平面表达通道 ——
    # 只认「图层名里写着等高」，且几何必须自己站得住：同层折线里最长的几条长度同一量级。
    # 图层名一律不算证据：实测某桩位图图层叫 DGX（看着像等高线拼音缩写），309 段线的
    # Z 全是 0.075（绘图抬升），一条等高线都没有——只看名字就会误判。
    plane_layers = sorted({str(s[4]) for s in segs if "等高" in str(s[4])})
    if plane_layers:
        pool = [s for s in segs if "等高" in str(s[4])]
        lines = _chain_polylines(pool, 0.0)
        if lines:
            lmax = max(l["len"] for l in lines)
            thr = lmax * float(pc.get("same_order_ratio", 0.3))
            big = [l for l in lines if l["len"] >= thr and l["n"] >= int(pc.get("min_segments", 3))]
            if len(big) >= int(pc.get("min_lines", 4)):
                return {"found": True, "basis": "plane", "layer": plane_layers[0],
                        "polylines": len(big), "total_length": round(sum(l["len"] for l in big), 1),
                        "reason": (f"图层「{plane_layers[0]}」上 {len(big)} 条折线"
                                   f"（合计 {sum(l['len'] for l in big):.0f}），长短同一量级，"
                                   f"但线不带 Z——等高线是平面表达，高程以图上标注为准")}

    declared = [w for w in (pc.get("declared_words") or ["等高距", "计曲线"]) if w in all_text]
    if declared:
        return {"found": False, "declared": True, "declared_words": declared,
                "reason": (f"图上写明「{'、'.join(declared)}」——按声明应存在等高线，"
                           f"但图层语义不可得或线不带 Z，定位不到具体是哪几条，需人工核对")}
    if plane_layers:
        return {"found": False, "layer": plane_layers[0],
                "reason": (f"图层「{plane_layers[0]}」名字像等高线，但折线数量/长短不成组，"
                           f"不判为等高线")}
    if not zrows:
        return {"found": False, "reason": "没有带 Z 的几何（需 cad_scan --with-z），也没有等高线图层"}
    return {"found": False, "z_values_with_long_lines": len(long_lines),
            "span": round(span, 1), "min_lines": int(c.get("min_lines", 8)),
            "reason": f"{len(long_lines)} 个高程上有长度 ≥场地 {float(c.get('min_length_ratio', 0.15)):.0%} 的线，不足判为等高线"}


def _bbox_all(rows) -> tuple | None:
    xs, ys = [], []
    for r in rows:
        xs += [r[0], r[3]]
        ys += [r[1], r[4]]
    return (min(xs), min(ys), max(xs), max(ys)) if xs else None


def spatial_split(segs: list, cell: float = 20000.0) -> list[list]:
    """按网格把线段分成若干片，逐片找平行线族。

    不分区会在整份图上找"正交线族"：图框线、表格线、轴网、大样线全混在一起，
    任意两张图都能凑出一对正交族，交点数却是 0（两族根本不在同一片区域）。
    实测某总图就是这样：线族 A 3 条在原点附近、线族 B 5 条在主体区，夹角 84°，
    看着像方格网，实际一个交点都没有。
    """
    cells: dict[tuple[int, int], list] = collections.defaultdict(list)
    for s in segs:
        cx = int(math.floor(((s[0] + s[2]) / 2.0) / cell))
        cy = int(math.floor(((s[1] + s[3]) / 2.0) / cell))
        cells[(cx, cy)].append(s)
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
        items = [s for ck in comp for s in cells[ck]]
        if len(items) >= 6:
            groups.append(items)
    groups.sort(key=len, reverse=True)
    return groups


def build_md(res: dict, rules: dict) -> str:
    L = ["# 土方数据盘点", ""]
    L.append(f"> 输入：{res['input']}")
    v = res["verdict"]
    L.append(f"> **土方数据是否齐备：{'齐（有条件）' if v['can'] else '不齐'}** — {v['reason']}")
    L.append("> 本工具只识图：读到图上有什么、缺什么，不出土方量、不判挖填平衡。")
    L.append("")
    L.append("## 一、要素识别")
    L.append("")
    L.append("| 要素 | 结果 | 依据 |")
    L.append("|---|---|---|")
    gd = res["grid"]
    L.append(f"| 方格网 | {'**有**' if gd.get('is_grid') else ('疑似轴网' if gd.get('grid_like') else '无')} | "
             f"{gd.get('reason', '')} |")
    _ct = res["contour"]
    _ct_state = "**有**" if _ct["found"] else ("待核" if _ct.get("declared") else "无")
    L.append(f"| 等高线 | {_ct_state} | {_ct['reason']} |")
    L.append(f"| 断面 | {'**有**' if res['section']['found'] else '无'} | {res['section']['reason']} |")
    pc = res.get("point_cloud") or {}
    L.append(f"| 高程点云 | {'**' + str(pc['count']) + ' 个**' if pc.get('count') else '无'} | "
             + (f"{' + '.join(pc['sources'])}，高程 {pc['z_range'][0]:.2f}~{pc['z_range'][1]:.2f} m、"
                f"{pc['distinct_z']} 种取值" if pc.get("count")
                else "没有 POINT 高程点，也没有高程点符号块+注记（重扫加 --with-points --with-insert）")
             + " |")
    lst = res.get("elev_label_stats") or {}
    n_lab = lst.get("count") if lst.get("count") is not None else len(res["elev_labels"])
    if not res["elev_labels"]:
        lab_row = "没找到 2~3 位小数的高程形态文字"
    elif lst.get("plausible") is False:
        lab_row = f"**{n_lab} 个，不作高程用** — {lst.get('reason', '')}"
    elif lst.get("plausible") is None:
        lab_row = f"{n_lab} 个（数值区间 {res['elev_range']}），样本不足未判"
    else:
        extra = ""
        if lst.get("outliers"):
            samples = "、".join(f"{v:g}" for v in (lst.get("outlier_samples") or [])[:4])
            extra = f"；另有 {lst['outliers']} 个落在带外（{samples}），可能是尺寸或别的数字"
        lab_row = f"{n_lab} 个，{lst.get('reason', '')}{extra}"
    L.append(f"| 高程标注 | {n_lab if res['elev_labels'] else '无'} | {lab_row} |")
    L.append("")
    if pc.get("count"):
        L.append("> 高程点云就是原始地形：**自然地面有了**，但挖填量仍是「设计标高 − 自然地面」，"
                 "缺设计场平图就还差一半。别把点云直接当土方量。")
        L.append("")
    es = res.get("elev_shape")
    if es:
        sx, sy = es.get("span") or [0, 0]
        if max(sx, sy) <= 1.0:
            L.append(f"标高标注分布：{es['count']} 个数字挤在同一点位附近（跨度 {sx}×{sy}）——")
            L.append("这是同一处表格或说明里的数字被拆成多条文字，不是场地上的标高点位，"
                     "不能当格点用。")
        else:
            L.append(f"标高标注分布：{es['cols']} 列 × {es['rows']} 行，跨度 {sx}×{sy}，"
                     f"共 {es['count']} 个 —— "
                     + ("成规则格点，说明做过竖向设计（有设计标高格点）"
                        if es["regular"] else "不成规则格点，是零星注记"))
        L.append("")
    if gd.get("detail"):
        L.append("方格网细节：")
        L.append("")
        for k, val in gd["detail"].items():
            L.append(f"- {k}：{val}")
        L.append("")
    ledger = (res.get("section") or {}).get("ledger") or {}
    cn = {1: "一", 2: "二", 3: "三", 4: "四", 5: "五"}
    n = 1
    if ledger.get("found"):
        n += 1
        L.append(f"## {cn[n]}、断面成果表")
        L.append("")
        lg = ledger
        L.append(f"> 图上 **{lg['count']} 条成果行**，{lg['unique_stations']} 个不同桩号，"
                 f"桩号 {lg['station_range'][0]} ~ {lg['station_range'][1]}；"
                 f"字段：{'、'.join(lg['fields_seen'])}。")
        L.append("> 这是**图上写着的数**，原样成表；Σ(平均断面积 × 间距) 是算量，本工具不做。")
        dcl = lg.get("declared") or {}
        if dcl.get("found"):
            bits = []
            if dcl.get("route_names"):
                bits.append(f"{len(dcl['route_names'])} 条路（{'、'.join(dcl['route_names'])}）")
            bits.append(f"横断面共 {dcl['sections']} 个")
            if dcl.get("fill_total_m3") is not None:
                bits.append(f"填方总量 {dcl['fill_total_m3']:,.3f} m³")
            if dcl.get("cut_total_m3") is not None:
                bits.append(f"挖方总量 {dcl['cut_total_m3']:,.3f} m³")
            L.append(">")
            L.append(f"> 图上自述：{'；'.join(bits)}。这些总量是图上写的计算结果，"
                     "本工具**没有验算**，也不算量。")
            chk = lg.get("declared_check") or {}
            if chk:
                tag = {"ok": "**一致**",
                       "超出": "实读**多于**自述，可能有断面重复放置",
                       "不足": "实读**少于**自述，可能有断面没写成果行"}.get(chk["status"], "")
                L.append(f"> 对账：实读 {chk['read']} 条成果行 vs 自述 {chk['declared']} 个断面 —— {tag}。")
        L.append("")
        keys = [k for k in ("cut_fill_height", "fill_area", "cut_area",
                            "section_area", "total_area")
                if any(k in r["fields"] for r in lg["rows"])]
        head = ["桩号"] + [f"{SECTION_FIELD_LABEL[k]}({_unit_of(lg, k)})" for k in keys]
        L.append("| " + " | ".join(head) + " |")
        L.append("|" + "---|" * len(head))
        show = lg["rows"][:25]
        for r in show:
            cells = [r["station_label"]]
            for k in keys:
                f = r["fields"].get(k)
                cells.append(f"{f['value']:.3f}".rstrip("0").rstrip(".") if f else "")
            L.append("| " + " | ".join(cells) + " |")
        if len(lg["rows"]) > len(show):
            L.append(f"| … | 余 {len(lg['rows']) - len(show)} 行见 "
                     f"`{Path(res['input']).stem.replace('_detail', '')}.earthwork.sections.csv` |"
                     + " |" * (len(head) - 2))
        L.append("")
        if lg["dup_stations"]:
            bits = "、".join(f"`{d['station']}` {d['times']} 次" for d in lg["dup_stations"])
            routes = (lg.get("declared") or {}).get("route_names") or []
            L.append(f"- **同一桩号出现多次**：{bits}。"
                     + ("数值各不相同 —— "
                        + (f"图上有 {len(routes)} 条路（{'、'.join(routes)}），各条路桩号都从 0+000 起算，"
                           "但断面卡片上没写属于哪条路；本表**不合并**，全部保留。"
                           if routes else
                           "图上没有线路号，无法判断属于哪一条断面序列，本表**不合并**，全部保留。")
                        if lg.get("conflicts") else "数值相同，是同一断面重复放置。"))
        if lg.get("columns", 1) > 1:
            nr = len((lg.get("declared") or {}).get("route_names") or [])
            L.append(f"- 图面上成果行分成 **{lg.get('columns')} 个 x 带**"
                     + (f"，但图上有 {nr} 条路 —— x 带不是路线分界，别拿它当分组依据。"
                        if nr > lg.get("columns", 1) else
                        "，可能是几条断面序列并排画；这只是线索，图上没标线路号就不推断。"))
        if lg.get("longest_gap"):
            g, a, b = lg["longest_gap"]
            L.append(f"- 桩号间距不匀：最长 {g:g} m（{a} → {b}），最短 "
                     f"{lg['gap_values'][0]:g} m。这是画法，不是缺断面，不替人补。")
        if lg.get("sign_flags"):
            L.append(f"- **高度与面积打架 {len(lg['sign_flags'])} 处**（只提示，不判错，"
                     "各家符号约定不同）：")
            for s in lg["sign_flags"][:4]:
                L.append(f"  - {s['station']}：{s['detail']}")
        L.append("")
    n += 1
    L.append(f"## {cn[n]}、设计标高线索")
    L.append("")
    if res["datum_hits"]:
        for h in res["datum_hits"]:
            L.append(f"- 「{h}」")
    else:
        L.append("- 图上没有 ±0.00 / 绝对标高 / 1985 高程 之类的换算句")
    L.append("")
    n += 1
    L.append(f"## {cn[n]}、缺什么")
    L.append("")
    for n in v["need"]:
        L.append(f"- {n}")
    if res["notes"]:
        L.append("")
        L.append("## 附：过程提示")
        L.append("")
        for n in res["notes"]:
            L.append(f"- {n}")
    L.append("")
    L.append("*`final_quantity=false`；本盘点只记「读到什么 / 缺什么 / 这批数字可不可信」，"
             "不给土方量、不判挖填平衡、不推荐算量算法。*")
    return "\n".join(L)


def main() -> int:
    ap = argparse.ArgumentParser(description="土方数据盘点：方格网/等高线/断面/高程点在哪、多少、可不可信（不算量）")
    ap.add_argument("detail_json", help="cad_scan --with-mtext --with-points --with-insert --with-geom --with-geom-layer --with-z 的详情 JSON")
    ap.add_argument("--out-dir", default=".", help="输出目录")
    ap.add_argument("--prefix", default="", help="输出文件名前缀")
    args = ap.parse_args()

    path = Path(args.detail_json)
    if not path.is_file():
        raise SystemExit(f"[cad_earthwork] 找不到详情 JSON：{path}")
    detail = json.loads(path.read_text(encoding="utf-8"))
    texts = detail.get("text_records") or []
    rules = load_rules()
    notes: list[str] = []

    segs, zrows = load_geometry(detail)
    if not segs:
        notes.append("没有几何段：需用 --with-geom 重扫，否则方格网/断面都认不出来")
    labels = elev_labels(texts, rules)
    label_stats = common_elev_labels(texts, rules).get("stats") or {}
    stations = station_labels(texts, rules)
    if not detail.get("geometry_layers"):
        notes.append("没有 geometry_layers：需加 --with-geom-layer，否则分不清图层")

    clusters = spatial_split(segs)
    notes.append(f"几何按 20 km 网格分成 {len(clusters)} 片，逐片找方格网（避免跨片凑出假网格）")
    # 短线段阈值按"主区跨度"取（0.2%），下限 0.5：
    # 1:500 米制测绘图主区跨 300，阈值 0.6；mm 制建筑大图主区跨 20 万，阈值 400。
    # 不能直接用整份图的 bbox：图框、图签、残留画稿常甩到几万单位外，
    # 实测舜华路方格网的 bbox 被图框拉到 61506，阈值跟着变成 123，
    # 5 m 的网格边全被当成碎线滤掉，结果报"没找到等距平行线族"。
    # 用 5%~95% 分位跨度，把离群图框排除在外。
    all_x = sorted(v for s in segs for v in (s[0], s[2]))
    all_y = sorted(v for s in segs for v in (s[1], s[3]))

    def _q(vals, q):
        return vals[min(len(vals) - 1, max(0, int(len(vals) * q)))] if vals else 0.0

    span_all = max(_q(all_x, 0.95) - _q(all_x, 0.05),
                   _q(all_y, 0.95) - _q(all_y, 0.05)) if all_x else 0.0
    min_len = max(span_all * 0.002, 0.5)
    grid = {}
    fams = []
    for cl in clusters[:12]:
        fams = parallel_families(cl, float((rules.get("grid") or {}).get("angle_tol_deg", 4.0)),
                                 int((rules.get("grid") or {}).get("min_lines_per_family", 3)),
                                 min_len=min_len)
        g = match_grid(fams, rules)
        if not g:
            continue
        lr_try = grid_label_ratio(g, labels, rules)
        g["_ratio"] = lr_try
        if not grid or (lr_try["intersections_found"], lr_try["with_label"]) > \
                (grid["_ratio"]["intersections_found"], grid["_ratio"]["with_label"]):
            grid = g
    grid_res = {"is_grid": False, "grid_like": False, "reason": "没找到两条互相垂直的等距平行线族"}
    if grid:
        lr = grid.get("_ratio") or grid_label_ratio(grid, labels, rules)
        min_ix = int((rules.get("grid") or {}).get("min_intersections", 6))
        ratio_min = float((rules.get("grid") or {}).get("elev_label_ratio_min", 0.3))
        grid_res["detail"] = {
            "线族 A": f"{grid['a']['angle']}°，{grid['a']['lines']} 条，间距 {grid['a']['spacing']}（CV {grid['a']['spacing_cv']}）",
            "线族 B": f"{grid['b']['angle']}°，{grid['b']['lines']} 条，间距 {grid['b']['spacing']}（CV {grid['b']['spacing_cv']}）",
            "两族夹角": f"{grid['angle_diff']}°",
            "交点数": lr["intersections_found"],
            "交点附近有高程文字": f"{lr['with_label']}/{lr['intersections_found']}（{lr['ratio']:.0%}）",
        }
        if lr["intersections_found"] >= min_ix and lr["ratio"] >= ratio_min:
            grid_res["is_grid"] = True
            grid_res["reason"] = (f"{grid['a']['lines']}×{grid['b']['lines']} 条等距正交线，"
                                  f"{lr['with_label']}/{lr['intersections_found']} 个交点旁有高程文字")
        elif lr["intersections_found"] >= min_ix:
            grid_res["grid_like"] = True
            grid_res["reason"] = (f"有 {grid['a']['lines']}×{grid['b']['lines']} 条正交等距线，但只有 "
                                  f"{lr['ratio']:.0%} 的交点旁有高程文字（需 ≥{ratio_min:.0%}）——"
                                  f"更像建筑轴网，不当方格网用")
        else:
            grid_res["reason"] = (f"正交线族交点数只有 {lr['intersections_found']}（需 ≥{min_ix}）"
                                  + ("；找到的两族线互不相交，说明不在同一片网格里"
                                     if lr["intersections_found"] == 0 else ""))

    # 标高标注的分布形态：成行成列说明做了竖向设计格点，孤立的说明只是零星注记。
    elev_shape = None
    if len(labels) >= 6:
        # 用标注自身的跨度定容差，不用固定值：场地 53 m 的图和 5 km 的图，
        # 同一个 2500 单位桶在前者会把 41 个点全塞进 2×2，得出"零星注记"的错结论。
        lx = [l["x"] for l in labels]
        ly = [l["y"] for l in labels]
        sx, sy = max(lx) - min(lx), max(ly) - min(ly)
        tol_x = max(sx * 0.15, 1.0)
        tol_y = max(sy * 0.15, 1.0)

        def n_groups(vals, tol):
            v = sorted(vals)
            n = 1
            for a, b in zip(v, v[1:]):
                if b - a > tol:
                    n += 1
            return n

        cols, rows = n_groups(lx, tol_x), n_groups(ly, tol_y)
        elev_shape = {"cols": cols, "rows": rows, "count": len(labels),
                      "span": [round(sx, 1), round(sy, 1)],
                      "regular": cols >= 3 and rows >= 3
                                 and abs(cols * rows - len(labels)) <= max(3, len(labels) * 0.35)}

    all_text = " ".join(str(t.get("text") or "") for t in texts)
    contour = contour_check(segs, zrows, rules, all_text)
    sec_layers = [s for s in segs if any(k.lower() in s[4].lower() for k in (rules.get("section_layers") or []))]
    # 断面图的三条硬证据，任一成立即可（原来只认图层名含"断面/剖面"，太窄）：
    # ① 图层含断面类词（断面/剖面/地面线/路面线/路槽线/横断）；
    # ② 图上有成组桩号（K0+058.21 这种，≥3 个）——道路纵断/横断的标配；
    # ③ 文字里出现「断面积」「平均断面积」「挖方面积」「填方面积」——断面法土方的直接数据。
    sec_words = [w for w in (rules.get("section_words") or []) if w in all_text]
    ledger = section_ledger(texts, rules)
    section = {
        "found": bool(sec_layers or (len(stations) >= 3) or sec_words or ledger["found"]),
        "stations": len(stations),
        "section_layer_segments": len(sec_layers),
        "section_words": sec_words,
        "ledger": ledger,
        "reason": "",
    }
    if sec_layers or sec_words or len(stations) >= 3 or ledger["found"]:
        bits = []
        if sec_layers:
            bits.append(f"断面类图层线段 {len(sec_layers)} 段")
        if len(stations) >= 3:
            bits.append(f"桩号 {len(stations)} 个")
        if sec_words:
            bits.append(f"文字含「{'、'.join(sec_words[:3])}」")
        if ledger["found"]:
            bits.append(f"成果行 {ledger['count']} 个断面")
        section["reason"] = "；".join(bits) + " —— 这是断面法土方图"
    else:
        section["reason"] = "没有断面类图层、没有成组桩号，也没有断面积类文字"

    words_hit = {}
    for w in rules.get("earthwork_words") or []:
        n = all_text.count(w)
        if n:
            words_hit[w] = n
    survey_hits = [w for w in (rules.get("survey_words") or []) if w in all_text]
    if not words_hit:
        notes.append("文字里搜不到「方格/等高/断面/土方/挖方/填方/场平」任何一个词——"
                     "这类图上通常也不会画方格网")

    elev_range = [min(l["value"] for l in labels), max(l["value"] for l in labels)] if labels else None
    datum_hits = []
    for t in texts:
        s = str(t.get("text") or "")
        if re.search(r"±0\.00|绝对标高|1985\s*(?:国家)?高程|黄海|吴淞", s):
            datum_hits.append(s.strip()[:90])

    # 高程点云：测绘地形图/土石方图把地面高程存在 POINT.z 或"高程块+注记"里，
    # 一条等高线都不画。不认这一档，一份现成的土石方测量成果会被判"算不了土方"。
    point_cloud = point_terrain_detail(texts, rules)
    # 「等高距为 0.5 米」这句是测绘地形图的模板套话，方格网土方图和竖向图常原样沿用，
    # 画面上一条等高线都没有。本图既然已经有高程点云，地形就是齐的，再标「待核」
    # 是噪声——实测华山土方图（3058 个高程点）+ 定位总平面图都写着这一句。
    if contour.get("declared") and point_cloud.get("count"):
        contour["reason"] = (f"图上说明写「{'、'.join(contour.get('declared_words') or [])}」"
                             f"（测绘地形图模板套话），但本图地形由 {point_cloud['count']} 个高程点给出，"
                             f"有没有等高线都不影响判读")
        contour.pop("declared", None)

    # 土石分界图给的是「土石分界面」标高，不是自然地面。这是实测 B5 地块那张图才发现的：
    # 图名「B5地块土石分界5米方格网工程图」，说明写「测绘土石分界面标高（黑色数据）/
    # 补充测绘土石分界面标高（蓝色数据）」，1588 个 5 米格网点采的全是分界面高程。
    # 分界面以下算石方、以上算土方，要算总挖方还得另要自然地面标高——不点出来，
    # 用户会拿分界面标高当原始地面，土方量直接错一个量级。
    interface_hits = []
    for t in texts:
        s_ = str(t.get("text") or "")
        if re.search(r"土石分界|土岩分界|岩面|土面|持力层|中风化|强风化", s_):
            interface_hits.append(s_.strip()[:90])

    need = []
    if not grid_res["is_grid"] and not (section["found"] and ledger.get("found")):
        need.append("场平土方计算图（方格网，含各交点设计标高与自然标高）")
    # 「图上声明有等高距」不能算作 found（定不到位），但也不能反过来要求用户再提供地形图
    # ——图里明写着 0.5 m 等高距，缺的是能读出来的那几条线，不是这张图。
    if not contour["found"] and not contour.get("declared") \
            and not point_cloud.get("count") and not section["found"]:
        need.append("带高程点的原始地形测量图（1:500 测绘底图，含控制点/水准点）")
    if not section["found"]:
        need.append("场地竖向断面图或道路纵断面（挖填平衡所依赖的断面数据）")
    if not zrows and not point_cloud.get("count"):
        need.append("带 Z 的几何或高程点（重扫时加 --with-z --with-points --with-insert）")
    # 断面法土方图把每个断面的「断面积」「平均断面积」直接写在图上，配桩号间距是算量 skill 的完整路径。
    # 本脚本只把「图上有断面积、有桩号间距」这件事盘出来，不替算量方选算法、不出量。
    can = bool(grid_res["is_grid"] or contour["found"]
               or point_cloud.get("count") or section["found"])
    if section["found"] and not grid_res["is_grid"] and not point_cloud.get("count"):
        need = [n for n in need if "断面" not in n and "地形测量图" not in n]
        if not ledger.get("found"):
            # 成果行都抽到了就别再要「断面积」——图上已经写着，缺的是别的
            need.append("各断面的断面积与桩号间距，以及挖/填分列口径")
    if point_cloud.get("count") and not need:
        need.append("设计场平标高/竖向设计图——本工具只读出自然地形，不代找设计标高")
    if point_cloud.get("count") and interface_hits:
        need.append("自然地面（原地面）标高——本图给的是土石分界面高程，不是自然地面；"
                    "缺自然地面时，图上只有土/石分界这一层数据")
    if can and not datum_hits:
        need.append("高程基准说明（±0.00 对应哪个绝对高程）——没有基准，这批高程无法与设计标高对齐")

    if grid_res["is_grid"]:
        can_reason = "识别到方格网"
    elif point_cloud.get("count") and interface_hits:
        can_reason = (f"识别到高程点 {point_cloud['count']} 个"
                      f"（{point_cloud['z_range'][0]:.2f}~{point_cloud['z_range'][1]:.2f} m），"
                      f"但这批标高是「土石分界面」高程，不是自然地面；"
                      f"图上缺自然地面标高这一层数据")
    elif point_cloud.get("count"):
        can_reason = (f"识别到高程点 {point_cloud['count']} 个"
                      f"（{point_cloud['z_range'][0]:.2f}~{point_cloud['z_range'][1]:.2f} m）："
                      f"自然地形数据齐；本工具只到这一步，与设计标高的对比交算量方")
    elif section["found"]:
        can_reason = (f"识别到断面法土方图（{section['stations']} 个断面"
                      + ("，图上有断面积/平均断面积" if section.get("section_words") else "")
                      + "）：断面积与桩号间距在图上，本工具只盘数据、不代算")
    elif contour["found"]:
        if contour.get("basis") == "plane":
            can_reason = (f"识别到等高线（图层「{contour.get('layer')}」上 {contour.get('polylines')} 条折线，"
                          f"合计约 {contour.get('total_length', 0):.0f}）：线是平面表达、不带 Z，"
                          f"等高距与每条线的高程要按图上标注逐个核，不能直接拿 Z 当高程")
        else:
            can_reason = "识别到等高线"
            if contour.get("contour_interval"):
                can_reason += (f"（{contour['z_values_with_long_lines']} 个高程，"
                               f"高程 {contour['z_range'][0]:g}~{contour['z_range'][1]:g}，"
                               f"等高距 {contour['contour_interval']:g}）")
    else:
        can_reason = "既没有成网的方格网，也没有等高线、断面或高程点，图上没有找到土方所需的四类地形数据"

    res = {
        "contract": "cad-file-reader/v0", "kind": "earthwork_precheck",
        "input": str(path), "final_quantity": False,
        "grid": grid_res, "contour": contour, "section": section,
        "point_cloud": point_cloud,
        "interface_hits": interface_hits[:4],
        "elev_labels": labels[:200], "elev_range": elev_range, "elev_shape": elev_shape,
        "elev_label_stats": label_stats,
        "stations": stations[:60], "datum_hits": datum_hits[:6],
        "earthwork_words": words_hit, "survey_words": survey_hits,
        "verdict": {
            "can": can,
            "reason": can_reason,
            "need": need,
        },
        "notes": notes,
    }

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    stem = (args.prefix or path.stem.replace("_detail", "").replace(".detail", "")) + ".earthwork"
    (out_dir / f"{stem}.json").write_text(json.dumps(res, ensure_ascii=False, indent=1),
                                          encoding="utf-8")
    (out_dir / f"{stem}.md").write_text(build_md(res, rules), encoding="utf-8")
    with open(out_dir / f"{stem}.csv", "w", newline="", encoding="utf-8-sig") as fh:
        w = csv.writer(fh)
        w.writerow(["要素", "结论", "依据"])
        w.writerow(["方格网", "有" if grid_res["is_grid"] else ("疑似轴网" if grid_res["grid_like"] else "无"),
                    grid_res["reason"]])
        w.writerow(["等高线",
                    "有" if contour["found"] else ("待核" if contour.get("declared") else "无"),
                    contour["reason"]])
        w.writerow(["断面", "有" if section["found"] else "无", section["reason"]])
        w.writerow(["高程标注", len(labels), str(elev_range)])
        w.writerow(["土方数据是否齐备", "齐" if can else "不齐", res["verdict"]["reason"]])

    lg = (section.get("ledger") or {})
    if lg.get("found"):
        with open(out_dir / f"{stem}.sections.csv", "w", newline="", encoding="utf-8-sig") as fh:
            w = csv.writer(fh)
            w.writerow(["序号", "桩号", "同桩号条数", "图面x", "图面y",
                        "填挖高度_m", "填方面积_m2", "挖方面积_m2",
                        "断面积_m2", "挖填面积_m2", "原文"])
            for i, r in enumerate(lg["rows"], 1):
                f = {k: v["value"] for k, v in r["fields"].items()}

                def _n(key):
                    return "" if key not in f else f"{f[key]:.3f}".rstrip("0").rstrip(".")

                w.writerow([i, r["station"], r["dup"],
                            "" if r.get("x") is None else round(r["x"], 3),
                            "" if r.get("y") is None else round(r["y"], 3),
                            _n("cut_fill_height"), _n("fill_area"),
                            _n("cut_area"), _n("section_area"),
                            _n("total_area"), r["raw"]])
    print(build_md(res, rules))
    print(f"\n已写出 {out_dir}/{stem}.md / .json / .csv", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
