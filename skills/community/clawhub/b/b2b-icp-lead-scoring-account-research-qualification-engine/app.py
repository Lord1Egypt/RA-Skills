#!/usr/bin/env python3
"""
B2B ICP Lead-Scoring & Account Qualification Engine
Zero-dependency, 100% offline Python 3.10+ RevOps qualification and pipeline hygiene engine
using exact Decimal math. Scores accounts 0-100 across firmographics, technographics,
buying-committee personas, and buying signals, audits 6 RevOps rules (ICP-001 to ICP-006),
and exports Markdown briefs, JSON reports, and CRM-ready CSV files.
"""

from __future__ import annotations

import argparse
import csv
import dataclasses
import decimal
from decimal import Decimal, ROUND_HALF_UP
import json
import pathlib
import re
import sys
import tempfile
from typing import Any, Dict, List, Optional, Set

decimal.getcontext().prec = 28

ZERO = Decimal("0")
HUNDRED = Decimal("100")
CENT = Decimal("0.01")

FREE_WEBMAIL_DOMAINS: Set[str] = {
    "gmail.com",
    "yahoo.com",
    "hotmail.com",
    "outlook.com",
    "icloud.com",
    "aol.com",
    "protonmail.com",
    "live.com",
}

ECONOMIC_BUYER_KEYWORDS = (
    "ceo",
    "cfo",
    "cto",
    "cro",
    "coo",
    "cmo",
    "vp",
    "vice president",
    "svp",
    "evp",
    "head of",
    "founder",
    "owner",
    "managing director",
    "chief",
)

EMAIL_REGEX = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def to_dec(val: Any, default: str = "0") -> Decimal:
    if val is None or val == "":
        return Decimal(default)
    return Decimal(str(val))


def q2(val: Decimal) -> Decimal:
    return val.quantize(CENT, rounding=ROUND_HALF_UP)


@dataclasses.dataclass
class Finding:
    rule_id: str
    severity: str
    penalty: int
    title: str
    detail: str
    recommendation: str


def build_sample_batch() -> Dict[str, Any]:
    return {
        "batch_name": "Q1 Enterprise SaaS Outbound Wave",
        "icp_profile": {
            "target_industries": ["B2B SaaS", "FinTech", "Developer Tools", "Cloud Security"],
            "employee_min": 50,
            "employee_max": 1000,
            "revenue_min_usd": "5000000",
            "revenue_max_usd": "200000000",
            "target_geographies": ["US", "UK", "Canada", "Germany", "UAE"],
            "preferred_tech_stack": ["Salesforce", "Snowflake", "AWS", "HubSpot", "Kubernetes"],
            "min_target_acv_usd": "25000",
        },
        "accounts": [
            {
                "company_name": "Northstar Cloud Systems",
                "domain": "northstarcloud.io",
                "industry": "B2B SaaS",
                "employee_count": 240,
                "annual_revenue_usd": "38000000",
                "geography": "US",
                "tech_stack": ["Salesforce", "Snowflake", "AWS", "Kubernetes"],
                "estimated_acv_usd": "60000",
                "last_touch_days_ago": 3,
                "buying_signals": [
                    "Raised Series B ($28M)",
                    "Hiring VP of Revenue Operations",
                    "Visited pricing page 4x",
                    "Expanding EMEA sales team",
                ],
                "contacts": [
                    {"name": "Elena Vance", "title": "VP of Sales", "email": "elena@northstarcloud.io"},
                    {"name": "Marcus Chen", "title": "RevOps Manager", "email": "marcus@northstarcloud.io"},
                ],
            },
            {
                "company_name": "Apex Ledger FinTech",
                "domain": "apexledger.com",
                "industry": "FinTech",
                "employee_count": 115,
                "annual_revenue_usd": "18000000",
                "geography": "UK",
                "tech_stack": ["HubSpot", "AWS"],
                "estimated_acv_usd": "36000",
                "last_touch_days_ago": 19,
                "buying_signals": [
                    "Launched new enterprise tier",
                    "Hiring Account Executives",
                ],
                "contacts": [
                    {"name": "Liam Patel", "title": "Head of Growth", "email": "liam.patel@gmail.com"},
                ],
            },
            {
                "company_name": "Local Bakery Group",
                "domain": "localbakery.example",
                "industry": "Retail Food",
                "employee_count": 12,
                "annual_revenue_usd": "900000",
                "geography": "US",
                "tech_stack": ["Square"],
                "estimated_acv_usd": "4000",
                "last_touch_days_ago": 45,
                "buying_signals": [],
                "contacts": [
                    {"name": "Samira Noor", "title": "Store Owner", "email": "samira@localbakery.example"},
                ],
            },
        ],
    }


def _is_economic_buyer(title: str) -> bool:
    tl = title.lower()
    return any(kw in tl for kw in ECONOMIC_BUYER_KEYWORDS)


def _extract_email_domain(email: str) -> str:
    if not email or "@" not in email:
        return ""
    return email.rsplit("@", 1)[-1].strip().lower()


def score_account(acct: Dict[str, Any], icp: Dict[str, Any]) -> Dict[str, Any]:
    target_industries = {str(x).lower().strip() for x in icp.get("target_industries", [])}
    emp_min = int(icp.get("employee_min", 1))
    emp_max = int(icp.get("employee_max", 1000000))
    rev_min = to_dec(icp.get("revenue_min_usd", "0"))
    rev_max = to_dec(icp.get("revenue_max_usd", "999999999999"))
    target_geos = {str(x).lower().strip() for x in icp.get("target_geographies", [])}
    pref_stack = {str(x).lower().strip() for x in icp.get("preferred_tech_stack", [])}

    company = str(acct.get("company_name", "Unknown Account")).strip()
    domain = str(acct.get("domain", "")).lower().strip()
    industry = str(acct.get("industry", "")).strip()
    emp_count = int(acct.get("employee_count") or 0)
    revenue = to_dec(acct.get("annual_revenue_usd", "0"))
    geo = str(acct.get("geography", "")).strip()
    tech_stack = [str(x).strip() for x in acct.get("tech_stack", [])]
    signals = [str(x).strip() for x in acct.get("buying_signals", []) if str(x).strip()]
    contacts = acct.get("contacts", [])
    est_acv = q2(to_dec(acct.get("estimated_acv_usd", "0")))
    last_touch = int(acct.get("last_touch_days_ago") or 0)
    hard_disq = str(acct.get("disqualified_reason", "")).strip()

    # 1. Firmographic Fit (max 40)
    firmo_score = ZERO
    if industry.lower() in target_industries:
        firmo_score += Decimal("15")
    if emp_count > 0 and emp_min <= emp_count <= emp_max:
        firmo_score += Decimal("10")
    if revenue > ZERO and rev_min <= revenue <= rev_max:
        firmo_score += Decimal("10")
    if geo.lower() in target_geos:
        firmo_score += Decimal("5")

    # 2. Technographic Fit (max 20)
    matched_tech = [t for t in tech_stack if t.lower() in pref_stack]
    if pref_stack:
        denom = min(len(pref_stack), 4)
        tech_ratio = min(Decimal("1"), Decimal(len(matched_tech)) / Decimal(denom))
        tech_score = q2(tech_ratio * Decimal("20"))
    else:
        tech_score = Decimal("20")

    # 3. Buying-Committee & Persona Coverage (max 20)
    has_eb = False
    has_valid_corp_email = False
    has_free_webmail = False
    valid_contacts = 0
    for c in contacts:
        title = str(c.get("title", "")).strip()
        email = str(c.get("email", "")).strip()
        if _is_economic_buyer(title):
            has_eb = True
        if EMAIL_REGEX.match(email):
            valid_contacts += 1
            edom = _extract_email_domain(email)
            if edom in FREE_WEBMAIL_DOMAINS:
                has_free_webmail = True
            else:
                has_valid_corp_email = True

    persona_score = ZERO
    if has_eb:
        persona_score += Decimal("10")
    if len(contacts) >= 2:
        persona_score += Decimal("5")
    if has_valid_corp_email and not has_free_webmail:
        persona_score += Decimal("5")
    elif has_valid_corp_email:
        persona_score += Decimal("2")

    # 4. Intent & Buying Signals (max 20)
    intent_score = min(Decimal("20"), Decimal(len(signals)) * Decimal("5"))

    total_score = q2(firmo_score + tech_score + persona_score + intent_score)
    if hard_disq:
        tier = "Disqualified"
        win_prob = Decimal("0.00")
        sla = f"Closed-Disqualified ({hard_disq})"
    elif total_score >= Decimal("80"):
        tier = "Tier 1 (AE Fast-Track)"
        win_prob = Decimal("0.30")
        sla = "Assign to AE within 2 hours; multi-threaded exec outreach"
    elif total_score >= Decimal("60"):
        tier = "Tier 2 (SDR Outbound)"
        win_prob = Decimal("0.15")
        sla = "Enroll in personalized 7-touch SDR sequence within 24 hours"
    elif total_score >= Decimal("40"):
        tier = "Tier 3 (Nurture)"
        win_prob = Decimal("0.05")
        sla = "Route to automated marketing nurture & monitor intent signals"
    else:
        tier = "Disqualified"
        win_prob = Decimal("0.00")
        sla = "Do not spend SDR/AE cycles; archive as non-ICP"

    weighted_acv = q2(est_acv * win_prob)

    # Generate tailored research brief hook
    if signals:
        top_signal = signals[0]
        tech_hook = f" running {', '.join(matched_tech[:2])}" if matched_tech else ""
        research_hook = (
            f"Lead with '{top_signal}' as timely trigger for {company}{tech_hook}; "
            f"pitch measurable ROI aligned with {industry or 'core'} workflows."
        )
    else:
        research_hook = (
            f"No active trigger signals yet for {company}; lead with industry benchmark "
            f"case study for {industry or 'similar teams'}."
        )

    return {
        "company_name": company,
        "domain": domain,
        "industry": industry,
        "employee_count": emp_count,
        "annual_revenue_usd": str(q2(revenue)),
        "geography": geo,
        "estimated_acv_usd": str(est_acv),
        "weighted_acv_usd": str(weighted_acv),
        "last_touch_days_ago": last_touch,
        "matched_tech": matched_tech,
        "buying_signals_count": len(signals),
        "contacts_count": len(contacts),
        "has_economic_buyer": has_eb,
        "has_free_webmail": has_free_webmail,
        "scores": {
            "firmographic": str(q2(firmo_score)),
            "technographic": str(q2(tech_score)),
            "persona": str(q2(persona_score)),
            "intent": str(q2(intent_score)),
            "total": str(total_score),
        },
        "tier": tier,
        "recommended_sla": sla,
        "research_hook": research_hook,
    }


def analyze_batch(data: Dict[str, Any]) -> Dict[str, Any]:
    batch_name = str(data.get("batch_name", "Unnamed Lead Batch"))
    icp = data.get("icp_profile", {})
    min_acv = to_dec(icp.get("min_target_acv_usd", "0"))
    accounts_raw: List[Dict[str, Any]] = data.get("accounts", [])

    scored = [score_account(a, icp) for a in accounts_raw]
    scored.sort(key=lambda x: to_dec(x["scores"]["total"]), reverse=True)

    findings: List[Finding] = []

    # ICP-001: Duplicate account domains
    seen_domains: Dict[str, int] = {}
    for a in scored:
        dom = a["domain"]
        if dom:
            seen_domains[dom] = seen_domains.get(dom, 0) + 1
    dup_domains = [d for d, cnt in seen_domains.items() if cnt > 1]
    if dup_domains:
        findings.append(
            Finding(
                rule_id="ICP-001",
                severity="CRITICAL",
                penalty=25,
                title="Duplicate Account Domains Detected",
                detail=f"Duplicate domains in batch risk double-outreach and CRM collision: {', '.join(sorted(dup_domains))}.",
                recommendation="Deduplicate accounts by normalized root domain before importing into CRM or outreach sequences.",
            )
        )

    # ICP-002: Free webmail on Tier 1 / Tier 2 accounts
    webmail_accts = [
        a["company_name"]
        for a in scored
        if a["tier"].startswith(("Tier 1", "Tier 2")) and a["has_free_webmail"]
    ]
    if webmail_accts:
        findings.append(
            Finding(
                rule_id="ICP-002",
                severity="HIGH",
                penalty=15,
                title="Unverified Free Webmail on Priority Accounts",
                detail=f"Tier 1/2 accounts contain free webmail addresses (gmail/yahoo/etc.): {', '.join(webmail_accts)}.",
                recommendation="Enrich with verified corporate domain emails before launching outbound sequences to protect sender reputation.",
            )
        )

    # ICP-003: Single-threaded Tier 1 account or missing Economic Buyer
    single_threaded_t1 = [
        a["company_name"]
        for a in scored
        if a["tier"].startswith("Tier 1") and (a["contacts_count"] < 2 or not a["has_economic_buyer"])
    ]
    if single_threaded_t1:
        findings.append(
            Finding(
                rule_id="ICP-003",
                severity="HIGH",
                penalty=15,
                title="Single-Threaded Tier 1 Accounts",
                detail=f"Tier 1 accounts lack multi-threading (>=2 contacts) or an Economic Buyer: {', '.join(single_threaded_t1)}.",
                recommendation="Map at least 1 Economic Buyer (VP/C-Level) and 1 Champion/Technical Evaluator before AE handoff.",
            )
        )

    # ICP-004: Stale high-priority accounts (>14 days untouched with active intent)
    stale_priority = [
        f"{a['company_name']} ({a['last_touch_days_ago']}d)"
        for a in scored
        if a["tier"].startswith(("Tier 1", "Tier 2"))
        and a["buying_signals_count"] > 0
        and a["last_touch_days_ago"] > 14
    ]
    if stale_priority:
        findings.append(
            Finding(
                rule_id="ICP-004",
                severity="MEDIUM",
                penalty=10,
                title="Stale High-Intent Priority Accounts",
                detail=f"Tier 1/2 accounts with active buying signals have gone >14 days without touch: {', '.join(stale_priority)}.",
                recommendation="Trigger immediate SLA escalation and re-engage with signal-specific messaging within 24 hours.",
            )
        )

    # ICP-005: Missing core firmographics
    missing_firmo = [
        a["company_name"]
        for a in scored
        if a["employee_count"] <= 0 or to_dec(a["annual_revenue_usd"]) <= ZERO
    ]
    if missing_firmo:
        findings.append(
            Finding(
                rule_id="ICP-005",
                severity="MEDIUM",
                penalty=10,
                title="Missing Core Firmographic Data",
                detail=f"Accounts missing employee count or annual revenue: {', '.join(missing_firmo)}.",
                recommendation="Enrich firmographic attributes prior to territory assignment to avoid mis-scoring ICP fit.",
            )
        )

    # ICP-006: Sub-threshold ACV on Tier 1/2 accounts
    low_acv = [
        f"{a['company_name']} (${a['estimated_acv_usd']})"
        for a in scored
        if min_acv > ZERO
        and a["tier"].startswith(("Tier 1", "Tier 2"))
        and to_dec(a["estimated_acv_usd"]) < min_acv
    ]
    if low_acv:
        findings.append(
            Finding(
                rule_id="ICP-006",
                severity="LOW",
                penalty=5,
                title="Sub-Threshold ACV on Priority Accounts",
                detail=f"Tier 1/2 accounts fall below minimum target ACV (${q2(min_acv)}): {', '.join(low_acv)}.",
                recommendation="Route sub-threshold deals to self-serve/PLG or SMB pooled SDR queues to preserve AE capacity.",
            )
        )

    # Pipeline Totals
    total_acv = sum((to_dec(a["estimated_acv_usd"]) for a in scored if a["tier"] != "Disqualified"), ZERO)
    total_weighted_acv = sum((to_dec(a["weighted_acv_usd"]) for a in scored), ZERO)
    t1_count = sum(1 for a in scored if a["tier"].startswith("Tier 1"))
    t2_count = sum(1 for a in scored if a["tier"].startswith("Tier 2"))
    t3_count = sum(1 for a in scored if a["tier"].startswith("Tier 3"))
    disq_count = sum(1 for a in scored if a["tier"] == "Disqualified")

    hygiene_score = max(0, 100 - sum(f.penalty for f in findings))
    if hygiene_score >= 90:
        grade = "A (Clean RevOps Pipeline)"
    elif hygiene_score >= 75:
        grade = "B (Minor Enrichment Needed)"
    elif hygiene_score >= 55:
        grade = "C (Pipeline Hygiene Gaps)"
    else:
        grade = "D (Critical CRM / Routing Risks)"

    return {
        "batch_name": batch_name,
        "hygiene_score": hygiene_score,
        "grade": grade,
        "summary": {
            "total_accounts": len(scored),
            "tier_1_count": t1_count,
            "tier_2_count": t2_count,
            "tier_3_count": t3_count,
            "disqualified_count": disq_count,
            "qualified_pipeline_acv_usd": str(q2(total_acv)),
            "weighted_pipeline_acv_usd": str(q2(total_weighted_acv)),
        },
        "accounts": scored,
        "findings": [dataclasses.asdict(f) for f in findings],
    }


def render_markdown(report: Dict[str, Any]) -> str:
    s = report["summary"]
    lines: List[str] = [
        f"# B2B ICP Lead-Scoring & Account Qualification Report — {report['batch_name']}",
        "",
        f"**CRM Pipeline Hygiene Score:** `{report['hygiene_score']}/100` — **{report['grade']}**",
        "",
        "## 1. Pipeline Summary",
        "| Metric | Value |",
        "| --- | ---: |",
        f"| Total Accounts Evaluated | {s['total_accounts']} |",
        f"| Tier 1 (AE Fast-Track) | {s['tier_1_count']} |",
        f"| Tier 2 (SDR Outbound) | {s['tier_2_count']} |",
        f"| Tier 3 (Nurture) | {s['tier_3_count']} |",
        f"| Disqualified | {s['disqualified_count']} |",
        f"| Qualified Pipeline ACV | ${s['qualified_pipeline_acv_usd']} |",
        f"| Weighted Pipeline ACV | ${s['weighted_pipeline_acv_usd']} |",
        "",
        "## 2. Ranked Account Qualification Table",
        "| Company | Domain | Score | Tier | Est. ACV | Weighted ACV | Signals |",
        "| --- | --- | ---: | --- | ---: | ---: | ---: |",
    ]
    for a in report["accounts"]:
        lines.append(
            f"| {a['company_name']} | `{a['domain']}` | **{a['scores']['total']}** | "
            f"{a['tier']} | ${a['estimated_acv_usd']} | ${a['weighted_acv_usd']} | {a['buying_signals_count']} |"
        )

    lines.extend(["", "## 3. Priority Account Research Briefs (Tier 1 & Tier 2)"])
    priority = [a for a in report["accounts"] if a["tier"].startswith(("Tier 1", "Tier 2"))]
    if not priority:
        lines.append("_No Tier 1 or Tier 2 accounts qualified in this batch._")
    else:
        for a in priority:
            lines.append(
                f"### {a['company_name']} (`{a['scores']['total']}/100` — {a['tier']})\n"
                f"- **Recommended SLA:** {a['recommended_sla']}\n"
                f"- **Outreach & Discovery Hook:** {a['research_hook']}\n"
                f"- **Matched Tech Stack:** {', '.join(a['matched_tech']) if a['matched_tech'] else 'None'}"
            )

    lines.extend(["", "## 4. RevOps Hygiene Audit Findings (`ICP-001` to `ICP-006`)"])
    if not report["findings"]:
        lines.append("- **PASS:** Zero CRM or routing hygiene issues detected (`100/100`).")
    else:
        for f in report["findings"]:
            lines.append(
                f"- **[{f['rule_id']}] {f['severity']} (-{f['penalty']} pts) — {f['title']}:** "
                f"{f['detail']} *Action:* {f['recommendation']}"
            )
    return "\n".join(lines) + "\n"


def write_csv(report: Dict[str, Any], out_path: pathlib.Path) -> None:
    fieldnames = [
        "company_name",
        "domain",
        "industry",
        "geography",
        "total_score",
        "tier",
        "estimated_acv_usd",
        "weighted_acv_usd",
        "recommended_sla",
        "research_hook",
    ]
    with out_path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=fieldnames)
        writer.writeheader()
        for a in report["accounts"]:
            writer.writerow(
                {
                    "company_name": a["company_name"],
                    "domain": a["domain"],
                    "industry": a["industry"],
                    "geography": a["geography"],
                    "total_score": a["scores"]["total"],
                    "tier": a["tier"],
                    "estimated_acv_usd": a["estimated_acv_usd"],
                    "weighted_acv_usd": a["weighted_acv_usd"],
                    "recommended_sla": a["recommended_sla"],
                    "research_hook": a["research_hook"],
                }
            )


def run_self_tests() -> int:
    print("Running 5 isolated self-tests for B2B ICP Lead-Scoring & Account Qualification Engine...")
    passed = 0

    # Test 1: Clean Tier 1 batch -> 100/100 hygiene score & exact Decimal weighted pipeline
    t1 = build_sample_batch()
    t1["accounts"] = [t1["accounts"][0]]  # Only Northstar Cloud Systems
    r1 = analyze_batch(t1)
    assert r1["hygiene_score"] == 100, f"Expected 100, got {r1['hygiene_score']} ({r1['findings']})"
    assert r1["accounts"][0]["scores"]["total"] == "100.00"
    assert r1["accounts"][0]["tier"] == "Tier 1 (AE Fast-Track)"
    assert r1["summary"]["weighted_pipeline_acv_usd"] == "18000.00"
    passed += 1
    print("  [PASS] Test 1: Clean Tier 1 account scores 100/100 with exact Decimal weighted ACV ($18,000.00)")

    # Test 2: Free webmail (ICP-002) & stale high-intent lead (ICP-004)
    t2 = build_sample_batch()
    r2 = analyze_batch(t2)
    rules2 = {f["rule_id"] for f in r2["findings"]}
    assert {"ICP-002", "ICP-004"}.issubset(rules2), f"Expected ICP-002 & ICP-004, got {rules2}"
    assert r2["summary"]["disqualified_count"] == 1
    passed += 1
    print("  [PASS] Test 2: Free webmail (ICP-002), stale lead (ICP-004), and disqualification verified")

    # Test 3: Duplicate domains (ICP-001) & Single-threaded Tier 1 (ICP-003)
    t3 = build_sample_batch()
    acct_a = dict(t3["accounts"][0])
    acct_a["contacts"] = [{"name": "Only One", "title": "Sales Rep", "email": "rep@northstarcloud.io"}]
    acct_b = dict(t3["accounts"][0])
    t3["accounts"] = [acct_a, acct_b]
    r3 = analyze_batch(t3)
    rules3 = {f["rule_id"] for f in r3["findings"]}
    assert {"ICP-001", "ICP-003"}.issubset(rules3), f"Expected ICP-001 & ICP-003, got {rules3}"
    passed += 1
    print("  [PASS] Test 3: Duplicate domain collision (ICP-001) & single-threaded Tier 1 (ICP-003) caught")

    # Test 4: Missing firmographics (ICP-005) & Sub-threshold ACV (ICP-006)
    t4 = build_sample_batch()
    acct_low = dict(t4["accounts"][0])
    acct_low["employee_count"] = 0
    acct_low["estimated_acv_usd"] = "12000"
    t4["accounts"] = [acct_low]
    r4 = analyze_batch(t4)
    rules4 = {f["rule_id"] for f in r4["findings"]}
    assert {"ICP-005", "ICP-006"}.issubset(rules4), f"Expected ICP-005 & ICP-006, got {rules4}"
    passed += 1
    print("  [PASS] Test 4: Missing firmographics (ICP-005) & sub-threshold ACV (ICP-006) caught")

    # Test 5: Isolated TemporaryDirectory Markdown, JSON, and CSV exports
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = pathlib.Path(tmpdir)
        md_p = tmp / "icp_report.md"
        js_p = tmp / "icp_report.json"
        csv_p = tmp / "icp_scored_leads.csv"
        md_p.write_text(render_markdown(r2), encoding="utf-8")
        js_p.write_text(json.dumps(r2, indent=2), encoding="utf-8")
        write_csv(r2, csv_p)
        assert md_p.exists() and "Northstar Cloud Systems" in md_p.read_text(encoding="utf-8")
        assert json.loads(js_p.read_text(encoding="utf-8"))["summary"]["total_accounts"] == 3
        csv_lines = csv_p.read_text(encoding="utf-8").strip().splitlines()
        assert len(csv_lines) == 4  # header + 3 rows
    passed += 1
    print("  [PASS] Test 5: Isolated Markdown, JSON, and CRM-ready CSV exports verified")

    print(f"\nALL {passed}/5 SELF-TESTS PASSED.")
    return 0


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="B2B ICP Lead-Scoring & Account Qualification Engine (100% Offline, Exact Decimal Math)"
    )
    parser.add_argument("--input", type=str, help="Path to input ICP & accounts JSON file")
    parser.add_argument("--output-md", type=str, help="Optional path to write Markdown report")
    parser.add_argument("--output-json", type=str, help="Optional path to write JSON report")
    parser.add_argument("--output-csv", type=str, help="Optional path to write CRM-ready CSV")
    parser.add_argument("--init-sample", type=str, help="Write a sample ICP batch JSON file")
    parser.add_argument("--self-test", action="store_true", help="Run 5 isolated built-in self-tests")

    args = parser.parse_args(argv)

    if args.self_test:
        return run_self_tests()

    if args.init_sample:
        out_p = pathlib.Path(args.init_sample)
        out_p.write_text(json.dumps(build_sample_batch(), indent=2), encoding="utf-8")
        print(f"Sample ICP batch written to {out_p}")
        return 0

    if not args.input:
        parser.print_help()
        return 1

    in_p = pathlib.Path(args.input)
    if not in_p.exists():
        print(f"Error: Input file not found: {in_p}", file=sys.stderr)
        return 1

    data = json.loads(in_p.read_text(encoding="utf-8"))
    report = analyze_batch(data)
    md_text = render_markdown(report)

    if args.output_md:
        pathlib.Path(args.output_md).write_text(md_text, encoding="utf-8")
    if args.output_json:
        pathlib.Path(args.output_json).write_text(json.dumps(report, indent=2), encoding="utf-8")
    if args.output_csv:
        write_csv(report, pathlib.Path(args.output_csv))

    if not args.output_md and not args.output_json and not args.output_csv:
        print(md_text)
    else:
        print(
            f"ICP scoring complete: {report['batch_name']} | Hygiene Score: {report['hygiene_score']}/100 ({report['grade']})"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
