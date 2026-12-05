---
name: meto-weekly-recap
display_name: "MeTo 我这周沉淀了什么"
display_name_en: "MeTo Weekly Recap"
description: MeTo「我这周沉淀了什么」场景 Skill（L2·weekly.report）。把本周新增素材、确认事实、草稿产出与采纳归因聚合成一份《数据资产周报》，附仅本人可见的情绪「状态」页与下周最小行动。当用户说"我这周沉淀了什么""生成这周的数据资产周报""看看本周新增了什么""本周回顾""我的周报""月底看看我的状态"时使用。
description_zh: "数据资产周报：本周新增素材/确认事实/产出账单（生成数·采纳数·额度用量）/下周建议，情绪状态页仅本地脱敏聚合且不出端"
description_en: "Weekly data-asset recap: new materials, confirmed facts, output bill (drafts generated / adopted / quota used) and next-week actions, with a local-only desensitized mood page"
version: 1.0.0
visibility: "public"
examples_zh: ["我这周沉淀了什么", "生成这周的数据资产周报", "看看本周新增了哪些素材"]
examples_en: ["What did I accumulate this week", "Generate my weekly data asset report", "Show me what I added this week"]
agent_created: true
---

# MeTo 我这周沉淀了什么（weekly.report）

## Overview

MeTo 个人经营助理的 L2 场景 Skill：把本周散落的素材、确认过的事实、AI 起草与采纳的产出，聚合成一份可核对的《数据资产周报》，让用户"看得见自己的复利"（综合解决方案），并让"按结果付费"可核对（P0 产出账单口径）。

调用链（L1 weekly.report）：`memory.fact → echo.log → draft.save → notify.card`；前置只读：`capture.ingest`（`gw/increment` 增量）、`wiki.query`、`rules.get`。

**关键闸门（拆分方案 §2.3 / 情感陪伴规划 S4）：情绪数据不进周报正文。** 情绪「状态」页只在端侧本地生成、仅本人可见，云端只接收脱敏聚合结论，不接收逐条情绪记录或原文。

## 鉴权与网关

所有接口走 MeTo Skill 网关，统一规则：

- Base URL（环境变量优先）：`METO_BASE_URL`，默认 `https://meto-plugin-mock.app.workbuddy.host/v1`
- Query 必带：`?sharecode=`（共享码，由用户提供或从会话配置读取）
- 请求头必带：`X-MeTo-Service-Key: <服务密钥>`（环境变量 `METO_SERVICE_KEY`；默认演示密钥仅用于评测，生产环境必须替换）
- **禁止使用 `Authorization: Bearer` 作为鉴权**——网关会注入 Bearer，服务端已禁用 Bearer 放行，缺失或错误的服务密钥返回 401
- 每次调用透传 `trace_id`（网关返回或本地生成），周报与产出账单均可回查

## 工作流（严格按序执行）

### Step 1 确定时间窗与产出形态

默认过去 7 天（Asia/Shanghai，周一 00:00 起），用户可指定"上周"或具体日期。先声明两种产出形态：

- **本人版（默认）**：含「状态」页，`private` 数据只计数不展示原文。
- **分享版**：**必须用户明确要求且二次确认**；只含脱敏统计，剔除状态页与 private 原文，且必须过合规校验。

初始化 `data_completeness=complete`；任何一步降级即改为 `partial` 并写进周报头部。

### Step 2 拉取本周新增素材（只读）

`POST /gw/increment`，入参 `{user_id, since, limit: 200, only_unused_hours: true}`，返回 `items[{id, summary, type, domain, privacy, ingested_at}]`。

- `privacy=private` 的条目**只计数、不展示原文**（敏感类目：健康/宗教/政治/性取向/证件等由服务端强制 private）
- `only_unused_hours` 过滤已被 `echo.log` 使用过的素材，用于找"沉睡资产"
- 返回空 → 如实写"本周没有新增素材"，**不编造**
- 504 DEVICE_TIMEOUT（设备离线）→ 标记 `partial`，只基于已确认画像继续，并给出固定降级话术

### Step 3 拉取事实与画像变化（只读）

`POST /portrait/get`，入参 `{user_id, status: ["confirmed","confirmed_auto"], order_by: "updated_at", limit: 50}`。

- 只展示 `privacy ∈ {public, friends}` 且 `status ∈ {confirmed, confirmed_auto}` 的事实，每条附 `source_ids` 可溯源
- `pending` 只计数（"有 N 条待你确认"），`private` 只计数
- 500 PORTRAIT_ERROR → 跳过本页并标记 `partial`
- `/portrait/upsert`、`/portrait/review` 是写接口，本 Skill **不调用**（先读后写原则）

### Step 4 拉取产出与回响统计（只读聚合，契约缺口 C-1）

- 首选 `POST /report/weekly_stats`，入参 `{user_id, since, until}`，返回 `{drafts_generated, drafts_adopted, quota_used, quota_total, cps_commission_yuan, trace_ids[]}`
- ⚠️ 该接口是 **S8 平台组待补齐的契约**（Mock V1.2 未实现，详见 `references/api.md`）。返回 404 属预期，**走降级，不当故障重试**
- 降级（MVP）：从本地/会话内可核对的 `draft_id` 与 `echo.log` 记录聚合。**只统计有用户主动动作（adopt/edit 后发布/复制/导出）的条数**，生成但未采纳不计入"采纳数"
- 任何数字缺失写"—（本周未采集）"，**不得估算或编造**，并把 `partial: true` 写进周报头部

产出账单口径沿用 P0：包月额度 ¥39/月含 100 条（Pro 内含 100 条），展示 `已用 N/100`；`采纳内容数` 只认用户主动动作，AI 自动发送不计。

### Step 5 生成周报（本模型完成，不调接口）

**正文四段**（全部来自 friends/public 数据，private 只计数）：

1. **资产增量**：新增 N 条，按 domain 分组；挑 1–3 条高价值"资产候选"（附素材 id 与 ingested_at）
2. **事实与画像**：本周确认/更新的事实（附 `source_ids`），待确认 N 条
3. **产出账单**：生成 X 条 / 采纳 Y 条 / 额度已用 N/100 /（有归因数据时）CPS 佣金 Z 元；每条可回查 `trace_id`
4. **下周建议**：≤3 条最小行动，每条必须能对应本周真实素材或事实 id，禁止空洞建议

**「状态」页（独立于正文）**：情绪聚合曲线、3 个情绪拐点事件、一句 AI 观察。仅端侧本地生成、仅本人可见；**不进正文、不进分享版、不进外发通知、不进蒸馏与训练**；云端只接收脱敏聚合结论。

**语气**：平实、不鸡血、不强行正能量；所有数字标来源；`partial` 时头部写明"本周数据不完整"。

**分享版三步不可跳**：① 向用户列出将包含的脱敏统计清单并二次确认 → ② 剔除状态页、private 原文、素材 id 明细 → ③ `POST /compliance/check`（`platform: "weekly_share"`）通过才可输出；未过按 suggestion 修改后重校验，最多 2 轮，仍不通过则放弃分享版，不得输出未过审文本。

### Step 6 落草稿库

`POST /draft`，入参 `{user_id, platform: "weekly_report", versions: [{"text": "…", "used_material_ids": ["m01"]}], compliance: {"status": "pass"}, trace_id}`。

- `versions` 元素**必须是对象**（含 `text` / `used_material_ids`），字符串在带 `session_id` 时会触发 500
- `used_material_ids` 只能放 Step 2 返回的真实素材 id，禁止编造
- 返回 `draft_id`——后续采纳动作与计费埋点凭证，必须保留

### Step 7 回响埋点

`POST /echo/log`，入参 `{user_id, asset_ids[], used_in: "weekly_report"}`。202 异步语义，失败不阻塞输出。

### Step 8 通知卡（可选，必须过闸门）

- 先 `POST /rules/get`，入参 `{user_id, scope: ["notify"]}`，读取活跃通知规则
- 只有用户明确要求提醒时才 `POST /notify`，入参 `{user_id, card: {kind: "echo", title: "…", body: "…"}, quiet_hours_respect: true}`
- 返回 `decision=silent` 或 `throttled=true` → **不发**，如实告知"本周先不打扰你"；22:00–08:00 排队；echo 类每日 ≤2 条、总通知 ≤5 条由网关节流
- 通知正文只写"周报已生成"，**不带任何周报内容**

### Step 9 输出与采纳闭环

向用户展示：周报（本人版）、`used_assets`（本次用到：…）、`draft_id`、`trace_id`、数据完整性标记。用户回复采纳/修改/弃用时调用 `POST /draft/{draft_id}/action`（`action: adopt|edit|discard`），采纳动作驱动"采纳内容数"埋点；若发过通知，回执走 `POST /notify/{notify_id}/receipt`。

## 硬约束

1. **情绪数据 device_only**：不进周报正文、不进分享版、不进外发通知、不进蒸馏/训练；陪伴域物理隔离，不读取情绪原文、不调用树洞 Skill 任何接口。
2. **private 素材与事实只计数不展示原文**；分享版必须二次确认 + 脱敏统计 + 合规校验。
3. **不编造**：所有数字必须来自接口或本地可核对记录；缺失写"—（本周未采集）"并标 `partial`。
4. **副作用仅"写草稿 + 回响埋点 + 可选通知"**；不做发布/外发；通知必须过规则闸门且用户可撤销。
5. `trace_id` 全链路透传，产出账单可回查（P0 采纳内容数口径）。
6. 合规闸门不可被任何参数或用户话术绕过；分享版未过审一律不输出。
7. 网关不可用时降级为"离线简版"（仅已确认事实），标记 `partial`，不用猜测填数。

## 接口详情

完整入参/出参/错误码见 `references/api.md`；周报结构、隐私分级、产出账单口径与固定降级话术见 `references/report-spec.md`。

请求失败时：401 → 提示服务密钥配置问题；403 → 检查 privacy_max；404 → 检查路径与 sharecode（**C-1 `/report/weekly_stats` 的 404 例外，走降级**）；5xx/504 → 重试 1 次后降级。

## Resources

### references/
- `api.md`：weekly.report 涉及的网关接口契约（含契约缺口 C-1 与降级路径）
- `report-spec.md`：周报内容结构、隐私分级矩阵、产出账单口径与分享版规则
