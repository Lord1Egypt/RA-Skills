"""偿债准备金滚动补足测算。"""
import argparse
import calendar
import json
import re
import sys
from datetime import date
from decimal import Decimal, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "偿债准备金滚动补足测算"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作辅助测算，不构成最终审计结论或资金划拨指令。"
ZERO = Decimal("0")
CENT = Decimal("0.01")


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def token(raw):
    if "e" in raw.lower() or raw in ("NaN", "Infinity", "-Infinity"):
        raise ValueError("禁止科学计数法和非有限数")
    return raw


def load_json(raw):
    return json.loads(raw, parse_int=token, parse_float=token, parse_constant=token,
                      object_pairs_hook=unique_object)


def number(value, key):
    if isinstance(value, bool) or not isinstance(value, (str, int, Decimal)):
        raise ValueError(f"{key} 需要十进制数")
    raw = str(value)
    if not re.fullmatch(r"-?[0-9]{1,40}(?:\.[0-9]{1,18})?", raw):
        raise ValueError(f"{key} 格式无效，整数最多 40 位，小数最多 18 位")
    n = Decimal(raw)
    if n < ZERO:
        raise ValueError(f"{key} 不得为负")
    return n or ZERO


def day(value):
    if not isinstance(value, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
        raise ValueError("日期必须为 YYYY-MM-DD")
    return date.fromisoformat(value)


def fields(obj, keys):
    if not isinstance(obj, dict) or obj.keys() != set(keys.split()):
        raise ValueError(f"对象必须且仅能包含 {keys}")


def schedule(rows, key, amount_key):
    if not isinstance(rows, list) or (key == "reviews" and not rows):
        raise ValueError(f"{key} 必须为数组，测算日不能为空")
    result = []
    for i, row in enumerate(rows):
        fields(row, "date " + amount_key)
        when = day(row["date"])
        if result and when <= result[-1][0]:
            raise ValueError(f"{key}[{i}] 日期重复或未升序")
        result.append((when, number(row[amount_key], f"{key}[{i}].{amount_key}")))
    return result


def end_date(start, months):
    # 仅将已校验的整数月数用于日历索引。
    years, offset = divmod(start.month - 1 + months, 12)
    year, month = start.year + years, offset + 1
    if year > date.max.year:
        raise ValueError("窗口超出日历范围")
    return date(year, month, min(start.day, calendar.monthrange(year, month)[1]))


def money(n):
    return format(n.quantize(CENT, rounding=ROUND_HALF_UP), "f")


def calculate(data):
    fields(data, "opening_cash lookahead_months horizon_end debt_service reviews")
    balance = number(data["opening_cash"], "opening_cash")
    months = number(data["lookahead_months"], "lookahead_months")
    if not months or months != months.to_integral_value():
        raise ValueError("前瞻月数必须为正整数")
    horizon = day(data["horizon_end"])
    payments = schedule(data["debt_service"], "debt_service", "amount")
    reviews = schedule(data["reviews"], "reviews", "available_deposit")
    if end_date(reviews[-1][0], int(months)) > horizon:
        raise ValueError("偿债计划未覆盖末次窗口")
    if payments and (payments[0][0] < reviews[0][0] or payments[-1][0] > horizon):
        raise ValueError("付款日期超出计划范围")

    windows = []
    first = None
    left = right = 0
    target = ZERO
    with localcontext() as ctx:
        # 每日最多一笔，日期总数不足千万，保留全部输入小数。
        ctx.prec = 72
        ctx.rounding = ROUND_HALF_UP
        for start, available in reviews:
            end = end_date(start, int(months))
            while right < len(payments) and payments[right][0] <= end:
                target += payments[right][1]
                right += 1
            while left < right and payments[left][0] <= start:
                target -= payments[left][1]
                left += 1

            release = max(ZERO, balance - target)
            top_up = min(available, max(ZERO, target - balance))
            closing = balance - release + top_up
            gap = target - closing
            if gap and first is None:
                first = start.isoformat()
            windows.append(dict(
                date=start.isoformat(), end=end.isoformat(), opening=money(balance),
                target=money(target), available_deposit=money(available),
                release=money(release), top_up=money(top_up), closing=money(closing),
                shortfall=money(gap), status="CRITICAL" if gap else "OK"))
            balance = closing
    return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, lookahead_months=int(months),
                horizon_end=horizon.isoformat(), status="CRITICAL" if first else "OK",
                first_uncovered=first, windows=windows)


def demo():
    return {
        "opening_cash": "120000", "lookahead_months": 1, "horizon_end": "2028-04-30",
        "debt_service": [
            {"date": "2028-02-29", "amount": "100000"},
            {"date": "2028-03-20", "amount": "135000"},
            {"date": "2028-04-30", "amount": "150000"}],
        "reviews": [
            {"date": "2028-01-31", "available_deposit": "0"},
            {"date": "2028-02-29", "available_deposit": "20000"},
            {"date": "2028-03-31", "available_deposit": "30000"}]}


def markdown(report):
    lines = [f"# {TITLE}", "", NOTICE, "",
             f"前瞻 {report['lookahead_months']} 个月（{POLICY}），计划截至 {report['horizon_end']}。",
             f"总体 **{report['status']}**，首次未覆盖测算日为 {report['first_uncovered'] or '无'}。",
             "", "## 滚动明细（元）", "",
             "窗口左开右闭。按未舍入缺口判定，正缺口不足半分时仍标记 CRITICAL。",
             "", "|测算日|截止日|期初|目标|可缴存|释放|补足|期末|缺口|状态|",
             "|---|---|---:|---:|---:|---:|---:|---:|---:|---|"]
    for row in report["windows"]:
        lines.append("|" + "|".join(row.values()) + "|")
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
    parser.add_argument("--strict-exit", action="store_true", help="出现缺口时返回 2")
    args = parser.parse_args(argv)
    try:
        data = demo() if args.demo else load_json(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (ValueError, DecimalException, OSError, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(markdown(report) if args.format == "md" else json.dumps(report, ensure_ascii=False, indent=2))
    return 2 if args.strict_exit and report["status"] == "CRITICAL" else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
