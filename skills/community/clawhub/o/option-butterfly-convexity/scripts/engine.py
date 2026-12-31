#!/usr/bin/env python3
"""期权不等距蝶式凸性核验。"""

import argparse
import json
import re
import sys
from datetime import date
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from itertools import combinations
from pathlib import Path

TITLE = "期权不等距蝶式凸性核验"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅供辅助核验，非最终审计结论或交易建议。未计费用、乘数、滑点及盘口深度。"
ZERO = D("0")


def token(raw):
    if "e" in raw or "E" in raw or not re.fullmatch(r"-?[0-9]{1,24}(?:\.[0-9]{1,12})?", raw):
        raise ValueError("仅接受普通十进制，整数最多24位，小数最多12位")
    return D(raw)


def number(value, name):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{name} 必须为十进制数")
    if isinstance(value, D):
        if not value.is_finite() or not -12 <= value.as_tuple().exponent <= 0 or value.adjusted() >= 24:
            raise ValueError(f"{name} 超出精度范围")
        n = value
    else:
        n = token(str(value))
    if n < ZERO:
        raise ValueError(f"{name} 不能为负")
    return n or ZERO


def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def decode(raw):
    return json.loads(raw, parse_float=token, parse_int=token, parse_constant=token,
                      object_pairs_hook=unique)


def fields(obj, names):
    if not isinstance(obj, dict) or set(obj) != set(names.split()):
        raise ValueError(f"字段必须且仅为 {names}")


def validate(data):
    fields(data, "lot_step calls")
    step = number(data["lot_step"], "lot_step")
    if not step or step != step.to_integral_value():
        raise ValueError("lot_step 必须是正整数")
    calls = data["calls"]
    if not isinstance(calls, list) or not 3 <= len(calls) <= 50:
        raise ValueError("calls 需要 3 至 50 条报价")
    ids, strikes, rows = set(), set(), []
    expiry = None
    for row in calls:
        fields(row, "id expiry strike bid ask")
        key, day = row["id"], row["expiry"]
        if not isinstance(key, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,48}", key) or key in ids:
            raise ValueError("报价 id 无效或重复")
        if not isinstance(day, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", day):
            raise ValueError("expiry 需要 YYYY-MM-DD")
        date.fromisoformat(day)
        if expiry is not None and expiry != day:
            raise ValueError("到期日必须一致")
        expiry = day
        strike, bid, ask = (number(row[k], k) for k in ("strike", "bid", "ask"))
        if not strike or strike in strikes:
            raise ValueError("行权价必须为正且唯一")
        if bid > ask:
            raise ValueError("买价不能高于卖价")
        ids.add(key)
        strikes.add(strike)
        rows.append((strike, key, bid, ask))
    return step, expiry, sorted(rows)


def plain(n):
    s = format(n or ZERO, "f")
    return s.rstrip("0").rstrip(".") if "." in s else s


def rounded(n, unit):
    return plain(n.quantize(D(unit), rounding=ROUND_HALF_UP))


def check(triple, step):
    (low, _, _, ask_l), (mid, _, bid, _), (high, _, _, ask_r) = triple
    left, right = mid - low, high - mid
    span = left + right
    # 有限小数可直接用欧几里得算法求公因子，避免用近似权重反推手数。
    a, b = left, right
    while b:
        a, b = b, a % b
    buy_l, buy_r = (right / a) * step, (left / a) * step
    sell = buy_l + buy_r
    proceeds = bid * sell
    cost = ask_l * buy_l + ask_r * buy_r
    net = proceeds - cost
    return dict(ids=[q[1] for q in triple], strikes=[plain(q[0]) for q in triple],
                weights=[rounded(gap / span, "0.00000001") for gap in (right, left)],
                lots=[plain(n) for n in (buy_l, sell, buy_r)],
                body_proceeds=plain(proceeds), wing_cost=plain(cost),
                net_exact=plain(net), net_credit=rounded(net, "0.01"),
                level="CRITICAL" if net > ZERO else "OK")


def calculate(data):
    with localcontext() as ctx:
        # 差距整数化最多36位，步长24位，报价36位，另留加总和舍入空间。
        ctx.prec = 120
        ctx.rounding = ROUND_HALF_UP
        step, expiry, rows = validate(data)
        results = [check(t, step) for t in combinations(rows, 3)]
        return dict(policy=POLICY, disclaimer=NOTICE, expiry=expiry, lot_step=plain(step),
                    critical_count=sum(1 for t in results if t["level"] == "CRITICAL"),
                    triples=results)


def demo():
    return dict(lot_step=2, calls=[
        dict(id=key, expiry="2030-06-21", strike=k, bid=bid, ask=ask)
        for key, k, bid, ask in [("C", 110, "1.8", 2), ("A", 95, 10, 11),
                                 ("B", 100, "8.5", 9), ("D", 120, "0.4", 1)]])


def markdown(r):
    lines = [f"# {TITLE}", "", r["disclaimer"], "",
             f"到期日 {r['expiry']}，步长 {r['lot_step']} 手。共 {len(r['triples'])} 组，"
             f"正净额 {r['critical_count']} 组。",
             f"净额严格大于 0 时标记 CRITICAL（{r['policy']}），按精确值判断。", "",
             "## 按行权价从低到高买、卖、买", "",
             "|报价编号|行权价|左右翼权重|手数|中腿收入|双翼成本|精确净额|净额（舍入）|级别|",
             "|---|---|---|---|---:|---:|---:|---:|---|"]
    for t in r["triples"]:
        cells = [" / ".join(t[k]) for k in ("ids", "strikes", "weights", "lots")]
        cells.extend(t[k] for k in ("body_proceeds", "wing_cost", "net_exact", "net_credit", "level"))
        lines.append("|" + "|".join(cells) + "|")
    return "\n".join(lines)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="json")
    parser.add_argument("--strict-exit", action="store_true", help="正净额时返回 2")
    args = parser.parse_args(argv)
    try:
        data = demo() if args.demo else decode(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError, OverflowError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(markdown(report) if args.format == "md" else json.dumps(report, ensure_ascii=False, indent=2))
    return 2 if args.strict_exit and report["critical_count"] else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
