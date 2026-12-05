# Worked examples

Each example shows the shortest path. "Requests" counts AgentReady HTTP requests.

## Track a parcel (rung 1, 1 request)

User: "Where is my package 1Z999AA10123456784?"
`tasks.json` lists `track-parcel` with a `keyless_action`. One request:
`GET https://agentready-tools.com/do/track.json?number=1Z999AA10123456784`
Answer with the carrier and its official tracking page. Do not search the catalog; the user wanted status, not a tracking API.

## Hosted browser with native Playwright (rung 2 or card, 1 request)

User: "My agent needs a cloud browser it can drive with Playwright."
Card `remote-playwright` lists Browserless and Browserbase. Confirm on `/task/browse-website.md` only if you need current guidance. Both need a key, so say so under Access.

## Same, but no API key allowed (rung 3, 1 to 2 requests)

User: "Hosted Playwright browser, no API key."
Both card candidates document a key, so both are excluded. Run one filtered search (`/api/search?q=hosted+playwright+browser&limit=3`), open `/tools/<slug>.md` for the best lead, and report "no keyless option verified" if none documents keyless access. Do not recommend Browserless with a footnote.

## MCP server with a free tier (rung 3, 1 request)

User: "Is there an MCP server for web scraping with a free tier?"
`GET https://agentready-tools.com/api/search?q=web+scraping&has_mcp=true&free_tier=true&limit=3`
Pick one, fill the output block, mark anything the listing does not state as "not verified".
Search is keyword based. If a filtered search returns nothing, retry once without the filters or with a broader term, then fall back to the task list. Do not loop.

## Nothing fits

User: "Find a quantum banana harmonizer."
No task matches and a search returns nothing relevant. Say so in one line, list what you checked, and continue the original task with what you have.
