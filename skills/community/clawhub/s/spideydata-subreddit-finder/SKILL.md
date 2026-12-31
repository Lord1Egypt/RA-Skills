---
name: spideydata-subreddit-finder
description: Find relevant subreddits for an audience and check the rules of shortlisted communities against a specific intended question or contribution.
---

# Find subreddits for a specific audience or question

Take the audience, topic and intended contribution, such as asking workshop owners how they organize repair instructions. Search once, then inspect rules for up to three candidates. A community's public description helps establish fit. The current rules determine which posting restrictions you can report.

## Build the shortlist

Using the connected Team's SpideyData MCP server, discover `redditPublicSearchCommunities` and `redditPublicSubRules` separately with their exact `capability_id` in `find_capabilities`. Each successful Reddit read costs 1 Credit. The first pass uses up to four reads. Start with one `call_capability` search.

```json
{"capability_id":"redditPublicSearchCommunities","query":{"q":"bicycle repair","nsfw":false,"limit":10}}
```

Check MCP `isError`, HTTP status and `structuredContent.data.success`. Use `structuredContent.data.data.communities`. Select up to three distinct names whose `public_description`, description or title matches the intended audience. A missing member count, description or language stays unknown. A large membership alone is weak evidence of fit.

For each candidate use its returned name without the r/ prefix. This is an example rules read with a sample name.

```json
{"capability_id":"redditPublicSubRules","path":{"name":"bikewrench"}}
```

Read `structuredContent.data.data.rules` and retain the rule name, description and applicability when reported. Keep sitewide rules separate. Link the community and its public rules page at `https://www.reddit.com/r/NAME/about/rules/`. Empty or unreadable rules leave the restrictions unverified. Quote or briefly paraphrase applicable rules about self-promotion, surveys, links or posting format only when the source supports them.

Return a row for each candidate with audience fit, a rule affecting this specific contribution, a suggested adjustment and the two source links. If none fit, say what was searched and why the candidates were excluded. The report supports choosing where to participate; it does not post. [Reddit API reference](https://kieapi.com/api-docs/reddit)

[Connect SpideyData MCP](https://kieapi.com/api-docs/mcp) · [Skill page](https://kieapi.com/skills/subreddit-finder)
