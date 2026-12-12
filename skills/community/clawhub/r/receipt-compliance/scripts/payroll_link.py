#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
报销额 ↔ 税前扣除联动（v4.6.0）

财务一岗多责：报销与算薪在同一工具内对账。
把台账里的报销数据转成算税扣除输入，并可对比「扣除前后」个税差异：

  LedgerDB 报销数据（指定月份/费用类目）
      → 归集可抵扣进项 / 应税补贴（subsidy_tax 标注）
      → 作为专项扣除或税前扣除输入传给 PayrollTaxEngine
      → 输出对账报告（报销额、扣除额、税额变化）

设计约束：
- 纯本地计算，无外部 API（#9）；复用现有 LedgerDB / payroll_tax / subsidy_tax
- 数据库默认为 ~/.workbuddy/output/，不污染仓库（#5）
- 仅技术测算，不构成税务建议
"""

import argparse
import json
import sys
from decimal import Decimal
from pathlib import Path
from typing import Any, Dict, List, Optional

from ledger_db import LedgerDB
from payroll_tax import Employee, PayrollTaxEngine, money, D
from subsidy_tax import SubsidyAnnotator

DEFAULT_DB_PATH = Path.home() / ".workbuddy" / "output" / "receipt_ledger.db"


class PayrollLink:
    """报销 ↔ 算税联动"""

    def __init__(self, db_path: Optional[str] = None,
                 rules_path: Optional[str] = None):
        self.db = LedgerDB(db_path)
        self.engine = PayrollTaxEngine(rules_path=rules_path)
        self.annotator = SubsidyAnnotator()

    def collect_expenses(self, month: Optional[str] = None,
                         direction: str = "input") -> Dict[str, Any]:
        """从台账归集报销数据：可抵扣进项税额、费用总额、按类目分组"""
        rows = self.db.query_invoices(direction=direction)
        if month:
            rows = [r for r in rows if (r.get("month") or "").startswith(month)]
        total = Decimal("0")
        deductible = Decimal("0")
        by_category: Dict[str, float] = {}
        detail: List[Dict[str, Any]] = []
        for r in rows:
            amt = D(r.get("total") or r.get("amount") or 0)
            ded = D(r.get("vat_deduction_amount") or 0)
            total += amt
            deductible += ded
            cat = r.get("expense_category") or "未分类"
            by_category[cat] = by_category.get(cat, 0.0) + float(amt)
            # 对每笔做补贴税务标注
            label = self.annotator.annotate_item(
                f"{cat} {r.get('seller_name') or ''}", float(amt))
            detail.append({
                "invoice_number": r.get("invoice_number"),
                "category": cat,
                "amount": money(amt),
                "vat_deductible": money(ded),
                "subsidy_label": label["label"],
                "taxable_subsidy": label["taxable_amount"],
            })
        return {
            "month": month,
            "count": len(rows),
            "total_amount": money(total),
            "total_vat_deductible": money(deductible),
            "by_category": {k: round(v, 2) for k, v in by_category.items()},
            "detail": detail,
        }

    def reconcile(self, emp: Employee, month: Optional[str] = None,
                  as_special_deduction: bool = False) -> Dict[str, Any]:
        """
        对账：报销额作为税前扣除输入，对比扣除前后个税。

        as_special_deduction=True：把「应税补贴金额」并入该月专项附加扣除口径重算。
        （注：真实专项附加扣除有法定标准，此处仅测算"报销补贴并入工资"的影响，
          把补贴额当作当月额外扣除/计税口径，供财务核对，非申报口径。）
        """
        expenses = self.collect_expenses(month)
        # 基准：原员工
        base = self.engine.calculate_person(emp)
        # 影响：应税补贴合计（这部分本应并入工资）
        taxable_subsidy = round(sum(
            float(d["taxable_subsidy"]) for d in expenses["detail"]
            if d["taxable_subsidy"] is not None), 2)

        after = base
        extra = None
        if as_special_deduction and taxable_subsidy > 0:
            # 构造一名「补贴并入工资」的员工：把补贴额加到当月工资，重算全年
            salary = emp.salary_at(emp.start_month)
            if isinstance(emp.monthly_salary, list):
                new_salary = list(emp.monthly_salary)
                idx = emp.start_month - 1
                if 0 <= idx < len(new_salary):
                    new_salary[idx] = float(new_salary[idx]) + taxable_subsidy
                else:
                    new_salary.append(float(salary) + taxable_subsidy)
            else:
                new_salary = float(emp.monthly_salary) + taxable_subsidy
            emp_after = Employee(
                name=emp.name, city=emp.city, monthly_salary=new_salary,
                special_additional_monthly=emp.special_additional_monthly,
                other_deduction_monthly=emp.other_deduction_monthly,
                social_base=emp.social_base, start_month=emp.start_month,
                exempt_monthly=emp.exempt_monthly)
            after = self.engine.calculate_person(emp_after)
            extra = {
                "name": emp_after.name,
                "monthly_salary_adjusted": new_salary,
            }

        base_tax = base["annual"]["total_tax"]
        after_tax = after["annual"]["total_tax"]
        return {
            "employee": emp.name,
            "month": month,
            "expenses": expenses,
            "taxable_subsidy_amount": taxable_subsidy,
            "before": {"annual_tax": base_tax, "annual_income": base["annual"]["total_income"]},
            "after": {"annual_tax": after_tax, "annual_income": after["annual"]["total_income"]},
            "tax_delta": round(after_tax - base_tax, 2),
            "assumption": extra,
            "disclaimer": "本对账为技术测算，专项附加扣除以税法规定为准，不构成税务建议",
        }

    def close(self):
        self.db.close()


def main():
    parser = argparse.ArgumentParser(description="报销额 ↔ 税前扣除联动对账")
    parser.add_argument("--db", help=f"台账数据库（默认 {DEFAULT_DB_PATH}）")
    parser.add_argument("--cmd", default="collect", help="collect / reconcile")
    parser.add_argument("--month", help="统计月份 YYYY-MM")
    parser.add_argument("--name", default="试算员工", help="员工姓名（reconcile）")
    parser.add_argument("--salary", type=float, default=10000, help="月工资（reconcile）")
    parser.add_argument("--city", default="beijing", help="城市")
    parser.add_argument("--merge-subsidy", action="store_true",
                        help="将应税补贴并入工资重算个税（reconcile）")
    parser.add_argument("--output", help="输出 JSON 路径")
    args = parser.parse_args()

    link = PayrollLink(args.db)
    if args.cmd == "reconcile":
        emp = Employee(args.name, args.city, args.salary)
        result = link.reconcile(emp, args.month, args.merge_subsidy)
    else:
        result = link.collect_expenses(args.month)
    link.close()
    text = json.dumps(result, ensure_ascii=False, indent=2)
    if args.output:
        Path(args.output).write_text(text, encoding="utf-8")
        print(f"结果已保存：{args.output}")
    else:
        print(text)


if __name__ == "__main__":
    main()
