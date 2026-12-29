#!/usr/bin/env python3
"""脱敏病案首页编码与费用辅助预审。"""
import argparse
import json
import re
import sys
from datetime import date
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "医院病案首页医保 DRG/DIP 入组编码规范校验、主诊断漏编与高倍率费用预警核验器"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅供编码辅助质控，不作正式入组、医保结算、最终审核或临床建议。"
DX = re.compile(r"[A-Z][0-9]{2}(?:\.[0-9A-Z]{1,4})?")
PROC = re.compile(r"[0-9]{2}\.[0-9]{1,4}")
LOW = D("0.4")


def fields(obj, required, optional=""):
    keys = set(required.split())
    if not isinstance(obj, dict) or not keys <= obj.keys() <= keys.union(optional.split()):
        raise ValueError(f"字段不符，必填 {required}，可选 {optional or '无'}")


def rows(value, key):
    if not isinstance(value, list) or len(value) > 1000:
        raise ValueError(f"{key} 须为最多 1000 项的数组")
    return value


def number(value, key, maximum="9999999999.99", whole=False):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 须为十进制数")
    raw = str(value)
    n = decimal_token(raw)
    if n.is_zero():
        n = D(0)
    if not D(0) <= n <= D(maximum) or (whole and n != n.to_integral_value()):
        raise ValueError(f"{key} 超出范围或须为整数")
    return n


def age(value):
    return number(value, "age_years", "150", True)


def day(value):
    if not isinstance(value, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
        raise ValueError("日期须为 YYYY-MM-DD")
    return date.fromisoformat(value)


def rules_for(items):
    rules = {}
    for item in rows(items, "diagnosis_rules"):
        fields(item, "code sex min_age max_age")
        code = item["code"]
        if not isinstance(code, str) or not DX.fullmatch(code) or code in rules:
            raise ValueError("规则编码无效或重复")
        low, high = age(item["min_age"]), age(item["max_age"])
        if low > high or item["sex"] not in ("M", "F", "ANY"):
            raise ValueError("规则年龄区间或性别无效")
        rules[code] = (item["sex"], low, high)
    return rules


def audit_case(c, rules, high):
    fields(c, "case_id sex age_years admission discharge secondary procedures "
           "group_status actual_cost group_benchmark_cost", "principal")
    cid = c["case_id"]
    if not isinstance(cid, str) or not re.fullmatch(r"[A-Z][A-Z0-9_-]{0,23}", cid) or re.search(r"[0-9]{11}", cid):
        raise ValueError("case_id 须为脱敏代号")
    sex, status = c["sex"], c["group_status"]
    if sex not in ("M", "F") or status not in ("GROUPED", "UNGROUPED", "QY"):
        raise ValueError("sex 或 group_status 无效")
    years = age(c["age_years"])
    start, end = day(c["admission"]), day(c["discharge"])
    if end < start:
        raise ValueError("出院早于入院")
    los = D((end - start).days)
    alerts = []

    def flag(code, field, message, level="CRITICAL"):
        alerts.append(dict(level=level, code=code, field=field, message=message))

    seen = set()

    def diagnosis(code, field):
        if not isinstance(code, str):
            raise ValueError(f"{field} 须为字符串")
        if not DX.fullmatch(code):
            flag("INVALID_ICD10", field, "诊断编码格式异常")
            return
        if code in seen:
            flag("DUPLICATE_DX", field, "诊断重复，核对主次诊断")
        seen.add(code)
        if code in rules:
            required, lower, upper = rules[code]
            if required not in ("ANY", sex):
                flag("SEX_CONFLICT", field, f"与拟议规则要求的性别 {required} 冲突")
            if not lower <= years <= upper:
                flag("AGE_CONFLICT", field, f"超出拟议年龄区间 {lower:f} 至 {upper:f} 岁")
        else:
            flag("NO_DX_RULE", field, "无匹配规则，未校验性别年龄", "WARNING")

    principal = c.get("principal")
    if principal is None or (isinstance(principal, str) and not principal.strip()):
        flag("MISSING_PRINCIPAL", "principal", "主诊断缺失，请回查病案")
    else:
        diagnosis(principal, "principal")
    for i, item in enumerate(rows(c["secondary"], "secondary")):
        fields(item, "code severity supported")
        field = f"secondary[{i}]"
        diagnosis(item["code"], field + ".code")
        if item["severity"] not in ("NONE", "CC", "MCC") or type(item["supported"]) is not bool:
            raise ValueError("次诊断等级或支持标记无效")
        if item["severity"] != "NONE" and not item["supported"]:
            flag("UNSUPPORTED_CC", field, f"{item['severity']} 缺检验或治疗支持标记，复核高编风险", "WARNING")

    for i, item in enumerate(rows(c["procedures"], "procedures")):
        fields(item, "code date surgery anesthesia")
        field = f"procedures[{i}]"
        if not isinstance(item["code"], str) or any(type(item[k]) is not bool for k in ("surgery", "anesthesia")):
            raise ValueError("操作编码或布尔标记无效")
        if not PROC.fullmatch(item["code"]):
            flag("INVALID_ICD9CM3", field + ".code", "手术操作编码格式异常")
        if not start <= day(item["date"]) <= end:
            flag("OUTSIDE_STAY", field + ".date", "操作日期不在住院期间")
        if item["surgery"]:
            if not item["anesthesia"]:
                flag("CHECK_ANESTHESIA", field, "手术无麻醉记录，请复核", "WARNING")
            if not los:
                flag("SAME_DAY_SURGERY", field, "手术当日入出院，复核日间记录", "WARNING")

    if status == "UNGROUPED":
        flag("UNGROUPED", "group_status", "上游未入组，复核编码完整性")
    elif status == "QY":
        flag("QY", "group_status", "上游提示歧义组，复核诊断与操作关系", "WARNING")

    cost = number(c["actual_cost"], "actual_cost")
    base = number(c["group_benchmark_cost"], "group_benchmark_cost")
    if not base:
        raise ValueError("组基准费用须大于零")
    # 分档采用精确乘积比较，显示倍率的舍入不影响边界。
    category = "NORMAL"
    if cost < base * LOW:
        category = "LOW_OUTLIER"
        flag(category, "actual_cost", "低倍率，复核费用完整性", "WARNING")
    elif cost > base * high:
        category = "HIGH_OUTLIER"
        flag(category, "actual_cost", "高倍率，复核费用明细", "WARNING")
    return dict(case_id=cid, los_days=f"{los:f}", group_status=status,
                actual_cost=f"{cost:.2f}", group_benchmark_cost=f"{base:.2f}",
                cost_ratio=f"{cost / base:.6f}", classification=category,
                estimated_profit_loss=f"{base - cost:.2f}", alerts=alerts)


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 50
        ctx.rounding = ROUND_HALF_UP
        fields(data, "cases diagnosis_rules", "high_threshold")
        high = number(data.get("high_threshold", "2"), "high_threshold")
        if high not in (D(2), D(3)):
            raise ValueError("high_threshold 仅限 2 或 3")
        rules = rules_for(data["diagnosis_rules"])
        cases = rows(data["cases"], "cases")
        if not cases:
            raise ValueError("cases 不能为空")
        results, ids = [], set()
        for i, case in enumerate(cases):
            try:
                result = audit_case(case, rules, high)
            except ValueError as exc:
                raise ValueError(f"cases[{i}] {exc}") from exc
            if result["case_id"] in ids:
                raise ValueError("case_id 重复")
            ids.add(result["case_id"])
            results.append(result)
        return dict(disclaimer=NOTICE, policy=POLICY, low_threshold=str(LOW),
                    high_threshold=f"{high:.1f}", cases=results)


def demo():
    base = dict(case_id="A", sex="F", age_years=42, admission="2026-01-01",
                discharge="2026-01-06", principal="J18.9", secondary=[], procedures=[],
                group_status="GROUPED", actual_cost="4800.50", group_benchmark_cost=5000)
    risk = dict(base, case_id="B", principal=None, group_status="QY", actual_cost=12000,
                secondary=[dict(code="J18.9", severity="CC", supported=False)],
                procedures=[dict(code="47.01", date="2026-01-02", surgery=True, anesthesia=False)])
    return dict(diagnosis_rules=[dict(code="J18.9", sex="ANY", min_age=0, max_age=150)],
                cases=[base, risk])


def markdown(report):
    lines = [f"# {TITLE}", "", report["disclaimer"], "",
             f"规则及阈值均为{POLICY}。低于 {report['low_threshold']} 倍或高于 {report['high_threshold']} 倍预警。",
             "金额单位为元，估算盈亏按基准减实际计算，倍率显示至六位小数。"]
    for c in report["cases"]:
        lines += ["", f"## 病例 {c['case_id']}（{c['group_status']}）", "",
                  "|住院天数|实际费用|组基准|倍率|分档|估算盈亏|", "|---:|---:|---:|---:|---|---:|",
                  f"|{c['los_days']}|{c['actual_cost']}|{c['group_benchmark_cost']}|"
                  f"{c['cost_ratio']}|{c['classification']}|{c['estimated_profit_loss']}|", ""]
        lines.extend(f"- **{a['level']}** {a['code']} `{a['field']}` {a['message']}" for a in c["alerts"])
        if not c["alerts"]:
            lines.append("无预警。")
    return "\n".join(lines)


def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def decimal_token(token):
    if not re.fullmatch(r"-?[0-9]{1,10}(?:\.[0-9]{1,2})?", token):
        raise ValueError("请使用有限定点数")
    return D(token)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="严重告警时返回 2")
    args = parser.parse_args(argv)
    try:
        data = demo() if args.demo else json.loads(
            args.input.read_text(encoding="utf-8-sig"), parse_float=decimal_token,
            parse_int=decimal_token, parse_constant=decimal_token, object_pairs_hook=unique)
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2) if args.format == "json" else markdown(report))
    critical = any(a["level"] == "CRITICAL" for c in report["cases"] for a in c["alerts"])
    return 2 if args.strict_exit and critical else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main())
