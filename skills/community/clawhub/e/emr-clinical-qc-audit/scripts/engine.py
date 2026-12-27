#!/usr/bin/env python3
"""脱敏单次住院电子病历辅助质控。"""

import argparse
import json
import re
import sys
from datetime import datetime
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "医院电子病历内涵质控逻辑冲突、核心制度缺失与扣分循证核验器"
NOTICE = "仅供辅助质控筛查，非最终审计结论，不构成临床诊断或医疗建议。请人工复核原始记录。"
POLICY = "拟议 / PENDING_POLICY_PARAM"
ZERO = D("0")
BASE = D("100")
RULES = {
    "TIME": ("CRITICAL", D("10"), "出院早于入院"),
    "SEX": ("CRITICAL", D("5"), "登记性别与诊断适用标记冲突"),
    "ALLERGY": ("CRITICAL", D("10"), "用药命中过敏编码"),
    "ACTION": ("CRITICAL", D("10"), "危急值处置或医嘱"),
    "HANDOVER": ("WARN", D("3"), "危急值交接"),
    "ROUND": ("WARN", D("2"), "三级查房"),
    "DISCUSS": ("WARN", D("3"), "术前讨论"),
    "CONSENT": ("CRITICAL", D("5"), "知情同意"),
    "RESPONSE": ("WARN", D("2"), "会诊响应"),
    "ORDER": ("CRITICAL", D("5"), "会诊响应早于申请"),
}
TABLES = {
    "diagnoses": "id applies_to",
    "medications": "id code",
    "labs": "id critical action order handover",
    "surgeries": "id discussion consent",
    "consultations": "id requested_at responded_at",
}


def fields(obj, required, optional=""):
    keys = set(required.split())
    if not isinstance(obj, dict) or not keys <= obj.keys() <= keys.union(optional.split()):
        raise ValueError(f"对象字段不符，必填 {required}，可选 {optional or '无'}")


def token(value):
    if (not isinstance(value, str) or not re.fullmatch(r"[A-Z][A-Z0-9_]{0,31}", value)
            or value in ("NAN", "INF", "INFINITY")):
        raise ValueError("记录 ID 或编码无效")
    return value


def flag(value):
    if value is not None and type(value) is not bool:
        raise ValueError("记录状态须为 true、false 或 null")
    return value


def timestamp(value):
    if not isinstance(value, str) or not re.fullmatch(
            r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}", value):
        raise ValueError("时间格式无效")
    try:
        return datetime.fromisoformat(value)
    except ValueError:
        raise ValueError("日期或时刻无效") from None


def number(value):
    if not isinstance(value, (str, D, int)) or isinstance(value, bool) or not re.fullmatch(
            r"-?(?:0|[1-9][0-9]{0,3})(?:\.[0-9]{1,6})?", str(value)):
        raise ValueError("需普通十进制数，整数最多四位，小数最多六位")
    n = D(value)
    return n if n else ZERO


def points(n):
    return format(n.quantize(D("0.01"), rounding=ROUND_HALF_UP), "f")


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 40
        ctx.rounding = ROUND_HALF_UP
        return _audit(data)


def _audit(data):
    fields(data, "id sex admitted_at discharged_at rounds allergies " + " ".join(TABLES),
           "sla_hours")
    case = token(data["id"])
    seen = {case}
    sla = number(data.get("sla_hours", "24"))
    if sla < ZERO:
        raise ValueError("sla_hours 不得为负")
    sex = data["sex"]
    if sex not in ("M", "F", "U"):
        raise ValueError("sex 无效")
    fields(data["rounds"], "L1 L2 L3")
    for key in ("allergies", *TABLES):
        if not isinstance(data[key], list):
            raise ValueError(f"{key} 必须为数组")
    allergies = {token(code) for code in data["allergies"]}
    if len(allergies) != len(data["allergies"]):
        raise ValueError("过敏编码重复")

    findings = []

    def add(rule, locator, evidence, pending=False):
        level, weight, label = RULES[rule]
        findings.append(dict(rule_id=rule, locator=locator, level="WARN" if pending else level,
                             status="PENDING" if pending else "DEFECT",
                             evidence=f"{label}，{evidence}",
                             deduction=points(ZERO if pending else weight)))

    def check(rule, locator, recorded):
        if flag(recorded) is None:
            add(rule, locator, "待补充", pending=True)
        elif not recorded:
            add(rule, locator, "确认缺失")

    def rows(key):
        for row in data[key]:
            fields(row, TABLES[key])
            rid = token(row["id"])
            if rid in seen:
                raise ValueError("记录 ID 重复")
            seen.add(rid)
            yield row, f"{case}/{key}/{rid}"

    if timestamp(data["discharged_at"]) < timestamp(data["admitted_at"]):
        add("TIME", case + "/discharged_at", f"{data['discharged_at']} < {data['admitted_at']}")
    for row, loc in rows("diagnoses"):
        applies = row["applies_to"]
        if applies not in ("M", "F", "ANY"):
            raise ValueError("applies_to 无效")
        if applies != "ANY":
            if sex == "U":
                add("SEX", loc, "登记性别待补充", pending=True)
            elif sex != applies:
                add("SEX", loc, f"登记 {sex}，适用 {applies}")
    for row, loc in rows("medications"):
        if token(row["code"]) in allergies:
            add("ALLERGY", loc, f"与 allergies 同码 {row['code']}")
    for row, loc in rows("labs"):
        action, order, handover = (flag(row[k]) for k in ("action", "order", "handover"))
        if type(row["critical"]) is not bool:
            raise ValueError("critical 必须为布尔值")
        if row["critical"]:
            if not (action or order):
                check("ACTION", loc, None if None in (action, order) else False)
            check("HANDOVER", loc + "/handover", handover)
    for level in ("L1", "L2", "L3"):
        check("ROUND", f"{case}/rounds/{level}", data["rounds"][level])
    for row, loc in rows("surgeries"):
        check("DISCUSS", loc + "/discussion", row["discussion"])
        check("CONSENT", loc + "/consent", row["consent"])
    for row, loc in rows("consultations"):
        start = timestamp(row["requested_at"])
        if row["responded_at"] is None:
            check("RESPONSE", loc, None)
            continue
        delta = timestamp(row["responded_at"]) - start
        seconds = D(delta.days) * D("86400") + D(delta.seconds)
        if seconds < ZERO:
            add("ORDER", loc, f"{row['responded_at']} < {row['requested_at']}")
        elif seconds > sla * D("3600"):
            add("RESPONSE", loc, f"耗时 {seconds:f} 秒，超过 {sla:f} 小时")
    total = sum((D(item["deduction"]) for item in findings), ZERO)
    return dict(title=TITLE, disclaimer=NOTICE, policy=POLICY, id=case, sla_hours=format(sla, "f"),
                base_score=points(BASE), total_deduction=points(total),
                score=points(max(ZERO, BASE - total)), findings=findings)


def render_markdown(report):
    lines = [f"# {report['title']}", "", report["disclaimer"], "",
             f"规则及分值 {report['policy']}，会诊时限 {report['sla_hours']} 小时。", "",
             f"记录 {report['id']}，基准 {report['base_score']}，累计扣分 {report['total_deduction']}，"
             f"质控得分 **{report['score']}**。", "", "## 核验证据", ""]
    if not report["findings"]:
        return "\n".join(lines + ["未发现命中项。"])
    lines += ["|规则|记录定位|风险|状态|依据|扣分|", "|---|---|---|---|---|---:|"]
    for item in report["findings"]:
        lines.append("|{rule_id}|\x60{locator}\x60|{level}|{status}|{evidence}|{deduction}|".format(**item))
    return "\n".join(lines)


def build_demo_data():
    return dict(id="CASE_A", sex="F", admitted_at="2025-04-01T08:00:00",
                discharged_at="2025-04-06T10:00:00", rounds=dict(L1=True, L2=True, L3=None),
                diagnoses=[dict(id="DX_A", applies_to="ANY"), dict(id="DX_B", applies_to="M")],
                allergies=["DRUG_A"], medications=[dict(id="RX_A", code="DRUG_A")],
                labs=[dict(id="LAB_A", critical=True, action=False, order=False, handover=False),
                      dict(id="LAB_B", critical=True, action=False, order=True, handover=True)],
                surgeries=[dict(id="OP_A", discussion=False, consent=True)],
                consultations=[dict(id="REQ_A", requested_at="2025-04-01T09:00:00",
                                    responded_at="2025-04-02T09:00:01")])


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def parse_json(raw):
    return json.loads(raw, object_pairs_hook=unique_object, parse_int=number,
                      parse_float=number, parse_constant=number)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, "[ERROR] 参数无效，请使用 --help 查看用法\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", help="UTF-8 JSON 文件路径，- 表示标准输入")
    parser.add_argument("--format", choices=("json", "md"), default="json")
    parser.add_argument("--strict-exit", action="store_true", help="CRITICAL 时返回 2")
    args = parser.parse_args(argv)
    try:
        if args.demo:
            data = build_demo_data()
        else:
            raw = sys.stdin.buffer.read() if args.input == "-" else Path(args.input).read_bytes()
            data = parse_json(raw.decode("utf-8-sig"))
        report = calculate(data)
    except (OSError, UnicodeError, RecursionError, DecimalException, OverflowError):
        print("[ERROR] 无法读取或解析 UTF-8 JSON 输入", file=sys.stderr)
        return 1
    except ValueError as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False)
          if args.format == "json" else render_markdown(report))
    critical = any(item["level"] == "CRITICAL" for item in report["findings"])
    return 2 if args.strict_exit and critical else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    raise SystemExit(main())
