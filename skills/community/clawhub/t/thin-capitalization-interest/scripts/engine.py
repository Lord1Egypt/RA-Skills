#!/usr/bin/env python3
"""关联融资利息扣除限额测算。"""
import argparse
import json
import re
import sys
from datetime import date
from decimal import Decimal as D, DecimalException, localcontext, ROUND_HALF_UP
from pathlib import Path

TITLE = "关联融资利息扣除限额测算"
POLICY = "比例上限、豁免期及测算规则均为拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作离线辅助测算，须经专业人员复核，不构成最终审计或税务结论。"
ZERO = D("0")
COLUMNS = {"interest": "利息", "exempt": "豁免", "within_limit": "限额内",
           "potential_disallowed": "潜在不得扣除", "unresolved": "待复核"}


class ValueConflict(ValueError):
    """Individually valid inputs contradict one another."""


def token(raw):
    if "e" in raw.lower() or not re.fullmatch(r"-?(?:0|[1-9][0-9]{0,23})(?:\.[0-9]{1,6})?", raw):
        raise ValueError("仅接受普通十进制数，整数最多24位，小数最多6位")
    return D(raw)


def unique(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("JSON 字段重复")
    return result


def loads(raw):
    return json.loads(raw, parse_float=token, parse_int=token, parse_constant=token,
                      object_pairs_hook=unique)


def number(value, key):
    if isinstance(value, bool) or not isinstance(value, (int, str, D)):
        raise ValueError(f"{key} 必须为十进制数")
    n = token(value) if isinstance(value, str) else D(value)
    places = 6 if key == "ratio_limit" else 2
    if (not n.is_finite() or n.adjusted() >= 24 or
            not -places <= n.as_tuple().exponent <= 0 or (key != "equity" and n < ZERO)):
        raise ValueError(f"{key} 超出允许范围或精度")
    return n or ZERO


def rounded(n, unit="0.01"):
    v = n.quantize(D(unit), rounding=ROUND_HALF_UP)
    return format(v.copy_abs() if not v else v, "f")


def fields(obj, names):
    if not isinstance(obj, dict) or set(obj) != set(names.split()):
        raise ValueError(f"对象字段须为 {names}")


def rows(obj, key, minimum=1):
    items = obj[key]
    if not isinstance(items, list) or not minimum <= len(items) <= 1000:
        raise ValueError(f"{key} 须为含 {minimum} 至 1000 项的数组")
    return items


def identifier(obj, key, seen):
    value = obj[key]
    if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9一-鿿_-]{1,64}", value):
        raise ValueError(f"{key} 标识无效")
    if value in seen:
        raise ValueError(f"{key} 重复")
    seen.add(value)
    return value


def span(row):
    def ordinal(s):
        if not isinstance(s, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", s):
            raise ValueError("日期须为 YYYY-MM-DD")
        return D(date.fromisoformat(s).toordinal())

    start, end = ordinal(row["start"]), ordinal(row["end"])
    if end < start:
        raise ValueError("结束日早于开始日")
    return start, end


def entity(obj, seen):
    fields(obj, "entity_id ratio_limit balances exemptions pools")
    name = identifier(obj, "entity_id", seen)
    limit = number(obj["ratio_limit"], "ratio_limit")
    balances = rows(obj, "balances")
    debt = equity = ZERO
    end = None
    for row in balances:
        fields(row, "start end debt equity")
        a, b = span(row)
        if end is None:
            start = a
        elif a != end + 1:
            raise ValueError("余额期间须有序连续且不重叠")
        end = b
        days = b - a + 1
        debt += number(row["debt"], "debt") * days
        equity += number(row["equity"], "equity") * days
    duration = end - start + 1
    exemptions = []
    for row in rows(obj, "exemptions", 0):
        fields(row, "start end")
        a, b = span(row)
        if a < start or b > end or (exemptions and a <= exemptions[-1][1]):
            raise ValueError("豁免期越界、重叠或乱序")
        exemptions.append((a, b))

    excess = max(ZERO, debt - limit * equity) if equity > ZERO else ZERO
    pools = []
    pool_ids = set()
    previous = start
    totals = dict.fromkeys(COLUMNS, ZERO)
    for row in rows(obj, "pools"):
        fields(row, "pool_id start end interest")
        pid = identifier(row, "pool_id", pool_ids)
        a, b = span(row)
        if a < previous or b > end:
            raise ValueError("利息池越界或起日乱序")
        previous = a
        interest = number(row["interest"], "interest")
        if interest and not debt:
            raise ValueConflict("全期债务为零却有正利息")
        days = b - a + 1
        covered = sum((max(ZERO, min(b, y) - max(a, x) + 1) for x, y in exemptions), ZERO)
        exempt = D(rounded(interest * covered / days))
        base = interest - exempt
        pending = base if equity <= ZERO else ZERO
        denied = D(rounded(base * excess / debt)) if excess else ZERO
        amounts = dict(interest=interest, exempt=exempt, within_limit=base - pending - denied,
                       potential_disallowed=denied, unresolved=pending)
        for key, amount in amounts.items():
            totals[key] += amount
        pools.append(dict(pool_id=pid, start=row["start"], end=row["end"], days=int(days),
                          exempt_days=int(covered), **{k: rounded(v) for k, v in amounts.items()}))

    level, reason = "OK", "未超限"
    if equity <= ZERO:
        level, reason = "WARN", "加权权益非正，未豁免利息待复核"
    elif excess:
        level, reason = "WARN", "债资比超限，潜在不得扣除额为零"
        if totals["potential_disallowed"]:
            level, reason = "CRITICAL", "债资比超限且有潜在不得扣除利息"
    return dict(entity_id=name, start=balances[0]["start"], end=balances[-1]["end"],
                days=int(duration), debt_days=rounded(debt), equity_days=rounded(equity),
                avg_debt=rounded(debt / duration), avg_equity=rounded(equity / duration),
                ratio_limit=format(limit.normalize(), "f"),
                ratio=rounded(debt / equity, "0.000001") if equity > ZERO else None,
                level=level, reason=reason, exemptions=obj["exemptions"], pools=pools,
                totals={k: rounded(v) for k, v in totals.items()})


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 128
        ctx.rounding = ROUND_HALF_UP
        fields(data, "entities")
        seen = set()
        entities = [entity(item, seen) for item in rows(data, "entities")]
        totals = {k: rounded(sum((D(e["totals"][k]) for e in entities), ZERO)) for k in COLUMNS}
        level = max((e["level"] for e in entities), key=("OK", "WARN", "CRITICAL").index)
        return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, level=level,
                    entities=entities, totals=totals)


def demo():
    first = dict(start="2024-01-01", end="2024-01-31")
    second = dict(start="2024-02-01", end="2024-02-29")
    return {"entities": [
        dict(entity_id=name, ratio_limit=2,
             balances=[dict(**first, debt=3000000, equity=capital),
                       dict(**second, debt=2400000, equity=capital)],
             exemptions=[first],
             pools=[dict(pool_id="P1", start=first["start"], end=second["end"], interest=27000)])
        for name, capital in (("甲", 2000000), ("乙", 1000000), ("丙", 0))]}


def markdown(report):
    def summary(values):
        return "，".join(f"{label} {values[k]}" for k, label in COLUMNS.items())

    lines = [f"# {TITLE}", "", POLICY, "", NOTICE, "",
             f"## 汇总（元） {report['level']}", "", summary(report["totals"])]
    for e in report["entities"]:
        periods = "、".join(f"{r['start']} 至 {r['end']}" for r in e["exemptions"])
        lines += ["", f"## 主体 `{e['entity_id']}` · {e['level']}", "", e["reason"], "",
                  f"{e['start']} 至 {e['end']}（{e['days']} 天），豁免期 {periods or '无'}。",
                  "", f"债务积数 {e['debt_days']}，权益积数 {e['equity_days']}（元·日）。",
                  "", f"日均债务 {e['avg_debt']}，日均权益 {e['avg_equity']}，"
                  f"债资比 {e['ratio'] or '未定'}，拟议上限 {e['ratio_limit']}。", "",
                  "|池|起日|止日|天数|豁免天数|" + "|".join(COLUMNS.values()) + "|",
                  "|---|---|---|" + "---:|" * 7]
        for p in e["pools"]:
            keys = ("start", "end", "days", "exempt_days", *COLUMNS)
            lines.append(f"|`{p['pool_id']}`|" + "|".join(str(p[k]) for k in keys) + "|")
        lines += ["", "小计 " + summary(e["totals"])]
    return "\n".join(lines)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true")
    source.add_argument("--input", type=Path)
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true")
    args = parser.parse_args(argv)
    try:
        data = demo() if args.demo else loads(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except ValueConflict as exc:
        print(f"[ERROR] 输入冲突，{exc}", file=sys.stderr)
        return 2 if args.strict_exit else 1
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2) if args.format == "json"
          else markdown(report))
    return 2 if args.strict_exit and report["level"] == "CRITICAL" else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
