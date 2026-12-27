#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把连接器返回的企业名单 JSON 整理成 CSV（UTF-8 BOM）。

用法：
  python3 build_csv.py --input rows.json --out leads.csv
  cat rows.json | python3 build_csv.py --out leads.csv

输入：JSON 数组（或 {"rows":[...]}），每个对象可使用中文字段或常见英文别名：
  企业名称/name/company, 统一社会信用代码/credit_code, 经营状态/status,
  法定代表人/legal_rep, 注册资本/reg_capital, 成立日期/establish_date,
  参保人数/insured_count, 联系电话/电话/phone/telephone,
  邮箱/email/mail, 注册地址/address, 地区/region, 行业/industry,
  数据来源/source, 备注/note
缺失字段留空（不编造数据）。
"""
import argparse
import csv
import json
import sys
from pathlib import Path

COLUMNS = [
    ("企业名称", ["企业名称", "name", "company", "公司名称"]),
    ("统一社会信用代码", ["统一社会信用代码", "credit_code", "信用代码"]),
    ("经营状态", ["经营状态", "status"]),
    ("法定代表人", ["法定代表人", "legal_rep", "法人"]),
    ("注册资本", ["注册资本", "reg_capital", "capital"]),
    ("成立日期", ["成立日期", "establish_date", "成立年份", "regyear"]),
    ("参保人数", ["参保人数", "insured_count"]),
    ("联系电话", ["联系电话", "电话", "phone", "telephone", "tel"]),
    ("邮箱", ["邮箱", "email", "mail"]),
    ("注册地址", ["注册地址", "地址", "address"]),
    ("地区", ["地区", "region"]),
    ("行业", ["行业", "industry"]),
    ("数据来源", ["数据来源", "source"]),
    ("备注", ["备注", "note", "remark"]),
]


def pick(row, aliases):
    for k in aliases:
        if k in row and row[k] is not None:
            v = row[k]
            if isinstance(v, list):
                v = " / ".join(str(x) for x in v if str(x).strip())
            v = str(v).strip()
            if v != "":
                return v
    return ""


def load_rows(path):
    if path:
        raw = Path(path).read_text(encoding="utf-8-sig")
    else:
        raw = sys.stdin.read()
    data = json.loads(raw)
    if isinstance(data, dict):
        for k in ("rows", "items", "data", "list"):
            if isinstance(data.get(k), list):
                data = data[k]
                break
    if not isinstance(data, list):
        raise SystemExit("输入 JSON 需为企业数组，或包含 rows/items/data 数组的对象")
    return [r for r in data if isinstance(r, dict)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", help="输入 JSON 文件（不传则读 stdin）")
    ap.add_argument("--out", required=True, help="输出 CSV 路径")
    args = ap.parse_args()
    rows = load_rows(args.input)
    out = Path(args.out).expanduser().resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    with_phone = with_email = 0
    with open(out, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow([c[0] for c in COLUMNS])
        for r in rows:
            vals = [pick(r, c[1]) for c in COLUMNS]
            rec = dict(zip([c[0] for c in COLUMNS], vals))
            if rec["联系电话"]:
                with_phone += 1
            if rec["邮箱"]:
                with_email += 1
            w.writerow(vals)
    print(json.dumps({
        "ok": True, "file": str(out), "rows": len(rows),
        "with_phone": with_phone, "with_email": with_email,
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
