"""配股除权与权利价值核算。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "配股除权与权利价值核算"
NOTICE = "仅供辅助测算，不构成最终审计结论或投资建议。"
POLICY = "拟议 / PENDING_POLICY_PARAM"
ZERO = D("0")
PRICE = D("0.000001")
MONEY = D("0.01")
RATIO = D("1E-24")
DEMO = dict(old_shares=1000, offered_shares=300, cum_price="12.50",
            subscription_price=6, holdings=[
                dict(id="A", shares=100), dict(id="B", shares=17),
                dict(id="C", shares=-1)])


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("JSON 对象键重复")
        result[key] = value
    return result


def raw_number(token):
    if "e" in token or "E" in token or token in ("NaN", "Infinity", "-Infinity"):
        raise ValueError("禁止科学计数法和非有限数")
    return number(token, "shares")


def parse(text):
    return json.loads(text, object_pairs_hook=unique_object, parse_int=raw_number,
                      parse_float=raw_number, parse_constant=raw_number)


def number(value, key, count=False):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 必须是十进制数")
    token = format(value, "f") if isinstance(value, D) else str(value)
    if not re.fullmatch(r"-?[0-9]{1,24}(?:\.[0-9]{1,12})?", token):
        raise ValueError(f"{key} 限普通十进制，整数部分最多24位，小数最多12位")
    n = D(token)
    if count:
        if n != n.to_integral_value():
            raise ValueError(f"{key} 必须为整数")
        n = n.to_integral_value()
    if key != "shares" and n < ZERO:
        raise ValueError(f"{key} 不得为负")
    return n or ZERO


def fields(obj, required):
    if not isinstance(obj, dict) or set(obj) != set(required.split()):
        raise ValueError(f"对象必须且仅包含 {required}")


def fixed(n, scale):
    rounded = n.quantize(scale, rounding=ROUND_HALF_UP)
    return format(rounded if rounded else rounded.copy_abs(), "f")


def calculate(data):
    with localcontext() as ctx:
        # 24 位股数、12 位小数，保留乘积及有理数舍入所需的保护位。
        ctx.prec = 160
        ctx.rounding = ROUND_HALF_UP
        return _calculate(data)


def _calculate(data):
    fields(data, "old_shares offered_shares cum_price subscription_price holdings")
    old = number(data["old_shares"], "old_shares", True)
    offered = number(data["offered_shares"], "offered_shares", True)
    cum = number(data["cum_price"], "cum_price")
    sub = number(data["subscription_price"], "subscription_price")
    if not isinstance(data["holdings"], list) or not data["holdings"]:
        raise ValueError("holdings 必须是非空数组")
    positions = {}
    for item in data["holdings"]:
        fields(item, "id shares")
        key = item["id"]
        if not isinstance(key, str) or not re.fullmatch(r"[A-Za-z0-9_\-\u4e00-\u9fff]{1,64}", key):
            raise ValueError("id 限1至64个汉字、英文字母、数字、下划线或短横线")
        if key in positions:
            raise ValueError("持仓 id 重复")
        positions[key] = number(item["shares"], "shares", True)

    alerts = []
    rows = []
    report = dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, alerts=alerts,
                  old_shares=str(old), offered_shares=str(offered),
                  cum_price=format(cum, "f"), subscription_price=format(sub, "f"),
                  issue=None, holdings=rows)

    def alert(level, code, message, key=None):
        alerts.append(dict(level=level, code=code, message=message, id=key))

    if not old:
        alert("CRITICAL", "ZERO_OLD", "旧股为零，暂停全部测算。")
    else:
        market = old * cum
        proceeds = offered * sub
        total = old + offered
        post = (market + proceeds) / total
        spread_numerator = old * (cum - sub)
        spread = spread_numerator / total
        discount = max(ZERO, cum - sub)
        report["issue"] = dict(market_value=fixed(market, MONEY),
                               proceeds=fixed(proceeds, MONEY),
                               post_price=fixed(post, PRICE),
                               entitlement_per_share=fixed(offered / old, RATIO),
                               spread=fixed(spread, PRICE),
                               right_per_share=fixed(discount * offered / total, PRICE))

    if offered > ZERO and sub > cum:
        message = "认购价高于含权价，权利内在价值按零计。" if old else "认购价高于含权价。"
        alert("WARN", "PREMIUM", message)

    positive = sum((n for n in positions.values() if n > ZERO), ZERO)
    conflict = old and positive > old
    if conflict:
        alert("CRITICAL", "OVER_TOTAL", "正持仓合计超过旧股，暂停全部持仓测算。")
    for key, shares in positions.items():
        row = dict(id=key, shares=str(shares), allocation=None)
        rows.append(row)
        if shares < ZERO:
            alert("CRITICAL", "NEGATIVE_HOLDING", "负持仓，暂停该行测算。", key)
        elif old and not conflict:
            whole, remainder = divmod(shares * offered, old)
            fraction = remainder / old
            row["allocation"] = dict(whole=str(whole), fractional=fixed(fraction, RATIO),
                                     whole_value=fixed(whole * old * discount / total, MONEY),
                                     fractional_value=fixed(remainder * discount / total, MONEY),
                                     total_value=fixed(shares * offered * discount / total, MONEY))
    return report


def render_markdown(r):
    lines = [f"# {TITLE}", "", r["disclaimer"], "", r["policy"], "",
             "## 风险提示", ""]
    for a in r["alerts"]:
        identifier = f" `{a['id']}`" if a["id"] is not None else ""
        lines.append(f"- **{a['level']}** {a['code']}{identifier} {a['message']}")
    if not r["alerts"]:
        lines.append("无预警。")
    lines += ["", "## 除权测算", "",
              f"旧股 {r['old_shares']} 股，配股 {r['offered_shares']} 股，"
              f"含权价 {r['cum_price']} 元，认购价 {r['subscription_price']} 元。"]
    issue = r["issue"]
    if issue:
        lines += ["", f"原市值 {issue['market_value']} 元，募集款 {issue['proceeds']} 元，"
                  f"理论除权价 {issue['post_price']} 元。",
                  "", f"每股可配 {issue['entitlement_per_share']} 股，"
                  f"每新股价差 {issue['spread']} 元，每旧股权利价值 {issue['right_per_share']} 元。"]
    lines += ["", "## 持仓明细（股、元）", "",
              "|编号|持仓|整股|零碎权利|整股价值|零碎价值|总价值|",
              "|---|---:|---:|---:|---:|---:|---:|"]
    for row in r["holdings"]:
        alloc = row["allocation"]
        cols = list(alloc.values()) if alloc else ["—"] * 5
        lines.append("|" + "|".join(["`" + row["id"] + "`", row["shares"], *cols]) + "|")
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true")
    source.add_argument("--input", help="JSON 文件路径，- 表示标准输入")
    parser.add_argument("--format", choices=("json", "md"), default="json")
    parser.add_argument("--strict-exit", action="store_true")
    try:
        args = parser.parse_args(argv)
        if args.demo:
            data = DEMO
        else:
            text = (sys.stdin.read() if args.input == "-" else
                    Path(args.input).read_text(encoding="utf-8"))
            data = parse(text)
        report = calculate(data)
        print(json.dumps(report, ensure_ascii=False, indent=2)
              if args.format == "json" else render_markdown(report))
        if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]):
            return 2
        return 0
    except SystemExit as exc:
        return 1 if exc.code else 0
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"输入错误：{exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stdin.reconfigure(encoding="utf-8")
    sys.exit(main())
