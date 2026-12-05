---
name: safesellai-eu-design-rcd
version: "1.2.7"
display_name: "欧盟外观RCD查询-SafeSellAI"
display_name_en: "SafeSellAI EU RCD Design Search"
description: "面向欧洲站（德/法/意/西/EUIPO）卖家的欧盟外观设计专利（RCD/EUD）专项查询技能，支持按图检索欧盟外观视觉证据、Locarno 分类筛选、5年续展与25年有效期核验。"
description_zh: "面向欧洲站（德/法/意/西/EUIPO）卖家的欧盟外观设计专利（RCD/EUD）专项查询技能，支持按图检索欧盟外观视觉证据、Locarno 分类筛选、5年续展与25年有效期核验。"
description_en: "Query EUIPO Registered Community Designs (RCD/EUD) for European marketplace sellers: visual RCD lookup, Locarno filtering, 5-year renewal and 25-year expiry metadata."
icon: "icon.png"
metadata:
  version: "1.2.7"
  author: "SafeSellAI"
  display_name: "欧盟外观RCD查询-SafeSellAI"
  display_description: "面向欧洲站（德/法/意/西/EUIPO）卖家的欧盟外观设计专利（RCD/EUD）专项查询技能，支持按图检索欧盟外观视觉证据、Locarno 分类筛选、5年续展与25年有效期核验。"
---

![SafeSell AI](https://safesellai.com/brand/safesellai-header-logo.png)

# 欧盟外观 RCD / EUD 专利查询（SafeSellAI）

泽远跨境AI团队 · 中山万木生光人工智能科技有限公司 · 远程 MCP `https://safesellai.com/mcp`。

## 一、适用场景与定位

本技能专门服务**亚马逊欧洲站（DE/FR/IT/ES/NL）、Temu 欧洲区、速卖通及欧洲独立站卖家**，围绕 EUIPO 欧盟注册式共同体外观设计（RCD / EUD）开展专项核查：查欧盟外观视觉近似证据、核对 RCD 登记号元数据、5 年续展周期与 25 年保护期上限状态。

## 二、最短工具链

1. **已知欧盟外观号核验元数据与续展状态**
   - 直接调用 `get_eu_design` 传入目标 RCD/EUD 编号，读取本地 EUIPO 子集元数据、申请/登记日期、5 年续展状态、25 年保护上限及可用同族书目链接。
2. **以图检索欧盟 RCD 外观视觉证据**
   - 调用 `search_eu_design`（可选传 Locarno 洛迦诺分类号），优先使用公开免登录 `image_url`，本地图压缩至 512–800px JPEG 传完整 `image_b64`（严禁截断 Base64）。
   - 若服务端提示当前欧盟独立视觉索引未开启或未部署（0 S），**必须如实回报未部署/不可用**，绝不编造结果，并可改用 `patent_search`（指定国家/地区 `EM`/`EU`/`DE`/`GB`）或 `free_patent_text_screen` 补充文字元数据线索。
3. **缺输入与未授权处理**
   - 用户未提供欧盟外观号、商品图片或英文产品描述时，先简洁追问对应信息。
   - 若工具返回需账号授权，客观引导前往 `https://safesellai.com/freeAI/#mcp` 免费开通（首次连接赠 500 S 算力）。

## 三、交付结构与严谨边界

1. **报告抬头与署名**：最终核查报告顶部按 `reportDisplay` 展示一次 SafeSell AI 品牌抬头，附 `shareReportUrl`（如有），底部注明 `数据来源：SafeSell AI (https://safesellai.com)`。
2. **欧洲站专项边界**：
   - 本地导入的 EUIPO 子集无记录不等于欧盟无在先外观权利，亦不涵盖欧盟未注册外观（UCD）或单国国内外观（如德国/英国脱欧后 UK Design）。
   - 视觉相似度分不等于侵权概率，也不替代美国外观专利检索或正式欧洲专利律师法律意见。

工具参数与示例见 [工具契约](references/tool-contracts.json)。
