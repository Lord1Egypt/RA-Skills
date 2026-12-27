#!/usr/bin/env python3
"""政务与企业数据字段级分类分级、脱敏策略覆盖率与空值零值分离体检器。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "政务与企业数据字段级分类分级、脱敏策略覆盖率与空值零值分离体检器"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅用于辅助筛查，不构成最终审计、定密或合规结论。"
GRADES = {"L1": "公开", "L2": "内部", "L3": "敏感", "L4": "核心涉密"}
WORDS = {
    "L4": "secret classified private_key master_key 核心涉密 涉密 私钥 密钥",
    "L3": "sensitive pii phone mobile email id_card id_number patient diagnosis password "
          "敏感 手机号 身份证 身份证号 病历 诊断 密码",
    "L2": "internal employee 内部 员工",
    "L1": "public 公开",
}
CONTROLS = {"masking": "脱敏", "encryption": "加密", "access_audit": "访问审计"}
ACTIONS = {
    "UNDER_GRADED": "复核名称与标签，按推断下限调整分级。",
    "POLICY_GAP": "补齐矩阵所列策略并验证执行记录。",
    "NULL_TO_ZERO": "核对原始缺失标记，撤销默认填零并重算汇总。",
    "ZERO_STRIPPED": "按原始文本恢复编号并核对关联关系。",
    "SHORT_ID": "核对编号宽度及原始前导零，勿直接补位。",
    "LONG_ID": "核对编号来源与宽度，避免截断。",
    "NULL_PK": "从源表补齐主键。",
    "DUPLICATE_PK": "回查首次出现行，核实后合并或更正主键。",
    "ORPHAN_FK": "同步父表键集并修复失配引用。",
    "ORDER_CONFLICT": "核对两列单位及取值，确保左列不大于右列。",
}
WARNINGS = {"SHORT_ID", "LONG_ID"}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def shape(obj, required, optional=""):
    keys = set(required.split())
    require(isinstance(obj, dict) and keys <= obj.keys() <= keys.union(optional.split()),
            f"对象字段错误，必填 {required}，可选 {optional or '无'}")


def array(items, key, required=False):
    require(isinstance(items, list) and (items or not required), f"{key} 数组无效")
    return items


def label(value):
    require(isinstance(value, str) and
            re.fullmatch(r"[a-zA-Z一-龥][a-zA-Z0-9一-龥_]{0,63}", value)
            and value.lower() not in {"nan", "inf", "infinity"}, "名称或标签无效")
    return value


def infer(name, tags):
    tokens = [f"_{word.lower()}_" for word in [name, *tags]]
    for grade, words in WORDS.items():
        if any(f"_{word}_" in token for word in words.split() for token in tokens):
            return grade
    return "L2"


def decimal_value(raw):
    if isinstance(raw, D):
        require(raw.is_finite() and raw.adjusted() < 38 and raw.as_tuple().exponent >= -18,
                "十进制数无效")
        return raw if raw else D(0)
    require(type(raw) in (str, int, D) and
            re.fullmatch(r"-?[0-9]{1,38}(?:\.[0-9]{1,18})?", str(raw)), "十进制数无效")
    value = D(raw)
    return value if value else D(0)


def cell(value, kind):
    if value is None or value == "":
        return None
    if kind == "number":
        return decimal_value(value)
    if kind == "id":
        require(isinstance(value, str) and re.fullmatch(r"[A-Za-z0-9_-]{1,128}", value),
                "编号须为非空标识字符串")
    else:
        require(isinstance(value, str) and value.strip(), "文本无效")
        value.encode("utf-8")
    return value


def schema(data):
    shape(data, "fields primary_key rows", "le")
    columns = {}
    for f in array(data["fields"], "fields", True):
        shape(f, "name type grade", "tags policies width references")
        name = label(f["name"])
        require(name not in columns, "字段名重复")
        kind = f["type"]
        require(kind in ("id", "number", "text") and f["grade"] in tuple(GRADES),
                "类型或级别无效")
        tags = [label(t) for t in array(f.get("tags", []), "tags")]
        policies = f.get("policies", {})
        shape(policies, "", " ".join(CONTROLS))
        require(all(type(v) is bool for v in policies.values()), "策略须为布尔值")
        column = dict(f, inferred=infer(name, tags), policies=policies)
        if "width" in f:
            width = f["width"]
            require(kind == "id" and type(width) is int and D(1) <= D(width) <= D(128),
                    "width 仅适用于编号，须为 1 至 128 的整数")
        if "references" in f:
            refs = array(f["references"], "references")
            require(kind == "id", "外键须为编号")
            keys = {cell(v, kind) for v in refs}
            require(None not in keys and len(keys) == len(refs), "父键为空或重复")
            column["references"] = keys
        columns[name] = column
    pk = label(data["primary_key"])
    require(pk in columns and columns[pk]["type"] == "id", "主键须引用编号列")
    seen = set()
    for pair in array(data.get("le", []), "le"):
        require(isinstance(pair, list) and len(pair) == 2 and pair[0] != pair[1]
                and all(label(k) in columns and columns[k]["type"] == "number" for k in pair)
                and tuple(pair) not in seen, "le 须为不重复的不同数值列对")
        seen.add(tuple(pair))
    return columns


def fixed(value):
    return format(value.quantize(D("0.01"), rounding=ROUND_HALF_UP), "f")


def audit(data):
    with localcontext() as ctx:
        ctx.prec = 60
        ctx.rounding = ROUND_HALF_UP
        return inspect_table(data)


def inspect_table(data):
    columns = schema(data)
    rows = array(data["rows"], "rows", True)
    matrix, findings = {}, []
    sensitive = covered = D(0)

    def flag(code, name, row=None, other=None, first=None):
        level = "WARNING" if code in WARNINGS else "CRITICAL"
        findings.append(dict(level=level, code=code, field=name, row=row,
                             other_field=other, first_row=first))
        for key in (name, other):
            if key and matrix[key]["risk"] != "CRITICAL":
                matrix[key]["risk"] = level

    for name, f in columns.items():
        effective = max(f["grade"], f["inferred"])
        gaps = []
        if effective >= "L3":
            sensitive += D(1)
            gaps = [p for p in CONTROLS if not f["policies"].get(p)]
            if not gaps:
                covered += D(1)
        matrix[name] = dict(field=name, declared=f["grade"], inferred=f["inferred"],
                            effective=effective, missing_policies=gaps, nulls=0,
                            zeros=0 if f["type"] == "number" else None, risk="OK")
        if effective > f["grade"]:
            flag("UNDER_GRADED", name)
        if gaps:
            flag("POLICY_GAP", name)

    pk, seen = data["primary_key"], {}
    for index, row in enumerate(rows, 1):
        shape(row, "values", "original")
        current, original = row["values"], row.get("original", {})
        require(isinstance(current, dict) and current.keys() == columns.keys()
                and isinstance(original, dict) and original.keys() <= columns.keys(),
                f"第 {index} 行列集合不符")
        values = {}
        for name, f in columns.items():
            kind = f["type"]
            v = values[name] = cell(current[name], kind)
            before = cell(original[name], kind) if name in original else v
            if v is None:
                matrix[name]["nulls"] += 1
                continue
            if kind == "number" and v == 0:
                matrix[name]["zeros"] += 1
                if before is None:
                    flag("NULL_TO_ZERO", name, index)
            if kind == "id":
                if (before and before.isdigit() and v.isdigit() and len(before) > len(v)
                        and before.lstrip("0") == v.lstrip("0")):
                    flag("ZERO_STRIPPED", name, index)
                elif "width" in f and len(v) != f["width"]:
                    flag("SHORT_ID" if len(v) < f["width"] else "LONG_ID", name, index)
                if "references" in f and v not in f["references"]:
                    flag("ORPHAN_FK", name, index)
        key = values[pk]
        if key is None:
            flag("NULL_PK", pk, index)
        elif key in seen:
            flag("DUPLICATE_PK", pk, index, first=seen[key])
        else:
            seen[key] = index
        for left, right in data.get("le", []):
            if None not in (values[left], values[right]) and values[left] > values[right]:
                flag("ORDER_CONFLICT", left, index, other=right)

    codes = dict.fromkeys(a["code"] for a in findings)
    critical = sum((D(1) for a in findings if a["level"] == "CRITICAL"), D(0))
    warnings = D(len(findings)) - critical
    score = max(D(0), D(100) - D(10) * critical - D(2) * warnings)
    return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, row_count=len(rows),
                sensitive_fields=int(sensitive), covered_fields=int(covered),
                coverage_pct=fixed(covered * D(100) / sensitive) if sensitive else None,
                quality_score=fixed(score), critical_count=int(critical), warning_count=int(warnings),
                field_matrix=list(matrix.values()), findings=findings,
                remediation_plan=[dict(code=c, action=ACTIONS[c]) for c in codes])


def markdown(r):
    rate = "不适用" if r["coverage_pct"] is None else r["coverage_pct"] + "%"
    lines = [f"# {TITLE}", "", f"分级、策略与评分均为{POLICY}。{NOTICE}", "",
             f"共 {r['row_count']} 行，质量分 {r['quality_score']}，严重 {r['critical_count']} 项，"
             f"警告 {r['warning_count']} 项。敏感及以上策略覆盖率 {rate}"
             f"（{r['covered_fields']}/{r['sensitive_fields']}）。", "", "## 字段风险矩阵", "",
             "|字段|声明|推断|执行级别|缺失策略|空值|零值|风险|", "|---|---|---|---|---|---:|---:|---|"]
    for m in r["field_matrix"]:
        gaps = "、".join(CONTROLS[p] for p in m["missing_policies"]) or "—"
        zeros = "—" if m["zeros"] is None else m["zeros"]
        lines.append(f"|{m['field']}|{m['declared']}|{m['inferred']}|{m['effective']}"
                     f"{GRADES[m['effective']]}|{gaps}|{m['nulls']}|{zeros}|{m['risk']}|")
    lines += ["", "## 风险明细", ""]
    for a in r["findings"]:
        pos = f"第 {a['row']} 行" if a["row"] else "字段定义"
        if a["first_row"]:
            pos += f"（首次见第 {a['first_row']} 行）"
        if a["other_field"]:
            pos += f"（大于 {a['other_field']}）"
        lines.append(f"- **{a['level']}** {a['code']}　{a['field']}　{pos}")
    lines += ["", "## 整改计划", ""]
    lines.extend(f"- {p['code']}　{p['action']}" for p in r["remediation_plan"])
    if not r["findings"]:
        lines.append("未发现规则命中，无待整改项。")
    return "\n".join(lines)


def demo():
    return dict(primary_key="sample_id", le=[["online", "total"]],
                fields=[dict(name="sample_id", type="id", grade="L2", width=4),
                        dict(name="zone", type="id", grade="L2", references=["A"]),
                        dict(name="archive", type="text", grade="L3", tags=["涉密"],
                             policies=dict(encryption=True)),
                        dict(name="diagnosis", type="text", grade="L3",
                             policies=dict(masking=True, encryption=True, access_audit=True)),
                        dict(name="online", type="number", grade="L2"),
                        dict(name="total", type="number", grade="L2")],
                rows=[dict(values=dict(sample_id="0001", zone="A", archive=None,
                                       diagnosis=None, online=0, total=3)),
                      dict(values=dict(sample_id="0001", zone="B", archive=None,
                                       diagnosis=None, online=2, total=0), original=dict(total=None)),
                      dict(values=dict(sample_id="02", zone="A", archive=None,
                                       diagnosis=None, online=None, total=2))])


def unique(pairs):
    obj = dict(pairs)
    require(len(obj) == len(pairs), "JSON 键重复")
    return obj


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, "[ERROR] 参数无效，请使用 --help 查看用法\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="严重风险返回 2")
    args = parser.parse_args(argv)
    try:
        data = demo() if args.demo else json.loads(
            args.input.read_text(encoding="utf-8-sig"), object_pairs_hook=unique,
            parse_float=decimal_value, parse_constant=decimal_value)
        report = audit(data)
    except (OSError, UnicodeError, RecursionError, DecimalException, json.JSONDecodeError):
        print("[ERROR] 文件不可读或 JSON 无效", file=sys.stderr)
        return 1
    except ValueError as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2) if args.format == "json"
          else markdown(report))
    return 2 if args.strict_exit and report["critical_count"] else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main())
