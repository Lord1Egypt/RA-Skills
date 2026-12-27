#!/usr/bin/env python3
"""运维外包百分制考核扣分预警、第三方免责举证与阶梯扣款核算器。"""
import argparse
import json
import re
import sys
from datetime import datetime
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP
from pathlib import Path

SKILL_ID = "08_ops_scorecard_penalty_audit"
SKILL_VERSION = "1.0.0"
ZERO, FULL = D("0"), D("100")
DEPLOYMENT_NOTICE = "部署验收不触发付款"
CONTRACT = {
    "records": ("履约能力", "10"), "staff": ("项目人员", "10"),
    "response": ("服务响应", "20"), "complaints": ("服务投诉", "20"),
    "plan": ("方案制定", "5"), "inspection": ("周期性巡检", "15"),
    "fault": ("故障处理", "20"),
}
PERIOD = {
    "response": ("响应时效", "20"), "availability": ("可用性", "20"),
    "inspection": ("巡检", "15"), "security": ("安全", "15"),
    "change": ("变更合规", "10"), "documentation": ("文档", "10"),
    "satisfaction": ("满意度", "10"),
}
RULES = {
    "report_day": ("records", "0.5"), "absence": ("staff", "0.1"),
    "same_day": ("response", "0.1"), "specified_day": ("response", "0.2"),
    "process_day": ("response", "0.2"), "complaint": ("complaints", "1"),
    "criticism": ("complaints", "5"), "no_plan": ("plan", "5"),
    "poor_plan": ("plan", "0.5"), "inspection_day": ("inspection", "0.5"),
}
for level, rate in enumerate(("5", "2", "1"), 1):
    for kind in ("response", "resolution", "occurrence"):
        if level != 3 or kind != "occurrence":
            RULES[f"l{level}_{kind}"] = ("fault", rate)

CAUSES = {
    "cloud": "provider_notice", "telecom": "carrier_notice",
    "host": "provider_notice", "upstream": "provider_notice",
    "force_majeure": "official_notice",
}


def check(condition, message):
    if not condition:
        raise ValueError(message)


def fields(obj, required, optional="", path="输入"):
    check(isinstance(obj, dict), f"{path} 必须是对象")
    missing = set(required.split()) - obj.keys()
    check(not missing, f"{path} 缺少 {sorted(missing)}")
    check(not obj.keys() - set((required + " " + optional).split()), f"{path} 有未知字段")


def number(value, name, high=D("999999999999.99"), positive=False):
    check(isinstance(value, (str, int, D)) and not isinstance(value, bool)
          and re.fullmatch(r"[0-9]{1,12}(\.[0-9]{1,2})?", str(value)),
          f"{name} 应为非负十进制数，最多两位小数")
    result = D(value)
    check(result <= high and (not positive or result > ZERO), f"{name} 超出范围")
    return result


def rounded(value):
    return value.quantize(D("0.01"), rounding=ROUND_HALF_UP)


def fmt(value):
    return format(rounded(value), "f")


def token(value, name):
    check(isinstance(value, str) and re.fullmatch(r"[A-Z][A-Z0-9-]{0,31}", value),
          f"{name} 应为脱敏代号")
    return value


def validate_evidence(event):
    cause = event.get("cause", "self")
    check(isinstance(cause, str) and (cause == "self" or cause in CAUSES), "cause 无效")
    if cause == "self":
        check("evidence" not in event, "自身责任不能附免责材料")
        return [], {}
    proof = event.get("evidence", {})
    required = ["ticket", "start", "end", CAUSES[cause]]
    fields(proof, "", " ".join(required), "evidence")
    times = {}
    for key, value in proof.items():
        if key in ("start", "end"):
            check(isinstance(value, str) and re.fullmatch(
                r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z", value),
                f"{key} 需要 UTC 时间戳")
            times[key] = datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ")
        else:
            token(value, key)
    return required, times


def evidence(event, required, times, flag):
    if not required:
        return False, []
    proof = event.get("evidence", {})
    missing = [key for key in required if key not in proof]
    if len(times) == 2 and times["end"] <= times["start"]:
        flag("CRITICAL", "TIME_CONFLICT", event["id"] + " 结束时间须晚于开始时间")
        missing.append("valid_interval")
    if proof.get("ticket") and proof["ticket"] == proof.get(CAUSES[event["cause"]]):
        flag("CRITICAL", "PROOF_CONFLICT", event["id"] + " 工单与通知代号重复")
        missing.append("distinct_notice")
    if missing:
        flag("WARNING", "INCOMPLETE", event["id"] + " 待补 " + ", ".join(missing))
    return not missing, missing


def scorecard(data, periodic, flag):
    profile = PERIOD if periodic else CONTRACT
    weights = data.get("weights", {k: v[1] for k, v in profile.items()})
    fields(weights, " ".join(profile), path="weights")
    caps = data.get("caps", {})
    fields(caps, "", " ".join(profile), "caps")
    rows = {}
    for key, (label, _) in profile.items():
        weight = number(weights[key], key, FULL, True)
        rows[key] = dict(label=label, weight=weight, cap=number(caps.get(key, weight), key, weight),
                         liable=ZERO, exempt=ZERO)
    check(sum(r["weight"] for r in rows.values()) == FULL, "权重合计须等于100")
    check(isinstance(data["events"], list), "events 必须为数组")
    ledger, seen = [], set()
    for i, event in enumerate(data["events"]):
        fields(event, "id dimension points" if periodic else "id rule units",
               "cause evidence", f"events[{i}]")
        ref = token(event["id"], "id")
        if periodic:
            key = event["dimension"]
            check(isinstance(key, str) and key in rows, "dimension 无效")
            points = number(event["points"], "points", positive=True)
        else:
            rule = event["rule"]
            check(isinstance(rule, str) and rule in RULES, "rule 无效，请先确认三级故障口径")
            key, unit = RULES[rule]
            count = number(event["units"], "units", positive=True)
            check(count == count.to_integral_value(rounding=ROUND_HALF_UP), "units 须为整数")
            points = D(unit) * count
        required, times = validate_evidence(event)
        if ref in seen:
            flag("CRITICAL", "DUPLICATE", ref + " 重复，仅计首条")
            status, missing = "duplicate", []
        else:
            exempt, missing = evidence(event, required, times, flag)
            status = "exempt" if exempt else "liable"
            rows[key][status] += points
            seen.add(ref)
        ledger.append(dict(id=ref, dimension=key, rule=event.get("rule", "manual"),
                           cause=event.get("cause", "self"), points=points,
                           status=status, missing=missing))
    for row in rows.values():
        row["deducted"] = min(row["liable"], row["cap"])
        row["score"] = row["weight"] - row["deducted"]
    return rows, ledger, sum(row["score"] for row in rows.values())


def run_audit(data):
    fields(data, "mode contract_total events acceptance",
           "weights caps period_fee cap_pct prior_penalty termination_score fault_levels")
    check(data["mode"] in ("contract", "period"), "mode 应为 contract 或 period")
    periodic = data["mode"] == "period"
    check(periodic == ("period_fee" in data), "仅 period 模式必须提供 period_fee")
    total = number(data["contract_total"], "contract_total", positive=True)
    base = number(data.get("period_fee", total), "period_fee", total, True)
    cap = rounded(total * number(data.get("cap_pct", "100"), "cap_pct", FULL) / FULL)
    prior = number(data.get("prior_penalty", "0"), "prior_penalty")
    termination = number(data.get("termination_score", "60"), "termination_score", FULL)
    findings = []

    def flag(level, code, detail):
        findings.append(dict(severity=level, code=code, detail=detail))

    levels = data.get("fault_levels", 3)
    check(type(levels) is int and levels in (3, 4), "fault_levels 应为整数3或4")
    if levels == 4:
        flag("CRITICAL", "LEVEL_CONFLICT", "四级时限与三级计分口径冲突，须人工映射")
    rows, ledger, score = scorecard(data, periodic, flag)
    if score < D("90"):
        flag("WARNING", "BELOW_EXCELLENT", "低于90分，已进入扣款或退款档")
    if score < D("80"):
        flag("CRITICAL", "PENALTY", "低于80分，触发重扣预警")
    if score < termination:
        flag("CRITICAL", "TERMINATION", f"低于拟议解约复核线 {fmt(termination)} 分")
    failed = score < D("70")
    if failed:
        flag("CRITICAL", "FAILED", "考核不合格，暂停放款并复核返还责任")
    grade, pct = next((name, D(rate)) for floor, name, rate in (
        ("90", "优秀", "0"), ("80", "良好", "5"), ("70", "一般", "15"),
        ("0", "不合格", "100")) if score >= D(floor))
    if prior > cap:
        flag("CRITICAL", "CAP_CONFLICT", "历史累计扣款超过上限")
    refund_mode = failed and not periodic
    gross = ZERO if refund_mode else rounded(base * pct / FULL)
    applied = min(gross, max(ZERO, cap - prior))
    if applied < gross:
        flag("WARNING", "CAPPED", "本次扣款受累计上限限制")
    acc = data["acceptance"]
    fields(acc, "stage signed invoice accepted paid", "months households deployed ops_months", "acceptance")
    stage = acc["stage"]
    check(stage in (("period",) if periodic else ("signing", "deployment", "final")),
          "stage 与 mode 不匹配")
    check(stage not in ("signing", "deployment") or not ledger,
          "签约和部署阶段不能结算运维事件")
    for key in ("signed", "invoice", "accepted"):
        check(type(acc[key]) is bool, key + " 必须为布尔值")
    paid = number(acc["paid"], "paid")
    first = rounded(total / D("2"))
    blockers = []
    if not acc["signed"]:
        blockers.append("未签约")
    if stage in ("deployment", "final"):
        extra = " ops_months" if stage == "final" else ""
        fields(acc, "stage signed invoice accepted paid months households deployed" + extra, path="acceptance")
        check(type(acc["deployed"]) is bool, "deployed 应为布尔值")
        months = number(acc["months"], "months")
        homes = number(acc["households"], "households")
        check(homes == homes.to_integral_value(rounding=ROUND_HALF_UP), "户数应为整数")
        if homes < D("20000") or not acc["deployed"]:
            blockers.append("接入不足两万户或部署验收未通过")
            if acc["accepted"]:
                flag("CRITICAL", "ACCEPTANCE_CONFLICT", "验收结论与部署条件冲突")
        if stage == "deployment":
            blockers.append(DEPLOYMENT_NOTICE)
            if months > D("3"):
                flag("CRITICAL", "DELAY", "部署超过3个月")
        else:
            ops = number(acc["ops_months"], "ops_months")
            if ops > months:
                flag("CRITICAL", "MONTH_CONFLICT", "运维月数超过总月数")
            if months < D("15") or ops < D("12"):
                blockers.append("总期未满15个月或运维未满12个月")
    else:
        check(len(acc) == 5, "当前阶段不接受部署字段")
    if stage != "deployment" and not acc["invoice"]:
        blockers.append("缺合规等额发票")
    if stage in ("period", "final"):
        if any(event["missing"] for event in ledger):
            blockers.append("免责材料待补")
        if not acc["accepted"]:
            blockers.append("考核验收未通过")
        if failed:
            blockers.append("考核不合格")
    if paid > (base if periodic else total if stage == "final" else first):
        flag("CRITICAL", "PAID_CONFLICT", "已付金额超过阶段额度")
    target = ZERO if refund_mode else base - applied
    if stage == "signing":
        target = first
    elif stage == "deployment":
        target = ZERO
    refund = paid if refund_mode and stage == "final" else ZERO
    if stage in ("period", "final") and paid > target and not refund_mode:
        flag("CRITICAL", "OVERPAID", "已付超过核定额，人工复核差额")
    critical_codes = {f["code"] for f in findings if f["severity"] == "CRITICAL"}
    if critical_codes - {"PENALTY", "FAILED", "TERMINATION"}:
        blockers.append("异常待复核")
    if "TERMINATION" in critical_codes:
        blockers.append("解约风险待复核")
    holds = [reason for reason in blockers if reason != DEPLOYMENT_NOTICE]
    if holds:
        flag("WARNING", "HOLD", "、".join(holds))
    severity = "CRITICAL" if critical_codes else "WARNING" if findings else "OK"
    due = max(ZERO, target - paid)
    ready = not blockers and due > ZERO
    return dict(skill_id=SKILL_ID, version=SKILL_VERSION, mode=data["mode"],
                policy=("PENDING_POLICY_PARAM 拟议：按期模型、自定义权重和上限、举证及不可抗力免责、解约复核线。"
                        "本报告非最终审计结论，须按合同人工复核。"),
                severity=severity, score=score, grade=grade, dimensions=rows, events=ledger,
                termination_score=termination, findings=findings,
                penalty=dict(base=base, rate_pct=None if refund_mode else pct, gross=gross,
                             cap=cap, prior=prior, applied=applied, cumulative=prior + applied),
                payment=dict(stage=stage, paid=paid, refund=refund, ready=ready,
                             release=due if ready else ZERO, blockers=blockers))


def build_demo_data():
    return dict(mode="contract", contract_total="120000", cap_pct="20", prior_penalty="9000",
                events=[
                    dict(id="A", rule="l1_resolution", units=3),
                    dict(id="B", rule="criticism", units=1),
                    dict(id="C", rule="inspection_day", units=2),
                    dict(id="D", rule="l1_occurrence", units=1, cause="telecom",
                         evidence=dict(ticket="TK-A", carrier_notice="NT-A",
                                       start="2026-01-01T01:00:00Z", end="2026-01-01T02:00:00Z")),
                    dict(id="E", rule="l2_response", units=1, cause="cloud",
                         evidence=dict(ticket="TK-B"))],
                acceptance=dict(stage="final", signed=True, accepted=True, invoice=False,
                                paid="60000", months=15, ops_months=12, households=20500, deployed=True))


def render_markdown(r):
    p, a = r["penalty"], r["payment"]
    lines = ["# 运维外包百分制考核扣分预警、第三方免责举证与阶梯扣款核算器", "",
             f"**{fmt(r['score'])} 分 · {r['grade']} · {r['severity']}** ｜ {r['mode']}",
             "", r["policy"], f"拟议解约复核线 {fmt(r['termination_score'])} 分", "",
             "## 维度计分", "", "|维度|满分|封顶|责任原分|免责分|实扣|得分|",
             "|---|---:|---:|---:|---:|---:|---:|"]
    for row in r["dimensions"].values():
        lines.append("|" + row["label"] + "|" + "|".join(fmt(row[k]) for k in
                     ("weight", "cap", "liable", "exempt", "deducted", "score")) + "|")
    lines.extend(["", "## 免责举证台账", ""])
    for event in r["events"]:
        status = {"liable": "计责", "exempt": "免责", "duplicate": "重复忽略"}[event["status"]]
        lines.append(f"- {event['id']} · {event['rule']} · {event['cause']} · {status} {fmt(event['points'])} 分")
    if not r["events"]:
        lines.append("无事件")
    rate = "返还已付款，免重复扣款" if p["rate_pct"] is None else f"{fmt(p['rate_pct'])}%"
    lines.extend(["", "## 扣款与放款（元）", "",
                  f"- 基数 {fmt(p['base'])}，档位 {rate}，应扣 {fmt(p['gross'])}，实扣 {fmt(p['applied'])}",
                  f"- 历史 {fmt(p['prior'])}，累计 {fmt(p['cumulative'])}，上限 {fmt(p['cap'])}",
                  f"- {a['stage']} 已付 {fmt(a['paid'])}，应退 {fmt(a['refund'])}，可放款 {fmt(a['release'])}",
                  "- " + ("就绪" if a["ready"] else "、".join(a["blockers"]) or "无待付余额"),
                  "", "## 风险提示", ""])
    lines.extend(f"- [{f['severity']}] {f['detail']}" for f in r["findings"])
    return "\n".join(lines + ([] if r["findings"] else ["无异常"]))


def unique_object(pairs):
    obj = dict(pairs)
    check(len(obj) == len(pairs), "JSON 字段重复")
    return obj


class Parser(argparse.ArgumentParser):
    def error(self, message):
        raise ValueError(message)


def main(argv=None):
    parser = Parser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏模拟演练")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true")
    try:
        args = parser.parse_args(argv)
        data = build_demo_data() if args.demo else json.loads(
            args.input.read_text(encoding="utf-8-sig"), parse_float=D, object_pairs_hook=unique_object)
        report = run_audit(data)
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入错误 {exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2, default=fmt)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and report["severity"] == "CRITICAL" else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    sys.exit(main())
