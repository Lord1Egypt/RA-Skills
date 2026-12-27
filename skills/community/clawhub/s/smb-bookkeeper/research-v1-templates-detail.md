# SMB Bookkeeper — Templates, Terms and Tax-Tool Detail (v1 research, 2026-11-11)

Detail for `research-notes.md`: reminder sequence table, payment terms, country formats, how the big tools handle tax, stale Bangladesh VAT threshold variants, and the Bengali label/reminder drafts. Open this before building or editing templates.

## Payment-reminder sequence — the consensus 7 touches

Sources: Raoura (updated ~Sep 2026, verified Jul 2026); InvoiceFly (~Nov 2026); InvoiceCub (31 Oct 2026); HeroThemes (~Aug 2026); FreelanceDesk (~Jun 2026). All five converge on this shape. Raoura's version is 7 touches across 33 days (pre-due, due date, then 3/7/14/21/30 overdue); the first three can be automated, the last four "need a human, because they involve reading the relationship". InvoiceCub's 5-stage version (3 days before, due date, 7, 14, 30 overdue) is the simpler default the skill ships.

| Touch | When | Tone | Who sends |
|---|---|---|---|
| 1 | 3–7 days before due | Warm heads-up ("quick heads-up, invoice #X for $Y is due Friday") | Automated / software |
| 2 | On the due date | Polite, neutral — payment is due today | Automated |
| 3 | 1–3 days overdue | Friendly, assumes oversight ("may have slipped through", invoice re-attached) | Automated |
| 4 | 7 days overdue | Direct, professional — asks for a payment date or update | Owner |
| 5 | 14 days overdue | Firm — invokes the late fee if the contract provides one; asks for a confirmed payment date | Owner |
| 6 | 21 days overdue | Urgent, formal | Owner |
| 7 | 30 days overdue | Final notice — states what happens next (demand letter / collections / small-claims filing); deadline 7 days out | Owner |

HeroThemes additions: best send day Tuesday 9–11am in the recipient's timezone; avoid Friday afternoons; never ALL CAPS or "URGENT"/"ASAP" in pre-due reminders; subject-line formula **[Context] + Invoice #[NUMBER] + [Key Detail]**.

## Payment terms

- **Net 30** — full amount due 30 days after invoice date; the B2B standard.
- **Net 7 / Net 14 / Net 15** — common freelancer choices to get paid sooner.
- **Due on receipt** — pay immediately; vague and weaker than a dated deadline. All four invoice guides advise writing the actual due date next to the term.
- **2/10 Net 30** — 2% discount if paid within 10 days, otherwise full amount in 30 days; a cash-flow lever for creditworthy clients.
- Extras when they apply: client's purchase order (PO) number (many enterprise AP departments cannot pay without one); early-payment discount; late-fee terms stated up front.

Numbering: sequential (INV-0042, or INV-2026-001), never skipped or reused — a gap or duplicate looks like missing income or an invented expense at tax time. The number is for the seller's records and audit trail. Reference the quote number on the invoice.

## How formats differ by country (practical summary, not legal advice)

- **UK:** legally required — unique invoice number, business name/address, description, amount due; VAT-registered businesses add VAT number and VAT breakdown. (Xero UK, Jul 2026.)
- **EU:** Article 226 of the VAT Directive fixes 15 items on a full invoice, 5 on a simplified one, plus prescribed wording for reverse charge, exemptions, self-billing. (Solvimon, Oct 2026.)
- **US:** no federal invoice format law; requirements are practical/commercial (buyer's AP department, PO matching) plus state sales-tax treatment. Tax ID (EIN) expected above certain thresholds.
- **Bangladesh:** registered businesses issue Mushak-6.3 tax invoices and keep Mushak-6.1 (purchase book) and Mushak-6.2 (sales book). E-invoicing via Electronic Fiscal Devices (EFD/EFMS) is mandatory for specified retail/service sectors, phased through 2026 (TaxDo, 2026).
- **Design rule:** templates country-parameterised (business country, tax label, tax ID field, currency, numbering prefix) — never hard-code one country's format.

Invoice-guide sources, all agreeing on the core field set: Xero UK glossary "What is an invoice?" (14 Jul 2026); NestOfTools "How to Write an Invoice" (~Oct 2026); Solvimon glossary (14 Oct 2026); ReliaBills "Invoice Requirements Checklist" (2026).

## How the big tools handle tax (the pattern to copy)

- **Zoho Invoice:** user-configurable taxes (Settings → Taxes → Tax Rates; name + rate %); per-country editions ship different defaults (VAT Belgium/EU, GST India/Australia, GST/HST/PST/QST Canada, automatic rules by place of supply). Custom rates can be added; defaults cannot be edited; overridable per transaction. (Zoho Help, read 2026-11-11.)
- **FreshBooks:** separately named taxes per rate (GST, HST, PST, QST); up to two taxes per line item. (NorthVetted, checked Sep 2026.)
- **Wave:** sales tax per line item from a dropdown, not on the whole invoice. (Wave Help Centre via NorthVetted, Sep 2026.)
- **Xero:** default GST/HST or provincial rates per contact, item, and account; changeable on any line. (NorthVetted, Sep 2026.)

Universal pattern: no tool hard-codes a rate. The user defines a named tax + percentage, it applies per line item, pre-fills from country/edition, and shows as a separate invoice line.

## Bangladesh VAT — stale threshold variants (do not state any as fact)

Guides read 2026-11-11 disagreed, and the Finance Act 2026 (assented 30 Jun 2026, effective 1 Jul 2026) changed the figures: ArthiKalap (25 Jul 2026) — below BDT 30 lakh exempt, 30–80 lakh 3% turnover tax, above 80 lakh mandatory 15% VAT; TRW (FY 2026-27) — compulsory above Tk 50 lakh in 12 months, 4% turnover tax Tk 30–50 lakh; TaxDo — standard regime above BDT 30 million (3 crore), turnover tax 4% above BDT 5 million; SDTT Academy — exempt below BDT 50 lakh, registration above BDT 3 crore. The v2 pass found Oct–Nov 2026 guides converging on Tk 50 lakh / 30–50 lakh at 4%, but not verified against NBR itself. The skill must never bake in a threshold — ask the user and point to nbr.gov.bd / vat.gov.bd. Reduced VAT rates commonly cited: 5%, 7.5%, 10% (TaxDo lists 1%, 2.4%, 5%, 7.5%, 10%) for specific sectors under the Third Schedule / SROs; exports zero-rated; unprocessed food, life-saving medicines, public transport exempt.

## Bengali invoice field labels (proposed template labels)

Standard Bangladeshi business vocabulary as on the live apps (ইনভয়েস/বিল, বাকি, খরচ, হিসাব) plus standard commercial terms; not copied from any single app's UI.

| English field | Bengali label |
|---|---|
| Invoice / Bill | ইনভয়েস / বিল |
| Invoice number | ইনভয়েস নম্বর |
| Date | তারিখ |
| Due date | পরিশোধের শেষ তারিখ |
| Customer name | ক্রেতার নাম |
| Business name | ব্যবসার নাম |
| Description | বিবরণ |
| Quantity | পরিমাণ |
| Unit price | একক মূল্য |
| Subtotal | মোট (উপ-মোট) |
| Discount | ছাড় |
| VAT / Tax | ভ্যাট / কর |
| Total due | সর্বমোট পরিশোধযোগ্য |
| Amount paid | পরিশোধিত টাকা |
| Balance due / বাকি | বাকি |
| Payment method | পরিশোধের মাধ্যম |
| Thank you | ধন্যবাদ |

Payment-method line for a Bangladeshi invoice: bKash / Nagad / Rocket (mobile banking) + bank transfer + cash — the methods the local apps list (HishabPati: bKash, Rocket, Nagad; HishabEasy: cash, bKash, Nagad, card).

## Bengali reminder wording (drafts for the template pack)

- Pre-due (3 days before): "আসসালামু আলাইকুম, [নাম] — [ইনভয়েস নম্বর] বিলের [টাকা] আগামী [তারিখ]-এর মধ্যে পরিশোধের জন্য অনুরোধ করছি। কোনো সাহায্য লাগলে জানাবেন। ধন্যবাদ।"
- 7 days overdue: "[নাম], [ইনভয়েস নম্বর] বিলটি [তারিখ]-এ দেওয়ার কথা ছিল, এখনো পাইনি। দয়া করে পরিশোধের তারিখটি জানাবেন।"

Same graduated-escalation rule as English. Bengali business messages are typically more formal and relationship-preserving — late-stage templates stay firm but never rude, with আপনি (formal "you") throughout.
