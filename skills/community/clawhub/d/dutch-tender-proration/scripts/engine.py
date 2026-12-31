#!/usr/bin/env python3
"""债券回购零碎持仓优先分配。"""
import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "债券回购零碎持仓优先分配"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作辅助工具，不构成最终审计结论或交割指令。"
ZERO, ONE = D("0"), D("1")


def number(value):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError("数量须为十进制数")
    if isinstance(value, D):
        n = value
    else:
        token = str(value)
        if "e" in token.lower() or not re.fullmatch(r"-?[0-9]{1,40}(?:[.][0-9]{1,18})?", token):
            raise ValueError("仅接受普通十进制数，整数最多40位，小数最多18位")
        n = D(token)
    if not n.is_finite() or n < ZERO or n.adjusted() >= 40 or n.as_tuple().exponent < -18:
        raise ValueError("数量无效或超界")
    return n if n else ZERO


def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def loads(raw):
    return json.loads(raw, parse_int=number, parse_float=number, parse_constant=number,
                      object_pairs_hook=unique)


def fields(obj, required, optional=()):
    keys = set(required.split())
    if not isinstance(obj, dict) or not keys <= obj.keys() <= keys.union(optional):
        raise ValueError(f"字段缺失或多余，必填 {required}")


def show(n):
    if not n:
        return "0"
    if n == n.to_integral_value():
        return format(n.quantize(ONE, rounding=ROUND_HALF_UP), "f")
    return format(n, "f").rstrip("0")


def prorate(demand, available):
    total = sum(demand.values(), ZERO)
    if total <= available:
        return demand.copy()
    accepted = {}
    remainders = {}
    for key, lots in demand.items():
        accepted[key], remainders[key] = divmod(available * lots, total)
    extra = available - sum(accepted.values(), ZERO)
    for key in sorted(demand, key=lambda k: (-remainders[k], k)):
        if not extra:
            break
        accepted[key] += ONE
        extra -= ONE
    return accepted


def calculate(data):
    with localcontext() as ctx:
        # 每项最多58位手数，两个手数的乘积最多116位。
        ctx.prec = 160
        ctx.rounding = ROUND_HALF_UP
        return allocate(data)


def allocate(data):
    fields(data, "lot_size cap priority_cutoff holders")
    size = number(data["lot_size"])
    if not size:
        raise ValueError("lot_size 必须为正")

    def lots(obj, field):
        count, remainder = divmod(number(obj[field]), size)
        if remainder:
            raise ValueError(f"{field} 必须为整手")
        return count

    cap = lots(data, "cap")
    cutoff = lots(data, "priority_cutoff")
    holders = data["holders"]
    if not isinstance(holders, list) or not holders:
        raise ValueError("holders 须为非空数组")
    priority, ordinary, declared = {}, {}, {}
    rows = {}
    for item in holders:
        fields(item, "id holding tender", ("reported_accepted",))
        key = item["id"]
        if not isinstance(key, str) or not re.fullmatch(r"[A-Za-z0-9_一-鿿.-]{1,64}", key):
            raise ValueError("持有人 ID 无效")
        if key in rows:
            raise ValueError("持有人 ID 重复")
        holding, tender = lots(item, "holding"), lots(item, "tender")
        if tender > holding:
            raise ValueError("申报量超过持仓")
        eligible = ZERO < tender == holding <= cutoff
        pool = priority if eligible else ordinary
        pool[key] = tender
        if "reported_accepted" in item:
            declared[key] = lots(item, "reported_accepted")
            if declared[key] > tender:
                raise ValueError("报送接受量超过申报")
        rows[key] = dict(id=key, holding=show(holding * size), tender=show(tender * size),
                         priority=eligible, tender_lots=show(tender),
                         reported_accepted=show(declared[key] * size) if key in declared else None)

    reserved = sum(priority.values(), ZERO)
    alerts = []
    report = dict(policy=POLICY, disclaimer=NOTICE, lot_size=show(size), cap=show(cap * size),
                  priority_cutoff=show(cutoff * size), priority_lots=show(reserved),
                  alerts=alerts, allocations=[], totals=None)
    if reserved > cap:
        alerts.append(dict(level="CRITICAL", code="PRIORITY_OVER_CAP",
                           message="优先申报超过上限，停止分配。"))
        return report

    accepted = priority | prorate(ordinary, cap - reserved)
    for key in sorted(rows):
        row = rows[key]
        take = accepted[key]
        back = D(row["tender_lots"]) - take
        row.update(accepted_lots=show(take), returned_lots=show(back),
                   accepted=show(take * size), returned=show(back * size))
        report["allocations"].append(row)
        if key in declared and declared[key] != take:
            alerts.append(dict(level="CRITICAL", code="ACCEPTED_CONFLICT",
                               message=f"{key} 报送接受量与试算不符。"))
    requested = reserved + sum(ordinary.values(), ZERO)
    filled = sum(accepted.values(), ZERO)
    report["totals"] = dict(tender_lots=show(requested), accepted_lots=show(filled),
                            returned_lots=show(requested - filled), unused_lots=show(cap - filled))
    if requested > filled:
        alerts.append(dict(level="WARNING", code="PARTIAL_FILL", message="部分申报需退回。"))
    return report


def demo():
    return dict(lot_size=100, cap=700, priority_cutoff=200, holders=[
        dict(id="A", holding=200, tender=200),
        dict(id="B", holding=400, tender=400, reported_accepted=200),
        dict(id="C", holding=500, tender=400)])


def markdown(r):
    lines = [f"# {TITLE}", "", r["disclaimer"], "",
             f"参数（{r['policy']}）每手 {r['lot_size']}，上限 {r['cap']}，"
             f"优先门槛 {r['priority_cutoff']}。优先申报 {r['priority_lots']} 手。",
             "", "## 核验提示", ""]
    lines.extend(f"- **{a['level']}** {a['code']} {a['message']}" for a in r["alerts"])
    if not r["alerts"]:
        lines.append("无预警。")
    t = r["totals"]
    if t is not None:
        lines += ["", "## 逐户对账", "",
                  "|ID|总持仓|申报量|优先|申报手数|接受手数|退回手数|接受量|退回量|报送接受量|",
                  "|---|---:|---:|---|---:|---:|---:|---:|---:|---:|"]
        for row in r["allocations"]:
            flag = "是" if row["priority"] else "否"
            lines.append(f"|{row['id']}|{row['holding']}|{row['tender']}|{flag}|"
                         f"{row['tender_lots']}|{row['accepted_lots']}|{row['returned_lots']}|"
                         f"{row['accepted']}|{row['returned']}|{row['reported_accepted'] or '—'}|")
        lines += ["", f"合计（手）申报 {t['tender_lots']}，接受 {t['accepted_lots']}，"
                  f"退回 {t['returned_lots']}，未用额度 {t['unused_lots']}。"]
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
    parser.add_argument("--strict-exit", action="store_true", help="严重冲突返回 2")
    args = parser.parse_args(argv)
    try:
        data = demo() if args.demo else loads(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2) if args.format == "json" else markdown(report))
    critical = any(a["level"] == "CRITICAL" for a in report["alerts"])
    return 2 if args.strict_exit and critical else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
