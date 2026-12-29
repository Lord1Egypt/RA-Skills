#!/usr/bin/env python3
"""编制缺口与招聘能力测算。"""
import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "编制缺口与招聘能力测算"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作辅助测算，须经专业人员复核，不构成最终审计结论。"
ZERO, ONE, LIMIT = D("0"), D("1"), D("1000000000000000000")
COUNTS = ("positions staffed exits transfers_out transfers_in confirmed_starts "
          "target_starts delay_days recruiters interviews_per_day").split()
RATES = "application_to_interview interview_to_offer offer_to_start".split()


def token(raw):
    if "e" in raw or "E" in raw or not re.fullmatch(
            r"-?(?:0|[1-9][0-9]{0,18})(?:\.[0-9]{1,12})?", raw):
        raise ValueError("需要普通十进制数，整数部分最多19位，小数最多12位")
    return D(raw)


def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def loads(raw):
    return json.loads(raw, parse_int=token, parse_float=token,
                      parse_constant=token, object_pairs_hook=unique)


def number(value, key):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 必须是数值或数字字符串")
    n = token(str(value)) if not isinstance(value, D) else value
    if not n.is_finite() or not -12 <= n.as_tuple().exponent <= 0:
        raise ValueError(f"{key} 精度无效")
    if key in RATES:
        if not ZERO < n <= ONE:
            raise ValueError(f"{key} 须大于0且不超过1")
        return n
    if not ZERO <= n <= LIMIT or n != n.to_integral_value():
        raise ValueError(f"{key} 须为0至{LIMIT}的整数")
    return abs(n).quantize(ONE, rounding=ROUND_HALF_UP)


def fields(obj, keys):
    if not isinstance(obj, dict) or obj.keys() != set(keys):
        raise ValueError("字段必须恰为 " + ", ".join(keys))


def required(target, rate):
    """用精确余数补足整人，避免四舍五入低估需求。"""
    quotient, remainder = divmod(target, rate)
    return quotient + (ONE if remainder else ZERO)


def project(row, days, alerts):
    role = row["role_id"]
    v = {k: number(row[k], k) for k in COUNTS + RATES}
    remaining = v["staffed"] - v["exits"] - v["transfers_out"]
    if remaining < ZERO:
        raise ValueError(f"{role} 离职及调出超过原在岗人数")
    base = remaining + v["transfers_in"] + v["confirmed_starts"]
    positions, target = v["positions"], v["target_starts"]
    gap = max(ZERO, positions - base)
    offers = required(target, v["offer_to_start"])
    interviews = required(offers, v["interview_to_offer"])
    applications = required(interviews, v["application_to_interview"])
    window = max(ZERO, days - v["delay_days"])
    daily = v["recruiters"] * v["interviews_per_day"]
    capacity = window * daily
    shortfall = max(ZERO, interviews - capacity)

    def alert(level, code, message):
        alerts.append(dict(role_id=role, level=level, code=code, message=message))

    if base + target > positions:
        alert("CRITICAL", "OVER_PLAN", "滚动在岗加目标到岗超过编制")
    elif target < gap:
        alert("WARNING", "LOW_TARGET", "目标到岗不足以补齐编制")
    if shortfall:
        alert("CRITICAL", "INTERVIEW_GAP", f"期内有效面试名额少 {shortfall} 个")

    # The first delay_days have no new starts. Round cumulative yields down
    # at each stage so fractional conversions carry across interview days.
    vacancy_days = gap * (days - window)
    starts = ZERO
    for day in range(1, int(window) + 1):
        done = min(interviews, daily * D(day))
        issued = (done * v["interview_to_offer"]) // ONE
        starts = min(target, (issued * v["offer_to_start"]) // ONE)
        vacancy_days += max(ZERO, gap - starts)
    return dict(role_id=role, rolled_staffed=base, vacancies=gap,
                target_starts=target, applications=applications, interviews=interviews,
                offers=offers, interview_days=window, interview_capacity=capacity,
                interview_shortfall=shortfall, projected_starts=starts,
                closing_staffed=base + starts, closing_vacancies=max(ZERO, gap - starts),
                vacancy_days=vacancy_days)


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 80
        ctx.rounding = ROUND_HALF_UP
        fields(data, ["days", "roles"])
        days, roles = number(data["days"], "days"), data["roles"]
        if not ONE <= days <= D("3660"):
            raise ValueError("days 须为1至3660")
        if not isinstance(roles, list) or not 1 <= len(roles) <= 1000:
            raise ValueError("roles 须为1至1000个岗位")
        seen, results, alerts = set(), [], []
        for row in roles:
            fields(row, ["role_id"] + COUNTS + RATES)
            role = row["role_id"]
            if not isinstance(role, str) or not re.fullmatch(
                    r"[A-Za-z0-9_\u4e00-\u9fff-]{1,64}", role) or role in seen:
                raise ValueError("role_id 无效或重复")
            seen.add(role)
            results.append(project(row, days, alerts))
        return dict(policy=POLICY, disclaimer=NOTICE, days=days, roles=results, alerts=alerts)


def demo():
    base = dict(role_id="岗位甲", positions=12, staffed=10, exits=1, transfers_out=1,
                transfers_in=1, confirmed_starts=1, target_starts=2, delay_days=3,
                recruiters=1, interviews_per_day=2, application_to_interview="0.25",
                interview_to_offer="0.5", offer_to_start="0.5")
    return dict(days=7, roles=[base, dict(base, role_id="岗位乙", delay_days=5),
                               dict(base, role_id="岗位丙", target_starts=1)])


def markdown(report):
    lines = [f"# {TITLE}", "", report["disclaimer"],
             f"所有规则、转化率及阈值均为{report['policy']}。测算期 {report['days']} 天。",
             "", "## 编制与空缺", "",
             "|岗位|滚动在岗|初始空缺|新增目标|预计新增|期末在岗|期末空缺|空缺人天|",
             "|---|---:|---:|---:|---:|---:|---:|---:|"]
    for r in report["roles"]:
        lines.append("|`{role_id}`|{rolled_staffed}|{vacancies}|{target_starts}|"
                     "{projected_starts}|{closing_staffed}|{closing_vacancies}|{vacancy_days}|".format(**r))
    lines += ["", "## 招聘需求与面试能力", "",
              "|岗位|申请需求|面试需求|录用通知需求|有效面试天数|可面试人数|面试缺口|",
              "|---|---:|---:|---:|---:|---:|---:|"]
    for r in report["roles"]:
        lines.append("|`{role_id}`|{applications}|{interviews}|{offers}|{interview_days}|"
                     "{interview_capacity}|{interview_shortfall}|".format(**r))
    lines += ["", "## 风险提示", ""]
    lines.extend("- **{level}** `{role_id}` {code}　{message}".format(**a) for a in report["alerts"])
    if not report["alerts"]:
        lines.append("无预警。")
    return "\n".join(lines)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true")
    source.add_argument("--input", type=Path)
    parser.add_argument("--format", choices=("json", "md"), default="json")
    parser.add_argument("--strict-exit", action="store_true")
    args = parser.parse_args(argv)
    try:
        data = demo() if args.demo else loads(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
        print(markdown(report) if args.format == "md" else
              json.dumps(report, default=str, ensure_ascii=False, indent=2))
    except (OSError, ValueError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    critical = any(a["level"] == "CRITICAL" for a in report["alerts"])
    return 2 if args.strict_exit and critical else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
