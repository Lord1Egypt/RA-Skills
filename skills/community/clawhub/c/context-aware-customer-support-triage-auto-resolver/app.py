#!/usr/bin/env python3
"""
Context-Aware Customer Support Triage & Auto-Resolver
Vexora AI - EMP-16 / EMP-17 Implementation
Zero external dependencies (Python 3.10+ standard library only).
"""

import argparse
import json
import os
import sys
import tempfile
import unittest
from typing import Any, Dict, List, Optional, Tuple

# Default Knowledge Base for fallback and testing
DEFAULT_KB = [
    {
        "id": "KB-PASS-01",
        "keywords": ["password", "reset", "login", "sign in", "locked out", "forgot"],
        "intent": "account_access",
        "resolution": (
            "To reset your password, click 'Forgot Password' on the login page, "
            "enter your registered email address, and follow the secure link sent to your inbox."
        ),
        "confidence": 0.95
    },
    {
        "id": "KB-SET-02",
        "keywords": ["setup", "install", "configure", "getting started", "api key", "integration"],
        "intent": "technical_setup",
        "resolution": (
            "To get started with Vexora AI, navigate to Settings > API Keys, "
            "generate a new key, and paste it into your configuration header as described in our documentation."
        ),
        "confidence": 0.92
    },
    {
        "id": "KB-BIL-03",
        "keywords": ["invoice", "receipt", "billing", "payment method", "tax id"],
        "intent": "billing_inquiry",
        "resolution": (
            "You can download all past invoices and update your billing payment method "
            "directly from your Account Dashboard under the 'Billing & Subscriptions' tab."
        ),
        "confidence": 0.90
    }
]

PRIORITY_RANK = {"P0": 0, "P1": 1, "P2": 2, "P3": 3}


def load_knowledge_base(kb_path: Optional[str] = None) -> List[Dict[str, Any]]:
    """Loads knowledge base from a JSON file or returns the default KB."""
    if not kb_path:
        return DEFAULT_KB
    try:
        if not os.path.exists(kb_path):
            return DEFAULT_KB
        with open(kb_path, "r", encoding="utf-8") as f:
            data = json.load(f)
            if isinstance(data, list):
                return data
            if isinstance(data, dict) and "articles" in data:
                return data["articles"]
    except Exception:
        pass
    return DEFAULT_KB


def analyze_sentiment(text: str) -> str:
    """Deterministic keyword-based sentiment analysis."""
    lower_text = text.lower()
    angry_keywords = [
        "angry", "terrible", "horrible", "awful", "sucks", "hate", "worst",
        "useless", "incompetent", "furious", "outraged", "garbage", "trash"
    ]
    urgent_keywords = [
        "urgent", "immediately", "asap", "emergency", "critical", "down",
        "stopped working", "blocked", "failure", "broken"
    ]
    
    angry_count = sum(1 for kw in angry_keywords if kw in lower_text)
    urgent_count = sum(1 for kw in urgent_keywords if kw in lower_text)
    
    if angry_count > 0 or urgent_count >= 2:
        return "negative"
    if urgent_count == 1:
        return "neutral"
    return "positive"


def detect_risk_flags(subject: str, body: str) -> List[str]:
    """Detects enterprise, security, legal, and chargeback risk flags."""
    combined = f"{subject} {body}".lower()
    flags = []
    
    security_keywords = ["leak", "breach", "exploit", "vuln", "unauthorized", "token stolen", "hack"]
    legal_keywords = ["sue", "suing", "lawsuit", "lawyer", "attorney", "legal action", "court", "gdpr", "compliance", "subpoena"]
    chargeback_keywords = ["chargeback", "fraud", "unauthorized charge", "stolen card", "dispute charge"]
    outage_keywords = ["outage", "down", "crash", "500 error", "total failure", "offline"]
    
    if any(kw in combined for kw in security_keywords):
        flags.append("SECURITY_RISK")
    if any(kw in combined for kw in legal_keywords):
        flags.append("LEGAL_RISK")
    if any(kw in combined for kw in chargeback_keywords):
        flags.append("CHARGEBACK_RISK")
    if any(kw in combined for kw in outage_keywords):
        flags.append("SYSTEM_OUTAGE")
        
    return flags


def classify_intent_and_kb(subject: str, body: str, kb: List[Dict[str, Any]]) -> Tuple[str, Optional[str], float]:
    """Classifies intent and matches against Knowledge Base articles."""
    combined = f"{subject} {body}".lower()
    
    best_match = None
    highest_score = 0.0
    matched_intent = "general_inquiry"
    
    for article in kb:
        keywords = article.get("keywords", [])
        matches = sum(1 for kw in keywords if kw in combined)
        if matches > 0:
            score = article.get("confidence", 0.85) + (matches * 0.02)
            score = min(score, 1.0)
            if score > highest_score:
                highest_score = score
                best_match = article.get("resolution")
                matched_intent = article.get("intent", "general_inquiry")
                
    if highest_score == 0.0:
        # Fallback heuristic intent detection
        if "password" in combined or "login" in combined:
            matched_intent = "account_access"
        elif "setup" in combined or "api" in combined:
            matched_intent = "technical_setup"
        elif "invoice" in combined or "billing" in combined:
            matched_intent = "billing_inquiry"
        elif any(w in combined for w in ["down", "error", "fail"]):
            matched_intent = "outage_incident"
            
    return matched_intent, best_match, highest_score


def determine_priority_and_sla(customer_tier: str, risk_flags: List[str], sentiment: str) -> Tuple[str, str, str]:
    """Calculates deterministic P0-P3 priority, SLA target, and routing queue."""
    tier = customer_tier.lower()
    
    # Priority determination
    if "SYSTEM_OUTAGE" in risk_flags and tier == "enterprise":
        priority = "P0"
        sla = "15m"
        queue = "ops_engineering"
    elif "SECURITY_RISK" in risk_flags or "LEGAL_RISK" in risk_flags or "CHARGEBACK_RISK" in risk_flags:
        priority = "P1" if tier in ["enterprise", "pro"] else "P2"
        sla = "1h" if priority == "P1" else "4h"
        queue = "security_compliance" if "SECURITY_RISK" in risk_flags else "legal_billing"
    elif "SYSTEM_OUTAGE" in risk_flags:
        priority = "P1"
        sla = "1h"
        queue = "ops_engineering"
    elif tier == "enterprise":
        priority = "P1" if sentiment == "negative" else "P2"
        sla = "1h" if priority == "P1" else "4h"
        queue = "enterprise_support"
    elif tier == "pro":
        priority = "P2"
        sla = "4h"
        queue = "pro_support"
    else:
        priority = "P3"
        sla = "24h"
        queue = "general_support"
        
        # Sentiment escalation adjustment for free tier
        if sentiment == "negative" and priority == "P3":
            priority = "P2"
            sla = "4h"
            
    return priority, sla, queue


def triage_ticket(subject: str, body: str, customer_tier: str = "free", kb_path: Optional[str] = None) -> Dict[str, Any]:
    """Performs full end-to-end triage on a support ticket."""
    kb = load_knowledge_base(kb_path)
    sentiment = analyze_sentiment(body)
    risk_flags = detect_risk_flags(subject, body)
    intent, kb_resolution, kb_confidence = classify_intent_and_kb(subject, body, kb)
    priority, sla_target, routing_queue = determine_priority_and_sla(customer_tier, risk_flags, sentiment)
    
    # Determine action: Auto-resolve only if no severe risk flags and KB confidence is high
    has_high_risk = len(risk_flags) > 0 and any(f in ["SECURITY_RISK", "LEGAL_RISK", "CHARGEBACK_RISK"] for f in risk_flags)
    if kb_resolution and kb_confidence >= 0.90 and not has_high_risk and priority in ["P2", "P3"]:
        action = "AUTO_RESOLVE"
        customer_reply_draft = (
            f"Hello,\n\nThank you for reaching out to Vexora AI Support. "
            f"Based on your inquiry, here is the verified solution:\n\n{kb_resolution}\n\n"
            f"If you need further assistance, please reply directly to this message."
        )
        internal_handoff_note = f"Auto-resolved via KB match ({kb_confidence:.2f} confidence). No human intervention required."
    else:
        action = "ESCALATE_HUMAN"
        customer_reply_draft = (
            f"Hello,\n\nThank you for contacting Vexora AI Support. We have received your request "
            f"and escalated it to our specialized team (Queue: {routing_queue}). A support engineer will "
            f"follow up with you within your SLA window ({sla_target})."
        )
        internal_handoff_note = (
            f"Escalated to human queue '{routing_queue}'. Priority: {priority}, SLA: {sla_target}. "
            f"Risk Flags: {risk_flags or 'None'}. Sentiment: {sentiment}. Intent: {intent}."
        )
        
    return {
        "subject": subject,
        "customer_tier": customer_tier.lower(),
        "intent": intent,
        "sentiment": sentiment,
        "risk_flags": risk_flags,
        "priority": priority,
        "sla_target": sla_target,
        "routing_queue": routing_queue,
        "kb_match": kb_resolution is not None,
        "kb_confidence": round(kb_confidence, 2),
        "action": action,
        "customer_reply_draft": customer_reply_draft,
        "internal_handoff_note": internal_handoff_note
    }


def batch_triage_tickets(tickets_path: str, kb_path: Optional[str] = None) -> Dict[str, Any]:
    """Triages a batch of tickets from a JSON file, sorts by priority, and computes metrics."""
    with open(tickets_path, "r", encoding="utf-8") as f:
        tickets = json.load(f)
        
    triaged_results = []
    auto_resolved_count = 0
    
    for t in tickets:
        subj = t.get("subject", "No Subject")
        body = t.get("body", "")
        tier = t.get("customer_tier", "free")
        res = triage_ticket(subj, body, customer_tier=tier, kb_path=kb_path)
        if res["action"] == "AUTO_RESOLVE":
            auto_resolved_count += 1
        triaged_results.append(res)
        
    # Sort by priority rank (P0 -> P1 -> P2 -> P3)
    triaged_results.sort(key=lambda x: PRIORITY_RANK.get(x["priority"], 3))
    
    total = len(triaged_results)
    auto_res_rate = (auto_resolved_count / total * 100.0) if total > 0 else 0.0
    
    queue_distribution = {}
    for r in triaged_results:
        q = r["routing_queue"]
        queue_distribution[q] = queue_distribution.get(q, 0) + 1
        
    return {
        "total_tickets": total,
        "auto_resolved_count": auto_resolved_count,
        "auto_resolution_rate_pct": round(auto_res_rate, 2),
        "queue_distribution": queue_distribution,
        "triaged_tickets": triaged_results
    }


class TestSupportTriage(unittest.TestCase):
    """Isolated self-test suite fulfilling Vexora AI validation requirements."""

    def test_01_enterprise_outage_escalation(self):
        res = triage_ticket(
            subject="Critical 500 Outage",
            body="Our entire production environment is down and crashing.",
            customer_tier="enterprise"
        )
        self.assertEqual(res["priority"], "P0")
        self.assertEqual(res["sla_target"], "15m")
        self.assertEqual(res["routing_queue"], "ops_engineering")
        self.assertEqual(res["action"], "ESCALATE_HUMAN")

    def test_02_angry_chargeback_escalation(self):
        res = triage_ticket(
            subject="Fraudulent chargeback demand",
            body="Terrible service! You stole my money with an unauthorized charge, I am filing a chargeback and suing!",
            customer_tier="pro"
        )
        self.assertEqual(res["action"], "ESCALATE_HUMAN")
        self.assertIn("CHARGEBACK_RISK", res["risk_flags"])
        self.assertIn("LEGAL_RISK", res["risk_flags"])

    def test_03_routine_kb_auto_resolve(self):
        res = triage_ticket(
            subject="Password reset help",
            body="How do I reset my password because I forgot how to sign in?",
            customer_tier="free"
        )
        self.assertEqual(res["action"], "AUTO_RESOLVE")
        self.assertTrue(res["kb_match"])
        self.assertGreaterEqual(res["kb_confidence"], 0.90)

    def test_04_custom_kb_loading(self):
        custom_kb = [{
            "id": "KB-CUST-99",
            "keywords": ["customwidget"],
            "intent": "widget_help",
            "resolution": "Use the customwidget config flag.",
            "confidence": 0.98
        }]
        with tempfile.NamedTemporaryFile(mode="w", delete=False, suffix=".json") as tmp:
            json.dump(custom_kb, tmp)
            tmp_name = tmp.name
        try:
            kb = load_knowledge_base(tmp_name)
            self.assertEqual(len(kb), 1)
            self.assertEqual(kb[0]["id"], "KB-CUST-99")
        finally:
            os.unlink(tmp_name)

    def test_05_batch_triage_and_sorting(self):
        batch_data = [
            {"subject": "General question", "body": "How are you?", "customer_tier": "free"},
            {"subject": "Production Down", "body": "System crash emergency", "customer_tier": "enterprise"},
            {"subject": "Password reset", "body": "Need to reset my password", "customer_tier": "pro"}
        ]
        with tempfile.NamedTemporaryFile(mode="w", delete=False, suffix=".json") as tmp:
            json.dump(batch_data, tmp)
            tmp_name = tmp.name
        try:
            batch_result = batch_triage_tickets(tmp_name)
            self.assertEqual(batch_result["total_tickets"], 3)
            # Verify sorting: P0/P1 first
            priorities = [t["priority"] for t in batch_result["triaged_tickets"]]
            self.assertEqual(priorities[0], "P0")
        finally:
            os.unlink(tmp_name)


def run_self_tests() -> int:
    """Runs the test suite and returns exit code 0 on success, 1 on failure."""
    suite = unittest.TestLoader().loadTestsFromTestCase(TestSupportTriage)
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    return 0 if result.wasSuccessful() else 1


def print_usage():
    print("Vexora AI - Context-Aware Customer Support Triage & Auto-Resolver")
    print("Usage:")
    print("  python app.py triage --subject '<subj>' --body '<body>' [--customer-tier free|pro|enterprise] [--kb <kb.json>] [--json]")
    print("  python app.py batch-triage <tickets.json> [--kb <kb.json>] [--json]")
    print("  python app.py self-test")


def main():
    if len(sys.argv) < 2:
        print_usage()
        sys.exit(0)
        
    command = sys.argv[1]
    
    if command == "self-test":
        sys.exit(run_self_tests())
        
    parser = argparse.ArgumentParser(description="Context-Aware Support Triage CLI")
    subparsers = parser.add_subparsers(dest="command")
    
    # Triage parser
    triage_parser = subparsers.add_parser("triage", help="Triage a single ticket")
    triage_parser.add_argument("--subject", required=True, help="Ticket subject")
    triage_parser.add_argument("--body", required=True, help="Ticket body description")
    triage_parser.add_argument("--customer-tier", default="free", choices=["free", "pro", "enterprise"], help="Customer tier")
    triage_parser.add_argument("--kb", default=None, help="Path to custom knowledge base JSON")
    triage_parser.add_argument("--json", action="store_true", help="Output raw JSON")
    
    # Batch triage parser
    batch_parser = subparsers.add_parser("batch-triage", help="Triage a JSON batch of tickets")
    batch_parser.add_argument("tickets_json", help="Path to JSON file containing list of tickets")
    batch_parser.add_argument("--kb", default=None, help="Path to custom knowledge base JSON")
    batch_parser.add_argument("--json", action="store_true", help="Output raw JSON")
    
    args = parser.parse_args(sys.argv[1:])
    
    if args.command == "triage":
        result = triage_ticket(args.subject, args.body, customer_tier=args.customer_tier, kb_path=args.kb)
        if args.json:
            print(json.dumps(result, indent=2))
        else:
            print(f"\n--- Support Ticket Triage Result ---")
            print(f"Subject:       {result['subject']}")
            print(f"Customer Tier: {result['customer_tier'].upper()}")
            print(f"Intent:        {result['intent']}")
            print(f"Sentiment:     {result['sentiment']}")
            print(f"Risk Flags:    {result['risk_flags'] or 'None'}")
            print(f"Priority:      {result['priority']} (SLA: {result['sla_target']})")
            print(f"Routing Queue: {result['routing_queue']}")
            print(f"Action:        {result['action']} (KB Match: {result['kb_match']}, Confidence: {result['kb_confidence']})")
            print(f"\n[Customer Reply Draft]\n{result['customer_reply_draft']}")
            print(f"\n[Internal Handoff Note]\n{result['internal_handoff_note']}\n")
            
    elif args.command == "batch-triage":
        result = batch_triage_tickets(args.tickets_json, kb_path=args.kb)
        if args.json:
            print(json.dumps(result, indent=2))
        else:
            print(f"\n--- Batch Triage Summary ---")
            print(f"Total Tickets:             {result['total_tickets']}")
            print(f"Auto-Resolved Count:       {result['auto_resolved_count']}")
            print(f"Auto-Resolution Rate:      {result['auto_resolution_rate_pct']}%")
            print(f"Queue Distribution:        {result['queue_distribution']}")
            print(f"\nTriaged Tickets (Sorted by Priority):")
            for idx, t in enumerate(result['triaged_tickets'], 1):
                print(f"  {idx}. [{t['priority']}] {t['subject']} -> {t['action']} ({t['routing_queue']})")
            print()
    else:
        print_usage()
        sys.exit(0)


if __name__ == "__main__":
    main()
