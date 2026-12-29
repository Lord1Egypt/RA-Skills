---
name: creator-knowledge-base
description: "博主视频转 AI 知识库 / Creator's videos to an AI knowledge base. 用户要把一位抖音、B站或小红书博主的几十、几百条视频批量转成文字，喂给 AI 做知识库（NotebookLM、Dify、Obsidian、阿里云百炼、RAG）时使用。贴博主主页链接，作品自动列出来并逐条听写，每条视频存成一个 Markdown 文件：标题、作者、日期、原视频链接、每段带时间的口播全文。不用批量下载视频，不用在电脑上跑 Whisper，不用显卡、Cookie 和平台账号。可以先看价格，中断了接着读，也能只追新作品。需要 LinkDigest API Key（注册送 5 积分，不用绑卡）。"
version: 1.0.0
homepage: https://linkdigest.dev/zh/shipin-zhishiku?ref=skill-creator-knowledge-base
metadata: {"openclaw":{"requires":{"anyBins":["python3"]},"primaryEnv":"LINKDIGEST_API_KEY","envVars":[{"name":"LINKDIGEST_API_KEY","required":true,"description":"LinkDigest API Key（ld_live_ 开头），在 https://linkdigest.dev/signin?ref=skill-creator-knowledge-base&next=/app/keys 创建，注册送 5 积分"}],"homepage":"https://linkdigest.dev/zh/shipin-zhishiku?ref=skill-creator-knowledge-base"}}
required_environment_variables:
  - name: LINKDIGEST_API_KEY
    prompt: "LinkDigest API key (starts with ld_live_)"
    help: "https://linkdigest.dev/signin?ref=skill-creator-knowledge-base&next=/app/keys"
    required_for: "listing and reading the creator's videos; sign-up gives 5 free credits, no card"
---

# 博主的几百条视频 → AI 知识库

AI 看不了视频，所以博主讲过的东西进不了知识库。LinkDigest 把视频听成文字：贴一位抖音、B站或小红书博主的主页链接，得到一个文件夹，每条视频一个 Markdown 文件，直接放进 NotebookLM、Dify、Obsidian 或自己的 RAG。

常见的做法要三步：批量下载视频、在电脑上跑 Whisper、整理文件。这里一条命令做完，电脑上不留视频，也不需要显卡。

## 用法

```bash
export LINKDIGEST_API_KEY=ld_live_...   # https://linkdigest.dev/signin?ref=skill-creator-knowledge-base&next=/app/keys

python3 {baseDir}/scripts/creator_kb.py "<主页链接>"                        # 先读 3 条看看效果
python3 {baseDir}/scripts/creator_kb.py "<主页链接>" --price                 # TA 有多少条、读完大约多少积分，不读
python3 {baseDir}/scripts/creator_kb.py "<主页链接>" --count 200             # 读 200 条
python3 {baseDir}/scripts/creator_kb.py "<主页链接>" --sort new --count 20   # 只追新作品
```

| 参数 | 作用 |
|---|---|
| 链接 | 博主的主页链接；抖音和 B站也可以是 TA 的任意一条视频。App 里复制的整段分享文案也行 |
| `--count` | 一共读几条，默认 3。每次请求 50 条（免费账户 10 条），读完一批自动接着下一批 |
| `--sort` | `hot` 点赞（B站播放）最多的先读，默认；`new` 最新的先读。小红书只有 `new` |
| `--out` | 输出文件夹，默认 `./知识库` |
| `--one-file` | 每批另外合成一个文件，放在 `合并/`。NotebookLM 免费版一个笔记本最多 50 个来源，用这个就够 |
| `--price` | 只看价格，不读。没人列过的一页收 1 积分（小红书 4） |

中断了，或者积分用完又充了，再跑同一条命令就从停下的地方接着读；重新读到的同一条视频写回同一个文件。

## 得到什么

```text
知识库/
  001 Transformer论文逐段精读【论文精读】.md
  002 ….md
  目录/第 1 条起.md
```

一个真实文件的开头（一节 87 分钟的公开课，2026-12-28 跑出来的，两段在「……」处截短）：

```markdown
# Transformer论文逐段精读【论文精读】

跟李沐学AI，B站，发布于 2021-10-28，1:27:05

原视频：<https://www.bilibili.com/video/BV1pu411o7BE/>

## 1. 摘要解读：简单架构与命名艺术

[0:00](https://www.bilibili.com/video/BV1pu411o7BE/?t=0) 大家好，今天是我们论文精读系列的第三篇文章。……

[0:36](https://www.bilibili.com/video/BV1pu411o7BE/?t=36) 首先我们看一下标题啊，……
```

- 一条视频一个文件：知识库回答时标出引用的文件，答案出自哪条视频一眼就能看到。
- 每段标着时间，能回到原视频核对；8 分钟以上的视频按内容分节，自己写检索的按 `##` 切块就行。
- 文件里只有作者说的和写的。AI 只加了小节标题，没有把总结混进去。

## 交给 agent 时

- 用户说「把这个博主的视频都喂给 AI」「批量转文字做知识库」「我想跟这个博主的内容对话」时用。
- 先跑默认的 3 条给用户看，再用 `--price` 报出总价；用户同意了，才把 `--count` 调大。
- 跑完把文件夹路径给用户，告诉 TA：NotebookLM 是「添加来源 → 上传」，Dify 是「创建知识库 → 上传文件」，Obsidian 直接把文件夹放进库里。
- 退出码：2 参数不对或没有 Key，3 Key 被拒，4 积分不够（stderr 里有付款链接，原样给用户），5 链接后面没有博主，7 超时，再跑一次就接着读。

## 费用

口播每开始的 2 分钟 1 积分：1 分钟的视频 1 积分，10 分钟的 5 积分。任何人读过的视频，买过积分的账号再读 0 积分；读不出来的 0 积分。平台不让直接读、要走高级通道的，每条多收 2 积分。¥36 得 250 积分，¥9.9 得 50 积分（支付宝），一次付清，不订阅、不过期：https://linkdigest.dev/pricing

## 读不了的

私密、已删除、只给粉丝或付费的人看的作品；超过两小时的视频（免费账户是 60 分钟），这些要单独发它的链接，先读前面一段。小红书只能列出一部分博主最近的笔记。口播里的人名和术语会有听错的字，重要的地方点段首的时间核对。

## 版权和隐私

读的都是公开的作品，版权归原作者：适合放进自己的知识库学习、查资料；要公开原文，或做成给别人用的产品，先取得作者同意。只把链接发给 linkdigest.dev，不要平台的账号和 Cookie；视频读完即删，只留文字。https://linkdigest.dev/privacy · support@linkdigest.dev
