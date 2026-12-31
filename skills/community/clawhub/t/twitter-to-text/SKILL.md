---
name: twitter-to-text
description: "Twitter / X post to text (推特转文字 / X 帖子提取 / tweet transcript): read one x.com or twitter.com link into text an AI can use. A post gives its whole text, the author's thread, replies, date and the words inside every photo; a video post also a timestamped speech transcript and the text on screen; a post that shares an X Article the whole article; an account's page its profile and newest posts. Use when someone pastes an X or Twitter link and wants the content, the video's transcript, a summary or a rewrite. No X account, login or cookies; works without an API key (a short free summary, two a day)."
version: 1.1.0
homepage: https://linkdigest.dev/platforms/x?ref=skill-twitter-to-text
metadata: {"openclaw":{"requires":{"anyBins":["python3"]},"primaryEnv":"LINKDIGEST_API_KEY","envVars":[{"name":"LINKDIGEST_API_KEY","required":false,"description":"Optional. LinkDigest API key (starts with ld_live_). Without it the script returns a short free summary, two a day; with it, the full text, every photo's text and the video transcript."}]}}
required_environment_variables:
  - name: LINKDIGEST_API_KEY
    prompt: "LinkDigest API key (starts with ld_live_); optional"
    help: "https://linkdigest.dev/signin?ref=skill-twitter-to-text&next=/app/keys"
    required_for: "the full output; without it the script gives a free summary, two a day"
---

# Twitter / X post to text · 推特转文字

Paste an X link, get back text your agent can quote. A model given the link alone usually can't open it. This skill sends the link to LinkDigest, which returns the post in words, a video's speech included.

## What you get

| Post type | Output |
|---|---|
| Text post | the full text (long posts are not cut), author, date, likes and reply count |
| Thread | every post of the author's own thread, in order, as one text |
| Replies | the replies X shows first, up to 40, with who said what |
| Photo post | every photo (not just the preview), each with a short description and the words printed in it |
| Video or GIF post | a speech transcript with timestamps, plus the text shown on screen |
| X Article | the whole article with its headings and links, from the link of the post that shares it |
| An account's page (`https://x.com/<name>`) | the profile and the newest 10 to 20 posts in full, with a link to the older ones |

Every read also lists key points, each tied to the words in the source.

## Usage

```bash
python3 {baseDir}/scripts/linkdigest.py "https://x.com/ProfTomYeh/status/2091167283057930455"
python3 {baseDir}/scripts/linkdigest.py "https://twitter.com/ProfTomYeh/status/2091167283057930455" --format json
python3 {baseDir}/scripts/linkdigest.py "<link>" --depth transcript     # video posts: the transcript only, cheaper
python3 {baseDir}/scripts/linkdigest.py "<link>" --translate-to zh-CN   # adds a translation, +1 credit
python3 {baseDir}/scripts/linkdigest.py "https://x.com/OpenAI"           # an account: who it is and its newest posts
```

The last line on stderr says how many credits the read used and whether it came from the cache.

## Cost

- **No key:** a short free summary, two links a day per address.
> 没有 Key 时脚本会先发起设备登录：把它打印的那段话（链接 + 6 位验证码）原样发给用户；用户确认后运行 `python3 scripts/linkdigest.py --login`，Key 自动保存，之后就是完整版（新账号送 5 积分）。
- **With a key:** a text or photo post, a thread, an article or an account's page is about 1 credit; a video is priced by its length (with `--depth transcript`, 1 credit per started 2 minutes). New accounts get 5 free credits, no card: https://linkdigest.dev/signin?ref=skill-twitter-to-text&next=/app/keys
- A post that can't be read costs nothing.

## Limits, stated up front

- Posts of protected accounts, deleted posts and posts X shows only to signed-in users can't be read. You get a clear message instead of a guess.
- No X login, no cookies, no captcha solving. One link, read once, when you ask.

## Also

A list of accounts read every day, only what is new: the skill `x-daily-digest`.
Same API as an MCP server for Claude, Cursor or Codex: https://linkdigest.dev/mcp. Other platforms (TikTok, YouTube, Instagram, 小红书, 抖音, B站): see the other LinkDigest skills.
