---
name: duibiao-zhanghao-fenxi
description: "对标账号分析 · 抖音小红书博主拆解。用户给一个抖音或小红书博主的链接（主页，或他的一条视频/笔记），想研究这个对标账号、竞品博主：一次读他的多条视频（默认 20 条），出一份对标报告——常拍主题、开头钩子、常用结构、发布节奏、高赞视频为什么爆、可以照做的打法，原话只引用逐字稿并逐字核对。开始前先报要花多少积分，超过余额先问用户。Creator benchmark study: one Douyin or Xiaohongshu creator link → dozens of their videos read → one report. 需要 LinkDigest API Key（注册送 5 积分，不用绑卡）。"
version: 1.0.0
homepage: https://linkdigest.dev/zh/duibiao-zhanghao?ref=skill-duibiao-zhanghao-fenxi
metadata: {"openclaw":{"requires":{"anyBins":["python3"]},"primaryEnv":"LINKDIGEST_API_KEY","envVars":[{"name":"LINKDIGEST_API_KEY","required":true,"description":"LinkDigest API Key（ld_live_ 开头），在 https://linkdigest.dev/signin?ref=skill-duibiao-zhanghao-fenxi&next=/app/keys 登录生成，注册送 5 积分，不用绑卡"}],"homepage":"https://linkdigest.dev/zh/duibiao-zhanghao?ref=skill-duibiao-zhanghao-fenxi"}}
required_environment_variables:
  - name: LINKDIGEST_API_KEY
    prompt: "LinkDigest API key (starts with ld_live_)"
    help: "https://linkdigest.dev/signin?ref=skill-duibiao-zhanghao-fenxi&next=/app/keys"
    required_for: "reading the creator's videos and writing the report; sign-up gives 5 free credits, no card"
---

# 对标账号分析 · 抖音小红书博主拆解

研究一个对标博主，以前要把他的视频一条条贴进来。这个技能把整件事变成一次请求：给一个博主链接，LinkDigest 凑齐他的视频、一批读完，交回**一份**对标报告。

接口：`POST https://linkdigest.dev/api/v1/creator-study`，轮询 `GET /api/v1/creator-study/{id}`（说明：https://linkdigest.dev/docs#creator-study）。

## 你（agent）要做的三步

**第 1 步 · 先看计划和价格（不开始，读过的链接 0 积分）**

`LINK` 是用户发来的博主链接，原样放进去（主页或他的一条视频 / 笔记都行；不要自己编，也不要换成别的博主）：

```bash
python3 {baseDir}/scripts/study.py "$LINK"
```

把输出原样告诉用户：是哪个博主、凑到几条视频、每部分多少积分、账户还剩多少。

- 最后一行写着「超过余额」：**先问用户**，是充值（402 里有付款链接，¥9.9 起）还是少读几条（`--videos 10`）。不要自己决定。
- 找到的不够 3 条：照输出里的办法补——请用户把他的几条视频链接发来（放进一个文件，每行一条，用 `--urls-file`），或在用户自己的浏览器里用 LinkDigest 插件打开博主主页，按「读这个账号的视频」。**不要自己编链接，也不要去抓平台页面。**

**第 2 步 · 用户同意后开始**

```bash
python3 {baseDir}/scripts/study.py "$LINK" --yes
```

一般 1–10 分钟（读过的视频立即返回，新视频每条约 35 秒）。脚本自己轮询，读完打印报告。

**第 3 步 · 交报告**

- 报告原样给用户，不要改写引用的原话：✓ 表示这句话在那条视频的逐字稿里逐字找到了，✗ 表示没找到。只引用 ✓ 的原话。
- 报告结构：这批视频的数据（条数、发布时间范围、点赞中位数和最高、高赞视频，由代码算）→ 常拍的主题 → 开头怎么抓人 → 常用形式 → 怎么变现 / 引导 → 高赞视频为什么爆 → 可以照做的打法。
- 报告后面有「深度报告 ¥49」的链接时，告诉用户可以升级：多给 3 条「下一条可以拍什么」，每条基于这个博主验证过的结构，带拍摄脚本。用户自己登录打开那个链接用支付宝买；你不要替用户付款。用户已经买过一份时，加 `--premium` 运行就会用上。
- 最后一行 stderr 写着这次一共花了多少积分，告诉用户。

## 先确认 Key 能用（0 积分，不要自己编链接）

```bash
# 要先有环境变量 LINKDIGEST_API_KEY（ld_live_ 开头）；没有就请用户打开 https://linkdigest.dev/signin?ref=skill-duibiao-zhanghao-fenxi&next=/app/keys 生成
python3 {baseDir}/scripts/study.py https://www.douyin.com/video/7485928435970346290
```

这是一个真实、已缓存的抖音视频（一个职场英语博主），他的其他公开视频也在缓存里：只看计划不扣积分；加 `--yes` 原样跑完，基本只花报告的 1 积分。

## 视频从哪里来（全部是能合法读到的地方）

1. 用户给的视频链接（`--urls-file`）；
2. 链接本身（如果是一条视频 / 笔记）；
3. 这个账户最近 30 天读过的这个博主的视频（还在缓存里，0 积分）；
4. LinkDigest 公开内容库里读过的这个博主的视频（0 积分）。

主页链接只用来确认是哪个博主（抖音读成资料卡：粉丝、获赞、作品数；按普通读取计费，新读 1 积分）。抖音不给未登录的读者作品列表，小红书主页不给笔记链接，所以 LinkDigest 不抓作品列表，不用 Cookie、不登录、不绕验证。

## 价格（按 linkdigest.dev/pricing，开始前接口会算好告诉你）

| 部分 | 积分 |
| --- | --- |
| 任何人读过的视频 / 笔记（缓存） | 0 |
| 新的抖音视频（只读口播） | 每开始 2 分钟 1 积分，4 分 19 秒的视频 3 积分 |
| 新的小红书笔记 | 通常 2 积分（6 张图以内 1 积分） |
| 主页资料卡（新读） | 1 |
| 对标报告 | 每开始 10 条 1 积分 |
| 读不了的链接 | 0 |
| 深度报告（可选） | ¥49，支付宝，用户自己买 |

一批最多读多少条按套餐：免费账户 10 条，买过积分包或 Dev 50 条，Studio 200 条。新账户注册送 5 积分；10 条没人读过的抖音视频通常要 31 积分左右（10 × 3 + 报告 1），所以第一次研究一个新博主多半需要先充值（¥9.9 / 50 积分起），这一点第 1 步就会写明。

## 退出码

0 完成或只看了计划 · 2 用法不对 / 不是博主链接 · 3 Key 无效 · 4 积分不够（没扣费）· 5 视频不够 3 条 · 6 太频繁 · 7 超时（用输出里的 study_id 稍后接着取）。
