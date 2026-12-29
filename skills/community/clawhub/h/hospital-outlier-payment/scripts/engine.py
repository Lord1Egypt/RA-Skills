#!/usr/bin/env python3
"""住院高额费用追加支付核算。"""

import argparse
import json
import re
import sys
from decimal import Decimal, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path


TITLE = "住院高额费用追加支付核算"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作辅助核算，须人工复核参数与原始凭据，不构成最终审计或支付决定。"
ZERO = Decimal("0")
CENT = Decimal("0.01")
AMOUNTS = ("charges", "base_payment", "fixed_loss", "paid_supplement")
FIELDS = {"case_id", "cost_ratio", "marginal_share", *AMOUNTS}


def parse_number(token):
    if "e" in token or "E" in token or not re.fullmatch(
            r"-?(?:0|[1-9][0-9]{0,29})(?:\.[0-9]{1,12})?", token):
        raise ValueError("仅接受普通十进制数，整数最多30位，小数最多12位")
    value = Decimal(token)
    return value if value else ZERO


def unique_object(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("JSON 字段重复")
    return result


def decode(raw):
    return json.loads(raw, parse_int=parse_number, parse_float=parse_number,
                      parse_constant=parse_number, object_pairs_hook=unique_object)


def number(row, key):
    value = row[key]
    if isinstance(value, bool) or not isinstance(value, (str, int, Decimal)):
        raise ValueError(f"{key} 必须是十进制数")
    if isinstance(value, Decimal):
        if not value.is_finite() or value.as_tuple().exponent > 0 or value.as_tuple().exponent < -12:
            raise ValueError(f"{key} 格式无效")
        value = format(value, "f")
    value = parse_number(str(value))
    if key != "marginal_share" and value < ZERO:
        raise ValueError(f"{key} 不得为负")
    if key in AMOUNTS and value != value.quantize(CENT, rounding=ROUND_HALF_UP):
        raise ValueError(f"{key} 必须精确到分")
    return value


def money(value):
    return format(value.quantize(CENT, rounding=ROUND_HALF_UP), "f")


def plain(value):
    return format(value.normalize(), "f")


def calculate(data):
    if not isinstance(data, dict) or set(data) != {"cases"}:
        raise ValueError("根对象仅允许 cases")
    cases = data["cases"]
    if not isinstance(cases, list) or not 1 <= len(cases) <= 10000:
        raise ValueError("cases 须含 1 至 10000 条记录")
    rows, alerts, seen = [], [], set()
    # 两个最多42位有效数字的因子再乘合法比例，保留全部中间位。
    with localcontext() as ctx:
        ctx.prec = 110
        ctx.rounding = ROUND_HALF_UP
        for index, row in enumerate(cases, 1):
            if not isinstance(row, dict) or set(row) != FIELDS:
                raise ValueError(f"第{index}例字段缺失或多余")
            cid = row["case_id"]
            if not isinstance(cid, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", cid):
                raise ValueError(f"第{index}例 case_id 格式错误")
            if cid in seen:
                raise ValueError(f"第{index}例 case_id 重复")
            seen.add(cid)
            charges, base, loss, paid = (number(row, key) for key in AMOUNTS)
            ratio = number(row, "cost_ratio")
            share = number(row, "marginal_share")
            cost = charges * ratio
            threshold = base + loss
            excess = max(ZERO, cost - threshold)
            result = dict(case_id=cid, charges=money(charges), cost_ratio=plain(ratio),
                          base_payment=money(base), fixed_loss=money(loss),
                          marginal_share=plain(share), paid_supplement=money(paid),
                          estimated_cost=money(cost), threshold=money(threshold),
                          excess=money(excess), due_supplement=None, difference=None)
            rows.append(result)
            if not ZERO <= share <= Decimal("1"):
                alerts.append(dict(case_id=cid, level="CRITICAL", code="INVALID_SHARE",
                                   message="边际分摊比例超出 [0,1]，暂停本例应付与对账。"))
                continue
            due = (excess * share).quantize(CENT, rounding=ROUND_HALF_UP)
            gap = due - paid
            result.update(due_supplement=money(due), difference=money(gap if gap else ZERO))
            if gap:
                alerts.append(dict(case_id=cid, level="CRITICAL",
                                   code="UNDERPAID" if gap > ZERO else "OVERPAID",
                                   message=("少付" if gap > ZERO else "多付") + money(abs(gap)) + "元。"))
    return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, cases=rows, alerts=alerts)


def render_markdown(report):
    lines = [f"# {TITLE}", "", f"政策参数均为{POLICY}。{NOTICE}", "",
             "## 逐例对账（元）", "", "差额为应付追加减已付追加。成本和超额仅在展示时舍入。", "",
             "|病例|收费|成本比|估算成本|基础支付|固定损失|门槛|超额|分摊比例|应付追加|已付追加|差额|",
             "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    columns = ("charges", "cost_ratio", "estimated_cost", "base_payment", "fixed_loss",
               "threshold", "excess", "marginal_share", "due_supplement", "paid_supplement", "difference")
    for row in report["cases"]:
        cells = [row[k] if row[k] is not None else "暂停" for k in columns]
        lines.append(f"|`{row['case_id']}`|" + "|".join(cells) + "|")
    lines.extend(["", "## 复核提示", ""])
    for alert in report["alerts"]:
        lines.append(f"- `{alert['case_id']}` **{alert['level']}** {alert['code']} {alert['message']}")
    if not report["alerts"]:
        lines.append("无异常。")
    return "\n".join(lines)


def demo():
    common = dict(charges=80000, cost_ratio="0.65", base_payment=30000, fixed_loss=10000)
    return {"cases": [dict(common, case_id=cid, marginal_share=share, paid_supplement=paid)
                      for cid, share, paid in (("A", "0.8", 9600), ("B", "0.8", 9800),
                                               ("C", "1.1", 0))]}


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, "[ERROR] 命令参数无效，请使用 --help 查看用法。\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", help="UTF-8 JSON 文件，- 表示标准输入")
    parser.add_argument("--format", choices=("json", "md"), default="json")
    parser.add_argument("--strict-exit", action="store_true", help="严重异常返回 2")
    args = parser.parse_args(argv)
    try:
        if args.demo:
            data = demo()
        else:
            raw = sys.stdin.buffer.read() if args.input == "-" else Path(args.input).read_bytes()
            data = decode(raw.decode("utf-8-sig"))
        report = calculate(data)
    except (OSError, UnicodeError, RecursionError, DecimalException):
        print("[ERROR] 文件不可读、编码错误、嵌套过深或数值无效", file=sys.stderr)
        return 1
    except ValueError as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(render_markdown(report) if args.format == "md" else
          json.dumps(report, ensure_ascii=False, indent=2))
    return 2 if args.strict_exit and report["alerts"] else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    raise SystemExit(main())
