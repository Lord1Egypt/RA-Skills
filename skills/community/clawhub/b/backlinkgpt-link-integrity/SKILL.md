---
name: link-integrity
description: Use when the user asks BacklinkGPT to verify, record or re-check a won link, when a publisher in a BacklinkGPT conversation says the link is live, before verify_link_placement or any payment for a placement, or for the weekly sweep of a BacklinkGPT routine. General link or website checks that do not involve BacklinkGPT do not qualify. Reads the exact page for a followed link to the target, records with verify_link_placement or create_backlink, re-checks with check_backlink, reads monitoring with list_backlinks, and reports links that were lost, removed or turned nofollow with what was paid for them.
metadata:
  version: "1.1.4"
  updated: "2026-12-28"
---

# Link integrity

A link counts when a person or a crawler can follow it: on the agreed page, pointing at the target, without nofollow, ugc or sponsored (unless a sponsored label was the agreed term), on a page that is indexable. A promise is not a link, a profile page is not a link, and a "Visit website" button is not a link.

## Verify before recording or paying

When a publisher says the link is live, or a placement reminder comes due:

1. Fetch the exact page (your own fetch with a browser user agent, or `read_page`, metered). Find every `<a href>` pointing at the user's site, with its `rel`. `noopener` and `noreferrer` are fine; `nofollow`, `ugc` and `sponsored` are not (unless agreed).
2. Check: the href is the agreed target URL; the page is not noindex; the page did not redirect to a different article (a redirect to another article counts as removed); the entry sits where agreed (count the headings for a list position).
3. Blocked (403, a bot challenge, very little text on a page that should be long): that is "couldn't check", never "missing". Try another way to read it; never click through a challenge. If nothing works, say so and ask the publisher for a screenshot.
4. Then record: `verify_link_placement` on the conversation (`valueExchangeTypeName`: earned, payment, guest_post_fee, link_swap, guest_post_swap, product_trial, affiliate, other; the price paid if any; `placementUrl` when the link sits on another page than the one pitched). It checks the placement again; a link it finds nofollow or on a noindex page is tracked as a mention and the deal stays open. A link won outside a tracked thread: `create_backlink` with the contact, so later outreach sees the relationship.
5. Reply with one line of thanks, and only write "just checked" after you did.

Only after this is an invoice for the link ready to pay (`replies-and-deals`).

## Weekly sweep (Mondays)

1. `list_backlinks` with `view: "won"`: every won link and its daily live status (live, rechecking, lost, unreachable). `view: "lost"` for the lost ones.
2. Group links won in the last week, paid links and links not checked in 30 days. Use `batch_check_backlinks` with up to 100 distinct `ids` from the ledger. Match results by `index`. Use `check_backlink` for one link. The batch reads each page once without rendering JavaScript. Recheck every `missing` result with `check_backlink` before reporting a removal or drafting a restore request. If the recheck is outside budget or inconclusive, leave the link unverified and take no action. Record the start time before sending a batch. If it times out, do not retry automatically. Wait at least a minute, then use `list_backlinks` to skip links with `lastLiveCheckAt` at or after the start time. The daily monitor also updates this field, and the original batch may still be running. For stale or empty timestamps, ask for approval before risking a second charge. Omit `confirm` first. A free check runs immediately. For a metered check, review the quote and confirm only within the approved budget. `unreachable` means the page could not be read: not lost, never reported as lost.
3. Also check the pages of agreed but unpaid deals (`list_deals`) and open swaps (`list_link_swaps`).
4. Classify each: OK, NOFOLLOW (where followed was agreed), MISSING, GONE (the page is 404 or 410 in a real read), BLOCKED.
5. Report only what changed since last week, plus who owes what. Nothing new: nothing to report.

## A lost or changed link

Every lost or changed link in the report states up front:

- what was paid for it ("paid $120 in October", "swap, no cash", "agreed, not paid: keep it out of the invoice")
- what it still costs the user: for a swap, whether the user's page still links to them
- the last contact on the thread: date, channel, and whether they replied since, read from the thread today

Then the move, as a numbered item for the user: a restore ask in the same thread quoting what was agreed (draft it); for a swap, the same plus the option to remove the user's side; for a paid link removed within weeks, a deal problem to raise, not an SEO one. BacklinkGPT's own lost status can lag: report what the page shows today.

## Corrections

`get_backlink` for one link in full; `update_backlink` to fix the anchor, follow status, cost or acquisition (send the whole `acquisition` object, read it first); `delete_backlink` only for a duplicate or a mistake, after the user's yes. Stored costs can be empty or wrong: reconcile with `list_deals` before reporting spend.

## Auditing links someone else placed

For a batch delivered by an agency, a marketplace or a link builder, before paying:

1. Check every "live" page as above; a fetch failure is not a missing link.
2. Compare the domain rating at placement with today's (`get_site_metrics`). A drop of 15 points or more means the authority was borrowed (a subdomain blog, an inflated site): the link was never worth a price based on that number.
3. Flag: paid and gone, pending payment on a domain that collapsed, the same article billed twice, overlaps with the user's own pipeline (a domain already live or promised elsewhere).
4. Count rows and unique domains separately. State what couldn't be checked. Recommend holding problem rows out of the invoice; the user decides.
