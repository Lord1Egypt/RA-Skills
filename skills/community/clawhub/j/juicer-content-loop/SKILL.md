---
name: juicer-content-loop
description: Run a brand's weekly social media content loop with Juicer. Listens to what named accounts, hashtags and keywords are posting, drafts original posts in the brand's voice from what is performing, asks you to approve each draft by number, schedules the approved posts to your connected channels and reports the results. Use for "give me post ideas based on what is working", "plan next week's posts", "schedule the approved ones", "how did last week's posts do", on LinkedIn, X, Instagram, TikTok, YouTube, Facebook, Reddit, Bluesky, Pinterest, Threads or Google Business Profile.
version: 1.0.0
metadata:
  openclaw:
    emoji: "🔁"
    homepage: https://developers.juicer.io/mcp-server
    primaryEnv: JUICER_API_KEY
    envVars:
      - name: JUICER_API_KEY
        required: false
        description: Optional. Only needed when the Juicer MCP server is not connected. Get one at https://www.juicer.io/developer
---

# Juicer Content Loop

Listen, draft, ask, publish, report. Five steps, always in this order, and the
third is never skipped. You draft and schedule. A human approves every post
before it is scheduled.

Needs the Juicer MCP server (`https://api.juicer.io/mcp`) connected: see the `juicer` skill. Lookups
spend Juicer credits. Publishing needs at least one social account connected
to Juicer as a publishing channel, which is paid on every plan.

| Step | What happens | Details |
|------|--------------|-----------|
| 0. Brief | Get the brand brief from the user, once. | "Step 0: the brand brief" below |
| 1. Listen | Read what the watched accounts, hashtags and keywords posted, inside the credit budget. | "Step 1: Listen" below |
| 2. Draft | Pick the ideas that performed and write original posts in the brand's voice. | "Step 2: Draft" below |
| 3. Ask | Present numbered drafts with channel, time and format. Wait for a yes per number. | "Step 3: Ask" below |
| 4. Publish | Schedule only the approved numbers on the listed channels. | "Step 4: Publish" below |
| 5. Report | Read each post's outcome and counts and say what to repeat. | "Step 5: Report" below |

## Before the first run

1. Call `get_account` for the credit balance and the cost per platform.
2. Call `list_publishing_channels`. Match the result against the "Publish to"
   line of the brand brief. A listed channel that is missing or needs
   reconnecting: tell the user, and offer a connect link only if they ask.
3. If there is no brand brief yet, ask for it with the template in
   "Step 0: the brand brief" below and stop until you have it.

## Tools

Use only these Juicer tools.

- Lookups: `get_account`, `list_platforms`, `get_data_posts`,
  `get_data_profiles`.
- Publishing: `list_publishing_channels`, `create_publishing_post`,
  `list_publishing_posts`, `get_publishing_post`,
  `reschedule_publishing_post`, `delete_publishing_post`,
  `retry_publishing_post`, `get_publishing_post_analytics`.
- `create_publishing_channel_connect_url` only when the user asks to connect a
  channel. Hand them the link.

Never call another Juicer tool from this skill: no feeds, sources, moderation,
users or webhooks, and never `delete_publishing_channel`.

## Approval before anything is scheduled

Safe without asking: lookups inside the credit budget, reading channels, posts
and results and writing drafts. Require an explicit yes to a specific,
numbered draft first: scheduling or publishing it, moving it, deleting it and
sending a failed post again. "Looks good" about the batch is not a yes to each
post: ask which numbers.

In a scheduled or unattended run, such as an OpenClaw Automation, nobody can
answer. Propose and stop. Never publish from an unattended run.

## Original work only

Other people's posts are evidence of what works, never material. Take the
idea, the format and the angle. Do not copy a sentence, do not quote a post,
do not reuse someone's image or video, and do not name the account a draft was
inspired by in the draft itself. Show the user the source link next to each
draft so they can judge it.

## What never happens

- No post is scheduled without a yes to that numbered draft.
- No post goes to a channel that is not on the "Publish to" line. If the user
  names another channel, say that it is outside the brief and ask them to
  confirm it.
- No invented statistic, customer quote or product claim. Leave a marked gap
  and ask.
- No guess when a lookup or a publish fails: report the reason the tool gave.

## Output style

Plain text that reads well in a chat. Short lines. Links as bare URLs. Numbers
exactly as returned.

## Step 0: the brand brief

Ask for this once and keep it for the whole conversation. If your assistant
can keep notes or files between conversations, save it there and reuse it.

```
Brand:                  [e.g., Acme, project management software for agencies]
Voice:                  [e.g., plain, dry humour, no hype; three posts you like]
Topics we post on:      [e.g., agency operations, client reporting, hiring]
Never post about:       [e.g., politics, competitors by name, pricing]
Accounts to learn from: [e.g., LinkedIn `globex`, X `@initech`; not to copy]
Hashtags to watch:      [e.g., `#agencylife` on LinkedIn and Instagram]
Keywords to watch:      [e.g., "agency reporting" on Reddit and TikTok;
                        keyword search works only on those two networks]
Publish to:             [e.g., our LinkedIn page and our X account, as
                        connected in Juicer]
Rhythm:                 [e.g., three posts a week, weekdays, 09:00 local time,
                        with the time zone]
Credit budget:          [e.g., at most 30 Juicer credits per weekly run]
Approver:               [e.g., the person in this chat]
```

Do not start listening while a line still holds the bracketed example. The
two lines that matter most are "Publish to" and "Credit budget": without them
do not schedule and do not run lookups.

## Step 1: Listen

Goal: find three to five ideas that are working right now around the brand's
topics, each backed by a real post.

### What each network can tell you

Confirm against `list_platforms`, the server's current answer.

| Source | How | What it is good for |
|--------|-----|---------------------|
| A named account (`username`, or `channel` on YouTube) | LinkedIn company slug, X handle, Instagram handle and so on | Posts with real reaction counts. Best evidence of what performs. |
| A hashtag on LinkedIn, X or Instagram | `hashtag` | The newest posts, usually with few reactions yet. Good for what is being talked about, not for what performs. |
| A hashtag on TikTok or YouTube | `hashtag` | Popular videos of any age. Check the date. |
| A keyword on Reddit or TikTok | `mentions` | Open listening. The only two networks with keyword search. |
| A subreddit | `channel` | What a community cares about this week. |

LinkedIn, X and Instagram have no keyword search. Say so when the user asks
for "everything about a topic" there.

### Cost and order

- One call per platform and term. A call that names many platforms can time
  out. Retry a failed platform once.
- Read the live cost per platform from `get_account`. LinkedIn and Facebook
  cost more than the others.
- Add up the plan before you start. Over the budget: drop the least useful
  lookups first (hashtags before named accounts), or ask.

### Picking ideas

For each watched account, compare a post's reactions with that account's own
usual level, not with other accounts. A post at several times the usual level
is a signal. Note for each signal: the idea in one line, the format (text,
image, carousel, short video, thread), the angle, the numbers, the link.

Drop anything that is on the "Never post about" list, anything that only works
because of who posted it and anything older than the user's time frame.

## Step 2: Draft

Write original posts for the brand. The signals from step 1 tell you which
ideas, formats and angles are working. They are not source text.

### Rules

- **Idea, not wording.** Restate the idea from scratch in the brand's voice.
  Never keep a sentence, a hook line or a distinctive phrase from the source.
- **No quotes and no reposts.** Do not quote, screenshot or embed someone
  else's post, and do not name the account in the draft.
- **No borrowed media.** Never reuse another account's image or video. If a
  draft needs media, describe what is needed and ask the user for a public
  link to their own file.
- **Only facts you were given.** Product claims, numbers and customer names
  come from the brand brief or the user. Otherwise leave `[FACT NEEDED: ...]`.
- **One draft per channel when the networks differ.** A LinkedIn post and an
  X post on the same idea are two texts. One call sends one text to all the
  channels it names, so different texts mean separate posts.

### Fit the network

Keep to what the brand brief says about voice and length. Where it is silent:
write the X version short enough to stand alone, open LinkedIn posts with the
point, and keep hashtags to a few that the listening step showed are in use.

Formats Juicer can send: a normal post everywhere; `Reel` or `Story` on
Instagram and Facebook; `Short` on YouTube; `Thread` on X. Reddit needs a
subreddit and Pinterest needs a board id, both from the user.

### The draft sheet

For each draft: number, channel, proposed time with time zone, format, the
text, media needed (or "none"), and the source link with one line on why that
idea was picked.

## Step 3: Ask

Send one message with all drafts. Then wait.

```
Content plan, week of [date]. Credits used for listening: [n] of [budget].

1. [Channel] · [day, time, time zone] · [format]
   [the full text of the post]
   Media: [none | needed: description]
   Why: [one line] [source url]

2. ...

Reply with the numbers to schedule, for example "1 and 3". Tell me what to
change on the others, or "none" to drop the plan.
```

### Reading the answer

- A yes names numbers. "Looks good" or a thumbs-up is not a yes: ask which
  numbers.
- An edit means a new draft with the same number. Show it again and wait.
- Silence is a no. Do not remind more than once.
- Media still missing on an approved draft: ask for the public link before
  scheduling that one. Schedule the others.

In an unattended run there is nobody to answer. Deliver the message and stop.
The scheduling happens in the next chat, after the user answers.

## Step 4: Publish

Only the approved numbers. Only the channels on the "Publish to" list.

### Scheduling

1. Call `list_publishing_channels` and take the channel ids from it. A channel
   that needs reconnecting cannot take a post: tell the user.
2. Call `create_publishing_post` once per approved draft with the text, the
   channel ids, the format where one applies and the time as ISO 8601 with a
   time zone offset, in the future. Leave the time out only if the user said
   "now".
3. Media are public http(s) links to the user's own files. Juicer fetches them
   when the post goes out, so the link has to stay reachable until then.
4. Sending is asynchronous. A created post shows each channel as pending. Do
   not report it as published.

### When Juicer refuses

Report the reason the tool returned, word for word, and what the user can do:

- A channel needs reconnecting: offer a connect link.
- A format the network does not have: offer the normal post.
- A time in the past or without an offset: fix the time and ask again.
- More than 50 X posts in 24 hours: say when the limit resets.
- The network's own refusal: show its reason. Do not rewrite the post to get
  around it without asking.
- Publishing is paused for a payment problem: say so. Do not retry.

### Changing a scheduled post

- New time: `reschedule_publishing_post`, after a yes. Only the time can
  change. Changed text is a new post: withdraw the old one, then create the
  new one, both after a yes.
- Withdraw: `delete_publishing_post`, after a yes. A post that already went
  out on Instagram or TikTok cannot be deleted from here; say so.

Keep the scheduled batch: each post id, channel and time. If your assistant can
keep notes or files, save it there. If not, list the ids in your reply so the
user can bring them back for the report.

## Step 5: Report

For each post in the last scheduled batch, call `get_publishing_post` and, for
posts that went out, `get_publishing_post_analytics`. If you have no saved
batch, call `list_publishing_posts` and ask the user which posts to report on.

```
Results, week of [date]

1. [Channel] · [day] · live: [url]
   [counts as the network reports them]
2. [Channel] · [day] · FAILED: [the network's reason]

Could not be measured: [networks that report no counts]

Repeat next week: [one line, tied to a number above]
Drop: [one line, tied to a number above]
```

Rules:

- Pinterest, Google Business Profile, Snapchat, Telegram and Threads report no
  counts through Juicer. List them under "Could not be measured".
- Counts refresh at most every fifteen minutes. Do not call again sooner.
- A failed channel can be sent again once with `retry_publishing_post`, after
  a yes. A channel that needs reconnecting has to be reconnected first.
- Compare each post with the brand's own earlier results, if you have them,
  not with other brands.
- No conclusion from one post. Say "one data point" when that is all there is.
