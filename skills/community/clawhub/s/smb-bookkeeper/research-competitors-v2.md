# SMB Bookkeeper — Competitor Detail (research v2, 2026-11-11)

Detail for `research-notes-v2.md`. All checks 2026-11-11 unless dated otherwise. Prices/ratings are that date's snapshot — re-verify before quoting publicly; never quote competitor prices as permanent.

## Wave — free giant, unusable outside North America
- Geography (Wave support page, updated 8 Sep 2026): "In November 2020, Wave announced a shift to focus exclusively on the US and Canada… users outside the US and Canada can no longer send invoices or reminders through Wave." A Bangladeshi business cannot send an invoice through Wave at all.
- Trustpilot 3.1/5, 564 reviews (Nov 2026). Dominant 2026 complaint: held funds — "$7,000 of my clients' money" held (Aug 2026), "holding over $15,000 in customer funds" (2026), first-payment holds up to 70 days for "unable to verify my business" with no specific reason/fix (Capterra 25 Jun 2026; Trustpilot 3 Nov 2026).
- No human support on free plan (NerdWallet 2026: forums eliminated 2022; reviewers cite support for switching). Paid users report multi-day waits, no inbound phone. Trustpilot 9 Nov 2026: Pro user locked out by broken 2FA texts with no route to support without a text.
- 2024 bank-feed paywall: automatic bank imports moved free→Pro ($19/mo) early 2024, triggering Reddit/review criticism from users who chose Wave for the free feed (Match-vs, Apr 2026); r/waveapps complaints spiked Q1–Q2 2025, still elevated (Agiled, May 2026).
- Automatic reminders Pro-only: $19/mo or $190/yr (Rankite Oct 2026; SoftForTrades checked 1 Nov 2026). Agiled's $16/mo is outdated.
- Missing on any plan: inventory, audit trails, time tracking, mileage, built-in third-party integrations (NerdWallet 2026; Capterra).
- Reddit sentiment second-hand: Agiled's cross-read of r/freelance, r/smallbusiness, r/digitalnomad 2025–2026 ("turned sharply negative through 2025"); no thread read directly (Reddit JSON blocked from VM).

## Zoho Invoice — best free tier, ceiling and trap
- Free (vendor pricing page, 2026-11-11): 2 users, 3 projects, 500 invoices/year, up to 2 organisations; includes automated reminders and recurring invoices — the one free tool that does. No client cap, no revenue cap (Agiled May 2026's "5 clients / <$20K" belongs to Zoho Books Free — do not repeat; "1,000/yr" is also wrong).
- G2: users praise ease of use and Zoho integration; cons are limited currency options/templates, limited design customisation, multi-currency locked behind upgrade (review 3 Nov 2026: can no longer change a client's currency).
- No retainer invoices — workarounds with multiple due dates (Spotsaas comparisons, 2026, repeated across four pages).
- Cloud-only, no offline — "significant drawback… unreliable internet connectivity" (Spotsaas 2026); matters for a Pabna shop.
- Template customisation frustrating; "rather too manual & complicated especially for small businesses"; UK hands-on test hit an opaque tax error (Envoyce, 2026).
- Deletion trap (vendor FAQ, 2026-11-11): inactive over 180 days → data deleted in the subsequent 20 days.
- No accounting ledger of its own; needs Zoho Books for real books.

## Invoice Ninja — open-source favourite, chase paywalled
- Free (vendor pricing, 2026-11-11): 5 clients, unlimited invoices (SelectHub "20/30 clients" wrong). Pro $14/mo / $140/yr (Agiled $10 outdated). Pro-only: automatic payment reminders, design customisation, branding removal, REST API, priority support. Enterprise-only: bank sync. No reports on free (Merchant Maverick 2026).
- Repo 10,567★, 239 open issues (GitHub API 2026-11-11) — the upstream project is huge; the skill competes with the SaaS experience, not the repo. Most-requested (👍): Revolut 24 (21 comments), LDAP 19 (42), travel costs 17, TransferWise/Wise gateway 16 (23), UK Making Tax Digital VAT 13 (18). Pattern: users want payment gateways + tax compliance — the two things a file-based skill must handle by recording payment method and labelling tax, not processing either.
- Complaints: G2 4.3/5 (22 reviews), Merchant Maverick 4.7–4.8/5; v4→v5 migration (13-day hard-cutoff notice, bugs, days of downtime); support "brief, sometimes patronizing", pushed to GitHub/Slack; web/desktop UI inconsistency; no phone support; limited free customisation.
- FreshBooks Lite $23/mo confirmed (prices effective 5 Mar 2026, checked 8 Nov 2026) — context only.

## Closest skill competitor: vpodugu/startup-bookkeeper (22★)
README read in full 2026-11-11. Capable conversational tracker: natural-language expense/income logging, recurring subscriptions, receipt/invoice OCR from photo, multi-currency, React dashboard artifact (summary cards, donut, budget-vs-actual, sortable table, CSV export), monthly P&L, proactive alerts (overdue, 80% budget, upcoming charges). Gaps our skill fills:
1. No printable invoice generation (logs that one was sent).
2. No quote→invoice→receipt lifecycle, no sequential numbering.
3. Alerts owner overdue; never drafts reminder wording in any language.
4. No Bengali, no বাকি, no partial payments, no per-line tax.
5. Data in Claude artifact `window.storage`, not portable files for owner/accountant.
6. Own README lists localisation ("adapt categories and P&L format for non-US markets") as future contribution.
7. Audience: startup founders tracking SaaS spend, not a shop with 40 regulars on credit and a thermal printer.

## Neighbour: OpenAccountants `bd-bookkeeping`
In `openaccountants/openaccountants` (484★, updated 2026-11-11). English reference skill: Bangladesh records, TIN/BIN on invoices, Mushak forms, EFD/SDC, bank remittance/encashment certificates for foreign receipts (ICT export cash incentive), retention; "general reference only… not reviewed for any specific person's facts"; quality tier "research-verified — pending sign-off by a Bangladeshi practitioner". No invoice generation, reminders, বাকি ledger, or Bengali output. Link to/respect it and sibling `bangladesh-vat`; do not duplicate its tax-reference role. Read via search excerpt, not full clone; sibling not read — build should read both before writing the tax disclaimer.

## GitHub lane (2026-11-11)
Searches: `claude skill invoice` 122, `claude skill bookkeeping` 54, `agent skill invoice` 137. Dangooy/trade-pipeline-skill 40★ (updated 2026-11-11); startup-bookkeeper 22★, 5 forks, 0 open issues, updated 2026-11-08; skills-il/tax-and-finance 39★; cynco-labs/skills 15★; erp-mafia/accounted-skills 105★, 9 forks, created 2026-04-09 (repo page; API rate-limited). Star counts can be farmed; mayarid 14★ is v1-sourced, unverified this pass.

## Most-requested missing features, across all
1. Automatic payment chasing free (Wave/Invoice Ninja paywall it; Zoho free but 500/yr cap + idle deletion).
2. Offline use; local payment methods/language (no Western tool lists bKash/Nagad/Rocket or outputs Bengali).
3. No-setup plain language — no form/tax rules/chart of accounts to bill Rahim for three ceiling fans.
