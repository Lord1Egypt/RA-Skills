#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
工资薪金个税累计预扣引擎（v4.6.0）

算法（国家税务总局公告 2018 年第 61 号，居民个人工资薪金）：
  累计预扣预缴应纳税所得额 = 累计收入 − 累计减除费用(5000×任职月数)
                            − 累计专项扣除(三险一金个人部分)
                            − 累计专项附加扣除 − 累计其他扣除
  本期应预扣预缴税额 = 累计应纳税所得额 × 预扣率 − 速算扣除数 − 累计已预扣税额
  本期为负值时暂不退税（记 0），年度汇算清缴时结算。

设计约束：
- 独立实现查表累进引擎，数据包结构对齐 dgngjx tax_2026.yaml 但独立维护、可互导（#9 自研优先）
- 纯计算无外部 API；金额用 Decimal 保证与工资条零差异
- 内置 10 组自检样例；人数/月数规模保护，不拖累设备（#10）
"""

import argparse
import json
import sys
from dataclasses import dataclass, field
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from typing import Any, Dict, List, Optional, Union

from yaml_lite import load_yaml

DEFAULT_RULES_PATH = Path(__file__).resolve().parent.parent / "references" / "payroll_tax_rules.yaml"
MAX_EMPLOYEES = 5000  # 规模保护：单次最多 5000 人，超出提示分批处理（#10）


def D(x: Any) -> Decimal:
    return Decimal(str(x if x is not None else 0))


def money(x: Any) -> float:
    """按分四舍五入，输出 float"""
    return float(D(x).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


@dataclass
class Employee:
    """单个员工的算薪输入"""
    name: str
    city: str = "beijing"
    # monthly_salary: 固定月薪（数值）或逐月工资列表（长度覆盖 1-12 月）
    monthly_salary: Union[float, List[float]] = 0.0
    special_additional_monthly: float = 0.0  # 专项附加扣除（元/月）
    other_deduction_monthly: float = 0.0     # 依法确定的其他扣除（元/月）
    social_base: Optional[float] = None      # 手动指定社保基数；None=按当月工资 clamp
    start_month: int = 1                     # 当年入职月份（1-12），影响累计减除费用月数
    exempt_monthly: float = 0.0              # 免税收入（元/月）

    def salary_at(self, month: int) -> float:
        if isinstance(self.monthly_salary, list):
            idx = min(max(month - 1, 0), len(self.monthly_salary) - 1) if self.monthly_salary else 0
            return float(self.monthly_salary[idx])
        return float(self.monthly_salary)


class PayrollTaxEngine:
    """累计预扣法查表引擎"""

    def __init__(self, rules: Optional[Dict[str, Any]] = None,
                 rules_path: Optional[str] = None):
        self.rules = rules if rules is not None else load_yaml(
            rules_path or str(DEFAULT_RULES_PATH))
        self._validate()

    def _validate(self):
        iit = self.rules.get("individual_income_tax") or {}
        if not iit.get("brackets"):
            raise ValueError("数据包缺少 individual_income_tax.brackets，请检查 payroll_tax_rules.yaml")
        self.monthly_threshold = D(iit.get("monthly_threshold", 5000))
        self.brackets = []
        for b in iit["brackets"]:
            self.brackets.append({
                "limit": D(b.get("limit")),
                "rate": D(b.get("rate")),
                "deduction": D(b.get("deduction", 0)),
            })
        # 按上限升序兜底排序
        self.brackets.sort(key=lambda x: x["limit"])

    # ---------- 查表 ----------
    def lookup_bracket(self, taxable: Decimal) -> Dict[str, Decimal]:
        """累计应纳税所得额 → (预扣率, 速算扣除数)"""
        for b in self.brackets:
            if taxable <= b["limit"]:
                return {"rate": b["rate"], "deduction": b["deduction"], "limit": b["limit"]}
        return {"rate": self.brackets[-1]["rate"],
                "deduction": self.brackets[-1]["deduction"],
                "limit": self.brackets[-1]["limit"]}

    # ---------- 社保 ----------
    def _city_rate(self, city: str) -> Dict[str, Decimal]:
        rates = self.rules.get("insurance_rates") or {}
        personal = dict(rates.get("default", {}).get("personal", {}) or {})
        override = (rates.get("overrides", {}) or {}).get(city, {}) or {}
        personal.update(override.get("personal", {}) or {})
        return {k: D(v) for k, v in personal.items()}

    def social_insurance(self, city: str, salary: float,
                         base: Optional[float] = None) -> Dict[str, Any]:
        """计算个人三险一金：按各险种上下限 clamp 缴费基数 × 个人缴费率"""
        bases = (self.rules.get("social_insurance_bases", {}) or {}).get(city) or {}
        rates = self._city_rate(city)
        items: Dict[str, float] = {}
        total = Decimal("0")
        base_used: Dict[str, float] = {}
        for kind, rate in rates.items():
            rng = bases.get(kind) or {}
            lo = D(rng.get("lower", 0))
            hi = D(rng.get("upper", salary))
            contrib_base = D(base) if base is not None else D(salary)
            contrib_base = max(lo, min(hi, contrib_base))
            val = (contrib_base * rate).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
            items[kind] = float(val)
            base_used[kind] = float(contrib_base)
            total += val
        return {
            "city": city,
            "base_by_kind": base_used,
            "personal_by_kind": items,
            "personal_total": money(total),
        }

    # ---------- 逐月累计预扣 ----------
    def calculate_person(self, emp: Employee,
                         months: Optional[List[int]] = None) -> Dict[str, Any]:
        """对单个员工计算逐月预扣明细 + 年度曲线"""
        months = months or list(range(1, 13))
        monthly: List[Dict[str, Any]] = []
        cum_income = Decimal("0")
        cum_basic = Decimal("0")
        cum_social = Decimal("0")
        cum_special = Decimal("0")
        cum_other = Decimal("0")
        cum_exempt = Decimal("0")
        cum_withheld = Decimal("0")

        for m in months:
            if not 1 <= m <= 12:
                raise ValueError(f"月份必须在 1-12，收到 {m}")
            salary = D(emp.salary_at(m))
            # 累计减除费用 = 5000 × 当年截至本月的任职月数（cm_basic 逐月累加 5000 即可）
            # 注意：不能在这里乘月数后再累加，否则累计值被平方放大（曾致税基冲 0）
            basic = self.monthly_threshold
            social = self.social_insurance(
                emp.city, float(salary),
                emp.social_base if emp.social_base is not None else None)
            social_d = D(social["personal_total"])
            special = D(emp.special_additional_monthly)
            other = D(emp.other_deduction_monthly)
            exempt = D(emp.exempt_monthly)

            cum_income += salary
            cum_basic += basic
            cum_social += social_d
            cum_special += special
            cum_other += other
            cum_exempt += exempt

            taxable = cum_income - cum_exempt - cum_basic - cum_social - cum_special - cum_other
            taxable = max(Decimal("0"), taxable)
            bracket = self.lookup_bracket(taxable)
            cum_tax = max(Decimal("0"), taxable * bracket["rate"] - bracket["deduction"])
            current = cum_tax - cum_withheld
            refund_flag = False
            if current < 0:
                refund_flag = True  # 累计多扣，本月不退，年度汇算结算
                current = Decimal("0")
            cum_withheld += current

            monthly.append({
                "month": m,
                "salary": money(salary),
                "social_personal": money(social_d),
                "basic_deduction": money(basic),
                "special_additional": money(special),
                "other_deduction": money(other),
                "exempt_income": money(exempt),
                "cum_income": money(cum_income),
                "cum_deduction": money(cum_basic + cum_social + cum_special + cum_other + cum_exempt),
                "cum_taxable": money(taxable),
                "rate": float(bracket["rate"]),
                "quick_deduction": money(bracket["deduction"]),
                "cum_tax": money(cum_tax),
                "current_withhold": money(current),
                "refund_pending": refund_flag,
            })

        total_income = money(cum_income)
        total_tax = money(cum_withheld)
        return {
            "name": emp.name,
            "city": emp.city,
            "monthly": monthly,
            "annual": {
                "total_income": total_income,
                "total_tax": total_tax,
                "total_social_personal": money(cum_social),
                "total_deduction": money(cum_basic + cum_social + cum_special + cum_other + cum_exempt),
                "annual_taxable": money(max(Decimal("0"),
                                            cum_income - cum_exempt - cum_basic - cum_social
                                            - cum_special - cum_other)),
                "effective_rate": (round(total_tax / total_income, 6) if total_income else 0.0),
            },
            # 年度曲线：累计税额 + 每月税额，供前端绘图
            "curve": [
                {"month": r["month"], "cumulative_tax": r["cum_tax"],
                 "monthly_tax": r["current_withhold"]} for r in monthly
            ],
        }

    def calculate(self, employees: List[Employee],
                  months: Optional[List[int]] = None) -> Dict[str, Any]:
        """批量试算，含规模保护"""
        if len(employees) > MAX_EMPLOYEES:
            raise ValueError(
                f"单次试算人数 {len(employees)} 超过上限 {MAX_EMPLOYEES}，"
                f"请分批处理后合并，避免占用过多内存（#10）")
        results = [self.calculate_person(e, months) for e in employees]
        return {
            "count": len(results),
            "results": results,
            "summary": {
                "total_income": money(sum(D(r["annual"]["total_income"]) for r in results)),
                "total_tax": money(sum(D(r["annual"]["total_tax"]) for r in results)),
            },
        }

    # ---------- 数据包互导 ----------
    def import_dgngjx(self, path: str) -> int:
        """从 dgngjx tax_2026.yaml 导入数据包（覆盖当前 rules），返回导入城市数"""
        data = load_yaml(path)
        if not data.get("individual_income_tax", {}).get("brackets"):
            raise ValueError("目标文件不是有效的 dgngjx 个税数据包")
        self.rules = data
        self._validate()
        return len(data.get("social_insurance_bases", {}) or {})

    def export_rules(self, path: str) -> str:
        """导出当前数据包为 JSON（便于对接其他系统）"""
        out = Path(path)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(self.rules, ensure_ascii=False, indent=2), encoding="utf-8")
        return str(out)


# ============ 自检：10 组工资条零差异 ============
def _reference_withhold(taxable: Decimal) -> Decimal:
    """独立参考实现（硬编码 7 级税率，不走引擎查表），用于交叉验证"""
    if taxable <= D(36000):
        return taxable * D("0.03")
    if taxable <= D(144000):
        return taxable * D("0.10") - D(2520)
    if taxable <= D(300000):
        return taxable * D("0.20") - D(16920)
    if taxable <= D(420000):
        return taxable * D("0.25") - D(31920)
    if taxable <= D(660000):
        return taxable * D("0.30") - D(52920)
    if taxable <= D(960000):
        return taxable * D("0.35") - D(85920)
    return taxable * D("0.45") - D(181920)


def self_test() -> Dict[str, Any]:
    """10 组样例：逐月税额与全年总额对齐独立参考实现，零差异"""
    engine = PayrollTaxEngine()
    cases = [
        Employee("北京-固定1万", "beijing", 10000),
        Employee("北京-固定2万", "beijing", 20000),
        Employee("成都-低薪5千", "chengdu", 5000),
        Employee("上海-3万含专项2千", "shanghai", 30000, special_additional_monthly=2000),
        Employee("深圳-1.5万", "shenzhen", 15000),
        Employee("杭州-2.5万含专项1千", "hangzhou", 25000, special_additional_monthly=1000),
        Employee("北京-半年涨薪", "beijing", [10000] * 6 + [20000] * 6),
        Employee("广州-8千", "guangzhou", 8000),
        Employee("武汉-7月入职", "wuhan", 12000, start_month=7),
        Employee("北京-5万高薪", "beijing", 50000),
    ]
    passed = 0
    details: List[Dict[str, Any]] = []
    for emp in cases:
        months = list(range(emp.start_month, 13))
        res = engine.calculate_person(emp, months)
        # 独立复核：完全不读引擎输出的 cum_taxable，从原始输入按公式重算累计链
        cum_income = Decimal("0")
        cum_basic = Decimal("0")
        cum_social = Decimal("0")
        cum_special = Decimal("0")
        cum_withheld_ref = Decimal("0")
        ok = True
        for m in months:
            salary = D(emp.salary_at(m))
            soc = engine.social_insurance(emp.city, float(salary), emp.social_base)
            cum_income += salary
            cum_basic += D(5000)                       # 每月 5000，逐月累加
            cum_social += D(soc["personal_total"])
            cum_special += D(emp.special_additional_monthly)
            cum_basic_ref = D(5000) * (m - emp.start_month + 1)
            assert cum_basic == cum_basic_ref, "累计减除费用累计链错误"
            taxable = max(Decimal("0"), cum_income - cum_basic - cum_social
                          - cum_special - D(emp.other_deduction_monthly)
                          - D(emp.exempt_monthly))
            expect_cum = max(Decimal("0"), _reference_withhold(taxable))
            expect_current = max(Decimal("0"), expect_cum - cum_withheld_ref)
            cum_withheld_ref += expect_current
            row = res["monthly"][months.index(m)]
            if (money(expect_current) != row["current_withhold"]
                    or money(expect_cum) != row["cum_tax"]
                    or money(taxable) != row["cum_taxable"]):
                ok = False
                break
        details.append({
            "name": emp.name,
            "months": len(res["monthly"]),
            "total_tax": res["annual"]["total_tax"],
            "pass": ok,
        })
        if ok:
            passed += 1
    return {"total": len(cases), "passed": passed, "all_pass": passed == len(cases),
            "details": details}


def main():
    parser = argparse.ArgumentParser(description="工资薪金个税累计预扣引擎")
    parser.add_argument("cmd", nargs="?", default="calc",
                        help="calc / self-test / import-dgngjx / export / social")
    parser.add_argument("--rules", help="数据包路径（默认 references/payroll_tax_rules.yaml）")
    parser.add_argument("--salary", type=float, help="月工资（calc 模式）")
    parser.add_argument("--city", default="beijing", help="城市代码（默认 beijing）")
    parser.add_argument("--special", type=float, default=0.0, help="专项附加扣除（元/月）")
    parser.add_argument("--months", default="1-12", help="计算月份，如 1-12 或 7-12")
    parser.add_argument("--src", help="import-dgngjx 的源文件路径")
    parser.add_argument("--output", help="export / calc 输出路径")
    args = parser.parse_args()

    if args.cmd == "self-test":
        print(json.dumps(self_test(), ensure_ascii=False, indent=2))
        return
    if args.cmd == "import-dgngjx":
        if not args.src:
            parser.error("import-dgngjx 需要 --src 指向 dgngjx 的 tax_2026.yaml")
        eng = PayrollTaxEngine(rules_path=args.rules)
        n = eng.import_dgngjx(args.src)
        print(f"导入成功：{n} 个城市；导出到 {eng.export_rules(args.output or 'payroll_tax_rules_imported.json')}")
        return
    if args.cmd == "social":
        eng = PayrollTaxEngine(rules_path=args.rules)
        print(json.dumps(eng.social_insurance(args.city, args.salary or 0), ensure_ascii=False, indent=2))
        return
    if args.cmd == "export":
        eng = PayrollTaxEngine(rules_path=args.rules)
        print(eng.export_rules(args.output or "payroll_tax_rules_export.json"))
        return
    # calc
    if args.salary is None:
        parser.error("calc 需要 --salary")
    a, _, b = args.months.partition("-")
    months = list(range(int(a), int(b or a) + 1))
    eng = PayrollTaxEngine(rules_path=args.rules)
    emp = Employee("试算", args.city, args.salary, special_additional_monthly=args.special)
    result = eng.calculate_person(emp, months)
    text = json.dumps(result, ensure_ascii=False, indent=2)
    if args.output:
        Path(args.output).write_text(text, encoding="utf-8")
        print(f"结果已保存：{args.output}")
    else:
        print(text)


if __name__ == "__main__":
    main()
