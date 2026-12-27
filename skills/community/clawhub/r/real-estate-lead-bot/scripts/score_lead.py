#!/usr/bin/env python3
"""
LeadLoop Deterministic Real Estate Lead Scorer (Zero Dependencies)

Usage:
  python score_lead.py --budget specified --timeline immediate --financing preapproved \
    --location "Austin, TX" --property-type "3 Bed Condo" --visit-ready yes
"""

import argparse
import json
import sys


def score_lead(
    budget: str = "unknown",
    timeline: str = "unknown",
    financing: str = "unknown",
    location: str = "",
    property_type: str = "",
    visit_ready: str = "no",
) -> dict:
    b = (budget or "unknown").strip().lower()
    t = (timeline or "unknown").strip().lower()
    f = (financing or "unknown").strip().lower()
    loc = (location or "").strip()
    prop = (property_type or "").strip()
    vr = (visit_ready or "no").strip().lower()

    # 1. Timeline Urgency (max 30)
    if t in {"immediate", "now", "asap", "30d", "<30d", "this_month"}:
        timeline_pts = 30
    elif t in {"1-3m", "1_3_months", "within_3_months", "soon"}:
        timeline_pts = 22
    elif t in {"3-6m", "3_6_months", "quarter"}:
        timeline_pts = 12
    else:
        timeline_pts = 5

    # 2. Financing Readiness (max 25)
    if f in {"cash", "all_cash", "self_funded"}:
        financing_pts = 25
    elif f in {"preapproved", "pre-approved", "loan_approved", "approved"}:
        financing_pts = 22
    elif f in {"needs_loan", "mortgage", "loan"}:
        financing_pts = 12
    else:
        financing_pts = 6

    # 3. Budget Clarity (max 20)
    if b in {"unknown", "none", "not_specified", ""}:
        budget_pts = 4
    elif b in {"approximate", "flexible", "rough"}:
        budget_pts = 12
    else:
        budget_pts = 20

    # 4. Location & Property Specificity (max 15)
    if loc and prop:
        spec_pts = 15
    elif loc or prop:
        spec_pts = 8
    else:
        spec_pts = 3

    # 5. Site Visit Readiness (max 10)
    if vr in {"yes", "true", "1", "ready"}:
        visit_pts = 10
    elif vr in {"maybe", "open"}:
        visit_pts = 5
    else:
        visit_pts = 0

    total = timeline_pts + financing_pts + budget_pts + spec_pts + visit_pts
    total = max(0, min(100, total))

    if total >= 75:
        temperature = "Hot"
        priority_action = (
            "Respond within 5 minutes on WhatsApp & phone; lock a site visit slot today."
        )
    elif total >= 45:
        temperature = "Warm"
        priority_action = (
            "Send 2-3 matching options on WhatsApp + Email and ask the missing qualifying questions."
        )
    else:
        temperature = "Cold"
        priority_action = (
            "Place on a gentle 7-day educational drip and re-check timeline next week."
        )

    next_questions = []
    if budget_pts < 20:
        next_questions.append("What is your comfortable target budget range for this purchase?")
    if financing_pts < 22:
        next_questions.append("Are you planning an all-cash purchase or would you like home loan pre-approval support?")
    if timeline_pts < 22:
        next_questions.append("When are you hoping to finalize or move into the property?")
    if not loc:
        next_questions.append("Which specific neighborhoods or landmarks do you prefer?")
    if visit_pts < 10:
        next_questions.append("Would you prefer a weekday evening or weekend morning slot for a quick site visit?")

    while len(next_questions) < 3:
        fallback = [
            "Are you buying for self-use or rental investment?",
            "Do you have any must-have amenities (parking, balcony, gated security, transit access)?",
            "Will any other decision-makers be joining the site visit?",
        ]
        for q in fallback:
            if q not in next_questions and len(next_questions) < 3:
                next_questions.append(q)

    return {
        "lead_score": total,
        "temperature": temperature,
        "priority_action": priority_action,
        "breakdown": {
            "timeline_urgency": timeline_pts,
            "financing_readiness": financing_pts,
            "budget_clarity": budget_pts,
            "location_and_specs": spec_pts,
            "site_visit_intent": visit_pts,
        },
        "next_questions": next_questions[:3],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="LeadLoop Real Estate Lead Scorer")
    parser.add_argument("--budget", default="unknown", help="Budget value or 'specified'/'approximate'/'unknown'")
    parser.add_argument("--timeline", default="unknown", help="immediate | 1-3m | 3-6m | 6m+ | unknown")
    parser.add_argument("--financing", default="unknown", help="cash | preapproved | needs_loan | unknown")
    parser.add_argument("--location", default="", help="Preferred neighborhood or city")
    parser.add_argument("--property-type", default="", help="Property type e.g. '3 BHK Apartment'")
    parser.add_argument("--visit-ready", default="no", help="yes | maybe | no")
    args = parser.parse_args()

    result = score_lead(
        budget=args.budget,
        timeline=args.timeline,
        financing=args.financing,
        location=args.location,
        property_type=args.property_type,
        visit_ready=args.visit_ready,
    )
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
