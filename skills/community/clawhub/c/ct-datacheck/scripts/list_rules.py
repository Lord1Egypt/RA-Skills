#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
list_rules.py -- 导出全部规则（内置 DC/CORE 规则 + 用户自定义 CORE 风格规则）为
Markdown 文档。零依赖、离线可用（B 档·不出域）。

用法：
  python scripts/list_rules.py                      # 打印到 stdout
  python scripts/list_rules.py --out <DIR>          # 写出 <DIR>/rules_doc.md
  python scripts/list_rules.py --rules spec.json --out <DIR>
"""
import os
import sys
import json
import argparse

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)


def _builtin_rows():
    """从主引擎登记表中取出内置规则（id/name/type/severity/description）。"""
    import datacheck_build as dcb
    rows = []
    for rid, (_, desc, sev) in dcb.RULES.items():
        if rid.startswith("DC.0"):
            rtype = "单域 (single)"
        elif rid.startswith("DC.1"):
            rtype = "跨域 (cross)"
        elif rid.startswith("DC.2"):
            rtype = "通用数据质量 (quality)"
        else:
            rtype = "CORE 引擎"
        rows.append({
            "id": rid,
            "name": desc,
            "type": rtype,
            "severity": sev,
            "description": desc,
        })
    return rows


def _user_rows(rules_path):
    if not rules_path:
        return []
    with open(rules_path, encoding="utf-8") as f:
        data = json.load(f)
    if isinstance(data, dict) and "rules" in data:
        objs = data["rules"]
    elif isinstance(data, list):
        objs = data
    else:
        objs = []
    rows = []
    for o in objs:
        rows.append({
            "id": o.get("core_id", ""),
            "name": o.get("rule", ""),
            "type": o.get("check_type", ""),
            "severity": o.get("severity", ""),
            "description": o.get("rule", ""),
        })
    return rows


def build_markdown(builtin_rows, user_rows):
    lines = []
    lines.append("# ct-datacheck 规则文档")
    lines.append("")
    lines.append("内置规则合计：**%d** 条" % len(builtin_rows))
    if user_rows:
        lines.append("用户自定义规则：**%d** 条" % len(user_rows))
    lines.append("")
    lines.append("## 内置规则（DC / CORE）")
    lines.append("")
    lines.append("| id | name | type | severity | description |")
    lines.append("| --- | --- | --- | --- | --- |")
    for r in builtin_rows:
        lines.append("| %s | %s | %s | %s | %s |"
                     % (r["id"], r["name"], r["type"], r["severity"], r["description"]))
    if user_rows:
        lines.append("")
        lines.append("## 用户自定义规则（CORE 风格）")
        lines.append("")
        lines.append("| id | name | type | severity | description |")
        lines.append("| --- | --- | --- | --- | --- |")
        for r in user_rows:
            lines.append("| %s | %s | %s | %s | %s |"
                         % (r["id"], r["name"], r["type"], r["severity"], r["description"]))
    lines.append("")
    return "\n".join(lines)


def main(argv=None):
    ap = argparse.ArgumentParser(description="导出全部规则为 Markdown 文档")
    ap.add_argument("--rules", default=None, help="用户自定义规则 JSON（可选，--rules 格式）")
    ap.add_argument("--out", default=None, help="输出目录；提供则写入 rules_doc.md，否则打印到 stdout")
    args = ap.parse_args(argv)
    builtin = _builtin_rows()
    user = _user_rows(args.rules)
    md = build_markdown(builtin, user)
    if args.out:
        os.makedirs(args.out, exist_ok=True)
        out_path = os.path.join(args.out, "rules_doc.md")
        with open(out_path, "w", encoding="utf-8") as f:
            f.write(md)
        print("OK: 规则文档已写出：%s" % out_path)
    else:
        print(md)
    return 0


if __name__ == "__main__":
    sys.exit(main())
