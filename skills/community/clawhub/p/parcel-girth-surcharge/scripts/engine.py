#!/usr/bin/env python3
"""单件快递围长附加费互斥核算。"""

import argparse
import json
import re
import sys
from decimal import Decimal, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "快递围长附加费互斥核算"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作辅助核算，不构成最终审计结论。"
ZERO = Decimal("0")
CENT = Decimal("0.01")
METRICS = {"girth": "围长", "longest": "长边"}


def number(value, field, positive=False):
    if isinstance(value, bool) or not isinstance(value, (str, int, Decimal)):
        raise ValueError(f"{field} 必须为十进制数")
    if isinstance(value, Decimal):
        if not value.is_finite() or not -12 <= value.as_tuple().exponent <= 0 or value.adjusted() >= 30:
            raise ValueError(f"{field} 数值越界")
        token = format(value, "f")
    else:
        token = str(value)
    if not re.fullmatch(r"-?[0-9]{1,30}(?:\.[0-9]{1,12})?", token):
        raise ValueError(f"{field} 仅允许普通十进制，整数最多30位，小数最多12位")
    n = Decimal(token)
    if n < ZERO or (positive and not n):
        raise ValueError(f"{field} 须为" + ("正数" if positive else "非负数"))
    return n or ZERO


def decimal_token(token):
    if "e" in token or "E" in token:
        raise ValueError("禁止科学计数法")
    return number(token, "JSON 数值")


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def read_input(path):
    return json.loads(path.read_text(encoding="utf-8-sig"), parse_int=decimal_token,
                      parse_float=decimal_token, parse_constant=decimal_token,
                      object_pairs_hook=unique_object)


def fields(obj, keys):
    if not isinstance(obj, dict) or obj.keys() != set(keys.split()):
        raise ValueError(f"字段必须恰为 {keys}")


def identifier(value):
    if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9_\u4e00-\u9fff-]{1,64}", value):
        raise ValueError("id 和 group 仅允许 1 至 64 位汉字、英文字母、数字、下划线或短横线")
    return value


def validate_bands(rows):
    if not isinstance(rows, list) or not 1 <= len(rows) <= 10000:
        raise ValueError("bands 需有 1 至 10000 条")
    seen = set()
    intervals = {}
    bands = []
    for row in rows:
        fields(row, "id group metric min max fee")
        key = identifier(row["id"])
        group = identifier(row["group"])
        metric = row["metric"]
        if key in seen:
            raise ValueError(f"重复档位 id {key}")
        seen.add(key)
        if not isinstance(metric, str) or metric not in METRICS:
            raise ValueError("metric 限 girth 或 longest")
        low, high, fee = (number(row[k], k) for k in ("min", "max", "fee"))
        if low > high:
            raise ValueError(f"{key} 下界大于上界")
        intervals.setdefault((group, metric), []).append((low, high))
        bands.append(dict(id=key, group=group, metric=metric, min=low, max=high, fee=fee))
    for (group, metric), ranges in intervals.items():
        ranges.sort()
        for previous, current in zip(ranges, ranges[1:]):
            if previous[1] >= current[0]:
                raise ValueError(f"{group} 的 {metric} 闭区间重叠或共用端点")
    return bands


def plain(n):
    return format(n.normalize(), "f") if n else "0"


def money(n):
    return n.quantize(CENT, rounding=ROUND_HALF_UP)


def round_up(side, step):
    remainder = side % step
    return side + (step - remainder) if remainder else side


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 80
        ctx.rounding = ROUND_HALF_UP
        fields(data, "sides step bands invoice")
        if not isinstance(data["sides"], list) or len(data["sides"]) != 3:
            raise ValueError("sides 必须恰有三边")
        sides = [number(v, "sides", True) for v in data["sides"]]
        step = number(data["step"], "step", True)
        invoice = money(number(data["invoice"], "invoice"))
        bands = validate_bands(data["bands"])
        rounded = sorted((round_up(v, step) for v in sides), reverse=True)
        longest, width, height = rounded
        girth = longest + Decimal("2") * (width + height)
        values = {"longest": longest, "girth": girth}
        winners = {}
        for band in bands:
            band["matched"] = band["min"] <= values[band["metric"]] <= band["max"]
            if band["matched"]:
                group = band["group"]
                old = winners.get(group)
                if old is None or (-band["fee"], band["id"]) < (-old["fee"], old["id"]):
                    winners[group] = band
        expected = money(sum((b["fee"] for b in winners.values()), ZERO))
        difference = invoice - expected
        for band in bands:
            band["selected"] = winners.get(band["group"]) is band
            for key in ("min", "max", "fee"):
                band[key] = plain(band[key])
        alerts = []
        if difference:
            alerts.append(dict(level="CRITICAL", code="INVOICE_MISMATCH",
                               message="账单高于应收" if difference > ZERO else "账单低于应收"))
        return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE,
                    sides=list(map(plain, sides)), step=plain(step),
                    rounded_sides=list(map(plain, rounded)), longest=plain(longest),
                    girth=plain(girth), bands=bands, expected=str(expected),
                    invoice=str(invoice), difference=str(difference), alerts=alerts)


def build_demo_data():
    return dict(sides=["19.2", "99.1", 30], step=1, invoice=35, bands=[
        dict(id="G", group="size", metric="girth", min=200, max=240, fee=20),
        dict(id="L", group="size", metric="longest", min=90, max=100, fee=12),
        dict(id="A", group="extra", metric="longest", min=100, max=120, fee=3),
        dict(id="B", group="extra", metric="longest", min=121, max=150, fee=6),
    ])


def render_markdown(r):
    lines = [f"# {r['title']}", "", f"步长与费率档位均为{r['policy']}。{r['disclaimer']}",
             "", "## 量方（厘米）", "",
             f"原始三边 {' × '.join(r['sides'])}，按步长 {r['step']} 向上取整并降序排列后为 "
             f"{' × '.join(r['rounded_sides'])}。长边 {r['longest']}，围长 {r['girth']}。",
             "", "## 互斥核算", "", "|档位|组|指标|闭区间|原费额（元）|结果|",
             "|---|---|---|---|---:|---|"]
    for b in r["bands"]:
        result = "计收" if b["selected"] else "互斥免收" if b["matched"] else "未命中"
        lines.append(f"|`{b['id']}`|`{b['group']}`|{METRICS[b['metric']]}|"
                     f"[{b['min']}, {b['max']}]|{b['fee']}|{result}|")
    lines += ["", "## 对账（元）", "",
              f"应收 {r['expected']}，账单 {r['invoice']}，差额（账单减应收）{r['difference']}。", ""]
    lines.extend(f"- **{a['level']}** {a['code']} {a['message']}" for a in r["alerts"])
    if not r["alerts"]:
        lines.append("账单一致。")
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
    parser.add_argument("--strict-exit", action="store_true", help="账单不符时返回 2")
    args = parser.parse_args(argv)
    try:
        report = calculate(build_demo_data() if args.demo else read_input(args.input))
    except (ValueError, DecimalException, OSError, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and report["alerts"] else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main())
