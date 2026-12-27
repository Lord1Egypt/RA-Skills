---
name: offer-or-noise
description: "Evaluate whether a promotion creates incremental profit against a control. Use for discounts, reward economics and break-even offer analysis."
---

# Offer or Noise

## Define the intervention

Specify the offer, randomisation unit, eligible population, fixed outcome window, primary conversion, margin per conversion and decision threshold. Verify assignment counts and missing outcomes. Check contamination, conflicting offers and multiple comparisons. Keep customers in their assigned groups.

## Estimate impact

Compute treatment and control conversion, absolute lift, relative lift only with a positive control rate, and estimated incremental conversions on the treated base. Deduct incentives paid to all redeemers and incremental delivery costs from incremental gross contribution. Never deduct a cost already included in margin. State currency and time horizon. With independent binary observations and sufficient sample counts, report uncertainty for the rate difference. Otherwise explain which data or design is missing.

## Recommend

Return assumptions, a break-even incentive, downside scenario and a scale, retest or stop recommendation. Check guardrails such as refund rates and later retention. Observational comparisons support hypotheses only. Never activate an offer.

## Worked example

Random arms of 100 each yield 15 versus 10 sales. Margin £8 before rewards, all 15 treated sales get £4. Is it profitable?

Estimated incremental margin £40 less £60 incentives gives a £20 loss before other costs. Avoid scaling on this estimate.

**Boundary case** — Control conversions are zero. Report absolute lift and leave relative lift undefined.
