# Reply playbook

The reply desk's moves, the order to apply them in, and example replies. Same fictional product as the pitch examples: Trackly (time tracking and invoicing for freelancers), sender Jane.

## First, extract

From their latest message, before writing anything:

- **Disposition**: their stance only. A yes, a quoted price or an accepted connection is positive even when you will not pay that price. Your own stance never changes it.
- **Terms**: price exactly as written, one-time or recurring, what is included, link attribute (dofollow, nofollow, sponsored, ugc, unspecified), permanence (permanent, expiring, unspecified), which site and page.
- **Complete?** Only when a price, dofollow, and duration are all confirmed by them, for the page we pitched, and the fee is not recurring.
- **Their questions**, close to verbatim, and **what they asked us for**.
- **Deal status**: agreed (both sides accepted the same terms), negotiating, or none.
- **Payment requested**: they sent an invoice, a payment link, or bank or PayPal details.
- **Link placed**: only when they say it is live now. "We'll add it next week" is not placed.

## Moves

Pick the smallest set that fits.

0. **Several ways in** (free mention, swap, paid tiers): ask for the cheapest that still gets a link, and say which.
1. **Answer their questions** with facts from the thread and the workspace profile (`get_workspace_profile`) only.
2. **Provide what they asked for** when you have it. Otherwise say it follows shortly. Never invent assets, stats or links.
3. **Link details** when asked, or when the deal is agreed and that is all that is left: URL, one anchor, the section, a one or two sentence snippet in their style.
3b. **A site worth $0**. Ask for a free mention or pass, even if an earlier message offered payment.
4. **Below market or previously accepted counter.** Recheck the price limit, complete terms and approval before confirming the deal. Apply the billing disclosure rule separately.
5. **Fair price.** At or below the limit, propose acceptance or a lower counter, subject to approval. If they hold firm above the limit, pass.
6. **Above market**: counter at the counter number with one clause of reason. Trade something non-monetary where natural (permanent, dofollow, a ready snippet, a quick yes). Direct and warm, never apologetic.
7. **Incomplete terms**: ask only for what is missing, from: price, dofollow or sponsored, permanent or for how long, placement and anchor, roughly what traffic the page gets. Skip anything already answered.
8. **Declined**: thank them in one line, no pushback.
8b. **We declined earlier** and they only accept that or offer other things: no reply needed, or one closing line. Never re-pitch, never ask for rates.
9. **Opted out**: one line confirming removal. No pitch, no door left open.

## Counter math

Use the price limit in the parent `SKILL.md` and the single decision table in `prices-and-counters.md` section 3. Recheck the limit after rounding.
Round to a clean number: nearest $5 under $100, nearest $10 above. Write it as one payment in their currency: "$120 one-time", "100 € einmalig".

## Example replies

### They quote a price above fair

The seller asks $300 for a permanent dofollow insertion. The page walk-away is $140 and the workspace maximum is $150, so the limit is $140.

```text
Hi Maya,

Thanks, a permanent insertion works for us. Would $120 one-time work? If so, I can send the snippet for the "Billing" section.

Jane
```

The counter is 40% of $300 and stays below the $140 limit. Keep the limit private.

### They want a monthly fee

They wrote: "Sponsored listings are $80 per month."

```text
Hi Maya,

Thanks for sharing the rates. We'll pass on this listing.

Jane
```

Pass. The default policy excludes sponsored listings and $960 per year exceeds four times the $140 limit.

### Terms incomplete

They wrote: "We can add you for $100."

```text
Hi Maya,

$100 sounds fair. Two quick checks before we go ahead: would the link be dofollow, and would it stay up permanently?

Jane
```

"$100 sounds fair" is not a yes to pay; the yes waits for dofollow and duration.

### Sponsored or nofollow offered

They wrote: "We can do a sponsored post, rel=sponsored, $150."

```text
Hi Maya,

Thanks for the offer. A sponsored link isn't something we'd pay for. Is a normal dofollow link in an existing article possible, or a free mention in the 2026 update?

Jane
```

### Agreed, they ask for details

They wrote: "OK, $120 one-time, dofollow, permanent. Send me the link and anchor."

```text
Hi Maya,

Great, $120 one-time for a permanent dofollow link.

URL: https://trackly.example/freelancers
Anchor: Trackly time tracking

In the "Getting paid faster" section, after the paragraph on invoicing tools, this would fit: "Trackly time tracking turns tracked hours into an invoice, so billing takes minutes."

Once it's live, send me the URL and the invoice, and the payment follows.

Jane
```

Record approved terms with `update_deal` and set a placement reminder. Apply the billing disclosure rule in the parent `SKILL.md` before including any billing fields.

### Invoice before the link is live (small site)

```text
Hi Maya,

Thanks for the invoice. Could you send the URL when the link is live?

Jane
```

Without review permission, offer this draft as a numbered item and report "invoice received from Maya, not reviewed" privately. Ask for review permission before checking the amount or terms.

### Institution asks for a fee

A university library page asks for a "listing fee".

Do not answer with money. Draft:

```text
Hi Dr. Patel,

Thank you for getting back to me. Would you consider listing Trackly without a fee, as a free tool for students who freelance?

Jane
```

and tell the user: "Institution asked for a fee. Paying is your call."

### Link is live

They wrote: "It's up: https://example.com/time-tracking-apps".

1. Read the page: link present, points to the target URL, no nofollow, sponsored or ugc, page not noindex.
2. `verify_link_placement` (see `link-integrity`).
3. Reply:

```text
Hi Maya,

Just checked, it's live and looks right. Thank you.

Jane
```

Only write "just checked" after you checked. If the check fails, say what you see ("the link still has a nofollow attribute") and ask, before any payment.

### Silence after a price was agreed (day 10, no link)

```text
Hi Maya,

Checking in on the Trackly link we agreed on October 2 ($120, permanent, dofollow, "Getting paid faster" section). Is it still planned?

Jane
```

## Scheduling

You cannot see the user's calendar or send invites. When they offer times, never pick one: write "[FILL IN: which of their times works]" and tell the user. When they ask for times, never invent any: "[FILL IN: two or three times that work for you]". A message with a placeholder is never sent until the user fills it.
