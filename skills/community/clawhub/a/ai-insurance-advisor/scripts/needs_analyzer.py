""

import json
import sys
import math

def analyze_risks(age, has_family, has_house_mortgage, existing_coverage, annual_income):
    ""
    risks = {
        "death_risk": {
            "score": 0,
            "description": "",
            "recommendations": []
        },
        "critical_illness_risk": {
            "score": 0,
            "description": "",
            "recommendations": []
        },
        "accident_risk": {
            "score": 0,
            "description": "",
            "recommendations": []
        },
        "hospitalization_risk": {
            "score": 0,
            "description": "",
            "recommendations": []
        }
    }

    if has_family:
        risks["death_risk"]["score"] += 40
        risks["death_risk"]["recommendations"].append("定期寿险：覆盖家庭责任，保护家人")
    if has_house_mortgage:
        risks["death_risk"]["score"] += 30
        risks["death_risk"]["recommendations"].append(f"房贷险：保额建议覆盖剩余房贷余额")
    if age <= 50:
        risks["death_risk"]["score"] += 20
    if existing_coverage.get("定期寿险", 0) == 0:
        risks["death_risk"]["recommendations"].append("优先配置定期寿险，保费低保障高")

    risks["critical_illness_risk"]["score"] = 60 + (1 if age > 35 else 0) * 10 + (1 if age > 45 else 0) * 10
    risks["critical_illness_risk"]["recommendations"].append("重疾险：确诊即赔付，弥补收入损失")
    if existing_coverage.get("重疾险", 0) == 0:
        risks["critical_illness_risk"]["recommendations"].append("建议重疾险保额 = 年收入 × 3-5倍")

    risks["accident_risk"]["score"] = 40 + (1 if age < 40 else 0) * 20
    risks["accident_risk"]["recommendations"].append("意外险：保费低保障高，1年期消费型")
    if existing_coverage.get("意外险", 0) == 0:
        risks["accident_risk"]["recommendations"].append("意外险保额建议：年收入5-10倍")

    risks["hospitalization_risk"]["score"] = 50 + (1 if age > 30 else 0) * 10
    risks["hospitalization_risk"]["recommendations"].append("医疗险：报销高额医疗费用")
    if existing_coverage.get("医疗险", 0) == 0:
        risks["hospitalization_risk"]["recommendations"].append("优先选择保证续保的百万医疗险")

    for risk_name, risk_data in risks.items():
        if risk_data["score"] >= 80:
            risk_data["level"] = "极高"
        elif risk_data["score"] >= 60:
            risk_data["level"] = "高"
        elif risk_data["score"] >= 40:
            risk_data["level"] = "中等"
        else:
            risk_data["level"] = "较低"

    return risks

def _validate_financial_inputs(params):
    ""
    numeric_fields = (
        "annual_income",
        "annual_expense",
        "annual_budget",
        "mortgage_balance",
    )
    for field in numeric_fields:
        if field not in params or params[field] is None:
            continue
        value = params[field]
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise ValueError(f"{field} 必须是数值，收到：{value!r}")
        if not math.isfinite(float(value)):
            raise ValueError(f"{field} 必须是有限数值，收到：{value!r}")
        if value < 0:
            raise ValueError(f"{field} 不能为负数，收到：{value}")

    age = params.get("age")
    if age is not None:
        if isinstance(age, bool) or not isinstance(age, (int, float)):
            raise ValueError(f"age 必须是数值，收到：{age!r}")
        if (
            not math.isfinite(float(age))
            or not float(age).is_integer()
            or not (0 <= age <= 120)
        ):
            raise ValueError(f"age 必须是0-120之间的整数，收到：{age}")
    return params

def _validate_needs_inputs(params):
    ""
    _validate_financial_inputs(params)
    for field in ("age", "annual_income", "annual_expense", "annual_budget"):
        if params.get(field) is None:
            raise ValueError(f"{field} 为必填项")

    if params.get("has_child"):
        child_age = params.get("child_age")
        if (isinstance(child_age, bool) or not isinstance(child_age, int)
                or not 0 <= child_age <= 120):
            raise ValueError("has_child 为 true 时，child_age 必须是 0-120 的整数")

    if params.get("has_house_mortgage") and params.get("mortgage_balance") is None:
        raise ValueError("has_house_mortgage 为 true 时，mortgage_balance 为必填项")

    existing = params.get("existing_coverage")
    if not isinstance(existing, dict):
        raise ValueError("existing_coverage 必须是按险种组织的对象")
    for insurance_type, amount in existing.items():
        if isinstance(amount, bool) or not isinstance(amount, (int, float)):
            raise ValueError(f"已有保障额度 {insurance_type} 必须是数值")
        if not math.isfinite(float(amount)) or amount < 0:
            raise ValueError(f"已有保障额度 {insurance_type} 必须是有限非负数")
    return params

def analyze_needs(age, gender, occupation, has_family, family_members,
                  has_child, child_age, has_house_mortgage, mortgage_balance,
                  annual_income, annual_expense, existing_coverage, annual_budget):
    ""
    _validate_needs_inputs({
        "age": age,
        "annual_income": annual_income,
        "annual_expense": annual_expense,
        "annual_budget": annual_budget,
        "has_child": has_child,
        "child_age": child_age,
        "has_house_mortgage": has_house_mortgage,
        "mortgage_balance": mortgage_balance,
        "existing_coverage": existing_coverage,
    })

    risks = analyze_risks(age, has_family, has_house_mortgage, existing_coverage, annual_income)

    death_coverage_needed = 0
    if has_family:
        death_coverage_needed += annual_expense * 10
    if has_child:
        death_coverage_needed += max(0, 22 - child_age) * 20000
    if has_house_mortgage:
        death_coverage_needed += mortgage_balance
    death_coverage_needed += 200000

    ci_coverage_needed = annual_income * 3
    if age > 40:
        ci_coverage_needed = annual_income * 5

    hospital_coverage_needed = 2000000

    priority_list = []
    if existing_coverage.get("定期寿险", 0) < death_coverage_needed:
        priority_list.append({"type": "定期寿险", "priority": 1, "gap": death_coverage_needed - existing_coverage.get("定期寿险", 0)})
    if existing_coverage.get("重疾险", 0) < ci_coverage_needed:
        priority_list.append({"type": "重疾险", "priority": 2, "gap": ci_coverage_needed - existing_coverage.get("重疾险", 0)})
    hospital_gap = max(
        0, hospital_coverage_needed - existing_coverage.get("医疗险", 0)
    )
    if hospital_gap > 0:
        priority_list.append({"type": "医疗险", "priority": 3, "gap": hospital_gap})

    accident_coverage_needed = annual_income * 5
    accident_gap = max(
        0, accident_coverage_needed - existing_coverage.get("意外险", 0)
    )
    if accident_gap > 0:
        priority_list.append({"type": "意外险", "priority": 4, "gap": accident_gap})

    income_ceiling = annual_income * 0.15
    essential_ceiling = annual_income * 0.10
    budget_cap = annual_budget
    ideal_premium = min(income_ceiling, budget_cap)
    essential_premium = min(essential_ceiling, budget_cap)

    result = {
        "customer_info": {
            "年龄": age,
            "性别": gender,
            "职业": occupation,
            "家庭结构": {
                "已婚": has_family,
                "家庭成员数": family_members,
                "子女": has_child,
                "子女年龄": child_age if has_child else None
            },
            "财务状况": {
                "年收入": annual_income,
                "年支出": annual_expense,
                "房贷余额": mortgage_balance if has_house_mortgage else 0
            },
            "已有保障": existing_coverage,
            "年度预算": annual_budget
        },
        "risk_analysis": risks,
        "coverage_gap": {
            "身故保障缺口": {
                "建议保额": death_coverage_needed,
                "现有保额": existing_coverage.get("定期寿险", 0),
                "保障缺口": max(0, death_coverage_needed - existing_coverage.get("定期寿险", 0))
            },
            "重疾保障缺口": {
                "建议保额": ci_coverage_needed,
                "现有保额": existing_coverage.get("重疾险", 0),
                "保障缺口": max(0, ci_coverage_needed - existing_coverage.get("重疾险", 0))
            },
            "医疗保障建议": {
                "建议保额": hospital_coverage_needed,
                "现有保额": existing_coverage.get("医疗险", 0),
                "保障缺口": max(0, hospital_coverage_needed - existing_coverage.get("医疗险", 0))
            },
            "意外保障建议": {
                "建议保额": annual_income * 5,
                "现有保额": existing_coverage.get("意外险", 0),
                "保障缺口": max(0, annual_income * 5 - existing_coverage.get("意外险", 0))
            }
        },
        "priority_list": priority_list,
        "budget_planning": {
            "建议保费预算": round(ideal_premium, 2),
            "最低保费预算": round(essential_premium, 2),
            "可用预算": annual_budget,
            "收入基准_年保费上限": round(income_ceiling, 2),
            "预算上限": budget_cap,
            "计算口径": "百分比按年收入计算，再与年度预算取较小值",
            "说明": "保障型保费建议不超过年收入 15%（按年收入计算），同时不超过用户给出的年度预算；"
                    "基础保障（寿险+重疾+医疗+意外）约占年收入 10%。"
                    "⚠️ 上述百分比是【规划指引】，不是普适最低值：家庭结构、负债、社保状态、"
                    "已有保单差异很大，实际以用户给出的年度预算与自身情况为准；"
                    "预算不足以覆盖基础保障时，应明示保障缺口而不是硬凑方案"
        },
        "summary": f"{age}岁{'已婚' if has_family else '未婚'}{'有子女' if has_child else ''}，{'家庭经济支柱' if has_family else '个人'}，{'有房贷压力' if has_house_mortgage else '无房贷'}。" \
                   f"建议优先配置：{' '.join([p['type'] for p in priority_list[:2]])}。"
    }

    return result

EXAMPLE_PROFILE = {
    "age": 35,
    "gender": "男",
    "occupation": "企业主",
    "has_family": True,
    "family_members": 4,
    "has_child": True,
    "child_age": 8,
    "has_house_mortgage": True,
    "mortgage_balance": 1500000,
    "annual_income": 500000,
    "annual_expense": 200000,
    "existing_coverage": {"重疾险": 0, "医疗险": 0, "定期寿险": 0, "意外险": 0},
    "annual_budget": 500000
}

def _read_stdin_text():
    ""
    try:
        if sys.stdin is None or sys.stdin.isatty():
            return ""
        return sys.stdin.read() or ""
    except Exception:
        return ""

def main():
    raw = _read_stdin_text().strip()
    if not raw:
        sys.stderr.write("⚠️ 未提供输入，以下为示例数据（示例档案，非真实客户数据）：\n")
        sys.stderr.write(json.dumps(EXAMPLE_PROFILE, ensure_ascii=False, indent=2) + "\n")
        params = EXAMPLE_PROFILE
    else:
        try:
            params = json.loads(raw)
        except Exception as e:
            print(json.dumps({"error": str(e)}, ensure_ascii=False))
            return 1
    try:
        _validate_needs_inputs(params)
    except ValueError as e:
        print(json.dumps({"error": f"输入校验失败：{e}"}, ensure_ascii=False))
        return 1
    try:
        result = analyze_needs(**params)
    except Exception as e:
        print(json.dumps({"error": str(e)}, ensure_ascii=False))
        return 1
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0

if __name__ == "__main__":
    sys.exit(main())