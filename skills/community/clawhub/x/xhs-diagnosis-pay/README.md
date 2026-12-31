[English](README.en.md)

# 小红薯账号诊断数据·按次查询

> **💡一句话价值**：微信付 0.2 元查一次小红书公开数据，直接拿到笔记、博主、详情和评论的结构化 JSON。找爆款选题、对标账号、单条正文和评论区观点，不用注册，也不用登录小红书。**只读公开数据，不采集私信、手机号、微信号等非公开联系方式。****不装这个 Skill，助手拿不到当次公开数据快照**，只能猜或编。

**一句话简介**：小红书公开数据按次付费技能。支持关键词搜索笔记、博主作品与粉丝数据、单条笔记详情、笔记评论。每次约 **0.20 元 + 10–20 秒**。不登录、不发布、不点赞、不评论、不私信；仅公开内容研究、选题洞察、对标账号分析与评论区观点归纳，结果里没有的联系方式不要编造。关键词：小红书搜索、小红书评论、选题洞察、对标账号、竞品分析、评论区观点、舆情监控、按次付费、微信支付、xiaohongshu search、rednote、xhs。

**当前版本**：`1.1.0`。更新说明见技能包内 `references/changelog.md`。需要 Node.js 18+。反馈与排查到 [小红书账号诊断数据·按次查询](https://www.guaikei.com)。

适合先试一条。多步查询先说清总价再执行。

查得多了，到 [小红书账号诊断数据·按次查询](https://www.guaikei.com) 用手机号注册并开通 TOKEN，按套餐继续用，也覆盖其它平台。

## ✨ 适用场景与任务配方

| 你要做的事 | 怎么说 / 怎么跑 | 一次能看多少 | 拿到结果后下一步 | 参考费用 |
| --- | --- | --- | --- | --- |
| 找爆款选题 | 搜关键词，按点赞最高 | 最多 16 条 | 挑前 1–3 条跑详情看文案；对最高赞跑评论看痛点 | 搜 0.2 + 详情 0.2 + 评论 0.2 ≈ **0.6 元** |
| 看某个账号 | 贴上主页链接跑作品 | 最多 16 条；默认 10 条；`limit 0` 只要粉丝/获赞 | 需要文案/评论再对单条付详情或评论 | 作品 0.2 起 |
| 拆一条笔记 | 贴笔记链接跑详情 | 这一条 | 要原话再跑评论 | 详情 0.2；再加评论 0.4 |
| 挖评论痛点 | 贴笔记链接跑评论 | 最多 9 条 | 整理成痛点摘要（见 `deliverables.md`） | 评论 0.2 |

结果是 JSON：标题、作者、点赞、评论、收藏、分享、链接、发布时间。可整理成选题清单、竞品对比表或评论痛点摘要（技能包内 `references/deliverables.md`）。数据为接口当次快照，时效性以接口为准。

## 💰 成本与计费

- **一次查询 = 0.20 元**，微信支付成功后只够这一次；付完必须用相同参数加 `--out-trade-no` 再跑才能取结果。
- **同参重试不重复扣费**：`PENDING`、超时或网络抖动时，带着同一单号再查是接着等，不会新开一笔。
- **支付码约 15 分钟有效**（SkillPay）；过期未付不扣款，去掉单号重新下单。
- **计费边界**：
  - 付钱前被拒（`INVALID_ARGS` / `PLAN_LIMIT` 等）：**不扣款**。
  - 微信支付成功：已扣 0.20 元。
  - 任务结束并交付（含空结果 `NO_MATCH`）：单号作废（`CONSUMED`），空结果也算这次履约完成。如对结果有异议，可在微信账单页发起咨询或退款，平台按支付渠道规则协助处理。
  - 采集失败 `FAILED`：款已付；不要用同一单号反复刷；保留单号到官网说明后再决定是否重新下单或走账单咨询。
  - 付款后系统故障无法履约：保留 `out_trade_no`，到 [小红书账号诊断数据·按次查询](https://www.guaikei.com) 说明情况排查。

## ⏱️ 30 秒开始

对你的 AI 助手直接说：

> 用小红书按次查询，搜「露营装备」里点赞最多的 10 条。

助手会拉起微信支付。**一次查询 = 0.20 元 + 约 10–20 秒**。付完后它用同一次查询取回结果。下一次新问题再付 0.2 元。

自己跑也可以。零 npm 依赖，无需 API Key，无需登录小红书，也不用配置 TOKEN。无支付环境想走通链路时：加 `--dry-run`；样例成功输出见 `examples/sample-output.json`（示例数据，非实时）。

```bash
node scripts/search-cli.js --keyword "露营装备" --sort 2 --limit 10
node scripts/search-cli.js --keyword "露营装备" --sort 2 --limit 10 --dry-run
```

第一次运行会在屏幕上给出支付信息。付完后，用刚才那组参数加上 `--out-trade-no` 再执行一次，等这条命令自己结束。

Windows 下，带空格或中文的参数用双引号。

## 📋 复制就能查

```bash
# 点赞最多的笔记
node scripts/search-cli.js --keyword "露营装备" --sort 2 --limit 10

# 近一周的最新图文
node scripts/search-cli.js --keyword "早春穿搭" --type 2 --sort 1 --time 2 --limit 16

# 这个博主最近的作品（主页链接、短链或 user_id 都可以）
node scripts/post-cli.js --url "https://www.xiaohongshu.com/user/profile/xxx" --limit 16

# 只要粉丝、获赞、收藏
node scripts/post-cli.js --url "https://www.xiaohongshu.com/user/profile/xxx" --limit 0

# 这一条的正文、点赞、标签
node scripts/detail-cli.js --url "https://www.xiaohongshu.com/explore/xxx"

# 评论原文
node scripts/comment-cli.js --url "https://www.xiaohongshu.com/explore/xxx" --limit 9
```

排序：`--sort 0` 综合，`1` 最新，`2` 最多点赞，`3` 最多评论，`4` 最多收藏。时间：`--time 1` 一天内，`2` 一周内，`3` 半年内。只要视频加 `--type 1`，只要图文加 `--type 2`。

## 👀 效果案例（示意）

以下为对话链路摘要，数字与文案为示意；真实查询以接口快照为准。

1. **找爆款**  
   用户：搜「露营装备」点赞最高的 10 条。→ 支付 0.20 元（单号脱敏 `S…001`）。→ 返回多条标题/点赞/链接。→ 用户：对最高赞那条看评论。→ 再付 0.20 元，整理痛点。
2. **看博主**  
   用户：贴主页链接，要最近作品。→ 付 0.20 元。→ 拿到笔记列表与互动。→ 用户：看第一条详情。→ 再付 0.20 元。
3. **拆单条**  
   用户：贴笔记链接，要正文和点赞。→ 付 0.20 元跑详情。→ 返回正文/互动摘要。

付完后的 JSON 形状示例：

```json
{
  "status": "success",
  "error_code": "OK",
  "message": "ok",
  "out_trade_no": "S...",
  "task_id": "...",
  "request": { "skill_id": "xiaohongshu-pay", "action": "xhs_search", "keyword": "露营装备", "limit": 10 },
  "results": []
}
```

完整样例见 `examples/sample-output.json`；多状态信封见 `examples/sample-envelopes.json`。信封说明见 `references/contract.md`。退出码：`success` / `empty` / `payment_required` 为 0；`error` 为 1（详见 `references/errors.md`）。

## 🛠️ 命令一览

| 命令 | 作用 | 条数 |
| --- | --- | --- |
| `scripts/search-cli.js` | 关键词搜笔记 | 1–16，默认 16 |
| `scripts/post-cli.js` | 博主信息 / 作品列表 | 0–16，默认 10 |
| `scripts/detail-cli.js` | 单条笔记详情 | 1 |
| `scripts/comment-cli.js` | 单条笔记评论 | 1–9，默认 9 |

Agent 执行规则、支付步骤与错误处理见 `SKILL.md`。

## 🔐 数据来源与隐私

- 只读公开数据；不登录小红书账号。
- 唯一外联：`https://www.guaikei.com`（HTTPS）。
- 不采集私信、手机号、微信号等非公开联系方式。
- 支付凭据不得展示给用户或写入日志。详见 `SECURITY.md`。

## 📦 开发与校验

```bash
npm test
npm run validate
```

需要 Node.js 18+。零 npm 依赖。
