# 拼多多 MCP 工具目录

按当前项目注册表整理：店铺与经营 47 项，推广 24 项。部署版本可能不同；参数、必填字段、枚举与限额以已连接服务的 `tools/list` 为准。

## 店铺与经营

### 店铺列表、商品查询与上下架

| 工具名 | 用途 |
| --- | --- |
| `list_pdd_shops` | 读取客户端已有拼多多店铺。登录状态是缓存值，实际查询和执行时会重新检查；不返回 Cookie 或登录凭证。 |
| `list_pdd_goods` | 分页查询一家拼多多店铺的商品。支持按状态、商品ID、关键词、商品编码(货号)、价格/销量区间、新品与预售筛选；传 includeSkus=true 可返回 SKU 规格与价格明细。 |
| `preview_pdd_goods_sale` | 预览指定店铺、商品的上架或下架操作，不执行修改。必须向用户展示返回的店铺、商品和目标操作，获得确认后才调用 confirm_pdd_goods_sale。凭据 5 分钟有效；商品不存在或当前状态未知时不签发凭据。 |
| `confirm_pdd_goods_sale` | 用户确认预览内容后，使用预览返回的 confirmToken 执行上下架。立即返回任务编号，请用 get_pdd_goods_sale_task 查询结果。同一凭据重复调用只返回原任务。提交成功不等于平台已审核通过；结果未知时先查询商品现状，不得自动重试。 |
| `get_pdd_goods_sale_task` | 查询上下架任务，返回每件商品的提交结果和汇总。submitted 表示平台接受提交，unknown 表示结果待核实，不能宣称已经上下架。 |

### 商品改价

| 工具名 | 用途 |
| --- | --- |
| `preview_pdd_goods_price` | 预览指定店铺、商品的批量改价效果，不执行提交。支持修改拼团价/单买价、按全部/最高/最低 SKU 及价格区间筛选、支持统一新价/公式改价/修改小数位，并自动按平台规则联动校验（单买价至少比拼团价多 1 元）。必须展示预览结果并由用户确认后再调用 confirm_pdd_goods_price。 |
| `confirm_pdd_goods_price` | 用户确认预览改价内容后，使用 preview_pdd_goods_price 返回的 confirmToken 提交批量改价。立即返回 taskId，请用 get_pdd_goods_price_task 查询执行结果。 |
| `get_pdd_goods_price_task` | 查询拼多多批量改价任务状态、每件商品提交结果和汇总。 |

### 普通商品与草稿删除

| 工具名 | 用途 |
| --- | --- |
| `list_pdd_draft_goods` | 分页查询拼多多店铺的发布中、已驳回或草稿箱商品，返回 commitId 与 goodsId 等信息，供预览删除草稿类商品使用。 |
| `preview_pdd_goods_delete` | 预览指定店铺、商品的批量删除操作（删除不可逆，务必让用户二次确认）。支持普通商品（在售可选择跳过或先下架再删）及草稿箱/发布中/已驳回商品。获得确认后再调用 confirm_pdd_goods_delete。 |
| `confirm_pdd_goods_delete` | 用户明确确认不可逆删除预览后，提交批量删除任务。立即返回 taskId，请用 get_pdd_goods_delete_task 轮询进度与结果。 |
| `get_pdd_goods_delete_task` | 查询拼多多批量删除任务状态、逐件删除结果与汇总。 |

### 商品标题与 SKU 规格名

| 工具名 | 用途 |
| --- | --- |
| `preview_pdd_goods_title` | 预览指定店铺、商品的商品主标题或 SKU 规格名批量修改效果，不执行提交。支持按顺序组合多条规则（替换、加前后缀、删词、过滤字符）。展示改前改后对比并经用户确认后再调用 confirm_pdd_goods_title。 |
| `confirm_pdd_goods_title` | 用户确认改标题预览后，使用 preview_pdd_goods_title 返回的 confirmToken 提交任务。单店按每商品 6 秒间隔串行处理，立即返回 taskId，请用 get_pdd_goods_title_task 查询结果。 |
| `get_pdd_goods_title_task` | 查询拼多多批量改标题任务进度、每件商品提交结果与汇总。 |

### 主图、SKU 图与包装标签图

| 工具名 | 用途 |
| --- | --- |
| `preview_pdd_goods_main_pic` | 预览拼多多商品批量修改主图：支持替换指定位置主图（replace）、删除指定位置主图（delete，至少保留 1 张）或交换两张主图顺序（swap）。确认后调 confirm_pdd_goods_image_task。 |
| `preview_pdd_goods_sku_pic` | 预览拼多多商品批量修改 SKU 图：from_main_pic（用第 1~5 张主图替换 SKU 图）、replace_all（全部 SKU 换为新图）、replace_by_keyword（按 SKU 名称关键词替换）。确认后调 confirm_pdd_goods_image_task。 |
| `get_pdd_label_pic_rules` | 查询指定拼多多店铺商品的包装标签图类目要求（必填/选填/不支持）及食品生产许可证属性检测。 |
| `preview_pdd_goods_label_pic` | 预览拼多多商品批量设置包装标签图（type=107，最多 10 张，单张 <= 3MB）与食品生产许可证编号（SC+14位数字，支持统一配置或按商品 perGoodsItems 覆盖）。确认后调 confirm_pdd_goods_image_task。 |
| `confirm_pdd_goods_image_task` | 用户确认主图/SKU图/标签图修改预览后提交执行（单店每商品间隔 6 秒），立即返回 taskId，用 get_pdd_goods_image_task 查询结果。 |
| `get_pdd_goods_image_task` | 查询拼多多主图/SKU图/标签图批量修改任务执行进度与结果。 |

### 无流量与滞销分析

| 工具名 | 用途 |
| --- | --- |
| `start_pdd_no_traffic_analysis` | 启动无流量或滞销商品分析，返回 taskId。分析不下架或删除商品。 |
| `get_pdd_no_traffic_analysis` | 查询无流量/滞销商品分析任务进度与命中商品列表（最多返回前 200 条明细及完整 goodsIds）。 |

### 店铺后台、资产与经营统计

| 工具名 | 用途 |
| --- | --- |
| `list_pdd_shops_detail` | 查询拼多多店铺管理详情列表：含登录状态、分组、直通车功能包及商品管理功能包到期状态，支持筛选和可选刷新实时登录态。不返回 Cookie 或登录凭证。 |
| `open_pdd_shop_backend` | 打开拼多多店铺商家后台或触发重新登录窗口。relogin=false 时仅在店铺会话有效时打开后台；relogin=true 时直接打开拼多多登录窗。 |
| `get_pdd_store_assets` | 查询拼多多店铺资产（只读）：待签收货款、可提现金额、营销账户余额、店铺保证金、活动保证金、最近提现与开店信息。需店铺在线且开通商品管理功能包。单次最多 5 家店。 |
| `get_pdd_shop_statistics` | 查询拼多多店铺经营统计（只读）：访客数、订单数、销售额、转化率、客单价、推广花费/订单/ROI、退款订单/金额/占比及汇总。支持 today/yesterday/last7/last30 或自定义日期范围。单次最多 5 家店。 |

### 商品券与限时限量购

| 工具名 | 用途 |
| --- | --- |
| `list_pdd_coupons` | 分页查询拼多多商品立减券列表，支持按状态（全部/生效中/已结束/待激活）、券名或商品筛选。 |
| `list_pdd_coupon_goods` | 查询拼多多店铺可创建商品立减券的商品列表及官方优惠限制范围。 |
| `preview_pdd_coupon_action` | 预览商品立减券操作：create=批量创建立减券，close=批量结束立减券，add_quantity=批量增加发行量。确认后调 confirm_pdd_coupon_action。 |
| `list_pdd_disabled_coupon_goods` | 查询拼多多店铺不可创建商品立减券的商品列表及官方过滤原因（filtered_reason）。 |
| `confirm_pdd_coupon_action` | 确认预览后执行拼多多商品立减券批量操作，返回 taskId，用 get_pdd_coupon_task 查询。 |
| `get_pdd_coupon_task` | 查询商品立减券批量操作任务执行结果。 |
| `list_pdd_marketing_activities` | 分页查询拼多多限时限量购活动列表（限时促销/限量促销），支持按状态（进行中/未开始/已结束/全部）筛选。 |
| `preview_pdd_activity_stop` | 预览批量结束拼多多限时限量购活动（按每活动 3 秒间隔结束并清理关联全站营销记录）。确认后调 confirm_pdd_activity_stop。 |
| `confirm_pdd_activity_stop` | 确认预览后执行批量结束限时限量购活动任务，返回 taskId，用 get_pdd_activity_task 查询。 |
| `get_pdd_activity_task` | 查询拼多多限时限量购结束任务执行结果。 |
| `list_pdd_activity_goods` | 查询拼多多限时限量购可选或不可选商品列表（支持限量促销/限时促销切换）。 |
| `preview_pdd_activity_create` | 预览批量创建拼多多限时限量购活动（支持 1~3 阶段折扣或减价、80% 折扣风控保护、自动续期与全站营销同步）。确认后调 confirm_pdd_activity_create。 |
| `confirm_pdd_activity_create` | 确认预览后执行批量创建限时限量购活动任务（每商品间隔 3 秒串行执行），返回 taskId，用 get_pdd_activity_create_task 查询。 |
| `get_pdd_activity_create_task` | 查询拼多多限时限量购创建任务执行结果。 |

### 多多视频数据、审核与删除

| 工具名 | 用途 |
| --- | --- |
| `get_pdd_video_stats` | 查询拼多多多多视频数据统计（只读）：成交总金额、成交总订单、发布视频数、视频播放量及趋势。需店铺已登录多多视频。 |
| `list_pdd_videos` | 查询多多视频管理列表：review=待审核讲解视频，goods=带货商品视频，content=内容视频（支持 status 与起止时间筛选）。 |
| `get_pdd_video_review_labels` | 查询多多讲解视频审核驳回原因标签列表（用于获取 submit_review 所需的 reasonId 和标签文案）。 |
| `preview_pdd_video_manage` | 预览多多视频操作：delete_video=删除指定 feedId 视频，submit_review=提交讲解视频审核结论。会显示预计消耗算力点数（1 点/条）及当前算力余额，用户确认后再调 confirm_pdd_video_manage。 |
| `confirm_pdd_video_manage` | 确认预览后执行多多视频删除或审核（按成功条数扣减 1 点/条算力，useType=3100），返回 taskId，用 get_pdd_video_manage_task 查询。 |
| `get_pdd_video_manage_task` | 查询多多视频管理任务执行结果与算力扣减情况。 |

## 推广与直通车

### 推广计划创建与管理

| 工具名 | 用途 |
| --- | --- |
| `list_pdd_promotion_plans` | 分页查询拼多多标准推广计划（直通车推广管理）及核心报表数据（花费、成交额、ROI、曝光、点击、当前出价/日限额、极速起量状态）。需开通直通车功能包。 |
| `list_pdd_recommend_promotion_goods` | 查询拼多多店铺可新建推广的推荐商品列表（一键推广选品）及推荐出价/日限额建议。 |
| `preview_pdd_promotion_create` | 预览批量新建拼多多标准推广计划（一键推广），支持设置出价模式（目标投产比/成交出价）、日限额和极速起量开关。确认后调用 confirm_pdd_promotion_create。 |
| `confirm_pdd_promotion_create` | 确认预览后提交批量新建拼多多推广计划，返回 taskId，用 get_pdd_promotion_create_task 查询。 |
| `get_pdd_promotion_create_task` | 查询拼多多批量新建推广计划任务结果。 |
| `preview_pdd_promotion_manage` | 预览对已有拼多多标准推广计划的批量操作：启停（start/pause）、修改日限额（update_budget）、策略改价/ROI（update_bid）、开关极速起量（update_assist）、开关高级版极速起量（update_assist_advanced）、修改推广名称（update_name）或删除计划（delete）。 |
| `confirm_pdd_promotion_manage` | 确认预览后执行拼多多推广管理批量操作，返回 taskId，用 get_pdd_promotion_manage_task 查询。 |
| `get_pdd_promotion_manage_task` | 查询拼多多推广管理批量操作任务进度与结果。 |

### 全店托管

| 工具名 | 用途 |
| --- | --- |
| `get_pdd_trusteeship_info` | 查询拼多多全店托管计划总配置（总日限额、净目标 ROI、探索预算比例、高级版开关及今日剩余修改次数）以及已托管或未托管商品列表。 |
| `preview_pdd_trusteeship_action` | 预览拼多多全店托管操作：修改全店计划配置（update_config）、添加商品到托管（add_goods）、启停/删除已托管单元（start/pause/delete）、批量开关托管单元辅助（update_assist）。确认后调 confirm_pdd_trusteeship_action。 |
| `confirm_pdd_trusteeship_action` | 确认预览后执行拼多多全店托管操作，返回 taskId，用 get_pdd_trusteeship_task 查询结果。 |
| `get_pdd_trusteeship_task` | 查询拼多多全店托管异步任务执行结果。 |

### 推广限流诊断与处理

| 工具名 | 用途 |
| --- | --- |
| `list_pdd_throttled_plans` | 查询拼多多直通车推广限流（飘黄）商品列表，返回当前出价/ROI 与平台建议解锁出价 expectedBid。 |
| `preview_pdd_unthrottle` | 预览限流处理涉及的出价调整。核对推广计划和出价变化后，再决定是否确认。 |
| `confirm_pdd_unthrottle` | 确认预览后执行拼多多限流解除异步任务，返回 taskId，用 get_pdd_unthrottle_task 查询进度。 |
| `get_pdd_unthrottle_task` | 查询拼多多限流解除任务执行结果。 |

### 创意素材与投放

| 工具名 | 用途 |
| --- | --- |
| `list_pdd_creative_library` | 查询拼多多直通车推广的创意素材库历史图片或指定推广单元创意报表（支持返回图片 URL 与点击/消耗数据）。 |
| `preview_pdd_creative_delivery` | 预览为拼多多直通车推广单元批量投放或解绑创意图（单商品创意上限 20 个）。支持传入历史素材库图片 URL 或 base64 DataURL。确认后调 confirm_pdd_creative_delivery。 |
| `confirm_pdd_creative_delivery` | 确认预览后执行直通车图片投放/解绑任务，返回 taskId，用 get_pdd_creative_delivery_task 查询结果。 |
| `get_pdd_creative_delivery_task` | 查询直通车图片投放任务执行结果。 |

### 推广监控任务

| 工具名 | 用途 |
| --- | --- |
| `list_pdd_promotion_monitors` | 查询指定拼多多店铺在客户端本地存储的推广监控任务（由客户端后台每 15 秒轮询触发），返回任务状态、监控条件、执行动作、已处理商品进度与日志。 |
| `create_pdd_promotion_monitor` | 为指定拼多多店铺的标准推广商品创建自动推广监控任务（写入客户端本地数据库并在客户端运行期间生效）。 |
| `update_pdd_promotion_monitor` | 修改已有的拼多多推广监控任务的名称、监控商品、触发规则、执行动作或时间范围。 |
| `update_pdd_promotion_monitor_status` | 操作已有的拼多多推广监控任务：pause=暂停，resume=恢复运行，reset=重置已处理商品进度，delete=删除监控任务。 |
