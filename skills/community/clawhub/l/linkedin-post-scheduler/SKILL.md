---
name: chime-scheduler
description: Schedule, publish, list, edit or cancel social media posts on the user's own profiles and channels with Chime Scheduler (LinkedIn, X, YouTube, Pinterest, Google Business Profile, Bluesky, Mastodon and more). Use when the user asks to post or schedule something on a social network for a time ("Tuesday at 9", "tomorrow morning"), see what is scheduled, move or change a post, cancel one, delete a live LinkedIn post, or add images or a video to a post.
---

# Chime Scheduler

Every tool named below comes from Chime Scheduler's hosted MCP server, `https://schedule.getchime.co/mcp`,
which this plugin adds as `chime-scheduler`. Posts go only to the signed-in user's own profiles
and channels, never to anyone else's account.

If the tools are missing or a call says the user is not signed in, tell the user to connect the
`chime-scheduler` server and sign in. Do not try to sign in for them.

## Networks

- `get_status` lists the networks the user has connected, their local time and time zone.
- To add a network, call `connect_channel` with the one the user names and show the reply with its
  link. When the user says they are done, call `get_status` and show its reply.
- With more than one network connected, ask where a post should go unless the user said.

## Times

1. Times are always on the user's own clock. Turn what they say ("tomorrow at 9", "in two hours")
   into `local_datetime` as `YYYY-MM-DDTHH:mm`. Never convert to UTC or add an offset.
2. Every reply carries the user's current local date and time. If you have none yet, call
   `get_status`. Do not guess the date.
3. If the time is vague ("morning", "next week"), ask one short question unless the user is happy
   for you to choose.
4. After scheduling or editing, repeat the time line from the reply word for word.

## Scheduling and posting

- Write or polish the text with the user first and show the final text before you schedule it.
- `schedule_post` with `local_datetime` schedules it. `post_now` publishes immediately: ask the user
  to confirm first, unless they just said in plain words to post it now. If the reply says it is
  still posting, check `get_status` later; do not call `post_now` again.
- Show the user each reply's headline and table as they are.
- Talk about posts by their time and text, never by id. Take ids from the reply's structured data.

## Changing and cancelling

- `edit_post` changes the text, time or media of a post that has not gone out. Repeat the new time.
- `cancel_post` cancels a scheduled or held post. On a post already live on LinkedIn it deletes it
  from LinkedIn, which can't be undone, so confirm first, showing the post's text and when it went out.
- Held or failed posts never go out on their own. Ask the user, then `post_now`, `edit_post` with a
  new time, or `cancel_post`.
- If a login has expired, give the user that network's reconnect link from `get_status`.

## Images and video

1. Call `get_upload_link` and give the user the link.
2. When they say they have uploaded, call `list_uploads` so they can confirm the files.
3. Pass `media: ["last"]` to `schedule_post` or `edit_post`.

You can't see the user's files. Refer to them by count ("2 photos"), and never invent files or links.

## Plain words

Reply in short, plain sentences. Say what happened and when the post goes out. Do not mention tool
names, ids, UTC or JSON to the user.
