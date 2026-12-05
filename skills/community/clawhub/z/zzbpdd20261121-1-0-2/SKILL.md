---
name: zzb-pdd-mcp
description: 通过小尊宝客户端 MCP 处理拼多多商家运营：店铺资产和经营统计、商品与 SKU 管理、滞销分析、优惠券和限时限量购、多多视频、直通车计划、全店托管、创意投放和推广监控。适用于用户要查询、分析或操作已接入的拼多多店铺，不用于其他平台。
---

# 拼多多平台 MCP

优先区分用户要**查现状、看方案，还是实际执行**。用 `list_pdd_shops` 或 `list_pdd_shops_detail` 定位店铺；同名或目标不清时先问。店铺、商品及任务 ID 使用查询返回的原值，不根据名称猜测。

## 按业务找工具

| 需求 | 从哪里开始 |
| --- | --- |
| 经营、资产与后台 | `get_pdd_shop_statistics` 查指标，`get_pdd_store_assets` 查资产。仅在用户要求打开后台或重新登录时用 `open_pdd_shop_backend`。 |
| 查商品、改商品、清滞销 | `list_pdd_goods` 查商品或 SKU；草稿走 `list_pdd_draft_goods`。滞销分析用 `start_pdd_no_traffic_analysis` 启动，再用 `get_pdd_no_traffic_analysis` 取结果；命中不代表授权删除或下架。 |
| 营销 | 区分商品立减券和限时限量购。先查现有券、活动或可选商品，再按需要预览创建、增量或结束。 |
| 多多视频 | 统计用 `get_pdd_video_stats`，列表用 `list_pdd_videos`。删除视频与提交审核是不同操作；驳回原因从标签工具读取。 |
| 推广与托管 | 标准计划用 `list_pdd_promotion_plans`；全店托管用 `get_pdd_trusteeship_info`；限流用 `list_pdd_throttled_plans`；创意用 `list_pdd_creative_library`；自动监控用 `list_pdd_promotion_monitors`。 |

查看 [TOOLS.md](TOOLS.md) 选择对应工具，调用前从已连接 MCP 的 `tools/list` 核实实际名称与 `inputSchema`。不猜工具名，不把其他平台工具当作拼多多工具。连接或鉴权失败时参阅 [CLIENTS.md](CLIENTS.md)，不要索要 Cookie 或让用户把 Token 发到聊天中。

## 写操作与结果

- **有预览的操作**：先调用目标业务的 `preview_*`，展示实际店铺、对象、数量及变更前后差异。删除说明是否不可逆、是否先下架；活动说明优惠及是否自动续期；推广说明出价、ROI、预算或启停变化；视频说明预估算力。等用户明确确认本次预览后，才用对应 `confirm_*` 和原凭据提交。凭据失效、对象变化或范围变化时重新预览确认。
- **推广监控没有预览接口**：创建、修改、启停、重置或删除前，先展示店铺、监控对象、条件、动作、生效时间与是否立即启用，并取得确认。创建默认立即启用；只要方案时不要创建，查运行情况只用列表工具。
- **任务与核实**：返回 `taskId` 时，用本业务对应的查询工具取进度，区分已受理、待审核、部分失败、结果未知与最终生效。超时或任务丢失时先查任务或业务现状，不自动重发写操作。只读查询时不顺手修改，不把某个工具的批量限制或权限要求套用到所有工具。
