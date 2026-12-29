#!/usr/bin/env python3
"""有限批抽样验收风险反算。"""
import argparse
import json
import re
import sys
from decimal import MAX_EMAX, MIN_EMIN, Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "有限批抽样验收风险反算"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作抽样方案辅助测算，不构成最终验收或审计结论。"
REQUIRED = {"N", "good", "bad", "producer_cap", "buyer_cap"}
ONE = D(1)
DEFAULT_MAX_STEPS = 10_000


class StepLimitError(ValueError):
    """计算预算不足，无法给出完整报告。"""


def plain(token):
    if "e" in token.lower() or not re.fullmatch(r"-?[0-9]+(?:\.[0-9]+)?", token):
        raise ValueError("仅接受普通十进制数")
    value = D(token)
    return value if value else D(0)


def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def parse_json(raw):
    return json.loads(raw, parse_int=plain, parse_float=plain,
                      parse_constant=plain, object_pairs_hook=unique)


def validate(data):
    if not isinstance(data, dict) or not REQUIRED <= data.keys() <= REQUIRED | {"max_n", "n", "c"}:
        raise ValueError("必填 N、good、bad、producer_cap、buyer_cap，仅可另填 max_n、n、c")
    if ("n" in data) != ("c" in data):
        raise ValueError("n 和 c 须同时提供")
    values = {}
    for key, raw in data.items():
        if isinstance(raw, bool) or not isinstance(raw, (int, str, D)):
            raise ValueError(f"{key} 必须为数值或十进制字符串")
        value = plain(raw) if isinstance(raw, str) else D(raw)
        if not value.is_finite() or value < 0:
            raise ValueError(f"{key} 必须为非负有限数")
        if key.endswith("_cap"):
            if value > 1:
                raise ValueError(f"{key} 须在 [0,1]")
        elif value != value.to_integral_value():
            raise ValueError(f"{key} 须为整数")
        else:
            value = value.to_integral_value()
        values[key] = value if value else D(0)
    size = values["N"]
    values.setdefault("max_n", size)
    if not 0 <= values["good"] < values["bad"] <= size:
        raise ValueError("须满足 0 ≤ good < bad ≤ N")
    if not 1 <= values["max_n"] <= size:
        raise ValueError("须满足 1 ≤ max_n ≤ N")
    if "n" in values and not (1 <= values["n"] <= size and 0 <= values["c"] <= values["n"]):
        raise ValueError("须满足 1 ≤ n ≤ N 且 0 ≤ c ≤ n")
    return values


def advance(size, defects, n, c, accepted, edge, raise_cutoff):
    """从 (n,c) 递推到下一行。edge 为恰含 c 个缺陷的组合数。"""
    # 每个新样本可删去 n+1 种元素。固定 c 时扣除跨过界限的扩展。
    cumulative = (accepted * (size - n) - edge * (defects - c)) / (n + 1)
    if raise_cutoff:
        # 新边界项 C(D,c+1) C(N-D,n-c)
        weight = edge * (defects - c) / (c + 1)
        return cumulative + weight, weight
    weight = edge * (size - defects - n + c) / (n + 1 - c)
    return cumulative, weight


def probability(count, total):
    # 直接对精确计数之比舍入，额外精度足以区分半单位两侧。
    rounded = (count / total).quantize(D("0.000000000001"), rounding=ROUND_HALF_UP)
    return format(rounded, "f") if rounded else "0.000000000000"


def solve(p, candidate=False, *, max_steps=DEFAULT_MAX_STEPS):
    size, good, bad = p["N"], p["good"], p["bad"]
    limit = p["n"] if candidate else p["max_n"]
    producer, buyer = p["producer_cap"], p["buyer_cap"]
    scale = max(0, -producer.as_tuple().exponent, -buyer.as_tuple().exponent)
    n = c = D(0)
    total = ONE
    g = b = (ONE, ONE)
    with localcontext() as ctx:
        ctx.rounding = ROUND_HALF_UP
        ctx.Emax, ctx.Emin = MAX_EMAX, MIN_EMIN
        # 双零风险要求好批最大缺陷数严格小于坏批最小缺陷数。
        if not candidate and producer == buyer == 0:
            ctx.prec = max(34, size.adjusted() + 3)
            first = size - bad + good + 1
            if first <= limit:
                return dict(n=int(first), c=int(good), producer_risk=probability(D(0), ONE),
                            buyer_risk=probability(D(0), ONE), producer_ok=True, buyer_ok=True)
        while n < limit:
            # 只限制实际递推，不能把未完成的搜索误报为无解。
            if n >= max_steps:
                raise StepLimitError("递推步数超出预算，请调整 --max-steps")
            # 覆盖组合数乘批量、与原始上限交叉相乘及报告舍入的有效位。
            ctx.prec = max(34, total.adjusted() + 2 * size.adjusted() + scale + 24)
            total = total * (size - n) / (n + 1)
            increase = candidate and c < p["c"]
            next_g = advance(size, good, n, c, *g, increase)
            # 加抽一件至多新增一个缺陷，满足生产方的最小 c 只会不变或加一。
            if not candidate and total - next_g[0] > producer * total:
                increase = True
                next_g = advance(size, good, n, c, *g, True)
            b = advance(size, bad, n, c, *b, increase)
            g = next_g
            n += 1
            if increase:
                c += 1
            # 更大的 c 只会增大买方风险。
            if not candidate and b[0] <= buyer * total:
                break
        reject, accept = total - g[0], b[0]
        return dict(n=int(n), c=int(c), producer_risk=probability(reject, total),
                    buyer_risk=probability(accept, total),
                    producer_ok=reject <= producer * total, buyer_ok=accept <= buyer * total)


def calculate(data, *, max_steps=DEFAULT_MAX_STEPS):
    p = validate(data)
    if "n" in p and p["n"] > max_steps:
        raise StepLimitError("送检方案复核需要 n 步递推，请调高 --max-steps")
    last = solve(p, max_steps=max_steps)
    plan = last if last["producer_ok"] and last["buyer_ok"] else None
    candidate = solve(p, True, max_steps=max_steps) if "n" in p else None
    alerts = []
    if not plan:
        alerts.append(dict(level="CRITICAL", code="NO_PLAN", message="抽样上限内无双风险达标方案。"))
    if candidate:
        for key, label in (("producer", "生产方拒收"), ("buyer", "买方接收")):
            if not candidate[key + "_ok"]:
                alerts.append(dict(level="CRITICAL", code=key.upper() + "_RISK",
                                   message=f"送检方案的{label}风险超限。"))
    params = {k: format(v, "f") if k.endswith("_cap") else int(v) for k, v in sorted(p.items())}
    return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, parameters=params,
                plan=plan, last_checked=None if plan else last, candidate=candidate, alerts=alerts)


def count_text(value):
    # Decimal 定点输出不依赖解释器的 int 转字符串位数限制。
    return format(D(value), "f")


def render_json(value, depth=0):
    """计数保留为 JSON 整数，其余标量和键由标准库编码。"""
    if type(value) is int:
        return count_text(value)
    if not isinstance(value, (dict, list)) or not value:
        return json.dumps(value, ensure_ascii=False)
    if isinstance(value, dict):
        left, right = "{", "}"
        items = (json.dumps(key, ensure_ascii=False) + ": " + render_json(item, depth + 1)
                 for key, item in value.items())
    else:
        left, right = "[", "]"
        items = (render_json(item, depth + 1) for item in value)
    indent = "\n" + "  " * depth
    child = indent + "  "
    return left + child + ("," + child).join(items) + indent + right


def render_markdown(report):
    p = report["parameters"]
    size, good, bad, limit = (count_text(p[k]) for k in ("N", "good", "bad", "max_n"))
    lines = [f"# {TITLE}", "", POLICY, "", NOTICE, "", "## 抽样条件", "",
             f"批量 {size}，好批缺陷数 {good}，坏批缺陷数 {bad}，最多抽取 {limit} 件。",
             f"生产方风险上限 {p['producer_cap']}，买方风险上限 {p['buyer_cap']}。", "",
             "## 测算结果", "", "样本缺陷数不超过 c 时接收。风险显示至小数点后 12 位，按精确值判定。", "",
             "|方案|n|c|好批拒收风险|坏批接收风险|", "|---|---:|---:|---:|---:|"]
    for key, label in (("plan", "首个可行"), ("last_checked", "末次检查"), ("candidate", "送检")):
        row = report[key]
        if row:
            risks = [row[k + "_risk"] + (" 达标" if row[k + "_ok"] else " 超限")
                     for k in ("producer", "buyer")]
            lines.append(f"|{label}|{count_text(row['n'])}|{count_text(row['c'])}|{risks[0]}|{risks[1]}|")
    lines.extend(["", "## 风险提示", ""])
    lines.extend(f"- **{a['level']}** {a['code']} {a['message']}" for a in report["alerts"])
    if not report["alerts"]:
        lines.append("无超限提示。")
    return "\n".join(lines)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, "[ERROR] 参数无效，请用 --help 查看用法。\n")


def step_budget(token):
    if not re.fullmatch(r"[0-9]+", token) or D(token) < 1:
        raise ValueError("递推步数须为正整数")
    return D(token)


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="json")
    parser.add_argument("--max-steps", type=step_budget, default=DEFAULT_MAX_STEPS,
                        help="搜索、复核各自的递推步数上限（默认 %(default)s）")
    parser.add_argument("--strict-exit", action="store_true", help="出现严重风险时返回 2")
    args = parser.parse_args(argv)
    try:
        data = (dict(N=100, good=2, bad=12, producer_cap="0.05", buyer_cap="0.10",
                     max_n=10, n=50, c=2) if args.demo else
                parse_json(args.input.read_text(encoding="utf-8-sig")))
        report = calculate(data, max_steps=args.max_steps)
        output = render_json(report) if args.format == "json" else render_markdown(report)
    except (OSError, UnicodeError, RecursionError, DecimalException, OverflowError):
        print("[ERROR] 无法读取输入或数值超出处理范围。", file=sys.stderr)
        return 1
    except StepLimitError as error:
        print(f"[ERROR] {error}", file=sys.stderr)
        return 1
    except ValueError as error:
        print(f"[ERROR] 输入无效，{error}", file=sys.stderr)
        return 1
    print(output)
    return 2 if args.strict_exit and report["alerts"] else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
