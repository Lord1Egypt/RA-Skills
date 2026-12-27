# SMB Invoice + Bookkeeping (`smb-bookkeeper`) — Research Notes v2 (Deep Pass)

Research date 2026-11-11, second/deeper pass for Skill #3. Parent dossier: `~/workspace/dev-agent-team/deep-research/market-research-skill-ideas-2026-11-10.md` (Rank 3). Extends `research-notes.md` (v1, untouched); corrections to v1 are in §1. Every number carries source + date in this file or its detail files. Anything not verified against a primary source is labelled and must not be baked into the skill. This is the research snapshot, not current build status.

## Verdict

The gap is real but narrower than v1 stated. A Bangladesh bookkeeping *reference* skill already exists (OpenAccountants `bd-bookkeeping`, 484★ repo, 2026-11-11), so "first Bengali/Bangladesh skill" is dead. The surviving claim, uncontested as of 2026-11-11: **the first Bengali-language skill that actually generates invoices, runs a বাকি ledger, and drafts the payment chase**. The case is stronger for three other reasons: the payment chase is paywalled by Wave Pro ($19/mo) and Invoice Ninja Pro ($14/mo, Nov 2026), while Zoho's free reminders come with a 500/year cap and idle-data deletion; Wave is unavailable to a Bangladeshi business (US/Canada only since Nov 2020, Wave support page updated 8 Sep 2026); free Bangladeshi apps cap, charge, and hold the owner's data (Bakir Khata free = 10 customers; HishabPati public data-loss complaint, Jul 2025). A file-based, Bengali-first skill that drafts the chase free, works from one messy message, and models বাকি properly is different in kind, not a cheaper clone. Star ceiling: hundreds to low-thousands.

## 1. Corrections to v1 — do not reintroduce

- **C1 Claim narrowed.** `bd-bookkeeping` is English reference material ("general reference only… not reviewed for any specific person's facts"): records, NBR, invoicing rules, retention, remittance evidence for IT exporters. No invoice generation, reminder drafting, বাকি ledger, or Bengali output. README must never claim "first Bangladesh skill"; credit it as the reference companion.
- **C2 VAT returns are MONTHLY, not quarterly.** Finance Act 2026 made them quarterly from 1 Jul 2026; amending ordinance gazetted 14 Oct 2026 restored monthly (due within 15 days). Sources: TRW "Doing Business in Bangladesh 2026" (law as at 24 Oct 2026); entrepreneurs.bd.
- **C3 VAT thresholds not NBR-verified.** Oct–Nov 2026 guides converge (compulsory above Tk 50 lakh turnover; enlistment Tk 30–50 lakh at 4% turnover tax; some activities regardless), but nbr.gov.bd homepage (2026-11-11) has no threshold text and vat.gov.bd was unreachable. Never hard-code/print a threshold; ask the user, point to nbr.gov.bd.
- **C4 BIN is 13 digits** (NBR homepage "13 Digit BIN" service, 2026-11-11), not 11. Caveat: a label, not a gazette — confirm in the NBR VAT guide.
- **C5/C6 Zoho Invoice free:** 500 invoices/year, 2 users, 3 projects, 2 organisations (zoho.com/invoice/pricing, 2026-11-11). "1,000/yr" wrong. Agiled's "5 clients / <$20K revenue" is Zoho Books Free, a different product — do not repeat.
- **C7 Invoice Ninja free:** 5 clients, unlimited invoices (vendor pricing, 2026-11-11); automatic reminders Pro-only. SelectHub "20/30 clients" wrong.
- **C8 Prices (Nov 2026):** Wave Pro $19/mo ($190/yr), Invoice Ninja Pro $14/mo ($140/yr), FreshBooks Lite $23/mo (effective 5 Mar 2026). Agiled May 2026 ($16/$10) outdated. Never quote competitor prices as permanent.
- **C9 GitHub lane re-verified 2026-11-11:** `claude skill invoice` 122 repos, bookkeeping 54, agent-skill-invoice 137; leader Dangooy/trade-pipeline-skill 40★; vpodugu/startup-bookkeeper 22★; skills-il/tax-and-finance 39★; cynco-labs/skills 15★; erp-mafia/accounted-skills 105★; invoiceninja repo 10,567★, 239 open issues. Detail in competitors file.
- **C10 Bakir Khata:** "500,000+ businesses, 7 years" self-reported; 4.4★, 15K+ Play reviews; free up to 10 customers; Premium from BDT 500/year; SMS credits separate via bKash, Bangladeshi numbers only (bakirkhata.com/en, 2026-11-11).
- **C11 Late payment:** v1 stats (55%, 93%, $84k, 82%) not re-audited, no contradiction. Addition: Xero Small Business Insights Q2 2026 — US small businesses waited average 29.3 days, ~9 days past due (via Foundrly, Aug 2026).

## 2. What the skill must serve

Two workflows. Service/freelancer: generate on completion → due-date watch → pre-due reminder → post-due follow-up → payment matching → reconciliation. Invoice the day of delivery; follow up the day after due; only 36% of US invoices paid on time without reminders (Xero SG, 4 Mar 2026); manual processing 14.6 days, $12–$30/invoice vs ~$2.50 automated (IOFM 2025).

Retail/counter-shop (the Bangladeshi core): no Net-30 wait, a **daily close** of 10–15 minutes — record sales split cash/mobile/card/credit, count drawer against float, verify digital payments in the app (not screenshots), update the credit book same day (new credit, collected, each person's total), record money out with receipts, save day report and set tomorrow's float. Weekly ~30 min (debtors, suppliers, top-20 stock), monthly ~1 hr (file by month, accountant totals, slow stock). The skill's daily unit is the day-close summary; an invoice is one event inside a day. Full routines, quotes and numbers: workflows/market detail file.

**বাকি mechanics (non-negotiable model):** sale split cash part + due part; due lands on that customer's own ledger; payment partial or full, settles oldest bill first; ledger shows entries + still owed; reminders by SMS/WhatsApp in Bengali. Use the word বাকি, never translate it away to "accounts receivable". Payment lines name the wallet: cash / bKash (personal or merchant) / Nagad / Rocket / bank with account number / card, plus a Bangla QR line (mandatory shop QR since 1 Jul 2026; ~39 lakh merchants). Do not promise cross-wallet transfers (bKash had not joined NPSB interoperability in 2026 guides).

## 3. Differentiators, ranked (pain × few competitors)

1. **The chase is the product, and free.** Graduated 5-stage reminders (pre-due → due → 7/14/30 days) in plain English and formal Bengali (আপনি throughout), overdue scanner with age buckets. Pain: 55% B2B invoices late, collection 95%→20% by day 120, 31% of businesses leave invoices unchased monthly (Chaser 2026, second-hand). Gap: Wave/Invoice Ninja paywall auto-reminders; Bangladeshi apps send one paid-credit SMS line, never draft a sequence.
2. **One messy message → invoice + ledger + cash-flow.** "Rahim, 3 ceiling fans fitted, ৳4,500, due Friday" (or the Bengali equivalent) → printable invoice, ledger entry, cash-flow line, first reminder. No account, form, wizard, or chart of accounts.
3. **বাকি first-class:** cash/due split, per-customer ledger, partial payments, oldest-first settlement, "who owes me most" ranking. No Western tool models it; startup-bookkeeper has no partial payments.
4. **Bengali-first, print-ready:** Bengali digits (precedent SI-২০২৬-০০৬৪), optional Bangabda date line, total in words ("…টাকা মাত্র"), bKash/Nagad/Rocket/Bangla-QR lines, 58/80mm thermal + A4. Use `bornomala-py` or vendor its logic; never hand-roll Bangla number words.
5. **Files you own:** CSV/JSON/Markdown, no caps, no idle deletion (Zoho deletes after 180 inactive days + 20), no geography lock (Wave), no server to lose the books (HishabPati).
6. **Offline, in the chat, any machine.** Zoho is cloud-only; Bangladeshi apps phone-first.
7. **Country-neutral, Bangladesh as worked example:** one config (country/currency/tax label/numbering); BD preset with 15% VAT as a user setting, Mushak-6.3 note, BIN line, wallet lines; US preset Net-30, no VAT. Existing lane skills are country-locked (Israel 39★, Sweden 105★, Malaysia 15★).
8. **Honest scope in plain language**, disclaimer on the invoice: "This helps you create invoices and track money. It is not legal, tax, or financial advice." No "replaces QuickBooks", no invented testimonials, no hard-coded tax rate/threshold. Non-technical owners are the largest Claude group (business/admin 29%, Uzing Oct 2026, 182,086 people); trust is the product.

Competitor evidence (Wave held funds/support, Zoho traps, Invoice Ninja caps/requests, startup-bookkeeper's seven gaps, Bangladeshi app caps/prices/ratings, MFS scale) is in the detail files — open them before writing comparison or README claims.

## 4. Invoice content standard

Quote (before work, nothing owed) → invoice (after delivery, creates obligation) → receipt (after payment, closes it). Fields: (1) "Invoice"/"Tax Invoice" if charging VAT; (2) unique sequential number, never skipped/reused (Bengali-digit form allowed); (3) issue date, Gregorian, optional Bangabda line; (4) due date as a real calendar date, not just "Net 30"; (5) seller name/address/email/phone/logo; (6) buyer name/address/**phone** (essential in Bangladesh); (7) specific description — vagueness is the #1 dispute cause (ReliaBills, v1); (8) line items qty × unit price, subtotal; (9) tax as its own line with rate + seller tax number if registered; (10) payment instructions (bank + wallet lines + Bangla QR + cash) and total due; (11) cash part vs বাকি part separately, বাকি balance carried forward; (12) total in words on Bengali template; (13) quote/PO number when applicable; (14) late-fee/early-discount terms only when they exist, never invented; (15) disclaimer footer pointing to the local authority (Bangladesh: NBR, nbr.gov.bd).

Tax handling pattern (all tools, copy exactly): user defines named tax + %, applied per line, pre-filled from country, shown separately. Skill default 0% / "no tax" (same pattern in Zoho per-country editions, FreshBooks two-taxes-per-line, Wave per-line dropdown, Xero per-contact/per-item rates). Templates country-parameterised, never hard-coded (UK required fields; EU VAT Directive Art. 226: 15 items full, 5 simplified; US no federal format law — v1, not re-audited).

## 5. Bangladesh VAT — verifiable vs not

Verifiable: standard 15% on most taxable supplies/imports, VAT and Supplementary Duty Act 2012 s.15, NBR-administered (TRW Oct 2026; ArthiKalap 25 Jul 2026; TaxDo 2026; SDTT early 2026; Aniday Sep 2026); reduced rates for listed supplies (1.5%–10% per TRW; 5%/7.5%/10% per others), zero-rated exports, exempt unprocessed food/life-saving medicines/public transport. Finance Act 2026 (Act 96) assent 30 Jun 2026, effective 1 Jul 2026. Monthly returns (C2). 13-digit BIN (C4); registered businesses issue Mushak-6.3 tax invoices. BIN/turnover-tax certificate required for bank current account, loan, trade-licence renewal, MFS merchant account, trade-body membership, electricity/gas, BRTA registration (Finance Act 2026 s.4(3), TRW) — why owners below threshold still care. VAT-inclusive extraction: VAT = Gross × 15/115; exclusive: Price × 15%. Freelancer/content-creator services VAT-exempt FY2026-27, exported services zero-rated (Aniday); 15% TDS on professional fees to an individual (Income Tax Act 2023 s.90), +50% without proof of return filing — relevant when invoicing a client for services, not when selling goods. EFD/EFMS e-invoicing mandatory for specified sectors, phased 2026 (TaxDo, v1-sourced).

Not verified, never bake in: registration/enlistment thresholds (C3). Stale figures still circulating: 3% turnover tax (pre-2026), "above BDT 30 million/3 crore" (TaxDo), "exempt below BDT 50 lakh" (SDTT).

## 6. Star potential and distribution

Ceiling hundreds to low-thousands (lane leaders 40★ invoice, 105★ finance-adjacent, 22★ direct competitor); OpenAccountants at 484★ proves a Bangladesh-flavoured skill can reach mid-hundreds, backed by named CPAs. Sharpest hooks: "the chase, free", "Wave doesn't work in Bangladesh at all", "your files, not their server". Most shareable asset: Bengali invoice screenshot with বাকি balance and amount-in-words. Distribution: skills.sh and Agensi, Claude AI Facebook community post (182k members), Bengali demo video, README credit to `bd-bookkeeping` ("for record-keeping rules, see…; this skill generates the documents").

## 7. Verification limits (summary)

VAT thresholds and BIN digit count rest on secondary/homepage evidence (C3/C4); Reddit sentiment and Chaser/Bonsai figures second-hand; v1 late-payment stats not re-audited; GitHub API rate-limited for two repos, stars can be farmed; vendor user counts self-reported, Play ratings store-reported; MFS figures Bangladesh Bank via press; `bd-bookkeeping` read by excerpt, sibling `bangladesh-vat` unread — read both before the tax disclaimer. Full list with sources: sources detail file.

## Detail Files

- `research-competitors-v2.md` — Wave/Zoho/Invoice Ninja complaints and caps, startup-bookkeeper gaps, OpenAccountants neighbour, GitHub lane counts. Open with `muse.read` before any competitor, pricing, or README comparison claim.
- `research-workflows-market-v2.md` — service and retail daily-close workflows with numbers, বাকি app-by-app evidence and mechanics, mobile-money/Bangla-QR figures, Bengali date/number conventions, printed-invoice needs, Bangladeshi app shortfalls. Open with `muse.read` before designing workflows, templates, or Bengali output.
- `research-sources-v2.md` — full source list (accessed 2026-11-11 unless dated) and the nine verification limits in full. Open with `muse.read` to check or cite any number.
