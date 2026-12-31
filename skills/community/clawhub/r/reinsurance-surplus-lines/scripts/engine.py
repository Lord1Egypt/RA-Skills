#!/usr/bin/env python3
"""溢额分保自留份额核算。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "溢额分保自留份额核算"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作辅助核算，不构成最终审计结论或承保、赔付确认。"
ZERO = D("0")
CENT = D("0.01")
FIELDS = ("insured_sum", "retained_line", "treaty_lines", "premium", "covered_loss")
PARTS = {"retained": "自留", "ceded": "合约分出", "facultative": "待临分余额"}


def number(value):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError("数值类型无效")
    raw = str(value)
    if not re.fullmatch(r"-?[0-9]{1,30}(?:\.[0-9]{1,12})?", raw):
        raise ValueError("须为普通十进制数，整数最多30位，小数最多12位")
    n = D(raw)
    if n < ZERO:
        raise ValueError("数值不能为负")
    return n if n else ZERO


def token(raw):
    if "e" in raw or "E" in raw:
        raise ValueError("不接受科学计数法")
    number(raw)
    return raw  # 保留普通小数原文，避免极小值转为指数表示。


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def parse_json(source):
    return json.loads(source, parse_int=token, parse_float=token,
                      parse_constant=token, object_pairs_hook=unique_object)


def money(n):
    rounded = n.quantize(CENT, rounding=ROUND_HALF_UP)
    return format(rounded.copy_abs() if not rounded else rounded, "f")


def plain(n):
    s = format(n, "f")
    return s.rstrip("0").rstrip(".") if "." in s else s


def calculate(data):
    if isinstance(data, dict) and set(data) == {"cases"}:
        rows = data["cases"]
        if not isinstance(rows, list) or not rows:
            raise ValueError("cases 须为非空数组")
    else:
        rows = [{"id": "single", **data}] if isinstance(data, dict) else [data]
    seen = set()
    results = []
    with localcontext() as ctx:
        # 每个输入最多 42 位，乘积与分摊除法保留足够的舍入保护位。
        ctx.prec = 200
        ctx.rounding = ROUND_HALF_UP
        for row in rows:
            if not isinstance(row, dict) or set(row) != set(FIELDS) | {"id"}:
                raise ValueError("每条记录须且仅须提供 id 和五个核算字段")
            key = row["id"]
            if not isinstance(key, str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9-]{0,63}", key):
                raise ValueError("id 须以英文字母开头，仅含英文字母、数字和连字符，最长64位")
            if key in seen:
                raise ValueError("id 重复")
            seen.add(key)
            results.append(allocate(key, *(number(row[k]) for k in FIELDS)))
    return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, results=results)


def allocate(key, insured, line, count, premium, loss):
    if not line:
        raise ValueError("自留线必须大于零")
    capacity = line * count
    alerts = []
    result = dict(id=key, insured_sum=money(insured), retained_line=money(line),
                  treaty_lines=plain(count), premium=money(premium), covered_loss=money(loss),
                  capacity=money(capacity), portions=None, rounding_delta=None, alerts=alerts)
    if count != count.to_integral_value():
        alerts.append(dict(level="WARNING", code="FRACTIONAL_LINES",
                           message="线数含小数，已按原值测算，请核对合约。"))
    if not insured:
        alerts.append(dict(level="CRITICAL", code="ZERO_INSURED_SUM",
                           message="保额为零，无法确定分摊比例，已暂停分摊。"))
        return result
    if loss > insured:
        alerts.append(dict(level="CRITICAL", code="LOSS_EXCEEDS_SUM",
                           message="单次责任内损失超过保额，已暂停分摊。"))
        return result

    retained = min(insured, line)
    ceded = min(insured - retained, capacity)
    remainder = insured - retained - ceded
    portions = {}
    for name, amount in zip(PARTS, (retained, ceded, remainder)):
        portions[name] = dict(insured_sum=money(amount),
                              share_pct=money(amount * D("100") / insured),
                              premium=money(premium * amount / insured),
                              covered_loss=money(loss * amount / insured))
    result["portions"] = portions
    result["rounding_delta"] = {
        field: money(D(result[field]) - sum((D(p[field]) for p in portions.values()), ZERO))
        for field in ("insured_sum", "premium", "covered_loss")
    }
    return result


def build_demo_data():
    return {"cases": [
        dict(id="A", insured_sum=5000000, retained_line=1000000,
             treaty_lines=3, premium=50000, covered_loss=125000),
        dict(id="B", insured_sum=4000000, retained_line=1000000,
             treaty_lines="2.5", premium=36000, covered_loss=80000),
        dict(id="C", insured_sum=0, retained_line=1000000,
             treaty_lines=2, premium=0, covered_loss=0),
    ]}


def render_markdown(report):
    lines = [f"# {TITLE}", "", f"合约参数与预警规则均为{POLICY}。金额单位为元。",
             NOTICE, ""]
    for r in report["results"]:
        lines += [f"## {r['id']}", "",
                  f"保额 {r['insured_sum']}，自留线 {r['retained_line']}，"
                  f"线数 {r['treaty_lines']}，合约容量 {r['capacity']}。",
                  f"保费 {r['premium']}，责任内损失 {r['covered_loss']}。", ""]
        for a in r["alerts"]:
            lines.append(f"- **{a['level']}** {a['code']}　{a['message']}")
        if not r["alerts"]:
            lines.append("无预警。")
        lines.append("")
        if r["portions"] is None:
            continue
        lines += ["|份额|保额|比例|保费|责任内损失|", "|---|---:|---:|---:|---:|"]
        for name, label in PARTS.items():
            p = r["portions"][name]
            lines.append(f"|{label}|{p['insured_sum']}|{p['share_pct']}%|"
                         f"{p['premium']}|{p['covered_loss']}|")
        d = r["rounding_delta"]
        lines += [f"|舍入差额|{d['insured_sum']}|—|{d['premium']}|{d['covered_loss']}|", ""]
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
    parser.add_argument("--strict-exit", action="store_true", help="严重预警返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else parse_json(
            args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    critical = any(a["level"] == "CRITICAL" for r in report["results"] for a in r["alerts"])
    return 2 if args.strict_exit and critical else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
