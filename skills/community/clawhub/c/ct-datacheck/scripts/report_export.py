#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
report_export.py — QC 报告多格式导出 + CORE/P21 官方规则 ID 对齐
(ct-datacheck · B 项 · 纯本地零联网；xlsx 为可选依赖)

定位：datacheck_build.py 已产出 qc_issues.csv / qc_report.json；本脚本补齐：
  - --format json：规范化 JSON 报告（逐 issue 附 P21/CORE 官方规则 ID 映射，
    取自 references/p21_rule_map.json 的 map/snapshot，缺失如实留空不编造）。
  - --format xlsx：XLSX 审阅版（openpyxl 为可选依赖，未安装则明确报错并保持 CSV 兼容）。
  - --format csv：直通增强版（加 core_rule_ids 列）。

CLI:
  python scripts/report_export.py --issues out/qc/qc_issues.csv --format json --out out/qc/qc_report_aligned.json
  python scripts/report_export.py --issues out/qc/qc_issues.csv --format xlsx --out out/qc/qc_report.xlsx
退出码：0=成功；1=无可写行；2=参数/依赖错误。
"""
import argparse
import csv
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
P21_MAP_PATH = os.path.join(HERE, "..", "references", "p21_rule_map.json")


def load_rule_map():
    """DC → P21/CORE 官方 ID 映射（软依赖：缺失时返回空表不报错）。"""
    try:
        with open(P21_MAP_PATH, encoding="utf-8") as f:
            doc = json.load(f)
    except Exception:
        return {}, {}
    snap = {s.get("code"): s.get("message", "") for s in doc.get("snapshot", {}).values()}
    return doc.get("map", {}), snap


def read_issues(path):
    with open(path, newline="", encoding="utf-8-sig") as f:
        rdr = csv.DictReader(f)
        return list(rdr), [h.upper() for h in (rdr.fieldnames or [])]


def align_issues(issues, rule_map, snapshot):
    """为每条 issue 附加 p21_rules / core_ids（不编造，缺失留空）。"""
    out = []
    for r in issues:
        rid = (r.get("RULE_ID") or r.get("rule_id") or "").strip()
        refs = rule_map.get(rid, [])
        codes = [x.get("code", "") for x in refs if x.get("code")]
        row = dict(r)
        row["P21_RULES"] = ";".join(codes)
        row["P21_MESSAGES"] = ";".join(filter(None, (snapshot.get(c, "") for c in codes)))
        out.append(row)
    return out


def export_json(rows, out_path):
    doc = {"metadata": {"source": "datacheck_build.py qc_issues.csv",
                        "rule_map": os.path.relpath(P21_MAP_PATH, HERE),
                        "note": "P21/CORE ID 为语义映射（exact/related 见 p21_rule_map.json），"
                                "不冒充官方全量校验结果"},
           "n_issues": len(rows), "issues": rows}
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(doc, f, ensure_ascii=False, indent=2)


def export_xlsx(rows, out_path):
    try:
        from openpyxl import Workbook  # 可选依赖（implementation 明示 xlsx 可选）
    except ImportError:
        print("ERROR --format xlsx 需要 openpyxl（可选依赖未安装）：\n"
              "  C:/Tools/anaconda3/python.exe -m pip install openpyxl\n"
              "  或改用 --format json|csv（默认 CSV 兼容）", file=sys.stderr)
        return 2
    wb = Workbook()
    ws = wb.active
    ws.title = "QC Issues"
    header = list(rows[0].keys()) if rows else []
    ws.append(header)
    for r in rows:
        ws.append([r.get(h, "") for h in header])
    ws.freeze_panes = "A2"
    wb.save(out_path)
    return 0


def export_csv(rows, out_path, header):
    with open(out_path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=header, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


def main(argv=None):
    ap = argparse.ArgumentParser(description="QC 报告导出（JSON/XLSX/CSV + CORE 规则 ID 对齐）")
    ap.add_argument("--issues", required=True, help="qc_issues.csv 路径")
    ap.add_argument("--format", choices=["json", "xlsx", "csv"], default="json")
    ap.add_argument("--out", required=True, help="输出路径")
    args = ap.parse_args(argv)

    if not os.path.exists(args.issues):
        print(f"ERROR --issues 不存在: {args.issues}", file=sys.stderr)
        return 2
    issues, _ = read_issues(args.issues)
    rule_map, snapshot = load_rule_map()
    rows = align_issues(issues, rule_map, snapshot)
    header = list(rows[0].keys()) if rows else []
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)

    if args.format == "json":
        export_json(rows, args.out)
    elif args.format == "xlsx":
        rc = export_xlsx(rows, args.out)
        if rc:
            return rc
    else:
        export_csv(rows, args.out, header)
    aligned = sum(1 for r in rows if r.get("P21_RULES"))
    print(f"[OK] {args.format.upper()} 已写出: {args.out}（{len(rows)} 条；"
          f"含 P21/CORE ID 对齐 {aligned} 条，映射缺失如实留空）")
    return 0 if rows or args.format == "json" else 1


if __name__ == "__main__":
    sys.exit(main())
