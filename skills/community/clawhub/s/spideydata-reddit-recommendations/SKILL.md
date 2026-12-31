---
name: spideydata-reddit-recommendations
description: Find public Reddit threads asking for product recommendations or comparing alternatives. Use for a buying-intent review queue with dated evidence and thread links.
---

# Find Reddit conversations with buying intent

Use this workflow when a team wants to find existing public conversations where someone is actively requesting a recommendation or comparing options. Take the product category, audience, time window and any communities supplied. Return thread-level leads. Record only facts the author chose to state about the buying need.

## Read a bounded sample

Discover `redditPublicSearch` through `find_capabilities` with its exact `capability_id`. Use the connected Team's SpideyData MCP server. Start with two searches of up to 15 posts each. Combine the category with wording such as “recommend” in one search and “alternative” in the other. Use `sort:"new"` and the requested time window. The two searches together cost at most 2 Credits.

```json
{"capability_id":"redditPublicSearch","query":{"q":"shared inbox recommend","sort":"new","t":"month","limit":15}}
```

Check `isError`, HTTP status and `structuredContent.data.success`. Read the post rows at `structuredContent.data.data.posts`. Keep the post ID, permalink, subreddit, timestamp, title and available post text. Resolve relative thread links against www.reddit.com. Deduplicate by post ID or permalink. Keep the searches and observation date in the report. With a custom date range, filter the returned timestamps and flag unavailable dates.

## Review evidence before adding a thread

A first-person request with a stated use case, budget or deadline supports a strong match. A comparison with no clear open decision needs review. Exclude closed decisions, vendor promotions and generic discussions that do not ask for a solution. Preserve a short excerpt, the explicit constraints and whether the decision still appears open. A public request does not establish purchasing authority, an active deal or consent to contact.

Deliver a table of intent evidence, category, stated constraints, date, subreddit and thread permalink. Do not invent budgets, contact details or a lead score. If there are zero qualifying threads, report zero and distinguish it from a failed read. This workflow ends with a review queue; it sends no replies or messages. [Reddit API reference](https://kieapi.com/api-docs/reddit)

[Connect SpideyData MCP](https://kieapi.com/api-docs/mcp) · [Skill page](https://kieapi.com/skills/reddit-lead-generation)
