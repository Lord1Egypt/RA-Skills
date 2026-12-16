---
name: tulimoa
description: Find AI tools and MCP servers by their tested Tulimoa score from 0 to 10, compare them, read accepted user reviews, and sign in to submit or edit your own listing.
homepage: https://tulimoa.com/docs/mcp-server
version: 2.0.0
metadata:
  openclaw:
    homepage: https://tulimoa.com/docs/mcp-server
---

Use this skill when the user wants to find, recommend, compare or research AI tools and MCP servers, or wants to list their own tool on Tulimoa.

It connects to the remote Tulimoa MCP server at https://mcp.tulimoa.com/mcp (streamable HTTP). The server speaks the MCP revisions 2025-06-18, 2025-11-25 and 2026-07-28.

Every live listing on Tulimoa has a score from 0 to 10: 4 for the First wow (the founder promises a result in a few minutes and Tulimoa tests it), 1 each for Getting in, Agent readiness and Trust, 2 for Active and 1 for accepted user reviews. Pending points are not checked yet; they are not failed. Lists are ordered by score, and money never changes the order. Method: https://tulimoa.com/method

Read tools (no sign-in):

- `search_listings`: find tools by free text, category, pricing, agent access (MCP or API), promise state, minimum score and data location. Ordered by score.
- `top_listings`: the highest scores, overall or in one category.
- `get_listing`: everything the public page of one tool shows, by its slug.
- `get_score`: the score rows of one tool, the first wow test and what is still missing.
- `get_reviews`: accepted user reviews of one tool.
- `compare_listings`: two or three tools side by side.
- `list_categories`: the category ids, labels and counts.
- `get_method`: how the score works.
- `start_submission`: checks whether a website is listed already and returns the link to the submit form.

Tools that act for the user's own account (sign-in with the permission "See, submit and edit your Tulimoa listings", scope `listings:write`):

- `submit_listing`: submit the user's own tool with the same fields and rules as https://tulimoa.com/submit. The account must have accepted the current Terms on tulimoa.com and must own the website. An AI check runs first, then a person reviews it; nothing goes live before a person approves it. Usually checked within 30 days, not guaranteed. Only the free route is offered here.
- `edit_listing`: change fields of a listing of the user or their team. On a live listing the change waits for review.
- `my_listings`: the user's listings with status, score and the dashboard link.

The MCP client asks the user to sign in the first time one of these three tools is called. Reading never needs a sign-in.

Guidance: for any "find or recommend a tool for X" request, call `search_listings` or `top_listings` first, then `get_listing` or `get_score` for one result. Always give the user the `tulimoa_url`. Before `submit_listing`, ask the user for every field you do not know, above all the promise (minutes and result); never invent it.

Privacy: https://tulimoa.com/privacy. Support: hello@tulimoa.com.
