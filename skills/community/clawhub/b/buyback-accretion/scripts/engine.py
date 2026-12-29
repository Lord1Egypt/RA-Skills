#!/usr/bin/env python3
"""回购融资每股增厚测算。"""
import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "回购融资每股增厚测算"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作情景测算辅助工具，不构成最终审计结论或投资建议。"
FIELDS = ("earnings", "shares", "repurchase_price", "debt", "interest_rate", "tax_rate")
ZERO, ONE = D("0"), D("1")
LABELS = {"ACCRETIVE": "增厚", "NEUTRAL": "持平", "DILUTIVE": "摊薄", None: "不可比"}


def parse_number(token):
    if "e" in token or "E" in token or not re.fullmatch(r"-?[0-9]{1,30}(?:\.[0-9]{1,12})?", token):
        raise ValueError("仅接受普通十进制数，整数部分最多30位，小数部分最多12位")
    return D(token)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def loads(raw):
    return json.loads(raw, object_pairs_hook=unique_object, parse_float=parse_number,
                      parse_int=parse_number, parse_constant=parse_number)


def number(value, key):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 必须为数字或十进制字符串")
    n = parse_number(str(value)) if not isinstance(value, D) else value
    if not n.is_finite() or not -12 <= n.as_tuple().exponent <= 0 or n.adjusted() >= 30:
        raise ValueError(f"{key} 数值或精度无效")
    if key != "earnings" and n < ZERO:
        raise ValueError(f"{key} 不能为负")
    if key in ("shares", "repurchase_price") and not n:
        raise ValueError(f"{key} 必须为正")
    if key == "shares" and n != n.to_integral_value():
        raise ValueError("shares 必须为整数")
    if key == "tax_rate" and n > ONE:
        raise ValueError("tax_rate 不得超过1")
    return n or ZERO


def display(value, unit="0.000000"):
    rounded = value.quantize(D(unit), rounding=ROUND_HALF_UP)
    return format(rounded if rounded else rounded.copy_abs(), "f")


def scenario(row):
    e, s, p, d, r, t = (number(row[k], k) for k in FIELDS)
    affordable = d // p
    cost = d * (ONE - t)
    interest = cost * r
    net = e - interest
    alerts = []
    result = dict(id=row["id"], affordable_shares=display(affordable, "1"),
                  remaining_shares=None, after_tax_interest=display(interest, "0.01"),
                  post_earnings=display(net, "0.01"), baseline_eps=display(e / s),
                  post_eps=None, eps_change=None, comparison=None,
                  neutral_interest_rate=None, alerts=alerts)
    if affordable >= s:
        alerts.append(dict(level="CRITICAL", code="FULL_RETIREMENT",
                           message="资金可注销全部股份，无法比较注销后每股收益。"))
    if not cost:
        alerts.append(dict(level="CRITICAL", code="ZERO_NEUTRAL_DENOMINATOR",
                           message="债务为零或税率为1，无法求唯一中性利率。"))
    if affordable >= s:
        return result

    left = s - affordable
    # 先交叉相乘，避免两次相除或显示舍入改变方向。
    diff = e * affordable - interest * s
    result.update(remaining_shares=display(left, "1"), post_eps=display(net / left),
                  eps_change=display(diff / (s * left)),
                  comparison="ACCRETIVE" if diff > ZERO else "DILUTIVE" if diff < ZERO else "NEUTRAL")
    if cost:
        result["neutral_interest_rate"] = display(e * affordable / (s * cost))
    if d and not affordable:
        alerts.append(dict(level="WARNING", code="NO_WHOLE_SHARE",
                           message="融资不足购买一股，仍按全部债务计息。"))
    return result


def calculate(data):
    if not isinstance(data, dict) or set(data) != {"scenarios"}:
        raise ValueError("根对象仅允许 scenarios")
    rows = data["scenarios"]
    if not isinstance(rows, list) or not rows:
        raise ValueError("scenarios 必须为非空数组")
    seen = set()
    results = []
    with localcontext() as ctx:
        # 每个输入至多42位，五因子乘积和最终除法保留充足保护位。
        ctx.prec = 256
        ctx.rounding = ROUND_HALF_UP
        for row in rows:
            if not isinstance(row, dict) or set(row) != {"id", *FIELDS}:
                raise ValueError("情景字段缺失或多余")
            key = row["id"]
            if not isinstance(key, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", key):
                raise ValueError("id 限1至64位英文、数字、下划线或短横线")
            if key in seen:
                raise ValueError("id 重复")
            seen.add(key)
            results.append(scenario(row))
    return dict(policy=POLICY, disclaimer=NOTICE, results=results)


def build_demo_data():
    base = dict(earnings=1200000, shares=1000000, repurchase_price=20,
                debt=2000000, interest_rate="0.05", tax_rate="0.25")
    return dict(scenarios=[dict(base, id="BASE"), dict(base, id="SMALL", debt=10),
                           dict(base, id="FULL", debt=20000000)])


def render_markdown(report):
    lines = [f"# {TITLE}", "", report["disclaimer"], "", f"参数状态：{report['policy']}",
             "", "金额单位为元，每股收益单位为元/股。中性年利率以小数表示。— 表示不可计算。"]
    for row in report["results"]:
        lines += ["", f"## 情景 `{row['id']}` · {LABELS[row['comparison']]}", "",
                  "|可购整股|剩余股数|税后利息|融资后净利润|",
                  "|---:|---:|---:|---:|",
                  f"|{row['affordable_shares']}|{row['remaining_shares'] or '—'}|"
                  f"{row['after_tax_interest']}|{row['post_earnings']}|", "",
                  "|基准每股收益|注销后每股收益|每股变化|中性年利率|",
                  "|---:|---:|---:|---:|",
                  f"|{row['baseline_eps']}|{row['post_eps'] or '—'}|"
                  f"{row['eps_change'] or '—'}|{row['neutral_interest_rate'] or '—'}|", ""]
        for a in row["alerts"]:
            lines.append(f"- **{a['level']}** `{a['code']}` {a['message']}")
        if not row["alerts"]:
            lines.append("无预警。")
    return "\n".join(lines)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, "[ERROR] 命令参数无效，请使用 --help 查看用法。\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="出现严重风险时返回2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else loads(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (OSError, UnicodeError, RecursionError, DecimalException):
        print("[ERROR] 文件读取、编码、嵌套深度或数值无效", file=sys.stderr)
        return 1
    except ValueError as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    critical = any(a["level"] == "CRITICAL" for row in report["results"] for a in row["alerts"])
    return 2 if args.strict_exit and critical else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main())
