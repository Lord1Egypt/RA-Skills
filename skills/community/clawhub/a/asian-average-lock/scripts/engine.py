#!/usr/bin/env python3
"""算术均价看涨期权的条件支付区间。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "算术均价期权锁定区间"
ZERO = D("0")
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅为辅助测算工具，不构成最终审计结论或投资建议。锁定结论仅在输入边界成立时有效。"


def number(value, key="数值"):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 必须是普通十进制数")
    if isinstance(value, D):
        if not value.is_finite() or value.adjusted() >= 30 or value.as_tuple().exponent < -18:
            raise ValueError(f"{key} 超出数值范围")
        raw = format(value, "f")
    else:
        raw = str(value)
    if not re.fullmatch(r"-?[0-9]{1,30}(?:\.[0-9]{1,18})?", raw):
        raise ValueError(f"{key} 格式无效，限整数部分30位、小数部分18位")
    n = D(raw)
    if n < ZERO or (key in ("weight", "units") and not n):
        raise ValueError(f"{key} 取值无效，权重和份数须为正，其余数值须非负")
    return n or ZERO


def token(raw):
    if "e" in raw or "E" in raw:
        raise ValueError("不接受科学计数法")
    return number(raw)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 含重复字段")
    return obj


def parse_json(raw):
    return json.loads(raw, parse_int=token, parse_float=token, parse_constant=token,
                      object_pairs_hook=unique_object)


def fields(obj, required):
    if not isinstance(obj, dict) or obj.keys() != set(required.split()):
        raise ValueError(f"对象必须且只能包含 {required}")


def plain(n):
    raw = format(n, "f")
    return raw.rstrip("0").rstrip(".") if "." in raw else raw


def rounded(n):
    return plain(n.quantize(D("0.01"), rounding=ROUND_HALF_UP) or ZERO)


def calculate(data):
    fields(data, "fixed remaining strike units")
    fixed, remaining = data["fixed"], data["remaining"]
    if not isinstance(fixed, list) or not isinstance(remaining, list):
        raise ValueError("fixed 和 remaining 必须为数组")
    if not 1 <= len(fixed) + len(remaining) <= 10000:
        raise ValueError("定价记录合计须为 1 至 10000 条")

    with localcontext() as ctx:
        # 三个至多48位的因子相乘并累加，保留充足的除法保护位。
        ctx.prec = 200
        ctx.rounding = ROUND_HALF_UP
        strike = number(data["strike"], "strike")
        units = number(data["units"], "units")
        contribution = low = high = total = ZERO
        seen = set()
        for group, rows, keys in (("fixed", fixed, "id price weight"),
                                  ("remaining", remaining, "id lower upper weight")):
            for index, row in enumerate(rows):
                fields(row, keys)
                name = row["id"]
                if (not isinstance(name, str) or not name or name != name.strip()
                        or any(ord(c) < 32 or 0x7f <= ord(c) <= 0x9f
                               or c in "\u2028\u2029" or 0xd800 <= ord(c) <= 0xdfff
                               for c in name)):
                    raise ValueError(f"{group}[{index}] 的 id 无效")
                if name in seen:
                    raise ValueError(f"{group}[{index}] 的 id 重复")
                seen.add(name)
                weight = number(row["weight"], "weight")
                total += weight
                if group == "fixed":
                    contribution += weight * number(row["price"], "price")
                else:
                    lower = number(row["lower"], "lower")
                    upper = number(row["upper"], "upper")
                    if lower > upper:
                        raise ValueError(f"remaining[{index}] 下界超过上界")
                    low += weight * lower
                    high += weight * upper

        # 用分子比较，避免均价舍入改变行权判断。
        floor, ceiling = contribution + low, contribution + high
        threshold = strike * total

        def endpoint(numerator):
            excess = max(ZERO, numerator - threshold)
            return dict(average=rounded(numerator / total),
                        intrinsic=rounded(excess / total),
                        payoff=rounded(excess * units / total))

        if floor > threshold:
            status, level, message = "GUARANTEED_POSITIVE", "OK", "最低均价高于行权价，锁定正支付。"
        elif ceiling <= threshold:
            status, level, message = "GUARANTEED_ZERO", "CRITICAL", "最高均价未超过行权价，支付恒为零。"
        else:
            status, level, message = "CONDITIONAL", "WARNING", "可能获得正支付，但最低支付为零。"
        return dict(skill_id="475_asian_average_lock", policy=POLICY, disclaimer=NOTICE,
                    strike=plain(strike), units=plain(units), total_weight=plain(total),
                    fixed_contribution=plain(contribution), lower=endpoint(floor),
                    upper=endpoint(ceiling), status=status, level=level, message=message)


def build_demo_data():
    return dict(fixed=[dict(id="F1", price="98.5", weight=2),
                       dict(id="F2", price=101, weight=1)],
                remaining=[dict(id="R1", lower=94, upper=102, weight=1)],
                strike=100, units=500)


def render_markdown(r):
    lines = [f"# {TITLE}", "", f"参数与分级均为{r['policy']}。{r['disclaimer']}", "",
             f"**{r['level']}** · {r['status']}　{r['message']}", "",
             f"行权价 {r['strike']}，份数 {r['units']}，总权重 {r['total_weight']}，"
             f"已定价加权和 {r['fixed_contribution']}。", "",
             "|剩余定价情景|算术均价|每份内在价值|总支付|", "|---|---:|---:|---:|"]
    for label, key in (("全部取下界", "lower"), ("全部取上界", "upper")):
        end = r[key]
        lines.append(f"|{label}|{end['average']}|{end['intrinsic']}|{end['payoff']}|")
    lines += ["", "端点数值各自四舍五入至两位小数，分级依据未舍入值。"]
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
    parser.add_argument("--strict-exit", action="store_true", help="CRITICAL 时返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else parse_json(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and report["level"] == "CRITICAL" else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
