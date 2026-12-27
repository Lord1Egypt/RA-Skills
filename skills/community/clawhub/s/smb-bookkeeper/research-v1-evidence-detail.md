# SMB Bookkeeper — Pain Evidence, Limits and Sources (v1 research, 2026-11-11)

Detail for `research-notes.md`: the full late-payment and admin-time statistics, what could not be verified, and the full source list. Every number carries its source and date; check the caveats before quoting any of them in a README or post.

## Late payments — full figures (2026 sources)

- ~55% of B2B invoices in North America are paid late (Atradius trade-credit research, via Crestmont Capital, "Late Payment Statistics for Businesses", updated 2026). Crestmont's "Accounts Receivable Aging Data" (2026) puts it at 61% of B2B invoices paid late in the US.
- 93% of businesses received at least one late payment in the past year; 64% of small businesses get paid late (Nickel, "Net Terms & Trade Credit: The Ultimate Guide", updated ~Oct 2026, citing industry data).
- Average days sales outstanding (DSO) for US small businesses: 38–52 days, despite typical Net-30 terms (Crestmont, 2026).
- Average US small business carries ~$84,000 in outstanding receivables at any time (Xero research, via Crestmont, 2026). US businesses wait on an estimated $825 billion in overdue invoices annually; global B2B receivables outstanding exceed $3.1 trillion (Crestmont / Nickel, 2026).
- 82% of small business failures are attributable to cash-flow problems, late payments a primary driver (US Chamber of Commerce, via Crestmont, 2026).
- 34% of small business owners delayed paying employees due to late customer payments; 44% reduced staff or froze hiring; 52% could not take on new projects (Crestmont, 2026, citing Federal Reserve Small Business Credit Survey data).
- UK: 42% of small firms were paid late in the past 12 months (Enterprise Nation Small Business Barometer, via Credit Connect, 2 Sep 2026), up from a 24–34% range through 2023–2024; ~£26 billion tied up in overdue invoices at any one time (UK Small Business Commissioner figures, same source).
- Collection probability by age: >95% in the first 30 days with proactive follow-up; ~85–90% at 31–60 days; ~73–80% at 61–90; 50–60% at 91–120; 20–30% beyond 120 days (Crestmont AR Aging, 2026).
- 1 in 4 invoices more than 90 days overdue eventually becomes uncollectible; small businesses lose an average of 2–4% of annual revenue to uncollectable receivables (Crestmont, 2026).
- Businesses that follow up on 100% of overdue invoices are 76% more likely to be paid within a week than those that do not; 92% of businesses are now typically paid after the due date, up from 87% in 2022; 31% leave some invoices unchased each month (Chaser 2026 Accounts Receivable Report, via Raoura, verified Jul 2026 — second-hand, not read from Chaser directly).
- 29% of freelance invoices are paid at least a day late, but over 75% of those late ones are paid within 14 days of the due date and 90% within a month (Bonsai, 3 years of data from 100,000+ freelancers, via Raoura; vendor-reported). Most late payers are slow, not refusing — the first two weeks of reminders stay polite.

## Time lost to admin and bookkeeping

- Financial admin alone takes 5–10 hours per week for many small business owners; admin overall is ~36% of the working week (Forbes survey, via Xero US, published 20 Aug 2026). Businesses using automation daily reclaim 6–8 hours per week.
- Australia (Dext "Built for Bigger Things", 500 SMB leaders, 2025; via ScaleSuite, Oct 2026): owners spend 8–12 hours/week on finance and admin; 40% spend more time on finance than on growing the business; 42% missed business opportunities because of admin time; only 4% have fully automated finance processes.
- Chasing invoices: 1.5 hours/week on average (~78 hours/year) among the 63% of Australian SMBs that chase payments (GoCardless "Pursuing Payments 2025", 500 owners, via ScaleSuite, Oct 2026). 69% of Australian SMBs received late payments in the latest survey, up from 63% in 2024.
- UK SMEs spend ~37 hours/month on administrative tasks (UK government response to the Small Business Regulatory Taskforce report, via Snyp.ai, Nov 2026). 45% of UK companies relied on manual tools such as spreadsheets for expense management in 2024 (Airwallex, via Snyp.ai).
- Not relied on: FasterCapital's "75% of small business owners spend over 10 hours per week on expense tracking" and "small businesses lose $100,000/year to manual errors (AICPA)" — unsourced content-farm claims. The Xero/Dext/GoCardless figures are the credible core.

## Demand signal

Business/admin is the largest Claude user group at 29% (up from 19% in Feb 2026); coding fell 42% → 21%; writing/editing 12% → 19%. Survey of 182,086 people joining a Claude Facebook community, Feb–early Sep 2026; business/admin has led every month since June 2026 (Uzing, "What People Want to Use Claude For", published 13 Oct 2026, re-read in full 2026-11-11). Author's caveat: one community, one platform, self-reported goals on joining day — it measures who is arriving at Claude, not what SMB owners will install as skills. Still the best available demand signal for non-developer Claude use.

## Honest limits — what could not be verified (v1, 2026-11-11)

1. Star counts are API-reported, not audited; GitHub stars can be farmed. "Real adoption" is not proven by stars.
2. The `claude skill accounting` 759 total is noisy (loose text matching); real accounting skills are single digits to low tens. All 759 were not audited.
3. Chaser 2026 AR Report figures (76%, 92%, 31%) are second-hand via Raoura's July-2026-verified summary.
4. Bonsai's 100,000+ freelancer dataset is vendor-reported (via Raoura), not independently audited.
5. Bangladesh VAT thresholds conflicted across guides and the NBR gazette was not read. Do not cite any threshold without checking nbr.gov.bd.
6. Bakir Khata's "500,000+ businesses" is self-reported on its own website.
7. Competitor prices are Oct–Nov 2026 snapshots; verify on the vendor's pricing page before quoting.
8. Uzing's survey is one Facebook community, self-reported joining-day goals.
9. Reddit/X sentiment was not checked directly (Reddit JSON blocked from this VM; no X access). Pain evidence rests on industry reports and vendor research, not social listening.
10. Canonical collections' skill lists were dossier-sourced (2026-11-10), not re-listed live; only anthropics/skills' star count (192,763★, 2026-11-11) was re-checked.
11. No Bengali-language skill was found in v1 searches, but absence of evidence is not proof. The v2 pass then found OpenAccountants `bd-bookkeeping` (English reference) — see `research-notes-v2.md`. Search Bengali/Bangla terms again before any "first" claim.

## Sources (all accessed 2026-11-11 unless noted)

- GitHub API (`api.github.com/search/repositories`, `api.github.com/repos/<owner>/<repo>`) — searches `claude skill invoice` (122), `claude skill bookkeeping` (54), `claude skill accounting` (759), `agent skill invoice` (137); per-repo stars/forks/dates in the competitors detail file.
- Uzing, "What People Want to Use Claude For, According to 182,086 New Members" (13 Oct 2026) — https://uzing.ai/what-people-use-claude-for/
- Crestmont Capital, "Late Payment Statistics for Businesses" (updated 2026) — https://www.crestmontcapital.com/blog/late-payment-statistics-for-businesses
- Crestmont Capital, "Accounts Receivable Aging Data" (2026) — https://www.crestmontcapital.com/blog/accounts-receivable-aging-data
- Nickel, "Net Terms & Trade Credit: The Ultimate Guide" (~Oct 2026) — https://www.nickel.com/blog/net-terms-trade-credit-the-ultimate-guide
- Credit Connect / Enterprise Nation Barometer (2 Sep 2026) — https://www.credit-connect.co.uk/news/42-of-small-firms-have-been-paid-late-over-the-past-12-months/
- Xero US, "The hidden [cost of admin]" (20 Aug 2026) — https://www.xero.com/us/guides/time-tax-small-business/
- ScaleSuite (Dext 2025 + GoCardless Pursuing Payments 2025) — https://www.scalesuite.com.au/resources/where-sme-owners-spend-their-time
- Snyp.ai, "Expense Management Solutions Explained for UK Businesses" (7 Nov 2026) — https://www.snyp.ai/blog/expense-management-solutions
- Xero UK, "What is an invoice?" (14 Jul 2026) — https://www.xero.com/uk/glossary/invoice/
- NestOfTools, "How to Write an Invoice" (~Oct 2026) — https://www.nestoftools.com/blog/how-to-write-an-invoice/
- Solvimon, "What is an Invoice?" (14 Oct 2026) — https://www.solvimon.com/glossary/invoice
- ReliaBills, "Invoice Requirements Checklist for Professionals" (2026) — https://www.reliabills.com/blog/invoice-requirements-checklist/
- Raoura, "The Payment Reminder Schedule That Works: 7 Touches Across 33 Days" (verified Jul 2026) — https://www.raoura.com/blog/payment-reminder-schedule
- InvoiceFly, "Payment Reminder Email" (~Nov 2026) — https://invoicefly.com/academy/payment-reminder/
- InvoiceCub, "Payment Reminder Email: 5 Templates" (31 Oct 2026) — https://www.invoicecub.com/blog/payment-reminder-email.html
- HeroThemes, "12 Proven Payment Reminder Email Templates" (~Aug 2026) — https://herothemes.com/blog/payment-reminder-email-templates/
- FreelanceDesk, "The Freelance Payment Reminder Sequence" (~Jun 2026) — https://freelancedesk.online/blog/freelance-payment-reminder-sequence
- Zoho Help, "Tax Setting" / "Taxes" / "VAT – Overview" — https://help.zoho.com/portal/en/kb/fsm/billing/articles/tax-setting ; https://www.zoho.com/ca/invoice/help/settings/taxes.html ; https://www.zoho.com/za/invoice/help/settings/vat.html
- NorthVetted, "Best Invoicing Software for Canadian Contractors (2026)" (checked Sep 2026) — https://www.northvetted.ca/reviews/best-invoicing-software-canadian-contractors
- guides.reviews, "Best Invoicing Software for Freelancers and Solopreneurs in 2026" — https://guides.reviews/finance-accounting-software/best-invoicing-software-freelancers-2026
- Rankite, three 2026 invoicing comparisons (Oct 2026) — https://rankite.com/blog/best-invoicing-software-for-small-business ; /best-online-invoicing-software ; /best-invoice-and-estimate-software
- Fojilo, "Best Free Invoice Generator for Small Agencies (2026)" (6 Oct 2026) — https://fojilo.com/best-free-invoice-generator-small-agencies/
- Agiled, "13 Best Invoicing Software for Freelancers (2026)" (prices verified 14 Apr 2026) — https://agiled.app/blog/best-invoicing-software-for-freelancers
- ArthiKalap, "How to Calculate VAT in Bangladesh" (25 Jul 2026) — https://www.arthikalap.com/how-to-calculate-vat-in-bangladesh-step-by-step-guide-2026/
- TRW, "VAT in Bangladesh 2026" (FY 2026-27) — https://trw.co/vat-in-bangladesh/
- TaxDo, "Bangladesh VAT Guide 2026" — https://taxdo.com/resources/countries/ap/bangladesh
- SDTT Academy, "VAT in Bangladesh" (early 2026) — https://www.sdttacademy.com/blog/vat-in-bangladesh
- Bengali apps (read 2026-11-11): https://www.hishabpati.com/hishabpati-best-bangla-invoice-maker/ ; https://www.hishabiz.com ; https://www.bakirkhata.com/en/ ; https://www.hishabeasy.com/ ; https://www.karbarx.com/ ; https://www.tecfiq.com/products/hisab-digital/ ; https://www.nexvians.com/articles/hisabun-best-sme-business-manager-app-bangladesh ; https://trade.takatracker.com/en ; https://amarkarobar.com/ ; https://www.jaantrix.com.bd/
- Parent dossier (2026-11-10): `~/workspace/dev-agent-team/deep-research/market-research-skill-ideas-2026-11-10.md` — Rank 3 section; Anthropic Small Business plugin and canonical-collection skill lists are dossier-sourced, not re-verified live.
