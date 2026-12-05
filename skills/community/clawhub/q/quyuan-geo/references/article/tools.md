# 工具参数与结果速查

依据趣猿 GEO 生产连接器 1.0.0。调用时以当前连接公开的工具定义和业务返回为准。

### get_my_profile · 查看连接身份

查看 OAuth 本人的显示名、账号和授权应用，或查看企业 Key 的连接名称与所属企业。

**返回与续办** 读取操作的实际返回值；后续编辑沿用返回的记录标识及最新版本。

### list_organizations · 列出可用企业

返回连接可选择的企业。用户连接包含当前成员角色，企业 Key 只返回所属企业。

**返回与续办** 取返回列表中的目标记录和标识；若响应提供下一页位置，可用于续查。

### get_organization · 查看企业基本信息

读取目标企业的名称和标识，OAuth 连接同时返回本人当前角色及网页权限。

**返回与续办** 企业详情。

| 参数 | 类型或取值 | 必填 | 含义 |
|---|---|---|---|
| `organizationId` | 字符串 | 是 | 目标企业 ID。 |

### list_brands · 列出业务品牌

列出当前连接在指定企业可访问的业务品牌，返回的 id 用于查看品牌配置和管理竞品。回答“有哪些品牌”这类总览问题时，同时调用同一企业的 list_brand_knowledge，将业务品牌 id 与档案 brandId 对照，分别报告业务品牌数和档案数，并列出尚未关联业务品牌的档案。

**返回与续办** 取返回列表中的目标记录和标识；若响应提供下一页位置，可用于续查。

| 参数 | 类型或取值 | 必填 | 含义 |
|---|---|---|---|
| `organizationId` | 字符串 | 是 | 目标企业 ID，来自 list_organizations。 |

### read_task · 查询任务状态与结果

查询实时搜索、品牌或商品诊断、监测计划与轮次、监测报告、文章生成、上传解析、导出或资料准备的进度和结果。直接传上一步返回的 recordRef；实时搜索结果包含可供 read_evidence 使用的样本 ID。

**返回与续办** 当前状态、可见结果或后续调用。

| 参数 | 类型或取值 | 必填 | 含义 |
|---|---|---|---|
| `recordRef` | 对象 | 是 | 列表或提交时返回的记录引用。 |
| `filters` | 对象 | 否 | 商品诊断按当前商品、关键词、来源、平台、终端筛选。 |
| `section` | status / summary / platforms / questions / sources / insights / products | 否 | 所需报告章节，默认读取状态。 |

### submit_task · 提交已确认的业务任务

使用原连接提交已确认的搜索、诊断、监测或文章生成报价，返回任务或计划的记录引用。参数取自确认成功响应的 nextCall，重试复用原 requestKey。

**返回与续办** 读取本次提交对应的任务引用或发布记录及其状态。

| 参数 | 类型或取值 | 必填 | 含义 |
|---|---|---|---|
| `quoteId` | 字符串 | 是 | GEO 返回的报价 ID。 |
| `requestKey` | 字符串 | 是 | 本次提交的幂等键。 |

### export_result · 导出指定结果

为可见报告、搜索或文章生成限时直下载链接。用户可点击下载，或在用户要求文件时由支持附件的 Agent 下载并返回。耗时导出用 read_task 等待。

**返回与续办** 就绪时返回完整 downloadUrl 和 downloadExpiresAt。用 HTTPS GET 直接下载，无需另带凭证。准备中时返回导出任务引用。

| 参数 | 类型或取值 | 必填 | 含义 |
|---|---|---|---|
| `recordRef` | 对象 | 是 | 要导出的记录引用。 |
| `format` | pdf / csv / json / docx / md | 否 | 文章支持 docx/md，搜索支持 json，商品支持 csv，品牌报告支持 pdf，监测支持 pdf/csv。 |

### list_brand_knowledge · 列出品牌知识档案

列出当前连接在指定企业可访问的品牌知识档案。knowledgeId 用于查看档案、配置发文风格和上传资料。回答品牌总览问题时，同时调用同一企业的 list_brands，用档案 brandId 匹配业务品牌 id。brandId 为空表示档案尚未关联业务品牌，单独列出。

**返回与续办** 取返回列表中的目标记录和标识；若响应提供下一页位置，可用于续查。

| 参数 | 类型或取值 | 必填 | 含义 |
|---|---|---|---|
| `organizationId` | 字符串 | 是 | 目标企业 ID。 |

### get_brand_knowledge · 读取品牌知识档案

获取指定知识品牌的简介、核心词、问题分组、资料引用、状态和版本。

**返回与续办** 知识档案、问题分组和版本。

| 参数 | 类型或取值 | 必填 | 含义 |
|---|---|---|---|
| `organizationId` | 字符串 | 是 | 目标企业 ID。 |
| `knowledgeId` | 字符串 | 是 | 知识档案 ID，取 list_brand_knowledge 返回的 knowledgeId。 |

### list_brand_styles · 读取品牌发文风格

查看品牌可用的发文风格、操作权限和资料版本。

**返回与续办** 取返回列表中的目标记录和标识；若响应提供下一页位置，可用于续查。

| 参数 | 类型或取值 | 必填 | 含义 |
|---|---|---|---|
| `organizationId` | 字符串 | 是 | 目标企业 ID。 |
| `knowledgeId` | 字符串 | 是 | 知识档案 ID，取 list_brand_knowledge 返回的 knowledgeId。 |

### get_article_options · 读取文章创作选项

查看企业启用的创作平台、生成能力、素材限制及指定品牌的选题。

**返回与续办** 企业可用的创作选项和品牌相关信息。

| 参数 | 类型或取值 | 必填 | 含义 |
|---|---|---|---|
| `organizationId` | 字符串 | 是 | 目标企业 ID。 |
| `brandId` | 字符串 | 否 | 目标品牌 ID。 |

### create_article_session · 新建文章创作会话

新建空白或图文会话、沿用旧会话配置，或从一篇文章开始润色。返回可编辑的会话 ID 和版本。

**返回与续办** 返回字段包括 `sessionId`、`revision`。

| 参数 | 类型或取值 | 必填 | 含义 |
|---|---|---|---|
| `organizationId` | 字符串 | 是 | 目标企业 ID。 |
| `brandId` | 字符串 | 否 | 目标品牌 ID。 |
| `sourceArticleId` | 字符串 | 否 | 从此文章开始润色。 |
| `continueSessionId` | 字符串 | 否 | 复制此会话的配置。 |
| `creationMode` | illustrated | 否 | 图文创作模式。 |

### get_article_prefill · 预览文章创作配置变更

按会话当前表单和所选品牌计算回填差异，返回版本、字段补丁、待清空字段和失效风格，供后续保存会话时使用。

**返回与续办** patch、clearFields、revision 及换品牌后失效的风格。

| 参数 | 类型或取值 | 必填 | 含义 |
|---|---|---|---|
| `sessionId` | 字符串 | 是 | 创作会话 ID。 |
| `brandId` | 字符串 | 是 | 业务品牌或知识档案 ID。 |
| `currentForm` | 对象 | 否 | 当前尚未保存的编辑内容。 |

### get_article_session · 读取创作会话

读取本次创作的配置、版本、生成批次状态和候选稿标识，供继续编辑或选稿。

**返回与续办** 会话配置、当前版本与生成状态。

| 参数 | 类型或取值 | 必填 | 含义 |
|---|---|---|---|
| `sessionId` | 字符串 | 是 | 创作会话 ID。 |

### update_article_session · 保存文章创作会话配置

按当前 revision 保存实际改动的字段。数组传入后替换整项，省略的字段保持现值。添加参考图时，imageIds 填应保留的所有已就绪素材 ID。

**返回与续办** 保存成功后用最新 revision 报价。input_required 按所列字段补资料；configuration_conflict 按原因调整配置；revision_conflict 先重读会话再应用原改动。

| 参数 | 类型或取值 | 必填 | 含义 |
|---|---|---|---|
| `sessionId` | 字符串 | 是 | 创作会话 ID。 |
| `revision` | 整数 | 是 | 最近读取的版本。 |
| `patch` | 对象 | 二选一 | 仅传实际改动的字段。 |
| `config` | 对象 | 二选一 | 已有调用返回的完整表单，可用于原样采用回填。 |

### suggest_article · 生成文章选题或核心词

按当前会话生成选题并保存，或根据品牌和关键词建议核心词供编辑。只补缺失选题时保留已填的问题。

**返回与续办** 生成的问题和更新过的版本，或可编辑的核心词建议。

| 参数 | 类型或取值 | 必填 | 含义 |
|---|---|---|---|
| `sessionId` | 字符串 | 是 | 创作会话 ID。 |
| `revision` | 整数 | 是 | 最近读取的版本。 |
| `kind` | questions / core_terms | 是 | 生成选题或核心词。 |
| `onlyMissingFields` | 布尔 | 否 | 只生成尚缺的选题。 |
| `brand` | 对象 | 否 | 覆盖本次建议使用的品牌。 |
| `keywords` | 字符串数组 | 否 | 本次建议使用的关键词。 |

### list_article_questions · 查找文章选题

按品牌查找可用于文章创作的已有问题，保留诊断和监测问题的来源标识。

**返回与续办** 取返回列表中的目标记录和标识；若响应提供下一页位置，可用于续查。

| 参数 | 类型或取值 | 必填 | 含义 |
|---|---|---|---|
| `organizationId` | 字符串 | 是 | 目标企业 ID。 |
| `brandId` | 字符串 | 是 | 选题品牌 ID。 |
| `query` | 字符串 | 否 | 问题筛选词。 |
| `offset` | 整数 | 否 | 分页偏移量。 |

### list_article_assets · 查找创作素材

按文件名、图片或参考资料用途和可选品牌范围，分页读取可用素材。

**返回与续办** 取返回列表中的目标记录和标识；若响应提供下一页位置，可用于续查。

| 参数 | 类型或取值 | 必填 | 含义 |
|---|---|---|---|
| `organizationId` | 字符串 | 是 | 目标企业 ID。 |
| `search` | 字符串 | 否 | 文件名关键词。 |
| `offset` | 整数 | 否 | 分页偏移量。 |
| `purpose` | all / reference / image | 否 | 素材用途。 |
| `brandScope` | 对象 | 否 | 限定知识品牌和额外素材。 |

### get_article_asset · 查看创作素材

读取指定素材的解析状态、大小、用途及可用文本预览。

**返回与续办** 素材用途、解析状态与可见预览。

| 参数 | 类型或取值 | 必填 | 含义 |
|---|---|---|---|
| `assetId` | 字符串 | 是 | 上传或素材列表返回的 ID。 |

### upload_article_asset · 申请文章素材上传入口

为一张配图或一份参考文档申请短时上传入口。完成后可用 read_task 查询素材及解析状态。

**返回与续办** 直传使用工具返回的 uploadUrl、uploadHeaders 和 field，以 multipart/form-data 发送原图；网页模式将 uploadPageUrl 给用户。随后用 recordRef 查询可引用的 assetId。

| 参数 | 类型或取值 | 必填 | 含义 |
|---|---|---|---|
| `organizationId` | 字符串 | 是 | 目标企业 ID。 |
| `requestKey` | 字符串 | 是 | 本次文件上传的幂等键。 |
| `mode` | browser / direct | 否 | OAuth 客户端能发送聊天图片时优先 direct；文档或无法直传时使用 browser。 |
| `purpose` | image / reference | 是 | 图片或参考文档。 |
| `brandId` | 字符串 | 否 | 关联品牌图片时，填 list_brand_knowledge 返回的 knowledgeId。 |
| `usage` | illustrated_reference | 否 | 智能图文参考图的专用限制。 |

### quote_article_generation · 核算文章生成费用

按当前会话及版本核算文章、配图或润色费用。确认此次报价后用 submit_task 提交。

**返回与续办** 读取本次报价或阻止提交的原因；待确认报价不含提交参数。服务端返回 confirmed 后，按该响应的 nextCall 提交。

| 参数 | 类型或取值 | 必填 | 含义 |
|---|---|---|---|
| `sessionId` | 字符串 | 是 | 创作会话 ID。 |
| `revision` | 整数 | 是 | 最近读取的会话版本。 |
| `kind` | article / image / polish | 是 | 文章、配图或润色。 |
| `options` | 对象 | 否 | 润色时提供原稿、版本、选区和要求。 |

### list_article_run_drafts · 找回生成批次的稿件

区分本次创作会话内的候选稿、未完成稿件和已保存到文章库的文章。

**返回与续办** 按各稿件的 statusLabel 说明状态。从 candidates 选择稿件，sessionArticles 包含已保存文章和当前审核状态。

| 参数 | 类型或取值 | 必填 | 含义 |
|---|---|---|---|
| `sessionId` | 字符串 | 是 | 创作会话 ID。 |
| `runId` | 字符串 | 是 | 文章生成批次 ID。 |

### get_article_candidate · 读取一篇候选稿

预览创作会话中的一篇候选稿。优先读取已编辑的标题和正文。

**返回与续办** 返回候选稿状态和 saveArguments。用户选定后可保存到文章库并送审。

| 参数 | 类型或取值 | 必填 | 含义 |
|---|---|---|---|
| `sessionId` | 字符串 | 是 | 创作会话 ID。 |
| `candidateId` | 字符串 | 是 | 会话内的候选稿 ID。 |

### edit_article_candidate · 修改候选稿

修改候选稿的标题或正文，同时核对候选稿和创作会话版本。

**返回与续办** 读取操作的实际返回值；后续编辑沿用返回的记录标识及最新版本。

| 参数 | 类型或取值 | 必填 | 含义 |
|---|---|---|---|
| `sessionId` | 字符串 | 是 | 创作会话 ID。 |
| `candidateId` | 字符串 | 是 | 候选稿 ID。 |
| `revision` | 整数 | 是 | 最近读取的版本。 |
| `sessionRevision` | 整数 | 是 | 最近读取的版本。 |
| `patch` | 对象 | 是 | 要修改的标题或正文。 |

### save_article_drafts · 将所选稿件保存到文章库

将选中的候选稿和最终正文保存到文章库，并自动送审。

**返回与续办** 按每篇文章返回的 statusLabel 和 reviewStatus 说明当前状态。articleId 可用于 get_article。若返回 revision_conflict，按 nextCall 或 nextCalls 重读原候选稿，用最新 saveArguments 只重试保存，无需重新生成。

| 参数 | 类型或取值 | 必填 | 含义 |
|---|---|---|---|
| `sessionId` | 字符串 | 是 | 创作会话 ID。 |
| `revision` | 整数 | 是 | 最近读取的版本。 |
| `drafts` | 对象数组 | 是 | 选中的候选稿及最终标题和正文。 |

### create_manual_article · 手工录入文章

将用户提供的标题和正文保存到文章库并自动送审。

**返回与续办** 返回 articleId、revision、reviewStatus 和 statusLabel。用 statusLabel 说明当前状态。

| 参数 | 类型或取值 | 必填 | 含义 |
|---|---|---|---|
| `organizationId` | 字符串 | 是 | 目标企业 ID。 |
| `brandId` | 字符串 或 空值 | 是 | 关联品牌 ID；网页允许无品牌时可为空。 |
| `brandName` | 字符串 | 是 | 品牌显示名称。 |
| `title` | 字符串 | 是 | 最终标题。 |
| `body` | 字符串 | 是 | 文章正文。 |
| `requestKey` | 字符串 | 否 | 重试使用同一请求键。 |

### get_article · 查看已保存文章

读取文章库中的标题、正文、版本和当前审核状态。

**返回与续办** 用 statusLabel 说明当前状态。修改前使用返回的 revision。

| 参数 | 类型或取值 | 必填 | 含义 |
|---|---|---|---|
| `articleId` | 字符串 | 是 | 文章库中的文章 ID。 |

### update_article · 修改已保存文章

按当前版本修改文章库中的标题或正文，沿用网页内容检查和送审流程。

**返回与续办** 读取操作的实际返回值；后续编辑沿用返回的记录标识及最新版本。

| 参数 | 类型或取值 | 必填 | 含义 |
|---|---|---|---|
| `articleId` | 字符串 | 是 | 文章库中的文章 ID。 |
| `revision` | 整数 | 是 | 最近读取的版本。 |
| `patch` | 对象 | 是 | 要更新的标题或正文。 |

### list_article_sessions · 找回文章创作会话

列出当前用户可见、有生成或入库记录、尚在编辑且未过期的会话。

**返回与续办** 取返回列表中的目标记录和标识；若响应提供下一页位置，可用于续查。

| 参数 | 类型或取值 | 必填 | 含义 |
|---|---|---|---|
| `organizationId` | 字符串 | 是 | 目标企业 ID。 |

### list_articles · 查找文章库稿件

按阶段、审核状态、品牌、平台、来源或创建者分页检索文章及可执行操作。

**返回与续办** 取返回列表中的目标记录和标识；若响应提供下一页位置，可用于续查。

| 参数 | 类型或取值 | 必填 | 含义 |
|---|---|---|---|
| `organizationId` | 字符串 | 是 | 目标企业 ID。 |
| `search` | 字符串 | 否 | 文章标题关键词。 |
| `offset` | 整数 | 否 | 分页偏移量。 |
| `stage` | all / draft / ready | 否 | 文章阶段。 |
| `reviewStatus` | all / pending / approved / rejected / cancelled | 否 | 审核状态。 |
| `pageSize` | 5 或 10 或 20 | 否 | 每页稿件数量。 |
| `brandSearch` | 字符串 | 否 | 品牌名，可使用逗号分隔。 |
| `platform` | 字符串 | 否 | 发文平台。 |
| `source` | all / manual / ai / diagnostic / monitoring | 否 | 文章来源。 |
| `creator` | all / me | 否 | 全部或本人创建。 |

### get_publication_options · 查看发布渠道选项

overview 列出可见渠道及授权要求，渠道名称见 label。选择第三方媒体时，用 media 和该渠道的 catalogFilters 查询媒体和目录价。选择自有媒体账号时，先授权账号，再按目标平台用 wechat（公众号）或 douyin（抖音）和 articleId 查询账号及可用图片。

**返回与续办** 指定渠道可选的媒体、账号或素材信息。

| 参数 | 类型或取值 | 必填 | 含义 |
|---|---|---|---|
| `organizationId` | 字符串 | 是 | 目标企业 ID。 |
| `channel` | overview / media / wechat / douyin | 否 | overview 查看总览；media 查第三方媒体；wechat 和 douyin 查对应平台的自有账号。 |
| `articleId` | 字符串 | 否 | 仅查询自有账号（wechat、douyin）时必填的文章 ID。 |
| `filters` | 对象 | 否 | 查第三方媒体时，沿用总览所选渠道的 catalogFilters，可追加搜索和分页条件。 |

### quote_article_publication · 核算文章发布费用与审核要求

按文章版本和目标渠道核算发布费用。展示文章、媒体或账号、发布时间和费用，在当前会话确认后按 nextCall 提交。

**返回与续办** 读取本次报价或阻止提交的原因；待确认报价不含提交参数。服务端返回 confirmed 后，按该响应的 nextCall 提交。

| 参数 | 类型或取值 | 必填 | 含义 |
|---|---|---|---|
| `organizationId` | 字符串 | 是 | 发布所属企业。 |
| `channel` | media / wechat / douyin | 是 | 沿用所选发布渠道：第三方媒体用 media，自有公众号用 wechat，自有抖音账号用 douyin。 |
| `payload` | 对象 | 是 | 第三方媒体报价将 get_article 返回的 publicationArticle 放入 articles，传所选媒体 ID 和目录返回的 channelCode。自有媒体使用已授权账号、文章版本和所选图片。 |

### publish_article · 提交已确认的文章发布

提交已在当前会话确认的发布报价。重试复用原请求键，返回发布记录与状态。

**返回与续办** 读取本次提交对应的任务引用或发布记录及其状态。

| 参数 | 类型或取值 | 必填 | 含义 |
|---|---|---|---|
| `quoteId` | 字符串 | 是 | 已确认的发布报价 ID。 |
| `requestKey` | 字符串 | 是 | 本次提交的幂等键。 |

### publication_records · 查询发布记录

按来源、状态、品牌、日期和关键词检索可见发布记录，返回总数和可执行操作。

**返回与续办** 取返回列表中的目标记录和标识；若响应提供下一页位置，可用于续查。

| 参数 | 类型或取值 | 必填 | 含义 |
|---|---|---|---|
| `organizationId` | 字符串 | 是 | 目标企业 ID。 |
| `channel` | all / media / wechat / douyin | 否 | 发布记录来源。 |
| `filters` | 对象 | 否 | 筛选条件、分页偏移和每页数量。 |

### refresh_publication_status · 刷新媒体发布状态

查询并更新进行中的发布记录，返回最新发布状态。

**返回与续办** 读取操作的实际返回值；后续编辑沿用返回的记录标识及最新版本。

| 参数 | 类型或取值 | 必填 | 含义 |
|---|---|---|---|
| `recordId` | 字符串 | 是 | 发布记录 ID。 |

### resume_publication · 继续审核通过的发布

在当前会话确认后，按原渠道、审核结果和费用继续提交发布。先传 phase=preview，展示摘要并请用户在当前会话确认。

**返回与续办** 预览阶段读取摘要。收到用户明确确认后，按确认响应的 nextCall 执行。

| 参数 | 类型或取值 | 必填 | 含义 |
|---|---|---|---|
| `recordId` | 字符串 | 按分支 | 发布记录 ID。 |
| `phase` | preview / execute | 按分支 | preview 请求确认；execute 提交已确认操作。 |
| `operationId` | 字符串 | 按分支 | 执行时提供的确认记录 ID。 |
| `requestKey` | 字符串 | 按分支 | 执行幂等键，重试须保持一致。 |

各分支的必填字段为 recordId、phase 或 phase、operationId、requestKey。

### export_publication_records · 导出发布记录

导出所选记录或范围内可见的发布记录，每次最多 5000 条，返回 CSV 的限时直下载链接。

**返回与续办** CSV 的 downloadUrl 和 downloadExpiresAt，可直接点击下载。

| 参数 | 类型或取值 | 必填 | 含义 |
|---|---|---|---|
| `organizationId` | 字符串 | 是 | 目标企业 ID。 |
| `filters` | 对象 | 否 | 导出范围，省略时使用全部可见记录。 |
| `ids` | 字符串数组 | 否 | 勾选的记录 ID。 |

### confirm_operation · 记录用户的会话确认

展示该笔操作摘要，有 `AskUserQuestion` 就请用户选择确认或取消，否则在当前会话用文字询问。收到用户明确决定后调用，收到 `confirmed` 才按该响应的 `nextCall` 执行。

| 参数 | 类型或取值 | 必填 | 含义 |
|---|---|---|---|
| operationId | UUID | 是 | 报价返回的 operationId |
| decision | approve / reject | 是 | 确认或取消该笔操作 |

**返回与续办** confirmed 后使用该响应的 nextCall，rejected 后停止。操作不可确认、过期或参数变动时，不提交旧报价。

### prepare_user_input · 检查需要向用户补问的信息

检查下一步的公开工具参数，保留已知值。返回需要补齐或选择的字段以及续办信息。

| 参数 | 含义 |
|---|---|
| `toolName` | 要调用的已授权工具。 |
| `arguments` | 已收集的公开参数。 |
| `fields` | 可选。需用户明确的参数路径和前序工具提供的选项。每个选项包含 `label` 和 `value`。 |

**返回与续办** `input_required` 时，有 `AskUserQuestion` 就用它询问待补字段，否则在当前会话用文字问。按 `fields[].path` 将答案写入 `resume.arguments` 或原参数，继续调用 `resume.tool`。用户取消时停止。收到 `input_ready` 时按 `nextCall` 继续。
