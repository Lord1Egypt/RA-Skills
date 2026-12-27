---
name: financial-promotion-review
description: Review financial ads, emails, web pages and social posts against US (FINRA, SEC, Reg Z) or UK (FCA) rules, with verified quotes, missing disclosures and compliant rewrites.
summary: "Review financial ads, emails, web pages and social posts against FCA, FINRA, SEC or Regulation Z rules: verified findings, missing disclosures and compliant rewrites."
version: "1.2.2"
license: MIT
tags: ["compliance", "financial-promotions", "marketing", "fintech", "banking", "investments"]
keywords: ["financial promotion review", "FCA financial promotions", "COBS 4", "Consumer Duty", "FINRA 2210", "SEC Marketing Rule", "Regulation Z advertising", "CONC 3", "crypto risk warning", "marketing compliance", "targeted support", "COBS 9B"]
use_cases:
  - "Check a fund, ISA or platform landing page against FCA rules before it goes live"
  - "Review a FINRA member's ad, email or social post for promissory claims and projections"
  - "Check an adviser's performance sheet for net returns, 1-5-10 year periods and testimonial disclosures"
  - "Find missing APRs, representative examples and payday-loan risk warnings in credit ads"
  - "Confirm crypto and high-risk investment promotions carry the FCA's prescribed warning word for word"
  - "Check UK targeted support journeys and emails for the COBS 9B label, limits and segment disclosures"
---

# Financial Promotion Review

For marketing compliance reviewers, product marketers, agencies and finfluencer managers at banks, lenders,
brokers, advisers, fund managers, platforms and crypto firms. You review a promotion before it's published
and produce a verdict, findings tied to exact quotes, the required disclosures that are met or missing, and
suggested compliant copy. You support the approver; you never approve a promotion yourself or conclude that a
rule was broken.

## Checklists

| Checklist | Use for |
|---|---|
| `references/checklists/uk-investments.md` | UK investment, fund, ISA, pension, platform, high-risk and crypto promotions (FCA COBS 4, Consumer Duty) |
| `references/checklists/us-broker-dealer.md` | FINRA member communications (Rule 2210) |
| `references/checklists/us-investment-adviser.md` | SEC-registered adviser advertisements (Marketing Rule 206(4)-1) |
| `references/checklists/credit-ads.md` | Loans, cards, car finance, BNPL, overdrafts, payday loans (US Regulation Z; UK CONC 3) |
| `references/checklists/uk-targeted-support.md` | UK targeted support journeys, emails and nudges (FCA COBS 9B disclosures plus COBS 4) |
| `references/checklists/_template.md` | Your firm's own approval checklist or another regime |

Pick by product and audience; ask if unclear (e.g. a dual-registered firm may need both US checklists: run
each). Each checklist has **must not** categories, **must include** items (some must be prominent, some must
use prescribed wording), hints that make the scan flag content, and severity rules.

Scripts (standard-library Python 3.8+):
- `scripts/segment_doc.py`: splits the promotion into numbered segments (headings, body, list items, image
  alt text, small print, hidden text, speaker notes) and applies the checklist's hints: keyword flags, triggered requirements, candidate
  evidence and exact-wording checks.
- `scripts/verify_findings.py`: checks your review against the document and the checklist.

## 1. Prepare

Get the promotion as a file: `.html`, `.eml`, `.docx` (footers and footnotes included), `.pptx` (speaker notes
included), `.md` or `.txt`. Each segment gets a kind: `heading`, `body`, `small` (tiny or faint text, footnotes,
page footers, a plain-text signature block), `hidden` (in the file but not visible, e.g. an email preheader set to
display:none) or `notes` (speaker notes). Hidden text is worth a look: claims hidden from the reader but shown in
inbox previews or to search engines still count. For a PDF, image or video, extract or transcribe the text
yourself first, keeping headings, small print and footnotes as separate paragraphs, and
mark small print with a leading `*` or `<small>` tags so prominence can be checked. Describe images in words if
they make claims (a chart, a rising arrow, a "guaranteed" badge).

```bash
python3 scripts/segment_doc.py promo.html --checklist references/checklists/uk-investments.md --out scan.json --segments segments.md
```

## 2. Review every segment (this is the real review)

Keyword hints catch only anticipated wording. Read **all** of `segments.md` against the checklist and judge the
overall impression too: a promotion can mislead through emphasis, layout or omission even when every sentence is
true. Check that headline claims are not contradicted by small print, that risks are as prominent as benefits,
and what an ordinary member of the target audience would take away.

Write `findings.json`:
```json
{"findings": [{"category": "promissory", "segment": 1, "quote": "your money is completely safe", "severity": "high",
               "explanation": "Equity fund; capital is at risk.", "fix": "Remove; state that capital is at risk."}],
 "cleared": {"regulator_endorsement": "FCA named only in the authorisation statement", "...": "..."},
 "required": {"risk_warning": {"status": "met", "segment": 7, "quote": "Capital at risk"},
              "past_performance_warning": {"status": "missing", "reason": "5-year return shown in segment 2 with no warning"},
              "high_risk_warning": {"status": "not_applicable", "reason": "mainstream fund, not a restricted mass market investment",
                                    "trigger_dismissed": "'tokens' in segment 5 refers to a loyalty scheme"}},
 "scan_flags_dismissed": {"2": "'best' is part of the fund's name in a sourced award"}}
```
- One finding per issue; quote the shortest exact words that show it (copy from `segments.md`).
- Every "must not" category is reported or cleared with a reason.
- Every "must include" item is `met` (segment and exact quote), `missing` (why it applies) or `not_applicable`
  (why not). Where the scan lists the item under "triggered", explain in `trigger_dismissed` why it doesn't
  apply, or mark it met or missing. Hidden text and speaker notes never meet an item. Items marked prominent
can't be met by small print alone; items with
  prescribed wording are met only by that exact text.
- Every keyword flag is covered by a finding (same segment and category) or dismissed with a reason.

## 3. Verify

```bash
python3 scripts/verify_findings.py findings.json scan.json
```

Fix every error and re-run until it prints `VERIFIED`. Never write up an unverified review.

## 4. Write the review

Follow `references/output-template.md`: verdict, findings, required items, suggested revised copy (marked
DRAFT, with placeholders instead of invented figures or sources), questions for the business, and what wasn't
checked. Cite rule areas by name and number from the checklist; don't quote rule text at length. If a checklist
notes that a rule is under review, mention that the approver should check the current version.

## Works well with

Other skills by the same author, on Agensi:
- **Financial Advisor Meeting Notes & Call Compliance QA**: for the conversations: compliance checks on client meeting transcripts.
