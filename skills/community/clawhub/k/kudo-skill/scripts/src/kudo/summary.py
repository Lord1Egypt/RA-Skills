"""The readable copy of File A. It is made from the records only, and text from a server stays text."""

from __future__ import annotations

import re

from kudo.controls import load

GAPS = ("missing", "inconclusive", "partial")
MEANING = str.maketrans(
    {
        "<": "&lt;",
        ">": "&gt;",
        "&": "&amp;",
        "[": "&#91;",
        "]": "&#93;",
        **{character: "\\" + character for character in "\\`*_|~"},
    }
)


def plain(value: object, length: int = 300) -> str:
    """One line in which no character has a meaning for Markdown or HTML."""
    text = " ".join(str(value).split())
    return (text if len(text) <= length else text[:length] + " ...").translate(MEANING)


def fenced(text: str) -> str:
    """A block that the text cannot close, because its border is longer than every row of backticks in it."""
    border = "`" * (max([2, *map(len, re.findall("`+", text))]) + 1)
    return f"{border}text\n{text}\n{border}"


def table(header: list[str], rows: list[list[object]], length: int = 300) -> str:
    lines = [f"| {' | '.join(header)} |", f"|{'---|' * len(header)}"]
    return "\n".join(lines + [f"| {' | '.join(plain(cell, length) for cell in row)} |" for row in rows])


def markdown(records: list[dict]) -> str:
    kinds: dict[str, list[dict]] = {}
    for record in records:
        kinds.setdefault(record["record"], []).append(record)
    run = kinds["run"][0]
    checks, issues = kinds.get("check", []), kinds.get("issue", [])
    done = sum(record["state"].startswith("assessed") for record in checks)
    applicable = sum(record["state"] != "not applicable" for record in checks)
    parts = [
        f"# Results of {plain(run['engagement'])}, run {plain(run['run_id'])}",
        f"Viewpoint {plain(run['viewpoint'])}, from {plain(run['started'])} to {plain(run['ended'])}. "
        f"Run {plain(run['outcome'])}{': ' + plain(run['reason']) if run.get('reason') else ''}. "
        f"Scope revision {plain(run['scope_revision'])}, approved by {plain(run['approved_by'])} until "
        f"{plain(run['approved_until'])}.",
        f"**{done:,} of {applicable:,} checks are complete. {len(issues):,} issues were reported.** "
        "A reported issue is not a finding yet: it has not been validated.",
        "## Issues",
        *map(describe, sorted(issues, key=lambda one: (-one["suggested_score"], one["issue_id"]))),
    ]
    if not issues:
        parts.append("No issue was reported. The next section shows what was not assessed.")
    parts += [
        "## Not assessed",
        gaps(checks) or "Every check that applies is complete.",
        "## Coverage",
        coverage(run["coverage"]),
        "## Targets",
        table(
            ["Line", "Entry", "ID", "Outcome", "Addresses", "Reason"],
            [
                [t["line"], t["text"], t["target_id"], t["outcome"], ", ".join(t["addresses"]), t["reason"]]
                for t in kinds.get("target", [])
            ],
        ),
        "## Tools",
        table(
            ["Tool", "Attempt", "Outcome", "Version", "Seconds", "Reason"],
            [
                [t["tool"], t["attempt_id"], t["outcome"], t["version"], t["seconds"], t["reason"]]
                for t in kinds.get("tool", [])
            ],
        ),
    ]
    return "\n\n".join(parts) + "\n"


def describe(issue: dict) -> str:
    check = load().checks[issue["check_id"]]
    said = "".join(f". {tool} says {severity}" for tool, severity in issue["tool_severity"].items())
    rows = [
        ["Where", f"{issue['endpoint']} ({', '.join(issue['targets'])})"],
        ["Check", f"{check.id}: {check.question}"],
        ["Observed", issue["observed"]],
        ["Expected", issue["expected"]],
        [
            "Severity",
            f"suggested {issue['suggested_severity']}, {issue['suggested_score']} ({issue['suggested_vector']}){said}",
        ],
        ["CVE", ", ".join(issue["cves"])],
        ["Reported by", ", ".join(issue["sources"])],
        ["Not seen by", ", ".join(issue["not_seen_by"])],
        ["Evidence", ", ".join(issue["evidence"])],
    ]
    poc = issue["poc"]
    return "\n\n".join(
        [
            f"### {issue['issue_id']} · {plain(issue['title'])}",
            table(["Field", "Content"], [row for row in rows if row[1]]),
            f"POC from {plain(poc['time'])}, {plain(poc['viewpoint'])} viewpoint:",
            fenced(f"{poc['command']}\n\n{poc['output']}"),
        ]
    )


def gaps(checks: list[dict]) -> str:
    """One row for each check and reason, with the number of endpoints."""
    found: dict[tuple[str, str, str], list[str]] = {}
    for record in checks:
        if record["state"] in GAPS:
            found.setdefault((record["check_id"], record["state"], record["detail"]), []).append(record["endpoint"])
    rows = [
        [check_id, state, ", ".join(where[:3]) + (f" and {len(where) - 3:,} more" if len(where) > 3 else ""), why]
        for (check_id, state, why), where in found.items()
    ]
    return table(["Check", "State", "Where", "Why"], rows) if rows else ""


def coverage(families: dict[str, dict]) -> str:
    states = [name for name in next(iter(families.values()), {}) if name != "percent"]
    rows = [
        [family, *(count[state] for state in states), "N/A" if count["percent"] is None else f"{count['percent']}%"]
        for family, count in families.items()
    ]
    return table(["Family", *(state.capitalize() for state in states), "Complete"], rows)
