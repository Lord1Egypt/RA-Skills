#!/usr/bin/env python3
"""确定性单因子敏感性与多情景压力测试。"""

import argparse
import ast
import json
import keyword
import operator
import re
import sys
from decimal import (Context, Decimal as D, DecimalException, DivisionByZero,
                     InvalidOperation, Overflow, ROUND_HALF_UP, Underflow, localcontext)
from fractions import Fraction
from pathlib import Path

TITLE = "金融与商业模型确定性单因子敏感性龙卷风图（Tornado）与多情景压力矩阵核算器"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅供模型测算的辅助工具，不构成最终审计结论或投资建议。"
ZERO = D(0)
PRECISION = 80
RANGE_PRECISION = 112
EXPONENT_LIMIT = 500
RANGE_PROBE_BITS = (10 ** EXPONENT_LIMIT).bit_length() - 1
MAX_RATIO_BITS = 65536
RELATIVE_SCALE = D("1e24")
NUMBER = r"(?:0|[1-9][0-9]{0,29})(?:\.[0-9]{1,18})?"
NAME = r"[A-Za-z][A-Za-z0-9_]{0,39}"
TOKEN = re.compile(rf"{NAME}|{NUMBER}|\*\*|[()+*/-]| +")
OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
       ast.Div: operator.truediv}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def number(value):
    require(not isinstance(value, bool) and isinstance(value, (str, int, D)),
            "需要普通十进制数")
    if isinstance(value, D):
        require(value.is_finite() and -18 <= value.as_tuple().exponent <= 0
                and value.adjusted() < 30, "数值超界")
    else:
        require(re.fullmatch("-?" + NUMBER, str(value)), "十进制格式或长度无效")
    n = D(value)
    return n if n else ZERO


def fmt(n):
    if not n:
        return "0"
    s = format(n, "f")
    return s.rstrip("0").rstrip(".") if "." in s else s


def fields(obj, required, optional=""):
    keys = set(required.split())
    require(isinstance(obj, dict) and keys <= obj.keys() <= keys.union(optional.split()),
            f"字段缺失或多余，必填 {required}，可选 {optional or '无'}")


def identifier(name):
    require(isinstance(name, str) and re.fullmatch(NAME, name)
            and not keyword.iskeyword(name), "标识符无效")
    return name


def records(rows, limit):
    require(isinstance(rows, list) and 1 <= len(rows) <= limit, f"需要 1 至 {limit} 条记录")
    return rows


def decimal_value(ratio):
    return D(ratio.numerator) / D(ratio.denominator)


def checked_ratio(ratio):
    n, d = ratio.numerator.bit_length(), ratio.denominator.bit_length()
    require(max(n, d) <= MAX_RATIO_BITS, "公式分子或分母过大")
    # Only probe Decimal range near the exponent limits. Never reuse the rounded probe.
    if abs(n - d) >= RANGE_PROBE_BITS:
        decimal_value(ratio)
    return ratio


def exact_power(base, exponent):
    if not base and not exponent:
        raise InvalidOperation("零的零次幂无效")
    # Bound nested powers before allocating their integer components.
    bits = max(base.numerator.bit_length(), base.denominator.bit_length())
    require((bits - 1) * exponent < MAX_RATIO_BITS, "公式分子或分母过大")
    return checked_ratio(base ** exponent)


def formula(source, drivers):
    # Replace literals before parsing so even fractional constants stay decimal.
    require(isinstance(source, str) and 0 < len(source) <= 512, "公式长度无效")
    constants, tokens = {}, []
    pos = 0
    while pos < len(source):
        match = TOKEN.match(source, pos)
        require(match, "公式含非法字符或数值")
        token = match.group()
        pos = match.end()
        if token[0].isdigit():
            key = f"_n{len(constants)}"
            constants[key] = token
            token = key
        if token[0] != " ":
            tokens.append(token)
    require(tokens and len(tokens) <= 128, "公式为空或过长")
    try:
        root = ast.parse(" ".join(tokens), mode="eval").body
    except SyntaxError as exc:
        raise ValueError("公式语法无效") from exc

    def visit(node):
        if isinstance(node, ast.Name):
            if node.id in constants:
                value = Fraction(number(constants[node.id]))
                return lambda env: value
            require(node.id in drivers, "公式引用未知变量")
            return lambda env: Fraction(env[node.id])
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):
            arg = visit(node.operand)
            return arg if isinstance(node.op, ast.UAdd) else lambda env: -arg(env)
        if isinstance(node, ast.BinOp):
            left = visit(node.left)
            if isinstance(node.op, ast.Pow):
                literal = constants.get(node.right.id, "") if isinstance(node.right, ast.Name) else ""
                require(literal.isdigit() and int(literal) <= 60, "幂次须为 0 至 60 的整数字面量")
                exponent = int(literal)
                return lambda env: exact_power(left(env), exponent)
            require(type(node.op) in OPS, "公式仅允许算术运算")
            right = visit(node.right)
            op = OPS[type(node.op)]
            return lambda env: checked_ratio(op(left(env), right(env)))
        raise ValueError("公式仅允许算术运算")

    evaluate = visit(root)

    def rounded(env):
        # Keep exact ratios through cancellation and denominator checks.
        try:
            with localcontext() as work:
                work.prec = RANGE_PRECISION
                value = evaluate(env)
        except ZeroDivisionError as exc:
            raise DivisionByZero("DivisionByZero，公式分母为零") from exc
        return decimal_value(value)

    return rounded


def crossings(fn, env, key, points, target):
    """Search the two brackets separately. Reject apparent jumps without convergence."""
    roots = {x for x, y in points if y == target}
    for (a, ya), (b, yb) in zip(points, points[1:]):
        if not min(ya, yb) < target < max(ya, yb):
            continue
        scale = min(abs(ya - target), abs(yb - target))
        # Enough halvings from a 30-digit input down to the context's 1e-579 quantum.
        for step in range(2048):
            try:
                if step == 0:
                    mid = a + (target - ya) * (b - a) / (yb - ya)
                    if not a < mid < b:
                        continue
                else:
                    mid = ZERO if a < ZERO < b else a + (b - a) / D(2)
                    if not a < mid < b:
                        break
                y = fn({**env, key: mid})
            except (Underflow, Overflow):
                # Only the optional secant probe may be discarded.
                if step:
                    raise
                continue
            if y == target:
                a = b = mid
                ya = yb = y
                break
            if (y < target) == (ya < target):
                a, ya = mid, y
            else:
                b, yb = mid, y
        error, root = min((abs(ya - target), a), (abs(yb - target), b))
        require((b - a) * RELATIVE_SCALE <= abs(root) and error * RELATIVE_SCALE <= scale,
                "阈值求解未收敛，请检查连续性及区间")
        roots.add(root)
    return sorted(roots)


def calculate(data):
    context = Context(prec=PRECISION, rounding=ROUND_HALF_UP,
                      Emin=-EXPONENT_LIMIT, Emax=EXPONENT_LIMIT)
    context.traps[Underflow] = True
    with localcontext(context):
        return _calculate(data)


def _calculate(data):
    fields(data, "drivers kpis", "matrix scenarios")
    bounds, base = {}, {}
    for row in records(data["drivers"], 32):
        fields(row, "id low base high", "signed")
        key = identifier(row["id"])
        require(key not in bounds, "驱动项 ID 重复")
        signed = row.get("signed", False)
        require(type(signed) is bool, "signed 须为布尔值")
        lo, x, hi = (number(row[k]) for k in ("low", "base", "high"))
        require((signed or lo >= ZERO) and lo <= x <= hi and lo < hi,
                f"{key} 范围无效或未允许负值")
        bounds[key], base[key] = (lo, hi), x

    def bounded(key, value):
        require(key in bounds, "未知驱动项")
        v = number(value)
        lo, hi = bounds[key]
        require(lo <= v <= hi, f"{key} 超出范围")
        return v

    scenarios = {"bear": {}, "base": base, "bull": {}}
    if "scenarios" in data:
        fields(data["scenarios"], "bear bull")
    for name, index in (("bear", 0), ("bull", 1)):
        if "scenarios" in data:
            changes = data["scenarios"][name]
            require(isinstance(changes, dict) and changes, "情景须为非空对象")
            scenarios[name] = {**base, **{k: bounded(k, v) for k, v in changes.items()}}
        else:
            scenarios[name] = {k: pair[index] for k, pair in bounds.items()}

    matrix = None
    if "matrix" in data:
        spec = data["matrix"]
        fields(spec, "row column rows columns")
        r, c = identifier(spec["row"]), identifier(spec["column"])
        require(r != c, "矩阵两轴冲突")

        def axis(key, values):
            nums = [bounded(key, v) for v in records(values, 20)]
            require(len(nums) >= 2 and nums == sorted(set(nums)), "轴值须严格递增且至少两项")
            return nums

        matrix = dict(row=r, column=c, rows=axis(r, spec["rows"]),
                      columns=axis(c, spec["columns"]))

    results, alerts = {}, []
    for spec in records(data["kpis"], 8):
        fields(spec, "id formula", "floor")
        kid = identifier(spec["id"])
        require(kid not in results and kid not in bounds, "KPI ID 冲突")
        fn = formula(spec["formula"], bounds)
        floor = number(spec["floor"]) if "floor" in spec else None

        def measure(env, location):
            value = fn(env)
            if floor is not None and value < floor:
                alerts.append(dict(level="CRITICAL", kpi=kid, location=location,
                                   value=value, floor=floor))
            return value

        values = {name: measure(env, name) for name, env in scenarios.items()}
        y = values["base"]
        tornado = []
        for key, (lo, hi) in bounds.items():
            x = base[key]

            def endpoint(v, side):
                out = measure({**base, key: v}, f"{key}.{side}")
                delta = out - y
                elasticity = delta * x / (y * (v - x)) if x and y and v != x else None
                return dict(input=v, output=out, delta=delta, elasticity=elasticity)

            low, high = endpoint(lo, "low"), endpoint(hi, "high")
            points = [(lo, low["output"]), (x, y), (hi, high["output"])]
            roots = crossings(fn, base, key, points, ZERO)
            cliffs = None if floor is None else (
                roots if not floor else crossings(fn, base, key, points, floor))
            tornado.append(dict(driver=key, low=low, high=high,
                                swing=abs(high["output"] - low["output"]),
                                break_even=roots, floor_crossings=cliffs))
        tornado.sort(key=lambda t: (-t["swing"], t["driver"]))
        cells = None
        if matrix:
            cells = [[measure({**base, r: a, c: b}, f"{r}={fmt(a)},{c}={fmt(b)}")
                      for b in matrix["columns"]] for a in matrix["rows"]]
        results[kid] = dict(formula=spec["formula"], floor=floor, scenarios=values,
                            tornado=tornado, cells=cells)
    return dict(policy=POLICY, disclaimer=NOTICE, scenarios=scenarios, matrix=matrix,
                kpis=results, alerts=alerts)


def build_demo_data():
    return dict(
        drivers=[dict(id="price", low=8, base=10, high=12),
                 dict(id="units", low=80, base=100, high=120),
                 dict(id="cost", low=5, base=6, high=7)],
        kpis=[dict(id="profit", formula="(price-cost)*units-300", floor=0),
              dict(id="margin", formula="(price-cost)/price")],
        scenarios=dict(bear=dict(price=8, units=80, cost=7),
                       bull=dict(price=12, units=120, cost=5)),
        matrix=dict(row="units", column="price", rows=[80, 100, 120], columns=[8, 10, 12]))


def render_markdown(report):
    lines = [f"# {TITLE}", "", report["disclaimer"], f"\n底线参数均为{POLICY}。",
             "", "## 风险提示", ""]
    for a in report["alerts"]:
        lines.append(f"- **CRITICAL** {a['kpi']}（{a['location']}）"
                     f" {fmt(a['value'])} 低于 {fmt(a['floor'])}")
    if not report["alerts"]:
        lines.append("未发现已配置底线被突破。")
    lines += ["", "## 组合情景", "", "|情景|输入|", "|---|---|"]
    for name, env in report["scenarios"].items():
        lines.append(f"|{name}|" + "，".join(f"{k}={fmt(v)}" for k, v in env.items()) + "|")

    def show(v):
        return "—" if v is None else fmt(v)

    def roots(seq):
        return "、".join(map(fmt, seq)) if seq else "—"

    for kid, result in report["kpis"].items():
        s = result["scenarios"]
        lines += ["", f"## {kid}  ·  `{result['formula']}`", "",
                  f"底线 {show(result['floor'])}，Bear {fmt(s['bear'])}，"
                  f"Base {fmt(s['base'])}，Bull {fmt(s['bull'])}。",
                  "", "### 单因子龙卷风（按摆幅降序）", "",
                  "|驱动项|低值|低端输出|差额|弹性|高值|高端输出|差额|弹性|摆幅|零点估计|底线交点估计|",
                  "|---|" + "---:|" * 11]
        for row in result["tornado"]:
            cells = [row["driver"]]
            for side in ("low", "high"):
                cells.extend(map(show, row[side].values()))
            cells.extend([fmt(row["swing"]), roots(row["break_even"]), roots(row["floor_crossings"])])
            lines.append("|" + "|".join(cells) + "|")
        m = report["matrix"]
        if m:
            lines += ["", "### 双因子压力矩阵", "",
                      f"|{m['row']} / {m['column']}|" + "|".join(map(fmt, m["columns"])) + "|",
                      "|---|" + "---:|" * len(m["columns"])]
            for x, row in zip(m["rows"], result["cells"]):
                lines.append(f"|{fmt(x)}|" + "|".join(map(fmt, row)) + "|")
    return "\n".join(lines)


def unique_object(pairs):
    obj = dict(pairs)
    require(len(obj) == len(pairs), "JSON 字段重复")
    return obj


def loads(raw):
    return json.loads(raw, parse_float=number, parse_int=number, parse_constant=number,
                      object_pairs_hook=unique_object)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    src = parser.add_mutually_exclusive_group(required=True)
    src.add_argument("--demo", action="store_true", help="运行脱敏示例")
    src.add_argument("--input", type=Path, help="读取 UTF-8 JSON")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="触底违规时返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else loads(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
        print(json.dumps(report, default=fmt, ensure_ascii=False, indent=2)
              if args.format == "json" else render_markdown(report))
    except (ValueError, OSError, DecimalException, RecursionError, OverflowError) as exc:
        print(f"[ERROR] 输入或运算无效，{exc}", file=sys.stderr)
        return 1
    return 2 if args.strict_exit and report["alerts"] else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
