#!/usr/bin/env python3
"""天然气照付不议与补提权结转。"""

import argparse
import heapq
import json
import re
import sys
from decimal import Decimal, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "天然气照付不议与补提权结转"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作合同结算辅助工具，不构成最终审计或结算依据。"
ZERO = Decimal("0")
CENT = Decimal("0.01")


def number(value, key):
    if isinstance(value, bool) or not isinstance(value, (str, int, Decimal)):
        raise ValueError(f"{key} 必须为十进制数")
    if isinstance(value, str) and not re.fullmatch(r"-?[0-9]{1,40}(?:\.[0-9]{1,20})?", value):
        raise ValueError(f"{key} 须为普通十进制，整数最多40位，小数最多20位")
    n = Decimal(value)
    if not n.is_finite() or n < ZERO or n.adjusted() >= 40 or n.as_tuple().exponent < -20:
        raise ValueError(f"{key} 为负数、非有限数或超出精度范围")
    return n if n else ZERO


def raw_number(token):
    if "e" in token or "E" in token:
        raise ValueError("不接受科学计数法")
    return number(token, "JSON 数值")


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 含重复字段")
    return obj


def read_input(path):
    return json.loads(path.read_text(encoding="utf-8-sig"), parse_float=raw_number,
                      parse_int=raw_number, parse_constant=raw_number,
                      object_pairs_hook=unique_object)


def year(value, key):
    n = number(value, key)
    if n != n.to_integral_value() or not Decimal("1") <= n <= Decimal("9999"):
        raise ValueError(f"{key} 须为 1 至 9999 的整数年份")
    return int(n)


def fields(row, required, optional=""):
    keys = set(required.split())
    if not isinstance(row, dict) or not keys <= row.keys() <= keys.union(optional.split()):
        raise ValueError(f"必填字段 {required}，可选字段 {optional or '无'}")


def plain(n):
    s = format(n, "f")
    return s.rstrip("0").rstrip(".") if "." in s else s


def lot(vintage, last, volume):
    return dict(vintage=vintage, last_valid_year=last, volume=plain(volume))


def opening(credits, first):
    seen = set()
    rights = []
    for row in credits:
        fields(row, "vintage last_valid_year volume")
        vintage = year(row["vintage"], "vintage")
        last = year(row["last_valid_year"], "last_valid_year")
        if vintage in seen or vintage >= first or last <= vintage:
            raise ValueError("期初来源年须唯一、早于首年并早于末效年")
        seen.add(vintage)
        volume = number(row["volume"], "volume")
        if volume:
            heapq.heappush(rights, (last, vintage, volume))
    return rights


def calculate(data):
    with localcontext() as ctx:
        # 单项最多60位有效数字，乘积最多120位，预留跨年合计位数。
        ctx.prec = 132
        ctx.rounding = ROUND_HALF_UP
        return settle(data)


def settle(data):
    fields(data, "years credits")
    if not isinstance(data["years"], list) or not data["years"] or not isinstance(data["credits"], list):
        raise ValueError("years 须为非空数组，credits 须为数组")
    annual, alerts = [], []
    total = ZERO
    previous = None
    for row in data["years"]:
        fields(row, "year minimum delivered price", "last_valid_year")
        y = year(row["year"], "year")
        if previous is None:
            rights = opening(data["credits"], y)
            balance = sum((v for _, _, v in rights), ZERO)
        elif y <= previous:
            raise ValueError("结算年份须严格递增且唯一")
        previous = y
        m, d, price = (number(row[k], k) for k in ("minimum", "delivered", "price"))
        last = None
        if "last_valid_year" in row:
            last = year(row["last_valid_year"], "last_valid_year")
            if last <= y:
                raise ValueError("新增权利的末效年须晚于来源年")
        if m > d and last is None:
            raise ValueError("欠提年度必须指定 last_valid_year")

        start = balance
        expired, used = [], []
        while rights and rights[0][0] < y:
            expiry, origin, volume = heapq.heappop(rights)
            expired.append(lot(origin, expiry, volume))
            balance -= volume
        if expired:
            alerts.append(dict(year=y, level="CRITICAL", code="EXPIRED",
                               message=f"过期未用量 {plain(start - balance)}"))

        remaining = max(d - m, ZERO)
        redeemed = ZERO
        while rights and remaining:
            expiry, origin, volume = heapq.heappop(rights)
            take = min(volume, remaining)
            used.append(lot(origin, expiry, take))
            redeemed += take
            remaining -= take
            if volume > take:
                heapq.heappush(rights, (expiry, origin, volume - take))

        issued = max(m - d, ZERO)
        if issued:
            heapq.heappush(rights, (last, y, issued))
            alerts.append(dict(year=y, level="WARNING", code="SHORTFALL",
                               message=f"欠提并新增补提权 {plain(issued)}"))
        balance += issued - redeemed
        billed = max(m, d) - redeemed
        amount = (price * billed).quantize(CENT, rounding=ROUND_HALF_UP)
        total += amount
        annual.append(dict(year=y, minimum=plain(m), delivered=plain(d), price=plain(price),
                           opening=plain(start), expired=expired, used=used, redeemed=plain(redeemed),
                           issued=plain(issued), last_valid_year=last, closing=plain(balance),
                           billed=plain(billed), amount=format(amount, "f")))
    return dict(policy=POLICY, disclaimer=NOTICE, years=annual, alerts=alerts,
                total_amount=format(total, "f"),
                credits=[lot(v, e, q) for e, v, q in sorted(rights)])


def build_demo_data():
    return dict(credits=[lot(2021, 2023, 500), lot(2022, 2025, 800)],
                years=[dict(year=2024, minimum=10000, delivered=9200, price="2.35", last_valid_year=2027),
                       dict(year=2025, minimum=10000, delivered=11100, price="2.42"),
                       dict(year=2026, minimum=10000, delivered=10000, price="2.50")])


def lots_text(items):
    return "、".join(f"{x['vintage']}→{x['last_valid_year']}（{x['volume']}）" for x in items) or "无"


def render_markdown(report):
    lines = [f"# {TITLE}", "", report["disclaimer"], f"合同参数与预警分级均为{report['policy']}。",
             "", "## 年度结算", "", "|年度|最低量|交付|单价|期初|新增|新增末效年|抵扣|期末|计费量|金额（元）|",
             "|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for r in report["years"]:
        lines.append(f"|{r['year']}|{r['minimum']}|{r['delivered']}|{r['price']}|{r['opening']}|"
                     f"{r['issued']}|{r['last_valid_year'] or '—'}|{r['redeemed']}|{r['closing']}|"
                     f"{r['billed']}|{r['amount']}|")
    lines += ["", f"合计 **{report['total_amount']} 元**", "", "## 补提权明细（来源年→末效年，括号内为数量）", ""]
    for r in report["years"]:
        lines.append(f"- {r['year']} 年过期 {lots_text(r['expired'])}，抵扣 {lots_text(r['used'])}")
    lines += ["", f"期末结转 {lots_text(report['credits'])}", "", "## 风险提示", ""]
    lines.extend(f"- {a['year']} **{a['level']}** {a['code']} {a['message']}" for a in report["alerts"])
    if not report["alerts"]:
        lines.append("无预警。")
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
    parser.add_argument("--strict-exit", action="store_true", help="出现 CRITICAL 时返回 2")
    args = parser.parse_args(argv)
    try:
        report = calculate(build_demo_data() if args.demo else read_input(args.input))
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(render_markdown(report) if args.format == "md" else
          json.dumps(report, ensure_ascii=False, indent=2))
    critical = any(a["level"] == "CRITICAL" for a in report["alerts"])
    return 2 if args.strict_exit and critical else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
