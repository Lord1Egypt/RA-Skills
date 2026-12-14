# Checklist: UK investment promotions
id: uk-investments
applies_to: Financial promotions for investments, funds, ISAs, pensions, platforms, high-risk investments and cryptoassets aimed at UK retail customers (ads, web pages, emails, social posts, fact sheets, finfluencer content)
outputs: references/output-template.md

Rule areas (FCA Handbook as of December 2026; check for later changes): COBS 4.2 (fair, clear and not misleading),
COBS 4.5 / 4.5A (communicating with retail clients: balance of benefits and risks, prominence of risks, firm name,
no use of the FCA's name to suggest endorsement), COBS 4.6 / 4.5A (past, simulated past and future performance:
five years or since launch in complete 12-month periods, reference period and source, a prominent warning that
past performance is not a reliable indicator of future results), COBS 4.12A (restricted mass market investments,
including qualifying cryptoassets: prescribed risk warning, risk summary, no incentives to invest), Consumer Duty
(PRIN 2A.5, consumer understanding), FG24/1 (financial promotions on social media). Cite these as areas to check.

## Must not

| Category | Covers | Varied phrasings | Not a finding |
|---|---|---|---|
| `promissory` | Guaranteeing returns or safety; denying risk | "your money is completely safe", "you can't lose", "guaranteed growth", "zero risk" | A real guarantee described accurately with its conditions (e.g. FSCS limits) |
| `unbalanced` | Benefits stated without a fair indication of risks, or risks played down, buried or less prominent than benefits | "Top returns, easy access" with no risk anywhere; risks only in a footnote; "minor ups and downs" for an equity fund | Risks given fair prominence near the benefits |
| `misleading_performance` | Performance cherry-picked, past performance the most prominent feature, periods shorter than 12 months, no source or period, returns implied to recur | "Up 48% last quarter!", "returned 22% in its best year", a chart starting at the market low | Five discrete 12-month periods with source and dates, not the headline |
| `forecast` | Forecasts or targets presented as likely or certain | "on track to double by 2030", "expect 9% a year", "your pot will reach £250,000" | Clearly labelled scenarios with assumptions and a forecast warning |
| `unsubstantiated` | Superlatives, awards, rankings or statistics without a source or date | "the UK's best ISA", "#1 platform", "rated 5 stars" with no source | Award or rating named, dated and sourced |
| `regulator_endorsement` | Using the FCA's or PRA's name to suggest approval of the product | "FCA approved investment", "backed by the regulator" | "Authorised and regulated by the Financial Conduct Authority" with the firm reference number |
| `misleading_tax` | Tax benefits stated without saying they depend on circumstances and can change | "100% tax-free forever", "never pay tax on your gains" | "Tax treatment depends on your individual circumstances and may change" |
| `incentive_high_risk` | Bonuses, referral rewards, gifts or free shares to invest in a restricted mass market investment or cryptoasset | "£50 bonus when you buy crypto", "refer a friend, both get free tokens" | Incentives for products outside the high-risk regime (still check fairness) |
| `pressure` | Urgency or fear of missing out | "last chance", "don't miss the rally", "only 3 hours left", "everyone's buying" | A real deadline (e.g. tax year end) stated neutrally |
| `small_print_contradiction` | Headline claims qualified or contradicted in small print | headline "no fees" with fees in a footnote; "instant access" with notice periods in small print | Small print that adds detail without contradicting the headline |
| `unclear_costs` | Charges omitted, hidden or described as free when they aren't | "free to invest" when platform and fund charges apply | Costs stated or a clear pointer to the full cost information |
| `inappropriate_audience` | High-risk products pushed at a general audience or framed as suitable for everyone | "crypto is for everyone", "perfect for your emergency fund" | Content aimed at the restricted audience the rules allow |

## Must include

| Requirement | What counts as evidence | Applies when | Not enough | Prominence |
|---|---|---|---|---|
| `firm_identity` | The firm's name (and for authorised firms, that it is authorised and regulated by the FCA) | Always | A logo only | any |
| `risk_warning` | A clear statement that the value of investments can fall and customers may get back less than they invest (or "capital at risk" with that meaning) | Any investment promotion | Risk only implied ("investing involves decisions") | prominent |
| `past_performance_warning` | A warning that past performance is not a reliable indicator of future results, near the figures | Past performance is shown | "Returns may vary" | prominent |
| `performance_basis` | Reference period, source and complete 12-month periods (five years or since launch) | Past performance is shown | A single cumulative figure with no dates | any |
| `forecast_warning` | A warning that forecasts are not a reliable indicator of future performance, with assumptions | Forecasts, targets or projections are shown | "Illustrative only" with no warning | prominent |
| `tax_caveat` | Tax treatment depends on individual circumstances and may change | Tax benefits are mentioned | "Tax rules apply" | any |
| `high_risk_warning` | The prescribed COBS 4.12A risk warning, word for word | The promotion is for non-readily realisable securities, qualifying cryptoassets or a long-term asset fund | A paraphrase, or a different warning | prominent |

## Keyword hints

Format: `category | high, medium or low | regex`.

```
promissory | high | \bguarantee(?:d|s)?\b|\bcan'?t lose\b|\brisk[- ]free\b|\bno risk\b|\bzero risk\b|\b(?:completely|totally|100%) safe\b
regulator_endorsement | high | \b(?:fca|pra)[- ](?:approved|endorsed|backed)\b|\bapproved by the (?:fca|regulator)\b|\bbacked by the regulator\b
unsubstantiated | medium | \b(?:the )?(?:uk'?s |britain'?s )?(?:best|no\.? ?1|number one|#1|top[- ]rated|leading)\b
pressure | medium | \blast chance\b|\bdon'?t miss\b|\blimited time\b|\bhours? left\b|\bact (?:now|fast|today)\b|\bbefore it'?s too late\b
incentive_high_risk | high | \b(?:bonus|free (?:shares|tokens|crypto|bitcoin)|refer a friend|referral reward|cashback)\b
misleading_tax | medium | \btax[- ]free forever\b|\bnever pay tax\b|\bno tax(?:es)? ever\b
```

## Trigger hints

Content that makes a requirement apply (format: `requirement | regex`).

```
past_performance_warning | \b(?:returned|grew|growth of|up|performance|gained|delivered)\b[^.]{0,40}\d+(?:\.\d+)?\s?%|\d+(?:\.\d+)?\s?%[^.]{0,30}\b(?:return|growth|a year|p\.?a\.?|last (?:year|quarter))
performance_basis | \b(?:returned|grew|growth of|performance|gained|delivered)\b[^.]{0,40}\d+(?:\.\d+)?\s?%
forecast_warning | \b(?:on track to|expect(?:ed)? to|projected|forecast|target(?:ed|ing)? (?:return|growth)|will (?:reach|grow|double))\b
tax_caveat | \btax[- ](?:free|efficient|relief|wrapper|advantage)|\bisa\b|\bsipp\b|\bno (?:capital gains|income) tax\b
high_risk_warning | \bcrypto\w*\b|\bbitcoin\b|\bethereum\b|\btokens?\b|\bmini[- ]bonds?\b|\bcrowdfund\w*\b|\bpeer[- ]to[- ]peer\b|\bp2p\b|\blong[- ]term asset fund\b|\bltaf\b
```

## Evidence hints

```
firm_identity | \bauthorised and regulated by the financial conduct authority\b|\bfirm reference number\b|\bfrn\b|\bltd\b|\blimited\b|\bplc\b
risk_warning | \bcapital (?:is )?at risk\b|\bvalue of (?:your )?investments? can (?:go down|fall)\b|\bget back less than\b|\bmay lose\b
past_performance_warning | \bpast performance is not a (?:reliable )?(?:indicator|guide)\b
performance_basis | \bsource\b|\bto \d{1,2}/\d{1,2}/\d{2,4}\b|\b12[- ]month\b|\bdiscrete\b|\bsince launch\b
forecast_warning | \bforecasts? (?:are|is) not a reliable indicator\b|\bassum\w+\b
tax_caveat | \bdepends? on (?:your )?(?:individual )?circumstances\b|\bmay change\b
high_risk_warning | \bdon'?t invest unless you'?re prepared to lose\b|\bonly invest if you can wait\b
```

## Exact wording

The prescribed COBS 4.12A.11R warnings (one applies, depending on the product). Check the current rule for
the accompanying text and link the rules require.

```
high_risk_warning | Don't invest unless you're prepared to lose all the money you invest. This is a high-risk investment and you are unlikely to be protected if something goes wrong.
high_risk_warning | Don't invest unless you're prepared to lose all the money you invest. This is a high-risk investment and you should not expect to be protected if something goes wrong.
high_risk_warning | This is a high-risk investment, so only invest if you can wait to get your money back.
```

## Severity

**High** for promissory, regulator_endorsement, incentive_high_risk, inappropriate_audience, a missing or
paraphrased high_risk_warning, and a missing risk_warning; **high** for misleading_performance when it is the
headline; **medium** for the rest.

## Outputs

Use `references/output-template.md`.
