---
name: zzb_client_dy_mcp
description: 通过至尊宝客户端 MCP 处理抖店商家运营：店铺列表、登录与授权、分组，商品批量上下架、改价、改标题、改库存、删除、达人秀和发货模式，清理滞销，运费模板，商品排行、经营数据、资金数据与提现，限时限量购、通用优惠券与新人礼金，AI 鉴图，素材库清理，飞鸽客服，评价管理与回复，售中与售后，违规管理，功能包订购、算力充值、卡密兑换和消耗日志。适用于用户要查询、分析或操作已接入的抖店，不用于拼多多或千川。
---

# 抖店商品优化 MCP

优先区分用户要**查现状、看方案，还是实际执行**。用 `list_dy_shops` 定位店铺；同名或目标不清时先问。店铺、商品、活动及任务 ID 使用查询返回的原值，不根据名称猜测。抓取不到实时登录态时先查列表，不把缓存状态当成已登录。

## 按业务找工具

| 需求 | 从哪里开始 |
| --- | --- |
| 店铺、登录与授权 | `list_dy_shops` 刷新店铺列表；账号和授权用 `add_dy_shop_account`、`authorize_dy_shop_xzb`、`join_dy_shop_group`；进后台或重登用 `open_dy_shop_backend`；`delete_dy_shop` 只删客户端本地账号。 |
| 经营、资金与排行 | 经营数据用 `get_dy_shop_business_data`，资金用 `get_dy_shop_fund_data`，提现走 `withdraw_dy_shop_fund` 的 list → send_code → submit；商品表现用 `query_dy_goods_ranking`。罗盘未登录时按工具提示让用户在弹出窗口里登录。 |
| 批量改商品 | 上下架、改价、改标题、改库存、删除、达人秀、发货模式统一走 `operate_dy_*`。先看预览，确认后再提交；命中较多时会返回 `taskId`，用 `query_dy_long_task` 一直查到 done 或 failed。 |
| 清理滞销 | `query_dy_unsold_goods` 分析，`operate_dy_unsold_goods` 才处理。命中名单不等于授权下架或删除。 |
| 运费模板 | `query_dy_freight_templates` 看模板与规则，`operate_dy_freight_template` 做复制、换绑商品或改规则。改规则新建副本不会自动换绑商品。 |
| 营销活动 | 限时限量购用 `mcp_create_dy_limitsales_activity` 创建、`mcp_query_dy_limitsales_activities` 查活动、`mcp_operate_dy_limitsales_activities` 做失效/删除/复活/续期；活动内商品用 `mcp_open_dy_limitsales_activity_goods` 打开、`mcp_delete_dy_limitsales_activity_goods` 删商品，删除进度用 `mcp_query_dy_limitsales_goods_delete_task` 查。通用优惠券和新人礼金按 create / query / operate / copy 分成 `mcp_*_dy_coupons` 与 `mcp_*_dy_new_gift`。先查现有活动与券，再按用户说清的店铺、类型、时间、商品、优惠数字和限量做创建预览。 |
| AI 鉴图 | 记录用 `query_dy_ai_image_records`，检测用 `start_dy_ai_image_detection`（会扣算力，先看预览商品数与上限），处理用 `operate_dy_ai_image_goods`。 |
| 素材库清理 | `clean_dy_material_library` 不可恢复，第一次只预览将清理的图片、视频数量。 |
| 飞鸽与评价 | 未回复客户数用 `query_dy_feige_unreplied`，改客服状态用 `set_dy_feige_service_status`；评价先查（`query_dy_order_comments`、`query_dy_comment_overview`、`query_dy_product_comment_analysis`）再用 `reply_dy_order_comments` 回复。 |
| 售中与售后 | 订单用 `query_dy_on_sale_orders`，售后先用 `query_dy_after_sale_overview` 看状态与待处理量，再用 `query_dy_after_sale_orders` 查明细。 |
| 违规管理 | `query_dy_violation_records` 查罚单与预警，`operate_dy_violation_goods` 才做下架、回收站或彻底删除。 |
| 功能包、算力与卡密 | 订购 `order_dy_shop_feature_pack`、充值 `recharge_dy_shop_computing_power`、兑换 `redeem_card_key`，都在对话里完成，不打开客户端弹窗。先看档位与实付，用户选定档位和支付方式后再付款。 |
| 会员与消耗 | `get_member_info`、`get_account_power` 看积分与算力余额，`list_power_logs`、`list_credit_logs` 查消耗日志。 |

查看 [TOOLS.md](TOOLS.md) 选择对应工具，调用前从已连接 MCP 的 `tools/list` 核实实际名称与 `inputSchema`。不猜工具名，不把拼多多或千川工具当作抖店工具。连接或鉴权失败时参阅 [CLIENTS.md](CLIENTS.md)，不要索要 Cookie 或让用户把 Token 发到聊天中。

## 写操作与结果

- **有预览的操作**：先调用目标业务的工具本身，工具会返回预览与 `confirmToken`，展示实际店铺、对象、数量及变更前后差异。删除说明是否不可逆、是否先下架；改价说明改后价与保护规则；达人秀和发货模式说明目标状态；素材库清理说明数量与是否清空回收站；鉴图说明预估商品数与算力上限。等用户明确确认本次预览后，才传 `confirm=true` 和原凭据。
- **必须二次确认的不可逆操作**：`operate_dy_goods_delete` 的彻底删除、`clean_dy_material_library`、`operate_dy_violation_goods` 的回收站与彻底删除、`mcp_operate_dy_coupons` 的作废、`mcp_operate_dy_limitsales_activities` 的删除。用户只说「全部处理」时先问清是全部可操作对象还是指定商品。
- **营销活动**：创建前必须让用户说清活动类型、时间、商品、优惠方式与数字、每人限购和活动名；限时抢购、限量抢购还要库存百分比，普通降价促销还要 SKU 范围，缺哪项就问，不补默认值。复活必须由用户给出新活动的开始和结束时间。券和礼金说明面额、发行量、每人限领、领取与使用期限、是否同步全站营销；结束、作废、删除和续期开关要说清影响，删空的活动会改为已失效并取消对应的自动续期。
- **资金与支付**：`withdraw_dy_shop_fund` 提交前把店铺名称和金额向用户复述；功能包、算力、卡密先展示档位、面值、实付和支付方式，积分支付先核对余额是否够。
- **任务与核实**：返回 `taskId` 时用 `query_dy_long_task` 取进度（限时限量购的单品删除用 `mcp_query_dy_limitsales_goods_delete_task`），区分已受理、待审核、部分失败、结果未知与最终生效。超时或任务丢失时先查任务或业务现状，不自动重发写操作。提现、支付、兑换失败时把原因如实告诉用户，不重复提交。
- **只读边界**：用户只要名单、方案或统计时，只用查询工具，不顺手改价、清理或删除；不把某个工具的批量限制或功能包要求套用到所有工具。
