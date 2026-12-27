# SMB Bookkeeper — Workflows & Bangladesh Market Detail (research v2, 2026-11-11)

Detail for `research-notes-v2.md`. Sources/dates inline; full source list in `research-sources-v2.md`.

## Service/trades/freelancer workflow (Western template)
Six stages (Foundrly, Aug 2026): (1) invoice generation on job complete → (2) due-date watch → (3) pre-due reminder → (4) post-due follow-up → (5) payment matching → (6) reconciliation. Xero nine-step process (24 Mar 2026) same shape:
- Invoice on day of delivery: "Every day of delay is a day added to your collection cycle." Common failure is the invoice waiting behind other jobs until chasing is needed (Foundrly).
- Bill weekly or on completion, dedicated time. Immediate terms: 20% fewer cash-flow issues; 60% of businesses with longer terms reported cash-flow issues vs 40% immediate (Xero, Mar 2026).
- Follow up day after due date. Only 36% of invoices paid on time in US without reminders (Xero SG, 4 Mar 2026); 60% of delayed payments from process gaps — forgot, approval queue, wrong person (Xero ID, Mar 2026).
- Reconcile daily/weekly: "You cannot manage a balance you last checked three weeks ago" (Qoyod, 2 Aug 2026).
- Manual cost: 14.6 days average to process an invoice; automated FTE handles 23,333 invoices/year vs 6,082 manual (Xero SG); IOFM 2025: $12–$30 manual vs ~$2.50 automated per invoice (via StarboServe 2026); five-person chain per supplier invoice, "every handoff is a place where time leaks" (Qoyod).
- Centre-of-gravity numbers: US SMBs waited 29.3 days average, ~9 days past due, Q2 2026 (Xero Small Business Insights via Foundrly Aug 2026); 31% of businesses leave some invoices unchased monthly (Chaser 2026 via Raoura, second-hand); financial admin 5–10 hrs/week (Xero US Aug 2026, v1). V1 late-payment stats (55%, 93%, $84k, 82%) not re-audited this pass, no contradiction found.

## Retail / counter-shop workflow (what the Bangladeshi skill must serve)
No "send invoice, wait 30 days" — a daily close. Four guides (India, Nigeria, Nepal, UK) describe the same 10–15 min routine (Mobitoss 31 Oct 2026; Tabs; Syezpos; Soprada):
Daily at closing ("closing matters more than opening, because it's when the day's money is counted"):
1. Record every sale split by payment mode — cash / mobile money / card / credit (pay later). "Cash sales can be matched with the cash in the drawer. Credit sales become a list of who owes you money." (Mobitoss)
2. Count cash: drawer minus opening float = cash sales minus cash paid out; write difference + reason.
3. Check digital payments in the app itself, not memory/customer screenshot; tick each landed transfer (Tabs; Soprada).
4. Update credit book same day: new credit given, credit collected, total each person owes now (Soprada). "Checking the khata now takes two minutes; discovering a stale balance next month costs the full amount." (Syezpos)
5. Record money out — suppliers, rent, salaries, electricity, transport, repairs — with receipt/photo.
6. Save day report (sales by method, expenses, new credit, recoveries, variances, closing cash); set tomorrow's float.
Weekly (~30 min): who owes you / follow up past terms; what you owe suppliers; check ~20 top-selling items for stock (Mobitoss).
Monthly (~1 hr): file by month (sales invoices, purchase bills, credit/debit notes, bank statements, expense/tax receipts); totals for accountant; slow-stock review — "money sitting on a shelf is money you cannot use" (Soprada).
Where time is lost: unwritten credit sale; transfer "sent" that never landed; purchase bill photographed late/never (lost input-tax credit); unexplained drawer difference; month-end pile-up from skipped daily 10 minutes. Skill's daily unit is the day-close summary, not the invoice.

## বাকি is the market
Every Bangladeshi product organises around credit sales; several named after it (all read 2026-11-11):
- Bakir Khata (বাকির খাতা): due book — "Who owes how much, at a glance… Tagada SMS reminders… Sales and purchase chalan with cash and due parts." Self-reported 500,000+ businesses, 7 years; 4.4★, 15K+ Google Play reviews; free basic up to 10 customers; Premium from BDT 500/year; SMS credits bought separately with bKash, Bangladeshi numbers only.
- Tukri (tukri.bd): "The till works without internet… Sell on credit and collect later, in part or in full. Each customer's ledger shows their entries and what is still owed." Free ৳0; thermal 80/58mm or A4; WhatsApp invoice link.
- Dokaniai (itqano.com): "Micro shops run their business in a paper baki khata and the owner's head… Baki lives in the app with WhatsApp payment reminders customers actually read… the notebook becomes a backup, not the system of record." Claims "30M+ micro businesses" market (self-reported). Bangla-first, Bangla voice commands.
- Bisnesy (bisnesy.com/bd): "Every sale, every taka of baki… Payments settle the oldest bill first." From ৳499/month. Cash/bKash/Nagad separate money accounts; VAT summary "Mushak 9.1 style" month-end.
- TellyPOS: mobile/electronics shops; "Customer and supplier balances live in your head or a paper khata. Money owed slips through unclaimed." IMEI invoices, bKash/Nagad/card, split/partial.
- HishabPati: বাকি + SMS reminders, auto invoice/bill, bKash/Rocket/Nagad; 4.1★, 766 reviews (Play, updated 27 Apr 2026).
- HishabEasy: due collection, SMS reminders, Bangla/English; from ৳1,000/month (v1).
- Amar Hisab (আমার হিসাব): "100% Bengali, ad-free", 4.13★, 141 ratings, 23k installs (AppBrain, 24 Oct 2026); "দেনা-পাওনা ও বাকির হিসাব… কে কত টাকা পাবে, কাকে কত দিতে হবে — সব এক জায়গায়।" Personal + business ledger; "কোনো হিসাববিজ্ঞান জ্ঞান লাগে না" (no accounting knowledge needed) — plain-language promise to match honestly.

বাকি mechanics to model (same in every app): sale split cash part + due part; due lands on that customer's own ledger; later payment partial/full, settles oldest bill first; ledger shows entries + still owed; reminders SMS (Tagada) or WhatsApp in Bengali. Use the word বাকি; do not translate it to "accounts receivable".

## Mobile money (payment rail)
- Scale: MFS averaged Tk 5,883 crore/day in 2025 (Bangladesh Bank via Daily Star, 11 Jul 2026); 24 crore registered MFS accounts by Feb 2025 (population ~18 crore; multiple wallets); 678.63M transactions, Tk 1.58 trillion, Oct 2025 (Bangladesh Bank via barcoder.ai); 26% CAGR 2018–2025.
- Who: bKash 4.20 crore active users; 82M verified registered end-2025, 47M active prior 3 months; ~10 lakh merchants (Daily Star Jul 2026; barcoder.ai). Nagad 2.82 crore claimed (Daily Star); Rocket on Dutch-Bangla Bank ~4 crore base. Top three >80% subscribers, >85% volume (win-tk.org 2026).
- Cash-out cost Tk 12.99–18.50 per Tk 1,000 (bKash agent ৳18.50; Nagad app ৳12.99) — invoice must name the wallet.
- Bangla QR: since 1 Jul 2026 every shop QR must be Bangla QR, readable by any participating bank/wallet; ~39 lakh merchants, ~3.5 lakh payments/day Sep 2026 (barcoder.ai citing Bangladesh Bank). Offer Bangla QR line.
- Interoperability: bank↔wallet / wallet↔wallet via NPSB from 1 Nov 2025; bKash sought time to 31 Jan 2026, not joined as of 2026 guides — do not promise cross-wallet transfers.
- Template implication: payment lines cash / bKash (personal or merchant) / Nagad / Rocket / bank (account no.) / card, each own line with number printed.

## Bengali date / number conventions
- Official business: Gregorian calendar; Bangla calendar (Bangabda) on older civil/cultural documents. Bengali-first invoice may print Bengali digits/words: day/month/year e.g. ১২ মার্চ ২০২৬, or Bangabda ১০ই বৈশাখ ১৪৩০. Day suffixes ১লা (1st), ২রা/৩রা, ৪ঠা, ৫ই–১৮ই, ১৯শে–৩১শে. Bangabda 1433 began 14 Apr 2026 (2026-04-14 = 1 Boishakh 1433; 1987 reform fixed month lengths).
- Digits ০১২৩৪৫৬৭৮৯. TakaTracker precedent: invoice numbers in Bengali digits, e.g. SI-২০২৬-০০৬৪ (v1).
- Amount in words standard on cheques/formal invoices: ৳96,250 = "ছিয়ানব্বই হাজার দুইশত পঞ্চাশ টাকা মাত্র". Offer "…টাকা মাত্র" line.
- ৳ symbol; লাখ/কোটি in speech (EON ERP documents "Banglish, লক্ষ-কোটি, Bengali numerals" pattern, GitHub imran-me/eon 2026).
- Tooling: `bornomala-py` (PyPI, zero-dependency: numbers→Bangla words, digits, dates, Gregorian↔Bangabda) or vendor ~40 lines; do not hand-roll Bangla number words from memory.

## Printed invoice needs (from apps' feature lists)
Shop name/address/phone every receipt; customer name + phone (search/call by phone); items/prices; cash vs due (বাকি) shown separately; total, paid, বাকি balance; payment lines; due date; logo; thermal 58/80mm or A4; Bengali/dual; BIN + Mushak-6.3 note if VAT-registered. Working reminder: one tap, Bengali, with amount (Tagada SMS / WhatsApp model); SMS credits extra, WhatsApp free from owner's phone.

## Where Bangladeshi apps fall short
1. Subscriptions with caps: Bakir Khata free 10 customers, Premium BDT 500/yr; HishabEasy ৳1,000/mo; Bisnesy ৳499/mo; Tukri premium reports/printing need internet. 40 regulars outgrows free tiers.
2. Data on their servers, can be lost: HishabPati Play review Jul 2025 (66 helpful): entered all transactions, paid premium, app crashed, lost all data. Feb 2026: no desktop app; Chrome invoice details don't print, only amount. Update-broke-app complaints recur.
3. Reminders extra/one-tap: SMS credits separate, BD numbers only; no graduated 5-stage formal Bengali sequence.
4. No conversational input: forms/taps only; none takes "রহিম, ৩টা সিলিং ফ্যান লাগানো, ৪৫০০ টাকা, আগামী শুক্রবারের মধ্যে" → bill, or works in owner's chat.
5. No quote→invoice→receipt lifecycle, no accountant files, no English export (bank loan needs BIN/turnover-tax certificate — TRW Oct 2026).
6. Phone-first: desktop owner or lost phone is stuck; skill files work on any machine with Claude.
