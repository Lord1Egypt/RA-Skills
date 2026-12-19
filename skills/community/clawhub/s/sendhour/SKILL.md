---
name: sendhour
description: Schedule and draft social posts with Sendhour, find what is going viral in a niche, and make photo slideshows.
version: 1.0.0
---

# Sendhour

Sendhour schedules social media posts on TikTok, YouTube, Instagram, Threads, Bluesky, X and LinkedIn, and finds what is trending in the user's niche. Its tools come from Sendhour's hosted MCP server, `https://sendhour.com/mcp`.

## Connect

If no Sendhour tools (such as `list_accounts`) are available, the server is not connected yet. Tell the user to run one of these, then sign in to Sendhour in the browser window that opens and pick a permission level (read only, drafts only or full posting):

- Hermes Agent: `hermes mcp add sendhour --url https://sendhour.com/mcp --auth oauth`
- OpenClaw: `openclaw mcp add sendhour --url https://sendhour.com/mcp --transport streamable-http --auth oauth`, then `openclaw mcp login sendhour`

No API key is needed, and never ask the user for one.

## Work with it

1. Call `list_accounts` to see the user's connected social accounts and their ids. If the workspace markets several apps, call `list_apps` and keep each app's posts on its own accounts.
2. To plan what to post, call `search_viral` for public TikTok posts and YouTube Shorts getting far more views than their account usually does. `list_niches` lists the niches it takes. `get_analytics` shows how the user's own posts did.
3. To make a photo slideshow, agree the slides with the user, call `create_slideshow`, then call `get_slideshow` about every 30 seconds until its status is `ready`. Its `media_ids` go into a post.
4. To post, use `create_draft` and give the user the `review_url` when they want to check it in Sendhour first. Use `schedule_post` only after the user confirms the text, media, accounts, time and TikTok settings, because a scheduled post goes out without further review.
5. `update_post` changes a scheduled post until it starts publishing; `cancel_post` cancels it.

If a tool says the connection is read only or drafts only, follow what it says. The user can reconnect Sendhour with a higher permission level. RevenueCat, Superwall and payment providers are connected by the workspace owner in Sendhour on the web (Analytics), not from here.
