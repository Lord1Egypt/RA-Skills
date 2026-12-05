#!/usr/bin/env python3
"""CAD 契约 → 计划口径工程量桥接。

用法：
    python3 cad_qto_bridge.py 契约.json -o quantities.json
    python3 cad_qto_bridge.py 契约目录/ -o quantities.json --xlsx 核对清单.xlsx
    python3 cad_qto_bridge.py 工程量.csv -o quantities.json --csv

输入两种：
    1) cad-file-reader 产出的契约 JSON（cad-file-reader/v0 或 qto-project/v1）；
    2) 手工工程量 CSV（列：分项名称,工程量,单位[,楼栋][,楼层]）。

输出：
    quantities.json —— plan_engine.py 可直接引用的 quantities 字段
    核对清单 xlsx  —— 每条候选归入哪个口径键、置信度、是否需回图

硬规则：
    - 只汇总 confirmed_evidence 与 inferred_candidate；review_required 单列，不进主链；
    - 输出固定 final_quantity=false，只能用于计划口径，不得用于结算；
    - 读不到量值的候选记 qty_missing，不猜数。
"""

import argparse
import csv
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

try:
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
    from openpyxl.utils import get_column_letter
except ImportError:
    sys.exit("需要 openpyxl：pip install openpyxl")

# 口径键 → (匹配关键词, 目标单位类别)
RULES = [
    ("earthwork_m3", ["土方", "开挖", "回填", "灰土", "级配砂石"], "m3"),
    # 砌体须排在混凝土之前，否则「加气混凝土砌块墙」会被混凝土规则抢走
    ("masonry_m3", ["砌体", "砌块", "加气", "砖砌", "砖墙"], "m3"),
    ("concrete_basement_m3", ["基础", "底板", "地下室", "承台", "地下"], "m3"),
    ("concrete_upper_m3", ["混凝土", "梁", "板", "柱", "墙", "结构"], "m3"),
    ("plaster_m2", ["抹灰", "腻子", "涂料", "地面", "找平", "天棚"], "m2"),
    ("facade_m2", ["幕墙", "外墙", "铝板", "石材", "玻璃", "保温装饰"], "m2"),
    ("formwork_m2", ["模板"], "m2"),
    ("rebar_t", ["钢筋", "配筋"], "t"),
    ("pipeline_m", ["管道", "桥架", "风管", "线管", "母线"], "m"),
    ("door_window_count", ["门", "窗", "防火门", "卷帘"], "樘"),
]

QTY_KEYS = ["quantity", "value", "measure", "area", "volume", "length", "qty", "net_quantity"]
UNIT_KEYS = ["unit", "unit_name", "uom"]


def unit_kind(u):
    if not u:
        return ""
    u = str(u).lower().replace("²", "2").replace("³", "3")
    if u in ("m3", "立方米", "方", "m^3"):
        return "m3"
    if u in ("m2", "平方米", "平米", "m^2"):
        return "m2"
    if u in ("m", "米", "延米", "延米m"):
        return "m"
    if u in ("t", "吨"):
        return "t"
    if u in ("樘", "扇", "个", "套", "台"):
        return "樘"
    return ""


def classify(name, unit, mapping=None):
    if mapping:
        for key, kws in mapping.items():
            if any(k in name for k in kws):
                return key
    for key, kws, want in RULES:
        if any(k in name for k in kws):
            if not unit or unit_kind(unit) in ("", want):
                return key
    return None


def pick(d, keys):
    for k in keys:
        if k in d and d[k] not in (None, "", []):
            return d[k]
    return None


def walk_contract(obj, out, path=""):
    """递归找出所有 candidates 数组。"""
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k in ("candidates", "review_candidates") and isinstance(v, list):
                for c in v:
                    if isinstance(c, dict):
                        c["_bucket"] = "review" if k == "review_candidates" else c.get("_bucket", "main")
                        out.append((c, obj))
            else:
                walk_contract(v, out, path + "/" + k)
    elif isinstance(obj, list):
        for v in obj:
            walk_contract(v, out, path)


def load_contract(path):
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    found = []
    walk_contract(data, found)
    if not found and isinstance(data, list):
        for c in data:
            if isinstance(c, dict):
                found.append((c, {}))
    return found


def load_csv(path):
    rows = []
    with open(path, encoding="utf-8-sig", newline="") as f:
        rd = csv.DictReader(f)
        for r in rd:
            name = (r.get("分项名称") or r.get("名称") or r.get("name") or "").strip()
            q = r.get("工程量") or r.get("quantity") or r.get("qty")
            try:
                q = float(str(q).replace(",", ""))
            except (TypeError, ValueError):
                q = None
            rows.append(
                {
                    "name": name,
                    "qty": q,
                    "unit": (r.get("单位") or r.get("unit") or "").strip(),
                    "building": (r.get("楼栋") or "").strip(),
                    "floor": (r.get("楼层") or "").strip(),
                    "bucket": "main",
                    "confidence": 1.0,
                    "src": "手工清单",
                }
            )
    return rows


def main():
    ap = argparse.ArgumentParser(description="CAD 契约 → 计划口径工程量")
    ap.add_argument("input", help="契约 JSON / 契约目录 / CSV")
    ap.add_argument("-o", "--output", default="quantities.json")
    ap.add_argument("--xlsx", default=None, help="核对清单输出路径")
    ap.add_argument("--csv", action="store_true", help="输入按手工工程量 CSV 解析")
    ap.add_argument("--mapping", default=None, help="自定义映射 JSON：{口径键: [关键词]}")
    args = ap.parse_args()

    mapping = json.load(open(args.mapping, encoding="utf-8")) if args.mapping else None
    rows = []

    if args.csv:
        rows = load_csv(args.input)
    else:
        p = Path(args.input)
        files = sorted(p.glob("**/*.json")) if p.is_dir() else [p]
        for fp in files:
            try:
                items = load_contract(fp)
            except Exception as e:  # noqa: BLE001
                rows.append({"name": f"[解析失败] {fp.name}", "qty": None, "unit": "", "bucket": "review",
                             "confidence": 0, "src": str(fp), "err": str(e)})
                continue
            for c, parent in items:
                name = str(pick(c, ["category", "name", "text", "label", "type"]) or "").strip()
                q = pick(c, QTY_KEYS)
                try:
                    q = float(q) if q is not None else None
                except (TypeError, ValueError):
                    q = None
                unit = pick(c, UNIT_KEYS) or ""
                pk = (parent.get("project_key") if isinstance(parent, dict) else None) or {}
                rows.append(
                    {
                        "name": name,
                        "qty": q,
                        "unit": unit,
                        "building": pk.get("building", "") if isinstance(pk, dict) else "",
                        "floor": pk.get("floor", "") if isinstance(pk, dict) else "",
                        "bucket": c.get("_bucket", "main"),
                        "confidence": c.get("confidence", ""),
                        "src": f"{fp.name}",
                        "review_required": c.get("review_required", False),
                    }
                )

    agg = defaultdict(float)
    detail = []
    for r in rows:
        key = classify(r["name"], r.get("unit"), mapping)
        r["key"] = key or ""
        ok = r["bucket"] != "review" and not r.get("review_required") and r.get("qty") is not None
        if ok and key:
            agg[key] += r["qty"]
        detail.append(r)

    out = {k: round(v, 2) for k, v in agg.items()}
    out["_meta"] = {
        "source": str(args.input),
        "final_quantity": False,
        "note": "计划口径候选量，不得用于结算/对量/报价；来源于识图契约或手工清单，需回图核对",
        "candidates_total": len(rows),
        "review_required": sum(1 for r in detail if r["bucket"] == "review" or r.get("review_required")),
        "qty_missing": sum(1 for r in detail if r.get("qty") is None),
        "unmapped": sum(1 for r in detail if not r["key"]),
    }
    with open(args.output, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)

    print(f"已生成 {args.output}")
    for k in sorted(agg):
        print(f"  {k:24s} {agg[k]:,.2f}")
    m = out["_meta"]
    print(f"候选 {m['candidates_total']} 条｜需回图 {m['review_required']}｜缺量 {m['qty_missing']}｜未归类 {m['unmapped']}")
    print("口径：final_quantity=false，仅供工期计划使用，不得用于结算")

    if args.xlsx:
        wb = Workbook()
        ws = wb.active
        ws.title = "核对清单"
        cols = ["序号", "分项/分类", "工程量", "单位", "楼栋", "楼层", "归入口径键", "置信度", "是否需回图", "来源"]
        for i, (h, w) in enumerate(zip(cols, [6, 34, 12, 8, 12, 10, 22, 9, 10, 34]), 1):
            c = ws.cell(1, i, h)
            c.font = Font(bold=True, size=10)
            c.fill = PatternFill("solid", fgColor="D9E2F3")
            c.alignment = Alignment(horizontal="center", wrap_text=True)
            ws.column_dimensions[get_column_letter(i)].width = w
        thin = Side(style="thin", color="BFBFBF")
        bd = Border(left=thin, right=thin, top=thin, bottom=thin)
        for i, r in enumerate(detail, 2):
            vals = [i - 1, r["name"], r.get("qty"), r.get("unit", ""), r.get("building", ""),
                    r.get("floor", ""), r.get("key", "") or "⚠未归类",
                    r.get("confidence", ""), "是" if r["bucket"] == "review" or r.get("review_required") else "",
                    r.get("src", "")]
            for c, v in enumerate(vals, 1):
                cell = ws.cell(i, c, v)
                cell.border = bd
                cell.font = Font(size=9)
                if c == 7 and not r.get("key"):
                    cell.fill = PatternFill("solid", fgColor="FFF2CC")

        ws2 = wb.create_sheet("口径汇总")
        ws2.column_dimensions["A"].width = 26
        ws2.column_dimensions["B"].width = 18
        ws2["A1"] = "计划口径工程量汇总"
        ws2["A1"].font = Font(bold=True, size=12)
        ws2["A3"] = "口径键"
        ws2["B3"] = "合计"
        for c in ("A3", "B3"):
            ws2[c].font = Font(bold=True)
            ws2[c].fill = PatternFill("solid", fgColor="D9E2F3")
        for i, k in enumerate(sorted(agg), 4):
            ws2.cell(i, 1, k)
            ws2.cell(i, 2, round(agg[k], 2))
        r0 = 5 + len(agg)
        ws2.cell(r0, 1, "final_quantity = false，仅供工期计划使用，不得用于结算").font = Font(
            size=9, color="C00000", bold=True)
        wb.save(args.xlsx)
        print(f"已生成 {args.xlsx}")


if __name__ == "__main__":
    import cli
    import sys
    sys.exit(cli.run(main))
