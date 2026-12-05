---
name: kuaishou-video-to-text
description: "快手视频转文字 / Kuaishou video to text. 用户发来快手视频链接（v.kuaishou.com 分享链接或 www.kuaishou.com/short-video/…），要提取视频文案、做笔记、总结讲了什么、拆爆款结构时使用。返回口播逐字稿（分段带时间）、画面上的字、标题和话题、要点，以及点赞、播放、评论、分享数。不登录快手、不要 Cookie、不下载视频。1 分钟视频 2 积分，读不了不扣费；需要 LinkDigest API Key（注册送 5 积分，不用绑卡）。"
version: 1.0.0
homepage: https://linkdigest.dev/zh/kuaishou-wenan-tiqu?ref=skill-kuaishou-video-to-text
metadata: {"openclaw":{"requires":{"anyBins":["python3"]},"primaryEnv":"LINKDIGEST_API_KEY","envVars":[{"name":"LINKDIGEST_API_KEY","required":true,"description":"LinkDigest API Key（ld_live_ 开头），在 https://linkdigest.dev/signin?ref=skill-kuaishou-video-to-text&next=/app/keys 创建，注册送 5 积分，不用绑卡"}],"homepage":"https://linkdigest.dev/zh/kuaishou-wenan-tiqu"}}
required_environment_variables:
  - name: LINKDIGEST_API_KEY
    prompt: "LinkDigest API key (starts with ld_live_)"
    help: "https://linkdigest.dev/signin?ref=skill-kuaishou-video-to-text&next=/app/keys"
    required_for: "reading Kuaishou videos; sign-up gives 5 free credits, no card"
---

# 快手视频转文字 (Kuaishou video → text)

A Kuaishou video page is built by script in the browser, so fetching a `kuaishou.com/short-video/…` link from an agent returns menus and no video. This skill reads the video through LinkDigest: the share page a phone opens, then the speech and the frames.

## One command

```bash
export LINKDIGEST_API_KEY=ld_live_...   # https://linkdigest.dev/signin?ref=skill-kuaishou-video-to-text&next=/app/keys
python3 {baseDir}/scripts/linkdigest.py "https://www.kuaishou.com/short-video/3x9w6v9kn2jwxks"
```

Works with a `www.kuaishou.com/short-video/…` link, a `v.kuaishou.com` share link from the app (分享 → 复制链接), or the whole share text (the script finds the link in it). Add `--format json` for structured output, or `--max-credits 6` to skip anything longer than that budget.

## What comes back

| Field | Notes |
| --- | --- |
| Transcript | Spoken words from speech recognition, timed by segment. |
| On-screen text | Captions, title cards and other words read from the frames, with approximate times. |
| Caption, hashtags, author, date | As Kuaishou shows them. |
| Key points | A few lines on what the video says, each tied to the transcript. |
| Stats | Likes, views, comments and shares as the page showed them today. |

## How the agent should use it

1. Run the script on the link the user gave. A longer video may answer `202` first; the script waits and polls until it is done.
2. Hand the transcript over as-is when the user wants 文案; keep on-screen text separate.
3. Say what it cost (last line on stderr), and that recognition can misspell names and numbers.

## When it cannot read

- A deleted or private video, or one Kuaishou shows only after a check: answered `422` with the reason. Not charged.
- Live rooms and profile pages are not read.
- Video files are never offered for download, and watermarks are not removed.

## Cost

2 credits for the first minute, then 1 per started minute (a 3-minute video is 4). A link someone has already read is free. Measured 2026-12-05: a 14-second video, 2 credits, read in 38 s. Smallest top-up: 50 credits for ¥9.9 (支付宝) or $1.50.

## Privacy

Only the link goes to linkdigest.dev. No Kuaishou account, cookie or login is ever asked for or used. https://linkdigest.dev/privacy

Also available as remote MCP: `https://linkdigest.dev/mcp` (tool `digest_url`), and topic search with `search_links` (platform `kuaishou`). Support: support@linkdigest.dev
