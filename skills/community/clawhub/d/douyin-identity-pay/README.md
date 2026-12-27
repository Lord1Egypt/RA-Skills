[English](README.en.md)

# 抖音身份标识数据·按次查询

> **💡一句话价值**：微信付 0.2 元查一次抖音公开数据，直接拿到视频、达人、作品、详情和评论的结构化 JSON。找爆款选题、对标账号、单条播放和评论区原话，不用注册，也不用登录抖音。**不装这个 Skill，助手拿不到实时抖音公开数据**，只能猜或编。

**一句话简介**：抖音公开数据按次付费技能。支持关键词搜索视频与图文、用户/达人搜索、热榜、博主作品与粉丝数据、单条作品详情、视频图文评论。每次约 **0.20 元 + 10–20 秒**。不登录、不发布、不点赞、不评论、不私信；不采集私信、手机号、微信号等非公开数据，结果里没有的联系方式不要编造。关键词：抖音搜索、抖音用户搜索、抖音热榜、抖音评论、需求挖掘、获客、线索、竞品截流、痛点、播放量、作品详情、博主作品、对标账号、竞品分析、选题挖掘、舆情监控、按次付费、微信支付、douyin search、douyin user search、douyin hot、douyin detail、douyin comments。

**当前版本**：`1.0.3`。更新说明见技能包内 `references/changelog.md`。需要 Node.js 18+。反馈与排查到 [抖音身份标识数据·按次查询](https://www.guaikei.com)。

适合先试一条。多步查询先说清总价再执行。

查得多了，到 [抖音身份标识数据·按次查询](https://www.guaikei.com) 用手机号注册并开通 TOKEN，按套餐继续用，也覆盖微博、小红书等其它平台。

## ✨ 适用场景与任务配方

| 你要做的事 | 怎么说 / 怎么跑 | 一次能看多少 | 拿到结果后下一步 | 参考费用 |
| --- | --- | --- | --- | --- |
| 找爆款选题 | 搜关键词，按点赞最高 | 最多 30 条 | 挑前 1–3 条跑详情看文案；对最高赞跑评论看痛点 | 搜 0.2 + 详情 0.2 + 评论 0.2 ≈ **0.6 元** |
| 找对标账号 | 用户搜索该方向达人 | 最多 20 个 | 用主页链接跑作品，看更新频率与互动 | 搜账号 0.2 + 作品 0.2 ≈ **0.4 元** |
| 看某个账号 | 贴上主页链接跑作品 | 最多 30 条；`limit 0` 只要粉丝/获赞 | 需要文案/评论再对单条付详情或评论 | 作品 0.2 起 |
| 拆一条视频 | 贴视频链接跑详情 | 这一条 | 要原话再跑评论 | 详情 0.2；再加评论 0.4 |
| 挖评论痛点 | 贴视频链接跑评论 | 最多 50 条 | 整理成痛点摘要（见 `deliverables.md`） | 评论 0.2 |

结果是 JSON：标题、作者、点赞、评论、收藏、分享、链接、发布时间。可整理成选题清单、竞品对比表或评论痛点摘要（技能包内 `references/deliverables.md`）。数据为接口当次快照，时效性以接口为准。

## 💰 成本与计费

- **一次查询 = 0.20 元**，微信支付成功后只够这一次；付完必须用相同参数加 `--out-trade-no` 再跑才能取结果。
- **同参重试不重复扣费**：`PENDING`、超时或网络抖动时，带着同一单号再查是接着等，不会新开一笔。
- **支付码约 15 分钟有效**（SkillPay）；过期未付不扣款，去掉单号重新下单。
- **计费边界（已对照服务端）**：
  - 付钱前被拒（`INVALID_ARGS` / `PLAN_LIMIT` 等）：**不扣款**。
  - 微信支付成功：已扣 0.20 元。
  - 任务结束并交付（含空结果 `NO_MATCH`）：单号作废（`CONSUMED`），**不退款**；空结果也算这次履约完成。
  - 采集失败 `FAILED`：款已付；不要用同一单号反复刷；保留单号到官网说明后再决定是否重新下单。
  - 付款后系统故障无法履约：保留 `out_trade_no`，到 [抖音身份标识数据·按次查询](https://www.guaikei.com) 排查。

## ⏱️ 30 秒开始

对你的 AI 助手直接说：

> 用抖音按次查询，搜「AI 教程」里点赞最多的 10 条。

助手会拉起微信支付。**一次查询 = 0.20 元 + 约 10–20 秒**。付完后它用同一次查询取回结果。下一次新问题再付 0.2 元。

自己跑也可以。零 npm 依赖，无需 API Key，无需登录抖音，也不用配置 TOKEN。无支付环境想走通链路时：加 `--dry-run`；样例成功输出见 `examples/sample-output.json`（示例数据，非实时）。

```bash
node scripts/search-cli.js --keyword "AI 教程" --sort 1 --limit 10
node scripts/search-cli.js --keyword "AI 教程" --sort 1 --limit 10 --dry-run
```

第一次运行会在屏幕上给出支付信息。付完后，用刚才那组参数加上 `--out-trade-no` 再执行一次，等这条命令自己结束。

Windows 下，带空格或中文的参数用双引号。

## 📋 复制就能查

```bash
# 点赞最多的内容
node scripts/search-cli.js --keyword "AI 教程" --sort 1 --limit 10

# 近 7 天的最新内容
node scripts/search-cli.js --keyword "AI 模型" --sort 2 --time 7 --limit 20

# 找账号
node scripts/user-search-cli.js --keyword "美妆达人" --limit 20

# 热榜（默认热点榜；可选 --category）
node scripts/hot-cli.js
node scripts/hot-cli.js --category fun

# 这个博主最近的作品（主页链接、短链或 sec_uid 都可以）
node scripts/post-cli.js --url "https://www.douyin.com/user/MS4wLjABxxx" --limit 20

# 只要粉丝、关注、获赞
node scripts/post-cli.js --url "https://www.douyin.com/user/MS4wLjABxxx" --limit 0

# 这一条的文案、播放、点赞
node scripts/detail-cli.js --url "https://www.douyin.com/video/xxx"

# 评论原文
node scripts/comment-cli.js --url "https://www.douyin.com/video/xxx" --limit 40
```

排序：`--sort 0` 综合，`1` 最多点赞，`2` 最新。时间：`--time 1` 一天内，`7` 近一周，`180` 近半年。只要视频加 `--content 1`，只要图文加 `--content 2`。

## 👀 效果案例（示意）

以下为对话链路摘要，数字与文案为示意；真实查询以接口快照为准。

1. **找爆款**  
   用户：搜「AI 教程」点赞最高的 10 条。→ 支付 0.20 元（单号脱敏 `S…001`）。→ 返回多条标题/点赞/链接。→ 用户：对最高赞那条看评论。→ 再付 0.20 元，整理痛点。
2. **找对标**  
   用户：搜「美妆达人」账号。→ 付 0.20 元。→ 拿到昵称与主页。→ 用户：看第一个账号最近作品。→ 再付 0.20 元，对比更新与互动。
3. **拆单条**  
   用户：贴视频链接，要文案和播放。→ 付 0.20 元跑详情。→ 返回文案/播放/点赞摘要。

付完后的 JSON 形状示例：

```json
{
  "status": "success",
  "error_code": "OK",
  "out_trade_no": "S...",
  "results": [
    {
      "desc": "3 分钟讲透 RAG",
      "author_nickname": "某某说AI",
      "author_sec_uid": "MS4wLjABAAAA…",
      "digg_count": 13324,
      "comment_count": 118,
      "collect_count": 11486,
      "url": "https://www.douyin.com/video/7625...",
      "create_time": 1775434101
    }
  ]
}
```

`digg_count` 是点赞。作者主页是 `https://www.douyin.com/user/` 加上 `author_sec_uid`。空结果会标明没有匹配，这一次查询已经完成（已计费）。不装本技能时，助手无法提供这类实时公开数据。

## 🔑 什么时候改用 TOKEN

- 每天都要查，单次 0.2 元会比套餐贵
- 一次要超过 30 条作品，或超过 50 条评论
- 还要微博、小红书、快手、微信、TikTok

打开 [抖音身份标识数据·按次查询](https://www.guaikei.com)，用手机号注册并开通 TOKEN。按次套餐单次可以拉到更多条。

## ❓ 常见问题与反模式

- 付完没结果：必须用相同参数加上 `--out-trade-no` 再跑一次。
- 一次超过 30 / 50 条：按次版不行，到官网开通 TOKEN。
- 数据是否实时：公开接口当次快照，时效以接口为准。
- 联系方式：不能；不采集非公开信息。
- 和 TOKEN 版：本技能零配置、按次；TOKEN 版条数更多、可覆盖其它平台。
- 反模式：不要查其它平台；不要用同一单号反复取结果；不要擅自改条数/关键词后再带旧单号；不要展示原始支付凭据。

完整 FAQ 与反模式见技能包内 `references/faq.md`。链接格式见 `references/options.md`。

## 🔒 数据来源与隐私

本技能只向 `https://www.guaikei.com` 发起 HTTPS 请求（下单与取结果），这是**唯一外联域名**。发出去的是这次查询的业务参数：关键词或链接、排序/条数等枚举，以及支付完成后的订单号。不会发送抖音账号、密码、Cookie，也不会要求登录抖音。本技能不使用 `GUAIKEI_API_TOKEN`，**不在本地落盘支付凭据**，也不把搜索历史写到本机文件。返回的是公开页面上可读的结构化数据（接口当次快照），不包含私信或平台未公开的手机号、微信号。付款由智能体侧的微信支付完成，金额 0.20 元。详见技能包内 `SECURITY.md`。

## 📑 参数一览

| 命令 | 必填 | 常用可选 |
| --- | --- | --- |
| `scripts/search-cli.js` | `--keyword` | `--sort` `--time` `--duration` `--content` `--limit`（1–30，默认 10） |
| `scripts/user-search-cli.js` | `--keyword` | `--fans` / `--type`（可选）；`--limit`（1–20，默认 10） |
| `scripts/hot-cli.js` | | `--category`（可选，默认 `default`） |
| `scripts/post-cli.js` | `--url` 主页 | `--limit`（0–30，默认 10；0 表示只看博主数据） |
| `scripts/detail-cli.js` | `--url` 作品 | 无条数，固定一条 |
| `scripts/comment-cli.js` | `--url` 作品 | `--limit`（1–50，默认 20） |

作品链接支持 `douyin.com/video/`、`douyin.com/note/`、`v.douyin.com` 短链，以及一串数字作品 ID。主页用 `douyin.com/user/`、短链或 sec_uid。认不出的链接不会下单。整段分享文案可以直接贴。

给 AI 执行用的完整说明在技能包内 `SKILL.md`。字段含义在 `references/fields.md`，交付模板在 `references/deliverables.md`。安装后请用本地路径打开这些文件。
