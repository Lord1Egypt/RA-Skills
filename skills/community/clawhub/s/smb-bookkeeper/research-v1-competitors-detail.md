# SMB Bookkeeper — Competitor Detail (v1 research, 2026-11-11)

Detail for `research-notes.md`. All figures are the 2026-11-11 snapshot unless dated otherwise. Prices and star counts change — re-verify on the vendor's own page / GitHub API before quoting publicly, and never quote competitor prices as permanent. For the deeper competitor pass (Wave geography and held funds, Zoho deletion trap, Invoice Ninja caps, `startup-bookkeeper` gaps, OpenAccountants `bd-bookkeeping`), open `research-competitors-v2.md` first.

## GitHub lane — search totals (GitHub API, 2026-11-11)

| Search query | Total repos | vs dossier (2026-11-10) |
|---|---|---|
| `claude skill invoice` | 122 | 123 |
| `claude skill bookkeeping` | 54 | not measured |
| `claude skill accounting` | 759 | 617 (dossier measured `agent skill accounting`) |
| `agent skill invoice` | 137 | not measured |

The 759 total is noisy: GitHub text search matches loosely and the top hits are Instagram/ads skills. The true number of real accounting skills is single digits to low tens; all 759 were not audited. Star counts are API-reported, not audited, and can be farmed.

## GitHub lane — the real entries (verified via GitHub API, 2026-11-11)

| Repo | Stars | Forks | Created | Updated | What it is |
|---|---|---|---|---|---|
| Dangooy/trade-pipeline-skill | 40 | 7 | 2026-06-29 | 2026-11-11 | Foreign-trade documents: inquiry Excel → Quotation / PI / CI / Packing List. Trade docs, not general SMB invoicing. |
| skills-il/tax-and-finance | 39 | 23 | 2026-02-23 | 2026-11-08 | Israeli tax, invoicing, VAT. Country-specific. |
| vpodugu/startup-bookkeeper | 22 | 5 | 2026-03-22 | 2026-11-08 | Closest direct competitor: conversational bookkeeping for Claude — expenses, invoices, subscriptions, budgets in natural language. Actively maintained. |
| cynco-labs/skills | 15 | 2 | 2026-03-24 | 2026-07-23 | Malaysian accounting for Claude Code: client documents → accrual statements, working papers, tax computation. Accountant-grade. |
| erp-mafia/accounted-skills | 105 | 9 | 2026-04-09 | 2026-11-08 | Swedish accounting compliance. Highest-starred finance-adjacent skill found; not SMB invoicing. |
| mayarid/skills | 14 | — | 2026-08-03 | — | Official Mayar payment/billing integrations (QRIS, virtual accounts, e-wallets). Payments plumbing. |
| D1DX/morning-skill | 4 | — | 2026-04-02 | — | Morning (Green Invoice) expense management. Israeli product tie-in. |

Canonical collections (dossier-sourced 2026-11-10, star count re-checked): anthropics/skills 192,763★ on 2026-11-11 (191,585★ on 2026-11-10), 19 skills, none finance; addyosmani/agent-skills 25 skills, all software engineering. Re-confirm the "no finance skill in the canon" claim at build time with one API call — the lists were not re-listed live in v1.

Anthropic's Small Business plugin (Cowork, 2026, dossier-sourced, not re-verified): 44 pre-built skills + ~34–35 connectors (QuickBooks, HubSpot, Shopify, Gusto, Stripe, Google Workspace, Slack, DocuSign, Canva, Zapier), free with Pro/Max/Team/Enterprise. One flat pack with no routing for a 4-person business; a focused single-purpose skill is the opposite bet.

## SaaS invoicing tools (pricing via Oct–Nov 2026 comparison guides)

| Tool | Price (Oct–Nov 2026) | Free tier | Best for | Gaps a skill can exploit |
|---|---|---|---|---|
| Wave | $0 Starter; Pro $19/mo ($190/yr) | Unlimited invoices, estimates, bills, bookkeeping at $0 | US/Canadian solo owners | Invoice sending restricted outside US/Canada; no auto late-payment chasing on free; no time tracking; card fees 2.9% + $0.60 |
| Zoho Invoice | $0 — whole product free since 2023, held through 2026 | 2 users, 3 projects, 500 invoices/year (v2 vendor check; "1,000/yr" is wrong) | Global freelancers; recurring invoices, client portal, multi-currency, automated reminders, tax IDs, reverse charge | No accounting ledger (needs Zoho Books); user/invoice caps; account + cloud lock-in |
| Invoice Ninja | Free; Pro $14/mo ($140/yr) | 5 clients, unlimited invoices; fully free self-hosted (open source) | Developers wanting no vendor lock-in | No direct link to full accounting at free/Pro; self-hosting needs technical setup |
| FreshBooks | Lite $23/mo (5 billable clients); Plus $43/mo (50) | None — 30-day trial | Freelancers billing hours | No free tier; $11/mo per extra team member |
| Square Invoices | Free, no monthly fee | Recurring invoices + estimates | Sellers already on Square | Per-transaction card fees; Square-centric |
| QuickBooks Online | Simple Start $38/mo | None — 30-day trial | US small businesses wanting the standard | Paid from day one; heavyweight for 1–5 people |

Sources: guides.reviews (updated ~Aug 2026); rankite.com three 2026 comparisons (Oct 2026); fojilo.com (6 Oct 2026); agiled.app (prices verified 14 Apr 2026). All read 2026-11-11.

## Bangladeshi Bangla-first apps (all live with Bengali interfaces, found 2026-11-11)

| App | What it is | Notes |
|---|---|---|
| Bakir Khata (বাকির খাতা) | Due-ledger + invoicing + stock + expenses + profit-loss; SMS reminders | Claims 500,000+ businesses, 7 years (self-reported, bakirkhata.com, no independent verification); Bangla + English; Premium from BDT 500/year; Android + web |
| HishabPati (হিসাবপাতি) | Full bookkeeping; auto invoice/bill per transaction; bKash/Rocket/Nagad; বাকি tracking + SMS | Bangla + English invoices; subscription-priced |
| HishabEasy (হিসাবইজি) | Cloud accounting: sales/invoicing, purchase, stock, due collection, expenses, profit-loss | Bangla/English switch; SMS due reminders; from ৳1,000/month |
| Hisab Digital (TECFIQ) | Cloud accounting + inventory for Bangladeshi SMEs; quotation → invoice | Free plan (1 user, 1 warehouse, 100 products); bKash/SSLCommerz/aamarPay |
| KarbarX (কারবারX) | ERP/POS/accounting, 48 modules; Bangla voice commands, AI assistant, auto Bangla calls for dues | 7-day free trial; Bangla-first |
| Hisabun (হিসাবুন) | Bangla-first business manager (Tecaxy): sales, stock, বাকি, expenses, profit | Free on Google Play |
| TakaTracker | Accounting for rod/cement/sand/paint traders; Bengali numerals on invoices (e.g. SI-২০২৬-০০৬৪) | First 6 months free, then BDT 3,000/month |
| Amar Karobar (আমার কারবার) | Invoices, বাকি, stock, staff | Early access, core modules in testing |
| Jaantrix — HisabKitab | Offline-first bookkeeping for SMEs, Bangla + English | Pre-launch |

Found via Bengali search "বাংলা ইনভয়েস সফটওয়্যার ছোট ব্যবসা হিসাব" and English search "Bengali invoice software Bangladesh small business accounting app Bangla language", 2026-11-11; pages hishabpati.com, hishabiz.com, bakirkhata.com, hishabeasy.com, karbarx.com, tecfiq.com, nexvians.com, takatracker.com, amarkarobar.com, jaantrix.com.bd.
