#!/usr/bin/env python3
"""供应商全周期成本与多准则比选。"""
import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from fractions import Fraction
from functools import cached_property
from math import prod
from pathlib import Path

TITLE = "采购供应商全周期 TCO 与多准则量化比选（AHP 一致性校验 / TOPSIS 贴近度）决策核算器"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅为决策辅助工具，不构成最终审计意见或采购结论。"
ZERO, ONE = D(0), D(1)
LIMIT = D("0.10")
RI = dict(enumerate(map(D, "0 0.58 0.90 1.12 1.24 1.32 1.41 1.45 1.49".split()), 2))
COSTS = "acquisition implementation_migration license_maintenance training energy_infra exit_switching".split()


def fixed(x, places=12):
    y = x.quantize(ONE.scaleb(-places), rounding=ROUND_HALF_UP)
    return format(y if y else ZERO, "f")


def number(value, key, places=12, maximum=D("1000000000000000")):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 需要十进制数")
    if isinstance(value, str) and not re.fullmatch(r"-?[0-9]{1,16}(?:\.[0-9]+)?", value):
        raise ValueError(f"{key} 格式错误")
    x = D(value)
    if not x.is_finite() or not ZERO <= x <= maximum or x.as_tuple().exponent < -places:
        raise ValueError(f"{key} 超出范围或精度")
    return x or ZERO


def fields(obj, required, optional=()):
    if not isinstance(obj, dict) or not set(required) <= obj.keys() <= set(required).union(optional):
        raise ValueError("字段缺失或多余，请核对 " + ", ".join(required))


def array(items, low, high, key):
    if not isinstance(items, list) or not low <= len(items) <= high:
        raise ValueError(f"{key} 数组长度应在 {low} 到 {high} 之间")
    return items


def identifiers(rows, low, high, key):
    ids = []
    for row in array(rows, low, high, key):
        name = row.get("id") if isinstance(row, dict) else None
        if not isinstance(name, str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{0,31}", name):
            raise ValueError(f"{key} 的 id 格式错误")
        if name in ids:
            raise ValueError(f"{key} 的 id 重复")
        ids.append(name)
    return ids


def lifecycle(vendor, years, rate, metrics):
    fields(vendor, ("id", "costs", "metrics"))
    fields(vendor["metrics"], metrics)
    values = {k: number(v, k) for k, v in vendor["metrics"].items()}
    totals = dict.fromkeys(COSTS, ZERO)
    annual = []
    factor = ONE + rate
    denominator = ONE
    numerator = ZERO
    for t, row in enumerate(array(vendor["costs"], years + 1, years + 1, "costs")):
        fields(row, ("year",), COSTS)
        if type(row["year"]) is not int or row["year"] != t:
            raise ValueError("year 须从 0 连续递增")
        amount = ZERO
        for key in COSTS:
            cost = number(row.get(key, 0), key, 2)
            totals[key] += cost
            amount += cost
        # 同分母递推，避免逐年除法尾差影响相等判断或半分舍入。
        if t:
            denominator *= factor
        numerator = numerator * factor + amount
        annual.append(dict(year=t, amount=fixed(amount, 2), pv=fixed(amount / denominator, 2)))
    npv = numerator / denominator
    # 所有供应商分母相同，在列归一化时约去，保留精确分子。
    values["npv_tco"] = numerator
    result = dict(id=vendor["id"], annual=annual,
                  categories={k: fixed(v, 2) for k, v in totals.items()},
                  tco=fixed(sum(totals.values(), ZERO), 2), npv_tco=fixed(npv, 2))
    return result, values


def normalize(values):
    total = sum(values, ZERO)
    return [v / total for v in values]


def consistency(cr):
    if cr > LIMIT:
        return [dict(level="CRITICAL", code="AHP_INCONSISTENT",
                     message=f"{POLICY}，CR 超过 0.10，须复核判断矩阵，排名仅供试算。")]
    return []


def integer_root(x, n):
    """用整数牛顿迭代求 n 次根的下取整。"""
    if x < 2:
        return x
    root = 1 << ((x.bit_length() + n - 1) // n)
    while True:
        step = ((n - 1) * root + x // root ** (n - 1)) // n
        if step >= root:
            return root
        root = step


def root_bounds(ratio, n, scale):
    """有理根保持精确，否则用相邻的两个有理数夹住真值。"""
    p, q = ratio.numerator, ratio.denominator
    a, b = integer_root(p, n), integer_root(q, n)
    if a ** n == p and b ** n == q:
        return Fraction(a, b), Fraction(a, b)
    lower = integer_root(p * scale ** n // q, n)
    return Fraction(lower, scale), Fraction(lower + 1, scale)


def geometric_estimate(rows, n):
    # 几何均值同除以最小值不改变权重或 λ。保留互反项的精确分数，
    # 使相等的行积和有理的权重比不会因 ln、exp 或除法产生误差。
    products = [prod(row) for row in rows]
    base = min(products)
    powers = [p / base for p in products]
    limit = Fraction(D(n) + D(n - 1) * RI[n] * LIMIT)

    def estimate(top, bottom):
        return sum(sum(x * w for x, w in zip(row, top)) / divisor
                   for row, divisor in zip(rows, bottom)) / n

    with localcontext() as ctx:
        while True:
            scale = 10 ** (ctx.prec + 8)
            low, high = zip(*(root_bounds(p, n, scale) for p in powers))
            # 所有项为正，分子取下界、分母取上界即得 λ 下界，反之亦然。
            lower = estimate(low, high)
            upper = lower if low == high else estimate(high, low)
            lam = max(D(n), D(lower.numerator) / D(lower.denominator))
            ci = (lam - D(n)) / D(n - 1)
            cr = ci / RI[n] if RI[n] else ZERO
            if (upper <= limit and cr <= LIMIT) or (lower > limit and cr > LIMIT):
                weights = normalize([D(x.numerator) / D(x.denominator) for x in low])
                return weights, powers, lam, ci, cr
            ctx.prec *= 2


def ahp(matrix, n):
    rows = [[number(x, "matrix") for x in array(row, n, n, "matrix 行")]
            for row in array(matrix, n, n, "matrix")]
    for i, row in enumerate(rows):
        if row[i] != ONE:
            raise ValueError("判断矩阵对角线须为 1")
        for j in range(i):
            a, b = row[j], rows[j][i]
            if not a or not b or abs(a * b - ONE) > D("0.000001"):
                raise ValueError("判断矩阵须为正互反矩阵")
    # 上三角为原始判断，消除下三角录入舍入误差。
    exact = [[Fraction(x) for x in row] for row in rows]
    for i in range(n):
        for j in range(i):
            exact[i][j] = 1 / exact[j][i]
    weights, powers, lam, ci, cr = geometric_estimate(exact, n)
    diagnostics = dict(lambda_max=fixed(lam), ci=fixed(ci), ri=fixed(RI[n]),
                       cr=fixed(cr, 24), cr_limit="0.10", consistent=cr <= LIMIT)
    return weights, powers, diagnostics, consistency(cr)


class Column:
    def __init__(self, values, item):
        self.raw = [row[item["id"]] for row in values]
        self.cost = item["direction"] == "cost"
        low, high = min(self.raw), max(self.raw)
        self.best, self.worst = (low, high) if self.cost else (high, low)
        norm = sum((v * v for v in self.raw), ZERO).sqrt() or ONE
        # 先求原值差再归一化，避免相近的理想解与评分相减丢失有效位。
        self.cells = [(ONE - v / norm if self.cost else v / norm,
                       (v - self.best) / norm, (v - self.worst) / norm) for v in self.raw]

    @cached_property
    def norm_squared(self):
        return sum(Fraction(v) ** 2 for v in self.raw) or Fraction(1)


def nonnegative_radicals(terms, degree):
    """判定 Σ a × b^(1/degree) ≥ 0，b 为正有理数。"""
    groups = {}
    for coefficient, base in terms:
        if not coefficient:
            continue
        # 根的比为有理数时合并同类项。剩余正实根在有理数域上线性无关，
        # 因此精确相消时无剩余项，其余情况加密上下界必可确定符号。
        for representative in groups:
            low, high = root_bounds(base / representative, degree, 1)
            if low == high:
                groups[representative] += coefficient * low
                break
        else:
            groups[base] = coefficient
    scale = 10**80
    while True:
        lower = upper = Fraction(0)
        for base, coefficient in groups.items():
            if coefficient:
                lo, hi = root_bounds(base, degree, scale)
                a, b = coefficient * lo, coefficient * hi
                lower += min(a, b)
                upper += max(a, b)
        if lower >= 0 or upper < 0:
            return lower >= 0
        scale *= scale


def weight_at_least(midpoint, powers, index):
    """以精确行积比比较 g_i 与 q × Σ g_j，扰动已计入 powers。"""
    q = Fraction(midpoint)
    terms = ((int(j == index) - q, power) for j, power in enumerate(powers))
    return nonnegative_radicals(terms, len(powers))


def score_at_least(midpoint, columns, powers, index, topsis):
    """消去权重的公共分母，用同阶根式精确比较得分与舍入中点。"""
    n = len(columns)
    q = Fraction(midpoint)
    terms = []
    for col, power in zip(columns, powers):
        x, norm2 = Fraction(col.raw[index]), col.norm_squared
        if topsis:
            # D+ 与 D- 至少一个非零时，C* ≥ q 等价于 (1-q)² D-² ≥ q² D+²。
            minus = (1 - q) * (x - Fraction(col.worst))
            plus = q * (x - Fraction(col.best))
            terms.append(((minus**2 - plus**2) / norm2, power**4))
        else:
            # 未归一化权重 g = power^(1/n)，g / √S = (power² / S^n)^(1/2n)。
            terms.append((int(col.cost) - q, power**2))
            terms.append((-x if col.cost else x, power**2 / norm2**n))
    return nonnegative_radicals(terms, 2 * n)


def distance_at_least(midpoint, columns, powers, index, positive):
    """将距离与非负中点平方后比较，保留权重归一化分母的交叉项。"""
    # g_i = powers[i]^(1/n)，检验 Σ g_i² Δ_i²/S_i − q² (Σ g_i)² ≥ 0。
    q2 = Fraction(midpoint) ** 2
    terms = []
    for i, (col, power) in enumerate(zip(columns, powers)):
        ideal = col.best if positive else col.worst
        delta = Fraction(col.raw[index]) - Fraction(ideal)
        terms.append((delta**2 / col.norm_squared - q2, power**2))
        for other in powers[:i]:
            terms.append((-2 * q2, power * other))
    return nonnegative_radicals(terms, len(columns))


def rounded_metric(value, places, compare, *args):
    # 64 位下单次相对误差 ≤ 5e-64。每列至多 200 个非负平方项，
    # 权重与距离均按正项累加，成本取补数只需绝对误差。用更宽的
    # 1e-50 区间筛出所有可能跨中点的值，区间内不按容差判平。
    unit = ONE.scaleb(-places)
    floor = int(value.scaleb(places))
    midpoint = (D(floor) + D("0.5")) * unit
    if abs(value - midpoint) <= D("1e-50"):
        up = compare(midpoint, *args)
        value = D(floor + int(up)) * unit
    return fixed(value, places)


def ranks(scores):
    ordered = sorted(scores, reverse=True)
    positions = {}
    for i, score in enumerate(ordered, 1):
        positions.setdefault(score, i)
    return [positions[s] for s in scores]


def score(columns, weights, powers, *, ranks_only=False):
    details, closeness, sums = [], [], []
    for i, row in enumerate(zip(*(col.cells for col in columns))):
        total = plus2 = minus2 = ZERO
        for (v, dp, dm), w in zip(row, weights):
            total += w * v
            plus2 += (w * dp) ** 2
            minus2 += (w * dm) ** 2
        plus, minus = plus2.sqrt(), minus2.sqrt()
        c = minus / (plus + minus) if plus + minus else D("0.5")
        proximity = rounded_metric(c, 24, score_at_least, columns, powers, i, True)
        weighted = rounded_metric(total, 24, score_at_least, columns, powers, i, False)
        closeness.append(D(proximity))
        sums.append(D(weighted))
        if not ranks_only:
            details.append(dict(d_plus=rounded_metric(plus, 12, distance_at_least, columns, powers, i, True),
                                d_minus=rounded_metric(minus, 12, distance_at_least, columns, powers, i, False),
                                closeness=proximity, weighted_sum=weighted))
    return details, ranks(closeness), ranks(sums)


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 64
        ctx.rounding = ROUND_HALF_UP
        return evaluate(data, ctx)


def evaluate(data, ctx):
    fields(data, ("years", "discount_rate", "criteria", "matrix", "vendors"))
    years = data["years"]
    if type(years) is not int or not 1 <= years <= 50:
        raise ValueError("years 须为 1 至 50 的整数")
    rate = number(data["discount_rate"], "discount_rate", 12, ONE)
    criteria = data["criteria"]
    keys = identifiers(criteria, 2, 10, "criteria")
    if "npv_tco" not in keys:
        raise ValueError("须包含 npv_tco")
    for item in criteria:
        fields(item, ("id", "direction"))
        if item["direction"] not in ("cost", "benefit") or (
                item["id"] == "npv_tco" and item["direction"] != "cost"):
            raise ValueError("指标方向错误，npv_tco 必须为 cost")
    weights, powers, diagnostics, alerts = ahp(data["matrix"], len(keys))
    ids = identifiers(data["vendors"], 2, 200, "vendors")
    metrics = [k for k in keys if k != "npv_tco"]
    # 折现因子有 s 位小数时，分母最多有 years*s 位小数。分子整数部分
    # 不超过 33 位，另留两位分及保护位，保证递推精确且保留评分所需差异。
    ctx.prec += years * max(0, -rate.normalize().as_tuple().exponent)
    vendors, values = zip(*(lifecycle(v, years, rate, metrics) for v in data["vendors"]))
    columns = [Column(values, item) for item in criteria]
    details, top, wsum = score(columns, weights, powers)
    for i, vendor in enumerate(vendors):
        vendor.update(details[i], topsis_rank=top[i], weighted_rank=wsum[i])
    scenarios = []
    for i, key in enumerate(keys):
        for delta in (D("-0.10"), D("0.10")):
            trial = weights.copy()
            trial[i] *= ONE + delta
            trial = normalize(trial)
            trial_powers = powers.copy()
            trial_powers[i] *= Fraction(ONE + delta) ** len(keys)
            _, t, w = score(columns, trial, trial_powers, ranks_only=True)
            weight = rounded_metric(trial[i], 12, weight_at_least, trial_powers, i)
            scenarios.append(dict(criterion=key, change=fixed(delta, 2), weight=weight,
                                  topsis_ranks=dict(zip(ids, t)), weighted_ranks=dict(zip(ids, w)),
                                  topsis_stable=t == top, weighted_stable=w == wsum))
    stable = all(s["topsis_stable"] and s["weighted_stable"] for s in scenarios)
    if not stable:
        alerts.append(dict(level="WARNING", code="RANK_SHIFT",
                           message=f"{POLICY}，单项权重上下浮动 10% 后有名次变化。"))
    if all(col.best == col.worst for col in columns):
        alerts.append(dict(level="WARNING", code="NO_VARIATION", message="所有指标均无差异，全部并列。"))
    return dict(skill_id="144_vendor_tco_ahp_topsis_rank", policy=POLICY, disclaimer=NOTICE,
                years=years, discount_rate=fixed(rate), ahp=diagnostics,
                criteria=[dict(item, weight=rounded_metric(weights[i], 12, weight_at_least, powers, i))
                          for i, item in enumerate(criteria)],
                vendors=sorted(vendors, key=lambda v: (v["topsis_rank"], v["id"])),
                stable=stable, sensitivity=scenarios, alerts=alerts)


def build_demo_data():
    vendors = []
    for name, price, fee, quality, days in (("A", 82000, 9000, 85, 16),
                                            ("B", 93000, 6000, 92, 22),
                                            ("C", 78000, 11000, 80, 14)):
        costs = [dict(year=0, acquisition=price, implementation_migration=4000),
                 dict(year=1, license_maintenance=fee, training=1500, energy_infra=800),
                 dict(year=2, license_maintenance=fee, energy_infra=800, exit_switching=2000)]
        vendors.append(dict(id=name, costs=costs, metrics=dict(quality=quality, days=days)))
    return dict(years=2, discount_rate="0.05", vendors=vendors,
                criteria=[dict(id="npv_tco", direction="cost"), dict(id="quality", direction="benefit"),
                          dict(id="days", direction="cost")],
                matrix=[[1, 4, "0.25"], ["0.25", 1, 4], [4, "0.25", 1]])


def markdown_id(name):
    # 合法 id 不含反引号。保护标点，避免 Markdown 将下划线解释为强调。
    return f"`{name}`" if "_" in name or "-" in name else name


def render_markdown(r):
    a = r["ahp"]
    lines = [f"# {TITLE}", "", f"{POLICY}。{NOTICE}", "",
             f"周期 {r['years']} 年，年折现率 {r['discount_rate']}，金额单位为元。", "", "## 风险提示", ""]
    lines.extend(f"- **{e['level']}** {e['code']} {e['message']}" for e in r["alerts"])
    if not r["alerts"]:
        lines.append("无预警。")
    lines.extend(["", "## AHP 一致性与权重", "",
                  f"λ 估计值 {a['lambda_max']}，CI {a['ci']}，RI {a['ri']}，CR {a['cr']}，"
                  f"拟议上限 {a['cr_limit']}，{'通过' if a['consistent'] else '未通过'}。", ""])
    lines.extend(f"- {markdown_id(c['id'])}（{c['direction']}） {c['weight']}" for c in r["criteria"])
    lines.extend(["", "## 全周期成本与排名", "", "|供应商|TCO|折现 TCO|D+|D-|C*|TOPSIS 名次|加权和|加权名次|",
                  "|---|---:|---:|---:|---:|---:|---:|---:|---:|"])
    for v in r["vendors"]:
        lines.append(f"|{markdown_id(v['id'])}|" + "|".join(str(v[k]) for k in
                     "tco npv_tco d_plus d_minus closeness topsis_rank weighted_sum weighted_rank".split()) + "|")
    lines.extend(["", "## 年度成本与现值", "", "|供应商|年度|成本|现值|", "|---|---:|---:|---:|"])
    for v in r["vendors"]:
        lines.extend(f"|{markdown_id(v['id'])}|{y['year']}|{y['amount']}|{y['pv']}|" for y in v["annual"])
    lines.extend(["", "## 权重敏感性（±10%）", "", "全部稳定。" if r["stable"] else "存在名次变化。", ""])
    for s in r["sensitivity"]:
        def listing(key):
            return "、".join(f"{markdown_id(k)} 第{v}名" for k, v in s[key].items())
        lines.append(f"- {markdown_id(s['criterion'])} 调整 {s['change']}，新权重 {s['weight']}，"
                     f"TOPSIS {listing('topsis_ranks')}，加权和 {listing('weighted_ranks')}。")
    return "\n".join(lines)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 含重复字段")
    return obj


def json_decimal(token):
    # 零的正指数若已抵消全部小数位，可在构造 Decimal 前归零，避免指数溢出。
    zero = re.fullmatch(r"-?0(?:\.(0+))?[eE]\+?([0-9]+)", token)
    if zero and D(zero[2]) >= len(zero[1] or ""):
        return ZERO
    try:
        return D(token)
    except DecimalException as exc:
        raise ValueError("JSON 数值超出十进制范围或精度") from exc


def invalid_constant(_):
    raise ValueError("不接受非有限数")


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="严重风险时返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else json.loads(
            args.input.read_text(encoding="utf-8-sig"), parse_float=json_decimal,
            parse_constant=invalid_constant, object_pairs_hook=unique_object)
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError, OverflowError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2) if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
