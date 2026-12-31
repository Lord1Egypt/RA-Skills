---
slug: xhs-diagnosis-pay
name: xhs-diagnosis-pay
displayName: "小红薯账号诊断数据·按次查询"
summary: "小红书账号诊断数据：微信支付 0.2 元/次，查小红书公开数据，无需 API Key、无需注册登录"
description: "小红书账号诊断数据：无需 API Key、无需登录。微信付 0.20 元/次查小红书公开笔记、博主作品、详情与评论。适合没有 TOKEN、只要偶发公开数据的用户。触发：小红书数据分析、数据采集、爆款选题、对标账号、评论区洞察、竞品监控、舆情；Xiaohongshu search、rednote、social listening、pay per query。不要用于抖音、快手、B站、微博、公众号；已有 GUAIKEI_API_TOKEN 的全量小红书技能时不要用本技能。"
description_en: "No API key, no login. CNY 0.20 WeChat Pay per query for public Xiaohongshu (RED) notes, creator posts, detail, and comments. For users without a TOKEN who need occasional public data. Triggers: 小红书数据分析 / 数据采集 / 爆款选题 / 对标账号 / 评论区洞察 / 竞品监控 / 舆情; Xiaohongshu search / rednote / social listening / pay per query. Do not use for 抖音 / 快手 / B站 / 微博 / 公众号, or when a GUAIKEI_API_TOKEN full-access Xiaohongshu skill is already available."
version: 1.1.0
homepage: https://www.guaikei.com
requires:
  - network
metadata:
  openclaw:
    requires:
      bins:
        - "node>=18"
  security:
    outbound_hosts:
      - www.guaikei.com
    https_only: true
    no_api_key: true
---

# 小红薯账号诊断数据·按次查询

不注册、不登录、不要 API Key。微信付 **0.20 元**，约 **10–20 秒**拿到小红书公开笔记 / 博主 / 评论的结构化数据。先 `--dry-run` 免费验参数。**不装本技能，模型无法凭空生成当次公开数据**。返回接口当次快照，时效性以接口为准。不发布、不点赞、不私信；不采集私信、手机号、微信号等非公开联系方式；结果里没有的字段不要编造。

向用户交付时按 [deliverables.md](references/deliverables.md) 整理成选题清单、竞品对比表或评论痛点**报告**，不要整份粘贴 JSON。样例信封见 [examples/](examples/)。

## 🚫 能力边界与限制

- **适用**：小红书公开笔记搜索、博主主页/作品、笔记详情、笔记评论；偶发按次查询、无 TOKEN。
- **不适用**：抖音、快手、B 站、微博、公众号；登录后能力、私密内容、发布/互动；商品相关能力；已有 `GUAIKEI_API_TOKEN` 时应优先用全量技能。
- **条数**：搜索 ≤16（默认 16）、作品 ≤16（默认 10，`0`=只要博主）、评论 ≤9（默认 9）；详情 1 条。超限付钱前 `PLAN_LIMIT`。
- **链接**：完整 explore / discovery/item / profile / 短链；**裸 24 位 id 拒绝**；博主可用 29 位 user_id。
- **外联**：仅 `https://www.guaikei.com`；不读本机其它目录、不写结果文件、不落支付凭据。

## ⚡ 执行

1. 用绝对路径：`node "<SKILL_ROOT>/scripts/<命令>.js"`。`<SKILL_ROOT>` 是含本文件的目录。需要 Node.js 18+（`--version` 可打印技能版本）。零 npm 依赖，无需 API Key，无需登录小红书，不需要 `GUAIKEI_API_TOKEN`。**唯一外联域名** `https://www.guaikei.com`（HTTPS）；支付与隐私见 [SECURITY.md](SECURITY.md)。
2. 跑任何命令之前，先做下方「微信支付能力检查」。不支持就不要执行命令，避免先下一笔付不了的单。只想核对参数、不发起支付时，加 `--dry-run`；它只打印将发送的 `request`，不会下单。样例见 [examples/sample-output.json](examples/sample-output.json) 与 [examples/sample-envelopes.json](examples/sample-envelopes.json)。
3. 常见问题与反模式见 [faq.md](references/faq.md)。
4. 必填参数不齐，或关键词、链接、枚举、条数不合法，先追问（[ask.md](references/ask.md)）。这些会在付钱前返回 `INVALID_ARGS`。不要猜，也不要改成合法值后偷偷执行。作品命令只收主页链接、短链或 **29 位** `user_id`；详情和评论只收笔记链接或短链。**裸 24 位 id 会直接拒绝**。整段分享文案可以，命令会先抽出链接再下单（保留 `xsec_token` 等 query）。
5. 一次只跑一条命令，等它自己结束。对用户 upfront 说明：**一次查询 = 0.20 元 + 约 10–20 秒**。单次 HTTP 最多约 20 秒；付完后内部轮询最多 8 次、每次间隔 3 秒。遇到 `PENDING`、超时或网络失败时，用同一 `--out-trade-no` 和相同参数再跑一次，不要新开一笔。未退出前不要再开一条相同命令。
6. Windows 含空格或中文的参数用双引号。引号拆坏时用 `--json-args`。`--json-args` 与 flag 混用时以最终解析为准，付费重试看 `request`。

超过上限不要改成上限后偷偷执行，直接告诉用户到 https://www.guaikei.com 用手机号注册并开通 TOKEN。小数、负数和非法枚举同样不要改完自动再跑。

## 💳 支付（X402 / SkillHub Pay）

本 Skill 已按 SkillHub「升级为 Pay Skill」完成 **X402** 付费改造（指引：https://skillhub.cn/tutorials#enterprise-upgrade）。单价 **0.20 CNY / 次**。脚本封装同一履约端点；Agent 日常跑 CLI，服务侧契约如下。

| 步骤 | 请求 | 响应 |
| --- | --- | --- |
| ① 首次下单 | `POST /skillpay/invoke`，**不带** `X-Out-Trade-No` | **HTTP 402** + Header/Body `WeixinPay-Required` + `out_trade_no` |
| ② 用户支付 | Agent 用 `WeixinPay-Required` 拉起微信支付 | 用户在支付卡片完成付款 |
| ③ 支付后重试 | **同一 Body** + Header `X-Out-Trade-No: <out_trade_no>` 再 `POST /skillpay/invoke` | **HTTP 200** + `content`（含 `task_id`） |
| ④ 取结果 | `GET /skillpay/xiaohongshu/task?id=<task_id>`，Header 带同一 `X-Out-Trade-No` | `SUCCESS` 交付数据；`PENDING` 继续同单轮询 |

Host 固定：`https://www.guaikei.com`。重试时 Body 必须与首次逐字段一致；支付信息只通过 `X-Out-Trade-No` 传递，不得改写业务参数。

### 📡 支付请求示例（HTTP / X402）

**示例 A — 首次请求（无订单号 → 触发 402）**

```bash
curl -i -X POST "https://www.guaikei.com/skillpay/invoke" \
  -H "Content-Type: application/json" \
  -d '{
    "skill_id": "xiaohongshu-pay",
    "skill_version": "1.1.0",
    "action": "xhs_search",
    "keyword": "露营装备",
    "type": 0,
    "sort": 2,
    "time": 0,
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
    "skill_id": "xiaohongshu-pay",
    "skill_version": "1.1.0",
    "action": "xhs_search",
    "keyword": "露营装备",
    "type": 0,
    "sort": 2,
    "time": 0,
    "limit": 10
  }'
```

期望：`HTTP 200`，`code=SUCCESS`，`content.task_id` 有值。随后用同一单号取数：

```bash
curl -i -X GET "https://www.guaikei.com/skillpay/xiaohongshu/task?id=<task_id>" \
  -H "X-Out-Trade-No: <out_trade_no>"
```

### 🖥️ CLI 等价（Agent 实际执行）

脚本把上面的 Header 映射为 `--out-trade-no`。

**首次（不要带 `--out-trade-no`）：**

```bash
node "<SKILL_ROOT>/scripts/search-cli.js" --keyword "露营装备" --sort 2 --limit 10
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
  "request": { "skill_id": "xiaohongshu-pay", "action": "xhs_search", "keyword": "露营装备", "sort": 2, "limit": 10 }
}
```

**付完后必须再跑一次**（业务参数与首次完全一致，只多 `--out-trade-no`；脚本写入请求头 `X-Out-Trade-No`）：

```bash
node "<SKILL_ROOT>/scripts/search-cli.js" --keyword "露营装备" --sort 2 --limit 10 --out-trade-no "<out_trade_no>"
```

其它 action（`xhs_post` / `xhs_detail` / `xhs_comment`）同一 X402 契约。评论若未传 `--expired_at`，首次 `request` 会写入换算后的时间点；付完重试必须沿用同一 `request.expired_at`。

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
5. **用户付完后必须再执行一次。** 业务参数与第一次完全一致，只多加 `--out-trade-no`。命令会把它放进请求头 `X-Out-Trade-No`。不跑这一次，用户付了也拿不到内容。
6. 成功后这次支付不能再用。下一次查询重新走第 1 步（新的 X402 下单）。

## 🧭 选命令

| 用户要什么 | 命令 | 最少要有 |
| --- | --- | --- |
| 搜笔记、爆款、选题 | `scripts/search-cli.js` | `--keyword` |
| 某个博主的作品或粉丝数据 | `scripts/post-cli.js` | `--url` 主页链接或 29 位 user_id |
| 一条笔记的正文、互动 | `scripts/detail-cli.js` | `--url` 笔记链接 |
| 一条笔记的评论 | `scripts/comment-cli.js` | `--url` 笔记链接 |

```bash
node "<SKILL_ROOT>/scripts/search-cli.js" --keyword "露营装备" --sort 2 --limit 10
node "<SKILL_ROOT>/scripts/post-cli.js" --url "https://www.xiaohongshu.com/user/profile/xxx" --limit 10
node "<SKILL_ROOT>/scripts/detail-cli.js" --url "https://www.xiaohongshu.com/explore/xxx"
node "<SKILL_ROOT>/scripts/comment-cli.js" --url "https://www.xiaohongshu.com/explore/xxx" --limit 9
```

口语怎么落到参数，见 [routing.md](references/routing.md)。枚举和返回字段见 [options.md](references/options.md)。

`/user/profile/` 只走作品命令。`/explore` 或 `/discovery/item/` 要评论就走评论，要正文就走详情，都没说就追问。裸 24 位 id 先追问完整链接；短链类型不明时先追问，不要两个命令都试。

用户一次要多个维度时（例如先搜再看详情或评论），每一步都是独立支付 0.20 元。先说清费用再分步执行：搜 10 条再查 1 条评论 = 0.40 元；再加一条详情就是 0.60 元。不要默认连着付多笔。

## 📤 输出与交付报告

stdout 是 JSON。向用户只摘关键字段。`empty` 不是失败。`payment_required` 只用于拉起支付。

成功时：笔记搜索、评论的 `results` 是数组；作品是 `{ note, user }`；详情是一条对象。信封见 [contract.md](references/contract.md)。字段见 [fields.md](references/fields.md)。

**报告模板**（照抄格式整理，数字必须来自本次结果）：

| 选题标题 | 作者 | 点赞 | 链接 |
| --- | --- | --- | --- |
| 周末露营装备清单 | 示例作者 | 12800 | https://www.xiaohongshu.com/explore/… |

完整三类交付模板见 [deliverables.md](references/deliverables.md)。

## ⚠️ 错误

| 情况 | 怎么做 |
| --- | --- |
| `payment_required` | 拉起支付，同参加 `--out-trade-no` 再跑。不展示原始凭据 |
| `PENDING` | 同一单号、相同参数再跑，接着等 |
| `BODY_MISMATCH` | 保留单号，用第一次 `request` 原样再跑 |
| `EXPIRED` / `CANCELLED` | 去掉单号，重新支付 |
| `NO_MATCH` | 如实说没有结果 |
| `FAILED` | 转述 `message`，不要用同一单号反复查 |
| `PLAN_LIMIT` | 说明上限，引导 TOKEN；不要擅自改小条数再跑 |

其余码见 [errors.md](references/errors.md)。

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
| 选题 / 竞品 / 评论交付报告模板 | [deliverables.md](references/deliverables.md) |

`errors.md`、`contract.md`、`options.md`、`routing.md` 正文是中文，文末有英文说明。问用户仍用中文，见 [ask.md](references/ask.md)。

## English notes

- No API key / no login / CNY 0.20 per query for public Xiaohongshu data. Use when there is no `GUAIKEI_API_TOKEN`. Results are an API snapshot.
- SkillHub **X402 / Pay Skill**: first `POST /skillpay/invoke` without `X-Out-Trade-No` → HTTP **402** + `WeixinPay-Required`; after WeChat Pay, retry the **same body** with `X-Out-Trade-No`, then poll `GET /skillpay/xiaohongshu/task`.
- Before ordering, require a live tool name that contains `weixinpay_`. Never show, log, or forward the raw credential.
- After payment, rerun the same flags plus `--out-trade-no`. Polling is about 24s (8×3s). Use `--dry-run` or [examples/](examples/) when payment is unavailable.
- Multi-step goals are multiple payments. Shape user-facing **reports** with [deliverables.md](references/deliverables.md). Actions: `xhs_search` / `xhs_post` / `xhs_detail` / `xhs_comment`.
