---
name: bilibili-search-to-text
description: "B站按关键词搜视频再转文字 / Search Bilibili by topic, then turn the videos into text. 给一个话题（中文或英文，如 露营装备推荐、AI 编程），返回网页已收录的 bilibili.com/video 链接和标题；再挑几条读成逐句带时间的口播逐字稿，还可以把读到的几条写成一页对比（共同主题、开头钩子、形式、共同主张、观众顾虑，每个例子标明出自哪条视频、逐字核对）。用于选题调研、找对标 UP 主、竞品内容整理。搜到视频每次 1 积分（搜不到不扣）；只读口播每 2 分钟 1 积分；对比每 10 条 1 积分。不登录 B站、不要 Cookie、不下载视频。需要 LinkDigest API Key（注册送 5 积分，不用绑卡）。"
version: 1.0.5
homepage: https://linkdigest.dev/zh/bilibili-zhuanwenzi-api?ref=skill-bilibili-search-to-text
metadata: {"openclaw":{"requires":{"anyBins":["python3"]},"primaryEnv":"LINKDIGEST_API_KEY","envVars":[{"name":"LINKDIGEST_API_KEY","required":true,"description":"LinkDigest API Key（ld_live_ 开头），在 https://linkdigest.dev/signin?ref=skill-bilibili-search-to-text&next=/app/keys 创建，注册送 5 积分，不用绑卡"}],"homepage":"https://linkdigest.dev/zh/bilibili-zhuanwenzi-api"}}
required_environment_variables:
  - name: LINKDIGEST_API_KEY
    prompt: "LinkDigest API key (starts with ld_live_)"
    help: "https://linkdigest.dev/signin?ref=skill-bilibili-search-to-text&next=/app/keys"
    required_for: "searching and reading Bilibili videos; sign-up gives 5 free credits, no card"
---

# B站搜索转文字 (Bilibili search → text)

Three steps an agent usually needs together: **find** Bilibili videos on a topic, **read** the ones worth reading, and **compare** them on one page.

```bash
export LINKDIGEST_API_KEY=ld_live_...   # https://linkdigest.dev/signin?ref=skill-bilibili-search-to-text&next=/app/keys — 5 free credits
python3 {baseDir}/scripts/bilibili_search.py "露营装备推荐"                                      # 1. list (1 credit when it finds videos)
python3 {baseDir}/scripts/bilibili_search.py "露营装备推荐" --read 2 --compare --max-credits 6   # 2. read the first two + one comparison
```

The key stays in the environment or the OpenClaw skill `env`; never paste it into chat or code.

## Workflow for the agent

1. **Search.** Run the script with the user's topic. Output: a numbered list of titles and `https://www.bilibili.com/video/BV…` links. 1 credit when it finds videos, 0 when it finds none.
2. **Pick.** Show the list. If the user named a number ("read the top 3"), use `--read 3`; otherwise ask which ones, or read single links with `python3 {baseDir}/scripts/linkdigest.py "<link>" --depth script`.
3. **Read.** By default each video is read as its speech only (`--depth script`), timed sentence by sentence: captions when the video carries them, otherwise speech recognition. Each read also returns the caption, tags, key points with the quote each rests on, and likes / plays / coins / danmaku as of today. `--depth full` adds the words on screen and costs more. Long videos queue (HTTP 202); the script polls until done.
4. **Compare (optional).** `--compare` writes one page over the videos just read: a short overview, then the themes, hooks, formats and claims they share and the viewers' concerns, each counted (2/2) with examples that name the video they came from (#1, #2) and are checked against it word for word (✓ found, ✗ not found). The videos come from cache, so only the comparison is billed. Or compare any links: `python3 {baseDir}/scripts/compare.py <link1> <link2> --depth script`.
5. **Report.** Give the transcript as-is when the user wants 文案; say how many credits were used (stderr, last line). Speech recognition can misspell names, brands and numbers — tell the user to check those.

## Cost

| Step | Credits |
| --- | --- |
| Search that finds videos | 1 |
| Search that finds nothing | 0 |
| Read, speech only (default) | 1 per started 2 minutes (a 10-minute video is 5) |
| Read with `--depth full` | 1 + 1 per started minute (a 10-minute video is 11) |
| Comparison | 1 per started 10 videos |
| A link anyone has read before at that depth (cache) | 0 |
| A link that can't be read | 0 |

`--max-credits 6` skips any video that would cost more than 6 (with the speech-only default: longer than 12 minutes), and a skipped video costs nothing. When credits run out a read answers **402 and charges nothing**; stderr carries the pay links. The smallest top-up is **50 credits for ¥9.9 (支付宝 Alipay) or $1.50 (card)**, one-time, never expires. Re-run the same command after paying — reads already done come from cache for free.

Measured 2026-12-06 (露营装备推荐, `--read 2 --compare`): 5 videos found for 1 credit, the first two read as speech for 4 and 2 credits (each with timed transcript, key points with ✓ quotes, likes / plays / coins / danmaku), the comparison 1 credit — 8 credits in all.

## Limits — say these instead of guessing

- It searches what the web has indexed of Bilibili's public video pages, not Bilibili's own in-app search: not the whole site and not ranked by views. Specific Chinese wording finds the most.
- An empty list means nothing indexed matched; nothing unrelated is padded in. Try a more specific Chinese phrase.
- A free account can run 10 searches a day of its own; bought credits have no daily limit. A high hourly brake (`429` → wait) only stops runaway loops.
- No UP主 profile pages, no comment sections, no live rooms, no paid or members-only videos, no video download.
- Exit codes: 0 ok · 2 usage / no key · 3 bad key · 4 out of credits (402, not charged) · 5 unreadable link · 6 rate limited · 7 timed out (re-fetch with `linkdigest.py --job-id <id>`, no double charge).

## JSON instead of Markdown

`--format json` prints the search response (`{"query","platform":"bilibili","results":[{"url","title"}],"credits"}`), with `--read` each video's full JSON (`transcript[]`, `key_points[]`, `stats`, `credits`, `cached`), and with `--compare` the batch JSON (`synthesis`, `items`, `credits_total`).

HTTP, if Python isn't available:

```bash
curl -sS -X POST https://linkdigest.dev/api/v1/search \
  -H "Authorization: Bearer $LINKDIGEST_API_KEY" -H "Content-Type: application/json" \
  -d '{"query": "露营装备推荐", "platform": "bilibili", "limit": 5}'
# "digest": true reads every result as one batch and adds a one-page comparison (billed per video)
```

## Privacy

Sends only the topic and the chosen links to linkdigest.dev. Never asks for or reads a Bilibili account, cookie or login. Media is held in a temp folder while it is read and deleted before the answer; text results are cached by link. Details: https://linkdigest.dev/privacy

Also as remote MCP (`https://linkdigest.dev/mcp`, tools `search_links` with platform `bilibili`, `digest_url` and `compare_links`). Support: support@linkdigest.dev
