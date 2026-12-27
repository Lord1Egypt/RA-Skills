#!/usr/bin/env python3
"""
VakilPulse Indian Legal Bare-Act Mapper & Case Readiness Checker (Zero Dependencies)

Covers verified key mappings across:
  - IPC (1860) <-> BNS (Bharatiya Nyaya Sanhita, 2023)
  - CrPC (1973) <-> BNSS (Bharatiya Nagarik Suraksha Sanhita, 2023)
  - IEA (1872) <-> BSA (Bharatiya Sakshya Adhiniyam, 2023)
Plus deterministic statutory deadline & case readiness checks for Indian courts.

Usage examples:
  python scripts/indian_law_mapper.py --query "420"
  python scripts/indian_law_mapper.py --query "anticipatory bail"
  python scripts/indian_law_mapper.py --case-type ni138 --days-since-event 18 --has-docs yes
"""

import argparse
import json
import sys
from typing import Any, Dict, List

BARE_ACT_MAPPINGS: List[Dict[str, str]] = [
    # IPC -> BNS (2023)
    {"domain": "Criminal (Substantive)", "old_act": "IPC 120B", "new_act": "BNS 61", "offence": "Criminal Conspiracy", "notes": "Punishment for criminal conspiracy; verify substantive offence linkage."},
    {"domain": "Criminal (Substantive)", "old_act": "IPC 302", "new_act": "BNS 103", "offence": "Murder", "notes": "BNS 103(1) standard murder; 103(2) covers mob lynching by 5+ persons."},
    {"domain": "Criminal (Substantive)", "old_act": "IPC 304A", "new_act": "BNS 106", "offence": "Causing Death by Negligence", "notes": "BNS 106(1) general/medical negligence; 106(2) hit-and-run without reporting."},
    {"domain": "Criminal (Substantive)", "old_act": "IPC 306", "new_act": "BNS 108", "offence": "Abetment of Suicide", "notes": "Requires direct instigation or intentional aid established on record."},
    {"domain": "Criminal (Substantive)", "old_act": "IPC 307", "new_act": "BNS 109", "offence": "Attempt to Murder", "notes": "Non-bailable, Sessions triable; medical injury report is critical."},
    {"domain": "Criminal (Substantive)", "old_act": "IPC 323", "new_act": "BNS 115(2)", "offence": "Voluntarily Causing Hurt", "notes": "Non-cognizable, bailable; check MLC/injury certificate."},
    {"domain": "Criminal (Substantive)", "old_act": "IPC 354", "new_act": "BNS 74", "offence": "Assault / Criminal Force to Outrage Modesty", "notes": "Cognizable, non-bailable."},
    {"domain": "Criminal (Substantive)", "old_act": "IPC 376", "new_act": "BNS 64", "offence": "Punishment for Rape", "notes": "Verify BNS 64-70 for aggravated/specific categories."},
    {"domain": "Criminal (Substantive)", "old_act": "IPC 379", "new_act": "BNS 303(2)", "offence": "Theft", "notes": "Check BNS 304 for snatching (newly codified)."},
    {"domain": "Criminal (Substantive)", "old_act": "IPC 406", "new_act": "BNS 316(2)", "offence": "Criminal Breach of Trust", "notes": "Entrustment + dishonest misappropriation must both be pleaded."},
    {"domain": "Criminal (Substantive)", "old_act": "IPC 420", "new_act": "BNS 318(4)", "offence": "Cheating and Dishonestly Inducing Delivery of Property", "notes": "Distinguish civil breach of contract from fraudulent intention at inception."},
    {"domain": "Criminal (Substantive)", "old_act": "IPC 465 / 468", "new_act": "BNS 336", "offence": "Forgery / Forgery for Purpose of Cheating", "notes": "Verify BNS 336(2)-(3) and FSL handwriting/digital comparison."},
    {"domain": "Criminal (Substantive)", "old_act": "IPC 498A", "new_act": "BNS 85 / 86", "offence": "Cruelty by Husband or Relatives", "notes": "BNS 85 is punishment; BNS 86 defines cruelty. Check Arnesh Kumar guidelines."},
    {"domain": "Criminal (Substantive)", "old_act": "IPC 499 / 500", "new_act": "BNS 356", "offence": "Defamation", "notes": "BNS 356(2) adds community service as an alternative punishment."},
    {"domain": "Criminal (Substantive)", "old_act": "IPC 506", "new_act": "BNS 351", "offence": "Criminal Intimidation", "notes": "BNS 351(2) standard; 351(3) threat to cause death or grievous hurt."},
    # CrPC -> BNSS (2023)
    {"domain": "Criminal (Procedure)", "old_act": "CrPC 41 / 41A", "new_act": "BNSS 35 / 35(3)", "offence": "Arrest Without Warrant & Notice of Appearance", "notes": "Mandatory notice for offences punishable up to 7 years before arrest."},
    {"domain": "Criminal (Procedure)", "old_act": "CrPC 125", "new_act": "BNSS 144", "offence": "Order for Maintenance of Wives, Children and Parents", "notes": "File income & assets affidavit per Rajnesh v. Neha (SC)."},
    {"domain": "Criminal (Procedure)", "old_act": "CrPC 154", "new_act": "BNSS 173", "offence": "First Information Report (FIR) / Zero FIR / e-FIR", "notes": "BNSS 173 formally recognizes Zero FIR and electronic FIR (signature within 3 days)."},
    {"domain": "Criminal (Procedure)", "old_act": "CrPC 156(3)", "new_act": "BNSS 175(3)", "offence": "Magistrate Direction for Police Investigation", "notes": "Requires prior application to SP under BNSS 173(4) + sworn affidavit."},
    {"domain": "Criminal (Procedure)", "old_act": "CrPC 161 / 164", "new_act": "BNSS 180 / 183", "offence": "Police Statement / Magistrate Confession & Statement", "notes": "BNSS 180(3) permits audio-video recording of witness statements."},
    {"domain": "Criminal (Procedure)", "old_act": "CrPC 167", "new_act": "BNSS 187", "offence": "Remand & Default Bail (60 / 90 days)", "notes": "Verify police custody window under BNSS 187(2)-(3) carefully."},
    {"domain": "Criminal (Procedure)", "old_act": "CrPC 173", "new_act": "BNSS 193", "offence": "Police Chargesheet / Final Report", "notes": "Electronic submission and victim progress update within 90 days."},
    {"domain": "Criminal (Procedure)", "old_act": "CrPC 437", "new_act": "BNSS 480", "offence": "Regular Bail in Non-Bailable Offence (Magistrate)", "notes": "Verify proviso for women, sick, infirm, or under-16."},
    {"domain": "Criminal (Procedure)", "old_act": "CrPC 438", "new_act": "BNSS 482", "offence": "Anticipatory Bail (Sessions / High Court)", "notes": "Plead apprehension of arrest, roots in society, and cooperation with IO."},
    {"domain": "Criminal (Procedure)", "old_act": "CrPC 439", "new_act": "BNSS 483", "offence": "Special Powers of High Court / Sessions Court for Bail", "notes": "Attach FIR, remand order, and Sessions rejection order (if moving HC)."},
    {"domain": "Criminal (Procedure)", "old_act": "CrPC 482", "new_act": "BNSS 528", "offence": "Inherent Powers of High Court (Quashing FIR / Proceedings)", "notes": "Apply Bhajan Lal criteria or mutual settlement quashing principles."},
    # IEA -> BSA (2023)
    {"domain": "Evidence", "old_act": "IEA 25 / 27", "new_act": "BSA 23", "offence": "Confession to Police & Discovery Statement", "notes": "BSA 23 consolidates IEA 25, 26, and 27 proviso into one section."},
    {"domain": "Evidence", "old_act": "IEA 32", "new_act": "BSA 26", "offence": "Dying Declaration & Statements of Persons Who Cannot Be Called", "notes": "Check medical fitness certification and corroboration."},
    {"domain": "Evidence", "old_act": "IEA 65B", "new_act": "BSA 63", "offence": "Admissibility of Electronic Records & Certificate", "notes": "Mandatory signed Schedule Certificate (Part A + Part B expert/hash) for WhatsApp/emails/CCTV."},
    {"domain": "Evidence", "old_act": "IEA 101 / 102", "new_act": "BSA 104 / 105", "offence": "Burden of Proof", "notes": "Party asserting affirmative fact bears initial burden."},
]


def search_bare_act(query: str) -> Dict[str, Any]:
    q = (query or "").strip().lower()
    if not q:
        return {"query": query, "count": 0, "matches": []}

    matches = []
    for row in BARE_ACT_MAPPINGS:
        haystack = " ".join(
            [row["old_act"], row["new_act"], row["offence"], row["domain"], row["notes"]]
        ).lower()
        if q in haystack:
            matches.append(row)

    return {
        "query": query,
        "count": len(matches),
        "matches": matches[:8],
        "cutoff_rule": "Offences committed on or after 1 July 2024 are governed by BNS/BNSS/BSA; earlier offences follow IPC/CrPC/IEA (subject to ongoing procedural transitions).",
    }


def assess_case_readiness(
    case_type: str, days_since_event: int = 0, has_docs: str = "partial"
) -> Dict[str, Any]:
    ct = (case_type or "civil").strip().lower()
    docs = (has_docs or "partial").strip().lower()
    days = max(0, int(days_since_event))

    doc_pts = 35 if docs in {"yes", "complete", "all"} else (20 if docs == "partial" else 5)
    score = 45 + doc_pts
    urgency = "Normal"
    forum = "District / Civil Court of Competent Jurisdiction"
    deadline_note = "Verify exact article under the Limitation Act, 1963 (typically 3 years for contracts/money recovery)."
    checklist = [
        "Signed Vakalatnama & Client ID/Address Proof",
        "Chronological List of Dates & Events (Synopsis)",
        "BSA Section 63 Certificate for any WhatsApp/Email/Digital evidence",
    ]

    if ct in {"ni138", "cheque", "138"}:
        forum = "Judicial Magistrate First Class (JMFC) / Metropolitan Magistrate (where payee bank branch is situated)"
        if days > 30:
            urgency = "CRITICAL — Statutory Notice Window Exceeded"
            score = max(25, score - 35)
            deadline_note = f"{days} days elapsed since cheque return memo. Section 138(b) NI Act mandates demand notice within 30 DAYS of bank return memo!"
        elif days >= 20:
            urgency = "URGENT — Dispatch Notice Immediately"
            score = min(100, score + 15)
            deadline_note = f"{days}/30 days used. Dispatch statutory 15-day demand notice via Registered Post AD / Speed Post TODAY."
        else:
            urgency = "High — Within Statutory Window"
            score = min(100, score + 10)
            deadline_note = f"{days}/30 days used. Send demand notice within 30 days of return memo; wait 15 days after receipt; file complaint within 30 days thereafter."
        checklist = [
            "Original Dishonoured Cheque + Bank Return Memo (with date stamp)",
            "Underlying Invoice / Loan Agreement / Ledger proving legally enforceable debt",
            "Postal Receipt + Tracking Report for Statutory Demand Notice",
        ]
    elif ct in {"bail", "anticipatory_bail", "criminal"}:
        forum = "Sessions Court (first instance) / High Court under BNSS 482 (Anticipatory) or BNSS 483 (Regular)"
        urgency = "CRITICAL — Personal Liberty Matter"
        score = min(100, score + 15)
        deadline_note = "File without delay; check BNSS 35(3) notice compliance and BNSS 187 (60/90 days) default bail eligibility."
        checklist = [
            "Certified/True copy of FIR & Remand / Rejection Order",
            "Proof of permanent residence, employment, and clean antecedents",
            "Medical records or parity orders of co-accused (if applicable)",
        ]
    elif ct in {"writ", "high_court"}:
        forum = "High Court (Article 226/227 of the Constitution of India)"
        urgency = "High — Check Alternate Remedy & Delay/Laches"
        deadline_note = "No fixed statutory limitation, but unexplained delay/laches can defeat equitable Writ relief."
        checklist = [
            "Impugned Order / Notice challenged + Representation sent to Authority",
            "Pleading explaining why no equally efficacious alternate remedy exists",
            "Court Fee, Index, Synopsis, and Supporting Affidavit",
        ]
    elif ct in {"rera", "real_estate"}:
        forum = "State RERA Authority / Adjudicating Officer (under RERA, 2016)"
        urgency = "Medium-High — Possession / Refund Claim"
        deadline_note = "Verify promised possession date in registered Agreement for Sale and RERA project registration number."
        checklist = [
            "Registered Agreement for Sale + Allotment Letter",
            "All Payment Receipts & Bank Loan Sanction/Disbursal Statements",
            "RERA Registration Number & Builder Delay Correspondence",
        ]
    elif ct in {"family", "divorce", "maintenance"}:
        forum = "Family Court (Jurisdiction: marriage place, last resided together, or wife's current residence)"
        urgency = "Medium — Interim Relief / Mediation Ready"
        deadline_note = "For BNSS 144 maintenance, attach Income & Assets Disclosure Affidavit (Rajnesh v. Neha format)."
        checklist = [
            "Marriage Certificate / Marriage Photos & Invitation Card",
            "Income & Assets Affidavit (3 years ITR / 6 months Bank Statements)",
            "Child birth certificate & school fee receipts (if claiming child maintenance)",
        ]

    return {
        "case_type": ct,
        "readiness_score": max(0, min(100, score)),
        "urgency_tier": urgency,
        "applicable_forum": forum,
        "statutory_deadline_note": deadline_note,
        "required_checklist": checklist,
        "disclaimer": "Assistive legal tool only — verify all sections, local High Court rules, and limitation periods with a qualified enrolled Advocate before filing.",
    }


def main() -> int:
    parser = argparse.ArgumentParser(
        description="VakilPulse Indian Bare-Act Mapper (IPC/BNS, CrPC/BNSS, IEA/BSA) & Case Readiness Tool"
    )
    parser.add_argument("--query", default="", help="Section number or offence keyword (e.g. '420', '438', '65B', 'bail')")
    parser.add_argument("--case-type", default="", help="ni138 | bail | writ | civil | rera | family")
    parser.add_argument("--days-since-event", type=int, default=0, help="Days elapsed since cause of action / return memo")
    parser.add_argument("--has-docs", default="partial", help="yes | partial | no")
    args = parser.parse_args()

    output: Dict[str, Any] = {}
    if args.query:
        output["bare_act_lookup"] = search_bare_act(args.query)
    if args.case_type:
        output["case_readiness"] = assess_case_readiness(
            case_type=args.case_type,
            days_since_event=args.days_since_event,
            has_docs=args.has_docs,
        )
    if not output:
        output = {
            "usage_hint": "Pass --query '420' for Bare-Act lookup and/or --case-type ni138 --days-since-event 15 --has-docs yes for readiness check.",
            "total_verified_mappings": len(BARE_ACT_MAPPINGS),
        }

    print(json.dumps(output, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
