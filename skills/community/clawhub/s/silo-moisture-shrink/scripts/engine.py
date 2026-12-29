#!/usr/bin/env python3
"""粮仓水分折耗与烘干结算，离线逐票复核。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "粮仓水分折耗与烘干结算"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作辅助测算，须经专业人员复核，不构成最终审计或结算依据。"
ZERO = D("0")
HUNDRED = D("100")
KG = D("0.001")
CENT = D("0.01")
PARAMS = ("target_pct", "handling_pct", "kwh_per_kg_water", "yuan_per_kwh", "tolerance_kg")
WEIGHTS = ("wet_kg", "dry_matter_kg", "water_removed_kg", "after_drying_kg",
           "handling_loss_kg", "payable_kg", "ticket_payable_kg", "difference_kg")
ENERGY = ("energy_kwh", "drying_cost_yuan")
LEVELS = ("OK", "WARN", "CRITICAL")


def build_demo_data():
    return {
        "target_pct": 10, "handling_pct": 1, "kwh_per_kg_water": "0.8",
        "yuan_per_kwh": "0.65", "tolerance_kg": 1,
        "tickets": [
            {"id": "T-A", "wet_kg": 9000, "measured_pct": 20, "ticket_payable_kg": 7920},
            {"id": "T-B", "wet_kg": 5000, "measured_pct": 9, "ticket_payable_kg": 4949},
            {"id": "T-C", "wet_kg": 6000, "measured_pct": 10, "ticket_payable_kg": 5942},
        ],
    }


def parse_number(token):
    if "e" in token or "E" in token or not re.fullmatch(r"-?[0-9]{1,16}(?:\.[0-9]{1,6})?", token):
        raise ValueError("须为普通十进制数，整数最多 16 位，小数最多 6 位")
    return D(token)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def load_json(raw):
    return json.loads(raw, parse_int=parse_number, parse_float=parse_number,
                      parse_constant=parse_number, object_pairs_hook=unique_object)


def fields(obj, keys):
    if not isinstance(obj, dict) or set(obj) != set(keys):
        raise ValueError("对象字段须严格匹配 " + ", ".join(keys))


def number(obj, key):
    raw = obj[key]
    if isinstance(raw, bool) or not isinstance(raw, (str, int, D)):
        raise ValueError(f"{key} 须为十进制数")
    value = parse_number(str(raw))
    if value < ZERO or (key.endswith("_pct") and value >= HUNDRED):
        raise ValueError(f"{key} 须非负，百分数须小于 100")
    if key.endswith("_kg") and value.as_tuple().exponent < -3:
        raise ValueError(f"{key} 最多三位小数")
    return value if value else ZERO


def rounded(value, unit=KG):
    result = value.quantize(unit, rounding=ROUND_HALF_UP)
    return result if result else ZERO


def display(value):
    s = format(value, "f")
    return s.rstrip("0").rstrip(".") if "." in s else s


def strings(values):
    return {key: display(value) for key, value in values.items()}


def settle(ticket, policy):
    wet = number(ticket, "wet_kg")
    measured = number(ticket, "measured_pct")
    billed = number(ticket, "ticket_payable_kg")
    if not wet or billed > wet:
        raise ValueError("湿重须为正，票面应付重不得超过湿重")
    target = policy["target_pct"]
    dry = wet * (HUNDRED - measured) / HUNDRED
    # 直接解干物质守恒式，避免用展示精度的干物质反推除水量。
    water = rounded(wet * max(ZERO, measured - target) / (HUNDRED - target))
    after = wet - water
    loss = rounded(after * policy["handling_pct"] / HUNDRED)
    payable = after - loss
    delta = billed - payable
    energy = rounded(water * policy["kwh_per_kg_water"], D("0.000001"))
    cost = rounded(energy * policy["yuan_per_kwh"], CENT)
    level = "OK"
    if delta:
        level = "CRITICAL" if abs(delta) > policy["tolerance_kg"] else "WARN"
    values = dict(wet_kg=wet, dry_matter_kg=rounded(dry), water_removed_kg=water,
                  after_drying_kg=after, handling_loss_kg=loss, payable_kg=payable,
                  ticket_payable_kg=billed, difference_kg=delta, energy_kwh=energy,
                  drying_cost_yuan=cost)
    return measured, values, level


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 80
        ctx.rounding = ROUND_HALF_UP
        fields(data, (*PARAMS, "tickets"))
        policy = {key: number(data, key) for key in PARAMS}
        tickets = data["tickets"]
        if not isinstance(tickets, list) or not 1 <= len(tickets) <= 1000:
            raise ValueError("tickets 须为含 1 至 1000 张票的数组")
        seen = set()
        rows = []
        totals = dict.fromkeys(WEIGHTS + ENERGY, ZERO)
        counts = dict.fromkeys(LEVELS, 0)
        for index, ticket in enumerate(tickets, 1):
            try:
                fields(ticket, ("id", "wet_kg", "measured_pct", "ticket_payable_kg"))
                code = ticket["id"]
                if not isinstance(code, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}", code):
                    raise ValueError("票号格式无效")
                if code in seen:
                    raise ValueError("票号重复")
                seen.add(code)
                measured, values, level = settle(ticket, policy)
            except ValueError as exc:
                raise ValueError(f"第 {index} 张票，{exc}") from exc
            rows.append(dict(id=code, measured_pct=display(measured), level=level, **strings(values)))
            counts[level] += 1
            for key, value in values.items():
                totals[key] += value
        highest = next(level for level in reversed(LEVELS) if counts[level])
        return dict(title=TITLE, policy_status=POLICY, disclaimer=NOTICE, parameters=strings(policy),
                    level=highest, counts=counts, tickets=rows, totals=strings(totals))


def render_markdown(report):
    p = report["parameters"]
    counts = report["counts"]
    lines = [f"# {TITLE}", "", NOTICE, "", f"## 复核结果 {report['level']}", "",
             "，".join(f"{key} {counts[key]} 张" for key in LEVELS), "",
             f"## 结算口径（{POLICY}）", "",
             f"目标水分 {p['target_pct']}%，低水分不补重。烘后搬运损耗率 {p['handling_pct']}%。",
             f"每千克除水耗电 {p['kwh_per_kg_water']} 千瓦时，电价 {p['yuan_per_kwh']} 元/千瓦时。",
             f"差额为票面减应付。零差额 OK，非零且绝对值不超过 {p['tolerance_kg']} 千克为 WARN，"
             "超过为 CRITICAL。逐票判断，合计不抵销风险。", "",
             "## 折耗与对账（千克）", "",
             "|票号|实测水分 %|湿重|干物质|除水|烘后|搬运损耗|应付|票面|差额|级别|",
             "|---|---:|" + "---:|" * len(WEIGHTS) + "---|"]
    energy_rows = []
    for row in report["tickets"]:
        # 票号白名单排除了反引号和竖线，两表均用行内代码保留下划线。
        code = f"`{row['id']}`"
        weights = "|".join(row[k] for k in WEIGHTS)
        lines.append(f"|{code}|{row['measured_pct']}|{weights}|{row['level']}|")
        energy_rows.append(f"|{code}|{row['energy_kwh']}|{row['drying_cost_yuan']}|")
    total = report["totals"]
    lines += ["|合计||" + "|".join(total[k] for k in WEIGHTS) + "||",
              "", "## 烘干电费", "", "|票号|电量（千瓦时）|费用（元）|", "|---|---:|---:|",
              *energy_rows, f"|合计|{total['energy_kwh']}|{total['drying_cost_yuan']}|"]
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
    parser.add_argument("--strict-exit", action="store_true", help="严重差异返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else load_json(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(render_markdown(report) if args.format == "md" else
          json.dumps(report, ensure_ascii=False, indent=2))
    return 2 if args.strict_exit and report["level"] == "CRITICAL" else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main())
