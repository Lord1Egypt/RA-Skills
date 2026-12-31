#!/usr/bin/env python3
"""流动资产折扣变现生存期。"""

import argparse
import json
import re
import sys
from datetime import date
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "流动资产折扣变现生存期"
ZERO = D("0")
STEP = D("0.000001")
CENT = D("0.01")


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 含重复字段")
    return obj


def token(raw):
    if "e" in raw or "E" in raw or raw in ("NaN", "Infinity", "-Infinity"):
        raise ValueError("仅接受有限普通十进制数")
    return D(raw)


def load_json(raw):
    return json.loads(raw, parse_float=token, parse_int=token,
                      parse_constant=token, object_pairs_hook=unique_object)


def number(value, key):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 必须为十进制数")
    if isinstance(value, str) and not re.fullmatch(r"-?[0-9]+(?:\.[0-9]{1,6})?", value):
        raise ValueError(f"{key} 格式无效")
    n = D(value)
    if (not n.is_finite() or not ZERO <= n < D("1E24")
            or not -6 <= n.as_tuple().exponent <= 0):
        raise ValueError(f"{key} 须非负、小于 10 的 24 次方且最多六位小数")
    return n or ZERO


def fields(obj, keys):
    if not isinstance(obj, dict) or obj.keys() != set(keys.split()):
        raise ValueError(f"对象字段须为 {keys}")


def rows(obj, key):
    value = obj[key]
    if not isinstance(value, list):
        raise ValueError(f"{key} 须为数组")
    return value


def asset_id(row):
    key = row["asset_id"]
    if not isinstance(key, str) or not re.fullmatch(r"[A-Za-z0-9_\-\u4e00-\u9fff]{1,64}", key):
        raise ValueError("asset_id 格式无效")
    return key


def validate(data):
    fields(data, "opening_cash assets days")
    cash = number(data["opening_cash"], "opening_cash")
    units = {}
    for item in rows(data, "assets"):
        fields(item, "asset_id units")
        key = asset_id(item)
        if key in units:
            raise ValueError("资产编号重复")
        units[key] = number(item["units"], "units")

    schedule = []
    previous = ""
    for day in rows(data, "days"):
        fields(day, "date outflow levels")
        stamp = day["date"]
        if (not isinstance(stamp, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", stamp)
                or date.fromisoformat(stamp).isoformat() != stamp or stamp <= previous):
            raise ValueError("日期须为严格递增的 YYYY-MM-DD")
        previous = stamp
        levels = []
        seen = set()
        for level in rows(day, "levels"):
            fields(level, "asset_id net_price depth")
            key = asset_id(level)
            price = number(level["net_price"], "net_price")
            depth = number(level["depth"], "depth")
            if key not in units or not price or (key, price) in seen:
                raise ValueError("未知资产、非正净价或当日同资产重复价档")
            seen.add((key, price))
            levels.append((key, price, depth))
        levels.sort(key=lambda x: (-x[1], x[0]))
        schedule.append((stamp, number(day["outflow"], "outflow"), levels))
    if not schedule:
        raise ValueError("days 不得为空")
    return cash, units, schedule


def exact(n):
    return format(n.normalize(), "f") if n else "0"


def money(n):
    return format(n.quantize(CENT, rounding=ROUND_HALF_UP), "f")


def calculate(data):
    with localcontext() as ctx:
        # Two 30-digit operands per fill, plus room for aggregation.
        ctx.prec = 96
        ctx.rounding = ROUND_HALF_UP
        cash, units, schedule = validate(data)
        opening = cash
        daily = []
        first = None
        covered = ZERO
        for stamp, outflow, levels in schedule:
            start = cash
            fills = []
            for key, price, depth in levels:
                if cash >= outflow:
                    break
                available = min(depth, units[key])
                if not available:
                    continue
                # Exact ceiling in tradable steps, without rounded division.
                steps, rest = divmod(outflow - cash, price * STEP)
                if rest:
                    steps += D(1)
                sold = min(available, steps * STEP)
                proceeds = sold * price
                units[key] -= sold
                cash += proceeds
                fills.append(dict(asset_id=key, net_price=exact(price), units=exact(sold),
                                  proceeds=exact(proceeds)))
            shortage = max(ZERO, outflow - cash)
            daily.append(dict(date=stamp, opening_cash=money(start), outflow=money(outflow),
                              proceeds=money(cash - start), closing_cash=money(max(ZERO, cash - outflow)),
                              shortfall=money(shortage), fills=fills))
            if shortage:
                first = stamp
                break
            cash -= outflow
            covered += D(1)

        return dict(skill_id="468_liquidity_survival", title=TITLE,
                    policy="拟议 / PENDING_POLICY_PARAM",
                    disclaimer="仅作情景测算辅助工具，不构成最终审计结论或变现承诺。",
                    status="CRITICAL" if first else "OK", opening_cash=money(opening),
                    covered_days=exact(covered), first_uncovered_date=first,
                    shortfall=money(shortage), shortfall_exact=exact(shortage),
                    daily=daily, remaining_units={k: exact(v) for k, v in units.items()})


def build_demo_data():
    return {"opening_cash": "200", "assets": [
        {"asset_id": "A", "units": "10"}, {"asset_id": "B", "units": "5"}],
        "days": [
            {"date": "2026-04-01", "outflow": "100", "levels": []},
            {"date": "2026-04-02", "outflow": "390", "levels": [
                {"asset_id": "B", "net_price": "90", "depth": "4"},
                {"asset_id": "A", "net_price": "100", "depth": "2"}]},
            {"date": "2026-04-03", "outflow": "980", "levels": [
                {"asset_id": "A", "net_price": "95", "depth": "6"},
                {"asset_id": "B", "net_price": "80", "depth": "8"}]}]}


def render_markdown(r):
    lines = [f"# {TITLE}", "", r["policy"], "", r["disclaimer"], "",
             f"**{r['status']}**　已覆盖 {r['covered_days']} 个列示日，"
             f"首个未覆盖日 {r['first_uncovered_date'] or '无'}，"
             f"缺口 {r['shortfall']} 元（精确值 {r['shortfall_exact']} 元）。",
             "", "## 逐日资金（元）", "", "|日期|期初|应付|变现|期末|缺口|",
             "|---|---:|---:|---:|---:|---:|"]
    for day in r["daily"]:
        lines.append("|" + "|".join(day[k] for k in (
            "date", "opening_cash", "outflow", "proceeds", "closing_cash", "shortfall")) + "|")
    lines += ["", "## 成交明细", "", "|日期|资产|净价（元）|份额|回款（元）|",
              "|---|---|---:|---:|---:|"]
    for day in r["daily"]:
        for f in day["fills"]:
            lines.append(f"|{day['date']}|{f['asset_id']}|{f['net_price']}|{f['units']}|{f['proceeds']}|")
    lines += ["", "## 剩余份额", ""]
    lines.extend(f"- {k}　{v}" for k, v in r["remaining_units"].items())
    return "\n".join(lines)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="出现缺口返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else load_json(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (OSError, ValueError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2) if args.format == "json"
          else render_markdown(report))
    return 2 if args.strict_exit and report["status"] == "CRITICAL" else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
