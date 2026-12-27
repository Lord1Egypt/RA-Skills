#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
build_rule_registry.py — 统一规则注册表生成 (P2-1)

设计纪律（对齐方案 5.6）：
- 将 adam_rule_contracts.yaml（内部业务契约，管「推导语义正确性」）与
  Pinnacle 21 ADaM 规则（外部机构规则，管「递交合规性」）合并为统一注册表视图。
- 两类规则分区呈现（避免权威性混淆）；内部契约可编辑、P21 规则只读快照。
- schema 参考 CDISC CORE 的 YAML 规则格式（id / severity / authorities / scope 结构化表达）。
- 纯标准库 + PyYAML（ct-adam 既有依赖）；不联网。

输出：references/rule_registry.json（机读，供引擎与报告消费）。
CLI:
  python scripts/build_rule_registry.py
  python scripts/build_rule_registry.py --out references/rule_registry.json
"""
import argparse
import json
import os
import sys

try:
    import yaml
except ImportError:
    sys.stderr.write("[build_rule_registry] 需 PyYAML（ct-adam 既有依赖）；未安装则无法解析契约\n")
    raise

HERE = os.path.dirname(os.path.abspath(__file__))
REF = os.path.join(HERE, "..", "references")
P21_JSON = os.path.join(REF, "pinnacle21_validation_rules", "ADaM.json")
CONTRACT_YAML = os.path.join(REF, "adam_rule_contracts.yaml")
DEFAULT_OUT = os.path.join(REF, "rule_registry.json")
SNAPSHOT_DATE = "2026-10-14"


def load_p21_rules():
    data = json.load(open(P21_JSON, encoding="utf-8"))["data"]
    out = []
    for r in data:
        sev = {m: r.get(f"severity-{m}", "N/A") for m in ("fda", "pmda", "nmpa")}
        authorities = [m.upper() for m in ("fda", "pmda", "nmpa")
                      if r.get(f"severity-{m}", "N/A") != "N/A"]
        out.append({
            "id": r["code"],
            "severity": sev,
            "authorities": authorities,
            "scope": r.get("domains"),
            "message": r.get("message"),
            "source": "Pinnacle21-ADaM",
            "snapshot": SNAPSHOT_DATE,
        })
    return out


def load_internal_contracts():
    doc = yaml.safe_load(open(CONTRACT_YAML, encoding="utf-8"))
    out = []
    for ds, dinfo in (doc.get("datasets") or {}).items():
        for rule in (dinfo.get("rules") or []):
            chk = rule.get("check") or {}
            out.append({
                "id": rule.get("id"),
                "severity": rule.get("severity"),
                "variables": rule.get("variables"),
                "scope": ds,
                "description": rule.get("title"),
                "type": chk.get("type"),
                "source": "internal-ct-adam",
                "reference": rule.get("reference"),
            })
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description="统一规则注册表生成 (P2-1)")
    ap.add_argument("--out", default=DEFAULT_OUT)
    ap.add_argument("--p21", default=P21_JSON)
    ap.add_argument("--contract", default=CONTRACT_YAML)
    args = ap.parse_args(argv)

    p21 = load_p21_rules()
    internal = load_internal_contracts()
    reg = {
        "schema": "ct-adam-rule-registry/1.0",
        "version": 1,
        "generated": "2026-10-16",
        "note": ("统一规则注册表：内部业务契约（ct-adam 推导语义正确性）"
                 "× 外部机构规则（Pinnacle 21 递交合规性）。两类分区呈现，"
                 "避免权威性混淆；schema 参考 CDISC CORE YAML（id/severity/authorities/scope）。"),
        "p21_rules": p21,
        "internal_contracts": internal,
    }
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(reg, f, ensure_ascii=False, indent=2)
    sys.stderr.write(f"[build_rule_registry] 已生成 {args.out}："
                     f"P21 规则 {len(p21)} 条，内部契约 {len(internal)} 条\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
