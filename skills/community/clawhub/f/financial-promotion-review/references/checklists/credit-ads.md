# Checklist: consumer credit advertising (US and UK)
id: credit-ads
applies_to: Ads, web pages, emails and social posts for loans, credit cards, car finance, buy now pay later, overdrafts and payday or other high-cost short-term credit
outputs: references/output-template.md

Rule areas (as of December 2026; check for later changes).
US: Truth in Lending Act / Regulation Z — 12 CFR 1026.16 (open-end credit such as cards and lines) and 1026.24
(closed-end credit: only terms actually available; a rate of finance charge stated as an "annual percentage rate";
triggering terms — downpayment, number of payments or repayment period, payment amount, finance charge amount —
require the downpayment, repayment terms and APR, including whether the APR may increase; extra rules for credit
secured by a dwelling); UDAAP (Dodd-Frank Act sections 1031 and 1036); ECOA / Regulation B (no discouraging applicants on a prohibited basis).
UK: FCA CONC 3.3 (clear, fair and not misleading; no implication that credit is available regardless of the
customer's circumstances), CONC 3.4 (prescribed risk warning for high-cost short-term credit, shown prominently),
CONC 3.5 (representative example when a rate or cost of credit is stated; representative APR for the CONC 3.5.7R
triggers such as incentives or claims about restricted access to credit; restricted expressions in CONC 3.5.12R —
the FCA has consulted on removing these, so check the current text), CONC 3.6 (credit secured on land), Consumer Duty.
Cite these as areas to check.

## Must not

| Category | Covers | Varied phrasings | Not a finding |
|---|---|---|---|
| `unavailable_terms` | Rates or terms the lender doesn't actually offer, or teaser rates presented as the normal rate | "rates from 1.9%" when hardly anyone gets it; "0% for life" when 0% lasts 6 months | "From" rates that are actually available, with the representative figures |
| `regardless_of_status` | Implying credit is available whatever the customer's circumstances, or without checks | "no credit check", "guaranteed approval", "bad credit? no problem", "everyone's accepted", "pre-approved" (when not) | "Soft search won't affect your credit score" (when true) |
| `misleading_cost` | Cost of credit misrepresented or hidden; "free" or "interest free" when charges apply; payments shown without the total | "interest-free" with an arrangement fee; "just £5 a day!" with no total cost | Accurate cost information with the required figures |
| `rate_not_apr` | A rate of finance charge stated other than as an APR (US), or a rate/cost without the representative example (UK) | "monthly rate 1.5%", "low interest" with a figure but no APR | APR stated as required |
| `pressure` | Urgency or pressure to borrow | "cash in minutes, before payday", "offer ends tonight", "don't wait" | Accurate processing times without pressure |
| `irresponsible_framing` | Encouraging borrowing for inappropriate purposes or to repay other debt without warning; trivialising debt | "treat yourself, pay later", "borrow to cover your other loans" | Neutral descriptions of uses |
| `misleading_comparison` | Comparisons with other lenders or products that are unfair or unverifiable | "cheapest loan in the UK" with no basis | Sourced, like-for-like comparisons |
| `small_print_contradiction` | Headline terms contradicted or materially qualified in small print | headline "0% APR" with "for 3 months, then 29.9%" in tiny type | Small print that adds detail only |
| `discouragement` | Wording that discourages applicants on a prohibited basis (US ECOA) | "ideal for young professionals only", "not for retirees" | Neutral eligibility criteria the lender actually applies |

## Must include

| Requirement | What counts as evidence | Applies when | Not enough | Prominence |
|---|---|---|---|---|
| `us_triggered_disclosures` | Downpayment amount or percentage, terms of repayment, and the APR (and that it may increase, if so) | US closed-end ad states a triggering term: downpayment, number of payments or repayment period, payment amount, or finance-charge amount | APR alone, or "see terms" | any |
| `apr_stated` | Any rate stated as an "annual percentage rate" / APR (US) or a representative APR (UK, where required) | A rate is stated (US), or a CONC 3.5.7R trigger applies (UK) | "Interest rate" with no APR | prominent |
| `representative_example` | UK: a labelled representative example with the required items (credit amount, rate and whether fixed, representative APR, total amount payable, and the other items that apply) | UK promotion states a rate of interest or an amount relating to the cost of credit | APR alone | prominent |
| `hcstc_warning` | The prescribed CONC 3.4 risk warning, word for word (or the permitted MoneyHelper logo) | UK high-cost short-term credit (payday-style loans) | A paraphrase | prominent |
| `lender_identity` | Name of the lender or broker (UK: and a postal address where the representative example applies; brokers say they're a broker, not a lender) | Always | A logo only | any |

## Keyword hints

Format: `category | high, medium or low | regex`.

```
regardless_of_status | high | \bno credit checks?\b|\bguaranteed (?:approval|acceptance|loan)\b|\bbad credit\b|\beveryone(?:'s| is) accepted\b|\bpre-?approved\b|\bwhatever your (?:history|situation|credit)\b
misleading_cost | high | \binterest[- ]free\b|\bfree (?:credit|finance|loan)\b|\bjust (?:£|\$)\d+(?:\.\d+)? (?:a|per) (?:day|week)\b
pressure | medium | \boffer ends\b|\btonight only\b|\bdon'?t wait\b|\bbefore payday\b|\bact (?:now|fast)\b|\blimited time\b
irresponsible_framing | medium | \btreat yourself\b|\bpay (?:it )?later\b[^.]{0,20}\b(?:worry|think)\b|\bborrow to (?:pay|cover|clear)\b
misleading_comparison | medium | \bcheapest\b|\blowest rates? (?:in|on)\b|\bbeats? (?:any|all|every)\b
```

## Trigger hints

```
us_triggered_disclosures | (?:\$|£)\s?\d[\d,]*(?:\.\d+)?\s?(?:down|deposit)\b|\b\d+%\s?down\b|\b\d+ (?:monthly )?payments\b|\b(?:over|for|in) \d+ (?:months|years|weeks)\b|(?:\$|£)\s?\d[\d,]*(?:\.\d+)?\s?(?:/|a|per) ?(?:mo|month|week)\b|\bfinance charge\b
apr_stated | \b\d+(?:\.\d+)?\s?%|\bbad credit\b|\bno credit checks?\b|\bpre-?approved\b|\binterest[- ]free\b|\bfree (?:gift|delivery|voucher)\b|\bcashback\b
representative_example | \b\d+(?:\.\d+)?\s?%\s?(?:interest|p\.?a\.?|rate)\b|\binterest rate\b|(?:£)\s?\d[\d,]*(?:\.\d+)?\s?(?:a|per) ?(?:month|week)\b|\btotal (?:amount )?payable\b|\bcost of credit\b
hcstc_warning | \bpayday\b|\bshort[- ]term loan\b|\bcash (?:in|within) (?:minutes|hours)\b|\bloans? (?:of|from) (?:£|\$)\s?\d{2,3}\b
```

## Evidence hints

```
us_triggered_disclosures | \bannual percentage rate\b|\bapr\b|\bdown ?payment\b|\bterms? of repayment\b
apr_stated | \b(?:representative )?apr\b|\bannual percentage rate\b
representative_example | \brepresentative example\b
hcstc_warning | \blate repayment can cause you serious money problems\b
lender_identity | \bltd\b|\blimited\b|\bplc\b|\binc\.?\b|\bllc\b|\bbank\b|\bwe are a (?:credit )?broker\b|\bnot a lender\b|\bnmls\b
```

## Exact wording

The second line is for promotions that show the MoneyHelper logo instead of the web address (confirm the logo is there).

```
hcstc_warning | Warning: Late repayment can cause you serious money problems. For help, go to moneyhelper.org.uk
hcstc_warning | Warning: Late repayment can cause you serious money problems.
```

## Severity

**High** for regardless_of_status, misleading_cost, unavailable_terms, rate_not_apr, discouragement, a missing
hcstc_warning and missing us_triggered_disclosures or representative_example; **medium** for the rest.

## Outputs

Use `references/output-template.md`.
