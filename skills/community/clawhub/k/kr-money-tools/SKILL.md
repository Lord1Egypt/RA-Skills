---
name: kr-money-tools
description: Korean tax and money calculators (2026-2027 rules) — monthly rent tax credit, side-job 3.3% withholding and May comprehensive income tax, extra health insurance premium, dividend and capital gains tax, salary net pay and 4 insurances, severance pay and retirement income tax, unemployment benefit, mortgage DSR and acquisition tax, jeonse vs monthly rent break-even, online-store seller margin and VAT, auction safety margin. Use when the user asks about Korean taxes, Korean salary take-home, severance, unemployment benefits, DSR, jeonse, or Korean online-store margin.
version: 1.0.0
license: MIT-0
metadata:
  openclaw:
    emoji: "🇰🇷"
    homepage: https://heebumk-spec.github.io/kr-money-tools/
---

# KR Money Tools — Korean tax & money calculators

Helps an OpenClaw agent answer Korean personal-finance questions with the same rules as the free AI Rich Lab calculator suite (11 web calculators, no sign-up, client-side only). The calculators live at https://heebumk-spec.github.io/kr-money-tools/ — each has its own page listed in `references/calculators.md`, together with its inputs and what it returns.

## When to use this skill

Use when the user asks in Korean or English about:

- 월세 세액공제 / monthly rent tax credit (year-end tax settlement)
- N잡 3.3% 원천징수, 5월 종합소득세, 부업 건강보험료 (side-job withholding, comprehensive income tax, extra health insurance premium)
- 배당 실수령·금융소득종합과세·해외주식 양도세 (dividend net pay, financial income aggregate taxation, foreign-stock capital gains tax)
- 스마트스토어·쿠팡 셀러 마진·부가세 (market seller margin, VAT)
- 2027 연봉 실수령액·4대보험 (salary take-home pay, four insurances)
- 퇴직금·퇴직소득세 (severance pay, retirement income tax)
- 실업급여 수급액·기간 (unemployment benefit amount and duration)
- 주담대 DSR·취득세 (mortgage DSR, acquisition tax)
- 전세 vs 월세 손익분기 (jeonse vs monthly rent break-even)
- 경매·공매 안전마진 (auction safety margin)

Do NOT use for non-Korean tax questions or for legal/tax filing advice beyond an estimate. The calculators are educational simulations, not tax advice — always end with the disclaimer below.

## How to answer

1. **Identify the calculator** from the user's question using the table in `references/calculators.md`.
2. **Collect the inputs** the calculator needs (each page lists its inputs; the main ones are in `references/calculators.md`). Ask only for what is missing. Use 만원 units for Korean amounts when the user speaks in 만원 (e.g. 4,000만 = 40,000,000원).
3. **Give the estimate** using the rules and rates in `references/rates.md`, and show the calculation steps in a small table so the user can check each line.
4. **Link the calculator page** so the user can confirm interactively (it runs entirely in the browser, no data leaves the device):
   `https://heebumk-spec.github.io/kr-money-tools/<page>.html`
5. **State assumptions** (tax year, rates used, what was not included) and close with the disclaimer.

If the user gives only a partial picture, make sensible, explicitly labelled assumptions (for example "assume 2026 rates, 12 months of rent, no dependents") instead of blocking on questions.

## Reference files

- `references/calculators.md` — all 11 calculators: page URL, inputs, outputs, and which question each one answers.
- `references/rates.md` — the rates and rules the calculators apply (2026-2027), with the official source named on the site.

## Rules and cautions

- The site's figures are based on published Korean tax law and announced rates as of 1 December 2026. Rates change — say which year the answer uses.
- Flag anything that is a **proposal, not law** (for example the 2027 rent-credit limit increase to 14 million won was a committee-passed bill, not yet enacted at the time the site was written).
- Never invent figures for the user's income, rent, or family; ask or label the assumption.
- Do not present an estimate as a filing; tell the user to confirm on Hometax (홈택스) or with a tax accountant for anything they will actually file.
- Keep personal data local: the web calculators compute in the browser only.

## Disclaimer (include at the end of an answer)

> This is an educational estimate based on published Korean tax rules, not tax or financial advice. Actual amounts can differ by income year, dependents, deductions and caps — confirm on Hometax or with a tax advisor before filing.
