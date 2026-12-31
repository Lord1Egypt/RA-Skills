#!/usr/bin/env python3
"""再保浮动手续费追补核算。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "再保浮动手续费追补核算"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作辅助核算，不构成最终审计意见或付款指令。"
CENT = D("0.01")
RATE_UNIT = D("0.000000000001")
PAYERS = {"reinsurer": "再保接受人", "cedent": "分出人", "none": "无需支付"}
METHODS = {"below": "下端钳制", "above": "上端钳制", "exact": "命中节点",
           "linear": "线性插值"}


def token(raw):
    if "e" in raw or "E" in raw or not re.fullmatch(r"-?[0-9]{1,24}(?:\.[0-9]{1,12})?", raw):
        raise ValueError("须用普通十进制，整数最多 24 位，小数最多 12 位")
    return D(raw)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def parse_json(raw):
    return json.loads(raw, parse_float=token, parse_int=token, parse_constant=token,
                      object_pairs_hook=unique_object)


def number(value, key, cash=False):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 必须为十进制数")
    if isinstance(value, D):
        n = value
    else:
        n = token(str(value))
    if (not n.is_finite() or n < D(0) or n.adjusted() >= 24
            or not (-2 if cash else -12) <= n.as_tuple().exponent <= 0):
        raise ValueError(f"{key} 须非负，整数最多 24 位，金额最多 2 位小数，比例最多 12 位小数")
    return n if n else D(0)


def fields(obj, required, optional=()):
    if not isinstance(obj, dict) or not required <= obj.keys() <= required.union(optional):
        raise ValueError("字段缺失或多余，必填 " + "、".join(sorted(required)))


def read_knots(rows):
    if not isinstance(rows, list) or len(rows) < 2:
        raise ValueError("knots 至少需要两个节点")
    knots = []
    for row in rows:
        fields(row, {"loss_ratio", "commission_rate"})
        x = number(row["loss_ratio"], "loss_ratio")
        y = number(row["commission_rate"], "commission_rate")
        if y > D(1):
            raise ValueError("手续费率不得超过 1")
        if knots and (x <= knots[-1][0] or y > knots[-1][1]):
            raise ValueError("节点赔付率必须严格递增，手续费率不得递增")
        knots.append((x, y))
    return knots


def interpolate(loss, premium, knots):
    # 在损失金额轴上比较，避免循环小数或展示精度改变所属区间。
    for i, (x, y) in enumerate(knots):
        right = premium * x
        if loss == right:
            return "exact", y, premium * y
        if loss < right:
            if i == 0:
                return "below", y, premium * y
            x0, y0 = knots[i - 1]
            left = premium * x0
            weighted = y0 * (right - loss) + y * (loss - left)
            # 同一插值分子分别求费率与保费乘费率，金额只在最后一步做除法。
            return "linear", weighted / (right - left), weighted / (x - x0)
    rate = knots[-1][1]
    return "above", rate, premium * rate


def money(n):
    return format(n.quantize(CENT, rounding=ROUND_HALF_UP), "f")


def ratio(n):
    return format(n.quantize(RATE_UNIT, rounding=ROUND_HALF_UP), "f").rstrip("0").rstrip(".")


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 120
        ctx.rounding = ROUND_HALF_UP
        return settle(data)


def settle(data):
    fields(data, {"ceded_premium", "incurred_losses", "provisional_commission", "knots"},
           {"stated_final_commission"})
    premium = number(data["ceded_premium"], "ceded_premium", True)
    loss = number(data["incurred_losses"], "incurred_losses", True)
    paid = number(data["provisional_commission"], "provisional_commission", True)
    if not premium:
        raise ValueError("分出保费必须大于零")
    knots = read_knots(data["knots"])
    loss_ratio = loss / premium
    method, rate, raw = interpolate(loss, premium, knots)
    final = raw.quantize(CENT, rounding=ROUND_HALF_UP)
    delta = final - paid
    payer = "reinsurer" if delta > 0 else "cedent" if delta < 0 else "none"
    stated = None
    alerts = []
    if "stated_final_commission" in data:
        stated = money(number(data["stated_final_commission"], "stated_final_commission", True))
        if stated != money(final):
            alerts.append(dict(level="CRITICAL", code="COMMISSION_CONFLICT",
                               message="申报手续费与核算终值不符，请复核。"))
    return dict(policy=POLICY, disclaimer=NOTICE, ceded_premium=money(premium),
                incurred_losses=money(loss), provisional_commission=money(paid),
                loss_ratio=ratio(loss_ratio), method=method, final_rate=ratio(rate),
                final_commission=money(final), stated_final_commission=stated,
                adjustment=money(delta), payer=payer, amount=money(abs(delta)), alerts=alerts)


def build_demo_data():
    return dict(ceded_premium=800000, incurred_losses=520000, provisional_commission=200000,
                stated_final_commission=225000,
                knots=[dict(loss_ratio="0.5", commission_rate="0.34"),
                       dict(loss_ratio="0.8", commission_rate="0.22")])


def render_markdown(r):
    lines = [f"# {TITLE}", "", f"节点与限值均为{r['policy']}。{r['disclaimer']}", "",
             f"**付款方** {PAYERS[r['payer']]}　**追补或退回金额** {r['amount']} 元", "",
             "## 核算明细", "", "|项目|结果|", "|---|---:|",
             f"|分出保费（元）|{r['ceded_premium']}|", f"|已发生赔款（元）|{r['incurred_losses']}|",
             f"|赔付率（小数）|{r['loss_ratio']}|", f"|取值方式|{METHODS[r['method']]}|",
             f"|最终手续费率（小数）|{r['final_rate']}|", f"|最终手续费（元）|{r['final_commission']}|",
             f"|预付手续费（元）|{r['provisional_commission']}|", f"|差额（元）|{r['adjustment']}|",
             f"|申报手续费（元）|{r['stated_final_commission'] or '未提供'}|", "", "## 复核提示", ""]
    lines.extend(f"- **{a['level']}** {a['code']}　{a['message']}" for a in r["alerts"])
    if not r["alerts"]:
        lines.append("无预警。")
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
    parser.add_argument("--strict-exit", action="store_true", help="存在严重冲突时返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else parse_json(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError, OverflowError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
