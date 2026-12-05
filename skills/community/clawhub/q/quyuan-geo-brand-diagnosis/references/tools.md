# 趣猿 GEO 品牌诊断工具速查

名称和顶层字段摘自趣猿 GEO 生产连接器工具目录。嵌套入参参考随附对接指南。实际工具、字段、权限和返回分支以当前宿主发现的 `inputSchema` 及服务端响应为准。续办见[调用协议](protocol.md)，报告口径见[证据审阅](evidence-review.md)。

## 企业、品牌与套餐

| 工具 | 常用入参 | 返回与续办 |
|---|---|---|
| `list_organizations` | 无参数 | 当前连接可访问的企业。企业标识用于同一范围内的后续调用。 |
| `list_brands` | `organizationId` | 企业下可访问的业务品牌。沿服务端支持的分页与续办查找。 |
| `get_brand` | `brandId` | 已选业务品牌的配置、竞品与版本。 |
| `list_brand_knowledge` | `organizationId` | 知识档案清单。用档案 `brandId` 对照业务品牌 `id`。 |
| `get_brand_knowledge` | `organizationId`、`knowledgeId` | 已选档案的资料、问题分组、引用和最新版本。 |
| `create_brand` | `organizationId`、`name`，可选 `website` 与 `enabledModels` | 查重后展示拟创建的企业、品牌与资料，等用户明确确认本次写入。完成后回查实际品牌。 |
| `get_organization_billing_summary` | `organizationId` | 分别读 `plan`（含 `quotas`）和 `points`。额度按 `total`、`used`、`remaining`、`period` 展示。明确返回 `total: null` 表示不限，`total: 0` 表示未包含。积分读 `balance`、`reserved`、`available`。没有权限或用量不可读时按状态说明。 |
| `get_organization_billing_links` | `organizationId` | 仅按需要交付 `pricingUrl`、`recharge.url`、提示信息或 `contact_admin` 指引。 |

### `save_brand_knowledge` · 保存品牌知识档案

新建按当前分支传 `organizationId`、`name`、`phase`。更新读取原 `knowledgeId` 和最新 `revision`，保留未修改的数据。品牌介绍用 `introduction`，结构化资料 `profile` 的诊断相关字段包括 `website`、`keywords`、`coreTerms`。档案图片、素材、关联品牌和送审字段按实际授权意图及 Schema 处理。创建遇同名时由用户选择覆盖对象，再用返回的 `overwriteChoice` 续办。先展示本次写入、覆盖或送审范围，等用户明确确认。结果要求服务端确认时使用当次 `operationId`，仅在 `confirmed` 后执行 `nextCall`。执行分支使用的 `operationId` 和 `requestKey` 取自服务端。最后分别复查业务品牌和档案的状态、关联及实际修改。

## 选项、回填与拟题

| 工具 | 入参 | 要点 |
|---|---|---|
| `get_brand_diagnosis_options` | `organizationId` | 企业实际可选模型、目标组合、问题数上限和试用配置。 |
| `get_brand_diagnosis_prefill` | `organizationId`，按任务传 `brandId`、`sourceReportId` 或 `currentForm` | `sourceReportId` 取当前企业真实原报告。保留用户已填问题、目标及返回的有效目标引用。 |
| `suggest_brand_diagnosis` | `organizationId`、`step`、`inputs` | 依据下表分步补缺，并保存准备标识。 |

`currentForm` 的诊断字段为 `name`、`website`、`intro`、`aliases`、`competitors`、`groups`、`targets`、`turns`。其中问题分组的常用形态为 `[{term, questions: [{text, type}]}]`。填写对应分支允许的字段，已有问题和目标按用户编辑后的实际结果保留。

| `step` | `inputs` 的必填字段 | 补缺时常用字段 |
|---|---|---|
| `profile` | `name` | `fields` 选择 `website` 或 `intro`，可带已有官网、简介、`preparationRunId`。 |
| `competitors` | `name`、`website`、`intro`、`competitors` | `includeTerms`、`preparationRunId`。 |
| `terms` | `name`、`website`、`intro` | `terms`、`preparationRunId`。 |
| `questions` | `name` | 按实际 Schema 选用官网、简介、`previousQuestions`、`coreTerm`、`questionCount`、`preparationRunId`。此分支省略 `purpose`。 |

在需要官网与简介的分支先补品牌资料。资料、竞品、核心词三个分支按实际支持可传 `purpose=brand-diagnostic`。补题将既有问题放到 `previousQuestions`。指南中 `questionCount` 是本次拟题条数，范围 1–5。诊断问题总数受当次选项和请求 Schema 共同限制。保留每次实际返回的准备标识，供最终报价使用。

## 报价、确认与提交

### `quote_brand_diagnosis` · 核算本次诊断费用

| 入参 | 要求 |
|---|---|
| `organizationId`、`name` | 当前已确认企业和品牌名称。 |
| `questions` | 最终问题字符串数组。指南中的请求边界为 1–50 条，每条不超过 3000 字符。 |
| `targets` | 以当前选项或回填结果为准。指南中的请求边界为 1–20 项。 |
| `turns` | 每一目标的对话轮数，指南范围为 1–5。 |
| `profile` | 可选对象，诊断专用键为 `website`、`intro`、`aliases`、`competitors`。 |
| `monitoringSetup` | 可选。Schema 支持时用于携带 `competitors`（每项为 `name`、`terms`）和 `groups`（每组为 `term`、`questions`，题项含 `text`、`type`）。 |
| `preparationRunId`、`questionPreparationIds` | 有相应生成步骤时传服务端返回的准备标识。 |
| `saveToBrands`、`overwriteChoice` | 默认只做诊断。用户明确同意附带品牌资料写入时设置首项。同名覆盖凭据由服务端返回，选择对象后续办。 |

目标对象的 `platform` 来自实际选项。终端 `terminal`、模型 `model`、模式 `thinking`、采集通道 `collectionTransport`、截图 `screenshot` 和重复次数 `repetitions` 依选项及 Schema 填写。原样保留服务端提供的目标引用（例如 `targetRef`，包括当前 Schema 支持的字段）。同一平台的不同终端或模式可能对应不同目标。`turns` 和 `repetitions` 是两个采样维度，后者在指南中的范围为 1–3。问题数、目标、轮次、预计采样和积分均按当次实际报价核对。报价没有提交参数时按[调用协议](protocol.md)办理确认。

| 工具 | 入参 | 返回与续办 |
|---|---|---|
| `confirm_operation` | 本笔 `operationId`、`decision`（`approve` 或 `reject`） | 用户明确决定后调用。已确认响应给出真正的续办参数。 |
| `submit_task` | `quoteId`、`requestKey` | 仅按 `confirmed` 响应提供的续办调用。保留返回的原任务引用。 |

## 历史、证据与 PDF

| 工具 | 入参 | 返回与续办 |
|---|---|---|
| `list_brand_diagnoses` | `organizationId`，分页有 `offset` | 当前权限下的报告和状态，使用返回的续页信息。 |
| `read_task` | `recordRef`，可选 `section` | 报告按实际支持读 `status`、`summary`、`platforms`、`questions`、`sources` 或 `insights`。同样可查询原导出或准备任务引用。 |
| `read_evidence` | `recordRef`、`view`，按分支传 `itemId` | 列索引用 `runs`，然后用索引中的真实标识读 `answer` 等细节，必要时查看 `sources`。原文、样本或归档分支的具体要求以 Schema 为准。 |
| `export_result` | 已可读的品牌报告 `recordRef`、`format=pdf` | 异步时用返回的 `export` 类型引用续查，完成后交付 `downloadUrl` 与 `downloadExpiresAt`。 |

报告 `recordRef` 使用真实 `{kind, id}`（品牌报告通常为 `kind=brand_report`），导出或资料准备沿用各自返回的引用。只有下载需求时核对报告身份和可读状态即可。比例解释和原文映射参见[证据审阅](evidence-review.md)。

## 补采与重新分析

| 工具 | 入参 | 返回与续办 |
|---|---|---|
| `get_diagnosis_recovery` | 原品牌诊断 `recordRef` | 返回实际失败阶段、缺失项、允许动作或准备参数。 |
| `prepare_result_data` | `kind=brand_report`、`recordId`、`operation=recovery` | 仅按恢复响应要求准备材料。有准备任务时用其实际引用续查。 |
| `quote_diagnosis_recovery` | 原 `recordRef`、允许的 `action`，单项补采传配对的 `promptId` 和 `targetKey` | `retry` 或 `accept` 只从服务端允许项选用。单项按该失败项自己的续办和费用处理。 |
| `quote_brand_regeneration` | 原报告的 `reportId` 字符串 | 读取可复用样本范围和实际报价。完成当次确认后按返回的续办提交。 |
