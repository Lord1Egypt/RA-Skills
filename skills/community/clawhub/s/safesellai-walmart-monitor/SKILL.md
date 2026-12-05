---
name: safesellai-walmart-monitor
version: "1.2.8"
display_name: "沃尔玛绩效监控-SafeSellAI"
display_name_en: "SafeSellAI Walmart Performance Monitor"
description: "沃尔玛 7×24 店铺状态与官方九项绩效监控技能：支持 Guardian 连接器实时探活与无连接器自检/导表降级双模式，覆盖红灯预警、60 天趋势与 F6 钓鱼单监控。"
description_zh: "沃尔玛 7×24 店铺状态与官方九项绩效监控技能：支持 Guardian 连接器实时探活与无连接器自检/导表降级双模式，覆盖红灯预警、60 天趋势与 F6 钓鱼单监控。"
description_en: "24/7 Walmart store health & 9-metric Scorecard monitoring via SafeSellAI Guardian with connector auto-check, offline report fallback, 60-day trends, and F6 alerts."
icon: "icon.png"
metadata:
  version: "1.2.8"
  author: "SafeSellAI"
  display_name: "沃尔玛绩效监控-SafeSellAI"
  display_description: "沃尔玛 7×24 店铺状态与官方九项绩效监控技能：支持 Guardian 连接器实时探活与无连接器自检/导表降级双模式，覆盖红灯预警、60 天趋势与 F6 钓鱼单监控。"
---

![SafeSell AI](https://safesellai.com/brand/safesellai-header-logo.png)

# 沃尔玛店铺绩效监控（SafeSellAI Guardian）

泽远跨境AI团队 · 中山万木生光人工智能科技有限公司 · 远程 MCP `https://safesellai.com/mcp`。

## 一、适用场景、环境自检与无连接器降级协议（必先执行）

用于沃尔玛多店卖家的日常封店防线巡检、官方九项绩效红线预警、异常波动追踪与律所钓鱼测试单（F6）拦截监控。

开始前**先做且仅做一次**工具目录自检，禁止无工具时循环检索：
1. **在线监控模式（连接器已挂载）**：存在 `website_request` / `f6_hits` 时直接调用 Guardian 实时接口。
2. **连接器缺失处理（提前失败提示 + 安装指引）**：若工具目录缺少 SafeSellAI MCP 工具，立即停止重试并提示安装 **「跨境侵权排查(专利商标TRO)-SafeSellAI」** 连接器或配置 Streamable HTTP 端点 `https://safesellai.com/mcp`（前往 `https://safesellai.com/mcp-connect.html` 完成账号授权）。
3. **离线降级替代路径**：当连接器暂不可用、但用户粘贴或上传了沃尔玛 Seller Center 绩效 CSV、60 天趋势截图或订单收货地址清单时，切换离线分析模式完成红线偏离度评估、波动归因与处置建议；若既无连接器又无本地数据，则按「四、标准监控简报结构」显式填报 `店铺名称`、`storeId` 与逐项 `未执行（连接器未接入）` 状态，并给出最小补齐方案。

## 二、在线最短工具链（连接器就绪时）

1. **查看监控总览与活跃告警（只读，0 S）**
   - 调用 `website_request({"method":"GET","path":"/api/guardian/my/overview"})` 获取：
     - `monitored`：已接入监控的沃尔玛店铺、最新探活状态（`GREEN / YELLOW / ORANGE / RED / UNKNOWN`）与探活时间；
     - `available`：已绑定凭证但尚未开启（或已暂停待恢复）的沃尔玛店铺；
     - `alerts`：近 30 条分级风险告警；
     - `reports`：近期自动拉取的官方绩效报表列表。
2. **读取官方九项 Scorecard 指标与 60 天趋势（只读，0 S）**
   - 调用 `website_request({"method":"GET","path":"/api/guardian/my/metrics"})` 获取每个在监店铺的 `otd`、`lateShipment`、`cancellations`、`vtr`、`srr`、`negativeFeedback`、`returns`、`itemNotReceived`、`refunds` 最新官方 payload、平台标准线、风险等级、优化建议与 60 天时序数据。
   - 如需拉取受影响订单明细，调用 `website_request({"method":"GET","path":"/api/guardian/my/perf-csv/<reportId>"})`。
3. **联动 F6 TRO 钓鱼地址命中监控（只读）**
   - 调用 `f6_hits({"limit":50,"offset":0})` 分页核对沃尔玛订单是否命中美国律所钓鱼下单地址黑名单；如需查某律所或可疑线索调用 `tro_lawfirms`。
4. **授权动作（仅在用户明确授权后执行，写入后必须回读官方状态）**
   - 一键开启/恢复监控：`POST /api/guardian/my/enable/<bindingId>`；
   - 暂停监控：`POST /api/guardian/my/disable/<guardianStoreId>`；
   - 手动立即探活（每店 1 小时冷却）：`POST /api/guardian/my/probe/<guardianStoreId>`；
   - 手动刷新官方指标（每店 1 小时冷却，沃尔玛 24 小时更新）：`POST /api/guardian/my/metrics/refresh/<guardianStoreId>`；
   - 触发企业版 AI 绩效深度分析报告：`POST /api/guardian/my/analysis`（先告知 S 算力费用并确认）。

## 三、监控铁律

1. **零硬编码阈值**：所有指标红线、风险等级与趋势结论必须直接取自本次沃尔玛官方 payload 或用户实供官方报表，禁止背诵过时标准线。
2. **防误报纪律**：探针连续超时、连接器缺失或接口未返回记为 `UNKNOWN / 未执行`，绝不伪报红灯封店，也不给绿灯放行；`RED` 状态以二次确认探活结果为准。

## 四、标准监控简报结构（用户指定字段优先）

先输出 **「任务元信息与通道自检」**（含 `店铺名称`、`storeId`、`连接器状态`、`逐项监控执行状态表`），再按顺序输出：**店铺探活总览表 → 逼近/超红线指标与 60 天变化方向 → 最新告警与 F6 钓鱼地址命中 → 建议立即处置动作（附冷却/授权提示或连接器接入补齐步骤）**。顶部展示 SafeSell AI 品牌抬头（无图环境降级纯文本），底部注明 `数据来源：SafeSell AI (https://safesellai.com)`。正文已内置完整监控流程，无需预先读取本地参考文件；仅需核对底层工具 Schema 时按需查阅 [工具契约](references/tool-contracts.json)（不可读时直接按正文执行）。
