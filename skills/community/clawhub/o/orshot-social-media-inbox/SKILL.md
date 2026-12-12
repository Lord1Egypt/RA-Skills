---
name: orshot-social-media-inbox
description: "Social media inbox for agents with Orshot: answer comments, reviews and DMs from one list of what nobody has answered yet across Instagram, Facebook, Threads, YouTube, LinkedIn, Bluesky, Reddit, TikTok and Google Business reviews, plus direct messages on Instagram, Messenger, WhatsApp, TikTok and Telegram. Sorts them, drafts replies in the brand's voice, sends only the ones the user approves, hides spam, marks conversations done, and turns the questions people keep asking into the next post. Use when: \"reply to my comments\", \"which DMs are waiting\", \"answer my Instagram comments\", \"draft replies to my reviews\", \"hide the spam\", \"check my inbox every morning\", \"what are people asking us\", \"manage my social media inbox\", \"reply to comments from n8n or the API\". NOT for making or scheduling posts (use orshot-social-media-content or orshot-social-media-scheduler) or for analytics alone (use orshot-social-media-scheduler)."
homepage: https://orshot.com/agents/skills/social-media-inbox
license: MIT
metadata:
  author: Orshot
  version: "1.0.2"
  mcp-server: orshot
  openclaw:
    emoji: "💬"
    homepage: https://orshot.com/agents/skills/social-media-inbox
    primaryEnv: ORSHOT_API_KEY
    requires:
      env: []
      bins: []
    envVars:
      - name: ORSHOT_API_KEY
        required: false
        description: Orshot API key. For REST calls from the user's own code. Not needed over the hosted MCP server with OAuth.
---

# Orshot Social Media Inbox: answer comments, reviews and DMs

Posting is half the job. The comments, reviews and messages a post brings in are where followers turn into customers, and the platforms reward accounts that answer. This skill clears the backlog in one conversation: it lists what nobody has answered, sorts it, drafts every reply in the brand's voice, and sends only what the user approves.

Everything here works on the accounts the workspace already connected for posting. Connecting accounts and their limits: the `orshot-social-media-scheduler` skill.

## What people ask for

- "Which comments haven't we answered this week?"
- "Draft replies to the open Instagram comments. Keep them short and friendly."
- "Answer the Google reviews. Thank the good ones, offer help on the bad ones."
- "Which DMs are waiting? Read the one from Sam and draft a reply."
- "Hide the spam on yesterday's post."
- "Check the inbox every morning and tell me what needs me."
- "What are people asking us about the most?"

## Tools

| Job | Tool |
| --- | --- |
| comments, mentions, reviews | `orshot_list_social_comments` (open by default; filter by kind, platform, account, post, words) |
| reply in public, or privately as a DM | `orshot_reply_social_comment` (`private: true` for a DM to the commenter) |
| hide, unhide, like, unlike, resolve, reopen, delete | `orshot_moderate_social_comment` |
| DM conversations | `orshot_list_social_conversations` (open by default; `unread: true` for new ones) |
| read one conversation | `orshot_get_social_conversation` |
| send a DM | `orshot_send_social_message` |
| mark done or read | `orshot_update_social_conversation` |
| which account is which | `orshot_list_social_accounts` |
| the posts the comments are on | `orshot_list_social_posts`, `orshot_get_social_post` |
| voice and facts | `orshot_get_brand_kit`, the user's website |

Over REST the same actions are `/v1/social/community` and `/v1/social/conversations`: https://orshot.com/docs/publish/community.md and https://orshot.com/docs/publish/inbox.md.

## Step 1: gather

1. `orshot_list_social_comments` with the default (open) state, and `orshot_list_social_conversations` with the default (open). Narrow by platform or account when the user named one. Follow `nextCursor` only while the items are still inside the period the user asked about.
2. Read each DM thread you will answer with `orshot_get_social_conversation`. A preview is not enough to answer from.
3. Note every item's `can` block (comments) and `replyWindow` (DMs). Offer only the actions they allow.

Empty lists mean nothing is waiting. Say so in one line and stop. Do not invent work.

## Step 2: sort

Put every item in one group and show the counts first:

| Group | What it is | Default action |
| --- | --- | --- |
| **Needs the user** | complaints, refunds, orders, anything legal, medical or about money, a question only they can answer | Draft a holding reply, flag it. Never answer the substance yourself |
| **Questions** | price, stock, shipping, hours, how-to, "link?" | Draft an answer from the brand kit, the website or the post itself. A fact you cannot find is a question for the user, not a guess |
| **Praise and reactions** | thanks, emojis, tags of friends | A short, specific reply, or a like where `can.like` is true |
| **Reviews** | Google Business and other reviews | Thank by name for good ones. For bad ones: acknowledge, offer a next step off the thread, no arguing |
| **Spam and abuse** | links, scams, bots, slurs | Propose hide. Delete only when the user says delete |

## Step 3: draft

- One draft per item, in the brand's voice: read `orshot_get_brand_kit` and a few of the account's own captions first. Match the commenter's language.
- Short: one or two sentences for comments, a little more for DMs. Use the person's name when it is shown. No "Great question!", no hashtags, no links unless they asked for one.
- Answer what they asked. If the honest answer is "I don't know", the draft asks the user.
- A reply can carry a picture where `can.attach` is true, and a DM can carry an image, video or file: a render made with Orshot (a size chart, a price card, a how-to) answers a repeated question better than text. Render it first, then attach the render URL.
- Private reply (`can.privateReply`, Instagram and Facebook, once per comment within 7 days) when the answer is personal: an order, an address, a price for them.

Show the drafts as a numbered list grouped as in step 2: the platform, who wrote, what they wrote (shortened), your draft. Ask which to send.

## Step 4: send, only with a yes

- Send exactly the drafts the user approved, with their edits. "Send all" covers the list they just saw, nothing added after.
- Comments: `orshot_reply_social_comment`. DMs: `orshot_send_social_message`. Both reach a real person at once and cannot be recalled.
- A DM outside its reply window is refused by the platform. Say when the window closed and that the person can be answered from the dashboard (Instagram and Messenger allow a person up to 7 days) or when they write again. Do not try another route.
- After sending: resolve items that need nothing more, mark handled conversations done with `orshot_update_social_conversation`, and hide approved spam with `orshot_moderate_social_comment`.
- Report in three lines: sent, waiting on the user, hidden.

## Step 5: turn the inbox into content

The questions people ask in comments and DMs are the best brief for the next post. After a sweep, offer once:

- The three most asked questions this week, each as a post idea ("We get asked about shipping a lot: a carousel that answers it").
- Make the first one now with `orshot-social-media-content` or `orshot-carousel`, and save it as a draft.

## Keep it going

"Check my comments every morning" is a schedule, not a chat. Set it up like an `orshot-autopilot` job, with one rule that never bends: **a scheduled run never sends**. Each run gathers, sorts and drafts, then reports what is waiting and which items need the user, with the drafts ready to approve in the next chat. Sending stays a person's yes.

For a help desk, a CRM or an n8n, Make or Zapier flow, the workspace webhooks `social.comment.received`, `social.review.received` and `social.message.received` push new items as they arrive: https://orshot.com/docs/api-reference/workspace-webhooks.md.

## Safety

- Never send a reply or a DM without the user's yes for that draft or for the list it was shown in.
- Never delete without the word delete from the user. Hide is the default for spam, and it can be undone.
- Never promise a refund, a discount, a date or a fix the user has not confirmed.
- Never share one person's details with another, and never paste a DM into a public reply.
- Replies, private replies, DMs and deletes are sensitive writes: the client asks the user before each one. That prompt does not replace showing the draft first.
- Owners and admins can reply and moderate. A member's sweep stops at drafts: say so and hand the drafts over.

## Gotchas

1. X is posting only: no comments or DMs from X here.
2. A comment can be answered once privately, within 7 days, on Instagram and Facebook only. `can.privateReply` says if it is still possible.
3. Reading a conversation does not mark it read. Mark it read with `orshot_update_social_conversation` once it is handled, not before, so the user still sees what is new.
4. A done conversation opens again by itself when the person writes. Do not reopen it by hand.
5. Lists show Orshot's stored copy. A comment deleted on the platform a minute ago can still show; if a reply fails because the comment is gone, resolve it and move on.
6. Large backlogs: work through one platform or one account at a time, newest first, so the user approves in batches of 10 to 20.

Related skills: `orshot` (connection, REST), `orshot-social-media-scheduler` (accounts, posting, analytics), `orshot-social-media-content` and `orshot-carousel` (posts made from what people ask), `orshot-autopilot` (scheduled runs).
