#!/usr/bin/env python3
"""
B2B SaaS Security Questionnaire & VSAQ Auto-Responder
Zero-dependency, 100% offline Python 3.10+ enterprise security questionnaire engine
using exact Decimal scoring. Maps SIG Lite / CAIQ / VSAQ buyer questions strictly to a
verified Trust Knowledge Base with zero hallucinations, audits 6 rules (SECQ-001 to SECQ-006),
and exports buyer-ready Markdown, JSON, and CSV spreadsheets.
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

TOKEN_RE = re.compile(r"[a-z0-9]{2,}")
STOPWORDS: Set[str] = {
    "do", "does", "you", "your", "are", "is", "the", "and", "for", "with", "that", "this",
    "have", "has", "all", "any", "how", "what", "from", "into", "their", "our", "in", "on", "of", "to",
}


def to_dec(val: Any, default: str = "0") -> Decimal:
    if val is None or val == "":
        return Decimal(default)
    return Decimal(str(val))


def q2(val: Decimal) -> Decimal:
    return val.quantize(CENT, rounding=ROUND_HALF_UP)


def tokenize(text: str) -> Set[str]:
    return {t for t in TOKEN_RE.findall(text.lower()) if t not in STOPWORDS}


@dataclasses.dataclass
class Finding:
    rule_id: str
    severity: str
    penalty: int
    title: str
    detail: str
    recommendation: str


def build_sample_questionnaire() -> Dict[str, Any]:
    return {
        "deal_name": "GlobalBank Enterprise Annual Contract",
        "prospect_company": "GlobalBank NA",
        "acv_usd": "120000.00",
        "trust_kb": [
            {
                "control_id": "KB-ENC-01",
                "domain": "Encryption",
                "keywords": ["encryption", "rest", "transit", "aes", "tls"],
                "status": "YES",
                "approved_answer": "All customer data is encrypted at rest using AES-256 and in transit using TLS 1.2/1.3.",
                "evidence_artifact": "SOC2 Type II Report Section CC6.1",
                "last_reviewed_days_ago": 45,
            },
            {
                "control_id": "KB-SSO-02",
                "domain": "Identity & Access",
                "keywords": ["sso", "saml", "oidc", "mfa", "authentication"],
                "status": "YES",
                "approved_answer": "Enterprise plans support SAML 2.0 and OIDC SSO with mandatory MFA enforcement.",
                "evidence_artifact": "",
                "last_reviewed_days_ago": 210,
            },
            {
                "control_id": "KB-PEN-03",
                "domain": "Vulnerability Management",
                "keywords": ["penetration", "pentest", "vulnerability", "annual", "scan"],
                "status": "PARTIAL",
                "approved_answer": "Automated vulnerability scans run weekly; annual third-party penetration test is scheduled for Q2.",
                "evidence_artifact": "Vulnerability Scan Executive Summary",
                "last_reviewed_days_ago": 30,
            },
            {
                "control_id": "KB-BCP-04",
                "domain": "Business Continuity",
                "keywords": ["backup", "disaster", "recovery", "rpo", "rto"],
                "status": "YES",
                "approved_answer": "Encrypted automated daily backups are replicated multi-region with 24h RPO and 4h RTO.",
                "evidence_artifact": "DR Tabletop Exercise Report 2026",
                "last_reviewed_days_ago": 60,
            },
        ],
        "questionnaire_items": [
            {
                "question_id": "Q-01",
                "domain": "Encryption",
                "question_text": "Is customer data encrypted at rest (AES-256) and in transit (TLS 1.2+)?",
                "deal_blocker": True,
            },
            {
                "question_id": "Q-02",
                "domain": "Identity & Access",
                "question_text": "Do you support SAML 2.0 SSO and MFA authentication for enterprise users?",
                "deal_blocker": True,
            },
            {
                "question_id": "Q-03",
                "domain": "Vulnerability Management",
                "question_text": "Do you perform annual third-party penetration testing and vulnerability scans?",
                "deal_blocker": False,
            },
            {
                "question_id": "Q-04",
                "domain": "Privacy & AI Governance",
                "question_text": "Do you train third-party foundation models on customer production data?",
                "deal_blocker": True,
            },
        ],
    }


def _match_question(question_text: str, q_domain: str, kb_entries: List[Dict[str, Any]]) -> Optional[tuple[Dict[str, Any], Decimal]]:
    q_tokens = tokenize(question_text)
    if not q_tokens:
        return None

    best_entry: Optional[Dict[str, Any]] = None
    best_score = ZERO

    for entry in kb_entries:
        kw_set = {str(k).lower().strip() for k in entry.get("keywords", []) if str(k).strip()}
        ans_tokens = tokenize(str(entry.get("approved_answer", "")))
        entry_tokens = kw_set | ans_tokens
        if not entry_tokens:
            continue

        kw_hits = len(q_tokens.intersection(kw_set))
        all_hits = len(q_tokens.intersection(entry_tokens))
        if kw_hits == 0 or all_hits == 0:
            continue

        # Weighted overlap favoring explicit KB keywords + domain match
        base_ratio = (Decimal(all_hits) + Decimal(kw_hits)) / Decimal(len(q_tokens) + max(1, len(kw_set)))
        domain_bonus = Decimal("0.15") if str(entry.get("domain", "")).lower().strip() == q_domain.lower().strip() else ZERO
        conf = min(Decimal("1.00"), base_ratio * Decimal("2.0") + domain_bonus)

        if conf > best_score:
            best_score = conf
            best_entry = entry

    if best_entry is None or best_score < Decimal("0.25"):
        return None
    return best_entry, q2(best_score * HUNDRED)


def process_questionnaire(data: Dict[str, Any]) -> Dict[str, Any]:
    deal_name = str(data.get("deal_name", "Unnamed Security Review"))
    prospect = str(data.get("prospect_company", "Unknown Prospect"))
    acv = q2(to_dec(data.get("acv_usd", "0")))
    kb_entries: List[Dict[str, Any]] = data.get("trust_kb", [])
    questions: List[Dict[str, Any]] = data.get("questionnaire_items", [])

    responses: List[Dict[str, Any]] = []
    auto_answered = 0
    blocker_failures: List[str] = []
    stale_controls: List[str] = []
    missing_evidence: List[str] = []
    partial_gaps: List[str] = []
    low_conf_matches: List[str] = []

    for q in questions:
        qid = str(q.get("question_id", "Q-?"))
        dom = str(q.get("domain", "General"))
        qtext = str(q.get("question_text", "")).strip()
        is_blocker = bool(q.get("deal_blocker", False))

        match = _match_question(qtext, dom, kb_entries)
        if match is None:
            status = "NEEDS_SME_REVIEW"
            conf_pct = ZERO
            ctrl_id = "UNMATCHED"
            answer = "[UNMATCHED — Requires Security SME Response; do not fabricate compliance claims.]"
            evidence = "NONE"
            if is_blocker:
                blocker_failures.append(f"{qid} (unmatched deal blocker)")
        else:
            entry, conf_pct = match
            auto_answered += 1
            status = str(entry.get("status", "YES")).upper().strip()
            ctrl_id = str(entry.get("control_id", "KB-?"))
            answer = str(entry.get("approved_answer", "")).strip()
            evidence = str(entry.get("evidence_artifact", "")).strip()
            review_age = int(entry.get("last_reviewed_days_ago") or 0)

            if is_blocker and status == "NO":
                blocker_failures.append(f"{qid} ({ctrl_id} status=NO)")
            if review_age > 180:
                stale_controls.append(f"{ctrl_id} ({review_age}d old)")
            if status == "YES" and not evidence:
                missing_evidence.append(f"{qid}/{ctrl_id}")
            if status == "PARTIAL":
                partial_gaps.append(f"{qid}/{ctrl_id}")
            if conf_pct < Decimal("40.00"):
                low_conf_matches.append(f"{qid} ({conf_pct}%)")

        responses.append(
            {
                "question_id": qid,
                "domain": dom,
                "deal_blocker": is_blocker,
                "question_text": qtext,
                "matched_control_id": ctrl_id,
                "confidence_pct": str(conf_pct),
                "status": status,
                "approved_answer": answer,
                "evidence_artifact": evidence or "MISSING",
            }
        )

    total_q = len(questions)
    coverage_pct = q2((Decimal(auto_answered) / Decimal(total_q)) * HUNDRED) if total_q > 0 else HUNDRED

    # 6 Security Questionnaire Readiness Rules (SECQ-001 to SECQ-006)
    findings: List[Finding] = []

    if blocker_failures:
        findings.append(
            Finding(
                rule_id="SECQ-001",
                severity="CRITICAL",
                penalty=25,
                title="Unresolved Deal-Blocker Security Question(s)",
                detail=f"Deal-blocker items failed or require SME review: {', '.join(blocker_failures)}.",
                recommendation="Escalate immediately to Security Lead/CTO to provide verified answer or signed compensating-control letter.",
            )
        )

    if coverage_pct < Decimal("75.00"):
        findings.append(
            Finding(
                rule_id="SECQ-002",
                severity="HIGH",
                penalty=15,
                title="Low Trust KB Auto-Resolution Coverage (<75%)",
                detail=f"Only {auto_answered}/{total_q} ({coverage_pct}%) questions matched verified Trust KB entries.",
                recommendation="Add newly answered controls into trust_kb after SME sign-off to raise future auto-fill rates above 85%.",
            )
        )

    if stale_controls:
        findings.append(
            Finding(
                rule_id="SECQ-003",
                severity="HIGH",
                penalty=15,
                title="Stale Trust Knowledge Base Controls (>180 Days)",
                detail=f"Matched controls exceed 180-day review freshness SLA: {', '.join(sorted(set(stale_controls)))}.",
                recommendation="Re-verify stale controls with Security/Engineering owners before submitting to enterprise buyers.",
            )
        )

    if missing_evidence:
        findings.append(
            Finding(
                rule_id="SECQ-004",
                severity="MEDIUM",
                penalty=10,
                title="YES Control Missing Evidence Artifact Citation",
                detail=f"Affirmative answers lack attached proof artifacts: {', '.join(missing_evidence)}.",
                recommendation="Link SOC2 section, architecture diagram, or policy PDF reference to avoid follow-up InfoSec ping-pong.",
            )
        )

    if partial_gaps:
        findings.append(
            Finding(
                rule_id="SECQ-005",
                severity="MEDIUM",
                penalty=10,
                title="Partial Control Compliance Requires Compensating Narrative",
                detail=f"Controls marked PARTIAL: {', '.join(partial_gaps)}.",
                recommendation="Include target remediation date and compensating security safeguards alongside PARTIAL answers.",
            )
        )

    if low_conf_matches:
        findings.append(
            Finding(
                rule_id="SECQ-006",
                severity="LOW",
                penalty=5,
                title="Low-Confidence KB Matches (<40%) Require Spot-Check",
                detail=f"Questions matched with <40% token confidence: {', '.join(low_conf_matches)}.",
                recommendation="Have a Solutions Engineer spot-check low-confidence rows before exporting final buyer CSV.",
            )
        )

    readiness_score = max(0, 100 - sum(f.penalty for f in findings))
    if readiness_score >= 90:
        grade = "A (Ready to Send to Buyer InfoSec)"
    elif readiness_score >= 75:
        grade = "B (Near Ready — Minor Evidence Polish)"
    elif readiness_score >= 55:
        grade = "C (SME Escalation Required Before Sending)"
    else:
        grade = "D (Critical Deal-Blocker Security Gaps)"

    return {
        "deal_name": deal_name,
        "prospect_company": prospect,
        "acv_usd": str(acv),
        "readiness_score": readiness_score,
        "grade": grade,
        "summary": {
            "total_questions": total_q,
            "auto_answered_count": auto_answered,
            "needs_sme_count": total_q - auto_answered,
            "auto_coverage_pct": str(coverage_pct),
            "deal_blocker_issues": len(blocker_failures),
        },
        "responses": responses,
        "findings": [dataclasses.asdict(f) for f in findings],
    }


def render_markdown(report: Dict[str, Any]) -> str:
    s = report["summary"]
    lines: List[str] = [
        f"# Enterprise Security Questionnaire & VSAQ Response — {report['deal_name']}",
        "",
        f"**Prospect:** {report['prospect_company']} | **ACV:** `${report['acv_usd']}`",
        f"**Deal Security Readiness Score:** `{report['readiness_score']}/100` — **{report['grade']}**",
        f"**Auto-Fill Coverage:** `{s['auto_answered_count']}/{s['total_questions']}` (**{s['auto_coverage_pct']}%**) | **Deal-Blocker Issues:** `{s['deal_blocker_issues']}`",
        "",
        "## 1. Questionnaire Response Matrix",
        "| ID | Domain | Blocker | Status | Conf. | Control | Approved Answer & Evidence |",
        "| --- | --- | --- | --- | ---: | --- | --- |",
    ]
    for r in report["responses"]:
        blk = "YES" if r["deal_blocker"] else "No"
        lines.append(
            f"| `{r['question_id']}` | {r['domain']} | {blk} | **{r['status']}** | "
            f"{r['confidence_pct']}% | `{r['matched_control_id']}` | {r['approved_answer']} *(Evidence: {r['evidence_artifact']})* |"
        )

    lines.extend(["", "## 2. InfoSec Deal-Readiness Findings (`SECQ-001` to `SECQ-006`)"])
    if not report["findings"]:
        lines.append("- **PASS:** Zero deal-blocker, evidence, or freshness issues detected (`100/100`).")
    else:
        for f in report["findings"]:
            lines.append(
                f"- **[{f['rule_id']}] {f['severity']} (-{f['penalty']} pts) — {f['title']}:** "
                f"{f['detail']} *Action:* {f['recommendation']}"
            )
    return "\n".join(lines) + "\n"


def write_csv(report: Dict[str, Any], out_path: pathlib.Path) -> None:
    fieldnames = [
        "question_id",
        "domain",
        "deal_blocker",
        "question_text",
        "status",
        "matched_control_id",
        "confidence_pct",
        "approved_answer",
        "evidence_artifact",
    ]
    with out_path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=fieldnames)
        writer.writeheader()
        for r in report["responses"]:
            writer.writerow(r)


def run_self_tests() -> int:
    print("Running 5 isolated self-tests for B2B SaaS Security Questionnaire & VSAQ Auto-Responder...")
    passed = 0

    # Test 1: Clean 100% matched, fresh, evidenced questionnaire -> 100/100
    t1 = build_sample_questionnaire()
    t1["trust_kb"][1]["evidence_artifact"] = "SSO Architecture Spec PDF"
    t1["trust_kb"][1]["last_reviewed_days_ago"] = 30
    t1["trust_kb"][2]["status"] = "YES"
    t1["questionnaire_items"] = t1["questionnaire_items"][:3]
    r1 = process_questionnaire(t1)
    assert r1["readiness_score"] == 100, f"Expected 100, got {r1['readiness_score']} ({r1['findings']})"
    assert r1["summary"]["auto_coverage_pct"] == "100.00"
    passed += 1
    print("  [PASS] Test 1: Fully matched & evidenced security questionnaire scores 100/100")

    # Test 2: Sample triggers SECQ-001 (unmatched blocker), SECQ-003 (stale), SECQ-004 (no evidence), SECQ-005 (partial)
    r2 = process_questionnaire(build_sample_questionnaire())
    rules2 = {f["rule_id"] for f in r2["findings"]}
    assert {"SECQ-001", "SECQ-003", "SECQ-004", "SECQ-005"} == rules2, f"Got {rules2}"
    passed += 1
    print("  [PASS] Test 2: Unmatched blocker (SECQ-001), stale KB (SECQ-003), missing evidence (SECQ-004), & partial (SECQ-005) caught")

    # Test 3: Low coverage triggers SECQ-002 (<75%)
    t3 = build_sample_questionnaire()
    t3["questionnaire_items"].append(
        {"question_id": "Q-05", "domain": "Physical", "question_text": "Are biometric turnstiles installed at headquarters?", "deal_blocker": False}
    )
    r3 = process_questionnaire(t3)
    assert "SECQ-002" in {f["rule_id"] for f in r3["findings"]}
    assert r3["summary"]["auto_coverage_pct"] == "60.00"
    passed += 1
    print("  [PASS] Test 3: Low KB coverage (<75%) triggers SECQ-002 with zero hallucinated answers")

    # Test 4: Verify unmatched items explicitly return NEEDS_SME_REVIEW
    q4 = next(r for r in r2["responses"] if r["question_id"] == "Q-04")
    assert q4["status"] == "NEEDS_SME_REVIEW" and q4["matched_control_id"] == "UNMATCHED"
    passed += 1
    print("  [PASS] Test 4: Zero-hallucination NEEDS_SME_REVIEW escalation verified")

    # Test 5: Isolated TemporaryDirectory Markdown, JSON, and CSV exports
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = pathlib.Path(tmpdir)
        md_p = tmp / "security_questionnaire_response.md"
        js_p = tmp / "security_questionnaire_response.json"
        csv_p = tmp / "security_questionnaire_filled.csv"
        md_p.write_text(render_markdown(r2), encoding="utf-8")
        js_p.write_text(json.dumps(r2, indent=2), encoding="utf-8")
        write_csv(r2, csv_p)
        assert md_p.exists() and "GlobalBank Enterprise Annual Contract" in md_p.read_text(encoding="utf-8")
        assert json.loads(js_p.read_text(encoding="utf-8"))["summary"]["total_questions"] == 4
        assert len(csv_p.read_text(encoding="utf-8").strip().splitlines()) == 5
    passed += 1
    print("  [PASS] Test 5: Isolated Markdown, JSON, and buyer-ready CSV exports verified")

    print(f"\nALL {passed}/5 SELF-TESTS PASSED.")
    return 0


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="B2B SaaS Security Questionnaire & VSAQ Auto-Responder (100% Offline)"
    )
    parser.add_argument("--input", type=str, help="Path to input questionnaire + Trust KB JSON file")
    parser.add_argument("--output-md", type=str, help="Optional path to write Markdown report")
    parser.add_argument("--output-json", type=str, help="Optional path to write JSON report")
    parser.add_argument("--output-csv", type=str, help="Optional path to write filled CSV spreadsheet")
    parser.add_argument("--init-sample", type=str, help="Write a sample questionnaire JSON file")
    parser.add_argument("--self-test", action="store_true", help="Run 5 isolated built-in self-tests")

    args = parser.parse_args(argv)

    if args.self_test:
        return run_self_tests()

    if args.init_sample:
        out_p = pathlib.Path(args.init_sample)
        out_p.write_text(json.dumps(build_sample_questionnaire(), indent=2), encoding="utf-8")
        print(f"Sample security questionnaire written to {out_p}")
        return 0

    if not args.input:
        parser.print_help()
        return 1

    in_p = pathlib.Path(args.input)
    if not in_p.exists():
        print(f"Error: Input file not found: {in_p}", file=sys.stderr)
        return 1

    data = json.loads(in_p.read_text(encoding="utf-8"))
    report = process_questionnaire(data)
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
            f"Security questionnaire complete: {report['deal_name']} | Readiness: {report['readiness_score']}/100 | Coverage: {report['summary']['auto_coverage_pct']}%"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
