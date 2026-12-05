# 趣猿 GEO 品牌监测工具速查

字段、枚举和限制来自工作区的趣猿 GEO 生产连接器目录与 GEO MCP 一期对接指南 Schema 快照。调用以当前宿主实际发现的工具、输入 Schema 和响应为准。下表列出必填参数，可选项会单独标注。字段名或组合在当前工具中不可用时，保留原业务意图并说明缺少的能力。

报价、确认和幂等规则见[连接与确认规则](protocol.md)。排期、看板、报告和分享的业务步骤见[监测操作手册](monitoring-playbook.md)。

## 企业、业务品牌与知识档案

| 工具 | 参数 | 返回与续办 |
|---|---|---|
| `list_organizations` | 无参数 | 当前连接可访问的企业。后续企业 ID 取所选记录 |
| `list_brands` | `organizationId` | 可访问的业务品牌列表。`id` 用于读取品牌或监测相关操作 |
| `get_brand` | `brandId` | 品牌主体、域名、别名及现有配置 |
| `list_brand_knowledge` | `organizationId` | 知识档案列表。`knowledgeId` 用于读档案，`brandId` 用于关联业务品牌 |
| `get_brand_knowledge` | `organizationId`、`knowledgeId` | 档案资料、分组问题、状态与版本 |
| `create_brand` | `organizationId`、`name`，可选 `website`、`enabledModels` | 展示实际企业、拟建品牌及字段，取得会话二次确认后创建并回查 |
| `save_brand_knowledge` | 新建用 `organizationId`、`name`、`phase`，修改还需 `knowledgeId` 和当前 `revision` | 展示档案和变更影响，取得会话二次确认后保存。同名冲突时先确定覆盖目标 |

保存档案的 `phase` 支持 `preview`、`apply`、`execute`。可用的只读预览用于展示摘要。`apply` 等实际写入分支须先取得会话二次确认。服务端返回 `confirmation_required` 时按[连接与确认规则](protocol.md)续办，已有契约的 `phase=execute`、`operationId`、`requestKey` 以回包为准。资料可按用户要求传 `introduction` 和 `profile` 中的 `website`、`keywords`、`coreTerms` 等。`coreTerms` 每组是 `term` 与 `questions`。监测品牌关联使用实际支持的 `monitoredBrandId`。送审按用户另行确认的范围办理。修改时读取档案最新整数版本，省略未涉及的素材。计划的字符串 `revision` 和档案的整数版本各自沿用原返回。

## 配置准备和可用选项

| 工具 | 参数 | 返回与续办 |
|---|---|---|
| `get_monitor_options` | `organizationId` | 可用平台、采样上限、每日运行次数和执行时段 |
| `suggest_monitor` | `organizationId`、`step`、`inputs` | 生成阶段性配置建议，补题时保留已有的问题 |
| `get_monitor_plan_prefill` | `organizationId`，可选 `brandId`、`sourcePlanId`、`sourceReportId`、`currentForm` | 可编辑表单。复制计划时移除原问题 ID，从诊断报告转入时核对来源与目标归属 |
| `preview_monitor_question_batch` | `organizationId`、`groups`、`targetGroup`、`text` | 按行解析题目、识别核心词标题、去重并校验当前套餐总量，返回待选择的结果 |

`suggest_monitor.inputs` 按 `step` 组装。已有 Schema 的各分支独立校验字段。

| `step` | 必填 | 可选 |
|---|---|---|
| `profile` | `name` | `purpose=brand-diagnostic`、`fields`（`website`／`intro`）、`website`、`intro` |
| `terms` | `name`、`website`、`intro` | `purpose=brand-diagnostic`、`terms`（字符串数组） |
| `questions` | `name` | `website`、`intro`、`terms`、`competitors`（这些附加资料字段为字符串）、`previousQuestions`（字符串数组）、`coreTerm`、`questionCount` |

`questionCount` 表示本次拟增加的问题数量，受企业选项和批量校验限制。`preview_monitor_question_batch.groups[]` 使用 `id`、`term`、`questions`，每条问题使用 `id`、`text`、`type`。已知快照中批量问题的单条 `text` 上限为 300 字符，计划 `promptSnapshot[].value` 上限为 1000 字符。遇上限向用户说明并按其选择修改。

## 计划报价、手动采集与报告报价

| 工具 | 参数 | 返回与续办 |
|---|---|---|
| `quote_monitor_plan` | `organizationId`、`config`。沿用业务品牌时提供 `brandId`。改配或恢复用 `planId`、最新 `revision` | 核对当前配置的报价和操作摘要，确认后按响应续办 |
| `quote_monitor_run` | `brandId`，取已核实计划所关联的业务品牌 | 单次采集报价。同一品牌有多个计划时，响应须能证实对应计划 |
| `quote_monitor_report` | `planId`、`period`，可选 `jobId` | 准备数据或返回新报告报价。准备中按返回的节奏和续办参数查询 |
| `confirm_operation` | `operationId`、`decision`（`approve` 或 `reject`） | 原报价或预览取得用户明确决定后调用。仅在 `confirmed` 后按响应 `nextCall` 执行 |
| `submit_task` | `quoteId`、`requestKey` | 从确认响应的 `nextCall.arguments` 获取。保留返回的任务引用和状态 |

`quote_monitor_plan.config` 与回填工具的 `currentForm` 使用同一组键。指南快照中的通用必填是 `promptSnapshot` 和 `monitorModels`，实际报价仍应携带用户确认的业务配置和日历。对现有品牌带原 `brandId`，新建主体的范围按当前工具与用户实际意图确认。

| 字段 | 结构和用途 |
|---|---|
| `promptSnapshot` | 问题对象数组。`value` 为正文。沿用现有题时按返回保留 `id`，新题由服务端生成。可选 `type`（`推荐/建议`、`咨询/查询`、`比较/对比`）及 `coreTerm` |
| `monitorModels`、`monitorModelModes` | 平台按 `get_monitor_options` 的受支持选项，模式映射以平台为键。快照取值为 `快速`、`深度` 或 `快速 + 深度` |
| `monitorSamplesPerRound`、`enabled` | 单次执行的采样轮数及保存后是否启用定时日历 |
| `monitorCollectionSchedule` | 日历对象，按下表选择分支。`startDate`、`endDate` 使用日期，`startTime` 是当地 `HH:MM` |
| `monitorFirstRunAt`、`delayOverrideHours` | 首跑时刻或延迟覆盖，只在确有需求且实际 Schema 支持时使用。首跑时刻用带 `Z` 的 UTC |
| `monitorSetupProfile` | 资料对象含 `intro`、`products`、`keywords`。后两项为分组，元素用 `id`、`name`、`terms`。分组和值按服务端返回及实际限制组装 |
| `brandName`、`website`、`additionalDomains`、`aliases`、`competitors` | 按当前配置保留品牌资料。竞品项为 `name`、可选 `domains` 和 `aliases` |

| 日历 `kind` | 共有必填 | 分支必填 | 可选 |
|---|---|---|---|
| `daily` | `kind`、`startDate`、`timesPerDay` | `everyDays`（每天取 1） | `startTime`、`endDate` |
| `weekly` | 同上 | `weekdays`（1 表示周一，7 表示周日） | `startTime`、`endDate` |
| `monthly` | 同上 | `monthDays`（1–31） | `startTime`、`endDate` |
| `custom` | 同上 | `endDate`、`everyDays` | `startTime` |

快照下 `timesPerDay` 为 1–3，`everyDays` 为 1–365，单次采样轮数为 1–100。企业选项或当前 Schema 可以进一步限制。持续付费计划按实际支持的截止日或服务端停止机制设边界。套餐报价读 `pricing.limit` 与 `pricing.remaining`，积分报价读 `pricing.totalPoints` 及实际计费单位。计划累计预算和周期报告每份积分上限按各自动作处理。

报告报价 `period` 可用 `{periodDays}`（快照 1–365）或 `{from, to}`（先确定用户时区的区间，再转换为带 `Z` 的 UTC）。区间须满足 `from < to`。报价数据准备期间沿用原 `period` 与 `jobId`，后续由返回的 `nextCall` 或等待提示决定。

## 查计划、看板、明细和出件

| 工具 | 参数 | 返回与续办 |
|---|---|---|
| `get_monitor_plan` | `planId` | 当前计划、配置与 `revision`。取自当前会话确认的计划记录 |
| `list_monitor_plans` | `organizationId`，可选 `offset` | 可见计划、启停状态和排期 |
| `list_monitor_runs` | `planId`，可选 `offset` | 采样轮次、样本状态和完成时间 |
| `list_monitor_reports` | `planId`，可选 `offset` | 已有报告、统计区间、状态与报告引用 |
| `get_monitor_dashboard` | `planId`、`from`、`to`（日期），可选 `section` | 一次读取摘要 `summary`、趋势 `trend`、平台 `platforms`、竞争 `competition` 或上下文 `context` |
| `get_monitor_records` | `planId`、`section`，可选 `filters`、`itemId` | 明细板块选 `questions`、`rankings`、`platforms`、`sources`、`sentiment` 或 `answers`。取单条回答时使用列表实际返回的 `itemId` |
| `read_task` | `recordRef`，需要结果章节时采用当前注册 Schema 支持的 `section` | 监测计划用 `monitor_plan`，采样轮次用 `monitor_run` 且引用还包含 `planId`，报告和导出分别用 `monitor_report`、`export`。保留返回引用中的真实 `id` |
| `export_result` | 报告的 `recordRef`、用户要求的 `format`（`pdf`／`csv`） | 使用可读的 `monitor_report` 引用。出件后返回 `downloadUrl` 和 `downloadExpiresAt`，异步时按返回的导出引用续查 |

`get_monitor_records.filters` 已知键为 `fromDate`、`toDate`、`model`、`promptId`、`query`、`page`、`pageSize`。范围日期使用 `YYYY-MM-DD`，模型和问题 ID 来自同计划的实际值。列表工具按返回的 `offset` 或续页位置查询，明细 `page` 与列表 `offset` 各自使用。查询覆盖不全时说明可见范围。

## 计划控制与自动化

| 工具 | 参数 | 返回与续办 |
|---|---|---|
| `pause_monitor_plan` | `planId`、最新 `revision` | 展示目标计划及影响，取得会话二次确认后暂停后续采集并回查。已开始轮次与历史保留 |
| `delete_monitor_plan` | `planId`、`phase=preview` | 预览移除目标与影响，按会话确认，执行后回查 |
| `get_monitor_automation` | `planId` | 周期报告、定时导出、历史和可用权限 |
| `set_monitor_report_schedule` | `planId`、`enabled`、`cadence`、`allowPoints`、`maxPoints`、`phase`，分支必填以实际 Schema 为准 | 开启先用 `preview`，展示摘要并二次确认。关闭先展示目标计划和影响并二次确认，再用 `enabled=false`、`phase=apply`。若应附周期和额度字段则沿用当前值。服务端确认按协议续办 |
| `set_monitor_export_schedule` | `planId`、`enabled`、`cadence`（`weekly`／`monthly`） | 展示目标计划和拟启停或变更的周期，取得会话二次确认后写入并回查下次执行 |

周期报告 `cadence` 接受 `{kind}`（`daily`、`weekly`、`monthly`）或 `{kind: everyDays, days}`（日期间隔按当前限制）。`maxPoints` 设置每份报告积分上限，`allowPoints` 表示是否允许消耗积分。周期导出的 `cadence` 使用字符串。

## 分享

| 工具 | 参数 | 返回与续办 |
|---|---|---|
| `list_monitor_shares` | `planId` | 关联计划的链接范围、有效期与启用状态 |
| `create_monitor_share` | `planId`、`name`、`sections`、`days`、`phase=preview` | 核对实际范围并会话确认。成功后把服务端返回的链接与专用访问密码交给发起人 |
| `enable_monitor_share`、`delete_monitor_share` | `shareId`、`phase=preview` | 预览后会话确认 |
| `disable_monitor_share` | `shareId` | 展示实际链接对象及停用影响，取得会话二次确认后停用并保留记录，随后回查状态 |

分享板块的已知值为 `overview`、`rankings`、`sentiment`、`sources`、`conversations`、`reports`。`days` 可为 `7`、`30` 或 `0`，`0` 表示长期。已有契约中，移除计划、周期报告设置、创建、重新启用和删除分享的执行分支使用 `phase=execute`、`operationId`、`requestKey`。完整参数以确认响应的续办调用为准。
