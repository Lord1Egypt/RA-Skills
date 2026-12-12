#!/usr/bin/env python3
"""tax_policy.py - 个税政策口径常量（数据与引擎分离）

所有政策数值集中在此，便于后续版本更新时只改这一处。
政策依据：
- 《中华人民共和国个人所得税法》及实施条例
- 财税〔2018〕164号 / 财政部 税务总局公告2023年第30号（年终奖单独计税延续至2027-12-31）
- 个人所得税专项附加扣除暂行办法（国发〔2018〕41号）
"""

# ── 综合所得（年度）7 级超额累进 ─────────────────────────────
ANNUAL_THRESHOLD = 60000          # 基本减除费用 6万/年
MONTHLY_THRESHOLD = 5000          # 月度起征点

BRACKETS_ANNUAL = [
    {"limit": 36000,     "rate": 0.03, "deduction": 0},
    {"limit": 144000,    "rate": 0.10, "deduction": 2520},
    {"limit": 300000,    "rate": 0.20, "deduction": 16920},
    {"limit": 420000,    "rate": 0.25, "deduction": 31920},
    {"limit": 660000,    "rate": 0.30, "deduction": 52920},
    {"limit": 960000,    "rate": 0.35, "deduction": 85920},
    {"limit": 999999999, "rate": 0.45, "deduction": 181920},
]

# ── 年终奖单独计税：以全年一次性奖金除以 12 的商数定档 ─────────
BONUS_MONTHLY_BRACKETS = [
    {"limit": 3000,      "rate": 0.03, "deduction": 0},
    {"limit": 12000,     "rate": 0.10, "deduction": 210},
    {"limit": 25000,     "rate": 0.20, "deduction": 1410},
    {"limit": 35000,     "rate": 0.25, "deduction": 2660},
    {"limit": 55000,     "rate": 0.30, "deduction": 4410},
    {"limit": 80000,     "rate": 0.35, "deduction": 7160},
    {"limit": 99999999,  "rate": 0.45, "deduction": 15160},
]

# 年终奖单独计税临界点（"无效区间"下限，超过反而少拿）
BONUS_CRITICAL_POINTS = [36000, 144000, 300000, 420000, 660000, 960000]
BONUS_POLICY_REF = "财政部 税务总局公告2023年第30号（执行至2027-12-31）"

# ── 三类所得的费用扣除规则 ────────────────────────────────────
# 劳务报酬 / 稿酬 / 特许权使用费：并入综合所得前按收入额打折
INCOME_TYPES = {
    "salary":        {"name": "工资薪金",   "income_ratio": 1.0,  "note": "全额计入"},
    "labor":         {"name": "劳务报酬",   "income_ratio": 0.8,  "note": "收入≤4000减800，>4000按80%"},
    "author":        {"name": "稿酬所得",   "income_ratio": 0.56, "note": "80%×70%"},
    "royalty":       {"name": "特许权使用费", "income_ratio": 0.8, "note": "收入≤4000减800，>4000按80%"},
}

# ── 专项附加扣除标准（月度，元）──────────────────────────────
SPECIAL_DEDUCTIONS = {
    "children":      {"name": "子女教育",     "monthly": 2000, "per_child": True,
                      "ref": "国发〔2018〕41号"},
    "continuing_edu":{"name": "继续教育",     "monthly": 400,  "per_child": False,
                      "ref": "国发〔2018〕41号"},
    "serious_illness":{"name":"大病医疗",     "monthly": 0,    "per_child": False,
                      "note": "年度限额8万，汇算时据实扣", "ref": "国发〔2018〕41号"},
    "housing_loan":  {"name": "住房贷款利息", "monthly": 1000, "per_child": False,
                      "ref": "国发〔2018〕41号"},
    "housing_rent":  {"name": "住房租金",     "monthly": 1500, "per_child": False,
                      "note": "按城市规模分800/1100/1500三档", "ref": "国发〔2018〕41号"},
    "elderly":       {"name": "赡养老人",     "monthly": 3000, "per_child": False,
                      "note": "独生子女3000，非独生分摊上限1500", "ref": "国发〔2018〕41号"},
}

# ── 其他扣除 ─────────────────────────────────────────────────
OTHER_DEDUCTIONS = {
    "basic":      {"name": "基本减除费用", "annual": 60000},
    "social_ins": {"name": "三险一金个人缴纳", "annual": None},   # 由五险一金引擎给出
    "commercial": {"name": "个人养老金/商业健康险", "annual": 12000, "optional": True},
}

DISCLAIMER = ("本结果为估算，仅供参考，不构成税务建议；"
              "实际应纳税额以「个人所得税」APP 及主管税务机关为准。")
