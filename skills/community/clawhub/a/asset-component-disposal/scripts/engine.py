#!/usr/bin/env python3
"""固定资产部件替换终止确认。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "固定资产部件替换终止确认"
ZERO = D("0")
ONE = D("1")
CENT = D("0.01")
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作辅助测算，须人工复核，不构成最终审计结论。"


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def decimal_token(token):
    if "e" in token.lower() or not re.fullmatch(r"-?(?:0|[1-9][0-9]{0,23})(?:[.][0-9]{1,12})?", token):
        raise ValueError("须使用有限普通十进制数，整数最多24位，小数最多12位")
    return D(token)


def read_input(path):
    return json.loads(path.read_text(encoding="utf-8-sig"), object_pairs_hook=unique_object,
                      parse_int=decimal_token, parse_float=decimal_token, parse_constant=decimal_token)


def number(row, key):
    value = row[key]
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 须为数值或数字字符串")
    n = decimal_token(str(value)) if not isinstance(value, D) else value
    if not n.is_finite() or n < ZERO or n.adjusted() >= 24 or n.as_tuple().exponent < -12:
        raise ValueError(f"{key} 数值越界")
    if key.endswith("_months"):
        if n != n.to_integral_value() or n > D("999999999"):
            raise ValueError(f"{key} 须为不超过9位的非负整数")
        n = n.to_integral_value()
    elif n.as_tuple().exponent < -2:
        raise ValueError(f"{key} 金额最多两位小数")
    if key in ("cost", "useful_months") and not n:
        raise ValueError(f"{key} 须大于零")
    return n or ZERO


def fields(obj, names):
    if not isinstance(obj, dict) or set(obj) != set(names.split()):
        raise ValueError(f"对象字段必须恰为 {names}")


def records(data, group, names, seen):
    rows = data[group]
    if not isinstance(rows, list) or (group == "components" and not rows):
        raise ValueError(f"{group} 须为数组，原部件不能为空")
    for row in rows:
        fields(row, "id " + names)
        key = row["id"]
        if not isinstance(key, str) or not re.fullmatch(r"[A-Za-z0-9_一-鿿-]{1,64}", key):
            raise ValueError(f"{group} 编号无效")
        if key in seen:
            raise ValueError(f"{group} 编号重复 {key}")
        seen.add(key)
        yield key, {name: number(row, name) for name in names.split()}


def money(n):
    rounded = n.quantize(CENT, rounding=ROUND_HALF_UP)
    return rounded if rounded else D("0.00")


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 64
        ctx.rounding = ROUND_HALF_UP
        return _calculate(data)


def _calculate(data):
    fields(data, "components retirements replacements")
    ids = set()
    base = "cost residual useful_months"
    original = dict(records(data, "components", base + " elapsed_months", ids))
    additions = dict(records(data, "replacements", base, ids))
    retired = dict(records(data, "retirements", "proceeds", set()))
    alerts = []
    details = []
    totals = dict.fromkeys(("opening_carrying", "removed_carrying", "proceeds", "gain",
                            "added_cost", "closing_carrying", "monthly_before", "monthly_after"), ZERO)

    def alert(level, code, key, message):
        alerts.append(dict(level=level, code=code, id=key, message=message))

    for key in retired:
        if key not in original:
            alert("CRITICAL", "UNKNOWN_COMPONENT", key, "退役编号不在原部件清单，已排除该笔处置。")

    for key, item in (original | additions).items():
        cost, residual = item["cost"], item["residual"]
        life = item["useful_months"]
        elapsed = item.get("elapsed_months", ZERO)
        if residual > cost:
            alert("CRITICAL", "EXCESS_RESIDUAL", key, "残值超过成本，已排除该部件及关联处置。")
            continue
        if elapsed > life:
            alert("WARNING", "OVER_LIFE", key, "已用月数超过寿命，累计折旧已封顶。")
        used = min(elapsed, life)
        # 先乘后除，累计值分别舍入到分，最后一期自动结清。
        accumulated = money((cost - residual) * used / life)
        monthly = money((cost - residual) * min(used + ONE, life) / life) - accumulated
        carrying = cost - accumulated
        proceeds = gain = None
        if key in additions:
            action = "added"
            totals["added_cost"] += cost
        else:
            action = "kept"
            totals["opening_carrying"] += carrying
            totals["monthly_before"] += monthly
            if key in retired:
                action = "retired"
                proceeds = retired[key]["proceeds"]
                gain = proceeds - carrying
                totals["proceeds"] += proceeds
                totals["gain"] += gain
                totals["removed_carrying"] += carrying
        after = ZERO if action == "retired" else monthly
        totals["monthly_after"] += after
        totals["closing_carrying"] += ZERO if action == "retired" else carrying
        details.append(dict(id=key, action=action, cost=money(cost), residual=money(residual),
                            useful_months=int(life), elapsed_months=int(elapsed), used_months=int(used),
                            accumulated=accumulated, carrying=money(carrying),
                            proceeds=None if proceeds is None else money(proceeds),
                            gain=None if gain is None else money(gain), monthly_after=money(after)))

    return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE,
                partial=any(a["level"] == "CRITICAL" for a in alerts),
                alerts=alerts, details=details, totals={k: money(v) for k, v in totals.items()})


def build_demo_data():
    return dict(components=[
        dict(id="驱动-A", cost=12000, residual=600, useful_months=60, elapsed_months=36),
        dict(id="机架-B", cost=8000, residual=400, useful_months=96, elapsed_months=24),
        dict(id="底座-C", cost=1000, residual=50, useful_months=48, elapsed_months=50)],
        retirements=[dict(id="驱动-A", proceeds=4800), dict(id="待核-D", proceeds=200)],
        replacements=[dict(id="驱动-E", cost=15000, residual=600, useful_months=60)])


def render_markdown(report):
    t = report["totals"]
    lines = [f"# {TITLE}", "", f"金额单位为元。参数为{POLICY}。{NOTICE}", "", "## 复核提示", ""]
    for a in report["alerts"]:
        lines.append(f"- **{a['level']}** `{a['code']}` · `{a['id']}` {a['message']}")
    if not report["alerts"]:
        lines.append("无预警。")
    if report["partial"]:
        lines += ["", "**仅汇总有效记录，结果不完整。**"]
    lines += ["", "## 账面价值与下月折旧", "",
              f"- 替换前 {t['opening_carrying']} − 转出 {t['removed_carrying']} "
              f"+ 新增 {t['added_cost']} = 替换后 {t['closing_carrying']}",
              f"- 处置收入 {t['proceeds']}，处置损益 {t['gain']}（负数为损失）",
              f"- 下月折旧从 {t['monthly_before']} 调整为 {t['monthly_after']}", "",
              "## 部件明细", "",
              "|编号|处理|成本|残值|已用月/寿命|计提月|累计折旧|账面价值|收入|损益|调整后下月折旧|",
              "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    actions = {"kept": "保留", "retired": "转出", "added": "新增"}
    for row in report["details"]:
        cells = [f"`{row['id']}`", actions[row["action"]], row["cost"], row["residual"],
                 f"{row['elapsed_months']}/{row['useful_months']}", row["used_months"],
                 row["accumulated"], row["carrying"], row["proceeds"], row["gain"], row["monthly_after"]]
        lines.append("|" + "|".join("—" if v is None else str(v) for v in cells) + "|")
    return "\n".join(lines)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="运行脱敏示例")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="严重冲突返回 2")
    args = parser.parse_args(argv)
    try:
        report = calculate(build_demo_data() if args.demo else read_input(args.input))
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, default=str, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and report["partial"] else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
