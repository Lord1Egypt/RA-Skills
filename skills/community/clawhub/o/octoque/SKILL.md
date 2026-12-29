---
name: octoque
description: Schedule and post one video, photo or text post to Instagram, TikTok, YouTube, LinkedIn, X, Facebook, Threads, Pinterest, Bluesky, Reddit and Google Business Profile with the Octoque CLI, each platform at its own golden hour. Use when the user wants to schedule, post, cross-post, draft, unschedule or retry social media posts, upload a video or photo for social, find the best time to post, or check views, likes and comments on their posts. Always confirm with the user before anything is sent.
license: MIT
compatibility: Needs Node.js 20.10 or newer, the octoque CLI (npm install -g octoque), an Octoque account and an API key.
metadata:
  homepage: https://octoque.com/developers/cli
  version: "0.1.1"
---

# Octoque

Octoque is a social media studio. This skill drives it through the `octoque` command-line tool: upload a video once,
send it to every connected platform with its own caption, and let each platform post at its golden hour.

## Rules (read first)

1. **Never send a post without the user's clear yes.** Commands that send something out (`posts create` without
   `--draft`, `posts schedule`, `posts retry`) print a summary and stop unless they get `--yes`. Show that summary to
   the user in plain words (caption, platforms, accounts, times, files) and only re-run with `--yes` after they say
   yes to that exact post. "Make a post about X" means draft it and ask; it does not mean send it.
2. **When unsure, make a draft.** `octoque drafts create ...` saves without sending. The user can finish it in the app
   or say "send it", and then you run `octoque posts schedule <id>` (which asks again).
3. **TikTok: never choose privacy for the creator.** TikTok requires the creator to pick who sees each post. Ask them:
   everyone, friends, followers or only me. Pass their answer with `--tiktok-privacy`. Comments stay off unless they
   ask for `--tiktok-allow-comments`.
4. **Use `--json` and read the result.** Every command takes `--json`. After sending, check each platform's `status`
   and `error_message` and tell the user what happened, including anything that didn't post.
5. **Never print, log or ask the user to paste the API key into the chat.** It lives in `OCTOQUE_API_KEY` or the
   saved login, nowhere else.

## Install

```bash
npm install -g octoque
octoque --version
```

## Log in

```bash
octoque auth status          # exit 0: ready; exit 3: no working key
```

If it says "Not logged in", ask the user to do one of these themselves (never paste the key for them):

- Run `octoque auth login` in their own terminal and paste a key (input is hidden). The key is saved for their user
  only (file mode 0600) in the OS config folder (`~/.config/octoque` on macOS and Linux, `%APPDATA%\octoque` on
  Windows).
- Or set `OCTOQUE_API_KEY` in the environment the agent runs in. This is the way for CI, cloud sessions and scheduled
  runs: a saved login on one computer doesn't exist in another environment.

Keys are made in the Octoque app under **Settings, Developers & AI**. For an agent, a key with `post.read` and
`post.write` only can make drafts but can never send; add `post.publish` only if the user wants the agent to schedule.
`octoque auth logout` deletes the saved key.

## Workflow

```bash
octoque auth status                       # 1. a working key?
octoque accounts list --json              # 2. what is connected (platform, handle, health)
octoque best-time --json                  # 3. optional: the next golden hour per platform
octoque posts create --caption "..." \
  --platforms instagram,tiktok,youtube \
  --media ./clip.mp4 --tiktok-privacy followers
                                          # 4. prints a summary and stops: show it to the user
octoque posts create ... --yes --json     # 5. same command with --yes, only after their yes
octoque posts get <post-id> --json        # 6. later: did each platform go live?
```

## Golden hour

Every platform's audience is online at a different hour. Golden hour is the next good time to post on each platform,
in the audience's time zone (from the audience regions set in Octoque, else the user's own zone). It starts from each
platform's typical peak and switches to the user's own best hour once their past posts have enough results. Instagram
accounts can also use when their followers are online.

`--when golden` is the default, so one post goes out at a different time on each platform. `octoque best-time` shows
the times first and what each is based on ("starting point", "from your results", "when your followers are online").

## Commands

All commands take `--json` (machine-readable output), `--base-url URL` (or `OCTOQUE_API_URL`; default
`https://api.octoque.com`) and `--help`.

### Accounts

```bash
octoque accounts list
octoque accounts list --json     # [{ "id", "platform", "handle", "health", "test", "reminder" }]
```

Platforms: `instagram`, `tiktok`, `youtube`, `linkedin`, `x`, `facebook`, `threads`, `pinterest`, `bluesky`, `reddit`,
`googlebusiness`. `health` other than `ok` means the user should reconnect that account in the app.

### Create and schedule a post

```bash
# Every connected account, each at its golden hour (the default)
octoque posts create --caption "New video is up"

# Chosen platforms, one video, a shorter caption for X
octoque posts create --caption "Full caption here" --platforms instagram,youtube,x \
  --media ./clip.mp4 --caption-for x="Short version for X"

# A set time (ISO 8601 with a zone), the next free queue time, or now
octoque posts create --caption "Launch" --platforms linkedin --when 2026-12-24T19:00:00+04:00
octoque posts create --caption "Launch" --platforms linkedin --when queue
octoque posts create --caption "Launch" --platforms linkedin --when now

# TikTok with the creator's own privacy choice
octoque posts create --caption "Day 3" --platforms tiktok --media ./day3.mp4 --tiktok-privacy everyone

# A carousel (repeat --media), a URL, or a file uploaded before (its id)
octoque posts create --caption "Before and after" --platforms instagram --media a.jpg --media b.jpg
octoque posts create --caption "Clip" --platforms youtube --media https://example.com/clip.mp4 --youtube-title "Clip"
octoque posts create --caption "Again" --platforms threads --media 3f2b9c0e5d7a4e1f9b8c6d5e4f3a2b1c

# Long caption from a file; any platform option
octoque posts create --caption-file caption.txt --platforms pinterest --media pin.jpg --option pinterest.board_id=123
```

| Option | What it does |
| --- | --- |
| `--caption TEXT` / `--caption-file PATH` | The caption |
| `--platforms a,b` | Only these platforms (default: every connected account) |
| `--accounts id,id` | Exact accounts (ids from `accounts list`), for two accounts on one platform |
| `--when golden\|queue\|now\|ISO` | When it goes out. Default `golden` |
| `--media FILE\|URL\|ID` | Video, photo or PDF, up to 1 GB. Repeat for a carousel |
| `--caption-for p=TEXT` | A different caption for one platform |
| `--youtube-title TEXT` | YouTube title (default: the caption's first line) |
| `--tiktok-privacy V` | `everyone`, `friends`, `followers`, `only_me`. Needed to send to TikTok |
| `--tiktok-allow-comments` | Comments on for TikTok |
| `--option p.key=VALUE` | Any platform option, e.g. `pinterest.board_id`, `reddit.subreddit` |
| `--draft` | Save only (same as `drafts create`) |
| `--idempotency-key KEY` | Re-running with the same key never makes a second post |
| `--yes` | Send after the user said yes |

The CLI checks before anything is uploaded or saved: caption length per platform (X 280, Bluesky 300, Threads 500,
Pinterest 800, Google Business Profile 1,500, Instagram and TikTok 2,200, LinkedIn 3,000, YouTube 5,000), platforms that
need a video or photo (Instagram, TikTok, YouTube, Pinterest), and the TikTok privacy choice. Read the error and fix the
command; don't guess around it.

Platform options for `--option p.key=VALUE` (lists and objects as JSON, e.g. `--option x.thread='["Part 2","Part 3"]'`):

| Platform | Keys |
| --- | --- |
| Every platform | `trim` (`start` or `end`: which part of a long video to keep), `cover` (`{"at_ms":1500}` or `{"media_id":"..."}`) |
| Instagram, Facebook, LinkedIn, YouTube, Threads | `first_comment` |
| Photos on most platforms | `alt_text` |
| X, Threads, Bluesky | `thread` (up to 9 more posts) |
| YouTube | `type` (`short` or `video`), `title`, `visibility` (`public`, `unlisted`, `private`), `made_for_kids`, `tags`, `playlist_id` |
| Instagram | `type` (`story`), `share_to_feed`, `collaborators` |
| Facebook | `type` (`story` or `reel`), `reel_title` |
| Pinterest | `board_id`, `link`, `title` |
| Reddit | `subreddit`, `title`, `nsfw`, `spoiler`, `link` |
| LinkedIn | `document_title` (PDF posts), `no_preview` |
| Google Business Profile | `kind` (`update`, `event`, `offer`) |

Unknown keys are dropped by the API; a bad value comes back as a plain message.

If a network error hides whether a post was made, run the same command again with the same `--idempotency-key`: it
returns the post that already exists instead of making a second one.

### Drafts

```bash
octoque drafts create --caption "Idea for Friday" --platforms instagram,tiktok --media ./friday.mp4
octoque drafts list
octoque posts schedule <post-id>                 # send a draft at golden hour (asks first)
octoque posts schedule <post-id> --when queue
```

### Check, retry, unschedule

```bash
octoque posts list --status scheduled            # draft, scheduled, published, failed, partial (comma-separated)
octoque posts list --search "launch" --limit 10
octoque posts get <post-id> --json               # each platform: status, time, url, error_message
octoque posts retry <post-id>                    # try the failed platforms again (asks first)
octoque posts cancel <post-id>                   # unschedule; anything already live stays live
```

Statuses: Draft, Scheduled, Posting, Live (`published`), Didn't post (`failed`), Partly live (`partial`), Unscheduled
(`cancelled`). A failed platform has a plain `error_message` that says what to do; tell the user, and retry only
after they fix the cause (or if it says to try again).

### Media

```bash
octoque media upload ./clip.mp4                  # prints the file's id; MP4, MOV, JPG, PNG, WebP or PDF, up to 1 GB
octoque media upload https://example.com/a.jpg   # downloaded, then uploaded
octoque media list
```

`posts create --media` uploads for you, so a separate upload is only needed to reuse one file in several posts.

### Best time and results

```bash
octoque best-time
octoque best-time --platforms instagram,tiktok --json
octoque analytics --days 28                      # totals, change vs the period before, per platform, best posts
octoque analytics post <post-id>                 # views, likes, comments, shares per platform
```

Platforms report numbers a few hours after a post goes live, so a new post shows zeros at first.

## Exit codes

`0` done · `1` the request failed (message says why) · `2` the command was wrong, or it needs `--yes` · `3` no
working API key. With `--json`, errors print as `{"error": {"code", "message"}}` on stdout.

## Limits

- Plans: every paid plan and the 7-day free trial include the API. Plan limits (accounts, posts, X posts) apply.
- Files: up to 1 GB each. Each platform's own length and format rules still apply; the error says what to change.
- Not yet in the CLI: comments and DMs, connecting new accounts (do that in the app), webhooks.

## More

- CLI docs: https://octoque.com/developers/cli
- API reference: https://octoque.com/docs/api
- MCP server (for apps that use MCP instead of a shell): https://octoque.com/mcp
