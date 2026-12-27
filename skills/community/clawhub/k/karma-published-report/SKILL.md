---
name: karma-published-report
description: "Build a report of the social media posts a business published with KARMA Posting in a chosen period, with counts per network, dates, topics and links to the live posts. Use for a client report, a monthly summary or a list of links. Read only, no reach or engagement figures."
version: 1.0.0
metadata:
  openclaw:
    homepage: https://karmaposting.com
---

# Report on posts published with KARMA

Turn what was published in a period into a report that can be sent to a client or a manager.

## Connect KARMA first

The skill works through the KARMA Posting remote MCP server. If its tools (`get_brand`, `list_posts`, `get_post`, `create_draft`) are not available, ask the user to add this server in their AI app:

- URL: `https://app.karmaposting.com/api/mcp` (Streamable HTTP, sign-in with OAuth, no API key)
- Claude Code: `claude mcp add --transport http karma-posting https://app.karmaposting.com/api/mcp`

The browser opens KARMA. The user signs in, chooses the brand and presses **Allow**. KARMA Posting is a paid service with a 7-day free trial that needs no card: https://karmaposting.com. The user needs an account with at least one brand.

Do not ask for a KARMA password or for any key, and do not try to reach KARMA another way.

## Steps

1. Ask for the period if the user did not give one. One request covers at most one year.
2. Call `get_brand` for the brand's name and time zone.
3. Call `list_posts` with `from`, `to` and `status: "published"`. At most 100 posts come back. If `more` is true, split the period into shorter ranges and join the results without duplicates.
4. Call `get_post` for each post with an id to get its versions. Every version has its own network, time and `link` to the live post. `link` can be empty; then write "no link" and never build an address yourself.
5. Group the texts by topic in plain words, such as "opening hours" or "new product". Use the topics you see in the texts.

## Report

- Heading: brand and period.
- One line with the total number of posts and the number per network. Count from the data, and check that the parts add up to the total. A post published on two networks counts once for each network; say so.
- Table: date in the brand's time zone, network, first line of the text, link.
- Topics with the number of posts for each.
- Days or weeks without posts, if there were any.

Write it in the user's language. If the user wants a file, make a CSV or Markdown file with the same columns.

These tools return no reach, likes, clicks or sales. If the user asks for results, say that they are not available through this connection. Do not estimate them.
