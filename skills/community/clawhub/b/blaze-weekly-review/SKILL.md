---
name: blaze-weekly-review
description: Review how a business's social posts did this week with Blaze AI and plan what to post next. Use when someone asks how their posts, launch or Google listing are doing, what needs their attention, or what they should post next week.
---

# A weekly review with Blaze AI

Blaze AI (`https://dfy.blaze.ai/mcp`) reads followers, views and how each post did on the accounts a business connected, and keeps a to-do list of what needs them.

## Start

1. Call `get_workspace`. If the person has more than one workspace, ask which one, then pass its `workspace_slug` to every later call.
2. The first call opens Blaze in the browser to sign in. The Free plan is free forever.

## Read the week

- `get_performance` gives followers and views over 1, 7 and 30 days, how recent posts did, the Competitive Scorecard and the Google listing's calls, directions and clicks. A missing reading is null, not zero: say it's missing rather than calling it zero.
- `list_posts` shows what went out and what's scheduled. `get_post` reads one in full.
- `list_todos` lists what needs the person, most urgent first: posts that didn't go out, accounts to sign in to again, posts waiting for their OK.

## Tell them in a few lines

Lead with the one number that moved most and the post that did best, then what needs them. Compare with the week before. Don't promise followers or sales.

## Plan next week

- `list_ideas` gives post ideas Blaze found, best first. Prefer ideas like the posts that did well.
- `get_posting_times` gives the open slots.
- Write each post with `create_post`, leaving `publish` out, so it stays a draft. Only schedule a post the person said yes to, with `member_approved: true`.

## Clear the to-do list

When the person says a row is handled, call `mark_todos` with its key and version from `list_todos`.
