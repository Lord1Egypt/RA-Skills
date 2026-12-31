#!/usr/bin/env python3
"""把《13类业态移交节点模板》解析为可编排的结构化资产。

来源：本机 Obsidian 知识库
  `<vault>/13类业态移交节点模板（13张）/`
依据：企业工期管理制度「计划编审与调整」条款 —— "参考 13 类模块计划"
      即本目录 13 张业态模块，是全公司计划编制的标准节点源。

输出 assets/modules/<业态>.json，字段：
  no / stage / sub / level / name / cat / standard / evidence

用法：
  python3 parse_modules.py                        # 解析并汇总
  python3 parse_modules.py --vault <知识库根目录>  # 指定知识库位置
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys

DEFAULT_VAULT = os.environ.get("GONGQI_VAULT", "vault")
SUB = "13类业态移交节点模板（13张）"

# 知识库从 xlsx 机器转换，表头在 8 / 9 / 13 列三种版本间有差异，按列名定位，不按列号。
COLMAP = {
    "阶段/类别": "stage", "编号": "no", "管控级别": "level", "业务事项": "name",
    "节点类别": "cat", "完成标准": "standard",
    "上传验证资料": "evidence", "验证资料": "evidence", "印证资料": "evidence",
}

# 文件名前缀 → 业态标识（与手册 13 类模块一一对应）
BIZ = {
    "1": ("office", "写字楼"), "2": ("residential", "住宅"),
    "3": ("medical", "医疗卫生"), "4": ("factory", "厂房"),
    "5": ("culture", "文旅"), "6": ("supertall", "超高层"),
    "7": ("exhibition", "会展"), "8": ("hotel", "酒店"),
    "9": ("theatre", "大剧院"), "10": ("airport", "机场"),
    "11": ("retail", "商业"), "12": ("stadium", "体育场"),
    "13": ("gym", "体育馆"),
}


def split_row(line: str) -> list[str]:
    """拆 markdown 表格行。单元格内无转义竖线，直接按 | 切。"""
    return [c.strip() for c in line.strip().strip("|").split("|")]


def parse_file(path: str) -> list[dict]:
    lines = open(path, encoding="utf-8").read().split("\n")
    hdr_i = None
    for i, l in enumerate(lines):
        if "业务事项" in l and l.lstrip().startswith("|"):
            hdr_i = i
            break
    if hdr_i is None:
        return []

    raw = split_row(lines[hdr_i])
    # 第 2 列表头是 NaN，语义是"二级类别"（地下部分/屋面/户内装修…）
    cols = []
    for j, c in enumerate(raw):
        if c in COLMAP:
            cols.append(COLMAP[c])
        elif j == 1:
            cols.append("sub")
        else:
            cols.append(None)

    # 表头下一行不一定是 `| --- |` 分隔行：这 13 份是从 xlsx 机器转换来的，
    # 有的有分隔行、有的表头下直接就是第一条数据。写死 +2 会吞掉首条
    # （住宅的"开工报告"就这样丢过，编号从 1 变成从 2 开始）。
    start = hdr_i + 1
    if start < len(lines):
        probe = lines[start].strip().strip("|")
        cells = [c.strip() for c in probe.split("|")]
        if cells and all(re.fullmatch(r":?-{2,}:?", c) for c in cells if c):
            start += 1

    rows = []
    for l in lines[start:]:
        if not l.strip().startswith("|"):
            if l.strip():
                break
            continue
        cells = split_row(l)
        if len(cells) < 3:
            continue
        rec = dict.fromkeys(
            ["no", "stage", "sub", "level", "name", "cat", "standard", "evidence"], "")
        for j, key in enumerate(cols):
            if key and j < len(cells):
                rec[key] = cells[j]
        # 合并单元格在机器转换里写成 NaN，按上一行继承（阶段/二级类别都是纵向合并）
        for k in ("stage", "sub"):
            if rec[k] in ("NaN", "nan", ""):
                rec[k] = rows[-1][k] if rows else ""
        if not rec["name"] or rec["name"] in ("NaN", "nan"):
            continue
        rows.append(rec)

    # 兜底：stage 为空时用第一行非空值填充
    first = next((r["stage"] for r in rows if r["stage"]), "")
    for r in rows:
        if not r["stage"]:
            r["stage"] = first
    return rows


def main() -> int:
    ap = argparse.ArgumentParser(description="解析13类业态移交节点模板")
    ap.add_argument("--vault", default=DEFAULT_VAULT, help="知识库根目录")
    ap.add_argument("--out", default=None, help="输出目录，默认 assets/modules")
    args = ap.parse_args()

    src = os.path.join(args.vault, SUB)
    if not os.path.isdir(src):
        print(f"✗ 未找到业态模板目录：{src}", file=sys.stderr)
        print("  请确认本机知识库路径，或用 --vault 指定", file=sys.stderr)
        return 1

    out = args.out or os.path.join(os.path.dirname(os.path.dirname(
        os.path.abspath(__file__))), "assets", "modules")
    os.makedirs(out, exist_ok=True)

    index, total = [], 0
    for fn in sorted(os.listdir(src)):
        if not fn.endswith(".md"):
            continue
        m = re.match(r"^(\d+)", fn)
        if not m:
            continue
        key, label = BIZ[m.group(1)]
        rows = parse_file(os.path.join(src, fn))
        if not rows:
            print(f"  ! {label} 解析为空，跳过")
            continue
        total += len(rows)
        lv = {}
        for r in rows:
            lv[r["level"]] = lv.get(r["level"], 0) + 1
        idx = int(m.group(1))
        out_i = f"{idx:02d}-{key}.json"
        json.dump({"biz": key, "label": label, "source": fn, "count": len(rows),
                   "levels": lv, "nodes": rows},
                  open(os.path.join(out, out_i), "w", encoding="utf-8"),
                  ensure_ascii=False, indent=1)
        index.append({"biz": key, "label": label, "file": out_i,
                      "count": len(rows), "levels": lv})
        print(f"  ✓ {label:6s} {len(rows):>3} 节点  {out_i}")

    json.dump({"source": SUB, "total": total, "biz": len(index),
               "index": index}, open(os.path.join(out, "_index.json"), "w",
                                     encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"\n共 {len(index)} 类业态 / {total} 个节点 → {out}")
    return 0


if __name__ == "__main__":
    import cli
    import sys
    sys.exit(cli.run(main))
