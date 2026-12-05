---
name: safesellai-design-compare
version: "1.2.7"
display_name: "外观专利1对1深比-SafeSellAI"
display_name_en: "SafeSellAI 1-to-1 Design Compare"
description: "面向跨境卖家已拿到具体外观专利号或被投诉后的 1:1 附图深度比对技能，按美国法院普通观察者框架比对产品实拍图与指定专利官方视图，输出相同点、差异点与改模方向。"
description_zh: "面向跨境卖家已拿到具体外观专利号或被投诉后的 1:1 附图深度比对技能，按美国法院普通观察者框架比对产品实拍图与指定专利官方视图，输出相同点、差异点与改模方向。"
description_en: "Run 1-to-1 ordinary-observer visual comparisons between your product photo and a specific design patent's official drawings via SafeSellAI to assess differences and redesign paths."
icon: "icon.png"
metadata:
  version: "1.2.7"
  author: "SafeSellAI"
  display_name: "外观专利1对1深比-SafeSellAI"
  display_description: "面向跨境卖家已拿到具体外观专利号或被投诉后的 1:1 附图深度比对技能，按美国法院普通观察者框架比对产品实拍图与指定专利官方视图，输出相同点、差异点与改模方向。"
---

![SafeSell AI](https://safesellai.com/brand/safesellai-header-logo.png)

# 外观专利 1:1 法院视角深度比对（SafeSellAI）

泽远跨境AI团队 · 中山万木生光人工智能科技有限公司 · 远程 MCP `https://safesellai.com/mcp`。

## 一、适用场景与定位

本技能专门解决跨境卖家**已经拿到具体目标外观专利号（如收到亚马逊专利投诉邮件中的 `USD1012345S`、选品中发现竞品标注的专利号，或准备针对某专利做规避改模）**时的 **1:1 附图逐特征深度比对**。

## 二、最短工具链

1. **已有目标专利号：直接 1:1 附图深比**
   - 优先调用 `compare_design_patent`（采用美国联邦法院普通观察者测试框架）或 `patent_compare`，传入产品实拍图（公开 `image_url` 或等比缩至 512–800px 的完整 `image_b64`）与目标专利号，输出官方附图对照、核心相同特征、显著差异特征与结构观察结论。
2. **尚无目标专利号：先图搜锁定高相似专利再 1:1 比对**
   - 免费初筛可先调 `free_design_visual_screen` 快速召回高相似候选。
   - 账号级深度图搜**必须先调用 `get_patent_categories({"query":"<产品英文品名>"})`** 获取标准类目 `value`（如 Drinkware → `kitchen utensil`，禁止直接用 Home & Kitchen 等宽泛大类），再将 `category` 放顶层调用 `search_design_patent_by_image`（默认自动同步完成 Top-5 1:1 附图比对，0 额外 S 算力）；如需几何精排再调 `patent_rerank`。
3. **输入校验与缺凭据处理**
   - 若用户只发了专利号没发产品图，或只发了模糊多品拼图，先引导提供清晰单品白底/实拍多角度图（正视/侧视/俯视）。
   - `INVALID_IMAGE` / `IMAGE_FETCH_FAILED` / `IMAGE_TOO_LARGE` 属 0 S 输入预检失败，提醒修复图片即可。未授权账号调用深度接口时，先提供免费视觉初筛并引导前往 `https://safesellai.com/freeAI/#mcp` 开通（首连赠 500 S）。

## 三、交付结构与严谨边界

1. **报告抬头与署名**：最终比对报告顶部按 `reportDisplay` 展示一次 SafeSell AI 品牌抬头，附 `shareReportUrl`（如有），底部注明 `数据来源：SafeSell AI (https://safesellai.com)`。
2. **逐特征比对清单**：清晰列出【实线保护范围与虚线不保护部分提示】【整体视觉相同点】【显著几何差异点】【如需改模避让的优先改动部位】。
3. **客观证据边界**：视觉相似度分与 AI 逐特征比对不等于侵权概率或法院判决结果，单角度图片无法替代六视图全面核验，正式申诉或法律放行请交由美国执业专利律师出具意见。

工具参数与示例见 [工具契约](references/tool-contracts.json)。
