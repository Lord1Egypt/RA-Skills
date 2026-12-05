# 入参 Schema

> 会话确认、提交和导出协议依据生产连接器 1.0.0 随附的工具目录。嵌套字段、枚举和边界沿用 `GEO-MCP一期对接指南`（2026-11-26 版）的嵌入定义，作为组装入参时的参考。
> 实际字段、分支和约束以生产运行时 schema 为准。动作映射与调用协议见 @references/brand/tool-catalog.md。

## 通用约定

| 约定 | 说明 |
|---|---|
| 必填 | 标明“是”的字段是运行时 `required`，缺失直接失败；“否”可省略 |
| ID | `organizationId`、`brandId`、`knowledgeId` 等为字符串；带 UUID 约束的按 `8-4-4-4-12` 形式传 |
| 报告引用 | 一律传对象 `{kind, id}`，`kind` 决定读取哪类记录，不能只传裸 ID |
| 日期时间 | `YYYY-MM-DDTHH:MM:SSZ`，必须带 `Z` |
| 严格校验 | 标 `additionalProperties: false` 的对象（`targets[]` 之外的 `profile`、`currentForm` 等）不接受未列出的字段，多传会直接失败 |
| 超限处理 | 命中上限时不上截断提交，先与用户确认删减范围 |
| 准备标识 | `suggest_brand_diagnosis` 返回的准备标识要在报价时带回，否则会重复生成 |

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

顶层 `required` 只有 `phase`，其余按分支必填：

| 分支 | 必填字段 |
|---|---|
| 新建 | `organizationId`、`name`、`phase` |
| 修改现有档案 | `organizationId`、`knowledgeId`、`revision`、`name`、`phase` |
| 预览确认 | 上述字段 + `phase=preview` |
| 执行已确认操作 | `phase=execute`、`operationId`、`requestKey` |

`phase=apply` 或 `phase=preview` 若返回 `confirmation_required`，先完成会话确认，再使用 `confirmed` 的 `nextCall` 执行。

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

诊断前的“补充选填信息”只写用户实际提供的部分即可；被省略的素材不会因本次调用清空，要清空某类素材按该字段的 `null` 语义传。

## 2. 选项与准备

### `get_brand_diagnosis_options`

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `organizationId` | 字符串 | 是 | 目标企业 |

返回可配置的诊断模型、问题数量上限与试用入口资格；上限随套餐变化，是报价前的必读项。

### `get_brand_diagnosis_prefill`

| 字段 | 类型 | 必填 | 边界 | 说明 |
|---|---|---|---|---|
| `organizationId` | 字符串 | 是 | — | 目标企业 |
| `brandId` | 字符串 | 否 | ≥1 字符 | 业务品牌 |
| `sourceReportId` | 字符串 | 否 | UUID | 重做时传原报告 |
| `currentForm` | 对象 | 否 | 见下 | 用户已编辑的表单，回填时保留 |

`currentForm`（`additionalProperties: false`）：

| 字段 | 类型 | 边界 | 说明 |
|---|---|---|---|
| `name` | 字符串 | ≤100 字符 | 品牌名称 |
| `website` | 字符串 | ≤500 字符 | 官网 |
| `intro` | 字符串 | ≤3000 字符 | 品牌简介 |
| `aliases` | 字符串数组 | ≤20 项，每项 1–100 字符 | 品牌词 |
| `competitors` | 字符串数组 | ≤20 项，每项 1–100 字符 | 竞品名 |
| `groups` | 对象数组 | ≤100 组 | 核心词与问题分组 |
| `targets` | 对象数组 | 1–20 项 | 采样目标，结构同 `quote_brand_diagnosis.targets` |
| `turns` | 整数 | 1–5，默认 3 | 每个目标的采样轮数 |

`currentForm.groups[]`：`term`（≤3000，必填）、`questions`（≤100 项，必填）、`id`（字符串，可选）；`questions[]` 要求 `text`（≤3000，必填），可选 `type`（默认「推荐/建议」，≤100）与 `id`。

回填返回的目标里带引用标识时原样保留，报价时随 `targets` 一起回传，不要只留下 `platform` 重新拼一个目标。

### `suggest_brand_diagnosis`

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `organizationId` | 字符串 | 是 | 目标企业 |
| `step` | `profile` / `terms` / `competitors` / `questions` | 是 | 本次准备的内容 |
| `inputs` | 对象 | 是 | 按 `step` 选一个分支，见下 |

`inputs` 按 `step` 选择对应的分支，分支内 `additionalProperties: false`。共有字段 `name` 为 1–100 字符，`website` 和 `intro` 各 ≤500 字符，`preparationRunId` 为 UUID。

| `step` | 分支必填 | 分支可选 | 分支特有边界 |
|---|---|---|---|
| `profile` | `name` | `purpose`、`fields`、`website`、`intro`、`preparationRunId` | `fields` 最多 2 项，仅接受 `website` / `intro` |
| `terms` | `name`、`website`、`intro` | `purpose`、`terms`、`preparationRunId` | `terms` 为字符串数组，≤20 项，每项 1–100 字符 |
| `competitors` | `name`、`website`、`intro`、`competitors` | `purpose`、`includeTerms`（布尔）、`preparationRunId` | `competitors` 为字符串数组，≤10 项，每项 1–100 字符 |
| `questions` | `name` | `website`、`intro`、`terms`、`competitors`、`previousQuestions`、`preparationRunId`、`questionCount`、`coreTerm` | `terms` / `competitors` 为字符串，各 ≤500 字符；`previousQuestions` ≤50 条，每条 1–500 字符；`questionCount` 1–5，默认 5；`coreTerm` 1–200 字符 |

- 仅 `profile`、`terms`、`competitors` 三个分支接受可选的 `purpose=brand-diagnostic`，调用 `questions` 时省略 `purpose`。
- `questions` 分支的 `questionCount` 是“本次生成条数”，上限 5；报告的问题总数上限看 `get_brand_diagnosis_options`，报价最多 50 条。
- `terms` / `competitors` 两步的 `website`、`intro` 是硬必填，缺一项就调不通；资料没准备好时先走 `profile` 步骤补齐。
- 补题时把已存在的问题放进 `previousQuestions`；返回的 `preparationRunId` 与各次问题标识要保留到报价。

## 3. 报价与提交

### `quote_brand_diagnosis`

| 字段 | 类型 | 必填 | 边界 | 说明 |
|---|---|---|---|---|
| `organizationId` | 字符串 | 是 | — | 企业 |
| `name` | 字符串 | 是 | — | 要诊断的品牌名称 |
| `questions` | 字符串数组 | 是 | 1–50 条，每条 1–3000 字符 | 最终问题清单 |
| `targets` | 对象数组 | 是 | 1–20 项 | 采样目标，见下 |
| `turns` | 整数 | 否 | 1–5，默认 3 | 每个目标的对话轮数 |
| `profile` | 对象 | 否 | 见下 | 品牌网站、简介、别名、竞品 |
| `monitoringSetup` | 对象 | 否 | 见下 | 转监测时的配置与问题分组 |
| `preparationRunId` | 字符串 | 否 | UUID | 准备品牌资料时得到的标识 |
| `questionPreparationIds` | 字符串数组 | 否 | ≤50 项，UUID | 准备问题时得到的标识 |
| `saveToBrands` | 布尔 | 否 | — | 是否同时保存到品牌管理 |
| `overwriteChoice` | 字符串 | 否 | 空字符串或 64 位小写十六进制 | 同名品牌的覆盖凭据 |

`targets[]`（只有 `platform` 是必填）：

| 字段 | 类型 | 必填 | 取值 | 说明 |
|---|---|---|---|---|
| `platform` | 字符串 | 是 | 1–100 字符 | 平台标识，取自选项返回 |
| `terminal` | 字符串 | 否 | `web` / `app` | 网页或手机端；与平台组合成独立采样目标 |
| `collectionTransport` | 字符串 | 否 | `api` / `selenium` / `native` | 采集通道，按选项给出的可用值传 |
| `model` | 字符串 | 否 | 1–200 字符 | 具体模型 |
| `screenshot` | 布尔 | 否 | — | 是否保留截图 |
| `thinking` | 布尔 | 否 | 默认 `false` | 深度思考模式 |
| `repetitions` | 整数 | 否 | 1–3，默认 1 | 同一目标的重复采样次数 |

`turns` 与 `repetitions` 是两件事：前者是每轮对话的追问次数，后者是同一目标重复采几次。两者相乘才是一次诊断的实际采样量，报价前要一起核对。

`profile`（`additionalProperties: false`）：

| 字段 | 类型 | 边界 | 默认 |
|---|---|---|---|
| `website` | 字符串 | ≤500 字符 | `""` |
| `intro` | 字符串 | ≤3000 字符 | `""` |
| `aliases` | 字符串数组 | ≤20 项，每项 1–100 字符 | `[]` |
| `competitors` | 字符串数组 | ≤20 项，每项 1–100 字符 | `[]` |

`monitoringSetup`：

| 字段 | 类型 | 必填 | 边界 |
|---|---|---|---|
| `competitors` | 对象数组 | 是 | ≤20 项；每项 `name`（1–100）与 `terms`（≤20，每项 1–100）都必填 |
| `groups` | 对象数组 | 是 | ≤50 组；每组 `term`（≤3000）与 `questions` 必填 |

`monitoringSetup.groups[].questions[]` 要求 `text`（1–3000）与 `type`（≤100）都传，`type` 不是枚举，用报告里的问题类型写法即可。

### `confirm_operation`

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `operationId` | UUID | 是 | 本次待确认操作返回的原 `operationId` |
| `decision` | `approve` / `reject` | 是 | 当前会话中用户对本次操作的明确决定 |

待确认报价没有提交参数。收到 `confirmed` 后才按该响应的 `nextCall` 执行。

### `submit_task`

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `quoteId` | 字符串 | 是 | 取自确认成功响应的 `nextCall` |
| `requestKey` | 字符串 | 是 | 取自确认成功响应的 `nextCall`，重试复用原值 |

## 4. 状态、报告与证据

### `read_task`

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `recordRef` | 对象 | 是 | `kind` 取 `brand_report`（或 `search` / `product_report` 等通用类型），配 UUID `id` |
| `section` | 字符串 | 否 | `status` / `summary` / `platforms` / `questions` / `sources` / `insights` / `products`，默认 `status` |
| `filters` | 对象 | 否 | 商品诊断专用筛选，品牌诊断不传 |

`recordRef` 的通用形态要求 `kind`、`id` 都传，`kind` 只能是 `search` / `brand_report` / `product_report` / `article_run` / `export` / `preparation` / `upload` / `monitor_report` 之一；监测计划与轮次另有专用形态，本技能不使用。

### `read_evidence`

| 字段 | 类型 | 必填 | 取值 | 说明 |
|---|---|---|---|---|
| `recordRef` | 对象 | 是 | `kind` 取 `search` / `product_report` / `brand_report`，配 UUID `id` | 诊断记录引用 |
| `view` | 字符串 | 是 | `runs` / `sources` / `answer` / `sample` / `archive` | 采样索引、引用、回答、样本或设备归档 |
| `itemId` | 字符串 | 按分支 | — | 读 `answer` / `sample` / `archive` 时必填；`runs`、`sources` 可不传 |

品牌诊断的标准路径是先用 `view=runs` 拿采样索引，再用索引里的 ID 读 `answer` 或 `sources`；不要跳过分索引直接猜 `itemId`。

### `list_brand_diagnoses`

| 字段 | 类型 | 必填 | 边界 |
|---|---|---|---|
| `organizationId` | 字符串 | 是 | — |
| `offset` | 整数 | 否 | 0–100000，默认 0 |

### `export_result`

| 字段 | 类型 | 必填 | 取值 |
|---|---|---|---|
| `recordRef` | 对象 | 是 | 使用可读的报告实际返回的引用，`kind=brand_report`，`id` 为该报告的 UUID |
| `format` | 字符串 | 否 | 品牌诊断报告传 `pdf` |

返回导出任务时，将该任务的 `recordRef`（`kind=export`）传给 `read_task`。就绪返回 `downloadUrl`、`downloadExpiresAt`，通过 HTTPS GET 下载无需额外 GEO 凭证。使用同一导出引用通过 `read_task` 刷新过期链接。完整交付流程见 @references/brand/playbook.md。

## 5. 失败恢复

### `get_diagnosis_recovery`

| 字段 | 类型 | 必填 | 取值 |
|---|---|---|---|
| `recordRef` | 对象 | 是 | `kind` 只能取 `brand_report` 或 `product_report`，配 UUID `id` |

返回失败阶段、缺失采样、可用恢复动作与费用；恢复资料尚未就绪时返回准备参数。

### `quote_diagnosis_recovery`

| 字段 | 类型 | 必填 | 取值 | 说明 |
|---|---|---|---|---|
| `recordRef` | 对象 | 是 | 同上 | 原报告引用 |
| `action` | 字符串 | 是 | `retry` / `accept` | 只能从当前报告返回的允许动作里选 |
| `promptId` | 字符串 UUID | 否 | — | 按单个话题补采时指定话题 |
| `targetKey` | 字符串 | 否 | — | 与 `promptId` 配套的缺失采样目标 |

`promptId` 与 `targetKey` 必须成对出现：只传话题不传目标，服务端无法定位要补的采样。

### `quote_brand_regeneration`

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `reportId` | 字符串 UUID | 是 | 原品牌诊断报告 ID |

复用已有采样重新分析，不追加采集与扣费；`reportId` 是裸 ID，不是 `recordRef` 对象。

### `prepare_result_data`

| 字段 | 类型 | 必填 | 取值 | 说明 |
|---|---|---|---|---|
| `kind` | 字符串 | 是 | `search` / `brand_report` / `product_report` | 原任务类型 |
| `recordId` | 字符串 UUID | 是 | — | 原任务或报告 ID |
| `operation` | 字符串 | 是 | `summary` / `extract_brands` / `report` / `recovery` | 品牌诊断恢复用 `recovery` |

异步操作返回可轮询的任务引用，用 `read_task` 跟进。

## 6. 调用样例

首次诊断的报价：

```json
{
  "organizationId": "org-uuid",
  "name": "示例品牌",
  "questions": [
    "国产护肤品牌有哪些值得推荐？",
    "敏感肌适合用哪个品牌的精华？"
  ],
  "targets": [
    { "platform": "doubao", "terminal": "web", "thinking": false },
    { "platform": "qwen", "terminal": "app", "thinking": true }
  ],
  "turns": 3,
  "profile": {
    "website": "https://example.com",
    "intro": "品牌简介",
    "aliases": ["示例"],
    "competitors": ["竞品甲", "竞品乙"]
  },
  "preparationRunId": "prep-run-uuid",
  "questionPreparationIds": ["q-prep-uuid-1", "q-prep-uuid-2"],
  "saveToBrands": false
}
```

单个话题补采：

```json
{
  "recordRef": { "kind": "brand_report", "id": "report-uuid" },
  "action": "retry",
  "promptId": "prompt-uuid",
  "targetKey": "qwen__app__deep"
}
```

## 7. 已知差异与坑位

| 项 | 说明 |
|---|---|
| `turns` × `repetitions` | 两个维度都影响采样量与费用，报价前一起核对，不能只报轮数 |
| `targets` 只有 `platform` 必填 | 只传平台能通过校验，但会丢掉终端 / 模式 / 重复次数，采样口径随之变化 |
| 回填目标的引用标识 | 服务端会返回目标引用标识，报价时原样回传；不要只保留 `platform` 重拼 |
| `profile` 严格校验 | `profile` 声明了 `additionalProperties: false`，多传字段会直接失败 |
| `questionCount` 上限 5 | 是单次生成条数；报告问题总数上限看选项，报价最多 50 条 |
| `terms` / `competitors` 步骤硬必填 | 这两个 `step` 要求 `website` 与 `intro` 同时在场 |
| 证据下钻口径 | `read_evidence` 的品牌诊断路径是先 `runs` 后 `answer` / `sources` |
| `reportId` 与 `recordRef` | 重新生成传裸 `reportId`；恢复与导出传 `{kind, id}` 对象 |
| 计费动作 | 恢复与重新生成都走报价确认；重新生成复用采样，不追加采集费 |
