---
name: duibiao-zhanghao-fenxi
description: "对标账号分析 · 抖音小红书博主拆解。用户给一个抖音博主的链接（主页或他的一条视频）或名字，或一个小红书博主的链接，想研究这个对标账号、竞品博主。抖音一次调用：读他的多条视频（口播 + 画面字 + 关键帧），给每条的开头钩子和跳到那一秒的链接、16 种开头格式统计、发布节奏和时长、对标报告和照着做什么，再给 3 条「下一条拍什么」，每条带分镜脚本；原话逐字核对并标出时间点。小红书出一份对标报告。开始前先报要花多少积分，超过余额先问用户。Creator benchmark: one Douyin creator link or name → their videos read in full → openings, formats, cadence, report and 3 shot-by-shot scripts in one call. 需要 LinkDigest API Key（注册送 5 积分，不用绑卡）。"
version: 1.2.0
homepage: https://linkdigest.dev/zh/duibiao-zhanghao?ref=skill-duibiao-zhanghao-fenxi
metadata: {"openclaw":{"requires":{"anyBins":["python3"]},"primaryEnv":"LINKDIGEST_API_KEY","envVars":[{"name":"LINKDIGEST_API_KEY","required":true,"description":"LinkDigest API Key（ld_live_ 开头），在 https://linkdigest.dev/signin?ref=skill-duibiao-zhanghao-fenxi&next=/app/keys 登录生成，注册送 5 积分，不用绑卡"}],"homepage":"https://linkdigest.dev/zh/duibiao-zhanghao?ref=skill-duibiao-zhanghao-fenxi"}}
required_environment_variables:
  - name: LINKDIGEST_API_KEY
    prompt: "LinkDigest API key (starts with ld_live_)"
    help: "https://linkdigest.dev/signin?ref=skill-duibiao-zhanghao-fenxi&next=/app/keys"
    required_for: "reading the creator's videos and writing the report; sign-up gives 5 free credits, no card"
---

# 对标账号分析 · 抖音小红书博主拆解

研究一个对标博主，以前要把他的视频一条条贴进来。这个技能把整件事变成一次请求：给一个博主链接（抖音也可以给名字），LinkDigest 列出他的作品、一批读完，交回**一份**结果。1.2.0 起不用再自己收集视频链接：主页链接就够了，列作品不收费。

- **抖音**（1.1.0 起）：`POST https://linkdigest.dev/api/v1/benchmark`，轮询 `GET /api/v1/benchmark/{id}`（说明：https://linkdigest.dev/docs#benchmark）。一次拿到：每条视频的开头那句话和跳到那一秒的链接、16 种开头格式统计、发布节奏和时长中位数、对标报告和「照着做什么」、3 条「下一条拍什么」每条带分镜脚本；每句原话逐字核对（✓ / ✗），并标出代码找到它的那一秒。候选比要读的多时，先用决策模型把每条看一遍（是不是广告、开头强不强），深读留给开头最强的。
- **小红书**：`POST https://linkdigest.dev/api/v1/creator-study`，轮询 `GET /api/v1/creator-study/{id}`（说明：https://linkdigest.dev/docs#creator-study）。

## 你（agent）要做的三步

**第 1 步 · 先看计划和价格（不开始，读过的链接 0 积分）**

`LINK` 是用户发来的博主链接，原样放进去（主页或他的一条视频 / 笔记都行；抖音博主也可以直接给名字，名字只在 LinkDigest 已读过的博主里找。不要自己编，也不要换成别的博主）：

```bash
python3 {baseDir}/scripts/study.py "$LINK"
```

把输出原样告诉用户：是哪个博主、凑到几条视频、每部分多少积分、账户还剩多少。抖音写着「这个链接还没读过」时，开始后会先读它确认是哪个博主（已算进估价）；名字没找到时，请用户发主页链接或一条视频链接。

- 最后一行写着「超过余额」：**先问用户**，是充值（402 里有付款链接：¥36 / 250 积分，或 ¥9.9 / 50 积分）还是少读几条（`--videos 5`）。不要自己决定。
- 找到的不够 3 条：多半是给的不是主页（小红书的一条笔记、抖音博主的名字），请用户发主页链接再跑一次，作品会从主页列出来。主页也列不出来时，请用户把他的几条视频链接发来（放进一个文件，每行一条，用 `--urls-file`）。**不要自己编链接，也不要去抓平台页面。**

**第 2 步 · 用户同意后开始**

```bash
python3 {baseDir}/scripts/study.py "$LINK" --yes
```

一般 1–10 分钟（读过的视频立即返回，新视频每条约 35–90 秒）。脚本自己轮询，读完打印报告。抖音只读口播更便宜：加 `--depth script`；英文报告加 `--lang en`。

**第 3 步 · 交报告**

- 报告原样给用户，不要改写引用的原话：✓ 表示这句话在那条视频的逐字稿或画面字里逐字找到了，✗ 表示没找到。只引用 ✓ 的原话。抖音的原话后面带时间点（如 0:07）和跳到那一秒的链接（用户登录后能打开）。
- 抖音的结构：发布节奏与时长（这次读到的视频，不是整个账号的频率）→ 开头钩子（逐条，按点赞排，带链接）→ 开头形式（16 类）→ 对标报告（常拍主题、开头、常用结构、怎么变现、高赞为什么爆、可以照做的打法）→ 3 条「下一条拍什么」（标题、开头、结构、为什么、分镜脚本：时间 / 说什么 / 拍什么 / 字幕）→ 引用核对（带时间点）。3 条脚本已经包含在内，不用再买 ¥49 深度报告。
- 小红书报告后面有「深度报告 ¥49」的链接时，告诉用户可以升级：多给 3 条「下一条可以拍什么」，带拍摄脚本。用户自己登录打开那个链接用支付宝买；你不要替用户付款。用户已经买过一份时，加 `--premium` 运行就会用上。
- 最后一行 stderr 写着这次一共花了多少积分，告诉用户。

## 先确认 Key 能用（0 积分，不要自己编链接）

```bash
# 要先有环境变量 LINKDIGEST_API_KEY（ld_live_ 开头）；没有就请用户打开 https://linkdigest.dev/signin?ref=skill-duibiao-zhanghao-fenxi&next=/app/keys 生成
python3 {baseDir}/scripts/study.py https://www.douyin.com/video/7485928435970346290
```

这是一个真实、已缓存的抖音视频（一个职场英语博主），他的其他公开视频也在缓存里：只看计划不扣积分；加 `--videos 8 --yes` 原样跑完，只花报告 1 积分和 3 条脚本 3 积分。

## 视频从哪里来（全部是能合法读到的地方）

1. 用户给的视频链接（`--urls-file`）；
2. 链接本身（如果是一条视频 / 笔记）；
3. 这个账户最近 30 天读过的这个博主的视频（还在缓存里，0 积分）；
4. LinkDigest 公开内容库里读过的这个博主的视频（0 积分）；
5. 这个博主自己的作品列表（1.2.0 起）：前面几项不够要读的条数时，从 TA 的主页列出来补上，列表不收费。抖音按点赞从高到低，也可以用 TA 的任意一条视频去列；小红书要主页链接，按最新排。给了 `--urls-file` 就只读你给的，不补。

主页链接还会读成资料卡（粉丝、获赞、作品数），按普通读取计费，新读 1 积分。作品列表由第三方数据服务商返回，只看公开作品，不用你的账号、不要 Cookie。每个账户每天能列的次数有上限，用完时输出里会写明。

## 价格（按 linkdigest.dev/pricing，开始前接口会算好告诉你）

| 部分 | 积分 |
| --- | --- |
| 任何人读过的视频 / 笔记（缓存） | 0 |
| 新的抖音视频（完整读：口播 + 画面字 + 关键帧，抖音默认） | 按时长，4 分 19 秒的视频 6 积分 |
| 新的抖音视频（只读口播，`--depth script`） | 每开始 2 分钟 1 积分，4 分 19 秒的视频 3 积分 |
| 抖音：候选多于要读的条数时先筛一遍 | 每条候选 1 积分 |
| 抖音：3 条「下一条拍什么」带分镜脚本 | 3 |
| 新的小红书笔记 | 通常 2 积分（6 张图以内 1 积分） |
| 主页资料卡（新读） | 1 |
| 对标报告 | 每开始 10 条 1 积分 |
| 读不了的链接 | 0 |
| 小红书深度报告（可选） | ¥49，支付宝，用户自己买 |

一批最多读多少条按套餐：免费账户 10 条，买过积分包或 Dev 50 条，Studio 200 条（抖音一次最多深读 30 条）。新账户注册送 5 积分；10 条没人读过的抖音视频完整读通常要 64 积分左右（10 × 6 + 报告 1 + 脚本 3），只读口播约 34，所以第一次研究一个新博主多半需要先充值，这一点第 1 步就会写明。¥36 / 250 积分够完整读三个这样的博主；¥9.9 / 50 积分够只读口播读一个。

## 退出码

0 完成或只看了计划 · 1 报告没写成（没扣报告的费）· 2 用法不对 / 不是博主链接 / 名字没找到 · 3 Key 无效 · 4 积分不够（没扣费）· 5 视频不够 3 条 · 6 太频繁 · 7 超时（用输出里的 benchmark_id / study_id 稍后接着取）。
