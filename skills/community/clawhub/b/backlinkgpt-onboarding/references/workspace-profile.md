# Workspace profile

The workspace profile is the routine's standing instructions, stored in BacklinkGPT so every run on every platform reads the same thing: `get_workspace_profile` at the start of each run, `update_workspace_profile` (admins and owners) when the user changes something. Keep it short; it is read every run.

## Inputs to collect as needed

Infer what the site and existing profile establish. Propose the missing defaults together. This is a lookup list, not an interview. Ask for the exact sender identity before sending. Defer billing until an invoice is due.

1. **Who signs, and how?** The sender's name and their sign-off exactly as they write it. Translate a title literally in other languages, never invent one.
2. **Voice.** Start with plain, concise language. If the user wants closer matching, offer to use examples they provide (for tone only, never copied). Learn from edits to the first draft.
3. **Facts we may state.** Every first-person claim in outreach must come from this list: real numbers with what they measure and when ("4,000 paying freelancers, September"), customers the user allows naming, what the product does not do.
4. **Language register.** Per language: German cold email usually "Sie" until the other side writes "du"; French "vous". Switch only when they do.
5. **The first-pitch offer.** May first emails offer a link swap, and may they say the user is open to a paid inclusion? Save both answers. Recommend yes to both, with no price named. An offer agrees to nothing.
6. **Money.** The most they pay for one link (0 means never), and whether to ask the publisher's price before naming one (recommended: yes). The walk-away ladder by page traffic (below). What they never pay for.
7. **Limits.** Start with up to three drafts per working day, no automatic sends, spend budget per run and per week for metered tools.
8. **What always needs their yes.** Default: any price, any payment, agreeing a swap, universities, schools, hospitals, government bodies and charities, ask-first competitors, anything legal or angry, anything outside the profile.
9. **What they approve once.** Save only an explicit ongoing instruction with a clear scope and limits. A one-time yes or "just do it" is not standing approval.
10. **Billing details** for invoices: company, address, VAT id, invoice email, PayPal if used.

## What goes where

| Answer | Field |
| --- | --- |
| What the business is, in a sentence or two | `brief.summary` |
| Who it serves | `brief.audience` |
| Facts we may state | `brief.proofPoints` (up to 20, each with its meaning) |
| Voice habits, register per language, sign-off | `brief.voice` |
| Sender name, never-say list, limits, spend budget, the first-pitch offer (swap yes or no, open to paid yes or no), where the report goes | `brief.notes` |
| Explicit ongoing instructions with scope and limits | `standingApprovals.add: [{ text, scope }]` |
| Money rules | `pricePolicy` |
| The most the workspace pays for one link, as a band (`free_only`, `up_to_100`, `100_to_300`, `over_300`) | `linkBudget` |
| The workspace's name and website | `workspace` |
| Invoice details | `billing` |

## Price policy

`walkAwayTiers` is a ladder by the organic visits a month of the exact page the link would sit on (not the domain): the highest tier the page reaches applies, and `maxPerLink` caps every tier. The walk-away is the most you accept, never the opening offer. A shape that works, with T as the user's base amount:

| `minPageVisits` | `maxPrice` |
| --- | --- |
| 0 (a page AI answers cite, or a page with a few visits) | T |
| 50 | 2 x T |
| 200 | 3 x T |
| 1,000 | 4 x T |

`get_workspace_profile` also returns `fairPriceTiers`, BacklinkGPT's own table of what a link is worth by site traffic: when the user sets no tiers, that table is the walk-away. Recommended `neverPayFor`: `nofollow`, `sponsored`, `ugc`, `rented`, `expiring` (drop `sponsored` only if the user wants to buy AI-cited placements that are labeled sponsored: see `replies-and-deals`).

## Standing approvals

Each is one sentence in the user's words, plus a scope. Good ones are narrow and checkable. The set for "Run it, ask me about money" is in `run-mode.md`. Others:

- `outreach`: "New first pitches that pass every check go out without asking, up to the daily limit."
- `outreach`: "Follow-up bumps and last touches on our own sequences go out without asking."
- `outreach`: "In our chats, send first pitches that pass every check from my own Gmail without asking, up to three a day." Approvals that don't name the user's own mailbox cover connected senders only, and this one never applies to a scheduled run. Before saving it, tell the user that each recipient is saved as a contact in their BacklinkGPT workspace, and that the subject and full text of sent emails and replies are logged there.
- `replies`: "Answer link-detail requests (URL, anchor, snippet) on agreed deals without asking."
- `deals`: "Accept a quote within the lower of the page walk-away and workspace maximum for a visible page."
- `deals`: "Review invoices for all unpaid link deals in the daily routine."
- `deals` (separate opt-in): "Record verified invoices on those unpaid link deals after authorized review."
- `swaps`: "Swaps from a section of a blog guide are fine; never from product or course pages."

A standing approval never covers paying money (paying is always the user's own action), sharing billing details, a commitment above the price limit, or anything the brief says needs a yes. Read them back to the user after writing them.

## Snippets

`set_snippet` for text reused across messages that changes over time. Typical:

- `stats_line`: "<brand> gets about <N> visits a month (<source>, last 30 days)." Refresh it monthly; every waiting message picks the new text up at send time.
- `sign_off`: the exact sign-off, when the user uses several senders.

Show the text before setting it. A placeholder that names no snippet is refused when queued.

## Updating it later

When the user edits a draft, compare the two versions: a deletion is a candidate for the never-say list, an insertion for the voice notes, and "always do X" for a standing approval. Propose the change and write it after their yes.
