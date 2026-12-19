#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""cad_clearance.py — 间距候选：同类设备之间的点距、设备到边界线（围墙/红线/道路）的净距。

为什么先做「点距 + 到边界距离」
------------------------------
理想的间距算法是「设备轮廓矩形之间最近边距」，但这条在两个真实项目上都不成立：
- 设备不是有名字的块，散成线；
- 舱体矩形靠 6058/2440 长边认，实测短边被门洞风口打断，只有 2 条，闭合检测必漏；
- 编号标注点也不在舱体中心（某总图 PCS#1~#10 的标注点间距 6.1 m，而 PCS 基础长边
  6.8 m——标注点在标签处，不是几何中心）。

所以这里只给**能证的**两件事：
1. 同类设备的编号点间距（布置节奏，能看出跳格与不均）；
2. 设备点到边界线（围墙/用地红线/站界/道路边线）的最近距离——这条不需要舱体轮廓。

并明确写出「这是点到线/点到点的距离，不是舱体到舱体的净距」，净距要用轮廓，
轮廓拿不到就报缺，不用点距冒充。

红线
----
- 只读详情 JSON；不出量、不判合规。
- 限值只在规则里作参考值展示，明确标注「须按现行规范与设计确认」，不写"满足/不满足"。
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

SKILL_DIR = Path(__file__).resolve().parent.parent
RULES_PATH = SKILL_DIR / "rules" / "clearance.json"

DEFAULT_RULES = {
    "numbering_patterns": [
        "^([A-Za-z]{1,8})\\s*[#＃]\\s*(\\d{1,3})$",
        "^([A-Za-z]{2,8})\\s*[-－_]\\s*(\\d{1,3})$",
        "^([\\u4e00-\\u9fff]{1,4})\\s*[#＃]\\s*(\\d{1,3})$",
    ],
    "boundary_layers": ["围墙", "围栏", "红线", "用地", "站界", "征地", "边界", "道路", "路边",
                        "FENCE", "BOUND", "ROAD"],
    "min_group": 3,
    "jump_ratio": 1.5,
    "reference_limits": [
        {"what": "电池舱之间防火间距", "value_m": 3.0,
         "note": "常见做法参考值，实际按舱体耐火等级、容量与现行 GB 51048 / GB 50016 及设计确认"},
        {"what": "电池舱至站区围墙", "value_m": 5.0,
         "note": "参考值，按消防车道与疏散要求及设计确认"},
    ],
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
            sys.stderr.write(f"[cad_clearance] 规则读取失败，用默认：{exc}\n")
    return rules


def device_points(texts: list[dict], rules: dict) -> dict:
    """按「前缀 + 编号」归并设备标注点。同一编号重复标注时取首个（多为编号本体）。"""
    pats = [re.compile(p) for p in rules.get("numbering_patterns") or []]
    groups: dict[str, dict[int, dict]] = collections.defaultdict(dict)
    for t in texts:
        s = str(t.get("text") or "").strip()
        for p in pats:
            m = p.match(s)
            if not m:
                continue
            pref = m.group(1).strip()
            try:
                idx = int(m.group(2))
            except Exception:
                break
            if idx <= 0:
                break
            try:
                x, y = float(t.get("x")), float(t.get("y"))
            except Exception:
                break
            groups[pref].setdefault(idx, {"no": idx, "x": x, "y": y, "text": s,
                                          "layer": t.get("layer")})
            break
    return {k: dict(sorted(v.items())) for k, v in groups.items()}


def spacing_series(pts: list[dict]) -> dict:
    """同类设备的相邻点间距：按编号序取相邻点，再统计间距分布与跳格。

    按编号序而不是按坐标排序：编号序能反映设计意图（1..10 一路排下去），
    坐标排序会把两排设备混着排，跳格就看不出来了。
    """
    seq = sorted(pts, key=lambda p: p["no"])
    gaps = []
    for a, b in zip(seq, seq[1:]):
        d = math.hypot(b["x"] - a["x"], b["y"] - a["y"])
        gaps.append({"from": a["no"], "to": b["no"], "dist": round(d, 3)})
    vals = [g["dist"] for g in gaps if g["dist"] > 1e-6]
    if not vals:
        return {"count": len(seq), "gaps": gaps, "uniform": None}
    vals_sorted = sorted(vals)
    med = vals_sorted[len(vals_sorted) // 2]
    jump_ratio = 1.5
    jumps = [g for g in gaps if med > 0 and g["dist"] / med >= jump_ratio]
    return {
        "count": len(seq),
        "median": round(med, 3),
        "min": round(min(vals), 3),
        "max": round(max(vals), 3),
        "uniform": (max(vals) - min(vals)) <= max(0.05 * med, 0.02),
        "gaps": gaps,
        "jumps": [{"from": g["from"], "to": g["to"], "dist": g["dist"],
                   "ratio": round(g["dist"] / med, 2)} for g in jumps],
    }


def point_seg_dist(px: float, py: float, ax: float, ay: float, bx: float, by: float) -> float:
    dx, dy = bx - ax, by - ay
    L2 = dx * dx + dy * dy
    if L2 <= 1e-12:
        return math.hypot(px - ax, py - ay)
    t = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / L2))
    return math.hypot(px - (ax + t * dx), py - (ay + t * dy))


def boundary_segments(detail: dict, rules: dict) -> tuple[list[dict], list[str]]:
    """从几何图层里取边界线段（围墙/红线/道路边线）。"""
    pats = [p for p in (rules.get("boundary_layers") or []) if p]
    notes = []
    if not pats:
        return [], notes
    segs_all = detail.get("geometry_segments") or []
    layers_all = detail.get("geometry_layers") or []
    out = []
    for fi, segs in enumerate(segs_all):
        layers = layers_all[fi] if fi < len(layers_all) else []
        if not layers:
            continue
        for i, s in enumerate(segs):
            if i >= len(layers):
                break
            ln = str(layers[i] or "")
            if not ln:
                continue
            if any(p.lower() in ln.lower() for p in pats):
                try:
                    out.append({"x1": float(s[0]), "y1": float(s[1]),
                                "x2": float(s[2]), "y2": float(s[3]), "layer": ln})
                except Exception:
                    continue
    if not out:
        notes.append("几何里没找到边界线图层（围墙/围栏/红线/用地/道路…）：无法算到边界距离。"
                     "需要用 --with-geom --with-geom-layer 重扫，或该图的围墙不在这些图层上。")
    else:
        uniq = sorted({o["layer"] for o in out})
        notes.append(f"边界线取自图层：{'、'.join(uniq[:6])}{' 等' if len(uniq) > 6 else ''}（{len(out)} 段）")
    return out, notes


def build_md(res: dict, rules: dict) -> str:
    L = ["# 间距候选（点距 / 到边界距离）", ""]
    L.append(f"> 输入：{res['input']}")
    L.append("> **口径**：下面的是「标注点到标注点」与「标注点到边界线」的距离，"
             "**不是舱体到舱体的净距**。净距要用设备轮廓，轮廓拿不到就报缺。")
    L.append("")
    L.append("## 一、设备编号点")
    L.append("")
    if not res["devices"]:
        L.append("- 没找到「前缀+编号」形态的设备标注（如 PCS#1）。")
    for pref, g in res["devices"].items():
        L.append(f"- **{pref}**：{len(g['points'])} 个编号（{g['points'][0]['no']}~{g['points'][-1]['no']}）")
    L.append("")
    L.append("## 二、相邻点间距")
    L.append("")
    for pref, g in res["devices"].items():
        sp = g["spacing"]
        if sp.get("count", 0) < 2 or not sp.get("median"):
            continue
        L.append(f"**{pref}**（{sp['count']} 点）：中位 {sp['median']} / 最小 {sp['min']} / 最大 {sp['max']}")
        if sp.get("uniform"):
            L.append("- 间距均匀，是规则排布")
        else:
            L.append("- 间距不均，存在跳格或不同排距")
        if sp.get("jumps"):
            for j in sp["jumps"]:
                L.append(f"  - {j['from']}→{j['to']} 为 {j['dist']}（是中位数的 {j['ratio']}×），"
                         f"这里空了一格或换了排距")
        L.append("")
    L.append("## 三、到边界线的最近距离")
    L.append("")
    if not res["boundary"]:
        for n in res["notes"]:
            if "边界线" in n and "不完整" not in n:
                L.append(f"- {n}")
    else:
        bs = res.get("boundary_stats") or {}
        if bs.get("incomplete"):
            L.append(f"> ⚠ **这一栏不可用**：边界线只有 {bs['segments']} 段、总长 "
                     f"{bs['total_length']:.0f}，覆盖不了设备群（见下方提示）。下面数字是照现有"
                     f"线段算的，不代表真实围墙距离。")
            L.append("")
        L.append("| 设备 | 编号 | 最近边界距离 | 边界图层 |")
        L.append("|---|---|---|---|")
        for row in res["to_boundary"][:40]:
            L.append(f"| {row['prefix']} | {row['no']} | {row['dist']} | {row['layer']} |")
        L.append("")
        L.append(f"> 边界线共 {len(res['boundary'])} 段、总长 {bs.get('total_length', 0):.0f}，取自 "
                 f"{'、'.join(sorted({b['layer'] for b in res['boundary']})[:4])}；"
                 f"范围 {bs.get('bbox')}")
    L.append("")
    L.append("## 四、参考限值与复核")
    L.append("")
    for r in rules.get("reference_limits") or []:
        L.append(f"- **{r['what']}**：参考 {r['value_m']} m —— {r['note']}")
    L.append("")
    L.append("> 本表**不做合规判定**。限值是常见做法，实际以设计说明、消防审查意见和现行规范为准；"
             "点距不能直接当净距用（标注点位置取决于标注习惯）。")
    if res["notes"]:
        L.append("")
        L.append("## 附：过程提示")
        L.append("")
        for n in res["notes"]:
            L.append(f"- {n}")
    L.append("")
    L.append("*`final_quantity=false`；间距为几何候选，不替代设计确认与消防审查。*")
    return "\n".join(L)


def main() -> int:
    ap = argparse.ArgumentParser(description="间距候选：设备点距与到边界线距离")
    ap.add_argument("detail_json", help="cad_scan --with-geom --with-geom-layer 的详情 JSON")
    ap.add_argument("--out-dir", default=".", help="输出目录")
    ap.add_argument("--prefix", default="", help="输出文件名前缀")
    ap.add_argument("--min-group", type=int, default=0, help="少于该编号数的设备组忽略（默认取规则）")
    args = ap.parse_args()

    path = Path(args.detail_json)
    if not path.is_file():
        raise SystemExit(f"[cad_clearance] 找不到详情 JSON：{path}")
    detail = json.loads(path.read_text(encoding="utf-8"))
    texts = detail.get("text_records") or []
    if not texts:
        raise SystemExit("[cad_clearance] 详情 JSON 里没有 text_records；请用 --with-mtext 重扫")
    rules = load_rules()
    min_group = args.min_group or int(rules.get("min_group", 3))

    raw = device_points(texts, rules)
    devices = {}
    for pref, idxs in raw.items():
        if len(idxs) < min_group:
            continue
        pts = list(idxs.values())
        devices[pref] = {"points": pts, "spacing": spacing_series(pts)}

    bsegs, notes = boundary_segments(detail, rules)
    to_boundary = []
    bstats = {}
    if bsegs:
        bx = [min(b["x1"], b["x2"]) for b in bsegs] + [max(b["x1"], b["x2"]) for b in bsegs]
        by = [min(b["y1"], b["y2"]) for b in bsegs] + [max(b["y1"], b["y2"]) for b in bsegs]
        total_len = sum(math.hypot(b["x2"] - b["x1"], b["y2"] - b["y1"]) for b in bsegs)
        bstats = {
            "segments": len(bsegs),
            "total_length": round(total_len, 1),
            "bbox": [round(min(bx), 1), round(min(by), 1), round(max(bx), 1), round(max(by), 1)],
            "layers": sorted({b["layer"] for b in bsegs}),
        }
        # 只跟同一片区域内的边界线算距离：图上常混着别的项目的围墙，
        # 距离两百万单位的"最近围墙"没有意义。
        tol = max((max(bx) - min(bx)), (max(by) - min(by))) * 0.5 + 2000.0
        for pref, g in devices.items():
            for p in g["points"]:
                best = None
                for b in bsegs:
                    if abs(b["x1"] - p["x"]) > tol and abs(b["x2"] - p["x"]) > tol:
                        continue
                    d = point_seg_dist(p["x"], p["y"], b["x1"], b["y1"], b["x2"], b["y2"])
                    if best is None or d < best[0]:
                        best = (d, b["layer"])
                if best:
                    to_boundary.append({"prefix": pref, "no": p["no"],
                                        "dist": round(best[0], 2), "layer": best[1]})
        to_boundary.sort(key=lambda r: r["dist"])
        # 完整性校验：设备到围墙的距离不该远大于设备群自身的尺度。
        # 实测某总图的围墙图层只有 20 段、总长 100 多米，覆盖不了一个周长 200 多米的场地，
        # 算出来 PCS 离围墙 203 m——数字是"真算出来的"，但结论是假的。
        xs = [p["x"] for g in devices.values() for p in g["points"]]
        ys = [p["y"] for g in devices.values() for p in g["points"]]
        dev_span = max((max(xs) - min(xs)) if xs else 0, (max(ys) - min(ys)) if ys else 0)
        dmin = to_boundary[0]["dist"] if to_boundary else None
        if dmin is not None and dev_span > 0 and dmin > max(dev_span, 30.0):
            bstats["incomplete"] = True
            notes.append(f"边界线数据不完整：只找到 {len(bsegs)} 段、总长 {total_len:.0f}，"
                         f"而设备群自身跨度就有 {dev_span:.0f}；算出的最近距离 {dmin:.0f} "
                         f"远大于设备群尺度，说明围墙/红线没画成 LINE 或不在这些图层上。"
                         f"这一栏的距离不可用，不要引用。")

    res = {"contract": "cad-file-reader/v0", "kind": "clearance",
           "input": str(path), "final_quantity": False,
           "devices": devices, "boundary": bsegs[:400], "boundary_stats": bstats,
           "to_boundary": to_boundary, "notes": notes}

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    stem = (args.prefix or path.stem.replace("_detail", "").replace(".detail", "")) + ".clearance"
    (out_dir / f"{stem}.json").write_text(json.dumps(res, ensure_ascii=False, indent=1),
                                          encoding="utf-8")
    (out_dir / f"{stem}.md").write_text(build_md(res, rules), encoding="utf-8")
    with open(out_dir / f"{stem}.csv", "w", newline="", encoding="utf-8-sig") as fh:
        w = csv.writer(fh)
        w.writerow(["类型", "前缀", "编号", "x", "y", "相邻点距", "到边界最近距离", "边界图层"])
        dist_map = {(r["prefix"], r["no"]): r for r in to_boundary}
        for pref, g in devices.items():
            gaps = {x["to"]: x["dist"] for x in g["spacing"].get("gaps") or []}
            for p in g["points"]:
                tb = dist_map.get((pref, p["no"]), {})
                w.writerow(["设备", pref, p["no"], round(p["x"], 2), round(p["y"], 2),
                            gaps.get(p["no"], ""), tb.get("dist", ""), tb.get("layer", "")])
    print(build_md(res, rules))
    print(f"\n已写出 {out_dir}/{stem}.md / .json / .csv", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
