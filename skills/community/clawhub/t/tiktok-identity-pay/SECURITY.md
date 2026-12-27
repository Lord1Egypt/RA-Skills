# 安全与隐私

付费 Skill 信任评级相关披露。本文件与 README「数据来源与隐私」、`SKILL.md` 执行说明一致。

## 支付对象

- 金额：每次查询 **0.20 元**（人民币）。
- 渠道：智能体侧的**微信支付**（`weixinpay_pay` 或宿主自动弹出的支付卡片）。
- 本技能**不收款、不保存支付凭据**。`WeixinPay-Required` / `weixin_pay_required` 只允许交给本机支付拉起，不得展示给用户、写入日志或转发。

## 数据去向

- **唯一外联域名**：`https://www.guaikei.com`（HTTPS）。下单路径 `/skillpay/invoke`，取结果路径 `/skillpay/tiktok/task`。主机写死在 `scripts/config.js`，不可用环境变量改写。
- **发出字段**：业务参数（关键词或链接、排序/条数等）以及付完后的 `out_trade_no`。不发送 TikTok 账号、密码、Cookie；不要求登录 TikTok；不使用 `GUAIKEI_API_TOKEN`。
- **本地**：技能脚本不把支付凭据或搜索历史写入本机文件；凭据只出现在当次 stdout，交给宿主支付拉起。
- **返回内容**：公开页面可读的结构化快照。不含私信，也不含平台未公开的手机号、微信号。结果里没有的联系方式不要编造。

## 订单幂等

- 第一次执行不要带 `--out-trade-no`；待支付信封给出单号后，用户付完必须用**相同业务参数**加上该单号再跑一次。
- 同一单号只能履约成功一次；成功或 `CONSUMED` 后不得复用。
- `PENDING` / 超时：同一单号与相同参数再查，不要新开一笔。
- `BODY_MISMATCH`：保留单号，用第一次 `request` 原样重试。
- `EXPIRED` / `CANCELLED`：去掉单号重新下单。
- **下单请求（无单号的 POST）遇到 5xx / 429 不会自动重试**；Agent 也不要立刻同参再跑，以免重复开单。付款后带同一 `--out-trade-no` 的同参重试不重复扣费。仅取结果的 GET 轮询会对 5xx / 429 自动短退避再试一次。

## 退款与失败

- 支付码约 15 分钟有效；过期未付不扣款，去掉单号重新下单即可。
- 微信支付成功即扣 0.20 元。任务交付（含空结果）后单号作废，视为本次履约完成。如对结果有异议，可在微信账单页发起咨询或退款，平台按支付渠道规则协助处理。
- 付钱前参数错误不扣款；`PENDING` 同参重试不重复扣。
- 付款后因系统故障无法履约：保留 `out_trade_no`（及当时 `request`），到 [TikTok身份标识数据·按次查询](https://www.guaikei.com) 说明情况排查。

## 静态安全边界（运行时脚本）

- 运行时 CLI（`*-cli.js`、`run.js`、`pay.js`、`url.js`、`keyword.js`、`config.js`）不使用 `eval` / `new Function`，也不派生 shell。
- 发布前请跑：`npm run validate`。

## 维护

- 版本变更同步 `package.json`、`SKILL.md` frontmatter、`references/changelog.md`（`npm run check-version`）。
- 目标节奏：至少每月审阅一次 changelog；安全或支付相关缺陷优先修复并发版。
