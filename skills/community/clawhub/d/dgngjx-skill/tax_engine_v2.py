#!/usr/bin/env python3
"""tax_engine_v2.py - 个税引擎 v2（v4.2.0）

能力：
1. 五险一金计算（读 references/tax_data/ 全国城市包，同省兜底）
2. 工资薪金预扣预缴（月度累计预扣法）
3. 年终奖单独计税 vs 并入综合所得 双模式对比
4. 劳务报酬 / 稿酬 / 特许权使用费 三类所得
5. 年度汇算试算（补税/退税估算）

纯标准库，不依赖 PyYAML。
"""
import os

from tax_policy import (
    ANNUAL_THRESHOLD, MONTHLY_THRESHOLD, BRACKETS_ANNUAL,
    BONUS_MONTHLY_BRACKETS, BONUS_CRITICAL_POINTS, BONUS_POLICY_REF,
    INCOME_TYPES, SPECIAL_DEDUCTIONS, DISCLAIMER,
)
from tax_loader import load_index, list_cities, load_city, validate_city


# ══════════════════════════════════════════════════════════════
# 通用工具
# ══════════════════════════════════════════════════════════════
def bracket_tax(taxable, brackets):
    """按超额累进表计算税额，返回 (税额, 适用最高档税率)。"""
    if taxable <= 0:
        return 0.0, 0.0
    prev_limit = 0.0
    for b in brackets:
        limit = b["limit"]
        if taxable <= limit:
            return round(taxable * b["rate"] - b["deduction"], 2), b["rate"]
        prev_limit = limit
    last = brackets[-1]
    return round(taxable * last["rate"] - last["deduction"], 2), last["rate"]


def annual_bracket_tax(taxable):
    return bracket_tax(taxable, BRACKETS_ANNUAL)


# ══════════════════════════════════════════════════════════════
# 模块 A：五险一金 + 工资薪金
# ══════════════════════════════════════════════════════════════
def resolve_city(query, index=None):
    """支持中文名 / code / 模糊匹配。返回 (code, warnings)。"""
    index = index or load_index()
    q = (query or "").strip()
    if not q:
        return "beijing", []
    cities = index.get("cities", {})
    if q in cities:
        return q, []
    # 中文匹配
    for code, meta in cities.items():
        path = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                            "references", "tax_data", meta["file"])
        if os.path.exists(path):
            from tax_loader import parse_simple_yaml
            with open(path, encoding="utf-8") as f:
                d = parse_simple_yaml(f.read())
            if d.get("name") == q:
                return code, []
    # 模糊包含
    for code, meta in cities.items():
        path = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                            "references", "tax_data", meta["file"])
        if os.path.exists(path):
            from tax_loader import parse_simple_yaml
            with open(path, encoding="utf-8") as f:
                d = parse_simple_yaml(f.read())
            if q in str(d.get("name", "")) or q in code:
                return code, []
    return None, ["❌ 未找到城市：%s。用 list_cities() 查看支持列表" % q]


def calc_social_insurance(salary, city_code="beijing", index=None):
    """按城市包查表计算五险一金（个人 + 单位）。返回 dict 或错误。"""
    index = index or load_index()
    data, warns = load_city(city_code, index)
    if data is None:
        return None, warns
    errs = validate_city(city_code, data)
    if errs:
        return None, ["❌ 城市包校验失败: %s" % "; ".join(errs)]

    default_rates = index.get("default_rates", {})
    personal = dict(default_rates.get("personal", {}))
    company = dict(default_rates.get("company", {}))
    pr = data.get("rates", {}) if isinstance(data.get("rates"), dict) else {}
    personal.update(pr.get("personal", {}) or {})
    company.update(pr.get("company", {}) or {})

    bases = data.get("bases", {})
    items = {}
    total_personal = 0.0
    total_company = 0.0
    detail = {}

    for key in ("pension", "medical", "unemployed", "injury", "maternity"):
        b = bases.get(key, {})
        lo, up = b.get("lower", 0), b.get("upper", float("inf"))
        base = max(lo, min(salary, up))
        rp = personal.get(key, 0.0)
        rc = company.get(key, 0.0)
        ap, ac = round(base * rp, 2), round(base * rc, 2)
        names = {"pension": "养老", "medical": "医疗", "unemployed": "失业",
                 "injury": "工伤", "maternity": "生育"}
        detail[names[key]] = {"base": base, "personal": ap, "company": ac}
        total_personal += ap
        total_company += ac

    hf = bases.get("housing_fund", {})
    hf_lo = hf.get("lower", 0)
    hf_base = max(hf_lo, min(salary, hf.get("upper", float("inf"))))
    hf_rp = personal.get("housing_fund", 0.0)
    hf_rc = company.get("housing_fund", 0.0)
    hf_personal = round(hf_base * hf_rp, 2)
    hf_company = round(hf_base * hf_rc, 2)
    detail["公积金"] = {"base": hf_base, "personal": hf_personal, "company": hf_company}
    total_personal += hf_personal
    total_company += hf_company

    return {
        "city": data.get("name", city_code),
        "city_code": city_code,
        "salary": salary,
        "detail": detail,
        "personal_total": round(total_personal, 2),
        "company_total": round(total_company, 2),
        "data_version": index.get("meta", {}).get("version"),
        "source": data.get("source"),
        "warnings": warns,
    }, None


def calc_salary_tax(salary_monthly, months=12, city_code="beijing",
                    special_monthly=0, other_deduction=0, bonus_separate=True,
                    bonus_amount=0):
    """工资薪金年度预扣 + 年终奖，返回完整结果 dict。

    月度累计预扣法：累计应纳税所得额 = 累计收入 - 累计免税收入
                     - 累计减除费用(5000×月数) - 累计专项扣除(三险一金)
                     - 累计专项附加扣除 - 累计其他扣除
    """
    si, err = calc_social_insurance(salary_monthly, city_code)
    if err:
        return None, err

    annual_salary = salary_monthly * months
    annual_social = si["personal_total"] * months
    annual_threshold = MONTHLY_THRESHOLD * months
    annual_special = special_monthly * months

    taxable = max(0, annual_salary - annual_threshold - annual_social
                  - annual_special - other_deduction)
    tax, rate = annual_bracket_tax(taxable)

    result = {
        "type": "salary",
        "annual_salary": round(annual_salary, 2),
        "months": months,
        "annual_social_insurance": round(annual_social, 2),
        "annual_threshold": annual_threshold,
        "annual_special_deduction": round(annual_special, 2),
        "taxable_income": round(taxable, 2),
        "tax": tax,
        "tax_rate_used": f"{rate*100:.0f}%",
        "net_annual": round(annual_salary - annual_social - tax, 2),
        "monthly_net_avg": round((annual_salary - annual_social - tax) / months, 2),
        "disclaimer": DISCLAIMER,
    }

    if bonus_amount and bonus_amount > 0:
        result["bonus_compare"] = compare_bonus(bonus_amount, taxable, annual_salary,
                                                annual_social, annual_threshold,
                                                annual_special, other_deduction)
    return result, None


# ══════════════════════════════════════════════════════════════
# 模块 B：年终奖双模式
# ══════════════════════════════════════════════════════════════
def calc_bonus_separate(bonus):
    """年终奖单独计税：奖金÷12 定档，全额×税率-速算扣除数。"""
    monthly = bonus / 12
    for b in BONUS_MONTHLY_BRACKETS:
        if monthly <= b["limit"]:
            tax = round(bonus * b["rate"] - b["deduction"], 2)
            return {"mode": "单独计税", "tax": tax, "rate": b["rate"],
                    "bracket_monthly": monthly, "net": round(bonus - tax, 2)}
    last = BONUS_MONTHLY_BRACKETS[-1]
    tax = round(bonus * last["rate"] - last["deduction"], 2)
    return {"mode": "单独计税", "tax": tax, "rate": last["rate"],
            "bracket_monthly": monthly, "net": round(bonus - tax, 2)}


def compare_bonus(bonus, taxable_salary, annual_salary=None, annual_social=None,
                  annual_threshold=None, annual_special=None, other_deduction=0):
    """对比年终奖「单独计税」与「并入综合所得」两种方案。"""
    sep = calc_bonus_separate(bonus)

    extra = taxable_salary + bonus
    merged_tax_total, merged_rate = annual_bracket_tax(extra)
    salary_only_tax, _ = annual_bracket_tax(taxable_salary)
    merged_bonus_tax = round(merged_tax_total - salary_only_tax, 2)

    diff = round(sep["tax"] - merged_bonus_tax, 2)

    if diff > 0:
        better = "并入综合所得"
        save = diff
    elif diff < 0:
        better = "单独计税"
        save = -diff
    else:
        better = "两者相同"
        save = 0.0

    critical = []
    for cp in BONUS_CRITICAL_POINTS:
        if abs(bonus - cp) / cp <= 0.05:
            critical.append(cp)

    return {
        "bonus": bonus,
        "separate": sep,
        "merged": {
            "mode": "并入综合所得",
            "bonus_tax": merged_bonus_tax,
            "total_tax": round(merged_tax_total, 2),
            "rate": merged_rate,
            "net_bonus": round(bonus - merged_bonus_tax, 2),
        },
        "diff": diff,
        "better_plan": better,
        "save_amount": round(save, 2),
        "critical_points_nearby": critical,
        "policy_ref": BONUS_POLICY_REF,
        "note": ("单独计税：奖金÷12 定档；并入综合：奖金全额计入综合所得按年累进。"
                 + ("⚠️ 接近临界点 %s，跨档后可能多发反而少拿" % critical if critical else "")),
    }


# ══════════════════════════════════════════════════════════════
# 模块 C：三类所得
# ══════════════════════════════════════════════════════════════
def calc_other_income(income_type, amount, already_withheld=0):
    """劳务报酬 / 稿酬 / 特许权使用费的收入额折算与年度税负。

    income_type: labor / author / royalty
    already_withheld: 已预扣预缴税额（用于算应补/应退）
    """
    if income_type not in INCOME_TYPES:
        return None, ["❌ 不支持的所得类型：%s" % income_type]
    spec = INCOME_TYPES[income_type]

    if income_type in ("labor", "royalty"):
        income_amount = (amount - 800) if amount <= 4000 else amount * 0.8
    else:  # author = 80% × 70%
        income_amount = ((amount - 800) if amount <= 4000 else amount * 0.8) * 0.7
    income_amount = round(max(0, income_amount), 2)

    tax, rate = annual_bracket_tax(income_amount)

    return {
        "type": income_type,
        "type_name": spec["name"],
        "gross": amount,
        "income_amount": income_amount,
        "rule_note": spec["note"],
        "annual_tax_on_this": tax,
        "tax_rate_used": f"{rate*100:.0f}%" if income_amount > 0 else "0%",
        "already_withheld": already_withheld,
        "to_supplement": round(max(0, tax - already_withheld), 2),
        "disclaimer": DISCLAIMER,
    }, None


# ══════════════════════════════════════════════════════════════
# 模块 D：年度汇算试算
# ══════════════════════════════════════════════════════════════
def annual_reconciliation(total_income, social_insurance=0, special_deductions=None,
                          other_deduction=0, prepaid_tax=0, serious_illness=0):
    """综合所得年度汇算：应补(退)税额估算。

    total_income: 全年综合所得收入额合计（已按各所得类型折算后的金额）
    social_insurance: 全年三险一金个人缴纳合计
    special_deductions: dict，如 {"children": 2, "housing_loan": 1}
    prepaid_tax: 全年已预缴税额
    """
    special_deductions = special_deductions or {}
    special_total = 0.0
    breakdown = []
    for key, qty in special_deductions.items():
        if key not in SPECIAL_DEDUCTIONS:
            continue
        spec = SPECIAL_DEDUCTIONS[key]
        if spec.get("per_child"):
            amt = spec["monthly"] * 12 * int(qty)
            label = "%s ×%d人" % (spec["name"], int(qty))
        else:
            amt = spec["monthly"] * 12
            label = spec["name"]
        special_total += amt
        breakdown.append({"item": label, "annual": amt})

    if serious_illness:
        breakdown.append({"item": "大病医疗", "annual": min(serious_illness, 80000)})
        special_total += min(serious_illness, 80000)

    taxable = max(0, total_income - ANNUAL_THRESHOLD - social_insurance
                  - special_total - other_deduction)
    tax_due, rate = annual_bracket_tax(taxable)

    balance = round(prepaid_tax - tax_due, 2)
    if balance > 0:
        result_label = "可退税"
    elif balance < 0:
        result_label = "需补税"
    else:
        result_label = "不退不补"

    return {
        "total_income": round(total_income, 2),
        "deductions": {
            "basic": ANNUAL_THRESHOLD,
            "social_insurance": round(social_insurance, 2),
            "special_total": round(special_total, 2),
            "special_breakdown": breakdown,
            "other": round(other_deduction, 2),
        },
        "taxable_income": round(taxable, 2),
        "tax_due": tax_due,
        "tax_rate_used": f"{rate*100:.0f}%" if taxable > 0 else "0%",
        "prepaid_tax": round(prepaid_tax, 2),
        "balance": balance,
        "result": result_label,
        "policy_refs": sorted({v["ref"] for v in SPECIAL_DEDUCTIONS.values() if "ref" in v}),
        "disclaimer": DISCLAIMER,
    }


def list_supported_cities(index=None):
    index = index or load_index()
    rows = []
    for code, meta in list_cities(index).items():
        rows.append({"code": code, "province": meta.get("province", "")})
    return rows


if __name__ == "__main__":
    print("=== 引擎自检 ===")
    print("支持城市数:", len(list_supported_cities()))
    r, e = calc_salary_tax(15000, city_code="beijing", bonus_amount=36000)
    print("北京月薪1.5万:", "OK" if not e else e, r["tax"] if r else "")
