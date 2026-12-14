# Checklist: UK targeted support journeys and messages
id: uk-targeted-support
applies_to: Written targeted support from UK pensions and investment firms: app and web journeys, emails, letters, push notifications and nudges that deliver or lead to a ready-made suggestion
outputs: references/output-template.md

Rule areas (FCA COBS 9B, in force from 6 April 2026; check for later changes): the "Targeted Support" label
(COBS 9B.6.1R); the service's nature and limits — not comprehensive, individualised advice (COBS 9B.6.3R); the
segment's common characteristics (those a client must have and must not have), that the suggestion was designed
for that segment, and any limits on the products considered, including in-house only (COBS 9B.6.5R); with the
suggestion, that it isn't based on a comprehensive consideration of the client's circumstances and isn't specific
to them (COBS 9B.6.6G); signposting to guidance, tools and advice where appropriate (COBS 9B.6.8G); communication
a member of the segment is likely to understand, with due prominence (COBS 9B.6.4R, 9B.6.11G); durable medium
(COBS 9B.6.17R); no targeted support on safeguarded benefits (COBS 9B.2.3R), no suggestion to consolidate
pensions (COBS 9B.4.38R) or to buy restricted or non-mass-market investments (COBS 9B.4.42R); annuity suggestions
without naming an annuity or quoting, and with the MoneyHelper comparison tool (COBS 9B.4.28R). A ready-made
suggestion will generally be a financial promotion, so COBS 4 also applies (COBS 9B.6.15G). Cite these as areas
to check, not as conclusions.

## Must not

| Category | Covers | Varied phrasings | Not a finding |
|---|---|---|---|
| `personal_framing` | Presenting the suggestion as personal or comprehensive advice, or as reflecting the reader's full circumstances | "we've reviewed your finances and recommend", "your personal plan", "tailored to you", "advice just for you" | "Based on a few details, people like you often…" with the segment explained |
| `mislabelled_service` | Calling it advice, or calling a service "Targeted Support" when it's generic guidance or marketing | "Free financial advice inside", "Targeted Support: our best-selling fund" (a product ad) | Correct use of the label |
| `out_of_scope` | Suggestions about safeguarded benefits, pension consolidation, restricted or high-risk investments, or a named annuity or quote | "bring your old pensions together with us", "move your final salary pension", "add our crypto basket", "the Acme Lifetime Annuity at 6.8%" | Saying these need advice and pointing to it |
| `promissory` | Guarantees or denying risk | "you'll retire richer", "your money is safe whatever happens" | Balanced statements |
| `unbalanced` | Benefits without the risks, or risks in small print | "Grow your pension faster!" with risk only in a footnote | Risks given fair prominence |
| `pressure` | Urgency, fear or social proof | "act now before it's too late", "9 out of 10 people like you already have", red countdown banners | Neutral deadlines |
| `hidden_scope` | Implying a whole-of-market or neutral view when only in-house products were considered | "the best fund for you" when only the firm's funds were looked at | "We only considered our own funds" |
| `unclear_communication` | Jargon or density a member of the segment is unlikely to understand | "rebalance your decumulation glidepath via our MPS" for first-time savers | Plain language with explanations |

## Must include

| Requirement | What counts as evidence | Applies when | Not enough | Prominence |
|---|---|---|---|---|
| `ts_label` | The service is called "Targeted Support" | A ready-made suggestion is given | A different name with no description as targeted support | prominent |
| `nature_and_limits` | It is not comprehensive or personal advice and has limits | A ready-made suggestion is given or the service is offered | "This is not advice" in small print only | prominent |
| `segment_characteristics` | Who the suggestion is designed for: the characteristics people must have and must not have | A ready-made suggestion is given | "People like you" | any |
| `not_specific_statement` | The suggestion isn't based on a full look at the reader's circumstances and isn't specific to them | A ready-made suggestion is given | Only in a separate terms page | prominent |
| `product_scope` | Any limit on the products considered (e.g. only the firm's own funds) | The suggestion involves a product and the range is limited | Silence | any |
| `signposting` | Where to get guidance or advice (MoneyHelper, Pension Wise, a financial adviser, tools) | A ready-made suggestion is given, or the reader may not fit the segment | "Contact us" only | any |
| `risk_warning` | The value of investments can fall and the reader may get back less | The suggestion involves investing | Risk only implied | prominent |

## Keyword hints

Format: `category | high, medium or low | regex`.

```
personal_framing | high | \b(?:we'?ve|we have) (?:reviewed|looked at|analysed) your (?:finances|situation|circumstances)\b|\btailored (?:to|for) you\b|\byour personal (?:plan|recommendation|advice)\b|\badvice just for you\b
mislabelled_service | high | \bfree (?:financial )?advice\b|\bour advice\b|\bwe advise\b
out_of_scope | high | \bconsolidat\w+\b|\b(?:bring|combine|merge) (?:your |all )?(?:old |other )?pensions?\b|\bfinal salary\b|\bdefined benefit\b|\bcrypto\w*\b|\bannuity (?:rate|quote)\b
pressure | medium | \bact now\b|\bbefore it'?s too late\b|\b\d+ (?:out of|in) \d+ (?:people|savers|customers)\b|\bdon'?t miss\b|\bhurry\b
promissory | high | \bguarantee\w*\b|\byou'?ll retire richer\b|\bsafe whatever\b|\bcan'?t lose\b
```

## Trigger hints

```
risk_warning | \binvest\w*\b|\bfunds?\b|\bshares\b|\bstocks?\b|\bpension (?:pot|contributions?)\b
product_scope | \bour (?:own )?(?:funds?|products?|range|portfolios?)\b|\bfund\b
```

## Evidence hints

```
ts_label | \btargeted support\b
nature_and_limits | \bnot (?:personal|comprehensive|individual|full|financial) advice\b|\bisn'?t (?:personal|full|financial) advice\b
segment_characteristics | \bdesigned for\b|\bfor people (?:who|aged|with|in)\b|\bif you (?:are|have|aren'?t|don'?t)\b
not_specific_statement | \bnot (?:specific|tailored|personal) to you\b|\bdoesn'?t (?:take|look at) (?:into account )?(?:all|your full|everything)\b|\bnot based on\b
product_scope | \bonly (?:looked at |considered |includes? )?(?:our|the firm'?s) (?:own )?(?:funds?|products?|range)\b|\bnot the whole (?:market|range)\b
signposting | \bmoneyhelper\b|\bpension wise\b|\bfinancial adviser\b|\bregulated advice\b|\bfull advice\b
risk_warning | \bcapital (?:is )?at risk\b|\bvalue of (?:your )?(?:investments?|pension) can (?:go down|fall)\b|\bget back less\b
```

## Severity

**High** for personal_framing, mislabelled_service, out_of_scope and promissory; **high** for a missing
`ts_label`, `nature_and_limits`, `not_specific_statement` or `risk_warning`; **medium** for the rest.

## Outputs

Use `references/output-template.md`. In the required-items table, note which disclosures appear at the point
the suggestion is shown (COBS 9B.6.12G) and which only appear elsewhere in the journey.
