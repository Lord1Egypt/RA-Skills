#!/usr/bin/env python3
"""固定资产重估盈余转回核算。"""

import argparse
import json
import re
import sys
from decimal import Decimal, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "固定资产重估盈余转回核算"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作核算辅助工具，不构成最终审计结论或入账依据。"
ZERO = Decimal("0")
CENT = Decimal("0.01")
INPUTS = ("carrying_value", "appraisal", "existing_surplus", "unreversed_expense")
LABELS = dict(zip(INPUTS, ("账面价值", "评估值", "期初盈余", "期初未转回费用")))
LABELS.update(revaluation="重估差额", expense_recovery="费用转回", surplus_added="新增盈余",
              surplus_used="冲减盈余", expense_added="新增费用",
              closing_surplus="期末盈余", closing_unreversed_expense="期末未转回费用")


def decimal_token(token):
    if "e" in token or "E" in token or not re.fullmatch(r"-?[0-9]{1,40}(?:\.[0-9]{1,20})?", token):
        raise ValueError("金额须为普通十进制数，整数最多40位，小数最多20位")
    return Decimal(token)


def amount(value, key):
    if isinstance(value, bool) or not isinstance(value, (str, int, Decimal)):
        raise ValueError(f"{key} 须为十进制金额")
    if isinstance(value, Decimal):
        if not value.is_finite() or value.adjusted() >= 40 or value.as_tuple().exponent < -20:
            raise ValueError(f"{key} 金额超出范围")
        number = value
    else:
        number = decimal_token(str(value))
    if number < ZERO:
        raise ValueError(f"{key} 不得为负")
    return number or ZERO


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def loads(raw):
    return json.loads(raw, parse_int=decimal_token, parse_float=decimal_token,
                      parse_constant=decimal_token, object_pairs_hook=unique_object)


def post(carrying, appraisal, surplus, expense):
    delta = appraisal - carrying
    gain, loss = max(delta, ZERO), max(-delta, ZERO)
    recovery, used = min(gain, expense), min(loss, surplus)
    added, charge = gain - recovery, loss - used
    closing_s = surplus - used + added
    closing_e = expense - recovery + charge
    if (min(closing_s, closing_e) != ZERO or
            delta != (closing_s - surplus) - (closing_e - expense)):
        raise ValueError("期末余额勾稽失败")
    return dict(carrying_value=carrying, appraisal=appraisal, existing_surplus=surplus,
                unreversed_expense=expense, revaluation=delta, expense_recovery=recovery,
                surplus_added=added, surplus_used=used, expense_added=charge,
                closing_surplus=closing_s, closing_unreversed_expense=closing_e)


def display(values):
    result = {}
    for key, value in values.items():
        rounded = value.quantize(CENT, rounding=ROUND_HALF_UP)
        result[key] = format(rounded if rounded else rounded.copy_abs(), "f")
    return result


def calculate(data):
    if not isinstance(data, dict) or set(data) != {"assets"}:
        raise ValueError("根对象仅允许 assets")
    assets = data["assets"]
    if not isinstance(assets, list) or not assets:
        raise ValueError("assets 须为非空数组")
    seen, rows, alerts = set(), [], []
    totals = dict.fromkeys(LABELS, ZERO)
    with localcontext() as ctx:
        # 40 integer digits + 20 fractional digits + carry and batch growth.
        ctx.prec = 64 + len(str(len(assets)))
        ctx.rounding = ROUND_HALF_UP
        for index, asset in enumerate(assets, 1):
            if not isinstance(asset, dict) or set(asset) != {"asset_id", *INPUTS}:
                raise ValueError(f"第{index}项字段缺失或多余")
            key = asset["asset_id"]
            if not isinstance(key, str) or not re.fullmatch(r"[\w.-]{1,80}", key):
                raise ValueError(f"第{index}项资产编号无效")
            if key in seen:
                raise ValueError(f"第{index}项资产编号重复")
            seen.add(key)
            values = [amount(asset[k], k) for k in INPUTS]
            if values[2] and values[3]:
                alerts.append(dict(asset_id=key, level="CRITICAL", code="POOL_CONFLICT",
                                   message="期初盈余与未转回费用同时为正，该资产已排除。"))
                continue
            result = post(*values)
            rows.append(dict(asset_id=key, **display(result)))
            for field, value in result.items():
                totals[field] += value
        return dict(policy=POLICY, disclaimer=NOTICE, assets=rows, alerts=alerts,
                    totals=display(totals) if rows else None)


def demo():
    return {"assets": [
        dict(asset_id=key, carrying_value=c, appraisal=a, existing_surplus=s, unreversed_expense=e)
        for key, c, a, s, e in [("设备-A", 80000, 92000, 0, 5000),
                               ("设备-B", 60000, 51000, 4000, 0),
                               ("设备-C", 30000, 32000, 1000, 500)]]}


def render_markdown(report):
    lines = [f"# {TITLE}", "", report["disclaimer"], "", f"政策参数为{report['policy']}。",
             "", "## 冲突检查", ""]
    for alert in report["alerts"]:
        lines.append(f"- **{alert['level']}** {alert['code']} `{alert['asset_id']}` {alert['message']}")
    if not report["alerts"]:
        lines.append("未发现冲突。")
    if report["totals"] is None:
        return "\n".join(lines + ["", "无可核算资产。"])
    lines += ["", "## 核算明细（元）", "", "仅汇总通过检查的资产。各项按原值计算后独立舍入，显示值可能有尾差。"]
    fields = list(LABELS)
    for group in (fields[:5], fields[5:]):
        lines += ["", "|资产|" + "|".join(LABELS[k] for k in group) + "|",
                  "|---|" + "---:|" * len(group)]
        for row in report["assets"]:
            lines.append(f"|`{row['asset_id']}`|" + "|".join(row[k] for k in group) + "|")
        lines.append("|合计|" + "|".join(report["totals"][k] for k in group) + "|")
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
    parser.add_argument("--strict-exit", action="store_true", help="冲突时返回 2")
    args = parser.parse_args(argv)
    try:
        data = demo() if args.demo else loads(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and report["alerts"] else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
