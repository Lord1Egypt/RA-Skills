#!/usr/bin/env python3
"""
OpenClaw Security Guard - Report Generator
Generate security reports in various formats.
"""

import json
from datetime import datetime
from typing import Dict, List, Optional

from utils import (
    VERSION, Colors, get_score_rating, load_i18n, tr,
    load_skill_config_ex, calculate_score, has_incomplete,
)
from audit import run_audit
from scanner import scan_secrets


def generate_report(
    format: str = "table",
    deep: bool = False,
    include_secrets: bool = True
) -> Dict:
    """
    Generate comprehensive security report.

    Args:
        format: Output format (table, json, md)
        deep: Include deep scan
        include_secrets: Include secret scan results

    Returns:
        Dict with report data
    """
    audit_results = run_audit(deep=deep)
    skill_config, _ = load_skill_config_ex()
    weights = skill_config.get("scoring", {}).get("weights", {
        "critical": 25, "high": 15, "medium": 8, "low": 3, "info": 0,
    })

    all_findings = list(audit_results["findings"])
    secrets_results = None
    if include_secrets:
        secrets_results = scan_secrets(deep=deep)
        all_findings.extend(secrets_results["findings"])

    # 统一评分入口：按规则 ID 去重，避免频道数量影响分数
    score = calculate_score(all_findings, weights)
    rating, emoji = get_score_rating(score)

    summary = dict(audit_results["summary"])
    if secrets_results:
        for severity in ("critical", "high", "medium", "low"):
            summary[severity] = (
                summary.get(severity, 0)
                + secrets_results["summary"].get(severity, 0)
            )
        summary["incomplete"] = (
            summary.get("incomplete", 0)
            + secrets_results["summary"].get("incomplete", 0)
        )

    report = {
        "version": VERSION,
        "timestamp": datetime.now().isoformat(),
        "score": score,
        "rating": rating,
        "emoji": emoji,
        "summary": summary,
        "incomplete": has_incomplete(all_findings),
        "audit_findings": audit_results["findings"],
    }
    if secrets_results:
        report["secrets_findings"] = secrets_results["findings"]
        report["secrets_summary"] = secrets_results["summary"]
        report["secrets_skipped"] = secrets_results.get("skipped", [])
    return report


def format_json(report: Dict) -> str:
    """Format report as JSON."""
    return json.dumps(report, indent=2, ensure_ascii=False)


def format_markdown(report: Dict, i18n: Dict = None) -> str:
    """Format report as Markdown（标题与结论性文字受 --lang 控制）。"""
    i18n = i18n or {}
    lines = []

    lines.append(f"# {tr(i18n, 'ui.report_title', 'OpenClaw Security Report')}")
    lines.append("")
    lines.append(f"**{tr(i18n, 'ui.generated', 'Generated')}**: {report['timestamp']}")
    lines.append(f"**{tr(i18n, 'ui.version', 'Version')}**: v{report.get('version', VERSION)}")
    lines.append(f"**{tr(i18n, 'ui.security_score', 'Score')}**: {report['score']}/100 {report.get('emoji', '')}")
    lines.append("")
    if report.get("incomplete"):
        lines.append(f"> ⚠️ {tr(i18n, 'ui.report_incomplete', '本次报告包含未完成的检查，不能据此判定为安全。')}")
        lines.append("")

    skipped = report.get("secrets_skipped", [])
    if skipped:
        label = tr(i18n, "ui.skipped", "已跳过（触及上限）")
        lines.append(f"> ⚠️ {label}: {len(skipped)}")
        for item in skipped[:5]:
            lines.append(f">   - {item['path']}: {item['reason']}")
        lines.append("")

    # Summary
    lines.append(f"## {tr(i18n, 'ui.summary', 'Summary')}")
    lines.append("")
    lines.append("| Severity | Count |")
    lines.append("|----------|-------|")

    summary = report["summary"]
    lines.append(f"| 🔴 Critical | {summary.get('critical', 0)} |")
    lines.append(f"| 🟠 High | {summary.get('high', 0)} |")
    lines.append(f"| 🟡 Medium | {summary.get('medium', 0)} |")
    lines.append(f"| 🟢 Low | {summary.get('low', 0)} |")
    lines.append(f"| ℹ️ Info | {summary.get('info', 0)} |")
    lines.append("")

    # Audit Findings
    lines.append("## Configuration Findings")
    lines.append("")

    for finding in report.get("audit_findings", []):
        if finding["severity"] == "info":
            continue

        severity_emoji = {
            "critical": "🔴",
            "high": "🟠",
            "medium": "🟡",
            "low": "🟢"
        }.get(finding["severity"], "⚪")

        lines.append(f"### {severity_emoji} {finding['title']}")
        lines.append("")
        lines.append(f"- **ID**: {finding['id']}")
        lines.append(f"- **Category**: {finding['category']}")
        lines.append(f"- **Description**: {finding['description']}")
        lines.append(f"- **Recommendation**: {finding['recommendation']}")
        lines.append("")

    # Secrets Findings
    if report.get("secrets_findings"):
        lines.append("## Secret Scan Findings")
        lines.append("")

        secrets_summary = report.get("secrets_summary", {})
        lines.append(f"- Critical: {secrets_summary.get('critical', 0)}")
        lines.append(f"- High: {secrets_summary.get('high', 0)}")
        lines.append(f"- Medium: {secrets_summary.get('medium', 0)}")
        lines.append(f"- Low: {secrets_summary.get('low', 0)}")
        lines.append("")

        for finding in report["secrets_findings"]:
            if finding.get("incomplete"):
                lines.append(f"- ⚠️ 检查未完成: {finding['description']}")
            else:
                lines.append(
                    f"- `{finding['file']}:{finding['line']}` - {finding['name']} "
                    f"[{finding['severity']}] 掩码: {finding['matched']} "
                    f"指纹: sha256:{finding['fingerprint']}"
                )
            lines.append("")

    # Footer
    lines.append("---")
    lines.append("*Generated by OpenClaw Security Guard*")

    return "\n".join(lines)


def print_table_report(report: Dict, i18n: Dict):
    """Print report in table format（可读文案受 --lang 控制）。"""
    print()
    print(f"{Colors.BOLD}{Colors.CYAN}🔐 {tr(i18n, 'title', 'OpenClaw Security Guard')} v{VERSION}{Colors.RESET}")
    print(f"{Colors.WHITE}{'━' * 50}{Colors.RESET}")
    print()

    if report.get("incomplete"):
        print(f"{Colors.RED}{Colors.BOLD}⚠️ {tr(i18n, 'ui.report_incomplete', '本次报告包含未完成的检查，不能据此判定为安全。')}{Colors.RESET}\n")

    # Score
    score = report["score"]
    if score >= 75:
        score_color = Colors.GREEN
    elif score >= 50:
        score_color = Colors.YELLOW
    else:
        score_color = Colors.RED

    score_label = tr(i18n, "ui.security_score", "Security Score")
    print(f"{Colors.BOLD}📊 {score_label}: {score_color}{score}/100{Colors.RESET} {report.get('emoji', '')}")
    print(f"   {tr(i18n, 'ui.generated', 'Generated')}: {report['timestamp']}")
    print()

    # Summary
    summary = report["summary"]
    print(f"{Colors.BOLD}📈 {tr(i18n, 'ui.summary', 'Summary')}{Colors.RESET}")
    emojis = {"critical": "🔴", "high": "🟠", "medium": "🟡", "low": "🟢", "info": "ℹ️"}
    for severity in ("critical", "high", "medium", "low", "info"):
        label = tr(i18n, f"ui.{severity}", severity.capitalize())
        print(f"   {emojis[severity]} {label}: {summary.get(severity, 0)}")
    if summary.get("skipped") or report.get("secrets_skipped"):
        label = tr(i18n, "ui.skipped", "已跳过（触及上限）")
        count = len(report.get("secrets_skipped", [])) or summary.get("skipped", 0)
        print(f"   ⚠️ {label}: {count}")
    print()

    # Critical/High findings
    important = [f for f in report.get("audit_findings", []) if f["severity"] in ["critical", "high"]]
    if important:
        print(f"{Colors.BOLD}⚠️ {tr(i18n, 'ui.important_findings', '重要发现')}{Colors.RESET}")
        for f in important:
            color = Colors.RED if f["severity"] == "critical" else Colors.YELLOW
            print(f"  {color}• {f['title']}{Colors.RESET}")
            print(f"    {f['recommendation']}")
            print()

    # Secrets summary
    if report.get("secrets_findings"):
        secrets_summary = report.get("secrets_summary", {})
        total = sum(secrets_summary.values())
        print(f"{Colors.BOLD}🔐 {tr(i18n, 'ui.secrets_scan', '密钥扫描')}: {total} finding(s){Colors.RESET}")
        print(f"   🔴 {tr(i18n, 'ui.critical', 'Critical')}: {secrets_summary.get('critical', 0)}")
        print(f"   🟠 {tr(i18n, 'ui.high', 'High')}: {secrets_summary.get('high', 0)}")
        print()


if __name__ == "__main__":
    report = generate_report(deep=True)
    print(format_markdown(report))