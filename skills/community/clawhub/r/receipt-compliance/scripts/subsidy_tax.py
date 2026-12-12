#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
补贴类目税前税后标注（v4.6.0）

功能：
- 读取 references/subsidy_tax_rules.yaml（YAML 可配，改完即生效）
- 对报销单的每一项按关键词匹配补贴类目，标注「并入工资计税 / 免税限额内 / 视发放形式而定」
- 超出免税限额的部分给出应计税金额提示
- 提供 annotate_expense() 供报销单生成流程调用，也提供 CLI

设计约束：
- 规则外置 YAML，零外部 API（#9），PyYAML 缺失时降级 yaml_lite（#9）
- 纯字符串匹配 + 数值计算，轻量不拖累设备（#10）
- 仅技术标注，不构成税务建议（输出中明确提示）
"""

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

from yaml_lite import load_yaml

DEFAULT_RULES_PATH = Path(__file__).resolve().parent.parent / "references" / "subsidy_tax_rules.yaml"

TREATMENT_LABEL = {
    "exempt": "免税限额内（超出部分并入工资）",
    "taxable": "并入工资计税",
    "conditional": "视发放形式而定（凭票报销免税/现金发放计税）",
}


def _rules(path: Optional[str] = None) -> Dict[str, Any]:
    return load_yaml(path or str(DEFAULT_RULES_PATH))


class SubsidyAnnotator:
    """补贴税务标注器"""

    def __init__(self, rules: Optional[Dict[str, Any]] = None,
                 rules_path: Optional[str] = None):
        self.rules = rules if rules is not None else _rules(rules_path)
        self.items = self.rules.get("subsidies", []) or []
        self.default = self.rules.get("default", {}) or {}
        self.policy_note = self.rules.get("policy_note", "")

    def match(self, text: str) -> Optional[Dict[str, Any]]:
        """按关键词匹配补贴类目；命中多个时取关键词最长者（更精确）"""
        text = text or ""
        best, best_len = None, 0
        for item in self.items:
            for kw in item.get("keywords", []) or []:
                if kw in text and len(kw) > best_len:
                    best, best_len = item, len(kw)
        return best

    def annotate_item(self, name: str, amount: float = 0.0,
                      count: int = 1) -> Dict[str, Any]:
        """标注单个报销项"""
        item = self.match(name)
        if not item:
            return {
                "name": name,
                "category": None,
                "treatment": self.default.get("treatment", "conditional"),
                "label": TREATMENT_LABEL.get(self.default.get("treatment", "conditional"), ""),
                "taxable_amount": None,
                "quota": None,
                "note": self.default.get("note", "未识别类目，请人工判断"),
                "basis": "",
                "matched": False,
            }
        treatment = item.get("treatment", "conditional")
        quota = item.get("monthly_quota", 0) or 0
        taxable: Optional[float] = None
        if treatment == "taxable":
            taxable = round(amount, 2)
        elif treatment == "exempt" and quota > 0:
            # 限额按月×次数；超出部分并入工资
            limit = quota * max(1, count)
            taxable = round(max(0.0, amount - limit), 2)
        elif treatment == "exempt":
            taxable = 0.0
        # conditional 不给出确定金额，交财务判断
        return {
            "name": name,
            "category": item.get("category"),
            "treatment": treatment,
            "label": TREATMENT_LABEL.get(treatment, treatment),
            "taxable_amount": taxable,
            "quota": quota if treatment == "exempt" else None,
            "note": item.get("note", ""),
            "basis": item.get("basis", ""),
            "matched": True,
        }

    def annotate_expense(self, lines: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        标注整张报销单。

        lines: [{"name": "通讯补贴", "amount": 500.0, "count": 1}, ...]
        也兼容 UnifiedInvoice.to_dict() 的字段（remark / seller_name / total）。
        """
        results = []
        for ln in lines:
            name = ln.get("name") or ln.get("remark") or ln.get("expense_category") or ""
            amount = ln.get("amount", ln.get("total", 0)) or 0
            try:
                amount = float(amount)
            except (ValueError, TypeError):
                amount = 0.0
            count = int(ln.get("count", 1) or 1)
            results.append(self.annotate_item(str(name), amount, count))

        total_amount = round(sum(float(ln.get("amount", ln.get("total", 0)) or 0)
                                 for ln in lines), 2)
        known = [r for r in results if r["matched"]]
        taxable_sum = round(sum(r["taxable_amount"] for r in known
                                if r["taxable_amount"] is not None), 2)
        conditional = [r["name"] for r in results if r["treatment"] == "conditional"]
        return {
            "lines": results,
            "summary": {
                "total_amount": total_amount,
                "matched_count": len(known),
                "taxable_amount_hint": taxable_sum,
                "need_manual_review": conditional,
                "policy_note": self.policy_note,
                "disclaimer": "本标注仅依据常见政策与技术规则，不构成税务建议；以当地税务机关规定为准",
            },
        }


def annotate_expense(lines: List[Dict[str, Any]],
                     rules_path: Optional[str] = None) -> Dict[str, Any]:
    """便捷函数：报销单生成流程直接调用"""
    return SubsidyAnnotator(rules_path=rules_path).annotate_expense(lines)


def main():
    parser = argparse.ArgumentParser(description="补贴类目税前税后标注")
    parser.add_argument("--name", help="单个补贴名称（标注单项）")
    parser.add_argument("--amount", type=float, default=0.0, help="金额")
    parser.add_argument("--count", type=int, default=1, help="月数/次数（限额按此计算）")
    parser.add_argument("--file", help="报销单 JSON（数组：name/amount/count）")
    parser.add_argument("--rules", help="规则包路径")
    parser.add_argument("--output", help="输出 JSON 路径")
    args = parser.parse_args()

    ann = SubsidyAnnotator(rules_path=args.rules)
    if args.file:
        lines = json.loads(Path(args.file).read_text(encoding="utf-8"))
        if isinstance(lines, dict):
            lines = lines.get("lines", [lines])
        result = ann.annotate_expense(lines)
    elif args.name:
        result = ann.annotate_item(args.name, args.amount, args.count)
    else:
        parser.error("需要 --name 或 --file")

    text = json.dumps(result, ensure_ascii=False, indent=2)
    if args.output:
        Path(args.output).write_text(text, encoding="utf-8")
        print(f"标注已保存：{args.output}")
    else:
        print(text)


if __name__ == "__main__":
    main()
