# Social research: finding topics and studying formats

Use these three tools to find what people are talking about (topics, questions, comments) and to study how other shorts are built (hook, length, pacing). Read-only: never post, like, comment, follow or message from any of them. Research only: never put someone else's video, audio or words into an episode.

## Which tool for what

| Need | Tool | Command |
|---|---|---|
| A video's metadata, transcript or a reference copy to study | yt-dlp | see below |
| Search or read Reddit, YouTube, X, Facebook, Instagram, GitHub, the web | Agent-Reach | `agent-reach <channel> <action> ...`, `agent-reach read <url>` |
| Bulk or structured data no free route gives (all comments of a post, a hashtag feed, profile stats) | An Apify actor from the [social-media-scraping-apis](https://github.com/cporter202/social-media-scraping-apis) list | a request to Apify, see below |

Try them in that order. Apify costs money per run and per result; use it only for a named gap, with a small `limit`.

## Install (once per computer)

- [uv](https://docs.astral.sh/uv/) installs both CLIs in their own environments.
- yt-dlp: `uv tool install "yt-dlp[default,curl-cffi]"`. YouTube needs a JavaScript runtime: check `deno --version` (install deno if missing). `curl-cffi` adds browser impersonation, which some sites need.
- Agent-Reach ([repo](https://github.com/Panniantong/Agent-Reach), MIT): `uv tool install https://github.com/Panniantong/Agent-Reach/releases/latest/download/agent-reach.zip`, then `agent-reach setup`, then `agent-reach add reddit` (and `twitter`, `instagram`, `facebook` if needed). Not the PyPI package of the same name: that is a different project. `setup` links its own skill into the agents' skill folders. Its output is JSON; its messages are partly in Chinese.
- Apify list: `git clone --depth 1` it; it is a list of ~3,000 hosted scrapers (actors), not code to run. Do not run its `settings/` or `skills/` scripts. An actor runs on Apify with the owner's `APIFY_TOKEN` (https://console.apify.com/settings/integrations) in the keys file. Call `https://api.apify.com/v2/acts/<owner>~<name>/run-sync-get-dataset-items?limit=10` with the token in an `Authorization: Bearer` header, never in the URL.

## yt-dlp

- Metadata only: `yt-dlp --skip-download --print "%(title)s | %(uploader)s | %(duration)s s | %(view_count)s views" <url>`
- Reference copy, 720p max: `yt-dlp -f "bv*[height<=720]+ba/b" -o "refs/%(id)s.%(ext)s" <url>`
- Transcript, separate call: `yt-dlp --skip-download --write-auto-subs --sub-langs en -o "refs/%(id)s.%(ext)s" <url>`
- YouTube answers subtitle requests from a fresh computer with `HTTP Error 429`. Add `--cookies-from-browser chrome` only when the owner has said yes to using their browser's YouTube sign-in. On a Mac the first run shows a Keychain prompt the owner must answer; it waits until then.
- TikTok public videos work without cookies. Instagram usually needs cookies.
- Keep reference copies out of the repo (`refs/` in `.gitignore`), delete them after the episode.

## Agent-Reach

- `agent-reach channels` lists every channel, action and parameter. `agent-reach doctor` shows status without network.
- Works without login (tested Dec 2026): `reddit search <q>`, `facebook search <q>`. Meant to work without login: `youtube read|search|subtitle`, `web search`, `github search`; YouTube shares the 429 limit above. Search results are titles, links and snippets from search engines.
- Needs a login in its own headless browser: X (`twitter search` → `NEED_LOGIN`), Instagram, and Reddit pages and subreddits (Reddit blocks anonymous reads: the page text is a "blocked by network security" notice even when `ok` is true, so check the text). The owner logs in once with `agent-reach login <channel>` (a window opens; never log in for them). If their Chrome has the OpenCLI extension, `agent-reach login <channel> --import-existing` copies that one site's session instead.
- On `RATE_LIMITED`, `NEED_LOGIN` or `PLATFORM_BLOCKED`: stop that channel for this run. Do not switch backends or retry in a loop.
- YouTube subtitles default to Chinese: pass `--lang en`.

## Where results go

Write what you found to `research/<id>-sources.md`: link, date seen, what it showed (topic, hook, length, comment themes). Facts from social posts are leads, not sources: confirm each in the fact-check step before it reaches a script.
