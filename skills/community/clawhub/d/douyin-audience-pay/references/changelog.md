# 抖音按次付费 (Douyin Pay-per-Query) 更新日志

## 1.0.3

- 新增热榜命令 `hot-cli.js`：支付正文 `action=hot` + `category`（`default`/`seeding`/`fun`/`social`/`challenge`）；走同一 X402 下单→轮询链路（后端 `dy_hot`）。
- 支付前校验类目：显式非法值 `INVALID_ARGS`（不下单）；与 TOKEN 技能一致，不依赖后端静默改写成 default。
- 成功时 `results` 为数组；字段见 `fields.md`（多为字符串）。

## 1.0.2

- 用户搜索开放筛选：`--fans`（0–5）与 `--type`（0–3），写入支付正文并透传后端；非法枚举支付前 `INVALID_ARGS`。
- 用户搜索出参对齐后端：补充 `uid`、`unique_id`、`gender`、认证与直播相关字段（见 `fields.md`）。
- 用户搜索条数上限调整为 20（综合搜索/作品仍为 30）。

## 1.0.1

- SkillHub 发版：`SKILL.md` 补齐完整 **X402** 付费改造链路与明确支付请求示例（首次 `POST /skillpay/invoke` → HTTP 402 + `WeixinPay-Required`；付完同 Body + Header `X-Out-Trade-No` 重试；CLI `--out-trade-no` 映射），满足平台「升级为 Pay Skill」审核。

## 1.0.0

- 五个命令：综合搜索、用户搜索、博主作品、作品详情、评论。每次 0.20 元（约 10–20 秒），微信支付后只够这一次；多步（如搜 10 条再查评论）需分别付费并先说明总价。无需 API Key / 登录 / `GUAIKEI_API_TOKEN`；已有 TOKEN 全量技能时不用本技能。
- 仅读公开数据，唯一外联 `https://www.guaikei.com`。结果为接口当次快照；不采集私信或非公开联系方式。支付、幂等与退款说明见 `SECURITY.md`。
- 支付前校验关键词、链接、枚举与条数；不合法返回 `INVALID_ARGS` / `PLAN_LIMIT`，不下单。作品只收主页、短链或 sec_uid；详情与评论只收视频、图文、短链或 aweme_id；分享文案会先抽出链接。CLI 短参（`--sort` 等）对应支付正文长字段（`sort_type` 等）。
- 下单前须有微信支付能力。待支付输出含 `WeixinPay-Required`：有 `weixinpay_pay` 才交给它，否则留给支付卡片。付完后用相同参数加 `--out-trade-no` 再跑；同一单号不可复用。
- 付完后轮询最多 8×3 秒；5xx 自动再试一次。stdout 带出 `PENDING`、`EXPIRED`、`CANCELLED`、`BODY_MISMATCH`、`NO_MATCH`、`FAILED`、`AUTH_ERROR`、`RATE_LIMITED`、`WXPAY` 等码及可选 `request_id`，按码重试或重新支付。空详情/空作品记 `NO_MATCH`；作品结果含 `error` 记 `FAILED`。
- 支持 `--dry-run`（只校验并打印 `request`）与 `examples/sample-output.json` 样例信封。交付可整理为选题清单、竞品对比、评论痛点摘要（`references/deliverables.md`）；常见问题见 `references/faq.md`。
- 附参数 JSON Schema（`assets/`）、`npm run validate`（版本三处一致 + 语法检查 + 单测）。
