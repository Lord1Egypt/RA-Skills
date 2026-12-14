# Proposal outline, ledger format and close email

Source of the method: Corey Ganim
([@coreyganim](https://x.com/coreyganim/status/2128936375198310503)). The
dollar amounts, the 30% rate, the 7-day credit window and the 3 workshops are
from his deal. They are defaults to change, not rules.

## 1. Ledger format (`ledger.json`)

Feed it to `python3 scripts/roi_pack.py check ledger.json`. A full worked file
is `references/example-ledger.json` (illustrative, not a real client).

| Field | Meaning |
| --- | --- |
| `client` | Client name for the summary heading |
| `year1_factor` | Share of the annual ROI that lands in year 1. Default `1.0`. Use less when the build ramps slowly, and say so |
| `pains[].id`, `pain` | A short id and one line on the pain |
| `pains[].bucket` | `make_money`, `improve_quality` or `save_time` |
| `pains[].annual_value` | Dollars a year, above 0 |
| `pains[].basis` | `client_stated` (they gave the number), `derived` (you computed it from their inputs), `assumption` (you guessed) |
| `pains[].quote`, `speaker` | The client's words and who said them. Required for `client_stated` and `derived` |
| `pains[].formula` | Required for `derived`: the arithmetic and each input |
| `pains[].note` | Required for `assumption`: what is guessed |
| `unquantified` | Benefits you could not put a number on. `[]` if none |
| `features[]` | `name`, `pain_ids`, `days_to_roi`, `done_when` |

Which bucket? Money in: more deals won, more repeat orders, higher prices.
Quality: fewer errors, re-work, refunds. Time: hours the team gets back, at a
rate the client confirmed. When a pain fits two buckets, pick the one the
client talked about.

## 2. Proposal sections, in order

1. **The return.** Headline annual ROI and the bucket table (from `summary`).
   Say the share in "make money". Lead with this.
2. **Where each figure comes from.** One line per pain: the number, the client
   quote beside it, the speaker. Derived figures show the formula.
3. **What we did not quantify.** From `unquantified`, plainly. Assumptions
   listed apart and not counted.
4. **Price.** The implementation price, the rate, and the arithmetic ("30% of
   $X year-1 return"). Fees credited from a paid assessment are shown as a line
   with the date the credit expires.
5. **What gets built.** One block per feature: the pain it fixes with the dollar
   figure and quote beside it, and a `Done when:` line.
6. **Build order.** Fastest return first, with days to first return.
7. **Training.** Workshops with the core team so nobody is left guessing how to
   use the systems (Corey: three 60-minute sessions).
8. **Next step.** Sign, and the invoice and onboarding plan arrive together.
   Terms and legal wording come from the consultant's own contract.

Keep the numbers on screen during the call and use them to answer objections.

## 3. Paid assessment (when there is no discovery yet)

- Fixed fee, sold before the big proposal. State the credit: "$X comes off the
  build if you sign within N days". Pick N and the amount yourself.
- Interview the owner first. Write the team's questions afterwards, using the
  owner's own words, so the answers connect to what the owner cares about.
- Log every quote with the speaker's name as you go. They become the ledger.

## 4. Close email (draft for the consultant to send)

```
Subject: [Client] build: invoice and onboarding plan

Hi [Name],

Great speaking today. Everything you need to start is below.

1. Invoice: [one-click payment link]. [Amount, what it covers.]
2. Onboarding plan: [first three steps with dates, who does each].
3. Contract: it is coming in a separate e-signature email today.

First build: [feature fastest to return], due [date], done when [test].

[Name]
```

Close checklist, all drafts for the consultant to act on:

- [ ] Invoice link tested, amount matches the proposal price less any credit
- [ ] Onboarding plan has dates and an owner for each step
- [ ] Contract is ready to send for e-signature the same day as the verbal yes
- [ ] Workshop dates proposed
- [ ] The consultant, not this skill, sends the email, the invoice and the contract
