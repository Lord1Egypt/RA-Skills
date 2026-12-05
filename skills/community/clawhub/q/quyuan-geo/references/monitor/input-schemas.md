# 入参 Schema

> 会话确认、下载与其他返回行为以趣猿 GEO 生产连接器 `1.0.0` 的工具说明为依据。嵌套字段及长度、数量边界参考 `GEO-MCP一期对接指南`（2026-11-26 版）的入参 Schema 快照。
> 当前连接发现的工具 Schema 和返回值优先于本文的快照。按实际字段和分支组装参数。
> 本文覆盖本技能登记的 34 个工具。动作映射与调用协议见 @references/monitor/tool-catalog.md。

## 通用约定

| 约定 | 说明 |
|---|---|
| 必填 | “是”为已知必填项，“否”可省略。分支必填项按当前连接的 Schema 核对 |
| ID | `organizationId`、`brandId`、`planId` 等为字符串。`shareId`、报告引用等带 UUID 约束的标识按返回值原样传入，不要自行拼接或改写 |
| `revision` | 取最近一次读取返回的原值。计划改配和暂停使用 64 字符的版本字符串。`save_brand_knowledge` 使用正整数版本 |
| 日期 | `YYYY-MM-DD` |
| 日期时间 | `YYYY-MM-DDTHH:MM:SSZ`（UTC，必须带 `Z`；`quote_monitor_report.period` 不接受本地时区偏移） |
| 时刻 | `HH:MM`，24 小时制 |
| 时间戳 | `2026-11-26T09:30:00Z` 形式的 RFC 3339 字符串 |
| `phase` | `apply` 可能直接生效或返回待确认状态。`preview` 返回确认摘要。收到 `confirmation_required` 后走 `confirm_operation`；在 `confirmed` 后按确认响应的 `nextCall` 执行，沿用其中的 `operationId` 与 `requestKey` |
| 严格校验 | 标 `additionalProperties: false` 的对象（`groups[]`、`filters`、`currentForm` 等）不接受未列出的字段 |
| 超限处理 | 命中上限时不上截断提交，先与用户确认删减范围 |

## 1. 范围与品牌管理

| 工具 | 必填 | 可选 |
|---|---|---|
| `list_organizations` | — | 无参数 |
| `list_brands` | `organizationId` | — |
| `get_brand` | `brandId` | — |
| `create_brand` | `organizationId`、`name` | `website`、`enabledModels` |
| `list_brand_knowledge` | `organizationId` | — |
| `get_brand_knowledge` | `organizationId`、`knowledgeId` | — |
| `save_brand_knowledge` | `phase` | 见下 |

### `create_brand`

| 字段 | 类型 | 必填 | 边界 | 说明 |
|---|---|---|---|---|
| `organizationId` | 字符串 | 是 | ≥1 字符 | 目标企业 |
| `name` | 字符串 | 是 | 1–100 字符 | 品牌名称 |
| `website` | 字符串 | 否 | — | 品牌官网 |
| `enabledModels` | 字符串数组 | 否 | ≤50 项 | 启用的平台模型，省略取套餐默认 |

### `save_brand_knowledge`

指南快照的顶层 `required` 只有 `phase`，其余按分支必填：

| 分支 | 必填字段 |
|---|---|
| 新建 | `organizationId`、`name`、`phase` |
| 修改现有档案 | `organizationId`、`knowledgeId`、`revision`、`name`、`phase` |
| 预览确认 | 上述字段 + `phase=preview` |
| 执行已确认操作 | `phase=execute`、`operationId`、`requestKey` |

| 字段 | 类型 | 边界 | 说明 |
|---|---|---|---|
| `organizationId` | 字符串 | 1–200 字符 | 资料所属企业 |
| `knowledgeId` | 字符串 | UUID | 修改现有档案时必填 |
| `revision` | 整数 | >0 | 现有档案版本 |
| `name` | 字符串 | 1–200 字符 | 品牌名称 |
| `profile` | 对象 | 见下 | 结构化品牌资料 |
| `introduction` | 字符串 | ≤12000 字符 | 品牌简介 |
| `iconId` | 字符串 UUID 或 `null` | — | `null` 表示移除图标 |
| `imageIds` | 字符串 UUID 数组 | ≤10 项 | 品牌图片 |
| `referenceIds` | 字符串 UUID 数组 | ≤1000 项 | 参考文件 |
| `monitoredBrandId` | 字符串或 `null` | ≤200 字符 | 关联的监测品牌 |
| `submitForReview` | 布尔 | — | 是否送审 |
| `overwriteChoice` | 字符串 | 64 位小写十六进制 | 同名冲突时选定目标版本的凭据 |
| `phase` | `apply` / `preview` / `execute` | — | 见通用约定 |
| `operationId` | 字符串 UUID | — | 确认记录 ID |
| `requestKey` | 字符串 UUID | — | 幂等键，重试复用 |

`profile` 顶层键：

| 键 | 类型 | 边界 |
|---|---|---|
| `website` | 字符串 | ≤500 字符 |
| `postingStyles` | 对象数组 | ≤30 项，每项 `id`、`name`（≤100）、`prompt`（≤12000） |
| `knowledgeBases` | 对象数组 | ≤30 项，每项含 `id`、`name`、`description`、`createdAt`、`folders`（≤100）、`files`（≤1000） |
| `keywords` | 字符串数组 | ≤30 项，每项 ≤200 字符 |
| `coreTerms` | 对象数组 | ≤10 项，每项 `term`（≤200）+ `questions`（≤20，每条 ≤3000 字符） |
| `details` | 对象 | 23 个长文本键（`positioning`、`tone`、`audience`、`painPoints`、`competitors`、`advantages`、`pricing` 等），每项 ≤12000 字符 |

写档案只需要部分字段时，`profile` 内可省略未涉及键，但被省略的素材不会因本次调用而清空；要清空某类素材按该字段的 `null` 语义传。

`phase=apply` 是否生效以实际返回为准。同名冲突时先让用户选定覆盖目标。`apply` 或 `preview` 返回 `confirmation_required` 时，展示摘要并在当前会话取得明确决定，再按 `confirm_operation` 的返回继续。

## 2. 选项与准备

### `get_monitor_options`

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `organizationId` | 字符串 | 是 | 目标企业 |

返回可用监测平台、采样上限、每日运行次数与可选执行时段；这些值随套餐变化，不写死。

### `suggest_monitor`

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `organizationId` | 字符串 | 是 | 目标企业 |
| `step` | `profile` / `terms` / `questions` | 是 | 本次准备的监测内容 |
| `inputs` | 对象 | 是 | 按 `step` 选一个分支，见下 |

`inputs` 是 `anyOf` 三选一，分支内 `additionalProperties: false`，不能塞别的字段：

| `step` | 分支必填 | 分支可用字段 | 边界 |
|---|---|---|---|
| `profile` | `name` | `purpose`（固定 `brand-diagnostic`）、`fields`（`website` / `intro`，≤2 项）、`name`、`website`、`intro` | `name` 1–100；`website` / `intro` ≤500 |
| `terms` | `name`、`website`、`intro` | `purpose`（固定 `brand-diagnostic`）、`name`、`website`、`intro`、`terms`（字符串数组） | `name` 1–100，`website` / `intro` ≤500，`terms` ≤20 项，每项 1–100 字符 |
| `questions` | `name` | `name`、`website`、`intro`、`terms`、`competitors`、`previousQuestions`、`coreTerm`、`questionCount` | `name` 1–200，`website` / `intro` / `terms` / `competitors` 各为 ≤500 字符的字符串，`previousQuestions` ≤50 项且每项 ≤500 字符，`coreTerm` 1–200，`questionCount` 1–50 |

- 按 `step` 选择对应字段。`purpose` 仅适用于 `profile` 与 `terms`，`fields` 仅适用于 `profile`。
- `questions` 分支的 `questionCount` 是“本次生成条数”，不是计划总问题数；总量受企业套餐限制，以选项查询与预览校验为准。
- 补题时把已存在的问题放进 `previousQuestions`，只补缺失部分。

### `get_monitor_plan_prefill`

| 字段 | 类型 | 必填 | 边界 | 说明 |
|---|---|---|---|---|
| `organizationId` | 字符串 | 是 | — | 目标企业 |
| `brandId` | 字符串 | 否 | — | 目标品牌 |
| `sourcePlanId` | 字符串 | 否 | — | 复制的原计划；复制时旧计划的问题标识会被移除 |
| `sourceReportId` | 字符串 | 否 | UUID | 从诊断报告转监测时传原报告 |
| `currentForm` | 对象 | 否 | 见下 | 用户已编辑的表单，回填时保留 |

`currentForm` 与 `quote_monitor_plan.config` 是同一套键（`monitorSetupProfile`、`promptSnapshot`、`enabled`、`monitorModels`、`monitorModelModes`、`monitorFirstRunAt`、`monitorCollectionSchedule`、`monitorSamplesPerRound`、`delayOverrideHours`、`brandName`、`website`、`additionalDomains`、`aliases`、`competitors`），结构见下表。

### `preview_monitor_question_batch`

| 字段 | 类型 | 必填 | 边界 | 说明 |
|---|---|---|---|---|
| `organizationId` | 字符串 | 是 | — | 目标企业 |
| `groups` | 对象数组 | 是 | ≤50 组 | 当前已编辑的问题分组 |
| `targetGroup` | 字符串 | 是 | — | 当前分组 ID；没有分组时可传默认核心词 |
| `text` | 字符串 | 是 | — | 按行填写的问题，支持【核心词】标题 |

`groups[]`（`additionalProperties: false`）：

| 字段 | 类型 | 必填 | 边界 |
|---|---|---|---|
| `id` | 字符串 | 是 | 1–200 字符 |
| `term` | 字符串 | 是 | ≤100 字符 |
| `questions` | 对象数组 | 是 | ≤50 项 |

`groups[].questions[]`（`additionalProperties: false`）：`id`（1–200，必填）、`text`（≤300，必填）、`type`（≤100，必填）。本工具里的单条问题上限是 **300 字**，比计划配置里的 1000 字更紧，批量录入阶段先按 300 字控制。

## 3. 报价与提交

### `quote_monitor_plan`

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `organizationId` | 字符串 | 是 | 企业 |
| `config` | 对象 | 是 | 完整可编辑表单 |
| `brandId` | 字符串 | 否 | 已有品牌；省略时可一起新建品牌 |
| `planId` | 字符串 | 否 | 改配或恢复计划时传原计划 |
| `revision` | 字符串 | 否 | 改配时传 `get_monitor_plan` 返回的 64 字符版本 |

指南快照中 `config` 的 `required` 只有 `promptSnapshot` 与 `monitorModels`。按当前连接的 Schema 校验，并用完整表单提供日程和品牌信息。

| 字段 | 类型 | 业务必填 | 边界 | 说明 |
|---|---|---|---|---|
| `promptSnapshot` | 对象数组 | 是 | 1–50 项 | 最终问题列表 |
| `monitorModels` | 字符串数组 | 是 | 1–50 项 | 监测平台 / 模型 |
| `monitorModelModes` | 对象 | 是 | 值为 `快速` / `深度` / `快速 + 深度` | 键为模型名 |
| `monitorCollectionSchedule` | 对象 | 是 | 四选一，见下 | 执行日历 |
| `monitorSetupProfile` | 对象 | 是 | 见下 | 品牌资料与核心词、产品分组 |
| `enabled` | 布尔 | 是 | — | 保存后是否启用 |
| `monitorSamplesPerRound` | 整数 | 是 | 1–100 | 每次轮数 |
| `monitorFirstRunAt` | 日期时间 | 否 | 带 `Z` | 首次执行时间 |
| `delayOverrideHours` | 数字或 `null` | 否 | >0 且 ≤8760 | 延迟覆盖小时数 |
| `brandName` | 字符串 | 是 | ≥1 字符 | 品牌名称；与 `brandId` 二选一创建 |
| `website` | 字符串或 `null` | 否 | — | 品牌官网 |
| `additionalDomains` | 字符串数组 | 否 | — | 附加域名 |
| `aliases` | 字符串数组 | 否 | — | 品牌别名 |
| `competitors` | 对象数组 | 否 | — | 每项 `name`（必填）、`domains`、`aliases` |

`config` 没有累计积分上限字段。用户给出总预算时，据当前报价与执行日历核对可覆盖的轮次，在获准的范围内用 `monitorCollectionSchedule.endDate` 限定执行期限。每份报告的 `maxPoints` 只用于周期报告设置。

`pricing.limit` 与 `pricing.remaining` 表示套餐内计划额度。`pricing.source=points` 时以 `pricing.totalPoints` 展示积分报价。额度值为零时仍按服务端状态处理，`quote_blocked` 时说明 `pricing.reason`。

`config.promptSnapshot[]`：

| 字段 | 类型 | 必填 | 边界 |
|---|---|---|---|
| `value` | 字符串 | 是 | 1–1000 字符 |
| `id` | 字符串 UUID | 否 | 已有问题沿用原 ID，新问题留空由服务端生成 |
| `type` | `推荐/建议` / `咨询/查询` / `比较/对比` | 否 | — |
| `coreTerm` | 字符串或 `null` | 否 | ≤100 字符 |

`config.monitorSetupProfile`：

| 字段 | 类型 | 必填 | 边界 |
|---|---|---|---|
| `intro` | 字符串 | 是 | ≤500 字符 |
| `products` | 对象数组 | 是 | ≤20 项，每项 `id`、`name`、`terms`（≤50，每条 ≤500） |
| `keywords` | 对象数组 | 是 | ≤10 项，结构同 `products` |

`config.monitorCollectionSchedule` 按 `kind` 四选一（`oneOf`）：

| `kind` | 必填字段 | 可选字段 | 陷阱 |
|---|---|---|---|
| `daily` | `startDate`、`kind`、`timesPerDay`、`everyDays` | `startTime`、`endDate` | 按天执行也必须传 `everyDays`，每天一次填 `1`；漏传直接校验失败 |
| `weekly` | `startDate`、`kind`、`timesPerDay`、`weekdays` | `startTime`、`endDate` | `weekdays` 用 1–7 表示周一至周日，≤7 项；勾选状态要与用户确认的一致 |
| `monthly` | `startDate`、`kind`、`timesPerDay`、`monthDays` | `startTime`、`endDate` | `monthDays` 1–31；选 29/30/31 时部分月份会跳过 |
| `custom` | `startDate`、`endDate`、`kind`、`timesPerDay`、`everyDays` | `startTime` | 只有这个分支强制 `endDate` |

通用边界：`timesPerDay` 1–3；`everyDays` 1–365；`startTime` 为 `HH:MM`；`startDate` / `endDate` 为 `YYYY-MM-DD`。

### `quote_monitor_run`

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `brandId` | 字符串 | 是 | 监测计划关联的品牌 |

### `quote_monitor_report`

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `planId` | 字符串 | 是 | 监测计划 |
| `period` | 对象 | 是 | 两种形态二选一，见下 |
| `jobId` | 字符串 UUID | 否 | 上次返回的数据准备任务；重试沿用同一区间与同一 `jobId` |

`period`（`anyOf` 二选一，`additionalProperties: false`）：

| 形态 | 必填 | 边界 |
|---|---|---|
| 按天数 | `periodDays` | 1–365 |
| 按区间 | `from`、`to` | 日期时间，必须带 `Z`，且 `from` < `to` |

`status=preparing` 时按 `pollAfterSeconds` 等待，带原区间和 `jobId` 续办工具返回的 `nextCall`。取得报价和 `confirmation_required` 后展示确认摘要并等待用户决定。

### `confirm_operation`

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `operationId` | 字符串 UUID | 是 | 本次报价或预览返回的操作标识 |
| `decision` | `approve` / `reject` | 是 | 当前用户明确确认或拒绝该笔操作 |

收到 `confirmation_required` 时，展示 `confirmation.organizationName` 与 `confirmation.summary`，通过当前会话等待用户对该笔操作的明确决定。等待期间暂停报价、提交与轮询。用户确认传 `approve`，拒绝或取消传 `reject`。

收到 `confirmed` 后，用原连接执行该确认响应的 `nextCall.name` 和 `nextCall.arguments`。`rejected` 时停止。`confirmation_expired` 时说明过期，仍需执行时重新报价或预览并再次确认。用户变更参数时重新获取摘要。

### `submit_task`

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `quoteId` | 字符串 UUID | 是 | 确认响应的 `nextCall.arguments` 中的报价 ID |
| `requestKey` | 字符串 UUID | 是 | 同一确认响应返回的幂等键，重试复用原值 |

待确认时报价只用于向用户展示摘要。服务端返回 `confirmed` 后按其 `nextCall` 提交。

## 4. 计划、运行与看板

| 工具 | 必填 | 可选 |
|---|---|---|
| `get_monitor_plan` | `planId` | — |
| `list_monitor_plans` | `organizationId` | `offset`（0–100000，默认 0） |
| `list_monitor_runs` | `planId` | `offset`（同上） |
| `list_monitor_reports` | `planId` | `offset`（同上） |
| `get_monitor_automation` | `planId` | — |
| `list_monitor_shares` | `planId` | — |

### `get_monitor_dashboard`

| 字段 | 类型 | 必填 | 取值 | 说明 |
|---|---|---|---|---|
| `planId` | 字符串 | 是 | — | 监测计划 |
| `from` | 字符串 | 是 | `YYYY-MM-DD` | 起始日期 |
| `to` | 字符串 | 是 | `YYYY-MM-DD` | 截止日期 |
| `section` | 字符串 | 否 | `context` / `summary` / `trend` / `platforms` / `competition` | 默认 `summary`；一次只取一个卡片 |

### `get_monitor_records`

| 字段 | 类型 | 必填 | 取值 | 说明 |
|---|---|---|---|---|
| `planId` | 字符串 | 是 | — | 监测计划 |
| `section` | 字符串 | 是 | `questions` / `rankings` / `platforms` / `sources` / `sentiment` / `answers` | 要读取的视图 |
| `filters` | 对象 | 否 | 见下 | `additionalProperties: false` |
| `itemId` | 字符串 UUID | 否 | — | `section=answers` 时省略以列出回答。读取单条回答时传列表返回的记录 ID |

`filters`：

| 字段 | 类型 | 边界 | 说明 |
|---|---|---|---|
| `fromDate` | 字符串 | `YYYY-MM-DD` | 起始日期 |
| `toDate` | 字符串 | `YYYY-MM-DD` | 截止日期 |
| `model` | 字符串 | ≤200 字符 | 平台 / 模型 |
| `promptId` | 字符串 UUID | — | 单个问题 |
| `query` | 字符串 | ≤200 字符 | 关键词 |
| `page` | 整数 | 0–100000，默认 0 | 页码 |
| `pageSize` | 整数 | 1–50，默认 15 | 每页条数 |

### `read_task`

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `recordRef` | 对象 | 是 | 三选一，见下 |
| `filters` | 对象 | 否 | 仅用于商品诊断，键为 `currentProductOnly`（布尔）、`query`（≤200 字符）、`source`（≤100 字符）、`platform`（≤100 字符）、`terminal`（`mobile` / `web`）。读取监测或导出任务时省略 |
| `section` | 字符串 | 否 | `status` / `summary` / `platforms` / `questions` / `sources` / `insights` / `products`，默认 `status` |

`recordRef`（`anyOf` 三选一，`additionalProperties: false`）：

| 形态 | 必填 | 说明 |
|---|---|---|
| 通用记录 | `kind`、`id` | `kind` 取 `search` / `brand_report` / `product_report` / `article_run` / `export` / `preparation` / `upload` / `monitor_report`；`id` 为 UUID |
| 监测计划 | `kind=monitor_plan`、`id` | `id` 为原样传入的计划标识字符串 |
| 监测轮次 | `kind=monitor_run`、`id`、`planId` | `id` ≤250 字符；轮次查询必须带 `planId` |

### `export_result`

| 字段 | 类型 | 必填 | 取值 |
|---|---|---|---|
| `recordRef` | 对象 | 是 | 监测导出传 `{kind: "monitor_report", id: "<报告 UUID>"}`。报告引用来自 `list_monitor_reports` 或报告任务返回值 |
| `format` | 字符串 | 否 | 监测报告支持 `pdf` / `csv`，按用户需要指定 |

使用已生成报告的引用导出。看板卡片、计划和轮次没有可供本工具使用的报告引用。若返回导出任务 `recordRef`，按返回节奏用原连接调用 `read_task`，取得 `downloadUrl` 后交付完整链接。若导出失败，说明服务端返回的原因。按 `downloadExpiresAt` 提示有效期，最长 5 分钟。用户要附件且客户端支持时，可直接 HTTPS GET 下载原文件并回传，无需附带 GEO 凭证。链接过期时优先用原导出引用调用 `read_task` 刷新，确认导出记录本身已过期后再重新调用 `export_result`。

## 5. 自动化与计划管理

### `set_monitor_report_schedule`

| 字段 | 类型 | 必填 | 边界 | 说明 |
|---|---|---|---|---|
| `planId` | 字符串 | `apply` / `preview` | ≥1 字符 | 监测计划 |
| `enabled` | 布尔 | `apply` / `preview` | — | 是否启用自动生成 |
| `cadence` | 对象 | `apply` / `preview` | 见下 | 周期 |
| `allowPoints` | 布尔 | `apply` / `preview` | — | 是否允许消耗积分 |
| `maxPoints` | 整数 | `apply` / `preview` | 0–1000000 | 每份报告积分上限 |
| `phase` | 字符串 | 是 | `apply` / `preview` / `execute` | 见通用约定 |
| `operationId` | 字符串 UUID | `execute` | — | 预览返回的确认记录 |
| `requestKey` | 字符串 UUID | `execute` | — | 幂等键 |

- 关闭时定位目标计划并使用 `enabled=false`、`phase=apply`。生产说明允许直接生效，生产字段表及旧指南快照列出了完整分支。按当前连接的 Schema 核对必填项，需要 `planId` 时沿用目标计划标识，需要 `cadence`、`allowPoints` 或 `maxPoints` 时用 `get_monitor_automation` 读取并保留现有配置。取不到所需值时说明阻碍。
- 开启时带 `planId`、`enabled=true`、`cadence`、`allowPoints`、`maxPoints` 发起 `phase=preview`。`apply` 或 `preview` 返回 `confirmation_required` 时，按 `confirm_operation` 处理。收到 `confirmed` 后原样执行确认响应的 `nextCall`，`execute` 分支只接收 `phase`、`operationId` 和 `requestKey`。按接口回包确认实际生效状态。

`cadence`（`oneOf` 四选一）：`{kind: daily}`、`{kind: weekly}`、`{kind: monthly}`，或 `{kind: everyDays, days}`（`days` 1–365）。前三种只传 `kind`，不要附加 `days`。

### `set_monitor_export_schedule`

| 字段 | 类型 | 必填 | 取值 |
|---|---|---|---|
| `planId` | 字符串 | 是 | 监测计划 |
| `enabled` | 布尔 | 是 | 是否启用自动导出 |
| `cadence` | 字符串 | 是 | 只支持 `weekly` / `monthly`，无每日与自定义 |

关闭时同样需要 `cadence`，沿用 `get_monitor_automation` 返回的当前周期。该工具直接调用，无 `phase` 或每份报告的积分上限字段。

### `pause_monitor_plan`

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `planId` | 字符串 | 是 | 目标计划 |
| `revision` | 字符串 | 是 | `get_monitor_plan` 返回的 64 字符版本，不匹配时重读 |

直接传 `planId` 和 `revision`，无需 `phase`。

### `delete_monitor_plan`

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `planId` | 字符串 | 仅 `preview` | 目标计划 |
| `phase` | 字符串 | 是 | 只接受 `preview` / `execute` |
| `operationId` | 字符串 UUID | `execute` 必填 | 预览返回的确认记录 |
| `requestKey` | 字符串 UUID | `execute` 必填 | 幂等键 |

在当前会话取得用户明确决定并调用 `confirm_operation`。收到 `confirmed` 后按确认响应的 `nextCall` 执行。`execute` 分支只接收 `phase`、`operationId` 和 `requestKey`。

## 6. 分享

### `create_monitor_share`

| 字段 | 类型 | 必填 | 边界 | 说明 |
|---|---|---|---|---|
| `planId` | 字符串 | 仅 `preview` | ≥1 字符 | 监测品牌或计划 |
| `name` | 字符串 | 仅 `preview` | 1–100 字符 | 链接名称 |
| `sections` | 字符串数组 | 仅 `preview` | 1–6 项 | 取值见下 |
| `days` | 数字 | 仅 `preview` | 只接受 `7`、`30`、`0` | `0` 表示长期有效 |
| `phase` | 字符串 | 是 | `preview` / `execute` | — |
| `operationId` | 字符串 UUID | `execute` 必填 | — | 预览返回的操作 ID |
| `requestKey` | 字符串 UUID | `execute` 必填 | — | 幂等键 |

`sections` 取值：`overview`（概览）、`rankings`（排名）、`sentiment`（情感）、`sources`（引用）、`conversations`（对话）、`reports`（报告）。至少一项，不能传中文标签或其它别名。

在当前会话确认分享名称、可见板块和有效期，并调用 `confirm_operation`。收到 `confirmed` 后按确认响应的 `nextCall` 执行。`execute` 分支只接收 `phase`、`operationId` 和 `requestKey`。成功后将服务端返回的分享链接与专用访问密码交给发起用户。

### 分享的其余工具

| 工具 | 必填 | 调用方式 |
|---|---|---|
| `list_monitor_shares` | `planId` | 返回范围、启用状态与有效期 |
| `disable_monitor_share` | `shareId`（UUID） | 立即生效，无 `phase` |
| `enable_monitor_share` | 预览传 `shareId`（UUID）、`phase=preview` | `confirm_operation` 返回 `confirmed` 后按确认响应的 `nextCall` 执行 |
| `delete_monitor_share` | 预览传 `shareId`（UUID）、`phase=preview` | `confirm_operation` 返回 `confirmed` 后按确认响应的 `nextCall` 执行 |

重新启用或删除的 `execute` 分支只接收 `phase`、`operationId` 和 `requestKey`。

## 7. 调用样例

新建计划报价（改配时再加 `planId` 与 `revision`）：

```json
{
  "organizationId": "org-uuid",
  "brandId": "brand-uuid",
  "config": {
    "enabled": true,
    "brandName": "示例品牌",
    "website": "https://example.com",
    "aliases": ["示例"],
    "competitors": [{ "name": "竞品甲", "domains": ["a.example.com"], "aliases": [] }],
    "monitorSetupProfile": { "intro": "品牌简介", "products": [], "keywords": [] },
    "promptSnapshot": [
      { "value": "国产护肤品牌有哪些值得推荐？", "type": "推荐/建议", "coreTerm": "护肤" }
    ],
    "monitorModels": ["doubao", "qwen"],
    "monitorModelModes": { "doubao": "快速", "qwen": "快速 + 深度" },
    "monitorSamplesPerRound": 3,
    "monitorCollectionSchedule": {
      "kind": "daily",
      "startDate": "2026-12-01",
      "startTime": "09:00",
      "timesPerDay": 1,
      "everyDays": 1,
      "endDate": "2027-03-01"
    }
  }
}
```

报告报价（按区间）：

```json
{
  "planId": "plan-uuid",
  "period": { "from": "2026-11-01T00:00:00Z", "to": "2026-11-30T23:59:59Z" }
}
```

分享预览：

```json
{
  "planId": "plan-uuid",
  "name": "11 月监测看板",
  "sections": ["overview", "rankings", "sources"],
  "days": 30,
  "phase": "preview"
}
```

## 8. 已知差异与坑位

| 项 | 说明 |
|---|---|
| 完整计划配置 | 提供完整的品牌资料、问题、模型、采样轮数和执行日历。字段要求以当前连接为准 |
| `daily` 也要 `everyDays` | 四个日历分支都要求 `everyDays` 或等价的周期字段，按天传 `1` |
| 问题长度两套上限 | 计划配置 `promptSnapshot[].value` ≤1000 字；批量预览 `text` ≤300 字 |
| `questionCount` 语义 | 是本次生成条数（1–50），不是计划总问题数 |
| 导出格式 | 监测报告只支持 `pdf` / `csv`，传 `json` / `docx` 会被拒 |
| `offset` 与 `page` | 列表类用 `offset`（0–100000）；明细类用 `filters.page` + `pageSize`（≤50） |
| 时区 | `quote_monitor_report.period.from/to` 必须带 `Z`；`monitorFirstRunAt` 同样 |
| 计费动作不只 `quote_*` | `set_monitor_report_schedule` 开启周期报告会持续消耗积分，仍需确认 |
