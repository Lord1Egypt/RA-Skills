#!/usr/bin/env python3
"""居民工资与一次性奖金年度模拟。"""
import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "中国个税综合所得、五险一金与年终奖最优切分（避开税率断崖）精确测算器"
POLICY = "税表、扣除限额、缴费基数上下限、费率及预警规则均为拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作辅助模拟，不构成正式申报建议或最终审计结论。单独计税须核验资格和政策有效期（暂至2027年底），切分仅供发放前规划。"
ZERO, CENT, YEAR, HUNDRED = map(D, ("0.00", "0.01", "12", "100"))
BASIC, PENSION_CAP = D("60000.00"), D("12000.00")
LIMITS = tuple(map(D, "36000 144000 300000 420000 660000 960000".split()))
RATES = tuple(map(D, "0.03 0.10 0.20 0.25 0.30 0.35 0.45".split()))
QUICK = tuple(map(D, "0 2520 16920 31920 52920 85920 181920".split()))


class ValueConflict(ValueError):
    """各字段单独有效，但组合后违反约束。"""


def money(x):
    return x.quantize(CENT, rounding=ROUND_HALF_UP)


def number(value, key, percent=False):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 必须是十进制数")
    s = str(value)
    if not re.fullmatch(r"-?[0-9]{1,13}(?:\.[0-9]{1,6})?", s):
        raise ValueError(f"{key} 格式无效")
    x = D(s)
    if not ZERO <= x <= (HUNDRED if percent else D("1000000000000")):
        raise ValueError(f"{key} 超界")
    if not percent and x.as_tuple().exponent < -2:
        raise ValueError(f"{key} 最多两位小数")
    return abs(x) if percent else money(abs(x))


def fields(obj, required, optional=""):
    keys = set(required.split())
    if not isinstance(obj, dict) or not keys <= obj.keys() <= keys.union(optional.split()):
        raise ValueError(f"字段缺失或多余，必填 {required}，可选 {optional or '无'}")


def records(rows, required):
    if not isinstance(rows, list) or len(rows) > 100:
        raise ValueError("明细应为最多100项的数组")
    seen = set()
    for row in rows:
        fields(row, required)
        code = row["id"]
        if not isinstance(code, str) or not re.fullmatch("[a-z][a-z0-9_]{0,31}", code):
            raise ValueError("明细 id 格式无效")
        if code in seen:
            raise ValueError("同一数组内 id 重复")
        seen.add(code)
        yield row


def contributions(rows):
    result = []
    keys = "id monthly_base lower upper employee_pct employer_pct"
    validated = []
    for row in records(rows, keys):
        base, low, high = (number(row[k], k) for k in ("monthly_base", "lower", "upper"))
        employee, employer = (number(row[k], k, True) for k in ("employee_pct", "employer_pct"))
        validated.append((row["id"], base, low, high, employee, employer))

    for code, base, low, high, employee, employer in validated:
        if low > high:
            raise ValueConflict("lower 不得大于 upper")
        base = max(low, min(base, high))

        def annual(rate):
            return money(base * rate / HUNDRED) * YEAR

        result.append(dict(id=code, capped_base=base, employee=annual(employee),
                           employer=annual(employer)))
    return result


def tax(amount, bonus=False):
    # 直接比较全年金额，避免奖金除以12后提前舍入导致错档。
    for i, limit in enumerate(LIMITS):
        if amount <= limit:
            break
    else:
        i = len(LIMITS)
    quick = QUICK[i] / YEAR if bonus else QUICK[i]
    return money(amount * RATES[i] - quick)


def cliff(bonus):
    for limit in reversed(LIMITS):
        if bonus > limit:
            loss = (limit - tax(limit, True)) - (bonus - tax(bonus, True))
            if loss >= ZERO:
                return [dict(level="CRITICAL" if loss else "WARN", boundary=money(limit),
                             net_loss=abs(loss))]
            break
    return []


def optimize(gross, bonus, deductions, cash):
    def split(b):
        taxable = max(ZERO, gross - b - deductions)
        regular, separate = tax(taxable), tax(b, True)
        total = regular + separate
        return dict(salary=gross - b, bonus=b, taxable=taxable, salary_tax=regular,
                    bonus_tax=separate, tax_payable=total,
                    effective_pct=money(total * HUNDRED / gross) if gross else None,
                    take_home=gross - cash - total)

    points = {ZERO, bonus, *LIMITS}
    points.update(gross - deductions - x for x in (ZERO, *LIMITS))
    points = sorted(money(x) for x in points if ZERO <= x <= bonus)
    # 固定档内奖金每增加1元，两项税额按整分线性变化。每个分币余数
    # 的最优值必在区间首尾100分内。断点本身另计，防止跳档。
    candidates = set(points)
    for left, right in zip(points, points[1:]):
        for step in range(1, 101):
            delta = CENT * D(step)
            if delta >= right - left:
                break
            candidates.update((left + delta, right - delta))

    def rank(b):
        total = tax(max(ZERO, gross - deductions - b)) + tax(b, True)
        return total, -b

    best = min(candidates, key=rank)
    return dict(separate=split(bonus), consolidated=split(ZERO), optimal=split(best),
                splits=[split(b) for b in sorted(set(points) | {best})])


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 50
        ctx.rounding = ROUND_HALF_UP
        fields(data, "gross_annual_salary annual_bonus contributions",
               "special_deductions enterprise_pension personal_pension employer_pension")
        salary = number(data["gross_annual_salary"], "gross_annual_salary")
        bonus = number(data["annual_bonus"], "annual_bonus")
        gross = salary + bonus
        special = sum((number(r["amount"], "amount") for r in
                       records(data.get("special_deductions", []), "id amount")), ZERO)
        enterprise, personal, company = (number(data.get(k, 0), k) for k in
                                           ("enterprise_pension", "personal_pension", "employer_pension"))
        if personal > PENSION_CAP:
            raise ValueError("个人养老金扣除超过年度上限")
        items = contributions(data["contributions"])
        employee = sum((r["employee"] for r in items), ZERO)
        employer = sum((r["employer"] for r in items), ZERO)
        cash = employee + enterprise + personal
        if cash > gross:
            raise ValueConflict("个人缴费超过全年总收入")
        deductions = BASIC + cash + special
        report = dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, gross=gross,
                      contributions=items, employee_total=employee, employer_total=employer,
                      basic=BASIC, special_total=special, enterprise_pension=enterprise,
                      personal_pension=personal, employer_pension=company, deductions=deductions,
                      labor_cost=gross + employer + company, alerts=cliff(bonus))
        report.update(optimize(gross, bonus, deductions, cash))
        return report


def build_demo_data():
    return dict(gross_annual_salary=240000, annual_bonus=36001,
                contributions=[dict(id="social", monthly_base=20000, lower=5000, upper=18000,
                                    employee_pct="10.5", employer_pct=24),
                               dict(id="housing", monthly_base=20000, lower=5000, upper=25000,
                                    employee_pct=8, employer_pct=8)],
                special_deductions=[dict(id="education", amount=24000)],
                enterprise_pension=4800, personal_pension=12000, employer_pension=9600)


def render_markdown(r):
    lines = [f"# {TITLE}", "", POLICY, "", NOTICE, "", "## 年度收支（元）", "",
             f"税前总额 {r['gross']}，单位总成本 {r['labor_cost']}。",
             f"五险一金个人 {r['employee_total']}，单位 {r['employer_total']}。",
             f"基本减除 {BASIC}，专项附加 {r['special_total']}，企业年金个人 {r['enterprise_pension']}，"
             f"单位 {r['employer_pension']}，个人养老金 {r['personal_pension']}，税前共扣 {r['deductions']}。"]
    for item in r["contributions"]:
        lines.append(f"- `{item['id']}` 月基数 {item['capped_base']}，全年个人 {item['employee']}，单位 {item['employer']}")
    lines += ["", "## 原奖金单独计税风险", ""]
    for a in r["alerts"]:
        lines.append(f"**{a['level']}** 断崖临界点 {a['boundary']}，奖金税后较临界点少 {a['net_loss']} 元。")
    if not r["alerts"]:
        lines.append("未触发断崖预警。")
    lines += ["", "## 切分对比（元）", "",
              "|方案|工资|单计奖金|综合应税所得|综合税|奖金税|总税|有效税率|到手|",
              "|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for row in r["splits"]:
        label = "、".join(name for key, name in (("consolidated", "并入"), ("separate", "单计"),
                                               ("optimal", "最优")) if row == r[key]) or "分界"
        pct = "不适用" if row["effective_pct"] is None else f"{row['effective_pct']}%"
        lines.append(f"|{label}|{row['salary']}|{row['bonus']}|{row['taxable']}|{row['salary_tax']}|"
                     f"{row['bonus_tax']}|{row['tax_payable']}|{pct}|{row['take_home']}|")
    return "\n".join(lines)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def decimal_token(s):
    if "e" in s.lower() or len(s) > 21 or s in ("NaN", "Infinity", "-Infinity"):
        raise ValueError("仅支持普通十进制数")
    return D(s)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, "参数无效，请使用 --help 查看用法\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", action="append", metavar="PATH",
                        help="仅指定一次，UTF-8 JSON 文件，仅 - 表示标准输入，./- 读文件")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="严重断崖风险或数值冲突返回 2")
    args = parser.parse_args(argv)
    if args.input and len(args.input) != 1:
        parser.exit(1, "参数无效，--input 不得重复\n")
    try:
        if args.demo:
            data = build_demo_data()
        else:
            path = args.input[0]
            if any(ord(c) < 32 or 0x7f <= ord(c) <= 0x9f for c in path):
                raise ValueError("输入路径含控制字符")
            # 先判定原始参数，Path 会把 ./- 归一化为 -。
            raw = sys.stdin.buffer.read() if path == "-" else Path(path).read_bytes()
            data = json.loads(raw.decode("utf-8-sig"), object_pairs_hook=unique_object,
                              parse_int=decimal_token, parse_float=decimal_token, parse_constant=decimal_token)
        report = calculate(data)
    except (OSError, UnicodeError, json.JSONDecodeError, RecursionError, DecimalException):
        print("输入文件无法读取或 JSON 无效", file=sys.stderr)
        return 1
    except ValueConflict as exc:
        print(f"数值冲突，{exc}", file=sys.stderr)
        return 2 if args.strict_exit else 1
    except ValueError as exc:
        print(f"输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, default=lambda x: format(x, "f"), indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main())
