# Checklist: US investment adviser marketing (SEC Marketing Rule)
id: us-investment-adviser
applies_to: Advertisements of SEC-registered investment advisers: websites, pitch books, newsletters, social posts, emails to prospects, performance sheets, testimonials and ratings
outputs: references/output-template.md

Rule areas (as of December 2026; check SEC staff FAQs for later changes): Advisers Act Rule 206(4)-1, the
Marketing Rule — (a) seven general prohibitions (untrue statements or omissions, unsubstantiated material facts,
untrue or misleading implications, benefits without fair and balanced treatment of risks, cherry-picked specific
advice, performance or periods that aren't fair and balanced, otherwise materially misleading); (b) testimonials
and endorsements (clear and prominent disclosures, oversight, disqualification); (c) third-party ratings; (d)
performance (net with gross, prescribed 1-, 5- and 10-year periods for portfolios other than private funds, no
implication of SEC approval, related, extracted, hypothetical and predecessor performance conditions). Cite these
as areas to check.

## Must not

| Category | Covers | Varied phrasings | Not a finding |
|---|---|---|---|
| `untrue_or_misleading` | Untrue statements, material omissions or misleading implications | "we have never had a losing year" (when untrue), "our clients retire early" implying typical results | Accurate, substantiated statements |
| `unsubstantiated` | Material statements of fact the adviser can't substantiate | "we beat the market 9 years out of 10" with no data, "the most trusted advisers in Texas" | Statements backed by records the adviser keeps |
| `promissory` | Guarantees or denying risk | "your principal is protected" (when not), "a can't-miss strategy" | Accurate description of a guaranteed product |
| `benefits_without_risks` | Potential benefits without fair and balanced treatment of the material risks | "tax-smart, low-volatility growth" with no risk discussion | Benefits alongside the corresponding risks |
| `cherry_picked_advice` | Highlighting winning recommendations without fair presentation | "we called Nvidia in 2019!" with no other picks | A fair list of all recommendations of that type over a period |
| `unfair_performance` | Performance or periods chosen to flatter; gross without net; extracted performance without the total | "+38% (best 12 months)", gross returns only | Net returns with gross, prescribed periods, fair periods |
| `sec_approval_claim` | Stating or implying the SEC approved or reviewed the adviser or its performance | "SEC-approved returns", "registered, so the SEC vouches for us" | "Registered investment adviser" with a note that registration doesn't imply skill or training |
| `hypothetical_mass_audience` | Hypothetical or projected performance shown to a general audience | "our model portfolio would have earned 18% a year since 2005" on a public web page | Hypothetical performance limited to an audience with the means to evaluate it, with criteria, assumptions, risks and limitations |
| `testimonial_problems` | Testimonials or endorsements without the required disclosures, or from disqualified or undisclosed paid promoters | "Best decision I ever made! — J.R." with no disclosure | Testimonials with clear and prominent disclosures |
| `pressure` | Urgency or fear of missing out | "spots fill fast", "join before the market moves" | Real capacity limits stated neutrally |

## Must include

| Requirement | What counts as evidence | Applies when | Not enough | Prominence |
|---|---|---|---|---|
| `net_performance` | Net-of-fee performance shown with at least equal prominence and the same period as any gross figure | Gross performance is shown | Gross only, or net in a footnote | any |
| `prescribed_periods` | 1-, 5- and 10-year periods (or since inception if shorter) to a date no earlier than the latest calendar year-end, equally prominent | Performance of a portfolio other than a private fund is shown | Year-to-date or one cherry-picked period | any |
| `testimonial_disclosures` | Whether the person is a client or not, whether they were compensated, and material conflicts — clear and prominent | A testimonial or endorsement is used | A generic "results vary" | prominent |
| `rating_disclosures` | For third-party ratings: date of the rating, period it covers, who gave it, and whether the adviser paid to obtain or use it | A rating, ranking or award is shown | Award logo only | any |
| `hypothetical_disclosures` | Criteria and assumptions behind hypothetical performance, and its risks and limitations | Hypothetical, model or backtested performance is shown | "Hypothetical" label only | any |
| `risk_disclosure` | The material risks of the strategy or service | Any advertisement promoting a strategy or service | Only "investing involves risk" for a concentrated or complex strategy | prominent |

## Keyword hints

Format: `category | high, medium or low | regex`.

```
promissory | high | \bguarantee(?:d|s)?\b|\bcan'?t[- ]miss\b|\bcan'?t lose\b|\brisk[- ]free\b|\bprincipal is (?:protected|safe)\b
sec_approval_claim | high | \bsec[- ](?:approved|endorsed|vetted)\b|\bapproved by the sec\b|\bthe sec vouches\b
hypothetical_mass_audience | high | \bwould have (?:earned|returned|grown|made)\b|\bback[- ]?test\w*\b|\bmodel portfolio\b|\bhypothetical\b
unsubstantiated | medium | \bmost trusted\b|\bthe best\b|\b#1\b|\bnumber one\b|\bnever (?:had )?a losing\b|\bbeat the market\b
cherry_picked_advice | medium | \bwe (?:called|picked|spotted|bought) \w+ (?:in|back in|before)\b
pressure | medium | \bspots? (?:fill|are filling|left)\b|\bact (?:now|fast)\b|\bbefore the market moves\b|\blimited (?:time|spots)\b
```

## Trigger hints

```
net_performance | \bgross\b[^.]{0,40}%|\d+(?:\.\d+)?\s?%[^.]{0,30}\bgross\b
prescribed_periods | \b(?:returned|return|performance|gained|grew|annuali[sz]ed|ytd)\b[^.]{0,40}\d+(?:\.\d+)?\s?%|\d+(?:\.\d+)?\s?%[^.]{0,30}\b(?:return|a year|annually|since)\b
testimonial_disclosures | ["“][^"”]{15,}["”]\s*[-—–]\s*[A-Z]|\btestimonial\b|\b(?:client|investor) (?:review|story|says)\b|★
rating_disclosures | \b(?:rated|ranked|award|named (?:one of|a top)|top \d+|five[- ]star|5[- ]star)\b
hypothetical_disclosures | \bwould have (?:earned|returned|grown|made)\b|\bback[- ]?test\w*\b|\bmodel portfolio\b|\bhypothetical\b|\bprojected\b
```

## Evidence hints

```
net_performance | \bnet (?:of )?(?:all )?(?:fees|advisory fees)\b|\bnet returns?\b
prescribed_periods | \b1[- ]year\b[^.]{0,60}\b5[- ]year\b[^.]{0,60}\b10[- ]year\b|\bsince inception\b
testimonial_disclosures | \b(?:is|was) (?:a|not a) (?:current )?client\b|\bcompensat\w+\b|\bconflicts? of interest\b|\bpaid\b
rating_disclosures | \b(?:as of|dated|awarded (?:in|on))\b|\bcovering (?:the )?period\b|\bpaid (?:a fee|to (?:obtain|use))\b|\bno (?:fee|compensation) was paid\b
hypothetical_disclosures | \bassum\w+\b|\blimitations\b|\bdo(?:es)? not reflect actual trading\b
risk_disclosure | \brisk\w*\b|\bmay lose\b|\bloss of principal\b|\bvolatil\w+\b
```

## Severity

**High** for untrue_or_misleading, promissory, sec_approval_claim, hypothetical_mass_audience, gross-only
performance and testimonials without disclosures; **medium** for the rest.

## Outputs

Use `references/output-template.md`.
