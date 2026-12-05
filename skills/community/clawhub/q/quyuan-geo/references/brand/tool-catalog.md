# 工具目录

本技能登记 21 个工具。工具定义摘自连接器的工具目录，以当前连接实际发现的工具与输入 schema 为准；
嵌套对象结构与取值边界见 @references/brand/input-schemas.md；与该文件冲突时以运行时 schema 为准。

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
| 读取诊断模型、问题上限与试用资格 | `get_brand_diagnosis_options` | 只读 |  |
| 回填历史配置 | `get_brand_diagnosis_prefill` | 只读 | 表单完整时按返回的续办调用直接报价 |
| 分步准备资料、竞品、核心词、问题 | `suggest_brand_diagnosis` | 只读 | 返回准备标识供报价使用 |
| **报价与提交** | | | |
| 核算费用并取得确认摘要 | `quote_brand_diagnosis` | 报价确认 | targets 可沿用回填结果，保留 targetRef |
| 记录本次会话的确认决定 | `confirm_operation` | 会话确认 | 用户明确决定后，传原 operationId 及 approve 或 reject |
| 提交已确认的报价 | `submit_task` | 直接写入 | 参数取自 confirmed 响应的 nextCall |
| **状态、报告与证据** | | | |
| 查询任务状态与报告章节 | `read_task` | 只读 | section 选 summary / platforms / questions / sources / insights |
| 读取采样索引、回答与引用 | `read_evidence` | 只读 | 先用 view=runs，再按 ID 读回答 |
| 查看诊断历史 | `list_brand_diagnoses` | 只读 | 只读，不发起新诊断 |
| 导出报告 | `export_result` | 直接写入 | brand_report 支持 PDF，返回限时直链或供 read_task 查询的导出引用 |
| **失败恢复** | | | |
| 查看失败阶段与可恢复动作 | `get_diagnosis_recovery` | 只读 |  |
| 核算恢复费用 | `quote_diagnosis_recovery` | 报价确认 | action 取 retry / accept |
| 用原采样重新分析 | `quote_brand_regeneration` | 报价确认 | 不追加采集与扣费 |
| 准备恢复材料 | `prepare_result_data` | 只读 | operation=recovery |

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

#### `get_brand_diagnosis_options` · 读取品牌诊断选项

查看企业可以配置的品牌诊断模型、问题数量上限与试用入口资格。

**返回与续办** 可选诊断模型、问题上限和试用配置。

| 参数 | 类型或取值 | 必填 | 含义 |
|---|---|---|---|
| `organizationId` | 字符串 | 是 | 目标企业 ID。 |

#### `get_brand_diagnosis_prefill` · 读取品牌诊断回填表单

从所选品牌知识或历史报告带回问题分组和目标配置，保留已填写的问题，并提示问题上限。

**返回与续办** 可编辑的诊断表单与历史配置。

| 参数 | 类型或取值 | 必填 | 含义 |
|---|---|---|---|
| `organizationId` | 字符串 | 是 | 目标企业 ID。 |
| `brandId` | 字符串 | 否 | 业务品牌 ID。 |
| `sourceReportId` | 字符串 | 否 | 重做时指定原报告。 |
| `currentForm` | 对象 | 否 | 用户已编辑的表单。 |

#### `suggest_brand_diagnosis` · 准备品牌诊断资料和问题

按步骤生成品牌资料、竞品、核心词或问题。补题传已有问题，保留各次返回的准备标识供后续诊断使用。

**返回与续办** 当前步骤的品牌诊断资料或问题建议及关联标识。

| 参数 | 类型或取值 | 必填 | 含义 |
|---|---|---|---|
| `organizationId` | 字符串 | 是 | 目标企业 ID。 |
| `step` | profile / terms / competitors / questions | 是 | 本次准备的内容。 |
| `inputs` | 对象 | 是 | 当前步骤输入，包括已有字段、历史问题和准备标识。 |

### 报价与提交

#### `quote_brand_diagnosis` · 核算品牌诊断费用

按最终问题、模型和轮次核算品牌诊断费用。可提交时返回确认摘要和提交参数；选择同时保存品牌且遇到同名档案时，返回可选的覆盖目标。

**返回与续办** 读取本次报价或阻止提交的原因；待确认报价不含提交参数。服务端返回 confirmed 后，按该响应的 nextCall 提交。

| 参数 | 类型或取值 | 必填 | 含义 |
|---|---|---|---|
| `organizationId` | 字符串 | 是 | 企业 ID。 |
| `name` | 字符串 | 是 | 要诊断的品牌名称。 |
| `questions` | 字符串数组 | 是 | 最终问题清单。 |
| `targets` | 对象数组 | 是 | 沿用品牌回填的 targets；新选平台可只传平台、终端和模式，保留回填返回的 targetRef。 |
| `turns` | 整数 | 否 | 每个目标采样轮数。 |
| `profile` | 对象 | 否 | 品牌网站、简介、别名和竞品。 |
| `monitoringSetup` | 对象 | 否 | 品牌监测配置及问题分组。 |
| `preparationRunId` | 字符串 | 否 | 准备品牌资料时得到的标识。 |
| `questionPreparationIds` | 字符串数组 | 否 | 准备问题时得到的标识列表。 |
| `saveToBrands` | 布尔 | 否 | 是否同时保存到品牌管理。 |
| `overwriteChoice` | 字符串 | 否 | 从上一次报价返回的同名品牌选项中选择的覆盖凭据。 |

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

### 状态、报告与证据

#### `read_task` · 查询任务状态与结果

查询实时搜索、品牌或商品诊断、监测计划与轮次、监测报告、文章生成、上传解析、导出或资料准备的进度和结果。直接传上一步返回的 recordRef；实时搜索结果包含可供 read_evidence 使用的样本 ID。

**返回与续办** 当前状态、可见结果或后续调用。

| 参数 | 类型或取值 | 必填 | 含义 |
|---|---|---|---|
| `recordRef` | 对象 | 是 | 列表或提交时返回的记录引用。 |
| `filters` | 对象 | 否 | 商品诊断按当前商品、关键词、来源、平台、终端筛选。 |
| `section` | status / summary / platforms / questions / sources / insights / products | 否 | 所需报告章节，默认读取状态。 |

#### `read_evidence` · 查看搜索或诊断的采样证据

读取采样索引、原始回答、引用或已有归档。实时搜索传 view=sample 和 read_task 返回的样本 ID；品牌或商品诊断先用 view=runs 列出采样，再用索引中的 ID 读取回答或引用。archive 仅用于支持归档的采样记录。

**返回与续办** 索引、回答、引用或归档内容，取决于 view 与记录类型。

| 参数 | 类型或取值 | 必填 | 含义 |
|---|---|---|---|
| `recordRef` | 对象 | 按分支 | 搜索或诊断记录引用。 |
| `view` | runs / sources / answer / sample / archive | 按分支 | 采样索引、引用、回答、样本或采样归档。 |
| `itemId` | 字符串 | 按分支 | 实时搜索必填样本 UUID；诊断读取回答、样本或归档时必填。 |

各分支的必填字段为 recordRef、view、itemId 或 recordRef、view。

#### `list_brand_diagnoses` · 查看品牌诊断历史

返回企业中本人可见的品牌诊断状态和报告引用，报告 ID 可用于读取诊断结果或复用历史配置。

**返回与续办** 取返回列表中的目标记录和标识；若响应提供下一页位置，可用于续查。

| 参数 | 类型或取值 | 必填 | 含义 |
|---|---|---|---|
| `organizationId` | 字符串 | 是 | 目标企业 ID。 |
| `offset` | 整数 | 否 | 分页偏移量。 |

#### `export_result` · 导出指定结果

为可见报告、搜索或文章生成限时直下载链接。用户可点击下载，或在用户要求文件时由支持附件的 Agent 下载并返回。耗时导出用 read_task 等待。

**返回与续办** 就绪时返回完整 downloadUrl 和 downloadExpiresAt。用 HTTPS GET 直接下载，无需另带凭证。准备中时返回导出任务引用。

| 参数 | 类型或取值 | 必填 | 含义 |
|---|---|---|---|
| `recordRef` | 对象 | 是 | 要导出的记录引用。 |
| `format` | pdf / csv / json / docx / md | 否 | 文章支持 docx/md，搜索支持 json，商品支持 csv，品牌报告支持 pdf，监测支持 pdf/csv。 |

### 失败恢复

#### `get_diagnosis_recovery` · 查看诊断恢复选项

按原诊断报告读取失败阶段、缺失采样、可用恢复动作和费用。恢复资料尚未就绪时返回准备参数。

**返回与续办** 当前记录允许的恢复动作与恢复条件。

| 参数 | 类型或取值 | 必填 | 含义 |
|---|---|---|---|
| `recordRef` | 对象 | 是 | 原品牌或商品诊断报告引用。 |

#### `quote_diagnosis_recovery` · 核算诊断任务恢复费用

为原报告的失败阶段或缺失话题报价。确认后使用 submit_task 提交。

**返回与续办** 读取本次报价或阻止提交的原因；待确认报价不含提交参数。服务端返回 confirmed 后，按该响应的 nextCall 提交。

| 参数 | 类型或取值 | 必填 | 含义 |
|---|---|---|---|
| `recordRef` | 对象 | 是 | 原品牌或商品诊断报告引用。 |
| `action` | retry / accept | 是 | 从当前报告返回的允许动作选择。 |
| `promptId` | 字符串 | 否 | 按单个话题补采时指定的话题 ID。 |
| `targetKey` | 字符串 | 否 | 与 promptId 配套的缺失采样目标。 |

#### `quote_brand_regeneration` · 预览品牌报告重新生成

检查原品牌报告可复用的采样回答，返回重新分析的确认摘要和提交参数。确认后提交将复用已有采样，无需追加采集或扣费。

**返回与续办** 读取本次报价或阻止提交的原因；待确认报价不含提交参数。服务端返回 confirmed 后，按该响应的 nextCall 提交。

| 参数 | 类型或取值 | 必填 | 含义 |
|---|---|---|---|
| `reportId` | 字符串 | 是 | 原品牌诊断报告 ID。 |

#### `prepare_result_data` · 准备报告或搜索结果资料

按原记录补齐搜索摘要、提取品牌、准备商品诊断明细或恢复材料。异步操作返回可轮询的任务引用。

**返回与续办** 准备结果或可轮询的任务引用。

| 参数 | 类型或取值 | 必填 | 含义 |
|---|---|---|---|
| `kind` | search / brand_report / product_report | 是 | 原任务类型。 |
| `recordId` | 字符串 | 是 | 原任务或报告 ID。 |
| `operation` | summary / extract_brands / report / recovery | 是 | summary 准备搜索摘要，extract_brands 提取品牌，report 准备商品明细，recovery 准备诊断恢复材料。 |
