#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
plausibility_score.py -- 合理性评分模块（v0.4.0）

基于 issue 数量/严重级/域覆盖计算 0-100 合理性评分，输出到 QC 报告 summary 段。
纯本地、确定性、不联网。
"""
import os
import sys
import json

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

from datacheck_build import compute_plausibility_score, PLAUSIBILITY_SEVERITY_WEIGHTS


def generate_qc_summary(issues, domains_checked, output_path=None):
    """生成 QC 报告 summary 段。

    参数：
      issues         : issue 列表
      domains_checked: 已检查的域列表
      output_path    : 输出 JSON 文件路径（可选）

    返回：summary 字典
    """
    score = compute_plausibility_score(issues, domains_checked)

    n_err = sum(1 for i in issues if i.get('severity') == 'Error')
    n_warn = sum(1 for i in issues if i.get('severity') == 'Warning')
    n_info = sum(1 for i in issues if i.get('severity') == 'Info')

    # 按域统计
    by_domain = {}
    for i in issues:
        dom = i.get('domain', 'UNKNOWN')
        if dom not in by_domain:
            by_domain[dom] = {'Error': 0, 'Warning': 0, 'Info': 0}
        sev = i.get('severity', 'Warning')
        by_domain[dom][sev] = by_domain[dom].get(sev, 0) + 1

    # 按规则统计
    by_rule = {}
    for i in issues:
        rid = i.get('rule_id', 'UNKNOWN')
        by_rule[rid] = by_rule.get(rid, 0) + 1

    summary = {
        'plausibility_score': score,
        'grade': _score_grade(score),
        'total_issues': len(issues),
        'severity_breakdown': {'Error': n_err, 'Warning': n_warn, 'Info': n_info},
        'domains_checked': domains_checked,
        'issues_by_domain': by_domain,
        'issues_by_rule': by_rule,
    }

    if output_path:
        os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(summary, f, ensure_ascii=False, indent=2)

    return summary


def _score_grade(score):
    """将 0-100 分数转换为等级。"""
    if score >= 90:
        return 'A (优秀)'
    elif score >= 75:
        return 'B (良好)'
    elif score >= 60:
        return 'C (合格)'
    elif score >= 40:
        return 'D (需改进)'
    else:
        return 'F (不合格)'


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser(description="合理性评分计算器")
    ap.add_argument("--issues", required=True, help="qc_issues.csv 路径")
    ap.add_argument("--domains", required=True, help="已检查域列表，逗号分隔")
    ap.add_argument("--out", default="out/qc/qc_report.json", help="输出报告路径")
    args = ap.parse_args()

    from datacheck_build import _read_csv
    issues = _read_csv(args.issues)
    domains = [d.strip().upper() for d in args.domains.split(',') if d.strip()]

    summary = generate_qc_summary(issues, domains, args.out)
    print(f"合理性评分: {summary['plausibility_score']}/100 ({summary['grade']})")
    print(f"  Error: {summary['severity_breakdown']['Error']}")
    print(f"  Warning: {summary['severity_breakdown']['Warning']}")
    print(f"[完成] 报告已写出：{args.out}")
