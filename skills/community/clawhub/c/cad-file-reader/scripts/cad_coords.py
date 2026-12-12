#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""cad_coords.py — 从总平图 / 坐标图里把**坐标**提出来，成表。

为什么单独一个入口
------------------
测绘这条线真正要交的不是"我认出这是方格网"，而是**坐标**：哪些点、北坐标多少、
东坐标多少、高程多少，能拿去放样、核界址、对红线。前面 cad_survey 只判了
"图上有没有坐标标注、轴怎么换、坐标系是哪套"，没出表——这一步补上。

两类图，两种取法
----------------
① **坐标图 / 测绘成果图**：图本身就按大地坐标画的，图元的 (x, y, z) 就是 (东, 北, 高程)。
   实测华山土方图：8 个成对标注与图面位置中位偏离 22 单位（场地 316×476），
   拟合出的比例≈1、旋转≈0——直接取。
② **总平图 / 施工图**：图面是施工坐标或任意图纸坐标，必须靠图上成对的 X=/Y= 标注
   反求变换（平移 + 旋转 + 比例，4 参数最小二乘），再套到所有点。
   实测某储能总图 101 对标注，拟合后残差即为坐标可不可信的量化证据。

判据不靠猜：一律先拟合，看残差与旋转角。残差小、比例≈1、旋转≈0 → 图就是坐标图；
否则按拟合出来的参数换算，并把残差如实写在表头。**拟合不出来就说拟合不出来**，
不拿"量级差不多"冒充坐标成果。

红线
----
- 只读详情 JSON，不改原图。
- 给的是**图上读到的坐标**，不是复测成果：不给点位精度等级、不判是否合格、
  不做导线平差、不做投影换带。地方独立坐标系没有转换参数就落不了经纬度。
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from cad_common import elevation_point_cloud, trim_residue, xy_key  # noqa: E402
from cad_survey import (axis_habit, collect_coords, guess_crs,  # noqa: E402
                        load_rules, sheet_declaration)


# --------------------------------------------------------------- 相似变换
def detect_groups(pairs: list[dict], tol: float = 50.0) -> list[dict]:
    """按「标注坐标 − 图面坐标」的偏移把标注分组——一份图里可能画了同一平面的好几份。

    实测储能总图：101 对标注的坐标范围完全相同（N 3388891~3388973、E 461208~461282），
    但图面 y 分成 3388893~3388973 与 3388387~3388468 两段，整体差 505。
    也就是**同一套坐标标注配了两份图面**（总平面 + 场平图，或复制粘贴留下的副本）。
    用一个变换去套全部点位，另一半必然整体错 505 m——这种错不报出来，比不算更糟。

    分组判据用偏移量本身：同组的 (E−x, N−y) 几乎相同，不同组相差一个明确的平移量。
    tol 默认 50 单位：图纸复制粘贴的平移通常是整数米/几十米，而正常标注误差只有几米。
    """
    if not pairs:
        return []
    groups: list[dict] = []
    for p in pairs:
        d = (float(p["east"]) - float(p["x"]), float(p["north"]) - float(p["y"]))
        hit = None
        for g in groups:
            if math.hypot(d[0] - g["dx"], d[1] - g["dy"]) <= tol:
                hit = g
                break
        if hit is None:
            groups.append({"dx": d[0], "dy": d[1], "pts": [p]})
        else:
            hit["pts"].append(p)
            # 组心跟着更新（用中位，别被新来的异常值拉走）
            hx = sorted(float(q["east"]) - float(q["x"]) for q in hit["pts"])
            hy = sorted(float(q["north"]) - float(q["y"]) for q in hit["pts"])
            hit["dx"], hit["dy"] = hx[len(hx) // 2], hy[len(hy) // 2]
    out = []
    for g in groups:
        if len(g["pts"]) < 3:
            continue
        xs = [float(q["x"]) for q in g["pts"]]
        ys = [float(q["y"]) for q in g["pts"]]
        out.append({"dx": round(g["dx"], 3), "dy": round(g["dy"], 3),
                    "points": len(g["pts"]), "pts": g["pts"],
                    "bbox": [round(min(xs), 2), round(min(ys), 2), round(max(xs), 2), round(max(ys), 2)]})
    out.sort(key=lambda g: -g["points"])
    return out


def anchor_hits(pairs: list[dict], points: list[dict] | None, tol: float = 1.0) -> int:
    """**图元落点验证**：标注值 (E, N) 那个位置上，图上是不是真有个点。

    为什么必须有这一条：标注文字的插入点不是被标注的那个点。文字习惯放在点左侧，
    于是「标注值 − 文字插入点」里混着 15~40 个单位的排版偏移。拿它拟合平移，
    解出来的不是图纸平移而是"文字平均摆在哪儿"——实测经十一路定位坐标图
    解出 +15.3 m，可图上 1002 个界址点 JZD 就压着标注值（差 2 cm）。
    按那个平移换算，整张表会整体偏 15 米，而且不报错。

    所以先做一次落点验证：标注值的位置上若真有图元，说明图就是按这套坐标画的，
    位移是 0，文字偏移与被标注点无关。tol=1.0 单位（图上 1 m），比文字偏移小两个量级。
    """
    if not points or not pairs:
        return 0
    cell = max(tol * 2.0, 1e-6)
    grid: dict[tuple[int, int], list[dict]] = {}
    for p in points:
        grid.setdefault((int(math.floor(p["x"] / cell)), int(math.floor(p["y"] / cell))), []).append(p)
    hits = 0
    for q in pairs:
        try:
            e, n = float(q["east"]), float(q["north"])
        except (KeyError, TypeError, ValueError):
            continue
        kx, ky = int(math.floor(e / cell)), int(math.floor(n / cell))
        ok = False
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                for p in grid.get((kx + dx, ky + dy), ()):
                    if abs(p["x"] - e) <= tol and abs(p["y"] - n) <= tol:
                        ok = True
                        break
                if ok:
                    break
            if ok:
                break
        hits += 1 if ok else 0
    return hits


IDENTITY = {"a": 1.0, "b": 0.0, "tx": 0.0, "ty": 0.0, "scale": 1.0, "rotation_deg": 0.0}


def sheet_components(points: list[dict], gap: float) -> list[list[int]]:
    """按「中间隔着一大片空白」把点切成若干**片图面**，返回每片的点索引。

    为什么不能只用标注包围盒圈范围：实测经十一路定位坐标图，8 个标注只覆盖
    200×120 的一角，而图面 2150×1000、4528 个测量点——按包围盒卡，91% 的点全被判成
    「不在覆盖范围内」，一张坐标图交出去只剩零头。坐标图上离最近标注 2 km 的点，
    照样是坐标；判据应该是「在不在同一片图面上」。

    分片用网格连通：格边长取 gap，相邻格互通。同一片图面里的点间距（5~50 m 方格）
    远小于 gap，跨片的空白（这里是 2100 m）远大于 gap，切得干净。
    """
    if not points:
        return []
    cell = max(gap, 1e-6)
    grid: dict[tuple[int, int], list[int]] = {}
    for i, p in enumerate(points):
        grid.setdefault((int(math.floor(p["x"] / cell)), int(math.floor(p["y"] / cell))), []).append(i)
    seen: set[tuple[int, int]] = set()
    comps: list[list[int]] = []
    for key in list(grid):
        if key in seen:
            continue
        stack, idx = [key], []
        seen.add(key)
        while stack:
            ck = stack.pop()
            idx += grid[ck]
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    nk = (ck[0] + dx, ck[1] + dy)
                    if nk in grid and nk not in seen:
                        seen.add(nk)
                        stack.append(nk)
        comps.append(idx)
    comps.sort(key=len, reverse=True)
    return comps


def sheet_gap(points: list[dict]) -> float:
    """分片的格边长：场地跨度的 5%，且不小于 50。5~100 m 的实测格网会被并成一片，
    跨片的大空白（实测 2100 m）会被切开。"""
    if not points:
        return 50.0
    xs = [p["x"] for p in points]
    ys = [p["y"] for p in points]
    span = max(max(xs) - min(xs), max(ys) - min(ys), 1.0)
    return max(50.0, span * 0.05)


def sheet_of_bbox(points: list[dict], comps: list[list[int]], bbox: list[float]) -> int | None:
    """标注落在哪一片图面上：取完整包住标注包围盒的那片（多片包住时取面积最小的）。"""
    best, best_area = None, None
    for ci, idx in enumerate(comps):
        xs = [points[i]["x"] for i in idx]
        ys = [points[i]["y"] for i in idx]
        if not xs:
            continue
        x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
        pad = max((x1 - x0), (y1 - y0)) * 0.02 + 1.0
        if x0 - pad <= bbox[0] and y0 - pad <= bbox[1] and bbox[2] <= x1 + pad and bbox[3] <= y1 + pad:
            area = (x1 - x0) * (y1 - y0)
            if best_area is None or area < best_area:
                best, best_area = ci, area
    return best


def offset_stats(sub: list[dict]) -> tuple[float, float, float]:
    """标注偏移的（中位 dx, 中位 dy, 抖动）。

    抖动取 |偏移 − 中位| 的中位数（MAD）。它衡量的是"这些偏移一致吗"：
    同一份图面若真被平移过，每条标注的偏移都一样，抖动接近 0；
    标注文字只是摆在点旁边时，偏移随排版变化，抖动可达十几米。
    """
    dx = sorted(float(p["east"]) - float(p["x"]) for p in sub)
    dy = sorted(float(p["north"]) - float(p["y"]) for p in sub)
    if not dx:
        return 0.0, 0.0, 0.0
    mx, my = dx[len(dx) // 2], dy[len(dy) // 2]
    jx = sorted(abs(v - mx) for v in dx)[len(dx) // 2]
    jy = sorted(abs(v - my) for v in dy)[len(dy) // 2]
    return mx, my, max(jx, jy)


def fit_group(group: dict) -> dict:
    """给一组标注拟合变换：先中位平移，4 参数明显更贴合时才认旋转与比例。

    拟合完还要过一道"这平移是真的吗"：位移量必须显著大于排版抖动。
    实测经十一路竖向总平图，86 条标注解出平移 (+15.0, −4.2)、残差中位 17 m（场地 369 m），
    抖动 MAD 10.7、极差 64.6——那不是图纸被挪了 15 米，是标注文字摆在点左边。
    照那个平移换算，整张表偏 15 米，还不报错。
    """
    sub = group["pts"]
    med_dx, med_dy, jitter = offset_stats(sub)
    t = {"a": 1.0, "b": 0.0, "tx": med_dx, "ty": med_dy,
         "scale": 1.0, "rotation_deg": 0.0}

    def _res(tt: dict) -> list[float]:
        return sorted(math.hypot(apply_transform(tt, float(p["x"]), float(p["y"]))[0] - float(p["east"]),
                                 apply_transform(tt, float(p["x"]), float(p["y"]))[1] - float(p["north"]))
                      for p in sub)

    med0 = _res(t)[len(sub) // 2]
    if len(sub) >= 6:
        # 只有当旋转/比例能把残差压到一半以下，才认为它真实存在
        n = len(sub)
        xm = sum(float(p["x"]) for p in sub) / n
        ym = sum(float(p["y"]) for p in sub) / n
        em = sum(float(p["east"]) for p in sub) / n
        nm = sum(float(p["north"]) for p in sub) / n
        sxx = sx2 = sxy = 0.0
        for p in sub:
            x, y = float(p["x"]) - xm, float(p["y"]) - ym
            ex, ny = float(p["east"]) - em, float(p["north"]) - nm
            sxx += x * x + y * y
            sx2 += x * ex + y * ny
            sxy += x * ny - y * ex
        if abs(sxx) > 1e-9:
            a, b = sx2 / sxx, sxy / sxx
            cand = {"a": a, "b": b, "tx": em - (a * xm - b * ym), "ty": nm - (b * xm + a * ym),
                    "scale": math.hypot(a, b), "rotation_deg": math.degrees(math.atan2(b, a))}
            if _res(cand)[len(sub) // 2] <= med0 * 0.5:
                t = cand
    # 平移是不是真的：位移量得明显大于排版抖动，且本身不是几十米的量级
    mag = math.hypot(med_dx, med_dy)
    if (abs(t["scale"] - 1.0) <= 0.002 and abs(t["rotation_deg"]) <= 0.5
            and mag <= max(3.0 * jitter, 1.0) and mag < 50.0 and jitter <= 25.0):
        t = dict(IDENTITY, snapped=True, jitter=round(jitter, 2), raw_offset=round(mag, 2))
    return t


def fit_similarity(pairs: list[dict], points: list[dict] | None = None) -> dict:
    """判图面坐标与大地坐标的关系，返回变换参数与残差。

    `points` 给了就做**图元落点验证**（见 `anchor_hits`）：标注值位置上真有图元时，
    位移一律按 0 处理，不拿文字排版偏移当平移。

    先分两种标注，这是真图上踩出来的分水岭：

    - **格网/图廓标注**：标注值的东（或北）坐标只有 1~2 个不同值——那是图幅分幅线
      （格网线）上的坐标注记，标的是格网交点，不是任意点位。实测华山土方图 8 个标注
      的东坐标只有 55572.205 与 55783.100 两个值，就是图幅两条竖格网线。这类标注
      **不能**用来拟合任意点变换：文字插入点偏离格网交点 20 多米（图上 2 cm），
      拿它拟合会解出"比例 0.963、旋转 1.34°"这种伪参数，把 3000 个点的坐标整体搞歪 3 km。
      它真正的用处是：**证明图是按该坐标系画的**（标注范围与图面几何重合），于是图元坐标即大地坐标。
    - **点位标注**：东/北坐标基本一对一，是图上任意点的坐标注记（储能总图 101 对，
      51 个不同东坐标、52 个不同北坐标）。用它拟合平移（+必要时旋转与比例）。

    拟合策略按奥卡姆：先解纯平移，残差已够小就用平移；只有 4 参数明显更贴合
    （残差降到一半以下）才认旋转与比例——图纸被旋转是少数，过拟合出一度半度的
    伪旋转会把整张图的点位带偏。
    """
    pts = [p for p in pairs
           if p.get("north") is not None and p.get("east") is not None
           and p.get("x") is not None and p.get("y") is not None]
    if len(pts) < 3:
        return {"ok": False, "points": len(pts),
                "reason": f"只有 {len(pts)} 个成对坐标标注（需 ≥3 才能定坐标关系）"}

    nu_e = len({round(p["east"], 3) for p in pts})
    nu_n = len({round(p["north"], 3) for p in pts})
    xs = [float(p["x"]) for p in pts]
    ys = [float(p["y"]) for p in pts]
    span = max(max(xs) - min(xs), max(ys) - min(ys), 1.0)

    if len(pts) >= 4 and (nu_e <= 2 or nu_n <= 2):
        # 格网/图廓标注：只用来判"图是否按该坐标系画"。
        # 不能用"标注范围被图面几何包含"：图幅要留边、地形点只测到用地范围，两者天然不重合。
        # 判据用中心偏移占比——图面被平移过的话，标注中心与几何中心会差出整个坐标量级
        # （实测一份总图差 4e5），而正常图幅的偏差只有场地的百分之几。
        e_rng = [min(p["east"] for p in pts), max(p["east"] for p in pts)]
        n_rng = [min(p["north"] for p in pts), max(p["north"] for p in pts)]
        ge_x, ge_y = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
        ce, cn = (e_rng[0] + e_rng[1]) / 2, (n_rng[0] + n_rng[1]) / 2
        span_e, span_n = max(e_rng[1] - e_rng[0], 1.0), max(n_rng[1] - n_rng[0], 1.0)
        off_e, off_n = abs(ce - ge_x) / span_e, abs(cn - ge_y) / span_n
        inside = off_e <= 0.25 and off_n <= 0.25
        gaps_e = sorted({round(a - b, 3) for i, a in enumerate(sorted({round(p["east"], 3) for p in pts}))
                         for b in sorted({round(p["east"], 3) for p in pts})[:i]})
        return {"ok": True, "kind": "graticule", "points": len(pts),
                "distinct_east": nu_e, "distinct_north": nu_n,
                "east_range": e_rng, "north_range": n_rng,
                "graticule_spacing_east": gaps_e[:3],
                "scale": 1.0, "rotation_deg": 0.0, "tx": 0.0, "ty": 0.0,
                "residual_median": 0.0, "residual_max": 0.0, "residual_rms": 0.0,
                "direct": bool(inside),
                "reason": (f"这 {len(pts)} 个标注是**坐标格网/图幅**标注"
                           f"（东坐标只有 {nu_e} 个取值、北坐标 {nu_n} 个），标的是格网交点而不是任意点位；"
                           f"标注范围 东 {e_rng[0]:.3f}~{e_rng[1]:.3f}、北 {n_rng[0]:.3f}~{n_rng[1]:.3f}"
                           + f"；标注范围中心与图面几何中心偏离 东 {off_e:.0%}、北 {off_n:.0%} 跨——"
                           + ("图就是按这套坐标画的，图元坐标即大地坐标"
                              if inside else
                              "差出量级，图面坐标另有平移，须用点位标注或控制点换算"))}

    # 一份图里画了同一平面的好几份？先按偏移分组，别用一个变换糊住全部
    groups = detect_groups(pts)
    if len(groups) > 1:
        span_all = max(max(g["bbox"][2] - g["bbox"][0] for g in groups),
                       max(g["bbox"][3] - g["bbox"][1] for g in groups), 1.0)
        comps = sheet_components(points or [], sheet_gap(points or []))
        for g in groups:
            g["transform"] = fit_group(g)
            # 落点验证只在本片图面内找：另一片上的同值标注不算数（实测有图把坐标表抄了一遍）
            ci = sheet_of_bbox(points or [], comps, g["bbox"]) if comps else None
            sub_pts = [points[i] for i in comps[ci]] if ci is not None else (points or [])
            hits = anchor_hits(g["pts"], sub_pts, tol=0.5)
            g["anchor_hits"] = hits
            g["sheet"] = ci
            # 判据：≥2 条落点重合，或占比 ≥15%。单条重合在 101 个标注的施工坐标图里
            # 可能是巧合，但 6 个标注里命中 1 条（16.7%）就不是巧合了。
            if hits >= 2 or (hits >= 1 and hits >= len(g["pts"]) * 0.15):
                g["transform"] = dict(IDENTITY)
                g["anchored"] = True
        sheets = []
        for ci, idx in enumerate(comps):
            owners = [i for i, g in enumerate(groups) if g.get("sheet") == ci]
            sheets.append({"sheet": ci, "points": len(idx), "groups": owners,
                           "anchored": any(groups[i].get("anchored") for i in owners)})
        direct_all = all(abs(g["transform"]["scale"] - 1) <= 0.002
                         and abs(g["transform"]["rotation_deg"]) <= 0.5 for g in groups)
        group_text = "、".join(
            f"Δ({g['dx']:+.0f},{g['dy']:+.0f}) {g['points']}个" for g in groups
        )
        return {"ok": True, "kind": "multi", "points": len(pts), "direct": direct_all,
                "groups": [{"dx": g["dx"], "dy": g["dy"], "points": g["points"],
                            "bbox": g["bbox"], "transform": g["transform"],
                            "anchored": g.get("anchored", False),
                            "anchor_hits": g.get("anchor_hits", 0),
                            "sheet": g.get("sheet")}
                           for g in groups],
                "sheets": sheets,
                "scale": 1.0, "rotation_deg": 0.0, "tx": 0.0, "ty": 0.0,
                "residual_median": 0.0, "residual_max": 0.0, "residual_rms": 0.0,
                "span": round(span_all, 1),
                "reason": (f"这 {len(pts)} 个标注分成 {len(groups)} 组，图面位置互差一个整体平移"
                           f"（{group_text}）"
                           f"——说明图里画了同一平面的 {len(groups)} 份（总图+场平图，或复制留下的副本）。"
                           f"**一个变换覆盖不了全部点位**，本表按点位落在哪一份上分别换算")}

    # 迭代拟合：先平移，再（必要时）4 参数；每轮剔残差最大的离群点
    def _residuals(t: dict, sub: list[dict]) -> list[float]:
        out = []
        for p in sub:
            e, n = apply_transform(t, float(p["x"]), float(p["y"]))
            out.append(math.hypot(e - float(p["east"]), n - float(p["north"])))
        return out

    def _fit_translation(sub: list[dict]) -> dict | None:
        """平移量取**中位数**，不取均值。

        实测教训：储能总图 101 对标注里混着几条不属于本工程/本图幅的标注（套图常见），
        均值被拖到 +260，于是 101 个点的残差全线 247，后面的剔除判据完全失效，
        4 参数解就"趁虚而入"给出比例 0.0136 的退化结果。中位数不受少数异常值影响。
        """
        dx = sorted(float(p["east"]) - float(p["x"]) for p in sub)
        dy = sorted(float(p["north"]) - float(p["y"]) for p in sub)
        if not dx:
            return None
        return {"a": 1.0, "b": 0.0, "tx": dx[len(dx) // 2], "ty": dy[len(dy) // 2],
                "scale": 1.0, "rotation_deg": 0.0}

    def _fit4(sub: list[dict]) -> dict | None:
        """4 参数拟合：**先中心化再解**，否则正规方程条件数会爆。

        实测教训：一份总图坐标量级 4.6e5 / 3.4e6，直接解 A^T A（元素 ~1e13）
        得到比例 0.0136、旋转 -15.7° 这种退化解，把 101 个点的坐标整体搞歪几十万米。
        减掉质心后只剩 a、b 两个未知量，量级回到场地尺度，解是稳的；
        再把平移折算回原参数化即可。
        """
        n = len(sub)
        xm = sum(float(p["x"]) for p in sub) / n
        ym = sum(float(p["y"]) for p in sub) / n
        em = sum(float(p["east"]) for p in sub) / n
        nm = sum(float(p["north"]) for p in sub) / n
        sxx = sxy = sxx2 = 0.0
        ex = ey = 0.0
        for p in sub:
            x, y = float(p["x"]) - xm, float(p["y"]) - ym
            e, nn = float(p["east"]) - em, float(p["north"]) - nm
            # E' = a·x − b·y ; N' = b·x + a·y  → 正规方程
            sxx += x * x + y * y
            sxy += x * nn - y * e
            sxx2 += x * e + y * nn
            ex += 1.0
            ey += 1.0
        if abs(sxx) < 1e-9:
            return None
        # sxx·a = Σ(x·E' + y·N') ；sxx·b = Σ(x·N' − y·E')
        a = sxx2 / sxx
        bb = sxy / sxx
        tx = em - (a * xm - bb * ym)
        ty = nm - (bb * xm + a * ym)
        return {"a": a, "b": bb, "tx": tx, "ty": ty,
                "scale": math.hypot(a, bb), "rotation_deg": math.degrees(math.atan2(bb, a))}

    sub = pts
    for _ in range(3):
        cands = [t for t in (_fit_translation(sub), _fit4(sub)) if t]
        best, best_med = None, None
        for t in cands:
            r = sorted(_residuals(t, sub))
            med = r[len(r) // 2]
            # 平移已经够用就不接受更大的自由度：残差须降到一半以下才算"旋转/比例真实存在"
            if t is not cands[0] and best_med is not None and med > best_med * 0.5:
                continue
            if best_med is None or med < best_med:
                best, best_med = t, med
        if best is None:
            return {"ok": False, "points": len(pts), "reason": "拟合失败"}
        res = _residuals(best, sub)
        res_sorted = sorted(res)
        med = res_sorted[len(res_sorted) // 2]
        if med <= 0:
            break
        # 阈值给到中位的 5 倍、且不低于 1.0：坐标表不能因为 2 个单位（2 m）的偏差就把点剔了
        keep = [p for p, r in zip(sub, res) if r <= max(med * 5.0, 1.0)]
        if len(keep) == len(sub) or len(keep) < 3:
            break
        sub = keep
    res = sorted(_residuals(best, sub))
    med = res[len(res) // 2]
    rms = math.sqrt(sum(r * r for r in res) / len(res))
    # 图元落点验证通过 → 位移按 0 处理，文字排版偏移不进变换
    ah = anchor_hits(sub, points)
    anchored = len(sub) >= 3 and ah >= max(2, int(len(sub) * 0.6))
    # 没落点重合时再看一层：位移量跟排版抖动同量级，就不是图纸位移
    med_dx, med_dy, jitter = offset_stats(sub)
    mag = math.hypot(med_dx, med_dy)
    snapped = (not anchored and abs(best["scale"] - 1.0) <= 0.002
               and abs(best["rotation_deg"]) <= 0.5
               and mag <= max(3.0 * jitter, 1.0) and mag < 50.0 and jitter <= 25.0)
    if anchored or snapped:
        best = dict(IDENTITY, snapped=snapped, jitter=round(jitter, 2), raw_offset=round(mag, 2))
        res, med, rms = [0.0] * len(sub), 0.0, 0.0
    direct = (abs(best["scale"] - 1.0) <= 0.002 and abs(best["rotation_deg"]) <= 0.5
              and med <= max(span * 0.01, 0.5))
    out = {"ok": True, "kind": "points", "points": len(pts), "used": len(sub),
           "bbox": [round(min(xs), 2), round(min(ys), 2), round(max(xs), 2), round(max(ys), 2)],
           "distinct_east": nu_e, "distinct_north": nu_n,
           "anchored": anchored, "anchor_hits": ah,
           "snapped": bool(best.get("snapped")), "offset_jitter": best.get("jitter"),
           "raw_offset": best.get("raw_offset"),
           **{k: best[k] for k in ("a", "b", "tx", "ty", "scale", "rotation_deg")},
           "residual_median": round(med, 3), "residual_max": round(res[-1], 3),
           "residual_rms": round(rms, 3), "direct": direct}
    if anchored:
        basis = (f"{ah}/{len(sub)} 个标注值的落点上真有图元 → 位移按 0 处理"
                 f"（文字排版偏移不算平移）；")
    elif snapped:
        basis = (f"{len(sub)} 个标注解出的平移只有 ({med_dx:+.1f}, {med_dy:+.1f})，"
                 f"而标注彼此之间的偏移抖动就有 {jitter:.1f}（极差 {mag:.1f} 量级）——"
                 f"这是标注文字摆在点旁边的排版距离，不是图纸位移，按原位取；")
    else:
        basis = (f"{len(sub)} 个点位标注拟合：比例 {best['scale']:.6f}、旋转 {best['rotation_deg']:+.3f}°、"
                 f"平移 ({best['tx']:+.2f}, {best['ty']:+.2f})，残差中位 {med:.2f} / 最大 {res[-1]:.2f}"
                 f"（场地跨度 {span:.0f}）；")
    out["reason"] = basis + ("图面坐标即大地坐标，可直接取" if direct
                             else "图面坐标与大地坐标差在平移/旋转/比例，表里的 N/E 已按该变换换算")
    if len(sub) < len(pts):
        out["outliers_dropped"] = len(pts) - len(sub)
        out["reason"] += f"；已剔 {len(pts) - len(sub)} 个离群标注（残差超中位 3 倍）"
    return out


def _solve4(a: list[list[float]], b: list[float]) -> list[float] | None:
    """4×4 高斯消元（列主元）。矩阵很小，不值得引 numpy。"""
    m = [row[:] + [b[i]] for i, row in enumerate(a)]
    n = 4
    for col in range(n):
        piv = max(range(col, n), key=lambda r: abs(m[r][col]))
        if abs(m[piv][col]) < 1e-12:
            return None
        m[col], m[piv] = m[piv], m[col]
        pv = m[col][col]
        for j in range(col, n + 1):
            m[col][j] /= pv
        for r in range(n):
            if r == col:
                continue
            f = m[r][col]
            if f == 0.0:
                continue
            for j in range(col, n + 1):
                m[r][j] -= f * m[col][j]
    return [m[i][n] for i in range(n)]


def _pick_group(groups: list[dict], x: float, y: float, reach: float = 0.25) -> dict | None:
    """点位落在哪一份图面上：先看包围盒（放宽 5%），都不在盒里就取盒心最近的。

    离所有盒都太远（超过该盒跨度 25%）时返回 None——那是图签、说明区里的符号，
    不在标注覆盖范围内，硬换算会给出离谱的坐标（实测某总图 3 个块换算出东坐标 -2561847）。
    """
    hit = []
    for g in groups:
        b = g["bbox"]
        px, py = (b[2] - b[0]) * 0.05, (b[3] - b[1]) * 0.05
        if b[0] - px <= x <= b[2] + px and b[1] - py <= y <= b[3] + py:
            hit.append(g)
    if len(hit) == 1:
        return hit[0]
    cand = hit or groups
    best = min(cand, key=lambda g: math.hypot((g["bbox"][0] + g["bbox"][2]) / 2 - x,
                                              (g["bbox"][1] + g["bbox"][3]) / 2 - y))
    b = best["bbox"]
    span = max(b[2] - b[0], b[3] - b[1], 1.0)
    near = math.hypot(max(b[0] - x, 0, x - b[2]), max(b[1] - y, 0, y - b[3]))
    return best if near <= span * reach else None


def apply_transform(t: dict, x: float, y: float) -> tuple[float, float]:
    a, b, tx, ty = t["a"], t["b"], t["tx"], t["ty"]
    return (a * x - b * y + tx, b * x + a * y + ty)


# --------------------------------------------------------------- 取点
def measure_points(texts: list[dict], rules: dict) -> list[dict]:
    """图上可当测量点用的点：POINT 实体、高程点/界址点/控制点符号块的插入点。带 z 的带出高程。

    两条判据并用，缺一条就会漏掉一整类成果：

    - **块名**：`^GC`、`高程`、`^BM`、`ELEV` 这类高程点符号。块名区分大小写——放开大小写
      会把 `gc043`/`gc170` 这些乔木符号也当点位收进来（实测经十一路一张图就多出上万棵）。
    - **图层**：`JZD`(界址点) / `KZD`(控制点) / `测量点`。有些院的界址点块名是无意义的
      `gc0000`，靠块名永远认不出来；但图层一定是 JZD。这些点恰恰是放样、核界址要用的。

    另外剔掉 `Defpoints` 层：那是 AutoCAD 的「不打印」图层，放的是图框角点、辅助点，
    实测经十一路有 1176 个，混进坐标表就是给放样队送假点。
    """
    pt_rules = rules.get("point_terrain") or {}
    pats = [p for p in (pt_rules.get("block_patterns") or [])]
    import re as _re
    bpat = [_re.compile(p) for p in (pats or [r"^GC", "高程", "^BM", "ELEV"])]
    lay = rules.get("coord_layer_pattern")
    lpat = _re.compile(lay, _re.I) if lay else None
    out = []
    for t in texts or []:
        kind = str(t.get("kind") or "")
        try:
            x, y = float(t["x"]), float(t["y"])
        except Exception:
            continue
        layer = str(t.get("layer") or "")
        z = t.get("z")
        try:
            z = float(z) if z is not None else None
        except Exception:
            z = None
        if kind == "POINT":
            if layer.strip().lower() == "defpoints":
                continue
            out.append({"src": "POINT", "x": x, "y": y, "z": z,
                        "layer": layer, "block": ""})
        elif kind == "INSERT":
            name = str(t.get("block_name") or t.get("text") or "")
            by_name = bool(name) and any(p.search(name) for p in bpat)
            by_layer = bool(lpat and lpat.search(layer))
            if by_name or by_layer:
                out.append({"src": "BLOCK", "x": x, "y": y, "z": z,
                            "layer": layer, "block": name})
    return out


def trim_outliers(points: list[dict]) -> tuple[list[dict], int]:
    """剔掉"肯定不是图上点位"的东西：块内定义残留。

    块里画的图形在块坐标系里也有坐标，(0, 0)、(1.5, 0.7) 这种，离实地几万单位。
    判据与 `cad_common.trim_residue` 是同一份（离坐标中位超过 0.75 个跨度），
    高程体检与坐标表因此点数对得上。
    实测华山土方图剔掉 5 个（原点上那几个）。

    **孤立点不在这里删**。图签里的图例样本、零散补测点，看着像孤立点，但它们是真块、
    坐标也可信；坐标表默默少点是查不出来的，所以只标注（`fringe`），留给人判断。
    """
    return trim_residue(points)


def dedupe(points: list[dict], tol: float = 0.1) -> tuple[list[dict], int]:
    """同一位置被两种载体各解一次（POINT + 符号块压在同一点）时只留一个。

    tol 默认 0.1 单位：键函数用 `cad_common.xy_key`，与 cad_survey / cad_elevation 同一份，
    三份报告的点数才对得上。图上同一点被解两次时坐标差在 1e-6 量级；5 米格网的相邻点
    相距 5，0.1 的容差不会误合。
    """
    kept: dict[tuple[int, int], dict] = {}
    dropped = 0
    for p in points:
        k = xy_key(p["x"], p["y"], tol)
        if k in kept:
            dropped += 1
            # 留带高程的那个：高程是这张图最贵的信息
            if kept[k].get("z") in (None, 0) and p.get("z") not in (None, 0):
                kept[k] = p
            continue
        kept[k] = p
    return list(kept.values()), dropped


def frame_graticule(texts: list[dict], segs: list) -> dict:
    """从**图廓坐标**判图是否按坐标画——这是没有点位标注时的唯一硬证据。

    坐标图的图廓外侧常把图幅角点坐标写成公里两位小数：角点 61750 / 49400 写成
    「61.75」「49.40」。这几个数字看着像标高（cad_survey 的高程模块就吃过这个亏），
    其实是图廓坐标。判法不是看它像什么，而是**拿它去对图框线**：
    把数字 ×1000，再看图上有没有一条长线正好在那个位置。

    实测 B5 地块图：竖线 x=61750.000、横线 y=49400.000，与「61.75」「49.40」×1000 精确相等
    —— 这就是"图按 1993 济南独立坐标画"的直接证据，1588 个格网点的 (x, y) 即 (东, 北)。
    """
    import re as _re
    # 图框/图廓上的公里写法：1~2 位整数 + 2 位小数，且量级与图框坐标对得上
    km_re = _re.compile(r"^\d{1,2}\.\d{2}$")
    cands = []
    for t in texts or []:
        s_ = str(t.get("text") or "").strip()
        if not km_re.match(s_):
            continue
        try:
            v = float(s_) * 1000.0
            x, y = float(t["x"]), float(t["y"])
        except Exception:
            continue
        cands.append({"value": v, "x": x, "y": y, "layer": str(t.get("layer") or "")})
    if not cands or not segs:
        return {"found": False, "reason": "没有公里写法的图廓坐标，或没有几何可对照"}
    # 长横线 / 长竖线的坐标
    vert, horz = set(), set()
    for sg in segs:
        try:
            x1, y1, x2, y2 = float(sg[0]), float(sg[1]), float(sg[2]), float(sg[3])
        except Exception:
            continue
        if abs(x1 - x2) < 0.01 and abs(y2 - y1) > 20:
            vert.add(round(x1, 3))
        elif abs(y1 - y2) < 0.01 and abs(x2 - x1) > 20:
            horz.add(round(y1, 3))
    if not vert or not horz:
        return {"found": False, "reason": "图上没有可对照的长横线/长竖线"}
    hits = []
    for c in cands:
        dv = min((abs(c["value"] - v) for v in vert), default=9e9)
        dh = min((abs(c["value"] - v) for v in horz), default=9e9)
        axis, off = ("东", dv) if dv <= dh else ("北", dh)
        hits.append({"value": c["value"], "axis": axis, "offset": round(off, 3),
                     "layer": c["layer"]})
    good = [h for h in hits if h["offset"] <= 5.0]
    # 同一个坐标值常在几个角上各写一遍，按（轴, 值）去重，报告里不重复念
    uniq, seen = [], set()
    for h in good:
        k = (h["axis"], round(h["value"], 3))
        if k in seen:
            continue
        seen.add(k)
        uniq.append(h)
    good = uniq
    good_text = "、".join(f"{h['axis']} {h['value']:.0f}" for h in good[:4])
    return {"found": bool(good), "checked": len(hits), "matched": len(good),
            "hits": good[:8],
            "reason": (f"{len(good)}/{len(hits)} 个图廓坐标（公里写法 ×1000）与图上的长线位置对得上"
                       + (f"：{good_text}"
                          if good else "——对不上，不能据此认定图按坐标画"))}


# --------------------------------------------------------------- 主流程
def coordinate_warnings(rows: list[dict]) -> list[str]:
    """坐标可用性的量化提示。只提示、不拦截：图上的坐标本身是真实读到的值。

    两条判据都能用手算复核：
    - 绝对值 < 1000：施工图常见图纸局部坐标（0~几百米），套到测量坐标系前不能放样；
    - 绝对值 > 1e7：超出常用高斯投影带（横坐标含 500 km 假东 + 带号，量级 1e6~1e7），
      再大基本是误读了标注或混入了别的坐标系。
    """
    warns: list[str] = []
    pairs = [(r.get("north"), r.get("east")) for r in rows]
    vals = [(n, e) for n, e in pairs if n is not None and e is not None]
    if not vals:
        return warns
    huge = [v for pair in vals for v in pair if abs(float(v)) > 1e7]
    if huge:
        warns.append(f"有 {len(huge)} 个坐标绝对值超过 1e7，超出常用高斯投影带范围，"
                     "请核对是否误读标注或混入了其它坐标系")
    max_n = max(abs(float(n)) for n, _ in vals)
    max_e = max(abs(float(e)) for _, e in vals)
    if max_n < 1000 and max_e < 1000:
        warns.append("全部坐标绝对值都小于 1000，疑似图纸局部坐标（尚未套到测量坐标系），"
                     "不能直接放样；须先用控制点做平移/旋转/缩放")
    return warns


def main() -> int:
    ap = argparse.ArgumentParser(
        description="从总平图/坐标图提取坐标表（北坐标、东坐标、高程）")
    ap.add_argument("detail_json", help="cad_scan --with-mtext --with-insert --with-points 的详情 JSON")
    ap.add_argument("--out-dir", default=".", help="输出目录")
    ap.add_argument("--prefix", default="", help="输出文件名前缀")
    ap.add_argument("--limit", type=int, default=20000, help="CSV 最多输出多少点（默认 20000）")
    args = ap.parse_args()

    path = Path(args.detail_json)
    if not path.is_file():
        raise SystemExit(f"[cad_coords] 找不到详情 JSON：{path}")
    detail = json.loads(path.read_text(encoding="utf-8"))
    texts = detail.get("text_records") or []
    rules = load_rules()

    decl = sheet_declaration(texts, rules)
    known = collect_coords(texts, rules)
    habit = axis_habit(known, rules)
    crs = guess_crs(known, rules, decl)

    # 测量点：图元本身的 (x, y, z)。先剔块内定义残留点，再按位置去重。
    # 先取点再拟合：拟合要拿这些点做「标注值落点上真有图元吗」的验证，见 anchor_hits。
    raw_pts = measure_points(texts, rules)
    raw_pts, isolated = trim_outliers(raw_pts)
    pts, dup = dedupe(raw_pts)

    # 已知点：图上写着的成对标注（有 N/E，也有图面位置）
    t = fit_similarity(known, pts)
    # 没有点位标注时，退到图廓坐标（公里写法）去对图框线：这是"图按坐标画"的硬证据
    frame = {"found": False}
    if not t.get("ok"):
        segs_all = [sg for ss in (detail.get("geometry_segments") or []) for sg in (ss or [])]
        frame = frame_graticule(texts, segs_all)
        if frame.get("found"):
            t = {"ok": True, "kind": "frame", "direct": True, "points": 0,
                 "scale": 1.0, "rotation_deg": 0.0, "tx": 0.0, "ty": 0.0,
                 "residual_median": 0.0, "residual_max": 0.0, "residual_rms": 0.0,
                 "frame": frame,
                 "reason": f"图上没有成对点位标注；{frame['reason']}"}

    # 图上写着的坐标标注**本身就是坐标成果**，必须进表：总平图往往没有点位实体，
    # 交付的坐标就是这些标注（角点、控制点、界址点）。只拿它们去拟合、不输出，等于把成果丢了。
    lab_rows, lab_dup = [], 0
    seen_ne: dict[tuple[float, float], dict] = {}
    for p in known:
        if p.get("north") is None or p.get("east") is None:
            continue
        k = (round(float(p["north"]), 3), round(float(p["east"]), 3))
        if k in seen_ne:
            lab_dup += 1
            kept_ = seen_ne[k]
            kept_["dup_at"] = kept_.get("dup_at", []) + [[round(p["x"], 2), round(p["y"], 2)]]
            continue
        rec = {"src": "LABEL", "x": float(p["x"]), "y": float(p["y"]), "z": None,
               "layer": "", "block": "", "north": float(p["north"]), "east": float(p["east"])}
        seen_ne[k] = rec
        lab_rows.append(rec)

    rows = list(lab_rows)
    if t.get("ok") and t.get("kind") in ("graticule", "frame") and t.get("direct"):
        # 图就是按这套坐标画的：图元 (x, y) 即 (东, 北)，不需要任何变换
        rows += [{**p, "north": p["y"], "east": p["x"]} for p in pts]
    elif t.get("ok") and t.get("kind") == "multi":
        # 通过落点验证的图面：**整片**按原位取坐标。
        # 不能再按标注包围盒卡：坐标图上离最近标注 2 km 的点照样是坐标，
        # 实测经十一路 4528 个测量点里 4344 个会被判成「不在覆盖范围」，交出去只剩零头。
        comps = sheet_components(pts, sheet_gap(pts))
        comp_of = {i: ci for ci, idx in enumerate(comps) for i in idx}
        anchored: dict[int, dict] = {}
        for s in t.get("sheets") or []:
            if s.get("anchored") and s.get("groups"):
                anchored[s["sheet"]] = t["groups"][s["groups"][0]]
        for pi, p in enumerate(pts):
            ag = anchored.get(comp_of.get(pi))
            if ag is not None:
                rows.append({**p, "north": p["y"], "east": p["x"],
                             "grp": "原位（落点验证）"})
                continue
            g = _pick_group(t["groups"], p["x"], p["y"])
            if g is None:
                rows.append({**p, "north": None, "east": None, "grp": "?"})
                continue
            e, n = apply_transform(g["transform"], p["x"], p["y"])
            rows.append({**p, "north": n, "east": e, "grp": f"{g['dx']:+.0f},{g['dy']:+.0f}"})
    elif t.get("ok") and t.get("kind") == "points":
        if t.get("direct") and t.get("snapped"):
            # 判定位移不成立、按原位取时，范围和 multi 一样按"片"给，不按标注包围盒卡
            comps = sheet_components(pts, sheet_gap(pts))
            ci = sheet_of_bbox(pts, comps, t.get("bbox") or [0, 0, 0, 0])
            keep = set(comps[ci]) if ci is not None else set(range(len(pts)))
            for i, p in enumerate(pts):
                if i in keep:
                    rows.append({**p, "north": p["y"], "east": p["x"], "grp": "原位"})
                else:
                    rows.append({**p, "north": None, "east": None, "grp": "?"})
        else:
            kb = t.get("bbox") or [0.0, 0.0, 0.0, 0.0]
            for p in pts:
                if _pick_group([{"bbox": kb}], p["x"], p["y"]) is None:
                    rows.append({**p, "north": None, "east": None})
                    continue
                e, n = apply_transform(t, p["x"], p["y"])
                rows.append({**p, "north": n, "east": e})
    else:
        # 换算不出来就不能说"这是坐标"：只把图面坐标原样列出，并标明未换算
        rows += [{**p, "north": None, "east": None} for p in pts]

    # 高程统一走公共实现：z 是不是地面高程，口径与 cad_survey/cad_elevation 一致
    elev = elevation_point_cloud(texts, rules)
    elev_ok = elev.get("kind") == "terrain-points"

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    stem = (args.prefix or path.stem.replace("_detail", "").replace(".detail", "")) + ".coords"

    # ---- CSV
    n_out = min(len(rows), args.limit)
    with open(out_dir / f"{stem}.csv", "w", newline="", encoding="utf-8-sig") as fh:
        w = csv.writer(fh)
        w.writerow(["点号", "来源", "图层", "块名", "图面x", "图面y", "图面z",
                    "北坐标N", "东坐标E", "高程H", "图面分组", "备注"])
        for i, r in enumerate(rows[:n_out], 1):
            note = []
            if r["src"] == "LABEL":
                note.append("图上标注值")
                if r.get("dup_at"):
                    note.append(f"同一坐标在图上有 {len(r['dup_at']) + 1} 处标注")
            elif r.get("grp") in ("原位", "原位（落点验证）"):
                raw = t.get("raw_offset")
                note.append("按原位取：图元坐标即大地坐标"
                            + (f"（拟合出的 {raw:g} 视为标注排版偏移，未采用）" if raw else ""))
            elif r["north"] is None:
                note.append("未能换算：点位不在坐标标注覆盖范围内" if t.get("ok")
                            else "未能换算大地坐标（缺标注）")
            if r.get("z") in (None, 0):
                note.append("无高程")
            w.writerow([f"P{i:05d}", r["src"], r["layer"], r["block"],
                        round(r["x"], 3), round(r["y"], 3),
                        None if r.get("z") in (None, 0) else round(r["z"], 3),
                        None if r["north"] is None else round(r["north"], 3),
                        None if r["east"] is None else round(r["east"], 3),
                        None if (r.get("z") in (None, 0) or not elev_ok) else round(r["z"], 3),
                        r.get("grp") or "", "；".join(note)])

    # ---- 统计与报告
    xs = [r["x"] for r in rows] or [0.0]
    ys = [r["y"] for r in rows] or [0.0]
    zs = [r["z"] for r in rows if r.get("z") not in (None, 0)]
    dup_n = len(rows) - len({(round(r["x"], 2), round(r["y"], 2)) for r in rows})
    md = []
    md.append("# 坐标提取")
    md.append("")
    md.append(f"> 输入：{path.name}")
    n_label = sum(1 for r in rows if r.get("src") == "LABEL")
    n_blank = sum(1 for r in rows if r.get("src") != "LABEL" and r.get("north") is None)
    if n_label:
        md.append(f"> 点表：**{len(rows)} 行 = {len(rows) - n_label} 个点 + {n_label} 条坐标标注**"
                  f"（CSV 输出 {n_out} 个）")
    else:
        md.append(f"> 点表：**{len(rows)} 个点**（CSV 输出 {n_out} 个）")
    if n_blank:
        md.append(f"> 其中 {n_blank} 个点没给坐标：不落在任何有坐标依据的图面上"
                  f"（图签、套图残留，或另一套坐标的图面），留空不猜")
    if rows and n_blank / len(rows) > 0.2:
        md.append(f"> **覆盖不足**：{n_blank}/{len(rows)}（{n_blank / len(rows):.0%}）个点没坐标，"
                  f"这份表不能整张交出去，交付前须说明是哪一片、为什么")
    md.append("")
    md.append("## 一、图属于哪一类")
    md.append("")
    if t.get("ok") and t.get("kind") == "graticule":
        md.append(f"- {t['reason']}")
        if t.get("graticule_spacing_east"):
            md.append(f"  - 格网线间距（东向）：{'、'.join(f'{g:.3f}' for g in t['graticule_spacing_east'])}")
        if t.get("direct"):
            md.append("- 结论：**这是坐标图**——图元 (x, y) 就是 (东, 北)，直接取，不做任何变换")
        else:
            md.append("- 结论：格网标注与图面几何不重合，图面坐标另有平移；本表的 N/E 留空，"
                      "需点位标注或控制点成果才能换算")
    elif t.get("ok") and t.get("kind") == "multi":
        md.append(f"- {t['reason']}")
        md.append("")
        md.append("| 组 | 标注数 | 图面 x 范围 | 图面 y 范围 | 平移量 | 比例 | 旋转 | 落点验证 |")
        md.append("|---|---|---|---|---|---|---|---|")
        for i, g in enumerate(t["groups"], 1):
            b, tr = g["bbox"], g["transform"]
            verify = (f"{g.get('anchor_hits', 0)}/{g['points']} 条标注压下真图元 → **按原位取**"
                      if g.get("anchored") else "无重合，按拟合平移换算")
            md.append(f"| 第 {i} 组 | {g['points']} | {b[0]:.0f}~{b[2]:.0f} | {b[1]:.0f}~{b[3]:.0f} | "
                      f"({tr['tx']:+.1f}, {tr['ty']:+.1f}) | {tr['scale']:.6f} | {tr['rotation_deg']:+.2f}° "
                      f"| {verify} |")
        md.append("")
        if t.get("sheets"):
            md.append("图面分片（按点位之间的空白切开）与覆盖：")
            md.append("")
            md.append("| 片 | 点数 | 落点验证 | 处理 |")
            md.append("|---|---|---|---|")
            for s in t["sheets"]:
                if s.get("anchored"):
                    how = "整片按原位取坐标"
                elif s.get("groups"):
                    how = "只换算标注包围盒内及附近的点，其余留空"
                else:
                    how = "该片没有坐标标注依据 → 全部留空"
                md.append(f"| 第 {s['sheet'] + 1} 片 | {s['points']} | "
                          f"{'通过' if s.get('anchored') else '无'} | {how} |")
            md.append("")
        anch = [f"第 {i} 组" for i, g in enumerate(t["groups"], 1) if g.get("anchored")]
        if anch:
            anchored_text = "、".join(
                f"({g['dx']:+.1f}, {g['dy']:+.1f})" for g in t["groups"] if g.get("anchored")
            )
            md.append(f"- {'、'.join(anch)}标注值的落点上真有图元 → 按原位取（拟合出的 "
                      f"{anchored_text}"
                      f" 是标注文字离点的排版距离，未采用）")
        md.append("- 结论：**不同图面用各自的变换**，CSV 的「图面分组」列写明归属；"
                  "**不要**拿单一偏移去套全部点位。"
                  "「落点验证」指标注值那个位置上真有图元——有，说明这份图面本来就没位移，"
                  "标注文字离点的排版距离（实测 15~37 m）不能当平移用。")
    elif t.get("ok") and t.get("kind") == "frame":
        md.append(f"- {t['reason']}")
        md.append("- 结论：**这是坐标图**——图廓坐标与图框线位置吻合，图元 (x, y) 就是 (东, 北)，直接取")
        if frame.get("hits"):
            md.append("  - 对上的图廓坐标：" + "、".join(
                f"{h['axis']} {h['value']:.0f}（偏差 {h['offset']:.2f}）" for h in frame["hits"][:6]))
    elif t.get("ok"):
        md.append(f"- 用图上 **{t['points']} 个成对坐标标注**拟合：{t['reason']}")
        md.append(f"  - 变换参数：比例 {t['scale']:.6f}、旋转 {t['rotation_deg']:+.4f}°、"
                  f"平移 ({t['tx']:+.3f}, {t['ty']:+.3f})")
        if t.get("direct") and t.get("snapped"):
            raw = t.get("raw_offset") or 0
            md.append(f"- 结论：**按坐标图处理**——图面坐标即大地坐标，点位直接取。"
                      f"要说清的一点：拟合出的平移是 {raw:g}，但标注之间的抖动与它同量级，"
                      f"判为文字排版距离；**如果这张图确实整体平移过**，本表坐标会差 {raw:g}，"
                      f"拿 2~3 个点与实测控制点比对即可确认")
        elif t.get("direct"):
            md.append("- 结论：**这是坐标图**——图面坐标即大地坐标，点位可直接取用")
        else:
            md.append("- 结论：**这是施工/总平图**——图面坐标须按上述变换换算，表里的 N/E 已换算")
    elif not rows:
        md.append("- 图上没有可提取的坐标点：既没有 POINT 实体、也没有高程点/测量点符号块。"
                  "横断图、立面图这类本来就不带点位坐标，属于正常")
    else:
        md.append(f"- **换算不了**：{t.get('reason')}")
        md.append("- 因此 CSV 里北/东两列留空，只给图面坐标。补上 3 个以上成对坐标标注"
                  "（或控制点成果表）才能换算。**不拿「量级差不多」冒充坐标成果。**")
    md.append("")
    md.append("## 二、点从哪来")
    md.append("")
    by_src: dict[str, int] = {}
    by_layer: dict[str, int] = {}
    by_block: dict[str, int] = {}
    for r in rows:
        by_src[r["src"]] = by_src.get(r["src"], 0) + 1
        if r["layer"]:
            by_layer[r["layer"]] = by_layer.get(r["layer"], 0) + 1
        if r["block"]:
            by_block[r["block"]] = by_block.get(r["block"], 0) + 1
    src_cn = {"LABEL": "图上坐标标注（图上写着的 X/Y，本身就是成果）",
              "POINT": "POINT 实体（点本身带 x/y/z）",
              "BLOCK": "高程点/测量点符号块的插入点"}
    for k, v in sorted(by_src.items(), key=lambda kv: -kv[1]):
        md.append(f"- {src_cn.get(k, k)}：**{v} 个**")
    if by_block:
        md.append(f"- 块名：{'、'.join(f'{k}×{v}' for k, v in sorted(by_block.items(), key=lambda kv: -kv[1])[:6])}")
    if by_layer:
        md.append(f"- 图层：{'、'.join(f'{k}×{v}' for k, v in sorted(by_layer.items(), key=lambda kv: -kv[1])[:6])}")
    if isolated:
        md.append(f"- 已剔除块内定义残留点 {isolated} 个（(0,0)、(1.5,0.7) 这种，离实地几万单位）")
    if dup:
        md.append(f"- 已合并同位置重复点 {dup} 个（同一点被 POINT 与符号块各解一次）")
    if lab_dup:
        md.append(f"- 坐标标注里有 {lab_dup} 处是同一坐标的重复标注（图里画了多份平面），已按坐标值去重，"
                  f"CSV 备注写明")
    md.append("- 图层分布见上：挂在 `0` 层或图签类图层上的点多半是块内残留/图例，"
              "正式成果点一般在 `GCD`/`高程`/`ZDH` 这类图层")
    md.append("")
    md.append("## 三、坐标与高程")
    md.append("")
    nes = [(r["north"], r["east"]) for r in rows if r["north"] is not None and r["east"] is not None]
    if nes:
        md.append(f"- 北坐标范围：**{min(n for n, _ in nes):.3f} ~ {max(n for n, _ in nes):.3f}**")
        md.append(f"- 东坐标范围：**{min(e for _, e in nes):.3f} ~ {max(e for _, e in nes):.3f}**")
    coord_warnings = coordinate_warnings(rows)
    for item in coord_warnings:
        md.append(f"- ⚠ {item}")
    md.append(f"- 图面范围：{max(xs) - min(xs):.1f} × {max(ys) - min(ys):.1f} 单位")
    if zs:
        md.append(f"- 高程：**{min(zs):.2f} ~ {max(zs):.2f}**（{len(set(round(z, 2) for z in zs))} 种取值）"
                  + ("" if elev_ok else "——但这批 z 未通过高程校验，CSV 的高程列留空"))
    else:
        md.append("- 高程：图上这些点没有 z，只有平面坐标（放样够用，算土方不够）")
    if dup_n:
        md.append(f"- ⚠ 有 {dup_n} 个点在 CSV 里坐标重复（保留位数四舍五入后相同），核对是否重复布点")
    md.append("")
    md.append("## 四、坐标系")
    md.append("")
    if decl.get("crs"):
        md.append(f"- 图上写明：**「{decl['crs']['text']}」**")
    md.append(f"- 判定：`{crs.get('kind')}`（{crs.get('confidence', 'low')}）— {crs.get('reason', '')}")
    if habit.get("decided"):
        md.append(f"- 轴习惯：{habit.get('habit')}（依据：{habit.get('habit_source')}）")
    elif t.get("ok") and t.get("kind") in ("frame", "graticule") and t.get("direct"):
        md.append("- 轴习惯：图就是按该坐标系画的，CAD 的 x 即东、y 即北（不靠标注字母约定）")
    else:
        md.append("- 轴习惯：未能判定（成对标注不足）；本表按拟合结果换算，不依赖字母约定")
    if crs.get("kind") == "local-named":
        md.append("- **地方独立坐标系**：没有该坐标系的转换参数，就反算不出经纬度，也不能直接套中央子午线。"
                  "坐标能用于本工程内部放样与核对，对外对接须向测绘单位索取转换参数。")
    md.append("")
    md.append("## 五、这份坐标能干什么、不能干什么")
    md.append("")
    md.append("- 能用：放样（图上点位 → 现场）、核界址/红线、对桩位、比对各版本图纸的点位有没有挪")
    md.append("- 不能用：当复测成果（这是图上读的，不是实测）、判点位精度等级、导线平差、跨带换算")
    if not elev_ok:
        md.append("- 缺高程：算土方要的是「设计标高 − 自然地面」，本表的高程列不可用")
    md.append("")
    md.append("*`final_quantity=false`；坐标为图上读取值，精度以图上标注与拟合残差为准，不替代测量成果。*")

    (out_dir / f"{stem}.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    n_conv = sum(1 for r in rows if r.get("north") is not None)
    cover = {"rows": len(rows), "converted": n_conv, "blank": len(rows) - n_conv,
             "ratio": round(n_conv / max(len(rows), 1), 3)}
    (out_dir / f"{stem}.json").write_text(json.dumps({
        "contract": "cad-file-reader/v0", "kind": "coords_extract",
        "input": str(path), "final_quantity": False,
        "points": len(rows), "csv_rows": n_out,
        "coverage": cover,
        "transform": t, "declaration": decl, "crs": crs, "habit": habit,
        "sources": by_src, "layers": by_layer, "blocks": by_block,
        "merged_duplicates": dup, "dropped_isolated": isolated, "elevation_ok": elev_ok,
        "warnings": coord_warnings,
        "bbox_cad": [round(min(xs), 3), round(min(ys), 3), round(max(xs), 3), round(max(ys), 3)],
    }, ensure_ascii=False, indent=1), encoding="utf-8")

    print("\n".join(md))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
