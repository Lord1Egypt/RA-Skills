"""信用保护保费平价测算，按单位名义本金计算。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "信用保护保费平价测算"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作辅助测算，不构成最终审计结论或交易建议。"
ZERO, ONE, HALF = D("0"), D("1"), D("0.5")


def number(value, key="JSON"):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 必须是十进制数")
    if isinstance(value, D):
        if not value.is_finite() or not -24 <= value.as_tuple().exponent <= 0 or value.adjusted() >= 24:
            raise ValueError(f"{key} 数值超限")
        result = value
    else:
        if not re.fullmatch(r"-?(?:0|[1-9][0-9]{0,23})(?:\.[0-9]{1,24})?", str(value)):
            raise ValueError(f"{key} 仅接受普通十进制，整数和小数部分各最多 24 位")
        result = D(value)
    return result if result else ZERO


def probability(value, key):
    result = number(value, key)
    if not ZERO <= result <= ONE:
        raise ValueError(f"{key} 必须在 [0,1] 内")
    return result


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 含重复字段")
    return obj


def parse_json(text):
    return json.loads(text, parse_float=number, parse_int=number, parse_constant=number,
                      object_pairs_hook=unique_object)


def fields(obj, keys):
    if not isinstance(obj, dict) or set(obj) != set(keys.split()):
        raise ValueError(f"字段必须且仅包含 {keys}")


def plain(value):
    text = format(value, "f") if value else "0"
    return text.rstrip("0").rstrip(".") if "." in text else text


def calculate(data):
    with localcontext() as ctx:
        # Each product has at most three 48-digit factors plus the half-period term.
        # Leave extra precision for summation and division before output rounding.
        ctx.prec = 256
        ctx.rounding = ROUND_HALF_UP
        return price(data)


def price(data):
    fields(data, "initial_survival recovery periods")
    previous = probability(data["initial_survival"], "initial_survival")
    recovery = probability(data["recovery"], "recovery")
    periods = data["periods"]
    if not isinstance(periods, list) or not periods:
        raise ValueError("periods 必须为非空数组")
    alerts, rows, seen = [], [], set()
    protection = annuity = last_end = ZERO
    for item in periods:
        fields(item, "id end survival discount accrual")
        ident = item["id"]
        if not isinstance(ident, str) or not re.fullmatch(r"[a-zA-Z0-9_-]{1,64}", ident):
            raise ValueError("id 仅限 1 至 64 个英文字母、数字、下划线或短横线")
        if ident in seen:
            raise ValueError("id 重复")
        seen.add(ident)
        end = number(item["end"], "end")
        survival = probability(item["survival"], "survival")
        discount = number(item["discount"], "discount")
        accrual = number(item["accrual"], "accrual")
        if end <= last_end or discount <= ZERO or accrual <= ZERO:
            raise ValueError("end 必须为正且严格递增，discount 和 accrual 必须为正")
        mass = previous - survival
        if mass < ZERO:
            alerts.append(dict(level="CRITICAL", code="RISING_SURVIVAL",
                               message=f"{ident} 期末存活率高于期初"))
        loss = discount * mass * (ONE - recovery)
        weight = discount * accrual * (survival + HALF * mass)
        protection += loss
        annuity += weight
        rows.append(dict(id=ident, end=plain(end), start_survival=plain(previous),
                         survival=plain(survival), discount=plain(discount),
                         accrual=plain(accrual), default_mass=plain(mass),
                         protection_pv=plain(loss), annuity=plain(weight)))
        previous, last_end = survival, end
    if annuity == ZERO:
        alerts.append(dict(level="CRITICAL", code="ZERO_ANNUITY", message="折现年金为零"))
    spread = bps = None
    if not alerts:
        rate = protection / annuity
        spread = format(rate.quantize(D("0.00000001"), rounding=ROUND_HALF_UP), "f")
        bps = format((rate * D("10000")).quantize(D("0.0001"), rounding=ROUND_HALF_UP), "f")
    return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, recovery=plain(recovery),
                periods=rows, protection_pv=plain(protection), annuity=plain(annuity),
                par_spread=spread, par_spread_bps=bps, alerts=alerts)


def demo():
    return dict(initial_survival=1, recovery="0.4", periods=[
        dict(id="Q1", end=3, survival="0.99", discount="0.995", accrual="0.25"),
        dict(id="Q2", end=6, survival="0.992", discount="0.99", accrual="0.25")])


def render_markdown(report):
    lines = [f"# {TITLE}", "", POLICY, "", NOTICE, "", "## 风险提示", ""]
    for alert in report["alerts"]:
        lines.append("- **{level}** `{code}` {message}".format(**alert))
    if not report["alerts"]:
        lines.append("无预警。")
    lines += ["", "## 单位本金测算", "",
              "回收率 {recovery}，保护腿现值 {protection_pv}，折现年金 {annuity}。".format(**report)]
    if report["alerts"]:
        lines.append("暂停报价，带符号的分期数据及合计仅供排查。")
    else:
        lines.append("平价年费率 {par_spread}（{par_spread_bps} 基点）。".format(**report))
    lines += ["", "## 分期明细", "",
              "|编号|期末月|期初存活率|期末存活率|折现因子|计息年数|违约概率差|保护腿现值|折现年金|",
              "|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
    lines.extend("|`{id}`|{end}|{start_survival}|{survival}|{discount}|{accrual}|"
                 "{default_mass}|{protection_pv}|{annuity}|".format(**row)
                 for row in report["periods"])
    return "\n".join(lines)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏示例")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="json")
    parser.add_argument("--strict-exit", action="store_true", help="严重预警时返回 2")
    args = parser.parse_args(argv)
    try:
        data = demo() if args.demo else parse_json(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError, OverflowError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(render_markdown(report) if args.format == "md" else
          json.dumps(report, ensure_ascii=False, indent=2))
    return 2 if args.strict_exit and report["alerts"] else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
