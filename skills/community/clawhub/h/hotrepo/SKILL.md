---
name: hotrepo
description: Live data on trending and new open-source GitHub projects from HotRepo, with an in-depth review of each. Use when the user asks what is trending on GitHub, wants new or rising projects, looks for a tool or library for some job, wants to understand, evaluate or compare a repository, looks for alternatives, looks for an agent skill to install, or asks about a repository's star growth.
---

# HotRepo

HotRepo (https://hotrepo.ai) tracks GitHub Trending (daily, weekly, monthly) plus its own board of fast-growing new repositories, and reviews each listed project: what it solves, what is different, who should try it, limitations, and a verdict. Its tools come from the `hotrepo` MCP server (https://hotrepo.ai/mcp).

If the `hotrepo` tools are missing or say the user is not signed in, follow https://hotrepo.ai/SKILL.md to connect, then come back.

## When to use it

Use HotRepo when the answer depends on what is happening on GitHub now, or on HotRepo's review, rather than on what you already know. Don't use it for general programming questions or for reading a repository's code (use GitHub or the local checkout).

Every tool call costs the user credits. Most questions need one to three calls; plan them before you start.

## What the user asks, and what to call

**"What's hot on GitHub?"**
- `get_trending` with `period` daily (default), weekly or monthly. Add `language` (such as `python`, `rust`) for one language; an unknown language returns the list of available ones.
- "New projects taking off": `period` `new` (repositories created in the last 7 days, ranked by recent star growth). Read growth from the fields each item actually has: `stars_per_hour` (with `stars_gained` between `growth_started_at` and `growth_observed_at`) is recent growth; older archived items have `avg_stars_per_day` instead, the average per day since the repository was created, which is not today's growth.
- A past day: add `date` (Premium). "This week / month in review": `get_weekly_digest` or `get_monthly_report` (latest issue unless the user names one; earlier issues are Premium).
- Each item already has a one-line review (`one_liner`). Summarize the top 5 to 10 from that. Don't call `get_repo` for every item; only for the ones the user asks about. Boards before 2026-11-01 can list items without a review (`one_liner` and `url` null): use the GitHub `description` and `github_url` for those.

**"Is there a tool / library for X?", "good projects for X"**
- `search_repos` with 1 to 3 short keywords, not a sentence: every word must match the repository name, GitHub topics, or HotRepo's one-line review. The one-line review is in the language of the user's HotRepo key (English or Chinese; you can tell from the results), so if a search finds little, retry once with keywords in the other language or with a synonym.
- For a broad area, `list_topics` then `get_topic` (most recently trending first; it also has the topic's subcategories, what has just started trending there and a short outlook). Pass `subcategory` to `get_topic` for one part of a topic, or `topic` to `search_repos` to narrow a search.
- Pick the one or two that fit best and call `get_repo` on those if the user needs more than the one-liner.

**"What is owner/repo? Is it any good? Should I use it?"**
- `get_repo` with `owner/repo` or a github.com URL: the full review (problem, what's different, who should try it, limitations, verdict), stats, trending history, Hacker News threads.
- HotRepo only has repositories that have trended and been reviewed. If it has none, say so and answer from GitHub instead; don't keep searching HotRepo for it.

**"Alternatives to X", "something like X"**
- `get_similar_repos` (Premium) when X has a HotRepo review. If it doesn't, the call fails without charge: describe what X does in a few keywords and use `search_repos`.

**"A or B?", "compare these"**
- `compare_repos` (Premium) with 2 to 5 repositories: stars, age, language, license, one-liners, trending record, recent star growth, Hacker News attention. Call `get_repo` afterwards only on the finalists if the user wants the details.

**"How fast is it growing?"**
- `get_star_history` (Premium): monthly totals, last 30 days, and days on GitHub Trending. It only works for repositories whose chart has already been generated; otherwise it fails without charge and the message has a link where the user can generate it for free. `get_repo` also has the repository's trending history.

**"Is there a skill for X?", "a skill that does X"** (agent skills: SKILL.md packages for Claude Code, Codex, Cursor and others)
- `search_skills` with 1 to 3 short keywords; each result has the command that installs just that skill.
- `get_skill` with `pack` (owner/repo) and `skill` for what it produces, what it needs first, an example request, whether it runs scripts, and how to invoke it; without `skill` it lists the pack's skills. Show the install command; don't install anything unless the user asks.

**"My saved projects", "what's new in the projects I follow"**
- `list_favorites` lists what the user saved on hotrepo.ai; `get_favorite_releases` gives new releases of those projects with a summary of what changed.

## What HotRepo can't do here

- Add or remove favorites, generate star history charts, or review a repository HotRepo hasn't reviewed: the user does those on hotrepo.ai.
- Language boards exist only for a handful of languages; the error lists them.
- Board dates are UTC days, so early in the day in Asia "today's" board may still be yesterday's.

## Answering

- Lead with what the user asked. Quote HotRepo's verdict or one-line review instead of pasting the whole review.
- Give the hotrepo.ai link (`url`) for each project you mention, and the GitHub link (`github_url`) when they will want the code. When `url` is null (no HotRepo review), give `github_url`, and describe the project from its GitHub `description` rather than a review.
- Reviews come in the language of the user's HotRepo key. If the user writes in another language, translate.
- Reviews are based on each project's own docs. Say so when the user is about to rely on a detail.

## Credits

- Every call costs credits; Premium tools and options are marked above. New accounts get free credits, and credits never expire. Failed calls are not charged.
- If a result has `credits_note` (the balance is running low), tell the user once.
- If a tool says the credits ran out, tell the user plainly and give the top-up link from the message. Don't retry until they say they have topped up.
- Prices: https://hotrepo.ai/mcp-server
