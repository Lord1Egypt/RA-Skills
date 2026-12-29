# Prices and counters

Most publishers who answer a link pitch with a price are selling, and most of what they sell is not worth the price. The job is to pay a fair one-time amount for a permanent followed link on a page people (or AI answers) actually read, or to get it free, and to pay only for what is live.

Our own numbers, as rates: the median price asked was about $150, counters cut asks by about 39%, and about 15% of paid placements had a problem later, mostly links paid upfront that lost their followed status. Before a price table existed, a model called €800 for a guest post on a 4,600-visit site "fair". The rules below exist because of mistakes like that.

## 1. The walk-away

In this order:

1. **The workspace's price policy** (`get_workspace_profile` → `pricePolicy`). `walkAwayTiers` by the organic visits a month of the exact page the link would sit on; the highest tier the page reaches applies; `maxPerLink` caps it. 0 means never pay.
2. **Without tiers**, BacklinkGPT's fair price table (`fairPriceTiers` in the same read), by the site's organic visits, with these page rules on top:
   - $0 for nofollow, sponsored or ugc links, labeled sponsored slots, banners and ads (unless the policy's `neverPayFor` leaves `sponsored` out, see section 4).
   - $0 for an inflated site (DR 25+, under 2,000 visits, under 0.3 visits per referring domain) or a no-audience site (under 50 visits and 25 keywords).
   - $0 for an insertion or listing on a page the SEO index doesn't see at all (no ranking keyword, no visit) and AI answers don't cite.
   - A page with 1,000+ visits of its own: one tier up. 100+ followed outbound links on the page: x 0.6.
   - Guest post (a new article): x 1.5, judged on the domain. Expiring (12 or 36 months): x 0.4. "At least 24 months" counts as permanent.
3. **Round**: to $5 under $100, to $10 above. In their currency.

Apply the price limit in the parent `SKILL.md` to every move below, including examples.

## 2. Who names the first number

- First touch and last touch: ask theirs ("what would you charge for a spot in "<title>"?").
- Open to paid, no price yet: ask theirs.
- They ask for your budget outright: answer with a number, low, with one factual reason (a permanent normal link, what comparable links cost). Bouncing the question back stalls the deal; the first number frames it.
- Never put a fallback in writing ("if not, #5 also works"). Fallbacks stay internal and come out only after a refusal.

## 3. Judge the quote

For different currencies, use a dated central bank rate from an available web lookup or a user-confirmed rate. Show the source and date privately with the item. If uncertain, ask before quoting. For recurring fees compare one year of fees and propose only a one-time permanent placement or pass. A zero limit always means a free mention or pass. For a positive limit use this table, subject to approval and complete terms.

| Quote relative to the limit | Proposed move |
| --- | --- |
| At least 4 times the limit | Pass |
| Above 110% but below 4 times the limit | Propose 40 to 50% of the quote. If that reaches the limit, counter below the limit or pass |
| Above 100% through 110% | Counter below the limit or pass |
| Above 50% through 100% | Consider accepting or counter below the quote |
| At most 50% | Recommend accepting promptly |

Choose the cheapest eligible option first, starting with a free mention, then an allowed swap, then a paid placement. Seek a lower price from a repeat seller and never exceed the previous comparable deal. Within one negotiation never undercut your own last offer. If that offer exceeds the current limit, stop and ask the user. Concede in shrinking steps only for better terms. If the seller holds firm, accept only within the limit and with approval. Otherwise pass.

## 4. Pages valued for AI citations

Needed before any price, counter or decline on a page whose value is mainly that AI answers cite it. A bare count is not enough.

1. Score the **exact URL** that would hold the entry, not the domain (`list_ai_visibility_citations`, `list_ai_visibility_answers` filtered to its prompts). A seller's other pages, or a sister site of the same network, often carry the citations: check them, and buy the one cited on the brand's gap prompts, not the one pitched first.
2. Per prompt that cites the page: citations, engines, first and last date, and the brand's named share on that prompt over 28 days per engine (engines that answer without web search excluded).
3. Prioritize recent citations on prompts where the brand is weak. Keep every quote within the original page and workspace limits.
4. Position is part of the price: AI answers quote the first entries and the opening line of each entry. Ask for a top-5 spot, or a numbered entry rather than an intro sentence; pay a little more for it when the price difference is small. A bottom slot on a list of 30+ is worth little.
5. Link type: AI reads the entry's text, not its rel. For a page bought for search value, ask for a "permanent followed link". For a page bought only for AI citations, don't name a rel: ask for "a normal entry with a link, like the other entries", and a guaranteed term. Accept a sponsored label only if the policy's `neverPayFor` doesn't list `sponsored`.

Use the citation analysis to prioritize options within the limit. Show the user the prompts, citations, engines, dates and named share. Keep this analysis private.

## 5. The counter that works

For a counter below their number:

1. A thanks line.
2. One or two facts that push the price down, checked today and verifiable by them: the page's weak search numbers, citations that faded ("cited often in October, about once in the last two weeks"), a nofollow or sponsored label. Only facts that lower the price; strong numbers stay out.
3. "So $X is more than it's worth to us right now. We can do $Y one-time for <exact scope>, linking to <target>."
4. Request an invoice after verification. Apply the billing disclosure rule in the parent `SKILL.md` before including any billing fields.
5. A plain walk-away line: "If not, no problem, and thanks anyway."

Other shapes: a cheap short term now with a top-up in writing ("$X for 6 months; if it works, $Y more and it stays permanently"); a numbered list position with "could you confirm the position and the term before we go ahead?" (count the list's entries first).

A seller who changes agreed terms (the invoice says 12 months where permanent was agreed): repricing is fair. Counter, or offer removal as the clean alternative; don't pay the original invoice.

## 6. Money guard: every draft that touches money

Check line by line; any hit, rewrite and check again.

1. Every amount is their quote, our counter, or a number both sides named.
2. No amount per period ("$120/month", "per year", "monatlich") as our offer.
3. No money for what `neverPayFor` lists.
4. No "as agreed" about a price they didn't accept.
5. No date for a payment (today, this week, sofort).
6. No DR, traffic or citation numbers except facts that lower the price in an approved counter.
7. No yes before terms are complete.
8. No claim a payment was made, started or scheduled unless the thread shows it.
9. Billing details only from `get_workspace_profile`; a missing one "follows separately", and the user is asked.
10. For institutions and ask-first competitors: no amount, no "we'd pay", no request for their invoice.
11. "We're open to paid placements" at most once in the replies of a thread, and not again when the pitch already said it.

## 7. Declines

- Our pitch offered paid inclusion and they come back with a price we won't pay: "the paid spots we had budget for this quarter are taken", never "doesn't make sense".
- Standard: "Thanks for the rates and the details. It doesn't match for us right now, so we'll pass for now. If that changes, I'll get back to you."
- On an invisible page, don't re-offer a swap.
- Whether a decline goes out or stays silent is the user's call.

## 8. Risk

Google treats paying for followed links as link spam. Explain the ranking risk at setup or when a price first comes up. The default policy excludes sponsored placements. To avoid the risk, the user can set `maxPerLink` to zero or explicitly allow sponsored placements by removing `sponsored` from `neverPayFor` and requiring `rel="sponsored"` for paid links. Never change the policy yourself.

## Scripts

These show the moves, not the words: write in the sender's voice.

Their quote is $300 and the limit is $140.

```text
Hi Maya,

Thanks, a permanent link works for us. Would $120 one-time work? If so, I can send the snippet for the "Billing" section.

Jane
```

Monthly fee of $80 with a $140 limit. Pass because $960 per year exceeds four times the limit.

```text
Hi Maya,

Thanks for sharing the rates. We'll pass on this listing.

Jane
```

Terms incomplete:

```text
Hi Maya,

$100 sounds fair. Two checks before we go ahead: will the link be a normal followed link, and will it stay up permanently?

Jane
```

German, Sie register:

```text
Hallo Frau Weber,

danke für die Rückmeldung. Für eine dauerhafte, normale Verlinkung in einem bestehenden Artikel zahlen wir üblicherweise rund 110 € einmalig. Passt das für Sie?

Viele Grüße
Jane Doe
```
