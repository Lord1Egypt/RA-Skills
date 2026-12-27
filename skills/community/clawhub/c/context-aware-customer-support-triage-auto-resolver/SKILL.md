---
name: context-aware-customer-support-triage-auto-resolver
description: Enterprise-grade, zero-dependency AI Agent Skill for customer support triage, SLA routing, risk detection, and knowledge-base auto-resolution with zero hallucinations.
version: 1.0.0
tags:
  - customer-support
  - triage
  - sla-routing
  - auto-resolution
  - risk-management
  - zero-dependency
author: Mohammad Nazir / Vexora AI
---

# Context-Aware Customer Support Triage & Auto-Resolver

## 1. Executive Summary & Core Mission
The **Context-Aware Customer Support Triage & Auto-Resolver** is a high-precision, zero-cost ($0.00) AI Agent Skill and Python 3.10+ CLI (`app.py`) for automating customer support ticket ingestion, intent classification, risk detection, SLA routing, and safe Knowledge Base auto-resolution.

Core guarantees:
1. **Zero Hallucination Guarantee:** Never fabricates refund promises, billing credits, API quotas, or unauthorized policy exceptions.
2. **Deterministic SLA Matrix:** Maps customer tier (`free`, `pro`, `enterprise`) + risk flags to P0–P3 priorities and exact SLA windows (`15m` to `24h`).
3. **Safe Auto-Resolution:** Only auto-resolves when Knowledge Base (KB) match confidence is `>= 0.90`, priority is `P2`/`P3`, and high-risk escalation flags are absent.
4. **Structured Human Handoff:** Escalates high-risk, angry, security, or outage tickets with an empathetic customer holding reply plus an internal engineering/billing handoff note.

---

## 2. Intent Routing & Queue Classification Table

| Intent Category | Keywords & Triggers | Default Queue | Routing Rule |
| :--- | :--- | :--- | :--- |
| **Outage / P0 Incident** | down, crash, 500 error, outage, total failure, offline | `ops_engineering` | Immediate P0/P1 escalation to On-Call Engineering. Bypass KB. |
| **Security / Compliance** | leak, breach, exploit, vuln, unauthorized, token stolen | `security_compliance` | Mandatory human escalation to Security Operations. |
| **Legal / Chargeback** | sue, lawyer, court, gdpr, chargeback, fraud, dispute | `legal_billing` | Mandatory human escalation. Never promise refunds automatically. |
| **Billing / Invoice** | invoice, receipt, payment method, tax id, billing | `billing_inquiry` | Auto-resolve if KB confidence >= 0.90; otherwise route to Billing. |
| **Technical Setup** | setup, install, configure, getting started, api key | `technical_setup` | Auto-resolve with verified KB setup steps. |
| **Account Access** | password, reset, login, sign in, locked out | `account_access` | Auto-resolve with verified self-service password reset KB. |

---

## 3. P0–P3 Priority & SLA Matrix

| Priority | SLA Target | Trigger Criteria | Action Protocol |
| :--- | :--- | :--- | :--- |
| **P0** | **15m** | Enterprise tier + System Outage | Page On-Call Engineering (`ops_engineering`) immediately. |
| **P1** | **1h** | Non-enterprise Outage, Pro/Enterprise Security/Legal/Chargeback, or angry Enterprise | Escalate to specialized queue with empathetic holding reply. |
| **P2** | **4h** | Standard Enterprise/Pro inquiry or negative-sentiment Free ticket | Auto-resolve if KB confidence >= 0.90 and zero high-risk flags; else queue. |
| **P3** | **24h** | Routine Free-tier inquiry | Auto-resolve via KB or route to `general_support`. |

---

## 4. Human-in-the-Loop Escalation Guardrails
Set `action: ESCALATE_HUMAN` immediately whenever any of the following apply:
1. `SECURITY_RISK` (breach, leak, exploit, unauthorized access)
2. `LEGAL_RISK` (lawsuit, lawyer, GDPR/compliance complaint, subpoena)
3. `CHARGEBACK_RISK` (chargeback, fraud, unauthorized charge)
4. `SYSTEM_OUTAGE` (production down, crash, 500 error)
5. KB confidence `< 0.90` or priority in `{P0, P1}`

---

## 5. Exact CLI Execution Commands
Run the zero-dependency Python 3.10+ CLI (`app.py`):

1. **Triage a single support ticket (JSON or human-readable):**
   `python app.py triage --subject "System Outage in Production" --body "Our cluster is returning 500 errors and our app is down." --customer-tier enterprise --json`

2. **Triage using a custom Knowledge Base JSON file:**
   `python app.py triage --subject "Password Reset" --body "Forgot my login password" --customer-tier free --kb ./company_kb.json --json`

3. **Batch-triage a JSON array of tickets (sorted P0 -> P3 with auto-resolution rate %):**
   `python app.py batch-triage ./tickets.json --json`

4. **Run the built-in 5-case verification suite:**
   `python app.py self-test`
