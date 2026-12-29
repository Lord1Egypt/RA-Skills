#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""EMC 历史整改案例库查询与端口—条款映射模板生成/核验（纯标准库，离线）。

铁律：
- 案例库证据档位只标 [自述] / [基线]，不编造实验室实测整改前后 dB 数值；
- 端口映射模板一律 limitValue=null、standardClause=null、sourcePage=null（不内置 GB/T 18268.1-2025 未经官方文本确认的限值数字）；
- port-verify 检查人工填写后的矩阵：凡填了非空 limitValue 的行，必须有数值（拒布尔）、单位、standardClause 与 sourcePage。
"""
from __future__ import annotations

import argparse
import io
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
CASES_DB = os.path.join(HERE, "..", "references", "emc-rectification-cases.json")
PORT_TYPES = ("power_ac", "power_dc", "signal_io", "enclosure")
TEST_ITEMS_BY_PORT = {
    "power_ac": ["CE", "RE_via_cable", "ESD", "EFT", "SURGE", "CS", "DIP"],
    "power_dc": ["CE", "ESD", "EFT", "SURGE", "CS", "DIP"],
    "signal_io": ["CE_cable", "RE_cable", "ESD", "EFT", "SURGE", "CS"],
    "enclosure": ["RE", "ESD", "RS"],
}
LIMITS = [
    "案例库中的统计与经验比例按证据档位标注（[基线] 为总纲转引统计/通用经验，[自述] 为外部自述经验），未独立复核原始检测报告样本口径。",
    "本工具不内置 GB/T 18268.1-2025 法定限值数字；limitValue 为空属正常模板状态，绝不能把模板输出直接当法定合格判据。",
    "端口—条款映射须由熟悉产品分类的工程师对照正式标准文本填写；预合规整改不替代法定认证试验。",
]


def _wrap(cmd, errors, warnings, extra, unverified):
    out = {
        "command": cmd,
        "summary": {"errors": len(errors), "warnings": len(warnings)},
        "errors": errors,
        "warnings": warnings,
        "unverified": list(unverified or []),
        "limitations": list(LIMITS),
        "riskLabel": "Read-Only / Headless",
    }
    out.update(extra or {})
    return out


def query_cases(db: dict, category: str | None = None, evidence_level: str | None = None) -> list:
    out = []
    for c in db.get("cases", []):
        if category and c.get("category") != category:
            continue
        if evidence_level and c.get("evidenceLevel") != evidence_level:
            continue
        out.append(c)
    return out


def build_port_template(ports: list[str]) -> dict:
    rows = []
    for pt in ports:
        if pt not in PORT_TYPES:
            raise ValueError(f"未知端口类型 {pt!r}（合法值：{', '.join(PORT_TYPES)}）")
        for item in TEST_ITEMS_BY_PORT[pt]:
            rows.append({
                "portType": pt,
                "testItem": item,
                "standardClause": None,
                "limitValue": None,
                "limitUnit": None,
                "sourcePage": None,
                "performanceCriterion": None,
                "fillStatus": "REQUIRES_OFFICIAL_STANDARD_TEXT",
            })
    return {
        "templateKind": "emc-port-clause-matrix/v1",
        "standardName": "GB/T 18268.1-2025（正式标准文本核对后填写）",
        "rowCount": len(rows),
        "rows": rows,
        "note": "模板所有 limitValue 刻意为 null（不预填未经核实的限值数字）；填写后请运行 port-verify 核对来源三要素。",
        "riskLabel": "Read-Only / Headless",
    }


def verify_port_matrix(data: dict) -> dict:
    errors, warnings, unverified = [], [], []
    rows = data.get("rows")
    if not isinstance(rows, list) or not rows:
        errors.append({"code": "EMC-MATRIX-EMPTY", "detail": "矩阵 JSON 缺非空 rows 数组"})
        return _wrap("port-verify", errors, warnings, {"filledLimitCount": 0}, unverified)
    filled = 0
    for i, r in enumerate(rows):
        tag = f"rows[{i}]({r.get('portType', '?')}/{r.get('testItem', '?')})"
        if r.get("portType") not in PORT_TYPES:
            errors.append({"code": "EMC-PORT-INVALID", "detail": f"{tag} portType 非法"})
            continue
        lv = r.get("limitValue")
        if lv is None:
            unverified.append(f"{tag} 尚未填法定限值（fillStatus={r.get('fillStatus', 'UNSPECIFIED')}）——未判定，不计入通过")
            continue
        if isinstance(lv, bool) or not isinstance(lv, (int, float)) or lv < 0:
            errors.append({"code": "EMC-LIMIT-BAD-NUMBER", "detail": f"{tag} limitValue 必须是非负数值且不能是布尔值：{lv!r}"})
            continue
        missing_src = []
        if not str(r.get("standardClause") or "").strip():
            missing_src.append("standardClause")
        if not r.get("sourcePage") and r.get("sourcePage") != 0:
            missing_src.append("sourcePage")
        if not str(r.get("limitUnit") or "").strip():
            missing_src.append("limitUnit")
        if missing_src:
            errors.append({"code": "EMC-LIMIT-UNSOURCED",
                           "detail": f"{tag} 填了限值 {lv} 但缺来源字段：{', '.join(missing_src)}——拒绝无出处的限值数字"})
            continue
        filled += 1
        pc = r.get("performanceCriterion")
        if pc is not None and pc not in ("A", "B", "C"):
            errors.append({"code": "EMC-PERF-CRIT-INVALID", "detail": f"{tag} performanceCriterion 只能是 A/B/C 或 null，收到 {pc!r}"})
    return _wrap("port-verify", errors, warnings, {"totalRows": len(rows), "filledLimitCount": filled},
                 unverified)


def main(argv=None):
    ap = argparse.ArgumentParser(description="EMC 整改案例库与端口—条款映射矩阵工具")
    ap.add_argument("--selftest", action="store_true")
    sub = ap.add_subparsers(dest="cmd")
    c = sub.add_parser("cases", help="按测试类别/证据档位查询整改案例库")
    c.add_argument("--category", default=None, choices=["RE", "CE", "ESD", "EFT", "SURGE", "RS", "CS", "DIP"])
    c.add_argument("--evidence-level", default=None, choices=["[基线]", "[自述]"])
    c.add_argument("--out", default=None)

    pt = sub.add_parser("port-template", help="生成端口—条款映射填空模板（限值全为 null，不含法定限值数字）")
    pt.add_argument("--ports", default=",".join(PORT_TYPES), help="逗号分隔端口集合：power_ac,power_dc,signal_io,enclosure")
    pt.add_argument("--out", default=None)

    pv = sub.add_parser("port-verify", help="核验填好的端口矩阵：有限值必须有单位/条款号/来源页码")
    pv.add_argument("--matrix", required=True)
    pv.add_argument("--out", default=None)
    args = ap.parse_args(argv)
    if args.selftest:
        t = build_port_template(["power_ac"])
        assert t["rowCount"] == len(TEST_ITEMS_BY_PORT["power_ac"])
        assert all(r["limitValue"] is None for r in t["rows"])
        assert verify_port_matrix(t)["summary"]["errors"] == 0
        assert verify_port_matrix(t)["unverified"], "全 null 模板必须列 unverified，不能报零缺口"
        print("selftest OK (emc_case_port)")
        return 0
    try:
        out_path = getattr(args, "out", None)
        if args.cmd == "cases":
            db = json.load(io.open(CASES_DB, encoding="utf-8"))
            rows = query_cases(db, args.category, args.evidence_level)
            out = {"category": args.category, "caseCount": len(rows), "cases": rows, "limitations": list(LIMITS),
                   "riskLabel": "Local-File-Write" if out_path else "Read-Only / Headless"}
            rc = 0
        elif args.cmd == "port-template":
            out = build_port_template([p.strip() for p in args.ports.split(",") if p.strip()])
            out["riskLabel"] = "Local-File-Write" if out_path else "Read-Only / Headless"
            rc = 0
        elif args.cmd == "port-verify":
            data = json.load(io.open(args.matrix, encoding="utf-8-sig"))
            out = verify_port_matrix(data)
            out["riskLabel"] = "Local-File-Write" if out_path else "Read-Only / Headless"
            rc = 1 if out["summary"]["errors"] else 0
        else:
            ap.print_help()
            return 2
        if out_path:
            io.open(out_path, "w", encoding="utf-8", newline="\n").write(json.dumps(out, ensure_ascii=False, indent=2) + "\n")
            rb = json.load(io.open(out_path, encoding="utf-8"))
            if args.cmd == "port-verify":
                assert rb["summary"]["errors"] == out["summary"]["errors"], "A1 回读 errors 不一致"
            elif args.cmd == "cases":
                assert rb["caseCount"] == len(out["cases"]), "A1 回读 caseCount 不一致"
            out["writtenFile"] = out_path
            out["readBackVerified"] = True
        print(json.dumps(out, ensure_ascii=False, indent=2))
        return rc
    except (OSError, ValueError, KeyError, json.JSONDecodeError) as e:
        print(json.dumps({"error": str(e), "riskLabel": "Read-Only / Headless"}, ensure_ascii=False))
        return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
