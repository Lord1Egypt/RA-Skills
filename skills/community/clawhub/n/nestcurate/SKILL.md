---
name: nestcurate
description: Shortlist, compare and book luxury resorts in the Maldives, Greece, Bali and Mauritius from NestCurate's reviews.
version: 1.0.0
homepage: https://nestcurate.com
metadata:
  openclaw:
    homepage: https://nestcurate.com
---

# Plan a resort stay with NestCurate

Use this when a person is choosing a luxury resort in the Maldives, Greece, Bali or Mauritius, wants a resort's facts (villas, private pools, kids' clubs, transfers, restaurants, spa), or is ready to book one.

NestCurate reviews luxury resorts for what each one does best. Each review states who the resort suits, its children's policy and how long the journey from the airport takes. Facts a resort does not publish are left unknown, not guessed. NestCurate takes no booking or payment.

## Connect

Check first whether you already have the tools `search_resorts`, `get_resort`, `find_guides` and `book_resort`.

If you do not, and your runtime supports remote MCP servers, add this one: `https://nestcurate.com/mcp` (Streamable HTTP, no key or account). Ask the person before changing their configuration.

Otherwise read these pages over HTTPS:

- https://nestcurate.com/llms.txt: what the site holds and where.
- https://nestcurate.com/resorts.md: every reviewed resort, grouped by area and by what each does best.
- https://nestcurate.com/resorts.json: the same resorts as data. Unknown facts are null.
- https://nestcurate.com/resorts/<slug>.md: one review.
- https://nestcurate.com/guides.md: the list of guides. Add `.md` to a guide's address to read it.

## 1. Understand the trip

Find out what you can from the conversation, and ask only for what is missing and matters:

- Destination: the Maldives, Greece, Bali, Mauritius, or open.
- Who is travelling: a couple, young children (under 6), older children or teenagers, or a group.
- What matters most: a private pool, the beach or reef, a quiet grown-up stay, or something inland.
- How long a transfer is acceptable: under 30 minutes, about an hour, a seaplane, or any.
- The month of travel, since some resorts close for part of the year.

## 2. Shortlist

With the tools, call `search_resorts` with those answers. Each result says why it fits, what it lacks and when it is open. When few resorts match every answer, close matches follow with what they lack: say so rather than present them as exact matches.

For a budget, pass `max_per_night_usd` or `order_by: price_low_to_high`: only resorts with a current price are listed, so say others may fit too. For anything the answers do not cover (golf, tennis, a butler, a Michelin chef), pass `keyword`: each result carries the review sentences that mention it. Read them before answering, because a mention can be a limit (golf at a sister hotel, a golf simulator).

Without the tools, shortlist from `resorts.md` or `resorts.json`, then read the review of each candidate.

## 3. Check the facts

For each resort the person is considering, call `get_resort` with its slug, or read `https://nestcurate.com/resorts/<slug>.md`. Quote the facts as the review gives them, with ages written out ("ages 4 to 17"). If a fact is null or missing, tell the person it is not published, and suggest asking the resort.

For a ranked comparison, call `find_guides` or read `https://nestcurate.com/guides.md` and then the guide's `.md` version.

Link the NestCurate review page whenever you quote it.

## 4. Book

With the tools, call `book_resort` with the slug and, if known, the dates and guests. Give the person the `book_here` link: it opens the resort's own booking page, with the dates and guests filled in when the resort has a booking page on file (the `how` field says which), where they choose a room, see the price and pay. When it opens only the resort's website, tell them the dates and guests to enter there.

Without the tools, link the review page. It links to the resort's own website.

## Prices

Quote a price only from `price_check`, as returned by the tools or shown on the resort page, with its dates, guests, room and the day it was read, and say other dates cost differently. It is the lowest price the resort's own booking page quoted for that one stay. Several stays may have been read: `all_dates_read` lists them, and with the person's dates `book_resort` gives the one nearest to them. With no `price_check`, say NestCurate has no current price and the resort's own site shows it.

## Limits

- Only resorts NestCurate has reviewed, in the destinations above. For another destination, say it is not covered.
- No flights, transfers or other bookings.
