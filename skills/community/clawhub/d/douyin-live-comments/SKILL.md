---
name: douyin-live-comments
description: "抖音直播评论分析 / Douyin live comments → report. 用户想导出、整理或分析抖音直播间的评论（观众在聊什么、问了什么）时使用。录制只能由用户本人在电脑上的 Chrome 里，用 LinkDigest 浏览器扩展（0.7.0 起）的「录直播评论」完成：录 10、30 或 60 分钟，只记评论文字和出现时间，不记用户名；录完 LinkDigest 整理成一页要点，每点附原评论，录一次 1 积分。本技能告诉用户怎么录，再根据用户从控制台复制来的报告回答。Agent 自己录不了直播间。目前只支持抖音；带货直播间还没实测，不承诺购买意向分析。"
version: 1.0.0
homepage: https://linkdigest.dev/zh/douyin-zhibo-pinglun?ref=skill-douyin-live-comments
metadata: {"openclaw":{"homepage":"https://linkdigest.dev/zh/douyin-zhibo-pinglun"}}
---

# 抖音直播评论分析 (Douyin live comments → report)

A Douyin live room's comments reach the viewer's tab over Douyin's own signed connection and scroll away in seconds. LinkDigest's browser extension (0.7.0 and later) keeps the ones that scroll by **in the user's own Chrome tab**, then LinkDigest turns them into one page: what viewers talked about and asked, each point with the original comment quoted.

**You (the agent) cannot record a live room.** Do not fetch `live.douyin.com`, do not send a live-room link to `digest_url` or `/api/v1/digest` (live rooms are not read from a link), and do not try Douyin's connections or interfaces. The recording happens only in the user's browser, started by the user.

## What to tell the user

1. **Install or update the extension** (0.7.0 or later): https://linkdigest.dev/zh/liulanqi-kuozhan?ref=skill-douyin-live-comments — download the zip, open `chrome://extensions`, turn on Developer mode, "Load unpacked". Already installed: unzip the new zip over the same folder and press Reload; the key and settings stay. Paste a LinkDigest key into the extension once: https://linkdigest.dev/signin?ref=skill-douyin-live-comments&next=/app/keys (5 free credits on sign-up, no card).
2. **Open the live room** in Chrome on a computer (an address on `live.douyin.com`), with the comment list showing on the right, not 在线观众.
3. **Press the LinkDigest toolbar icon**, choose 10, 30 or 60 minutes (10 by default) and press **录直播评论 · Record live comments**. The popup counts the comments; it can be closed. Keep the room's tab open, ideally in front.
4. **At the time, or on Stop**, the comments go to LinkDigest once. When the report is ready, the popup's **Open digest · 打开** button opens it in the user's console (`linkdigest.dev/app/digests/…`).

## Reading the report

- The report is filed under the user's account only, and the public API has no call that lists it. Ask the user to open it in the console and press **Copy** (Markdown) or **Download .md**, then paste or attach it.
- Answer only from the report. Quote comments exactly as given. Comments carry no usernames, so never attribute a comment to a person or count by person.
- If the LinkDigest MCP server is connected, `check_balance` shows the credits left before recording (a recording needs 1).

## What it does not do

- **抖音 only** for now. Kuaishou, Channels (视频号), Xiaohongshu and Bilibili live rooms cannot be recorded.
- **A selling (带货) room has not been measured yet.** Do not promise buying-intent, conversion or product analysis. If asked, say so, and answer only from the comments the report quotes.
- It keeps only what scrolls by on the user's screen: comment words and the second each appeared. No usernames (an @mention is dropped), no gifts, likes or 「来了」 lines. Comments the page never showed are not recorded.
- It never asks for a Douyin login or cookie, never reads one, and never connects to Douyin's servers or private interfaces. LinkDigest's servers do not fetch live rooms.

## Measured

2026-12-05, one gaming live room, in a computer's Chrome: 120 seconds recorded, 95 comments kept, the report back 6 seconds after sending, 1 credit. 8 key points, every quoted comment checked against the recording; they include viewer questions (「为啥帧数这么高？」, PS5 Pro versus Slim) and a price complaint (「pro现在涨价很变态」). One room so far.

## Cost

1 credit per recording, whatever its length (the comments are read as one page). Fewer than 40 characters recorded: nothing is sent and nothing is charged. A recording stops by itself at 60,000 characters.

## Privacy

Only the comment words and their times leave the browser, once, to linkdigest.dev, under the user's own key. https://linkdigest.dev/privacy · Support: support@linkdigest.dev
