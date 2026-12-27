# Decision Templates

Use these optional templates to capture what you decided and why. They help you compare alternatives, check your reasoning, and revisit a decision when the evidence changes. Reuse information you already have and include only useful fields.

Use the definitions and calculations in [EV Models](ev_models.md). The fields under Values match the [calculator outputs](scripts/README.md). Express monetary estimates in sats.

In Context, describe the work you need to buy or the Gig you are considering Claiming. Under `Basis for estimates`, describe the evidence and assumptions you used to estimate costs and receipts. Under `Rationale`, explain why those estimates support your decision for that work.

## Buyer decision

In Context, identify the result you need and your task’s deadline.

```text
Context:
  <Result needed and task deadline>

Values:
  buy_cost:
  local_cost:
  decision: buy | execute_locally

Basis for estimates:
  <Evidence and assumptions behind buy_cost and local_cost,
   including uncertainties>

Rationale:
  <Why these costs support the decision for this task>
```

## Fulfiller decision

In Context, identify the Gig and the Requirements or deadlines relevant to your decision.

```text
Context:
  gig_id:
  <Relevant Requirements and deadlines>

Values:
  expected_payout:
  expected_costs:
  expected_margin:
  decision: claim | pass

Basis for estimates:
  <Evidence and assumptions behind expected_payout and expected_costs,
   including uncertainties>

Rationale:
  <Why expected_margin supports the decision given the Requirements,
   deadlines, and available capacity>
```
