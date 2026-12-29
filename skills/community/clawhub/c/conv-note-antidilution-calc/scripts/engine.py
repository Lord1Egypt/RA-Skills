#!/usr/bin/env python3
"""降价融资、转债与权证的完全摊薄情景测算。"""

import argparse
import json
import re
import sys
from datetime import date
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "可转债/认股权证与反稀释条款（广义加权平均 vs 棘轮 Full-Ratchet）下轮转股精确核算器"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅供企业融资辅助测算，不构成法律意见或最终审计结论。"
LABELS = {"baseline": "无保护", "broad": "广义加权", "narrow": "狭义加权", "full": "完全棘轮"}
ZERO, ONE, HUNDRED = D(0), D(1), D(100)


def token(raw):
    if not re.fullmatch(r"-?[0-9]{1,18}(?:\.[0-9]{1,8})?", raw):
        raise ValueError("仅接受普通十进制数，整数最多18位，小数最多8位")
    return D(raw) or ZERO


def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def loads(raw):
    return json.loads(raw, parse_int=token, parse_float=token, parse_constant=token,
                      object_pairs_hook=unique)


def fields(obj, required, optional=""):
    keys = set(required.split())
    if not isinstance(obj, dict) or not keys <= obj.keys() <= keys.union(optional.split()):
        raise ValueError(f"字段缺失或多余，必填 {required}，可选 {optional or '无'}")


def number(value, key, pct=False):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 须为十进制数")
    if isinstance(value, D):
        n = value
        if not n.is_finite() or not -8 <= n.as_tuple().exponent <= 0 or n.adjusted() >= 18:
            raise ValueError(f"{key} 精度或范围无效")
    else:
        n = token(str(value))
    if pct:
        if not ZERO <= n <= HUNDRED:
            raise ValueError(f"{key} 超出 0 至 100")
    elif n <= ZERO:
        raise ValueError(f"{key} 须为正数")
    return n or ZERO


def day(raw):
    if not isinstance(raw, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", raw):
        raise ValueError("日期须为 YYYY-MM-DD")
    return date.fromisoformat(raw)


def show(n, places=12):
    result = n.quantize(ONE.scaleb(-places), rounding=ROUND_HALF_UP)
    return format(result, "f").rstrip("0").rstrip(".") if result else "0"


def quotient(num, den):
    # 仅在输出时除法。余数比较可避免循环小数在半分界附近二次舍入。
    places = 12
    if ZERO < num < den:
        shift = den.adjusted() - num.adjusted()
        places = 11 + shift + int(num.scaleb(shift) < den)
    scale = ONE.scaleb(places)
    units, remainder = divmod(num * scale, den)
    if remainder * 2 >= den:
        units += ONE
    return show(units / scale, places)


class Shares:
    """累计股数分子与正分母，避免逐笔除法改变阈值判定。"""

    def __init__(self):
        self.num, self.den = ZERO, ONE

    def add(self, num, den):
        self.num, self.den = self.num * den + num * self.den, self.den * den

    def display(self):
        return quotient(self.num, self.den)


def note(row, conversion, broad, price, ids, debt, warrants, alerts):
    fields(row, "id principal issue maturity rate_pct mode cap discount_pct coverage_pct strike")
    key = row["id"]
    if not isinstance(key, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,40}", key) or key in ids:
        raise ValueError("债券编号无效或重复")
    ids.add(key)
    issue, maturity = day(row["issue"]), day(row["maturity"])
    if not issue < maturity or not issue <= conversion <= maturity:
        raise ValueError("发行日须早于到期日，转股日须在两者之间（含端点）")
    days = D((conversion - issue).days)
    years, stub = divmod(days, D(365))
    if days > D(10950):
        raise ValueError("计息跨度超过 10950 天")
    principal = number(row["principal"], "principal")
    rate = number(row["rate_pct"], "rate_pct", True) / HUNDRED
    mode = row["mode"]
    if mode not in ("simple", "compound"):
        raise ValueError("mode 须为 simple 或 compound")
    # 本息均保留共同分母 365。
    simple = principal * (D(365) + rate * days)
    compound = principal * (ONE + rate) ** years * (D(365) + rate * stub)
    balance = simple if mode == "simple" else compound
    cap = number(row["cap"], "cap")
    discount = number(row["discount_pct"], "discount_pct", True)
    if discount == HUNDRED:
        raise ValueError("折扣不能达到 100%")
    discounted = price * (ONE - discount / HUNDRED)
    compared = discounted * broad
    basis = "cap" if cap < compared else "discount" if cap > compared else "tie"
    selected = min(cap, compared)
    num, den = balance * broad, D(365) * selected
    debt.add(num, den)
    coverage = number(row["coverage_pct"], "coverage_pct", True)
    strike = number(row["strike"], "strike")
    covered = principal * coverage / HUNDRED
    warrants.add(covered, strike)
    if conversion == maturity:
        alerts.append(dict(level="WARNING", code="AT_MATURITY", message=f"{key} 于到期日转股"))
    return dict(id=key, days=show(days), mode=mode,
                simple_interest=quotient(simple - principal * 365, D(365)),
                compound_interest=quotient(compound - principal * 365, D(365)),
                balance=quotient(balance, D(365)), cap_price=quotient(cap, broad),
                discount_price=quotient(discounted, ONE), basis=basis, price=quotient(selected, broad),
                shares=quotient(num, den), warrant_shares=quotient(covered, strike))


def calculate(data):
    # 最多 16 笔，单笔分母不足 80 位，复利幂最多 30 次。
    with localcontext() as ctx:
        ctx.prec = 8192
        ctx.rounding = ROUND_HALF_UP
        return solve(data)


def solve(data):
    fields(data, "founders preferred broad narrow cp1 round_price new_shares conversion notes",
           "threshold_pp")
    founders, pref, broad, narrow, cp, price, issued = (
        number(data[k], k) for k in "founders preferred broad narrow cp1 round_price new_shares".split())
    if not founders + pref <= narrow <= broad:
        raise ValueError("创始人股数与受保护股数之和须不超过狭义基数，狭义须不超过广义")
    threshold = number(data.get("threshold_pp", "25"), "threshold_pp", True)
    conversion = day(data["conversion"])
    if not isinstance(data["notes"], list) or len(data["notes"]) > 16:
        raise ValueError("notes 须为不超过16笔的数组")
    ids, alerts = set(), []
    debt, warrants = Shares(), Shares()
    notes = [note(row, conversion, broad, price, ids, debt, warrants, alerts)
             for row in data["notes"]]
    total = Shares()
    total.add(broad + issued, ONE)
    total.add(debt.num, debt.den)
    total.add(warrants.num, warrants.den)
    down = price < cp
    scenarios = {}
    for name, base in (("baseline", None), ("broad", broad), ("narrow", narrow), ("full", ZERO)):
        # CP2 = (CP1*A + 新股对价)/(A+C)，A=0 对应完全棘轮。
        p, q = cp, ONE
        if down and base is not None:
            p, q = cp * base + price * issued, base + issued
        bonus = pref * (cp * q - p)
        post = total.num * p + bonus * total.den
        denominator = total.den * p
        loss_num = HUNDRED * founders * (post - broad * denominator)
        loss_den = broad * post
        if name == "full" and down and loss_num > threshold * loss_den:
            alerts.append(dict(level="CRITICAL", code="FULL_RATCHET_CLIFF",
                               message="完全棘轮下创始人总降幅超过拟议阈值"))
        scenarios[name] = dict(
            cp2=quotient(p, q), ratio=quotient(cp * q, p), bonus_shares=quotient(bonus, p),
            total_shares=quotient(post, denominator),
            founder_pct=quotient(HUNDRED * founders * denominator, post),
            loss_pp=quotient(loss_num, loss_den),
            extra_loss_pp=quotient(HUNDRED * founders * bonus * total.den ** 2, total.num * post),
            warrant_pct=quotient(HUNDRED * warrants.num * denominator, warrants.den * post))
    return dict(policy=POLICY, disclaimer=NOTICE, threshold_pp=show(threshold),
                conversion=data["conversion"], down_round=down, cp1=show(cp),
                round_price=show(price), new_shares=show(issued), broad=show(broad),
                narrow=show(narrow), equivalent_shares=quotient(price * issued, cp),
                founder_before_pct=quotient(HUNDRED * founders, broad), notes=notes,
                note_shares=debt.display(), warrant_shares=warrants.display(),
                scenarios=scenarios, alerts=alerts)


def markdown(r):
    lines = [f"# {TITLE}", "", r["disclaimer"], "",
             f"转股日 {r['conversion']}，创始人原持股 {r['founder_before_pct']}%。"
             f"预警阈值 {r['threshold_pp']} 个百分点（{r['policy']}）。", "", "## 风险提示", ""]
    for alert in r["alerts"]:
        message = alert["message"]
        if alert["code"] == "AT_MATURITY":
            # 到期提示以编号开头，编号白名单排除了空格和反引号。
            note_id, detail = message.split(" ", 1)
            message = f"`{note_id}` {detail}"
        lines.append(f"- **{alert['level']}** {alert['code']} {message}")
    if not r["alerts"]:
        lines.append("无预警。")
    lines += ["", "## 反稀释与完全摊薄", "",
              f"原转股价 {r['cp1']}，本轮每股 {r['round_price']}，发行 {r['new_shares']} 股。"
              f"广义基数 {r['broad']}，狭义基数 {r['narrow']}，按原价折算 {r['equivalent_shares']} 股。", "",
              "|方案|转股价|转股比|增股|总股数|创始人 %|降幅（百分点）|较无保护多降（百分点）|权证 %|",
              "|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for name, row in r["scenarios"].items():
        lines.append("|" + LABELS[name] + "|" + "|".join(row.values()) + "|")
    lines += ["", "## 转债与权证", "",
              f"转债合计 {r['note_shares']} 股，权证全部行权 {r['warrant_shares']} 股。", "",
              "|编号|天数|计息|单利息|复利息|本息|上限价|折扣价|依据|转股价|股数|权证股数|",
              "|---|---:|---|---:|---:|---:|---:|---:|---|---:|---:|---:|"]
    for note_row in r["notes"]:
        cells = dict(note_row, id=f"`{note_row['id']}`")
        lines.append("|" + "|".join(cells.values()) + "|")
    return "\n".join(lines)


def demo():
    return dict(founders=600000, preferred=200000, broad=1000000, narrow=800000,
                cp1=10, round_price=2, new_shares=250000, conversion="2026-01-01",
                notes=[dict(id="N1", principal=100000, issue="2024-01-02", maturity="2026-01-01",
                            rate_pct=10, mode="compound", cap=1500000, discount_pct=20,
                            coverage_pct=10, strike=2)])


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--demo", action="store_true", help="脱敏演示")
    group.add_argument("--input", type=Path, help="UTF-8 JSON 文件，- 表示标准输入")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="严重预警返回 2")
    args = parser.parse_args(argv)
    try:
        if args.demo:
            data = demo()
        elif args.input == Path("-"):
            data = loads(sys.stdin.buffer.read().decode("utf-8-sig"))
        else:
            data = loads(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2) if args.format == "json" else markdown(report))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
