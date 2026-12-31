#!/usr/bin/env python3
"""
Sales Discovery-Call Script, Objection & BANT Scorer
Zero-dependency, 100% offline Python 3.10+ B2B sales discovery analyzer using exact Decimal math.
Computes talk-to-listen ratios, BANT qualification scores, objection detection & LAER rebuttals,
and audits calls against 6 deterministic coaching rules (DISC-001 to DISC-006).
"""

from __future__ import annotations

import argparse
import dataclasses
import decimal
from decimal import Decimal, ROUND_HALF_UP
import json
import pathlib
import re
import sys
import tempfile
from typing import Any, Dict, List, Optional

decimal.getcontext().prec = 28

ZERO = Decimal("0")
HUNDRED = Decimal("100")
CENT = Decimal("0.01")

OPEN_QUESTION_PATTERNS = (
    r"\bwhat\b",
    r"\bhow\b",
    r"\bwhy\b",
    r"\bwalk me through\b",
    r"\btell me about\b",
    r"\bdescribe\b",
    r"\bwhere do you see\b",
)

PAIN_METRIC_PATTERN = re.compile(
    r"(\$\d+|\d+%|\d+\s*(hours|hrs|days|weeks|months|k|m|million|thousand)|costing|losing|churn|bottleneck|delay|manual|slow|revenue)",
    re.IGNORECASE,
)

OBJECTION_CATALOG: Dict[str, Dict[str, Any]] = {
    "price_budget": {
        "label": "Price / Budget Constraint",
        "patterns": (r"too expensive", r"no budget", r"over budget", r"tight budget", r"cheaper", r"price is high", r"cost too much"),
        "rebuttal": "Acknowledge budget discipline, anchor on quantified cost-of-inaction, and propose a phased pilot or ROI business case for the CFO.",
        "probe_question": "If we could prove a 3x payback within 90 days, where could budget be reallocated from existing spend?",
    },
    "timing_not_now": {
        "label": "Timing / Deferral ('Not Now')",
        "patterns": (r"next quarter", r"next year", r"too busy", r"bad timing", r"circle back", r"not a priority right now"),
        "rebuttal": "Validate current priorities, isolate what changes next quarter, and quantify the monthly cost of waiting.",
        "probe_question": "What specific milestone changes next quarter, and what does waiting 90 days cost the team in missed targets?",
    },
    "incumbent_competitor": {
        "label": "Incumbent / Competitor Lock-In",
        "patterns": (r"already using", r"happy with our current", r"locked into", r"competitor", r"existing vendor", r"contract doesn't end"),
        "rebuttal": "Respect their current investment, avoid bashing the incumbent, and ask where the current tool still leaves manual gaps.",
        "probe_question": "What is the one workflow your current vendor still forces your team to handle in spreadsheets?",
    },
    "no_authority_committee": {
        "label": "Authority / Buying Committee",
        "patterns": (r"ask my boss", r"check with leadership", r"talk to the vp", r"not my decision", r"cfo has to approve", r"committee"),
        "rebuttal": "Empower the champion with a 1-page executive ROI brief and co-author the mutual action plan to bring the Economic Buyer into the next call.",
        "probe_question": "What metrics does your VP/CFO care about most when signing off on a new initiative like this?",
    },
    "security_compliance": {
        "label": "Security / Legal / Compliance",
        "patterns": (r"soc2", r"hipaa", r"gdpr", r"security review", r"infosec", r"legal review", r"data privacy"),
        "rebuttal": "Treat security as an accelerator: offer the security architecture pack and SOC2/privacy documentation upfront so InfoSec runs in parallel.",
        "probe_question": "Who leads your InfoSec review, and can we send them our offline/privacy architecture brief today to avoid late-stage delays?",
    },
    "status_quo_diy": {
        "label": "Status Quo / Build In-House",
        "patterns": (r"build it ourselves", r"in-house", r"internal team", r"spreadsheets work", r"doing it manually"),
        "rebuttal": "Compare total engineering opportunity cost and ongoing maintenance against immediate time-to-value.",
        "probe_question": "How many engineering sprints would it take to build and maintain this internally versus shipping core roadmap items?",
    },
}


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


def build_sample_call() -> Dict[str, Any]:
    return {
        "deal_name": "Meridian Logistics — Enterprise Automation",
        "prospect_company": "Meridian Logistics",
        "prospect_role": "VP of Operations",
        "rep_name": "Alex Rivera",
        "acv_usd": "48000",
        "economic_buyer_present": True,
        "budget_confirmed": True,
        "timeline_confirmed": True,
        "next_step_booked": True,
        "next_step_date": "2027-01-08",
        "transcript_turns": [
            {
                "speaker": "rep",
                "text": "Thanks for making time today. Walk me through how your ops team currently handles carrier reconciliation and where the biggest delays happen?",
            },
            {
                "speaker": "prospect",
                "text": "Right now we spend about 35 hours a week manually reconciling freight invoices across spreadsheets. Those billing errors are costing us roughly $18,000 a month in missed disputes and slow close cycles.",
            },
            {
                "speaker": "rep",
                "text": "That is a significant monthly leak. How does that delay impact your CFO's Q1 margin targets, and what happens if this stays manual for another two quarters?",
            },
            {
                "speaker": "prospect",
                "text": "Our CFO already flagged margin compression as a top Q1 priority. We have $60,000 earmarked in our Q1 ops automation budget and want a live pilot before March 1, though we will need a quick security review with InfoSec.",
            },
            {
                "speaker": "rep",
                "text": "What security documentation does your InfoSec lead usually require so we can send it today and keep the March 1 target on track?",
            },
            {
                "speaker": "prospect",
                "text": "Just a SOC2 summary and data flow overview. If you send that over, let's lock in January 8 with our Ops Director and InfoSec lead for the technical walkthrough.",
            },
        ],
    }


def _count_words(text: str) -> int:
    return len(re.findall(r"\b[\w'-]+\b", text))


def _is_open_question(text: str) -> bool:
    tl = text.lower()
    if "?" not in tl and not any(k in tl for k in ("walk me through", "tell me about", "describe")):
        return False
    return any(re.search(pat, tl) for pat in OPEN_QUESTION_PATTERNS)


def analyze_discovery_call(data: Dict[str, Any]) -> Dict[str, Any]:
    deal_name = str(data.get("deal_name", "Unnamed Discovery Call"))
    company = str(data.get("prospect_company", "Unknown Prospect"))
    prospect_role = str(data.get("prospect_role", "Stakeholder"))
    rep_name = str(data.get("rep_name", "Account Executive"))
    acv_usd = q2(to_dec(data.get("acv_usd", "0")))

    eb_present = bool(data.get("economic_buyer_present", False))
    budget_confirmed = bool(data.get("budget_confirmed", False))
    timeline_confirmed = bool(data.get("timeline_confirmed", False))
    next_step_booked = bool(data.get("next_step_booked", False))
    next_step_date = str(data.get("next_step_date", "")).strip()

    turns: List[Dict[str, Any]] = data.get("transcript_turns", [])

    rep_words = 0
    prospect_words = 0
    longest_rep_turn = 0
    open_q_count = 0
    pain_mentions = 0
    detected_objections: Dict[str, Dict[str, Any]] = {}

    for idx, turn in enumerate(turns):
        speaker = str(turn.get("speaker", "")).lower().strip()
        text = str(turn.get("text", "")).strip()
        wc = _count_words(text)

        if speaker in ("rep", "ae", "sdr", "seller"):
            rep_words += wc
            if wc > longest_rep_turn:
                longest_rep_turn = wc
            if _is_open_question(text):
                open_q_count += 1
        else:
            prospect_words += wc
            if PAIN_METRIC_PATTERN.search(text):
                pain_mentions += 1

            # Check objections
            tl = text.lower()
            for obj_key, meta in OBJECTION_CATALOG.items():
                if any(re.search(pat, tl) for pat in meta["patterns"]):
                    # Check if next rep turn asks a follow-up question or addresses it
                    handled = False
                    if idx + 1 < len(turns):
                        nxt = turns[idx + 1]
                        nxt_spk = str(nxt.get("speaker", "")).lower().strip()
                        nxt_txt = str(nxt.get("text", ""))
                        if nxt_spk in ("rep", "ae", "sdr", "seller") and ("?" in nxt_txt or len(nxt_txt) >= 35):
                            handled = True
                    previously_handled = bool(
                        detected_objections.get(obj_key, {}).get("handled_on_call", False)
                    )
                    detected_objections[obj_key] = {
                        "category": obj_key,
                        "label": meta["label"],
                        "excerpt": text[:160],
                        "handled_on_call": handled or previously_handled,
                        "recommended_rebuttal": meta["rebuttal"],
                        "recommended_probe_question": meta["probe_question"],
                    }

    total_words = rep_words + prospect_words
    if total_words > 0:
        rep_talk_pct = q2((Decimal(rep_words) / Decimal(total_words)) * HUNDRED)
        prospect_talk_pct = q2(HUNDRED - rep_talk_pct)
    else:
        rep_talk_pct = ZERO
        prospect_talk_pct = ZERO

    # BANT Scorecard (0-100)
    b_score = 25 if budget_confirmed else 0
    a_score = 25 if eb_present else (10 if any(k in prospect_role.lower() for k in ("director", "manager", "lead")) else 0)
    n_score = 25 if pain_mentions >= 1 else 0
    t_score = 25 if timeline_confirmed else 0
    bant_total = b_score + a_score + n_score + t_score

    if bant_total >= 85:
        bant_verdict = "Commit-Ready (Strong BANT)"
    elif bant_total >= 60:
        bant_verdict = "Qualified — Close Remaining BANT Gaps"
    elif bant_total >= 35:
        bant_verdict = "Early Discovery — Needs Multi-Threading & Quantification"
    else:
        bant_verdict = "At-Risk / Unqualified"

    # Coaching Audit Rules (DISC-001 to DISC-006)
    findings: List[Finding] = []

    if rep_talk_pct > Decimal("60.00"):
        findings.append(
            Finding(
                rule_id="DISC-001",
                severity="CRITICAL",
                penalty=25,
                title="Rep Talk-Ratio Exceeds 60% Ceiling",
                detail=f"Rep talked {rep_talk_pct}% of the call (target <= 45-55%, ceiling 60%).",
                recommendation="Pause after asking open-ended questions and aim for a 40/60 rep-to-prospect talk ratio.",
            )
        )

    if not next_step_booked:
        findings.append(
            Finding(
                rule_id="DISC-002",
                severity="HIGH",
                penalty=15,
                title="No Booked Next Step (BAMFAM Violation)",
                detail="Discovery call ended without a confirmed calendar follow-up or mutual action step.",
                recommendation="Reserve the final 5 minutes of every call to book the next meeting live on the calendar.",
            )
        )

    if pain_mentions == 0:
        findings.append(
            Finding(
                rule_id="DISC-003",
                severity="HIGH",
                penalty=15,
                title="Unquantified Business Pain / ROI Impact",
                detail="Prospect transcript contains zero quantified pain metrics (hours lost, dollar leak, churn, or SLA delay).",
                recommendation="Ask impact questions: 'How many hours or dollars per month does this bottleneck currently cost your team?'",
            )
        )

    if open_q_count < 3:
        findings.append(
            Finding(
                rule_id="DISC-004",
                severity="MEDIUM",
                penalty=10,
                title="Low Open-Ended Discovery Question Density",
                detail=f"Rep asked only {open_q_count} open-ended discovery questions (minimum recommended: 3).",
                recommendation="Lead with 'What', 'How', and 'Walk me through' prompts instead of yes/no pitch questions.",
            )
        )

    unhandled_objs = [o["label"] for o in detected_objections.values() if not o["handled_on_call"]]
    if unhandled_objs:
        findings.append(
            Finding(
                rule_id="DISC-005",
                severity="MEDIUM",
                penalty=10,
                title="Unhandled Prospect Objection Detected",
                detail=f"Objections raised without clear rep follow-up handling: {', '.join(unhandled_objs)}.",
                recommendation="Use the LAER framework (Listen, Acknowledge, Explore, Respond) before moving on from any objection.",
            )
        )

    if longest_rep_turn > 120:
        findings.append(
            Finding(
                rule_id="DISC-006",
                severity="LOW",
                penalty=5,
                title="Rep Monologue Wall (>120 Words)",
                detail=f"Longest single rep speaking turn was {longest_rep_turn} words (recommended max: 120 words).",
                recommendation="Break explanations into 30-second chunks followed by a micro-check-in question.",
            )
        )

    coaching_score = max(0, 100 - sum(f.penalty for f in findings))
    if coaching_score >= 90:
        coaching_grade = "A (Elite Discovery Execution)"
    elif coaching_score >= 75:
        coaching_grade = "B (Solid Call — Minor Refinements)"
    elif coaching_score >= 55:
        coaching_grade = "C (Coaching Intervention Needed)"
    else:
        coaching_grade = "D (Critical Pitch-Heavy / Deal-Risk Call)"

    # Generate Tailored Next-Call Script
    script_questions: List[str] = []
    if not budget_confirmed:
        script_questions.append("Budget: 'How have you budgeted for initiatives that deliver a 90-day payback like this in past quarters?'")
    if not eb_present:
        script_questions.append("Authority: 'Who else besides yourself signs off on the business case, and how can we include them on our next walkthrough?'")
    if pain_mentions == 0:
        script_questions.append("Need/Impact: 'If you had to put a rough dollar or weekly-hours estimate on this bottleneck, what is it costing today?'")
    if not timeline_confirmed:
        script_questions.append("Timeline: 'Is there a specific Q1/Q2 launch date or board goal working backward from which we should plan go-live?'")
    for obj in detected_objections.values():
        script_questions.append(f"Objection ({obj['label']}): '{obj['recommended_probe_question']}'")
    if not script_questions:
        script_questions.append("Mutual Action Plan: 'Let us confirm the exact success criteria for our pilot so sign-off is effortless on target date.'")

    return {
        "deal_name": deal_name,
        "prospect_company": company,
        "prospect_role": prospect_role,
        "rep_name": rep_name,
        "acv_usd": str(acv_usd),
        "coaching_score": coaching_score,
        "coaching_grade": coaching_grade,
        "metrics": {
            "rep_words": rep_words,
            "prospect_words": prospect_words,
            "total_words": total_words,
            "rep_talk_pct": str(rep_talk_pct),
            "prospect_talk_pct": str(prospect_talk_pct),
            "longest_rep_turn_words": longest_rep_turn,
            "open_ended_questions": open_q_count,
            "quantified_pain_mentions": pain_mentions,
            "next_step_booked": next_step_booked,
            "next_step_date": next_step_date or "UNSCHEDULED",
        },
        "bant": {
            "budget": b_score,
            "authority": a_score,
            "need": n_score,
            "timeline": t_score,
            "total": bant_total,
            "verdict": bant_verdict,
        },
        "objections": list(detected_objections.values()),
        "next_call_script": script_questions,
        "findings": [dataclasses.asdict(f) for f in findings],
    }


def render_markdown(report: Dict[str, Any]) -> str:
    m = report["metrics"]
    b = report["bant"]
    lines: List[str] = [
        f"# Sales Discovery-Call Audit & BANT Scorecard — {report['deal_name']}",
        "",
        f"**Rep:** {report['rep_name']} | **Prospect:** {report['prospect_company']} ({report['prospect_role']}) | **ACV:** `${report['acv_usd']}`",
        f"**Coaching Score:** `{report['coaching_score']}/100` — **{report['coaching_grade']}** | **BANT Score:** `{b['total']}/100` (**{b['verdict']}**)",
        "",
        "## 1. Call Talk-Ratio & Discovery Metrics",
        "| Metric | Value |",
        "| --- | ---: |",
        f"| Rep Talk Ratio | {m['rep_talk_pct']}% ({m['rep_words']} words) |",
        f"| Prospect Talk Ratio | {m['prospect_talk_pct']}% ({m['prospect_words']} words) |",
        f"| Longest Rep Monologue | {m['longest_rep_turn_words']} words |",
        f"| Open-Ended Questions Asked | {m['open_ended_questions']} |",
        f"| Quantified Pain Mentions | {m['quantified_pain_mentions']} |",
        f"| Next Step Booked | {'YES (' + m['next_step_date'] + ')' if m['next_step_booked'] else 'NO'} |",
        "",
        "## 2. BANT Qualification Breakdown",
        "| Dimension | Score | Max |",
        "| --- | ---: | ---: |",
        f"| Budget | {b['budget']} | 25 |",
        f"| Authority | {b['authority']} | 25 |",
        f"| Need / Quantified Pain | {b['need']} | 25 |",
        f"| Timeline | {b['timeline']} | 25 |",
        f"| **Total BANT** | **{b['total']}** | **100** |",
        "",
        "## 3. Detected Objections & LAER Rebuttal Playbook",
    ]
    if not report["objections"]:
        lines.append("_No explicit prospect objections detected in transcript._")
    else:
        for obj in report["objections"]:
            status = "HANDLED" if obj["handled_on_call"] else "NEEDS FOLLOW-UP"
            lines.append(
                f"### {obj['label']} (`{status}`)\n"
                f"- **Prospect Excerpt:** \"{obj['excerpt']}\"\n"
                f"- **LAER Rebuttal:** {obj['recommended_rebuttal']}\n"
                f"- **Probe Question:** {obj['recommended_probe_question']}"
            )

    lines.extend(["", "## 4. Tailored Next-Call Discovery Script"])
    for idx, q in enumerate(report["next_call_script"], 1):
        lines.append(f"{idx}. {q}")

    lines.extend(["", "## 5. Coaching Audit Findings (`DISC-001` to `DISC-006`)"])
    if not report["findings"]:
        lines.append("- **PASS:** Zero discovery coaching violations detected (`100/100`).")
    else:
        for f in report["findings"]:
            lines.append(
                f"- **[{f['rule_id']}] {f['severity']} (-{f['penalty']} pts) — {f['title']}:** "
                f"{f['detail']} *Action:* {f['recommendation']}"
            )
    return "\n".join(lines) + "\n"


def run_self_tests() -> int:
    print("Running 5 isolated self-tests for Sales Discovery-Call Script, Objection & BANT Scorer...")
    passed = 0

    # Test 1: Elite discovery call -> 100/100 coaching + 100/100 BANT
    r1 = analyze_discovery_call(build_sample_call())
    assert r1["coaching_score"] == 100, f"Expected 100, got {r1['coaching_score']} ({r1['findings']})"
    assert r1["bant"]["total"] == 100
    assert len(r1["objections"]) == 1 and r1["objections"][0]["category"] == "security_compliance"
    passed += 1
    print("  [PASS] Test 1: Elite discovery call scores 100/100 Coaching & 100/100 BANT")

    # Test 2: Pitch-heavy monologue (DISC-001 & DISC-006) + missing next step (DISC-002)
    t2 = {
        "deal_name": "Pitch Heavy Call",
        "prospect_company": "Acme Corp",
        "acv_usd": "30000",
        "next_step_booked": False,
        "transcript_turns": [
            {"speaker": "rep", "text": " ".join(["feature"] * 135)},
            {"speaker": "prospect", "text": "Interesting, thanks for sharing."},
        ],
    }
    r2 = analyze_discovery_call(t2)
    rules2 = {f["rule_id"] for f in r2["findings"]}
    assert {"DISC-001", "DISC-002", "DISC-003", "DISC-004", "DISC-006"}.issubset(rules2), f"Got {rules2}"
    passed += 1
    print("  [PASS] Test 2: Talk-ratio monologue (DISC-001/006), no next step (DISC-002), & no pain (DISC-003) caught")

    # Test 3: Unhandled price & timing objections (DISC-005)
    t3 = {
        "deal_name": "Objection Handling Test",
        "prospect_company": "Beta Co",
        "acv_usd": "20000",
        "next_step_booked": True,
        "transcript_turns": [
            {"speaker": "rep", "text": "What challenges are you facing today?"},
            {"speaker": "prospect", "text": "Honestly it is too expensive right now and we have no budget until next quarter."},
            {"speaker": "rep", "text": "Okay got it."},
        ],
    }
    r3 = analyze_discovery_call(t3)
    cats3 = {o["category"] for o in r3["objections"]}
    assert {"price_budget", "timing_not_now"}.issubset(cats3), f"Got {cats3}"
    assert "DISC-005" in {f["rule_id"] for f in r3["findings"]}
    passed += 1
    print("  [PASS] Test 3: Unhandled price & timing objections (DISC-005) & LAER playbooks verified")

    # Test 4: Partial BANT scoring & tailored follow-up script generation
    assert r3["bant"]["total"] == 0
    assert len(r3["next_call_script"]) >= 4
    passed += 1
    print("  [PASS] Test 4: Partial BANT scoring & gap-closing discovery script verified")

    # Test 5: Isolated TemporaryDirectory Markdown & JSON export
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = pathlib.Path(tmpdir)
        md_p = tmp / "discovery_report.md"
        js_p = tmp / "discovery_report.json"
        md_p.write_text(render_markdown(r1), encoding="utf-8")
        js_p.write_text(json.dumps(r1, indent=2), encoding="utf-8")
        assert md_p.exists() and "Meridian Logistics" in md_p.read_text(encoding="utf-8")
        assert json.loads(js_p.read_text(encoding="utf-8"))["bant"]["total"] == 100
    passed += 1
    print("  [PASS] Test 5: Isolated Markdown & JSON report exports verified")

    print(f"\nALL {passed}/5 SELF-TESTS PASSED.")
    return 0


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="Sales Discovery-Call Script, Objection & BANT Scorer (100% Offline, Exact Decimal Math)"
    )
    parser.add_argument("--input", type=str, help="Path to input discovery call JSON file")
    parser.add_argument("--output-md", type=str, help="Optional path to write Markdown report")
    parser.add_argument("--output-json", type=str, help="Optional path to write JSON report")
    parser.add_argument("--init-sample", type=str, help="Write a sample discovery call JSON file")
    parser.add_argument("--self-test", action="store_true", help="Run 5 isolated built-in self-tests")

    args = parser.parse_args(argv)

    if args.self_test:
        return run_self_tests()

    if args.init_sample:
        out_p = pathlib.Path(args.init_sample)
        out_p.write_text(json.dumps(build_sample_call(), indent=2), encoding="utf-8")
        print(f"Sample discovery call written to {out_p}")
        return 0

    if not args.input:
        parser.print_help()
        return 1

    in_p = pathlib.Path(args.input)
    if not in_p.exists():
        print(f"Error: Input file not found: {in_p}", file=sys.stderr)
        return 1

    data = json.loads(in_p.read_text(encoding="utf-8"))
    report = analyze_discovery_call(data)
    md_text = render_markdown(report)

    if args.output_md:
        pathlib.Path(args.output_md).write_text(md_text, encoding="utf-8")
    if args.output_json:
        pathlib.Path(args.output_json).write_text(json.dumps(report, indent=2), encoding="utf-8")

    if not args.output_md and not args.output_json:
        print(md_text)
    else:
        print(
            f"Discovery audit complete: {report['deal_name']} | Coaching: {report['coaching_score']}/100 | BANT: {report['bant']['total']}/100"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
