"""Validate an installable skill directory using dcc_mcp_core.validate_skill."""

from __future__ import annotations

import sys

def validate_skill_dir(skill_dir: str) -> dict:
    """Validate a skill directory and return a structured report.

    Args:
        skill_dir: Path to the installable skill directory containing SKILL.md.

    Returns:
        Dict with 'skill_dir', 'is_clean', 'has_errors', and 'issues' list.

    """
    from dcc_mcp_core import validate_skill

    report = validate_skill(skill_dir)
    issues = [{"severity": i.severity, "category": i.category, "message": i.message} for i in report.issues]
    has_errors = any(issue["severity"] == "error" for issue in issues)
    has_warnings = any(issue["severity"] == "warning" for issue in issues)
    return {
        "skill_dir": report.skill_dir,
        "is_clean": not has_errors and not has_warnings,
        "has_errors": has_errors,
        "has_warnings": has_warnings,
        "issues": issues,
    }


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python validate_skill_dir.py <skill_dir>")
        sys.exit(1)
    result = validate_skill_dir(sys.argv[1])
    print(f"Skill: {result['skill_dir']}")
    print(f"Clean: {result['is_clean']}")
    print(f"Errors: {result['has_errors']}")
    print(f"Warnings: {result['has_warnings']}")
    for issue in result["issues"]:
        print(f"  [{issue['severity']}] {issue['category']}: {issue['message']}")
