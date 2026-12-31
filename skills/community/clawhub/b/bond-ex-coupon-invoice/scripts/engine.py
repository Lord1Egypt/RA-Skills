#!/usr/bin/env python3
"""债券除息交割净全价核算。"""

import argparse
import json
import re
import sys
from datetime import date
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "债券除息交割净全价核算"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅供辅助核算，不构成最终审计结论或交割指令。"
DATES = ("period_start", "period_end", "ex_date", "settlement")
REQUIRED = {"clean_quote", "face", "coupon_cash", *DATES}
OWNERS = {"buyer": "买方", "seller": "卖方"}


def decimal_token(token):
    if "e" in token or "E" in token or not re.fullmatch(
            r"-?[0-9]{1,60}(?:\.[0-9]{1,60})?", token):
        raise ValueError("仅接受普通十进制数，整数及小数部分各最多 60 位")
    return D(token)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def loads(raw):
    return json.loads(raw, parse_int=decimal_token, parse_float=decimal_token,
                      parse_constant=decimal_token, object_pairs_hook=unique_object)


def number(value, key):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 必须是十进制数")
    if isinstance(value, D):
        if not value.is_finite() or value.adjusted() >= 60 or value.as_tuple().exponent < -60:
            raise ValueError(f"{key} 数值无效或超长")
        n = value
    else:
        n = decimal_token(str(value))
    if n < 0 or (key == "face" and not n):
        raise ValueError("面值须为正，报价与票息不得为负")
    return n if n else D(0)


def day(value, key):
    if not isinstance(value, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
        raise ValueError(f"{key} 须为 YYYY-MM-DD")
    return date.fromisoformat(value)


def money(value):
    rounded = value.quantize(D("0.01"), rounding=ROUND_HALF_UP)
    return format(rounded if rounded else rounded.copy_abs(), "f")


def invoice(row):
    if not isinstance(row, dict) or not REQUIRED <= row.keys() <= REQUIRED | {"id", "declared_owner"}:
        raise ValueError("交割记录字段缺失或多余")
    identifier = row.get("id", "single")
    if not isinstance(identifier, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", identifier):
        raise ValueError("id 格式错误")
    if "declared_owner" in row and row["declared_owner"] not in tuple(OWNERS):
        raise ValueError("declared_owner 须为 buyer 或 seller")
    start, end, ex, settlement = (day(row[k], k) for k in DATES)
    if not start < end:
        raise ValueError("计息期起日须早于止日")
    if not start <= ex < end or not start <= settlement < end:
        raise ValueError("除息日和交割日须在计息期内，含起日不含止日")
    quote = number(row["clean_quote"], "clean_quote")
    face = number(row["face"], "face")
    coupon = number(row["coupon_cash"], "coupon_cash")
    elapsed = D((settlement - start).days)
    total = D((end - start).days)
    is_ex = settlement >= ex
    owner = "seller" if is_ex else "buyer"
    alerts = []
    if row.get("declared_owner", owner) != owner:
        alerts.append(dict(level="CRITICAL", code="OWNER_CONFLICT",
                           message="申报票息归属与交割日推算结果冲突"))

    # 两个输入相乘最多 240 位，按共同分母合并后再除，避免半分边界相消。
    with localcontext() as ctx:
        ctx.prec = 280
        ctx.rounding = ROUND_HALF_UP
        clean = quote * face / D(100)
        accrued_num = coupon * elapsed
        deduction = coupon if is_ex else D(0)
        signed_num = accrued_num - deduction * total
        dirty_num = clean * total + signed_num
        return dict(id=identifier, elapsed_days=int(elapsed), period_days=int(total),
                    clean_amount=money(clean), prorated_coupon=money(accrued_num / total),
                    coupon_deduction=money(deduction), signed_accrual=money(signed_num / total),
                    dirty_amount=money(dirty_num / total), coupon_owner=owner,
                    declared_owner=row.get("declared_owner"), alerts=alerts)


def calculate(data):
    batch = isinstance(data, dict) and set(data) == {"trades"}
    rows = data["trades"] if batch else [data]
    if not isinstance(rows, list) or not rows:
        raise ValueError("trades 须为非空数组")
    results = []
    seen = set()
    for row in rows:
        if batch and (not isinstance(row, dict) or "id" not in row):
            raise ValueError("批量记录必须提供 id")
        result = invoice(row)
        if result["id"] in seen:
            raise ValueError("id 重复")
        seen.add(result["id"])
        results.append(result)
    return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, results=results)


def build_demo_data():
    base = dict(clean_quote="99.85", face="100000", coupon_cash="1800",
                period_start="2024-01-01", period_end="2024-07-01", ex_date="2024-06-26")
    return dict(trades=[dict(base, id="A", settlement="2024-06-25"),
                        dict(base, id="B", settlement="2024-06-26", declared_owner="buyer")])


def render_markdown(report):
    lines = [f"# {TITLE}", "", POLICY, "", NOTICE, "", "## 交割明细（元）", "",
             "|编号|已过天数|总天数|净价金额|按日票息|扣除票息|带符号应计|全价金额|票息归属|申报归属|",
             "|---|---:|---:|---:|---:|---:|---:|---:|---|---|"]
    risks = []
    for r in report["results"]:
        lines.append("|`{id}`|{elapsed_days}|{period_days}|{clean_amount}|{prorated_coupon}|"
                     "{coupon_deduction}|{signed_accrual}|{dirty_amount}|".format(**r)
                     + OWNERS[r["coupon_owner"]] + "|" + OWNERS.get(r["declared_owner"], "未申报") + "|")
        for a in r["alerts"]:
            risks.append(f"- `{r['id']}` **{a['level']}** {a['code']} {a['message']}")
    return "\n".join(lines + ["", "## 归属复核", ""] + (risks or ["无冲突。"]))


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="json")
    parser.add_argument("--strict-exit", action="store_true", help="归属冲突时返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else loads(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (ValueError, DecimalException, OSError, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    critical = any(a["level"] == "CRITICAL" for r in report["results"] for a in r["alerts"])
    return 2 if args.strict_exit and critical else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
