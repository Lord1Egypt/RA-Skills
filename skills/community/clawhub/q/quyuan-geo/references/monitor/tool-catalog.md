# 工具目录

本技能登记 34 个工具。工具定义摘自连接器的工具目录，以当前连接实际发现的工具与输入 schema 为准；
嵌套对象结构与取值边界见 @references/monitor/input-schemas.md；与该文件冲突时以运行时 schema 为准。

工具定义原文里可能提到本技能**未登记**的工具（例如品牌知识档案、企业成员管理），它们不在本技能范围内，不要调用。

## 动作与工具

| 业务动作 | 工具 | 风险 | 备注 |
|---|---|---|---|
| **范围与品牌管理** | | | |
| 选定企业 | `list_organizations` | 只读 | 多企业且目标不明时列出让用户选 |
| 查询当前企业下的品牌记录 | `list_brands` | 只读 | 与知识档案是两类对象，总览时两者都查并对照 |
| 查看单个品牌配置与版本 | `get_brand` | 只读 | 核对主体、拼写、别名 |
| 新建品牌记录 | `create_brand` | 直接写入 | 用户明确选择创建后才调用 |
| 列出 / 读取品牌知识档案 | `list_brand_knowledge`、`get_brand_knowledge` | 只读 | 档案可能尚未关联业务品牌，单独列出 |
| 保存品牌知识档案 | `save_brand_knowledge` | 预览确认 | 用户选择补充介绍等选填信息时使用 |
| **选项与准备** | | | |
| 读取监测平台、采样上限、每日运行次数与时段 | `get_monitor_options` | 只读 |  |
| 分步准备资料、核心词、监测问题 | `suggest_monitor` | 只读 | 受企业套餐问题数限制 |
| 回填计划草案 | `get_monitor_plan_prefill` | 只读 | 新建计划的回填结果带续办调用时可直接报价 |
| 预览批量问题并校验总数 | `preview_monitor_question_batch` | 只读 | 只解析，不保存 |
| **报价与提交** | | | |
| 核算新建 / 调整计划的费用 | `quote_monitor_plan` | 报价确认 | limit 与 remaining 是套餐内计划额度，积分报价看 totalPoints |
| 核算立即监测一次的费用 | `quote_monitor_run` | 报价确认 |  |
| 核算生成报告的费用 | `quote_monitor_report` | 报价确认 | 可能先返回 jobId 轮询 |
| 记录本次会话的确认决定 | `confirm_operation` | 会话确认 | 适用于报价、移除、分享及其他返回 confirmation_required 的操作 |
| 提交已确认的报价 | `submit_task` | 直接写入 | 参数取自 confirmed 响应的 nextCall |
| **计划、运行与看板** | | | |
| 查看计划配置、问题与版本 | `get_monitor_plan` | 只读 | 改配、暂停前必读 revision |
| 查找监测计划 | `list_monitor_plans` | 只读 | 先查再建，避免重复计划 |
| 查找运行轮次 | `list_monitor_runs` | 只读 |  |
| 查找已生成报告 | `list_monitor_reports` | 只读 |  |
| 查看看板 | `get_monitor_dashboard` | 只读 | section 选摘要 / 趋势 / 平台 / 竞争 / 上下文 |
| 查阅监测明细与回答 | `get_monitor_records` | 只读 | 回答明细用列表返回的 ID |
| 查询任务状态 | `read_task` | 只读 |  |
| 导出监测报告 | `export_result` | 直接写入 | monitor_report 支持 PDF / CSV，返回限时直链或供 read_task 查询的导出引用 |
| **自动化与计划管理** | | | |
| 查看周期报告与导出设置 | `get_monitor_automation` | 只读 |  |
| 设置周期报告与每份积分上限 | `set_monitor_report_schedule` | 预览确认 | 开启需确认周期与积分上限；关闭按 apply 分支处理并回查状态 |
| 设置导出周期 | `set_monitor_export_schedule` | 直接写入 |  |
| 暂停后续自动任务 | `pause_monitor_plan` | 直接写入 | 保留已开始轮次与历史结果 |
| 移除计划 | `delete_monitor_plan` | 预览确认 | 停用计划与定时任务，保留历史数据与品牌档案 |
| **分享** | | | |
| 创建分享链接 | `create_monitor_share` | 预览确认 | 在会话中确认开放范围。创建成功后将服务端返回的专用密码与链接交付发起人 |
| 查看分享链接 | `list_monitor_shares` | 只读 |  |
| 重新启用分享 | `enable_monitor_share` | 预览确认 |  |
| 停用分享 | `disable_monitor_share` | 直接写入 | 立即生效，保留记录 |
| 删除分享 | `delete_monitor_share` | 预览确认 |  |

## 调用协议

以下规则适用于本技能登记的工具。

| 机制 | 怎么做 |
|---|---|
| 报价类（`quote_*`） | 按报价状态续办。`confirmation_required` 转会话确认，`quote_blocked` 转述服务端原因。报告数据仍在准备时，按返回的等待时间与续办参数查询。 |
| 预览类（`phase=preview`） | 先预览并读取操作摘要。收到 `confirmation_required` 后在当前会话取得用户决定，完成会话确认后使用该响应的执行参数。 |
| `phase=apply` | 按实际结果判断是否已生效。收到 `confirmation_required` 时转会话确认。 |
| 会话确认 | 展示 `confirmation.organizationName` 和 `confirmation.summary`，暂停该笔操作并等待用户明确决定。用原 `operationId` 调用 `confirm_operation`，确认传 `decision=approve`，取消传 `decision=reject`。仅在收到 `confirmed` 后，用原连接执行该响应的 `nextCall`。拒绝则停止，过期时如需继续先重新取得摘要。 |
| 幂等 | 使用续办调用返回的 `requestKey`，同一次提交重试复用原值；报价过期或配置变更后重新报价。 |
| 异步 | 优先采用工具返回的 `nextCall` 与 `pollAfterSeconds`；持有 `recordRef` 时用 `read_task` 查询，只在终态成功后报告完成。 |
| 版本 | 修改对象前先读取最新 `revision`；版本冲突时重读并合并，发现他人改了同一字段则让用户决定。 |
| 范围 | `organizationId` 取自 `list_organizations`；用户指定企业后全程保持一致。 |

## 工具定义

### 范围与品牌管理

#### `list_organizations` · 列出可用企业

返回连接可选择的企业。用户连接包含当前成员角色，企业 Key 只返回所属企业。

**返回与续办** 取返回列表中的目标记录和标识；若响应提供下一页位置，可用于续查。

#### `list_brands` · 列出业务品牌

列出当前连接在指定企业可访问的业务品牌，返回的 id 用于查看品牌配置和管理竞品。回答“有哪些品牌”这类总览问题时，同时调用同一企业的 list_brand_knowledge，将业务品牌 id 与档案 brandId 对照，分别报告业务品牌数和档案数，并列出尚未关联业务品牌的档案。

**返回与续办** 取返回列表中的目标记录和标识；若响应提供下一页位置，可用于续查。

| 参数 | 类型或取值 | 必填 | 含义 |
|---|---|---|---|
| `organizationId` | 字符串 | 是 | 目标企业 ID，来自 list_organizations。 |

#### `get_brand` · 获取单个品牌

一个品牌的配置，包括域名、别名、已追踪模型和采样频率。

**返回与续办** 品牌配置、竞品和版本。

| 参数 | 类型或取值 | 必填 | 含义 |
|---|---|---|---|
| `brandId` | 字符串 | 是 | 品牌 id，来自 list_brands。 |

#### `create_brand` · 在企业中新建品牌

按当前部署、企业套餐和品牌配额创建品牌，可选择允许的平台模型。

**返回与续办** 读取操作的实际返回值；后续编辑沿用返回的记录标识及最新版本。

| 参数 | 类型或取值 | 必填 | 含义 |
|---|---|---|---|
| `organizationId` | 字符串 | 是 | 目标企业 ID。 |
| `name` | 字符串 | 是 | 品牌名称。 |
| `website` | 字符串 | 否 | 品牌官网。 |
| `enabledModels` | 字符串数组 | 否 | 启用的平台模型，省略使用套餐默认值。 |

#### `list_brand_knowledge` · 列出品牌知识档案

列出当前连接在指定企业可访问的品牌知识档案。knowledgeId 用于查看档案、配置发文风格和上传资料。回答品牌总览问题时，同时调用同一企业的 list_brands，用档案 brandId 匹配业务品牌 id。brandId 为空表示档案尚未关联业务品牌，单独列出。

**返回与续办** 取返回列表中的目标记录和标识；若响应提供下一页位置，可用于续查。

| 参数 | 类型或取值 | 必填 | 含义 |
|---|---|---|---|
| `organizationId` | 字符串 | 是 | 目标企业 ID。 |

#### `get_brand_knowledge` · 读取品牌知识档案

获取指定知识品牌的简介、核心词、问题分组、资料引用、状态和版本。

**返回与续办** 知识档案、问题分组和版本。

| 参数 | 类型或取值 | 必填 | 含义 |
|---|---|---|---|
| `organizationId` | 字符串 | 是 | 目标企业 ID。 |
| `knowledgeId` | 字符串 | 是 | 知识档案 ID，取 list_brand_knowledge 返回的 knowledgeId。 |

#### `save_brand_knowledge` · 保存品牌知识档案

新建或按版本更新档案，保留省略的素材。创建时遇同名档案，先选择目标再确认覆盖。phase=apply 按此规则处理。若需确认，先向用户展示摘要。

**返回与续办** 预览阶段读取摘要。收到用户明确确认后，按确认响应的 nextCall 执行。

| 参数 | 类型或取值 | 必填 | 含义 |
|---|---|---|---|
| `organizationId` | 字符串 | 按分支 | 资料所属企业。 |
| `knowledgeId` | 字符串 | 按分支 | 修改现有档案时填 list_brand_knowledge 返回的 knowledgeId。 |
| `revision` | 整数 | 按分支 | 现有档案版本。 |
| `name` | 字符串 | 按分支 | 品牌名称。 |
| `profile` | 对象 | 按分支 | 结构化品牌资料。 |
| `introduction` | 字符串 | 按分支 | 品牌简介。 |
| `iconId` | 字符串 或 空值 | 按分支 | 图标素材 ID，null 表示移除。 |
| `imageIds` | 字符串数组 | 按分支 | 品牌图片 ID。 |
| `referenceIds` | 字符串数组 | 按分支 | 参考文件 ID。 |
| `monitoredBrandId` | 字符串 或 空值 | 按分支 | 关联监测品牌 ID。 |
| `submitForReview` | 布尔 | 按分支 | 是否送审。 |
| `overwriteChoice` | 字符串 | 按分支 | 同名冲突时选择的目标版本凭据。 |
| `phase` | apply / preview / execute | 按分支 | apply 按业务规则处理；preview 请求确认；execute 提交已确认操作。 |
| `operationId` | 字符串 | 按分支 | 执行时提供的确认记录 ID。 |
| `requestKey` | 字符串 | 按分支 | 执行幂等键，重试须保持一致。 |

各分支的必填字段为 organizationId、name、phase 或 phase、operationId、requestKey。

### 选项与准备

#### `get_monitor_options` · 读取监测计划选项

读取组织可用的监测平台、采样上限、每日运行次数和可选执行时段。

**返回与续办** 监测平台、采样限制和执行时段。

| 参数 | 类型或取值 | 必填 | 含义 |
|---|---|---|---|
| `organizationId` | 字符串 | 是 | 目标企业 ID。 |

#### `suggest_monitor` · 准备品牌监测资料和问题

按品牌资料、核心词或监测问题分步生成建议，补题时传已有问题，受企业套餐问题数限制。

**返回与续办** 当前步骤的监测配置建议。

| 参数 | 类型或取值 | 必填 | 含义 |
|---|---|---|---|
| `organizationId` | 字符串 | 是 | 目标企业 ID。 |
| `step` | profile / terms / questions | 是 | 本次准备的监测内容。 |
| `inputs` | 对象 | 是 | 品牌名称、已填资料、本次核心词或已存在的问题。 |

#### `get_monitor_plan_prefill` · 准备可编辑的监测计划草案

从品牌知识、已有计划或诊断报告恢复问题、竞品及平台模式。保留当前表单，复制时移除旧计划的问题标识。

**返回与续办** 可编辑的监测配置草案。

| 参数 | 类型或取值 | 必填 | 含义 |
|---|---|---|---|
| `organizationId` | 字符串 | 是 | 目标企业 ID。 |
| `brandId` | 字符串 | 否 | 目标品牌 ID。 |
| `sourcePlanId` | 字符串 | 否 | 复制的原计划 ID。 |
| `sourceReportId` | 字符串 | 否 | 转监测的诊断报告 ID。 |
| `currentForm` | 对象 | 否 | 已有的创作中监测配置。 |

#### `preview_monitor_question_batch` · 预览批量监测问题

按行解析监测问题与核心词标题，去除编号和组内重复项，并按目标企业套餐校验总数。

**返回与续办** 解析并去重后的问题分组。

| 参数 | 类型或取值 | 必填 | 含义 |
|---|---|---|---|
| `organizationId` | 字符串 | 是 | 目标企业 ID。 |
| `groups` | 对象数组 | 是 | 当前已编辑的问题分组。 |
| `targetGroup` | 字符串 | 是 | 当前分组 ID；没有分组时可传默认核心词。 |
| `text` | 字符串 | 是 | 按行填写的问题，支持【核心词】标题。 |

### 报价与提交

#### `quote_monitor_plan` · 核算监测计划配置费用

核算新建或调整监测计划的费用。`pricing.limit` 与 `pricing.remaining` 表示套餐内计划额度。积分报价查看 `pricing.totalPoints`。

**返回与续办** `confirmation_required` 表示报价已就绪，请展示摘要并询问用户是否确认。用户在会话中确认后，用原 `operationId` 调用 `confirm_operation`，再按返回的 `nextCall` 提交。`quote_blocked` 时说明 `pricing.reason`。

| 参数 | 类型或取值 | 必填 | 含义 |
|---|---|---|---|
| `organizationId` | 字符串 | 是 | 企业 ID。 |
| `brandId` | 字符串 | 否 | 已有品牌 ID。省略时可一起新建品牌。 |
| `planId` | 字符串 | 否 | 改配或恢复计划时填写原计划 ID。 |
| `revision` | 字符串 | 否 | 改配时填写 get_monitor_plan 返回的配置版本。 |
| `config` | 对象 | 是 | 完整可编辑表单，包含最终问题列表、模型和日程。 |

#### `quote_monitor_run` · 核算立即监测一次的费用

按当前计划、模型、问题和可用积分核算单轮费用，确认后调用 submit_task。

**返回与续办** 读取本次报价或阻止提交的原因；待确认报价不含提交参数。服务端返回 confirmed 后，按该响应的 nextCall 提交。

| 参数 | 类型或取值 | 必填 | 含义 |
|---|---|---|---|
| `brandId` | 字符串 | 是 | 监测计划关联的品牌 ID。 |

#### `quote_monitor_report` · 核算监测报告费用

按日期或天数准备本次报告的数据，返回轮询参数或费用、积分及会话确认摘要。

**返回与续办** 准备中返回 jobId 和下一次查询参数，准备就绪后读取报价及确认摘要。

| 参数 | 类型或取值 | 必填 | 含义 |
|---|---|---|---|
| `planId` | 字符串 | 是 | 品牌监测计划 ID。 |
| `period` | 对象 | 是 | 统计天数或精确起止时间。 |
| `jobId` | 字符串 | 否 | 上次返回的数据准备任务 ID，重试须沿用同一区间。 |

#### `confirm_operation` · 记录用户的会话确认

展示该笔操作摘要，有 `AskUserQuestion` 就请用户选择确认或取消，否则在当前会话用文字询问。收到用户明确决定后调用，收到 `confirmed` 才按该响应的 `nextCall` 执行。

| 参数 | 类型或取值 | 必填 | 含义 |
|---|---|---|---|
| operationId | UUID | 是 | 报价返回的 operationId |
| decision | approve / reject | 是 | 确认或取消该笔操作 |

**返回与续办** confirmed 后使用该响应的 nextCall，rejected 后停止。操作不可确认、过期或参数变动时，不提交旧报价。

#### `submit_task` · 提交已确认的业务任务

使用原连接提交已确认的搜索、诊断、监测或文章生成报价，返回任务或计划的记录引用。参数取自确认成功响应的 nextCall，重试复用原 requestKey。

**返回与续办** 读取本次提交对应的任务引用或发布记录及其状态。

| 参数 | 类型或取值 | 必填 | 含义 |
|---|---|---|---|
| `quoteId` | 字符串 | 是 | GEO 返回的报价 ID。 |
| `requestKey` | 字符串 | 是 | 本次提交的幂等键。 |

### 计划、运行与看板

#### `get_monitor_plan` · 查看品牌监测计划

查看指定品牌的监测配置、监测问题和最近自动采集时间，返回当前配置的版本。

**返回与续办** 计划配置、问题及版本。

| 参数 | 类型或取值 | 必填 | 含义 |
|---|---|---|---|
| `planId` | 字符串 | 是 | 监测计划关联的品牌 ID。 |

#### `list_monitor_plans` · 查找品牌监测计划

按企业分页列出当前可见的监测计划、启停状态和计划执行时间。

**返回与续办** 取返回列表中的目标记录和标识；若响应提供下一页位置，可用于续查。

| 参数 | 类型或取值 | 必填 | 含义 |
|---|---|---|---|
| `organizationId` | 字符串 | 是 | 目标企业 ID。 |
| `offset` | 整数 | 否 | 列表分页偏移量。 |

#### `list_monitor_runs` · 查找监测运行轮次

按执行时间分页读取监测计划的采样轮次、样本状态和完成时间。

**返回与续办** 取返回列表中的目标记录和标识；若响应提供下一页位置，可用于续查。

| 参数 | 类型或取值 | 必填 | 含义 |
|---|---|---|---|
| `planId` | 字符串 | 是 | 品牌监测计划 ID。 |
| `offset` | 整数 | 否 | 列表分页偏移量。 |

#### `list_monitor_reports` · 查找已生成监测报告

按计划列出可见的监测报告、统计周期、状态和用来读取报告的引用。

**返回与续办** 取返回列表中的目标记录和标识；若响应提供下一页位置，可用于续查。

| 参数 | 类型或取值 | 必填 | 含义 |
|---|---|---|---|
| `planId` | 字符串 | 是 | 品牌监测计划 ID。 |
| `offset` | 整数 | 否 | 列表分页偏移量。 |

#### `get_monitor_dashboard` · 查看品牌监测看板

按起止日期选取监测看板的摘要、趋势、平台表现、竞争或上下文卡片。

**返回与续办** 指定区间与板块的看板数据。

| 参数 | 类型或取值 | 必填 | 含义 |
|---|---|---|---|
| `planId` | 字符串 | 是 | 品牌监测计划 ID。 |
| `from` | 字符串 | 是 | 起始日期。 |
| `to` | 字符串 | 是 | 截止日期。 |
| `section` | context / summary / trend / platforms / competition | 否 | 看板卡片。 |

#### `get_monitor_records` · 查阅品牌监测明细

按日期、平台或问题查看问题表现、排名、平台、引用、情感或回答。回答明细使用列表返回的 ID。

**返回与续办** 与 section、筛选条件匹配的监测明细。

| 参数 | 类型或取值 | 必填 | 含义 |
|---|---|---|---|
| `planId` | 字符串 | 是 | 品牌监测计划 ID。 |
| `section` | questions / rankings / platforms / sources / sentiment / answers | 是 | 要读取的监测视图。 |
| `filters` | 对象 | 否 | 日期、平台、问题、关键词与分页。 |
| `itemId` | 字符串 | 否 | 查看单条回答时传列表记录 ID。 |

#### `read_task` · 查询任务状态与结果

查询实时搜索、品牌或商品诊断、监测计划与轮次、监测报告、文章生成、上传解析、导出或资料准备的进度和结果。直接传上一步返回的 recordRef；实时搜索结果包含可供 read_evidence 使用的样本 ID。

**返回与续办** 当前状态、可见结果或后续调用。

| 参数 | 类型或取值 | 必填 | 含义 |
|---|---|---|---|
| `recordRef` | 对象 | 是 | 列表或提交时返回的记录引用。 |
| `filters` | 对象 | 否 | 商品诊断按当前商品、关键词、来源、平台、终端筛选。 |
| `section` | status / summary / platforms / questions / sources / insights / products | 否 | 所需报告章节，默认读取状态。 |

#### `export_result` · 导出指定结果

为可见报告、搜索或文章生成限时直下载链接。用户可点击下载，或在用户要求文件时由支持附件的 Agent 下载并返回。耗时导出用 read_task 等待。

**返回与续办** 就绪时返回完整 downloadUrl 和 downloadExpiresAt。用 HTTPS GET 直接下载，无需另带凭证。准备中时返回导出任务引用。

| 参数 | 类型或取值 | 必填 | 含义 |
|---|---|---|---|
| `recordRef` | 对象 | 是 | 要导出的记录引用。 |
| `format` | pdf / csv / json / docx / md | 否 | 文章支持 docx/md，搜索支持 json，商品支持 csv，品牌报告支持 pdf，监测支持 pdf/csv。 |

### 自动化与计划管理

#### `get_monitor_automation` · 查看监测自动任务设置

读取品牌的周期报告、定时导出配置及可见的导出历史，返回当前配置权限。

**返回与续办** 周期报告和导出设置。

| 参数 | 类型或取值 | 必填 | 含义 |
|---|---|---|---|
| `planId` | 字符串 | 是 | 品牌监测计划 ID。 |

#### `set_monitor_report_schedule` · 设置监测报告周期与费用

关闭周期报告时指定目标计划，将 enabled 设为 false 并使用 phase=apply，按运行时 schema 提供必填字段。若要求 cadence、allowPoints 和 maxPoints，沿用当前配置；开启时需确认周期和每份积分上限。phase=apply 按此规则处理。若需确认，先向用户展示摘要。

**返回与续办** 预览阶段读取摘要。收到用户明确确认后，按确认响应的 nextCall 执行。

| 参数 | 类型或取值 | 必填 | 含义 |
|---|---|---|---|
| `planId` | 字符串 | 按分支 | 监测计划的品牌 ID。 |
| `enabled` | 布尔 | 按分支 | 是否启用自动生成。 |
| `cadence` | 对象 | 按分支 | 日、周、月或每 N 天。 |
| `allowPoints` | 布尔 | 按分支 | 是否允许消耗积分。 |
| `maxPoints` | 整数 | 按分支 | 每份报告积分上限。 |
| `phase` | apply / preview / execute | 按分支 | apply 按业务规则处理；preview 请求确认；execute 提交已确认操作。 |
| `operationId` | 字符串 | 按分支 | 执行时提供的确认记录 ID。 |
| `requestKey` | 字符串 | 按分支 | 执行幂等键，重试须保持一致。 |

各分支的必填字段为 planId、enabled、cadence、allowPoints、maxPoints、phase 或 phase、operationId、requestKey。

#### `set_monitor_export_schedule` · 设置监测导出周期

单独设置监测报表的每周或每月导出计划，并从本次配置时间计算下次导出时间。

**返回与续办** 读取操作的实际返回值；后续编辑沿用返回的记录标识及最新版本。

| 参数 | 类型或取值 | 必填 | 含义 |
|---|---|---|---|
| `planId` | 字符串 | 是 | 监测计划的品牌 ID。 |
| `enabled` | 布尔 | 是 | 是否启用自动导出。 |
| `cadence` | weekly / monthly | 是 | 每周或每月。 |

#### `pause_monitor_plan` · 暂停品牌监测计划

按已读取的配置版本暂停后续自动任务，保留已经开始的轮次及历史结果。

**返回与续办** 读取操作的实际返回值；后续编辑沿用返回的记录标识及最新版本。

| 参数 | 类型或取值 | 必填 | 含义 |
|---|---|---|---|
| `planId` | 字符串 | 是 | 目标品牌监测计划 ID。 |
| `revision` | 字符串 | 是 | get_monitor_plan 返回的版本。 |

#### `delete_monitor_plan` · 移除品牌监测计划

停用计划、问题与后续定时任务，保留历史监测数据和品牌档案。先传 phase=preview，展示摘要并请用户在当前会话确认。

**返回与续办** 预览阶段读取摘要。收到用户明确确认后，按确认响应的 nextCall 执行。

| 参数 | 类型或取值 | 必填 | 含义 |
|---|---|---|---|
| `planId` | 字符串 | 按分支 | 目标品牌监测计划 ID。 |
| `phase` | preview / execute | 按分支 | preview 请求确认；execute 提交已确认操作。 |
| `operationId` | 字符串 | 按分支 | 执行时提供的确认记录 ID。 |
| `requestKey` | 字符串 | 按分支 | 执行幂等键，重试须保持一致。 |

各分支的必填字段为 planId、phase 或 phase、operationId、requestKey。

### 分享

#### `create_monitor_share` · 创建监测分享链接

预览分享范围及有效期。用户确认后创建链接并生成专用访问密码，将返回的链接和密码交给当前用户。

**返回与续办** 预览阶段读取摘要。收到用户明确确认后，按确认响应的 nextCall 执行。

| 参数 | 类型或取值 | 必填 | 含义 |
|---|---|---|---|
| `planId` | 字符串 | 按分支 | 监测品牌或计划 ID。 |
| `name` | 字符串 | 按分支 | 链接名称。 |
| `sections` | overview / rankings / sentiment / sources / conversations / reports数组 | 按分支 | 开放的监测板块。 |
| `days` | 7 或 30 或 0 | 按分支 | 有效天数，0 表示长期有效。 |
| `phase` | preview / execute | 按分支 | 预览或执行。 |
| `operationId` | 字符串 | 按分支 | 原分享操作 ID。 |
| `requestKey` | 字符串 | 按分支 | 执行幂等键。 |

各分支的必填字段为 planId、name、sections、days、phase 或 phase、operationId、requestKey。

#### `list_monitor_shares` · 查看监测分享链接

查看目标计划的分享范围、启用状态和有效期。链接按网页的链接查看权限返回。

**返回与续办** 取返回列表中的目标记录和标识；若响应提供下一页位置，可用于续查。

| 参数 | 类型或取值 | 必填 | 含义 |
|---|---|---|---|
| `planId` | 字符串 | 是 | 监测计划的品牌 ID。 |

#### `enable_monitor_share` · 重新启用监测分享链接

重新启用指定监测分享，按该链接的品牌与创建人校验管理权限。先传 phase=preview，展示摘要并请用户在当前会话确认。

**返回与续办** 预览阶段读取摘要。收到用户明确确认后，按确认响应的 nextCall 执行。

| 参数 | 类型或取值 | 必填 | 含义 |
|---|---|---|---|
| `shareId` | 字符串 | 按分支 | 分享链接 ID。 |
| `phase` | preview / execute | 按分支 | preview 请求确认；execute 提交已确认操作。 |
| `operationId` | 字符串 | 按分支 | 执行时提供的确认记录 ID。 |
| `requestKey` | 字符串 | 按分支 | 执行幂等键，重试须保持一致。 |

各分支的必填字段为 shareId、phase 或 phase、operationId、requestKey。

#### `disable_monitor_share` · 停用监测分享

立即停用一个有权管理的监测分享链接，保留链接记录和原有范围。

**返回与续办** 读取操作的实际返回值；后续编辑沿用返回的记录标识及最新版本。

| 参数 | 类型或取值 | 必填 | 含义 |
|---|---|---|---|
| `shareId` | 字符串 | 是 | 分享链接 ID。 |

#### `delete_monitor_share` · 删除监测分享链接

删除指定监测分享，按该链接的品牌与创建人校验管理权限。先传 phase=preview，展示摘要并请用户在当前会话确认。

**返回与续办** 预览阶段读取摘要。收到用户明确确认后，按确认响应的 nextCall 执行。

| 参数 | 类型或取值 | 必填 | 含义 |
|---|---|---|---|
| `shareId` | 字符串 | 按分支 | 分享链接 ID。 |
| `phase` | preview / execute | 按分支 | preview 请求确认；execute 提交已确认操作。 |
| `operationId` | 字符串 | 按分支 | 执行时提供的确认记录 ID。 |
| `requestKey` | 字符串 | 按分支 | 执行幂等键，重试须保持一致。 |

各分支的必填字段为 shareId、phase 或 phase、operationId、requestKey。
