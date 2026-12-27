---
name: post-social
description: Schedule, publish and track social media posts with Post Social on Instagram, Facebook Pages, Threads, YouTube Shorts, TikTok, LinkedIn, Bluesky and X. Use when the person wants to post or schedule posts, bring in media for a post, check whether a post went live, see how their posts are doing, or check their Post Social usage.
metadata:
  openclaw:
    homepage: https://www.postsocial.xyz
---

# Post Social

Post Social schedules and publishes posts to the social accounts a person has connected
(Instagram, Facebook Pages, Threads, YouTube Shorts, TikTok, LinkedIn, Bluesky and X), and
shows how those posts perform. The person directs what to post and when; you carry it out
with the `post-social` tools.

## Connect

This skill needs the Post Social MCP server and a Post Social account. If the `post-social`
tools are missing, ask the person to run these two commands. The second opens their browser,
where they sign in to Post Social and press Allow:

```
openclaw mcp add post-social --url https://www.postsocial.xyz/mcp --transport streamable-http --auth oauth
openclaw mcp login post-social
```

Sign-in is OAuth. Never ask for a password or an API key in the chat. On the sign-in screen
the person can choose Read only, which allows lookups and refuses everything else.

## What these tools can do

Tell the person this if they ask, and get their clear instruction before each one:

- Publish or schedule public posts, and change or cancel scheduled ones.
- Reply to comments, send direct messages, and hide or delete comments, on Instagram and
  Facebook Pages.
- Start automations that message people who comment a keyword.
- Disconnect a social account, which cancels its scheduled posts.
- Change the monthly spending limits for X posts and automated messages. Posts to X are
  charged per post.

The skill contains instructions only: no scripts, and nothing to install besides the server
connection above. Captions, media links and replies go to Post Social, which sends them to
the platforms the person chose. Privacy policy: https://www.postsocial.xyz/privacy

## First call

Call `list_social_accounts`. It returns each account's id and its limits (caption length,
video length, what it accepts). Use only accounts that are connected. If the list is
empty, call `request_connect_link` and give the person the link: people connect their own
accounts in Post Social.

## Posting

1. Media must be in Post Social and ready before it can be attached. Use `import_media`
   with a public link, then `get_media` until its status is ready. For a file on the
   person's computer, follow the descriptions of `start_media_upload` and
   `finish_media_upload` if you can send files; if you can't, give them the link from
   `request_upload_link` and find the file with `list_media` once they have dropped it in.
   Text-only posts work on Bluesky, X, Threads, LinkedIn and Facebook Pages.
2. Check the post with `validate_post` and fix everything it reports.
3. Send it with `create_post`:
   - `scheduled_at` (ISO 8601 with a time zone) to publish at a time. Use one call per
     post when scheduling a series.
   - `publish: "now"` only when the person asked for it to go out right away.
   - Neither, or `draft: true`, only saves a draft. Say so: nothing was posted. Send it
     later with `publish_post`.
4. A post is live only when `list_post_results` shows a live link. Share that link, and
   never say a post is live before then. Videos can take a few minutes; check again.

Never post without a clear instruction for when: now, or a time.

## Changing plans

- Edit a scheduled post with `update_post` or `reschedule_post` instead of creating a
  second post.
- `cancel_post` stops a scheduled post. Sent posts can't be unsent from Post Social; they
  are deleted on the platform itself.
- If an account failed, its error explains why in plain language. Tell the person, fix
  what it names, and use `retry_post` when they want it sent again.

## Good to know

- TikTok posts go out with the audience the person chose (`privacy_level`), never assumed,
  or to their TikTok inbox when the account is set to inbox first.
- Some accounts are set to wait for the person's approval. The post waits for them on
  Post Social's Calendar; you can't approve it. Tell them it is waiting.
- X posts are charged per post and need a card on file. `get_billing` shows X spending and
  the monthly limit.
- For results, use `get_analytics_overview` for a period and `get_post_analytics` for one
  post. A missing number means the platform does not report it.
- `get_usage` shows how close the workspace is to its plan limits.
- Tools for comments, direct messages and comment-to-DM automations appear only where the
  inbox is switched on. Replies and messages go to real people: send one only when the
  person asked for it.
- Errors come back as plain sentences. Read them; they say what to change.
