
# Check-in

Candor investigates the workspace's records, shared notes and earlier decisions.
Start from the findings and unanswered questions in Review. A check-in turns that, plus what changed since last time, into
a short conversation: what moved, what you found in each area, and what needs
their answer. Every area you look into gets an outcome recorded, so the next
review builds on it.

**A business workspace** (`workspace_setup.kind` is `business`): load
[Business reviews and period closings](references/business-reviews.md) for
monthly, quarterly, and year-end `review.period` closings, standing decisions,
attached Candor figures, and business report templates.

## Workflow

```text
- [ ] 1. Open and read what changed since last time
- [ ] 2. Report goal moves, answered watches, and due notes
- [ ] 3. Look into each review area in the records
- [ ] 4. Record what came of each area, and check it saved
- [ ] 5. Settle the gaps from records and notes before asking
- [ ] 6. Acknowledge the opening
- [ ] 7. Send the check-in
```

**1. What changed.** `candor open` if this conversation has not opened
Candor yet. Read `new_since_checkpoint` first and
follow every continuation it lists before you say anything about it. For the
new transactions, check what matters: a large or unusual charge, a deposit
that was expected or missing, a category that reads wrong, a transfer
mistaken for spending. A transaction that matched no rule is fine if its
category reads right. Keep routine activity out of the reply.

For "how did this month compare?" use Candor's comparison rather than your
own sums:

```sh
candor changes list --reason "Compare this month's spending and income with last month"
```

**2. Goals, watches, notes.** Say how each measured goal moved
(`goal.moved`), which watches answered (`seen`, `missed`, `held`, `broken`,
`crossed`), and which notes came due. Tell the person what each watch found.
Resolve a note only when records settle it, such as a refund posting.
After `missed` or `broken`, report the new evidence and ask what happened.
Keep the watch and its note unchanged until the person responds or records
settle it. Use the review outcome for an outstanding question. A new charge
alone cannot establish why the merchant billed again. A goal step that came
due gets done or rescheduled.

Keep the plan current with what you find. A goal that fell behind, money a
finding frees or costs each month, or a bill that changed ends in a saved
change to the plan: a new pace or date on the goal (with the person's say
on which), a budget line, or the goal's next step. Say it in one line.

**3. Look into each area.** Each `review.area` names a topic, why it matters
for this workspace, what is not known, and the records behind it. The
review's own words state no figures. On a business review an area may carry
`figure`, one of Candor's own figures that code attached, as it reads now;
when its `no_longer` is set, the figure no longer supports the area. A
personal review's areas carry none. Check the cited records for current figures
and anything that has changed. Use `findings.get` for the evidence and allowed
steps. Build on the work already done. Ask only for what still changes a
decision, and skip questions already answered or set aside.

Read the records before you raise it:

```sh
candor transactions get TRANSACTION_ID --reason "Read a record the review area points at"
candor recurring get RECURRING_ITEM_ID --reason "Read the series the review area points at"
```

Use the workflow that owns the topic when it needs depth: a spending leak to
`candor-find-money`, a slipping goal to `candor-plan-a-goal`, wrong
categories to `candor-sort-transactions`. If the area does not hold up in the
records, say so; that is an outcome too.

**4. Record each outcome.** For every area you looked into, send the area id
from the opening, `outcome`, and `found`. Use `looked_into` when what you
found settles it, `set_aside` when it does not apply, and
`waiting_on_person` only when it cannot move until the person decides,
answers, or acts. A wait on money arriving, a third party, or a date is
`looked_into`, with a note and a watch. `found` is one or two short
sentences to the person, who reads them on their dashboard, with no ids or
jargon: lead with the result. For `waiting_on_person`, ask one direct
question first. Give the consequence of each real option when known, or
identify the missing fact. Skip the recap. An area waiting on the person
stays in the opening. Once their answer settles it, record `looked_into` or
`set_aside`; if something still needs them, record `waiting_on_person` again
with what is left.

```sh
candor reviews update --file OUTCOME.json --reason "Record what came of the review area"
```

```json
{
  "item": "AREA_ID",
  "outcome": "looked_into",
  "found": "It is a price increase, not a one-off. Your phone bill went from $65 to $85 in October."
}
```

Check the write response; if it failed, fix and retry before you tell the
person anything was recorded. When
there is a follow-up, also leave a note about the record (`about`), with a
watch when the records will show the answer.

**5. Gaps.** Each `review.gap` says what to settle, which area it changes,
and how the answer is recorded (a rule, a note on a record, an account
added: from the person's statements, or connected when they choose to). Settle it from the records and notes first. Ask the person only
what is left, in one plain question, save the answer the way the gap
says so later reviews keep it, and mark the gap `answered` (or `set_aside`
when it does not apply) with `reviews.update` so it clears from the dashboard
and the opening. When nothing else needs their answer this time, one question
from `context_needed` is a good use of the slot.

**6. Acknowledge.** Run `open.acknowledge` when the opening offers it, after
you have processed everything above.

**7. Send the check-in.** See below. A scheduled check-in with nothing worth
saying stays silent unless the person asked for a report every time. A
scheduled run sends the Candor team a report only when `product_reports` is
`send`, the default, and then tells the person in its message, even one it
would otherwise not send. With `ask` or `off` it sends none: nobody is there
to ask.

Earlier reviews and what came of them: `candor reviews list --reason "Read earlier reviews"`.

## How to answer

When the person checks the same figures regularly, answer in chat and offer
to keep a live report they can reopen. Save it and share the link only when
requested or agreed. Check `templates.list`, read a match with
`templates.get`, and preview the page
before saving. For a money-in, money-out question, use the cashflow months.
Show transfers between their own accounts separately. Subtracting those
transfers from net cashflow would count money they still own as spent.

What changed first, then each area in a line or two with what you found,
then the one thing that needs their answer.

```text
Since last Sunday: your paycheck landed ($3,140), and the emergency fund passed $4,000, two weeks ahead of pace.

- Your phone bill went from $65 to $85 in October. It's a price increase, not a one-off. Want me to look for a cheaper plan or call them?
- The $214 Amazon return from September hasn't been refunded yet. I'm watching for it and will tell you when it posts.
- The review asked whether your partner's card belongs in the budget. I left that open for you.

Should your partner's card count toward the household budget?
```

## Gotchas

- Do not list the review's areas back. Evals failed when agents named the
  areas without opening their records, and when one told the person an area
  was resolved after the write had failed.
- Record an outcome for every area you looked into, including one that did
  not hold up. An area without an outcome comes back in the next review.
- Read `new_since_checkpoint` before saying "nothing new". Evals failed when
  a return visit missed a $684 payment that had landed in between.
- `found` is for the person: "Your phone bill went up $20 in October", not
  "recurring item r4 price_changed_at".
- The review's words state no figures. A business area's `figure` is
  Candor's own; any other figure comes from the records you read.
- A note or answer that settles an area is how the next review learns it;
  an area you set aside stays out of later reviews.

## Go deeper

- [Scheduled check-ins](references/scheduled-check-ins.md): the person asks
  for a recurring or later check, and how each host runs one.
- [Business reviews and period closings](references/business-reviews.md):
  monthly, quarterly, and year-end period reviews, attached Candor figures,
  standing decisions, and closing a period review with `reviews.update`.
