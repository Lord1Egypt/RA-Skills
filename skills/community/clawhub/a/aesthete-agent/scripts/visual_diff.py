#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""visual_diff.py — L2 语义视觉 diff(0.67)。

像素 diff 只会说“变了 3.2%”;本工具回答“哪里变、变成什么、要不要人看”:

1. 把两张同尺寸截图切成 cell×cell 区块,算每块的平均色与边缘能量;
2. 色差或边缘差超阈值的块标为变化,四邻域聚成区域;
3. 每个区域按「色差 vs 边缘差 vs 面积」分类:
   整页 / 配色·明度 / 字形·图形密度 / 版式·内容;
4. 输出 verdict(identical/minor/review/major)+ 区域列表 + 人类可读描述。

用法:
  python scripts/visual_diff.py base.png current.png
  python scripts/visual_diff.py base.png current.png --json out.json --fail-on major
  python scripts/visual_diff.py base.png current.png --cell 24 --threshold 0.08
"""
import argparse
import json
import math
import sys

try:
    from PIL import Image
except ImportError:  # pragma: no cover
    Image = None

SCHEMA = "aesthete.visual-diff/1"


def _mean_rgb(px, x0, y0, x1, y1):
    r = g = b = n = 0
    for y in range(y0, y1):
        for x in range(x0, x1):
            p = px[x, y]
            r += p[0]
            g += p[1]
            b += p[2]
            n += 1
    return (r / n, g / n, b / n) if n else (0, 0, 0)


def _edge(gray, x0, y0, x1, y1):
    tot = n = 0
    for y in range(y0, y1):
        for x in range(x0, x1):
            v = gray[x, y]
            if x + 1 < x1:
                tot += abs(v - gray[x + 1, y])
                n += 1
            if y + 1 < y1:
                tot += abs(v - gray[x, y + 1])
                n += 1
    return (tot / n) if n else 0.0


def blocks(img, cell=32):
    g = img.convert("L")
    px, gx = img.load(), g.load()
    out = []
    for y in range(0, img.height, cell):
        for x in range(0, img.width, cell):
            x1, y1 = min(x + cell, img.width), min(y + cell, img.height)
            out.append({
                "x": x, "y": y, "w": x1 - x, "h": y1 - y,
                "rgb": _mean_rgb(px, x, y, x1, y1),
                "edge": _edge(gx, x, y, x1, y1),
            })
    return out


def _dist(a, b):
    return math.sqrt(sum((x - y) ** 2 for x, y in zip(a, b))) / 441.673


def _regions(marks, cols):
    """四邻域 BFS;marks 是按行优先的 bool 列表。"""
    seen, out = set(), []
    for i, on in enumerate(marks):
        if not on or i in seen:
            continue
        stack, cells = [i], []
        seen.add(i)
        while stack:
            k = stack.pop()
            cells.append(k)
            x, y = k % cols, k // cols
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nx, ny = x + dx, y + dy
                if 0 <= nx < cols and 0 <= ny < len(marks) // cols:
                    j = ny * cols + nx
                    if marks[j] and j not in seen:
                        seen.add(j)
                        stack.append(j)
        out.append(cells)
    return out


def diff(base_path, cur_path, cell=32, threshold=0.10):
    if Image is None:
        raise RuntimeError("Pillow 不可用")
    a = Image.open(base_path).convert("RGB")
    b = Image.open(cur_path).convert("RGB")
    wa, ha, wb, hb = a.width, a.height, b.width, b.height
    size_changed = abs(wa - wb) > 4 or abs(ha - hb) > 4
    w, h = min(wa, wb), min(ha, hb)
    if (wa, ha) != (w, h):
        a = a.crop((0, 0, w, h))
    if (wb, hb) != (w, h):
        b = b.crop((0, 0, w, h))
    ba, bb = blocks(a, cell), blocks(b, cell)
    cols = (w + cell - 1) // cell
    marks, meta = [], []
    for x, y in zip(ba, bb):
        cd = _dist(x["rgb"], y["rgb"])
        ed = abs(x["edge"] - y["edge"]) / (x["edge"] + y["edge"] + 8.0)
        changed = cd >= threshold or ed >= threshold
        marks.append(changed)
        meta.append({"cd": cd, "ed": ed})
    regions = []
    for cells in _regions(marks, cols):
        xs = [ba[i]["x"] for i in cells]
        ys = [ba[i]["y"] for i in cells]
        x0, y0 = min(xs), min(ys)
        x1 = max(ba[i]["x"] + ba[i]["w"] for i in cells)
        y1 = max(ba[i]["y"] + ba[i]["h"] for i in cells)
        cd = sum(meta[i]["cd"] for i in cells) / len(cells)
        ed = sum(meta[i]["ed"] for i in cells) / len(cells)
        area = (x1 - x0) * (y1 - y0) / (w * h)
        if area >= 0.6:
            kind = "整页"
        elif ed >= 0.35 and ed > cd * 1.6:
            kind = "字形·图形密度"
        elif cd >= 0.10 and cd >= ed * 1.3:
            kind = "配色·明度"
        else:
            kind = "版式·内容"
        sev = "major" if area >= 0.15 or (kind == "版式·内容" and area >= 0.05) else "minor"
        regions.append({
            "bbox": [x0, y0, x1, y1], "area": round(area, 4), "kind": kind,
            "severity": sev, "color_delta": round(cd, 3), "edge_delta": round(ed, 3),
            "desc": f"{kind}区域 {x1 - x0}×{y1 - y0}px @ ({x0},{y0})，色差 {cd:.2f}，边缘变化 {ed:.2f}",
        })
    if size_changed:
        regions.insert(0, {
            "bbox": [0, min(ha, hb), max(wa, wb), max(ha, hb)],
            "area": round(abs(ha - hb) * max(wa, wb) / (max(wa, wb) * max(ha, hb)), 4),
            "kind": "页面尺寸变化", "severity": "major",
            "color_delta": 1.0, "edge_delta": 0.0,
            "desc": f"页面尺寸 {wa}×{ha} → {wb}×{hb}（宽 {wb - wa:+d}px，高 {hb - ha:+d}px）",
        })
    regions.sort(key=lambda r: (-r["area"], -r["color_delta"]))
    ratio = sum(marks) / len(marks) if marks else 0.0
    if size_changed:
        verdict = "major"
    elif ratio == 0:
        verdict = "identical"
    elif ratio < 0.01:
        verdict = "minor"
    elif ratio < 0.10:
        verdict = "review"
    else:
        verdict = "major"
    return {
        "schema": SCHEMA,
        "baseline": str(base_path), "current": str(cur_path),
        "size": [w, h], "size_baseline": [wa, ha], "size_current": [wb, hb],
        "size_changed": size_changed, "cell": cell, "threshold": threshold,
        "blocks": len(marks), "changed_blocks": sum(marks),
        "changed_ratio": round(ratio, 4), "verdict": verdict,
        "regions": regions[:20],
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("baseline")
    ap.add_argument("current")
    ap.add_argument("--cell", type=int, default=32)
    ap.add_argument("--threshold", type=float, default=0.10)
    ap.add_argument("--json")
    ap.add_argument("--fail-on", choices=["review", "major"], default=None)
    a = ap.parse_args()
    r = diff(a.baseline, a.current, a.cell, a.threshold)
    text = json.dumps(r, ensure_ascii=False, indent=1)
    if a.json:
        with open(a.json, "w", encoding="utf-8", newline="\n") as f:
            f.write(text + "\n")
    print(f"L2 {r['verdict'].upper()} — {r['changed_blocks']}/{r['blocks']} blocks "
          f"({r['changed_ratio']:.2%}), {len(r['regions'])} region(s)")
    for x in r["regions"][:6]:
        print(f"  [{x['severity']}] {x['desc']}")
    if a.json:
        print("json ->", a.json)
    order = {"identical": 0, "minor": 1, "review": 2, "major": 3}
    if a.fail_on and order[r["verdict"]] >= order[a.fail_on]:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
