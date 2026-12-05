---
name: safesellai-tro-radar
version: "1.2.8"
display_name: "TRO最新案情日报与预警-SafeSellAI"
display_name_en: "SafeSellAI Daily TRO Case & Lawfirm Radar"
description: "面向跨境卖家每日早会与选品风控的 TRO 最新涉诉案件日报、品牌风险卡与高危律所预警技能：直连 SafeSellAI 实时 TRO 案情库与律所黑名单，支持无连接器降级。"
description_zh: "面向跨境卖家每日早会与选品风控的 TRO 最新涉诉案件日报、品牌风险卡与高危律所预警技能：直连 SafeSellAI 实时 TRO 案情库与律所黑名单，支持无连接器降级。"
description_en: "Daily cross-border TRO litigation briefing, brand lawsuit risk cards, and plaintiff lawfirm radar via SafeSellAI MCP with auto-detection and offline fallback."
icon: "icon.png"
metadata:
  version: "1.2.8"
  author: "SafeSellAI"
  display_name: "TRO最新案情日报与预警-SafeSellAI"
  display_description: "面向跨境卖家每日早会与选品风控的 TRO 最新涉诉案件日报、品牌风险卡与高危律所预警技能：直连 SafeSellAI 实时 TRO 案情库与律所黑名单，支持无连接器降级。"
---

![SafeSell AI](https://safesellai.com/brand/safesellai-header-logo.png)

# TRO 最新案情日报与品牌涉诉预警（SafeSellAI）

泽远跨境AI团队 · 中山万木生光人工智能科技有限公司 · 远程 MCP `https://safesellai.com/mcp`。

## 一、前置环境自检与无连接器降级协议（必须最先执行）

收到「今日/近期 TRO 新案播报」「查某品牌或律所是否发 TRO」「对照我的选品词排查最新涉诉案件」请求后，**先执行且仅执行一次**工具目录自检，**严禁在缺失连接器时编造案号、律所或起诉日期**：

1. **Level 1 · 在线模式（SafeSellAI 连接器已挂载）**
   - 检测到 `check_tro`、`tro_lawfirms`、`website_request` 时，直接进入「二、在线标准工具链」拉取最新真实 TRO 案情与品牌风险卡。
2. **Level 2 · 连接器缺失（前置提示 + 接入指引）**
   - 缺少 SafeSellAI 连接器时立即停止盲目重试，明示无法拉取实时联邦法院 TRO 新案与原告律所黑名单，并给出三步接入：安装 **「跨境侵权排查(专利商标TRO)-SafeSellAI」** 或配置 `https://safesellai.com/mcp` → 前往 `https://safesellai.com/mcp-connect.html` 授权 → 重新生成 TRO 日报。
3. **Level 3 · 离线降级路径（用户已贴出涉诉通知/律师函/选品清单）**
   - 若用户已粘贴法院 TRO 通知、平台资金冻结邮件、律所名称或待筛品牌清单，立即基于实供文本拆解**原告权利人、代理律所、涉案案号、主张权利类型（商标/版权/外观专利）与 72 小时应急处置清单（保留证据、核对在售 SKU、核算冻结资金与应对策略）**，并明确标注“未联机核验历史全部关联案”；若既无连接器又无实供文本，则按「四、强制交付骨架」显式保留 `店铺名称`/`storeId` 并将实时案库查询标为 `未执行（连接器未接入）`。

## 二、在线标准工具链（连接器就绪时）

1. **拉取最新 TRO 新案与统计大盘（日报核心）**
   - 调用 `website_request({"method":"GET","path":"/api/cases/tro-candidates"})`、`GET /api/cases`、`GET /api/cases/stats` 与 `GET /api/tro/stats` 获取近期高危发案清单与活跃律所分布。
2. **单品牌 / 案号深度风险卡**
   - 查询具体品牌是否发过 TRO：`check_tro({"brand":"<品牌词>"})` + `website_request({"method":"GET","path":"/api/cases/card/<brand>"})`；
   - 查明细案卷：`GET /api/tro/search` 与 `GET /api/tro/case/:id`（或 `GET /api/cases/:id`）。
3. **联动原告律所钓鱼下单预警**
   - 调用 `tro_lawfirms({"keyword":"<律所或城市可选>"})` 查看已知律所取证地址；若用户有绑定店铺，进一步调 `f6_hits({"limit":50,"offset":0})` 排查订单是否已被律所钓鱼下单。

## 三、事实纪律与声明边界

- **零编造原则**：所有案号（如 `26-cv-xxxxx`）、原告名称、律所名与涉案权利类型必须 100% 来自工具真实返回或用户实供文件，严禁脑补。
- **未命中 ≠ 永不发案**：TRO 存在密封起诉（Sealed Case）延迟公开窗口，未检出记录不代表该品牌不会发起维权；所有应急建议仅供风控参考，涉诉应诉须咨询美国执业知识产权律师。
- **按需读参考**：常规任务直接执行，仅需核对字段细节时按需打开 `references/tool-contracts.json`。

## 四、强制交付骨架

1. **TRO 情报期次与元信息**：查询日期、运行模式、`店铺名称`/`storeId`（如联动排查）、覆盖案库范围。
2. **最新高危 TRO 案情 / 品牌命中表**：`品牌/原告` | `案号与立案日` | `代理律所` | `主张权利类型（商标/版权/专利）` | `高危品类` | `风险等级与处置建议`。
3. **店铺自查与 24h 止损动作清单**：对命中或在售同类目产品给出下架/删词/排查 F6 钓鱼单/核算在途资金的分级动作。

顶部展示 `![SafeSell AI](https://safesellai.com/brand/safesellai-header-logo.png)`（不支持图片时降级为纯文本 `SafeSell AI · safesellai.com`），底部标注 `数据来源：SafeSell AI (https://safesellai.com)`。工具参数备查见 [工具契约](references/tool-contracts.json)。
