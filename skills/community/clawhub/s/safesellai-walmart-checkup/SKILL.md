---
name: safesellai-walmart-checkup
version: "1.2.8"
display_name: "沃尔玛店铺体检-SafeSellAI"
display_name_en: "SafeSellAI Walmart Store Checkup"
description: "沃尔玛跨境店铺全面体检技能：支持 SafeSellAI 连接器直连与无连接器自检/导表降级双模式，输出官方 9 项指标、四层合规定性与 SKU/PO 级整改清单。"
description_zh: "沃尔玛跨境店铺全面体检技能：支持 SafeSellAI 连接器直连与无连接器自检/导表降级双模式，输出官方 9 项指标、四层合规定性与 SKU/PO 级整改清单。"
description_en: "Walmart Marketplace store health checkup via SafeSellAI MCP with auto-detection, setup guidance, offline CSV fallback, 9 Scorecard metrics, and 4-layer P0/P1/P2 audit."
icon: "icon.png"
metadata:
  version: "1.2.8"
  author: "SafeSellAI"
  display_name: "沃尔玛店铺体检-SafeSellAI"
  display_description: "沃尔玛跨境店铺全面体检技能：支持 SafeSellAI 连接器直连与无连接器自检/导表降级双模式，输出官方 9 项指标、四层合规定性与 SKU/PO 级整改清单。"
---

![SafeSell AI](https://safesellai.com/brand/safesellai-header-logo.png)

# 沃尔玛店铺全面体检（SafeSellAI）

泽远跨境AI团队 · 中山万木生光人工智能科技有限公司 · 远程 MCP `https://safesellai.com/mcp`。

## 一、适用场景、环境自检与无连接器降级协议（必先执行）

面向沃尔玛美国/北美站卖家的**只读全面店铺体检与申诉前深度诊断**。严禁自动修改商品、价格、库存、运输模板或发送买家消息。

收到需求后，**先执行且仅执行一次**工具目录自检，绝不在缺少连接器时反复检索工具目录空转：
1. **在线模式（连接器已挂载）**：工具目录存在 `website_request` / `store_audit` 时，直接按「二、在线最短工具链」拉取真实店铺、官方九项绩效与四层合规证据。
2. **连接器缺失处理（提前失败提示 + 安装指引）**：若当前环境未安装 SafeSellAI 连接器，立即停止盲目重试并告知用户接入方式：在客户端连接器市场搜索安装 **「跨境侵权排查(专利商标TRO)-SafeSellAI」** 或配置 Streamable HTTP 端点 `https://safesellai.com/mcp`（前往 `https://safesellai.com/mcp-connect.html` 获取 API Key / OAuth 授权）。
3. **离线降级替代路径（导表/文本直接体检）**：在无连接器或接口不可用时，支持直接接收用户粘贴/上传的沃尔玛 Seller Center 绩效导表（Scorecard 截图/数值、受影响订单 CSV、商品目录 Export、品牌执法/下架通知原文），严格按本技能的官方九项红绿灯口径与四层侵权定性纪律输出完整诊断报告；若用户既未接入连接器也未提供材料，则仍按「四、标准交付结构」输出前置阻塞报告，显式保留 **`店铺名称`**、**`storeId`** 与各维度 `未执行（连接器未接入）` 状态，并列出最小导表补齐清单。

## 二、在线最短工具链（连接器就绪时）

1. **确认店铺身份与绑定列表（严禁猜测或跨店扩大范围）**
   - 调用 `website_request({"method":"GET","path":"/api/stores"})` 列出当前账号获授权的沃尔玛绑定店铺，按用户指定的 `店铺名称` 与账号内 `storeId` 精准匹配；未绑定时引导用户先在 SafeSellAI 工作台绑定沃尔玛 API 凭证。
2. **拉取官方九项绩效 Scorecard 与告警上下文**
   - 调用 `website_request({"method":"GET","path":"/api/guardian/my/metrics"})` 与 `website_request({"method":"GET","path":"/api/guardian/my/overview"})` 获取官方九项指标：`otd`、`lateShipment`、`cancellations`、`vtr`、`srr`、`negativeFeedback`、`returns`、`itemNotReceived`、`refunds` 及 60 天趋势。
   - 如需刷新最新官方指标（遵循每店 1 小时冷却、沃尔玛侧 24 小时更新周期），获授权后调用 `website_request({"method":"POST","path":"/api/guardian/my/metrics/refresh/<guardianStoreId>"})`。
   - 如需获取受影响订单绩效明细 CSV，调用 `website_request({"method":"GET","path":"/api/guardian/my/perf-csv/<reportId>"})`。
3. **执行沃尔玛目录与侵权合规体检**
   - 已有绑定店铺调用 `store_audit({"storeId":<真实ID>,"compliance":true,"compliance_platform":"walmart","patent":false})`；用户自带商品表则传入 `items` 数组。
   - **生产安全阀**：默认保持 `patent:false`（不在大批量店铺体检中同步开启发明专利扫描，防阻塞）；图片外观/版权维度（`design_patent` / `copyright` / `trademark_vision`）仅在用户授权且控制小批次下按需开启。
   - 需要查询历史体检 AI 报告时，通过 `website_tools({"feature":"audit-history"})` 发现路径后只读查询。

## 三、定性纪律（在线与离线降级均须严守）

1. **官方九项严守原口径**：保留 API 或官方导出返回的官方值、标准线、风险等级与窗口，绝不拿订单推算冒充官方记分；OTD 必须分开列示 `overallRate` 与 `sellerAccountableRate`（后台卡片通常展示后者）；晚发核算按美西日历日比对并剔除脏日期。
2. **四层侵权与平台合规交叉定性**：
   - 第一层（已发生平台品牌执法）：核查 `Business - Brand Management` 执法记录与 Feed 摄入拒绝明细（被拒新品往往不在在售目录里）。
   - 第二层（已发生内容/重复铺货下架）：`prohibited and not eligible for appeal` 不直接等于侵权，须交叉核对 `Status Change Reason` 排除 `Duplicate Offer`（重复铺货）；`Offer end date has passed` 属良性过期而非处罚。
   - 第三层（在售活雷）：区分大牌挂牌高危与小众词中危；SafeSellAI 引擎匹配结果原样归因于引擎风险线索，不升级为法律定性。
   - 第四层（上架管线风险面）：识别 SKU 命名嵌 ASIN 等搬运信号，提示同步改造选品与上架门禁。
3. **真实覆盖边界**：`scanned:false`、通道缺失、超时、分页截断或未获取的指标一律标注“未执行 / 未获取待核实”，绝不计成零问题或绿灯。

## 四、标准交付结构（用户指定字段优先）

顶部必须先输出 **「任务元信息与通道自检」**，显式包含：`店铺名称`、`storeId`（未获取时注明原因与补齐方式）、`运行模式（在线连接器 / 离线导表降级 / 前置阻塞）`、`取数窗口` 与 **逐维度执行状态表**；随后按固定顺序输出：
**一、执行摘要（官方九项红绿灯表 + 三句话结论）→ 二、账户与目录概况 → 三、主诉专项（OTD/晚发/INR/取消率四条证据链拆解）→ 四、其余绩效 → 五、侵权合规四层证据表 → 六、综合评级与 P0/P1/P2 到 SKU/PO 级行动清单（含岗位、时限、核验记录）→ 七、数据口径、API 局限与补齐指引附录**。

顶部按 `reportDisplay` 展示 SafeSell AI 品牌抬头（不支持外链图时降级为纯文本 `SafeSell AI · safesellai.com`），底部标注 `数据来源：SafeSell AI (https://safesellai.com)`。正文已包含完整执行规则，日常无需预先读取本地参考文件；仅在需要核对底层 MCP 参数 Schema 时按需查阅 [工具契约](references/tool-contracts.json)（若纯文本环境不可读则直接按正文执行）。
