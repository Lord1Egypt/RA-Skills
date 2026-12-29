#!/usr/bin/env python3
"""保险经验费率与信度加权。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "保险经验费率与信度加权"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作辅助测算，不构成最终审计或承保定价结论。"
ZERO = D("0")
ONE = D("1")
NUMBER = re.compile(r"-?(?:0|[1-9][0-9]{0,29})(?:\.[0-9]{1,18})?")
LABELS = {"BELOW": "低于", "EQUAL": "等于", "ABOVE": "高于"}


def token(raw):
    if "e" in raw or "E" in raw or not NUMBER.fullmatch(raw):
        raise ValueError("仅接受普通十进制数，整数最多 30 位，小数最多 18 位")
    return D(raw)


def number(obj, key):
    value = obj[key]
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 必须为十进制数")
    if isinstance(value, D):
        if not value.is_finite() or not -18 <= value.as_tuple().exponent <= 0 or value.adjusted() >= 30:
            raise ValueError(f"{key} 数值无效")
        n = value
    else:
        n = token(str(value))
    if n < ZERO or (key in ("e", "trend_factor") and not n) or (key == "x" and n >= ONE):
        raise ValueError(f"{key} 超出允许范围")
    return n or ZERO


def fields(obj, keys):
    if not isinstance(obj, dict) or obj.keys() != set(keys.split()):
        raise ValueError(f"字段必须且仅包含 {keys}")


def trended_total(rows):
    if not isinstance(rows, list):
        raise ValueError("losses 必须为数组")
    seen = set()
    total = ZERO
    for index, row in enumerate(rows):
        fields(row, "id amount trend_factor")
        key = row["id"]
        if (not isinstance(key, str) or not key or key != key.strip()
                or re.search(r"[\x00-\x1f\x7f-\x9f\u2028\u2029\ud800-\udfff]", key)):
            raise ValueError(f"losses[{index}] 的 id 无效")
        if key in seen:
            raise ValueError(f"losses[{index}] 的 id 重复")
        seen.add(key)
        total += number(row, "amount") * number(row, "trend_factor")
    return total


def display(n):
    rounded = n.quantize(D("0.000000000000000001"), rounding=ROUND_HALF_UP)
    return format(rounded, "f").rstrip("0").rstrip(".") if rounded else "0"


def calculate(data):
    fields(data, "e losses M K quoted_rate x")
    with localcontext() as ctx:
        # 三数乘积最多 144 位，另留汇总和除法舍入保护位。
        ctx.prec = 256
        ctx.rounding = ROUND_HALF_UP
        e, manual, k, quote, x = (number(data, key) for key in ("e", "M", "K", "quoted_rate", "x"))
        total = trended_total(data["losses"])
        weight = e + k
        # 消去 Z*C 中的 e，以正分母交叉相乘，避免循环小数影响比较。
        numerator = total + k * manual
        denominator = weight * (ONE - x)
        difference = quote * denominator - numerator
        comparison = "BELOW" if difference < ZERO else "ABOVE" if difference > ZERO else "EQUAL"
        return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE,
                    e=display(e), M=display(manual), K=display(k), x=display(x),
                    loss_count=len(data["losses"]), trended_losses=display(total),
                    observed_cost=display(total / e), credibility=display(e / weight),
                    blended_pure_premium=display(numerator / weight),
                    indicated_gross_rate=display(numerator / denominator),
                    quoted_rate=display(quote), quote_gap=display(difference / denominator),
                    comparison=comparison, level="CRITICAL" if difference < ZERO else "OK")


def render_markdown(r):
    return "\n".join([
        f"# {TITLE}", "", NOTICE, "",
        f"**{r['level']}** 报价 {r['quoted_rate']} {LABELS[r['comparison']]}指示毛费率 "
        f"{r['indicated_gross_rate']}，差额（报价减指示值）为 {r['quote_gap']}。", "",
        f"参数与低报价预警规则为{POLICY}。按未舍入值比较，展示最多保留 18 位小数。", "",
        "## 测算明细", "", "|指标|数值|", "|---|---:|",
        f"|暴露年数 e|{r['e']}|", f"|损失笔数|{r['loss_count']}|",
        f"|趋势调整后损失合计|{r['trended_losses']}|", f"|观察成本 C|{r['observed_cost']}|",
        f"|手册纯保费 M|{r['M']}|", f"|信度常数 K|{r['K']}|",
        f"|信度 Z|{r['credibility']}|", f"|加权纯保费|{r['blended_pure_premium']}|",
        f"|费用占比 x|{r['x']}|",
    ])


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 含重复字段")
    return obj


def demo():
    return dict(e=100, K=50, M=80, x="0.2", quoted_rate=110,
                losses=[dict(id="A", amount=6000, trend_factor="1.1"),
                        dict(id="B", amount=4000, trend_factor="0.95")])


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="低报价时返回 2")
    args = parser.parse_args(argv)
    try:
        data = demo() if args.demo else json.loads(
            args.input.read_text(encoding="utf-8-sig"), parse_float=token,
            parse_int=token, parse_constant=token, object_pairs_hook=unique_object)
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and report["level"] == "CRITICAL" else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
