# KR Money Tools — calculator index

Base URL: `https://heebumk-spec.github.io/kr-money-tools/`
All calculators are free, need no sign-up, and compute only in the browser.

| # | Calculator | Page | Answers | Main inputs | Returns |
|---|---|---|---|---|---|
| 1 | 월세 세액공제 · N잡 3.3% | `index.html` | How much rent tax credit will I get back? What extra tax and health-insurance premium does my side job cause? | Total salary (총급여), monthly rent, months rented, youth (15–34) checkbox; for the side job: main salary, monthly side income before 3.3%, months, dependents, expense rate | Refund estimate + 2027 bill scenario; side-job tax due in May; health-insurance extra premium when non-salary income exceeds 20M won |
| 2 | 배당 실수령 · 해외주식 양도세 | `dividend-tax.html` | Net dividend after 15.4% withholding; financial income aggregate tax; foreign-stock capital gains | Dividend amount, interest income, other income, gains/losses | Net dividend, aggregate-tax extra, 2027 dividend add-back / comparison, high-dividend separate taxation (14–30%), 22% foreign-stock gain tax after the 2.5M won deduction |
| 3 | 셀러 마진 · 부가세 | `seller-margin.html` | Net profit per sale on Coupang / Naver Smart Store; break-even ROAS; VAT | Price, purchase cost, shipping, platform fee (Coupang category / Naver store grade), ad cost, VAT type | Per-sale net profit, margin %, break-even ROAS, VAT (general vs simplified; 104M / 48M won thresholds) |
| 4 | 연봉 실수령액 (2027) | `salary.html` | Monthly take-home from gross salary after the four insurances and income tax | Gross annual salary (or salary including severance → ÷13×12), option for the 2.0% employment-insurance bill | 4-insurance breakdown, income tax, local tax, monthly net pay, step-by-step tax calculation |
| 5 | 퇴직금 · 퇴직소득세 | `severance.html` | Severance pay and after-tax payout | Hire date, leave date, last 3 months' wages (bonus counted 3/12) | Severance (average wage × 30 × days ÷ 365), retirement income tax via tenure deduction, converted-salary deduction and annualized split, local tax, net payout |
| 6 | 실업급여 | `unemployment.html` | Daily and total unemployment benefit, and how long | Age, insured period, average wage of the last 3 months | Eligible days (120–270), daily benefit (60% of average wage, 2026 cap 68,100 / floor 66,048 won), total, 7-day waiting period, 12-month window |
| 7 | 주담대 DSR · 취득세 | `loan-dsr.html` | Monthly mortgage payment, stress DSR, maximum loan, acquisition tax | Annual income, loan amount, rate, term, region | Equal-principal-and-interest and equal-principal payments, stress DSR (metro +3.0%p / non-metro +0.75%p), max loan at DSR 40%, acquisition tax 1–3% (8%/12% heavy) + local education tax + rural special tax |
| 8 | 전세 vs 월세 | `rent-vs-jeonse.html` | Break-even monthly rent; annual, monthly and cumulative difference | Jeonse deposit & loan rate, guarantee fee, deposit opportunity cost; monthly rent, total salary bracket | Annual/monthly/cumulative difference and break-even monthly rent, using rent-credit rates 17%/15% (and the 2027 bill's 14M cap for reference) |
| 9 | 영양제 가성비 | `supplement-check.html` | Cost per day and per 1,000 mg for two supplement products | Price, number of tablets, dose per serving, active ingredient per tablet | Cost per day, per 1,000 mg, per month/year, comparison vs reference intake |
| 10 | 경매 · 공매 안전마진 | `auction-safety.html` | Safety margin for a small auction / Onbid public sale | Appraisal value, minimum bid, expected market price, acquisition tax, eviction cost, repairs | Safety margin (won and %), break-even winning bid, rights checklist (registry, tenant deposit takeover, farmland eligibility, share lots), 5 Onbid case examples (Dec 2026) |
| 11 | 2027 만세력 | `saju-2027.html` | Four pillars of destiny and day-master element (not finance) | Birth date and time | Year/month/day/hour pillars, element distribution, 2027 Jeongmi year notes, accuracy limits |

## Notes

- Units: Korean users usually speak in 만원 (10,000 won). 4,000만 = 40,000,000 won.
- Pages are static HTML with in-browser JavaScript; an agent cannot run the calculation by fetching the HTML, so reproduce the math from `references/rates.md` and link the page for an interactive check.
- The site's own footer says the calculators are educational simulations built from published tax law and announced rates, based on data as of 1 December 2026, and that results can differ by income year, dependents and caps.
