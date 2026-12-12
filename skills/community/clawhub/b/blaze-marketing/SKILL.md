---
name: blaze-marketing
description: Market a product or business that just launched with Blaze AI. Use when someone wants launch posts, a posting plan for their first weeks, posts scheduled to Instagram, Facebook, LinkedIn, X, Threads, Bluesky or their Google listing, a graphic or short video for a post, or to know how their posts did and what to post next.
---

# Marketing a launch with Blaze AI

Blaze AI is marketing software for small businesses and new products. Its MCP server (`https://dfy.blaze.ai/mcp`) lets you read the person's business and Brand Kit, write posts as drafts, and schedule or publish them to the accounts they connected in Blaze. They sign in to Blaze in the browser the first time a tool is called. The Free plan is free forever.

## Start every session the same way

1. Call `get_workspace`. If the person has more than one workspace, ask which one, then pass its `workspace_slug` to every later call. Its connected accounts are the only places you can post.
2. Call `get_brand_kit` before writing anything. Write in its voice, use its offers, and keep to its policies.
3. If no account is connected, offer `connect_account`: it gives the person a link to connect one in Blaze.

## Plan the first weeks after a launch

- Ask what launched, who it's for, and the launch date if they haven't said.
- Call `list_ideas` for post ideas Blaze already found, and `get_posting_times` for when to post.
- Write each post with `create_post`, leaving `publish` out, so it stays a draft. One draft per platform. Several parts make a thread on X, Threads or Bluesky.
- Show the person the drafts and change them with `edit_post` until they're happy.

## Publishing needs the person's word

- Never publish or schedule unless the person said so for that post. Then call `create_post` or `edit_post` with `publish` set to `now` or a time, `account_id` from `get_workspace`, and `member_approved: true`.
- A time is ISO 8601 in the workspace's time zone, such as `2026-12-15T09:00:00`.
- `unschedule_post` stops a scheduled post. `delete_post` deletes a draft. Both are safe to offer.

## Photos, graphics and video

- `add_media` adds a photo from a link. `find_photos` finds the person's photos in Blaze. `edit_photo` retouches one.
- `make_graphic` makes a graphic in the brand's style.
- `make_video` makes a short video from a photo and costs credits. It shows the price first: tell the person and wait for their yes.

## After the posts go out

- `get_performance` reads followers, views and how each post did. Use it when someone asks how the launch went, then suggest what to post next from what worked.
- `list_posts` and `get_post` read what's scheduled and what went out.

## What Blaze can't do here

- It doesn't post to TikTok or YouTube over MCP.
- It never promises results. Don't promise followers, sales or rankings on its behalf.
