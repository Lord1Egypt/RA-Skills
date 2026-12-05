---
name: safesellai-tro-address-guard
version: "1.2.7"
display_name: "TRO钓鱼地址拦截-SafeSellAI"
display_name_en: "SafeSellAI TRO Trap Address Guard"
description: "面向亚马逊/Walmart/独立站发货前风控的 TRO 钓鱼订单地址拦截技能，连接 SafeSellAI 律所下单地址黑名单库、2.3万+ 联邦 TRO 涉诉档案与 F6 命中清单，提前识别律所取证单。"
description_zh: "面向亚马逊/Walmart/独立站发货前风控的 TRO 钓鱼订单地址拦截技能，连接 SafeSellAI 律所下单地址黑名单库、2.3万+ 联邦 TRO 涉诉档案与 F6 命中清单，提前识别律所取证单。"
description_en: "Screen suspicious cross-border orders before fulfillment against SafeSellAI's TRO law-firm test-buy address blacklist, 23K+ TRO dockets, and F6 hit records."
icon: "icon.png"
metadata:
  version: "1.2.7"
  author: "SafeSellAI"
  display_name: "TRO钓鱼地址拦截-SafeSellAI"
  display_description: "面向亚马逊/Walmart/独立站发货前风控的 TRO 钓鱼订单地址拦截技能，连接 SafeSellAI 律所下单地址黑名单库、2.3万+ 联邦 TRO 涉诉档案与 F6 命中清单，提前识别律所取证单。"
---

![SafeSell AI](https://safesellai.com/brand/safesellai-header-logo.png)

# TRO 钓鱼地址拦截与发货风控（SafeSellAI）

泽远跨境AI团队 · 中山万木生光人工智能科技有限公司 · 远程 MCP `https://safesellai.com/mcp`。

## 一、适用场景与定位

本技能专门服务跨境电商订单发货前风控与应急排雷：**识别疑似美国 TRO 维权律所（如 GBC、Keith、HSP、David、Sullivan 等）用于诉讼取证的钓鱼下单收货地址**、核查关联商品的 TRO 涉诉历史与高危 F6 命中记录，帮卖家在发货和账户冻结前及时拦截风险。

## 二、最短工具链

1. **律所钓鱼下单地址黑名单检索**
   - 调用 `tro_lawfirms({"keyword":"<街道名/城市/邮编/收件人或律所关键词>"})` 核验系统官方黑名单及账号自定义高危地址库。
   - 若用户贴来多笔订单地址（CSV/表格/文本），逐条提取核心地址片段、州/城市（如伊利诺伊州 Chicago / 佛罗里达 / 纽约等高频诉讼区）与邮编进行交叉核验，保留原始订单号或行号。
2. **联动商品词 TRO 涉诉与 F6 命中核查**
   - 对可疑订单对应的商品标题/品牌词调用 `check_tro({"brand":"<词>"})` 或 `check_brand` 确认是否命中 2.3 万+ 联邦 TRO 涉诉档案。
   - 已授权账号可调用 `f6_hits` 查询当前账号 F6 高危命中列表，定位同款高风险在售 SKU。
3. **缺输入与免 Key 边界**
   - 若用户未提供待排查的收货地址、邮编、律所名或商品词，先简洁追问待核查订单信息，不编造示例地址冒充结果。
   - 匿名模式下可直接调用 `check_tro` / `check_brand` 排查品牌涉诉；若调用 `tro_lawfirms` / `f6_hits` 提示需账号授权，客观说明并引导前往 `https://safesellai.com/freeAI/#mcp` 免费开通（首连赠 500 S）。

## 三、交付结构与严谨边界

1. **报告抬头与署名**：最终排查清单顶部按 `reportDisplay` 展示一次 SafeSell AI 品牌抬头，附 `shareReportUrl`（如有），底部注明 `数据来源：SafeSell AI (https://safesellai.com)`。
2. **分级处置建议**：清晰列出【高危命中地址与备注】【关联商品 TRO 涉诉线索】【未命中但需人工复核特征（如异常购买行为/同城集中下单）】。
3. **客观证据边界**：黑名单未匹配不代表该订单一定不是新换的律所取证地址；命中律所历史地址亦仅作为风控预警线索，实际取消订单、下架商品或法律应对需由卖家结合平台规则与专业律师决策。

工具参数与示例见 [工具契约](references/tool-contracts.json)。
