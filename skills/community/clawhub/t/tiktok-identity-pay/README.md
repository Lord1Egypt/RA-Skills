[English](README.en.md)

# TikTok身份标识数据·按次查询

> **💡一句话价值**：微信付 0.2 元查一次 TikTok 公开数据，直接拿到视频、作品和评论的结构化 JSON。找爆款选题、对标账号、评论区观点，不用注册，也不用登录 TikTok。**只读公开数据，不采集私信、手机号、微信号等非公开联系方式。****不装这个 Skill，助手拿不到当次公开数据快照**，只能猜或编。

**一句话简介**：TikTok 公开数据按次付费技能。支持关键词搜索视频、博主作品、视频评论。每次约 **0.20 元 + 10–20 秒**。不登录、不发布、不点赞、不评论、不私信；仅公开内容研究、选题洞察、对标账号分析与评论区观点归纳。关键词：TikTok 搜索、TikTok 评论、抖音国际版、选题洞察、对标账号、竞品分析、舆情监控、按次付费、微信支付。

**当前版本**：`1.1.0`。更新说明见技能包内 `references/changelog.md`。需要 Node.js 18+。反馈与排查到 [TikTok身份标识数据·按次查询](https://www.guaikei.com)。

适合先试一条。多步查询先说清总价再执行。

查得多了，到 [TikTok身份标识数据·按次查询](https://www.guaikei.com) 用手机号注册并开通 TOKEN，按套餐继续用。

## ✨ 适用场景与任务配方

| 你要做的事 | 怎么说 / 怎么跑 | 一次能看多少 | 拿到结果后下一步 | 参考费用 |
| --- | --- | --- | --- | --- |
| 找爆款选题 | 搜关键词，按点赞最高 | 最多 30 条 | 对最高赞跑评论看痛点 | 搜 0.2 + 评论 0.2 ≈ **0.4 元** |
| 看某个账号 | 贴上主页链接跑作品 | 最多 30 条；默认 10 条 | 需要评论再对单条付评论 | 作品 0.2 起 |
| 挖评论痛点 | 贴视频链接跑评论 | 最多 40 条 | 整理成痛点摘要（见 `deliverables.md`） | 评论 0.2 |

条数对齐包月套餐。结果是 JSON：描述、作者、点赞、播放、评论、`aweme_id`、发布时间。可整理成选题清单、竞品对比表或评论痛点摘要（技能包内 `references/deliverables.md`）。数据为接口当次快照，时效性以接口为准。

## 💰 成本与计费

- **一次查询 = 0.20 元**，微信支付成功后只够这一次；付完必须用相同参数加 `--out-trade-no` 再跑才能取结果。
- **同参重试不重复扣费**：`PENDING`、超时或网络抖动时，带着同一单号再查是接着等，不会新开一笔。
- **支付码约 15 分钟有效**（SkillPay）；过期未付不扣款，去掉单号重新下单。
- **计费边界**：
  - 付钱前被拒（`INVALID_ARGS` / `PLAN_LIMIT` 等）：**不扣款**。
  - 微信支付成功：已扣 0.20 元。
  - 任务结束并交付（含空结果 `NO_MATCH`）：单号作废（`CONSUMED`），空结果也算这次履约完成。
  - 采集失败 `FAILED`：款已付；不要用同一单号反复刷；保留单号到官网说明。

## ⏱️ 30 秒开始

对你的 AI 助手直接说：

> 用 TikTok 按次查询，搜「AI」里点赞最多的 10 条。

助手会拉起微信支付。**一次查询 = 0.20 元 + 约 10–20 秒**。付完后它用同一次查询取回结果。下一次新问题再付 0.2 元。

自己跑也可以。零 npm 依赖，无需 API Key，无需登录 TikTok，也不用配置 TOKEN。无支付环境想走通链路时：加 `--dry-run`；样例成功输出见 `examples/sample-output.json`（示例数据，非实时）。

```bash
node scripts/search-cli.js --keyword "AI" --sort 1 --region JP --limit 10
node scripts/search-cli.js --keyword "AI" --sort 1 --region JP --limit 10 --dry-run
```

第一次运行会在屏幕上给出支付信息。付完后，用刚才那组参数加上 `--out-trade-no` 再执行一次，等这条命令自己结束。

Windows 下，带空格或中文的参数用双引号。

## 📋 复制就能查

```bash
# 点赞最多的视频（日本区）
node scripts/search-cli.js --keyword "AI" --sort 1 --region JP --limit 10

# 近一周、相关度（省略 region = 默认美国区检索）
node scripts/search-cli.js --keyword "AI tutorial" --sort 0 --time 7 --limit 20

# 这个博主最近的作品（主页或 sec_uid）
node scripts/post-cli.js --url "https://www.tiktok.com/@username" --sort 0 --limit 20

# 评论原文
node scripts/comment-cli.js --url "https://www.tiktok.com/@username/video/1234567890123456789" --limit 40
```

搜索排序：`--sort 0` 相关度，`1` 最多点赞（没有最新）。时间：`--time 1` / `7` / `30` / `90` / `180`。地区：`--region` ISO alpha-2（如 `US`/`GB`/`JP`；省略则默认美国区；`UK`→`GB`）。作品排序：`--sort 0` 最新（默认），`1` 最热。

## 数据来源与隐私

只读 TikTok 公开页面可得数据。唯一外联 `https://www.guaikei.com`。详见 [SECURITY.md](SECURITY.md)。

## 和 TOKEN 版的关系

已有 `GUAIKEI_API_TOKEN` 时，优先用全量 TikTok 技能。本技能面向偶发按次查询，无需注册登录。
