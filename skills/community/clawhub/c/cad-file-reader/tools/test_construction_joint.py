#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""test_construction_joint.py — 施工段盘点脚本的合成数据回归。

为什么用合成数据而不是真图：真图上「应该有几条后浇带」没有标准答案，无法断言；
合成数据的每一段位置、长度、间距都是已知的，可以精确校验。

覆盖 5 个场景：
1. 正常路径：3 条横带 + 2 条竖带，被轴线打断成多段后应正确合并
2. 机电冒充：暖通图层里的「伸缩缝」必须被排除，不计入结构缝
3. 填充去重：-填充 图层只计数、不进总长，否则总长翻倍
4. 多平面防护：包络超限或位置数超限时，不给位置明细
5. 图层名缺失：几何 97% 无图层名时，必须标记 unreliable，不能报「图上没有」

用法：python3 tools/test_construction_joint.py
"""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path

SKILL = Path(__file__).resolve().parent.parent
SCRIPT = SKILL / "scripts" / "cad_construction_joint.py"

PASS, FAIL = "PASS", "FAIL"
results: list[tuple[str, str, str]] = []


def run(detail: dict) -> dict:
    with tempfile.TemporaryDirectory() as td:
        src = Path(td) / "d.json"
        src.write_text(json.dumps(detail, ensure_ascii=False), encoding="utf-8")
        subprocess.run([sys.executable, str(SCRIPT), str(src), "--out-dir", td],
                       capture_output=True, text=True, timeout=120)
        out = Path(td) / "construction-joint.json"
        return json.loads(out.read_text(encoding="utf-8")) if out.exists() else {}


def case(name: str, ok: bool, detail: str) -> None:
    results.append((name, PASS if ok else FAIL, detail))


# ---- 场景 1：3 横 2 纵，横带被轴线打断成 3 段 ----
segs, lays = [], []
for y in (10000, 20000, 30000):
    for x0, x1 in ((0, 25000), (25000, 35000), (35000, 60000)):
        segs.append([x0, y, x1, y])
        lays.append("S-后浇带")
for x in (20000, 40000):
    segs += [[x, 0, x, 20000], [x, 20000, x, 40000]]
    lays += ["S-后浇带"] * 2
r = run({"geometry_segments": [segs], "geometry_layers": [lays], "source_paths": ["syn.dxf"]})
b = next((x for x in r.get("bases", []) if x["key"] == "post_cast_strip"), {})
py, px = b.get("split", {}).get("across_y", {}), b.get("split", {}).get("across_x", {})
case("横带合并成 3 处", py.get("positions_m") == [10.0, 20.0, 30.0], f"实得 {py.get('positions_m')}")
case("横带间距 10/10", py.get("spacings_m") == [10.0, 10.0], f"实得 {py.get('spacings_m')}")
case("纵带 2 处", px.get("positions_m") == [20.0, 40.0], f"实得 {px.get('positions_m')}")
case("总长 260m", b.get("total_length_m") == 260.0, f"实得 {b.get('total_length_m')}")

# ---- 场景 2：机电伸缩缝冒充 ----
segs2 = [[0, 0, 60000, 0], [0, 1000, 60000, 1000]]
lays2 = ["暖通- 采暖-伸缩缝", "SC-某项目酒店裙房【空调配电底图】|暖通- 采暖-伸缩缝"]
r2 = run({"geometry_segments": [segs2], "geometry_layers": [lays2], "source_paths": ["hvac.dxf"]})
ex = next((x for x in r2.get("bases", []) if x["key"] == "expansion_joint"), {})
case("机电伸缩缝被排除", ex.get("found") is False, f"实得 found={ex.get('found')}")

# ---- 场景 3：填充层不计长度 ----
segs3 = [[0, 10000, 60000, 10000], [0, 10200, 60000, 10200], [0, 10000, 60000, 10200]]
lays3 = ["结_后浇带", "结_后浇带", "结_后浇带填充"]
r3 = run({"geometry_segments": [segs3], "geometry_layers": [lays3], "source_paths": ["fill.dxf"]})
b3 = next((x for x in r3.get("bases", []) if x["key"] == "post_cast_strip"), {})
case("填充段不进总长", b3.get("total_length_m") == 120.0, f"实得 {b3.get('total_length_m')}（两段实线各 60m，若把填充段也算进来会多出）")
case("填充段单独计数", b3.get("filled_count") == 1, f"实得 {b3.get('filled_count')}")

# ---- 场景 4：多平面防护 ----
segs4, lays4 = [], []
for base in (0, 300000):
    for y in (base + 10000, base + 20000):
        segs4.append([base, y, base + 60000, y])
        lays4.append("后浇带")
r4 = run({"geometry_segments": [segs4], "geometry_layers": [lays4], "source_paths": ["multi.dxf"]})
b4 = next((x for x in r4.get("bases", []) if x["key"] == "post_cast_strip"), {})
case("多平面触发防护", b4.get("multi_plan") is True, f"实得 {b4.get('multi_plan')}，包络 {b4.get('envelope_m')}")

# ---- 场景 5：图层名缺失 ----
segs5 = [[i, 0, i + 100, 0] for i in range(300)] + [[0, 10000, 60000, 10000]]
lays5 = [""] * 300 + ["后浇带"]
r5 = run({"geometry_segments": [segs5], "geometry_layers": [lays5], "source_paths": ["blank.dxf"]})
case("图层名缺失判为不可靠", r5.get("reliable") is False, f"覆盖率 {r5.get('layer_coverage')}")

# ---- 汇总 ----
w = max(len(n) for n, _, _ in results)
for n, st, dt in results:
    print(f"{st}  {n.ljust(w)}  {dt if st == FAIL else ''}")
bad = sum(1 for _, st, _ in results if st == FAIL)
print(f"\n{len(results) - bad}/{len(results)} 通过")
sys.exit(1 if bad else 0)
