#!/usr/bin/env python3
"""离线 SLO 预算、依赖与双窗口告警测算。"""

import argparse
import json
import re
import sys
from decimal import Context, Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "SRE / Prometheus / Grafana SLO 错误预算、多窗口燃烧率告警阈值与停机额度测算器"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作辅助测算，不构成最终审计结论。依赖按独立失效估算，耗尽预测不计滚动补回。"
MODEL = "恒定流量，错误率从零跃升并持续至长窗填满，再归零。双窗均严格超阈才触发，时间为理论边界。"
# 32 个依赖，每个概率最多 14 位小数。每次使用独立副本，避免继承调用方的舍入陷阱。
CALC_CONTEXT = Context(prec=512, rounding=ROUND_HALF_UP)
CONTROL = re.compile(r"[\x00-\x1f\x7f-\x9f]")
HUNDRED = D(100)
DAY = D(86400)
PERIODS = tuple(map(D, (7, 28, 30, 90, 365)))
# 拟议 / PENDING_POLICY_PARAM，消耗比例（%）、长短窗秒数
RULES = (
    ("fast", "Page", D(2), D(3600), D(300)),
    ("medium", "Page", D(5), D(21600), D(1800)),
    ("slow", "Ticket", D(10), D(259200), D(21600)),
)


def decimal_text(value):
    if not value.is_finite():
        raise ValueError("非有限结果")
    if not value:
        return "0"
    raw = format(value, "f")
    return raw.rstrip("0").rstrip(".") if "." in raw else raw


def quotient(top, bottom):
    # 只在最终展示时舍入非终止商。输入范围保证非零商不会被舍成零。
    return (top / bottom).quantize(D("1e-48"), rounding=ROUND_HALF_UP)


def fields(obj, required, optional=""):
    keys = set(required.split())
    if not isinstance(obj, dict) or not keys <= obj.keys() <= keys.union(optional.split()):
        raise ValueError(f"字段缺失或多余，必填 {required}，可选 {optional or '无'}")


def number(value, key, *, count=False):
    if isinstance(value, bool) or not isinstance(value, (D, int, str)):
        raise ValueError(f"{key} 需要十进制数")
    # JSON 数字由 parse_number 保留小数位。字符串仍按数值校验整数。
    if count and isinstance(value, D) and value.as_tuple().exponent != 0:
        raise ValueError(f"{key} 的 JSON 数字必须使用整数写法")
    if isinstance(value, str) and not re.fullmatch(r"-?[0-9]{1,19}(?:\.[0-9]{1,12})?", value):
        raise ValueError(f"{key} 格式错误")
    n = D(value)
    if not n.is_finite() or n < 0 or n > (D(10) ** 18 if count else HUNDRED):
        raise ValueError(f"{key} 超出范围")
    if not -12 <= n.as_tuple().exponent <= 18 or (count and n != n.to_integral_value()):
        raise ValueError(f"{key} 精度错误或计数非整数")
    return n if n else D(0)


def rows(value, maximum, name):
    if not isinstance(value, list) or not 1 <= len(value) <= maximum:
        raise ValueError(f"{name} 需要 1 至 {maximum} 项")
    return value


def dependency_chain(obj):
    fields(obj, "mode members")
    mode = obj["mode"]
    if mode not in ("serial", "parallel"):
        raise ValueError("mode 应为 serial 或 parallel")
    members = []
    seen = set()
    product = D(1)
    for item in rows(obj["members"], 32, "members"):
        fields(item, "id slo_pct")
        key = item["id"]
        if not isinstance(key, str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{0,47}", key):
            raise ValueError("依赖 ID 格式错误")
        if key in seen:
            raise ValueError("依赖 ID 重复")
        seen.add(key)
        pct = number(item["slo_pct"], "slo_pct")
        members.append(dict(id=key, slo_pct=pct))
        p = pct / HUNDRED
        product *= p if mode == "serial" else 1 - p
    availability = product if mode == "serial" else 1 - product
    return dict(mode=mode, members=members, availability_pct=availability * HUNDRED)


def burn_rules(seconds, error_pct, incident):
    result = []
    for name, action, share, long, short in RULES:
        # 保留公共分母，避免循环小数改变等号判定和时间。
        numerator = seconds * share * error_pct
        denominator = HUNDRED * long
        reached = incident * denominator > numerator
        detection = reset = None
        if reached:
            detection = quotient(long * numerator, incident * denominator)
            reset = quotient(short * (incident * denominator - numerator), incident * denominator)
        result.append(dict(name=name, action=action, budget_pct=share,
                           long_seconds=long, short_seconds=short,
                           burn_rate=quotient(seconds * share, denominator),
                           error_rate_pct=quotient(numerator, denominator),
                           detection_seconds=detection, reset_seconds=reset))
    return result


def audit(row, error_pct, incident):
    fields(row, "days good total")
    days, good, total = (number(row[k], k, count=True) for k in ("days", "good", "total"))
    if days not in PERIODS or not total or good > total:
        raise ValueError("窗口不支持或事件数不满足 0 ≤ good ≤ total 且 total > 0")
    seconds = days * DAY
    budget = total * error_pct / HUNDRED
    bad = total - good
    left = budget - bad
    frozen = left <= 0
    remaining_pct = quotient(left * HUNDRED, budget) if budget else None
    exhaustion = D(0) if frozen else quotient(days * left, bad) if bad else None
    return dict(days=days, good=good, total=total, bad=bad, allowed_bad=budget,
                max_bad=budget // D(1), downtime_minutes=seconds * error_pct / 6000,
                downtime_seconds=seconds * error_pct / HUNDRED,
                remaining_bad=left, remaining_pct=remaining_pct, freeze_release=frozen,
                days_to_exhaustion=exhaustion, rules=burn_rules(seconds, error_pct, incident))


def calculate(data):
    with localcontext(CALC_CONTEXT):
        fields(data, "target_pct windows", "incident_error_pct dependencies")
        target = number(data["target_pct"], "target_pct")
        if not target:
            raise ValueError("target_pct 必须大于零")
        incident = number(data.get("incident_error_pct", 100), "incident_error_pct")
        chain = dependency_chain(data["dependencies"]) if "dependencies" in data else None
        alerts = []
        if chain and target > chain["availability_pct"]:
            alerts.append(dict(level="CRITICAL", code="DEPENDENCY_LIMIT", days=None,
                               message="目标超过依赖组合按所给 SLO 可支撑的水平。"))
        windows = []
        seen = set()
        for row in rows(data["windows"], len(PERIODS), "windows"):
            window = audit(row, HUNDRED - target, incident)
            days = window["days"]
            if days in seen:
                raise ValueError("重复窗口")
            if windows and days < windows[-1]["days"]:
                raise ValueError("窗口须按天数递增")
            seen.add(days)
            windows.append(window)
            if window["freeze_release"]:
                alerts.append(dict(level="CRITICAL", code="FREEZE_RELEASE", days=days,
                                   message="错误预算已耗尽，建议冻结发布。"))
            if any(rule["error_rate_pct"] >= HUNDRED for rule in window["rules"]):
                alerts.append(dict(level="WARNING", code="UNREACHABLE_RULE", days=days,
                                   message="存在阈值达到或超过 100% 的规则，严格超阈无法触发。"))
        return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, timing_model=MODEL,
                    target_pct=target, incident_error_pct=incident, dependencies=chain,
                    windows=windows, alerts=alerts)


def build_demo_data():
    with localcontext(CALC_CONTEXT):
        return dict(target_pct="99.9", dependencies=dict(mode="serial", members=[
            dict(id="gateway", slo_pct="99.95"), dict(id="store", slo_pct="99.9")]),
            windows=[dict(days=d, total=d * D(100000), good=d * D(100000) - lost)
                     for d, lost in zip(PERIODS, map(D, (700, 1200, 1500, 4200, 18000)))])


def render_markdown(report):
    def show(n, *, approx=False):
        if n is None:
            return "—"
        if approx:
            with localcontext(CALC_CONTEXT):
                rounded = n.quantize(D("1e-8"), rounding=ROUND_HALF_UP)
            if rounded and rounded != n:
                return "≈" + decimal_text(rounded)
        return decimal_text(n)

    lines = [f"# {TITLE}", "", f"目标 {show(report['target_pct'])}%　策略与阈值均为{POLICY}。",
             "", NOTICE, "", "## 风险提示", ""]
    for a in report["alerts"]:
        scope = f"{show(a['days'])} 天" if a["days"] else "依赖"
        lines.append(f"- **{a['level']}** {scope} {a['code']}　{a['message']}")
    if not report["alerts"]:
        lines.append("无预警。")
    chain = report["dependencies"]
    if chain:
        label = "串联" if chain["mode"] == "serial" else "并联"
        pct = show(chain["availability_pct"])
        summary = f"{label}可用性 {pct}%"
        if len(pct) > 64:
            summary = f'<div style="overflow-wrap:anywhere">{summary}</div>'
        lines.extend(["", summary, ""])
        lines.extend(f"- {m['id']} {show(m['slo_pct'])}%" for m in chain["members"])
    lines += ["", "## 滚动预算", "", "预计耗尽天数从当前起算。— 表示无消耗或比例未定义。", "",
              "|天|成功/总数|失败|额度/整数上限|停机分钟|停机秒|剩余额度|剩余%|冻结发布|预计耗尽天数|",
              "|---|---|---|---|---|---|---|---|---|---|"]
    for w in report["windows"]:
        cells = [show(w["days"]), show(w["good"]) + "/" + show(w["total"]), show(w["bad"]),
                 show(w["allowed_bad"]) + "/" + show(w["max_bad"]),
                 show(w["downtime_minutes"]), show(w["downtime_seconds"]), show(w["remaining_bad"]),
                 show(w["remaining_pct"], approx=True), "是" if w["freeze_release"] else "否",
                 show(w["days_to_exhaustion"], approx=True)]
        lines.append("|" + "|".join(cells) + "|")
    lines += ["", "## 多窗口燃烧率", "", f"模拟错误率 {show(report['incident_error_pct'])}%。{MODEL}",
              "— 表示该情景未触发。", "",
              "|天|规则|动作|预算%|长窗秒|短窗秒|燃烧倍数|错误率阈值%|检测秒|恢复后复位秒|",
              "|---|---|---|---|---|---|---|---|---|---|"]
    for w in report["windows"]:
        for rule in w["rules"]:
            cells = [show(w["days"]), rule["name"], rule["action"]]
            cells.extend(show(rule[k]) for k in ("budget_pct", "long_seconds", "short_seconds"))
            cells.extend(show(rule[k], approx=True) for k in
                         ("burn_rate", "error_rate_pct", "detection_seconds", "reset_seconds"))
            lines.append("|" + "|".join(cells) + "|")
    return "\n".join(lines)


def unique_object(pairs):
    obj = {}
    for key, value in pairs:
        if CONTROL.search(key) or (isinstance(value, str) and CONTROL.search(value)):
            raise ValueError("JSON 键名和字符串值不得含控制字符")
        if key in obj:
            raise ValueError("JSON 字段重复")
        obj[key] = value
    return obj


def parse_number(token):
    if len(token) > 40 or not re.fullmatch(r"-?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?", token):
        raise ValueError("仅接受有限普通十进制数")
    return D(token)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="json")
    parser.add_argument("--strict-exit", action="store_true", help="严重风险返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else json.loads(
            args.input.read_text(encoding="utf-8-sig"), object_pairs_hook=unique_object,
            parse_int=parse_number, parse_float=parse_number, parse_constant=parse_number)
        report = calculate(data)
        print(render_markdown(report) if args.format == "md" else
              json.dumps(report, ensure_ascii=False, default=decimal_text, indent=2, allow_nan=False))
    except (OSError, ValueError, DecimalException, RecursionError, OverflowError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
