#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
reconcile.py — 双编程产出 issue 集逐条比对（ct-update 建议 ct-datacheck::E）

问题：递交前两份独立编程产出的 qc_issues.csv 只能人工 diff，无法自动给出
「仅 A 有 / 仅 B 有 / 值不一致 / 完全一致」四象限差异表。

核心 API：
  load_issues(path) -> list[dict]        # 列名校验后读取
  reconcile_issues(rows_a, rows_b, key_fields=..., value_fields=...) -> dict
CLI：
  python reconcile.py --a <dir_or_csv> --b <dir_or_csv> --out <dir>
"""

import argparse
import csv
import json
import os
import sys

# 复用 datacheck_build 的 IO 与路径安全门（避免重复实现与安全漂移）
try:
    from datacheck_build import _read_csv, _check_path
except Exception:  # 独立运行时回退到等价最小实现
    import re
    _SAFE_PATH_RE = re.compile(r'^[\w./\\\\:-]+$')

    def _check_path(p, label):
        if not _SAFE_PATH_RE.match(p):
            sys.exit("[拒绝] %s 路径含非法字符：%s" % (label, p))
        return p

    def _read_csv(path):
        with open(path, newline='', encoding='utf-8-sig') as f:
            return list(csv.DictReader(f))


KEY_FIELDS = ('rule_id', 'domain', 'usubjid', 'variable')
VALUE_FIELDS = ('severity', 'message')


def _resolve_csv(arg, label):
    """arg 可为目录（取其中 qc_issues.csv）或 csv 文件本身。"""
    p = _check_path(arg, label)
    if os.path.isdir(p):
        cand = os.path.join(p, "qc_issues.csv")
        if not os.path.exists(cand):
            raise FileNotFoundError("目录 %s 下未找到 qc_issues.csv" % p)
        return cand
    return p


def load_issues(path):
    """读取 qc_issues.csv 并做列名校验；缺关键列给出清晰错误而非 KeyError。"""
    rows = _read_csv(path)
    if rows:
        cols = set(rows[0].keys())
        missing = [k for k in KEY_FIELDS if k not in cols]
        if missing:
            raise ValueError("qc_issues.csv 缺列：%s（现有：%s）" % (missing, sorted(cols)))
    return rows


def _key(r, key_fields):
    return tuple((r.get(k) or "").strip() for k in key_fields)


def reconcile_issues(rows_a, rows_b, key_fields=KEY_FIELDS, value_fields=VALUE_FIELDS):
    """四象限差异比对。

    返回 dict: {only_in_a, only_in_b, matched, value_mismatch, summary}
      only_in_a / only_in_b: 仅单侧存在的 key 列表
      matched: 双侧存在且 value_fields 全同的 key 列表
      value_mismatch: 双侧存在但某些 value_field 不同的明细（含字段/A值/B值）
    """
    idx_a = {_key(r, key_fields): r for r in rows_a}
    idx_b = {_key(r, key_fields): r for r in rows_b}
    keys_a = set(idx_a)
    keys_b = set(idx_b)

    only_in_a = sorted(keys_a - keys_b)
    only_in_b = sorted(keys_b - keys_a)
    matched, value_mismatch = [], []
    for k in sorted(keys_a & keys_b):
        ra, rb = idx_a[k], idx_b[k]
        diffs = []
        for vf in value_fields:
            va, vb = ra.get(vf), rb.get(vf)
            if (va or "") != (vb or ""):
                diffs.append({"field": vf, "a": va, "b": vb})
        if diffs:
            value_mismatch.append({"key": list(k), "diffs": diffs})
        else:
            matched.append(list(k))

    summary = {
        "n_a": len(rows_a), "n_b": len(rows_b),
        "only_in_a": len(only_in_a), "only_in_b": len(only_in_b),
        "matched": len(matched), "value_mismatch": len(value_mismatch),
    }
    return {
        "only_in_a": [list(k) for k in only_in_a],
        "only_in_b": [list(k) for k in only_in_b],
        "matched": matched,
        "value_mismatch": value_mismatch,
        "summary": summary,
    }


def _main():
    ap = argparse.ArgumentParser(description="双编程 qc_issues 比对")
    ap.add_argument("--a", required=True, help="编程 A 的目录或 qc_issues.csv")
    ap.add_argument("--b", required=True, help="编程 B 的目录或 qc_issues.csv")
    ap.add_argument("--out", required=True, help="输出目录（写 reconcile_*.csv）")
    a = ap.parse_args()

    rows_a = load_issues(_resolve_csv(a.a, "A"))
    rows_b = load_issues(_resolve_csv(a.b, "B"))
    res = reconcile_issues(rows_a, rows_b)

    out = _check_path(a.out, "out")
    os.makedirs(out, exist_ok=True)
    # 仅 A / 仅 B
    with open(os.path.join(out, "reconcile_only_a.csv"), "w", newline='', encoding='utf-8') as f:
        w = csv.writer(f); w.writerow(list(KEY_FIELDS) + ["note"])
        for k in res["only_in_a"]:
            w.writerow(list(k) + ["仅 A 有"])
    with open(os.path.join(out, "reconcile_only_b.csv"), "w", newline='', encoding='utf-8') as f:
        w = csv.writer(f); w.writerow(list(KEY_FIELDS) + ["note"])
        for k in res["only_in_b"]:
            w.writerow(list(k) + ["仅 B 有"])
    with open(os.path.join(out, "reconcile_mismatch.csv"), "w", newline='', encoding='utf-8') as f:
        w = csv.writer(f); w.writerow(list(KEY_FIELDS) + ["field", "value_a", "value_b"])
        for m in res["value_mismatch"]:
            for d in m["diffs"]:
                w.writerow(list(m["key"]) + [d["field"], d["a"], d["b"]])
    with open(os.path.join(out, "reconcile_summary.json"), "w", encoding='utf-8') as f:
        json.dump(res["summary"], f, ensure_ascii=False, indent=2)
    print("[完成] 四象限比对：", res["summary"])
    return 0


if __name__ == "__main__":
    sys.exit(_main())
