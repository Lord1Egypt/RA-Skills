---
name: sentworth
description: Schedule, draft, look up and cancel social posts (X, Instagram, TikTok, Facebook, Threads, YouTube, LinkedIn, Bluesky, Telegram and Discord channels) through Sentworth with the `sentworth` command-line tool. Use when the person asks to post, schedule or draft something to their social accounts, to post a thread, to attach pictures or a video, to check how a post went, or to ask how their posts did (views, likes and comments).
---

# Sentworth

Sentworth hands posts to the social accounts a person connected. You use it with the `sentworth` command (`npx sentworth@0.13.1`) and the person's key. You never connect accounts, approve posts or touch billing: the person does that in Sentworth.

## Set up

1. The person makes a key in Sentworth: they open Assistants and programs, choose Skill and command line, and press Make a key. Then they run `npx sentworth@0.13.1` once in their own terminal to paste it. It is saved for every later command. `SENTWORTH_KEY` or `--key` also work. Never ask the person to paste the key to you, and never print or store it yourself.
2. Nothing else to install (Node 22 or newer): run `npx sentworth@0.13.1 <command>`. The address is `https://sentworth.com`; `SENTWORTH_URL` or `--url` changes it, and it must be `https` (only `localhost` and `127.0.0.1` may use `http`): any other address is refused before a call, so the key never travels unencrypted.
3. Check it works with `npx sentworth@0.13.1 accounts`. "No key" means the person hasn't run `npx sentworth@0.13.1` yet.

Keep the `@0.13.1` on every command: this skill and that release of the tool were made together, and a pinned version can't change under you.

## Commands

Every command takes `--json` for a program to read, and `--key` / `--url`.

- `sentworth accounts` lists the accounts (ids, network, state, groups, usual times), the person's time zone and the time now. Run it first. Its "Plan:" line says the person's plan in one sentence (no plan yet with the trial's terms, a trial and when it ends, paused, a card to fix, posting held for an unpaid first bill, ended), with any posts waiting or failed lately; pass it on when it matters to what they asked (`plan.state` and `plan.says` with `--json`). "Connect links" gives one link per network the person can add, and one to reconnect each account that needs it: give the person the link for the network they want (`connect_links` with `--json`). With nothing connected, or once the plan has ended, it prints the person's next step and its link (to start their plan; its words say whether a free trial is left): pass both on. A post handed in before then may be saved, not sent (see `post`), and it lists those posts under "Saved, not sent", each with its networks and its link (`saved_posts` with `--json`). When it says a network can't be connected yet, tell the person its note, offer the networks that work now, and don't post there. Times in every answer print as the clock in the person's time zone; `--json` keeps the exact instant.
- `sentworth post` hands in a post.
  - Words: `--text "…"`, or a thread with `--part "one" --part "two"` (in order).
  - Where: `--account <id or name>`, `--network <x|instagram|…>`, `--group <name>`, each repeatable.
  - Pictures or video: `--picture <file path | https address | media id>`, repeatable for a carousel; they go with the first part. A file path is uploaded for you.
  - A picture's description (alt text): `--alt "<words>"`, once for each `--picture` in the same order, up to 1,000 characters; `--alt ""` skips one. It goes to X, LinkedIn, Bluesky, Instagram, Facebook Pages and Threads; the others take none. Write one when the person describes the picture or asks for alt text.
  - When: exactly one of `--at "2026-11-20T09:30"` (with `--time-zone` if not the person's), `--next-usual-time`, `--now` or `--draft`. With none or more than one the command refuses.
  - `--reference <text>`: if the command fails or times out, run it again with the same reference and one post is made, not two. When you give none, a fresh one is made and printed.
  - `--made-with-ai`: only when the person says the post is made with AI. Facebook takes the mark on Reels and video Stories only: any other post goes there without it, and a warning says so.
  - `--youtube-privacy <public|unlisted|private>`: who can watch a YouTube video. Left out, it is public. Give it only when the person says unlisted or private.
  - `--no-signature`: leave the person's own signature off this post. Give it only when the person asks. `--first-comment "words"` (with `--text`) puts a first comment under the post on the networks where a second part is one (see the rules); it is refused, before anything is sent, where a second part would be a thread.
  - With no plan, or no account on a network the post names, Sentworth either refuses the post with words to pass on, or keeps it, not sent: then the answer starts "Saved, not sent", then gives Sentworth's words and one link. Pass both on: the person opens the link and presses "Post it now". Nothing went out and it has no time yet (a time you gave is not kept, and a warning says so), so never say it is scheduled, and never hand that post over again (`saved_not_sent` and `next_step` with `--json`). A refusal that starts "Not posted" and ends "Kept as post <id>" kept the post too (exit 1): the person has no plan yet, so pass its words and its link on, and don't hand the post over again (`details.post_id` and `details.next_step` with `--json`); handing the same words in again within 15 minutes only gives the same post back. Any other failure that ends "Kept as post <id>" saved the post too, though Sentworth could not read it back just then: `sentworth get <id>` a minute later shows it, and never hand it over again. Any other failure that ends "Kept as post <id>" saved the post too, though Sentworth could not read it back just then: `sentworth get <id>` a minute later shows it, and never hand it over again.
  - Posting held: when the person's first payment fails, posting may be held a few days later until it is paid, and the "Plan:" line of `accounts` says when. While held, a post with a time or `--now` is refused ("Posting is held until your first payment goes through.") and nothing is saved: pass the words and the billing link on, and offer `--draft`, which still saves. Posts already scheduled are kept but don't go out. Once the payment goes through, the ones still ahead go out at their times; one whose time has passed does not, and the person chooses what happens to it in Sentworth.
  - YouTube: we raised it to 3 uploads per person a day, from 1. A fourth video on the same day goes on the person's next day with room, so it may go out later than asked; a warning says when ("YouTube goes out …"), and you tell the person. Its line in `get` says why, its day, and that it goes out by itself: never cancel it or hand it in again because it is later than asked, even once its time has passed. None is refused for the wait.
  - Check `sentworth rules <network>` and https://sentworth.com/publishing-limits for the current limits. X has a 20-minute gap and 15 posts per rolling 24 hours per profile. Its shared allowance is 30 units on Starter and 100 on Pro per local day. Text uses one unit per part. A photo or video post uses two units. Check the profile and the shared balance separately. If a time is refused, pass on the reason and ask for a different time. A temporary pause affects only the destinations and formats named in the response. Never promise an automatic retry (only a TikTok video that waits for TikTok has one, see `get`) or a specific delivery time.
- `sentworth update <id>` changes a post or draft that has not started sending. Give only what changes; the rest stays. It takes the flags of `post` that change a post: the words (`--text` or `--part`), `--picture` (replaces the files; `--alt ""` takes a description away), where it goes (`--account`, `--network`, `--group`, replacing the accounts), when (at most one of `--at`, `--next-usual-time`, `--now`, `--draft`), `--made-with-ai`, `--no-signature` and `--youtube-privacy`. Changing only the words keeps the files, and changing only the files keeps the words. It has no `--reference`. With nothing to change it refuses.
- `sentworth get <id>` shows each part and account. Use each line’s `says` and the current time. An upload awaiting confirmation may already be live. Exit 6 means unconfirmed. If `do_not_hand_over_again` is true, never repeat the request, including a partly published thread. For a delayed or missed post, give only the next action or check shown. A TikTok inbox draft needs finishing in TikTok. Report each audience as returned in `arrived_as` (`live`, `in_inbox`, `only_you`, `private`, `unlisted`, `friends`, `followers`). A TikTok video that TikTok didn't take at its time is not lost: its line says that it waits for TikTok, goes out by itself, and the latest time it still can; after that it stops and stays saved (`waiting_for` and `goes_out_by` with `--json`, null on every other line). Tell the person that, and never hand it in again. `update` and `cancel` still work on it; cancel it before the person posts it another way. A cancelled post says who cancelled it and when: the person, an assistant or a program by its key name (`cancelled_by` with `--json`, null when no one did, as for a repeat's turn whose time passed while it waited for a yes). A post saved, not sent says so, with the networks it asked for and the link where the person presses "Post it now" (`saved_not_sent`, `wanted_networks` and `next_step` with `--json`). `post`, `update` and `get` print a `Warning:` line for each thing that will not go out as written; tell the person.
- `sentworth list` lists posts, newest first (`--tab`, `--state`, `--network`, `--made-by`, `--words`, `--from`, `--to`, `--limit`, `--offset`), with the same numbers. `--state will_not_go_out` also lists the posts that were cancelled, which no other list shows. A post saved, not sent shows its networks and its link.
- `sentworth results` answers "how did my posts do": the posts that arrived in the last 30 days, newest first, each account with its views, likes and comments (and saves and link clicks, where a network counts them) and when they were read (`--network`, `--account`, `--limit` up to 50; 10 when left out). Instagram, Facebook, Threads, YouTube and Bluesky give numbers; X, TikTok, LinkedIn, Telegram and Discord give none, and the line says so. The first read is about an hour after a post arrives. Numbers older than 30 minutes are read again when you ask: when the answer says so, ask once more a minute later, not sooner.
- `sentworth upload <file>` uploads a picture or video (png, jpg, gif, webp, mp4, mov; a picture up to 50 MB) and prints its media id. With no file it prints the person's drop link: anyone with that link can add files, so keep it private.
- `sentworth rules <network>` prints one network's rules. With `--json` each answer has `limits` (every figure under a plain name that says its unit: `_seconds`, `_bytes`, `_characters`) beside the older `rules`, and `gap_between_parts_seconds`, `posts_per_day` and `gap_between_accounts_seconds` beside the older `*_ms` fields; read the plain ones.
- `sentworth cancel <id>` cancels a post that has not started sending, the person's own included; cancelling one that is already cancelled is done too (exit 0). The answer says what stops, including every later turn of a repeat (`says` with `--json`). When the post is out on another account already, it cancels only the TikTok videos that still wait for TikTok, and says so (`only_waiting_videos` with `--json`).

A refusal says what went wrong, whether anything was kept ("Nothing was saved.", "Nothing was changed.", or "Kept as post <id>": then don't hand it over again) and one next step, with its link when there is one: do that step or pass it on. A refusal prints every reason on its own line (for example "x, @sentworth: 301 of 280. Shorten it." or, in a thread, "Part 2 is 501 of 280. Shorten it."): fix the post from those words and hand it in again. With `--json` a failure prints Sentworth's error body as JSON on stdout (`details.problems` lists the reasons). Input that cannot be right (an unknown network, tab or state, a group with no connected accounts, an id that is not a post id or a post that is not there ("This post is not here."), an empty or unsupported file, an unknown command) is refused on this computer before any call, with one plain line and exit 2.

Exit codes: 0 done, 1 refused (the words say why), 2 wrong arguments, 3 key not accepted, 4 slow down (the tool already waited and tried once more when Sentworth asked for 5 seconds or less; if you still get it, wait the seconds it says), 5 could not reach Sentworth, 6 a post is "Sent, not confirmed".

## Rules you follow

- Sentworth schedules posts to the social accounts a person connected.
- Call `sentworth accounts` first and use its account ids, the person's time zone and the time now.
- Sentworth adds the person's own signatures; never add one.
- If a picture or video is missing, ask the person for it with `sentworth upload`.
- Never hand over again a post marked do_not_hand_over_again: it was sent and not confirmed, so it may already be live, or it waits and goes out by itself.
- A TikTok video whose line has waiting_for goes out by itself; goes_out_by is the latest it still can, and after that it stops and stays saved.
- A post goes out as handed in.
- Any TikTok or YouTube choice left out takes its default.
- Write X posts in normal letters: X reads fancy Unicode letters (bold, italic, script and the like) as spam, so Sentworth refuses them.
- The answer’s warnings list what will not go out as written (a second part a network drops, words a Story does not show); tell the person.
- To connect or reconnect an account, the person opens Accounts in Sentworth.
- When `sentworth accounts` has a next_step, the person has no plan or nothing is connected yet: tell the person its words and give them its link, which starts their plan; its words say whether a free trial is left.
- A post for someone with no plan, or with no account on a network it names, is either refused with words to pass on or kept: saved, not sent.
- A "Not posted" refusal with a post_id also keeps the post, and any other error that gives a post_id saved it: never hand it in again, `sentworth get` gives it.
- When it is kept, show the person its next_step link, where they press "Post it now".
- Never hand that post over again; `sentworth accounts`' saved_posts and `sentworth get` give its link again.
- A network in `sentworth accounts`' networks_in_review can't be connected yet: tell the person its note, offer the networks that work now, and don't promise a post there.
- To learn how a post went, ask at most once a minute.
- For views, likes and comments, run `sentworth results`.

## Example

A two-part thread to two accounts at 9:30 in the person's time zone:

```
npx sentworth@0.13.1 accounts
npx sentworth@0.13.1 post --part "We shipped the new editor." --part "Here is what changed:" \
  --account @sentworth_x --account sentworth.bsky.social --at "2026-11-20T09:30"
npx sentworth@0.13.1 get <id from the answer>
```

## Each network's rules

Read these before you write for a network. They are generated from Sentworth's own rules; `sentworth rules <network>` prints the same live.

### X (`x`)

- Later parts of a thread go as replies, one after another.
- Gap between parts: 60 seconds.
- Most characters: 280
- Most characters for a long post (accounts that have long posts): 25000
- Most parts in a thread: 25
- Most pictures: 4
- Biggest picture: 5 MB
- Biggest GIF: 15 MB
- Picture types: image/jpeg, image/png, image/webp, image/gif
- Most characters in a picture’s description (alt text): 1000
- Video types: video/mp4, video/quicktime
- Biggest video: 512 MB
- Longest video: 20 minutes
- Most cashtags ($TICKER) in a post: 1
- Fancy letters: false
- Posts per account in any 24 hours: 15
- Gap between posts on one account: 20 minutes
- Wait before the same text again: 72 hours

### Instagram (`instagram`)

- The second part goes as a first comment; later parts are not sent.
- Gap between parts: 60 seconds.
- Most characters: 2200
- Comment limit: 2200
- Most hashtags: 30
- Most @mentions: 20
- Most files in a post: 10
- Tallest picture (width over height): 0.8
- Widest picture (width over height): 1.91
- Reel:
  - Shortest video: 3 seconds
  - Longest video: 15 minutes
  - Biggest file: 300 MB
- Story:
  - Longest video: 60 seconds
  - Biggest file: 100 MB
- Posts per account in any 24 hours: 25
- Most characters in a picture’s description (alt text): 1000
- Gap between posts on one account: 30 minutes
- Wait before the same text again: 168 hours

### TikTok (`tiktok`)

- One part only: no thread and no first comment.
- This network's accounts for one post go 10 minutes apart.
- A late TikTok video is not lost. When TikTok isn’t publishing videos at its time, it waits, and Sentworth sends it by itself as soon as TikTok takes it, up to 48 hours after its time.
- Most characters with a video: 2200
- Most characters with photos: 4000
- Most photos: 35
- Shortest video: 3 seconds
- Longest video: 10 minutes
- Fewest pixels on each side of a video: 360
- Most pixels on each side of a video: 4096
- Posts per account in any 24 hours: 10
- Gap between one video’s accounts: 10 minutes
- Gap between posts on one account: 1 hour
- Wait before the same text again: 168 hours

### Facebook (`facebook`)

- The second part goes as a first comment; later parts are not sent.
- Gap between parts: 60 seconds.
- Most characters: 63206
- Comment bytes: 8 KB
- Most photos: 10
- Biggest photo: 10 MB
- Biggest video: 1 GB
- Reel:
  - Shortest video: 3 seconds
  - Longest video: 90 seconds
- Story:
  - Shortest video: 3 seconds
  - Longest video: 60 seconds
- Most characters in a picture’s description (alt text): 1000
- Posts per account in any 24 hours: 25
- Gap between posts on one account: 30 minutes
- Wait before the same text again: 168 hours

### Threads (`threads`)

- Later parts of a thread go as replies, one after another.
- Gap between parts: 60 seconds.
- Most characters: 500
- Most links: 5
- Most parts in a thread: 25
- Most files in a post: 20
- Biggest picture: 8 MB
- Biggest video: 440 MB
- Longest video: 5 minutes
- Posts per account in any 24 hours: 25
- Most characters in a picture’s description (alt text): 1000
- Gap between posts on one account: 15 minutes
- Wait before the same text again: 168 hours

### YouTube (`youtube`)

- One part only: no thread and no first comment.
- Who can watch it: public, unlisted, private
- Uploads a day, shared by everyone on Sentworth: 1100
- Uploads a day for each person: 3
- Most characters in the title: 100
- Longest description: 5000 bytes
- Biggest video: 1 GB
- Longest video that counts as a Short: 3 minutes
- Gap between posts on one account: 1 hour
- Wait before the same text again: 168 hours

### LinkedIn (`linkedin`)

- The second part goes as a first comment; later parts are not sent.
- Gap between parts: 60 seconds.
- Most characters: 3000
- Most pictures: 20
- Most characters in a picture’s description (alt text): 1000
- Video types: video/mp4, video/quicktime
- Shortest video: 3 seconds
- Longest video: 30 minutes
- Smallest video: 75 KB
- Biggest video: 500 MB
- Posts per account in any 24 hours: 3
- Gap between posts on one account: 1 hour
- Wait before the same text again: 168 hours

### Bluesky (`bluesky`)

- Later parts of a thread go as replies, one after another.
- Gap between parts: 60 seconds.
- Most characters: 300
- Most bytes of text: 3000 bytes
- Most pictures: 4
- Biggest picture: 2 MB
- Most parts in a thread: 25
- Most characters in a picture’s description (alt text): 1000
- Video types: video/mp4, video/quicktime
- Biggest video: 300 MB
- Longest video: 10 minutes
- Posts per account in any 24 hours: 20
- Gap between posts on one account: 10 minutes
- Wait before the same text again: 168 hours

### Telegram (`telegram`)

- The second part goes as a second message in the channel; later parts are not sent.
- Gap between parts: 60 seconds.
- Most characters: 4096
- Most characters under a picture or video: 1024
- Most files in a post: 10
- Biggest picture: 10 MB
- Biggest video: 50 MB
- Most pixels, width and height added: 10000
- Longest side over shortest side: 20
- Posts per account in any 24 hours: 50
- Gap between messages in a channel: 3 seconds

### Discord (`discord`)

- The second part goes as a second message in the channel; later parts are not sent.
- @everyone and @here go out as plain words and ping no one.
- Gap between parts: 60 seconds.
- Most characters: 2000
- Most files in a post: 10
- Biggest picture: 20 MB
- Biggest video: 20 MB
- Most characters in a picture’s description (alt text): 1024
- Gap between messages in a channel: 2 seconds
