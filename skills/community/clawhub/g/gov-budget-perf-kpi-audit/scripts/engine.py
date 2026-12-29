#!/usr/bin/env python3
"""财政项目预算绩效指标审计。"""

import argparse
import json
import re
import sys
import unicodedata
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "财政项目预算绩效目标（产出/效益/满意度）指标量化完整度与执行偏离度审计器"
DIMENSIONS = ("产出-数量", "产出-质量", "产出-时效", "产出-成本",
              "效益-经济", "效益-社会", "效益-生态", "效益-可持续", "满意度")
ZERO, ONE, FULL, SLOW = D("0"), D("1"), D("100"), D("75")
MAX_VALUE = D("1000000000000000")
GRADES = ((D("90"), "优"), (D("80"), "良"), (D("60"), "中"), (ZERO, "差"))
POLICY = "拟议 / PENDING_POLICY_PARAM"
DISCLAIMER = "仅供辅助复核，不构成最终审计结论。"
NUMBER = r"-?[0-9]+(?:\.[0-9]+)?"
TARGET = re.compile(rf"(?:(>=|<=|≥|≤|>|<|=)[ ]*)?({NUMBER})(%?)")
# Unicode folding and \d are for rejection only. TARGET stays ASCII-numeric.
PROBE_MAP = str.maketrans({"−": "-", "〜": "~", "٪": "%", "٫": ".", "٬": ","})
OPERATORS = "<>=≥≤!≠"
NONFINITE = re.compile(rf"[{OPERATORS} +\-]*(?:s?nan\d*|inf(?:inity)?)[ %]*", re.I)
NUMERIC_EXPRESSION = re.compile(rf"[\deE.,~至到–—+\-{OPERATORS}% \[\]()]+")


def fixed(n, places="0.01"):
    return format(n.quantize(D(places), rounding=ROUND_HALF_UP), "f")


def number(v, key, places=6, limit=MAX_VALUE):
    if isinstance(v, bool) or not isinstance(v, (str, int, D)):
        raise ValueError(f"{key} 必须是十进制数")
    s = str(v)
    if len(s) > 32 or not re.fullmatch(NUMBER, s):
        raise ValueError(f"{key} 数值格式无效")
    n = D(s)
    if not ZERO <= n <= limit or n.as_tuple().exponent < -places:
        raise ValueError(f"{key} 超出范围或精度")
    return abs(n)


def fields(obj, keys):
    if not isinstance(obj, dict) or set(obj) != set(keys.split()):
        raise ValueError(f"对象应且仅应包含 {keys}")


def evaluate(text, actual, dimension):
    """Return the normalized target, actual and exact achievement numerator/denominator."""
    if not isinstance(text, str) or len(text) > 200 or not text.isprintable():
        raise ValueError("target 必须为不超过 200 字符的单行可打印文本")
    text = text.strip()
    match = TARGET.fullmatch(text)
    limit = FULL if dimension == "满意度" else MAX_VALUE
    if not match:
        probe = unicodedata.normalize("NFKC", text).translate(PROBE_MAP)
        if NONFINITE.fullmatch(probe):
            raise ValueError("target 禁止非有限数值")
        if re.search(r"\d", probe) and (
                probe[0] in OPERATORS + "+-" or NUMERIC_EXPRESSION.fullmatch(probe)):
            raise ValueError("target 不支持区间或非法数值表达式")
        return None, number(actual, "actual", limit=limit), ZERO, ONE

    op, raw, unit = match.groups()
    if unit:
        limit = FULL
    value = number(actual, "actual", limit=limit)
    target = number(raw, "target", limit=limit)
    if not op:
        return None, value, ZERO, ONE
    op = {"≥": ">=", "≤": "<="}.get(op, op)
    if (op == "<" and not target) or (op == ">" and target == limit):
        raise ValueError("target 超出可达范围")
    if op == ">=":
        numerator, denominator = (ONE, ONE) if value >= target else (value, target)
    elif op == "<=":
        numerator, denominator = (ONE, ONE) if value <= target else (target, value)
    else:
        met = {"=": value == target, ">": value > target, "<": value < target}
        numerator, denominator = (ONE if met[op] else ZERO), ONE
    return f"{op}{target:f}{unit}", value, numerator, denominator


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 64
        ctx.rounding = ROUND_HALF_UP
        return audit(data)


def audit(data):
    fields(data, "adjusted_budget actual_spend kpis")
    budget = number(data["adjusted_budget"], "adjusted_budget", 2)
    spend = number(data["actual_spend"], "actual_spend", 2)
    items = data["kpis"]
    if not budget or not isinstance(items, list) or not 1 <= len(items) <= 10000:
        raise ValueError("调整预算须为正，kpis 须为 1 至 10000 项的数组")
    alerts, rows = [], []
    ids, dimensions = set(), set()
    weights = total = ZERO

    def alert(level, code, message):
        alerts.append(dict(level=level, code=code, message=message))

    if spend > budget:
        alert("CRITICAL", "OVER_BUDGET", "实际支出超过调整预算")
    elif spend * FULL < budget * SLOW:
        alert("WARNING", "SLOW_EXECUTION", "执行率低于 75%")

    for item in items:
        fields(item, "id dimension weight target actual")
        key, dim = item["id"], item["dimension"]
        if (not isinstance(key, str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{0,39}", key)
                or key in ids):
            raise ValueError("指标 id 格式无效或重复")
        if dim not in DIMENSIONS:
            raise ValueError(f"{key} 维度无效")
        ids.add(key)
        dimensions.add(dim)
        weight = number(item["weight"], "weight", 2, FULL)
        if not weight:
            raise ValueError("权重必须大于零")
        weights += weight
        target, actual, numerator, denominator = evaluate(item["target"], item["actual"], dim)
        if target is None:
            alert("WARNING", "UNQUANTIFIED", f"{key} 缺少可识别的比较式，按零分计")
        # Dividing first can move an exact six-place half-tie below the cutoff.
        points = fixed(weight * numerator / denominator, "0.000001")
        total += D(points)
        rows.append(dict(id=key, dimension=dim, weight=fixed(weight), target=target,
                         actual=format(actual, "f"), achievement_pct=fixed(FULL * numerator / denominator),
                         points=points))

    missing = [d for d in DIMENSIONS if d not in dimensions]
    if missing:
        alert("CRITICAL", "MISSING_DIMENSION", "缺少必填维度 " + "、".join(missing))
    score = grade = None
    if weights != FULL:
        alert("CRITICAL", "WEIGHT_CONFLICT", f"权重合计 {fixed(weights)}%，应为 100.00%")
    else:
        score = fixed(total)
        grade = next(label for minimum, label in GRADES if D(score) >= minimum)
    return dict(title=TITLE, policy=POLICY, disclaimer=DISCLAIMER, adjusted_budget=fixed(budget),
                actual_spend=fixed(spend), execution_pct=fixed(spend * FULL / budget),
                weight_sum=fixed(weights), missing_dimensions=missing, kpis=rows,
                score=score, grade=grade, alerts=alerts)


def render_markdown(r):
    lines = [f"# {TITLE}", "", f"{POLICY}。{DISCLAIMER}", "", "## 执行与总评", "",
             f"调整预算 {r['adjusted_budget']} 元，实际支出 {r['actual_spend']} 元，"
             f"执行率 {r['execution_pct']}%，权重合计 {r['weight_sum']}%。", "",
             f"总分 {r['score']}，等级 {r['grade']}。" if r["grade"] else "权重冲突，暂停总评。",
             "", "## 风险提示", ""]
    lines.extend(f"- **{a['level']}** {a['code']}　{a['message']}" for a in r["alerts"])
    if not r["alerts"]:
        lines.append("无预警。")
    lines += ["", "## 指标明细", "", "|编号|维度|权重%|目标|实际值|达成率%|加权分|",
              "|---|---|---:|---|---:|---:|---:|"]
    for row in r["kpis"]:
        lines.append("|" + "|".join("未量化" if v is None else str(v)
                                    for v in row.values()) + "|")
    return "\n".join(lines)


def build_demo_data():
    pairs = (("≥500", 510), (">=95%", 94), ("<=30", 32), ("<=200", 195),
             (">=5000", 4500), (">=300", 340), ("持续改善", 8), (">=12", 12), ("≥90%", 92))
    return dict(adjusted_budget=100000, actual_spend=102000,
                kpis=[dict(id=f"K{i}", dimension=d, weight=20 if i == 1 else 10,
                           target=t, actual=a)
                      for i, (d, (t, a)) in enumerate(zip(DIMENSIONS, pairs), 1)])


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def invalid_constant(_):
    raise ValueError("禁止非有限数值")


def decimal_token(token):
    if not re.fullmatch(NUMBER, token) or len(token) > 32:
        raise ValueError("JSON 数值格式无效")
    return D(token)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏模拟数据")
    source.add_argument("--input", help="UTF-8 JSON 文件路径，- 表示标准输入")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="严重风险返回 2")
    args = parser.parse_args(argv)
    try:
        if args.demo:
            data = build_demo_data()
        else:
            raw = sys.stdin.buffer.read() if args.input == "-" else Path(args.input).read_bytes()
            data = json.loads(raw.decode("utf-8-sig"), parse_float=decimal_token, parse_int=decimal_token,
                              parse_constant=invalid_constant, object_pairs_hook=unique_object)
        report = calculate(data)
    except (ValueError, DecimalException, OSError, RecursionError, OverflowError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
