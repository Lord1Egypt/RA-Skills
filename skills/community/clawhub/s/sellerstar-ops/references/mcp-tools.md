# 塞星 SellerStar MCP 实时工具目录快照

核对日期：2026-12-04 · 工具数量：25 · 远程地址：`https://portal.safesellai.com/mcp`
实际使用请以连接后的实时 `tools/list` 为准，权限、店铺范围与费用按当前塞星网页账号口径执行。

## `sellerstar_get_skill_guide`

免费（0 积分）读取塞星 SellerStar 智能体配套 Skill 操作规范。专为豆包、托管 WorkBuddy 等未安装本地 Skill 文件的客户端设计，一键载入最新自定义选项向导、双模板流程、9 大异常自救指南与全站接口规范。

| 字段 | 必填 | 类型 | 说明 |
|---|---|---|---|
| `topic` | 否 | string | 默认 sop 全流程精简版，也可指定专项主题或 all |

完整 JSON Schema 见 [mcp-tools.json](mcp-tools.json)。

## `sellerstar_whoami`

查询当前登录身份、租户角色（owner/admin/operations/procurement/viewer）、鉴权方式（Portal API Key / JWT 及是否只读）、可见店铺列表及授权状态、积分与品牌扫描余额。

| 字段 | 必填 | 类型 | 说明 |
|---|---|---|---|
| *(无参数)* | - | - | - |

完整 JSON Schema 见 [mcp-tools.json](mcp-tools.json)。

## `sellerstar_get_listing_options`

一次性发现塞星 AI 铺货全部可自定义选项：当前可见店铺（含站点与授权状态）、已有模板列表（含默认模板）、可用 AI 文本模型、AI 生图档位与积分单价、默认品牌预设、余额以及完整字段选项 Schema。建任务或改计划前优先调用。

| 字段 | 必填 | 类型 | 说明 |
|---|---|---|---|
| *(无参数)* | - | - | - |

完整 JSON Schema 见 [mcp-tools.json](mcp-tools.json)。

## `sellerstar_list_stores`

列出当前成员权限范围内可见的店铺（严格遵循 store-scope 隔离），返回平台类型（Walmart/Ozon/AliExpress/eBay）、授权状态、连接与 auth_pause 状态。

| 字段 | 必填 | 类型 | 说明 |
|---|---|---|---|
| *(无参数)* | - | - | - |

完整 JSON Schema 见 [mcp-tools.json](mcp-tools.json)。

## `sellerstar_store_health`

管理员工具：测试指定店铺连接（action='test'）或发起 AliExpress US / eBay US 店铺 OAuth 重新授权链接（action='aliexpress_authorize' | 'ebay_authorize'）。

| 字段 | 必填 | 类型 | 说明 |
|---|---|---|---|
| `storeId` | 是 | string | 目标店铺 ID |
| `action` | 是 | string | 操作类型：test 测试连通；aliexpress_authorize / ebay_authorize 获取 OAuth 授权链接 |

完整 JSON Schema 见 [mcp-tools.json](mcp-tools.json)。

## `sellerstar_list_templates`

查看塞星双模板体系：plan（AI 铺货规则模板 /api/ai/plan-templates，含默认标记与人类可读摘要）与 sop（SOP 店铺档案模板 /api/templates）。

| 字段 | 必填 | 类型 | 说明 |
|---|---|---|---|
| `kind` | 否 | string | 模板类别：all（默认返回两套）、plan（AI 铺货规则）、sop（SOP 档案） |

完整 JSON Schema 见 [mcp-tools.json](mcp-tools.json)。

## `sellerstar_manage_template`

管理铺货规则模板（plan）或 SOP 模板（sop）：创建、更新、设为默认、清除默认、从已有任务保存为新模板（save_from_job）或删除（删除需 confirm:true，删除 SOP 模板需 admin）。

| 字段 | 必填 | 类型 | 说明 |
|---|---|---|---|
| `kind` | 否 | string |  |
| `action` | 是 | string |  |
| `templateId` | 否 | string | update / delete / set_default 时必填 |
| `name` | 否 | string | 模板名称（1–40 字符） |
| `plan` | 否 | object | plan 模板的规则对象（支持 markupPercent） |
| `profileData` | 否 | object | sop 模板的 profile_data 对象 |
| `jobId` | 否 | string | save_from_job 时的来源任务 ID |
| `isDefault` | 否 | boolean | 是否设为默认模板（仅 plan） |
| `replace` | 否 | boolean | update plan 模板时是否整包替换而非合并 |
| `confirm` | 否 | boolean | delete / clear_default 时必须传 true |

完整 JSON Schema 见 [mcp-tools.json](mcp-tools.json)。

## `sellerstar_list_collection`

分页查询租户采集箱商品，支持生命周期 tab、关键词 q、卖家国家 seller_cc、物流方式 fulfill 筛选。

| 字段 | 必填 | 类型 | 说明 |
|---|---|---|---|
| `page` | 否 | integer |  |
| `pageSize` | 否 | integer |  |
| `tab` | 否 | string | 生命周期标签（如 all / new / in_job / staged / published / archived） |
| `q` | 否 | string | 标题/链接/ASIN 关键词 |
| `sellerCc` | 否 | string | 卖家国别筛选 |
| `fulfill` | 否 | string | 物流方式筛选 |

完整 JSON Schema 见 [mcp-tools.json](mcp-tools.json)。

## `sellerstar_add_collection`

将商品链接或结构化商品记录加入租户采集箱（需要 operations 及以上角色）。

| 字段 | 必填 | 类型 | 说明 |
|---|---|---|---|
| `url` | 否 | string | 公开 HTTPS 商品链接 |
| `product` | 否 | object | 直接入库的商品结构（含 title/price/images 等） |

完整 JSON Schema 见 [mcp-tools.json](mcp-tools.json)。

## `sellerstar_create_job`

创建 AI 铺货任务（1–100 件商品，来源支持 collectionIds / urls / products）。支持按 templateId 或 templateName 套用模板并用 planOverrides 局部覆盖；支持 dryRun:true 预演规则与费用。若规则缺项将自动返回 NEEDS_USER_CHOICE 选项卡片，绝不静默扣费。

| 字段 | 必填 | 类型 | 说明 |
|---|---|---|---|
| `title` | 否 | string | 任务标题（可选） |
| `collectionIds` | 否 | array | 采集箱商品 ID 列表 |
| `urls` | 否 | array | 商品 HTTPS 链接列表 |
| `products` | 否 | array | 直接传入的商品对象数组（每项需含 title） |
| `templateId` | 否 | string | 套用的铺货规则模板 ID |
| `templateName` | 否 | string | 套用的铺货规则模板名称（支持精确/唯一模糊匹配） |
| `useDefaultTemplate` | 否 | boolean | 未显式指定模板时，是否自动继承租户默认模板 |
| `planOverrides` | 否 | object | 本次临时覆盖的计划字段（不修改原模板；支持 markupPercent 与 confirmImageCredits） |
| `dryRun` | 否 | boolean | true 时仅预演合并后的规则、缺失项与预估费用，不实际建任务 |

完整 JSON Schema 见 [mcp-tools.json](mcp-tools.json)。

## `sellerstar_get_job`

查看 AI 铺货任务详情、当前规则与 planVersion、分页商品状态，并自动输出结构化未决选项（NEEDS_USER_CHOICE）及逐件异常阻断与安全修复建议。

| 字段 | 必填 | 类型 | 说明 |
|---|---|---|---|
| `jobId` | 是 | string | 铺货任务 ID |
| `page` | 否 | integer |  |
| `limit` | 否 | integer |  |

完整 JSON Schema 见 [mcp-tools.json](mcp-tools.json)。

## `sellerstar_update_plan`

更新任务执行计划：可套用模板（templateId/templateName）和/或局部修改选项（plan），支持 expectedPlanVersion 乐观锁防并发覆盖与 dryRun:true 差异+费用预演。

| 字段 | 必填 | 类型 | 说明 |
|---|---|---|---|
| `jobId` | 是 | string | 任务 ID |
| `templateId` | 否 | string | 可选：先套用指定模板 ID |
| `templateName` | 否 | string | 可选：先套用指定模板名称 |
| `plan` | 否 | object | 要合并修改的计划选项（支持 markupPercent、confirmImageCredits 等） |
| `expectedPlanVersion` | 否 | integer | 可选乐观锁版本号，防与网页端并发覆盖 |
| `dryRun` | 否 | boolean | true 时仅返回变更 diff、费用预估和剩余缺项，不落库 |

完整 JSON Schema 见 [mcp-tools.json](mcp-tools.json)。

## `sellerstar_start_or_pause_job`

启动（action='start'）或暂停（action='pause'）AI 铺货任务。启动前自动检查计划完整性与费用；若计划缺项返回 NEEDS_USER_CHOICE；若 destination='publish' 必须显式传 confirmPublish:true。

| 字段 | 必填 | 类型 | 说明 |
|---|---|---|---|
| `jobId` | 是 | string |  |
| `action` | 是 | string |  |
| `confirmPublish` | 否 | boolean | 仅当 destination='publish' 且用户明确确认自动发布时传 true |
| `dryRun` | 否 | boolean | true 时仅做启动前预检与费用估算，不实际启动 |

完整 JSON Schema 见 [mcp-tools.json](mcp-tools.json)。

## `sellerstar_resolve_job_item`

处理任务中的单品/批级异常：设置类目（set_category）、智能解析类目（resolve_category）、修改售价/库存/SKU/换图（edit_item）、刷新货源库存（refresh_inventory）、移除缺货商品（remove_out_of_stock）、展开变体（expand_variants）、忽略图文冲突（vision_dismiss）、核对平台 Feed（reconcile / platform_check）、继续（continue）或重试（retry，pending_step='publish' 时自动禁止）。

| 字段 | 必填 | 类型 | 说明 |
|---|---|---|---|
| `jobId` | 是 | string |  |
| `itemId` | 否 | string | 单品操作时必填（remove_out_of_stock / batch refresh_inventory 可省略） |
| `action` | 是 | string |  |
| `productType` | 否 | string | set_category 时的 Walmart 类目名 |
| `confirmManual` | 否 | boolean |  |
| `expectedPlanVersion` | 否 | integer |  |
| `message` | 否 | string | resolve_category 时的补充说明 |
| `product` | 否 | object | edit_item 时更新的商品字段（price / stock / sku / title / replacement_images 等） |
| `confirmNoSubmission` | 否 | boolean | reconcile 未查到回执且人工已在沃尔玛后台确认未提交时才传 true |
| `confirm` | 否 | boolean | remove_out_of_stock / delete_item 时须传 true |

完整 JSON Schema 见 [mcp-tools.json](mcp-tools.json)。

## `sellerstar_list_staging`

分页列出上架暂存区商品，可按 storeId 或关键词 q 过滤，展示审核状态、品牌检测状态与待修复提示。

| 字段 | 必填 | 类型 | 说明 |
|---|---|---|---|
| `storeId` | 否 | string |  |
| `q` | 否 | string |  |
| `page` | 否 | integer |  |
| `limit` | 否 | integer |  |

完整 JSON Schema 见 [mcp-tools.json](mcp-tools.json)。

## `sellerstar_inspect_staging`

深度检查单件暂存区商品详情，包含属性完整度、PR #119 Label Image 与内容闸口检查、品牌扫描状态与审核版本（version）。

| 字段 | 必填 | 类型 | 说明 |
|---|---|---|---|
| `stagingId` | 是 | string | 暂存商品 ID |

完整 JSON Schema 见 [mcp-tools.json](mcp-tools.json)。

## `sellerstar_fix_staging`

修复或审核暂存区商品：ai_fix（AI 自动修补失败/缺项属性）、edit（修改商品字段或替换合规 Label Image）、trademark_scan（执行品牌侵权扫描）、review（人工核对后提交审核决定，须显式传 confirmManualReview:true 与 version）、recover_from_upload（从失败上传快照恢复到暂存区）。

| 字段 | 必填 | 类型 | 说明 |
|---|---|---|---|
| `action` | 是 | string |  |
| `stagingId` | 否 | string | 除 recover_from_upload 外必填 |
| `product` | 否 | object | edit 时要更新的商品字段 |
| `decision` | 否 | string |  |
| `version` | 否 | string | review 时对应的资料版本 hash（来自 sellerstar_inspect_staging） |
| `checks` | 否 | object | review 核对项 |
| `note` | 否 | string |  |
| `confirmManualReview` | 否 | boolean | review 时须用户人工核对后显式传 true |
| `sku` | 否 | string | recover_from_upload 时必填 |
| `storeId` | 否 | string | recover_from_upload 时必填 |

完整 JSON Schema 见 [mcp-tools.json](mcp-tools.json)。

## `sellerstar_submit_staging`

将 1–50 件同店铺暂存商品提交上架至平台。强制经过店铺授权闸门、Listing Gate、PR #119 Label Image 闸口与 Submission Guard；支持 dryRun:true 预检，正式提交必须显式传 confirm:true（加拿大风险确认禁止 MCP 代签）。

| 字段 | 必填 | 类型 | 说明 |
|---|---|---|---|
| `itemIds` | 是 | array |  |
| `confirm` | 否 | boolean | 正式提交必须为 true |
| `dryRun` | 否 | boolean | true 时仅检查所选商品状态与店铺授权，不实际提交 |
| `reviewConfirmation` | 否 | object | 人工核对确认载荷（如需要） |
| `riskConfirm` | 否 | object | 品牌风险人工确认载荷（仅当用户本人确认后传入） |

完整 JSON Schema 见 [mcp-tools.json](mcp-tools.json)。

## `sellerstar_list_feeds`

查询平台 Feed 提交记录列表，或传入 feedId 查看逐 SKU 成功/失败回执明细并按错误原因归类。

| 字段 | 必填 | 类型 | 说明 |
|---|---|---|---|
| `feedId` | 否 | string | 可选：查询单个 Feed 的逐 SKU 明细 |
| `storeId` | 否 | string | 可选：按店铺 ID 筛选 |
| `status` | 否 | string | 可选：按 Feed 状态筛选 |
| `page` | 否 | integer |  |
| `limit` | 否 | integer |  |

完整 JSON Schema 见 [mcp-tools.json](mcp-tools.json)。

## `sellerstar_handle_feed`

刷新平台 Feed 最新状态（action='refresh'），或将失败 SKU 一键退回暂存区等待修复重提（action='return_failed'，须 confirm:true）。

| 字段 | 必填 | 类型 | 说明 |
|---|---|---|---|
| `feedId` | 是 | string | Feed 记录 ID |
| `action` | 是 | string |  |
| `confirm` | 否 | boolean | return_failed 时须传 true |

完整 JSON Schema 见 [mcp-tools.json](mcp-tools.json)。

## `sellerstar_query_operations`

只读运营数据查询：覆盖 dashboard（经营概览与健康度）、sales（销售大屏）、products（在线商品缓存/统计）、orders（订单缓存/统计，买家 PII 自动脱敏）、inventory（本地仓库存）、finance（成本与利润估算）、stock_monitor（货源缺货监控）、billing（积分与扫描包余额）。严格遵循 store-scope 与店铺授权。

| 字段 | 必填 | 类型 | 说明 |
|---|---|---|---|
| `domain` | 是 | string |  |
| `storeId` | 否 | string | 可选店铺 ID（须在当前用户可见范围内） |
| `q` | 否 | string | 关键词或 SKU |
| `days` | 否 | integer |  |
| `limit` | 否 | integer |  |
| `offset` | 否 | integer |  |

完整 JSON Schema 见 [mcp-tools.json](mcp-tools.json)。

## `sellerstar_manage_api_keys`

管理用于 MCP 与 CLI 的 Portal API Key（sxk_live_...）：list 查看、create 创建（可选 scopeMode='full'|'read_only' 与过期天数）、revoke 吊销。注意：只读 API Key 不能创建或吊销密钥。

| 字段 | 必填 | 类型 | 说明 |
|---|---|---|---|
| `action` | 是 | string |  |
| `allTenant` | 否 | boolean | list 时 admin/owner 可传 true 查看全租户密钥 |
| `name` | 否 | string | create 时必填的密钥名称 |
| `scopeMode` | 否 | string |  |
| `expiresInDays` | 否 | integer |  |
| `keyId` | 否 | string | revoke 时必填的密钥 ID |
| `confirm` | 否 | boolean | revoke 时须传 true |

完整 JSON Schema 见 [mcp-tools.json](mcp-tools.json)。

## `sellerstar_diagnose_issue`

一站式只读异常诊断工具：传入 jobId、stagingId、feedId 或 storeId 中的任意一项，自动识别塞星 9 大异常场景（缺项/类目/缺货/品牌/Label Image/图文冲突/待核对回执/Feed 失败/授权或余额问题）并输出排序后的安全修复指令（MCP 工具 + CLI 命令）。

| 字段 | 必填 | 类型 | 说明 |
|---|---|---|---|
| `jobId` | 否 | string |  |
| `stagingId` | 否 | string |  |
| `feedId` | 否 | string |  |
| `storeId` | 否 | string |  |

完整 JSON Schema 见 [mcp-tools.json](mcp-tools.json)。

## `sellerstar_portal_routes`

全站对齐路由发现：列出当前塞星门户全部已挂载的租户 API 路由（覆盖 Ozon listing、suppliers、WFS、选品中心、AI 图片、UPC 池、打卡/任务/邀请等全站接口，不含超管路由），并标注当前角色与 API Key 权限是否可调用。

| 字段 | 必填 | 类型 | 说明 |
|---|---|---|---|
| `domain` | 否 | string | 按模块名过滤（如 stores / listing / wfs / selection / suppliers / upc-pool / ai） |
| `query` | 否 | string | 按路径关键词过滤 |
| `includeWrites` | 否 | boolean |  |
| `limit` | 否 | integer |  |

完整 JSON Schema 见 [mcp-tools.json](mcp-tools.json)。

## `sellerstar_portal_request`

全站对齐通用请求工具：直接调用任意已发现的租户门户 API（严格经过真实 RBAC、store-scope、店铺授权、审计与 PII 脱敏，禁止超管与密码类字段）。高危写接口必须传 confirm:true；任意写接口支持 dryRun:true 预检。

| 字段 | 必填 | 类型 | 说明 |
|---|---|---|---|
| `method` | 是 | string |  |
| `path` | 是 | string | 必须以 /api/ 开头的门户路径（不可含 /api/admin-*） |
| `query` | 否 | object | URL 查询参数键值对 |
| `body` | 否 | object | JSON 请求体 |
| `confirm` | 否 | boolean | 高危写操作（提交/发布/发货/取消/删除/退回等）须传 true |
| `dryRun` | 否 | boolean | true 时仅校验权限与路由安全等级，不发出实际写请求 |

完整 JSON Schema 见 [mcp-tools.json](mcp-tools.json)。
