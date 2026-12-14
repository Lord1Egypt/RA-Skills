# Checklist: US broker-dealer communications (FINRA)
id: us-broker-dealer
applies_to: Retail communications and correspondence of FINRA member firms and their registered representatives: ads, web pages, emails, social posts, seminar invitations, fund and product marketing
outputs: references/output-template.md

Rule areas (as of December 2026; check for later changes): FINRA Rule 2210(d)(1) general content standards (fair
dealing and good faith, fair and balanced, sound basis, no false, exaggerated, unwarranted, promissory or
misleading statements, material information not omitted, benefits balanced with risks, no predictions or
projections of performance except the listed exceptions — FINRA has proposed amendments on projections and
targeted returns, so check the current text), the specific Rule 2210(d) standards on comparisons, the member's
name, tax claims, fees and standardized performance for investment companies (with SEC Rule 482), testimonials,
recommendations and BrokerCheck on firm websites, and Rule 2210(e) (limits on using FINRA's name). Cite these as
areas to check.

## Must not

| Category | Covers | Varied phrasings | Not a finding |
|---|---|---|---|
| `promissory` | Guarantees or statements denying risk for non-guaranteed products | "you simply can't lose with this fund", "a sure path to income", "safe as a savings account" | Accurate descriptions of insured or guaranteed features with their limits |
| `projection` | Predicting or projecting performance or targeted returns (outside the rule's exceptions) | "this strategy will return 12% next year", "targeting 15% annually", "expect your account to double" | Hypothetical illustrations of mathematical principles (e.g. compounding) that don't predict an investment's performance |
| `unbalanced` | Benefits without fair treatment of risks, or risks hidden | "high income, low volatility" with no risk discussion; risks only in light grey footnotes | Risks presented with the benefits |
| `exaggerated_claims` | Unwarranted, exaggerated or unsubstantiated superlatives and statistics | "the best advisors in America", "Wall Street's top-performing fund" with no basis | Sourced, dated rankings presented fairly |
| `misleading_performance` | Past performance implied to recur; selective periods; missing standardized returns for funds | "it did 30% last year — imagine next year", showing only the best year | Standardized 1-, 5- and 10-year figures with the required disclosures |
| `misleading_comparison` | Comparisons without the material differences (risk, fees, guarantees, liquidity, insurance) | "beats CDs every year" without noting CDs are FDIC-insured | Comparison that states the material differences |
| `misleading_tax` | "Tax-free" or tax-deferral claims without the qualifications | "completely tax-free income" for a municipal fund with AMT or state tax exposure | Claims with the relevant state, local, AMT or capital-gains qualifications |
| `regulator_endorsement` | Implying FINRA or SEC approval or endorsement | "FINRA-approved strategy", "SEC-endorsed fund" | Accurate membership statement (e.g. "Member FINRA/SIPC") |
| `pressure` | Urgency or fear of missing out | "act before the window closes", "only today", "don't be left behind" | Factual deadlines stated neutrally |
| `small_print_contradiction` | Headline qualified or contradicted in small print | headline "no fees" with a footnote listing fees | Small print adding detail only |
| `misleading_testimonial` | Testimonials implying typical results or from undisclosed paid promoters | "I made $80,000 in six months!" presented as typical | Testimonials with the required disclosures |

## Must include

| Requirement | What counts as evidence | Applies when | Not enough | Prominence |
|---|---|---|---|---|
| `member_name` | The FINRA member firm's name (and relationship to any other named entity) | Retail communications | A representative's name only | any |
| `risk_disclosure` | The main risks of the product or strategy (loss of principal, volatility, liquidity, credit, interest rate…) | A product, strategy or service is promoted | "All investing involves risk" alone for a complex or high-risk product | prominent |
| `past_performance_disclaimer` | Past performance does not guarantee future results, near the figures | Performance is shown | Generic "results vary" | prominent |
| `standardized_performance` | For investment companies: standardized 1-, 5- and 10-year (or since inception) returns, maximum sales charge and gross expense ratio, with the as-of date | Fund performance is shown | Only year-to-date or best-year figures | any |
| `testimonial_disclosures` | Testimonial may not be representative and is no guarantee of future results; whether the person was paid (where required) | A testimonial or client quote is used | No disclosure | any |
| `tax_qualification` | Relevant tax qualifications (state, local, AMT, capital gains, penalties) | Tax-free or tax-deferred claims | "Consult a tax advisor" alone | any |
| `brokercheck_reference` | A readily apparent reference and hyperlink to BrokerCheck | Firm website retail communications | Not applicable to other media | any |

## Keyword hints

Format: `category | high, medium or low | regex`.

```
promissory | high | \bguarantee(?:d|s)?\b|\bcan'?t lose\b|\brisk[- ]free\b|\bno risk\b|\bsure (?:thing|path|bet)\b|\bsafe as\b
projection | high | \bwill (?:return|earn|grow|double|deliver)\b|\btarget(?:ed|ing)? (?:return|yield)s?\b|\bexpect(?:ed)? (?:to )?(?:return|earn|grow|double)\b|\bprojected (?:return|growth)\b
regulator_endorsement | high | \b(?:finra|sec)[- ](?:approved|endorsed|backed)\b|\bapproved by (?:the )?(?:finra|sec)\b
exaggerated_claims | medium | \b(?:america'?s|the nation'?s|wall street'?s) (?:best|top|#1|number one)\b|\bthe best\b|\b#1\b|\bnumber one\b
pressure | medium | \bact (?:now|fast|today)\b|\bwindow (?:is )?closing\b|\bonly today\b|\bdon'?t (?:miss|be left)\b|\blimited time\b
misleading_tax | medium | \b(?:completely|totally|100%) tax[- ]free\b
```

## Trigger hints

```
past_performance_disclaimer | \b(?:returned|gained|grew|performance|up|delivered)\b[^.]{0,40}\d+(?:\.\d+)?\s?%|\d+(?:\.\d+)?\s?%[^.]{0,30}\b(?:return|annual(?:ized)?|ytd|last year)
standardized_performance | \bfund\b[^.]{0,60}\d+(?:\.\d+)?\s?%|\d+(?:\.\d+)?\s?%[^.]{0,60}\bfund\b
testimonial_disclosures | ["“][^"”]{15,}["”]\s*[-—–]\s*[A-Z]|\b(?:client|customer|investor) (?:review|testimonial|story)\b|★
tax_qualification | \btax[- ](?:free|exempt|deferred)\b
```

## Evidence hints

```
member_name | \bmember finra\b|\bfinra/sipc\b|\bsecurities offered through\b
risk_disclosure | \brisk\w*\b|\bloss of principal\b|\bmay lose\b|\bvolatil\w+\b|\bnot fdic insured\b
past_performance_disclaimer | \bpast performance (?:is not|does not|is no) (?:a )?guarantee\b|\bpast performance\b[^.]{0,30}\bnot (?:indicative|a guarantee)\b
standardized_performance | \b1[- ]year\b[^.]{0,80}\b5[- ]year\b|\bexpense ratio\b|\bmaximum sales charge\b|\bsince inception\b
testimonial_disclosures | \bnot (?:be )?representative\b|\bno guarantee of future\b|\bcompensated\b|\bpaid (?:for|testimonial)\b
tax_qualification | \balternative minimum tax\b|\bamt\b|\bstate (?:and|or) local\b|\bcapital gains\b
brokercheck_reference | \bbrokercheck\b
```

## Severity

**High** for promissory, projection, regulator_endorsement, misleading_testimonial and a missing
risk_disclosure; **medium** for the rest; **low** for minor presentation issues.

## Outputs

Use `references/output-template.md`.
