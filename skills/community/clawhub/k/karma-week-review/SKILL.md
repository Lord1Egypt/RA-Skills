---
name: karma-week-review
description: "Review the social media posts planned in KARMA Posting for the coming week: what waits for approval, which days are empty, and which texts repeat or have mistakes. Use when the user asks what is planned, what needs approval, or whether the week looks good. Read only, changes nothing."
version: 1.0.0
metadata:
  openclaw:
    homepage: https://karmaposting.com
---

# Review the week planned in KARMA

Give the owner a short picture of the coming week, so they know what to open and approve.

## Connect KARMA first

The skill works through the KARMA Posting remote MCP server. If its tools (`get_brand`, `list_posts`, `get_post`, `create_draft`) are not available, ask the user to add this server in their AI app:

- URL: `https://app.karmaposting.com/api/mcp` (Streamable HTTP, sign-in with OAuth, no API key)
- Claude Code: `claude mcp add --transport http karma-posting https://app.karmaposting.com/api/mcp`

The browser opens KARMA. The user signs in, chooses the brand and presses **Allow**. KARMA Posting is a paid service with a 7-day free trial that needs no card: https://karmaposting.com. The user needs an account with at least one brand.

Do not ask for a KARMA password or for any key, and do not try to reach KARMA another way.

## Steps

1. Call `get_brand` for the time zone and the connected networks.
2. Work out the range. "This week" means today and the next 6 days unless the user says otherwise.
3. Call `list_posts` with `from` and `to` as `YYYY-MM-DD` and `status: "all"`. Dates are in UTC, so convert each `time` to the brand's time zone before you name a day or an hour. A day at the edge may need one extra day in the range.
4. If `more` is true, the range holds more than was returned. Ask for shorter ranges and join them, without counting a post twice.
5. A post with `id: null` belongs to the plan and has not been opened yet. List it, but do not call `get_post` for it.
6. Read the texts and look for:
   - posts waiting for approval (`status: "review"` as a filter returns only these);
   - days with nothing planned;
   - a connected network with no post in the range;
   - two posts that say the same thing;
   - spelling mistakes, unfinished sentences, a date that has already passed.
7. If posts failed, list them first (`status: "failed"`).

## Answer

Start with what needs action, in this order: failed, waiting for approval, problems in the texts, empty days. Then give the week day by day: day, time, network, first line. For posts that have an id, call `get_post` to get the `url` that opens them in KARMA, and only for the posts the user has to act on.

Quote the exact words when you point out a mistake, and offer the corrected sentence. You cannot edit, move, approve or delete posts; the owner does that in KARMA. Say so instead of promising it.

Do not judge how a post will perform. KARMA returns no reach or engagement numbers here.
