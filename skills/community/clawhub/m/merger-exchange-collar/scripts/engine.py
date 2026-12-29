#!/usr/bin/env python3
"""换股并购价格区间与碎股结算。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "换股并购价格区间与碎股结算"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作辅助测算，不构成最终审计结论或结算指令。"
ZERO = D("0")
CENT = D("0.01")
DISPLAY = D("0.000000000000000001")


def decimal_token(raw):
    if "e" in raw or "E" in raw or not re.fullmatch(r"-?[0-9]{1,30}(?:\.[0-9]{1,12})?", raw):
        raise ValueError("仅支持普通十进制数，整数部分最多 30 位，小数最多 12 位")
    value = D(raw)
    return value if value else ZERO


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def parse_input(raw):
    return json.loads(raw, parse_int=decimal_token, parse_float=decimal_token,
                      parse_constant=decimal_token, object_pairs_hook=unique_object)


def number(value, key, count=False):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 必须是数值")
    n = decimal_token(str(value)) if not isinstance(value, D) else value
    if (not n.is_finite() or n.adjusted() >= 30 or
            not -12 <= n.as_tuple().exponent <= 0 or n <= ZERO):
        raise ValueError(f"{key} 必须是有效正数")
    if count and n != n.to_integral_value(rounding=ROUND_HALF_UP):
        raise ValueError(f"{key} 必须为正整数")
    return n.to_integral_value(rounding=ROUND_HALF_UP) if count else n


def fields(obj, names):
    if not isinstance(obj, dict) or set(obj) != set(names.split()):
        raise ValueError(f"字段必须且仅包含 {names}")


def plain(n):
    if not n:
        return "0"
    s = format(n, "f")
    return s.rstrip("0").rstrip(".") if "." in s else s


def display(n):
    return plain(n.quantize(DISPLAY, rounding=ROUND_HALF_UP))


def calculate(data):
    with localcontext() as ctx:
        # 30 integer + 12 fractional digits per input. Keep products and
        # remainders exact and ample guard digits for cent rounding.
        ctx.prec = 320
        ctx.rounding = ROUND_HALF_UP
        return settle(data)


def settle(data):
    fields(data, "closes volumes price_band target_per_share holders")
    for key in ("closes", "volumes", "holders"):
        if not isinstance(data[key], list) or not data[key]:
            raise ValueError(f"{key} 必须为非空数组")
    if len(data["closes"]) != len(data["volumes"]):
        raise ValueError("收盘价与成交量必须一一对应")
    band = data["price_band"]
    fields(band, "lower upper")
    low = number(band["lower"], "lower")
    high = number(band["upper"], "upper")
    if low > high:
        raise ValueError("区间下限不能大于上限")
    target = number(data["target_per_share"], "target_per_share")
    amount = volume = ZERO
    for close, qty in zip(data["closes"], data["volumes"]):
        qty = number(qty, "volumes", count=True)
        amount += number(close, "closes") * qty
        volume += qty

    # All three prices share the denominator volume. Compare before division.
    lower, upper = low * volume, high * volume
    clipped = min(max(amount, lower), upper)
    alerts = []
    if amount != clipped:
        code, side = ("BELOW_BAND", "低于下限") if amount < lower else ("ABOVE_BAND", "高于上限")
        alerts.append(dict(level="CRITICAL", code=code,
                           message=f"加权价{side}，换股按边界价计算，请复核。"))

    numerator = target * volume
    seen = set()
    rows = []
    total_shares = total_cash = ZERO
    for holder in data["holders"]:
        fields(holder, "id lots")
        ident = holder["id"]
        if not isinstance(ident, str) or not re.fullmatch(r"[A-Za-z0-9_\-\u4e00-\u9fff]{1,64}", ident):
            raise ValueError("持有人编号须为 1 至 64 位汉字、英文字母、数字、下划线或短横线")
        if ident in seen:
            raise ValueError("持有人编号重复")
        seen.add(ident)
        lots = number(holder["lots"], "lots", count=True)
        whole, remainder = divmod(lots * numerator, clipped)
        cash = (remainder * amount / (clipped * volume)).quantize(CENT, rounding=ROUND_HALF_UP)
        total_shares += whole
        total_cash += cash
        rows.append(dict(id=ident, lots=plain(lots), whole_shares=plain(whole),
                         fraction=display(remainder / clipped), cash=format(cash, "f")))
    return dict(policy=POLICY, disclaimer=NOTICE, lower=plain(low), upper=plain(high),
                target_per_share=plain(target), vwap=display(amount / volume),
                clipped_price=display(clipped / volume), exchange_ratio=display(numerator / clipped),
                holders=rows, total_whole_shares=plain(total_shares),
                total_cash=format(total_cash, "f"), alerts=alerts)


def build_demo_data():
    return dict(closes=[12, 14], volumes=[1000, 3000], price_band=dict(lower=8, upper=12),
                target_per_share=9, holders=[dict(id="甲", lots=100), dict(id="乙", lots=103)])


def render_markdown(r):
    lines = [f"# {TITLE}", "", r["disclaimer"], "", f"区间及结算规则均为{r['policy']}。",
             "", "## 定价与复核", "",
             f"价格区间 [{r['lower']}, {r['upper']}] 元，每股目标价 {r['target_per_share']} 元。",
             f"加权价（碎股计价）{r['vwap']} 元，换股计价 {r['clipped_price']} 元，换股比例 {r['exchange_ratio']}。",
             "", "价格、比例和碎股最多展示 18 位小数，结算使用未舍入值。", ""]
    lines.extend(f"- **{a['level']}** {a['code']} {a['message']}" for a in r["alerts"])
    if not r["alerts"]:
        lines.append("加权价在区间内，无越界预警。")
    lines += ["", "## 逐户结算", "", "|持有人|原股数|发行整股|碎股|现金（元）|", "|---|---:|---:|---:|---:|"]
    for h in r["holders"]:
        lines.append(f"|`{h['id']}`|{h['lots']}|{h['whole_shares']}|{h['fraction']}|{h['cash']}|")
    lines += ["", f"合计发行 {r['total_whole_shares']} 股，逐户四舍五入到分后合计支付 {r['total_cash']} 元。"]
    return "\n".join(lines)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件，- 表示标准输入")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="越界时返回 2")
    args = parser.parse_args(argv)
    try:
        if args.demo:
            data = build_demo_data()
        elif str(args.input) == "-":
            data = parse_input(sys.stdin.buffer.read().decode("utf-8-sig"))
        else:
            data = parse_input(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError, OverflowError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and report["alerts"] else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
