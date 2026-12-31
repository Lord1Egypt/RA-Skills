"""返修循环良率与工位负荷。"""
import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext, Inexact
from pathlib import Path

TITLE = "返修循环良率与工位负荷"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅供辅助测算，不构成最终审计结论。"
ZERO, ONE = D("0"), D("1")
SCALE = D(10) ** 18
STEP = D("0.000001")


def number(value):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError("需要十进制数")
    token = format(value, "f") if isinstance(value, D) and value.is_finite() and (
        -18 <= value.as_tuple().exponent <= 0) else str(value)
    if "e" in token or "E" in token or not re.fullmatch(
            r"-?(?:0|[1-9][0-9]{0,29})(?:\.[0-9]{1,18})?", token):
        raise ValueError("仅接受普通十进制，整数最多30位，小数最多18位")
    n = D(token)
    if n < ZERO:
        raise ValueError("数值不能为负")
    return n or ZERO


def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 重复字段")
    return obj


def loads(raw):
    return json.loads(raw, parse_float=number, parse_int=number,
                      parse_constant=number, object_pairs_hook=unique)


def share(value):
    n = number(value)
    if n > ONE:
        raise ValueError("比例须在0至1之间")
    return n


def validate(data):
    if not isinstance(data, dict) or set(data) not in (
            {"stations"}, {"stations", "scrap_limit"}):
        raise ValueError("顶层需要 stations，可选 scrap_limit")
    rows = data["stations"]
    if not isinstance(rows, list) or not 1 <= len(rows) <= 32:
        raise ValueError("需要1至32个工位")
    ids, inputs, q, good, scrap = [], [], [], [], []
    for i, row in enumerate(rows):
        if not isinstance(row, dict) or set(row) != {"id", "input", "q", "pass", "scrap"}:
            raise ValueError(f"工位行 {i+1} 字段不完整或多余")
        key = row["id"]
        if not isinstance(key, str) or not re.fullmatch(
                r"[A-Za-z0-9_\u4e00-\u9fff][A-Za-z0-9_\u4e00-\u9fff-]{0,47}", key):
            raise ValueError(f"工位行 {i+1} 标识无效")
        if key in ids:
            raise ValueError("工位标识重复")
        ids.append(key)
        inputs.append(number(row["input"]))
        if not isinstance(row["q"], list) or len(row["q"]) != len(rows):
            raise ValueError(f"{key} 路由长度错误")
        q.append([share(x) for x in row["q"]])
        good.append(share(row["pass"]))
        scrap.append(share(row["scrap"]))
        if sum(q[-1], ZERO) + good[-1] + scrap[-1] != ONE:
            raise ValueError(f"{key} 路由和出口比例之和必须为1")
    if not any(inputs):
        raise ValueError("总投入须为正")
    return ids, inputs, q, good, scrap, share(data.get("scrap_limit", "0.05"))


def solve(q, inputs):
    # Fraction-free Gauss-Jordan on [S(I-Q)^T | S input | S I].
    # Common denominator and diagonal of the fundamental matrix are needed
    # to distinguish repeat visits from first arrivals at downstream stations.
    n = len(q)
    a = []
    for i in range(n):
        eye = [ONE if i == j else ZERO for j in range(n)]
        values = [eye[j] - q[j][i] for j in range(n)] + [inputs[i]] + eye
        a.append([(v * SCALE).to_integral_exact() for v in values])
    prev = ONE
    for k in range(n):
        p = max(range(k, n), key=lambda i: abs(a[i][k]))
        a[k], a[p] = a[p], a[k]
        pivot = a[k][k]
        if not pivot:
            raise ValueError("路由系统奇异，存在无法退出的循环")
        for i, row in enumerate(a):
            if i == k:
                continue
            factor = row[k]
            for j in range(k + 1, len(row)):
                row[j] = (pivot * row[j] - factor * a[k][j]) / prev
            row[k] = ZERO
        prev = pivot
    sign = ONE if prev > ZERO else -ONE
    return abs(prev), [r[n]*sign for r in a], [r[n+1+i]*sign for i, r in enumerate(a)]


def plain(n):
    if not n:
        return "0"
    s = format(n, "f")
    return s.rstrip("0").rstrip(".") if "." in s else s


def show(num, den=ONE):
    with localcontext() as ctx:
        ctx.traps[Inexact] = False
        return plain((num / den).quantize(STEP, rounding=ROUND_HALF_UP))


def calculate(data):
    with localcontext() as ctx:
        # Scaled minors have at most 32*18 + 30 + digits(32!) digits.
        # Allow four such factors for exact comparisons of repeat loads.
        ctx.prec = 2800
        ctx.rounding = ROUND_HALF_UP
        ctx.traps[Inexact] = True
        ids, inputs, q, good, scrap, limit = validate(data)
        den, visits, diag = solve(q, inputs)
        total = sum(inputs, ZERO)
        passed = lost = peak = ZERO
        divisor = ONE
        leaders, rows = [], []
        for key, units, v, d, g, s in zip(ids, inputs, visits, diag, good, scrap):
            if v < ZERO or d < den:
                raise ValueError("访问量或回访系数异常")
            # Njj includes the first visit. First arrivals = visits / Njj.
            repeat = v * (d - den)
            if repeat * divisor > peak * d:
                peak, divisor, leaders = repeat, d, [key]
            elif repeat and repeat * divisor == peak * d:
                leaders.append(key)
            passed += v * g
            lost += v * s
            rows.append(dict(id=key, input=plain(units), visits=show(v, den),
                             revisits=show(repeat, den*d), good=show(v*g, den),
                             scrap=show(v*s, den)))
        base = total * den
        if passed + lost != base:
            raise ValueError("出口与投入不守恒")
        bound = base * limit
        status = "CRITICAL" if lost > bound else "WARNING" if lost == bound else "OK"
        return dict(title=TITLE, disclaimer=NOTICE, policy=POLICY, scrap_limit=plain(limit),
                    status=status, total_input=plain(total), good=show(passed, den),
                    scrap=show(lost, den), yield_rate=show(passed, base),
                    scrap_rate=show(lost, base), balance_gap=show(base-passed-lost, den),
                    peak_revisits=show(peak, den*divisor), peak_ids=leaders, stations=rows)


def demo():
    return {"stations": [
        {"id": "装配", "input": 900, "q": [0, 1], "pass": 0, "scrap": 0},
        {"id": "复检", "input": 0, "q": ["0.1", 0], "pass": "0.8", "scrap": "0.1"}]}


def markdown(r):
    # Validated IDs exclude backticks and table delimiters.
    peaks = "、".join(f"`{key}`" for key in r["peak_ids"]) or "无"
    lines = [f"# {TITLE}", "", NOTICE, "", "## 出口核对", "",
             f"投入 {r['total_input']}，合格 {r['good']}，报废 {r['scrap']}，差额 {r['balance_gap']}。",
             f"良率 {r['yield_rate']}，报废率 {r['scrap_rate']}。",
             f"报废率上限 {r['scrap_limit']}（{POLICY}），判定 **{r['status']}**。",
             "", "## 工位负荷", "",
             f"回访峰值 {r['peak_revisits']}，工位 {peaks}。",
             "", "|工位|投入|访问|回访|合格|报废|", "|---|---:|---:|---:|---:|---:|"]
    for row in r["stations"]:
        lines.append(f"|`{row['id']}`|{row['input']}|{row['visits']}|{row['revisits']}|"
                     f"{row['good']}|{row['scrap']}|")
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
    parser.add_argument("--strict-exit", action="store_true", help="报废率超限返回2")
    args = parser.parse_args(argv)
    try:
        data = demo() if args.demo else loads(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(markdown(report) if args.format == "md" else
          json.dumps(report, ensure_ascii=False, indent=2))
    return 2 if args.strict_exit and report["status"] == "CRITICAL" else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
