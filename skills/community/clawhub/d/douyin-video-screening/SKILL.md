---
name: douyin-video-screening
description: "对标筛选 / 一眼问 / Douyin video screening. 用户收了一批抖音视频（也可以是小红书、B站、TikTok、快手等的链接），想先筛一遍再决定拆哪几条时使用：一次问几个问题——是不是广告或带货、有没有真人露脸、开头 3 秒钩子打几分、内容形式、有没有逐句字幕——模型带声音看每条视频的开头 120 秒，逐条给出带概率的回答，再按条件筛出值得完整读的几条。每条链接 1 积分（问 1 个问题和问 10 个一样），抓不到的不扣。不登录抖音、不要 Cookie。需要 LinkDigest API Key（注册送 5 积分，不用绑卡）。"
version: 1.0.0
homepage: https://linkdigest.dev/zh/decide?ref=skill-douyin-video-screening
metadata: {"openclaw":{"requires":{"anyBins":["python3"]},"primaryEnv":"LINKDIGEST_API_KEY","envVars":[{"name":"LINKDIGEST_API_KEY","required":true,"description":"LinkDigest API Key（ld_live_ 开头），在 https://linkdigest.dev/signin?ref=skill-douyin-video-screening&next=/app/keys 创建，注册送 5 积分"}],"homepage":"https://linkdigest.dev/zh/decide?ref=skill-douyin-video-screening"}}
required_environment_variables:
  - name: LINKDIGEST_API_KEY
    prompt: "LinkDigest API key (starts with ld_live_)"
    help: "https://linkdigest.dev/signin?ref=skill-douyin-video-screening&next=/app/keys"
    required_for: "asking the questions; sign-up gives 5 free credits, no card"
---

# 对标筛选 · 一眼问

做对标时，同一赛道先收几十条视频，再一条条点开找值得拆的那几条，大部分时间花在看了五秒就关的视频上。这个技能把一批链接和几个问题一起发出去：模型带声音看每条视频的开头 120 秒，逐条回答「是/否 + 概率」「1–5 分」或「几选一」，再按你的条件筛、按分数排好。筛出来的几条，再用完整读取拿逐字稿和画面文字。

## 先确认 Key 能用（0 积分，不要自己编链接）

```bash
# 要先有环境变量 LINKDIGEST_API_KEY（ld_live_ 开头）；没有就请用户打开 https://linkdigest.dev/signin?ref=skill-douyin-video-screening&next=/app/keys 生成
python3 {baseDir}/scripts/decide.py --check
```

只查 Key 和剩余积分，不看视频、不扣积分。一眼问的答案不缓存，所以没有「免费的示例链接」：只用用户给的真实链接，不要自己编链接。

## 用法

```bash
# links.txt：用户给的链接，每行一条，或从 App 复制的整段分享口令（一次至多 50 条）
python3 {baseDir}/scripts/decide.py --preset screen --file links.txt --keep face=yes,subs=yes --sort hook
python3 {baseDir}/scripts/decide.py --questions my_questions.json --file links.txt --json answers.json
```

| 参数 | 作用 |
|---|---|
| `--preset screen` | 内置 5 个对标筛选问题：`ad` 是不是广告/带货、`face` 有没有真人露脸、`hook` 开头 3 秒钩子 1–5 分、`format` 内容形式（观点口播 / 操作教程 / 工具/产品演示 / 清单盘点 / 其他）、`subs` 有没有逐句字幕 |
| `--questions` | 自己的问题，JSON 数组，至多 10 个：`{"id","type":"yes_no"|"score"|"choice","text","options"}`。打分题不写档位就是 1–5 分；几选一 2–12 个选项 |
| `--keep` | 筛选条件，逗号分隔：`face=yes`、`format=操作教程`、`hook=4`（档位）、`hook>=3.8`（期望分） |
| `--sort` | 按某个问题从高到低排：打分题按期望分，是/否题按 `p_yes` |
| `--json` | 完整返回存成文件（每条的 `answers`、概率、用时） |
| `--watch` | 一定看视频；不加时，问题只关于「说了什么、写了什么」且这条之前被完整读过，会直接用那份读取作答 |

脚本提交后用同一个 Key 轮询，直到全部作答；stdout 是 Markdown 表格和筛选结果，积分用量在 stderr。

题干要写清楚判断的是画面、说的话还是声音。「广告」这一题把「引导私信、进群、点橱窗」写进去，是因为不少视频不直接报价，只在结尾引导。

## 一次真实运行（2026-12-17）

```bash
python3 {baseDir}/scripts/decide.py --preset screen --keep face=yes,subs=yes --sort hook \
  https://www.douyin.com/video/7688379337971633449 https://www.douyin.com/video/7694511464601728218
```

2 条 AI 工具赛道的公开抖音视频，2/2 作答，扣 2 积分，20 秒：

```markdown
| # | 链接 | ad | face | hook | format | subs |
|---|---|---|---|---|---|---|
| 1 | https://www.douyin.com/video/7688379337971633449 | 否 96% | 否 99% | 4 · 3.39 | 清单盘点 86% | 是 71% |
| 2 | https://www.douyin.com/video/7694511464601728218 | 否 96% | 否 99% | 4 · 3.87 | 工具/产品演示 86% | 是 98% |

筛选后剩 0 / 2 条：
```

两条都没有真人露脸，所以「露脸 + 逐句字幕」筛完是 0 条。同一赛道 10 条视频、同样 5 个问题的完整结果（10 积分，92 秒，筛完剩 2 条）在 https://linkdigest.dev/zh/decide?ref=skill-douyin-video-screening 。

## 交给 agent 时

- 用户说「先帮我筛一下这批视频」「哪些是带货的」「挑出露脸、有字幕的」「按开头钩子排个序」时用。
- 先问清楚要问什么、按什么筛；对标筛选的常见问题直接用 `--preset screen`。
- 跑完把表格和筛选结果给用户，再问要不要完整读筛出来的几条（逐字稿、画面文字、附原话的要点，用 LinkDigest 的完整读取）。
- 钩子分数全落在同一档时，按期望分排序；概率接近 50% 的答案，提醒用户用完整读取核对。
- 告诉用户花了多少积分（stderr 末行）。

## 费用

每次调用每条链接 1 积分，一次问 1–10 个问题同价。抓不到的链接（私密、已删除、平台不给服务器）、模型没作答的链接不扣；请求被拒（Key 无效、参数不对、积分不够）也不扣。同一条链接再问一次再扣 1 积分（答案不缓存）。开始前按条数冻结积分，结束后只扣作答的条数。

## 限制

- 视频只看开头 120 秒（带声音，480 像素，每秒 1 帧）；返回的 `watched` 写明看了多少秒、全长多少秒。
- 答案是一次观看给出的概率，不带原话和时间点。要证据，完整读取筛出来的几条。
- 一条抖音视频从取视频到作答约 20–47 秒，同时处理 4 条；条数越多越久。
- 图文笔记看图片，文字帖读正文。

## 隐私

只把你给的链接和问题发给 linkdigest.dev；不要、也不读任何抖音账号或 Cookie。视频看完即删，只留答案。https://linkdigest.dev/privacy · 问题发 support@linkdigest.dev
