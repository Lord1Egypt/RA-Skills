#!/usr/bin/env python3
"""境外税额分组抵免限额测算。"""

import argparse
import json
import re
import sys
from decimal import Context, Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "境外税额分组抵免限额测算"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅供辅助测算，不构成最终审计结论或申报依据。"
ZERO = D("0")
CENT = D("0.01")


def decimal_token(token):
    if "e" in token or "E" in token or not re.fullmatch(
            r"-?(?:0|[1-9][0-9]{0,29})(?:\.[0-9]{1,2})?", token):
        raise ValueError("金额须为普通十进制，整数最多30位，小数最多2位")
    return D(token)


def unique_object(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("JSON 字段重复")
    return result


def load_data(path):
    return json.loads(path.read_text(encoding="utf-8-sig"),
                      parse_float=decimal_token, parse_int=decimal_token,
                      parse_constant=decimal_token, object_pairs_hook=unique_object)


def amount(value, field, signed=False):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{field} 金额类型错误")
    number = decimal_token(str(value))
    if not signed and number < ZERO:
        raise ValueError(f"{field} 不得为负")
    return number if number else ZERO


def fields(obj, names):
    if not isinstance(obj, dict) or obj.keys() != set(names.split()):
        raise ValueError(f"对象须且仅须包含 {names}")


def entries(value, field):
    if not isinstance(value, list) or not value:
        raise ValueError(f"{field} 须为非空数组")
    return value


def display(number):
    return format(number, "f").rstrip("0").rstrip(".") if number.as_tuple().exponent < 0 else format(number, "f")


def calculate(data):
    # 30 位整数、分位输入，预留乘积、数组累加和除法至半分边界的保护位。
    with localcontext(Context(prec=128, rounding=ROUND_HALF_UP)):
        fields(data, "G T baskets")
        world = amount(data["G"], "G")
        tax = amount(data["T"], "T")
        if world <= ZERO:
            raise ValueError("G 必须大于零")
        seen = set()
        rows = []
        alerts = []
        proposed = eligible_total = ZERO
        for group in entries(data["baskets"], "baskets"):
            fields(group, "id incomes eligible_tax")
            key = group["id"]
            if not isinstance(key, str) or not re.fullmatch(
                    r"[A-Za-z0-9一-鿿_-]{1,64}", key):
                raise ValueError("分组标识须为1至64位汉字、英文字母、数字、下划线或短横线")
            if key in seen:
                raise ValueError("分组标识重复")
            seen.add(key)
            incomes = entries(group["incomes"], "incomes")
            net = sum((amount(v, "incomes", signed=True) for v in incomes), ZERO)
            eligible = amount(group["eligible_tax"], "eligible_tax")
            ceiling = (tax * max(net, ZERO) / world).quantize(CENT, rounding=ROUND_HALF_UP)
            candidate = min(eligible, ceiling)
            proposed += candidate
            eligible_total += eligible
            rows.append(dict(id=key, net_income=net, eligible_tax=eligible,
                             ceiling=ceiling, candidate_credit=candidate))
            if eligible > ceiling:
                alerts.append(dict(level="WARNING", code="ABOVE_CEILING",
                                   message=f"分组 {key} 的合格税额超过本组限额。"))

        blocked = proposed > tax
        if blocked:
            alerts.append(dict(level="CRITICAL", code="TOTAL_ABOVE_T",
                               message="候选抵免合计超过抵免前税额，全部暂停抵免，请复核。"))
        credit = ZERO if blocked else proposed
        for row in rows:
            row["credit"] = ZERO if blocked else row["candidate_credit"]
            row["unused_tax"] = row["eligible_tax"] - row["credit"]
        return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, G=world, T=tax,
                    baskets=rows, blocked=blocked, candidate_credit=proposed,
                    credit=credit, unused_tax=eligible_total - credit,
                    residual_domestic_liability=tax - credit, alerts=alerts)


def render_markdown(report):
    lines = [f"# {TITLE}", "", POLICY, "", NOTICE, "",
             f"全球所得 G 为 {display(report['G'])} 元，抵免前税额 T 为 {display(report['T'])} 元。",
             "", "## 分组测算（元）", "",
             "|分组|净所得|合格税额|限额|候选抵免|抵免|未用税额|",
             "|---|---:|---:|---:|---:|---:|---:|"]
    for row in report["baskets"]:
        keys = ("net_income", "eligible_tax", "ceiling", "candidate_credit", "credit", "unused_tax")
        lines.append(f"|{row['id']}|" + "|".join(display(row[k]) for k in keys) + "|")
    lines += ["", f"候选抵免合计 {display(report['candidate_credit'])} 元，"
              f"抵免合计 {display(report['credit'])} 元，未用税额 {display(report['unused_tax'])} 元。",
              "", f"**境内剩余应纳税额 {display(report['residual_domestic_liability'])} 元**",
              "", "## 风险提示", ""]
    lines.extend(f"- **{a['level']}** {a['code']} {a['message']}" for a in report["alerts"])
    if not report["alerts"]:
        lines.append("无预警。")
    return "\n".join(lines)


def demo():
    return dict(G=100000, T=20000, baskets=[
        dict(id="甲", incomes=[90000, -10000], eligible_tax=18000),
        dict(id="乙", incomes=[40000], eligible_tax=6000),
        dict(id="丙", incomes=[-20000], eligible_tax=500),
    ])


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=["json", "md"], default="md")
    parser.add_argument("--strict-exit", action="store_true", help="阻断时返回 2")
    args = parser.parse_args(argv)
    try:
        report = calculate(demo() if args.demo else load_data(args.input))
    except (ValueError, DecimalException, OSError, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, default=display, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and report["blocked"] else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
