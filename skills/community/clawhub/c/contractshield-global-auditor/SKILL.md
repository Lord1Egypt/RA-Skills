---
name: contractshield-global-auditor
description: Privacy-first global NDA, MSA, and freelance contract red-flag auditor — detects unlimited liability, background IP capture, unilateral termination, non-competes, and Net-90 traps offline with exact compromise redlines.
---

# ContractShield Global — NDA, MSA & Freelance Contract Auditor

Review commercial agreements, NDAs, MSAs, and freelance contracts locally in seconds before signing. **ContractShield Global** runs a zero-dependency Python red-flag scanner offline and generates polite, firm compromise redline clauses.

## When to Use This Skill

Activate this skill whenever the user wants to:
- Audit a global NDA, MSA, SaaS vendor contract, or freelance agreement for **commercial red flags** (`0–100 Contract Safety Score`).
- Catch **unlimited liability**, **background IP theft**, **unilateral termination**, **perpetual non-competes**, **auto-renewal traps**, and **Net 60/90 payment delays**.
- Draft ready-to-send **negotiation redlines** and a polite client email requesting safer terms.

---

## Step 1: Run the Deterministic Local Contract Scanner

Always run the bundled offline Python scanner first:

```bash
python scripts/contract_auditor.py --file ./contract.txt
```

Or with inline text:

```bash
python scripts/contract_auditor.py --text "Paste contract clauses here..."
```

---

## Step 2: Deliver the Commercial Redline Report

Present the output clearly:
1. **Contract Safety Score:** `XX / 100` (`SIGN_SAFE` / `NEGOTIATE_REDLINES` / `HIGH_LEGAL_RISK`).
2. **Red-Flag Table:** `Severity | Rule | Line | Risky Clause | Exact Compromise Redline`.
3. **Polite Negotiation Email:** Ready-to-send email to the client/vendor proposing the top 2–4 redlines without sounding confrontational.
4. **Mandatory Disclaimer:** Always note that this is assistive commercial review and high-stakes contracts should be reviewed by qualified legal counsel.
