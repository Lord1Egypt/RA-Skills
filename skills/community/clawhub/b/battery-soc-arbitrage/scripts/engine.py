#!/usr/bin/env python3
"""储能离散电量套利排程。"""
import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "储能离散电量套利排程"
ZERO = D("0")
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅供辅助测算，须人工复核，不构成最终审计结论或调度指令。"


def token(raw):
    if "e" in raw or "E" in raw or not re.fullmatch(r"-?[0-9]{1,18}(?:\.[0-9]{1,12})?", raw):
        raise ValueError("仅接受普通十进制数，整数最多18位，小数最多12位")
    return D(raw)


def number(value, signed=False):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError("数值字段类型错误")
    n = value if isinstance(value, D) else token(str(value))
    if not n.is_finite() or not -12 <= n.as_tuple().exponent <= 0 or n.adjusted() >= 18:
        raise ValueError("数值超出精度范围")
    if not signed and n < ZERO:
        raise ValueError("电量和限额不能为负")
    return n or ZERO


def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def loads(raw):
    return json.loads(raw, parse_float=token, parse_int=token,
                      parse_constant=token, object_pairs_hook=unique)


def fields(obj, names):
    if not isinstance(obj, dict) or set(obj) != set(names.split()):
        raise ValueError(f"对象字段必须恰为 {names}")


def records(items, limit):
    if not isinstance(items, list) or not 1 <= len(items) <= limit:
        raise ValueError(f"数组长度应为 1 至 {limit}")
    return items


def identifier(obj, seen):
    key = obj["id"]
    if not isinstance(key, str) or not re.fullmatch(r"[A-Za-z0-9_\-\u4e00-\u9fff]{1,48}", key):
        raise ValueError("标识格式无效")
    if key in seen:
        raise ValueError("标识重复")
    seen.add(key)
    return key


def plain(n, unit=None):
    if unit:
        n = n.quantize(D(unit), rounding=ROUND_HALF_UP)
    return format(n.normalize(), "f") if n else "0"


def transitions(current, states, up, down):
    for start in sorted(current):
        for end in states:
            change = end - start
            if -down <= change <= up:
                yield start, end, change


def solve(states, initial, target, charge, discharge, periods):
    # 同乘正的充电效率，比较时全程只用有限小数，最后展示时才做除法。
    current = {initial: (ZERO, ZERO)}
    history = []
    counts = []
    for _, _, buy, sell, up, down in periods:
        best, parent = {}, {}
        count = 0
        for start, end, delta in transitions(current, states, up, down):
            count += 1
            cash, neg_moves = current[start]
            gain = -delta * (buy if delta > ZERO else sell * discharge * charge)
            candidate = cash + gain, neg_moves - (D(1) if delta else ZERO)
            if end not in best or candidate > best[end]:
                best[end] = candidate
                parent[end] = start
        counts.append(count)
        history.append(parent)
        current = best

    result = dict(pair_counts=counts, reachable_end=[plain(x) for x in sorted(current)],
                  total_cash=None, moves=None, schedule=[])
    if target not in current:
        return result
    cash, neg_moves = current[target]
    result.update(total_cash=plain(cash / charge, "0.01"), moves=int(-neg_moves))
    end = target
    for period, parent in zip(reversed(periods), reversed(history)):
        key, order, buy, sell, _, _ = period
        start = parent[end]
        stored = max(end - start, ZERO)
        imported = stored / charge
        exported = max(start - end, ZERO) * discharge
        result["schedule"].append(dict(
            id=key, order=plain(order), start=plain(start), end=plain(end),
            grid_import=plain(imported, "0.000001"), grid_export=plain(exported, "0.000001"),
            cash=plain(exported * sell - stored * buy / charge, "0.01")))
        end = start
    result["schedule"].reverse()
    return result


def scenario(obj, seen):
    fields(obj, "id states initial target charge_eff discharge_eff intervals")
    key = identifier(obj, seen)
    states = [number(v) for v in records(obj["states"], 128)]
    if any(a >= b for a, b in zip(states, states[1:])):
        raise ValueError("电量状态须严格递增")
    initial, target = number(obj["initial"]), number(obj["target"])
    if initial not in states:
        raise ValueError("初始电量必须属于状态集")
    charge = number(obj["charge_eff"], True)
    discharge = number(obj["discharge_eff"], True)
    periods, ids = [], set()
    for row in records(obj["intervals"], 512):
        fields(row, "id order buy sell charge_limit discharge_limit")
        code = identifier(row, ids)
        order = number(row["order"])
        if order != order.to_integral_value() or (periods and order <= periods[-1][1]):
            raise ValueError("时段序号须为严格递增的非负整数")
        periods.append((code, order, number(row["buy"], True), number(row["sell"], True),
                        number(row["charge_limit"]), number(row["discharge_limit"])))
    result = dict(id=key, initial=plain(initial), target=plain(target), alerts=[])
    if not (ZERO < charge <= D(1) and ZERO < discharge <= D(1)):
        result.update(pair_counts=[], reachable_end=[], total_cash=None, moves=None, schedule=[])
        code, message = "INVALID_EFFICIENCY", "充放电效率均须大于零且不超过一，已暂停计算。"
    else:
        result.update(solve(states, initial, target, charge, discharge, periods))
        if result["moves"] is not None:
            return result
        code, message = "UNREACHABLE_TARGET", "指定终值不可达，请复核状态集和时段限额。"
    result["alerts"].append(dict(level="CRITICAL", code=code, message=message))
    return result


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 120
        ctx.rounding = ROUND_HALF_UP
        fields(data, "cases")
        cases = records(data["cases"], 16)
        seen = set()
        return dict(skill_id="390_battery_soc_arbitrage", policy=POLICY, disclaimer=NOTICE,
                    cases=[scenario(obj, seen) for obj in cases])


def build_demo_data():
    base = dict(states=[0, 20, 40, 80], initial=0, charge_eff="0.9", discharge_eff="0.95",
                intervals=[dict(id=key, order=i, buy=buy, sell=sell,
                                charge_limit=20, discharge_limit=20)
                           for i, (key, buy, sell) in enumerate([
                               ("谷段", "0.3", "0.2"), ("平段", "0.6", "0.5"),
                               ("峰段", "1.2", "1.1")], 1)])
    return dict(cases=[dict(base, id="循环", target=0), dict(base, id="备电", target=80)])


def render_markdown(report):
    lines = [f"# {TITLE}", "", f"参数与限额均为{POLICY}。{NOTICE}", "",
             "电量单位为 kWh，现金流单位为元。"]
    for case in report["cases"]:
        lines += ["", f"## {case['id']}", "", f"初值 {case['initial']}，目标 {case['target']}。"]
        if case["pair_counts"]:
            lines += ["", "各段可达状态对数：" + "、".join(map(str, case["pair_counts"])),
                      "", "可达终值：" + "、".join(case["reachable_end"])]
        for alert in case["alerts"]:
            lines += ["", f"- **{alert['level']}** {alert['code']}　{alert['message']}"]
        if case["schedule"]:
            lines += ["", f"最大净现金流 {case['total_cash']} 元，动作 {case['moves']} 次。", "",
                      "|时段|序号|起始|结束|购电量|售电量|净现金流|",
                      "|---|---:|---:|---:|---:|---:|---:|"]
            lines.extend("|" + "|".join(row.values()) + "|" for row in case["schedule"])
    return "\n".join(lines)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", help="UTF-8 JSON 路径，- 表示标准输入")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="严重冲突返回 2")
    args = parser.parse_args(argv)
    try:
        if args.demo:
            data = build_demo_data()
        else:
            raw = sys.stdin.buffer.read() if args.input == "-" else Path(args.input).read_bytes()
            data = loads(raw.decode("utf-8-sig"))
        report = calculate(data)
        print(json.dumps(report, ensure_ascii=False, indent=2)
              if args.format == "json" else render_markdown(report))
    except (OSError, ValueError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    critical = any(a["level"] == "CRITICAL" for c in report["cases"] for a in c["alerts"])
    return 2 if args.strict_exit and critical else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
