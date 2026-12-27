---
name: vendor-summit-report
description: "Build an executive-oriented deep-dive industry report for a major data/AI vendor conference (e.g. Snowflake Summit, Databricks Data+AI Summit / DAIS, Microsoft Build, Google Cloud Next, AWS re:Invent). Use this when the user wants a \"深度专题报告\" / \"专题报告\" / \"summit report\" / \"大会报告\" for a vendor event, especially as a follow-up to a previous one (e.g. \"等 databricks 大会过后用这个做报告\"). Produces three aligned deliverables — light-theme HTML, full Markdown, and a WeCom (企微) push version — using a fixed 8-section structure optimized for an industry-insider / executive reader, held to Gartner/Forrester analyst-note standards (state-don't-instruct, vendor-data caveats, a role-based buyer-recommendations section, and confidence-tagged Strategic Planning Assumptions). The HTML follows a judgment-headline + lead + bullet-point reading contract and is optionally put through a reader-fit review. The STRUCTURE and VISUAL STYLE are the reusable asset; the CONTENT (insights, analysis frameworks, industry extension) must be freshly derived from the actual conference — never copy the previous report's specific analytical frameworks (e.g. a \"七层治理生态\") into a new vendor's report. Covers the proven workflow: research → core judgment → insights-first → product panorama as support → customer evidence → competitive landscape → buyer recommendations → conference-specific industry extension → summary."
description_zh: 厂商大会深度专题报告
description_en: Vendor summit deep-dive report
version: "1.0.10"
agent_created: true
slug: "vendor-summit-report"
displayName: "Vendor Summit Report"
---

# Vendor Summit Report

Produce a research note for data/AI platform leaders, procurement and compliance decision-makers covering a specific vendor conference. Deliver aligned light-theme HTML, full Markdown, and a condensed enterprise-messaging draft. No external delivery or website deployment is part of report generation.

## Positioning and evidence

- Lead with a fresh judgment about what shipped, what did not, and why the distinction matters. Reuse the structure and visual components only. Do not copy the prior event's thesis, market lens, cases, numbers, or strategic assumptions. Do not turn the report into a vendor release, operational guide, pricing or evaluation matrix, due diligence memo, or investment note.
- Prefer dated session materials, release notes and product availability pages over previews. Distinguish a first announcement, a scope expansion, and a move to GA. Use GA, Public Preview, Private Preview, Roadmap, or Unverified, with dates, regions and eligibility where documented. A demo, booking page or vague timeframe is not availability.
- Keep vendor- and customer-reported results explicitly attributed and mark them as not independently verified where applicable. Do not equate different reporting periods, populations, workloads or test setups. Titles, tables, captions, summary and body must use the same strength of claim. Keep a source/evidence matrix outside the reader-facing deliverables.
- Use neutral third-person analysis. Separate observable release facts from the analyst's judgment. Organize technical takeaways around reusable product or architecture decisions, without burying them under legal or availability caveats. Keep buyer guidance at the level of assessment and questions, not an operating procedure.

## Eight sections

1. **Core judgment:** One central claim, the strategic premise, four takeaways, headline facts, and the evidence caveat.
2. **Observations:** Four or five independent analytical judgments. Keep product parameters and numeric restatements in the factual sections.
3. **Product panorama:** About five strategic releases with evidence and maturity tags; use collapsible secondary detail and a stack only when real dependency or containment exists.
4. **Customer evidence:** Four or five cases where available, with workload, result, attribution and limits. Fewer verified examples are preferable to filling a quota.
5. **Competitive landscape:** Distinguish the vendor's home market from adjacent markets, where evidence supports both. Do not extrapolate a home-market advantage or perform cross-vendor cost, performance or share benchmarking.
6. **Buyer implications:** Address data-platform leads, AI-platform leads, procurement and competing vendors separately. State a judgment plus the evidence and a question for each role; keep this section in all variants.
7. **Industry extension:** Derive the wider question from this event and state two to four open issues. Use a comparison or two-column treatment for peers, not a dependency stack.
8. **Summary:** Short-, medium- and longer-term judgments and one strategic planning assumption with a calendar year, conditions and confidence.

## Variants

- **HTML:** Open on the core judgment, not a large table of contents. Preserve the light style and compact navigation in `templates/report-template.html`. Use a claim headline (`.card-h`), a short lead (`.lead`) and scannable points (`.pts`) where a claim needs evidence. Use `.badges` for maturity, `.lim` and `.note` for limitations and attribution, `.num` for fact-layer figures only, `.pull` for a card-level conclusion and `.judg` for a section-level conclusion. Confirm markup balance, preserved text and responsive navigation after layout edits.
- **Markdown:** Use `templates/report-template.md` for the full eight-section structure, with the same judgments and qualifications but no obligation to copy HTML cards.
- **Enterprise-messaging draft:** Use `templates/wecom-template.md` for localized punctuation, section markers and attachment footer. Measure the actual body in UTF-8 bytes. Aim for at most 2,500 bytes for a narrow launch, 3,500 for a regular event and 3,900 for a dense event, with 4,096 as this template's hard budget. Cut optional case detail and open-question detail before buyer guidance or core caveats. If a number is retained, retain the qualifier; a deliberately omitted fact is not a conflicting fact.

## Final verification

1. Treat all template prose, examples and placeholder numbers as stale fixture data. Build an event-specific residue list from the actual template and prior event (names that do not apply, old dates, figures and thesis phrases). Scan only rendered/content regions, record legitimate reuse of the same vendor's names separately, and investigate each match rather than blindly replacing it. As this package has no bundled summit verifier, use explicit manual evidence checks; if a separately maintained approved validator is provided, run its known-good/known-bad checks before treating its result as evidence.
2. Compare standardized fact keys (entity, number, unit, window, scope, qualification and reference) across all three variants. Check common titles, numbers, conclusions and caveats where each point is present, plus intentional omissions. Different formatting or shorter scope is acceptable; substantive disagreement or lost qualifications block readiness.
3. Confirm eight full sections, early core judgment, dimensions and scope, status evidence, buyer roles, forecast horizon/confidence, readable HTML, and the actual byte count of the condensed text. Check that public-facing content contains only reader-relevant analysis, evidence and limitations. Optional reader-fit review asks representative readers what they conclude, what they skip, what lacks evidence and which figure they would not cite; resolve factual and positioning conflicts before style edits.
4. Hand off local assets only. Sharing or sending requires approval for the exact recipient or public destination and content. Internal or unpublished material must not be included in a public deployment.
