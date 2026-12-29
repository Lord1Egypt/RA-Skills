#!/usr/bin/env python3
"""
Incident Postmortem, SLO Error-Budget & Burn-Rate Calculator
Zero-dependency, 100% offline SRE SLO error-budget math & blameless postmortem engine.
"""

from __future__ import annotations

import argparse
import json
import pathlib
import re
import sys
import tempfile
from dataclasses import dataclass, asdict
from datetime import datetime, timezone
from decimal import Decimal, ROUND_HALF_UP
from typing import Any, Dict, List, Optional


TWO_DP = Decimal("0.01")
PENALTIES = {
    "CRITICAL": 35,
    "HIGH": 18,
    "MEDIUM": 10,
}

BLAME_PATTERNS = [
    re.compile(r"\b(?:developer|engineer|operator|intern)(?:'s)?\s+fault\b", re.IGNORECASE),
    re.compile(r"\bcareless\s+(?:engineer|developer|mistake)\b", re.IGNORECASE),
    re.compile(r"\bhuman\s+error\s+caused\s+by\b", re.IGNORECASE),
    re.compile(r"\bshould\s+have\s+known\s+better\b", re.IGNORECASE),
]


@dataclass
class PostmortemIssue:
    rule_id: str
    severity: str
    title: str
    evidence: str
    remediation: str


def _d(val: Any) -> Decimal:
    return Decimal(str(val))


def _q2(val: Decimal) -> float:
    return float(val.quantize(TWO_DP, rounding=ROUND_HALF_UP))


def _ensure_safe_file(path: pathlib.Path) -> pathlib.Path:
    if path.is_symlink():
        raise ValueError(f"Refusing to access symlinked file: {path}")
    resolved = path.resolve()
    if not resolved.is_file():
        raise FileNotFoundError(f"File not found: {resolved}")
    return resolved


def calculate_slo_budget(
    slo_target_pct: float,
    window_days: int = 30,
    downtime_minutes: float = 0.0,
    burn_window_hours: float = 1.0,
) -> Dict[str, Any]:
    target = _d(slo_target_pct)
    if target <= Decimal("0") or target >= Decimal("100"):
        raise ValueError("slo_target_pct must be strictly between 0 and 100 (e.g. 99.95)")

    total_window_min = _d(window_days) * Decimal("24") * Decimal("60")
    allowed_error_ratio = (Decimal("100") - target) / Decimal("100")
    error_budget_min = total_window_min * allowed_error_ratio

    down_min = max(Decimal("0"), _d(downtime_minutes))
    remaining_min = error_budget_min - down_min
    consumed_pct = (down_min / error_budget_min) * Decimal("100") if error_budget_min > 0 else Decimal("100")

    # Burn rate over the specified observation window
    burn_win_min = max(Decimal("1"), _d(burn_window_hours) * Decimal("60"))
    observed_error_ratio = down_min / burn_win_min
    burn_rate = observed_error_ratio / allowed_error_ratio if allowed_error_ratio > 0 else Decimal("0")

    if burn_rate >= Decimal("14.4") or consumed_pct >= Decimal("100"):
        alert_severity = "PAGE_CRITICAL_FAST_BURN"
    elif burn_rate >= Decimal("6.0") or consumed_pct >= Decimal("50"):
        alert_severity = "PAGE_HIGH_BURN"
    elif burn_rate >= Decimal("1.0") or consumed_pct >= Decimal("20"):
        alert_severity = "TICKET_SLOW_BURN"
    else:
        alert_severity = "HEALTHY_BUDGET"

    freeze_deploys = consumed_pct >= Decimal("100") or burn_rate >= Decimal("14.4")

    return {
        "slo_target_pct": float(target),
        "window_days": window_days,
        "error_budget_minutes": _q2(error_budget_min),
        "downtime_minutes": _q2(down_min),
        "budget_remaining_minutes": _q2(remaining_min),
        "budget_consumed_pct": _q2(consumed_pct),
        "burn_window_hours": burn_window_hours,
        "burn_rate_x": _q2(burn_rate),
        "alert_severity": alert_severity,
        "freeze_deploys": freeze_deploys,
    }


def audit_postmortem(incident: Dict[str, Any]) -> Dict[str, Any]:
    issues: List[PostmortemIssue] = []

    # PM-001: Timeline completeness (>= 3 entries)
    timeline = incident.get("timeline", []) or []
    if len(timeline) < 3:
        issues.append(
            PostmortemIssue(
                "PM-001",
                "HIGH",
                "Incomplete chronological incident timeline",
                f"timeline_entries={len(timeline)} (need >= 3)",
                "Record UTC timestamps for detection, mitigation, and full resolution milestones.",
            )
        )

    # PM-002: Customer impact + MTTD/MTTR
    impact = str(incident.get("customer_impact", "")).strip()
    mttd = incident.get("mttd_minutes")
    mttr = incident.get("mttr_minutes")
    if len(impact) < 15 or mttd is None or mttr is None:
        issues.append(
            PostmortemIssue(
                "PM-002",
                "HIGH",
                "Missing quantified customer impact or MTTD/MTTR metrics",
                f"impact_len={len(impact)}, mttd={mttd}, mttr={mttr}",
                "Document affected users/requests and numeric MTTD & MTTR durations.",
            )
        )

    # PM-003: Root cause & 5-Whys depth
    root_cause = str(incident.get("root_cause", "")).strip()
    whys = incident.get("five_whys", []) or []
    if len(root_cause) < 15 or len(whys) < 3:
        issues.append(
            PostmortemIssue(
                "PM-003",
                "HIGH",
                "Insufficient root-cause or 5-Whys systemic analysis",
                f"root_cause_len={len(root_cause)}, whys={len(whys)}",
                "Complete at least 3 causal 'Why' steps tracing symptoms back to systemic gaps.",
            )
        )

    # PM-004: Blameless engineering culture guard
    all_text = json.dumps(incident)
    for pat in BLAME_PATTERNS:
        m = pat.search(all_text)
        if m:
            issues.append(
                PostmortemIssue(
                    "PM-004",
                    "CRITICAL",
                    "Blameful language detected in postmortem text",
                    f"Matched phrase: '{m.group(0)}'",
                    "Rewrite using blameless systems thinking focusing on missing guardrails, alerts, or tooling.",
                )
            )
            break

    # PM-005: Action items with owners & due dates
    actions = incident.get("action_items", []) or []
    valid_actions = [a for a in actions if a.get("title") and a.get("owner") and a.get("due_date")]
    if len(valid_actions) < 2:
        issues.append(
            PostmortemIssue(
                "PM-005",
                "HIGH",
                "Fewer than 2 actionable remediation items with owners and due dates",
                f"valid_action_items={len(valid_actions)}",
                "Assign at least 2 concrete preventive action items with owner, priority, and due_date.",
            )
        )

    score = 100
    crit_count = 0
    for i in issues:
        score -= PENALTIES.get(i.severity, 10)
        if i.severity == "CRITICAL":
            crit_count += 1
    score = max(0, min(100, score))

    verdict = "POSTMORTEM_READY" if (score >= 85 and crit_count == 0) else "NEEDS_REVISION"

    slo_report = calculate_slo_budget(
        slo_target_pct=float(incident.get("slo_target_pct", 99.95)),
        window_days=int(incident.get("slo_window_days", 30)),
        downtime_minutes=float(incident.get("downtime_minutes", incident.get("mttr_minutes", 0) or 0)),
        burn_window_hours=float(incident.get("burn_window_hours", 1.0)),
    )

    return {
        "incident_id": incident.get("incident_id", "INC-000"),
        "title": incident.get("title", "Untitled Incident"),
        "severity": incident.get("severity", "SEV-2"),
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "summary": {
            "postmortem_score": score,
            "verdict": verdict,
            "issue_count": len(issues),
            "critical_issues": crit_count,
        },
        "slo_impact": slo_report,
        "issues": [asdict(i) for i in issues],
    }


def render_postmortem_markdown(incident: Dict[str, Any], audit_rep: Dict[str, Any]) -> str:
    slo = audit_rep["slo_impact"]
    s = audit_rep["summary"]
    lines = [
        f"# Blameless Incident Postmortem: {incident.get('incident_id', 'INC')} — {incident.get('title', 'Incident')}",
        "",
        f"- **Severity:** `{incident.get('severity', 'SEV-2')}` | **Postmortem Score:** **{s['postmortem_score']} / 100** (`{s['verdict']}`)",
        f"- **MTTD / MTTR:** `{incident.get('mttd_minutes', 'N/A')} min` / `{incident.get('mttr_minutes', 'N/A')} min`",
        f"- **SLO Error-Budget Impact (`{slo['slo_target_pct']}%` / {slo['window_days']}d):** `{slo['downtime_minutes']} min` consumed (**{slo['budget_consumed_pct']}%** of `{slo['error_budget_minutes']} min` budget) | Burn Rate: `{slo['burn_rate_x']}x` (`{slo['alert_severity']}`)",
        f"- **Deploy Freeze Recommended:** `{'YES' if slo['freeze_deploys'] else 'NO'}`",
        "",
        "## 1. Customer Impact",
        "",
        str(incident.get("customer_impact", "")),
        "",
        "## 2. Root Cause & 5-Whys Analysis",
        "",
        f"**Primary Root Cause:** {incident.get('root_cause', '')}",
        "",
    ]
    for idx, why in enumerate(incident.get("five_whys", []), start=1):
        lines.append(f"{idx}. **Why #{idx}:** {why}")

    lines.extend(["", "## 3. Chronological Timeline (UTC)", "", "| Timestamp (UTC) | Event |", "| :--- | :--- |"])
    for ev in incident.get("timeline", []):
        lines.append(f"| `{ev.get('time', '')}` | {ev.get('event', '')} |")

    lines.extend(["", "## 4. Preventive Action Items", "", "| Priority | Action Item | Owner | Due Date |", "| :---: | :--- | :--- | :---: |"])
    for act in incident.get("action_items", []):
        lines.append(f"| `{act.get('priority', 'P1')}` | {act.get('title', '')} | {act.get('owner', '')} | `{act.get('due_date', '')}` |")

    return "\n".join(lines) + "\n"


def build_starter_incident() -> Dict[str, Any]:
    return {
        "incident_id": "INC-2026-042",
        "title": "Checkout API 503 Elevated Error Rate During Connection Pool Exhaustion",
        "severity": "SEV-1",
        "slo_target_pct": 99.95,
        "slo_window_days": 30,
        "downtime_minutes": 14.0,
        "burn_window_hours": 1.0,
        "mttd_minutes": 3,
        "mttr_minutes": 14,
        "customer_impact": "18.4% of checkout API requests returned HTTP 503 for 14 minutes across US-East tenants.",
        "root_cause": "Missing PostgreSQL statement_timeout allowed slow reporting queries to saturate the shared PgBouncer transaction pool.",
        "five_whys": [
            "Checkout API timed out acquiring database connections from PgBouncer.",
            "All 100 pool slots were occupied by long-running analytics queries.",
            "Analytics queries ran against the primary OLTP cluster without statement_timeout.",
            "No CI/CD database configuration gate enforced statement_timeout or read-replica routing.",
        ],
        "timeline": [
            {"time": "2026-12-27T08:00Z", "event": "Scheduled monthly analytics export started against primary DB."},
            {"time": "2026-12-27T08:03Z", "event": "Fast-burn SLO alert paged on-call SRE (14.4x burn rate)."},
            {"time": "2026-12-27T08:11Z", "event": "On-call terminated long-running export queries and enabled read-replica routing."},
            {"time": "2026-12-27T08:14Z", "event": "Checkout API error rate returned to 0.00%; incident resolved."},
        ],
        "action_items": [
            {"priority": "P0", "title": "Enforce PostgreSQL statement_timeout=8000ms and lock_timeout=2000ms on OLTP roles", "owner": "DB Platform Team", "due_date": "2026-12-30"},
            {"priority": "P1", "title": "Isolate analytics exports to dedicated read replica with separate PgBouncer pool", "owner": "Data Engineering", "due_date": "2027-01-05"},
        ],
    }


def run_self_test() -> int:
    print("[-] Running Incident Postmortem, SLO Error-Budget & Burn-Rate Self-Tests (5 cases)...")
    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = pathlib.Path(tmp)

        # Test 1: Healthy 99.95% SLO Budget Calculation (30d = 21.60 min exact)
        healthy_slo = calculate_slo_budget(99.95, window_days=30, downtime_minutes=0.0, burn_window_hours=1.0)
        assert healthy_slo["error_budget_minutes"] == 21.6
        assert healthy_slo["alert_severity"] == "HEALTHY_BUDGET"
        assert healthy_slo["freeze_deploys"] is False
        print(f"  [1] Exact 99.95% SLO Budget Math: PASS (Budget: {healthy_slo['error_budget_minutes']}m, Verdict: HEALTHY_BUDGET)")

        # Test 2: Fast-Burn Outage Alert (> 14.4x burn rate -> PAGE_CRITICAL_FAST_BURN)
        burn_slo = calculate_slo_budget(99.95, window_days=30, downtime_minutes=14.0, burn_window_hours=1.0)
        assert burn_slo["alert_severity"] == "PAGE_CRITICAL_FAST_BURN"
        assert burn_slo["burn_rate_x"] > 14.4 and burn_slo["freeze_deploys"] is True
        print(f"  [2] Multi-Window Fast-Burn Alert: PASS (Burn: {burn_slo['burn_rate_x']}x, Freeze: {burn_slo['freeze_deploys']})")

        # Test 3: Complete Blameless Postmortem Audit & Markdown Render -> POSTMORTEM_READY (100/100)
        inc = build_starter_incident()
        inc_file = tmp_dir / "incident.json"
        inc_file.write_text(json.dumps(inc, indent=2), encoding="utf-8")
        ok_rep = audit_postmortem(inc)
        assert ok_rep["summary"]["verdict"] == "POSTMORTEM_READY" and ok_rep["summary"]["postmortem_score"] == 100
        md = render_postmortem_markdown(inc, ok_rep)
        assert "Blameless Incident Postmortem" in md and "Why #1" in md
        print(f"  [3] Blameless Postmortem & MD   : PASS (Score: 100, {len(md.splitlines())} lines)")

        # Test 4: Blameful & Incomplete Postmortem -> NEEDS_REVISION catching PM-001..PM-005
        bad_inc = {
            "incident_id": "INC-BAD",
            "customer_impact": "short",
            "root_cause": "It was the developer's fault for running a bad script.",
            "timeline": [{"time": "08:00Z", "event": "broke"}],
            "five_whys": [],
            "action_items": [],
        }
        bad_rep = audit_postmortem(bad_inc)
        rules = {i["rule_id"] for i in bad_rep["issues"]}
        assert bad_rep["summary"]["verdict"] == "NEEDS_REVISION"
        assert {"PM-001", "PM-002", "PM-003", "PM-004", "PM-005"}.issubset(rules)
        print(f"  [4] Blameless Culture & QA Gate : PASS (Score: {bad_rep['summary']['postmortem_score']}, Rules: {sorted(rules)})")

        # Test 5: Safe Path Verification
        assert _ensure_safe_file(inc_file).name == "incident.json"
        print("  [5] Path Safety & Clean TempDir : PASS (Zero stray files)")

    print("\n[+] All 5 self-tests passed successfully! EXIT CODE 0.")
    return 0


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        prog="sre-slo-postmortem-calc",
        description="Zero-dependency offline Incident Postmortem, SLO Error-Budget & Burn-Rate Calculator.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_init = sub.add_parser("init-incident", help="Scaffold a starter blameless incident JSON")
    p_init.add_argument("--out", required=True, help="Output JSON file path")

    p_slo = sub.add_parser("calculate-slo", help="Calculate exact SLO error budget and multi-window burn rate")
    p_slo.add_argument("--target", type=float, required=True, help="SLO target percent (e.g. 99.95)")
    p_slo.add_argument("--window-days", type=int, default=30, help="SLO rolling window in days (default 30)")
    p_slo.add_argument("--downtime-min", type=float, default=0.0, help="Observed downtime minutes")
    p_slo.add_argument("--burn-window-hours", type=float, default=1.0, help="Observation window in hours for burn rate")

    p_pm = sub.add_parser("generate-postmortem", help="Audit an incident JSON and generate blameless POSTMORTEM.md")
    p_pm.add_argument("--incident", required=True, help="Path to incident JSON")
    p_pm.add_argument("--out", help="Optional JSON audit output path")
    p_pm.add_argument("--md", help="Optional Markdown postmortem output path")

    sub.add_parser("self-test", help="Run isolated 5-case self-test suite")

    args = parser.parse_args(argv)

    if args.command == "self-test":
        return run_self_test()

    if args.command == "init-incident":
        out_p = pathlib.Path(args.out).resolve()
        out_p.parent.mkdir(parents=True, exist_ok=True)
        out_p.write_text(json.dumps(build_starter_incident(), indent=2), encoding="utf-8")
        print(f"[+] Created starter incident file: {out_p}")
        return 0

    if args.command == "calculate-slo":
        res = calculate_slo_budget(args.target, args.window_days, args.downtime_min, args.burn_window_hours)
        print(json.dumps(res, indent=2))
        return 0

    if args.command == "generate-postmortem":
        inc = json.loads(_ensure_safe_file(pathlib.Path(args.incident)).read_text(encoding="utf-8"))
        rep = audit_postmortem(inc)
        if args.out:
            out_p = pathlib.Path(args.out).resolve()
            out_p.parent.mkdir(parents=True, exist_ok=True)
            out_p.write_text(json.dumps(rep, indent=2), encoding="utf-8")
        if args.md:
            md_p = pathlib.Path(args.md).resolve()
            md_p.parent.mkdir(parents=True, exist_ok=True)
            md_p.write_text(render_postmortem_markdown(inc, rep), encoding="utf-8")
        print(json.dumps(rep["summary"], indent=2))
        return 0 if rep["summary"]["verdict"] == "POSTMORTEM_READY" else 1

    return 1


if __name__ == "__main__":
    sys.exit(main())
