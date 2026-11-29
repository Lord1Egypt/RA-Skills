#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""test_floor_table.py — 楼层表提取的合成数据回归。

为什么用合成数据：真图层号文字有的可读、有的乱码，样本有限；合成数据能精确构造
「层号可读 / 层号乱码 / 单位是毫米 / 缺表头 / 缺层高列」五种形态，逐条断言。

覆盖 5 个场景：
1. 层号可读：直接抄图上序号，name_source=drawing_no
2. 层号乱码：按标高推序，必须标 inferred_from_elevation，且推出来的序号与可读行一致
3. 单位是毫米：标高 2950 / 层高 2950 → 应换算成 2.95 m
4. 缺表头：不硬猜，返回 ok=false 并说明原因
5. 缺层高列：height_m 为 None，但标高与层名照常给出

用法：python3 tools/test_floor_table.py
"""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path

SKILL = Path(__file__).resolve().parent.parent
SCRIPT = SKILL / "scripts" / "cad_floor_table.py"
LAYER = "S-层高表文字"

results: list[tuple[str, str, str]] = []


def run(detail: dict) -> dict:
    with tempfile.TemporaryDirectory() as td:
        src = Path(td) / "d.json"
        src.write_text(json.dumps(detail, ensure_ascii=False), encoding="utf-8")
        subprocess.run([sys.executable, str(SCRIPT), str(src), "--out-dir", td],
                       capture_output=True, text=True, timeout=120)
        out = Path(td) / "floor-table.json"
        return json.loads(out.read_text(encoding="utf-8")) if out.exists() else {}


def case(name: str, ok: bool, detail: str = "") -> None:
    results.append((name, "PASS" if ok else "FAIL", detail))


def build(rows, headers=("层号", "建筑标高", "结构标高", "层高"), scale=1.0):
    """rows: [(层号, 建筑标高, 结构标高, 层高)]，按图上自下而上给。

    坐标：列 x = 0/1000/2000/3000，行距 500，表头在 y=0，数据向上排。
    """
    texts = []
    xs = [0, 1000, 2000, 3000]
    for i, h in enumerate(headers):
        if h:
            texts.append({"text": h, "x": xs[i], "y": 0, "layer": LAYER})
    for r, row in enumerate(rows, 1):
        for i, val in enumerate(row):
            if val is None:
                continue
            v = val
            if i == 0:
                v = str(v)                       # 层号列保持原样，不能写成 -1.000
            elif isinstance(v, (int, float)):
                v = f"{v * scale:.3f}"
            texts.append({"text": str(v), "x": xs[i], "y": r * 500, "layer": LAYER})
    return {"text_records": texts, "layers": [LAYER], "source_paths": ["synthetic.dwg"]}


def main() -> int:
    # 1. 层号可读
    rows = [(-1, -2.9, -2.94, 2.78), (1, 0.0, -0.165, 2.99), (2, 2.95, 2.83, 2.95),
            (3, 5.9, 5.78, 2.95)]
    r = run(build(rows))
    fl = r.get("floors") or []
    case("层号可读 → 抄图上序号", len(fl) == 4 and fl[0]["name"] == "B1" and fl[1]["name"] == "1F"
         and all(f["name_source"] == "drawing_no" for f in fl[1:]),
         f"{[f['name'] for f in fl]}")

    # 2. 层号乱码：@L / 䱀ۀ 这类符号，只能按标高推
    # 真实图里的样子：只有部分层号读得出来（7# 图上是 4、8、10、13…）
    garbled = [("譀ీ", -2.9, -2.94, 2.78), ("@L", 0.0, -0.165, 2.99), ("䱀ۀ", 2.95, 2.83, 2.95),
               ("3", 5.9, 5.78, 2.95), ("@M", 8.85, 8.73, 2.95)]
    r = run(build(garbled))
    fl = r.get("floors") or []
    names = [f["name"] for f in fl]
    case("层号乱码 → 按标高推序", names == ["B1", "1F", "2F", "3F", "4F"],
         f"{names}")
    case("乱码行标注来源", all(str(f["name_source"]).startswith("inferred") for f in fl[:3]),
         f"{[f['name_source'] for f in fl]}")
    case("推出来的序号与可读行一致", fl[3]["raw_no"] == "3" and fl[3]["name"] == "3F",
         f"raw={fl[3]['raw_no']} name={fl[3]['name']}")

    # 3. 单位毫米
    mm_rows = [(-1, -2900, -2940, 2780), (1, 0, -165, 2990), (2, 2950, 2830, 2950)]
    r = run(build(mm_rows, scale=1.0))
    fl = r.get("floors") or []
    tab = (r.get("tables") or [{}])[0]
    case("毫米图自动换算", tab.get("units") == "mm" and fl and abs(fl[-1]["height_m"] - 2.95) < 1e-6,
         f"units={tab.get('units')} h={fl[-1]['height_m'] if fl else None}")

    # 4. 缺表头：不能硬猜
    no_hdr = build([(1, 0, -0.165, 2.99)], headers=("", "", "", "层高"))
    r = run(no_hdr)
    case("缺表头 → 不硬猜", not (r.get("floors") or []), f"floors={len(r.get('floors') or [])}")

    # 5. 缺层高列
    r = run(build([(1, 0.0, -0.165, None), (2, 2.95, 2.83, None)]))
    fl = r.get("floors") or []
    case("缺层高列 → height 为空但仍给标高",
         len(fl) == 2 and fl[0]["height_m"] is None and fl[0]["elev_struct_m"] == -0.165,
         f"{[(f['name'], f['height_m']) for f in fl]}")

    # 6. 重复文字去重
    d = build([(1, 0.0, -0.165, 2.99), (2, 2.95, 2.83, 2.95)])
    d["text_records"] = d["text_records"] + [dict(t) for t in d["text_records"]]
    r = run(d)
    case("重复文字去重", len(r.get("floors") or []) == 2, f"{len(r.get('floors') or [])}")

    w = max(len(n) for n, _, _ in results)
    bad = 0
    for n, s, dt in results:
        print(f"{s:4s}  {n:<{w}}  {dt}")
        bad += (s == "FAIL")
    print(f"\n{len(results) - bad}/{len(results)} 通过")
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
