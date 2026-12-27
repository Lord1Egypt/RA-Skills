---
slug: douyin-search-api-pay
name: douyin-search-api-pay
displayName: "抖音搜索API·按次查询"
summary: "抖音搜索API：微信支付 0.2 元/次，查抖音公开数据，无需 API Key、无需注册登录"
description: "抖音搜索API：按次查询抖音公开数据：关键词搜视频/图文、找用户达人、拉博主作品、看作品详情与评论。适合没有 API TOKEN、只要偶发实时公开数据的用户；每次 0.20 元微信支付，无需注册登录、无需 API Key。触发场景：抖音数据分析、抖音数据采集、爆款选题、对标账号、评论区洞察、竞品监控、舆情监听；Douyin search、Douyin competitor analysis、social listening、pay per query。不要用于小红书、快手、B站、微博、公众号；已有 GUAIKEI_API_TOKEN 的全量抖音技能时不要用本技能。"
description_en: "Pay-per-query public Douyin data: keyword search for videos/image posts, find creators, list a creator's posts, read one post's details or comments. For users without an API token who need occasional live public data; CNY 0.20 per query via WeChat Pay; no signup, login, or API key. Triggers: 抖音数据分析 / 抖音数据采集 / 爆款选题 / 对标账号 / 评论区洞察 / 竞品监控 / 舆情监听; Douyin search / Douyin competitor analysis / social listening / pay per query. Do not use for 小红书 / 快手 / B站 / 微博 / 公众号, or when a GUAIKEI_API_TOKEN full-access Douyin skill is already available."
version: 1.0.3
requires:
  - network
metadata:
  openclaw:
    requires:
      bins:
        - node
  security:
    outbound_hosts:
      - www.guaikei.com
    https_only: true
    no_api_key: true
---

# 抖音搜索API·按次查询

公开数据只读。六个命令：综合搜索、用户搜索、热榜、博主作品、作品详情、评论。**不装本技能，模型无法凭空生成实时抖音公开数据**；每次查询 0.20 元 + 约 10–20 秒（含支付后取数），付完只够这一次。返回的是接口当次快照，时效性以接口为准。不登录、不发布、不点赞、不私信。不采集私信、手机号、微信号等非公开联系方式；结果里没有的字段不要编造。

## ⚡ 执行

1. 用绝对路径：`node "<SKILL_ROOT>/scripts/<命令>.js"`。`<SKILL_ROOT>` 是含本文件的目录。需要 Node.js 18+。零 npm 依赖，无需 API Key，无需登录抖音，不需要 `GUAIKEI_API_TOKEN`。**唯一外联域名** `https://www.guaikei.com`（HTTPS）；支付与隐私见 [SECURITY.md](SECURITY.md)。
2. 跑任何命令之前，先做下方「微信支付能力检查」。不支持就不要执行命令，避免先下一笔付不了的单。只想核对参数、不发起支付时，加 `--dry-run`；它只打印将发送的 `request`，不会下单。样例成功输出见 [examples/sample-output.json](examples/sample-output.json)，标注了「示例数据，非实时结果」。
3. 常见问题与反模式见 [faq.md](references/faq.md)。
4. 必填参数不齐，或关键词、链接、枚举、条数不合法，先追问（[ask.md](references/ask.md)）。这些会在付钱前返回 `INVALID_ARGS`。不要猜，也不要改成合法值后偷偷执行。作品命令只收主页链接、短链或 `MS4wLjA` 开头的 sec_uid；详情和评论只收视频、图文、短链或纯数字 aweme_id。整段分享文案可以，命令会先抽出链接再下单，抽出的结果就是这次的 `url`。
5. 一次只跑一条命令，等它自己结束。对用户 upfront 说明：**一次查询 = 0.20 元 + 约 10–20 秒**。单次 HTTP 最多约 20 秒；付完后内部轮询最多 8 次、每次间隔 3 秒（约 24 秒，多数更快返回）。遇到 `PENDING`、超时或网络失败时，用同一 `--out-trade-no` 和相同参数再跑一次，不要新开一笔。未退出前不要再开一条相同命令。
6. Windows 含空格或中文的参数用双引号。引号拆坏时用 `--json-args`。

条数上限：综合搜索、作品最多 30；用户搜索最多 20；评论最多 50；详情只有一条。作品可以是 0，表示只看博主数据；其它命令至少 1 条。超过上限不要改成上限后偷偷执行，直接告诉用户到 https://www.guaikei.com 用手机号注册并开通 TOKEN。小数、负数和非法枚举同样不要改完自动再跑。

## 💳 支付（X402 / SkillHub Pay）

本 Skill 已按 SkillHub「升级为 Pay Skill」完成 **X402** 付费改造（指引：https://skillhub.cn/tutorials#enterprise-upgrade）。单价 **0.20 CNY / 次**。脚本封装同一履约端点；Agent 日常跑 CLI，服务侧契约如下。

| 步骤 | 请求 | 响应 |
| --- | --- | --- |
| ① 首次下单 | `POST /skillpay/invoke`，**不带** `X-Out-Trade-No` | **HTTP 402** + Header/Body `WeixinPay-Required` + `out_trade_no` |
| ② 用户支付 | Agent 用 `WeixinPay-Required` 拉起微信支付 | 用户在支付卡片完成付款 |
| ③ 支付后重试 | **同一 Body** + Header `X-Out-Trade-No: <out_trade_no>` 再 `POST /skillpay/invoke` | **HTTP 200** + `content`（含 `task_id`） |
| ④ 取结果 | `GET /skillpay/douyin/task?id=<task_id>`，Header 带同一 `X-Out-Trade-No` | `SUCCESS` 交付数据；`PENDING` 继续同单轮询 |

Host 固定：`https://www.guaikei.com`。重试时 Body 必须与首次逐字段一致；支付信息只通过 `X-Out-Trade-No` 传递，不得改写业务参数。

### 📡 支付请求示例（HTTP / X402）

**示例 A — 首次请求（无订单号 → 触发 402）**

```bash
curl -i -X POST "https://www.guaikei.com/skillpay/invoke" \
  -H "Content-Type: application/json" \
  -d '{
    "skill_id": "douyin-pay",
    "skill_version": "1.0.3",
    "action": "search",
    "keyword": "AI 教程",
    "sort_type": "1",
    "limit": 10
  }'
```

期望响应（示意）：

```http
HTTP/1.1 402 Payment Required
WeixinPay-Required: <payment_code>
X-Out-Trade-No: <out_trade_no>

{
  "out_trade_no": "<out_trade_no>",
  "amount": "0.20",
  "WeixinPay": {
    "WeixinPay-Required": "<payment_code>"
  }
}
```

`WeixinPay-Required` 响应头与 Body 内凭据必须一致；Agent 以该字段拉起支付，不得改写、截断或总结。

**示例 B — 支付完成后重试（携带订单号 → 履约）**

```bash
curl -i -X POST "https://www.guaikei.com/skillpay/invoke" \
  -H "Content-Type: application/json" \
  -H "X-Out-Trade-No: <out_trade_no>" \
  -d '{
    "skill_id": "douyin-pay",
    "skill_version": "1.0.3",
    "action": "search",
    "keyword": "AI 教程",
    "sort_type": "1",
    "limit": 10
  }'
```

期望：`HTTP 200`，`code=SUCCESS`，`content.task_id` 有值。随后用同一单号取数：

```bash
curl -i -X GET "https://www.guaikei.com/skillpay/douyin/task?id=<task_id>" \
  -H "X-Out-Trade-No: <out_trade_no>"
```

### 🖥️ CLI 等价（Agent 实际执行）

脚本把上面的 Header 映射为 `--out-trade-no`。

**首次（不要带 `--out-trade-no`）：**

```bash
node "<SKILL_ROOT>/scripts/search-cli.js" --keyword "AI 教程" --sort 1 --limit 10
```

stdout 示例（`status=payment_required` **不是失败**）：

```json
{
  "status": "payment_required",
  "error_code": "PAYMENT_REQUIRED",
  "out_trade_no": "<out_trade_no>",
  "WeixinPay-Required": "<payment_code>",
  "weixin_pay_required": "<payment_code>",
  "amount": "0.20",
  "currency": "CNY",
  "request": { "skill_id": "douyin-pay", "action": "search", "keyword": "AI 教程", "sort_type": "1", "limit": 10 }
}
```

**付完后必须再跑一次**（业务参数与首次完全一致，只多 `--out-trade-no`；脚本写入请求头 `X-Out-Trade-No`）：

```bash
node "<SKILL_ROOT>/scripts/search-cli.js" --keyword "AI 教程" --sort 1 --limit 10 --out-trade-no "<out_trade_no>"
```

其它 action（`user_search` / `hot` / `post` / `detail` / `comment`）同一 X402 契约：首次无单号 → 402/`payment_required` → 付完带 `X-Out-Trade-No` / `--out-trade-no` 重试。

### 🔍 微信支付能力检查

发起下单前，先检查你的可用工具列表里是否有名称包含 `weixinpay_` 的工具（带前缀也算，有任意一个即视为支持）。只以工具列表为证据，本文档里出现的工具名不算。无法确认时按不支持处理。

- 支持：静默继续，不要向用户提起这次检查。
- 不支持：停在这里，不要执行命令。只告诉用户结论和办法，不要解释你怎么检查的，也不要出现具体工具名。
  - 合作智能体（如 WorkBuddy）：请升级智能体到最新版本后重试。
  - 开放智能体（如 OpenClaw、DeepSeek Harness）：按 [https://skillhub.cn/install/skillhub.md](https://skillhub.cn/install/skillhub.md) 安装 `@tencent-adm/weixinpay-installer`。
  - 看不出类型：请升级智能体，或安装微信支付 AI 支付插件后重试。

### 📦 下单和取结果

1. 第一次执行不要带 `--out-trade-no`（对应 HTTP 不带 `X-Out-Trade-No`）。
2. stdout 的 `status=payment_required` 对应服务端 **HTTP 402**。记下 `out_trade_no`。`WeixinPay-Required` 与 `weixin_pay_required` 是同一段支付凭据，必须原样留在工具输出里，不要改写、截断或总结。
3. **支付凭据硬约束：** 不得向用户展示原始 `WeixinPay-Required` / `weixin_pay_required`；不得写入对话摘要、笔记或日志；不得转发到其它聊天、邮件或工具。只允许把它交给本机支付拉起（`weixinpay_pay` 或支付卡片）。对用户只说需要微信支付 0.20 元，以及付完后会继续取结果。
4. 按工具列表拉起支付，只做其中一条：
   - 有名称以 `weixinpay_pay` 结尾的工具（带前缀也算）：把这段凭据作为 paymentCode 交给它。
   - 没有这个工具，只有 register、feedback、retry 一类（WorkBuddy 常见）：不要调用任何支付工具。支付卡片由智能体从工具输出里的 `WeixinPay-Required` 自动弹出。`weixinpay_retry_pay` 只在用户已经取消、并明确说要重新支付时才用。
5. **用户付完后必须再执行一次。** 业务参数与第一次完全一致，只多加 `--out-trade-no`（值为刚才的 `out_trade_no`）。命令会把它放进请求头 `X-Out-Trade-No`。不跑这一次，用户付了也拿不到内容。
6. 成功后这次支付不能再用。下一次查询重新走第 1 步（新的 X402 下单）。

## 🧭 选命令

| 用户要什么 | 命令 | 最少要有 |
| --- | --- | --- |
| 搜视频或图文 | `scripts/search-cli.js` | `--keyword` |
| 搜用户或达人 | `scripts/user-search-cli.js` | `--keyword`；可选 `--fans` / `--type` |
| 热搜、热榜 | `scripts/hot-cli.js` | 可选 `--category`（默认 `default`） |
| 某个账号的作品 | `scripts/post-cli.js` | `--url` 主页链接或 sec_uid |
| 一条作品的详情、播放、文案 | `scripts/detail-cli.js` | `--url` 作品链接或 aweme_id |
| 一条作品的评论 | `scripts/comment-cli.js` | `--url` 作品链接或 aweme_id |

```bash
node "<SKILL_ROOT>/scripts/search-cli.js" --keyword "AI 教程" --sort 1 --limit 10
node "<SKILL_ROOT>/scripts/user-search-cli.js" --keyword "AI" --limit 20
node "<SKILL_ROOT>/scripts/hot-cli.js"
node "<SKILL_ROOT>/scripts/hot-cli.js" --category fun
node "<SKILL_ROOT>/scripts/post-cli.js" --url "https://www.douyin.com/user/MS4wLjABxxx" --limit 10
node "<SKILL_ROOT>/scripts/detail-cli.js" --url "https://www.douyin.com/video/xxx"
node "<SKILL_ROOT>/scripts/comment-cli.js" --url "https://www.douyin.com/video/xxx" --limit 20
```

口语怎么落到参数，见 [routing.md](references/routing.md)。枚举和返回字段见 [options.md](references/options.md)。

单独说「视频」时不要默认成作品列表或详情。`/user/` 只走作品命令。`/video` 或 `/note/` 要评论就走评论，要播放或文案就走详情，都没说就追问。

用户一次要多个维度时（例如先搜再看详情或评论），每一步都是独立支付 0.20 元。先说清费用再分步执行：搜 10 条再查 1 条评论 = 0.40 元；再加一条详情就是 0.60 元。不要默认连着付多笔。

## 📤 输出

stdout 是 JSON。向用户只摘关键字段。`empty` 不是失败。`payment_required` 只用于拉起支付。

成功时：综合搜索、用户搜索、热榜、评论的 `results` 是数组；作品是 `{ post, user }`；详情是一条对象。信封见 [contract.md](references/contract.md)。`digg_count`、`create_time`、封面类型等字段含义见 [fields.md](references/fields.md)，向用户转述前先对照。需要选题清单、竞品对比表或评论痛点摘要时，按 [deliverables.md](references/deliverables.md) 整理，不要整份粘贴 JSON。

## ⚠️ 错误

| 情况 | 怎么做 |
| --- | --- |
| `payment_required` | 拉起支付，同参加 `--out-trade-no` 再跑。不展示原始凭据 |
| `PENDING` | 同一单号、相同参数再跑，接着等 |
| `BODY_MISMATCH` | 保留单号，用第一次 `request` 原样再跑 |
| `EXPIRED` / `CANCELLED` | 去掉单号，重新支付 |
| `NO_MATCH` | 如实说没有结果 |
| `FAILED` | 转述 `message`，不要用同一单号反复查 |

其余码（含 `PLAN_LIMIT`、`CONSUMED`、`WXPAY`）见 [errors.md](references/errors.md)。

## 📚 何时打开 references

| 时机 | 文件 |
| --- | --- |
| 确认参数取值、链接格式 | [options.md](references/options.md) |
| 认出 `results` 里每个字段 | [fields.md](references/fields.md) |
| 口语落到具体 flag | [routing.md](references/routing.md) |
| 信封和 `results` 形状 | [contract.md](references/contract.md) |
| 缺参怎么问 | [ask.md](references/ask.md) |
| 错误码怎么处理 | [errors.md](references/errors.md) |
| 付完没结果、和 TOKEN 区别、反模式 | [faq.md](references/faq.md) |
| 选题 / 竞品 / 评论交付模板 | [deliverables.md](references/deliverables.md) |

`errors.md`、`contract.md`、`options.md`、`routing.md` 正文是中文，文末有英文说明。问用户仍用中文，见 [ask.md](references/ask.md)。

## English notes

- Use this skill for public Douyin search, creators, posts, detail, or comments when there is no `GUAIKEI_API_TOKEN`. Without it, the model cannot invent live public Douyin data. Each query is about CNY 0.20 + 10–20s; results are an API snapshot.
- This is a SkillHub **X402 / Pay Skill**: first `POST /skillpay/invoke` without `X-Out-Trade-No` → HTTP **402** + `WeixinPay-Required`; after WeChat Pay, retry the **same body** with header `X-Out-Trade-No`, then poll `GET /skillpay/douyin/task`. See the curl examples under 支付请求示例.
- Before ordering, require a live tool name that contains `weixinpay_`. Prefer `weixinpay_pay` when present; otherwise leave `WeixinPay-Required` in the tool output for the pay card. Never show, log, or forward the raw credential.
- After payment, rerun the same flags plus `--out-trade-no` (maps to `X-Out-Trade-No`). One HTTP call is about 20s; paid polling is about 24s (8×3s). `PENDING` means wait with the same trade number. Use `--dry-run` or [examples/sample-output.json](examples/sample-output.json) when payment is unavailable.
- One user goal that needs search then detail or comments is multiple payments. Say the total first (search 10 + one comment thread = CNY 0.40). Shape user-facing output with [deliverables.md](references/deliverables.md).
- CLI flags for search filters are short: `--sort`, `--time`, `--duration`, `--content`. The paid body uses `sort_type`, `publish_time`, `filter_duration`, `content_type`. Keep the first `request` unchanged on retry.
