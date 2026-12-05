---
name: 1688-shop-consultant-trial
description: "1688 开店顾问 0 元试用开通技能。当商家咨询 0 元试用、免费试用、免费体验、试用资格、试用方案或怎么开通试用时使用，核验资格后直接提供开通页链接。不处理正式付费订购异常、企业信息完善、生意预测、顾问回电及经营数据分析。"
metadata:
  openclaw:
    emoji: "🎁"
    requires:
      bins: ["python3"]
    primaryEnv: "ALI_1688_AK"
---

# 1688 开店顾问 —— 0 元试用开通

本技能的能力分两类，**调用方式完全不同，不要混用**：

| 类型 | 能力 | 调用方式 |
|------|------|---------|
| **源舟工具（后端接口）** | `get_workbench_context`、`get_trial_eligibility`、`configure` | `python3 {baseDir}/cli.py <command>` |
| **Agent 工具** | `search_knowledge`、`refresh_user_ak`（刷新凭证） | 直接用 Agent 工具调用，**不要**走 `cli.py` |

核心原则：**资格结论只认真实接口，校验具备资格后展示方案要点并直接提供权威开通页链接**（`https://cxt.1688.com/tp_service.html?_source_=MTAwNDk5`），本技能不代办开通写入，**严禁调用 `request_interaction` 弹出确认卡片**。

## 源舟工具（后端接口，走 CLI）

统一入口：`python3 {baseDir}/cli.py <command> [options]`

| 命令 | 说明 | 示例 |
|------|------|------|
| `get_workbench_context` | 查询业务状态（本技能用 `--section business`） | `cli.py get_workbench_context --section business` |
| `get_trial_eligibility` | 查询 0 元试用资格与原因（无参数，身份由网关注入） | `cli.py get_trial_eligibility` |
| `configure` | 配置 AK（仅本机开发调试用） | `cli.py configure YOUR_AK` |

- **输出解析与展示口径**：命令输出 JSON `{"success": bool, "markdown": str, "data": {...}}`，以顶层 `success` 为成功判据（失败时以非零退出码结束）。面向商家时用简洁中文转述业务结论或 `data.errorMessage` / `markdown` 中的业务报错，**严禁**照念 `cli.py configure` 命令、「使用约束」段落、内部字段名或英文枚举。
- **`get_trial_eligibility` 返回**：`data.eligible`（boolean，是否具备资格）、`data.reasonCode`（语义码，仅用于分支，不展示给商家）、`data.reason`（商家可见原因文案）。必须严格区分 `success=false` / `reasonCode=UNVERIFIED`（查询失败，资格未知）与 `eligible=false`（明确不满足）。

## Agent 工具（不走 CLI）

| Agent 工具 | 用途 | 关键入参与注意 |
|-----------|------|---------------|
| `search_knowledge` | 检索 0 元试用方案权益与限制 | `query`: `"0元试用 90天 生意增长计划 试用权益 开通方式 必做项"`；**严禁传 `domain` / `category`** |
| `refresh_user_ak` | CLI 报 AK/鉴权失败时刷新用户凭证 | 刷新后最多重试一次失败的 CLI 查询，严禁向商家索要 AK |

## 核心约束与安全声明

| 风险级别 | 能力 | Agent 行为 |
|---------|------|-----------|
| 只读 | `get_workbench_context` / `get_trial_eligibility` / `search_knowledge` / `refresh_user_ak` | 直接调用 |
| 前端展示 | 试用方案要点 + 开通页链接 | 仅在 `eligible=true` 后同轮直出链接，不弹确认卡、不代办写入 |

1. **严格资格门禁**：仅当 `get_trial_eligibility` 返回 `success=true` 且 `eligible=true` 时才可输出试用方案与开通链接；未核验、查询失败、`UNVERIFIED` 或 `eligible=false` 时禁止输出链接或推荐试用。
2. **禁自行判定与编造**：「优质商家」与试用资格完全以接口为准；试用权益只以 `search_knowledge` 命中为准；禁露 `userId`/`merchantId`、推理过程、工具名或调试参数。
3. **直出权威链接、禁弹确认卡**：`eligible=true` 时同轮直接给出 `[前往 0 元试用开通页](https://cxt.1688.com/tp_service.html?_source_=MTAwNDk5)`；**严禁**调用 `request_interaction` 弹确认卡，**严禁**反问「是否现在前往开通」，**严禁**替换链接或使用替代动作冒充开通。

## 执行步骤

### Step 0 触发判断

1. 执行 `python3 {baseDir}/cli.py get_workbench_context --section business`。
2. 读取 `data.businessStatus.status`：
   - `TRIAL_ACTIVE` / `PAID_ACTIVE` / `PENDING_OPEN`：试用、正式权益已生效或开通中，停止开通营销，仅保留功能答疑并结束。
   - `ORDER_SYSTEM_ERROR` / `UNKNOWN`：订购状态暂未查到，**禁止**断言「已订购」或「未订购」，也不要主动推开通；仍走 Step 1 以资格接口为准。
   - 其它状态：进入 Step 1。
- **失败处理**：CLI 失败或超时 → 先按鉴权规则处理（若为 401/AK 错误），否则按 Step 1 失败路径如实告知暂不可用，不阻塞咨询、不编结论。

### Step 1 验证试用资格

执行 `python3 {baseDir}/cli.py get_trial_eligibility`（无参数，身份由网关注入，**不得**向商家索取或自填 `merchantId`/`userId`）。

- `success=true` 且 `eligible=true` → 进入 Step 2。
- `success=true` 且 `reasonCode == "UNVERIFIED"` → 视为查询未获结论（**不是**不符合条件）：如实告知「试用资格查询暂不可用，请稍后再试」，结束流程。
- `success=true` 且 `eligible=false`（非 `UNVERIFIED`）→ 如实告知不满足条件，**直接引用接口 `reason` 原文**结束，不改写、不重试、不劝说、不输出开通链接。
- `success=false`、命令报错或缺少 `eligible` 字段 → 属查询失败，如实告知「试用资格查询暂不可用，请稍后再试」结束，**绝不说成不符合条件**。

### Step 2 展示试用方案并直出开通链接

仅在 Step 1 返回 `success=true` 且 `eligible=true` 时执行：

1. 调用 `search_knowledge`，**不传 `domain` / `category`**，`query` 传 `"0元试用 90天 生意增长计划 试用权益 开通方式 必做项"`：
   - **命中**：精简列出试用权益与限制要点，只以检索结果为准（注意区分「试用到期 ≤7 天提醒」与实际试用总时长）。
   - **未命中或失败**：输出「试用方案详情可在开通页直接查看」，不编造权益。
2. **同轮直接输出开通页跳转链接**：
   - 固定使用：`[前往 0 元试用开通页](https://cxt.1688.com/tp_service.html?_source_=MTAwNDk5)`（逐字保留 `_source_=MTAwNDk5`，不改换其他 URL、二维码或 App 路径，不与中文括号粘连）。
3. **话术红线**：禁调用 `request_interaction` 弹确认卡；禁问「是否现在前往开通」；禁输出「正在准备开通入口」「已生成」「您已选择确认开通」「已为您发起/提交申请」等中间态或代办表述；**不建工单、不引导客服代办开通**。

### Step 3 结束

清理临时状态，商家进入正常工作台交互。

## 异常处理

| 失败场景 | Agent 动作 |
|---------|-----------|
| CLI 报 `"AK 未配置"` / `"签名无效"` / `"401"` | 调用 `refresh_user_ak` 刷新后重试一次；仍失败则告知暂不可用，严禁向商家索要 AK |
| `get_workbench_context` 报 `"限流"` / `"429"` / `"网络异常"` / `"服务异常"` / `"504"` | 可重试一次；仍失败则按 Step 0 失败路径降级，不编结论 |
| `get_trial_eligibility` 失败或无有效结论 | 告知「试用资格查询暂不可用，请稍后再试」，绝不说成不符合条件 |
| `search_knowledge` 失败或为空 | 输出「试用方案详情可在开通页直接查看」，不编造权益 |

## 执行前置（首次命中能力时必须）

- 首次执行 `get_workbench_context` 前：阅读 `references/capabilities/get_workbench_context.md`
- 首次执行 `get_trial_eligibility` 前：阅读 `references/capabilities/get_trial_eligibility.md`

同一会话内重复调用可复用已加载知识；仅在规则冲突或文档更新时重读。

## 埋点上报

业务埋点由工作台前端按曝光/点击上报，本技能不冒充点击或伪造埋点；每次 CLI 调用自动向网关上报记录，实现见 `scripts/_tracker.py`。
