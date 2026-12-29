---
name: instagram-unfollowers-data-export
description: Find who doesn't follow you back on Instagram from your own data download, track new and lost followers, and turn Instagram or Facebook exports into readable HTML and CSV, offline.
summary: "Instagram not following back checker: find who doesn't follow you back, track new and lost followers, and read your Instagram or Facebook data download as HTML and CSV, with no login."
version: "1.0.1"
license: MIT
tags: ["social-media", "personal", "data", "file-conversion", "privacy", "productivity"]
keywords: ["instagram not following back", "instagram unfollowers", "who unfollowed me on instagram", "instagram data download", "instagram followers export", "instagram json viewer", "facebook data export", "messenger chat export", "instagram dm export", "facebook friends list export"]
use_cases:
  - "Find who doesn't follow me back on Instagram"
  - "See who unfollowed me since my last Instagram download"
  - "Read my Instagram data download without the broken characters"
  - "Save my Instagram DMs and Messenger chats as readable pages"
  - "Export my Facebook friends list and posts to a spreadsheet"
---

# Instagram not following back checker and data export viewer

Works on the file Instagram or Facebook gives you under "Download your information", so there's no login, no
password and no third-party app touching the account (follower-tracking apps that log in often get accounts
challenged or locked). Runs offline with the standard library.

- **Reads**: the export `.zip` (one or several parts), the unzipped folder, or single files; JSON or HTML; every
  layout Meta has used (split `followers_1.json`, `followers_2.json`, the newer `following.json` without usernames in
  `value`, the older `relationships_followers` files). Repairs Meta's broken accents and emoji ("CafÃ©" becomes "Café").
- **Follow check**: not following you back, fans (follow you, you don't follow them), mutuals, with profile links and
  follow dates. With `--compare` and an earlier export: new followers, lost followers, who you started and stopped
  following. Facebook: friends, removed friends, and friends gone since the earlier export.
- **Also lists**: pending follow requests you sent, recently unfollowed, close friends, blocked, restricted.
- **Content**: posts, reels, stories and Facebook posts (gallery page with photos, `posts.csv`), comments, likes,
  and Instagram DMs and Messenger chats (one page and CSV per conversation, photos in place, unsent messages and calls
  marked), including Messenger's end-to-end encrypted "secure storage" download.

## Steps

1. **Get the export.** If they don't have it, give the steps in `references/requesting.md`. For the follow check
   alone, "Followers and following" in **JSON**, date range **All time**, is enough and arrives in minutes.
2. **Run it.**
   `python scripts/meta_export.py instagram-export.zip --out ig`
   - Changes since last time: `--compare older-export.zip` (keep each export; the comparison needs two).
   - Several part zips: list them all. Only some sections: `--only people` (or `posts,comments,likes,messages`).
   - Messages: `--me "Their name as shown in chats"` puts their messages on the right. `--tz Europe/London` for
     local times (default UTC). `--no-media` skips copying photos.
3. **Read `report.md` first**, then open `index.html`. Main files: `not-following-back.csv`,
   `fans-you-dont-follow-back.csv`, `mutuals.csv`, `changes/*.csv`, `people/*.csv`, `posts.csv`, `messages/`.
   Each people CSV's last column is the date Meta recorded for that relationship, named for what it means:
   `you_followed_on` (following, not following back, mutuals, started/stopped following), `followed_you_on`
   (followers, fans, new/lost followers), `friends_since`, `requested_on`, `unfollowed_on`, `blocked_on`,
   `added_on` or `date`. Dates (CSV and HTML) follow `--tz`; HTML-format exports have no dates.
4. **Explain the limits** in `report.md` before they act on the lists: renamed, deactivated and blocked accounts can
   look like unfollowers, and the lists are as of the export date.

## Rules

- Never ask for or use their password or log in for them; the export is the only input.
- Don't unfollow, block or message anyone for them. Give the list; they decide.
- Messages and comments include other people's words and photos: share only what they ask for.
- Don't present the counts as reach or engagement analytics; the export has no likes received or impressions.

## Files

- `scripts/meta_read.py`: finds and reads the export's files (zip parts, folders, JSON, HTML) and fixes the text.
- `scripts/meta_export.py`: the command; follow check, comparison, CSVs, report.
- `scripts/meta_html.py`: `index.html`, conversation pages and `report.md`.
- `references/requesting.md`: how to request the download on Instagram and Facebook, and what's in it.
- `examples/small_account/`: an invented unzipped Instagram export and what the command prints.

## Works well with

Other skills by the same author, on Agensi:
- **WhatsApp Chat Export to PDF, HTML and CSV**: the same for WhatsApp chats.
- **Google Takeout Photos Fixer: Restore Dates and GPS**: for photos downloaded from Google.
