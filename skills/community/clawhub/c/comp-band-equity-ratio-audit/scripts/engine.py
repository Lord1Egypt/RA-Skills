#!/usr/bin/env python3
"""脱敏薪酬宽带、倒挂和公平性辅助审计。"""
import argparse
import json
import re
import sys
from array import array
from collections import defaultdict
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from itertools import combinations
from pathlib import Path

TITLE = "企业薪酬宽带渗透率（Compa-Ratio）、薪资倒挂（Pay Compression）与同岗同酬公平性审计器"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作人力资源辅助筛查，不构成最终审计或歧视认定。分层仅控制所列因素，多重比较未校正。"
DEFAULTS = dict(low="0.8", high="1.2", manager_factor="1", peer_factor="1.1",
                recent_months="12", veteran_months="24", gap="0.1", alpha="0.05", min_group="5")
ZERO = D(0)


def fixed(n, unit="0.00000001"):
    v = n.quantize(D(unit), rounding=ROUND_HALF_UP)
    return format(v if v else abs(v), "f")


def number(v, key, places=2, maximum="999999999999.99"):
    if isinstance(v, bool) or not isinstance(v, (str, int, D)):
        raise ValueError(f"{key} 需要十进制数")
    if isinstance(v, str) and not re.fullmatch(r"-?[0-9]{1,12}(?:\.[0-9]{1,6})?", v):
        raise ValueError(f"{key} 格式错误")
    n = D(v)
    if not n.is_finite() or not ZERO <= n <= D(maximum) or n.as_tuple().exponent < -places:
        raise ValueError(f"{key} 超范围或精度超限")
    return n if n else ZERO


def fields(obj, required, optional=""):
    keys = set(required.split())
    if not isinstance(obj, dict) or not keys <= obj.keys() <= keys.union(optional.split()):
        raise ValueError(f"字段缺失或多余，必填 {required}，可选 {optional or '无'}")


def code(v):
    if (not isinstance(v, str) or not re.fullmatch("[A-Za-z][A-Za-z0-9_-]{0,31}", v)
            or v.lower() in ("nan", "inf", "infinity")):
        raise ValueError("请使用合法脱敏代码")
    return v


def thresholds(raw):
    fields(raw, "", " ".join(DEFAULTS))
    p = {}
    for key, value in (DEFAULTS | raw).items():
        if key.endswith("_months"):
            p[key] = number(value, key, 0, "720")
        elif key == "min_group":
            p[key] = number(value, key, 0, "1000")
        else:
            p[key] = number(value, key, 6, "10")
    if not (0 < p["low"] < 1 < p["high"] and p["manager_factor"] >= 1
            and p["peer_factor"] >= 1 and p["recent_months"] < p["veteran_months"]
            and 0 < p["gap"] < 1 and 0 < p["alpha"] < 1 and p["min_group"] >= 2):
        raise ValueError("拟议参数范围或顺序错误")
    return p


def records(data, key):
    rows = data[key]
    if not isinstance(rows, list) or not 1 <= len(rows) <= 2000:
        raise ValueError(f"{key} 需要 1 至 2000 条记录")
    return rows


def validate(data):
    fields(data, "bands employees", "thresholds")
    p = thresholds(data.get("thresholds", {}))
    bands, staff = {}, {}
    for row in records(data, "bands"):
        fields(row, "grade band_min grade_midpoint band_max")
        g = code(row["grade"])
        lo, mid, hi = (number(row[k], k) for k in ("band_min", "grade_midpoint", "band_max"))
        if g in bands or not 0 < lo < mid < hi:
            raise ValueError("职级重复或薪带顺序错误")
        bands[g] = lo, mid, hi
    labels = "id grade department performance group"
    for row in records(data, "employees"):
        fields(row, labels + " base_salary tenure_months", "manager_id")
        e = {k: code(row[k]) for k in labels.split()}
        e["pay"] = number(row["base_salary"], "base_salary")
        e["months"] = number(row["tenure_months"], "tenure_months", 0, "720")
        if "manager_id" in row:
            e["manager_id"] = code(row["manager_id"])
        if e["id"] in staff or e["grade"] not in bands or not e["pay"]:
            raise ValueError("员工重复、职级未知或基本工资为零")
        staff[e["id"]] = e
    checked = set()
    for key in staff:
        path = set()
        while key and key not in checked:
            if key in path or key not in staff:
                raise ValueError("汇报关系循环或主管不存在")
            path.add(key)
            key = staff[key].get("manager_id")
        checked.update(path)
    return p, bands, staff


def median(values):
    size = len(values)
    return (values[(size - 1) // 2] + values[size // 2]) / D(2)


def choose(n, k):
    result = D(1)
    for i in range(1, min(k, n - k) + 1):
        result = result * D(n - i + 1) / D(i)
    return result


def fisher(a, b):
    """固定边际，累加概率不高于观测表的所有表。组合权重均为整数。"""
    cut = median(sorted(a + b))
    observed = sum(x > cut for x in a)
    high = observed + sum(x > cut for x in b)
    low = len(a) + len(b) - high
    n = len(a)
    with localcontext() as ctx:
        # Each weight is bounded by 2**N. Reserve room for recurrence and alpha.
        ctx.prec = len(a) + len(b) + 32
        start = max(0, n - low)
        weight = choose(high, start) * choose(low, n - start)
        target = choose(high, observed) * choose(low, n - observed)
        tail = total = ZERO
        for i in range(start, min(high, n) + 1):
            total += weight
            if weight <= target:
                tail += weight
            weight = (weight * D(high - i) * D(n - i)
                      / (D(i + 1) * D(low - n + i + 1)))
        return tail, total


def equity(staff, p, warning_rows):
    cells = defaultdict(lambda: defaultdict(list))
    for e in staff.values():
        for grade, dept in ((None, None), (e["grade"], None), (e["grade"], e["department"])):
            cells[grade, dept][e["group"]].append(e["pay"])
    index = 0
    for (grade, dept), groups in cells.items():
        # Sort and summarize once per group, even when it has many counterparts.
        stats = {}
        for name, values in groups.items():
            values.sort()
            stats[name] = D(len(values)), sum(values, ZERO), median(values)
        for left, right in combinations(sorted(groups), 2):
            index += 1
            a, b = groups[left], groups[right]
            na, sum_a, ma = stats[left]
            nb, sum_b, mb = stats[right]
            mean_a, mean_b = sum_a * nb, sum_b * na
            material = any(min(x, y) <= max(x, y) * (1 - p["gap"])
                           for x, y in ((mean_a, mean_b), (ma, mb)))
            row = dict(grade=grade, department=dept, group_a=left, group_b=right,
                       n_a=len(a), n_b=len(b), mean_ratio=fixed(mean_a / mean_b),
                       median_ratio=fixed(ma / mb), material=material, p_value=None,
                       status="INSUFFICIENT")
            if min(na, nb) >= p["min_group"]:
                tail, total = fisher(a, b)
                row["p_value"] = fixed(tail / total, "0.000000000001")
                with localcontext() as ctx:
                    ctx.prec = len(a) + len(b) + 32
                    flag = material and tail <= p["alpha"] * total
                row["status"] = "WARN" if flag else "OK"
                if flag:
                    warning_rows.append(index)
            yield row


def iter_alerts(staff, p, low_ids, high_ids, warning_rows):
    veterans = defaultdict(list)
    for e in staff.values():
        if e["months"] >= p["veteran_months"]:
            veterans[e["grade"], e["performance"]].append(e)
    for key, e in staff.items():
        if key in low_ids:
            yield dict(level="CRITICAL", code="GREEN_CIRCLE",
                       message=f"{key} 低于薪带下限或比率下界，需复核留任与合规风险")
        if key in high_ids:
            yield dict(level="WARN", code="RED_CIRCLE",
                       message=f"{key} 超过薪带上限或比率上界，封顶规则{POLICY}")
        manager = e.get("manager_id")
        if manager and e["pay"] > staff[manager]["pay"] * p["manager_factor"]:
            yield dict(level="WARN", code="MANAGER_INVERSION",
                       message=f"{key} 相对直属主管 {manager} 出现倒挂")
        if e["months"] <= p["recent_months"]:
            for peer in veterans[e["grade"], e["performance"]]:
                if e["pay"] > peer["pay"] * p["peer_factor"]:
                    yield dict(level="WARN", code="PEER_INVERSION",
                               message=f"{key} 相对同级同绩效资深员工 {peer['id']} 出现倒挂")
    for index in warning_rows:
        yield dict(level="WARN", code="EQUITY_GAP", message=f"公平性第 {index} 行存在待解释差距")


def _report(data):
    """Consume equity before alerts within the caller's Decimal context."""
    p, bands, staff = validate(data)
    employees, low_ids, high_ids = [], set(), set()
    budget = ZERO
    for key, e in staff.items():
        lo, mid, hi = bands[e["grade"]]
        pay = e["pay"]
        gap = max(ZERO, lo - pay)
        budget += gap
        employees.append(dict(id=key, grade=e["grade"], department=e["department"],
                              base_salary=fixed(pay, "0.01"), compa_ratio=fixed(pay / mid),
                              range_penetration=fixed((pay - lo) / (hi - lo)),
                              top_up=fixed(gap, "0.01")))
        if pay < lo or pay < mid * p["low"]:
            low_ids.add(key)
        if pay > hi or pay > mid * p["high"]:
            high_ids.add(key)
    # Only retain the one-based indices of flagged pairs for the final section.
    warning_rows = array("I")
    report = dict(title=TITLE, policy=POLICY, disclaimer=NOTICE,
                  thresholds={k: format(v, "f") for k, v in p.items()},
                  budget=fixed(budget, "0.01"), employees=employees,
                  equity=equity(staff, p, warning_rows),
                  alerts=iter_alerts(staff, p, low_ids, high_ids, warning_rows))
    return report, bool(low_ids)


def calculate(data):
    """Materialize a report for callers that need random access."""
    with localcontext() as ctx:
        ctx.prec = 64
        ctx.rounding = ROUND_HALF_UP
        report, _ = _report(data)
        report["equity"] = list(report["equity"])
        report["alerts"] = list(report["alerts"])
        return report


def build_demo_data():
    staff = [dict(id=f"E{i}", grade="G1", department="D1", performance="P1",
                  group="A" if i < 5 else "B", base_salary=pay,
                  tenure_months=6 if i == 9 else 36)
             for i, pay in enumerate((7500, 8500, 8700, 9000, 9500, 10000, 10500, 11000, 11500, 12500))]
    staff[-1]["manager_id"] = "E8"
    return dict(bands=[dict(grade="G1", band_min=8000, grade_midpoint=10000, band_max=12000)],
                employees=staff)


def md_text(value):
    # Valid codes start with a letter. Only underscores can open inline markup.
    return str(value).replace("_", r"\_")


def markdown_lines(r):
    yield from (f"# {TITLE}", "", NOTICE, "", f"薪带及参数均为{POLICY}。",
                "，".join(f"{k}={v}" for k, v in r["thresholds"].items()),
                "", f"**补至薪带下限所需预算（元）** {r['budget']}",
                "", "## 员工薪带", "", "|员工|职级|部门|基本工资|中点比率|区间渗透率|补差|",
                "|---|---|---|---:|---:|---:|---:|")
    for e in r["employees"]:
        yield "|" + "|".join(map(md_text, e.values())) + "|"
    yield from ("", "## 公平性（甲组除以乙组）", "", "全体表示该维度未分层。样本不足时不检验，极小概率显示值可能舍入为零。",
                "", "|序号|职级|部门|甲组|乙组|甲人数|乙人数|均值比|中位比|达到幅度|双侧概率|状态|",
                "|---:|---|---|---|---|---:|---:|---:|---:|---|---:|---|")
    i = 0
    for i, row in enumerate(r["equity"], 1):
        vals = [i, row["grade"] or "全体", row["department"] or "全体", row["group_a"],
                row["group_b"], row["n_a"], row["n_b"], row["mean_ratio"], row["median_ratio"],
                "是" if row["material"] else "否", row["p_value"] or "—", row["status"]]
        yield "|" + "|".join(map(md_text, vals)) + "|"
    if not i:
        yield "\n无可比较群组。"
    yield from ("", "## 风险提示", "")
    count = 0
    for count, a in enumerate(r["alerts"], 1):
        yield f"- **{a['level']}** {a['code']}　{md_text(a['message'])}"
    if not count:
        yield "无预警。"


def render_markdown(r):
    return "\n".join(markdown_lines(r))


def json_lines(r):
    yield "{"
    for key in ("title", "policy", "disclaimer", "thresholds", "budget"):
        yield f'  "{key}": {json.dumps(r[key], ensure_ascii=False)},'
    for key in ("employees", "equity", "alerts"):
        yield f'  "{key}": ['
        line = None
        for row in r[key]:
            if line is not None:
                yield line + ","
            line = "    " + json.dumps(row, ensure_ascii=False)
        if line is not None:
            yield line
        yield "  ]" if key == "alerts" else "  ],"
    yield "}"


def unique_object(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("重复 JSON 字段")
    return result


def numeric_token(token):
    if "e" in token.lower() or len(token) > 20 or token in ("NaN", "Infinity", "-Infinity"):
        raise ValueError("请使用普通十进制数")
    return D(token)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true")
    source.add_argument("--input", type=Path)
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else json.loads(
            args.input.read_text(encoding="utf-8-sig"), object_pairs_hook=unique_object,
            parse_float=numeric_token, parse_int=numeric_token, parse_constant=numeric_token)
        with localcontext() as ctx:
            ctx.prec = 64
            ctx.rounding = ROUND_HALF_UP
            report, critical = _report(data)
            lines = json_lines(report) if args.format == "json" else markdown_lines(report)
            sys.stdout.writelines(line + "\n" for line in lines)
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    return 2 if args.strict_exit and critical else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main())
