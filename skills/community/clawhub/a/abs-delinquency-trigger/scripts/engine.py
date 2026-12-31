"""证券化逾期触发与解除核算。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "证券化逾期触发与解除核算"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作辅助核算，不构成最终审计结论。"
ZERO = D(0)
UNIT = D("0.000001")


def number(value):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError("须使用十进制数")
    token = str(value) if not isinstance(value, D) else value
    if isinstance(token, str):
        if "e" in token or "E" in token or not re.fullmatch(r"-?[0-9]{1,60}(?:\.[0-9]{1,30})?", token):
            raise ValueError("数值须为普通十进制，整数最多60位，小数最多30位")
    n = D(token)
    if not n.is_finite() or n < ZERO or n.adjusted() >= 60 or n.as_tuple().exponent < -30:
        raise ValueError("数值无效或超限")
    return n if n else ZERO


def count(value):
    n = number(value)
    if n < 1 or n != n.to_integral_value():
        raise ValueError("窗口和解除期数必须为正整数")
    return int(n)


def plain(n):
    return format(n.normalize(), "f")


def fields(obj, names):
    if not isinstance(obj, dict) or set(obj) != set(names.split()):
        raise ValueError(f"字段须恰为 {names}")


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def load_json(raw):
    return json.loads(raw, parse_float=number, parse_int=number, parse_constant=number,
                      object_pairs_hook=unique_object)


def balances(rows):
    previous = None
    for row in rows:
        fields(row, "month delinquent eligible")
        month = row["month"]
        if not isinstance(month, str) or not re.fullmatch(r"[0-9]{4}-(?:0[1-9]|1[0-2])", month):
            raise ValueError("月份须为 YYYY-MM")
        year, part = map(int, month.split("-"))
        index = year * 12 + part
        if not year or (previous is not None and index != previous + 1):
            raise ValueError("年份须为正，月份不得重复、倒序或缺失")
        previous = index
        due, pool = number(row["delinquent"]), number(row["eligible"])
        if not pool or due > pool:
            raise ValueError(f"{month} 合格本金须为正且不低于逾期本金")
        yield month, due, pool


def calculate(data):
    fields(data, "months lookback trip cure cure_count")
    rows = data["months"]
    width, required = count(data["lookback"]), count(data["cure_count"])
    trip, cure = number(data["trip"]), number(data["cure"])
    if not ZERO <= cure < trip <= 1:
        raise ValueError("须满足 0 ≤ cure < trip ≤ 1")
    if not isinstance(rows, list) or len(rows) < width:
        raise ValueError("months 必须包含至少一个完整窗口")
    with localcontext() as ctx:
        # 余额对齐后最多90位，年月跨度不足12万期，乘阈值再增加至多31位。
        # 除法保留额外精度，避免接近第七位舍入边界时发生二次舍入。
        ctx.prec = 160
        ctx.rounding = ROUND_HALF_UP
        series = list(balances(rows))
        windows, locked_months, alerts = [], [], []
        due = pool = ZERO
        locked = False
        streak = 0
        for i, (month, d, p) in enumerate(series):
            due += d
            pool += p
            if i >= width:
                _, old_d, old_p = series[i - width]
                due -= old_d
                pool -= old_p
            if i + 1 < width:
                continue
            event = "NONE"
            if not locked and due >= trip * pool:
                locked = True
                event = "TRIP"
                alerts.append(dict(level="CRITICAL", month=month, code=event))
            if locked:
                streak = streak + 1 if due < cure * pool else 0
                if streak == required:
                    locked = False
                    event = "RELEASE"
            if locked:
                locked_months.append(month)
            ratio = (due / pool).quantize(UNIT, rounding=ROUND_HALF_UP)
            windows.append(dict(start=series[i + 1 - width][0], month=month,
                                delinquent=plain(due), eligible=plain(pool),
                                ratio=format(ratio, "f"), event=event,
                                cure_streak=streak, locked=locked))
            if not locked:
                streak = 0
        return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, lookback=width,
                    trip=plain(trip), cure=plain(cure), cure_count=required,
                    windows=windows, locked_months=locked_months, alerts=alerts, locked=locked)


def build_demo_data():
    return dict(lookback=2, trip="0.05", cure="0.03", cure_count=2,
                months=[dict(month=f"2025-{i:02d}", delinquent=d, eligible=1000000)
                        for i, d in enumerate([10000, 30000, 70000, 40000, 20000, 10000, 10000], 1)])


def render_markdown(r):
    labels = {"NONE": "—", "TRIP": "触发 CRITICAL", "RELEASE": "解除"}
    lines = [f"# {TITLE}", "", r["disclaimer"], "", f"## 参数（{r['policy']}）",
             f"窗口 {r['lookback']} 个月，触发线 ≥ {r['trip']}，连续 {r['cure_count']} 个月"
             f"低于 {r['cure']} 解除。按未舍入比率判断。", "",
             "## 月末状态", "", "锁定月份为 " + ("、".join(r["locked_months"]) or "无") + "。",
             "期末" + ("锁定" if r["locked"] else "未锁定") + "。", "",
             "|起月|末月|逾期本金合计|合格本金合计|逾期率|事件|连续达标期数|锁定|",
             "|---|---|---:|---:|---:|---|---:|---|"]
    for w in r["windows"]:
        lines.append(f"|{w['start']}|{w['month']}|{w['delinquent']}|{w['eligible']}|"
                     f"{w['ratio']}|{labels[w['event']]}|{w['cure_streak']}|"
                     f"{'是' if w['locked'] else '否'}|")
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
    parser.add_argument("--strict-exit", action="store_true", help="曾触发则返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else load_json(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and report["alerts"] else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
