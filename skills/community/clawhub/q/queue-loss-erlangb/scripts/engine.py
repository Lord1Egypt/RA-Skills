#!/usr/bin/env python3
"""无等待线路阻塞容量测算。"""

import argparse
import json
import re
import sys
from decimal import Context, Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "无等待线路阻塞容量测算"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作容量规划辅助工具，不作为最终审计结论或服务承诺。"
FIELDS = {"id", "arrival_rate", "mean_hold", "blocking_target", "trunk_cap"}
MAX_CAP = 4096
ONE = D(1)
ZERO = D(0)


def decimal_token(raw):
    if "e" in raw or "E" in raw or not re.fullmatch(r"-?[0-9]{1,12}(?:\.[0-9]{1,12})?", raw):
        raise ValueError("须为普通十进制数，整数和小数部分各最多 12 位")
    return D(raw)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def parse_json(raw):
    return json.loads(raw, parse_int=decimal_token, parse_float=decimal_token,
                      parse_constant=decimal_token, object_pairs_hook=unique_object)


def number(value, key):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 须为十进制数")
    if isinstance(value, D):
        if (not value.is_finite() or value.adjusted() >= 12
                or not -12 <= value.as_tuple().exponent <= 0):
            raise ValueError(f"{key} 精度或范围无效")
        n = value
    else:
        n = decimal_token(str(value))
    if n < ZERO:
        raise ValueError(f"{key} 不得为负")
    return n or ZERO


def plain(n):
    s = format(n, "f")
    return s.rstrip("0").rstrip(".") if "." in s else s


def rounded_ratio(num, den):
    # Exact half-up rounding, including ties, without intermediate division rounding.
    # For nonnegative values only the first discarded digit is needed.
    digits = num.scaleb(13) // den
    return plain(digits.scaleb(-13).quantize(D("0.000000000001"), rounding=ROUND_HALF_UP))


def solve(row):
    rate = number(row["arrival_rate"], "arrival_rate")
    hold = number(row["mean_hold"], "mean_hold")
    target = number(row["blocking_target"], "blocking_target")
    cap = number(row["trunk_cap"], "trunk_cap")
    if target > ONE:
        raise ValueError("blocking_target 须在 [0,1] 内")
    if not ONE <= cap <= MAX_CAP or cap != cap.to_integral_value():
        raise ValueError(f"trunk_cap 须为 1 至 {MAX_CAP} 的整数")

    traffic = rate * hold
    # A = p/q. Keep B as an exact ratio so even a repeating decimal cannot
    # change the first passing count. B(0) = 1 is only the initial state.
    q = ONE.scaleb(max(0, -traffic.normalize().as_tuple().exponent))
    p = (traffic * q).to_integral_exact()
    num = den = ONE
    required = None
    for k in range(1, int(cap) + 1):
        num *= p
        den = D(k) * q * den + num
        if num <= target * den:
            required = k
            break

    return dict(id=row["id"], arrival_rate=plain(rate), mean_hold=plain(hold),
                blocking_target=plain(target), trunk_cap=int(cap), traffic=plain(traffic),
                required_trunks=required, evaluated_trunks=k,
                blocking_probability=rounded_ratio(num, den),
                lost_arrivals=rounded_ratio(rate * num, den),
                status="PASS" if required is not None else "CRITICAL")


def calculate(data):
    if not isinstance(data, dict) or data.keys() != {"scenarios"}:
        raise ValueError("根对象仅允许 scenarios")
    rows = data["scenarios"]
    if not isinstance(rows, list) or not 1 <= len(rows) <= 32:
        raise ValueError("scenarios 须为 1 至 32 条记录")
    seen = set()
    results = []
    # p < 10^48 and k*q < 10^28. Each recurrence adds at most 49
    # digits. Reserve extra digits for the target, rate and output scale.
    with localcontext(Context(prec=49 * MAX_CAP + 100, rounding=ROUND_HALF_UP)):
        for i, row in enumerate(rows, 1):
            if not isinstance(row, dict) or row.keys() != FIELDS:
                raise ValueError(f"场景 {i} 字段缺失或多余")
            key = row["id"]
            if not isinstance(key, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,48}", key):
                raise ValueError(f"场景 {i} 的 id 无效")
            if key in seen:
                raise ValueError(f"场景 {i} 的 id 重复")
            seen.add(key)
            try:
                results.append(solve(row))
            except ValueError as exc:
                raise ValueError(f"场景 {i} 的 {exc}") from exc
    return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, results=results)


def build_demo_data():
    return {"scenarios": [
        dict(id="base", arrival_rate=12, mean_hold="0.25", blocking_target="0.02", trunk_cap=12),
        dict(id="peak", arrival_rate=24, mean_hold="0.25", blocking_target="0.02", trunk_cap=8)
    ]}


def render_markdown(report):
    lines = [f"# {report['title']}", "", report["disclaimer"], "",
             f"阻塞目标与线路上限均为{report['policy']}。", "",
             "|场景|到达率|平均占用时长|话务量|阻塞目标|上限|最少线路|测算线路|阻塞率|单位时间损失到达量|状态|",
             "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|"]
    for r in report["results"]:
        need = r["required_trunks"] or "上限内不可达"
        lines.append(f"|`{r['id']}`|{r['arrival_rate']}|{r['mean_hold']}|{r['traffic']}|"
                     f"{r['blocking_target']}|{r['trunk_cap']}|{need}|{r['evaluated_trunks']}|"
                     f"{r['blocking_probability']}|{r['lost_arrivals']}|{r['status']}|")
    lines.extend(["", "不可达时按线路上限报告损失。判定使用未舍入值，显示为 0 可能源于舍入。"])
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
    parser.add_argument("--strict-exit", action="store_true", help="不可达时返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else parse_json(
            args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (OSError, ValueError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(render_markdown(report) if args.format == "md" else
          json.dumps(report, ensure_ascii=False, indent=2))
    return 2 if args.strict_exit and any(
        r["status"] == "CRITICAL" for r in report["results"]) else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
