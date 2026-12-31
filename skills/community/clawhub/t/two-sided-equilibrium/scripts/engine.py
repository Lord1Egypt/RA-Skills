#!/usr/bin/env python3
"""双边平台交叉网络均衡。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "双边平台交叉网络均衡"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅供辅助测算，不构成最终审计结论或定价建议。"
FIELDS = ("buyer_intercept", "seller_intercept", "a", "b", "buyer_sensitivity",
          "seller_sensitivity", "buyer_fee", "seller_fee")
ZERO = D("0")
ONE = D("1")


def decimal_token(token):
    if "e" in token or "E" in token or not re.fullmatch(
            r"-?[0-9]{1,30}(?:\.[0-9]{1,18})?", token):
        raise ValueError("须用普通十进制，整数最多 30 位，小数最多 18 位")
    value = D(token)
    return value if value else ZERO


def number(value, key):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 须为十进制数")
    if isinstance(value, D):
        if not value.is_finite() or value.as_tuple().exponent > 0 or value.as_tuple().exponent < -18:
            raise ValueError(f"{key} 无效")
        value = format(value, "f")
    n = decimal_token(str(value))
    if key not in ("a", "b") and n < ZERO:
        raise ValueError(f"{key} 不得为负")
    return n


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def parse_json(source):
    return json.loads(source, parse_int=decimal_token, parse_float=decimal_token,
                      parse_constant=decimal_token, object_pairs_hook=unique_object)


def display(value, money=False):
    rounded = value.quantize(D("0.01"), rounding=ROUND_HALF_UP)
    text = format(rounded if rounded else D("0.00"), "f")
    return text if money else text.rstrip("0").rstrip(".")


def calculate(data):
    if not isinstance(data, dict) or set(data) != {"scenarios"}:
        raise ValueError("顶层仅须包含 scenarios")
    scenarios = data["scenarios"]
    if not isinstance(scenarios, list) or not scenarios:
        raise ValueError("scenarios 须为非空数组")
    seen = set()
    rows, alerts, leaders = [], [], []
    best = None
    with localcontext() as ctx:
        # 收入分子至多四个输入相乘，比较时再乘两项，最多 6×48 位加进位。
        ctx.prec = 320
        ctx.rounding = ROUND_HALF_UP
        for index, item in enumerate(scenarios, 1):
            if not isinstance(item, dict) or set(item) != {"id", *FIELDS}:
                raise ValueError(f"场景 {index} 字段缺失或多余")
            sid = item["id"]
            if not isinstance(sid, str) or not re.fullmatch(r"[\w.-]{1,64}", sid):
                raise ValueError(f"场景 {index} 的 id 无效")
            if sid in seen:
                raise ValueError("场景 id 重复")
            seen.add(sid)
            x, y, a, b, p, q, f, g = (number(item[k], k) for k in FIELDS)
            denominator = ONE - a * b
            if denominator <= ZERO:
                raise ValueError(f"场景 {sid} 须满足 a*b < 1")
            u, v = x - p * f, y - q * g
            buyers, sellers = u + a * v, v + b * u
            receipts = buyers * f + sellers * g
            feasible = True
            for numerator, code, label in (
                    (buyers, "NEGATIVE_BUYERS", "买方"),
                    (sellers, "NEGATIVE_SELLERS", "卖方")):
                if numerator < ZERO:
                    feasible = False
                    alerts.append(dict(id=sid, level="CRITICAL", code=code,
                                       message=f"{label}均衡规模为负，场景不参与收入比较。"))
            rows.append(dict(id=sid, u=display(u), v=display(v),
                             buyers=display(buyers / denominator),
                             sellers=display(sellers / denominator),
                             fee_receipts=display(receipts / denominator, money=True),
                             feasible=feasible))
            if feasible:
                if best is None or receipts * best[1] > best[0] * denominator:
                    best = (receipts, denominator)
                    leaders = [sid]
                elif receipts * best[1] == best[0] * denominator:
                    leaders.append(sid)
    return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, scenarios=rows,
                highest_receipt_ids=leaders, alerts=alerts)


def build_demo_data():
    base = dict(buyer_intercept=1000, seller_intercept=200, a="0.5", b="0.2",
                buyer_sensitivity=20, seller_sensitivity=5, buyer_fee=5, seller_fee=4)
    return dict(scenarios=[dict(base, id="基础"), dict(base, id="调价", buyer_fee=8),
                           dict(base, id="压力", buyer_fee=60)])


def render_markdown(report):
    lines = [f"# {TITLE}", "", f"参数与未确认阈值均为{POLICY}。{NOTICE}", "",
             "## 场景对比", "", "|场景|净截距 u|净截距 v|买方规模|卖方规模|费用收入（元）|可行|",
             "|---|---:|---:|---:|---:|---:|---|"]
    for row in report["scenarios"]:
        status = "是" if row["feasible"] else "否"
        lines.append(f"|{row['id']}|{row['u']}|{row['v']}|{row['buyers']}|"
                     f"{row['sellers']}|{row['fee_receipts']}|{status}|")
    winners = "、".join(report["highest_receipt_ids"]) or "无可行场景"
    lines += ["", f"可行场景中收入最高者（按未舍入值）：{winners}", "", "## 风险提示", ""]
    for alert in report["alerts"]:
        lines.append(f"- **{alert['level']}** {alert['id']} {alert['code']} {alert['message']}")
    if not report["alerts"]:
        lines.append("无预警。")
    return "\n".join(lines)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--demo", action="store_true", help="脱敏演示")
    group.add_argument("--input", type=Path, help="UTF-8 JSON 文件，- 表示标准输入")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="严重预警时返回 2")
    args = parser.parse_args(argv)
    try:
        if args.demo:
            data = build_demo_data()
        else:
            raw = sys.stdin.buffer.read() if str(args.input) == "-" else args.input.read_bytes()
            data = parse_json(raw.decode("utf-8-sig"))
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and report["alerts"] else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
