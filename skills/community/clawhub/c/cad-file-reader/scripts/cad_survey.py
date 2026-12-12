#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""cad_survey.py — 测绘要素识读：坐标标注、控制点/水准点、坐标系习惯、坐标与图面几何的对齐。

为什么单独做，而且第一件事是判「X 是北还是东」
----------------------------------------------
测量习惯写 `X=3388970.042 / Y=461276.151`：X 是**北坐标**、Y 是**东坐标**。
而 CAD 里的坐标是 `(x=461276, y=3388970)`——**x 对应东、y 对应北，正好反过来**。
实测某储能总图有 202 条 `X=`/`Y=` 标注，X 值 7 位（3388970）、Y 值 6 位（461276）。
如果把标注的 X 直接当 CAD 的 x 用，整个场地会错 2927 公里。这个错法在套图改图里很常见，
因为画图的人常常把测量坐标直接粘进 CAD 当点位文字，而几何是按 CAD 习惯画的。

能做的与不做的
--------------
做：抽坐标标注、配对成点、判 X/Y 轴习惯与坐标系、抽控制点与水准点线索、
    用坐标点的图面位置反查它与几何是否对得上（同一点附近有没有图元）。
不做：不做导线平差、不给控制点精度、不判定测量成果是否合格。

红线
----
- 只读详情 JSON；坐标一律原样保留，不做单位换算。
- 判定只给候选与依据，坐标系带号仍须设计/测量确认。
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
RULES_PATH = SKILL_DIR / "rules" / "survey.json"

DEFAULT_RULES = {
    # 坐标标注格式比想象的多：`X=3388970.042`、`X 58361.419`、`Y：461276`、`N 3388970`
    # 实测华山土方图用的是 "Y 55572.205"（字母+空格+数值，没有等号）；
    # 只认等号会把整张测绘成果图的坐标标注全部漏掉。
    "coord_pattern": r"^\s*([XYNE])\s*[=＝:：]?\s*(-?\d{1,9}(?:\.\d+)?)\s*(?:m)?\s*$",
    "pair_radius": 3000.0,
    "control_patterns": [
        "控制点", "水准点", "图根点", "导线点", "埋石", "坐标点", "GCP",
        "^(?:BM|K|GCP|TP)\\s*-?\\s*\\d{1,3}$"
    ],
    "station_pattern": r"^[Kk]?\d{1,2}\s*\+\s*\d{3}(?:\.\d+)?$",
    "north_x_ratio_min": 0.7,
    # 测绘成果图在自己图签/说明里写明了坐标系与基准。图上写了就以上面的字为准，
    # 不要用坐标量级去猜——实测两份济南测绘图都写「1993年济南市独立坐标系」，
    # 而东坐标 6 万落在"高斯投影 6 位东坐标"区间里，纯几何判定会误报成国家高斯投影。
    "declaration_patterns": {
        "crs_local": [
            "(?P<name>[\\u4e00-\\u9fff]{2,8}?(?:市|省|区|县)?)独立坐标系",
            "(?P<name>[\\u4e00-\\u9fff]{2,8}?)城市坐标系",
            "(?P<name>[\\u4e00-\\u9fff]{2,8}?)地方坐标系",
            "假定坐标系"
        ],
        "crs_national": [
            "1954\\s*年?\\s*北京坐标系", "1980\\s*年?\\s*西安坐标系",
            "2000\\s*国家大地坐标系", "CGCS\\s*2000", "WGS\\s*[- ]?\\s*84"
        ],
        "datum": [
            "1985\\s*国家高程基准", "1985\\s*黄海高程", "吴淞高程", "1956\\s*黄海高程",
            "假定高程", "珠基高程"
        ],
        "scale": ["1\\s*[:：]\\s*(\\d{2,4})"],
        "contour_interval": ["等高距[为是]?\\s*(\\d+(?:\\.\\d+)?)\\s*(?:米|m)"],
        "map_symbol": ["(\\d{4})\\s*年版图式"]
    },
    "elev_block_patterns": ["^GC", "高程", "GCD", "^BM", "ELEV"],
    "crs": {"easting_offset": 500000.0, "half_width": 350000.0,
            "gk3_zone_range": [25, 45], "gk6_zone_range": [13, 23],
            "local_abs_max": 100000.0},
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
            sys.stderr.write(f"[cad_survey] 规则读取失败，用默认：{exc}\n")
    return rules


def collect_coords(texts: list[dict], rules: dict) -> list[dict]:
    """抽 `X=…` / `Y=…` / `N=…` / `E=…` 标注，按邻近配对成一个点。"""
    pat = re.compile(rules.get("coord_pattern") or DEFAULT_RULES["coord_pattern"])
    raw = []
    for t in texts:
        s = str(t.get("text") or "")
        m = pat.match(s)
        if not m:
            continue
        try:
            v = float(m.group(2))
            x, y = float(t.get("x")), float(t.get("y"))
        except Exception:
            continue
        raw.append({"axis": m.group(1).upper(), "value": v, "x": x, "y": y, "text": s.strip()})
    # 配对：X 与 Y 必须互为最近，而不是"各自找最近"。贪心配对在坐标密集处会连环错配——
    # 实测某总图 202 条标注按贪心配出 101 对，中位差却被拉到 503 m（个别点把邻居的 Y 配走了）。
    rad = float(rules.get("pair_radius", 3000.0))

    def nearest(i: int, axis_filter: str | None = None):
        a = raw[i]
        best, bj = None, None
        for j, b in enumerate(raw):
            if j == i:
                continue
            if axis_filter and b["axis"] != axis_filter:
                continue
            if b["axis"] == a["axis"]:
                continue
            d = math.hypot(a["x"] - b["x"], a["y"] - b["y"])
            if d <= rad and (best is None or d < best):
                best, bj = d, j
        return bj, best

    used = set()
    pts = []
    for i, a in enumerate(raw):
        if i in used:
            continue
        j, d = nearest(i)
        if j is None or j in used:
            continue
        back, _ = nearest(j)
        if back != i:
            continue          # 不是互为最近，跳过（宁可少配对，不要错配对）
        b = raw[j]
        used.update({i, j})
        pair = {a["axis"]: a["value"], b["axis"]: b["value"]}
        pts.append({
            "north": pair.get("X") if "X" in pair else pair.get("N"),
            "east": pair.get("Y") if "Y" in pair else pair.get("E"),
            "axes": sorted(pair.keys()),
            "x": round((a["x"] + b["x"]) / 2, 2),
            "y": round((a["y"] + b["y"]) / 2, 2),
            "gap": round(d, 2),
            "texts": [a["text"], b["text"]],
        })
    return pts


def axis_habit(pts: list[dict], rules: dict) -> dict:
    """判 X/Y 是"北-东"还是"东-北"，两套判据并联。

    判据一（位数）：国家高斯-克吕格投影北坐标 7 位（300~400 万）、东坐标 6 位。
    **但它对地方独立坐标系失效**——实测济南独立坐标系北 5.8 万、东 5.5 万，
    两边都是 5 位，位数判据给不出结论。

    判据二（图面位置对齐，普适）：标注值与它所在图面位置的对应关系。
    测量习惯下 `X↔图面 y`、`Y↔图面 x`；CAD 习惯下 `X↔图面 x`、`Y↔图面 y`。
    哪种方案的偏离小就是哪种——这条不依赖位数，任何坐标系都能用。

    实测，S4 华山土方 8 对坐标：按测量习惯配 (Y→x, X→y) 偏离 2~17 单位，
    按 CAD 习惯配 (X→x, Y→y) 偏离上百上千，判据二直接定性。
    """
    n = len(pts)
    if not n:
        return {"decided": False, "reason": "没有成对的坐标标注"}
    # 判据一：位数
    x_big = 0
    for p in pts:
        nx, ey = p.get("north"), p.get("east")
        if nx is None or ey is None:
            continue
        if abs(nx) >= 1_000_000 and abs(ey) < 1_000_000:
            x_big += 1
    ratio = x_big / n
    by_digits = ratio >= float(rules.get("north_x_ratio_min", 0.7))
    # 判据二：图面位置对齐
    d_meas, d_cad = [], []
    for p in pts:
        nx, ey = p.get("north"), p.get("east")
        if None in (nx, ey) or p.get("x") is None or p.get("y") is None:
            continue
        d_meas.append(abs(ey - p["x"]) + abs(nx - p["y"]))   # 测量习惯：Y→x, X→y
        d_cad.append(abs(nx - p["x"]) + abs(ey - p["y"]))    # CAD 习惯：X→x, Y→y
    res = {"by_digits": by_digits, "digit_ratio": round(ratio, 3), "points": n}
    if d_meas:
        d_meas.sort()
        d_cad.sort()
        m1, m2 = d_meas[len(d_meas) // 2], d_cad[len(d_cad) // 2]
        res["median_offset_measure"] = round(m1, 2)
        res["median_offset_cad"] = round(m2, 2)
        # 只有一种方案明显更贴合（且贴合到"文字就贴在点旁边"的量级）才下结论
        tol = float(rules.get("align_tol", 60.0))
        if m1 <= tol and m1 * 3 <= m2:
            res.update({"decided": True, "habit_source": "图面位置对齐",
                        "habit": "X=北坐标 / Y=东坐标（测量习惯，与 CAD 的 x=东 / y=北 相反）",
                        "reason": (f"按测量习惯配（Y→图面x、X→图面y）中位偏离 {m1:.1f}，"
                                   f"按 CAD 习惯配中位偏离 {m2:.1f}：前者贴合，判为测量习惯")})
            return res
        if m2 <= tol and m2 * 3 <= m1:
            res.update({"decided": False, "habit_source": "图面位置对齐",
                        "habit": "X/Y 与 CAD 的 x/y 同向（标注直接就是 CAD 坐标）",
                        "reason": (f"按 CAD 习惯配中位偏离 {m2:.1f}，按测量习惯配 {m1:.1f}："
                                   f"标注就是 CAD 坐标，不需要换轴")})
            return res
    if by_digits:
        res.update({"decided": True, "habit_source": "坐标位数",
                    "habit": "X=北坐标 / Y=东坐标（测量习惯，与 CAD 的 x=东 / y=北 相反）",
                    "reason": (f"{x_big}/{n} 个点满足「X 值 7 位、Y 值 6 位」——"
                               f"北坐标大、东坐标小，可判为测量习惯写法")})
        return res
    res.update({"decided": False,
                "habit": "未判定",
                "reason": (f"{x_big}/{n} 个点满足「X 值 7 位、Y 值 6 位」（地方独立坐标系下两边位数相同，"
                           f"这条不适用）；图面位置对齐也没给出明确优势"
                           + (f"（测量习惯中位偏离 {res.get('median_offset_measure')}，"
                              f"CAD 习惯 {res.get('median_offset_cad')}）"
                              if res.get("median_offset_measure") is not None else ""))})
    return res


def guess_crs(pts: list[dict], rules: dict, decl: dict | None = None) -> dict:
    c = rules.get("crs") or {}
    vals = [p for p in pts if p.get("east") and p.get("north")]
    # 图上自己写明了坐标系，就以文字为准，并保留几何推断作对照。
    # 实测：济南两份测绘图写「1993年济南市独立坐标系」，东坐标 6 万刚好处在
    # 高斯投影 6 位东坐标区间，纯几何判定会报成"国家 3 度带"，是错误结论。
    drawn = ((decl or {}).get("crs") or {})
    if drawn.get("kind") == "local-named":
        geo = guess_crs(pts, rules, None) if vals else {"kind": "unknown"}
        return {
            "kind": "local-named",
            "confidence": "high",
            "name": drawn.get("name") or "",
            "reason": (f"图上写明「{drawn.get('text')}」——地方独立坐标系，"
                       f"不能按国家高斯投影反算经纬度，坐标须用当地测绘部门的转换参数"),
            "geometric_guess_if_ignored": geo.get("kind"),
            "points": len(vals),
            "note": ("几何量级看起来像" + str(geo.get("kind") or "未知") +
                     "，那是假象：地方独立坐标系常由国家标准坐标平移旋转而来，"
                     "量级会撞上高斯投影区间。以图上文字为准。"),
        }
    if drawn.get("kind") == "national":
        return {"kind": "national-named", "confidence": "high",
                "reason": f"图上写明「{drawn.get('text')}」", "points": len(vals)}
    if not vals:
        return {"kind": "unknown", "reason": "没有可用坐标对，图上也没有坐标系声明"}
    e = sorted(p["east"] for p in vals)
    n = sorted(p["north"] for p in vals)
    me, mn = e[len(e) // 2], n[len(n) // 2]
    off = float(c.get("easting_offset", 500000.0))
    half = float(c.get("half_width", 350000.0))
    res = {"median_east": round(me, 2), "median_north": round(mn, 2), "points": len(vals)}
    # 6 位东坐标（不含带号）是最常见的写法：461256 这种，落在 500000±350000 里
    if abs(me) < 1_000_000 and abs(me - off) <= half:
        lat = mn / 111320.0 if abs(mn) < 1e7 else None
        dlon = None
        if lat is not None:
            dlon = round((me - off) / (111320.0 * max(math.cos(math.radians(lat)), 0.2)), 3)
        res.update({"kind": "gauss-kruger-nozone",
                    "reason": (f"东坐标中位 {me:.1f} 是 6 位、不含带号；偏离 500000 为 "
                               f"{me - off:+.0f} m"
                               + (f"，约 {dlon:+.2f}° 经度" if dlon is not None else "")
                               + "。带号不能从东坐标反推，须向设计/测量确认")})
        res["delta_lon_estimate_deg"] = dlon
        return res
    if abs(me) >= 1_000_000:
        digits = len(str(int(abs(me))))
        zone = int(abs(me) // (10 ** (digits - 2)))
        for label, rng, cm in (("3度带", c.get("gk3_zone_range"), 3), ("6度带", c.get("gk6_zone_range"), 6)):
            lo, hi = (rng or [0, 0])[0], (rng or [0, 0])[1]
            if lo <= zone <= hi:
                res.update({"kind": "gauss-kruger",
                            "zone_guess": zone, "band": label,
                            "central_meridian_guess": (cm * zone if cm == 3 else 6 * zone - 3),
                            "reason": f"东坐标中位 {me:.1f} 前两位为带号 {zone}，符合{label}"})
                return res
        res.update({"kind": "survey-unknown",
                    "reason": f"东坐标 {me:.1f} 含带号但不在常见 3/6 度带区间"})
        return res
    res.update({"kind": "local", "confidence": "low",
                "reason": f"东坐标中位 {me:.1f} 不在高斯投影量级，判为本地坐标"})
    return res


def sheet_declaration(texts: list[dict], rules: dict) -> dict:
    """读图签/说明里"自己写明"的测绘成果声明：坐标系、高程基准、比例尺、等高距、图式。

    为什么必须优先于几何推断：实测两份济南测绘图（舜华路广场方格网、B5 地块 5 米方格网、
    华山 G 地块土石方）都写着「1993年济南市独立坐标系」。地方独立坐标系是把国家坐标
    做过平移/旋转/缩放后的成果，东坐标可能只有 6 万——量级上和高斯投影 6 位东坐标
    长得一模一样，纯几何判定必然误报成国家 3 度带。图上写了就照写，别猜。
    """
    dp = rules.get("declaration_patterns") or {}
    decls = []
    res = {"crs": None, "datum": None, "scale": None,
           "contour_interval": None, "map_symbol": None, "declarations": decls}

    def scan(keys: list[str], kind: str, rxtpl: str):
        for t in texts:
            s = str(t.get("text") or "").strip()
            if not s or len(s) > 60:
                continue
            for rxp in keys:
                m = re.search(rxp, s)
                if not m:
                    continue
                val = None
                for g in (m.groups() or ()):
                    if g:
                        val = g
                        break
                decls.append({"type": kind, "text": s, "value": val,
                              "x": t.get("x"), "y": t.get("y")})
                return s, val
        return None, None

    s, name = scan(dp.get("crs_local") or [], "crs_local", "")
    if s:
        res["crs"] = {"kind": "local-named", "name": (name or "").strip(),
                      "text": s,
                      "note": "地方独立坐标系：由当地测绘部门定义，不能按国家高斯投影反算经纬度"}
    else:
        s, _ = scan(dp.get("crs_national") or [], "crs_national", "")
        if s:
            res["crs"] = {"kind": "national", "text": s}
    s, v = scan(dp.get("datum") or [], "datum", "")
    if s:
        res["datum"] = {"text": s, "name": (v or s).replace(" ", "")}
    # 比例尺：图上常同时有多处（总图 1:500、大样 1:10、图例 1:20）。
    # 实测安置五区总图有 4 处「1:500」和 1 处远处的「1:10」，取第一个就把总图标成 1:10。
    # 按出现次数取众数，并把其余值一并列出，让人自己判断。
    _sc = []
    for t in texts:
        _s = str(t.get("text") or "").strip()
        if not _s or len(_s) > 60:
            continue
        for _rx in (dp.get("scale") or [common_pattern("scale_pattern")]):
            _m = re.search(_rx, _s)
            if not _m:
                continue
            _g = next((g for g in (_m.groups() or ()) if g), None)
            if _g:
                try:
                    _sc.append(int(_g))
                except ValueError:
                    pass
            break
    if _sc:
        _cnt = collections.Counter(_sc)
        _best, _n = _cnt.most_common(1)[0]
        res["scale"] = {"text": f"1:{_best}", "denominator": _best,
                        "appears": _n, "all_values": sorted(_cnt)}
    s, v = scan(dp.get("contour_interval") or [], "contour_interval", "")
    if s and v:
        res["contour_interval"] = {"text": s, "value_m": float(v)}
    s, v = scan(dp.get("map_symbol") or [], "map_symbol", "")
    if s and v:
        res["map_symbol"] = {"text": s, "year": int(v)}
    return res


def elevation_points(texts: list[dict], rules: dict) -> dict:
    """高程点识别：直接调公共实现（三条通道 + 验证 + 曲面自检），不在这里另立口径。

    这里只做两件本专业的事：① 把通道明细翻译成测绘报告的说法；② 报点位疏密（只报典型间距，
    **不猜"是不是方格网"**）。猜格网的两种做法都试过且都不可靠：按固定容差把 x 归列，散点会被
    切成上百列、算出"间距 1.07、等距 99%"的假方格网；按跨度比例放宽容差，散点照样过闸门。
    根本原因是散点的 x 投影天然密集，"成列"不等于"成网"。方格网是 5 m 还是 20 m，图上图名和
    说明里写着（"5米方格网"），从文字读比从点位分布猜可靠得多。

    三条通道各在一份真图上验过：
    - 华山土方：LINE/LWPOLYLINE 全 Z=0，2977 个 POINT 带 z（21.62~32.79）→ 通道①
    - 舜华路方格网：没有 POINT，635 个 GC200 符号块的插入点 z 是 101.46~109.87 → 通道②
    - B5 土石分界：180 个 POINT 在占地户图层、1588 个块插入点带 z（82.91~98.97）；
      图上那 4 个「49.40/49.65」是**图廓坐标的公里写法**（角点 61750/49400 写成 61.75/49.40），
      不是标高——公共实现已按图层把图框数字剔掉，不拿它否决点云 → 通道②+护栏
    """
    cloud = common_elevation_point_cloud(texts or [], rules)
    ch = cloud.get("channels") or {}
    src_cn = {"POINT": "POINT 实体 z", "block": "符号块插入点 z"}
    res: dict = {
        "count": cloud.get("count", 0),
        "sources": [src_cn.get(x, x) for x in (cloud.get("sources") or [])],
        "z_range": cloud.get("z_range"),
        "distinct_z": cloud.get("distinct_z", 0),
        "point_z": {"count": 0},
        "block_text": {"count": 0},
        "points": [],
        "grid": None,
    }
    pz = ch.get("point_z") or {}
    if pz.get("count"):
        res["point_z"] = {"count": pz["count"], "z_range": pz["z_range"],
                          "distinct": pz.get("distinct"), "layers": pz.get("layers")}
    bz = ch.get("insert_z") or {}
    if bz.get("count"):
        res["insert_z"] = {
            "count": bz["count"], "blocks": bz.get("blocks"),
            "block_names": bz.get("block_names") or [],
            "z_range": bz["z_range"], "distinct": bz.get("distinct"),
            "accepted": bz.get("accepted"), "reason": bz.get("reason"),
            "surface": bz.get("surface"),
        }
    bt = ch.get("block_text") or {}
    if bt.get("count"):
        res["block_text"] = {"count": bt["count"], "blocks": bt.get("blocks"),
                             "block_names": bt.get("block_names") or [],
                             "offset_median": bt.get("offset_median"),
                             "offset_max": bt.get("offset_max")}
    elif bt.get("reason"):
        res["block_text"] = {"count": 0, "blocks": bt.get("blocks"),
                             "block_names": bt.get("block_names") or [],
                             "reason": bt["reason"]}
    v = cloud.get("verify") or {}
    if v:
        res["point_z_verify"] = {
            "checked": v.get("count"), "layers": v.get("layers") or [],
            "median_point_z": v.get("median_z"), "median_label": v.get("median_label"),
            "trusted": v.get("trusted"), "basis": v.get("basis"),
            "surface": v.get("surface"), "reason": v.get("reason"),
        }
    if cloud.get("labels_excluded_frame"):
        res["labels_excluded_frame"] = cloud["labels_excluded_frame"]
    if cloud.get("dropped_isolated"):
        res["dropped_isolated"] = cloud["dropped_isolated"]
    if cloud.get("surface"):
        res["surface"] = cloud["surface"]
    pts = [{"x": p[0], "y": p[1], "z": p[2], "src": p[3]} for p in (cloud.get("points") or [])]
    if not pts:
        res["note"] = cloud.get("reason") or "图上没有带高程的点可读"
        return res
    res["points"] = pts[:400]
    if len(pts) >= 9:
        xr = max(p["x"] for p in pts) - min(p["x"] for p in pts)
        yr = max(p["y"] for p in pts) - min(p["y"] for p in pts)
        area = max(xr * yr, 1e-9)
        res["density"] = {"extent": [round(xr, 2), round(yr, 2)],
                          "typical_spacing": round(math.sqrt(area / len(pts)), 2)}
    return res


def control_hits(texts: list[dict], rules: dict) -> list[dict]:
    pats = [re.compile(p) for p in rules.get("control_patterns") or []]
    out = []
    for t in texts:
        s = str(t.get("text") or "").strip()
        for p in pats:
            if p.search(s):
                out.append({"text": s[:60], "x": t.get("x"), "y": t.get("y")})
                break
    return out


def stations(texts: list[dict], rules: dict) -> list[dict]:
    pat = re.compile(rules.get("station_pattern") or DEFAULT_RULES["station_pattern"])
    return [{"text": str(t.get("text") or "").strip(), "x": t.get("x"), "y": t.get("y")}
            for t in texts if pat.match(str(t.get("text") or "").strip())]


def alignment(pts: list[dict], habit: dict, segs: list | None) -> dict:
    """坐标标注能不能用来核对点位：比「标注值范围」与「该范围内的图面几何」是否重合。

    为什么不用「标注值与文字插入点的差」：总图上的坐标常用引线标注——文字甩到图纸
    空白处、用一条线指向点位，插入点离实际点位几百米很正常（实测中位差 503 m）。
    拿它判可用性会把一份好图判死。

    为什么不能拿整份图的包围盒：套改图里常混着别的坐标系的残留（实测某总图的整体
    bbox 是 [-2564795, -2965036, 4309473, 3392440]，那是别的项目的图签），
    并用它比必然 0% 重合。所以先按标注范围扩一圈筛几何，再比。
    """
    vals = [p for p in pts if p.get("east") is not None and p.get("north") is not None]
    if not vals or not segs:
        return {"checked": 0, "reason": "缺少坐标点或几何"}
    es = [p["east"] for p in vals]
    ns = [p["north"] for p in vals]
    # 测量习惯：东→x、北→y；否则按标注字面
    if habit.get("decided"):
        cb = (min(es), min(ns), max(es), max(ns))
    else:
        cb = (min(ns), min(es), max(ns), max(es))
    pad = max((cb[2] - cb[0]) * 0.5, (cb[3] - cb[1]) * 0.5, 100.0)
    win = (cb[0] - pad, cb[1] - pad, cb[2] + pad, cb[3] + pad)
    xs, ys = [], []
    for s in segs:
        if not isinstance(s, (list, tuple)) or len(s) < 4:
            continue
        try:
            x1, y1, x2, y2 = float(s[0]), float(s[1]), float(s[2]), float(s[3])
        except Exception:
            continue
        mx, my = (x1 + x2) / 2, (y1 + y2) / 2
        if win[0] <= mx <= win[2] and win[1] <= my <= win[3]:
            xs += [x1, x2]
            ys += [y1, y2]
    if not xs:
        return {"checked": len(vals), "coord_bbox": [round(v, 2) for v in cb],
                "overlap_ratio": 0.0, "usable": False,
                "reason": "坐标标注范围内一段几何都没有——标注与图面完全脱节"}
    geom_bbox = (min(xs), min(ys), max(xs), max(ys))
    ix = max(0.0, min(cb[2], geom_bbox[2]) - max(cb[0], geom_bbox[0]))
    iy = max(0.0, min(cb[3], geom_bbox[3]) - max(cb[1], geom_bbox[1]))
    # 用「标注范围被几何范围包含的比例」而不是 IoU：几何一定比标注大（图上还有别的
    # 东西），IoU 天然偏低。实测同一份图 IoU 11%，包含比 100%——前者会把好图判死。
    a1 = max((cb[2] - cb[0]) * (cb[3] - cb[1]), 1e-9)
    ratio = round((ix * iy) / a1, 3)
    diffs = []
    for p in vals:
        want_x, want_y = (p["east"], p["north"]) if habit.get("decided") else (p["north"], p["east"])
        diffs.append((abs(p["x"] - want_x), abs(p["y"] - want_y)))
    xs2 = sorted(d[0] for d in diffs)
    ys2 = sorted(d[1] for d in diffs)
    med = (xs2[len(xs2) // 2], ys2[len(ys2) // 2])
    usable = ratio >= 0.5
    return {
        "checked": len(vals),
        "coord_bbox": [round(v, 2) for v in cb],
        "geometry_bbox": [round(v, 2) for v in geom_bbox],
        "containment": ratio,
        "label_offset_median": [round(med[0], 2), round(med[1], 2)],
        "usable": usable,
        "reason": (f"标注值换算后范围 {[round(v, 1) for v in cb]}，同范围内图面几何 "
                   f"{[round(v, 1) for v in geom_bbox]}，标注范围被包含 {ratio:.0%}"
                   + ("；图就是按这套坐标画的，任何一点的 CAD 坐标都能换成大地坐标"
                      if usable else "；两者不重合，标注与图面不是同一套坐标，不能反查")),
    }


def build_md(res: dict) -> str:
    L = ["# 测绘要素识读", ""]
    L.append(f"> 输入：{res['input']}")
    L.append("")
    d = res.get("declaration") or {}
    L.append("## 一、图上写明的测绘成果（最可信，优先于几何推断）")
    L.append("")
    if d.get("declarations"):
        L.append("| 项 | 内容 |")
        L.append("|---|---|")
        cn = {"crs_local": "坐标系（地方独立）", "crs_national": "坐标系（国家）",
              "datum": "高程基准", "scale": "比例尺", "contour_interval": "等高距",
              "map_symbol": "图式"}
        for dc in d["declarations"]:
            L.append(f"| {cn.get(dc['type'], dc['type'])} | 「{dc['text']}」 |")
        L.append("")
        if (d.get("crs") or {}).get("kind") == "local-named":
            L.append("> 地方独立坐标系不是国家高斯投影：它由当地测绘部门定义（常由国家坐标平移/旋转后得到），"
                     "**不能反算经纬度，也不能套用中央子午线**。坐标只有在拿到该坐标系的转换参数后才能与外部系统对接。")
            if (res.get("crs") or {}).get("geometric_guess_if_ignored"):
                L.append(f"> 如果忽略这行字、只按坐标量级猜，会误判成 `{res['crs']['geometric_guess_if_ignored']}`。")
    else:
        L.append("- 图上没有坐标系/高程基准/比例尺的成句声明（这类说明常在图签栏或首页说明里）")
    L.append("")
    L.append("## 二、坐标标注")
    L.append("")
    pts = res["coords"]
    if not pts:
        L.append("- 没有成对的 `X=… / Y=…` 坐标标注。总图常把控制点坐标写在测绘报告里而不是图上。")
    else:
        L.append(f"- 成对坐标点 **{len(pts)}** 个")
        L.append(f"- 北坐标范围 {res['north_range'][0]:.3f} ~ {res['north_range'][1]:.3f}")
        L.append(f"- 东坐标范围 {res['east_range'][0]:.3f} ~ {res['east_range'][1]:.3f}")
        L.append("")
        L.append("| # | 北坐标 | 东坐标 | 图面 x | 图面 y |")
        L.append("|---|---|---|---|---|")
        for i, p in enumerate(pts[:12], 1):
            L.append(f"| {i} | {p['north']} | {p['east']} | {p['x']} | {p['y']} |")
        if len(pts) > 12:
            L.append(f"| … | 共 {len(pts)} 个，完整清单见 CSV | | | |")
    L.append("")
    L.append("## 三、X/Y 轴习惯（最容易错的一步）")
    L.append("")
    ah = res["axis_habit"]
    if ah.get("decided"):
        L.append(f"- **{ah['habit']}**")
        L.append(f"- 依据：{ah['reason']}")
        L.append("")
        L.append("> 直接把标注里的 X 当 CAD 的 x 用，场地会整体偏到另一个半球。"
                 "反过来，拿 CAD 的 y 去对标注的 Y 也是错的。两者必须换轴。")
    else:
        L.append(f"- 未判定：{ah.get('reason', '')}")
    L.append("")
    al = res.get("alignment") or {}
    if al.get("checked"):
        L.append(f"- 标注范围与图面范围：**{al['reason']}**")
        lo = al.get("label_offset_median")
        if lo:
            L.append(f"- 文字插入点相对标注值的中位偏离 {lo[0]:.1f} / "
                     f"{lo[1]:.1f}（有引线标注时这个数会很大，不影响上面的判断）")
        if al.get("usable"):
            L.append("- 结论：这批坐标标注**可用来核对点位**（把图上任意一点的 CAD 坐标换成大地坐标）")
        elif al.get("checked"):
            L.append("- 结论：这批坐标标注**不能用来核对点位**")
        L.append("")
    L.append("## 四、坐标系")
    L.append("")
    c = res["crs"]
    L.append(f"- `{c.get('kind')}`：{c.get('reason', '')}")
    if c.get("central_meridian_guess"):
        L.append(f"- 带号 {c.get('zone_guess')} / {c.get('band')}，中央子午线 **{c['central_meridian_guess']}°**（推算，须确认）")
    if c.get("geometric_guess_if_ignored"):
        L.append(f"- 若只按几何量级猜会得到 `{c['geometric_guess_if_ignored']}`（**不可采信**，见第一节）")
    L.append("")
    L.append("## 五、高程点（地形数据的实体）")
    L.append("")
    ev = res.get("elevation_points") or {}
    if ev.get("count"):
        L.append(f"- 高程点 **{ev['count']} 个**，来源：{' + '.join(ev['sources'])}")
        L.append(f"- 高程 {ev['z_range'][0]:.2f} ~ {ev['z_range'][1]:.2f} m"
                 f"（高差 {ev['z_range'][1] - ev['z_range'][0]:.2f} m），{ev['distinct_z']} 种取值")
        b = ev.get("point_z") or {}
        if b.get("count"):
            L.append(f"  - POINT 实体的 z：{b['count']} 个（{b['z_range'][0]:.2f}~{b['z_range'][1]:.2f}）"
                     + (f"，图层 {'、'.join(b.get('layers') or [])}" if b.get("layers") else ""))
        iz = ev.get("insert_z") or {}
        if iz.get("count"):
            L.append(f"  - 高程点符号块（{'、'.join(iz.get('block_names') or [])}）的插入点 z："
                     f"{iz['count']}/{iz.get('blocks')} 个块带 z（{iz['z_range'][0]:.2f}~{iz['z_range'][1]:.2f}，"
                     f"{iz.get('distinct')} 种取值）——{'采信' if iz.get('accepted') else '不采信'}")
        bt = ev.get("block_text") or {}
        if bt.get("count"):
            L.append(f"  - 高程点符号块 + 注记：{bt['count']} 对，块名 {'、'.join(bt['block_names'])}，"
                     f"注记到块心的中位距离 {bt['offset_median']}（最大 {bt['offset_max']}）")
        dn = ev.get("density")
        if dn:
            L.append(f"  - 点位铺满 {dn['extent'][0]:.1f} × {dn['extent'][1]:.1f}，"
                     f"平均每点控制 {dn['typical_spacing']:.2f} 单位（典型点间距）")
            L.append("  - 是散点地形还是方格网测量，以图名/说明为准（本工具不从点位分布猜）")
        L.append("")
        L.append("> 高程点是能被土方计算直接使用的原始地形。但它只是**自然地面**，"
                 "算挖填还需要设计标高（场平图/竖向设计），两者相减才是土方量。")
    else:
        L.append("- 没有可用的高程点")
        bt = ev.get("block_text") or {}
        if bt.get("reason"):
            L.append(f"  - {bt['reason']}")
        vv = ev.get("point_z_verify") or {}
        if vv.get("reason"):
            L.append(f"  - {vv['reason']}")
        if ev.get("note"):
            L.append(f"  - {ev['note']}")
    if ev.get("labels_excluded_frame"):
        L.append("")
        L.append(f"> 另有 {ev['labels_excluded_frame']} 个数字落在图框/图廓图层上，是**图廓角点坐标的公里写法**"
                 f"（例如角点 61750 / 49400 写成「61.75」「49.40」），看着像标高但不是，已排除在注记之外。"
                 f"拿它当高程去否决点云，会把整片地形判成「没有」——这是在真图上踩过的坑。")
    L.append("")
    L.append("## 六、控制点 / 水准点 / 桩号")
    L.append("")
    ch = res["controls"]
    if ch:
        for h in ch[:10]:
            L.append(f"- 「{h['text']}」")
    else:
        L.append("- 没找到控制点/水准点/图根点/埋石 的文字标注")
    if res["stations"]:
        L.append(f"- 桩号标注 {len(res['stations'])} 个：{'、'.join(s['text'] for s in res['stations'][:8])}")
    L.append("")
    L.append("## 七、结论")
    L.append("")
    for n in res["verdict"]:
        L.append(f"- {n}")
    L.append("")
    L.append("*`final_quantity=false`；不做导线平差、不给控制点精度、不判测量成果是否合格。*")
    return "\n".join(L)


def main() -> int:
    ap = argparse.ArgumentParser(description="测绘要素识读：坐标标注、轴习惯、坐标系、控制点")
    ap.add_argument("detail_json", help="cad_scan --with-mtext --with-insert --with-points 的详情 JSON")
    ap.add_argument("--out-dir", default=".", help="输出目录")
    ap.add_argument("--prefix", default="", help="输出文件名前缀")
    args = ap.parse_args()

    path = Path(args.detail_json)
    if not path.is_file():
        raise SystemExit(f"[cad_survey] 找不到详情 JSON：{path}")
    detail = json.loads(path.read_text(encoding="utf-8"))
    texts = detail.get("text_records") or []
    if not texts:
        raise SystemExit("[cad_survey] 详情 JSON 里没有 text_records；请用 --with-mtext 重扫")
    rules = load_rules()

    coords = collect_coords(texts, rules)
    habit = axis_habit(coords, rules)
    all_segs = [s for ss in (detail.get("geometry_segments") or []) for s in (ss or [])]
    align = alignment(coords, habit, all_segs)
    decl = sheet_declaration(texts, rules)
    crs = guess_crs(coords, rules, decl)
    controls = control_hits(texts, rules)
    st = stations(texts, rules)
    elev = elevation_points(texts, rules)
    # 「土石分界」「岩面」这类字眼决定这批标高是什么地面：分界面不是自然地面。
    interface_hits = []
    for t in texts:
        s_ = str(t.get("text") or "")
        if re.search(r"土石分界|土岩分界|岩面|持力层|中风化|强风化", s_):
            interface_hits.append(s_.strip()[:90])

    north_range = east_range = None
    if coords:
        ns = [p["north"] for p in coords if p.get("north") is not None]
        es = [p["east"] for p in coords if p.get("east") is not None]
        if ns:
            north_range = [min(ns), max(ns)]
        if es:
            east_range = [min(es), max(es)]

    verdict = []
    if decl.get("crs"):
        verdict.append(f"图上写明坐标系「{decl['crs']['text']}」——这是最可信的一条，优先于任何几何推断")
    if decl.get("datum"):
        verdict.append(f"高程基准「{decl['datum']['text']}」"
                       + (f"，等高距 {decl['contour_interval']['value_m']:g} m"
                          if decl.get("contour_interval") else ""))
    if decl.get("scale"):
        verdict.append(f"成图比例尺 1:{decl['scale']['denominator']}"
                       "（量距/取坐标时按此换算，不要按 1:100 假设）")
    if elev.get("count"):
        src = " + ".join(elev["sources"])
        if interface_hits:
            # B5 地块那张图的实物教训：1588 个格网点采的全是「土石分界面」标高，
            # 当成自然地面用，挖填量会错一个量级。
            verdict.append(f"识别到高程点 {elev['count']} 个（来源：{src}），"
                           f"高程 {elev['z_range'][0]:.2f}~{elev['z_range'][1]:.2f}、"
                           f"{elev['distinct_z']} 种取值；但图上写明这是"
                           f"「{interface_hits[0]}」——是**土石分界面**高程，不是自然地面")
        else:
            verdict.append(f"识别到高程点 {elev['count']} 个（来源：{src}），"
                           f"高程 {elev['z_range'][0]:.2f}~{elev['z_range'][1]:.2f}、"
                           f"{elev['distinct_z']} 种取值——这是可以被土方计算直接使用的原始地形")
    elif decl.get("crs") or decl.get("datum"):
        verdict.append("图上写了测绘声明但没有高程点：可能是文字说明页，"
                       "地形数据在配套的 .dat/成果表里")
    if coords:
        verdict.append(f"图上有 {len(coords)} 个成对坐标标注，可用于坐标复核（对图面点位与标注值）")
        if habit.get("decided"):
            verdict.append("坐标按测量习惯书写（X=北、Y=东），做自动化比对时必须与 CAD 的 x/y 换轴")
        if crs.get("kind") in ("gauss-kruger-nozone", "gauss-kruger"):
            verdict.append("东坐标未含带号：中央子午线须向设计或测量单位确认，否则绝对位置会偏一个带宽")
    elif not (decl.get("crs") or elev.get("count")):
        verdict.append("图上没有成对坐标标注：坐标复核做不了，需要测绘成果表或控制点成果")
    if not controls:
        verdict.append("图上没有控制点/水准点成果：这不是缺陷（成果一般在测绘报告里），"
                       "但意味着无法从这张图反推测量精度")
    if st:
        verdict.append(f"有 {len(st)} 个桩号标注，可用来对道路/管线的里程")

    res = {"contract": "cad-file-reader/v0", "kind": "survey_read",
           "input": str(path), "final_quantity": False,
           "coords": coords, "axis_habit": habit, "crs": crs,
           "declaration": decl, "elevation_points": elev,
           "controls": controls, "stations": st,
           "north_range": north_range, "east_range": east_range, "alignment": align,
           "verdict": verdict}

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    stem = (args.prefix or path.stem.replace("_detail", "").replace(".detail", "")) + ".survey"
    (out_dir / f"{stem}.json").write_text(json.dumps(res, ensure_ascii=False, indent=1),
                                          encoding="utf-8")
    (out_dir / f"{stem}.md").write_text(build_md(res), encoding="utf-8")
    with open(out_dir / f"{stem}.csv", "w", newline="", encoding="utf-8-sig") as fh:
        w = csv.writer(fh)
        w.writerow(["序号", "北坐标", "东坐标", "图面x", "图面y", "轴习惯", "坐标系"])
        for i, p in enumerate(coords, 1):
            w.writerow([i, p.get("north"), p.get("east"), p["x"], p["y"],
                        habit.get("habit", ""), crs.get("kind", "")])
    print(build_md(res))
    print(f"\n已写出 {out_dir}/{stem}.md / .json / .csv", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
