# Change Control

## Three-category sorting

After signature, sort every client request before any work
starts. The sort is the control. A request that is never
sorted becomes free work by default.

1. Revision. Inside the original scope, inside the cap (two
   rounds per deliverable, one consolidated written list per
   round). Included in the fee. Example: "Move the headline
   up, darken the button, swap the photo" inside round one.
2. Error correction. A defect in delivered work. Not a
   revision, no charge, never counted against the cap.
   Example: a broken link, a wrong date, a form that does
   not submit. If the client calls a defect a revision, or
   a revision a defect, the category follows the facts, not
   the label.
3. Change Order. Expands scope. Written request, written
   estimate within two business days, written approval, then
   work. The estimate states fee impact and timeline impact.
   Example: "Add a booking calendar we never discussed."
   Regenerating AI output with materially different prompts,
   instructions, or source content is a Change Request, not
   a revision (see the AI-output module).

Refusals that protect the freelancer: the skill refuses to
start Change Order work before written approval. It refuses
to absorb a scope expansion into a revision round. It states
the category and the reason in one line, without apology
and without argument.

## Change log

One log per client, in the client log file and mirrored in
the SOW file. Columns: date, request (quoted or
paraphrased with the source noted), category, estimate, fee
impact, timeline impact, approval status, version produced.
The SOW version number moves on every approved change:
v1.0, v1.1, v1.2. A signed SOW is never edited in place.
An approved change produces a new version file. The old
version stays, marked superseded, never deleted.

Change Order document: use `templates/change-order.md`. It
states the original scope line it changes, the new scope,
the fee delta with math from the rates file, the timeline
delta, and the approval signature line. No approval, no
work. No exceptions for "quick" changes: quick changes are
how scope creep starts.

## Revision policy enforcement

Two rounds per deliverable. One consolidated written list
per round, gathered by the client from all stakeholders.
Overflow rounds are priced at the hourly rate in the rates
file, on written approval, stated before the round starts.
The skill tracks rounds per deliverable in the client log:
deliverable, round number, date received, date returned.
When round two closes, the deliverable moves to acceptance
tracking. A third round without a Change Order or a priced
overflow agreement is refused with the category and reason
stated.

## Client dependency shift

Input dates are named in the SOW: assets due, feedback due,
access due. If the client delays an input by more than five
business days, the delivery date shifts by the same span.
Worked example: assets due Monday 5 May, received Monday
12 May (five business days late, counting Tuesday 6 May to
Monday 12 May as five business days, excluding weekends).
Delivery shifts five business days. The skill recalculates
and states the new date in writing to the client, and logs
both dates. The shift is a fact of the schedule, not a
penalty, and it is stated that way.

## Deemed acceptance tracking

Delivery dates are logged on delivery. Ten business days
later, with no written notice of specific defects, the
deliverable is deemed accepted. The skill flags the date in
the weekly review and prompts the final invoice step. A
defect notice must name specific defects; "we are still
reviewing" is not a defect notice and does not stop the
clock. If defects are named, the clock stops for those
items only, and error correction applies.

## Version and status markers

- `STATUS: DRAFT` on every working document.
- `STATUS: SENT` when you send it by hand. The skill never
  sets this itself; you record it.
- `STATUS: SIGNED` when the client signs. From this marker
  on, the file locks: no edits, new versions only, through
  the change-order flow. The hook enforces the lock where
  hooks run.
- `STATUS: SUPERSEDED` on old versions, with a pointer to
  the version that replaced them.

## Sources

- Aixhdd scope creep guide: https://aixhdd.com/how-to-write-a-scope-of-work-that-prevents-scope-creep/
- Armiqo agency SOW template: https://armiqo.com/blog/statement-of-work-template-agencies/
- FreelanceSpark SOW template: https://freelancespark.com/freelance-statement-of-work-template/
- Pact contract template (Change Order wording): https://www.usepact.org/blog/post/freelancer-contract-template
