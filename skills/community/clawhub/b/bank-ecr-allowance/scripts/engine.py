#!/usr/bin/env python3
"""银行账户服务费抵扣核算。"""

import argparse
import json
import re
import sys
from datetime import date
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "银行账户服务费抵扣核算"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作辅助核算，不构成最终审计结论，请按账户协议及账单复核。"
ZERO = D("0")
CENT = D("0.01")


def fields(obj, required, optional=""):
    keys = set(required.split())
    if not isinstance(obj, dict) or not keys <= obj.keys() <= keys.union(optional.split()):
        raise ValueError(f"字段缺失或多余，必填 {required}，可选 {optional or '无'}")


def token(raw):
    if "e" in raw or "E" in raw or not re.fullmatch(r"-?[0-9]{1,30}(?:\.[0-9]{1,18})?", raw):
        raise ValueError("仅支持普通十进制，整数部分最多 30 位，小数部分最多 18 位")
    return D(raw)


def number(value, key, *, signed=False, fraction=False):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 必须是十进制数")
    if isinstance(value, D):
        if not value.is_finite() or not -18 <= value.as_tuple().exponent <= 0 or value.adjusted() >= 30:
            raise ValueError(f"{key} 数值无效")
        n = value
    else:
        n = token(str(value))
    if not signed and n < ZERO:
        raise ValueError(f"{key} 不得为负")
    if fraction and n > D("1"):
        raise ValueError(f"{key} 不得超过 1")
    return n or ZERO


def plain(n):
    s = format(n or ZERO, "f")
    return s.rstrip("0").rstrip(".") if "." in s else s


def money(n):
    rounded = n.quantize(CENT, rounding=ROUND_HALF_UP)
    return format(rounded, "f") if rounded else "0.00"


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def parse_json(raw):
    return json.loads(raw, parse_float=token, parse_int=token, parse_constant=token,
                      object_pairs_hook=unique_object)


def calculate(data):
    with localcontext() as ctx:
        # 30 integer digits, at most 54 fractional digits after two products,
        # plus room for aggregation and division before rounding to cents.
        ctx.prec = 128
        ctx.rounding = ROUND_HALF_UP
        return _calculate(data)


def _calculate(data):
    fields(data, "daily_balances reserve_fraction annual_credit_rate day_basis fees", "claimed_offset")
    reserve = number(data["reserve_fraction"], "reserve_fraction", fraction=True)
    rate = number(data["annual_credit_rate"], "annual_credit_rate", fraction=True)
    basis = number(data["day_basis"], "day_basis")
    if basis not in (D("360"), D("365"), D("366")):
        raise ValueError("day_basis 须为 360、365 或 366")
    days = data["daily_balances"]
    if not isinstance(days, list) or not days:
        raise ValueError("daily_balances 须为非空数组")
    previous = None
    positive = ZERO
    for row in days:
        fields(row, "date balance")
        stamp = row["date"]
        if not isinstance(stamp, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", stamp):
            raise ValueError("date 须为 YYYY-MM-DD")
        current = date.fromisoformat(stamp)
        if previous and current <= previous:
            raise ValueError("日期须严格递增且不得重复")
        previous = current
        positive += max(ZERO, number(row["balance"], "balance", signed=True))

    totals = {"eligible": ZERO, "ineligible": ZERO}
    seen = set()
    if not isinstance(data["fees"], list):
        raise ValueError("fees 须为数组")
    for row in data["fees"]:
        fields(row, "id fee_class amount")
        ident = row["id"]
        if not isinstance(ident, str) or not re.fullmatch(r"[A-Za-z0-9_\u4e00-\u9fff-]{1,64}", ident):
            raise ValueError("费用 ID 无效")
        if ident in seen:
            raise ValueError("费用 ID 重复")
        seen.add(ident)
        kind = row["fee_class"]
        if not isinstance(kind, str) or kind not in totals:
            raise ValueError("fee_class 须为 eligible 或 ineligible")
        totals[kind] += number(row["amount"], "amount")

    # The reserve fraction is constant throughout the period.
    withheld = positive * reserve
    eligible_days = positive - withheld
    earned = eligible_days * rate / basis
    offset = min(earned, totals["eligible"])
    expired = earned - offset
    payable = totals["eligible"] - offset + totals["ineligible"]
    alerts = []
    claimed = None
    if "claimed_offset" in data:
        claim = number(data["claimed_offset"], "claimed_offset")
        claimed = money(claim)
        if claim != D(claimed):
            raise ValueError("claimed_offset 须精确到分")
        if claimed != money(offset):
            alerts.append(dict(level="CRITICAL", code="OFFSET_CONFLICT",
                               message="账单抵扣与核算抵扣按分比较不一致。"))
    if D(money(expired)) > ZERO:
        alerts.append(dict(level="WARNING", code="EXPIRED_CREDIT", message="本期有未使用额度到期。"))
    return dict(skill_id="567_bank_ecr_allowance", policy=POLICY, disclaimer=NOTICE,
                day_count=len(days), day_basis=int(basis), reserve_fraction=plain(reserve),
                annual_credit_rate=plain(rate), positive_balance_days=plain(positive),
                reserve_balance_days=plain(withheld), eligible_balance_days=plain(eligible_days),
                earned_credit=money(earned), eligible_fees=money(totals["eligible"]),
                ineligible_fees=money(totals["ineligible"]), offset=money(offset),
                expired_credit=money(expired), payable=money(payable),
                claimed_offset=claimed, alerts=alerts)


def build_demo_data():
    return dict(daily_balances=[dict(date="2026-04-01", balance=200000),
                               dict(date="2026-04-02", balance=-500),
                               dict(date="2026-04-03", balance=100000)],
                reserve_fraction="0.1", annual_credit_rate="0.036", day_basis=360,
                fees=[dict(id="F-A", fee_class="eligible", amount=20),
                      dict(id="F-B", fee_class="ineligible", amount=6)],
                claimed_offset=26)


def render_markdown(r):
    lines = [f"# {TITLE}", "", f"核算参数与规则均为{r['policy']}。{r['disclaimer']}",
             "", "## 计提依据", "",
             f"计入 {r['day_count']} 天，年基数 {r['day_basis']} 天，准备金比例 {r['reserve_fraction']}，"
             f"年抵扣率 {r['annual_credit_rate']}。",
             f"正余额积数 {r['positive_balance_days']}，扣除准备金积数 {r['reserve_balance_days']}，"
             f"可计提积数 {r['eligible_balance_days']}。", "", "## 费用核对", "",
             "|项目|金额|", "|---|---:|"]
    for key, label in [("earned_credit", "计提额度"), ("eligible_fees", "可抵扣费用"),
                       ("ineligible_fees", "不可抵扣费用"), ("offset", "核算抵扣"),
                       ("expired_credit", "到期作废额度"), ("payable", "应付费用"),
                       ("claimed_offset", "账单抵扣")]:
        lines.append(f"|{label}|{r[key] or '未提供'}|")
    lines += ["", "## 核对提示", ""]
    lines.extend(f"- **{a['level']}** {a['code']} {a['message']}" for a in r["alerts"])
    if not r["alerts"]:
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
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="抵扣冲突时返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else parse_json(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (ValueError, DecimalException, OSError, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2) if args.format == "json"
          else render_markdown(report))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
