#!/usr/bin/env python3
"""在产品约当产量与成本分配（加权平均法）。"""

import argparse
import json
import re
import sys
from decimal import MAX_EMAX, MIN_EMIN, Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "在产品约当产量与成本分配"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作成本分配辅助工具，不构成最终审计结论。"
UNITS = ("opening", "started", "finished", "ending")
ZERO = D("0")
CENT = D("0.01")
RATE = D("0.00000001")


def token(raw):
    if not re.fullmatch(r"-?[0-9]{1,40}(?:\.[0-9]{1,40})?", raw):
        raise ValueError("须用普通十进制数，整数和小数部分各至多 40 位")
    return D(raw)


def number(value, key, places):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 须为数字或数字字符串")
    n = token(str(value)) if not isinstance(value, D) else value
    if not n.is_finite() or n < ZERO or n.adjusted() >= 40 or n.as_tuple().exponent < -40:
        raise ValueError(f"{key} 超出非负数输入范围")
    if n != n.quantize(D(1).scaleb(-places), rounding=ROUND_HALF_UP):
        raise ValueError(f"{key} 最多允许 {places} 位有效小数")
    return n if n else ZERO


def plain(n):
    s = format(n, "f")
    return s.rstrip("0").rstrip(".") if "." in s else s


def money(n):
    return format(n.quantize(CENT, rounding=ROUND_HALF_UP), "f")


def rounded_ratio(numerator, denominator, quantum):
    # 非负商只需截取到舍入位的下一位，避免先四舍五入再量化。
    guard = quantum.scaleb(-1)
    truncated = (numerator // (denominator * guard)) * guard
    return truncated.quantize(quantum, rounding=ROUND_HALF_UP)


def sum_rates(grouped):
    # 同一约当产量只通分一次。两两合并，避免逐项重复乘以不断增长的分母。
    terms = [(pool, equivalent) for equivalent, pool in grouped.items()]
    while len(terms) > 1:
        merged = []
        for i in range(1, len(terms), 2):
            a, b = terms[i - 1]
            c, d = terms[i]
            merged.append((a * d + c * b, b * d))
        if len(terms) % 2:
            merged.append(terms[-1])
        terms = merged
    return terms[0]


def fields(obj, names):
    if not isinstance(obj, dict) or set(obj) != set(names.split()):
        raise ValueError(f"对象必须且只能包含 {names}")


def records(rows, name):
    if not isinstance(rows, list) or not rows:
        raise ValueError(f"{name} 必须是非空数组")
    seen = set()
    for row in rows:
        key = row.get("id") if isinstance(row, dict) else None
        if not isinstance(key, str) or not re.fullmatch(r"[\w.-]+", key):
            raise ValueError(f"{name} 的 id 仅允许文字、数字、下划线、点和短横线")
        if key in seen:
            raise ValueError(f"{name} 含重复 id")
        seen.add(key)
        yield row


def batch(row, alerts):
    fields(row, "id opening started finished ending categories")
    opening, started, finished, ending = units = [number(row[k], k, 0) for k in UNITS]
    gap = opening + started - finished - ending
    result = dict(id=row["id"], **dict(zip(UNITS, map(plain, units))),
                  difference=plain(gap), allocation=None)
    pools = []
    for item in records(row["categories"], "categories"):
        fields(item, "id fraction opening_cost added_cost")
        fraction = number(item["fraction"], "fraction", 40)
        if fraction > D(1):
            raise ValueError("fraction 须在 [0,1] 内")
        pool = sum((number(item[k], k, 2) for k in ("opening_cost", "added_cost")), ZERO)
        equivalent = finished + ending * fraction
        if not equivalent:
            raise ValueError(f"{row['id']} / {item['id']} 约当产量为零，无法分配")
        pools.append((item["id"], fraction, pool, equivalent))

    if gap:
        alerts.append(dict(level="CRITICAL", code="UNIT_CONFLICT", batch_id=row["id"],
                           message=f"投入与产出相差 {plain(gap)} 件，暂停本批分配。"))
        return result

    total = ZERO
    grouped = {}
    details = []
    for key, fraction, pool, equivalent in pools:
        details.append(dict(id=key, fraction=plain(fraction), pool=money(pool),
                            equivalent_units=plain(equivalent),
                            rate=format(rounded_ratio(pool, equivalent, RATE), "f")))
        total += pool
        grouped[equivalent] = grouped.get(equivalent, ZERO) + pool

    with localcontext() as ctx:
        # 系数位数和指数范围独立；大量不同的极小或极大分母也须精确通分。
        ctx.Emin, ctx.Emax = MIN_EMIN, MAX_EMAX
        ctx.prec += sum(len(eq.as_tuple().digits) for eq in grouped)
        numerator, denominator = sum_rates(grouped)
        summed_rate = rounded_ratio(numerator, denominator, RATE)
        finished_cost = rounded_ratio(finished * numerator, denominator, CENT)
    result["allocation"] = dict(categories=details, total_cost=money(total),
                                summed_rate=format(summed_rate, "f"),
                                finished_cost=money(finished_cost),
                                ending_cost=money(total - finished_cost))
    return result


def calculate(data):
    fields(data, "batches")
    alerts = []
    with localcontext() as ctx:
        ctx.prec = 256
        ctx.rounding = ROUND_HALF_UP
        batches = [batch(row, alerts) for row in records(data["batches"], "batches")]
    return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, batches=batches, alerts=alerts)


def render_markdown(report):
    lines = [f"# {TITLE}", "", POLICY, "", NOTICE, "", "## 数量核对", ""]
    for alert in report["alerts"]:
        lines.append(f"- **{alert['level']}** {alert['code']} · `{alert['batch_id']}`　{alert['message']}")
    if not report["alerts"]:
        lines.append("各批投入与产出平衡。")
    for b in report["batches"]:
        lines.extend(["", f"## 批次 `{b['id']}`", "",
                      f"期初 {b['opening']} 件，本期投入 {b['started']} 件，完工 {b['finished']} 件，"
                      f"期末 {b['ending']} 件，差额 {b['difference']} 件。"])
        a = b["allocation"]
        if a is None:
            continue
        lines.extend(["", "|类别|完工程度|成本池（元）|约当产量（件）|分配率（元/件）|",
                      "|---|---:|---:|---:|---:|"])
        for c in a["categories"]:
            lines.append(f"|`{c['id']}`|{c['fraction']}|{c['pool']}|{c['equivalent_units']}|{c['rate']}|")
        lines.extend(["", f"成本合计 {a['total_cost']} 元，合计分配率 {a['summed_rate']} 元/件。",
                      "", f"**完工成本 {a['finished_cost']} 元，期末在产品成本 {a['ending_cost']} 元。**"])
    return "\n".join(lines)


def demo():
    categories = [dict(id="材料", fraction=1, opening_cost=200, added_cost=1000),
                  dict(id="加工", fraction="0.5", opening_cost=100, added_cost=450)]
    return dict(batches=[dict(id="甲", opening=20, started=100, finished=100, ending=20,
                              categories=categories),
                         dict(id="乙", opening=10, started=80, finished=70, ending=19,
                              categories=categories)])


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def load(raw):
    return json.loads(raw, parse_float=token, parse_int=token, parse_constant=token,
                      object_pairs_hook=unique_object)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="json")
    parser.add_argument("--strict-exit", action="store_true", help="数量冲突时返回 2")
    args = parser.parse_args(argv)
    try:
        data = demo() if args.demo else load(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
        output = (json.dumps(report, ensure_ascii=False, indent=2)
                  if args.format == "json" else render_markdown(report))
    except (OSError, ValueError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(output)
    return 2 if args.strict_exit and report["alerts"] else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
