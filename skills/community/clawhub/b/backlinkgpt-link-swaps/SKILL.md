---
name: link-swaps
description: Use when the user asks BacklinkGPT to offer, agree or check a link swap (reciprocal links), or when a publisher in a BacklinkGPT conversation asks for a link in return, an ask-first competitor answers there, or an agreed swap is still open. General questions about reciprocal links do not qualify. Picks what the user's own pages can offer (list_link_swaps), weighs both sides page by page, records the swap with create_link_swap so BacklinkGPT checks both links daily, and keeps swaps rare and topical.
metadata:
  version: "1.2.1"
  updated: "2026-12-28"
---

# Link swaps

A swap trades one of the user's own followed links for one of theirs. It is not free: it costs a followed link from the user's site, and in our campaigns about half of the swaps agreed were never reciprocated until both sides were tracked. So: only for pages worth it, both legs verified, and rare.

Swaps need the user's yes, unless a standing approval in the workspace profile covers them (`get_workspace_profile`, scope `swaps`). Never offer one unprompted when the profile says nothing. Offering and agreeing are two permissions: a yes to swaps in first pitches (`write-link-pitch`, the deal) covers the offer only. When a publisher accepts, agreeing the exact pages still needs the user's yes or its own standing approval.

## When a swap is worth it

- Their page is **visible** (ranks for something, or AI answers cite it; `judge-link-targets`). An invisible page never gets a swap.
- Their link will be followed. Check their other partner links first: if their cooperation links are all nofollow or sponsored, a swap carries no search value; decline plainly instead.
- Topical fit both ways: one page of the user's where a link to them reads naturally, and one of theirs where the user fits.
- Weigh both sides page by page, never by domain rating: the user's host page (its traffic, its AI citations) against their page. A link from a well-cited roundup of the user's for a line on a weak page is a bad trade: decline, or host them on a lower-value page.
- Ask-first competitors (`seed_only`) trade instead of selling: a swap (or an unpaid inclusion) is the only offer, never money. `no_contact` competitors: never.

## What the user can offer

`list_link_swaps` shows the swap cap, every swap with both legs, the user's open tasks, and what the user's own pages can offer each ask-first competitor today. Offers, strongest first:

1. Make an existing nofollow link of the user's to them a normal followed link.
2. Link a plain-text mention of them on the user's page.
3. Add them to a list of the user's that fits their topic and lists vendors.
4. Point to a followed link the user already gives them.

Host rules for a new link: a section of a regular blog guide where it fits; never product, pricing, legal or course pages; never the guide that targets the same money keyword as their page; a different host section for every swap in a batch (two acceptances must not stack links in one spot). Name the exact section and its URL in the offer; it must exist on the live site. One relevant link on one relevant page: never sitewide, footer or three-way schemes.

## Agreeing it

1. Get their side in writing: the exact page, the anchor or entry, followed, permanent.
2. Record it: `create_link_swap` with the engagement (or the conversation it was agreed in), `ourPageUrl` (the user's page that will link to them), `theirPageUrl` (their page that links to the user), `theirSite` if it differs, `partnerName`, and `replyOnComplete` (one short thank-you line, sent once in the thread when both links are live; run it through `check_draft` first). Calling it again with the same pages returns the same swap.
3. Tag the engagement (`set_engagement_tags` with its existing tags plus `swap`: the call replaces the list) and set a reminder a week out.
4. The user's change goes into their own site. Put the exact task in the report as a numbered item: the page, the section, the link and that it must be a normal followed link. Their link goes live first, or both on the same day.

From then on BacklinkGPT's daily swap check reads both pages: the user's page must link to them followed, and their link to the user must be live and followed. When both are, the swap completes, `replyOnComplete` goes out and the link is recorded as an exchange.

## Following through

- `list_link_swaps` each week: swaps agreed but not complete, and the user's open tasks.
- `check_link_swap` after the user updated their page; `agree_link_swap` when the publisher said yes but it wasn't recorded; `cancel_link_swap` (with a short `reason`) when it's off.
- Their link live but nofollow: one short ask to make it a normal link, before the user's side goes up.
- Their link removed later while the user's stays: ask in the same thread to restore it, mentioning the user's link is still live, with its URL. Two short nudges a few working days apart, then a numbered item: the user decides whether to remove their side.
- An inbound "please fix our name" or "link us too" request is a swap negotiation: check their claim on their own site, check whether they mention the user anywhere, and offer to update both pages at the same time.

## Keep them rare

At most about one swap for every four other links won (`list_link_swaps` shows the cap). Recurring or large-scale exchanges are a link scheme in Google's eyes; one-off, topical swaps are normal editorial practice.
