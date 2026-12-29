#!/usr/bin/env python3
"""组合包采购互斥约束与定标比价。"""

import argparse
import json
import re
import sys
from dataclasses import dataclass
from decimal import MAX_EMAX, Decimal, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "组合包采购互斥约束与定标比价"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅供采购比价辅助使用，不构成最终审计意见或定标决定。"
ZERO = Decimal("0")
CENT = Decimal("0.01")


def unique_object(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("JSON 对象含重复字段")
    return result


def plain_decimal(token):
    if "e" in token or "E" in token or not re.fullmatch(r"-?[0-9]+(?:\.[0-9]+)?", token):
        raise ValueError("只接受普通十进制数")
    return Decimal(token)


def loads(text):
    return json.loads(text, parse_int=plain_decimal, parse_float=plain_decimal,
                      parse_constant=plain_decimal, object_pairs_hook=unique_object)


def number(value, field):
    if isinstance(value, bool) or not isinstance(value, (str, int, Decimal)):
        raise ValueError(f"{field} 须为非负十进制数")
    n = plain_decimal(value) if isinstance(value, str) else Decimal(value)
    if not n.is_finite() or n < ZERO:
        raise ValueError(f"{field} 须为非负有限数")
    return n if n else ZERO


def identifier(value):
    if (not isinstance(value, str) or not value or value.strip() != value
            or any(ord(c) < 32 or 0x7f <= ord(c) <= 0x9f or c in "\u2028\u2029"
                   or 0xd800 <= ord(c) <= 0xdfff for c in value)):
        raise ValueError("ID 须为无首尾空白、无控制符的非空字符串")
    return value


def ids(values, field):
    if not isinstance(values, list) or not values:
        raise ValueError(f"{field} 须为非空数组")
    result = frozenset(identifier(v) for v in values)
    if len(result) != len(values):
        raise ValueError(f"{field} 含重复 ID")
    return result


def fields(obj, keys):
    if not isinstance(obj, dict) or obj.keys() != set(keys.split()):
        raise ValueError(f"对象须且仅须包含 {keys}")


@dataclass(frozen=True)
class Bid:
    supplier: str
    lots: frozenset[str]
    price: Decimal


def validate(data):
    fields(data, "required_lots bids supplier_caps forbidden_pairs")
    lots = ids(data["required_lots"], "required_lots")
    if not isinstance(data["bids"], list) or not isinstance(data["forbidden_pairs"], list):
        raise ValueError("bids 和 forbidden_pairs 须为数组")
    bids = {}
    for row in data["bids"]:
        fields(row, "id supplier lots price")
        key = identifier(row["id"])
        if key in bids:
            raise ValueError("报价 ID 重复")
        covered = ids(row["lots"], "lots")
        if not covered <= lots:
            raise ValueError("报价包含未知标包")
        bids[key] = Bid(identifier(row["supplier"]), covered, number(row["price"], "price"))

    if not isinstance(data["supplier_caps"], dict):
        raise ValueError("supplier_caps 须为对象")
    suppliers = {b.supplier for b in bids.values()}
    caps = {}
    for supplier, raw in data["supplier_caps"].items():
        if identifier(supplier) not in suppliers:
            raise ValueError("上限引用未知供应商")
        cap = number(raw, "supplier_caps")
        if cap != cap.to_integral_value():
            raise ValueError("标包数上限须为整数")
        caps[supplier] = cap.to_integral_value()

    conflicts = {key: set() for key in bids}
    for pair in data["forbidden_pairs"]:
        if not isinstance(pair, list) or len(pair) != 2:
            raise ValueError("互斥对须含两个报价 ID")
        a, b = map(identifier, pair)
        if a == b or a not in bids or b not in bids or b in conflicts[a]:
            raise ValueError("互斥对存在自指、未知报价或重复")
        conflicts[a].add(b)
        conflicts[b].add(a)
    return sorted(lots), bids, caps, conflicts


def solve(lots, bids, caps, conflicts):
    index = {lot: [] for lot in lots}
    for key in sorted(bids, key=lambda k: (bids[k].price, k)):
        for lot in bids[key].lots:
            index[lot].append(key)
    best = None
    stack = [(frozenset(), frozenset(), {}, ZERO)]
    while stack:
        covered, chosen, counts, total = stack.pop()
        # 同价分支仍可能通过零价报价得到字典序更小的解。
        if best is not None and total > best[0]:
            continue
        first = next((lot for lot in lots if lot not in covered), None)
        if first is None:
            candidate = (total, sorted(chosen))
            if best is None or candidate < best:
                best = candidate
            continue
        for key in reversed(index[first]):
            bid = bids[key]
            if covered & bid.lots or conflicts[key] & chosen:
                continue
            supplier = bid.supplier
            count = counts.get(supplier, ZERO) + Decimal(len(bid.lots))
            if supplier in caps and count > caps[supplier]:
                continue
            stack.append((covered | bid.lots, chosen | {key},
                          counts | {supplier: count}, total + bid.price))
    return best


def calculate(data):
    lots, raw, caps, conflicts = validate(data)
    with localcontext() as ctx:
        # 为分位、舍入进位及最多 len(lots) 项相加留足精度。
        width = max((b.price.adjusted() for b in raw.values()), default=0)
        ctx.prec = max(34, width + len(str(len(lots))) + 5)
        # 舍入或累加进位也可能突破默认的最大调整指数。
        ctx.Emax = MAX_EMAX
        ctx.rounding = ROUND_HALF_UP
        bids = {k: Bid(b.supplier, b.lots, b.price.quantize(CENT)) for k, b in raw.items()}
        best = solve(lots, bids, caps, conflicts)
        report = dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, required_lots=lots,
                      supplier_caps={k: format(caps[k], "f") for k in sorted(caps)},
                      status="INFEASIBLE", total_price=None, selected_bid_ids=[],
                      awards=[], supplier_counts={}, alerts=[])
        if best is None:
            report["alerts"].append(dict(level="CRITICAL", code="NO_EXACT_COVER",
                                         message="给定约束下无法将每个必需标包恰好覆盖一次。"))
            return report
        total, keys = best
        report.update(status="OPTIMAL", total_price=format(total, ".2f"), selected_bid_ids=keys)
        counts = {}
        for key in keys:
            b = bids[key]
            report["awards"].append(dict(id=key, supplier=b.supplier, lots=sorted(b.lots),
                                         price=format(b.price, ".2f")))
            counts[b.supplier] = counts.get(b.supplier, ZERO) + Decimal(len(b.lots))
        report["supplier_counts"] = {k: format(counts[k], "f") for k in sorted(counts)}
        return report


def md_id(value):
    return re.sub(r"([!-/:-@\[-\x60{-~])", r"\\\1", value)


def markdown_result(r, demo_heading=None):
    lines = [f"## {demo_heading or '比价结果'}", ""]
    if r["alerts"]:
        lines.extend(f"- **{a['level']}** {a['code']} {a['message']}" for a in r["alerts"])
    else:
        lines += [f"最低总价为 {r['total_price']} 元。", "",
                  "|报价 ID|供应商|标包|组合价（元）|", "|---|---|---|---:|"]
        for b in r["awards"]:
            lots = "、".join(map(md_id, b["lots"]))
            lines.append(f"|{md_id(b['id'])}|{md_id(b['supplier'])}|{lots}|{b['price']}|")
    if r["supplier_caps"] or r["supplier_counts"]:
        heading = "### 供应商标包数" if demo_heading else "## 供应商标包数"
        lines += ["", heading, "", "|供应商|中选数|拟议上限|", "|---|---:|---:|"]
        for s in sorted(r["supplier_caps"].keys() | r["supplier_counts"].keys()):
            count = r["supplier_counts"].get(s, "—" if r["alerts"] else "0")
            lines.append(f"|{md_id(s)}|{count}|{r['supplier_caps'].get(s, '未设')}|")
    return "\n".join(lines)


def render_markdown(r):
    sections = [f"# {TITLE}", NOTICE, f"供应商上限及互斥规则均为{POLICY}。",
                "必需标包为 " + "、".join(map(md_id, r["required_lots"]))]
    if "feasible_example" in r:
        sections.append(markdown_result(r["feasible_example"], "可行演示（未设互斥对）"))
        sections.append(markdown_result(r, "无解演示（A 与 B 互斥）"))
    else:
        sections.append(markdown_result(r))
    return "\n\n".join(sections)


def build_demo_data(*, feasible=False):
    return dict(required_lots=["安装", "设备", "维护"],
                bids=[dict(id="A", supplier="甲", lots=["设备", "安装"], price="8200"),
                      dict(id="B", supplier="乙", lots=["维护"], price="900"),
                      dict(id="C", supplier="甲", lots=["维护"], price="800")],
                supplier_caps={"甲": 2}, forbidden_pairs=[] if feasible else [["A", "B"]])


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏可行与无解演示")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="json")
    parser.add_argument("--strict-exit", action="store_true", help="无解时返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else loads(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
        if args.demo:
            report["feasible_example"] = calculate(build_demo_data(feasible=True))
    except (ValueError, OSError, RecursionError, DecimalException) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and report["alerts"] else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
