#!/usr/bin/env python3
"""采购全量折扣跨档补量核算。"""

import argparse
import json
import re
import sys
from bisect import bisect_right
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "采购全量折扣跨档补量核算"
POLICY = "拟议 / PENDING_POLICY_PARAM"
DISCLAIMER = "仅作采购核算辅助工具，不构成最终审计结论或下单授权。"


def decimal_token(token):
    if "e" in token or "E" in token or not re.fullmatch(
            r"-?[0-9]{1,30}(?:\.[0-9]{1,12})?", token):
        raise ValueError("仅接受普通十进制数，整数部分最多 30 位，小数最多 12 位")
    return D(token)


def number(value, key, count=False):
    if isinstance(value, bool) or not isinstance(value, (str, D, int)):
        raise ValueError(f"{key} 须为十进制数")
    n = decimal_token(str(value)) if not isinstance(value, D) else value
    if not n.is_finite() or n < 0 or n.adjusted() >= 30 or n.as_tuple().exponent < -12:
        raise ValueError(f"{key} 必须是范围内的非负数")
    if count and (not n or n != n.to_integral_value()):
        raise ValueError(f"{key} 须为正整数")
    return n.to_integral_value() if count else (n or D(0))


def plain(n):
    return format(n.normalize(), "f")


def money(n):
    return format(n.quantize(D("0.01"), rounding=ROUND_HALF_UP), "f")


def fields(obj, required, optional=()):
    if not isinstance(obj, dict) or not required <= obj.keys() <= required.union(optional):
        raise ValueError("字段缺失或多余，必填 " + ", ".join(sorted(required)))


def parse_tiers(rows):
    if not isinstance(rows, list) or not rows:
        raise ValueError("tiers 必须为非空数组")
    ids = set()
    result = []
    for row in rows:
        fields(row, {"id", "start", "rate"})
        name = row["id"]
        if not isinstance(name, str) or not re.fullmatch(r"[\w-]{1,64}", name) or name in ids:
            raise ValueError("档位 id 无效或重复")
        ids.add(name)
        start = number(row["start"], "start", True)
        if result and start <= result[-1][0]:
            raise ValueError("档位起点必须严格递增")
        result.append((start, name, number(row["rate"], "rate")))
    return result


def calculate(data):
    with localcontext() as ctx:
        # 整包数量最多 31 位，乘单价并合计后最多 62 位整数、12 位小数。
        ctx.prec = 80
        ctx.rounding = ROUND_HALF_UP
        return _calculate(data)


def _calculate(data):
    fields(data, {"required_units", "pack_size", "holding_cost", "tiers"},
           {"quoted_baseline_rate"})
    demand = number(data["required_units"], "required_units", True)
    pack = number(data["pack_size"], "pack_size", True)
    holding = number(data["holding_cost"], "holding_cost")
    tiers = parse_tiers(data["tiers"])
    starts = [tier[0] for tier in tiers]

    def packed(q):
        return ((q + pack - D(1)) // pack) * pack

    base = packed(demand)
    if starts[0] > base:
        raise ValueError("档位未覆盖整包基准量")
    breaks = [dict(id=name, start=plain(start), rate=plain(rate),
                   packed_start=plain(packed(start))) for start, name, rate in tiers]
    orders = {base} | {packed(start) for start in starts if start > base}
    candidates = []
    alerts = []
    quoted = None
    best = None
    for units in sorted(orders):
        _, name, rate = tiers[bisect_right(starts, units) - 1]
        excess = units - demand
        purchase = units * rate
        carry = excess * holding
        total = purchase + carry
        if units == base:
            baseline_total = total
            if "quoted_baseline_rate" in data:
                quoted = number(data["quoted_baseline_rate"], "quoted_baseline_rate")
                if quoted != rate:
                    alerts.append(dict(level="CRITICAL", code="BASELINE_RATE_CONFLICT",
                                       message="基准报价与整包实际档位单价冲突，请复核报价。"))
        row = dict(units=plain(units), tier_id=name, rate=plain(rate),
                   surplus=plain(excess), purchase=money(purchase),
                   carrying=money(carry), total=money(total))
        candidates.append(row)
        if best is None or (total, units) < best:
            best = total, units
            chosen = row
    if best[1] > base:
        alerts.append(dict(level="WARNING", code="EXTRA_PACKS",
                           message="最低成本方案需额外补量，请核实库存容量。"))
    return dict(title=TITLE, policy=POLICY, disclaimer=DISCLAIMER,
                required_units=plain(demand), pack_size=plain(pack), holding_cost=plain(holding),
                quoted_baseline_rate=None if quoted is None else plain(quoted),
                tiers=breaks, candidates=candidates, baseline=candidates[0], chosen=chosen,
                extra_units=plain(best[1] - base), savings=money(baseline_total - best[0]),
                alerts=alerts)


def render_markdown(r):
    base, chosen = r["baseline"], r["chosen"]
    lines = [f"# {TITLE}", "", f"{POLICY}。{DISCLAIMER}", "",
             f"需求 {r['required_units']} 件，每包 {r['pack_size']} 件，"
             f"每件余量持有成本 {r['holding_cost']} 元。基准报价单价 {r['quoted_baseline_rate'] or '未提供'}。",
             "", "## 核算结果", "",
             f"按档位表，基准 {base['units']} 件共 {base['total']} 元，"
             f"最低成本为 {chosen['units']} 件共 {chosen['total']} 元。"
             f"补量 {r['extra_units']} 件，节省 {r['savings']} 元。", "",
             "## 复核提示", ""]
    lines.extend(f"- **{a['level']}** {a['code']}　{a['message']}" for a in r["alerts"])
    if not r["alerts"]:
        lines.append("无预警。")
    lines += ["", "## 全量单价档位", "", "|档位|起点|整包起点|单价（元）|", "|---|---:|---:|---:|"]
    lines.extend("|{id}|{start}|{packed_start}|{rate}|".format(**t) for t in r["tiers"])
    lines += ["", "## 候选成本（元）", "", "|订量|实际档位|单价|余量|采购额|持有成本|合计|",
              "|---:|---|---:|---:|---:|---:|---:|"]
    lines.extend("|{units}|{tier_id}|{rate}|{surplus}|{purchase}|{carrying}|{total}|".format(**c)
                 for c in r["candidates"])
    return "\n".join(lines)


def build_demo_data():
    return dict(required_units=93, pack_size=10, holding_cost="0.5", quoted_baseline_rate=10,
                tiers=[dict(id="A", start=1, rate=10), dict(id="B", start=98, rate=9),
                       dict(id="C", start=111, rate=8), dict(id="D", start=119, rate=7)])


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 含重复字段")
    return obj


def parse_json(raw):
    return json.loads(raw, parse_int=decimal_token, parse_float=decimal_token,
                      parse_constant=decimal_token, object_pairs_hook=unique_object)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="严重冲突返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else parse_json(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
