#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""cad_construction_joint.py — 施工段划分依据盘点：图上画了后浇带/伸缩缝/沉降缝/施工缝吗，在哪、几条。

边界
----
本脚本只陈述「图上画出了哪些可切分的位置」，**不判该分几段**。分几段取决于进度要求、
班组配置、流水节拍，那是施工组织设计的事。同一张图，赶工期分 3 段、常规分 2 段，
两个答案都对，所以不替用户选。

为什么需要这个
--------------
工期计划排的是流水，而流水的空间单位就是施工段。没有施工段数据，只能按「整层」排：
一层 500 m²，支模 5 天 + 绑筋 4 天 + 浇筑 1 天串行，20 层要 200 天；切成 3 段错峰
能压到 130 天左右。所以工期 skill 一定会要这份数据，而它自己不会读图。

施工段通常怎么分（用户口径）
----------------------------
- 地下室 / 车库：按**后浇带**（本机 108 个文件有后浇带图层，全部是车库或地库结构图）
- 地上结构：按**楼层**、**伸缩缝**
- 具体分几段由用户按实际情况选，本脚本给三种依据各自的图面事实

词表来自实测，不是编的
----------------------
本机 2279 个 DWG 的图层名全量扫过（cad-out/layer-scan/layers_all.jsonl）：
- 「后浇带」145 处 / 108 个文件，写法高度收敛：S-后浇带(51)、后浇带(29)、
  块内嵌套 S-后浇带(8)、PC-板-后浇带-轮廓线/填充(各 8)、沉降后浇带(3)、温度后浇带(3)
- 「伸缩缝」只有 3 处，**全是「暖通- 采暖-伸缩缝」，是管道补偿器不是结构缝** ——
  所以必须靠 exclude 挡掉机电专业，否则会把风管缝当成结构分段
- 「施工缝」0 处 —— 绝大多数院不画线，只在结构说明里写「施工缝留设于…」。
  查不到不等于图上没有，报告里必须写清这个区别。

三个必须防的坑
--------------
1. **多平面混排**：图审版 DWG 常把几个地块的平面并排画在一张图里。实测 G-板图
   后浇带包络 195 × 275 m，一维投影出 27 个 Y 位置——那是 4 个平面各自的带子叠在一起，
   直接报「可切 28 段」就是错的。包络超限或位置数超限时只报存在性，不报分段数。
2. **一条带画两层**：PC 板后浇带同时有「-轮廓线」和「-填充」，会把总长算成两倍。
   填充段（HATCH 类）单独计数，不进总长。
3. **机电冒充**：见上，exclude 表按专业名过滤。

红线
----
- 只读；不划分施工段、不排进度、不出工程量。
- 图上没有就写「图上未画」，并说明「未画 ≠ 现场没有」。
"""
from __future__ import annotations

import argparse
import collections
import csv
import json
import math
import sys
from pathlib import Path

try:  # 脚本目录不在 sys.path 时（被当独立引导模块导入）退化为直接写 stderr
    from cad_common import swallow  # noqa: F401
except ImportError:  # pragma: no cover
    def swallow(where, exc):  # type: ignore[misc]
        import sys as _sys
        _sys.stderr.write(f"[降级] {where}：{type(exc).__name__}\n")


HERE = Path(__file__).resolve().parent


def _load_rules() -> dict:
    p = HERE.parent / "rules" / "construction_joint.json"
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except Exception:
        return {}


def norm_layer(name: str | None) -> tuple[str, bool]:
    """图层名归一。块内嵌套层形如 `S-CK-HJD$0$S-后浇带`，返回 (末段, 是否块内)。"""
    if not name:
        return "", False
    s = str(name)
    if "$0$" in s:
        return s.split("$0$")[-1], True
    return s, False


def match_basis(tail: str, bases: list[dict]) -> tuple[str, str] | None:
    """返回 (basis_key, subtype_label)。命中多个时取关键字最长的那个。"""
    best = None
    for b in bases:
        for kw in b.get("layer_keywords") or []:
            if kw and kw in tail:
                if best is None or len(kw) > best[2]:
                    sub = ""
                    for sname, skw in (b.get("subtypes") or {}).items():
                        if skw in tail:
                            sub = sname
                            break
                    best = (b["key"], sub, len(kw))
    return (best[0], best[1]) if best else None


def excluded(tail: str, bases: list[dict], key: str) -> str | None:
    for b in bases:
        if b["key"] == key:
            for ex in b.get("exclude") or []:
                if ex in tail:
                    return ex
    return None


def classify_dir(seg, tol: float) -> str:
    dx = seg[2] - seg[0]
    dy = seg[3] - seg[1]
    if dx == 0 and dy == 0:
        return "degenerate"
    a = math.degrees(math.atan2(dy, dx)) % 180.0
    if a < tol or a > 180 - tol:
        return "horizontal"
    if 90 - tol <= a <= 90 + tol:
        return "vertical"
    return "oblique"


def cluster_1d(vals: list[float], tol: float) -> list[list[float]]:
    if not vals:
        return []
    vs = sorted(vals)
    out: list[list[float]] = [[vs[0]]]
    for v in vs[1:]:
        if v - out[-1][-1] <= tol:
            out[-1].append(v)
        else:
            out.append([v])
    return out


def guess_unit_len(segs: list, cfg: dict) -> float:
    """返回 1 mm 对应的绘图单位数：mm 图返回 1.0，m 图返回 0.001。"""
    lens = [math.hypot(s[2] - s[0], s[3] - s[1]) for s in segs]
    lens = [x for x in lens if x > 0]
    if not lens:
        return 1.0
    lens.sort()
    med = lens[len(lens) // 2]
    return 0.001 if med < 50 else 1.0


def analyse_basis(rows: list[dict], cfg: dict) -> dict:
    """rows: [{seg, layer, subtype, filled}] —— 返回该依据的几何事实。"""
    gcfg = cfg.get("geometry") or {}
    min_len = float(gcfg.get("min_segment_mm", 200.0))
    tol = float(gcfg.get("orientation_tol_deg", 15.0))
    merge_tol = float(gcfg.get("parallel_merge_tol_mm", 3000.0))
    min_spacing = float(gcfg.get("min_split_spacing_mm", 5000.0))
    env_max = float(gcfg.get("multi_plan_envelope_m", 200.0))
    max_pos = int(gcfg.get("max_split_positions", 15))

    segs_all = [r["seg"] for r in rows]
    if not segs_all:
        return {"found": False}
    scale = guess_unit_len(segs_all, cfg)
    to_m = scale / 1000.0 if scale == 1.0 else 1.0

    solid = [r for r in rows if not r.get("filled")]
    used = [r for r in solid
            if math.hypot(r["seg"][2] - r["seg"][0], r["seg"][3] - r["seg"][1]) * to_m * 1000.0 >= min_len]
    if not used:
        used = solid or rows

    xs = [p for r in used for p in (r["seg"][0], r["seg"][2])]
    ys = [p for r in used for p in (r["seg"][1], r["seg"][3])]
    if not xs:
        return {"found": False}

    env_w = (max(xs) - min(xs)) * to_m
    env_h = (max(ys) - min(ys)) * to_m
    total_len = sum(math.hypot(r["seg"][2] - r["seg"][0], r["seg"][3] - r["seg"][1]) for r in used) * to_m

    orient = collections.Counter(classify_dir(r["seg"], tol) for r in used)
    h_rows = [r for r in used if classify_dir(r["seg"], tol) == "horizontal"]
    v_rows = [r for r in used if classify_dir(r["seg"], tol) == "vertical"]

    def positions(rs, axis):
        """按垂直方向位置聚类，返回 [(位置m, 该簇带长m, 段数)]。"""
        if not rs:
            return []
        items = []
        for r in rs:
            c = (r["seg"][axis] + r["seg"][axis + 2]) / 2.0 * to_m
            ln = math.hypot(r["seg"][2] - r["seg"][0], r["seg"][3] - r["seg"][1]) * to_m
            items.append((c, ln))
        items.sort()
        groups = [[items[0]]]
        for c, ln in items[1:]:
            if c - groups[-1][-1][0] <= merge_tol * to_m:
                groups[-1].append((c, ln))
            else:
                groups.append([(c, ln)])
        out = []
        for g in groups:
            w = sum(x[1] for x in g) or 1.0
            pos = sum(x[0] * x[1] for x in g) / w
            out.append((pos, sum(x[1] for x in g), len(g)))
        merged, keep = [], []
        for p, ln, cnt in out:
            if merged and p - merged[-1] < min_spacing * to_m:
                continue
            merged.append(p)
            keep.append((p, ln, cnt))
        return keep

    pos_y = positions(h_rows, 1)
    pos_x = positions(v_rows, 0)
    gap_y = [round(pos_y[i + 1][0] - pos_y[i][0], 2) for i in range(len(pos_y) - 1)]
    gap_x = [round(pos_x[i + 1][0] - pos_x[i][0], 2) for i in range(len(pos_x) - 1)]

    def pack(items, gaps):
        return {
            "positions_m": [round(i[0], 2) for i in items],
            "lengths_m": [round(i[1], 1) for i in items],
            "segment_counts": [i[2] for i in items],
            "spacings_m": gaps,
        }

    local_hints = []
    for axis_lbl, items in (("横向", pos_y), ("纵向", pos_x)):
        if len(items) == 1 and items[0][1] < 15.0:
            local_hints.append(
                f"{axis_lbl}只找到 1 处、带长仅 {items[0][1]:.1f} m —— 更像局部后浇带，"
                "难以贯穿整个平面，不足以据此划分施工段"
            )
    if not pos_y and not pos_x:
        local_hints.append("没有可用的平行带，图上这部分后浇带多为散段或标注线，不能作为切分依据")

    multi = False
    reasons = []
    if env_w > env_max or env_h > env_max:
        multi = True
        reasons.append(f"空间包络 {env_w:.0f} × {env_h:.0f} m 超出单平面 {env_max:.0f} m 上限，"
                       "疑似同图并排多个平面")
    if len(pos_y) > max_pos or len(pos_x) > max_pos:
        multi = True
        reasons.append(f"切分位置数过多（Y {len(pos_y)} / X {len(pos_x)}，上限 {max_pos}），"
                       "多个平面的带子投影叠加在一起")

    layers = collections.Counter(r["layer"] for r in rows)
    subs = collections.Counter(r["subtype"] for r in rows if r.get("subtype"))
    filled = sum(1 for r in rows if r.get("filled"))

    return {
        "found": True,
        "layers": [{"name": k, "segments": v} for k, v in layers.most_common()],
        "subtypes": dict(subs),
        "segment_count": len(used),
        "filled_count": filled,
        "total_length_m": round(total_len, 1),
        "envelope_m": [round(env_w, 1), round(env_h, 1)],
        "orientation": dict(orient),
        "split": {
            "across_y": pack(pos_y, gap_y),
            "across_x": pack(pos_x, gap_x),
        },
        "local_hints": local_hints,
        "multi_plan": multi,
        "multi_plan_reason": "；".join(reasons),
        "multi_plan_reasons": reasons,
    }


def collect(detail: dict, cfg: dict) -> tuple[dict, list[str]]:
    notes: list[str] = []
    segs_groups = detail.get("geometry_segments") or []
    lays_groups = detail.get("geometry_layers") or []
    if not segs_groups or not lays_groups:
        return {"bases": [], "floors": None}, [
            "详情 JSON 里没有几何图层信息：需带 --with-geom --with-geom-layer 重新扫描"
        ]

    segs = segs_groups[0] if segs_groups else []
    lays = lays_groups[0] if lays_groups else []
    bases = cfg.get("bases") or []
    buckets: dict[str, list[dict]] = collections.defaultdict(list)
    blocked = collections.Counter()
    nested_hits = 0

    empty = sum(1 for l in lays if not str(l or "").strip())
    coverage = 1.0 - (empty / len(lays)) if lays else 0.0
    if coverage < 0.7:
        notes.append(
            f"几何图层名只覆盖 {coverage:.0%}（{empty}/{len(lays)} 段没有图层名）——"
            "这种图上按图层做识别不可靠。下面的「未识别到」只能理解为「没读到」，"
            "不等于图上没画。建议先确认 DWG 能否正常转 DXF（换 ODA 或另存低版本）。"
        )

    for i, seg in enumerate(segs):
        raw = lays[i] if i < len(lays) else None
        tail, nested = norm_layer(raw)
        if not tail:
            continue
        m = match_basis(tail, bases)
        if not m:
            continue
        key, sub = m
        ex = excluded(tail, bases, key)
        if ex:
            blocked[f"{tail}（排除词：{ex}）"] += 1
            continue
        if nested:
            nested_hits += 1
        buckets[key].append({
            "seg": seg,
            "layer": tail,
            "subtype": sub,
            "filled": ("填充" in tail) or ("HATCH" in tail.upper()),
        })

    for k, v in blocked.items():
        notes.append(f"已排除机电专业的同名图层：{k} —— 管道伸缩缝不是结构缝")

    result = []
    for b in bases:
        rows = buckets.get(b["key"]) or []
        a = analyse_basis(rows, cfg) if rows else {"found": False}
        a["key"] = b["key"]
        a["label"] = b["label"]
        a["note"] = b.get("note", "")
        result.append(a)

    if nested_hits:
        notes.append(f"{nested_hits} 段来自块定义内部的图层（名带 $0$），已计入；"
                     "若块被多次插入，同一条带可能出现多份")
    for b in result:
        if b.get("filled_count"):
            notes.append(f"{b['label']}：{b['filled_count']} 段属于填充层（-填充/HATCH），只计数不计长度，"
                         "避免与轮廓线重复")
        if b.get("multi_plan"):
            notes.append(f"{b['label']}：{b['multi_plan_reason']} —— 本图只报位置、不给分段数")

    floors = None
    elev = detail.get("_elevation")
    if elev:
        floors = elev

    return {"bases": result, "floors": floors, "layer_coverage": round(coverage, 3),
            "reliable": coverage >= 0.7}, notes


def extract_floors(elev) -> list[tuple[str, float | None]] | None:
    """从楼层表里宽松提取 (名称, 标高m)。认不出的结构返回 None，不硬猜。"""
    if not isinstance(elev, (dict, list)):
        return None
    arr = elev.get("floors") if isinstance(elev, dict) else elev
    if not isinstance(arr, list):
        return None
    out: list[tuple[str, float | None]] = []
    for it in arr:
        if not isinstance(it, dict):
            continue
        name = it.get("name") or it.get("floor") or it.get("label") or it.get("sheet") or ""
        z = None
        for k in ("elev_m", "elev", "z", "height_m", "height"):
            if isinstance(it.get(k), (int, float)):
                z = float(it[k])
                break
        if name or z is not None:
            out.append((str(name), z))
    return out or None


def render_md(res: dict, cfg: dict, src: str) -> str:
    L = ["# 施工段划分依据盘点", ""]
    disc = (cfg.get("wording") or {}).get("disclaimer", "")
    if disc:
        L += [f"> {disc}", ""]
    L += [f"> 源：`{Path(src).name}`", ""]
    reliable = res.get("reliable", True)
    if not reliable:
        L += [f"> ⚠ **本次结果不可靠**：几何图层名只覆盖 {res.get('layer_coverage', 0):.0%}。"
              "下面的「未识别到」应读作「没读到」，不是「图上没画」。", ""]

    any_found = False
    for b in res["bases"]:
        L.append(f"## {b['label']}")
        L.append("")
        if not b.get("found"):
            head = "未识别到（图层名缺失，不能断定图上没有）" if not reliable else "图上未画"
            L += [f"{head}：图层名含「{b['label']}」相关词、且有实体的段为 0。", ""]
            if b.get("note"):
                L += [f"*{b['note']}*", ""]
            continue
        any_found = True
        ly = "、".join(f"`{x['name']}`({x['segments']})" for x in b["layers"][:6])
        L.append(f"- 图层：{ly}")
        fill_note = f"（填充段 {b['filled_count']} 段另计，不进总长）" if b.get("filled_count") else ""
        L.append(f"- 有效线段：{b['segment_count']} 段，总长 {b['total_length_m']:.1f} m{fill_note}")
        o = b["orientation"]
        L.append(f"- 走向：水平 {o.get('horizontal', 0)} / 竖直 {o.get('vertical', 0)}"
                 f" / 斜向 {o.get('oblique', 0)}")
        L.append(f"- 空间包络：{b['envelope_m'][0]:.0f} × {b['envelope_m'][1]:.0f} m")
        if b.get("subtypes"):
            L.append("- 细分：" + "、".join(f"{k} {v} 段" for k, v in b["subtypes"].items()))
        L.append("")

        py = b["split"]["across_y"]
        px = b["split"]["across_x"]
        if b.get("multi_plan"):
            L.append(f"**可切分位置**：水平 {len(py['positions_m'])} 处 / 竖直 {len(px['positions_m'])} 处——"
                     "但**本图不给出位置明细**。")
            L.append("")
            for r in b.get("multi_plan_reasons") or [b.get("multi_plan_reason", "")]:
                if r:
                    L.append(f"- ⚠ {r}")
            L.append("")
            L.append("位置数是多个平面叠加的结果，按此分段会错。需要分段参考时，请按单张平面图分别提供。")
        else:
            L.append("| 切法 | 各处位置 (m) | 该处带长 (m) | 相邻间距 (m) |")
            L.append("|---|---|---|---|")
            shown = False
            for lbl, pk in (("横切（沿 Y）", py), ("纵切（沿 X）", px)):
                ps, lns, sps = pk["positions_m"], pk["lengths_m"], pk["spacings_m"]
                if not ps:
                    continue
                shown = True

                def fmt(vals, lim=8):
                    s = "、".join(f"{v:.1f}" for v in vals[:lim])
                    return s + (" …" if len(vals) > lim else "")
                L.append(f"| {lbl} | {len(ps)} 处：{fmt(ps)} | {fmt(lns)} | "
                         f"{fmt(sps) if sps else '—'} |")
            if not shown:
                L.append("| — | 未找到可用的平行带 | — | — |")
            L.append("")
            for h in b.get("local_hints") or []:
                L.append(f"- ⚠ {h}")
            if b.get("local_hints"):
                L.append("")
        if b.get("note"):
            L += [f"*{b['note']}*", ""]

    L.append("## 楼层")
    L.append("")
    f = res.get("floors")
    if f:
        fl = extract_floors(f)
        if fl:
            zs = [(n, z) for n, z in fl if z is not None]
            src_tag = {"auto": "（本图层高表自动提取）",
                       "given": "（`--elevation` 指定）"}.get(res.get("floor_source") or "", "")
            L.append(f"- 层数：{len(fl)}{src_tag}")
            if len(zs) >= 2:
                hs = [round(zs[i + 1][1] - zs[i][1], 2) for i in range(len(zs) - 1)]
                L.append(f"- 层高：{' / '.join(f'{h:.2f}' for h in hs)} m"
                         f"（{zs[0][0]} {zs[0][1]:.2f} m → {zs[-1][0]} {zs[-1][1]:.2f} m）")
            L.append("- 楼层序列：" + "、".join(
                f"{n or '?'}@{z:.2f}" if z is not None else (n or "?") for n, z in fl[:20])
                + (" …" if len(fl) > 20 else ""))
            L.append("")
            L.append("*按楼层分段时，一层即一个施工段，段数 = 层数。是否合并成「几层一段」按进度要求定。*")
            L.append("")
            L.append("*层号读不出来时已按标高推序，逐层来源见 `cad_floor_table.sh` 的报告。*")
        else:
            L.append("- 给了 `--elevation` 文件，但里面没有可识别的楼层表（需 `{\"floors\":[{\"name\":\"1F\",\"elev_m\":0.0}, …]}` 形式）。")
    else:
        L.append("未读到楼层表。地上结构按楼层分段时，需要层数与层高；")
        L.append("本图没有可解析的「层高表」时，可手工给一份：")
        L.append("`cad_construction_joint.sh <detail.json> --elevation 楼层表.json`"
                 "（`{\"floors\":[{\"name\":\"1F\",\"elev_m\":0.0}]}`）。")
    L.append("")

    L.append("## 怎么用")
    L.append("")
    L.append("三种依据可以叠加，也可以只选一种，取决于进度要求：")
    L.append("")
    L.append("- **地下室 / 车库**：多用后浇带。上表「若沿此切分」给的是图上带子数量对应的段数，"
             "实际取几条要看每段工程量是否均衡。")
    L.append("- **地上标准层**：多用楼层，一层一段。楼层数据来自结构图「层高表」（`cad_floor_table.sh`）。")
    L.append("- **长条形建筑**：多用伸缩缝，缝两侧各自成段。")
    L.append("")
    L.append("**本报告不替你选。** 同样的图，赶工期分 3 段、常规施工分 2 段，两个都对。")
    L.append("")
    return "\n".join(L)


def main() -> int:
    ap = argparse.ArgumentParser(description="施工段划分依据盘点：后浇带/伸缩缝/沉降缝/施工缝在哪、几条（不判分几段）")
    ap.add_argument("detail_json", help="cad_scan --with-geom --with-geom-layer 的详情 JSON")
    ap.add_argument("--out-dir", default=".", help="输出目录")
    ap.add_argument("--prefix", default="", help="输出文件名前缀")
    ap.add_argument("--elevation", default=None,
                    help="可选：楼层表 JSON（cad_floor_table 产出，或手写 {\"floors\":[...]}）。"
                         "不给则自动从本图「层高表」提取")
    args = ap.parse_args()

    p = Path(args.detail_json)
    if not p.exists():
        print(f"[错误] 找不到 {p}", file=sys.stderr)
        return 2
    detail = json.loads(p.read_text(encoding="utf-8"))
    floor_src = "none"
    if args.elevation:
        ep = Path(args.elevation)
        if ep.exists():
            try:
                detail["_elevation"] = json.loads(ep.read_text(encoding="utf-8"))
                floor_src = "given"
            except Exception as exc:  # noqa: BLE001 - 记录后降级，由 swallow() 记账
                swallow("main", exc)
    else:
        # 同一张结构图上就有层高表，不必让人另做一份
        try:
            import cad_floor_table as _ft
            _cfg = _ft.load_rules()
            _tabs, _notes = _ft.collect(detail, _cfg)
            if _tabs:
                detail["_elevation"] = {"floors": _tabs[0]["floors"]}
                floor_src = "auto"
                detail["_floor_table_notes"] = _notes
        except Exception:
            floor_src = "none"
    detail["_floor_source"] = floor_src

    cfg = _load_rules()
    res, notes = collect(detail, cfg)
    res["schema"] = "cad-construction-joint/1"
    sp = detail.get("source_paths") or detail.get("source_path") or str(p)
    if isinstance(sp, (list, tuple)):
        sp = sp[0] if sp else str(p)
    res["source_path"] = str(sp)
    res["final_quantity"] = False
    res["notes"] = notes
    res["floor_source"] = floor_src
    res["wording_disclaimer"] = (cfg.get("wording") or {}).get("disclaimer", "")

    out = Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    stem = (args.prefix + "." if args.prefix else "") + "construction-joint"

    (out / f"{stem}.json").write_text(json.dumps(res, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    md = render_md(res, cfg, str(sp))
    (out / f"{stem}.md").write_text(md, encoding="utf-8")

    rows = []
    for b in res["bases"]:
        if not b.get("found") or b.get("multi_plan"):
            continue
        for axis, key in (("横切(沿Y)", "across_y"), ("纵切(沿X)", "across_x")):
            pk = b["split"][key]
            for i, pos in enumerate(pk["positions_m"]):
                ln = pk["lengths_m"][i] if i < len(pk["lengths_m"]) else ""
                rows.append([b["label"], axis, i + 1, round(pos, 2), ln])
    if rows:
        with (out / f"{stem}.csv").open("w", newline="", encoding="utf-8-sig") as fh:
            w = csv.writer(fh)
            w.writerow(["依据", "切法", "序", "位置_m", "该处带长_m"])
            w.writerows(rows)

    print(md)
    if notes:
        print("\n[提示]")
        for n in notes:
            print(" -", n)
    print(f"\n已写出 {out / stem}.md / .json" + (" / .csv" if rows else ""))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())